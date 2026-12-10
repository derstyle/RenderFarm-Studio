import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import comfy_service as c
import worker as w

class Desktop0910(unittest.TestCase):
    def test_auto_and_ambiguity(self):
        with patch.object(c,'probe',side_effect=lambda p:p==8000):
            self.assertEqual(c.resolve_endpoint()['url'],'http://127.0.0.1:8000')
            self.assertFalse(c.resolve_endpoint(8188)['reachable'])
        with patch.object(c,'probe',return_value=True):
            self.assertTrue(c.resolve_endpoint()['ambiguous'])
            self.assertEqual(c.resolve_endpoint(9001)['port'],9001)
    def test_invalid_port(self):
        for value in ('http://remote',-1,65536,True):
            with self.assertRaises(ValueError):c.valid_port(value)
    def test_desktop_config_and_installations(self):
        with tempfile.TemporaryDirectory() as t:
            home=Path(t);roam=home/'Roaming';local=home/'Local';base=home/'my-install';(base/'models').mkdir(parents=True)
            (base/'main.py').write_text('pass')
            folder=roam/'Comfy Desktop';folder.mkdir(parents=True)
            (folder/'installations.json').write_text(json.dumps([{'installPath':str(base),'sourceId':'local'}]))
            with patch.object(c.platform,'system',return_value='Windows'),patch.dict(c.os.environ,{'APPDATA':str(roam),'LOCALAPPDATA':str(local)}):
                self.assertTrue(c.desktop_info()['found'])
                self.assertEqual(c.discover(),base.resolve())
                with patch.object(c,'probe',return_value=False),patch.object(c.subprocess,'Popen') as launch:
                    self.assertEqual(c.ComfyManager().start()['mode'],'desktop')
                    launch.assert_not_called()
    def test_preflight_selected_endpoint(self):
        with patch.object(w,'_get',return_value={}) as get:
            w.preflight('wan22_5b',base='http://127.0.0.1:8000')
            get.assert_called_once_with('/object_info',timeout=14,base='http://127.0.0.1:8000')
