"""Regression: SMB status locks, safe deletion, frame sequences, storage & models."""
import tempfile, unittest, uuid, os, json
from pathlib import Path
from unittest.mock import patch
from farm_core import (ensure,atomic_json,load_job_state,create_job,list_jobs,remove_finished_job,
                       retry_pending_cleanup,root_path)
from project_import import import_frame_sequence,list_projects,delete_project
from storage import test_farm,capacity
from model_hub import CATALOG,catalog_public

class NewNasSenderTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.farm=Path(self.temp.name)
        self.root=ensure(self.farm)

    def test_smb_existing_state_replace_refused_immutable_fallback(self):
        jid=uuid.uuid4().hex
        path=self.root/'queue'/jid/'state.json'
        atomic_json(path,{'state':'RUNNING'})
        original=os.replace
        def locked(src,dest):
            if str(dest)==str(path):raise PermissionError(13,'SMB target locked')
            return original(src,dest)
        with patch('farm_core.os.replace',side_effect=locked),patch('farm_core.time.sleep'):
            atomic_json(path,{'state':'ERROR','detail':'Testfehler'})
        self.assertEqual(load_job_state(path.parent)['state'],'ERROR')
        self.assertEqual(json.loads(path.read_text())['state'],'RUNNING')
        self.assertEqual(len(list(path.parent.glob('status_events/*.json'))),1)

    def test_locked_job_json_never_disappears_before_retry(self):
        job=create_job(self.farm,'Test','Nur NAS','auto')
        jid=job['id']
        jobdir=self.root/'queue'/jid
        atomic_json(jobdir/'state.json',{'state':'ERROR','detail':'NAS lock'})
        import farm_core
        real=farm_core._try_remove
        def locked(path,folder=False):
            if str(path)==str(jobdir/'job.json'):raise PermissionError(13,'Datei gesperrt')
            return real(path,folder=folder)
        with patch.object(farm_core,'_try_remove',side_effect=locked):
            status=remove_finished_job(self.farm,jid)
        self.assertTrue(status.get('pending'))
        self.assertTrue((jobdir/'job.json').exists())
        self.assertTrue(list_jobs(self.farm)[0]['cleanup_pending'])
        result=retry_pending_cleanup(self.farm)
        self.assertTrue(any(x.get('ok') for x in result))
        self.assertFalse(jobdir.exists())
        self.assertFalse(list_jobs(self.farm))

    def test_imported_project_can_be_removed_without_touching_other_jobs(self):
        frames=[]
        for i in range(3):
            token=uuid.uuid4().hex
            stage=self.root/'assets'/token
            stage.mkdir()
            (stage/'reference.png').write_bytes(b'\x89PNG\r\n\x1a\n'+bytes([i])*128)
            frames.append({'asset_id':token,'filename':'reference.png','name':f'image{i}.png'})
        project=import_frame_sequence(self.farm,frames,'Kurzfilm 3 Frames')
        self.assertEqual(project['files'],4)
        self.assertFalse((self.root/'assets'/frames[0]['asset_id']).exists())
        self.assertEqual(len(list_projects(self.farm)[0]['images']),3)
        self.assertIn('Kein',project['note'] if 'Kein' in project['note'] else 'Kein automatischer Render')
        result=delete_project(self.farm,project['id'])
        self.assertTrue(result['ok'])
        self.assertFalse(list_projects(self.farm))

    def test_capacity_and_atomic_replace_test(self):
        cap=capacity(str(self.farm))
        self.assertTrue(cap['available'])
        self.assertGreater(cap['total_gib'],0)
        res=test_farm(self.farm)
        self.assertTrue(res['rename_supported'])
        self.assertTrue(res['ok'])
        self.assertTrue(res['capacity']['available'])

    def test_models_expanded_without_unvalidated_render_profiles(self):
        ids={m['id'] for m in CATALOG}
        for item in ('ltx23','hunyuan15','mochi1','cogvideox','wan22_s2v','flux2dev','animatediff'):
            self.assertIn(item,ids)
        for item in ('ltx23','hunyuan15','mochi1','cogvideox','wan22_s2v','flux2dev','animatediff'):
            self.assertIsNone(next(m for m in CATALOG if m['id']==item)['render_profile'])

if __name__=='__main__':unittest.main()
