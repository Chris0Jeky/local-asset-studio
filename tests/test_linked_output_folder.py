"""ComfyUI's output folder moved to another drive and linked back: finished pictures still reach the library."""
import os
import subprocess
import unittest

import test_looks as fixture


class LinkedOutputFolderTests(unittest.TestCase):
    setUp = fixture.LookTests.setUp

    def link(self, link, target):
        try: os.symlink(target, link, target_is_directory=True); return
        except OSError:
            if os.name != 'nt': self.skipTest('directory links are unavailable here')
        made = subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)], capture_output=True, text=True)
        if made.returncode: self.skipTest('neither a symlink nor a junction could be created: ' + made.stdout + made.stderr)

    def test_a_linked_output_folder_is_indexed_and_still_contained(self):
        moved = self.root / 'second-drive/output'; (moved / 'Studio').mkdir(parents=True); (moved / 'Studio/result.png').write_bytes(b'picture bytes')
        (moved.parent / 'secret.png').write_bytes(b'outside')
        comfy = self.root / 'fake-comfy'; comfy.mkdir(exist_ok=True)
        if (comfy / 'output').exists(): (comfy / 'output').rmdir()
        self.link(comfy / 'output', moved)
        job = self.studio.jobs[self.studio.create_job({'preset_id': self.studio.catalog()['presets'][0]['id'], 'controls': {}}, enqueue=False)['id']]
        job['outputs'] = [{'filename': 'result.png', 'subfolder': 'Studio', 'type': 'output', 'media_type': 'image'},
                          {'filename': 'secret.png', 'subfolder': '..', 'type': 'output', 'media_type': 'image'}]
        self.studio.index_outputs(job)
        self.assertIn('asset_id', job['outputs'][0], job['outputs'][0].get('snapshot_error')); self.assertNotIn('snapshot_error', job['outputs'][0])
        self.assertNotIn('asset_id', job['outputs'][1]); self.assertEqual(job['outputs'][1]['snapshot_error'], 'Path escapes the repository')


if __name__ == '__main__': unittest.main()
