import unittest
from pathlib import Path
from model_hub import catalog_public
ROOT=Path(__file__).resolve().parents[1]
class Model095(unittest.TestCase):
    def test_analysis_is_reference_only(self):
        rows={m['id']:m for m in catalog_public()}
        for key in ('qwen4_35b','qwen35_2b'):
            m=rows[key]
            self.assertEqual(m['category'],'assistant')
            self.assertIsNone(m['render_profile'])
            self.assertIsNone(m['download_gb'])
        self.assertEqual(rows['qwen4_35b']['hardware_band'],'moe35')
    def test_ui_has_hardware_guide_and_assessment(self):
        html=(ROOT/'web/index.html').read_text(encoding='utf-8')
        for s in ('modelTabAssistant','modelTradeoffs','MODELL_HARDWARE.md','Nicht empfohlen'):
            self.assertIn(s,html)
