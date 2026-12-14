import unittest,tempfile,threading,time
from pathlib import Path
from unittest.mock import patch
import worker,comfy_service
from farm_core import ensure,atomic_json,list_jobs

class GuidedStart0916(unittest.TestCase):
    def test_api_unavailable_keeps_video_pending(self):
        with tempfile.TemporaryDirectory() as t:
            root=ensure(t);jid='a'*32;folder=root/'queue'/jid;folder.mkdir()
            atomic_json(folder/'job.json',{'id':jid,'station':'auto','kind':'comfy_video','profile':'wan22_5b','state':'PENDING'})
            w=worker.Worker(lambda:{'shared_root':t,'station_id':'rftest','comfy_port':0})
            with patch.object(comfy_service,'resolve_endpoint',return_value={'reachable':False}),patch.object(worker,'claim') as claim:
                thr=threading.Thread(target=w.loop);thr.start()
                try:
                    deadline=time.monotonic()+3
                    while not w.last_error and time.monotonic()<deadline:time.sleep(.02)
                    self.assertIn('Warte',w.last_error);claim.assert_not_called()
                    self.assertFalse((folder/'state.json').exists())
                finally:w.close();thr.join(5)
    def test_profile_missing_is_not_eligible(self):
        with patch.object(comfy_service,'resolve_endpoint',return_value={'reachable':True,'url':'http://127.0.0.1:8000'}),patch.object(worker,'cached_preflight',return_value={'ready':False,'detail':'Modelle fehlen'}) as pre:
            self.assertEqual(worker.video_job_endpoint({'profile':'wan22_5b'},{'comfy_port':0}),('','Modelle fehlen'))
            pre.assert_called_once_with('wan22_5b',base='http://127.0.0.1:8000')
    def test_profile_available(self):
        with patch.object(comfy_service,'resolve_endpoint',return_value={'reachable':True,'url':'http://127.0.0.1:8000'}),patch.object(worker,'cached_preflight',return_value={'ready':True}):
            self.assertEqual(worker.video_job_endpoint({'profile':'wan22_5b'},{'comfy_port':0}),('http://127.0.0.1:8000',''))
    def test_help_in_both_views(self):
        html=(Path(__file__).resolve().parents[1]/'web/index.html').read_text(encoding='utf-8')
        for s in ('workerComfyGuide','modelComfyGuide','Auto start','Auto-launch on startup','Last used instance'):
            self.assertIn(s,html)
