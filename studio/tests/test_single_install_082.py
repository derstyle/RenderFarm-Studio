import unittest
from pathlib import Path
import install
ROOT=Path(__file__).resolve().parents[1]
class SingleInstallationTest(unittest.TestCase):
 def test_version_consistency(self):
  self.assertEqual(install.VERSION,'0.9.25-unified')
  self.assertIn('0.9.25-unified',(ROOT/'app.py').read_text(encoding='utf-8'))
  self.assertIn('0.9.25-unified',(ROOT/'launcher.pyw').read_text(encoding='utf-8'))
  web=(ROOT/'web/index.html').read_text(encoding='utf-8')
  self.assertIn('Farmen & Community',web)
  self.assertIn('id="authGate"',web)
  self.assertIn('id="farmChatInput"',web)
  self.assertIn('id="quitRenderFarm"',web)
 def test_installer_never_kills_process_by_name(self):
  s=(ROOT/'service_manager.py').read_text(encoding='utf-8')
  self.assertNotIn('taskkill',s.lower())
  self.assertIn('stop_owned_service',s)


