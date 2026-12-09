import sys,unittest, tempfile,threading, json,time,os,base64
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import farm_core as c
import worker as w
from hardware import detect,recommendations

PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScL/iwAAAABJRU5ErkJggg==')

class MockComfy(BaseHTTPRequestHandler):
    seen=[]
    def log_message(self,*a):pass
    def reply(self,obj):
        data=json.dumps(obj).encode()
        self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        p=urlparse(self.path).path
        if p=='/object_info':
            info={n:{'input':{'required':{}}} for n in ('UNETLoader','CLIPLoader','VAELoader','ModelSamplingSD3','CLIPTextEncode','LoadImage','Wan22ImageToVideoLatent','KSampler','VAEDecode','CreateVideo','SaveVideo')}
            info['UNETLoader']['input']['required']['unet_name']=[['wan2.2_ti2v_5B_fp16.safetensors']]
            info['VAELoader']['input']['required']['vae_name']=[['wan2.2_vae.safetensors']]
            info['CLIPLoader']['input']['required']['clip_name']=[['umt5_xxl_fp8_e4m3fn_scaled.safetensors']]
            return self.reply(info)
        if p.startswith('/history/'):
            return self.reply({'prompt_test':{'status':{'status_str':'success'},'outputs':{'58':{'videos':[{'filename':'some.mp4','subfolder':'','type':'output'}]}}}})
        if p=='/view':
            data=b'FAKE-VIDEO-BYTES-ONLY-FOR-TESTS'
            self.send_response(200);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data);return
        self.send_error(404)
    def do_POST(self):
        p=urlparse(self.path).path;n=int(self.headers.get('Content-Length','0'));raw=self.rfile.read(n)
        if p=='/upload/image':return self.reply({'name':'uploaded.png'})
        if p=='/prompt':
            self.seen.append(json.loads(raw)['prompt'])
            return self.reply({'prompt_id':'prompt_test'})
        self.send_error(404)

class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.share=Path(self.t.name)/'share';self.share.mkdir()
        self.root=c.ensure(self.share)
    def test_hardware_detection(self):
        h=detect();self.assertIn('gpu',h);self.assertIn('ram_gib',h);self.assertEqual(len(recommendations(h)),5)
    def test_isolation(self):
        self.assertEqual(self.root.name,c.NAMESPACE)
        self.assertFalse((self.share/'01_INBOX').exists())
    def test_cancel_before_claim(self):
        job=c.create_job(self.share,'Cancel me','Test',profile='wan22_5b')
        self.assertTrue(c.cancel(self.share,job['id']))
        self.assertFalse(c.claim(self.share,job['id'],'worker2'))
        self.assertEqual(c.list_jobs(self.share)[0]['status']['state'],'CANCELLED')
    def test_single_claim(self):
        j=c.create_job(self.share,'Test','Description')
        result=[]
        threads=[threading.Thread(target=lambda:result.append(c.claim(self.share,j['id'],'worker2'))) for _ in range(12)]
        for t in threads:t.start()
        for t in threads:t.join()
        self.assertEqual(sum(result),1)
    def test_station_dispatch(self):
        j=c.create_job(self.share,'Test','Description',station='specific2')
        def cfg():return {'shared_root':str(self.share),'station_id':'otherone','station_name':'Other'}
        worker=w.Worker(cfg);worker.start();time.sleep(.4);worker.close();worker.thread.join(timeout=3)
        self.assertNotEqual(c.list_jobs(self.share)[0]['status'].get('state'),'DONE')
        self.assertFalse((self.root/'queue'/j['id']/'claim').exists())
    def test_fake_comfy_roundtrip(self):
        srv=ThreadingHTTPServer(('127.0.0.1',0),MockComfy)
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        old=w.COMFY;w.COMFY=f'http://127.0.0.1:{srv.server_port}'
        self.addCleanup(lambda:setattr(w,'COMFY',old));self.addCleanup(srv.server_close);self.addCleanup(srv.shutdown)
        self.assertTrue(w.preflight('wan22_5b')['ready'])
        asset='a'*32;src=self.root/'assets'/asset;src.mkdir();(src/'reference.png').write_bytes(PNG)
        j=c.create_job(self.share,'5s Test','Bewege Kamera',asset_id=asset,filename='reference.png',kind='comfy_video',duration=5)
        def cfg():return {'shared_root':str(self.share),'station_id':'worker2','station_name':'LinuxTestStation'}
        worker=w.Worker(cfg);worker.start()
        for i in range(100):
            st=c.list_jobs(self.share)[0]['status']
            if st.get('state') in ('DONE','ERROR'):break
            time.sleep(.06)
        worker.close();worker.thread.join(timeout=4)
        self.assertEqual(st['state'],'DONE',st)
        self.assertEqual(st['progress'],100)
        self.assertTrue((self.root/'outputs'/st['output']).is_file())
        self.assertEqual(MockComfy.seen[-1]['55']['inputs']['length'],81)
    def test_no_model_reports_readiness_error(self):
        old=w.COMFY;w.COMFY='http://127.0.0.1:1'
        self.addCleanup(lambda:setattr(w,'COMFY',old))
        self.assertFalse(w.preflight('wan22_5b')['ready'])

if __name__=='__main__':unittest.main()
