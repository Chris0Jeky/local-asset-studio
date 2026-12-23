"""Models in the folders ComfyUI also reads (extra_model_paths.yaml): found, shown, never fetched again. Synthetic files only."""
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import test_preset_model_readiness as fixture
from test_server import server
import extra_model_paths
import i2v_diagnostics
import model_library

MOVED = 'diffusion_models/sub/big.safetensors'


class ParseTests(unittest.TestCase):
    def test_the_documented_shape(self):
        text = ('\ufeff# moved\nother_drive:   # note\n    base_path: "H:/Models"\n    is_default: true\n    checkpoints: checkpoints/  # here\n'
                '    unet: |\n        unet\n        diffusion_models\n\n    vae: vae/\nempty:\n')
        self.assertEqual(extra_model_paths.parse(text), {'other_drive': {'base_path': 'H:/Models', 'is_default': 'true', 'checkpoints': 'checkpoints/', 'unet': 'unet\ndiffusion_models', 'vae': 'vae/'}, 'empty': {}})

    def test_anything_else_is_refused_not_guessed(self):
        for text in ('checkpoints: x/\n', '    vae: vae/\n', 'a:\n  - one\n', 'a: {b: c}\n', 'a:\n  b: "open\n', 'a:\n\tb: c\n'):
            with self.subTest(text=text), self.assertRaises(ValueError): extra_model_paths.parse(text)


class ExtraFolderTests(unittest.TestCase):
    setUp = fixture.PresetModelReadinessTests.setUp
    studio = fixture.PresetModelReadinessTests.studio
    health = fixture.PresetModelReadinessTests.health
    put = fixture.PresetModelReadinessTests.put
    pin = fixture.PresetModelReadinessTests.pin
    requirements = fixture.PresetModelReadinessTests.requirements

    def moved(self, body=b'synthetic'):
        self.preset['model_files'] = [MOVED]; self.graph = {'1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'sub/big.safetensors'}}}
        self.schema = {'UNETLoader': {'input': {'required': {'unet_name': [['sub/big.safetensors']]}}, 'output': []}}
        self.pin(MOVED); self.listing('drive:\n    base_path: ../other\n    unet: diffusion_models/\n')
        return self.put(MOVED, body, self.root/'other')

    def listing(self, text): (self.root/'comfy/extra_model_paths.yaml').write_text(text, encoding='utf-8')

    def test_a_moved_model_is_present_with_its_place_and_is_never_downloaded_again(self):
        path = self.moved(); studio = self.studio()
        self.assertNotIn('fixture', self.health(studio)['missing_models'])
        row = self.requirements(studio)[MOVED]; self.assertEqual((row['present'], row['installable'], Path(row['path'])), (True, False, path.resolve())); self.assertIn(str(path), row['note'])
        library = studio.library.snapshot(); asset, = library['assets']; self.assertEqual((asset['present'], asset['size_matches'], asset['installable'], asset['elsewhere']), (True, True, False, str(path)))
        self.assertEqual([(item['file'], item['elsewhere']) for item in library['inventory']], [(MOVED, str(path))]); self.assertIsNone(library['extra_folders_problem'])
        with patch.object(model_library, 'urlopen', side_effect=AssertionError('nothing may be fetched')):
            for install in (studio.library.start_install, studio.library.install):
                with self.assertRaisesRegex(ValueError, 'never copies or deletes'): install('model-pin')
        self.assertFalse((self.root/'comfy/models'/MOVED).exists())
        self.assertIn('library pin (not re-hashed', studio._provenance(self.preset, self.graph, [])['models'][0]['basis'])

    def test_a_comparison_hashes_the_moved_file_where_it_is(self):
        path = self.moved(); self.manifest[0]['sha256'] = hashlib.sha256(b'synthetic').hexdigest(); studio = self.studio(); preset, graph = self.preset, self.graph
        with patch.object(server.wan_capacity, 'enforce'), patch.object(studio, 'host_commit_preflight'), patch.object(studio, 'node_info', return_value=self.schema), patch.object(studio, 'validate_graph'), patch.object(studio, '_request', return_value={'system': {}, 'devices': []}):
            bundle = studio.production_preflight(preset, graph)
        self.assertEqual([Path(m['path']) for m in bundle['models']], [path.resolve()])

    def test_a_video_report_names_the_moved_file(self):
        self.moved(); path = self.put('diffusion_models/plain.safetensors', root=self.root/'other'); self.graph['1']['inputs']['unet_name'] = 'plain.safetensors'
        record, = i2v_diagnostics.model_records(self.studio(), self.graph, self.root)
        self.assertEqual((record['present'], Path(record['path'])), (True, path))

    def test_the_main_folder_wins_and_an_absent_drive_is_missing(self):
        path = self.moved(); main = self.put(MOVED); studio = self.studio()
        self.assertEqual(Path(self.requirements(studio)[MOVED]['path']), main.resolve()); self.assertNotIn('elsewhere', studio.library.snapshot()['assets'][0])
        main.unlink(); path.unlink(); row = self.requirements(studio)[MOVED]
        self.assertEqual((row['present'], row['installable']), (False, True)); self.assertIn(MOVED, self.health(studio)['missing_models']['fixture'])

    def test_a_file_of_another_size_is_a_mismatch_there_too(self):
        self.moved(b'something else'); row = self.requirements(self.studio())[MOVED]
        self.assertTrue(row['present']); self.assertEqual(row['pin_mismatch']['observed_bytes'], 14)

    def test_a_drive_that_fails_during_the_walk_leaves_the_library_readable(self):
        self.moved(); library = self.studio().library; real = Path.resolve
        def broken(path, *args, **kwargs):
            if 'other' in path.parts: raise OSError('the network name is gone')
            return real(path, *args, **kwargs)
        with patch.object(Path, 'resolve', broken): snapshot = library.snapshot(); self.assertFalse(extra_model_paths.within(library.extra(), self.root))
        self.assertFalse(snapshot['assets'][0]['present'])
        with patch.object(Path, 'rglob', side_effect=OSError('the network name is gone')) as walk: self.assertEqual(list(extra_model_paths.files(self.root)), []); walk.assert_called_once()

    def test_an_unreadable_list_says_so_instead_of_only_missing(self):
        self.moved(); self.listing('drive\n'); studio = self.studio(); row = self.requirements(studio)[MOVED]
        self.assertFalse(row['present']); self.assertIn('extra_model_paths.yaml could not be read', row['note']); self.assertIn('could not be read', studio.library.snapshot()['extra_folders_problem'])

    def test_a_run_may_use_the_moved_file_but_not_one_outside_every_folder(self):
        path = self.moved(); extra = self.studio().library.extra()
        self.assertTrue(extra_model_paths.within(extra, path.resolve())); self.assertFalse(extra_model_paths.within(extra, self.root/'elsewhere.safetensors'))
        self.assertIsNone(extra_model_paths.find(extra, 'diffusion_models/../../comfy/extra_model_paths.yaml'))


if __name__ == '__main__': unittest.main()
