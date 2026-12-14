import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import comfy_service as c

class DesktopLaunch0915(unittest.TestCase):
    def test_existing_desktop_launcher_only_once(self):
        with tempfile.TemporaryDirectory() as t:
            home=Path(t);exe=home/'Local'/'Programs'/'Comfy Desktop'/'Comfy Desktop.exe'
            exe.parent.mkdir(parents=True);exe.write_bytes(b'test')
            with patch.object(c.platform,'system',return_value='Windows'),patch.dict(c.os.environ,{'APPDATA':str(home/'Roaming'),'LOCALAPPDATA':str(home/'Local')}),patch.object(c,'probe',return_value=False),patch.object(c.subprocess,'Popen') as launch:
                mgr=c.ComfyManager()
                self.assertEqual(mgr.start()['mode'],'desktop')
                self.assertTrue(mgr.status()['desktop_start_pending'])
                mgr.start()
                launch.assert_called_once()
                self.assertEqual(launch.call_args.args[0],[str(exe)])
    def test_existing_api_prevents_launch(self):
        with patch.object(c,'probe',side_effect=lambda p:p==8000),patch.object(c.subprocess,'Popen') as launch:
            self.assertTrue(c.ComfyManager().start()['reachable'])
            launch.assert_not_called()
