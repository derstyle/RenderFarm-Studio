import unittest
from pathlib import Path
from unittest.mock import patch
import app,service_lifecycle
ROOT=Path(__file__).resolve().parents[1]
class LifecycleTests(unittest.TestCase):
 def test_busy_worker_refuses_quit(self):
  with patch.object(app.WORKER,'active_job','fake-job'):
   ok,note=app.graceful_shutdown()
  self.assertFalse(ok)
  self.assertIn('Renderjob',note)
  self.assertFalse(app.SHUTTING_DOWN.is_set())
 def test_build_info_has_instance(self):
  text=(ROOT/'app.py').read_text('utf-8')
  self.assertIn("'instance':SERVICE_INFO.get('instance')",text)
 def test_shutdown_requires_secret(self):
  text=(ROOT/'app.py').read_text('utf-8')
  self.assertIn('secrets.compare_digest(provided,expected)',text)
 def test_ui_exit_and_startmenu_exit_present(self):
  self.assertIn('quitRenderFarm()', (ROOT/'web/index.html').read_text(encoding='utf-8'))
  self.assertIn('RenderFarm Studio beenden.lnk', (ROOT/'install.py').read_text(encoding='utf-8'))
 def test_control_file_cannot_be_from_browser(self):
  text=(ROOT/'web/index.html').read_text(encoding='utf-8')
  self.assertNotIn('X-RenderFarm-Control',text)
