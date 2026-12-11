import json, tempfile, threading, unittest, urllib.request, urllib.error
from pathlib import Path
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from farm_core import ensure, NAMESPACE, root_path, is_transfer_path
from farm_setup import inspect_base, prepare_base
from storage import archive_target
from comfy_service import shared_models_dir

class Setup091(unittest.TestCase):
    def test_external_transfer_folder_excluded(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)/'Farm';base.mkdir()
            transfer=base/'TRANSFER ORDNER';transfer.mkdir()
            marker=transfer/NAMESPACE;marker.mkdir();(marker/'protocol.json').write_text('{"protocol":999}')
            (transfer/'keep.txt').write_text('KEEP')
            self.assertEqual(inspect_base(base)['status'],'new')
            prepare_base(base)
            self.assertTrue((base/NAMESPACE).is_dir())
            self.assertEqual((transfer/'keep.txt').read_text(),'KEEP')
            self.assertEqual((marker/'protocol.json').read_text(),'{"protocol":999}')
            self.assertFalse((transfer/'Archiv').exists())
            for call in (inspect_base,prepare_base,root_path,archive_target):
                with self.assertRaisesRegex(ValueError,'TRANSFER ORDNER'):call(transfer)
            self.assertIsNone(shared_models_dir(transfer))
            self.assertTrue(is_transfer_path(r'Z:\\transfer_ordner\\nested'))
    def test_archive_alias_cannot_write_into_transfer(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)/'Farm';base.mkdir();transfer=Path(t)/'TRANSFER ORDNER';transfer.mkdir()
            try:(base/'Archiv').symlink_to(transfer,target_is_directory=True)
            except OSError:self.skipTest('Symlinks not available')
            with self.assertRaisesRegex(ValueError,'TRANSFER ORDNER'):prepare_base(base)
            self.assertFalse((base/NAMESPACE).exists())
            self.assertEqual(list(transfer.iterdir()),[])
    def test_role_changes_keep_single_queue_and_active_jobs_safe(self):
        import app
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)/'Farm';base.mkdir();cfg=Path(t)/'config.json';state=dict(app.CONFIG)
            server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            token=app.SESSIONS.local('Test 091',False)
            def call(role,root,expected=200,create_new=False):
                req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/api/settings',data=json.dumps({'role':role,'station_name':'Test','shared_root':root,'create_new':create_new}).encode(),headers={'Content-Type':'application/json','Cookie':'renderfarm_local_session='+token})
                try:
                    with urllib.request.urlopen(req,timeout=5) as r:self.assertEqual(r.status,expected);return json.load(r)
                except urllib.error.HTTPError as e:self.assertEqual(e.code,expected);return json.load(e)
            try:
                with patch.object(app,'CFG',cfg),patch.object(app.WORKER,'running',return_value=False),patch.object(app.WORKER,'active_job',None):
                    call('sender',str(base),400)
                    self.assertFalse((base/NAMESPACE).exists())
                    result=call('sender',str(base),create_new=True)
                    self.assertEqual(result['config']['station_name'],'Test 091')
                    keep=base/NAMESPACE/'outputs'/'keep';keep.write_bytes(b'KEEP')
                    self.assertEqual(call('worker',str(base))['config']['role'],'worker')
                    self.assertEqual(call('solo','')['config']['shared_root'],str(base.resolve()))
                    self.assertEqual(call('worker',str(base))['config']['role'],'worker')
                    self.assertEqual(keep.read_bytes(),b'KEEP')
                    with patch.object(app.WORKER,'running',return_value=True):call('sender',str(base),400)
                    self.assertEqual(app.CONFIG['role'],'worker')
                    call('worker','',400)
                    self.assertEqual(call('sender',str(base))['config']['role'],'sender')
                    self.assertEqual(keep.read_bytes(),b'KEEP')
            finally:
                server.shutdown();server.server_close();thread.join(timeout=2);app.CONFIG.clear();app.CONFIG.update(state)
