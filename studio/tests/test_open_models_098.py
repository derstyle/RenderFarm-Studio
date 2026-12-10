import unittest
from pathlib import Path
from model_hub import catalog_public
class OpenModels098(unittest.TestCase):
    def test_verified_editions_not_filter_claims(self):
        rows={m['id']:m for m in catalog_public()}
        opened=[m for m in rows.values() if m.get('open_weights')]
        self.assertEqual(len(opened),8)
        self.assertNotIn('unfiltered',rows)
        for m in opened:
            self.assertEqual(m['license_name'],'Apache-2.0')
            self.assertTrue(m['license_source'].startswith('https://huggingface.co/'))
            self.assertIn('Nicht bewertet',m['filter_status'])
        for key in ('flux2klein4b','flux2kleinbase4b','zimagebase','wan21_t2v_13b'):
            self.assertIsNone(rows[key]['render_profile'])
            self.assertIsNone(rows[key]['download_gb'])
    def test_catalog_ui_open_facet(self):
        html=(Path(__file__).resolve().parents[1]/'web/index.html').read_text(encoding='utf-8')
        self.assertIn('modelTabOpen',html)
        self.assertIn("modelTab==='open'?m.open_weights===true",html)
        self.assertIn('ownModelLibrary',html)
