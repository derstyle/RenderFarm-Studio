import unittest
from pathlib import Path
from unittest.mock import patch
import service_lifecycle
ROOT=Path(__file__).resolve().parents[1]
class TestSafeLifecycleInstaller(unittest.TestCase):
    def test_old_windows_ps_handoff_no_longer_invoked(self):
        content=(ROOT/'INSTALL_WINDOWS.cmd').read_text('ascii')
        self.assertIn('service_manager.py update',content)
        self.assertNotIn('wechsel_zu_082_windows.ps1',content)
        self.assertNotIn('taskkill /',content.lower())
    def test_old_service_does_not_auto_kill(self):
        with patch('service_lifecycle.read_record',return_value=None):
            ok,msg=service_lifecycle.stop_owned_service()
        self.assertFalse(ok)
        self.assertIn('manuell',msg)
    def test_no_unverified_service_shut_down(self):
        with patch('service_lifecycle.read_record',return_value={'port':8765,'instance':'x','install_dir':'a'}),patch('service_lifecycle.build_info',return_value={'instance':'y','install_dir':'a'}):
            ok,msg=service_lifecycle.stop_owned_service()
        self.assertFalse(ok)
        self.assertIn('stimmt nicht',msg)
