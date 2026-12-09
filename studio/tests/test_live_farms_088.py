"""Regression checks for private farm identity, shared queue, and lightweight activity API.
No real NAS, GPU, cloud or third-party account required.
"""
import json, os, sys, tempfile, time, unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from farm_core import ensure,create_job,list_jobs,load_job_state
from farm_social import profile,save_farm_profile,create_farm,list_members,write_presence


class LiveFarm088Tests(unittest.TestCase):
    def test_legacy_farm_can_be_named_and_all_clients_share_same_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            ensure(tmp)  # a pre-0.8.8 private farm without farm.json
            before=profile(tmp)
            self.assertTrue(before['legacy'])
            a=save_farm_profile(tmp,'rfstation123','Plasma Path Studio','Werbeclips')
            b=profile(tmp)
            self.assertEqual(a['id'],b['id'])
            self.assertEqual(b['name'],'Plasma Path Studio')
            self.assertFalse(b['legacy'])
            c=save_farm_profile(tmp,'rfstation123','Neue Farmbezeichnung','Anderes Thema')
            self.assertEqual(b['id'],c['id'])
            self.assertEqual(c['description'],'Anderes Thema')
            with self.assertRaisesRegex(ValueError,'Nur die Station'):
                save_farm_profile(tmp,'rfnotowner22','Fremde Umbenennung','')

    def test_general_and_adult_are_separate_when_base_directories_are_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'general';b=Path(tmp)/'adult';a.mkdir();b.mkdir()
            create_farm(str(a),'rfgeneral11','Allgemein',category='general')
            create_farm(str(b),'rfadult111','Privat 18+',category='adult')
            create_job(str(a),'A','Test',kind='connectivity')
            self.assertEqual(len(list_jobs(str(a))),1)
            self.assertEqual(list_jobs(str(b)),[])
            self.assertNotEqual(profile(str(a))['id'],profile(str(b))['id'])
            self.assertEqual(profile(str(b))['category'],'adult')

    def test_shared_folder_presence_and_jobs_visible_from_same_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            ensure(tmp)
            save_farm_profile(tmp,'rfsender111','Team Farm')
            write_presence(tmp,'rfsender111','Dampfrad Studio','sender')
            write_presence(tmp,'rfworker111','Renderstation 2','worker',worker_running=True)
            job=create_job(tmp,'Test der Queue','Bitte Status lesen',kind='connectivity')
            self.assertIn(job['id'],[j['id'] for j in list_jobs(tmp)])
            members=list_members(tmp)
            self.assertEqual({m['name'] for m in members},{'Dampfrad Studio','Renderstation 2'})
            self.assertEqual(profile(tmp)['name'],'Team Farm')

    def test_cannot_turn_existing_general_queue_into_new_adult_farm(self):
        with tempfile.TemporaryDirectory() as tmp:
            create_job(tmp,'Existing','Old General job',kind='connectivity')
            with self.assertRaisesRegex(ValueError,'bereits alte RenderFarm-Aufträge'):
                create_farm(tmp,'rfadult111','Neue 18+ Farm',category='adult')

    def test_locked_job_file_can_be_read_from_immutable_descriptor(self):
        import farm_core
        with tempfile.TemporaryDirectory() as tmp:
            job=create_job(tmp,'NAS Test','Status anzeigen',kind='connectivity')
            orig=farm_core.load_json
            def flaky(path,default=None):
                if Path(path).name=='job.json':return default
                return orig(path,default)
            with patch.object(farm_core,'load_json',side_effect=flaky):
                result=list_jobs(tmp)
            self.assertEqual(result[0]['title'],'NAS Test')
            self.assertEqual(result[0]['id'],job['id'])

    def test_protocol_directory_is_not_moved_during_renaming(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=ensure(tmp)
            name=root.name
            save_farm_profile(tmp,'rfsender111','Name 1')
            save_farm_profile(tmp,'rfsender111','Name 2')
            self.assertEqual(root.name,name)
            self.assertTrue((root/'protocol.json').exists())

if __name__=='__main__':unittest.main()
