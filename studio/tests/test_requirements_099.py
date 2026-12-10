import unittest
from model_requirements import normalize,inventory,assess
class Requirements099(unittest.TestCase):
    def test_unknown_not_ready(self):
        self.assertEqual(assess({}, {})['state'],'unknown')
    def test_resource_comparison(self):
        req=normalize({'min_vram_gib':8,'recommended_vram_gib':12,'min_ram_gib':16})
        self.assertEqual(assess(req,{'vram_gib':6,'ram_gib':32})['state'],'insufficient')
        self.assertEqual(assess(req,{'vram_gib':12,'ram_gib':32})['state'],'candidate')
        self.assertEqual(assess(req,{'vram_gib':12,'ram_gib':32})['execution_status'],'not_validated')
    def test_no_vram_aggregation(self):
        self.assertEqual(inventory({'gpu':[{'vram_gib':8},{'vram_gib':8}],'ram_gib':32})['vram_gib'],8)
    def test_bad_values(self):
        for v in (-1,'NaN',True,5000):
            with self.assertRaises(ValueError):normalize({'min_vram_gib':v})
        with self.assertRaises(ValueError):normalize({'min_vram_gib':12,'recommended_vram_gib':8})
