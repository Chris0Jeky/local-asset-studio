"""The static workflow inspector reads filenames, not pin/receipt/install state."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'app'))
from model_library import ModelLibrary
from server import Studio


class WorkflowInventoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.lib = ModelLibrary(self.root, self.root / 'comfy')
        self.lib.comfy.mkdir()
        self.studio = Studio.__new__(Studio)
        self.studio.library = self.lib
        self.studio.node_info = lambda: {'Loader': {}}

    def inspect(self, *names):
        graph = {'1': {'class_type': 'Loader', 'inputs': {'names': list(names)}}}
        return self.studio.inspect_workflow({'workflow': graph})

    def test_no_file_references_need_no_disk_or_manifest_access(self):
        with patch.object(self.lib, 'manifest', side_effect=AssertionError('read pin manifest')), \
             patch.object(Path, 'rglob', side_effect=AssertionError('scanned disk')):
            result = self.inspect('just words')
        self.assertTrue(result['schema_available'])
        self.assertEqual((result['node_count'],result['models'],result['missing_models']), (1, [], []))

    def test_names_use_primary_and_extra_folders_without_checking_pins_or_storage(self):
        path = self.lib.models / 'loras' / 'nested' / 'Alpha.GGUF'
        path.parent.mkdir(parents=True)
        path.write_bytes(b'primary')
        extra = self.root / 'extra'
        extra.mkdir()
        (extra / 'beta.pt').write_bytes(b'extra')
        (self.lib.comfy / 'extra_model_paths.yaml').write_text(
            'fixture:\n  base_path: ../extra\n  loras: .\n', encoding='utf-8')
        with patch.object(self.lib, 'manifest', side_effect=AssertionError('read pin manifest')), \
             patch('model_library.shutil.disk_usage', side_effect=AssertionError('sampled disk')):
            report = self.inspect('nested\\Alpha.GGUF', 'Alpha.GGUF', 'beta.pt', 'not-there.pt')
        self.assertEqual(report['models'], ['Alpha.GGUF','beta.pt','nested/Alpha.GGUF','not-there.pt'])
        self.assertEqual(report['missing_models'], ['not-there.pt'])

    def test_ignored_suffixes_are_not_statted_by_inventory(self):
        folder = self.lib.models / 'loras'
        folder.mkdir(parents=True)
        skip = folder / 'many-bytes-of-not-a-weight.txt'
        skip.touch()
        (folder / 'a.onnx').write_bytes(b'abc')
        real = Path.is_file
        def is_file(path):
            if path == skip:
                self.fail('stat of a non-model entry')
            return real(path)
        with patch.object(Path, 'is_file', is_file):
            self.assertEqual(self.inspect('a.onnx')['missing_models'], [])
        self.assertEqual(self.lib.snapshot()['inventory'], [{'folder':'loras','file':'loras/a.onnx','bytes':3}])

    def test_inventory_deduplicates_primary_before_extra_and_skips_weight_named_directories(self):
        primary = self.lib.models / 'loras'
        primary.mkdir(parents=True)
        (primary / 'same.pt').write_bytes(b'primary')
        (primary / 'also.pt').mkdir()
        (primary / 'also.pt/inside.pt').write_bytes(b'inner')
        secondary = self.root / 'extra'
        secondary.mkdir()
        (secondary / 'same.pt').write_bytes(b'extra-copy')
        rows = self.lib.inventory({'loras': [secondary]})
        self.assertEqual({item['file'] for item in rows}, {'loras/same.pt', 'loras/also.pt/inside.pt'})
        self.assertEqual(len(rows), 2)
        same = next(row for row in rows if row['file'] == 'loras/same.pt')
        self.assertEqual(same, {'file': 'loras/same.pt', 'folder': 'loras', 'bytes': 7})

    def test_inspection_is_a_live_observation_not_a_cache(self):
        folder = self.lib.models / 'vae'
        folder.mkdir(parents=True)
        model = folder / 'local.pt'
        self.assertEqual(self.inspect('local.pt')['missing_models'], ['local.pt'])
        model.touch()
        self.assertEqual(self.inspect('local.pt')['missing_models'], [])
        model.unlink()
        self.assertEqual(self.inspect('local.pt')['missing_models'], ['local.pt'])

    def test_invalid_manifest_still_blocks_models_view_but_not_filename_inspection(self):
        path = self.root / 'models' / 'library.json'
        path.parent.mkdir()
        path.write_text(json.dumps({'assets': {}}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'assets list'):
            self.lib.snapshot()
        self.assertEqual(self.inspect('absent.pth')['missing_models'], ['absent.pth'])
