import errno
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import URLError
from test_server import server, FakeStudio, GRAPH, PRESET
import backends
from backends import PRIMARY_RESERVE_VRAM, BackendManager
import gpu_memory
from runtime_recovery import RuntimeRecovery


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        for name in ('config','presets','workflows/api','comfy'):(self.root/name).mkdir(parents=True,exist_ok=True)
        (self.root/'config/local.json').write_text(json.dumps({'comfy_root':str(self.root/'comfy')}))
        (self.root/'presets/catalog.json').write_text(json.dumps({'presets':[PRESET]}))
        (self.root/'workflows/api/demo-api.json').write_text(json.dumps(GRAPH))
        self.threads=patch.object(threading.Thread,'start',lambda *_:None);self.threads.start()
        self.studio=FakeStudio(self.root,[{'queue_running':[],'queue_pending':[]},{'prompt_id':'old-runtime'}, {'old-runtime':{'status':{'status_str':'success'},'outputs':{}}}])
    def tearDown(self):
        self.threads.stop();self.tmp.cleanup()

    def begin_switch(self, manager, identifier='primary'):
        with self.studio.lock:manager._admit_shared();manager._begin_switch(identifier)

    def test_snapshot_locks_copies_but_not_endpoint_requests(self):
        manager=self.studio.backends;deepcopy=backends.copy.deepcopy;copied=[]
        manager.operation={'status':'running'};manager.last_launch_reserve={'reserve_gib':0.6}
        def checked_copy(value):
            self.assertTrue(self.studio.lock._is_owned());copied.append(value)
            return deepcopy(value)
        def request(*args):
            self.assertFalse(self.studio.lock._is_owned())
            return {}
        with patch.object(manager,'request',side_effect=request),patch.object(backends.copy,'deepcopy',side_effect=checked_copy):
            snapshot=manager.snapshot()
        self.assertEqual(copied,[manager.operation,manager.last_launch_reserve])
        self.assertIsNot(snapshot['operation'],manager.operation);self.assertIsNot(snapshot['last_launch_reserve'],manager.last_launch_reserve)

    def test_switch_operation_mutations_hold_snapshot_lock(self):
        manager=self.studio.backends;mutations=[];lock=self.studio.lock
        class CheckedOperation(dict):
            def __setitem__(self,key,value):
                mutations.append((key,lock._is_owned()));super().__setitem__(key,value)
            def update(self,*args,**kwargs):
                mutations.append(('update',lock._is_owned()));super().update(*args,**kwargs)
            def setdefault(self,*args):
                mutations.append(('setdefault',lock._is_owned()));return super().setdefault(*args)
        for outcome in ('completed','exited','timeout'):
            with self.subTest(outcome=outcome):
                self.begin_switch(manager);mutations.clear();manager.operation=CheckedOperation(manager.operation)
                manager.profiles['primary']['pidfile']=str(self.root/'comfyui.pid')
                stopped=MagicMock(pid=1111);stopped.create_time.return_value=1.0
                launched=MagicMock(pid=4321);launched.poll.return_value=1 if outcome=='exited' else None
                def process(profile):
                    if profile['id']=='hidream':return stopped
                    if profile['id']=='primary' and 'pid' in manager.operation:return launched
                with patch.object(manager,'available',return_value=True),patch.object(manager,'_idle',return_value=True), \
                     patch.object(manager,'process',side_effect=process),patch.object(manager,'_check_startup_processes',return_value={}), \
                     patch.object(manager,'request',return_value={'system':{} if outcome=='timeout' else {'ready':True},'devices':[]}), \
                     patch('backends.time.sleep'), \
                     patch('backends.subprocess.Popen',return_value=launched):
                    manager._switch('primary')
                self.assertEqual(manager.operation['status'],'completed' if outcome=='completed' else 'failed')
                if outcome=='timeout':self.assertEqual(manager.operation['preserved_pid'],launched.pid)
                self.assertTrue(mutations);self.assertEqual([key for key,owned in mutations if not owned],[])

    def test_only_exact_entry_python_and_loopback_process_are_owned(self):
        profile=self.studio.backends.profiles['primary'];argv=[profile['python'],profile['entry'],'--listen','127.0.0.1','--port','8188']
        self.assertTrue(BackendManager.matches_configured_process(profile,profile['python'],argv,profile['root']))
        for bad in ([profile['python'],'another.py',*argv[2:]], [*argv[:-1],'8199'], [*argv[:3],'0.0.0.0',*argv[4:]]):
            self.assertFalse(BackendManager.matches_configured_process(profile,profile['python'],bad,profile['root']))
        self.assertFalse(BackendManager.matches_configured_process(profile,str(self.root/'foreign.exe'),argv,profile['root']))

    def test_opt_in_auto_reserve_covers_what_other_processes_hold_on_the_gpu(self):
        # "auto" (opt-in since the Krea 2 measurement, docs/RUNTIME-PRECONDITIONS.md section 8):
        # 3.02 GiB held elsewhere + the 0.7 GiB margin -> 3.8.
        self.assertEqual(self.studio.backends.profiles['primary']['reserve_vram'],0.6);self.assertEqual(PRIMARY_RESERVE_VRAM,0.6)
        profile=dict(self.studio.backends.profiles['primary'],reserve_vram='auto')
        reading={'adapters':{'0x0_0x102fb_0':{2304:{'dedicated_bytes':2282*2**20,'shared_bytes':0},30868:{'dedicated_bytes':811*2**20,'shared_bytes':0}}},'unknown_reason':None}
        with patch('backends.gpu_memory.read',return_value=reading):argv=BackendManager.primary_argv(profile)
        self.assertEqual(argv.count('--reserve-vram'),1)
        self.assertEqual(argv[argv.index('--reserve-vram')+1],'3.8')
        self.assertTrue(BackendManager.matches_configured_process(profile,profile['python'],argv,profile['root']))
        with patch('backends.gpu_memory.read',return_value={'adapters':None,'unknown_reason':'counters unavailable'}):argv=BackendManager.primary_argv(profile)
        self.assertEqual(argv[argv.index('--reserve-vram')+1],format(gpu_memory.FALLBACK_GIB,'g'))

    def test_configured_primary_reserve_is_used_verbatim_and_validated(self):
        profile=dict(self.studio.backends.profiles['primary'],reserve_vram=BackendManager.configured_reserve('0.6'))
        with patch('backends.gpu_memory.read') as read:argv=BackendManager.primary_argv(profile)
        read.assert_not_called();self.assertEqual(argv[argv.index('--reserve-vram')+1],'0.6')
        for bad in (True,-1,13,'many',float('nan'),None,[1]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):BackendManager.configured_reserve(bad)

    def test_primary_pinned_memory_flag_is_explicit_and_default_off(self):
        profile=self.studio.backends.profiles['primary']
        self.assertNotIn('--disable-pinned-memory',BackendManager.primary_argv(profile))
        profile['disable_pinned_memory']=True
        self.assertIn('--disable-pinned-memory',BackendManager.primary_argv(profile))

    def test_primary_launch_loads_the_vram_guard_unless_configured_off(self):
        profile=self.studio.backends.profiles['primary'];self.assertTrue(profile['vram_guard'])
        argv=BackendManager.primary_argv(profile)
        self.assertEqual(argv[argv.index('--extra-model-paths-config')+1],str(backends.VRAM_GUARD_PATHS))
        self.assertTrue(BackendManager.matches_configured_process(profile,profile['python'],argv,profile['root']))
        self.studio.config['primary_vram_guard']=False
        self.assertFalse(BackendManager(self.studio).profiles['primary']['vram_guard'])
        for other in ('hidream','h3','qwen21'):self.assertNotIn('vram_guard',self.studio.backends.profiles[other])

    def test_primary_launch_env_sets_gpu_resource_cache_size_on_a_copy_only(self):
        manager=self.studio.backends;manager.profiles['primary']['pidfile']=str(self.root/'comfyui.pid')
        launched=MagicMock(pid=4321)
        with patch.dict(os.environ,{'STUDIO_TEST_SENTINEL':'present'}):
            os.environ.pop('GPU_RESOURCE_CACHE_SIZE',None)
            with patch('backends.subprocess.Popen',return_value=launched) as popen:
                self.assertEqual(manager.launch_recovery(manager.profiles['primary']),4321)
            env=popen.call_args.kwargs['env']
            self.assertEqual(env['GPU_RESOURCE_CACHE_SIZE'],'1');self.assertEqual(env['STUDIO_TEST_SENTINEL'],'present')
            self.assertIsNone(os.environ.get('GPU_RESOURCE_CACHE_SIZE'))
            for other in ('hidream','h3','qwen21','moss'):
                with patch('backends.subprocess.Popen',return_value=launched) as popen_other:
                    manager.launch_recovery(manager.profiles[other])
                self.assertIs(popen_other.call_args.kwargs['env'] is None, True)  # a failure must not print the environment
        self.studio.config['primary_gpu_resource_cache_size']=False
        opted_out=BackendManager(self.studio)
        self.assertFalse(opted_out.profiles['primary']['gpu_resource_cache_size'])
        self.assertIsNone(opted_out.launch_env(opted_out.profiles['primary']).get('GPU_RESOURCE_CACHE_SIZE'))

    def test_default_primary_reserve_is_the_measured_fixed_0_6(self):
        profile=self.studio.backends.profiles['primary']
        with patch('backends.gpu_memory.read') as read:argv=BackendManager.primary_argv(profile)
        read.assert_not_called();self.assertEqual(argv[argv.index('--reserve-vram')+1],'0.6')

    def test_switch_actually_launches_primary_with_the_reserve_flag(self):
        # primary_argv alone would stay green if the call site were reverted; assert what Popen receives.
        manager=self.studio.backends;manager.profiles['primary']['pidfile']=str(self.root/'comfyui.pid');manager.profiles['primary']['reserve_vram']='auto'
        self.begin_switch(manager)
        launched=MagicMock(pid=4321);launched.poll.return_value=1
        reserve={'reserve_gib':3.8,'basis':'measured','others_bytes':3*2**30,'adapter':'a','unknown_reason':None}
        with patch.object(manager,'available',return_value=True),patch.object(manager,'_idle',return_value=True), \
             patch.object(manager,'process',return_value=None),patch.object(manager,'configured_processes',return_value=[]), \
             patch('backends.gpu_memory.launch_reserve_gib',return_value=reserve), \
             patch.dict(os.environ,{'STUDIO_TEST_SENTINEL':'present'}), \
             patch('backends.subprocess.Popen',return_value=launched) as popen:
            os.environ.pop('GPU_RESOURCE_CACHE_SIZE',None);manager._switch('primary')
            self.assertIsNone(os.environ.get('GPU_RESOURCE_CACHE_SIZE'))
        argv=popen.call_args.args[0];env=popen.call_args.kwargs['env']
        self.assertEqual(env['GPU_RESOURCE_CACHE_SIZE'],'1');self.assertEqual(env['STUDIO_TEST_SENTINEL'],'present')
        self.assertEqual(argv[argv.index('--reserve-vram')+1],'3.8')
        self.assertEqual(manager.operation['launch_reserve']['reserve_gib'],3.8);self.assertEqual(manager.snapshot()['last_launch_reserve']['basis'],'measured')
        self.assertEqual(argv[:3],[manager.profiles['primary']['python'],'-s',manager.profiles['primary']['entry']])
        self.assertEqual(manager.operation['status'],'failed');self.assertFalse(manager.busy)

    def test_switch_keeps_the_reserve_anomaly_list_and_records_stopped_pids(self):
        # Issue #983: the switch used to overwrite launch_reserve_gib's excluded_pids (counter anomalies) with
        # the just-stopped backend PIDs. Drives the full _switch so line 379 executes.
        manager=self.studio.backends;manager.profiles['primary']['pidfile']=str(self.root/'comfyui.pid');manager.profiles['primary']['reserve_vram']='auto'
        self.begin_switch(manager)
        stopped=MagicMock(pid=1111);stopped.create_time.return_value=111.0
        launched=MagicMock(pid=4321);launched.poll.return_value=1
        reserve={'reserve_gib':4.7,'basis':'reconciled','others_bytes':4*2**30,'adapter':'a','adapter_total_bytes':4*2**30,
                 'excluded_pids':[2288],'unknown_reason':None}
        def fake_process(profile):return stopped if profile['id']=='hidream' else None
        with patch.object(manager,'available',return_value=True),patch.object(manager,'_idle',return_value=True), \
             patch.object(manager,'process',side_effect=fake_process),patch.object(manager,'configured_processes',return_value=[]), \
             patch('backends.gpu_memory.launch_reserve_gib',return_value=reserve), \
             patch('backends.subprocess.Popen',return_value=launched):
            manager._switch('primary')
        record=manager.snapshot()['last_launch_reserve']
        self.assertEqual(record['excluded_pids'],[2288]);self.assertEqual(record['stopped_pids'],[1111])
        self.assertEqual(manager.operation['launch_reserve']['stopped_pids'],[1111])

    def test_switch_records_impossible_counters_with_the_launch_reserve(self):
        # Issue #983, owner decision 27 Sep 2026: impossible readings are kept as evidence on the launch record.
        manager=self.studio.backends;manager.profiles['primary']['pidfile']=str(self.root/'comfyui.pid');manager.profiles['primary']['reserve_vram']='auto'
        self.begin_switch(manager)
        launched=MagicMock(pid=4321);launched.poll.return_value=1;adapter='0x00000000_0x000102fb_0'
        reading={'adapters':{adapter:{2304:{'dedicated_bytes':int(65.9*2**30),'shared_bytes':0},30868:{'dedicated_bytes':812*2**20,'shared_bytes':0}}},
                 'adapter_totals':{adapter:4*2**30},'unknown_reason':None,'adapter_unknown_reason':None}
        with patch.object(manager,'available',return_value=True),patch.object(manager,'_idle',return_value=True), \
             patch.object(manager,'process',return_value=None),patch.object(manager,'configured_processes',return_value=[]), \
             patch('backends.gpu_memory.read',return_value=reading),patch('backends.subprocess.Popen',return_value=launched):
            manager._switch('primary')
        record=manager.snapshot()['last_launch_reserve']
        self.assertEqual([(row['pid'],row['dedicated_bytes'],row['adapter_total_bytes']) for row in record['anomalies']],[(2304,int(65.9*2**30),4*2**30)])
        self.assertEqual((record['basis'],record['excluded_pids']),('reconciled',[2304]))

    def test_local_uncertain_and_external_queue_each_prevent_switch(self):
        manager=self.studio.backends
        with patch.object(manager,'available',return_value=True),patch.object(manager,'configured_processes',return_value=[]), \
             patch.object(manager,'request',return_value={'queue_running':[],'queue_pending':[]}):
            self.studio.jobs['unknown']={'status':'uncertain'}
            with self.assertRaisesRegex(ValueError,'reconcile'):manager.switch('hidream')
            self.studio.jobs.clear()
            with patch.object(manager,'request',return_value={'queue_pending':[['external-job']]}):
                with self.assertRaisesRegex(ValueError,'queue was preserved'):manager.switch('hidream')
            self.assertFalse(manager.busy)

    def test_generation_cannot_enter_during_switch_and_old_job_keeps_backend(self):
        manager=self.studio.backends;manager.busy=True
        with self.assertRaisesRegex(ValueError,'switch is running'):self.studio.create_job({'preset_id':'demo'})
        self.assertTrue(self.studio.queue.empty());manager.busy=False
        job=self.studio.create_job({'preset_id':'demo'});internal=self.studio.jobs[job['id']]
        original=internal['comfy_url']
        # Model a confirmed selection change; a saved/local mismatch now refuses
        # new submission. The older job still retains its captured endpoint.
        self.studio._write_json_atomic(manager.state_path,{'active':'hidream','operation':{'status':'completed','target':'hidream'}})
        manager.activate('hidream')
        self.studio._run(internal)
        self.assertTrue(self.studio.requests)
        for args,kwargs in self.studio.requests:
            if args[0].startswith(('/queue','/prompt','/history')):self.assertEqual(kwargs['base_url'],original)
        with self.assertRaisesRegex(ValueError,'Main library'):self.studio.prepare({'preset_id':'demo'})

    def test_restart_keeps_legacy_running_switch_and_does_not_launch(self):
        state=self.root/'.runtime/backend-state.json';state.parent.mkdir(exist_ok=True)
        state.write_text(json.dumps({'active':'hidream','operation':{'status':'running','target':'primary'}}))
        manager=BackendManager(self.studio)
        self.assertEqual(manager.active,'hidream');self.assertEqual(manager.operation['status'],'running')
        self.assertFalse(manager.busy)

    def test_restart_restores_hidream_routing(self):
        state=self.root/'.runtime/backend-state.json';state.parent.mkdir(exist_ok=True)
        state.write_text(json.dumps({'active':'hidream'}))
        self.studio._schema={'stale':True};self.studio._schema_at=123
        manager=BackendManager(self.studio)
        profile=manager.profiles['hidream']
        self.assertEqual(manager.active,'hidream');self.assertEqual(manager.snapshot()['active'],'hidream')
        self.assertEqual(self.studio.comfy_url,profile['url'])
        self.assertEqual(self.studio.comfy_root,Path(profile['root']))
        self.assertEqual(self.studio.library.backend_id,'hidream')
        self.assertEqual(self.studio.library.comfy,Path(profile['root']).resolve())
        self.assertIsNone(self.studio._schema);self.assertEqual(self.studio._schema_at,0)

    def test_restart_with_invalid_or_missing_state_falls_back_to_primary(self):
        state=self.root/'.runtime/backend-state.json';state.parent.mkdir(exist_ok=True)
        for payload in ({'active':'no-such-backend'},{'active':None}, {},'not-json',None):
            with self.subTest(payload=payload):
                hidream=self.studio.backends.profiles['hidream']
                self.studio.comfy_url=hidream['url'];self.studio.comfy_root=Path(hidream['root'])
                self.studio._schema={'stale':True};self.studio._schema_at=123
                if payload is None:
                    if state.is_file():state.unlink()
                elif payload=='not-json':state.write_text('{invalid')
                else:state.write_text(json.dumps(payload))
                manager=BackendManager(self.studio)
                profile=manager.profiles['primary']
                self.assertEqual(manager.active,'primary');self.assertEqual(manager.snapshot()['active'],'primary')
                self.assertEqual(self.studio.comfy_url,profile['url'])
                self.assertEqual(self.studio.comfy_root,Path(profile['root']))
                self.assertEqual(self.studio.library.backend_id,'primary')
                self.assertEqual(self.studio.library.comfy,Path(profile['root']).resolve())
                self.assertIsNone(self.studio._schema);self.assertEqual(self.studio._schema_at,0)

    def test_prelisten_protected_python_candidate_blocks_recovery_launch(self):
        import psutil
        manager=self.studio.backends;profile=manager.profiles['primary'];candidate=MagicMock()
        candidate.name.return_value=Path(profile['python']).name
        candidate.exe.side_effect=psutil.AccessDenied(pid=17)
        recovery=RuntimeRecovery(self.studio);launch=MagicMock()
        with patch('psutil.process_iter',return_value=[candidate]),patch.object(manager,'request',side_effect=URLError(OSError(errno.ECONNREFUSED,'refused'))), \
             patch.object(manager,'process',return_value=None),patch.object(manager,'launch_recovery',launch):
            result=recovery.tick()
        self.assertEqual(result['status'],'foreign-or-ambiguous-listener')
        launch.assert_not_called()

    def test_unrelated_protected_process_is_not_a_configured_launcher_candidate(self):
        import psutil
        manager=self.studio.backends;candidate=MagicMock();candidate.name.return_value='node.exe';candidate.exe.side_effect=psutil.AccessDenied(pid=18)
        with patch('psutil.process_iter',return_value=[candidate]):
            self.assertEqual(manager.configured_processes(manager.profiles['primary']),[])
        candidate.exe.assert_not_called()

    def test_process_without_a_readable_name_remains_ambiguous(self):
        import psutil
        manager=self.studio.backends;candidate=MagicMock();candidate.name.side_effect=psutil.AccessDenied(pid=18)
        with patch('psutil.process_iter',return_value=[candidate]):
            with self.assertRaisesRegex(ValueError,'identity could not be read'):manager.configured_processes(manager.profiles['primary'])

    def test_blank_psutil_name_uses_windows_name_fallback_to_exclude_known_nonpython(self):
        manager=self.studio.backends;candidate=MagicMock();candidate.pid=284;candidate.name.return_value='';candidate.exe.side_effect=AssertionError('non-Python must not need identity inspection')
        with patch('psutil.process_iter',return_value=[candidate]),patch.object(manager,'windows_process_name',return_value='Secure System') as fallback:
            self.assertEqual(manager.configured_processes(manager.profiles['primary']),[])
        fallback.assert_called_once_with(284);candidate.exe.assert_not_called()

    def test_blank_psutil_name_fallback_python_still_blocks_protected_identity(self):
        import psutil
        manager=self.studio.backends;candidate=MagicMock();candidate.pid=20;candidate.name.return_value='';candidate.exe.side_effect=psutil.AccessDenied(pid=20)
        with patch('psutil.process_iter',return_value=[candidate]),patch.object(manager,'windows_process_name',return_value='python'):
            with self.assertRaisesRegex(ValueError,'candidate configured Python'):manager.configured_processes(manager.profiles['primary'])

    def test_blank_psutil_name_without_windows_fallback_remains_ambiguous(self):
        manager=self.studio.backends;candidate=MagicMock();candidate.pid=21;candidate.name.return_value=''
        with patch('psutil.process_iter',return_value=[candidate]),patch.object(manager,'windows_process_name',return_value=None):
            with self.assertRaisesRegex(ValueError,'process name could not be read'):manager.configured_processes(manager.profiles['primary'])

    @unittest.skipUnless(os.name=='nt','reads the Windows process list')
    def test_windows_name_fallback_reads_the_process_list_and_starts_nothing(self):
        # A name read through a helper program was late on a busy processor, and every launch was refused.
        with patch('backends.subprocess.run',side_effect=AssertionError('no helper program')),patch('backends.subprocess.Popen',side_effect=AssertionError('no helper program')):
            self.assertEqual(Path(BackendManager.windows_process_name(os.getpid())).stem.casefold(),Path(__import__('psutil').Process().name()).stem.casefold())
            self.assertEqual(BackendManager.windows_process_name(4),'System')
            self.assertIsNone(BackendManager.windows_process_name(3))

    def test_windows_name_fallback_refuses_what_is_no_process_number(self):
        for pid in (0,-1,None,'4'):self.assertIsNone(BackendManager.windows_process_name(pid))

    def test_vanished_process_does_not_block_prelisten_scan(self):
        import psutil
        manager=self.studio.backends;candidate=MagicMock();candidate.name.side_effect=psutil.NoSuchProcess(pid=19)
        with patch('psutil.process_iter',return_value=[candidate]):
            self.assertEqual(manager.configured_processes(manager.profiles['primary']),[])
