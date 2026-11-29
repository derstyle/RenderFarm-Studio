import importlib.machinery
from pathlib import Path
import tempfile
import unittest

module_path = Path(__file__).parents[1] / 'src' / 'farmcheck.pyw'
mod = importlib.machinery.SourceFileLoader('farmcheck', str(module_path)).load_module()

class Tests(unittest.TestCase):
    def test_shared_directory_probe_does_not_touch_queue(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ('01_INBOX', '02_STATUS', '03_FINISHED'):
                (root/name).mkdir()
            job = root / '01_INBOX' / 'important.json'
            job.write_text('some job', encoding='utf-8')
            out, folderinfo = mod.check_shared_folder(str(root))
            self.assertEqual(out, root.resolve())
            self.assertTrue(all(folderinfo.values()))
            self.assertEqual(job.read_text(encoding='utf-8'), 'some job')
            self.assertFalse(any(root.glob('.renderfarm_writecheck*')))

    def test_does_not_create_unreachable_root(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                mod.check_shared_folder(str(Path(temp)/'nonexistent'))

    def test_only_local_comfy(self):
        with self.assertRaises(ValueError):
            mod.api_json('http://evil.example:8188', '/system_stats')

    def test_api_workflow_validation(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'wf.json'
            path.write_text('{"1":{"class_type":"CLIPTextEncode","inputs":{}}}',encoding='utf-8')
            self.assertEqual(len(mod.load_api_workflow(str(path))), 1)
            path.write_text('{"nodes":[]}',encoding='utf-8')
            with self.assertRaises(ValueError):
                mod.load_api_workflow(str(path))

if __name__ == '__main__':
    unittest.main()