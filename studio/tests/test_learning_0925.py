"""Review and curated manifests on shared farm storage."""
import json,tempfile,uuid,unittest,urllib.request,urllib.error,threading
from pathlib import Path
from http.server import ThreadingHTTPServer
import app
from farm_core import ensure,atomic_json,result_filename
from farm_learning import review_get,review_save,learning_projects,dataset_manifest,CRITERIA
from result_library import list_results

class Learning0925(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
  self.shared=Path(self.t.name);self.root=ensure(self.shared)
  self.pid=uuid.uuid4().hex;self.good={k:4 for k in CRITERIA}
 def finished(self,pid,ref=b'reference',kind='comfy_video',profile='wan22_5b'):
  jid=uuid.uuid4().hex
  job=dict(id=jid,kind=kind,title='Licht auf Samt',created='2026-12-19T17:00:00+00:00',profile=profile,project_id=pid,project_name='Valerie Samt',persona_name='Valerie',filename='reference.jpg',prompt='Langsame Kamerafahrt')
  name=result_filename(job,'.mp4' if kind=='comfy_video' else '.txt')
  atomic_json(self.root/'queue'/jid/'job.json',job)
  atomic_json(self.root/'queue'/jid/'state.json',{'state':'DONE','output':name})
  path=self.root/'assets'/jid/'reference.jpg';path.parent.mkdir();path.write_bytes(ref)
  (self.root/'outputs'/name).write_bytes(b'video')
  return jid,path,self.root/'outputs'/name
 def save(self,jid,ratings=None,approved=True,revision=''):
  return review_save(self.shared,jid,ratings or self.good,'gute Regie','ruhiger',approved,'Sani',revision)
 def test_manual_review_eligibility_and_revision(self):
  jid,_,_=self.finished(self.pid)
  self.assertEqual(sum(review_get(self.shared,jid)['ratings'].values()),0)
  with self.assertRaises(ValueError):self.save(jid,{k:3 for k in CRITERIA})
  r=self.save(jid);self.assertTrue(r['approved']);self.assertEqual(r['reviewer'],'Sani')
  self.assertEqual(list_results(self.shared)['results'][0]['review_label'],'Trainingsauswahl')
  with self.assertRaises(ValueError):self.save(jid,approved=False)
  self.assertFalse(self.save(jid,approved=False,revision=r['revision'])['approved'])
  with self.assertRaises(ValueError):dataset_manifest(self.shared,self.pid)
  no_project,*_=self.finished(None)
  with self.assertRaises(ValueError):self.save(no_project)
  self.assertFalse(self.save(no_project,approved=False)['eligible'])
  test,*_=self.finished(self.pid,kind='connectivity')
  with self.assertRaises(ValueError):self.save(test)
 def test_project_isolation_hashes_and_splits(self):
  jobs=[self.finished(self.pid,b'same'),self.finished(self.pid,b'same'),self.finished(self.pid,b'other'),self.finished(uuid.uuid4().hex,b'same'),self.finished(self.pid,b'same',profile='wan21_gguf')]
  for jid,*_ in jobs:self.save(jid)
  before=sorted(p.name for p in (self.root/'outputs').iterdir())
  self.assertEqual(len(learning_projects(self.shared)),2)
  d=dataset_manifest(self.shared,self.pid)['manifest']
  self.assertEqual(d['accepted_count'],4);self.assertFalse(d['trainer_ready']);self.assertEqual(len(d['groups']),2)
  rows=[r for g in d['groups'] for r in g['examples']]
  self.assertNotIn(jobs[3][0],[r['job_id'] for r in rows])
  self.assertEqual(len({r['split'] for r in rows if r['reference_sha256']==rows[0]['reference_sha256']}),1)
  self.assertEqual({r['split'] for r in rows},{'train','validation'})
  jobs[0][1].write_bytes(b'changed');jobs[1][2].unlink()
  d=dataset_manifest(self.shared,self.pid)['manifest']
  self.assertEqual(d['accepted_count'],2);self.assertEqual(len(d['excluded']),2)
  self.assertEqual(len(list((self.root/'outputs').iterdir())),len(before)-1)
 def test_authenticated_endpoints(self):
  jid,*_=self.finished(self.pid);original=dict(app.CONFIG);app.CONFIG.update(shared_root=str(self.shared),role='worker')
  self.addCleanup(lambda:(app.CONFIG.clear(),app.CONFIG.update(original)))
  token=app.SESSIONS.local('Sani',False);server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
  thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
  self.addCleanup(lambda:(server.shutdown(),server.server_close(),thread.join(2)))
  base='http://127.0.0.1:'+str(server.server_port)
  def request(path,payload=None,auth=True):
   h={'Content-Type':'application/json'}
   if auth:h['Cookie']='renderfarm_local_session='+token
   with urllib.request.urlopen(urllib.request.Request(base+path,data=None if payload is None else json.dumps(payload).encode(),headers=h),timeout=10) as r:return json.load(r)
  with self.assertRaises(urllib.error.HTTPError) as e:request('/api/learning/review?id='+jid,auth=False)
  self.assertEqual(e.exception.code,401)
  self.assertEqual(request('/api/learning/review?id='+jid)['review']['revision'],'')
  self.assertTrue(request('/api/learning/review',dict(job_id=jid,ratings=self.good,notes='',correction='',approved=True,revision=''))['review']['approved'])
  self.assertEqual(request('/api/learning/projects')['projects'][0]['approved'],1)
  self.assertEqual(request('/api/learning/manifest',dict(project_id=self.pid))['manifest']['accepted_count'],1)
if __name__=='__main__':unittest.main()
