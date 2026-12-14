import unittest
from unittest.mock import patch
import comfy_service as c, worker as w

class Status0917(unittest.TestCase):
    def test_short_timeout_is_rechecking_not_ready(self):
        mgr=c.ComfyManager()
        with patch.object(c,'probe',return_value=True):
            self.assertTrue(mgr.display_endpoint(8188,force=True)['reachable'])
        with patch.object(c,'probe',return_value=False):
            row=mgr.display_endpoint(8188,force=True)
            self.assertTrue(row['rechecking'])
            self.assertFalse(row['reachable'])
            self.assertEqual(row['last_confirmed_url'],'http://127.0.0.1:8188')
    def test_no_model_enum_not_ready(self):
        wf={'1':{'class_type':'UNETLoader','inputs':{'unet_name':'expected.safetensors'}}}
        with patch.object(w,'workflow',return_value=wf),patch.object(w,'_get',return_value={'UNETLoader':{}}):
            row=w.preflight('wan22_5b')
            self.assertFalse(row['ready'])
            self.assertEqual(row['models'][0]['state'],'unverified')
    def test_explicit_model_enum(self):
        wf={'1':{'class_type':'UNETLoader','inputs':{'unet_name':'expected.safetensors'}}}
        with patch.object(w,'workflow',return_value=wf),patch.object(w,'_get',return_value={'UNETLoader':{'input':{'required':{'unet_name':[['expected.safetensors']]}}}}):
            self.assertTrue(w.preflight('wan22_5b')['ready'])
    def test_single_cached_preflight(self):
        w._PREFLIGHT_CACHE.clear()
        try:
            with patch.object(w,'preflight',return_value={'ready':True}) as p:
                w.cached_preflight('wan22_5b','http://127.0.0.1:8188')
                w.cached_preflight('wan22_5b','http://127.0.0.1:8188')
                p.assert_called_once()
        finally:w._PREFLIGHT_CACHE.clear()
