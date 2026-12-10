"""No Chrome profile prompt or phantom console during normal Windows launch."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import desktop_browser

class DesktopBrowserR1Tests(unittest.TestCase):
    def test_windows_uses_edge_app_with_private_stable_profile(self):
        with tempfile.TemporaryDirectory() as td, \
             patch.object(desktop_browser.sys, 'platform', 'win32'), \
             patch.dict(os.environ, {'LOCALAPPDATA': td}, clear=False), \
             patch.object(desktop_browser, 'find_edge', return_value=Path('C:/Edge/msedge.exe')), \
             patch.object(desktop_browser.subprocess, 'Popen') as popen, \
             patch.object(desktop_browser.webbrowser, 'open') as fallback:
            got=desktop_browser.open_renderfarm()
            self.assertEqual(got,'browser-app')
            cmd=popen.call_args.args[0]
            self.assertIn('--app=http://127.0.0.1:8765/',cmd)
            self.assertIn('--no-first-run',cmd)
            self.assertIn('--start-maximized',cmd)
            self.assertTrue(any('--user-data-dir=' in s and 'BrowserProfile' in s for s in cmd))
            fallback.assert_not_called()
    def test_chrome_app_mode_avoids_profile_picker_when_edge_missing(self):
        with tempfile.TemporaryDirectory() as td, \
             patch.object(desktop_browser.sys, 'platform', 'win32'), \
             patch.dict(os.environ, {'LOCALAPPDATA': td}, clear=False), \
             patch.object(desktop_browser, 'find_edge', return_value=None), \
             patch.object(desktop_browser, 'find_chrome', return_value=Path('C:/Chrome/chrome.exe')), \
             patch.object(desktop_browser.subprocess, 'Popen') as popen:
            self.assertEqual(desktop_browser.open_renderfarm(), 'browser-app')
            self.assertIn('--app=http://127.0.0.1:8765/', popen.call_args.args[0])

    def test_no_browser_profile_on_existing_app(self):
        from pathlib import Path
        text=(Path(__file__).resolve().parents[1]/'launcher.pyw').read_text(encoding='utf-8')
        self.assertIn('open_renderfarm(URL)',text)
        self.assertNotIn('webbrowser.open(URL)',text)
    def test_no_browser_profile_on_first_service_start(self):
        from pathlib import Path
        text=(Path(__file__).resolve().parents[1]/'app.py').read_text(encoding='utf-8')
        self.assertIn('lambda:open_renderfarm(url)',text)
        self.assertNotIn('webbrowser.open(url)',text)
    def test_only_local_urls(self):
        with self.assertRaises(ValueError):desktop_browser.open_renderfarm('https://example.com')
        with self.assertRaises(ValueError):desktop_browser.open_renderfarm('http://192.168.1.3:8765/')
    def test_fallback_when_edge_absent(self):
        with patch.object(desktop_browser.sys, 'platform', 'win32'), \
             patch.object(desktop_browser,'find_edge',return_value=None), \
             patch.object(desktop_browser,'find_chrome',return_value=None), \
             patch.object(desktop_browser.webbrowser,'open',return_value=True) as call:
            self.assertEqual(desktop_browser.open_renderfarm(),'default-browser')
            call.assert_called_once()
    def test_installer_upgrades_existing_app_and_copies_browser_module(self):
        import install
        self.assertIn('desktop_browser.py',install.FILES)
        self.assertTrue((Path(__file__).resolve().parents[1]/'desktop_browser.py').exists())

if __name__=='__main__':unittest.main()
