import ast, json, tempfile, threading, unittest, urllib.request, urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from model_hub import CATALOG, catalog_public
ROOT=Path(__file__).resolve().parents[1]
class SafeStart093(unittest.TestCase):
    def test_no_compute_at_application_start(self):
        import app
        with patch.object(app,'ThreadingHTTPServer') as server, patch.object(app,'register',return_value={}), patch.object(app,'unregister'), patch.object(app.threading,'Thread'), patch.object(app.COMFY_MANAGER,'start') as start, patch.object(app.WORKER,'start') as worker_start, patch.object(app.WORKER,'close'), patch.object(app.sys,'argv',['app.py','--no-browser']), patch.dict(app.CONFIG,{'onboarded':True,'role':'worker','comfy_autostart':True}):
            previous=app.SHUTTING_DOWN.is_set()
            try:
                app.main();start.assert_not_called();worker_start.assert_not_called()
            finally:
                if not previous:app.SHUTTING_DOWN.clear()
    def test_legacy_autostart_disabled(self):
        import app
        with tempfile.TemporaryDirectory() as t:
            cfg=Path(t)/'config.json';cfg.write_text(json.dumps({'comfy_autostart':True,'role':'worker','onboarded':True}))
            with patch.object(app,'CFG',cfg):self.assertFalse(app.load_cfg()['comfy_autostart'])
    def test_explicit_worker_start_launches_comfy_but_boot_does_not(self):
        import app
        with tempfile.TemporaryDirectory() as t:
            s=ThreadingHTTPServer(('127.0.0.1',0),app.Handler);th=threading.Thread(target=s.serve_forever,daemon=True);th.start()
            token=app.SESSIONS.local('Safe start test',False)
            def call(path,data):
                req=urllib.request.Request(f'http://127.0.0.1:{s.server_port}{path}',data=json.dumps(data).encode(),headers={'Content-Type':'application/json','Cookie':'renderfarm_local_session='+token})
                with urllib.request.urlopen(req,timeout=5) as r:return json.load(r)
            try:
                with patch.dict(app.CONFIG,{'role':'worker','shared_root':t,'comfy_autostart':True}),patch.object(app.COMFY_MANAGER,'start',return_value={'reachable':True}) as start,patch.object(app.WORKER,'start') as worker:
                    call('/api/worker',{'action':'start'});worker.assert_called_once();start.assert_called_once()
                    start.reset_mock();call('/api/worker',{'action':'start','nas_only':True});start.assert_not_called()
                    call('/api/comfy',{'action':'start'});start.assert_called_once()
                with patch.dict(app.CONFIG,{'role':'sender'}),patch.object(app.COMFY_MANAGER,'start') as start:
                    with self.assertRaises(urllib.error.HTTPError) as err:call('/api/comfy',{'action':'start'})
                    self.assertEqual(err.exception.code,400);start.assert_not_called()
            finally:s.shutdown();s.server_close();th.join(timeout=2)
    def test_catalog_categories_and_reference_only(self):
        rows=catalog_public();self.assertEqual(len({m['id'] for m in rows}),len(rows));self.assertGreaterEqual(len(rows),40)
        self.assertTrue({'image','video','voice'} <= {m['category'] for m in rows})
        for m in rows:
            self.assertTrue(m['hardware_band'] and m['description'] and m['source'].startswith('https://'))
            if m['category']=='voice':self.assertIsNone(m['render_profile']);self.assertIsNone(m['download_gb'])
    def test_ui_has_category_filters_and_manual_start(self):
        text=(ROOT/'web/index.html').read_text(encoding='utf-8')
        for id in ('modelTabImage','modelTabVideo','modelTabVoice','sharedRoot'):self.assertIn(f'id="{id}"',text)
        self.assertNotIn('id="comfyAuto"',text)
