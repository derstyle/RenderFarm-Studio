"""Result browsing and archive ownership, including legacy jobs and seekable HTTP."""
import io,json,tempfile,threading,unittest,urllib.request,urllib.error,uuid
from pathlib import Path
from http.server import ThreadingHTTPServer
import app
from farm_core import ensure,atomic_json,result_filename,valid_result_name,create_job,remove_finished_job
from result_library import get_result,list_results,byte_range
from storage import export_video

class Results0925(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
  self.shared=Path(self.t.name);self.root=ensure(self.shared)
 def finished(self,title='Valerie – Samt',kind='comfy_video',project_id=None,legacy=False,**kw):
  jid=uuid.uuid4().hex;job=dict(id=jid,kind=kind,title=title,created='2026-12-19T17:00:00+00:00',profile='wan22_5b',project_id=project_id,station='sani',**kw)
  suffix='.txt' if kind=='connectivity' else '.mp4'
  name=(('RF_'+jid[:8]+'_wan22_5b.mp4') if legacy else result_filename(job,suffix))
  atomic_json(self.root/'queue'/jid/'job.json',job)
  atomic_json(self.root/'queue'/jid/'state.json',{'state':'DONE','output':name,'station_name':'Sani','station':'sani','finished':'2026-12-19T17:05:00+00:00'})
  (self.root/'outputs'/name).write_bytes(b'0123456789')
  return jid,name
 def test_project_identity_and_media_name(self):
  pid=uuid.uuid4().hex
  jid,name=self.finished(project_id=pid,project_name='Schwarz ist nicht gleich schwarz',persona_name='Valerie Vesper',shot_id='SAMT_01')
  self.assertIn('2026-12-19-SAMT-01-Valerie-Samt',name)
  self.assertTrue(valid_result_name(jid,name,True))
  # Even without the imported project folder, immutable metadata is searchable.
  r=list_results(self.shared,'Valerie SAMT_01')['results'][0]
  self.assertEqual(r['id'],jid);self.assertEqual(r['persona_name'],'Valerie Vesper')
  self.assertIn('Schwarz-ist-nicht-gleich-schwarz',r['download_name'])
  self.assertIn('Valerie-Vesper-Schwarz-ist-nicht-gleich-schwarz',r['archive_relative'])
  self.assertNotIn(jid,r['download_name'])
  with tempfile.TemporaryDirectory() as d:
   out=export_video(self.shared,jid,d)
   self.assertEqual((Path(d)/out['relative_path']).read_bytes(),b'0123456789')
   self.assertTrue((self.root/'outputs'/name).exists())
   with self.assertRaises((ValueError,FileExistsError)):export_video(self.shared,jid,d)
   remove_finished_job(self.shared,jid)
   self.assertTrue((Path(d)/out['relative_path']).exists())
   self.assertEqual(list_results(self.shared)['total'],0)
 def test_legacy_and_missing_are_distinguished(self):
  jid,name=self.finished(legacy=True)
  self.assertEqual(get_result(self.shared,jid)[0].name,name)
  self.finished('NAS-Test',kind='connectivity')
  self.assertEqual(list_results(self.shared,media='video')['total'],1)
  self.assertEqual(list_results(self.shared,media='test')['total'],1)
  (self.root/'outputs'/name).unlink()
  r=list_results(self.shared,media='video')['results'][0]
  self.assertFalse(r['available'])
  with self.assertRaises(ValueError):get_result(self.shared,jid)
 def test_pagination_not_limited_to_live_jobs(self):
  id1,_=self.finished('Der alte spezielle Auftrag',legacy=True)
  for n in range(260):
   jid=uuid.uuid4().hex
   atomic_json(self.root/'queue'/jid/'job.json',{'id':jid,'kind':'comfy_video','title':f'Other {n}'})
   atomic_json(self.root/'queue'/jid/'state.json',{'state':'DONE','output':'','finished':'2026-12-20'})
  results=list_results(self.shared,'spezielle')
  self.assertEqual(results['results'][0]['id'],id1)
  self.assertEqual(list_results(self.shared,page=11)['total'],261)
  self.assertGreater(len(list_results(self.shared,page=11)['results']),0)
  self.assertEqual(get_result(self.shared,id1)[1]['id'],id1)
 def test_bad_path_and_nonterminal_not_served(self):
  jid,_=self.finished()
  atomic_json(self.root/'queue'/jid/'state.json',{'state':'DONE','output':'../../private.mp4'})
  with self.assertRaises(ValueError):get_result(self.shared,jid)
  atomic_json(self.root/'queue'/jid/'state.json',{'state':'RUNNING','output':'bad'})
  with self.assertRaises(ValueError):get_result(self.shared,jid)
 def test_authenticated_inline_range_and_download(self):
  jid,name=self.finished(legacy=True)
  original=dict(app.CONFIG);app.CONFIG.update(shared_root=str(self.shared),role='worker')
  self.addCleanup(lambda:(app.CONFIG.clear(),app.CONFIG.update(original)))
  token=app.SESSIONS.local('Result Tester',False);server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
  thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
  self.addCleanup(lambda:(server.shutdown(),server.server_close(),thread.join(2)))
  base='http://127.0.0.1:'+str(server.server_port)
  def request(path,headers=None,auth=True):
   h=dict(headers or {})
   if auth:h['Cookie']='renderfarm_local_session='+token
   return urllib.request.urlopen(urllib.request.Request(base+path,headers=h),timeout=10)
  with request('/api/results?q=Valerie') as r:self.assertEqual(json.load(r)['total'],1)
  with request('/api/result/'+jid+'?inline=1',{'Range':'bytes=2-5'}) as r:
   self.assertEqual(r.status,206);self.assertEqual(r.headers['Content-Range'],'bytes 2-5/10');self.assertEqual(r.read(),b'2345')
   self.assertTrue(r.headers['Content-Disposition'].startswith('inline'))
  with request('/api/result/'+jid,{'Range':'bytes=-3'}) as r:self.assertEqual(r.read(),b'789')
  with request('/api/result/'+jid) as r:
   self.assertTrue(r.headers['Content-Disposition'].startswith('attachment'))
   self.assertIn('Valerie-Samt',r.headers['Content-Disposition']);self.assertEqual(r.read(),b'0123456789')
  for path,headers,auth,code in [('/api/results',{},False,401),('/api/result/'+jid,{},False,401),('/api/result/'+jid,{'Range':'bytes=99-'},True,416)]:
   with self.assertRaises(urllib.error.HTTPError) as e:request(path,headers,auth)
   self.assertEqual(e.exception.code,code)
 def test_ui_gallery_and_safe_preview(self):
  s=(Path(__file__).resolve().parents[1]/'web/index.html').read_text(encoding='utf-8')
  for marker in ('data-page="results"','id="resultQuery"','id="resultMedia"','id="resultPreview"','/api/results?','/api/results/detail?id=','video.controls=true','Ordner öffnen','Ins Archiv kopieren'):
   self.assertIn(marker,s)
if __name__=='__main__':unittest.main()
