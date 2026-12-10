import sys,unittest, tempfile, json, threading, os, time, subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from comfy_service import discover,ComfyManager
from model_hub import CATALOG,REGISTRY,catalog_public,allowed_host,DownloadManager

class NewFeatures(unittest.TestCase):
    def test_catalog_distinct_categories(self):
        cats={x['category'] for x in CATALOG}
        self.assertTrue({'video','voice','assistant','paid','image'}<=cats)
        self.assertTrue(any(x.get('open_weights') for x in CATALOG))
        self.assertNotIn('adult',cats)  # Content classification is not a technical model category.
        self.assertEqual(REGISTRY['wan22_5b']['render_profile'],'wan22_5b')
        self.assertIsNone(REGISTRY['wan22_i2v_14b']['render_profile'])
    def test_source_allowlist_and_https(self):
        self.assertTrue(allowed_host(REGISTRY['wan22_5b']['files'][0]['url']))
        self.assertTrue(allowed_host('https://cas-bridge.xethub.hf.co/a'))
        for url in ['http://huggingface.co/a','https://evil.com/path','https://evil.com?next=huggingface.co','file:///tmp/hello','https://huggingface.co.evil.test/x']:
            self.assertFalse(allowed_host(url),url)
    def test_catalog_installed_requires_real_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);(root/'main.py').write_text('pass');(root/'models').mkdir()
            self.assertFalse(next(x for x in catalog_public(root) if x['id']=='wan22_5b')['installed'])
            for f in REGISTRY['wan22_5b']['files']:
                dest=root/'models'/f['kind']/f['name'];dest.parent.mkdir(parents=True,exist_ok=True)
                with dest.open('wb') as out:out.truncate(1048580)
            self.assertTrue(next(x for x in catalog_public(root) if x['id']=='wan22_5b')['installed'])
    def test_download_requires_consent_and_valid_root(self):
        dm=DownloadManager()
        with self.assertRaises(ValueError):dm.start('wan22_5b','/not-available',True)
        with self.assertRaises(ValueError):dm.start('wan22_5b','/not-available',False)
        with self.assertRaises(ValueError):dm.start('flux1dev','/not-available',True)
    def test_local_comfy_detection_and_supervised_start(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'ComfyUI';(root/'models').mkdir(parents=True)
            (root/'main.py').write_text('import time\nwhile True:time.sleep(.5)\n')
            self.assertEqual(discover(str(root)),root.resolve())
            cm=ComfyManager()
            with patch('comfy_service.reachable',return_value=False):
                stat=cm.start(str(root))
            self.assertTrue(stat['managed_running'],stat)
            self.assertEqual(cm.process.args[-4:],['--listen','127.0.0.1','--port','8188'])
            cm.process.terminate();cm.process.wait(timeout=4)

if __name__=='__main__':unittest.main()
