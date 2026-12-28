"""Fault-injected manager tests: no model, process termination or GPU required."""
import errno
from http.server import BaseHTTPRequestHandler
from http_test_server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
from urllib.error import URLError

sys.path.insert(0,str(Path(__file__).parents[1]/'app'))
import backend_contracts as contracts
import backend_state
from backends import BackendManager

IDLE={'queue_running':[],'queue_pending':[]}
HEALTH={'system':{'python_version':'test'}}


class FixtureStudio:
    def __init__(self,root,**config):
        self.root=root;self.comfy_root=root/'comfy';self.jobs={};self.lock=threading.Lock()
        self.config={'comfy_root':str(self.comfy_root),'python':str(root/'python.exe'),
                     'hidream_root':str(root/'isolated/ComfyUI'),'qwen21_root':str(root/'qwen21/ComfyUI'),'moss_root':str(root/'moss/ComfyUI'),**config}
        self.production=SimpleNamespace(list=lambda:[])
    def _write_json_atomic(self,path,data):
        path.parent.mkdir(parents=True,exist_ok=True)
        temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(data));temporary.replace(path)


class BackendSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.studio=FixtureStudio(self.root);self.manager=BackendManager(self.studio)
        # These fixtures own fake listeners, not the Windows/Linux runner's process table.
        # Nonempty startup scans are exercised in test_backend_startup_interlock.py.
        scan=patch('psutil.process_iter',return_value=[]);scan.start();self.addCleanup(scan.stop)
        for profile in self.manager.profiles.values():
            for item in self.manager.readiness(profile)['requirements']:
                path=Path(item['path'])
                if item['role'] in ('Transformers overlay','Comfy Kitchen overlay'):path.mkdir(parents=True,exist_ok=True)
                else:path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'inert fixture')
    def tearDown(self):self.temp.cleanup()
    def process(self,pid=123,created=1):
        proc=Mock();proc.pid=pid;proc.create_time.return_value=created;return proc
    def begin_switch(self,identifier='hidream'):
        with self.studio.lock:self.manager._admit_shared();self.manager._begin_switch(identifier)
    def run_switch(self,request=None,process=None):
        self.begin_switch()
        with patch.object(self.manager,'request',side_effect=request or (lambda p,r,*a: HEALTH if r=='/system_stats' else IDLE)), \
             patch.object(self.manager,'process',side_effect=process or (lambda p:self.process() if p['id']=='hidream' else None)), \
             patch.object(self.manager,'_apply_activation',wraps=self.manager._apply_activation) as activate,patch('backends.subprocess.Popen') as launch:
            self.manager._switch('hidream')
            return activate,launch

    def test_queue_requires_both_lists(self):
        for value in (None,[],False,{}, {'queue_running':[]}, {'queue_running':[],'queue_pending':None},
                      {'queue_running':False,'queue_pending':[]},{'queue_running':{},'queue_pending':[]}):
            with self.subTest(value=value),self.assertRaisesRegex(ValueError,'unknown'):contracts.queue_is_idle(value)
        self.assertTrue(contracts.queue_is_idle(IDLE))
    def test_queue_busy_even_with_other_field_missing(self):
        for key in IDLE:
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'queue was preserved'):contracts.queue_is_idle({key:[['manual']]})
    def test_loopback_urls_and_primary_port(self):
        for url in ('https://127.0.0.1:8188','http://localhost:8188','http://0.0.0.0:8188','http://127.0.0.1',
                    'http://127.0.0.1:8188/x','http://user@127.0.0.1:8188','http://127.0.0.1:8188?q=a',
                    'http://127.0.0.1:0','http://127.0.0.1:99999',None):
            with self.subTest(url=url),self.assertRaises(ValueError):contracts.loopback_port(url)
        manager=BackendManager(FixtureStudio(self.root,comfy_url='http://127.0.0.1:8288/'))
        self.assertEqual(manager.profiles['primary']['port'],8288)
        self.assertEqual(manager.profiles['primary']['url'],'http://127.0.0.1:8288')
        with self.assertRaisesRegex(ValueError,'distinct'):BackendManager(FixtureStudio(self.root,comfy_url='http://127.0.0.1:8192'))
    def test_h3_every_required_file_is_checked_without_loading(self):
        profile=self.manager.profiles['h3'];report=self.manager.readiness(profile)
        self.assertTrue(report['ready']);self.assertEqual(len(contracts.H3_FILES),5)
        self.assertIsNone(report['runtime_compatible']);self.assertIsNone(report['hash_verified'])
        for item in report['requirements']:
            path=Path(item['path']);body=path.read_bytes();path.write_bytes(b'')
            with self.subTest(role=item['role']):
                current=self.manager.readiness(profile);self.assertFalse(current['ready']);self.assertIn(item['role'],current['message'])
            path.write_bytes(body)
    def test_qwen21_needs_its_overlay_and_three_pack_files_inside_the_isolated_root(self):
        profile=self.manager.profiles['qwen21'];report=self.manager.readiness(profile)
        self.assertEqual((profile['port'],profile['url']),(8196,'http://127.0.0.1:8196'))
        self.assertTrue(report['ready']);self.assertEqual(len(contracts.QWEN21_FILES),3)
        roles=[item['role'] for item in report['requirements']]
        self.assertEqual(roles,['Python interpreter','ComfyUI entry','Studio launcher','Comfy Kitchen overlay','Qwen-Image 2.1 encoder module','diffusion','text encoder','decoder'])
        for item in report['requirements'][3:]:
            self.assertTrue(Path(item['path']).resolve().is_relative_to(Path(profile['root']).resolve()),item)
        overlay=Path(profile['root'])/'python_packages/comfy_kitchen';overlay.rmdir();overlay.write_bytes(b'not a package')
        current=self.manager.readiness(profile);self.assertFalse(current['ready']);self.assertIn('Comfy Kitchen overlay',current['message'])
        overlay.unlink();overlay.mkdir()
        for role,relative in contracts.QWEN21_FILES:
            path=Path(profile['root'])/relative;body=path.read_bytes();path.write_bytes(b'')
            with self.subTest(role=role):
                current=self.manager.readiness(profile);self.assertFalse(current['ready']);self.assertIn(role,current['message'])
            path.write_bytes(body)
    def assert_qwen21_encoder_refuses_before_admission(self,contents):
        profile=self.manager.profiles['qwen21'];encoder=Path(profile['root'])/'comfy/text_encoders/qwen_image21.py'
        encoder.parent.mkdir(parents=True,exist_ok=True);encoder.unlink(missing_ok=True)
        if contents is not None:encoder.write_bytes(contents)
        state=self.manager.state_path
        before=state.read_bytes() if state.exists() else None
        with patch('backends.threading.Thread') as thread,patch.object(self.manager,'configured_processes',return_value=[]) as scans, \
             patch.object(self.manager,'process',return_value=None) as process, \
             patch.object(self.manager,'request',side_effect=lambda p,r,*a: HEALTH if r=='/system_stats' else IDLE) as request:
            with self.assertRaisesRegex(ValueError,'Qwen-Image 2.1 encoder module'):self.manager.switch('qwen21')
        thread.assert_not_called();scans.assert_not_called();process.assert_not_called();request.assert_not_called()
        self.assertFalse(self.manager.busy);self.assertIsNone(self.manager.operation);self.assertEqual(self.manager.active,'primary')
        self.assertEqual(state.read_bytes() if state.exists() else None,before)
        report=self.manager.readiness(profile);self.assertFalse(report['ready'])
        missing=next(item for item in report['missing'] if item['role']=='Qwen-Image 2.1 encoder module')
        self.assertEqual(Path(missing['path']),encoder)
        self.assertIsNone(report['hash_verified']);self.assertIsNone(report['runtime_compatible'])
    def test_qwen21_missing_encoder_refuses_before_switch_worker_or_process_observation(self):
        self.assert_qwen21_encoder_refuses_before_admission(None)
    def test_qwen21_empty_encoder_refuses_before_switch_worker_or_process_observation(self):
        self.assert_qwen21_encoder_refuses_before_admission(b'')
    def test_qwen21_complete_encoder_presence_allows_explicit_switch_admission(self):
        encoder=Path(self.manager.profiles['qwen21']['root'])/'comfy/text_encoders/qwen_image21.py'
        encoder.parent.mkdir(parents=True,exist_ok=True);encoder.write_bytes(b'# inert encoder fixture\n')
        report=self.manager.readiness(self.manager.profiles['qwen21'])
        self.assertTrue(report['ready']);self.assertIsNone(report['hash_verified']);self.assertIsNone(report['runtime_compatible'])
        with patch('backends.threading.Thread') as thread,patch.object(self.manager,'configured_processes',return_value=[]), \
             patch.object(self.manager,'process',return_value=None), \
             patch.object(self.manager,'request',side_effect=lambda p,r,*a: HEALTH if r=='/system_stats' else IDLE):
            self.manager.switch('qwen21')
        thread.assert_called_once();thread.return_value.start.assert_called_once()
        self.assertTrue(self.manager.busy);self.assertEqual(self.manager.operation['target'],'qwen21')
        self.assertEqual(self.manager.active,'primary')
    def assert_qwen21_worker_rechecks_encoder_before_process_work(self,contents):
        encoder=Path(self.manager.profiles['qwen21']['root'])/'comfy/text_encoders/qwen_image21.py'
        encoder.parent.mkdir(parents=True,exist_ok=True)
        encoder.write_bytes(b'# admitted encoder fixture\n');self.begin_switch('qwen21')
        encoder.unlink()
        if contents is not None:encoder.write_bytes(contents)
        launched=Mock(pid=4321);launched.poll.return_value=1
        with patch.object(self.manager,'configured_processes',return_value=[]) as scans, \
             patch.object(self.manager,'process',return_value=None) as process, \
             patch.object(self.manager,'request',side_effect=lambda p,r,*a: HEALTH if r=='/system_stats' else IDLE) as request, \
             patch('backends.subprocess.Popen',return_value=launched) as launch:
            self.manager._switch('qwen21')
        scans.assert_not_called();process.assert_not_called();request.assert_not_called();launch.assert_not_called()
        self.assertEqual(self.manager.operation['status'],'failed')
        self.assertIn('Qwen-Image 2.1 encoder module',self.manager.operation['message'])
        self.assertEqual(self.manager.operation.get('stopped_processes',[]),[])
        self.assertFalse(self.manager.busy);self.assertEqual(self.manager.active,'primary')
    def test_qwen21_worker_rechecks_missing_encoder_before_process_work(self):
        self.assert_qwen21_worker_rechecks_encoder_before_process_work(None)
    def test_qwen21_worker_rechecks_empty_encoder_before_process_work(self):
        self.assert_qwen21_worker_rechecks_encoder_before_process_work(b'')
    def test_moss_needs_its_overlay_and_reads_three_files_from_the_main_library(self):
        profile=self.manager.profiles['moss'];report=self.manager.readiness(profile)
        self.assertEqual((profile['port'],profile['url']),(8198,'http://127.0.0.1:8198'))
        self.assertTrue(report['ready']);self.assertEqual(len(contracts.MOSS_FILES),3)
        roles=[item['role'] for item in report['requirements']]
        self.assertEqual(roles,['Python interpreter','ComfyUI entry','Studio launcher','Comfy Kitchen overlay','Shared model paths','MOSS encoder implementation','diffusion','text encoder','decoder'])
        for item in report['requirements'][6:]:
            self.assertTrue(Path(item['path']).resolve().is_relative_to(Path(self.studio.comfy_root).resolve()),item)
            self.assertFalse(Path(item['path']).resolve().is_relative_to(Path(profile['root']).resolve()),item)
        for role,relative in contracts.MOSS_FILES:
            path=Path(profile['library'])/relative;body=path.read_bytes();path.write_bytes(b'')
            with self.subTest(role=role):
                current=self.manager.readiness(profile);self.assertFalse(current['ready']);self.assertIn(role,current['message'])
            path.write_bytes(body)
    def test_moss_missing_or_empty_shared_paths_blocks_readiness(self):
        profile=self.manager.profiles['moss'];paths=Path(profile['root'])/'extra_model_paths.yaml'
        paths.unlink(missing_ok=True)
        for contents in (None,b''):
            if contents is not None:paths.write_bytes(contents)
            with self.subTest(contents=contents):
                report=self.manager.readiness(profile)
                self.assertFalse(report['ready']);self.assertIn('Shared model paths',report['message'])
                missing=next(item for item in report['missing'] if item['role']=='Shared model paths')
                self.assertEqual(Path(missing['path']),paths)
        paths.write_text('main_library:\n  base_path: '+profile['library']+'\n  diffusion_models: models/diffusion_models\n')
        report=self.manager.readiness(profile)
        self.assertTrue(report['ready']);self.assertIsNone(report['runtime_compatible'])
    def test_missing_or_empty_moss_encoder_implementation_refuses_switch_before_process_work(self):
        profile=self.manager.profiles['moss'];path=Path(profile['root'])/'comfy/text_encoders/moss_image.py'
        path.parent.mkdir(parents=True,exist_ok=True);path.unlink(missing_ok=True)
        for contents in (None,b''):
            if contents is not None:path.write_bytes(contents)
            with self.subTest(contents=contents),patch('backends.threading.Thread') as thread,patch.object(self.manager,'process') as process,patch.object(self.manager,'request',return_value=IDLE):
                with self.assertRaisesRegex(ValueError,'MOSS encoder implementation'):self.manager.switch('moss')
                thread.assert_not_called();process.assert_not_called();self.assertFalse(self.manager.busy)
        path.write_bytes(b'inert encoder fixture')
        self.assertTrue(self.manager.readiness(profile)['ready'])
    def test_moss_reads_models_from_the_main_library_but_keeps_input_and_output_in_its_checkout(self):
        profile=self.manager.profiles['moss'];self.manager.activate('moss')
        self.assertEqual(self.studio.library.models,(Path(self.studio.config['comfy_root'])/'models').resolve())
        self.assertEqual(Path(self.studio.comfy_root).resolve(),Path(profile['root']).resolve())
        self.assertEqual(self.manager.models_root(profile),Path(profile['library'])/'models')
        self.assertEqual(self.manager.models_root(self.manager.profiles['qwen21']),Path(self.manager.profiles['qwen21']['root'])/'models')
    def test_moss_preset_is_gated_on_host_commit_and_the_launcher_knows_its_port(self):
        import json
        from server import Studio
        preset=next(p for p in json.loads((Path(__file__).resolve().parents[1]/'presets/catalog.json').read_text(encoding='utf-8'))['presets'] if p['id']=='moss-t2i')
        for width,height in ((832,1248),(1024,1536),(1536,2048)):
            graph={'6':{'class_type':'EmptyFlux2LatentImage','inputs':{'width':width,'height':height,'batch_size':1}}}
            with self.subTest(width=width,height=height):self.assertTrue(Studio.host_commit_required(preset,graph))
        script=(Path(__file__).resolve().parents[1]/'scripts/Start-Studio.ps1').read_text(encoding='utf-8-sig')
        self.assertIn('127.0.0.1:8198/system_stats',script);self.assertIn("'qwen21','moss'",script)
    def test_moss_launch_is_owned_only_through_its_exact_comfy_root(self):
        profile=self.manager.profiles['moss'];argv=[profile['python'],'-s',profile['entry'],'--comfy-root',profile['root']]
        self.assertTrue(BackendManager.matches_configured_process(profile,profile['python'],argv,profile['root']))
        for bad in (argv[:-1]+[str(self.root/'qwen21/ComfyUI')],argv[:3]+['--install-root',profile['root']],argv+['--comfy-root',profile['root']]):
            with self.subTest(bad=bad):self.assertFalse(BackendManager.matches_configured_process(profile,profile['python'],bad,profile['root']))
    def test_qwen21_launch_is_owned_only_through_its_exact_comfy_root(self):
        profile=self.manager.profiles['qwen21'];argv=[profile['python'],'-s',profile['entry'],'--comfy-root',profile['root']]
        self.assertTrue(BackendManager.matches_configured_process(profile,profile['python'],argv,profile['root']))
        for bad in (argv[:-1]+[str(self.root/'isolated/ComfyUI')],argv[:3]+['--install-root',profile['root']],argv+['--comfy-root',profile['root']]):
            with self.subTest(bad=bad):self.assertFalse(BackendManager.matches_configured_process(profile,profile['python'],bad,profile['root']))
    def test_qwen21_switch_launches_its_launcher_with_the_isolated_root(self):
        self.begin_switch('qwen21')
        launched=Mock(pid=4321);launched.poll.return_value=1
        with patch.object(self.manager,'request',side_effect=lambda p,r,*a: HEALTH if r=='/system_stats' else IDLE),              patch.object(self.manager,'process',return_value=None),patch.object(self.manager,'_apply_activation',wraps=self.manager._apply_activation) as activate,              patch('backends.subprocess.Popen',return_value=launched) as popen:
            self.manager._switch('qwen21')
        profile=self.manager.profiles['qwen21']
        self.assertEqual(popen.call_args.args[0],[profile['python'],'-s',profile['entry'],'--comfy-root',profile['root']])
        self.assertEqual(popen.call_args.kwargs['cwd'],profile['root'])
        activate.assert_not_called();self.assertEqual(self.manager.operation['status'],'failed')
    def test_missing_target_stops_before_thread_or_process_work(self):
        profile=self.manager.profiles['h3'];(Path(profile['root'])/contracts.H3_FILES[1][1]).unlink()
        with patch('backends.threading.Thread') as thread,patch.object(self.manager,'process') as process:
            with self.assertRaisesRegex(ValueError,'text encoder'):self.manager.switch('h3')
        thread.assert_not_called();process.assert_not_called();self.assertFalse(self.manager.busy)
    def test_snapshot_separates_presence_from_online_and_inference(self):
        with patch.object(self.manager,'request',return_value={'system':'wrong schema'}):snapshot=self.manager.snapshot()
        for profile in snapshot['profiles']:
            self.assertTrue(profile['installed']);self.assertFalse(profile['online']);self.assertIsNone(profile['readiness']['runtime_compatible'])
    def test_a_non_string_backend_id_is_unknown_not_a_type_error(self):
        for identifier in ([], {}, None, 7):
            with self.subTest(identifier=identifier):
                with self.assertRaisesRegex(ValueError,'Unknown backend'):self.manager.switch(identifier)

    def test_unknown_queue_never_launches_worker(self):
        for reply in ({},[],{'queue_running':[]}):
            with patch.object(self.manager,'request',return_value=reply),patch('backends.threading.Thread') as thread:
                with self.assertRaises(ValueError):self.manager.switch('hidream')
                thread.assert_not_called();self.assertFalse(self.manager.busy)
    def test_timeout_is_not_offline_while_something_listens(self):
        with patch.object(self.manager,'request',side_effect=TimeoutError()),patch.object(self.manager,'process',return_value=self.process()):
            with self.assertRaisesRegex(ValueError,'unknown'):self.manager._idle(self.manager.profiles['h3'],allow_offline=True)
        with patch.object(self.manager,'request',side_effect=TimeoutError()),patch.object(self.manager,'process',return_value=None):
            with self.assertRaisesRegex(ValueError,'unknown'):self.manager._idle(self.manager.profiles['h3'])
    def test_timeout_with_no_listener_is_offline(self):
        # Windows refuses a closed loopback port only after ~2 s of SYN retries, past the 2 s probe (measured 2.05 s).
        for error in (TimeoutError('timed out'),URLError(TimeoutError('timed out'))):
            with self.subTest(error=type(error).__name__),patch.object(self.manager,'request',side_effect=error),patch.object(self.manager,'process',return_value=None):
                self.assertFalse(self.manager._idle(self.manager.profiles['h3'],allow_offline=True))
    def test_connection_refused_requires_no_listener(self):
        error=URLError(ConnectionRefusedError(errno.ECONNREFUSED,'refused'))
        with patch.object(self.manager,'request',side_effect=error):
            with patch.object(self.manager,'process',return_value=None):self.assertFalse(self.manager._idle(self.manager.profiles['h3'],allow_offline=True))
            with patch.object(self.manager,'process',return_value=self.process()):
                with self.assertRaisesRegex(ValueError,'unknown'):self.manager._idle(self.manager.profiles['h3'],allow_offline=True)
    def test_generic_network_error_is_not_offline(self):
        with patch.object(self.manager,'request',side_effect=OSError('unexplained')),patch.object(self.manager,'process',return_value=None):
            with self.assertRaisesRegex(ValueError,'unknown'):self.manager._idle(self.manager.profiles['h3'],allow_offline=True)
    def test_busy_or_local_work_blocks_switch(self):
        for state in ('queued','waiting','submitting','running','uncertain'):
            self.studio.jobs={'a':{'status':state}}
            with self.subTest(state=state),self.assertRaisesRegex(ValueError,'reconcile'):self.manager.switch('hidream')
        self.studio.jobs={};self.manager.busy=True
        with self.assertRaisesRegex(ValueError,'already running'):self.manager.switch('hidream')
    def test_uncertain_job_with_stopped_tracking_does_not_block_switch(self):
        stopped={'status':'uncertain','tracking_disposition':{'status':'stopped','reason':'not in ComfyUI queue or history'}}
        self.studio.jobs={'a':stopped};self.assertFalse(self.manager._local_work())
        absent=lambda profile,route,timeout=2:{} if route.startswith('/history/') else IDLE
        with patch.object(self.manager,'request',side_effect=absent),patch.object(self.manager,'process',return_value=None),patch('backends.threading.Thread') as thread:self.manager.switch('hidream')
        thread.assert_called_once()
        for disposition in (None,{'status':'resumed'},'stopped'):
            self.studio.jobs={'a':dict(stopped,tracking_disposition=disposition)}
            with self.subTest(disposition=disposition):self.assertTrue(self.manager._local_work())
        self.studio.jobs={'a':dict(stopped,status='running')};self.assertTrue(self.manager._local_work())
        # A stopped record never hides a prompt that is still live in a ComfyUI queue: the endpoint check refuses.
        self.studio.jobs={'a':stopped}
        for busy in ({'queue_running':[['still-running']],'queue_pending':[]},{'queue_running':[],'queue_pending':[['still-queued']]}):
            with self.subTest(queue=busy),patch.object(self.manager,'request',return_value=busy),patch('backends.threading.Thread') as thread:
                with self.assertRaises(ValueError):self.manager.switch('hidream')
                thread.assert_not_called()
    def test_stopped_record_absent_from_history_and_offline_endpoints_lets_switch_proceed(self):
        """The live case: prompts known, gone from the running ComfyUI's history, other backends not running at all."""
        import errno
        from urllib.error import URLError
        self.studio.jobs={'a':{'id':'aaaa1111','status':'uncertain','prompt_ids':['p1','p2'],'tracking_disposition':{'status':'stopped','reason':'r'}}}
        seen=[]
        def replies(profile,route,timeout=2):
            seen.append((profile['id'],route))
            if profile['id']!='primary':raise URLError(ConnectionRefusedError(errno.ECONNREFUSED,'refused'))
            return {} if route.startswith('/history/') else IDLE
        listener=lambda profile:self.process() if profile['id']=='primary' else None
        with patch.object(self.manager,'request',side_effect=replies),patch.object(self.manager,'process',side_effect=listener),patch('backends.threading.Thread') as thread:
            self.manager.switch('hidream')
        thread.assert_called_once()
        self.assertIn(('primary','/history/p1'),seen);self.assertIn(('primary','/history/p2'),seen)
        self.assertFalse([route for profile,route in seen if profile!='primary' and route.startswith('/history/')],'offline backends are not asked for history')

    def test_stopped_record_with_a_result_still_in_comfy_history_blocks_switch(self):
        """Switching would stop the process holding the only descriptor Resume observation could still record."""
        self.studio.jobs={'a':{'id':'aaaa1111','status':'uncertain','prompt_ids':['p1'],'tracking_disposition':{'status':'stopped','reason':'r'}}}
        kept=lambda profile,route,timeout=2:{'p1':{'status':{'status_str':'success'},'outputs':{}}} if route=='/history/p1' else IDLE
        with patch.object(self.manager,'request',side_effect=kept),patch.object(self.manager,'process',return_value=self.process()),patch('backends.threading.Thread') as thread:
            with self.assertRaisesRegex(ValueError,'resume its observation'):self.manager.switch('hidream')
        thread.assert_not_called()
        for failure,expect in ((TimeoutError('slow'),'history is unknown'),(ValueError('bad json'),None)):
            def flaky(profile,route,timeout=2,failure=failure):
                if route.startswith('/history/'):raise failure
                return IDLE
            with self.subTest(failure=type(failure).__name__),patch.object(self.manager,'request',side_effect=flaky),patch.object(self.manager,'process',return_value=self.process()),patch('backends.threading.Thread') as thread:
                with self.assertRaises(ValueError) as caught:self.manager.switch('hidream')
                if expect:self.assertIn(expect,str(caught.exception))
                thread.assert_not_called()
        for reply in ([],None):
            with self.subTest(reply=reply),patch.object(self.manager,'request',side_effect=lambda profile,route,timeout=2,reply=reply:reply if route.startswith('/history/') else IDLE),patch.object(self.manager,'process',return_value=self.process()),patch('backends.threading.Thread') as thread:
                with self.assertRaisesRegex(ValueError,'history is unknown'):self.manager.switch('hidream')
                thread.assert_not_called()

    def test_failed_intent_write_releases_gate(self):
        with patch.object(self.manager,'request',return_value=IDLE),patch('backend_state.os.fsync',side_effect=OSError('disk full')),patch('backends.threading.Thread') as thread:
            with self.assertRaises(backend_state.StateError):self.manager.switch('hidream')
        thread.assert_not_called();self.assertFalse(self.manager.busy);self.assertIsNone(self.manager.operation)
    def test_failed_thread_start_is_durable_and_releases_gate(self):
        with patch.object(self.manager,'request',return_value=IDLE),patch('backends.threading.Thread.start',side_effect=RuntimeError('thread failed')):
            with self.assertRaises(RuntimeError):self.manager.switch('hidream')
        self.assertFalse(self.manager.busy);self.assertEqual(json.loads(self.manager.state_path.read_text())['operation']['status'],'failed')
    def test_restart_is_observation_only_even_with_bad_state_shape(self):
        for value in ([],{'active':'hidream','operation':'bad'},{'active':'hidream','operation':{'status':'running'}}):
            self.studio._write_json_atomic(self.manager.state_path,value)
            with patch('backends.subprocess.Popen') as launch,patch('backends.threading.Thread') as thread:manager=BackendManager(self.studio)
            launch.assert_not_called();thread.assert_not_called();self.assertFalse(manager.busy)
            if isinstance(value,dict) and isinstance(value['operation'],dict):self.assertEqual(manager.operation['status'],'running')
    def test_executed_script_not_later_python_argument(self):
        p=self.manager.profiles['primary'];good=[p['python'],'-s',p['entry'],'--listen','127.0.0.1','--port',str(p['port'])]
        self.assertTrue(self.manager.matches_configured_process(p,p['python'],good,p['root']))
        for argv in ([p['python'],'other.py',*good[2:]], [p['python'],'-c','pass',*good[2:]],
                     [*good,'--listen','0.0.0.0'],[*good,'--port','1234'],[p['python'],'-m','other',*good[2:]]):
            with self.subTest(argv=argv):self.assertFalse(self.manager.matches_configured_process(p,p['python'],argv,p['root']))
    def test_relative_isolated_root_is_relative_to_process_cwd(self):
        p=self.manager.profiles['hidream'];argv=[p['python'],p['entry'],'--install-root','..']
        self.assertTrue(self.manager.matches_configured_process(p,p['python'],argv,p['root']))
        self.assertFalse(self.manager.matches_configured_process(p,p['python'],argv+['--install-root','/other'],p['root']))
    def test_a_protected_python_is_skipped_only_when_provably_not_ours(self):
        import psutil
        p=self.manager.profiles['primary']; me='FIXTURE\\Chris'
        def proc(owner,exe):
            denied=psutil.AccessDenied(4242)
            def value(v):
                if isinstance(v,Exception):raise v
                return v
            return SimpleNamespace(pid=4242,name=lambda:Path(p['python']).name,username=lambda:value(owner),exe=lambda:value(exe),
                                   cmdline=lambda:(_ for _ in ()).throw(denied),cwd=lambda:(_ for _ in ()).throw(denied))
        cases=[(proc('OTHERPC\\CodexSandboxOffline',p['python']),True),   # another user's process: never our launcher
               (proc(psutil.AccessDenied(4242),os.path.abspath('elsewhere/python.exe')),True),  # owner unreadable, another executable
               (proc(me,os.path.abspath('elsewhere/python.exe')),True),                 # ours, but another executable
               (proc(me,p['python']),False),                               # ours, the configured Python: could be the launcher
               (proc(psutil.AccessDenied(4242),psutil.AccessDenied(4242)),False),  # nothing provable
               (proc(psutil.NoSuchProcess(4242),p['python']),True),              # gone: not a live launcher
               (proc(me.upper(),p['python']),False),                             # our own user in other case: refused
               (proc(psutil.AccessDenied(4242),''),False),                       # a blank executable proves nothing
               (proc(psutil.AccessDenied(4242),'Registry'),False)]               # neither does a relative one
        for process,skipped in cases:
            with self.subTest(skipped=skipped),patch.object(psutil,'process_iter',return_value=[process]), \
                 patch.object(psutil,'Process',return_value=SimpleNamespace(username=lambda:me)):
                if skipped:self.assertEqual(self.manager.configured_processes(p),[])
                else:
                    with self.assertRaisesRegex(ValueError,'could not be verified'):self.manager.configured_processes(p)
    def test_unknown_studio_identity_needs_independent_executable_proof(self):
        import psutil
        profile=self.manager.profiles['primary']; denied=psutil.AccessDenied(4242)
        def value(item):
            if isinstance(item,Exception):raise item
            return item
        own_cases=[('constructor gone',psutil.NoSuchProcess(os.getpid()),None),
                   ('lookup gone',None,psutil.NoSuchProcess(os.getpid())),
                   ('constructor denied',psutil.AccessDenied(os.getpid()),None),
                   ('lookup denied',None,psutil.AccessDenied(os.getpid())),
                   ('lookup error',None,OSError('identity unavailable')),
                   ('blank',None,''),('whitespace',None,'  '),('not a username',None,None)]
        for label,constructor_error,own_name in own_cases:
            for exe,foreign in [(profile['python'],False),(denied,False),(str(self.root/'other/python.exe'),True)]:
                candidate=SimpleNamespace(pid=4242,name=lambda:'python.exe',username=lambda:'Chris',
                                          exe=lambda exe=exe:value(exe),cmdline=lambda:value(denied),cwd=lambda:value(denied))
                own=SimpleNamespace(username=lambda own_name=own_name:value(own_name))
                with self.subTest(identity=label,exe=exe),patch.object(psutil,'Process',return_value=own,side_effect=constructor_error), \
                     patch.object(psutil,'process_iter',return_value=[candidate]):
                    self.assertEqual(self.manager.foreign_python(profile,candidate),foreign)
                    if foreign:self.assertEqual(self.manager.configured_processes(profile),[])
                    else:
                        with self.assertRaisesRegex(ValueError,'could not be verified'):self.manager.configured_processes(profile)

    def test_inaccessible_listener_is_not_absent(self):
        import psutil
        listener=SimpleNamespace(status='LISTEN',laddr=SimpleNamespace(port=8188,ip='127.0.0.1'),pid=555)
        for error in (psutil.AccessDenied(555),psutil.NoSuchProcess(555)):
            with patch.object(psutil,'net_connections',return_value=[listener]),patch.object(psutil,'Process',side_effect=error):
                with self.assertRaisesRegex(ValueError,'could not be verified'):self.manager.process(self.manager.profiles['primary'])
    def test_wildcard_missing_pid_and_ambiguous_listeners_are_preserved(self):
        import psutil
        def listener(ip='127.0.0.1',pid=555):return SimpleNamespace(status='LISTEN',laddr=SimpleNamespace(port=8188,ip=ip),pid=pid)
        for listeners in ([listener('0.0.0.0')],[listener('::')],[listener(pid=None)],[listener(),listener(pid=556)]):
            with patch.object(psutil,'net_connections',return_value=listeners),patch.object(psutil,'Process') as process:
                with self.assertRaises(ValueError):self.manager.process(self.manager.profiles['primary'])
                process.assert_not_called()
    def test_foreign_target_is_detected_before_stopping_main(self):
        main=self.process()
        def observe(p):
            if p['id']=='hidream':raise ValueError('foreign target')
            return main if p['id']=='primary' else None
        activate,launch=self.run_switch(process=observe)
        main.terminate.assert_not_called();activate.assert_not_called();launch.assert_not_called()
        self.assertEqual(self.manager.operation['status'],'failed');self.assertFalse(self.manager.busy)
    def test_process_replacement_stops_nothing(self):
        original=self.process();replacement=self.process(created=2);calls=0
        def observe(p):
            nonlocal calls
            if p['id']!='primary':return None
            calls+=1;return original if calls==1 else replacement
        activate,launch=self.run_switch(process=observe)
        original.terminate.assert_not_called();replacement.terminate.assert_not_called();launch.assert_not_called();activate.assert_not_called()
        self.assertIn('changed',self.manager.operation['message'])
    def test_manual_work_arriving_before_termination_is_preserved(self):
        main=self.process();count=0
        def request(p,r,*args):
            nonlocal count
            if p['id']=='primary' and r=='/queue':
                count+=1
                if count>1:return {'queue_running':[['manual']],'queue_pending':[]}
            return IDLE
        activate,launch=self.run_switch(request=request,process=lambda p:main if p['id']=='primary' else None)
        main.terminate.assert_not_called();launch.assert_not_called();activate.assert_not_called()
        self.assertIn('preserved',self.manager.operation['message'])
    def test_reused_target_requires_health_not_just_matching_process(self):
        activate,launch=self.run_switch(request=lambda *a: IDLE)
        activate.assert_not_called();launch.assert_not_called();self.assertIn('not ready',self.manager.operation['message'])
    def test_reused_idle_healthy_target_completes_without_launch(self):
        activate,launch=self.run_switch()
        activate.assert_called_once();self.assertEqual(self.manager.active,'hidream');self.assertEqual(self.studio.comfy_url,self.manager.profiles['hidream']['url']);launch.assert_not_called()
        self.assertEqual(self.manager.operation['status'],'completed');self.assertIn('inference was not checked',self.manager.operation['message'])
    def test_failed_startup_preserves_live_process_without_blind_cleanup(self):
        child=self.process(pid=900);child.poll.return_value=None
        self.begin_switch()
        def request(p,r,*a):return IDLE if r=='/queue' else {'system':None}
        with patch.object(self.manager,'request',side_effect=request),patch.object(self.manager,'process',return_value=None), \
             patch('backends.subprocess.Popen',return_value=child),patch('backends.time.sleep'),patch.object(self.manager,'_apply_activation',wraps=self.manager._apply_activation) as activate:
            self.manager._switch('hidream')
        child.terminate.assert_not_called();activate.assert_not_called();self.assertFalse(self.manager.busy)
        self.assertEqual(self.manager.operation['preserved_pid'],900);self.assertEqual(self.manager.operation['status'],'failed')
    def test_new_local_work_at_worker_start_blocks_all_process_actions(self):
        self.studio.jobs={'new':{'status':'queued'}}
        activate,launch=self.run_switch()
        activate.assert_not_called();launch.assert_not_called();self.assertIn('New Studio work',self.manager.operation['message'])
    def test_retained_startup_before_listener_blocks_new_switch(self):
        import psutil
        self.manager.operation={'status':'interrupted','target':'hidream','pid':900}
        self.studio._write_json_atomic(self.manager.state_path,{'active':'primary','operation':self.manager.operation})
        child=self.process(pid=900);profile=self.manager.profiles['hidream']
        child.exe.return_value=profile['python'];child.cwd.return_value=profile['root']
        child.cmdline.return_value=[profile['python'],profile['entry'],'--install-root',str(Path(profile['root']).parent)]
        with patch.object(psutil,'Process',return_value=child),patch.object(self.manager,'process',return_value=None),patch('backends.threading.Thread') as thread:
            with self.assertRaisesRegex(ValueError,'retained startup'):self.manager.switch('primary')
        child.terminate.assert_not_called();thread.assert_not_called();self.assertFalse(self.manager.busy)
    def test_retained_idle_listener_is_observed_without_stopping(self):
        import psutil
        self.manager.operation={'status':'failed','target':'hidream','preserved_pid':900}
        child=self.process(pid=900)
        with patch.object(psutil,'Process',return_value=child),patch.object(self.manager,'matches_configured_process',return_value=True), \
             patch.object(self.manager,'process',return_value=child),patch.object(self.manager,'request',return_value=IDLE) as request:
            self.manager._check_retained_startup()
        request.assert_called_once();child.terminate.assert_not_called()
    def test_retained_startup_missing_pid_and_denied_inspection(self):
        import psutil
        self.manager.operation={'status':'failed','target':'hidream','pid':900}
        with patch.object(psutil,'Process',side_effect=psutil.NoSuchProcess(900)):self.manager._check_retained_startup()
        with patch.object(psutil,'Process',side_effect=psutil.AccessDenied(900)):
            with self.assertRaisesRegex(ValueError,'Cannot inspect'):self.manager._check_retained_startup()
    def test_ready_endpoint_must_belong_to_launched_process(self):
        child=self.process(pid=900);child.poll.return_value=None
        self.begin_switch()
        with patch.object(self.manager,'request',side_effect=lambda p,r,*a:HEALTH if r=='/system_stats' else IDLE), \
             patch.object(self.manager,'process',return_value=None),patch('backends.subprocess.Popen',return_value=child), \
             patch.object(self.manager,'_apply_activation',wraps=self.manager._apply_activation) as activate:
            self.manager._switch('hidream')
        activate.assert_not_called();child.terminate.assert_not_called()
        self.assertEqual(self.manager.operation['status'],'failed');self.assertEqual(self.manager.operation['preserved_pid'],900)
    def test_new_launcher_success_requires_matching_idle_listener(self):
        child=self.process(pid=900);child.poll.return_value=None;observations=0
        def observe(profile):
            nonlocal observations
            if profile['id']!='hidream':return None
            observations+=1;return child if observations>=3 else None
        self.begin_switch()
        with patch.object(self.manager,'request',side_effect=lambda p,r,*a:HEALTH if r=='/system_stats' else IDLE), \
             patch.object(self.manager,'process',side_effect=observe),patch('backends.subprocess.Popen',return_value=child) as launch, \
             patch.object(self.manager,'_apply_activation',wraps=self.manager._apply_activation) as activate:
            self.manager._switch('hidream')
        launch.assert_called_once();activate.assert_called_once();self.assertEqual(self.manager.active,'hidream');self.assertEqual(self.studio.comfy_url,self.manager.profiles['hidream']['url']);child.terminate.assert_not_called()
        self.assertEqual(self.manager.operation['status'],'completed');self.assertFalse(self.manager.busy)
    def test_real_loopback_http_request_limits_and_redirect_refusal(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path=='/redirect':
                    self.send_response(302);self.send_header('Location','/queue');self.end_headers();return
                body=(b'x'*(1024*1024+1) if self.path=='/large' else json.dumps(IDLE).encode())
                self.send_response(200);self.end_headers()
                try:self.wfile.write(body)
                except (BrokenPipeError,ConnectionResetError):pass
            def log_message(self,*a):pass
        http=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
        try:
            profile={'url':f'http://127.0.0.1:{http.server_port}'}
            self.assertEqual(self.manager.request(profile,'/queue'),IDLE)
            with self.assertRaises(OSError) as caught:self.manager.request(profile,'/redirect')
            self.addCleanup(caught.exception.close)
            self.assertTrue(caught.exception.closed)
            with self.assertRaisesRegex(ValueError,'observation limit'):self.manager.request(profile,'/large')
        finally:http.shutdown();http.server_close();thread.join(2)

    def test_local_requests_ignore_environment_proxies(self):
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body=json.dumps(IDLE).encode();self.send_response(200);self.end_headers();self.wfile.write(body)
            def log_message(self,*a):pass
        http=ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
        dead=ThreadingHTTPServer(('127.0.0.1',0),BaseHTTPRequestHandler);port=dead.server_port;dead.server_close()  # a closed port as the proxy
        proxy='http://127.0.0.1:%d'%port;environment={k:proxy for k in ('http_proxy','HTTP_PROXY','all_proxy','ALL_PROXY')}
        environment.update(no_proxy='',NO_PROXY='')
        try:
            with patch.dict('os.environ',environment):
                self.assertEqual(self.manager.request({'url':f'http://127.0.0.1:{http.server_port}'},'/queue'),IDLE)
        finally:http.shutdown();http.server_close();thread.join(2)
    def test_loopback_listener_running_another_command_is_refused_not_returned(self):
        import psutil
        profile=self.manager.profiles['primary'];listener=SimpleNamespace(status='LISTEN',laddr=SimpleNamespace(port=8188,ip='127.0.0.1'),pid=555)
        owned=[profile['python'],'-s',profile['entry'],'--listen','127.0.0.1','--port','8188']
        for argv,expected in ((owned,True),([profile['python'],'-s',str(self.root/'other.py'),'--listen','127.0.0.1','--port','8188'],False),
                              ([profile['python'],'-s',profile['entry'],'--listen','0.0.0.0','--port','8188'],False)):
            process=Mock();process.exe.return_value=profile['python'];process.cmdline.return_value=argv;process.cwd.return_value=profile['root']
            with self.subTest(argv=argv[2:]),patch.object(psutil,'net_connections',return_value=[listener]),patch.object(psutil,'Process',return_value=process):
                if expected:self.assertIs(self.manager.process(profile),process)
                else:
                    with self.assertRaisesRegex(ValueError,'owned by another command'):self.manager.process(profile)
                process.terminate.assert_not_called()
    def test_launch_recovery_argv_pidfile_and_spawn_attestation(self):
        profiles=self.manager.profiles;profiles['primary']['pidfile']=str(self.root/'comfyui.pid');pidfile=Path(profiles['primary']['pidfile'])
        for identifier,tail in (('primary',None),('hidream',['--install-root',str(Path(profiles['hidream']['root']).parent)]),
                                ('h3',['--comfy-root',profiles['h3']['root']]),('qwen21',['--comfy-root',profiles['qwen21']['root']]),
                                ('moss',['--comfy-root',profiles['moss']['root']])):
            with self.subTest(identifier=identifier):
                pidfile.unlink(missing_ok=True);spawned=[];profile=profiles[identifier]
                attest=lambda pid:spawned.append((pid,pidfile.exists()))
                with patch('backends.subprocess.Popen',return_value=Mock(pid=4321)) as popen,patch('backends.gpu_memory.read') as read:
                    self.assertEqual(self.manager.launch_recovery(profile,on_spawn=attest),4321)
                argv=popen.call_args.args[0];self.assertEqual(popen.call_args.kwargs['cwd'],profile['root'])
                self.assertEqual(argv[:3],[profile['python'],'-s',profile['entry']]);self.assertEqual(spawned,[(4321,False)],'attested before any pidfile work')
                if identifier=='primary':
                    read.assert_not_called();self.assertEqual(argv[argv.index('--reserve-vram')+1],'0.6')
                    self.assertTrue(self.manager.matches_configured_process(profile,profile['python'],argv,profile['root']))
                    self.assertEqual(pidfile.read_text(),'4321');self.assertEqual(self.manager.last_launch_reserve['profile'],'primary')
                else:
                    self.assertEqual(argv[3:],tail);self.assertFalse(pidfile.exists(),'only the primary launcher owns comfyui.pid')
                    self.assertTrue(self.manager.matches_configured_process(profile,profile['python'],argv,profile['root']))

    @unittest.skipUnless(os.name=='nt','reads the Windows process list')
    def test_windows_name_fallback_reads_the_process_list_and_starts_nothing(self):
        # A name read through a helper program was late on a busy processor, and every launch was refused.
        with patch('backends.subprocess.run',side_effect=AssertionError('no helper program')),patch('backends.subprocess.Popen',side_effect=AssertionError('no helper program')):
            self.assertEqual(Path(BackendManager.windows_process_name(os.getpid())).stem.casefold(),Path(__import__('psutil').Process().name()).stem.casefold())
            self.assertEqual(BackendManager.windows_process_name(4),'System')
            self.assertIsNone(BackendManager.windows_process_name(3))

    def test_windows_name_fallback_refuses_what_is_no_process_number(self):
        for pid in (0,-1,None,'4'):self.assertIsNone(BackendManager.windows_process_name(pid))

    def test_windows_name_fallback_closes_the_list_it_could_not_read(self):
        kernel=Mock();kernel.CreateToolhelp32Snapshot.return_value=7;kernel.Process32FirstW.return_value=0
        with patch('backends.os.name','nt'),patch('backends.ctypes.WinDLL',return_value=kernel,create=True):
            self.assertIsNone(BackendManager.windows_process_name(20))
        kernel.CloseHandle.assert_called_once_with(7);kernel.Process32NextW.assert_not_called()


if __name__=='__main__':unittest.main()
