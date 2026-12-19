"""Authenticated HTTP import of legacy and Postverra-style media packages."""
import io,json,tempfile,threading,unittest,urllib.request,urllib.error,zipfile
from pathlib import Path
from http.server import ThreadingHTTPServer
import app
from farm_core import list_jobs
from project_import import project_shots,submit_project_shots

PNG=b'\x89PNG\r\n\x1a\n'+b'test-reference'
class ProjectTransport0924(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
  self.root=Path(self.t.name)
  self.original=dict(app.CONFIG);self.addCleanup(self.restore)
  app.CONFIG.update(shared_root=str(self.root),role='sender')
  self.token=app.SESSIONS.local('Transport Tester',False)
  self.server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
  self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
  self.addCleanup(self.stop)
 def stop(self):
  self.server.shutdown();self.server.server_close();self.thread.join(2)
 def restore(self):
  app.CONFIG.clear();app.CONFIG.update(self.original)
 def request(self,path,body=None,content_type='application/json',auth=True):
  headers={'Content-Type':content_type,'X-File-Name':'Postverra-TEST.zip'}
  if auth:headers['Cookie']='renderfarm_local_session='+self.token
  with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:'+str(self.server.server_port)+path,data=body,headers=headers),timeout=10) as r:
   return r.read()
 def package(self,wrapped=False,mixed=False):
  out=io.BytesIO();prefix='project/' if wrapped else ''
  shots=[{'id':'VIDEO_01','name':'Video','reference':'ref.png','duration':5,'prompt':'Slow light'}]
  if mixed:shots.extend([{'id':'IMAGE_01','media_type':'image','prompt':'Still'},{'id':'AUDIO_01','output_type':'audio','prompt':'Voice'}])
  with zipfile.ZipFile(out,'w') as z:
   z.writestr(prefix+'projekt_manifest.json',json.dumps({'source_system':'Postverra','persona':{'name':'Valerie','identity_instructions':'Keep original reference identity'},'shots':shots}))
   z.writestr(prefix+'ref.png',PNG)
   if mixed:
    z.writestr(prefix+'voice.wav',b'RIFF'+b'\0'*20)
    z.writestr(prefix+'clip.mp4',b'\0'*4+b'ftypmp42')
  return out.getvalue()
 def test_http_upload_project_list_repeat_and_queue(self):
  data=self.package()
  first=json.loads(self.request('/api/project/import',data,'application/zip'))['project']
  self.assertEqual(len(first['shots']),1);self.assertEqual(first['persona_name'],'Valerie')
  self.assertEqual(first['source_system'],'Postverra');self.assertIn('Keep original reference identity',first['shots'][0]['prompt'])
  self.assertEqual(json.loads(self.request('/api/project/list'))['projects'][0]['id'],first['id'])
  repeat=json.loads(self.request('/api/project/import',data,'application/zip'))['project']
  self.assertTrue(repeat['already_exists']);self.assertEqual(repeat['id'],first['id'])
  self.assertFalse(list_jobs(self.root))
  queued=submit_project_shots(self.root,first['id'],worker='sani',aspect_ratio='4:5',render_quality='fast')
  self.assertEqual(len(queued['created']),1);self.assertEqual(list_jobs(self.root)[0]['station'],'sani');self.assertEqual(list_jobs(self.root)[0]['persona_name'],'Valerie');self.assertEqual(list_jobs(self.root)[0]['source_system'],'Postverra')
 def test_wrapped_mixed_media_blocked_without_silent_video_dispatch(self):
  data=self.package(True,True)
  project=json.loads(self.request('/api/project/import',data,'application/zip'))['project']
  self.assertEqual(project['media'],{'image':['project/ref.png'],'audio':['project/voice.wav'],'video':['project/clip.mp4']})
  self.assertEqual({x['media_type'] for x in project['blocked_shots']},{'image','audio'})
  self.assertEqual(project['shots'][0]['reference'],'project/ref.png')
  with self.assertRaises(ValueError):submit_project_shots(self.root,project['id'])
  self.assertFalse(list_jobs(self.root))
  self.assertEqual(self.request('/api/project/media?project_id='+project['id']+'&file=project/ref.png'),PNG)
  for file in ('../protocol.json','project/projekt_manifest.json'):
   with self.assertRaises(urllib.error.HTTPError):self.request('/api/project/media?project_id='+project['id']+'&file='+file)
  queued=submit_project_shots(self.root,project['id'],['VIDEO_01'],worker='sani')
  self.assertEqual(len(queued['created']),1)
 def test_invalid_archive_returns_structured_diagnostic(self):
  with self.assertRaises(urllib.error.HTTPError) as e:self.request('/api/project/import',b'bad','application/zip')
  self.assertEqual(e.exception.code,400);self.assertIn('importieren',json.load(e.exception)['error'])
 def test_unauthenticated_project_list_rejected(self):
  with self.assertRaises(urllib.error.HTTPError) as e:self.request('/api/project/list',auth=False)
  self.assertEqual(e.exception.code,401)

if __name__=='__main__':unittest.main()
