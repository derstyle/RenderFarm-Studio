"""End-to-end GUI + mock ComfyUI smoke test; executed only with a virtual display."""
from http.server import HTTPServer, BaseHTTPRequestHandler
import importlib.machinery
from pathlib import Path
import json
import tempfile
import threading
import time

script = Path(__file__).parents[1]/'src'/'farmcheck.pyw'
mod = importlib.machinery.SourceFileLoader('farmcheck_gui', str(script)).load_module()

class Mock(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/system_stats':data={'devices':[{'name':'Dummy GPU', 'vram_total':8*1024**3}]}
        elif self.path == '/object_info':data={'UNETLoader':{}}
        elif self.path.startswith('/history/'):data={'test-id':{'status':{'completed':True,'status_str':'success'}}}
        else:self.send_error(404);return
        self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(json.dumps(data).encode())
    def do_POST(self):
        self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b'{"prompt_id":"test-id"}')
    def log_message(self,*args):pass

server=HTTPServer(('127.0.0.1',0),Mock)
t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    for name in ['01_INBOX','02_STATUS','03_FINISHED']:(root/name).mkdir()
    f=mod.Farmcheck()
    f.folder.set(str(root))
    f.endpoint.set('http://127.0.0.1:'+str(server.server_port))
    f.run(f.check_all)
    limit=time.monotonic()+5
    while f.busy and time.monotonic()<limit:
        f.root.update();time.sleep(.04)
    f.root.update()
    log=f.log_view.get('1.0','end')
    assert 'NAS/Laufwerk: OK' in log and 'ComfyUI: ONLINE' in log,log
    assert 'Dummy GPU' in log,log
    f.root.destroy()
server.shutdown()
print('GUI+Mock-ComfyUI smoke test: OK')