"""End-to-end filesystem tests for project ZIP import and safe shared queue controls."""
import json, tempfile, unittest, uuid
from pathlib import Path
from project_import import import_project, list_projects, project_shots, submit_project_shots
from farm_core import ensure, list_jobs, atomic_json, remove_finished_job, cancel

BUNDLE=Path('/mnt/data/RenderFarm_Projektimport_CHILI_SALZ_Astronaut_3Shots_0.8.5.zip')
class Sender086Tests(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.farm=Path(self.dir.name)
    @unittest.skipUnless(BUNDLE.exists(), 'optional old project bundle not installed')
    def test_import_duplicate_and_start_three_independent_jobs(self):
        first=import_project(self.farm,BUNDLE,BUNDLE.name)
        self.assertEqual(len(project_shots(self.farm,first['id'])),3)
        second=import_project(self.farm,BUNDLE,'some-other-name.zip')
        self.assertTrue(second['already_exists'])
        self.assertEqual(first['id'],second['id'])
        self.assertEqual(len(list_projects(self.farm)),1)
        out=submit_project_shots(self.farm,first['id'])
        self.assertEqual(len(out['created']),3)
        self.assertEqual(out['errors'],[])
        docs=list_jobs(self.farm)
        self.assertEqual(len(docs),3)
        self.assertEqual({x['shot_id'] for x in docs},{'SHOT_01','SHOT_02','SHOT_03'})
        self.assertEqual(len({x['prompt'] for x in docs}),3)
        for job in docs:
            self.assertTrue((ensure(self.farm)/'assets'/job['id']/job['filename']).is_file())
        again=submit_project_shots(self.farm,first['id'])
        self.assertEqual(len(again['created']),0)
        self.assertEqual(len(again['skipped']),3)

    def test_terminal_remove_only_own_assets_and_output(self):
        root=ensure(self.farm)
        jid=uuid.uuid4().hex
        other=uuid.uuid4().hex
        for id in (jid,other):
            d=root/'queue'/id;d.mkdir()
            atomic_json(d/'job.json',{'id':id,'title':'test','state':'PENDING','prompt':'foo'})
        with self.assertRaises(ValueError):remove_finished_job(self.farm,jid)
        cancel(self.farm,jid)
        self.assertEqual(len(list_jobs(self.farm)),2)
        asset=root/'assets'/jid;asset.mkdir();(asset/'reference.png').write_bytes(b'123')
        output=root/'outputs'/(jid[:8]+'_connectivity.txt');output.write_text('test')
        remove_finished_job(self.farm,jid)
        self.assertFalse((root/'queue'/jid).exists())
        self.assertFalse(asset.exists())
        self.assertFalse(output.exists())
        self.assertTrue((root/'queue'/other).exists())

    def test_busy_worker_blocks_deletion(self):
        from farm_core import utc
        root=ensure(self.farm);jid=uuid.uuid4().hex
        d=root/'queue'/jid;d.mkdir()
        atomic_json(d/'job.json',{'id':jid,'state':'PENDING'})
        atomic_json(d/'state.json',{'state':'ERROR'})
        atomic_json(root/'stations'/'testunit.json',{'last_seen':utc(),'busy':jid,'station':'testunit'})
        with self.assertRaises(ValueError):remove_finished_job(self.farm,jid)
        (root/'stations'/'testunit.json').unlink()
        with self.assertRaises(ValueError):remove_finished_job(self.farm,jid,worker_active=jid)
        remove_finished_job(self.farm,jid)
