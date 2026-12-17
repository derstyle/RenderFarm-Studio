import json, tempfile, unittest, time, threading
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from urllib.request import urlopen, Request
from urllib.error import HTTPError
from http.server import ThreadingHTTPServer
from unittest.mock import patch

from identity import Sessions,cookie_header
import app, farm_core, farm_social

class IdentityTests(unittest.TestCase):
    def test_local_login_remember_logout_without_raw_token_on_disk(self):
        with tempfile.TemporaryDirectory() as d:
            one=Sessions(Path(d)); token=one.local('Tester',remember=True)
            self.assertEqual(one.get('renderfarm_local_session='+token)['name'],'Tester')
            content=(Path(d)/'auth_sessions.json').read_text()
            self.assertNotIn(token,content)
            self.assertIn('Tester',content)
            two=Sessions(Path(d));self.assertEqual(two.get('renderfarm_local_session='+token)['provider'],'local')
            two.logout('renderfarm_local_session='+token)
            self.assertIsNone(Sessions(Path(d)).get('renderfarm_local_session='+token))
    def test_session_only_not_persisted(self):
        with tempfile.TemporaryDirectory() as d:
            store=Sessions(Path(d));tok=store.local('Ohne Speichern',remember=False)
            self.assertIsNone(Sessions(Path(d)).get('renderfarm_local_session='+tok))
            self.assertNotIn('Max-Age=',cookie_header(tok,False))
    def test_pkce_desktop_google_start_no_client_secret_in_url(self):
        with tempfile.TemporaryDirectory() as d:
            store=Sessions(Path(d))
            url=store.begin_google('test-client.apps.googleusercontent.com','http://127.0.0.1:8765/auth/google/callback',True)
            q=parse_qs(urlparse(url).query)
            for key in ('state','nonce','code_challenge','code_challenge_method','redirect_uri'):self.assertIn(key,q)
            self.assertEqual(q['code_challenge_method'],['S256'])
            self.assertEqual(q['scope'],['openid profile email'])
            self.assertNotIn('client_secret',q)
            with self.assertRaises(ValueError):store.begin_google('invalid','http://127.0.0.1:8765/auth/google/callback')
            with self.assertRaises(ValueError):store.begin_google('test-client.apps.googleusercontent.com','http://bad.example/oauth')
    def test_user_cannot_claim_google_via_local_api(self):
        with tempfile.TemporaryDirectory() as d:
            one=Sessions(Path(d));tok=one.local('Google',True)
            self.assertEqual(one.get('renderfarm_local_session='+tok)['provider'],'local')
            with self.assertRaises(ValueError):one.create({'provider':'apple','id':'fake','name':'Fake'},True)

class FarmCommunityTests(unittest.TestCase):
    def test_farm_lifecycle_presence_chat_and_leave(self):
        with tempfile.TemporaryDirectory() as tmp:
            farm_root=Path(tmp)/'farm';farm_root.mkdir()
            p=farm_social.create_farm(str(farm_root),'rf123','Alpha Dorf','Nur Tests')
            self.assertEqual(p['name'],'Alpha Dorf')
            self.assertEqual(farm_social.join_farm(str(farm_root))['id'],p['id'])
            farm_social.write_presence(str(farm_root),'rf123','Senderstation','sender')
            farm_social.write_presence(str(farm_root),'rf456','GPU-Station','worker',True,None,False,'Comfy fehlt')
            members=farm_social.list_members(str(farm_root))
            self.assertEqual({x['status'] for x in members},{'SENDER','ONLINE_NOT_READY'})
            text=farm_social.send_message(str(farm_root),'rf123','Senderstation','Hallo GPU-Farm!')
            self.assertEqual(text['message'],'Hallo GPU-Farm!')
            self.assertEqual(len(farm_social.list_messages(str(farm_root))),1)
            farm_social.leave_farm(str(farm_root),'rf123')
            self.assertTrue((farm_root/farm_core.NAMESPACE/'farm.json').exists())
            self.assertEqual([x['station'] for x in farm_social.list_members(str(farm_root))],['rf456'])
    def test_join_farm_not_same_as_online_public_auth(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):farm_social.join_farm(tmp)
            a=Path(tmp)/'a';a.mkdir();farm_social.create_farm(str(a),'rf001','Private')
            with self.assertRaises(ValueError):farm_social.create_farm(str(a),'rf002','Overwrite')

class LocalHTTPTests(unittest.TestCase):
    def test_local_http_auth_gate_and_logout(self):
        # Exercise the actual HTTP auth gate, not the runner owner's NAS or
        # ComfyUI installation. Those integrations have dedicated tests.
        with (tempfile.TemporaryDirectory() as temp,
              patch.object(app,'SESSIONS',Sessions(Path(temp))),
              patch.object(app,'CONFIG',{**app.DEFAULT,'known_farms':[],'farm_history':{},'farm_preferences':{}}),
              patch.object(app,'cached_hardware',return_value={'gpu': [], 'ram_gib': 16}),
              patch.object(app.COMFY_MANAGER,'status',return_value={'found':False,'reachable':False,'path':'','url':''}),
              patch.object(app,'discover',return_value=None),
              patch.object(app,'suggested_shared_model_dirs',return_value=[])):
            srv=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
            thr=threading.Thread(target=srv.serve_forever,daemon=True);thr.start()
            base=f'http://127.0.0.1:{srv.server_port}'
            try:
                with self.assertRaises(HTTPError) as e:urlopen(base+'/api/state',timeout=5)
                self.assertEqual(e.exception.code,401)
                status=json.load(urlopen(base+'/api/auth/status',timeout=5))
                self.assertFalse(status['signed_in'])
                raw=json.dumps({'name':'Nachbarschaft','remember':True}).encode()
                req=Request(base+'/api/auth/login-local',data=raw,headers={'Content-Type':'application/json'},method='POST')
                with urlopen(req,timeout=5) as resp:
                    cookie=resp.headers['Set-Cookie'].split(';')[0]
                    self.assertEqual(json.load(resp)['user']['provider'],'local')
                req=Request(base+'/api/auth/status',headers={'Cookie':cookie})
                self.assertTrue(json.load(urlopen(req,timeout=5))['signed_in'])
                req=Request(base+'/api/state',headers={'Cookie':cookie})
                self.assertIn('config',json.load(urlopen(req,timeout=5)))
                req=Request(base+'/api/auth/logout',data=b'{}',headers={'Content-Type':'application/json','Cookie':cookie},method='POST')
                self.assertTrue(json.load(urlopen(req,timeout=5))['ok'])
                req=Request(base+'/api/state',headers={'Cookie':cookie})
                with self.assertRaises(HTTPError) as e:urlopen(req,timeout=5)
                self.assertEqual(e.exception.code,401)
            finally:srv.shutdown();srv.server_close();thr.join(timeout=3)

if __name__=='__main__':unittest.main()
