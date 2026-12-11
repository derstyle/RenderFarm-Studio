"""HTTP onboarding regression: one folder, existing NAS queue discovery, no duplicate queue."""
import json, sys, tempfile, threading, unittest, urllib.request
from pathlib import Path
from http.server import ThreadingHTTPServer
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from farm_core import ensure, NAMESPACE

class LiveSetupTest(unittest.TestCase):
    def test_api_discovers_nested_and_restores_farm(self):
        import app
        with tempfile.TemporaryDirectory() as t:
            parent=Path(t)/'RenderFarm'; child=parent/'RENDER FARM STORAGE';child.mkdir(parents=True)
            (parent/'Modelle').mkdir();(parent/'Software').mkdir()
            ensure(str(child));old_job=child/NAMESPACE/'outputs'/'keep.avi';old_job.write_bytes(b'KEEP')
            second=Path(t)/'OtherFarm';second.mkdir()
            state=dict(app.CONFIG)
            server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            def call(route,data):
                req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}{route}',
                    data=json.dumps(data).encode(),headers={'Content-Type':'application/json','Cookie':cookie})
                with urllib.request.urlopen(req,timeout=8) as response:return json.load(response)
            try:
                token=app.SESSIONS.local('Local Tester',False)
                cookie='renderfarm_local_session='+token
                with patch.object(app.WORKER,'running',return_value=False),patch.object(app.WORKER,'active_job',None):
                    info=call('/api/farm/inspect',{'shared_root':str(parent)})
                    self.assertEqual(info['folder']['status'],'existing')
                    self.assertEqual(info['folder']['path'],str(child.resolve()))
                    setup=call('/api/settings',{'role':'sender','station_name':'TEST PC','shared_root':str(parent)})
                    self.assertTrue(setup['ok'])
                    self.assertEqual(setup['config']['shared_root'],str(child.resolve()))
                    self.assertFalse((parent/NAMESPACE).exists())
                    self.assertEqual(old_job.read_bytes(),b'KEEP')
                    a=call('/api/settings',{'role':'sender','station_name':'TEST PC','shared_root':str(second),'create_new':True})
                    self.assertEqual(a['folder']['status'],'new')
                    b=call('/api/settings',{'role':'sender','station_name':'TEST PC','shared_root':str(parent)})
                    self.assertEqual(b['folder']['status'],'existing')
                    self.assertEqual(b['config']['shared_root'],str(child.resolve()))
            finally:
                server.shutdown();server.server_close();thread.join(timeout=2)
                app.CONFIG.clear();app.CONFIG.update(state)
if __name__=='__main__':unittest.main()
