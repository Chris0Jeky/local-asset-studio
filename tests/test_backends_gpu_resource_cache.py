"""Regression for #2041: the primary ComfyUI launch carries GPU_RESOURCE_CACHE_SIZE=1 in its child environment only."""
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).parents[1] / 'app'))
from backends import BackendManager

KEY = 'GPU_RESOURCE_CACHE_SIZE'
IDLE = {'queue_running': [], 'queue_pending': []}
HEALTH = {'system': {'python_version': 'test'}}
RESERVE = {'reserve_gib': 1.0, 'basis': 'configured', 'others_bytes': None, 'adapter': None, 'unknown_reason': None}


class _Studio:
    def __init__(self, root):
        self.root = root; self.comfy_root = root / 'comfy'; self.jobs = {}; self.lock = threading.Lock()
        self.config = {'comfy_root': str(self.comfy_root), 'python': str(root / 'python.exe'),
                       'hidream_root': str(root / 'isolated/ComfyUI'), 'qwen21_root': str(root / 'qwen21/ComfyUI'),
                       'moss_root': str(root / 'moss/ComfyUI')}
        self.production = SimpleNamespace(list=lambda: [])

    def _write_json_atomic(self, path, data):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix('.tmp'); tmp.write_text(json.dumps(data)); tmp.replace(path)


class PrimaryGpuResourceCacheSize(unittest.TestCase):
    # Assertions compare single values: a failure must never print the whole environment into a log.
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.root = Path(self.temp.name)
        self.manager = BackendManager(_Studio(self.root))
        for profile in self.manager.profiles.values():
            Path(profile['root']).mkdir(parents=True, exist_ok=True)
        scan = patch('psutil.process_iter', return_value=[]); scan.start(); self.addCleanup(scan.stop)
        # Studio's own environment: a sentinel that must be inherited, and no cache setting of its own.
        env = {k: v for k, v in os.environ.items() if k != KEY}; env['STUDIO_ENV_SENTINEL'] = 'kept'
        environ = patch.dict(os.environ, env, clear=True); environ.start(); self.addCleanup(environ.stop)
        self.seen = []

    def tearDown(self):
        self.temp.cleanup()

    def popen(self, argv, **kwargs):
        # The child's effective environment: an explicit env, else whatever Studio's environment is at launch.
        effective = dict(kwargs['env']) if kwargs.get('env') is not None else dict(os.environ)
        self.seen.append((argv, effective))
        launched = Mock(pid=4321); launched.poll.return_value = 1
        return launched

    def recovery_env(self, identifier):
        with patch('backends.subprocess.Popen', side_effect=self.popen), \
             patch('backends.gpu_memory.launch_reserve_gib', return_value=dict(RESERVE)):
            self.manager.launch_recovery(self.manager.profiles[identifier])
        self.assertEqual(len(self.seen), 1)
        return self.seen[-1][1]

    def test_primary_recovery_launch_sets_cache_size_and_keeps_environment(self):
        env = self.recovery_env('primary')
        self.assertEqual(env.get(KEY), '1')
        self.assertEqual(env.get('STUDIO_ENV_SENTINEL'), 'kept', 'the launch must still inherit Studio environment')
        self.assertTrue(any(k.upper() == 'PATH' for k in env), 'the launch must still carry PATH')
        self.assertIsNone(os.environ.get(KEY), 'Studio own environment must not be changed')

    def test_primary_switch_launch_sets_cache_size(self):
        manager = self.manager
        with manager.studio.lock:
            manager._admit_shared(); manager._begin_switch('primary')
        with patch.object(manager, 'request', side_effect=lambda p, r, *a: HEALTH if r == '/system_stats' else IDLE), \
             patch.object(manager, 'available', return_value=True), patch.object(manager, '_idle', return_value=True), \
             patch.object(manager, 'process', return_value=None), patch.object(manager, 'configured_processes', return_value=[]), \
             patch('backends.gpu_memory.launch_reserve_gib', return_value=dict(RESERVE)), \
             patch('backends.subprocess.Popen', side_effect=self.popen):
            manager._switch('primary')
        self.assertEqual(len(self.seen), 1)
        argv, env = self.seen[-1]
        self.assertIn('--reserve-vram', argv)
        self.assertEqual(env.get(KEY), '1')
        self.assertEqual(env.get('STUDIO_ENV_SENTINEL'), 'kept')

    def test_isolated_runtime_launch_is_unchanged(self):
        env = self.recovery_env('qwen21')
        self.assertIsNone(env.get(KEY), 'only the primary ComfyUI launch is in scope')
        self.assertEqual(env.get('STUDIO_ENV_SENTINEL'), 'kept')

    def test_configured_off_primary_launch_drops_an_inherited_cache_size(self):
        # Turning the setting off must turn it off even when Studio's own environment carries the variable.
        self.manager.studio.config['primary_gpu_resource_cache_size'] = False
        self.manager = BackendManager(self.manager.studio)
        os.environ[KEY] = '1'
        env = self.recovery_env('primary')
        self.assertIsNone(env.get(KEY))
        self.assertEqual(env.get('STUDIO_ENV_SENTINEL'), 'kept')
        self.assertEqual(os.environ.get(KEY), '1', 'Studio own environment must not be changed')


if __name__ == '__main__':
    unittest.main()
