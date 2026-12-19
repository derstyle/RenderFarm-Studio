import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import hardware, install

ROOT=Path(__file__).resolve().parents[1]

class PremiumUx083Tests(unittest.TestCase):
    def test_windows_hardware_commands_do_not_show_console(self):
        with patch.object(hardware.platform, 'system', return_value='Windows'), \
             patch.object(hardware.subprocess, 'CREATE_NO_WINDOW', 0x08000000, create=True), \
             patch.object(hardware.subprocess, 'run', return_value=SimpleNamespace(returncode=0,stdout='ok')) as run:
            self.assertEqual(hardware._cmd(['powershell.exe','-NoProfile','-NonInteractive','-Command','Write-Output ok']), 'ok')
            kwargs=run.call_args.kwargs
            self.assertEqual(kwargs['creationflags'],0x08000000)
            self.assertEqual(kwargs['startupinfo'].wShowWindow, getattr(hardware.subprocess,'SW_HIDE',0)) if kwargs['startupinfo'] is not None else None

    def test_hardware_is_cached_until_explicit_refresh(self):
        import app
        with patch.object(app, 'detect', return_value={'gpu': [], 'ram_gib': 16}) as scan:
            saved = app.LAST_HARDWARE.get('value')
            try:
                app.LAST_HARDWARE['value'] = None
                for _ in range(10):
                    self.assertEqual(app.cached_hardware()['ram_gib'], 16)
                scan.assert_called_once_with()
                # Explicit hardware refresh endpoint invalidates the cache.
                app.LAST_HARDWARE['value'] = None
                app.cached_hardware()
                self.assertEqual(scan.call_count, 2)
            finally:
                app.LAST_HARDWARE['value'] = saved

    def test_login_does_not_flash_when_session_restored(self):
        html=(ROOT/'web/index.html').read_text(encoding='utf-8')
        self.assertIn('rf-booting',html)
        self.assertIn('finishAuthBoot()',html)
        self.assertIn("if(!status.signed_in)finishAuthBoot()",html)
        self.assertIn('id="rfBoot"',html)

    def test_chat_across_pages_and_support_cta(self):
        html=(ROOT/'web/index.html').read_text(encoding='utf-8')
        self.assertIn('farm-chat-dock',html)
        self.assertIn('toggleDockChat()',html)
        self.assertIn('renderDockChat(d)',html)
        self.assertIn('☕ Dampfrad Labs',html)
        self.assertIn('https://buymeacoffee.com/dampfradlabs',html)

    def test_version_and_stable_install(self):
        self.assertEqual(install.VERSION,'0.9.25-unified')
        self.assertEqual(install.STABLE,Path.home()/'RenderFarmStudioUnified'/'app')

if __name__=='__main__':unittest.main()


