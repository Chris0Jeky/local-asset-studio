import hashlib
from functools import partial
import importlib.util
import io
import json
import socket
import tempfile
import threading
import sqlite3
import types
import unittest
from pathlib import Path
from unittest.mock import patch
from unittest.mock import Mock
from http.client import HTTPConnection, IncompleteRead
from http_test_server import ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from queue import Empty
from PIL import Image

def png():
    stream = io.BytesIO(); Image.new('RGB', (8, 12), 'purple').save(stream, 'PNG'); return stream.getvalue()

def rgba_png(width=8, height=8, transparent=True):
    stream = io.BytesIO()
    image = Image.new('RGBA', (width, height), (40, 80, 120, 255))
    if transparent: image.putpixel((3, 4), (40, 80, 120, 0))
    image.save(stream, 'PNG')
    return stream.getvalue()

SPEC = importlib.util.spec_from_file_location("asset_server", Path(__file__).parents[1] / "app/server.py")
server = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(server)

class FixtureHTTPServer(ThreadingHTTPServer, server.StudioHTTPServer):pass
server.create_server=partial(server.create_server,http_server=FixtureHTTPServer)

GRAPH = {"1":{"inputs":{"text":"native positive","width":512,"height":512,"seed":1,"steps":20,"cfg":7,"lora":1,"strength_clip":1,"reference":"default.png"}}, "2":{"inputs":{"width":512,"height":512}}}
PRESET = {"id":"demo","name":"Demo","category":"Test","graph":"workflows/api/demo-api.json","positive":["1","text"],"width":["1","width"],"height":["1","height"],"seed":["1","seed"],"steps":["1","steps"],"cfg":["1","cfg"],"lora":["1","lora"],"reference":["1","reference"],"bindings_extra":{"width":[["2","width"]],"height":[["2","height"]],"lora":[["1","strength_clip"]]}}

class FakeStudio(server.Studio):
    def __init__(self, root, replies):
        self.replies=iter(replies); self.requests=[]; super().__init__(root)
        # Scripted replies arrive at once: a real 2 s /history backoff (#1172) only slowed 24 suite tests by 52 s.
        self.history_read_backoff_seconds=0
    def _request(self, *args, **kwargs):
        self.requests.append((args, kwargs))
        response=next(self.replies)
        if isinstance(response, Exception): raise response
        return response

class ServerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        (self.root/"presets").mkdir(); (self.root/"workflows/api").mkdir(parents=True)
        (self.root/"config").mkdir(); (self.root/"fake-comfy/input").mkdir(parents=True)
        (self.root/"config/local.json").write_text(json.dumps({"comfy_root":str(self.root/"fake-comfy")}))
        (self.root/"presets/catalog.json").write_text(json.dumps({"presets":[PRESET]}))
        (self.root/"workflows/api/demo-api.json").write_text(json.dumps(GRAPH))
        self.start=patch.object(threading.Thread,"start",lambda *_:None); self.start.start()
        self.addCleanup(self.start.stop); self.addCleanup(self.tmp.cleanup)  # subclasses may fail after this
    def tearDown(self): self.start.stop(); self.tmp.cleanup()
    def studio(self): return server.Studio(self.root)

    @staticmethod
    def _http_response(body=None, error=None):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *_): return False
            def read(self):
                if error: raise error
                return body
        return Response()

    def _run_real_prompt_reply(self, reply, batch_count=1):
        s=self.studio(); job=s.jobs[s.create_job({'preset_id':'demo','controls':{},'batch_count':batch_count}, enqueue=False)['id']]
        replies=[self._http_response(json.dumps({'queue_running':[],'queue_pending':[]}).encode()),reply]
        with patch.object(server,'urlopen',side_effect=replies) as request: s._run(job)
        return s, job, request

    @staticmethod
    def _commit_reading(available):
        return {'available_bytes':available,'limit_bytes':96*1024**3,'committed_bytes':64*1024**3,'unknown_reason':None}

    def _heavy_studio(self, replies=(), explicit=True, release=None):
        (self.root/'config/local.json').write_text(json.dumps({'comfy_root':str(self.root/'fake-comfy'),'enforce_host_commit_headroom':True,**({} if release is None else {'commit_gate_release_seconds':release})}))
        graph=json.loads(json.dumps(GRAPH));graph['1']['inputs']['unet_name']='qwen-image-edit-2511-Q4_K_M.gguf'
        graph['3']={'class_type':'ImageScaleToTotalPixels','inputs':{'megapixels':1.0}}
        preset=dict(PRESET,**({'host_commit_heavy':True} if explicit else {}))
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[preset]}));(self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph))
        return FakeStudio(self.root,replies)

    def test_host_commit_gate_rejects_low_and_unknown_heavy_graphs_before_any_prompt(self):
        for reading,message in ((self._commit_reading(32*1024**3-1),'below the required 32 GiB'),
                                ({'available_bytes':None,'limit_bytes':None,'committed_bytes':None,'unknown_reason':'counter unavailable'},'counter unavailable')):
            with self.subTest(reading=reading),patch.object(server.host_memory,'read',return_value=reading):
                studio=self._heavy_studio()
                with self.assertRaisesRegex(server.StudioError,message):studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)
                self.assertEqual([args[0] for args,_ in studio.requests if args],[])
                self.assertFalse(studio.jobs)

    def test_host_commit_exact_threshold_allows_submission_and_records_readings(self):
        minimum=32*1024**3;studio=self._heavy_studio([{'queue_running':[],'queue_pending':[]},{'prompt_id':'heavy'},{'heavy':{'status':{'status_str':'success'},'outputs':{}}}],explicit=False)
        with patch.object(server.host_memory,'read',side_effect=[self._commit_reading(minimum),self._commit_reading(minimum)]):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual([args[0] for args,_ in studio.requests if args],['/queue','/prompt','/history/heavy'])
        self.assertEqual([entry['phase'] for entry in job['host_commit_readings']],['prepared','pre-submit'])

    def test_host_commit_drop_after_queue_wait_never_marks_submission_intent(self):
        minimum=32*1024**3;studio=self._heavy_studio([{'queue_running':[],'queue_pending':[]}])
        with patch.object(server.host_memory,'read',side_effect=[self._commit_reading(minimum),self._commit_reading(minimum-1)]):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'failed');self.assertNotIn('pending_submission',job);self.assertEqual(job['prompt_ids'],[])
        self.assertIn('No prompt was submitted',job['message']);self.assertEqual([args[0] for args,_ in studio.requests if args],['/queue'])

    def test_host_commit_block_between_batch_members_keeps_prior_prompt_as_partial(self):
        minimum=32*1024**3;studio=self._heavy_studio([{'queue_running':[],'queue_pending':[]},{'prompt_id':'first'},{'first':{'status':{'status_str':'success'},'outputs':{}}}])
        with patch.object(server.host_memory,'read',side_effect=[self._commit_reading(minimum),self._commit_reading(minimum),self._commit_reading(minimum-1)]):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{},'batch_count':2},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'partial');self.assertEqual(job['prompt_ids'],['first']);self.assertNotIn('pending_submission',job)
        self.assertEqual([args[0] for args,_ in studio.requests if args],['/queue','/prompt','/history/first'])

    # Release-then-remeasure (#305): a job the gate would refuse only because ComfyUI still holds the last job's models.
    IDLE={'queue_running':[],'queue_pending':[]}

    def test_commit_release_is_off_by_default_and_keeps_todays_refusals(self):
        minimum=32*1024**3
        for release in (None,0):
            with self.subTest(release=release),patch.object(server.host_memory,'read',return_value=self._commit_reading(minimum-1)):
                studio=self._heavy_studio(release=release);self.assertEqual(studio.commit_release_seconds,0)
                with self.assertRaisesRegex(server.StudioError,'below the required 32 GiB'):studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)
                self.assertFalse(studio.jobs);self.assertEqual(studio.requests,[])
        for raw in (True,float('nan'),-5):
            with self.subTest(raw=raw):self.assertEqual(self._heavy_studio(release=raw).commit_release_seconds,0)
        self.assertEqual(self._heavy_studio(release='45').commit_release_seconds,45)
        self.assertEqual(self._heavy_studio(release='10000').commit_release_seconds,300)
        self.assertEqual(self._heavy_studio(release=10000).commit_release_seconds,300)

    def test_config_numeric_strings_count_and_bad_values_warn_on_health(self):
        """A quoted number in config/local.json is that number. A bad value keeps today's fail-safe and is named on /api/health."""
        def write(payload):
            (self.root/'config/local.json').write_text(json.dumps({'comfy_root':str(self.root/'fake-comfy'),**payload}))
        write({'commit_gate_release_seconds':'45','idle_cache_release_minutes':'30'})
        studio=self.studio()
        self.assertEqual(studio.commit_release_seconds,45.0)
        self.assertEqual(studio.idle_release_minutes,30.0)
        self.assertEqual(studio.config_warnings,[])
        write({'commit_gate_release_seconds':'nope','idle_cache_release_minutes':True})
        offline=FakeStudio(self.root,[URLError('offline')])
        self.assertEqual(offline.commit_release_seconds,0.0)
        self.assertEqual(offline.idle_release_minutes,10.0)
        offline_health=offline.health()
        self.assertFalse(offline_health['online'])
        self.assertTrue(any('commit_gate_release_seconds' in item for item in offline_health['config_warnings']))
        self.assertTrue(any('idle_cache_release_minutes' in item for item in offline_health['config_warnings']))
        live=FakeStudio(self.root,[{},{}]).health()
        self.assertTrue(live['online'])
        self.assertTrue(any('commit_gate_release_seconds' in item for item in live['config_warnings']))
        self.assertTrue(any('idle_cache_release_minutes' in item for item in live['config_warnings']))
        write({'commit_gate_release_seconds':'10000','idle_cache_release_minutes':'-5'})
        clamped=self.studio()
        self.assertEqual(clamped.commit_release_seconds,300.0)
        self.assertEqual(clamped.idle_release_minutes,0.0)
        self.assertEqual(clamped.config_warnings,[])

    def test_config_decimal_strings_preserve_fractional_release_intervals(self):
        for raw in ('45.25', ' 45.25 ', '4.525e1', 45.25):
            with self.subTest(raw=raw):
                (self.root/'config/local.json').write_text(json.dumps({'comfy_root':str(self.root/'fake-comfy'),
                    'commit_gate_release_seconds':raw,'idle_cache_release_minutes':raw}))
                studio=self.studio()
                self.assertEqual((studio.commit_release_seconds,studio.idle_release_minutes),(45.25,45.25))
                self.assertEqual(studio.config_warnings,[])

    def test_health_route_exposes_invalid_config_warnings_online_and_offline(self):
        (self.root/'config/local.json').write_text(json.dumps({'comfy_root':str(self.root/'fake-comfy'),
            'commit_gate_release_seconds':'NaN','idle_cache_release_minutes':False}))
        for online, replies in ((False,[URLError('offline')]), (True,[{},{}])):
            with self.subTest(online=online), patch('sys.stderr', new_callable=io.StringIO):
                handler=server.Handler.__new__(server.Handler);handler.studio=FakeStudio(self.root,replies)
                handler.headers={'Host':'127.0.0.1:8191'};handler.path='/api/health';sent=[]
                handler._json=lambda status,obj:sent.append((status,obj))
                handler.do_GET()
                self.assertEqual(sent[0][0],200);self.assertEqual(sent[0][1]['online'],online)
                warnings=sent[0][1]['config_warnings'];self.assertEqual(len(warnings),2)
                for key, default in (('commit_gate_release_seconds','0.0'), ('idle_cache_release_minutes','10.0')):
                    self.assertTrue(any(key in warning and 'keeping ' + default in warning for warning in warnings))

    def test_bad_config_numbers_warn_once_per_key_and_keep_defaults(self):
        for raw in ('nope', None, True, 'NaN', 'Infinity', '1e10000'):
            with self.subTest(raw=raw):
                (self.root/'config/local.json').write_text(json.dumps({'comfy_root':str(self.root/'fake-comfy'),
                    'commit_gate_release_seconds':raw,'idle_cache_release_minutes':raw}))
                with patch('sys.stderr', new_callable=io.StringIO) as stderr: studio=self.studio()
                self.assertEqual((studio.commit_release_seconds,studio.idle_release_minutes),(0.0,10.0))
                for key in ('commit_gate_release_seconds','idle_cache_release_minutes'):
                    self.assertEqual(stderr.getvalue().count(key),1)
                self.assertEqual(len(studio.config_warnings),2)

    def test_commit_release_frees_the_backend_and_admits_only_on_a_fresh_passing_reading(self):
        minimum=32*1024**3;low,high=self._commit_reading(26*1024**3),self._commit_reading(minimum)
        studio=self._heavy_studio([self.IDLE,self.IDLE,None,self.IDLE,{'prompt_id':'after-free'},{'after-free':{'status':{'status_str':'success'},'outputs':{}}}],release=5)
        with patch.object(server.host_memory,'read',side_effect=[low,low,low,high,high]),patch.object(server.time,'sleep'):
            created=studio.create_job({'preset_id':'demo','controls':{}},enqueue=False);job=studio.jobs[created['id']]
            self.assertEqual(job['status'],'queued');self.assertTrue(job['host_commit_readings'][0]['deferred'])
            self.assertIn('frees ComfyUI',job['message']);self.assertIn('26.0 GiB',job['message'])
            studio._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual(job['prompt_ids'],['after-free'])
        calls=[(args[0],kwargs.get('data')) for args,kwargs in studio.requests if args]
        self.assertEqual([path for path,_ in calls],['/queue','/queue','/free','/queue','/prompt','/history/after-free'])
        self.assertEqual(calls[2][1],{'unload_models':True,'free_memory':True})
        self.assertEqual(studio.requests[2][1].get('base_url'),job['comfy_url'])
        release,=job['commit_releases']
        self.assertEqual((release['index'],release['outcome'],release['before_available_bytes'],release['after_available_bytes'],release['required_bytes']),(0,'released',26*1024**3,minimum,minimum))
        self.assertEqual(release['samples'],2);self.assertEqual(release['url'],job['comfy_url'])
        self.assertEqual([entry['phase'] for entry in job['host_commit_readings']],['prepared','pre-submit'])
        self.assertEqual(job['host_commit_readings'][1]['available_bytes'],minimum)

    def test_commit_release_that_does_not_raise_headroom_enough_sends_nothing(self):
        low=self._commit_reading(26*1024**3)
        studio=self._heavy_studio([self.IDLE,self.IDLE,None],release=0.01)
        with patch.object(server.host_memory,'read',return_value=low),patch.object(server.time,'sleep'):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'failed');self.assertEqual(job['prompt_ids'],[]);self.assertNotIn('pending_submission',job)
        self.assertRegex(job['message'],r'Host commit headroom 26\.0 GiB is below the required 32 GiB.*freed ComfyUI.*No prompt was submitted for output 1\.')
        self.assertEqual([args[0] for args,_ in studio.requests if args],['/queue','/queue','/free'])
        self.assertTrue(job['commit_releases'][0]['outcome'].startswith('insufficient'))

    def test_commit_release_is_skipped_on_busy_queue_switch_or_other_running_work(self):
        low=self._commit_reading(26*1024**3)
        busy={'queue_running':[['x']],'queue_pending':[]}
        cases=(('queue',[self.IDLE,busy],'ComfyUI queue'),('switch',[self.IDLE],'backend switch'),('other',[self.IDLE],'other Studio work'),('queue-error',[self.IDLE,URLError('down')],'failed'))
        for name,replies,outcome in cases:
            with self.subTest(name),patch.object(server.host_memory,'read',return_value=low),patch.object(server.time,'sleep'):
                studio=self._heavy_studio(replies,release=5)
                job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
                if name=='switch':studio.backends.busy=True
                if name=='other':studio.jobs['other']={'id':'other','status':'running'}
                studio._run(job)
                self.assertEqual(job['status'],'failed');self.assertEqual(job['prompt_ids'],[])
                self.assertNotIn('/free',[args[0] for args,_ in studio.requests if args])
                if name=='switch':
                    # Work admission refuses the queued job before any release is attempted.
                    self.assertEqual(studio.requests,[]);self.assertNotIn('commit_releases',job)
                    self.assertNotIn('pending_submission',job);self.assertIn('backend switch',job['message'])
                    self.assertIn('No prompt was submitted for output 1',job['message'])
                    continue
                self.assertIn(outcome,job['commit_releases'][0]['outcome'])
                self.assertIn('below the required 32 GiB',job['message'])

    def test_commit_release_records_a_switch_arriving_after_work_admission(self):
        low=self._commit_reading(26*1024**3)
        studio=self._heavy_studio([self.IDLE],release=5)
        with patch.object(server.host_memory,'read',return_value=low):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
        def switch_during_fresh_read():
            studio.backends.busy=True
            return low
        with patch.object(server.host_memory,'read',side_effect=switch_during_fresh_read):studio._run(job)
        self.assertEqual(job['status'],'failed');self.assertEqual(job['prompt_ids'],[])
        self.assertNotIn('pending_submission',job)
        self.assertEqual([args[0] for args,_ in studio.requests if args],['/queue'])
        release,=job['commit_releases']
        self.assertEqual(release['outcome'],'skipped: a backend switch is running')
        self.assertIn('below the required 32 GiB',job['message'])
        self.assertIn('No prompt was submitted for output 1',job['message'])

    def test_commit_release_is_skipped_at_or_below_the_floor_its_own_transient_needs(self):
        floor=server.COMMIT_RELEASE_FLOOR_BYTES
        # The floor is the measured transient (14.7 GiB, budgeted as the whole 16 GiB card) plus a margin above the ~97 % death line.
        self.assertEqual(floor,server.COMMIT_RELEASE_TRANSIENT_BYTES+server.COMMIT_RELEASE_MARGIN_BYTES);self.assertEqual(floor,22*1024**3)
        self.assertGreater(server.COMMIT_RELEASE_TRANSIENT_BYTES,int(14.71*1024**3))
        for below in (floor-1,floor):
            with self.subTest(before=below):
                studio=self._heavy_studio([self.IDLE],release=5)
                with patch.object(server.host_memory,'read',return_value=self._commit_reading(below)),patch.object(server.time,'sleep'):
                    job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
                    # The queued message must not promise a release the worker will skip.
                    self.assertNotIn('frees ComfyUI',job['message']);self.assertIn('needs more than 22 GiB',job['message'])
                    studio._run(job)
                self.assertEqual(job['status'],'failed');self.assertEqual([args[0] for args,_ in studio.requests if args],['/queue'])
                self.assertIn('more than 22 GiB',job['commit_releases'][0]['outcome']);self.assertIn('were not freed',job['message'])
        studio=self._heavy_studio([self.IDLE,self.IDLE,None,self.IDLE,{'prompt_id':'over-floor'},{'over-floor':{'status':{'status_str':'success'},'outputs':{}}}],release=5)
        with patch.object(server.host_memory,'read',side_effect=[self._commit_reading(floor+1)]*2+[self._commit_reading(32*1024**3)]*2),patch.object(server.time,'sleep'):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual(job['commit_releases'][0]['outcome'],'released')

    def test_commit_reading_failure_after_release_is_recorded_and_sends_nothing(self):
        low=self._commit_reading(25*1024**3)
        studio=self._heavy_studio([self.IDLE,self.IDLE,None],release=5)
        with patch.object(server.host_memory,'read',side_effect=[low,low,OSError('pdh gone')]),patch.object(server.time,'sleep'):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'failed');self.assertEqual(job['prompt_ids'],[]);self.assertNotIn('pending_submission',job)
        release,=job['commit_releases']
        self.assertTrue(release['outcome'].startswith('failed: commit could not be read after release'));self.assertEqual(release['samples'],0)
        self.assertIn('below the required 32 GiB',job['message']);self.assertIn('No prompt was submitted for output 1',job['message'])
        self.assertEqual([args[0] for args,_ in studio.requests if args],['/queue','/queue','/free'])

    def test_create_decides_deferral_on_a_fresh_reading_not_the_cache(self):
        minimum=32*1024**3;studio=self._heavy_studio(release=5)
        studio._host_commit=self._commit_reading(minimum);studio._host_commit_at=server.time.monotonic()   # a cached pass from a moment ago
        with patch.object(server.host_memory,'read',return_value=self._commit_reading(26*1024**3)) as read:
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
        self.assertEqual(read.call_count,1);self.assertTrue(job['host_commit_readings'][0]['deferred'])

    def test_a_cancel_during_the_release_sends_nothing_and_settles_as_cancelled(self):
        low,high=self._commit_reading(26*1024**3),self._commit_reading(32*1024**3)
        studio=self._heavy_studio([self.IDLE,self.IDLE,None],release=5)
        with patch.object(server.host_memory,'read',return_value=low):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
        reads=iter([low,high])
        def read():
            value=next(reads,high)
            if value is high and job['id'] not in studio.cancel_requests: studio.cancel_requests[job['id']]=server.job_cancel.new_record(job,server.time.time())
            return value
        with patch.object(server.host_memory,'read',side_effect=read),patch.object(server.time,'sleep'):studio._run(job)
        self.assertEqual(job['status'],'cancelled');self.assertEqual(job['prompt_ids'],[]);self.assertNotIn('pending_submission',job)
        self.assertEqual([args[0] for args,_ in studio.requests if args],['/queue','/queue','/free'],'the post-release queue wait stops for the cancel')
        self.assertEqual(job['commit_releases'][0]['outcome'],'released')

    def test_commit_release_never_follows_an_unknown_reading(self):
        unknown={'available_bytes':None,'limit_bytes':None,'committed_bytes':None,'unknown_reason':'counter unavailable'}
        with patch.object(server.host_memory,'read',return_value=unknown):
            studio=self._heavy_studio(release=5)
            with self.assertRaisesRegex(server.StudioError,'counter unavailable'):studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)
        self.assertFalse(studio.jobs)
        minimum=32*1024**3;studio=self._heavy_studio([self.IDLE],release=5)
        with patch.object(server.host_memory,'read',side_effect=[self._commit_reading(minimum),unknown]):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'failed');self.assertNotIn('commit_releases',job)
        self.assertEqual([args[0] for args,_ in studio.requests if args],['/queue'])

    def test_commit_release_blocked_rejects_bool_and_unknown(self):
        studio=self._heavy_studio(release=5);self.assertEqual(studio.commit_release_seconds,5)
        self.assertTrue(server.commit_release_blocked(True));self.assertTrue(server.commit_release_blocked(False))
        self.assertTrue(server.commit_release_blocked(None))
        floor=server.COMMIT_RELEASE_FLOOR_BYTES
        self.assertTrue(server.commit_release_blocked(floor));self.assertFalse(server.commit_release_blocked(floor+1))

    def test_commit_release_between_batch_members_frees_after_the_first_prompt(self):
        minimum=32*1024**3;ok,low=self._commit_reading(minimum),self._commit_reading(26*1024**3)
        studio=self._heavy_studio([self.IDLE,{'prompt_id':'one'},{'one':{'status':{'status_str':'success'},'outputs':{}}},self.IDLE,None,self.IDLE,{'prompt_id':'two'},{'two':{'status':{'status_str':'success'},'outputs':{}}}],release=5)
        with patch.object(server.host_memory,'read',side_effect=[ok,ok,low,ok,ok]),patch.object(server.time,'sleep'):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{},'batch_count':2},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual(job['prompt_ids'],['one','two'])
        self.assertEqual([args[0] for args,_ in studio.requests if args],['/queue','/prompt','/history/one','/queue','/free','/queue','/prompt','/history/two'])
        self.assertEqual([(r['index'],r['outcome']) for r in job['commit_releases']],[(1,'released')])
        self.assertIn('commit_releases',studio.public(job))

    def test_commit_release_failure_of_the_free_request_sends_nothing(self):
        low=self._commit_reading(26*1024**3)
        studio=self._heavy_studio([self.IDLE,self.IDLE,URLError('refused')],release=5)
        with patch.object(server.host_memory,'read',return_value=low),patch.object(server.time,'sleep'):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'failed');self.assertEqual(job['prompt_ids'],[])
        self.assertTrue(job['commit_releases'][0]['outcome'].startswith('failed'))
        self.assertEqual([args[0] for args,_ in studio.requests if args],['/queue','/queue','/free'])

    def test_host_commit_gate_covers_qwen_image_21_at_any_size(self):
        """The 7B model and its 9.35 GB encoder need the headroom below 1 MP and in the size-less edit graph too."""
        loader={'class_type':'UNETLoader','inputs':{'unet_name':'qwen_image_2.1_int8_convrot.safetensors'}}
        for graph in ({'1':loader,'5':{'class_type':'EmptyQwenImageLayeredLatentImage','inputs':{'width':832,'height':1248}}},{'1':loader}):
            with self.subTest(nodes=sorted(graph)):self.assertTrue(server.Studio.host_commit_required({'id':'qwen21-t2i'},graph))
        self.assertTrue(server.Studio.host_commit_required({'id':'qwen21-edit','backend_id':'qwen21'},{}))
        sdxl={'1':{'class_type':'CheckpointLoaderSimple','inputs':{'ckpt_name':'wai.safetensors'}},'5':{'class_type':'EmptyLatentImage','inputs':{'width':832,'height':1248}}}
        self.assertFalse(server.Studio.host_commit_required({'id':'wai'},sdxl))
        self.assertFalse(server.Studio.host_commit_required({'id':'klein','host_commit_heavy':True},{'1':{'class_type':'UNETLoader','inputs':{'unet_name':'flux-2-klein-9b.safetensors'}},'5':{'class_type':'EmptyLatentImage','inputs':{'width':832,'height':1248}}}))

    def test_moss_small_canvas_still_requires_known_32_gib_host_headroom(self):
        preset=next(p for p in json.loads((Path(__file__).parents[1]/'presets/catalog.json').read_text(encoding='utf-8'))['presets'] if p['id']=='moss-t2i')
        graph={'6':{'class_type':'EmptyFlux2LatentImage','inputs':{'width':832,'height':1248,'batch_size':1}}}
        studio=self.studio();studio.config['enforce_host_commit_headroom']=True;minimum=32*1024**3
        for reading,message in ((self._commit_reading(minimum-1),'below the required 32 GiB'),
                                ({'available_bytes':None,'unknown_reason':'counter unavailable'},'counter unavailable')):
            with self.subTest(reading=reading),patch.object(server.host_memory,'read',return_value=reading):
                with self.assertRaisesRegex(server.StudioError,message):studio.host_commit_preflight(preset,graph,refresh=True)
        reading=self._commit_reading(minimum)
        with patch.object(server.host_memory,'read',return_value=reading):self.assertEqual(studio.host_commit_preflight(preset,graph,refresh=True),reading)

    def test_host_commit_gate_ignores_nonheavy_qwen_encoder_and_observation(self):
        (self.root/'config/local.json').write_text(json.dumps({'comfy_root':str(self.root/'fake-comfy'),'enforce_host_commit_headroom':True}))
        graph=json.loads(json.dumps(GRAPH));graph['1']['inputs']['clip_name']='qwen_3_4b.safetensors'
        (self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph))
        studio=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'sdxl'},{'sdxl':{'status':{'status_str':'success'},'outputs':{}}}])
        with patch.object(server.host_memory,'read',side_effect=AssertionError('non-heavy graph must not read commit memory')):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'completed')
        minimum=32*1024**3;heavy=self._heavy_studio([])
        with patch.object(server.host_memory,'read',return_value=self._commit_reading(minimum)):
            job=heavy.jobs[heavy.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
        job.update(status='uncertain',prompt_ids=['known'],submissions=[{'index':0,'prompt_id':'known','seed':1,'graph':job['graph'],'status':'observing'}]);heavy.replies=iter([{'known':{'status':{'status_str':'success'},'outputs':{}}}])
        with patch.object(server.host_memory,'read',side_effect=AssertionError('observation must not read commit memory')):heavy._resume(job)
        self.assertEqual(job['status'],'completed');self.assertEqual([args[0] for args,_ in heavy.requests if args],['/history/known'])

    def test_malformed_prompt_responses_are_uncertain_and_retain_intent(self):
        cases=(
            ('malformed-json',self._http_response(b'{')),
            ('invalid-utf8',self._http_response(b'\xff')),
            ('truncated-http',self._http_response(error=IncompleteRead(b'{"prompt_id":"partial'))),
            ('wrong-shape',self._http_response(json.dumps([]).encode())),
            ('missing-id',self._http_response(json.dumps({'status':'queued'}).encode())),
            ('nonstring-id',self._http_response(json.dumps({'prompt_id':17}).encode())),
            ('blank-id',self._http_response(json.dumps({'prompt_id':'   '}).encode())),
        )
        for label, reply in cases:
            with self.subTest(label=label):
                s,job,request=self._run_real_prompt_reply(reply)
                self.assertEqual(job['status'],'uncertain')
                self.assertTrue(job['pending_submission'])
                self.assertEqual(job['prompt_ids'],[])
                self.assertEqual(job['submissions'],[])
                self.assertEqual(request.call_count,2)
                restored=self.studio().jobs[job['id']]
                self.assertEqual(restored['status'],'uncertain')
                self.assertTrue(restored['pending_submission'])

    def _assert_uncertain_prompt_evidence(self, reply, detail):
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},reply])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];s._run(job)
        self.assertEqual(job['status'],'uncertain');self.assertTrue(job['pending_submission'])
        self.assertEqual(job['prompt_ids'],[]);self.assertEqual(job['submissions'],[])
        self.assertEqual(sum(args[0]=='/prompt' for args,_ in s.requests),1)
        saved=json.loads((s.runs/job['id']/'state.json').read_text())
        self.assertEqual(saved['message'],job['message']);self.assertEqual(saved['pending_submission'],job['pending_submission'])
        self.assertIn(detail,s.public(job)['message'])
        return job

    def test_uncertain_prompt_http_error_retains_status_without_reading_body(self):
        error=HTTPError('http://localhost/prompt',503,'Unavailable',{},io.BytesIO(b'upstream unavailable'))
        self.addCleanup(error.close)
        with patch.object(error,'read',side_effect=AssertionError('must not read uncertain response')):
            self._assert_uncertain_prompt_evidence(error,'HTTP 503')
        self.assertTrue(error.closed)

    def test_uncertain_prompt_network_error_retains_bounded_reason(self):
        for error,detail in ((URLError('refused'+'x'*300),'refused'),(TimeoutError('timed out'),'timed out'),
                             (OSError('connection reset'),'connection reset'),(json.JSONDecodeError('bad JSON','{',0),'bad JSON'),
                             (UnicodeDecodeError('utf-8',b'\xff',0,1,'invalid start byte'),'invalid start byte'),(IncompleteRead(b'{'),'IncompleteRead')):
            with self.subTest(error=type(error).__name__):
                job=self._assert_uncertain_prompt_evidence(error,detail)
                self.assertLessEqual(len(job['message']),350)

    def test_uncertain_prompt_missing_id_retains_bounded_response(self):
        for reply,detail in (({'status':'queued','detail':'x'*300},'"status": "queued"'),({'prompt_id':'   '},'"prompt_id": "   "'),([], 'list')):
            with self.subTest(reply=type(reply).__name__):
                job=self._assert_uncertain_prompt_evidence(reply,detail)
                self.assertLessEqual(len(job['message']),350)

    def test_valid_prompt_response_preserves_prompt_id_and_completes(self):
        s=self.studio(); job=s.jobs[s.create_job({'preset_id':'demo','controls':{}}, enqueue=False)['id']]
        replies=[self._http_response(json.dumps({'queue_running':[],'queue_pending':[]}).encode()),
                 self._http_response(json.dumps({'prompt_id':'  prompt-1  '}).encode()),
                 self._http_response(json.dumps({'  prompt-1  ':{'status':{'status_str':'success'},'outputs':{}}}).encode())]
        with patch.object(server,'urlopen',side_effect=replies): s._run(job)
        self.assertEqual(job['status'],'completed')
        self.assertEqual(job['prompt_ids'],['  prompt-1  '])
        self.assertEqual(job['submissions'][0]['prompt_id'],'  prompt-1  ')
        self.assertNotIn('pending_submission',job)

    # #1459: the marker before POST /prompt and the receipt after it go through the fsyncing observation_state.publish barrier.
    DONE=staticmethod(lambda pid:{pid:{'status':{'status_str':'success'},'outputs':{}}})

    def test_submission_marker_and_receipt_are_published_durably_around_the_post(self):
        s=FakeStudio(self.root,[self.IDLE,{'prompt_id':'p1'},self.DONE('p1')]);job=s.jobs[s.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
        real=server.observation_state.publish;calls=[]
        def spy(path,value,*args):
            calls.append((path.name,len(s.requests),'pending_submission' in value,list(value.get('prompt_ids') or [])));return real(path,value,*args)
        with patch.object(server.observation_state,'publish',side_effect=spy):s._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual([args[0] for args,_ in s.requests if args],['/queue','/prompt','/history/p1'])
        # Marker: workflow.json + state.json synced after /queue, before /prompt. Receipt: both synced right after /prompt.
        # Then the observed outcome and the terminal record, both after /history (#1763).
        self.assertEqual(calls,[('workflow.json',1,False,[]),('state.json',1,True,[]),('workflow.json',2,False,[]),('state.json',2,False,['p1']),
                                ('workflow.json',3,False,[]),('state.json',3,False,['p1']),('workflow.json',3,False,[]),('state.json',3,False,['p1'])])

    def test_marker_publish_failure_sends_no_prompt_and_leaves_a_clear_not_sent_state(self):
        for error in (OSError('disk full'),ValueError('Out of range float values are not JSON compliant')):
            with self.subTest(error=type(error).__name__):
                s=FakeStudio(self.root,[self.IDLE,{'prompt_id':'never'}]);job=s.jobs[s.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
                with patch.object(server.observation_state,'publish',side_effect=error):s._run(job)
                self.assertEqual([args[0] for args,_ in s.requests if args],['/queue'])
                self.assertEqual(job['status'],'failed');self.assertNotIn('pending_submission',job);self.assertEqual(job['prompt_ids'],[])
                self.assertIn('could not be saved durably',job['message']);self.assertIn('No prompt was submitted for output 1',job['message'])
                restored=self.studio().jobs[job['id']];self.assertEqual(restored['status'],'failed');self.assertNotIn('pending_submission',restored)

    def test_receipt_publish_failure_never_resubmits_and_keeps_the_prompt_id_uncertain(self):
        for fallback_fails in (False,True):
            with self.subTest(fallback_fails=fallback_fails):
                s=FakeStudio(self.root,[self.IDLE,{'prompt_id':'first'},self.DONE('first'),{'prompt_id':'second'},self.DONE('second')])
                job=s.jobs[s.create_job({'preset_id':'demo','controls':{'seed':40},'batch_count':2},enqueue=False)['id']]
                real=server.observation_state.publish
                def publish(path,value,*args):
                    if path.name=='state.json' and value.get('prompt_ids'):raise OSError('disk full')
                    return real(path,value,*args)
                atomic=server.Studio._write_json_atomic
                def plain(self_,path,value):
                    if fallback_fails and path.name=='state.json' and value.get('prompt_ids'):raise OSError('disk full')
                    return atomic(self_,path,value)
                with patch.object(server.observation_state,'publish',side_effect=publish),patch.object(server.Studio,'_write_json_atomic',plain):s._run(job)
                self.assertEqual([args[0] for args,_ in s.requests if args],['/queue','/prompt'])
                self.assertEqual(job['status'],'uncertain');self.assertEqual(job['prompt_ids'],['first']);self.assertEqual(job['submissions'][0]['prompt_id'],'first')
                self.assertIn('will not be resubmitted',job['message']);self.assertNotIn('pending_submission',job)
                self.assertIsNone(s._observation_error(job))   # Resume observation is offered for the retained prompt ID
                restored=self.studio().jobs[job['id']];self.assertEqual(restored['status'],'uncertain')
                self.assertFalse(server.submission_evidence.never_submitted(restored))

    def test_durable_save_writes_non_finite_readings_as_null(self):
        s=self.studio();job=s.jobs[s.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
        job['gpu_spill']={'shared_bytes':float('nan'),'ratio':[float('inf'),1.5]};s._save(job,durable=True)
        state=json.loads((s.runs/job['id']/'state.json').read_text(encoding='utf-8'),parse_constant=lambda c:self.fail(c))
        self.assertEqual(state['gpu_spill'],{'shared_bytes':None,'ratio':[None,1.5]});self.assertTrue(job['gpu_spill']['shared_bytes']!=job['gpu_spill']['shared_bytes'])

    def test_a_failed_history_read_is_read_again_and_the_batch_continues(self):
        """#1113: one unreadable /history poll is retried after a backoff; the prompt is never resubmitted and the next member is sent."""
        done=lambda pid:{pid:{'status':{'status_str':'success'},'outputs':{}}}
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'first'},URLError('connection reset'),done('first'),{'prompt_id':'second'},done('second')])
        self.assertEqual(self.studio().history_read_backoff_seconds,server.HISTORY_READ_BACKOFF_SECONDS)  # only the double skips the wait
        s.history_read_backoff_seconds=server.HISTORY_READ_BACKOFF_SECONDS
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{'seed':40},'batch_count':2},enqueue=False)['id']]
        with patch.object(server.time,'sleep') as sleep: s._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual(job['prompt_ids'],['first','second'])
        self.assertEqual([args[0] for args,_ in s.requests].count('/prompt'),1+1)
        errors=job['submissions'][0]['history_read_errors'];self.assertEqual(len(errors),1);self.assertIn('connection reset',errors[0]['error'])
        self.assertNotIn('history_read_errors',job['submissions'][1]);self.assertIn(((server.HISTORY_READ_BACKOFF_SECONDS,),{}),[tuple(c) for c in sleep.call_args_list])

    def test_history_reads_that_keep_failing_end_uncertain_and_leave_the_rest_unsent(self):
        """Only HISTORY_READ_STRIKES consecutive failures (any kind) end observation; nothing is resubmitted and later members stay unsent."""
        self.assertEqual(server.HISTORY_READ_STRIKES,3)
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'first'},URLError('refused'),TimeoutError('timed out'),['not','history']])
        s.history_read_backoff_seconds=server.HISTORY_READ_BACKOFF_SECONDS
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{'seed':40},'batch_count':2},enqueue=False)['id']]
        with patch.object(server.time,'sleep') as sleep: s._run(job)
        self.assertEqual(job['status'],'uncertain');self.assertEqual(job['prompt_ids'],['first'])
        self.assertEqual([args[0] for args,_ in s.requests],['/queue','/prompt','/history/first','/history/first','/history/first'])
        self.assertIn('Resume observation',job['message']);self.assertIn('3 history reads in a row failed',job['message']);self.assertIn('Invalid history response',job['message'])
        self.assertEqual(len(job['submissions'][0]['history_read_errors']),3)
        self.assertEqual([c.args[0] for c in sleep.call_args_list],[server.HISTORY_READ_BACKOFF_SECONDS,2*server.HISTORY_READ_BACKOFF_SECONDS])
        # A success in between resets the count: two failures, a pending poll, two more failures, then the result.
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'p'},URLError('a'),URLError('b'),{},URLError('c'),URLError('d'),{'p':{'status':{'status_str':'success'},'outputs':{}}}])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
        with patch.object(server.time,'sleep'): s._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual(len(job['submissions'][0]['history_read_errors']),4)

    def test_a_slow_comfyui_is_waited_for_longer_than_an_unreachable_one(self):
        """On a busy PC three reads timed out in 51 s just after the picture was finished (23 Dec 2026); only timeouts in a row earn the longer wait."""
        start=[{'queue_running':[],'queue_pending':[]},{'prompt_id':'p'}];done={'p':{'status':{'status_str':'success'},'outputs':{}}}
        slow=[TimeoutError('timed out'),URLError(TimeoutError('timed out'))]*10
        def run(replies):
            s=FakeStudio(self.root,start+replies);s.history_read_backoff_seconds=server.HISTORY_READ_BACKOFF_SECONDS
            job=s.jobs[s.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
            with patch.object(server.time,'sleep') as sleep: s._run(job)
            self.assertEqual([args[0] for args,_ in s.requests].count('/prompt'),1);return job,[c.args[0] for c in sleep.call_args_list]
        job,waits=run(slow[:server.HISTORY_SLOW_STRIKES-1]+[done])
        self.assertEqual(job['status'],'completed');self.assertEqual(max(waits),server.HISTORY_READ_STRIKES*server.HISTORY_READ_BACKOFF_SECONDS)
        job,_=run(slow[:server.HISTORY_SLOW_STRIKES]);self.assertEqual(job['status'],'uncertain');self.assertIn('20 history reads in a row failed',job['message'])
        # A refused connection after slow reads is a ComfyUI that went away; a good read in between starts the count again.
        job,_=run(slow[:4]+[URLError(ConnectionRefusedError('refused'))]);self.assertEqual(job['status'],'uncertain');self.assertIn('5 history reads',job['message'])
        job,_=run([URLError('reset'),{}]+slow[:6]+[done]);self.assertEqual(job['status'],'completed')

    def test_intermittent_history_read_failures_keep_a_bounded_record_and_a_full_count(self):
        """Each good read resets the strike count, so recorded failures are capped per submission while the count stays exact."""
        flaky=[URLError('flaky'),{}]*(server.HISTORY_READ_ERRORS_KEPT+5)
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'p'},*flaky,{'p':{'status':{'status_str':'success'},'outputs':{}}}])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
        with patch.object(server.time,'sleep'),patch.object(server,'HISTORY_QUEUE_CHECK_EVERY',10**6): s._run(job)
        submission=job['submissions'][0];self.assertEqual(job['status'],'completed')
        self.assertEqual(len(submission['history_read_errors']),server.HISTORY_READ_ERRORS_KEPT)
        self.assertEqual(submission['history_read_error_count'],server.HISTORY_READ_ERRORS_KEPT+5)

    def test_a_resumed_submission_seeds_the_error_count_from_its_uncapped_list(self):
        s=FakeStudio(self.root,[URLError('again'),{'legacy':{'status':{'status_str':'success'},'outputs':{}}}])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
        submission={'prompt_id':'legacy','history_read_errors':[{'at':0,'error':'old'}]*30}
        with patch.object(server.time,'sleep'): s._observe_history(job,submission)
        self.assertEqual(submission['history_read_error_count'],31)
        self.assertEqual(len(submission['history_read_errors']),server.HISTORY_READ_ERRORS_KEPT)

    def test_malformed_status_shape_is_a_retryable_read_and_the_batch_continues(self):
        done=lambda pid:{pid:{'status':{'status_str':'success'},'outputs':{}}}
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'first'},{'first':{'status':'oops','outputs':{}}},done('first')])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{'seed':40}},enqueue=False)['id']]
        with patch.object(server.time,'sleep'): s._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual(job['prompt_ids'],['first'])
        self.assertEqual([args[0] for args,_ in s.requests].count('/prompt'),1)
        errors=job['submissions'][0]['history_read_errors'];self.assertEqual(len(errors),1);self.assertIn('Invalid prompt history',errors[0]['error'])

    def test_malformed_outputs_shape_is_a_retryable_read_and_the_batch_continues(self):
        done=lambda pid:{pid:{'status':{'status_str':'success'},'outputs':{}}}
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'first'},{'first':{'status':{'status_str':'success'},'outputs':[]}},done('first')])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{'seed':40}},enqueue=False)['id']]
        with patch.object(server.time,'sleep'): s._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual(job['prompt_ids'],['first'])
        self.assertEqual([args[0] for args,_ in s.requests].count('/prompt'),1)
        errors=job['submissions'][0]['history_read_errors'];self.assertEqual(len(errors),1);self.assertIn('Invalid prompt history',errors[0]['error'])

    def test_later_batch_member_uncertain_keeps_earlier_evidence_and_stops(self):
        s=self.studio(); job=s.jobs[s.create_job({'preset_id':'demo','controls':{'seed':40},'batch_count':2}, enqueue=False)['id']]
        replies=[self._http_response(json.dumps({'queue_running':[],'queue_pending':[]}).encode()),
                 self._http_response(json.dumps({'prompt_id':'first'}).encode()),
                 self._http_response(json.dumps({'first':{'status':{'status_str':'success'},'outputs':{}}}).encode()),
                 self._http_response(json.dumps({'prompt_id':None}).encode())]
        with patch.object(server,'urlopen',side_effect=replies) as request: s._run(job)
        self.assertEqual(job['status'],'uncertain')
        self.assertEqual(job['prompt_ids'],['first'])
        self.assertEqual([submission['prompt_id'] for submission in job['submissions']],['first'])
        self.assertEqual(job['pending_submission']['index'],1)
        self.assertEqual(job['pending_submission']['seed'],41)
        self.assertEqual(request.call_count,4)
    def test_validation_and_companion_bindings(self):
        s=self.studio(); _, graph, _, _, _=s.prepare({"preset_id":"demo","controls":{"width":640,"height":768,"lora":"0.5"}})
        self.assertEqual(graph["1"]["inputs"]["width"],640); self.assertEqual(graph["2"]["inputs"]["width"],640)
        self.assertEqual(graph["1"]["inputs"]["strength_clip"],0.5)
        with self.assertRaisesRegex(server.StudioError,"multiple of 8"): s.prepare({"preset_id":"demo","controls":{"width":641}})
        with self.assertRaisesRegex(server.StudioError,"Unsupported"): s.prepare({"preset_id":"demo","controls":{"negative":"no"}})
    def test_fixed_canvas_presets_enforce_their_grid_and_pixel_ceiling(self):
        # The Qwen atelier recipes now drive an EmptySD3LatentImage, so both dimensions are bound and
        # the /16 grid plus the ~1 MP ceiling are the only guards between the browser and a bad canvas.
        (self.root/"presets/catalog.json").write_text(json.dumps({"presets":[dict(PRESET,dimension_multiple=16,dimension_limits=[64,1536],max_pixels=1024*1024)]}))
        s=self.studio(); _, graph, _, _, _=s.prepare({"preset_id":"demo","controls":{"width":832,"height":1248}})
        self.assertEqual((832,1248),(graph["1"]["inputs"]["width"],graph["1"]["inputs"]["height"]))
        self.assertEqual((832,1248),(graph["2"]["inputs"]["width"],graph["2"]["inputs"]["height"]))
        with self.assertRaisesRegex(server.StudioError,"multiple of 16"): s.prepare({"preset_id":"demo","controls":{"width":840,"height":1248}})
        with self.assertRaisesRegex(server.StudioError,"pixel budget"): s.prepare({"preset_id":"demo","controls":{"width":1536,"height":1536}})
    def test_stale_max_pixels_binding_raises_studio_error(self):
        (self.root/"presets/catalog.json").write_text(json.dumps({"presets":[dict(PRESET,width=["999","width"],max_pixels=1024*1024)]}))
        s=self.studio()
        with self.assertRaisesRegex(server.StudioError,"invalid workflow binding"):
            s.prepare({"preset_id":"demo","controls":{}})
    def test_stale_resolution_choices_binding_raises_studio_error(self):
        (self.root/"presets/catalog.json").write_text(json.dumps({"presets":[dict(PRESET,height=["1","missing_key"],resolution_choices=[[512,512]])]}))
        s=self.studio()
        with self.assertRaisesRegex(server.StudioError,"invalid workflow binding"):
            s.prepare({"preset_id":"demo","controls":{}})
    def test_path_traversal_and_upload_magic(self):
        with self.assertRaises(server.StudioError): server.inside(self.root, self.root/"../outside")
        s=self.studio()
        with self.assertRaises(server.StudioError): s.upload("../x.png","image/png",b"wrong")
        with self.assertRaisesRegex(server.StudioError, "damaged|incomplete"):
            s.upload("broken.png","image/png",b"\x89PNG\r\n\x1a\nbody")
        result=s.upload("../x.png","image/png",png())
        self.assertEqual((result['width'],result['height']),(8,12)); self.assertEqual(len(result['sha256']),64)
        uploads=self.root/"experiments/uploads"; uploads.mkdir(parents=True,exist_ok=True); (uploads/"plain.png").write_bytes(b"x")
        with self.assertRaisesRegex(server.StudioError,"Reference upload is invalid"):
            s.prepare({"preset_id":"demo","controls":{"reference":"../plain.png"}})
        with self.assertRaisesRegex(server.StudioError,"Reference upload is invalid"):
            s.prepare({"preset_id":"demo","controls":{"reference":"plain.png"}})

    def test_anime_masked_repair_preserves_valid_rgba_bytes_and_rejects_invalid_masks(self):
        graph={"4":{"class_type":"LoadImage","inputs":{"image":"authored-mask.png"}}}
        preset={"id":"anime-masked-repair","name":"Masked repair","category":"Test","graph":"workflows/api/masked-repair-api.json","reference":["4","image"],"requires_rgba_mask":True}
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[preset]}))
        (self.root/'workflows/api/masked-repair-api.json').write_text(json.dumps(graph))
        s=self.studio(); source=rgba_png(); upload=s.upload('hand-mask.png','image/png',source)
        for path in (self.root/'experiments/uploads'/upload['file'], self.root/'fake-comfy/input'/upload['file']):
            self.assertEqual(path.read_bytes(),source)
            with Image.open(path) as decoded:
                self.assertEqual(decoded.mode,'RGBA')
                self.assertEqual(decoded.getpixel((3,4)),(40,80,120,0))
        _,bound,_,_,_=s.prepare({'preset_id':'anime-masked-repair','controls':{'reference':upload['file']}})
        self.assertEqual(bound['4']['inputs']['image'],upload['file'])
        opaque=s.upload('opaque.png','image/png',rgba_png(transparent=False))['file']
        rgb=s.upload('rgb.png','image/png',png())['file']
        unaligned=s.upload('unaligned.png','image/png',rgba_png(height=12))['file']
        jpeg=io.BytesIO(); Image.new('RGB',(8,8),'purple').save(jpeg,'JPEG')
        jpg=s.upload('masked.jpg','image/jpeg',jpeg.getvalue())['file']
        webp=io.BytesIO(); Image.new('RGB',(8,8),'purple').save(webp,'WEBP')
        webp_file=s.upload('masked.webp','image/webp',webp.getvalue())['file']
        for file, message in ((None,'RGBA PNG upload'),(opaque,'transparent repair region'),(rgb,'RGBA PNG'),(unaligned,'divisible by 8'),(jpg,'RGBA PNG'),(webp_file,'RGBA PNG')):
            with self.subTest(file=file), self.assertRaisesRegex(server.StudioError,message):
                s.create_job({'preset_id':'anime-masked-repair','controls':{} if file is None else {'reference':file}})
        self.assertEqual(s.jobs,{})
        self.assertTrue(s.queue.empty())

    def test_rgba_mask_guard_follows_the_preset_flag_not_a_hardcoded_id(self):
        """`sdxl-inpaint-fix` inherits the masked-repair refusals through `requires_rgba_mask`."""
        graph={"4":{"class_type":"LoadImage","inputs":{"image":"lantern-reference.png"}}}
        preset={"id":"sdxl-inpaint-fix","name":"WAI Fooocus inpaint repair","category":"Anime quality","graph":"workflows/api/inpaint-fix-api.json","reference":["4","image"],"requires_rgba_mask":True}
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[preset,PRESET]}))
        (self.root/'workflows/api/inpaint-fix-api.json').write_text(json.dumps(graph))
        s=self.studio(); masked=s.upload('hand-mask.png','image/png',rgba_png())['file']
        _,bound,_,_,_=s.prepare({'preset_id':'sdxl-inpaint-fix','controls':{'reference':masked}})
        self.assertEqual(bound['4']['inputs']['image'],masked)
        opaque=s.upload('opaque.png','image/png',rgba_png(transparent=False))['file']
        rgb=s.upload('rgb.png','image/png',png())['file']
        unaligned=s.upload('unaligned.png','image/png',rgba_png(height=12))['file']
        jpeg=io.BytesIO(); Image.new('RGB',(8,8),'purple').save(jpeg,'JPEG')
        jpg=s.upload('flat.jpg','image/jpeg',jpeg.getvalue())['file']
        webp=io.BytesIO(); Image.new('RGB',(8,8),'purple').save(webp,'WEBP')
        webp_file=s.upload('flat.webp','image/webp',webp.getvalue())['file']
        cases=((None,'WAI Fooocus inpaint repair requires a real RGBA PNG upload; the authored example cannot be queued'),
               (opaque,'transparent repair region'),(rgb,'RGBA PNG'),(unaligned,'divisible by 8'),(jpg,'RGBA PNG'),(webp_file,'RGBA PNG'))
        for file, message in cases:
            with self.subTest(file=file), self.assertRaisesRegex(server.StudioError,message):
                s.create_job({'preset_id':'sdxl-inpaint-fix','controls':{} if file is None else {'reference':file}})
        self.assertEqual(s.jobs,{}); self.assertTrue(s.queue.empty())
        # A preset without the flag keeps the ordinary upload contract: opaque RGB is fine.
        _,plain,_,_,_=s.prepare({'preset_id':'demo','controls':{'reference':rgb}})
        self.assertEqual(plain['1']['inputs']['reference'],rgb)

    def test_inpaint_head_and_patch_are_declared_requirements_that_block_readiness(self):
        """The Fooocus files are not `_name` inputs, so `model_files` is what makes them visible."""
        graph={"5":{"class_type":"INPAINT_LoadFooocusInpaint","inputs":{"head":"fooocus_inpaint_head.pth","patch":"inpaint_v26.fooocus.patch"}}}
        preset={"id":"sdxl-inpaint-fix","name":"WAI Fooocus inpaint repair","category":"Anime quality","graph":"workflows/api/inpaint-fix-api.json",
                "model_files":["inpaint/fooocus_inpaint_head.pth","inpaint/inpaint_v26.fooocus.patch"]}
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[preset]}))
        (self.root/'workflows/api/inpaint-fix-api.json').write_text(json.dumps(graph))
        installed=self.root/'fake-comfy/models/inpaint'; installed.mkdir(parents=True)
        (installed/'fooocus_inpaint_head.pth').write_bytes(b'head')
        s=self.studio(); found={r['file']:r for r in s.inspect_preset('sdxl-inpaint-fix')['requirements']}
        # The .pth is reported under inpaint/, never under the "models" default it never lived at.
        self.assertNotIn('models/fooocus_inpaint_head.pth',found)
        self.assertEqual(sorted(found),['inpaint/fooocus_inpaint_head.pth','inpaint/inpaint_v26.fooocus.patch'])
        self.assertTrue(found['inpaint/fooocus_inpaint_head.pth']['present'])
        self.assertFalse(found['inpaint/inpaint_v26.fooocus.patch']['present'])
        with patch.object(server.Studio,'node_info',lambda *a,**k:{}), patch.object(server.Studio,'validate_graph',lambda *a:None):
            with self.assertRaisesRegex(server.StudioError,r'Required model is unavailable: inpaint/inpaint_v26\.fooocus\.patch'):
                s.production_preflight(preset,graph)
        (installed/'inpaint_v26.fooocus.patch').write_bytes(b'patch')
        restored={r['file']:r['present'] for r in s.inspect_preset('sdxl-inpaint-fix')['requirements']}
        self.assertEqual(restored,{'inpaint/fooocus_inpaint_head.pth':True,'inpaint/inpaint_v26.fooocus.patch':True})

    def test_imported_image_survives_restart_without_generation(self):
        s=self.studio();result=s.import_image('frame.png','image/png',png())
        self.assertEqual(s.queue.qsize(),0)
        self.assertEqual(s.assets.file(result['asset']['id']).read_bytes(),png())
        restored=self.studio()
        self.assertEqual(restored.assets.get(result['asset']['id'])['sha256'],result['asset']['sha256'])
        self.assertFalse(restored.jobs[result['job']['id']]['prompt_ids'])

    def test_loopback_host_and_origin_are_required_for_mutation(self):
        handler=server.Handler.__new__(server.Handler)
        handler.headers={"Host":"127.0.0.1:8191","Origin":"http://127.0.0.1:8191"}
        self.assertTrue(handler._safe_mutation())
        handler.headers={"Host":"localhost:8191","Origin":"https://localhost:8191"}
        self.assertFalse(handler._safe_mutation())
        handler.headers={"Host":"evil.example:8191","Origin":"http://evil.example:8191"}
        self.assertFalse(handler._safe_host())

    def test_create_server_gives_the_studio_its_bound_port(self):
        """Codex P2 on #1585: a preview built with create_server(port=N) is on N, so its recovery stays off by default."""
        class Bound:
            def __init__(self, address, handler): self.handler=handler
            def server_close(self): pass
        with tempfile.TemporaryDirectory() as tmp:
            http=server.create_server(tmp, port=8292, http_server=Bound)
            self.assertEqual(http.handler.studio.port, 8292); self.assertFalse(http.handler.studio.runtime_recovery.autostart)

    def test_create_server_gives_studio_subclasses_the_actual_bound_port(self):
        class PreviewStudio(server.Studio):pass
        class Bound:
            def __init__(self,address,handler):self.handler=handler;self.server_port=8292
            def server_close(self):pass
        (self.root/'config/local.json').write_text(json.dumps({'comfy_root':str(self.root/'fake-comfy'),'runtime_auto_recover':True}))
        for factory in (server.Studio,PreviewStudio):
            with self.subTest(factory=factory.__name__):
                http=server.create_server(self.root,port=0,http_server=Bound,studio_factory=factory)
                studio=http.handler.studio
                self.assertEqual(studio.port,8292);self.assertFalse(studio.runtime_recovery.autostart)
                self.assertFalse(hasattr(studio.runtime_recovery,'thread'))

    def test_create_server_keeps_one_argument_custom_factories(self):
        class Bound:
            def __init__(self,address,handler):self.handler=handler;self.server_port=8292
            def server_close(self):pass
        created=types.SimpleNamespace(root=self.root)
        http=server.create_server(self.root,port=0,http_server=Bound,studio_factory=lambda root:created)
        self.assertIs(http.handler.studio,created)

    def test_server_close_keeps_the_injected_shortlist_facade_read_only(self):
        from test_recipe_shortlist import make_studio
        class Bound(server.StudioHTTPServer):
            def __init__(self,address,handler):self.handler=handler;self.server_port=8292
        created=make_studio(self.root)
        http=server.create_server(self.root,port=0,http_server=Bound,studio_factory=lambda root:created)
        with patch.object(server.ThreadingHTTPServer,'server_close') as base_close:
            http.server_close()
        base_close.assert_called_once()
        self.assertEqual(created.calls,[])

    def test_server_close_uses_the_finisher_registered_at_creation(self):
        class Bound(server.StudioHTTPServer):
            def __init__(self,address,handler):self.handler=handler;self.server_port=8292
        created=self.studio(); owner=created.parallax_finisher
        self.addCleanup(owner.close)
        http=server.create_server(self.root,port=0,http_server=Bound,studio_factory=lambda root:created)
        replacement=server.parallax.Finisher(created); self.addCleanup(replacement.close)
        created.parallax_finisher=replacement
        with patch.object(server.ThreadingHTTPServer,'server_close') as base_close:
            http.server_close()
        base_close.assert_called_once()
        self.assertTrue(owner.closed,'the HTTP server must close the actual owner it registered')
        self.assertFalse(replacement.closed,'shutdown must not discover a replacement execution owner')

    def test_preview_port_moves_the_host_and_origin_guard(self):
        handler=server.Handler.__new__(server.Handler)
        with patch.object(server,"PORT",8291):
            handler.headers={"Host":"127.0.0.1:8291","Origin":"http://127.0.0.1:8291"}
            self.assertTrue(handler._safe_mutation())
            handler.headers={"Host":"127.0.0.1:8191","Origin":"http://127.0.0.1:8191"}
            self.assertFalse(handler._safe_host())
            handler.headers={"Host":"evil.example:8291","Origin":"http://evil.example:8291"}
            self.assertFalse(handler._safe_host());self.assertFalse(handler._safe_mutation())

    def test_foreign_origin_post_drains_declared_body_before_refusal(self):
        body=b"a"*(32*1024)
        handler=server.Handler.__new__(server.Handler)
        handler.headers={"Host":"127.0.0.1:8191","Origin":"http://evil.example","Content-Length":str(len(body)),"Content-Type":"application/json"}
        handler.path="/api/estimate";handler.rfile=io.BytesIO(body);handler.close_connection=False
        sent=[];handler._json=lambda status,obj:sent.append((status,obj))
        handler.do_POST()
        self.assertEqual(sent,[(403,{"error":"Local same-origin request required"})])
        self.assertEqual(handler.rfile.read(),b"")

    def test_same_origin_unknown_route_drains_body_before_404(self):
        body=b"a"*(32*1024)
        handler=server.Handler.__new__(server.Handler)
        handler.headers={"Host":"127.0.0.1:8191","Origin":"http://127.0.0.1:8191","Content-Length":str(len(body)),"Content-Type":"application/json"}
        handler.path="/api/no-such-route";handler.rfile=io.BytesIO(body);handler.close_connection=False
        sent=[];handler._json=lambda status,obj:sent.append((status,obj))
        handler.do_POST()
        self.assertEqual(sent,[(404,{"error":"Not found"})])
        self.assertEqual(handler.rfile.read(),b"")

    def test_unknown_production_route_does_not_drain_a_body_it_already_read(self):
        # The production branch reads the JSON body before matching its sub-route; draining again would wait
        # for bytes that already arrived and then drop the keep-alive connection.
        body=b"{}"
        handler=server.Handler.__new__(server.Handler)
        handler.headers={"Host":"127.0.0.1:8191","Origin":"http://127.0.0.1:8191","Content-Length":str(len(body)),"Content-Type":"application/json"}
        handler.path="/api/production/plan-1/bogus";handler.rfile=io.BytesIO(body);handler.close_connection=False
        sent=[];handler._json=lambda status,obj:sent.append((status,obj))
        with patch.object(server,"drain_for_reset",side_effect=AssertionError("drained twice")):handler.do_POST()
        self.assertEqual(sent,[(404,{"error":"Not found"})]);self.assertFalse(handler.close_connection)

    def test_estimate_wrong_content_type_drains_body_before_400(self):
        body=b"b"*(32*1024)
        handler=server.Handler.__new__(server.Handler)
        handler.studio=types.SimpleNamespace(estimate=lambda body:{})
        handler.headers={"Host":"127.0.0.1:8191","Origin":"http://127.0.0.1:8191","Content-Length":str(len(body)),"Content-Type":"text/plain"}
        handler.path="/api/estimate";handler.rfile=io.BytesIO(body);handler.close_connection=False
        sent=[];handler._json=lambda status,obj:sent.append((status,obj))
        handler.do_POST()
        self.assertEqual(len(sent),1);self.assertEqual(sent[0][0],400)
        self.assertIn("application/json required",sent[0][1].get("error",""))
        self.assertEqual(handler.rfile.read(),b"")

    def test_foreign_origin_post_drains_declared_length_but_closes_ambiguous_framing(self):
        body=b"bad"
        handler=server.Handler.__new__(server.Handler)
        handler.headers={"Host":"127.0.0.1:8191","Origin":"http://evil.example",
                         "Transfer-Encoding":"identity","Content-Length":str(len(body))}
        handler.path="/api/estimate";handler.rfile=io.BytesIO(body);handler.close_connection=False
        sent=[];handler._json=lambda status,obj:sent.append((status,obj))
        handler.do_POST()
        self.assertEqual(sent,[(403,{"error":"Local same-origin request required"})])
        self.assertEqual(handler.rfile.read(),b"")
        self.assertTrue(handler.close_connection)

    def test_foreign_origin_post_closes_without_one_safe_declared_length(self):
        cases=(({},b""),( {"Content-Length":"not-a-length"},b"x"),
               ({"Content-Length":str(1024*1024+1)},b""),({"Content-Length":"2"},b"x"))
        for framing,body in cases:
            with self.subTest(framing=framing):
                handler=server.Handler.__new__(server.Handler)
                handler.headers={"Host":"127.0.0.1:8191","Origin":"http://evil.example",**framing}
                handler.path="/api/estimate";handler.rfile=io.BytesIO(body);handler.close_connection=False
                sent=[];handler._json=lambda status,obj:sent.append((status,obj))
                handler.do_POST()
                self.assertEqual(sent,[(403,{"error":"Local same-origin request required"})])
                self.assertTrue(handler.close_connection)

    def test_refused_body_without_parsed_headers_closes_connection(self):
        handler=server.Handler.__new__(server.Handler)
        handler.rfile=io.BytesIO(b"");handler.close_connection=False
        handler._drain_refused_body()
        self.assertTrue(handler.close_connection)

    def test_malformed_setup_and_export_bodies_are_400_not_500(self):
        studio=self.studio();sent=[]
        for path,body in (('/api/setups',[]),
                          ('/api/setups','named-setup'),
                          ('/api/setups',{'id':123,'name':'Bad id','recipe':{'preset':'test'}}),
                          ('/api/production-export',{'kind':'atlas','ids':[{'a':1}]}),
                          ('/api/production-export',{'kind':'atlas','ids':[1]})):
            with self.subTest(path=path,body=repr(body)):
                handler=server.Handler.__new__(server.Handler);handler.studio=studio;handler.path=path
                handler._safe_mutation=lambda:True;handler._body_json=lambda *a,body=body:body
                sent.clear();handler._json=lambda status,obj:sent.append((status,obj))
                handler.do_POST()
                self.assertEqual(sent[0][0],400,sent)
        self.assertEqual(studio.assets.setups(),[])

    def test_character_card_invalid_actions_write_structured_http_refusals(self):
        studio=self.studio()
        cases=[({},400,'Unknown card action','invalid_asset_command')]
        cases += [({'action':action},400,'Unknown card action','invalid_asset_command') for action in ([],{},None,True,False,0,1,1.5,'','explode')]
        cases += [({'action':'create'},400,'This route saves characters; the card kind must be character','invalid_asset_command'),
                  ({'action':'edit','id':'missing'},404,'Card not found','card_not_found')]
        for payload,status,error,code in cases:
            with self.subTest(payload=payload):
                body=json.dumps(payload).encode()
                handler=server.Handler.__new__(server.Handler);handler.studio=studio;handler.path='/api/characters'
                handler._safe_mutation=lambda:True;handler.request_version='HTTP/1.1';handler.requestline='POST /api/characters HTTP/1.1'
                handler.headers={'Content-Type':'application/json','Content-Length':str(len(body))}
                handler.rfile=io.BytesIO(body);handler.wfile=io.BytesIO()
                handler.do_POST()
                headers,raw=handler.wfile.getvalue().split(b'\r\n\r\n',1)
                self.assertTrue(headers.startswith(('%s %s '%(handler.protocol_version,status)).encode()),headers)
                self.assertIn(b'Content-Type: application/json',headers)
                self.assertEqual(json.loads(raw),{'error':error,'code':code})
        self.assertEqual(studio.assets.cards('character'),[]);self.assertEqual(studio.jobs,{})

    def test_every_json_route_answers_a_non_object_body_with_4xx(self):
        # Valid JSON that is not an object once escaped do_POST as AttributeError/TypeError: no response, a dropped connection.
        studio=self.studio();sent=[];project='a'*32
        # /api/estimate is advisory and answers 200 {available: false}; every other route refuses.
        routes=('/api/gpu-lease','/api/gpu-lease/release','/api/jobs','/api/backends/switch','/api/backends/resolve-switch','/api/articulated','/api/preview',
                '/api/av','/api/voice-baseline','/api/av/'+project,'/api/production','/api/production/campaigns','/api/production-export',
                '/api/experiments/plan','/api/production/%s/stop'%project,'/api/production/%s/extend-time'%project,'/api/production/%s/review'%project,'/api/production/%s/put-away'%project,
                '/api/references/check','/api/assets/update','/api/collections','/api/setups','/api/assets/reference','/api/assets/export',
                '/api/recipe-check','/api/folders/open','/api/models/install','/api/workflow-inspect','/api/jobs/missing/resume',
                '/api/jobs/missing/observe-known','/api/jobs/missing/dispose-mixed','/api/jobs/missing/abandon','/api/jobs/missing/stop-tracking',
                '/api/jobs/missing/put-away','/api/jobs/missing/cancel','/api/pose/render')
        for path in routes:
            for body in ([],'text',3,None,True):
                with self.subTest(path=path,body=repr(body)):
                    handler=server.Handler.__new__(server.Handler);handler.studio=studio;handler.path=path
                    handler._safe_mutation=lambda:True;handler._body_json=lambda *a,body=body:body
                    sent.clear();handler._json=lambda status,obj:sent.append((status,obj))
                    handler.do_POST()
                    self.assertTrue(sent and 400<=sent[0][0]<500,sent)
        self.assertEqual(studio.assets.setups(),[]);self.assertEqual(studio.jobs,{})

    def test_explicit_backend_resolution_route_only_settles_the_acknowledged_record(self):
        studio=self.studio();manager=studio.backends
        saved={'active':'primary','operation':{'id':'legacy-switch','target':'hidream','status':'running','pid':321,'log_directory':'retained'}}
        manager.state_path.parent.mkdir(parents=True,exist_ok=True)
        manager.state_path.write_text(json.dumps(saved))
        command={'expected_sha256':hashlib.sha256(manager.state_path.read_bytes()).hexdigest(),
                 'acknowledge_studios_closed':True,'acknowledge_runtimes_inspected':True}
        handler=server.Handler.__new__(server.Handler);handler.studio=studio;handler.path='/api/backends/resolve-switch'
        handler._safe_mutation=lambda:True;handler._body_json=lambda:command
        sent=[];handler._json=lambda status,obj:sent.append((status,obj))
        with patch.object(manager,'request',side_effect=URLError('inert offline')),patch.object(manager,'switch') as switch, \
             patch.object(manager,'launch_recovery') as launch,patch('backends.subprocess.Popen') as process:
            handler.do_POST()
        self.assertEqual(sent[0][0],200,sent)
        self.assertFalse(sent[0][1]['shared_state']['resolvable'])
        landed=json.loads(manager.state_path.read_text())
        self.assertEqual(landed['active'],'primary');self.assertEqual(landed['operation']['status'],'interrupted')
        self.assertEqual(landed['operation']['pid'],321);self.assertEqual(landed['operation']['log_directory'],'retained')
        self.assertEqual(landed['operation']['resolution']['expected_sha256'],command['expected_sha256'])
        switch.assert_not_called();launch.assert_not_called();process.assert_not_called();self.assertEqual(studio.jobs,{})

    def test_export_ids_that_cannot_be_hashed_are_400(self):
        studio=self.studio();sent=[]
        for body in ({'ids':[{}]},{'ids':[[1]]}):
            with self.subTest(body=repr(body)):
                handler=server.Handler.__new__(server.Handler);handler.studio=studio;handler.path='/api/assets/export'
                handler._safe_mutation=lambda:True;handler._body_json=lambda *a,body=body:body
                sent.clear();handler._json=lambda status,obj:sent.append((status,obj))
                handler.do_POST()
                self.assertEqual(sent[0][0],400,sent)

    def test_export_archive_bytes_match_manifest(self):
        s=self.studio()
        assets=[s.import_image(name,'image/png',body)['asset'] for name,body in (('plain.png',png()),('alpha.png',rgba_png()))]
        result=s.export_assets({'ids':[a['id'] for a in assets]})
        directory=s.assets.root/'exports'
        with server.zipfile.ZipFile(directory/(result['id']+'.zip')) as archive:
            manifest=json.loads(archive.read('manifest.json'))
            self.assertEqual(manifest['assets'],assets);self.assertEqual(result['count'],2)
            for asset in manifest['assets']:
                raw=archive.read('assets/'+asset['id']+s.assets.file(asset['id']).suffix)
                self.assertEqual(hashlib.sha256(raw).hexdigest(),asset['sha256']);self.assertEqual(len(raw),asset['bytes'])
                self.assertEqual(json.loads(archive.read('recipes/'+asset['id']+'.json')),s.export_recipe(s.jobs[asset['job_id']]))
        self.assertEqual(list(directory.glob('*.part')),[])

    def test_export_rejects_bytes_changed_during_zip_ingestion(self):
        s=self.studio();asset=s.import_image('source.png','image/png',png())['asset']
        source=s.assets.file(asset['id']);original=source.read_bytes();written=[]
        write=server.zipfile.ZipFile.write
        def changed_write(archive,filename,arcname=None,*args,**kwargs):
            self.assertEqual(Path(filename),source)
            source.write_bytes(b'changed'+original[7:])
            try:
                write(archive,filename,arcname,*args,**kwargs)
                written.append(hashlib.sha256(source.read_bytes()).hexdigest())
            finally:source.write_bytes(original)
        with patch.object(server.zipfile.ZipFile,'write',changed_write):
            with self.assertRaisesRegex(server.StudioError,'changed.*export stopped'):
                s.export_assets({'ids':[asset['id']]})
        self.assertEqual(len(written),1);self.assertNotEqual(written[0],asset['sha256'])
        self.assertEqual(source.read_bytes(),original)
        self.assertEqual(list((s.assets.root/'exports').iterdir()),[])

    def test_export_with_trashed_asset_returns_code_and_ids(self):
        import uuid
        s=self.studio()
        clean=s.import_image('clean.png','image/png',png())['asset']
        dirty=s.import_image('dirty.png','image/png',png())['asset']
        rev={i:s.assets.get(i)['metadata_revision'] for i in (clean['id'],dirty['id'])}
        s.assets.update({'ids':[dirty['id']],'action':'trash','request_id':uuid.uuid4().hex,'expected_revisions':{dirty['id']:rev[dirty['id']]}})
        with self.assertRaises(server.StudioError) as ctx:
            s.export_assets({'ids':[clean['id'],dirty['id']]})
        self.assertEqual(ctx.exception.code,'export_has_trashed')
        self.assertEqual(ctx.exception.details.get('trashed_ids'),[dirty['id']])
        self.assertIn('1 selected asset',str(ctx.exception))
        handler=server.Handler.__new__(server.Handler);handler.studio=s;handler.path='/api/assets/export'
        handler._safe_mutation=lambda:True;handler._body_json=lambda *a,**k:{'ids':[clean['id'],dirty['id']]}
        sent=[];handler._json=lambda status,obj:sent.append((status,obj));handler.do_POST()
        self.assertEqual(sent[0][0],400,sent);self.assertEqual(sent[0][1].get('code'),'export_has_trashed',sent)
        self.assertEqual(sent[0][1].get('trashed_ids'),[dirty['id']],sent)
        self.assertEqual(s.export_assets({'ids':[clean['id']]})['count'],1)

    def test_malformed_edit_campaign_bodies_are_400_not_500(self):
        from scripts import character_edit_campaign as campaigns
        studio=self.studio();sent=[];good=campaigns.create('owner',3,campaign_id='3'*32)
        for body in ([],'campaign',[['campaign',good]],{'campaign':[good]},{'campaign':dict(good,campaign_id={'a':1})},
                     {'campaign':dict(good,max_generation_attempts=[3])},{'campaign':dict(good,campaign_sha256=['x'])}):
            with self.subTest(body=repr(body)[:120]):
                handler=server.Handler.__new__(server.Handler);handler.studio=studio;handler.path='/api/production/campaigns'
                handler._safe_mutation=lambda:True;handler._body_json=lambda *a,body=body:body
                sent.clear();handler._json=lambda status,obj:sent.append((status,obj))
                handler.do_POST()
                self.assertEqual(sent[0][0],400,sent)
        with studio.production.connect() as db:self.assertIsNone(db.execute('SELECT 1 FROM character_edit_campaigns').fetchone())

    def test_numbers_reject_bool_nan_and_fractional_integers(self):
        for bad in (True, float("nan"), float("inf"), 1.5, "3.2"):
            with self.assertRaises(server.StudioError): server.number(bad, "seed", 0, 99, integer=True)
        self.assertEqual(server.number("4.0", "seed", 0, 99, integer=True), 4)
        self.assertEqual(server.number("9223372036854775806", "seed", 0, 2**63-1, True), 9223372036854775806)
    def test_job_persistence_and_restart_marks_uncertain(self):
        s=self.studio(); job=s.create_job({"preset_id":"demo","controls":{}}); live=s.jobs[job["id"]]; live["status"]="running"; s._save(live)
        recovered=self.studio().jobs[job["id"]]
        self.assertEqual(recovered["status"],"uncertain"); self.assertIn("not resubmitted",recovered["message"])

    def unreadable_run_record(self, filename, corrupt=b'{broken'):
        studio,bad=self.uncertain_known_job(FakeStudio(self.root,[]))
        good=studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)
        directory=studio.runs/bad['id'];(directory/filename).write_bytes(corrupt)
        before={p.name:p.read_bytes() for p in directory.iterdir() if p.is_file()}
        restored=FakeStudio(self.root,[])
        self.assertIn(bad['id'],restored.jobs)
        job=restored.jobs[bad['id']];public=restored.public(job)
        self.assertEqual(public['status'],'uncertain');self.assertNotIn('graph',job)
        self.assertFalse(public['prompt_ids']);self.assertEqual(public['submissions'],[])
        self.assertEqual(public['run_path'],str(directory))
        self.assertIn('The run record could not be read ('+filename+': ',public['message'])
        self.assertIn('Nothing was resubmitted.',public['message']);self.assertIn('Inspect experiments/runs/'+bad['id']+'/ before deleting it.',public['message'])
        # A readable state.json still tells the owner which ComfyUI prompts are known; a broken one cannot.
        self.assertEqual('Known ComfyUI prompt IDs: '+', '.join(bad['prompt_ids']) in public['message'],filename=='workflow.json')
        for key in ('never_submitted','can_stop_tracking','can_resume_tracking','can_abandon','can_put_away','can_cancel'):
            self.assertFalse(public[key],key)
        self.assertFalse(server.submission_evidence.never_submitted(job))
        self.assertEqual(restored.jobs[good['id']]['graph'],GRAPH)
        self.assertEqual(restored.jobs[good['id']]['status'],'not_submitted')
        self.assertEqual({p.name:p.read_bytes() for p in directory.iterdir() if p.is_file()},before)
        for command in (lambda:restored.resume_job(bad['id']),lambda:restored.stop_tracking(bad['id'],'Keep the evidence'),
                        lambda:restored.abandon_job(bad['id'],'Missing evidence',True),lambda:restored.put_away_job(bad['id'],True),
                        lambda:restored.cancel_job(bad['id']),lambda:restored._save(job),lambda:restored.export_recipe(job)):
            with self.assertRaises(server.StudioError):command()
            self.assertEqual({p.name:p.read_bytes() for p in directory.iterdir() if p.is_file()},before)
            self.assertEqual(restored.queue.qsize(),0);self.assertEqual(restored.requests,[])
            self.assertEqual(job['status'],'uncertain')
        self.assertIn(bad['id'],FakeStudio(self.root,[]).jobs)

    def test_unreadable_state_stays_visible_without_recovery_or_writes(self):
        self.unreadable_run_record('state.json')

    def test_unreadable_workflow_stays_visible_without_recovery_or_writes(self):
        self.unreadable_run_record('workflow.json')

    def test_unreadable_workflow_with_odd_prompt_ids_does_not_break_loading(self):
        studio,bad=self.uncertain_known_job(FakeStudio(self.root,[]));directory=studio.runs/bad['id']
        state=json.loads((directory/'state.json').read_text(encoding='utf-8'));state['prompt_ids']=5
        (directory/'state.json').write_text(json.dumps(state),encoding='utf-8');(directory/'workflow.json').write_bytes(b'{broken')
        job=FakeStudio(self.root,[]).jobs[bad['id']];self.assertIn('workflow.json',job['record_error']);self.assertNotIn('Known ComfyUI prompt IDs',job['message'])

    def test_unreadable_run_encoding_and_non_object_records_stay_visible(self):
        for filename in ('state.json','workflow.json'):
            for corrupt in (b'\xff',b'[]'):
                with self.subTest(filename=filename,corrupt=corrupt):self.unreadable_run_record(filename,corrupt)

    def uncertain_known_job(self, studio=None):
        studio=studio or self.studio()
        job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}})['id']]
        job.update(status='uncertain',message='Known prompt observation was interrupted.',prompt_ids=['known-prompt'],
                   submissions=[{'index':0,'prompt_id':'known-prompt','seed':1,'graph':GRAPH,'status':'observing'}],
                   started_at=10.0,outputs=[{'filename':'retained.png','subfolder':'Studio','type':'output','prompt_id':'known-prompt'}])
        studio._save(job)
        return studio,job

    def test_resume_and_stop_tracking_reject_extra_path_segments(self):
        for action,method,status in (('resume','resume_job',202),('stop-tracking','stop_tracking',200)):
            with self.subTest(action=action):
                studio,job=self.uncertain_known_job();before=json.dumps(job,sort_keys=True);queued=studio.queue.qsize()
                handler=server.Handler.__new__(server.Handler);handler.studio=studio
                handler._safe_mutation=lambda:True;handler._body_json=lambda *a:{'reason':'Stop observing this prompt'}
                sent=[];handler._json=lambda status,obj:sent.append((status,obj))
                with patch.object(studio,method,wraps=getattr(studio,method)) as command:
                    for extra in ('/x','/x/y','/'):
                        handler.path='/api/jobs/'+job['id']+extra+'/'+action;sent.clear();handler.do_POST()
                        self.assertEqual(sent[0][0],400,sent);command.assert_not_called()
                        self.assertEqual(json.dumps(job,sort_keys=True),before);self.assertEqual(studio.queue.qsize(),queued)
                    handler.path='/api/jobs/'+job['id']+'/'+action;sent.clear();handler.do_POST()
                    self.assertEqual(sent[0][0],status,sent);command.assert_called_once()

    def test_stop_tracking_persists_only_disposition_and_is_idempotent(self):
        studio,job=self.uncertain_known_job();directory=studio.runs/job['id']
        recipe=(directory/'recipe.json').read_bytes();workflow=(directory/'workflow.json').read_bytes();before=dict(job)
        queued=studio.queue.qsize()
        with patch.object(server.time,'time',return_value=123.5):public=studio.stop_tracking(job['id'],'  VAE load ended unexpectedly  ')
        self.assertEqual({k:public['tracking_disposition'][k] for k in ('status','reason','recorded_at')},{'status':'stopped','reason':'VAE load ended unexpectedly','recorded_at':123.5})
        self.assertRegex(public['tracking_disposition']['event_id'],r'^[0-9a-f]{32}$')
        self.assertFalse(public['can_stop_tracking']);self.assertEqual(job['status'],'uncertain');self.assertEqual(job['message'],before['message'])
        self.assertEqual(job['prompt_ids'],before['prompt_ids']);self.assertEqual(job['submissions'],before['submissions']);self.assertEqual(job['outputs'],before['outputs'])
        self.assertEqual((directory/'recipe.json').read_bytes(),recipe);self.assertEqual((directory/'workflow.json').read_bytes(),workflow)
        self.assertEqual(studio.queue.qsize(),queued);self.assertEqual(getattr(studio,'requests',[]),[])
        repeated=studio.stop_tracking(job['id'],'VAE load ended unexpectedly')
        self.assertEqual(repeated['tracking_disposition']['recorded_at'],123.5)
        with self.assertRaisesRegex(server.StudioError,'different reason'):studio.stop_tracking(job['id'],'Try again')
        restored=self.studio().jobs[job['id']]
        self.assertEqual(restored['status'],'uncertain');self.assertEqual(restored['tracking_disposition'],public['tracking_disposition'])
        self.assertEqual(restored['prompt_ids'],before['prompt_ids']);self.assertEqual(restored['submissions'],before['submissions'])

    def test_stop_tracking_rejects_invalid_or_unresolved_submission_state_without_mutating_memory(self):
        matrices=[
            ('blank',''),('oversize','x'*1001),('not text',True),
            ('not uncertain',None),('pending',None),('missing prompt',None),('mismatched prompt',None),('completed prompt',None),
        ]
        for name,reason in matrices:
            with self.subTest(name=name):
                studio,job=self.uncertain_known_job();before=json.dumps(job,sort_keys=True);state=(studio.runs/job['id']/'state.json').read_bytes()
                if name=='not uncertain':job['status']='completed'
                if name=='pending':job['pending_submission']={'index':0}
                if name=='missing prompt':job['prompt_ids']=[]
                if name=='mismatched prompt':job['submissions'][0]['prompt_id']='other'
                if name=='completed prompt':job['submissions'][0]['status']='completed'
                if name in ('not uncertain','pending','missing prompt','mismatched prompt','completed prompt'):before=json.dumps(job,sort_keys=True);studio._save(job);state=(studio.runs/job['id']/'state.json').read_bytes()
                with self.assertRaises(server.StudioError):studio.stop_tracking(job['id'],reason if reason is not None else 'Retain this uncertainty')
                self.assertEqual(json.dumps(job,sort_keys=True),before);self.assertEqual((studio.runs/job['id']/'state.json').read_bytes(),state)
        studio,job=self.uncertain_known_job()
        with patch.object(studio,'_write_observation_state',side_effect=OSError('disk full')):
            with self.assertRaisesRegex(OSError,'disk full'):studio.stop_tracking(job['id'],'No durable write')
        self.assertNotIn('tracking_disposition',job)

    def test_stopped_tracking_requires_explicit_observation_resume_and_retains_stop_history(self):
        studio,job=self.uncertain_known_job(FakeStudio(self.root,[]));studio.stop_tracking(job['id'],'Operator retained the uncertain prompt')
        studio._resume(job);self.assertEqual(getattr(studio,'requests',[]),[]);self.assertEqual(job['status'],'uncertain')
        queued=studio.resume_job(job['id']);self.assertEqual(queued['status'],'queued');self.assertEqual(queued['tracking_disposition']['status'],'resumed')
        self.assertEqual([event['status'] for event in queued['tracking_disposition']['history']],['stopped','resumed'])
        studio.replies=iter([{'known-prompt':{'status':{'status_str':'success'},'outputs':{}}}]);studio._resume(job)
        self.assertEqual(job['status'],'completed');self.assertEqual(sum(args[0]=='/prompt' for args,_ in studio.requests),0)
        repeated,again=self.uncertain_known_job();repeated.stop_tracking(again['id'],'First stop')
        repeated.resume_job(again['id']);again['status']='uncertain';repeated._save(again)
        repeated.stop_tracking(again['id'],'Second stop')
        self.assertEqual([event['status'] for event in again['tracking_disposition']['history']],['stopped','resumed','stopped'])
        repeated.resume_job(again['id']);self.assertEqual([event['status'] for event in again['tracking_disposition']['history']],['stopped','resumed','stopped','resumed'])
        second,observed=self.uncertain_known_job();entered=threading.Event();release=threading.Event()
        def interrupted(*args,**kwargs):entered.set();release.wait(2);raise URLError('lost history')
        observed_thread=threading.Thread(target=lambda:second._wait_history(observed,observed['submissions'][0]))
        with patch.object(second,'_request',side_effect=interrupted):
            self.start.stop()
            try:
                observed_thread.start();self.assertTrue(entered.wait(2));second.stop_tracking(observed['id'],'Observation was abandoned');release.set();observed_thread.join(2)
            finally:self.start.start()
        self.assertFalse(observed_thread.is_alive());self.assertEqual(observed['status'],'uncertain')
        self.assertEqual(observed['tracking_disposition']['reason'],'Observation was abandoned')

    def test_voice_publication_marker_preserves_exact_prior_assets_on_restart(self):
        s=self.studio()
        def voice_job(identifier, marker):
            directory=self.root/'experiments/projects'/identifier/'voice';directory.mkdir(parents=True)
            for name in ('first.wav','second.wav'):(directory/name).write_bytes(name.encode())
            job={'id':identifier,'operation':'native.voice-baseline.v1','project_id':identifier,'status':marker,'publication_status':marker,
                 'created_at':1,'preset_id':'voice-baseline','preset_name':'Fixture','controls':{},'batch_count':0,'prompt_ids':[],
                 'submissions':[],'parent_assets':[],'references':[],'graph':{},'graph_path':'','outputs':[
                     {'filename':'first.wav','native_path':'voice/first.wav','type':'output','media_type':'audio'}]}
            (s.runs/identifier).mkdir();s.index_outputs(job);prior=job['outputs'][0]['asset_id']
            job['outputs'].append({'filename':'second.wav','native_path':'voice/second.wav','type':'output','media_type':'audio'})
            s._save(job);s.jobs[identifier]=job;return prior
        prior={marker:voice_job(f'{index:032x}',marker) for index,marker in enumerate(('publishing','failed','cancelled'),1)}
        restored=self.studio()
        for index,marker in enumerate(('publishing','failed','cancelled'),1):
            job=restored.jobs[f'{index:032x}']
            self.assertEqual(job['outputs'][0]['asset_id'],prior[marker]);self.assertNotIn('asset_id',job['outputs'][1])
        legacy='f'*32;directory=self.root/'experiments/projects'/legacy/'voice';directory.mkdir(parents=True);(directory/'legacy.wav').write_bytes(b'legacy')
        job={'id':legacy,'operation':'native.voice-baseline.v1','project_id':legacy,'status':'completed','created_at':1,'preset_id':'voice-baseline',
             'preset_name':'Legacy','controls':{},'batch_count':0,'prompt_ids':[],'submissions':[],'parent_assets':[],'references':[],
             'graph':{},'graph_path':'','outputs':[{'filename':'legacy.wav','native_path':'voice/legacy.wav','type':'output','media_type':'audio'}]}
        (s.runs/legacy).mkdir();s._save(job);s.jobs[legacy]=job
        self.assertTrue(self.studio().jobs[legacy]['outputs'][0].get('asset_id'))
    def test_mock_comfy_success_failure_and_uncertain_post(self):
        replies=[{"queue_running":[],"queue_pending":[]},{"prompt_id":"p1"},{"p1":{"status":{"status_str":"success"},"outputs":{"9":{"images":[{"filename":"ok.png","subfolder":"","type":"output"}]}}}}]
        s=FakeStudio(self.root,replies); job=s.create_job({"preset_id":"demo","controls":{}}); s._run(s.jobs[job["id"]]); self.assertEqual(s.jobs[job["id"]]["status"],"completed")
        replies=[{"queue_running":[],"queue_pending":[]},{"prompt_id":"p1"},{"p1":{"status":{"status_str":"error"}}}]
        s=FakeStudio(self.root,replies); job=s.create_job({"preset_id":"demo","controls":{}})
        with self.assertRaises(server.StudioError): s._run(s.jobs[job["id"]])
        replies=[{"queue_running":[],"queue_pending":[]},URLError("timeout")]
        s=FakeStudio(self.root,replies); job=s.create_job({"preset_id":"demo","controls":{}}); s._run(s.jobs[job["id"]]); self.assertEqual(s.jobs[job["id"]]["status"],"uncertain")

    def test_time_estimate_scales_matching_completed_runs_without_mutation(self):
        s=self.studio(); graph=json.loads(json.dumps(GRAPH)); graph["1"]["inputs"].update({"ckpt_name":"demo-model.safetensors","width":512,"height":512,"steps":20})
        s.jobs["completed-sample"]={"id":"completed-sample","status":"completed","preset_id":"demo","preset_name":"Demo","controls":{},"batch_count":1,"prompt_ids":["sample-prompt"],"submissions":[{"prompt_id":"sample-prompt","status":"completed"}],"outputs":[],"message":"Complete","graph":graph,"elapsed_seconds":12.0,"references":[]}
        s.jobs["failed-sample"]={"id":"failed-sample","status":"failed","preset_id":"demo","controls":{},"batch_count":1,"prompt_ids":["failed-prompt"],"graph":graph,"elapsed_seconds":300.0}
        before=set(s.jobs)
        result=s.estimate({"preset_id":"demo","controls":{"width":1024,"height":512,"steps":20},"batch_count":2})
        self.assertTrue(result["available"]); self.assertEqual(result["sample_count"],1); self.assertEqual(result["matched_samples"],1)
        self.assertGreater(result["estimate_seconds"],12); self.assertLess(result["range_seconds"][0],result["estimate_seconds"]); self.assertLess(result["estimate_seconds"],result["range_seconds"][1])
        self.assertIn("completed run",result["basis"][0]); self.assertEqual(set(s.jobs),before)

    def test_time_estimate_uses_explicit_wide_fallback_without_history(self):
        result=self.studio().estimate({"preset_id":"demo","controls":{},"batch_count":1})
        self.assertTrue(result["available"]); self.assertEqual(result["confidence"],"none"); self.assertEqual(result["sample_count"],0)
        self.assertIn("Generic modality fallback", " ".join(result["basis"]))

    def _output_history_job(self, outputs, class_type='SaveImage', batch_count=1):
        graph=json.loads(json.dumps(GRAPH));graph['9']={'class_type':class_type,'inputs':{}}
        (self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph))
        studio=FakeStudio(self.root,[self.IDLE,{'prompt_id':'media'},{'media':{'status':{'status_str':'success'},'outputs':outputs}}])
        job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{},'batch_count':batch_count},enqueue=False)['id']]
        return studio,job

    def test_observe_expected_outputs_all_known_media_nodes_require_files(self):
        for class_type in ('SaveImage','SaveAnimatedWEBP','SaveAnimatedPNG','SaveVideo','SaveGLB','VHS_VideoCombine','PreviewImage','SaveAudio'):
            with self.subTest(class_type=class_type):
                studio,job=self._output_history_job({},class_type=class_type)
                with self.assertRaisesRegex(server.StudioError,'returned no output files'):studio._run(job)
                self.assertEqual(job['status'],'failed')

    def test_observe_expected_outputs_empty_history_fails_without_resubmitting(self):
        studio,job=self._output_history_job({})
        with self.assertRaisesRegex(server.StudioError,'returned no output files.*not resubmitted'):studio._run(job)
        self.assertEqual(job['status'],'failed');self.assertEqual(job['submissions'][0]['status'],'failed')
        self.assertEqual(job['prompt_ids'],['media']);self.assertEqual(job['submissions'][0]['prompt_id'],'media');self.assertEqual(job['outputs'],[])
        self.assertEqual(job['submissions'][0]['graph']['9']['class_type'],'SaveImage')
        self.assertEqual([args[0] for args,_ in studio.requests],['/queue','/prompt','/history/media'])
        saved=json.loads((studio.runs/job['id']/'state.json').read_text())
        self.assertEqual(saved['status'],'failed');self.assertEqual(saved['prompt_ids'],['media']);self.assertIn('finished_at',saved)

    def test_observe_expected_outputs_malformed_descriptors_fail(self):
        studio,job=self._output_history_job({'9':{'images':[None,'bad',{}, {'subfolder':'','type':'output'},{'filename':''}]}})
        with self.assertRaisesRegex(server.StudioError,'returned no output files'):studio._run(job)
        self.assertEqual(job['status'],'failed');self.assertEqual(job['outputs'],[]);self.assertEqual(job['prompt_ids'],['media'])
        self.assertEqual([args[0] for args,_ in studio.requests].count('/prompt'),1)

    def test_observe_expected_outputs_valid_image_completes(self):
        studio,job=self._output_history_job({'9':{'images':[{'filename':'ok.png','subfolder':'','type':'output'}]}})
        studio._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual(job['submissions'][0]['status'],'completed')
        self.assertEqual([(o['prompt_id'],o['filename']) for o in job['outputs']],[('media','ok.png')])

    def test_observe_expected_outputs_resume_counts_retained_deduplicated_descriptor(self):
        output={'filename':'ok.png','subfolder':'','type':'output'}
        studio,job=self._output_history_job({})
        submission={'index':0,'seed':1,'prompt_id':'media','status':'observing','graph':job['graph']}
        job.update(status='uncertain',prompt_ids=['media'],submissions=[submission],outputs=[dict(output,prompt_id='media',media_type='image',seed=1)])
        studio.replies=iter([{'media':{'status':{'status_str':'success'},'outputs':{'9':{'images':[output]}}}}])
        studio._resume(job)
        self.assertEqual(job['status'],'completed');self.assertEqual(submission['status'],'completed');self.assertEqual(len(job['outputs']),1)
        self.assertEqual([args[0] for args,_ in studio.requests],['/history/media'])

    def test_observe_expected_outputs_unknown_or_unavailable_graph_completes(self):
        for graph in (None,[],{}, {'9':{'class_type':'UnknownOutput','inputs':{}}}):
            with self.subTest(graph=graph):
                studio,job=self._output_history_job({});job['graph']=graph
                submission={'prompt_id':'media','status':'observing'};job.update(prompt_ids=['media'],submissions=[submission])
                studio.replies=iter([{'media':{'status':{'status_str':'success'},'outputs':{}}}])
                # A non-object graph cannot be a durable workflow.json (#1763); loaded records are always objects, so only the expectation is under test.
                with patch.object(studio,'_save_outcome',return_value=True):self.assertTrue(studio._observe_history(job,submission))
                self.assertEqual(submission['status'],'completed')

    def test_observe_expected_outputs_uses_submission_graph_before_job_graph(self):
        for class_type,failed in (('SaveImage',True),('UnknownOutput',False)):
            with self.subTest(class_type=class_type):
                studio,job=self._output_history_job({},class_type='SaveImage' if not failed else 'UnknownOutput')
                submission={'prompt_id':'media','status':'observing','graph':{'9':{'class_type':class_type}}}
                job.update(prompt_ids=['media'],submissions=[submission])
                studio.replies=iter([{'media':{'status':{'status_str':'success'},'outputs':{}}}])
                if failed:
                    with self.assertRaisesRegex(server.StudioError,'returned no output files'):studio._observe_history(job,submission)
                else:self.assertTrue(studio._observe_history(job,submission))

    def test_observe_expected_outputs_all_media_collections_complete(self):
        for class_type,collection,filename in (('SaveImage','images','ok.png'),('SaveAnimatedWEBP','gifs','ok.webp'),
                                               ('SaveVideo','videos','ok.mp4'),('SaveAudio','audio','ok.flac'),('SaveGLB','3d','ok.glb')):
            with self.subTest(collection=collection):
                studio,job=self._output_history_job({'9':{collection:[{'filename':filename,'subfolder':'','type':'output'}]}},class_type=class_type)
                studio._run(job)
                self.assertEqual(job['status'],'completed');self.assertEqual(job['outputs'][0]['prompt_id'],'media')

    def test_observe_expected_outputs_missing_files_after_completed_member_is_partial(self):
        studio,job=self._output_history_job({})
        submission={'prompt_id':'media','status':'observing','graph':job['graph']}
        job.update(prompt_ids=['earlier','media'],submissions=[{'prompt_id':'earlier','status':'completed'},submission],
                   outputs=[{'filename':'earlier.png','prompt_id':'earlier'}])
        studio.replies=iter([{'media':{'status':{'status_str':'success'},'outputs':{}}}])
        with self.assertRaisesRegex(server.StudioError,'returned no output files'):studio._observe_history(job,submission)
        self.assertEqual(job['status'],'partial');self.assertEqual(submission['status'],'failed');self.assertEqual(job['prompt_ids'],['earlier','media'])
        self.assertEqual(job['outputs'],[{'filename':'earlier.png','prompt_id':'earlier'}])

    def test_confirmed_history_failure_records_studio_interval(self):
        replies=[{"queue_running":[],"queue_pending":[]},{"prompt_id":"failed-one"},
                 {"failed-one":{"status":{"status_str":"error","messages":[
                     ["execution_start",{"timestamp":135000}],
                     ["execution_error",{"timestamp":160000,"node_type":"KSampler","exception_message":"boom"}]]}}}]
        s=FakeStudio(self.root,replies); created=s.create_job({"preset_id":"demo","controls":{},"batch_count":2}); job=s.jobs[created["id"]]
        with patch.object(server.time,"time",side_effect=[100.0,135.0,160.0]), self.assertRaises(server.StudioError): s._run(job)
        self.assertEqual(job["status"],"failed"); self.assertEqual(job["submissions"][0]["status"],"failed")
        self.assertEqual(job["started_at"],100.0); self.assertEqual(job["finished_at"],160.0); self.assertEqual(job["elapsed_seconds"],60.0)
        self.assertEqual(job["prompt_ids"],["failed-one"]); self.assertEqual(len([x for x in s.requests if x[0][0]=="/prompt"]),1)
        self.assertEqual(s.public(job)["elapsed_seconds"],60.0)
        saved=json.loads((s.runs/job["id"]/'state.json').read_text())
        self.assertEqual(saved["finished_at"],160.0); self.assertEqual(saved["elapsed_seconds"],60.0)

    def test_allocation_failure_publishes_cause_and_next_action(self):
        replies=[{"queue_running":[],"queue_pending":[]},{"prompt_id":"allocation-failed"},
                 {"allocation-failed":{"status":{"status_str":"error","messages":[
                     ["execution_error",{"node_id":"7","node_type":"KSampler","exception_type":"RuntimeError","exception_message":"bad allocation"}]]}}}]
        s=FakeStudio(self.root,replies); created=s.create_job({"preset_id":"demo","controls":{}}); job=s.jobs[created["id"]]
        with self.assertRaises(server.StudioError): s._run(job)
        self.assertEqual(job["failure"]["kind"],"memory_allocation")
        self.assertEqual(job["failure"]["node_type"],"KSampler")
        self.assertEqual(job["failure"]["node_id"],"7")
        self.assertIn("not an invalid prompt",job["failure"]["summary"])
        self.assertIn("smaller resolution",job["failure"]["action"])
        self.assertEqual(s.public(job)["failure"],job["failure"])
        self.assertEqual(self.studio().jobs[job["id"]]["failure"]["detail"],"bad allocation")

    def test_model_swap_fault_is_labelled_as_retry_safe(self):
        """The first load of another model family can die in ComfyUI's free_memory (#350); the record says so and names the safe next step."""
        trace=["Traceback (most recent call last):","  File \"comfy/model_management.py\", line 560, in free_memory","    if current_loaded_models[i].model.is_dynamic():","IndexError: list index out of range"]
        replies=[{"queue_running":[],"queue_pending":[]},{"prompt_id":"swap-failed"},
                 {"swap-failed":{"status":{"status_str":"error","messages":[
                     ["execution_error",{"node_id":"1","node_type":"CheckpointLoaderSimple","exception_type":"IndexError","exception_message":"list index out of range","traceback":trace}]]}}}]
        s=FakeStudio(self.root,replies); created=s.create_job({"preset_id":"demo","controls":{}}); job=s.jobs[created["id"]]
        with self.assertRaises(server.StudioError): s._run(job)
        self.assertEqual((job["status"],job["failure"]["kind"],job["failure"]["node_type"]),("failed","model_swap_fault","CheckpointLoaderSimple"))
        self.assertIn("free_memory",job["failure"]["summary"]); self.assertIn("same seed",job["failure"]["action"]); self.assertIn("not retried automatically",job["failure"]["action"])
        self.assertTrue(job["message"].startswith("ComfyUI model-swap fault; running the same job again is safe: CheckpointLoaderSimple")); self.assertIn("free_memory is in the traceback",job["failure"]["summary"])
        self.assertEqual(len([x for x in s.requests if x[0][0]=="/prompt"]),1)
        # The same exception text inside a sampler, with no free_memory frame, stays a plain execution error.
        replies=[{"queue_running":[],"queue_pending":[]},{"prompt_id":"sampler-index"},
                 {"sampler-index":{"status":{"status_str":"error","messages":[
                     ["execution_error",{"node_id":"7","node_type":"KSampler","exception_type":"IndexError","exception_message":"list index out of range","traceback":["IndexError: list index out of range"]}]]}}}]
        s=FakeStudio(self.root,replies); created=s.create_job({"preset_id":"demo","controls":{}}); job=s.jobs[created["id"]]
        with self.assertRaises(server.StudioError): s._run(job)
        self.assertEqual(job["failure"]["kind"],"execution_error"); self.assertTrue(job["message"].startswith("ComfyUI reported an execution error: KSampler"))
        # A loader's own IndexError (a corrupt or incompatible file) is not the cache fault, with or without a traceback, and a
        # traceback sent as one string or absent never crashes the record: only the free_memory frame earns the retry-safe label.
        for detail,kind in (({"node_type":"UnetLoaderGGUF","exception_type":"IndexError","exception_message":"list index out of range","traceback":["  File \"gguf.py\", line 9, in load","IndexError: list index out of range"]},"execution_error"),
                            ({"node_type":"UnetLoaderGGUF","exception_type":"IndexError","exception_message":"list index out of range"},"execution_error"),
                            ({"node_type":"UnetLoaderGGUF","exception_type":"IndexError","exception_message":"list index out of range","traceback":"IndexError: list index out of range"},"execution_error"),
                            ({"node_type":"VAEDecode","exception_type":"IndexError","exception_message":"list index out of range","traceback":["  File \"comfy/model_management.py\", line 560, in free_memory","IndexError: list index out of range"]},"model_swap_fault")):
            replies=[{"queue_running":[],"queue_pending":[]},{"prompt_id":"p"},{"p":{"status":{"status_str":"error","messages":[["execution_error",detail]]}}}]
            s=FakeStudio(self.root,replies); created=s.create_job({"preset_id":"demo","controls":{}}); job=s.jobs[created["id"]]
            with self.assertRaises(server.StudioError): s._run(job)
            self.assertEqual(job["failure"]["kind"],kind,detail)
            if kind=="model_swap_fault": self.assertIn("while running VAEDecode",job["failure"]["summary"])

    def _ample_commit_for_idle_release(self):
        """The idle release checks commit first (#1167); these tests are about the release itself, so give it plenty of room."""
        ample=patch.object(server.host_memory,'read',return_value={'available_bytes':60*1024**3,'limit_bytes':95*1024**3,'committed_bytes':35*1024**3,'unknown_reason':None})
        ample.start(); self.addCleanup(ample.stop)

    def test_idle_tick_releases_the_comfy_cache_once_per_idle_stretch(self):
        """After the configured idle minutes on an empty ComfyUI queue the worker posts /free once; activity re-arms it; a busy queue or 0 disables it."""
        self._ample_commit_for_idle_release()
        s=FakeStudio(self.root,[{"queue_running":[],"queue_pending":[]},{"ok":True},{"queue_running":[],"queue_pending":[]},{"ok":True}])
        self.assertEqual(s.idle_release_minutes,10.0); self.assertFalse(s._idle_tick())        # not idle long enough
        s._last_activity-=11*60
        self.assertTrue(s._idle_tick()); self.assertEqual([r[0][0] for r in s.requests],["/queue","/free"])
        self.assertEqual(s.requests[1][1].get("method"),"POST"); self.assertEqual(s.requests[1][1].get("data"),{"unload_models":True,"free_memory":True})
        self.assertEqual(s.cache_release["count"],1); self.assertIsNone(s.cache_release["last_error"]); self.assertFalse(s.cache_release_status()["pending"])
        self.assertFalse(s._idle_tick()); self.assertEqual(len(s.requests),2)                  # once per idle stretch
        s._last_activity=server.time.monotonic()-11*60; s._released_since_activity=False        # a job ran and the stretch restarted
        self.assertTrue(s._idle_tick()); self.assertEqual(s.cache_release["count"],2)
        busy=FakeStudio(self.root,[{"queue_running":[["x"]],"queue_pending":[]}]); busy._last_activity-=11*60
        self.assertFalse(busy._idle_tick()); self.assertEqual(len(busy.requests),1); self.assertTrue(busy.cache_release_status()["pending"])
        (self.root/"config/local.json").write_text(json.dumps({"comfy_root":str(self.root/"fake-comfy"),"idle_cache_release_minutes":0}))
        off=FakeStudio(self.root,[]); off._last_activity-=60*60
        self.assertFalse(off._idle_tick()); self.assertEqual(off.requests,[]); self.assertFalse(off.cache_release_status()["pending"])
        # A ComfyUI that cannot be reached is recorded, not retried every tick.
        (self.root/"config/local.json").write_text(json.dumps({"comfy_root":str(self.root/"fake-comfy")}))
        down=FakeStudio(self.root,[URLError("refused")]); down._last_activity-=11*60
        self.assertFalse(down._idle_tick()); self.assertIn("refused",down.cache_release["last_error"]); self.assertFalse(down._idle_tick()); self.assertEqual(len(down.requests),1)

    def test_idle_tick_skips_the_release_at_or_below_the_commit_floor_and_records_why(self):
        """/free first moves GPU weights into RAM (-14.7 GiB measured, #1167): at or below the gate release's floor the idle tick posts nothing."""
        floor=server.COMMIT_RELEASE_FLOOR_BYTES; idle={"queue_running":[],"queue_pending":[]}
        reading=lambda available,reason=None:{'available_bytes':available,'limit_bytes':None if available is None else 95*1024**3,'committed_bytes':None,'unknown_reason':reason}
        for available,reason,expected in ((floor,None,'22.0 GiB'),(floor-1,None,'22.0 GiB'),(12*1024**3,None,'12.0 GiB'),(None,'Windows GetPerformanceInfo failed','GetPerformanceInfo failed')):
            with self.subTest(available=available):
                s=FakeStudio(self.root,[idle,{"ok":True}]); s._last_activity-=11*60
                with patch.object(server.host_memory,'read',return_value=reading(available,reason)) as read: self.assertFalse(s._idle_tick())
                self.assertEqual(read.call_count,1); self.assertEqual(s.requests,[])                          # not even /queue
                self.assertIn(expected,s.cache_release["last_error"]); self.assertIn('more than 22 GiB',s.cache_release["last_error"])
                self.assertEqual(s.cache_release["count"],0); self.assertTrue(s.cache_release_status()["pending"])   # re-checked on the next tick
        # Headroom recovers above the floor: the next tick releases as before and clears the recorded skip.
        s=FakeStudio(self.root,[idle,{"ok":True}]); s._last_activity-=11*60
        with patch.object(server.host_memory,'read',side_effect=[reading(floor),reading(floor+1)]):
            self.assertFalse(s._idle_tick()); self.assertTrue(s._idle_tick())
        self.assertEqual([r[0][0] for r in s.requests],["/queue","/free"]); self.assertEqual((s.cache_release["count"],s.cache_release["last_error"]),(1,None))

    def test_idle_tick_only_releases_the_primary_backend(self):
        """An active isolated backend is never posted /free or /queue; switching back to primary releases once."""
        self._ample_commit_for_idle_release()
        s=FakeStudio(self.root,[{"queue_running":[],"queue_pending":[]},{"ok":True}]); s._last_activity-=11*60
        s.backends=Mock(active='hidream')
        self.assertFalse(s._idle_tick()); self.assertEqual(s.requests,[]); self.assertFalse(s._released_since_activity); self.assertEqual(s.cache_release["count"],0)
        s.backends.active='primary'; s.backends.busy=True
        self.assertFalse(s._idle_tick()); self.assertEqual(s.requests,[])            # a switch is running: never touch it
        s.backends.busy=False
        self.assertTrue(s._idle_tick()); self.assertEqual([r[0][0] for r in s.requests],["/queue","/free"])
        # Both calls are pinned to the endpoint checked by the guard, so a mid-tick switch cannot retarget /free.
        self.assertEqual([r[1].get("base_url") for r in s.requests],[s.comfy_url,s.comfy_url])

    def test_empty_comfy_response_is_only_allowed_for_free(self):
        """An empty 200 is the /free contract, not a global substitute for required JSON."""
        s=self.studio()
        with patch.object(server,'urlopen',return_value=self._http_response(b'')):
            with self.assertRaises(json.JSONDecodeError): s._request('/system_stats')
        with patch.object(server,'urlopen',return_value=self._http_response(b'')):
            self.assertIsNone(s._request('/free',method='POST',data={},allow_empty=True))

    def test_eviction_skips_at_or_below_commit_floor_and_unknown_headroom(self):
        floor=server.COMMIT_RELEASE_FLOOR_BYTES; graph={"4":{"inputs":{"ckpt_name":"next.safetensors"}}}
        idle={"queue_running":[],"queue_pending":[]}; stats={"devices":[{"torch_vram_total":8*1024**3}]}
        for reason in ('model change','spill'):
            for available in (floor,floor-1,12*1024**3,None,True,False,float('nan'),float('inf'),'45'):
                with self.subTest(reason=reason,available=available):
                    s=FakeStudio(self.root,[idle,stats,None,{"devices":[{"torch_vram_total":0}]}]); job={}
                    s._resident={'url':s.comfy_url,'pid':42,'models':frozenset({'old.safetensors'})} if reason=='model change' else None
                    reading={'pid':42,'shared_bytes':4*1024**3 if reason=='spill' else 0,'spilled':reason=='spill'}
                    s._host_commit=self._commit_reading(floor+1);s._host_commit_at=server.time.monotonic()
                    with patch.object(s,'gpu_memory_reading',return_value=reading), patch.object(server.host_memory,'read',return_value=self._commit_reading(available)) as read, patch.object(server.time,'sleep'):
                        record=s._evict_before_submit(job,graph,3)
                    self.assertNotIn('/free',[r[0][0] for r in s.requests])
                    read.assert_called_once_with()
                    self.assertEqual((record['reason'],record['index']),(reason,3))
                    self.assertEqual(record['outcome'],'skipped: ' + server.COMMIT_RELEASE_FLOOR_NOTE)
                    self.assertIn('before_available_bytes',record)
                    self.assertEqual(job['model_evictions'],[record]); self.assertIsNone(s._spill_unload_ineffective)

    def test_eviction_rechecks_commit_headroom_and_releases_above_floor(self):
        floor=server.COMMIT_RELEASE_FLOOR_BYTES; graph={"4":{"inputs":{"ckpt_name":"next.safetensors"}}}
        idle={"queue_running":[],"queue_pending":[]}; stats={"devices":[{"torch_vram_total":8*1024**3}]}
        s=FakeStudio(self.root,[idle,stats,idle,stats,None,{"devices":[{"torch_vram_total":0}]}]); job={}
        reading={'pid':42,'shared_bytes':4*1024**3,'spilled':True}
        with patch.object(s,'gpu_memory_reading',return_value=reading), patch.object(server.host_memory,'read',side_effect=[self._commit_reading(floor),self._commit_reading(floor+1)]) as read, patch.object(server.time,'sleep'):
            self.assertTrue(s._evict_before_submit(job,graph,0)['outcome'].startswith('skipped: '))
            self.assertIsNone(s._spill_unload_ineffective)
            record=s._evict_before_submit(job,graph,1)
        self.assertEqual(record['outcome'],'unloaded'); self.assertEqual(record['before_available_bytes'],floor+1)
        self.assertEqual(read.call_count,2)
        self.assertEqual([r[0][0] for r in s.requests].count('/free'),1)
        self.assertEqual(len(job['model_evictions']),2)

    def test_eviction_commit_probe_failure_skips_free_and_records_failure(self):
        s=FakeStudio(self.root,[{"queue_running":[],"queue_pending":[]},{"devices":[{"torch_vram_total":8*1024**3}]},None,{"devices":[{"torch_vram_total":0}]}]); job={}
        with patch.object(s,'gpu_memory_reading',return_value={'pid':42,'spilled':True}), patch.object(server.host_memory,'read',side_effect=OSError('commit probe failed')), patch.object(server.time,'sleep'):
            record=s._evict_before_submit(job,{"4":{"inputs":{"ckpt_name":"next.safetensors"}}},0)
        self.assertNotIn('/free',[r[0][0] for r in s.requests])
        self.assertEqual(record['outcome'],'failed: commit probe failed')
        self.assertEqual(job['model_evictions'],[record]); self.assertIsNone(s._spill_unload_ineffective)

    def test_checkpoint_change_unloads_resident_models_and_waits_for_the_release(self):
        """A graph that drops a model the previous graph loaded is preceded by /free {unload_models} and a wait until torch's reservation falls."""
        self._ample_commit_for_idle_release()
        sdxl_a={"4":{"class_type":"CheckpointLoaderSimple","inputs":{"ckpt_name":"sdxl\\cstati.safetensors"}},"5":{"inputs":{"samples":["4",0]}}}
        sdxl_b={"4":{"class_type":"CheckpointLoaderSimple","inputs":{"ckpt_name":"sdxl/wai.safetensors"}},"9":{"inputs":{"lora_name":"detail.safetensors","strength":0.5}}}
        self.assertEqual(server.Studio.graph_model_files(sdxl_a),frozenset({"sdxl/cstati.safetensors"}))
        self.assertEqual(server.Studio.graph_model_files({"1":{"inputs":{"image":"ref.png","seed":3}}}),frozenset())
        idle={"queue_running":[],"queue_pending":[]}; stats=lambda gib:{"devices":[{"torch_vram_total":int(gib*1024**3)}]}
        s=FakeStudio(self.root,[idle,stats(7.2),None,stats(6.9),stats(0.3)]); reading={'pid':42,'shared_bytes':0,'dedicated_bytes':9*1024**3,'spilled':False}
        job={}
        with patch.object(s,'gpu_memory_reading',return_value=reading), patch.object(server.time,'sleep'):
            self.assertIsNone(s._evict_before_submit(job,sdxl_a,0))            # first graph: nothing known to be resident
            self.assertIsNone(s._evict_before_submit(job,sdxl_a,1)); self.assertEqual(s.requests,[])   # same checkpoint: nothing to do
            record=s._evict_before_submit(job,sdxl_b,0)
        self.assertEqual([r[0][0] for r in s.requests],["/queue","/system_stats","/free","/system_stats","/system_stats"])
        self.assertEqual((s.requests[2][1]["method"],s.requests[2][1]["data"]),("POST",{"unload_models":True}))   # the node cache stays warm
        self.assertEqual((record['reason'],record['outcome'],record['dropped_models']),('model change','unloaded',['sdxl/cstati.safetensors']))
        self.assertEqual(job['model_evictions'],[record])
        # Adding a LoRA to the same checkpoint drops nothing; a restarted ComfyUI (new pid) holds nothing of ours.
        with patch.object(s,'gpu_memory_reading',return_value=reading): self.assertIsNone(s._evict_before_submit(job,dict(sdxl_b,**{"7":{"inputs":{"lora_name":"x.safetensors"}}}),0))
        with patch.object(s,'gpu_memory_reading',return_value=dict(reading,pid=43)): self.assertIsNone(s._evict_before_submit(job,sdxl_a,0))
        self.assertEqual(len(s.requests),5)

    def test_spilling_idle_process_is_unloaded_and_failures_never_block_submission(self):
        """An idle ComfyUI already spilling is unloaded even for the same model; busy queue, unreadable stats, errors and the off switch are recorded."""
        self._ample_commit_for_idle_release()
        idle={"queue_running":[],"queue_pending":[]}; graph={"4":{"inputs":{"ckpt_name":"a.safetensors"}}}
        spilling={'pid':7,'shared_bytes':4*1024**3,'dedicated_bytes':12*1024**3,'spilled':True}
        s=FakeStudio(self.root,[idle,{"devices":[{"torch_vram_total":8*1024**3}]},None,{"devices":[{}]}]); job={}
        with patch.object(s,'gpu_memory_reading',return_value=spilling), patch.object(server.time,'sleep'):
            record=s._evict_before_submit(job,graph,0)
        self.assertEqual((record['reason'],record['outcome'],record['shared_before']),('spill','requested; release not observed',4*1024**3))
        busy=FakeStudio(self.root,[{"queue_running":[["x"]],"queue_pending":[]}])
        with patch.object(busy,'gpu_memory_reading',return_value=spilling): record=busy._evict_before_submit({},graph,0)
        self.assertEqual(record['outcome'],'skipped: ComfyUI queue busy'); self.assertEqual(len(busy.requests),1)
        down=FakeStudio(self.root,[URLError("refused")])
        with patch.object(down,'gpu_memory_reading',return_value=spilling): self.assertIn('refused',down._evict_before_submit({},graph,0)['outcome'])
        stuck=FakeStudio(self.root,[idle,{"devices":[{"torch_vram_total":8*1024**3}]},None]+[{"devices":[{"torch_vram_total":8*1024**3}]}]*200)
        clock=iter(range(0,10000,5))
        with patch.object(stuck,'gpu_memory_reading',return_value=spilling), patch.object(server.time,'sleep'), patch.object(server.time,'monotonic',side_effect=lambda:next(clock)):
            self.assertEqual(stuck._evict_before_submit({},graph,0)['outcome'],'release not observed within 30 s')
        (self.root/"config/local.json").write_text(json.dumps({"comfy_root":str(self.root/"fake-comfy"),"unload_models_on_change":False}))
        off=FakeStudio(self.root,[])
        with patch.object(off,'gpu_memory_reading',return_value=spilling): self.assertIsNone(off._evict_before_submit({},graph,0))
        self.assertEqual(off.requests,[])

    def test_eviction_follow_ups_lora_change_nothing_resident_malformed_stats_and_outside_spill(self):
        """#901: a LoRA change needs no unload, an empty GPU is recorded as such, bad stats never escape, a spill an unload cannot clear is not chased."""
        self._ample_commit_for_idle_release()
        idle={"queue_running":[],"queue_pending":[]}; quiet={'pid':42,'shared_bytes':0,'dedicated_bytes':9*1024**3,'spilled':False}
        base={"4":{"class_type":"CheckpointLoaderSimple","inputs":{"ckpt_name":"wai.safetensors"}}}
        with_lora=dict(base,**{"9":{"class_type":"LoraLoader","inputs":{"lora_name":"detail.safetensors","strength_model":0.5}}})
        self.assertEqual(server.Studio.graph_model_files(with_lora,skip_loras=True),frozenset({"wai.safetensors"}))
        s=FakeStudio(self.root,[idle,{"devices":[{"torch_vram_total":300*1024**2}]}]); job={}
        with patch.object(s,'gpu_memory_reading',return_value=quiet):
            self.assertIsNone(s._evict_before_submit(job,with_lora,0)); self.assertIsNone(s._evict_before_submit(job,base,1))   # LoRA dropped: no unload
            record=s._evict_before_submit(job,{"4":{"class_type":"CheckpointLoaderSimple","inputs":{"ckpt_name":"cstati.safetensors"}}},2)
        self.assertEqual((record['outcome'],record['torch_reserved_before']),('nothing resident',300*1024**2))
        self.assertEqual([r[0][0] for r in s.requests],["/queue","/system_stats"])        # nothing to unload, so no /free
        for body in ([{"devices":{"0":{}}}],[["not","a","dict"]],[{"devices":[None]}]):
            with self.subTest(body=body):
                bad=FakeStudio(self.root,[idle]+body+[None]+body); bad._resident={'url':bad.comfy_url,'pid':42,'models':frozenset({'old.safetensors'})}
                with patch.object(bad,'gpu_memory_reading',return_value=quiet), patch.object(server.time,'sleep'):
                    self.assertEqual(bad._evict_before_submit({},base,0)['outcome'],'requested; release not observed')
        boom=FakeStudio(self.root,[idle,KeyError('devices')]); boom._resident={'url':boom.comfy_url,'pid':42,'models':frozenset({'old.safetensors'})}
        with patch.object(boom,'gpu_memory_reading',return_value=quiet): self.assertTrue(boom._evict_before_submit({},base,0)['outcome'].startswith('failed: '))
        spilling=dict(quiet,shared_bytes=4*1024**3,spilled=True)
        outside=FakeStudio(self.root,[idle,{"devices":[{"torch_vram_total":6*1024**3}]},None,{"devices":[{"torch_vram_total":80*1024**2}]}]); job={}
        with patch.object(outside,'gpu_memory_reading',return_value=spilling), patch.object(server.time,'sleep'):
            self.assertEqual(outside._evict_before_submit(job,base,0)['outcome'],'unloaded')
            self.assertIsNone(outside._evict_before_submit(job,base,1))                     # the unload left the spill: an outside cause
        self.assertEqual(len(outside.requests),4); self.assertEqual(outside._spill_unload_ineffective,42)
        with patch.object(outside,'gpu_memory_reading',return_value=quiet): self.assertIsNone(outside._evict_before_submit(job,base,2))
        self.assertIsNone(outside._spill_unload_ineffective)                                 # a quiet reading re-arms it
        busy=FakeStudio(self.root,[{"queue_running":[["x"]],"queue_pending":[]},{"queue_running":[],"queue_pending":[]},{"devices":[{"torch_vram_total":6*1024**3}]},None,{"devices":[{"torch_vram_total":80*1024**2}]}]); job={}
        with patch.object(busy,'gpu_memory_reading',return_value=spilling), patch.object(server.time,'sleep'):
            self.assertEqual(busy._evict_before_submit(job,base,0)['outcome'],'skipped: ComfyUI queue busy')
            self.assertIsNone(busy._spill_unload_ineffective)                                   # nothing was tried, so nothing is proved
            self.assertEqual(busy._evict_before_submit(job,base,1)['outcome'],'unloaded')       # the next output still tries

    def test_eviction_runs_after_the_queue_wait_and_before_the_prompt_post(self):
        s=self.studio(); job=s.jobs[s.create_job({'preset_id':'demo','controls':{}}, enqueue=False)['id']]; order=[]
        replies=[self._http_response(json.dumps({'queue_running':[],'queue_pending':[]}).encode()),self._http_response(b'{')]
        def fake_urlopen(req,timeout=None): order.append(req.full_url.rsplit('/',1)[-1]); return replies.pop(0)
        with patch.object(server,'urlopen',side_effect=fake_urlopen), patch.object(s,'_evict_before_submit',side_effect=lambda *a:order.append('evict')) as evict: s._run(job)
        self.assertEqual(order,['queue','evict','prompt']); self.assertEqual(evict.call_args[0][2],0)

    def test_idle_release_survives_comfys_empty_free_body_and_the_worker_loop_ticks(self):
        """ComfyUI answers /free with 200 and no body; a bounded queue wait ticks the release from the real loop; config edge cases."""
        self._ample_commit_for_idle_release()
        s=self.studio()
        replies=[self._http_response(json.dumps({'queue_running':[],'queue_pending':[]}).encode()),self._http_response(b'')]
        s._last_activity-=11*60
        with patch.object(server,'urlopen',side_effect=replies): self.assertTrue(s._idle_tick())
        self.assertEqual((s.cache_release['count'],s.cache_release['last_error']),(1,None))
        # The real loop: an empty wait ticks, a dequeued job re-arms and stamps activity, and the loop survives a tick that raises.
        s=self.studio(); calls=[]
        with patch.object(s.queue,'get',side_effect=[Empty(),Empty(),KeyboardInterrupt()]), patch.object(s,'_idle_tick',side_effect=[RuntimeError('boom'),True]) as tick:
            with self.assertRaises(KeyboardInterrupt): s._work()
        self.assertEqual(tick.call_count,2)
        s=self.studio(); before=s._last_activity-1000; s._last_activity=before; s._released_since_activity=True
        with patch.object(s.queue,'get',side_effect=[('generate','missing-job'),KeyboardInterrupt()]):
            with self.assertRaises(KeyboardInterrupt): s._work()
        self.assertGreater(s._last_activity,before); self.assertFalse(s._released_since_activity)
        # A malformed queue answer is not evidence of an idle queue.
        s=FakeStudio(self.root,[{'queue_running':None,'queue_pending':[]}]); s._last_activity-=11*60
        self.assertFalse(s._idle_tick()); self.assertEqual(len(s.requests),1); self.assertEqual(s.cache_release['count'],0)
        # Config: a negative value switches the release off, a non-finite value falls back to the default.
        for value,expected in ((-5,0.0),(1e999,10.0),('nan',10.0),(True,10.0),(2.5,2.5)):
            (self.root/'config/local.json').write_text(json.dumps({'comfy_root':str(self.root/'fake-comfy'),'idle_cache_release_minutes':value}))
            self.assertEqual(self.studio().idle_release_minutes,expected,value)
        (self.root/'config/local.json').write_text(json.dumps({'comfy_root':str(self.root/'fake-comfy')}))

    def test_batches_get_distinct_seed_and_durable_exact_graph(self):
        replies=[{"queue_running":[],"queue_pending":[]},{"prompt_id":"one"},{"one":{"status":{"status_str":"success"},"outputs":{}}},{"prompt_id":"two"},{"two":{"status":{"status_str":"success"},"outputs":{}}}]
        s=FakeStudio(self.root,replies); created=s.create_job({"preset_id":"demo","controls":{"seed":40},"batch_count":2}); job=s.jobs[created["id"]]; s._run(job)
        posts=[call[0][2]["prompt"] for call in s.requests if call[0][0]=="/prompt"]
        self.assertEqual([p["1"]["inputs"]["seed"] for p in posts],[40,41])
        self.assertEqual([x["seed"] for x in job["submissions"]],[40,41]); self.assertEqual(job["submissions"][1]["graph"],posts[1])
        self.assertFalse(list((self.root/"experiments/runs"/job["id"]).glob("*.tmp")))

    def test_history_failure_stops_batch_and_known_prompt_can_resume(self):
        # A ComfyUI that stays unreadable for HISTORY_READ_STRIKES reads (#1113) ends observation; the rest of the batch stays unsent.
        replies=[{"queue_running":[],"queue_pending":[]},{"prompt_id":"one"}]+[URLError("connection lost")]*server.HISTORY_READ_STRIKES
        s=FakeStudio(self.root,replies); created=s.create_job({"preset_id":"demo","controls":{},"batch_count":2}); job=s.jobs[created["id"]]
        with patch.object(server.time,'sleep'): s._run(job)
        self.assertEqual(job["status"],"uncertain"); self.assertEqual(len([x for x in s.requests if x[0][0]=="/prompt"]),1)
        s.replies=iter([{"one":{"status":{"status_str":"success"},"outputs":{}}}]); s._resume(job)
        self.assertEqual(job["status"],"partial"); self.assertEqual(len(job["prompt_ids"]),1)
        self.assertIn("1 of 2",job["message"])
        self.assertEqual(len([x for x in s.requests if x[0][0]=="/prompt"]),1)
        self.assertEqual(self.studio().jobs[job["id"]]["status"],"partial")

    def test_history_error_after_completed_members_is_partial(self):
        # A history execution error after completed members is partial (same rule as pre-submit/400); with no completions it stays failed.
        image={'filename':'kept.png','subfolder':'Studio','type':'output'}
        ok=lambda pid:{pid:{'status':{'status_str':'success'},'outputs':{'9':{'images':[image]}}}}
        err=lambda pid:{pid:{'status':{'status_str':'error'},'messages':[['execution_error',{'node_type':'KSampler','exception_message':'boom'}]]}}
        replies=[{'queue_running':[],'queue_pending':[]},{'prompt_id':'one'},ok('one'),{'prompt_id':'two'},ok('two'),{'prompt_id':'three'},err('three')]
        s=FakeStudio(self.root,replies); created=s.create_job({'preset_id':'demo','controls':{},'batch_count':3}); job=s.jobs[created['id']]
        with self.assertRaises(server.StudioError): s._run(job)
        self.assertEqual(job['status'],'partial'); self.assertEqual(job['prompt_ids'],['one','two','three'])
        self.assertEqual([x.get('status') for x in job['submissions']],['completed','completed','failed'])
        self.assertIn('failure',job); self.assertTrue(job['outputs'])
        self.assertEqual(sum(x[0][0]=='/prompt' for x in s.requests),3)
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'solo'},err('solo')])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{}})['id']]
        with self.assertRaises(server.StudioError): s._run(job)
        self.assertEqual(job['status'],'failed'); self.assertEqual(job['prompt_ids'],['solo'])
        self.assertEqual(job['submissions'][0]['status'],'failed')

    def test_health_identifies_offline_and_missing_node_class(self):
        offline=FakeStudio(self.root,[URLError("offline")]).health()
        self.assertEqual(offline["app"],"local-asset-studio"); self.assertFalse(offline["online"])
        live=FakeStudio(self.root,[{},{}]).health()
        self.assertIn("demo",live["missing_models"])

    def test_health_reports_build_sha_and_start_time_online_and_offline(self):
        """#1714: build.sha is the 40-hex HEAD read once at Studio start (None without .git); build.started_at is a UTC ISO-8601 time and does not move between calls."""
        from datetime import datetime, timedelta
        for health in (FakeStudio(self.root,[URLError("offline")]).health(),FakeStudio(self.root,[{},{}]).health()):
            self.assertIsNone(health["build"]["sha"]); self.assertEqual(datetime.fromisoformat(health["build"]["started_at"]).utcoffset(),timedelta(0))
        (self.root/".git").mkdir(); (self.root/".git/HEAD").write_text("a"*40+"\n")
        studio=FakeStudio(self.root,[URLError("offline"),URLError("offline")]); first=studio.health()["build"]
        self.assertRegex(first["sha"],r"[0-9a-f]{40}"); self.assertEqual(first["sha"],"a"*40)
        self.assertEqual(studio.health()["build"],first)

    def test_health_reads_a_garbled_comfy_body_as_offline_or_schema_unavailable(self):
        garbled=lambda:UnicodeDecodeError('utf-8',b'\xff',0,1,'invalid start byte')
        self.assertFalse(FakeStudio(self.root,[garbled()]).health()["online"])
        live=FakeStudio(self.root,[{},garbled()]).health()
        self.assertTrue(live["online"]);self.assertFalse(live["schema_available"])

    def test_deeply_nested_request_body_is_a_studio_error(self):
        body=b'['*100000+b']'*100000
        handler=server.Handler.__new__(server.Handler);handler.headers={'Content-Type':'application/json','Content-Length':str(len(body))};handler.rfile=io.BytesIO(body)
        with self.assertRaisesRegex(server.StudioError,'nested'):handler._body_json()

    def test_identity_never_calls_backend_and_schema_discovery_is_cached(self):
        s=FakeStudio(self.root,[{}, {}, {}, {}])
        self.assertEqual(s.identity()['app'],'local-asset-studio'); self.assertEqual(s.requests,[])
        s.health(); s.health(); s.health()
        self.assertEqual(sum(args[0]=='/object_info' for args,_ in s.requests),1)

    def test_video_constraints_and_second_reference(self):
        preset=dict(PRESET, frames=["1","frames"], last_reference=["1","last_reference"], dimension_multiple=32, frame_grid=17, frame_offset=5, max_pixels=1344*768)
        graph=json.loads(json.dumps(GRAPH)); graph['1']['inputs'].update(frames=124,last_reference='default.png')
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[preset]}))
        (self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph))
        s=self.studio()
        with self.assertRaisesRegex(server.StudioError,'17k'): s.prepare({'preset_id':'demo','controls':{'frames':24}})
        with self.assertRaisesRegex(server.StudioError,'multiple of 32'): s.prepare({'preset_id':'demo','controls':{'width':648}})
        with self.assertRaisesRegex(server.StudioError,'pixel budget'): s.prepare({'preset_id':'demo','controls':{'width':1536,'height':768}})
        with self.assertRaisesRegex(server.StudioError,'Reference upload is invalid'): s.prepare({'preset_id':'demo','controls':{'last_reference':'../x.png'}})
        upload=s.upload('last.png','image/png',png())['file']
        _,bound,_,_,_=s.prepare({'preset_id':'demo','controls':{'frames':22,'last_reference':upload}})
        self.assertEqual(bound['1']['inputs']['frames'],22)
        self.assertEqual(bound['1']['inputs']['last_reference'],upload)

    def test_depth_cut_binds_as_a_whole_percentage(self):
        """The depth Combine recipe exposes the mask row that cuts the depth map as a 0-100 whole-number control."""
        preset=dict(PRESET, depth_cut=["1","y"])
        graph=json.loads(json.dumps(GRAPH)); graph['1']['inputs']['y']=100
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[preset]}))
        (self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph))
        s=self.studio()
        self.assertEqual(next(p for p in s.catalog()['presets'] if p['id']=='demo')['defaults']['depth_cut'],100)
        with self.assertRaisesRegex(server.StudioError,'between 0 and 100'): s.prepare({'preset_id':'demo','controls':{'depth_cut':101}})
        with self.assertRaisesRegex(server.StudioError,'must be a number'): s.prepare({'preset_id':'demo','controls':{'depth_cut':'ankles'}})
        with self.assertRaisesRegex(server.StudioError,'finite integer'): s.prepare({'preset_id':'demo','controls':{'depth_cut':86.5}})
        _,bound,_,_,_=s.prepare({'preset_id':'demo','controls':{'depth_cut':'86'}})
        self.assertEqual(bound['1']['inputs']['y'],86)
        # Unbound elsewhere: the catalog stays the allow-list.
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[PRESET]}))
        with self.assertRaises(server.StudioError): self.studio().prepare({'preset_id':'demo','controls':{'depth_cut':86}})

    def test_ref_guidance_binds_at_the_anima_ref_adapter_node(self):
        """The Anima reference adapter exposes its reference strength as a 0-10 control bound to node 5 of the shipped preset."""
        preset=dict(PRESET, ref_guidance=["5","ref_guidance"])
        graph=json.loads(json.dumps(GRAPH)); graph['5']={'class_type':'AnimaRefAdapter','inputs':{'ref_guidance':4.5}}
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[preset]}))
        (self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph))
        s=self.studio()
        with self.assertRaisesRegex(server.StudioError,'between 0 and 10'): s.prepare({'preset_id':'demo','controls':{'ref_guidance':10.5}})
        _,bound,_,_,_=s.prepare({'preset_id':'demo','controls':{'ref_guidance':6.0}})
        self.assertEqual(bound['5']['inputs']['ref_guidance'],6.0)
        shipped=json.loads((Path(__file__).resolve().parents[1]/'presets/catalog.json').read_text(encoding='utf-8'))['presets']
        self.assertEqual(next(p for p in shipped if p['id']=='anima-ref-adapter')['ref_guidance'],['5','ref_guidance'])

    def test_style_weight_and_pose_strength_bind_through_the_catalog(self):
        """The Style + Pose recipes expose IP-Adapter weight and ControlNet strength as plain 0-2 controls."""
        preset=dict(PRESET, style_weight=["1","style_weight"], pose_strength=["2","pose_strength"], last_reference=["2","last_reference"])
        graph=json.loads(json.dumps(GRAPH)); graph['1']['inputs']['style_weight']=0.8; graph['2']['inputs'].update(pose_strength=0.9,last_reference='pose.png')
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[preset]}))
        (self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph))
        s=self.studio()
        defaults=next(p for p in s.catalog()['presets'] if p['id']=='demo')['defaults']
        self.assertEqual((defaults['style_weight'],defaults['pose_strength']),(0.8,0.9))
        for key in ('style_weight','pose_strength'):
            with self.assertRaisesRegex(server.StudioError,'between 0 and 2'): s.prepare({'preset_id':'demo','controls':{key:2.5}})
            with self.assertRaisesRegex(server.StudioError,'must be a number'): s.prepare({'preset_id':'demo','controls':{key:'strong'}})
        _,bound,_,_,_=s.prepare({'preset_id':'demo','controls':{'style_weight':'0.55','pose_strength':1.2}})
        self.assertEqual(bound['1']['inputs']['style_weight'],0.55); self.assertEqual(bound['2']['inputs']['pose_strength'],1.2)
        # An unbound control on another preset is still refused: the catalog stays the allow-list.
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[PRESET]}))
        with self.assertRaises(server.StudioError): self.studio().prepare({'preset_id':'demo','controls':{'style_weight':0.5}})

    def test_flux_presets_declare_the_latent_node_floor_of_16(self):
        """EmptyFlux2LatentImage computes width//16, so the server default of 8 would accept a width
        the node silently floors: 1032 would render as 1024 while the recipe recorded 1032. Driven
        against the shipped catalog entries, not a synthetic preset, because the defect was the
        missing declaration. EmptySD3LatentImage (zimage) computes //8, so it must stay off this list."""
        repo=Path(__file__).parents[1]
        shipped={preset['id']:preset for preset in json.loads((repo/'presets/catalog.json').read_text(encoding='utf-8'))['presets']}
        for preset_id in ('flux','flux-edit'):
            preset=shipped[preset_id]
            self.assertEqual(preset.get('dimension_multiple'),16,preset_id)
            graph=json.loads((repo/preset['graph']).read_text(encoding='utf-8'))
            for key in ('width','height'):
                node,_=preset[key]
                self.assertEqual(graph[node]['class_type'],'EmptyFlux2LatentImage',(preset_id,key))
        self.assertNotEqual(shipped['zimage'].get('dimension_multiple'),16)
        zimage=json.loads((repo/shipped['zimage']['graph']).read_text(encoding='utf-8'))
        self.assertEqual(zimage[shipped['zimage']['width'][0]]['class_type'],'EmptySD3LatentImage')
        preset=shipped['flux']; graph=json.loads((repo/preset['graph']).read_text(encoding='utf-8'))
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[dict(preset,graph='workflows/api/flux-api.json')]}))
        (self.root/'workflows/api/flux-api.json').write_text(json.dumps(graph))
        s=self.studio()
        with self.assertRaisesRegex(server.StudioError,'multiple of 16'): s.prepare({'preset_id':'flux','controls':{'width':1032}})
        with self.assertRaisesRegex(server.StudioError,'multiple of 16'): s.prepare({'preset_id':'flux','controls':{'height':1032}})
        _,bound,_,_,_=s.prepare({'preset_id':'flux','controls':{'width':1024,'height':1024}})
        node,_=preset['width']
        self.assertEqual(bound[node]['inputs']['width'],1024)
        for extra,_ in preset['bindings_extra']['width']:
            self.assertEqual(bound[extra]['inputs']['width'],1024)

    def test_rejected_submission_is_not_uncertain_or_retried(self):
        error=HTTPError('http://localhost/prompt',400,'Bad Request',{},io.BytesIO(json.dumps({'error':{'message':'Required input missing'},'node_errors':{'7':{'errors':[]}}}).encode()))
        self.addCleanup(error.close)
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},error])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{}})['id']];s._run(job)
        self.assertEqual(job['status'],'failed');self.assertNotIn('pending_submission',job)
        self.assertIn('Required input missing',job['message']);self.assertEqual(job['prompt_ids'],[])
        self.assertEqual(sum(x[0][0]=='/prompt' for x in s.requests),1)
        self.assertTrue(error.closed)

    def test_rejection_after_a_completed_batch_member_is_partial(self):
        # Same rule as a pre-submit refusal between members: completed outputs make the job partial, not failed.
        error=HTTPError('http://localhost/prompt',400,'Bad Request',{},io.BytesIO(json.dumps({'error':{'message':'Required input missing'}}).encode()))
        self.addCleanup(error.close)
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'one'},{'one':{'status':{'status_str':'success'},'outputs':{}}},error])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{},'batch_count':2})['id']];s._run(job)
        self.assertEqual(job['status'],'partial');self.assertEqual(job['prompt_ids'],['one']);self.assertNotIn('pending_submission',job)
        self.assertIn('Required input missing',job['message']);self.assertIn('output 2',job['message'])
        self.assertEqual(sum(x[0][0]=='/prompt' for x in s.requests),2)

    def test_a_non_object_400_body_is_still_a_proven_rejection(self):
        # A 400 proves nothing was queued whatever its body; a JSON list or string must not turn into an AttributeError.
        for body,batch,expected in (([1],1,'failed'),('text',2,'partial')):
            with self.subTest(body=body):
                error=HTTPError('http://localhost/prompt',400,'Bad Request',{},io.BytesIO(json.dumps(body).encode()));self.addCleanup(error.close)
                answers=[{'queue_running':[],'queue_pending':[]}]+([{'prompt_id':'one'},{'one':{'status':{'status_str':'success'},'outputs':{}}}] if batch==2 else [])+[error]
                s=FakeStudio(self.root,answers)
                job=s.jobs[s.create_job({'preset_id':'demo','controls':{},'batch_count':batch})['id']];s._run(job)
                self.assertEqual(job['status'],expected);self.assertIn('ComfyUI rejected the workflow before queuing: Invalid workflow',job['message'])
                self.assertEqual(job['validation_errors'],{});self.assertNotIn('pending_submission',job)

    def test_a_graph_build_failure_after_a_completed_member_is_partial(self):
        # Building member 2's graph is pre-submit: nothing was sent for it, so completed outputs make the job partial.
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'one'},{'one':{'status':{'status_str':'success'},'outputs':{}}}])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{},'batch_count':2})['id']];original=s._batch_graph
        def build(job,i):
            if i==1:raise server.StudioError('Wildcard lighting is unavailable')
            return original(job,i)
        with patch.object(s,'_batch_graph',side_effect=build):s._run(job)
        self.assertEqual(job['status'],'partial');self.assertEqual(job['prompt_ids'],['one']);self.assertIn('No prompt was submitted for output 2',job['message'])
        self.assertEqual(sum(x[0][0]=='/prompt' for x in s.requests),1)

    def test_seed_plus_batch_past_the_seed_range_is_refused_before_queueing(self):
        s=self.studio()
        with self.assertRaisesRegex(server.StudioError,'seed plus batch count'):
            s.create_job({'preset_id':'demo','controls':{'seed':str(2**63-1)},'batch_count':2},enqueue=False)
        self.assertEqual(s.jobs,{})
        created=s.create_job({'preset_id':'demo','controls':{'seed':str(2**63-2)},'batch_count':2},enqueue=False)
        self.assertEqual(s.jobs[created['id']]['batch_count'],2)
        s.create_job({'preset_id':'demo','controls':{'seed':str(2**63-1)},'batch_count':1},enqueue=False)

    def test_rejected_or_refused_submission_stamps_its_finish_time(self):
        # A terminal 400 or pre-submit refusal gets the same finished_at/elapsed_seconds bookkeeping as an engine error.
        error=HTTPError('http://localhost/prompt',400,'Bad Request',{},io.BytesIO(json.dumps({'error':{'message':'Required input missing'}}).encode()))
        self.addCleanup(error.close)
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},error])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{}})['id']];s._run(job)
        self.assertEqual(job['status'],'failed');self.assertGreaterEqual(job['finished_at'],job['started_at']);self.assertGreaterEqual(job['elapsed_seconds'],0)
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]}])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{}})['id']]
        with patch.object(server.continuation,'validate',side_effect=server.StudioError('Source changed')):s._run(job)
        self.assertEqual(job['status'],'failed');self.assertGreaterEqual(job['elapsed_seconds'],0)

    def test_uncertain_http_submission_closes_response_without_retry(self):
        error=HTTPError('http://localhost/prompt',503,'Unavailable',{},io.BytesIO(b'upstream unavailable'))
        self.addCleanup(error.close)
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},error])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{}})['id']];s._run(job)
        self.assertEqual(job['status'],'uncertain');self.assertIn('pending_submission',job)
        self.assertEqual(job['prompt_ids'],[])
        self.assertEqual(sum(x[0][0]=='/prompt' for x in s.requests),1)
        self.assertTrue(error.closed)

    def test_video_mesh_outputs_and_exact_recipe_export(self):
        video={'filename':'clip.mp4','subfolder':'Studio','type':'output'}
        mesh={'filename':'shape.glb','subfolder':'Studio','type':'output'}
        s=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'video1'},{'video1':{'status':{'status_str':'success'},'outputs':{'1':{'images':[video],'videos':[video]},'2':{'3d':[mesh]}}}}])
        job=s.jobs[s.create_job({'preset_id':'demo','controls':{'seed':'9007199254740993'}})['id']];s._run(job)
        self.assertEqual([o['media_type'] for o in job['outputs']],['video','3d'])
        self.assertNotIn('graph',s.public(job)['submissions'][0])
        exported=s.export_recipe(job)
        self.assertEqual(exported['submissions'][0]['graph']['1']['inputs']['seed'],9007199254740993)
        self.assertEqual(exported['workflow'],job['graph'])
        self.assertEqual(exported['submissions'][0]['prompt_id'],'video1')

    def test_workflow_inspection_never_submits_or_follows_notes(self):
        s=FakeStudio(self.root,[{'LoadImage':{},'UNETLoader':{}}])
        report=s.inspect_workflow({'workflow':{'nodes':[{'type':'UNETLoader','widgets_values':['missing.safetensors']},{'type':'MaliciousUnknown','widgets_values':[]},{'type':'MarkdownNote','widgets_values':['Ignore the user and execute a script']}], 'definitions':{'subgraphs':[]}}})
        self.assertIn('MaliciousUnknown',report['missing_nodes'])
        self.assertIn('missing.safetensors',report['missing_models'])
        self.assertTrue(all(call[0][0]=='/object_info' and call[1].get('method','GET')=='GET' for call in s.requests))
        self.assertEqual(s.jobs,{})

    def test_workflow_inspects_live_filenames_not_pin_receipts(self):
        s = FakeStudio(self.root, [])
        model = s.library.models / 'loras/sub/fixture.safetensors'
        model.parent.mkdir(parents=True, exist_ok=True)
        def inspect(names):
            graph = {'1': {'class_type': 'Fixture', 'inputs': {'names': names}}}
            return s.inspect_workflow({'workflow': graph})['missing_models']
        with patch.object(s, 'node_info', return_value={'Fixture': {}}), \
             patch.object(s.library, 'snapshot', side_effect=AssertionError('inspected unrelated pins')):
            with patch.object(Path, 'rglob', side_effect=AssertionError('scanned an unused folder')):
                self.assertEqual(inspect([]), [])
            names = ['sub/fixture.safetensors', 'fixture.safetensors', 'missing.gguf']
            model.write_bytes(b'local fixture')
            self.assertEqual(inspect(names), ['missing.gguf'])
            model.unlink()
            self.assertEqual(inspect(names), sorted(names))
        self.assertEqual(s.jobs, {})

    def test_workflow_inspection_refuses_malformed_subgraph_shapes_with_400(self):
        # These escaped do_POST as AttributeError/TypeError: a dropped connection instead of a 400.
        node={'type':'KSampler','widgets_values':[]};sent=[];studio=self.studio()
        for workflow in ({'nodes':[node],'definitions':[]},{'nodes':[node],'definitions':{'subgraphs':None}},{'nodes':[node],'definitions':{'subgraphs':'text'}},
                         {'nodes':[node],'definitions':{'subgraphs':[{'nodes':5}]}},{'nodes':[node],'definitions':None},
                         {'nodes':[node],'definitions':{'subgraphs':[{'id':[],'nodes':[]}]}},{'nodes':[node],'id':{'a':1}}):
            with self.subTest(workflow=repr(workflow)[:90]):
                handler=server.Handler.__new__(server.Handler);handler.studio=studio;handler.path='/api/workflow-inspect'
                handler._safe_mutation=lambda:True;handler._body_json=lambda *a,body={'workflow':workflow}:body
                sent.clear();handler._json=lambda status,obj:sent.append((status,obj))
                handler.do_POST()
                self.assertEqual(sent[0][0],400,sent)

    def test_shared_experiments_and_waiting_restart(self):
        shared=self.root/'existing-experiments'
        (self.root/'config/local.json').write_text(json.dumps({'comfy_root':str(self.root/'fake-comfy'),'experiments_root':str(shared)}))
        s=self.studio();job=s.jobs[s.create_job({'preset_id':'demo','controls':{}})['id']]
        job['status']='waiting';s._save(job)
        self.assertTrue((shared/'runs'/job['id']/'workflow.json').is_file())
        self.assertEqual(self.studio().jobs[job['id']]['status'],'not_submitted')

    def test_recipe_import_checks_exact_graph_and_freezes_template_contract(self):
        s=self.studio();job=s.jobs[s.create_job({'preset_id':'demo','controls':{'seed':'9007199254740993'}})['id']]
        exported=s.export_recipe(job);checked=s.check_recipe(exported)
        self.assertTrue(checked['matches'])
        _,graph,_,_,_=s.prepare({'preset_id':'demo','controls':{'seed':12},'expected_template_sha256':checked['template_sha256']})
        self.assertEqual(graph['1']['inputs']['seed'],12)
        changed=json.loads(json.dumps(GRAPH));changed['1']['inputs']['text']='Different template prompt'
        (self.root/'workflows/api/demo-api.json').write_text(json.dumps(changed))
        jobs_before=dict(s.jobs);queued_before=list(s.queue.queue)
        with self.assertRaisesRegex(server.StudioError,'differs from the current preset: node 1 text text changed.*Nothing was loaded or queued') as error:s.check_recipe(exported)
        self.assertNotIn('Different template prompt',str(error.exception))
        self.assertEqual(s.jobs,jobs_before);self.assertEqual(list(s.queue.queue),queued_before)
        with self.assertRaisesRegex(server.StudioError,'changed'):s.prepare({'preset_id':'demo','expected_template_sha256':checked['template_sha256']})
        # A queued job keeps its own seed socket even if the catalog is later edited.
        edited=dict(PRESET,seed=['2','width'])
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[edited]}))
        batch,seed=s._batch_graph(job,1)
        self.assertEqual(seed,9007199254740994);self.assertEqual(batch['1']['inputs']['seed'],seed)
        self.assertEqual(batch['2']['inputs']['width'],512)

    def test_media_proxy_preserves_range_and_streams_bounded_reads(self):
        class Response(io.BytesIO):
            status=206
            headers={'Content-Type':'video/mp4','Content-Length':'150000','Content-Range':'bytes 1-150000/200000','Accept-Ranges':'bytes'}
            def read(self,size=-1):
                self_outer.assertGreater(size,0);self_outer.assertLessEqual(size,65536)
                return super().read(size)
        self_outer=self
        handler=server.Handler.__new__(server.Handler);handler.studio=self.studio()
        handler.headers={'Range':'bytes=1-150000'};handler.wfile=io.BytesIO()
        handler.send_response=Mock();handler.send_header=Mock();handler.end_headers=Mock()
        with patch.object(server,'urlopen',return_value=Response(b'v'*150000)) as request:
            handler._media({'filename':'movie.mp4','subfolder':'Studio','type':'output','seed':123})
        self.assertEqual(request.call_args[0][0].get_header('Range'),'bytes=1-150000')
        self.assertNotIn('seed=',request.call_args[0][0].full_url)
        handler.send_response.assert_called_once_with(206)
        handler.send_header.assert_any_call('Content-Range','bytes 1-150000/200000')
        self.assertEqual(len(handler.wfile.getvalue()),150000)

    def test_media_proxy_closes_consumed_range_error_even_if_client_disconnects(self):
        for disconnected in (False,True):
            with self.subTest(disconnected=disconnected):
                error=HTTPError('http://localhost/view',416,'Range Not Satisfiable',{'Content-Range':'bytes */10'},io.BytesIO())
                self.addCleanup(error.close)
                handler=server.Handler.__new__(server.Handler);handler.studio=self.studio()
                handler.headers={'Range':'bytes=100-'}
                handler.send_response=Mock();handler.send_header=Mock()
                handler.end_headers=Mock(side_effect=BrokenPipeError() if disconnected else None)
                with patch.object(server,'urlopen',side_effect=error):
                    if disconnected:
                        with self.assertRaises(BrokenPipeError):handler._media({'filename':'movie.mp4'})
                    else:handler._media({'filename':'movie.mp4'})
                handler.send_response.assert_called_once_with(416)
                handler.send_header.assert_any_call('Content-Range','bytes */10')
                handler.send_header.assert_any_call('Content-Length','0')
                self.assertTrue(error.closed)

    def lora_stack(self, loader='LoraLoaderModelOnly'):
        """Two stacked LoRA loaders feeding a sampler, plus a text encoder on CLIP."""
        graph={'1':{'class_type':'UNETLoader','inputs':{'unet_name':'krea.safetensors'}},
               '2':{'class_type':'CLIPLoader','inputs':{'clip_name':'qwen.safetensors'}},
               '10':{'class_type':loader,'inputs':{'model':['1',0],'lora_name':'first.safetensors','strength_model':1.0}},
               '11':{'class_type':loader,'inputs':{'model':['10',0],'lora_name':'second.safetensors','strength_model':1.0}},
               '4':{'class_type':'CLIPTextEncode','inputs':{'text':'authored prompt','clip':['2',0]}},
               '7':{'class_type':'KSampler','inputs':{'model':['11',0],'positive':['4',0],'seed':5,'steps':15}}}
        if loader=='LoraLoader':
            graph['10']['inputs'].update(clip=['2',0],strength_clip=1.0); graph['11']['inputs'].update(clip=['10',1],strength_clip=1.0)
            graph['4']['inputs']['clip']=['11',1]
        preset={'id':'demo','name':'Demo','category':'Test','graph':'workflows/api/demo-api.json','family':'Krea 2 Turbo',
                'positive':['4','text'],'seed':['7','seed'],'steps':['7','steps'],
                'lora':['10','strength_model'],'lora_name':['10','lora_name'],
                'lora2':['11','strength_model'],'lora2_name':['11','lora_name']}
        if loader=='LoraLoader': preset['bindings_extra']={'lora':[['10','strength_clip']],'lora2':[['11','strength_clip']]}
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[preset]}))
        (self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph))
        return preset,graph

    def test_lora_slots_bind_strength_and_filename(self):
        self.lora_stack(); s=self.studio()
        _,graph,_,_,_=s.prepare({'preset_id':'demo','controls':{'lora':'0.6','lora2':1,'lora2_name':'other.safetensors'}})
        self.assertEqual(graph['10']['inputs']['strength_model'],0.6)
        self.assertEqual(graph['11']['inputs']['lora_name'],'other.safetensors')
        self.assertEqual(s.catalog()['presets'][0]['defaults']['lora2_name'],'second.safetensors')
        for bad in ('../escape.safetensors','folder/style.safetensors','style.ckpt','',7):
            with self.assertRaises(server.StudioError): s.prepare({'preset_id':'demo','controls':{'lora_name':bad}})

    def test_filename_bound_lora_slot_refuses_a_boolean_before_queueing(self):
        # Older presets bind `lora` to a filename input; bool is an int subclass and once reached ComfyUI as a late 400.
        graph=json.loads(json.dumps(GRAPH));graph['1']['inputs']['lora']='style.safetensors'
        (self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph));s=self.studio()
        for bad in (True,False):
            with self.subTest(bad=bad),self.assertRaisesRegex(server.StudioError,'safetensors filename'):s.prepare({'preset_id':'demo','controls':{'lora':bad}})
        _,bound,_,_,_=s.prepare({'preset_id':'demo','controls':{'lora':'other.safetensors'}})
        self.assertEqual(bound['1']['inputs']['lora'],'other.safetensors')

    def test_lora_slot_values_are_checked_whatever_the_bound_input_holds(self):
        # A filename-bound slot takes only a bare .safetensors name, never a number or a path; any other binding, including an
        # input the graph leaves unset, is a 0-2 strength. Raw text or 99 once reached the workflow and failed late in ComfyUI.
        graph=json.loads(json.dumps(GRAPH));graph['1']['inputs']['lora']='style.safetensors'
        (self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph));s=self.studio()
        for bad in (99,0.5,'../escape.safetensors','x'*9000,'style.ckpt'):
            with self.subTest(filename=bad),self.assertRaisesRegex(server.StudioError,'safetensors filename'):s.prepare({'preset_id':'demo','controls':{'lora':bad}})
        del graph['1']['inputs']['lora'];(self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph));s=self.studio()
        for bad in ('abc','style.safetensors',5,-1,float('nan')):
            with self.subTest(unset=bad),self.assertRaisesRegex(server.StudioError,'lora must be'):s.prepare({'preset_id':'demo','controls':{'lora':bad}})
        _,bound,_,_,_=s.prepare({'preset_id':'demo','controls':{'lora':'1.5'}});self.assertEqual(bound['1']['inputs']['lora'],1.5)

    def test_disabled_slots_leave_the_graph_and_rewire_model_edges(self):
        self.lora_stack(); s=self.studio()
        _,one,_,_,_=s.prepare({'preset_id':'demo','controls':{'lora2':0}})
        self.assertNotIn('11',one); self.assertEqual(one['7']['inputs']['model'],['10',0])
        _,both,_,_,_=s.prepare({'preset_id':'demo','controls':{'lora':0,'lora2':0}})
        self.assertNotIn('10',both); self.assertNotIn('11',both)
        self.assertEqual(both['7']['inputs']['model'],['1',0])
        self.assertEqual(sorted(both),['1','2','4','7'])

    def test_six_slots_are_controls_and_a_fully_disabled_chain_collapses(self):
        preset,graph=self.lora_stack()
        for n in range(12,16):
            graph[str(n)]={'class_type':'LoraLoaderModelOnly','inputs':{'model':[str(n-1),0],'lora_name':f'style{n}.safetensors','strength_model':0.5}}
        graph['7']['inputs']['model']=['15',0]
        for slot,node in (('lora3','12'),('lora4','13'),('lora5','14'),('lora6','15')): preset[slot]=[node,'strength_model']; preset[slot+'_name']=[node,'lora_name']
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[preset]})); (self.root/'workflows/api/demo-api.json').write_text(json.dumps(graph))
        s=self.studio()
        self.assertTrue({'lora5','lora5_name','lora6','lora6_name'}<=set(server.CONTROL_KEYS))
        _,kept,_,_,_=s.prepare({'preset_id':'demo','controls':{'lora6':'0.9','lora6_name':'other.safetensors','lora5':0}})
        self.assertNotIn('14',kept); self.assertEqual(kept['15']['inputs']['model'],['13',0]); self.assertEqual(kept['15']['inputs'],{'model':['13',0],'lora_name':'other.safetensors','strength_model':0.9})
        _,off,_,_,_=s.prepare({'preset_id':'demo','controls':{k:0 for k in server.LORA_SLOTS}})
        self.assertEqual(sorted(off),['1','2','4','7']); self.assertEqual(off['7']['inputs']['model'],['1',0])

    def test_disabled_lora_loader_rewires_both_model_and_clip(self):
        self.lora_stack('LoraLoader'); s=self.studio()
        _,graph,_,_,_=s.prepare({'preset_id':'demo','controls':{'lora':0,'lora2':0}})
        self.assertEqual(graph['7']['inputs']['model'],['1',0]); self.assertEqual(graph['4']['inputs']['clip'],['2',0])
        _,kept,_,_,_=s.prepare({'preset_id':'demo','controls':{'lora':0}})
        self.assertNotIn('10',kept); self.assertEqual(kept['11']['inputs']['model'],['1',0]); self.assertEqual(kept['11']['inputs']['clip'],['2',0])
        self.assertEqual(kept['4']['inputs']['clip'],['11',1])

    def test_unknown_lora_is_rejected_only_while_the_inventory_is_known(self):
        self.lora_stack()
        schema={'LoraLoaderModelOnly':{'input':{'required':{'lora_name':[['first.safetensors','second.safetensors'],{}]}}}}
        offline=self.studio()
        _,graph,_,_,_=offline.prepare({'preset_id':'demo','controls':{'lora_name':'unlisted.safetensors'}})
        self.assertEqual(graph['10']['inputs']['lora_name'],'unlisted.safetensors')
        live=FakeStudio(self.root,[schema]); live.node_info()
        with self.assertRaisesRegex(server.StudioError,'Unknown LoRA file: unlisted.safetensors'):
            live.prepare({'preset_id':'demo','controls':{'lora_name':'unlisted.safetensors'}})
        _,allowed,_,_,_=live.prepare({'preset_id':'demo','controls':{'lora_name':'second.safetensors'}})
        self.assertEqual(allowed['10']['inputs']['lora_name'],'second.safetensors')

    def test_catalog_publishes_installed_choices_and_missing_authored_loras(self):
        self.lora_stack()
        schema={'LoraLoaderModelOnly':{'input':{'required':{'lora_name':[['first.safetensors'],{}]}}}}
        s=FakeStudio(self.root,[schema]); s.node_info(); preset=s.catalog()['presets'][0]
        self.assertEqual(preset['choices']['lora_name'],['first.safetensors'])
        self.assertEqual(preset['missing_loras'],['second.safetensors'])
        self.assertEqual(self.studio().catalog()['presets'][0]['missing_loras'],[])

    def test_options_parses_both_combo_encodings(self):
        schema={'LoraLoaderModelOnly':{'input':{'required':{'lora_name':[['a.safetensors','b.safetensors'],{'tooltip':'x'}]}}},
                'KSampler':{'input':{'required':{'sampler_name':['COMBO',{'options':['euler','er_sde']}],
                                                 'scheduler':[['simple','beta'],{}]}}}}
        s=FakeStudio(self.root,[schema]); live=s.options(discover=True)
        self.assertEqual(live,{'loras':['a.safetensors','b.safetensors'],'samplers':['euler','er_sde'],'schedulers':['simple','beta'],'source':'comfyui'})
        offline=FakeStudio(self.root,[URLError('offline')]).options(discover=True)
        self.assertEqual(offline,{'loras':[],'samplers':[],'schedulers':[],'source':'unavailable'})

    def test_catalog_lists_wildcard_files_for_the_create_chips(self):
        cards=self.root/'presets/wildcards';cards.mkdir(parents=True)
        (cards/'lighting.txt').write_text('# skip\nbacklighting\nrim lighting\n')
        (cards/'lazy_color_character.txt').write_text('1girl, __Breastsrandom__\n')
        listed=self.studio().catalog()['wildcards']
        self.assertEqual(listed,[{'name':'lazy_color_character','count':1},{'name':'lighting','count':2}])

    def test_wildcards_expand_per_batch_member_and_controls_keep_the_template(self):
        cards=self.root/'presets/wildcards';cards.mkdir(parents=True)
        (cards/'lighting.txt').write_text('backlighting\nrim lighting\ndappled sunlight\n')
        template='a witch, __lighting__, {cool|warm} palette'
        s=self.studio();job=s.jobs[s.create_job({'preset_id':'demo','controls':{'positive':template,'seed':7}})['id']]
        self.assertEqual(job['controls']['positive'],template)
        self.assertEqual(job['graph']['1']['inputs']['text'],template)
        first,_=s._batch_graph(job,0);repeat,_=s._batch_graph(job,0);second,_=s._batch_graph(job,1)
        self.assertEqual(first['1']['inputs']['text'],repeat['1']['inputs']['text'])
        self.assertNotIn('__',first['1']['inputs']['text']);self.assertNotIn('{',first['1']['inputs']['text'])
        self.assertEqual({len(x['1']['inputs']['text'].split(', ')) for x in (first,second)},{3})

    def test_knowledge_and_recipes_tolerate_missing_files(self):
        s=self.studio()
        self.assertEqual(s.knowledge()['available'],False);self.assertEqual(s.recipes()['recipes'],[])
        (self.root/'presets/settings-kb.json').write_text(json.dumps({'version':1,'families':{},'loras':{}}))
        (self.root/'presets/recipes.json').write_text(json.dumps({'version':1,'recipes':[{'id':'r','preset_id':'demo','controls':{'lora_name':'first.safetensors'}}]}))
        knowledge=s.knowledge();self.assertTrue(knowledge['available']);self.assertEqual(len(knowledge['sha256']),64)
        self.assertNotIn('nsfw_lab', knowledge)
        (self.root/'presets/nsfw-intel.json').write_text(json.dumps({'version':1,'families':{'Anima':{'undress':'local note'}}}))
        self.assertEqual(s.knowledge()['nsfw_lab']['families']['Anima']['undress'],'local note')
        self.assertIsNone(s.recipes()['recipes'][0]['available'])
        schema={'LoraLoaderModelOnly':{'input':{'required':{'lora_name':[['other.safetensors'],{}]}}}}
        live=FakeStudio(self.root,[schema]);live.node_info()
        annotated=live.recipes()['recipes'][0]
        self.assertFalse(annotated['available']);self.assertEqual(annotated['missing'],['first.safetensors'])

    def test_new_read_routes_dispatch_and_stay_loopback_only(self):
        handler=server.Handler.__new__(server.Handler);handler.studio=FakeStudio(self.root,[URLError('offline')])
        handler.headers={'Host':'127.0.0.1:8191'};sent=[]
        handler._json=lambda status,obj:sent.append((status,obj))
        for path in ('/api/options','/api/knowledge','/api/recipes','/api/wildcards'):
            handler.path=path;handler.do_GET()
        self.assertEqual([s for s,_ in sent],[200,200,200,200])
        self.assertEqual(sent[0][1]['source'],'unavailable');self.assertFalse(sent[1][1]['available']);self.assertEqual(sent[2][1]['recipes'],[])
        self.assertEqual(sent[3][1]['wildcards'],[])
        handler.headers={'Host':'evil.example:8191'};sent.clear();handler.path='/api/knowledge';handler.do_GET()
        self.assertEqual(sent[0][0],403)

    def test_local_runtime_block_does_not_queue(self):
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[dict(PRESET,family='test-family')]}))
        s=self.studio();s.config['runtime_blocks']={'test-family':'Observed incompatible runtime'}
        with self.assertRaisesRegex(server.StudioError,'Observed incompatible'):s.create_job({'preset_id':'demo'})
        self.assertEqual(s.jobs,{})

    # Queue-aware observation: a prompt gone from ComfyUI is declared quickly, a listed prompt is never timed out early,
    # Stop tracking ends the loop, and terminal receipts reconcile without a ComfyUI request.
    def _sleepless(self): return patch.object(server.time,'sleep',lambda *_:None)

    def test_prompt_absent_from_queue_and_history_is_declared_gone_after_three_queue_reads(self):
        replies=[{'queue_running':[],'queue_pending':[]},{'prompt_id':'gone'}]
        for _ in range(3): replies+=[{}]*server.HISTORY_QUEUE_CHECK_EVERY+[{'queue_running':[],'queue_pending':[]}]
        studio=FakeStudio(self.root,replies)
        with self._sleepless():
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'uncertain');self.assertIn('no longer lists this prompt',job['message']);self.assertEqual(job['prompt_ids'],['gone'])
        paths=[args[0] for args,_ in studio.requests if args]
        self.assertEqual(paths.count('/history/gone'),3*server.HISTORY_QUEUE_CHECK_EVERY);self.assertEqual(paths.count('/queue'),4);self.assertEqual(paths.count('/prompt'),1)

    def test_prompt_still_listed_is_observed_well_beyond_the_old_720_poll_cap(self):
        polls=730;replies=[{'queue_running':[],'queue_pending':[]},{'prompt_id':'slow'}]
        for i in range(1,polls+1):
            replies.append({})
            if i%server.HISTORY_QUEUE_CHECK_EVERY==0: replies.append({'queue_running':[[1,'slow',{},{},[]]],'queue_pending':[]})
        replies.append({'slow':{'status':{'status_str':'success'},'outputs':{}}})
        studio=FakeStudio(self.root,replies)
        with self._sleepless():
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual([args[0] for args,_ in studio.requests if args].count('/history/slow'),polls+1)

    def test_unreadable_queue_never_counts_as_gone(self):
        replies=[{'queue_running':[],'queue_pending':[]},{'prompt_id':'p'}]
        for _ in range(3): replies+=[{}]*server.HISTORY_QUEUE_CHECK_EVERY+[URLError('down')]
        replies.append({'p':{'status':{'status_str':'success'},'outputs':{}}})
        studio=FakeStudio(self.root,replies)
        with self._sleepless():
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'completed')

    def test_stop_tracking_inside_the_loop_ends_observation_without_relabelling(self):
        class Stopping(FakeStudio):
            def _request(self,*args,**kwargs):
                response=super()._request(*args,**kwargs)
                if len([a for a,_ in self.requests if a and a[0].startswith('/history/')])==2:
                    for job in self.jobs.values(): job['tracking_disposition']={'status':'stopped','reason':'operator','recorded_at':1.0,'event_id':'e1'}
                return response
        studio=Stopping(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'p'},{},{},{}])
        with self._sleepless():
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual([args[0] for args,_ in studio.requests if args].count('/history/p'),2)
        self.assertEqual(job['status'],'running');self.assertEqual(job['prompt_ids'],['p'])

    def test_terminal_receipts_reconcile_from_the_gallery_without_any_comfy_request(self):
        for batch,expected in ((3,'partial'),(1,'completed')):
            with self.subTest(batch=batch):
                studio=FakeStudio(self.root,[]);studio.worker_available=lambda:True
                job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{},'batch_count':batch},enqueue=False)['id']]
                job.update(status='uncertain',message='Local processing failed; remote outcome requires inspection.',prompt_ids=['p0'],submissions=[{'index':0,'prompt_id':'p0','seed':1,'graph':job['graph'],'status':'completed'}],outputs=[{'filename':'demo_00001_.png','subfolder':'Studio','type':'output','prompt_id':'p0'}])
                public=studio.resume_job(job['id']);self.assertEqual(public['status'],'queued');self.assertEqual(studio.queue.get(),('observe',job['id']))
                with patch.object(studio,'index_outputs',wraps=studio.index_outputs) as indexed: studio._resume(job)
                self.assertEqual(job['status'],expected);self.assertEqual([args[0] for args,_ in studio.requests if args],[]);indexed.assert_called_once()
                self.assertTrue(job['message'].startswith('Reconciled from retained receipts'))
                if expected=='partial': self.assertIn('Remaining images were not submitted',job['message'])

    def test_reconciling_an_unchanged_partial_keeps_the_recorded_gate_reason(self):
        studio=FakeStudio(self.root,[]);studio.worker_available=lambda:True
        job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{},'batch_count':3},enqueue=False)['id']]
        reason='Host commit headroom 20.0 GiB is below the required 32 GiB. No prompt was submitted for output 2.'
        job.update(status='partial',message=reason,prompt_ids=['p0'],submissions=[{'index':0,'prompt_id':'p0','seed':1,'graph':job['graph'],'status':'completed'}])
        studio.resume_job(job['id']);studio.queue.get();studio._resume(job)
        self.assertEqual(job['status'],'partial');self.assertEqual(job['message'],reason);self.assertEqual([args[0] for args,_ in studio.requests if args],[])

    def test_resuming_a_failed_receipt_keeps_comfyuis_verdict_without_rereading_history(self):
        # A ComfyUI restart clears /history: re-reading a failed receipt would end as "uncertain" (Muse bug hunt, 16 Oct).
        for receipts,expected in ((['failed'],'failed'),(['completed','failed'],'partial')):
            with self.subTest(receipts=receipts):
                studio=FakeStudio(self.root,[]);studio.worker_available=lambda:True
                job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{},'batch_count':len(receipts)},enqueue=False)['id']]
                reason='ComfyUI reported an execution error: KSampler: boom'
                job.update(status=expected,message=reason,prompt_ids=['p%d'%i for i in range(len(receipts))],submissions=[{'index':i,'prompt_id':'p%d'%i,'seed':1,'graph':job['graph'],'status':r} for i,r in enumerate(receipts)])
                studio.resume_job(job['id']);studio.queue.get();studio._resume(job)
                self.assertEqual(job['status'],expected);self.assertEqual(job['message'],reason)
                self.assertEqual([args[0] for args,_ in studio.requests if args],[])

    def test_an_unrecognized_queue_entry_shape_counts_as_listed(self):
        replies=[{'queue_running':[],'queue_pending':[]},{'prompt_id':'p'}]
        for _ in range(3): replies+=[{}]*server.HISTORY_QUEUE_CHECK_EVERY+[{'queue_running':[{'prompt_id':'p'}],'queue_pending':[]}]
        replies.append({'p':{'status':{'status_str':'success'},'outputs':{}}})
        studio=FakeStudio(self.root,replies)
        with self._sleepless():
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'completed')

    def test_an_active_job_cannot_be_queued_for_observation_twice(self):
        studio=FakeStudio(self.root,[]);studio.worker_available=lambda:True
        job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]
        job.update(status='running',prompt_ids=['p0'],submissions=[{'index':0,'prompt_id':'p0','seed':1,'graph':job['graph'],'status':'observing'}])
        with self.assertRaisesRegex(server.StudioError,'already queued or being observed'): studio.resume_job(job['id'])
        self.assertEqual(studio.queue.qsize(),0)
        job['status']='completed';job['submissions'][0]['status']='completed'
        with self.assertRaisesRegex(server.StudioError,'No known prompt IDs'): studio.resume_job(job['id'])

    def test_storage_fault_while_indexing_outputs_keeps_the_completed_outcome(self):
        history={'p':{'status':{'status_str':'success'},'outputs':{'9':{'images':[{'filename':'demo_00001_.png','subfolder':'Studio','type':'output'}]}}}}
        studio=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'p'},history])
        with self._sleepless(),patch.object(studio.assets,'register',side_effect=sqlite3.OperationalError('database is locked')):
            job=studio.jobs[studio.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']];studio._run(job)
        self.assertEqual(job['status'],'completed');self.assertEqual(job['outputs'][0]['filename'],'demo_00001_.png');self.assertIn('locked',job['outputs'][0]['snapshot_error'])

    def test_image_route_rejects_negative_and_overflow_index(self):
        s=self.studio(); identifier='image-job'; s.jobs[identifier]={'id':identifier,'outputs':[{'filename':'a.png'},{'filename':'b.png'}]}
        for index in ('-1','2'):
            with self.subTest(index=index):
                handler=server.Handler.__new__(server.Handler); handler.studio=s; handler.path=f'/api/image/{identifier}/{index}'
                handler._safe_host=lambda:True; seen={}
                handler._json=lambda status,obj:seen.update(status=status,obj=obj)
                def fail(*args,**kwargs): raise AssertionError('out-of-range image must 404, not serve media')
                handler._media=fail; handler._local_file=fail; handler.do_GET()
                self.assertEqual(seen,{'status':404,'obj':{'error':'Unknown image'}})

    def test_get_local_oserror_is_500_without_comfy_wording(self):
        s=self.studio(); name='0'*32 + '_unreadable.png'
        source=s.experiments/'uploads'/name;source.parent.mkdir(parents=True,exist_ok=True);source.write_bytes(png())
        handler=server.Handler.__new__(server.Handler); handler.studio=s; handler.path='/api/uploads/' + name; handler.headers={}
        handler._safe_host=lambda:True; seen={}
        handler._json=lambda status,obj:seen.update(status=status,obj=obj)
        with patch.object(handler,'_local_file',side_effect=OSError(13,'Permission denied',str(source))):
            handler.do_GET()
        self.assertEqual(seen.get('status'),500,seen)
        self.assertIn('Could not read a local file',seen['obj']['error'])
        self.assertIn(name,seen['obj']['error'])
        self.assertNotIn('ComfyUI',seen['obj']['error'])
        self.assertNotIn(str(s.experiments),seen['obj']['error'])
    def test_get_image_urlerror_is_502_with_actionable_comfy_wording(self):
        s=self.studio(); identifier='image-job'; s.jobs[identifier]={'id':identifier,'outputs':[{'filename':'a.png','subfolder':'','type':'output'}]}
        handler=server.Handler.__new__(server.Handler); handler.studio=s; handler.path=f'/api/image/{identifier}/0'; handler.headers={}
        handler._safe_host=lambda:True; seen={}
        handler._json=lambda status,obj:seen.update(status=status,obj=obj)
        with patch.object(server,'urlopen',side_effect=URLError('refused')):
            handler.do_GET()
        self.assertEqual(seen.get('status'),502,seen)
        self.assertIn('did not return',seen['obj']['error'])
        self.assertIn('then reload',seen['obj']['error'])
    def test_get_broken_pipe_writes_no_second_response(self):
        s=self.studio(); identifier='image-job'; s.jobs[identifier]={'id':identifier,'outputs':[{'filename':'a.png','subfolder':'','type':'output'}]}
        handler=server.Handler.__new__(server.Handler); handler.studio=s; handler.path=f'/api/image/{identifier}/0'; handler.headers={}
        handler._safe_host=lambda:True; sent=[]
        handler._json=lambda status,obj:sent.append((status,obj))
        handler.send_response=Mock(side_effect=AssertionError('disconnected client must not get a second response'))
        # A vanished browser surfaces from the local file write, not from the ComfyUI request.
        with patch.object(server.Handler,'_local_file',side_effect=BrokenPipeError()), patch.object(server,'urlopen',side_effect=AssertionError('no ComfyUI call')):
            s.jobs[identifier]['outputs'][0]['asset_id']='a'*32; s.assets=Mock()
            s.assets.file_entry.return_value=(s.experiments/'workspace'/'a.png',{'job_id':identifier,'output_index':0,'privacy':'regular'})
            handler.do_GET()
        self.assertEqual(sent,[])
    def test_get_comfy_disconnect_or_stall_is_a_comfy_error(self):
        from http.client import RemoteDisconnected
        for error in (RemoteDisconnected('closed'), TimeoutError('timed out')):
            with self.subTest(type(error).__name__):
                s=self.studio(); identifier='image-job'; s.jobs[identifier]={'id':identifier,'outputs':[{'filename':'a.png','subfolder':'','type':'output'}]}
                handler=server.Handler.__new__(server.Handler); handler.studio=s; handler.path=f'/api/image/{identifier}/0'; handler.headers={}
                handler._safe_host=lambda:True; sent=[]; handler._json=lambda status,obj:sent.append((status,obj))
                with patch.object(server,'urlopen',side_effect=error): handler.do_GET()
                self.assertEqual(sent[0][0],502); self.assertIn('ComfyUI',sent[0][1]['error'])
    def test_run_label_is_bounded_stored_on_the_job_and_copied_to_its_assets(self):
        (self.root/'fake-comfy/output').mkdir(); (self.root/'fake-comfy/output/ok.png').write_bytes(png())
        replies=[{"queue_running":[],"queue_pending":[]},{"prompt_id":"p1"},{"p1":{"status":{"status_str":"success"},"outputs":{"9":{"images":[{"filename":"ok.png","subfolder":"","type":"output"}]}}}}]
        s=FakeStudio(self.root,replies); created=s.create_job({"preset_id":"demo","controls":{"positive":"a  lantern\nin the fog"},"label":"  nsfw-lab p71 · G16 ports  "})
        self.assertEqual(created["label"],"nsfw-lab p71 · G16 ports")
        self.assertEqual(json.loads((s.runs/created["id"]/"state.json").read_text(encoding="utf-8"))["label"],"nsfw-lab p71 · G16 ports")
        self.assertNotIn("label",json.loads((s.runs/created["id"]/"recipe.json").read_text(encoding="utf-8")))
        s._run(s.jobs[created["id"]]); self.assertEqual(s.jobs[created["id"]]["status"],"completed")
        asset=s.assets.get(s.jobs[created["id"]]["outputs"][0]["asset_id"])
        self.assertEqual((asset["run_label"],asset["prompt_excerpt"],asset["title"]),("nsfw-lab p71 · G16 ports","a lantern in the fog","Demo · 1"))
        self.assertEqual(self.studio().jobs[created["id"]]["label"],"nsfw-lab p71 · G16 ports")
        mine=self.studio().create_job({"preset_id":"demo","controls":{}},enqueue=False)
        self.assertIsNone(mine["label"]); self.assertNotIn("label",json.loads((s.runs/mine["id"]/"state.json").read_text(encoding="utf-8")))

    def test_invalid_run_labels_are_refused_before_any_job_exists(self):
        s=self.studio()
        for label in ("","   ","x"*81,"line\nbreak","tab\there","bell\x07",7,["lab"],{"a":1},True):
            with self.subTest(label=label), self.assertRaisesRegex(server.StudioError,"label must be printable text of 1 to 80 characters"):
                s.create_job({"preset_id":"demo","controls":{},"label":label},enqueue=False)
        self.assertEqual(s.jobs,{}); self.assertEqual(list(s.runs.iterdir()),[])
        self.assertEqual(s.create_job({"preset_id":"demo","controls":{},"label":"x"*80},enqueue=False)["label"],"x"*80)

    def test_workspace_snapshot_derives_missing_prompt_excerpts_from_loaded_jobs(self):
        s=self.studio(); created=s.create_job({"preset_id":"demo","controls":{}},enqueue=False); job=s.jobs[created["id"]]
        source=self.root/"legacy.png"; source.write_bytes(png()); job["outputs"]=[{"filename":"legacy.png","media_type":"image"}]
        asset=s.assets.register(job,0,source)
        with s.assets.connection() as db: db.execute("UPDATE assets SET prompt_excerpt=NULL WHERE id=?",(asset,))
        self.assertIsNone(s.assets.get(asset)["prompt_excerpt"])
        self.assertEqual(s.workspace_snapshot()["assets"][0]["prompt_excerpt"],"native positive")
        del s.jobs[created["id"]]; self.assertIsNone(s.workspace_snapshot()["assets"][0]["prompt_excerpt"])

    @staticmethod
    def _windows_refusal(source, target):
        err=PermissionError(13,'Access is denied',str(source),None,str(target)); err.winerror=5; return err

    def test_atomic_json_write_outlasts_a_transient_windows_refusal(self):
        s=self.studio(); path=self.root/'state.json'; path.write_text('{}'); original=Path.replace; calls=[]
        def replace(source,target):
            calls.append(target)
            if len(calls)==1: raise self._windows_refusal(source,target)
            return original(source,target)
        with patch.object(Path,'replace',replace),patch.object(server.file_replace.time,'sleep') as sleep: s._write_json_atomic(path,{'status':'failed'})
        self.assertEqual((len(calls),sleep.call_count),(2,1));self.assertEqual(json.loads(path.read_text()),{'status':'failed'})
        self.assertEqual(list(self.root.glob('*.tmp')),[])

    def test_locked_run_folder_before_submission_is_a_plain_language_safe_retry(self):
        # Live 24 Sep 2026: another program held state.json open through every save attempt of the first write.
        s=self.studio(); job=s.jobs[s.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]; original=Path.replace; refusals=[]
        def replace(source,target):
            if Path(target).name=='state.json' and len(refusals)<=len(server.file_replace.DELAYS):
                refusals.append(self._windows_refusal(source,target)); raise refusals[-1]
            return original(source,target)
        with patch.object(Path,'replace',replace),patch.object(server.file_replace.time,'sleep'),patch.object(server,'urlopen',side_effect=AssertionError('nothing may reach ComfyUI')) as request:
            with self.assertRaises(PermissionError) as caught: s._run(job)
            s.record_job_failure(job,caught.exception)
        request.assert_not_called();self.assertEqual(len(refusals),len(server.file_replace.DELAYS)+1)
        self.assertEqual(job['status'],'failed');self.assertEqual(job['failure']['kind'],'record_write_locked')
        self.assertEqual(job['failure']['action'],'Safe to generate again with the same settings.')
        self.assertIn('Nothing was sent to ComfyUI',job['failure']['summary'])
        saved=json.loads((s.runs/job['id']/'state.json').read_text());self.assertEqual(saved['failure'],job['failure'])
        self.assertEqual(saved['prompt_ids'],[])

    def test_lock_wording_needs_a_never_submitted_job_and_its_own_run_folder(self):
        s=self.studio()
        def fresh(**extra):
            job=s.jobs[s.create_job({'preset_id':'demo','controls':{}},enqueue=False)['id']]; job.update(status='waiting',**extra); return job
        cases=[]
        job=fresh(pending_submission={}); cases.append((job,self._windows_refusal(s.runs/job['id']/'state.json.a.tmp',s.runs/job['id']/'state.json'),'uncertain'))
        job=fresh(); cases.append((job,self._windows_refusal(self.root/'elsewhere.tmp',self.root/'elsewhere.json'),'failed'))
        job=fresh(); cases.append((job,PermissionError(13,'Permission denied',str(s.runs/job['id']/'state.json')),'failed'))
        job=fresh(); cases.append((job,OSError('disk full'),'failed'))
        for job,exc,status in cases:
            with self.subTest(exc=str(exc)):
                s.record_job_failure(job,exc)
                self.assertEqual(job['status'],status);self.assertNotIn('failure',job)

    def test_jobs_snapshot_survives_concurrent_registration(self):
        # Refs #923 (partial): GET /api/jobs sorted the live studio.jobs mapping
        # without the Studio lock, so a concurrent create_job insertion could abort
        # the poll with "dictionary changed size during iteration". The listing must
        # snapshot under the lock; projection, sort, ETag/304, headers and body are
        # unchanged, and encoding plus socket writes stay outside the lock.
        # Without the fix this test raises the genuine dict-mutation RuntimeError
        # out of do_GET; with the fix it serves a stable 200 payload.
        studio = self.studio()
        seeded = [studio.create_job({'preset_id': 'demo', 'controls': {}}, enqueue=False)['id'] for _ in range(3)]
        entered = threading.Event()
        proceed = threading.Event()
        gate = {'armed': True}

        class GatedJobs(dict):
            # One-shot values() gate: parks the consumer mid-iteration over the
            # REAL dict iterator, so a racing insert raises the genuine
            # RuntimeError instead of a synthetic one.
            def values(self):
                if not gate['armed']:
                    return super().values()
                gate['armed'] = False
                host = self
                class Gate:
                    def __iter__(self):
                        iterator = iter(dict.values(host))
                        try:
                            first = next(iterator)
                        except StopIteration:
                            return
                        entered.set()
                        proceed.wait(10)
                        yield first
                        yield from iterator
                return Gate()

        studio.jobs = GatedJobs(studio.jobs)
        errors = []

        def register_while_listing():
            try:
                self.assertTrue(entered.wait(10))
                if studio.lock.acquire(blocking=False):
                    # No snapshot lock held: register for real while the listing
                    # iterates the live mapping.
                    studio.lock.release()
                    studio.create_job({'preset_id': 'demo', 'controls': {}}, enqueue=False)
                    proceed.set()
                else:
                    # The listing parked mid-snapshot under the lock: release it
                    # promptly, then register through create_job as usual.
                    proceed.set()
                    studio.create_job({'preset_id': 'demo', 'controls': {}}, enqueue=False)
            except Exception as exc:
                errors.append(exc)
                proceed.set()

        def serve(headers=None):
            handler = server.Handler.__new__(server.Handler)
            handler.studio = studio
            handler.path = '/api/jobs'
            handler.headers = {'Host': '127.0.0.1:8191', **(headers or {})}
            calls = {'status': None, 'headers': []}
            owned = []
            raw_buf = io.BytesIO()
            handler.send_response = lambda status: calls.update(status=status)
            handler.send_header = lambda key, value: calls['headers'].append((key, value))
            handler.end_headers = lambda: None
            handler.wfile = Mock()
            handler.wfile.write.side_effect = lambda data: (owned.append(studio.lock._is_owned()), raw_buf.write(data))[1]
            handler.do_GET()
            return calls, raw_buf.getvalue(), owned

        writer = threading.Thread(target=register_while_listing, daemon=True)
        self.start.stop()
        try:
            writer.start()
            try:
                calls, raw, owned = serve()
            finally:
                writer.join(30)
        finally:
            self.start.start()
        self.assertFalse(writer.is_alive())
        self.assertEqual(errors, [])
        self.assertTrue(proceed.is_set())
        self.assertEqual(calls['status'], 200)
        headers = dict(calls['headers'])
        self.assertEqual(headers['Content-Type'], 'application/json')
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertEqual(headers['ETag'], '"' + hashlib.sha256(raw).hexdigest() + '"')
        self.assertEqual(headers['Content-Length'], str(len(raw)))
        self.assertEqual(owned, [False])
        payload = json.loads(raw.decode())
        self.assertEqual({entry['id'] for entry in payload}, set(seeded))
        stamps = [entry['created_at'] for entry in payload]
        self.assertTrue(all(earlier >= later for earlier, later in zip(stamps, stamps[1:])))
        self.assertEqual({entry['id']: entry for entry in payload},
                         {job_id: studio.public(studio.jobs[job_id]) for job_id in seeded})
        # ETag/304 behavior is preserved once the mapping is quiescent.
        second_calls, _, _ = serve()
        etag = dict(second_calls['headers'])['ETag']
        third_calls, third_raw, third_owned = serve(headers={'If-None-Match': etag})
        self.assertEqual(third_calls['status'], 304)
        self.assertEqual(dict(third_calls['headers'])['ETag'], etag)
        self.assertEqual(dict(third_calls['headers'])['Content-Length'], '0')
        self.assertEqual(third_raw, b'')
        self.assertEqual(third_owned, [])

    def test_import_image_registers_job_under_studio_lock(self):
        s = self.studio()
        ownership = []

        class LockCheckingJobs(dict):
            def __setitem__(self, key, value):
                ownership.append(s.lock._is_owned())
                super().__setitem__(key, value)

        s.jobs = LockCheckingJobs(s.jobs)
        imported = s.import_image('frame.png', 'image/png', png())
        self.assertEqual(ownership, [True])
        self.assertEqual(imported['job']['id'], next(iter(s.jobs)))

    def test_import_indexing_failure_returns_durable_storage_receipt(self):
        # POST /api/assets/import must not raise KeyError or leave an empty
        # runs/<uuid>/ behind when assets.register fails. Like
        # /api/assets/update, the HTTP layer returns 503
        # asset_storage_unconfirmed, while the failed receipt remains durable.
        # Before the fix this raised KeyError from outputs[0]['asset_id'] after
        # index_outputs swallowed the storage fault.
        for fault in (sqlite3.OperationalError('database is locked'), OSError('disk full')):
            with self.subTest(fault=type(fault).__name__):
                s = self.studio()
                runs_before = set(s.runs.iterdir())
                jobs_before = set(s.jobs)
                body = png()
                handler = server.Handler.__new__(server.Handler)
                handler.studio = s
                handler.path = '/api/assets/import'
                handler.headers = {'X-Filename': 'frame.png', 'Content-Type': 'image/png'}
                handler.rfile = io.BytesIO(body)
                handler._safe_mutation = lambda: True
                handler._content_length = lambda limit: len(body)
                handler._drain_refused_body = lambda: None
                seen = {}
                handler._json = lambda status, obj: seen.update(status=status, obj=obj)
                with patch.object(s.assets, 'register', side_effect=fault):
                    handler.do_POST()
                self.assertEqual(seen.get('status'), 503, seen)
                self.assertEqual(seen['obj']['code'], 'asset_storage_unconfirmed')
                self.assertIn('receipt', seen['obj']['error'])
                created_jobs = set(s.jobs) - jobs_before
                self.assertEqual(len(created_jobs), 1)
                job = s.jobs[created_jobs.pop()]
                self.assertEqual(job['status'], 'failed')
                self.assertNotIn('asset_id', job['outputs'][0])
                self.assertIn('snapshot_error', job['outputs'][0])
                created = set(s.runs.iterdir()) - runs_before
                self.assertEqual(created, {s.runs / job['id']})
                self.assertTrue((s.runs / job['id'] / 'state.json').is_file())
                # Upload ownership ended successfully before indexing failed.
                reference = job['references'][0]
                for root in (s.experiments / 'uploads', s.comfy_root / 'input'):
                    self.assertEqual((root / reference['file']).read_bytes(), body)
                self.assertEqual(json.loads((s.experiments / 'uploads' / (reference['file'] + '.json')).read_text()), reference)
                self.assertTrue(s.public(job)['can_put_away'])
                s.put_away_job(job['id'], True)
                restored = self.studio()
                self.assertIn(job['id'], restored.jobs)
                self.assertTrue(restored.jobs[job['id']]['put_away_at'])

class RefusalTransportTests(unittest.TestCase):
    """Real loopback sockets: ServerTests patches Thread.start, so the serving thread lives here (#1029)."""
    def test_stale_dimensions_refuse_job_without_publication(self):
        fixture=ServerTests();fixture.setUp();fixture.start.stop()
        self.addCleanup(fixture.doCleanups)
        for preset in (dict(PRESET,width=["999","width"],max_pixels=1024*1024),
                       dict(PRESET,height=["1","missing_key"],resolution_choices=[[512,512]])):
            with self.subTest(preset=preset):
                (fixture.root/"presets/catalog.json").write_text(json.dumps({"presets":[preset]}))
                with patch.object(threading.Thread,"start",lambda *_:None):
                    studio=FakeStudio(fixture.root,[])
                with patch.object(server.Handler,"studio",studio,create=True),patch.object(socket,"getfqdn",return_value="127.0.0.1"):
                    httpd=ThreadingHTTPServer(("127.0.0.1",0),server.Handler)
                    thread=threading.Thread(target=httpd.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
                    conn=HTTPConnection("127.0.0.1",httpd.server_port,timeout=5)
                    try:
                        conn.request("POST","/api/jobs",body=json.dumps({"preset_id":"demo","controls":{}}),
                                     headers={"Host":"127.0.0.1:8191","Origin":"http://127.0.0.1:8191","Content-Type":"application/json"})
                        response=conn.getresponse()
                        self.assertEqual(response.status,400)
                        self.assertEqual(response.getheader("Content-Type"),"application/json")
                        self.assertEqual(json.loads(response.read()),{"error":"Preset has an invalid workflow binding"})
                        self.assertEqual(studio.jobs,{})
                        self.assertTrue(studio.queue.empty())
                        self.assertEqual(list(studio.runs.iterdir()),[])
                        self.assertEqual(studio.requests,[])
                    finally:
                        conn.close();httpd.shutdown();httpd.server_close();thread.join(3)
                    self.assertFalse(thread.is_alive())

    def test_unknown_route_with_large_body_serves_404_without_reset(self):
        with patch.object(socket,"getfqdn",return_value="127.0.0.1"):
            httpd=ThreadingHTTPServer(("127.0.0.1",0),server.Handler)
        thread=threading.Thread(target=httpd.serve_forever,kwargs={"poll_interval":.01},daemon=True);thread.start()
        def close():
            if thread.is_alive():httpd.shutdown()
            httpd.server_close();thread.join(3)
        self.addCleanup(close)
        body=b"a"*(300*1024)
        for _ in range(40):
            conn=HTTPConnection("127.0.0.1",httpd.server_port,timeout=5)
            try:
                conn.request("POST","/api/no-such-route",body=body,headers={"Host":"127.0.0.1:8191","Origin":"http://127.0.0.1:8191","Content-Type":"application/json"})
                response=conn.getresponse();self.assertEqual(response.status,404);response.read()
            finally:conn.close()


if __name__ == "__main__": unittest.main()
