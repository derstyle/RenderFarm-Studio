import unittest,tempfile,uuid,datetime as dt
from pathlib import Path
from farm_core import ensure,NAMESPACE,atomic_json,result_filename,valid_result_name
from farm_setup import inspect_base,prepare_base
from farm_social import list_messages,send_message,save_farm_profile,profile

class Farm094(unittest.TestCase):
    def test_explicit_parent_is_selected_without_merging(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)/'Farm';nested=base/'Storage';nested.mkdir(parents=True)
            a=ensure(str(base));b=ensure(str(nested))
            marker=b/'outputs'/'keep.txt';marker.write_text('KEEP')
            found=prepare_base(base)
            self.assertEqual(Path(found['path']),base.resolve())
            self.assertIn('Storage',found['other_farms'])
            self.assertEqual(marker.read_text(),'KEEP')
            self.assertNotEqual(a,b)
    def test_old_chat_survives_new_message_and_paginates(self):
        with tempfile.TemporaryDirectory() as t:
            root=ensure(t);old='0000000000001-'+uuid.uuid4().hex+'.json'
            atomic_json(root/'chat'/old,{'id':'old','sender':'A','station':'rfold','message':'Wichtiger Link','created':'2020-01-01T00:00:00+00:00'})
            send_message(t,'rfnew','B','Hallo')
            latest=list_messages(t,limit=1)
            self.assertEqual(latest[0]['message'],'Hallo')
            self.assertEqual(list_messages(t,limit=1,before=latest[0]['cursor'])[0]['message'],'Wichtiger Link')
            self.assertTrue((root/'chat'/old).exists())
    def test_named_profile_persists(self):
        with tempfile.TemporaryDirectory() as t:
            ensure(t);a=save_farm_profile(t,'rfstation','Teststudio')
            self.assertEqual(profile(t)['name'],'Teststudio')
            self.assertEqual(profile(t)['id'],a['id'])
    def test_clear_names_are_owned_and_safe(self):
        jid=uuid.uuid4().hex
        job={'id':jid,'title':'Über ../ Wald: Szene 1','profile':'wan22_5b'}
        video=result_filename(job,'.mp4');test=result_filename(job,'.txt')
        self.assertIn('Ueber-Wald-Szene-1',video)
        self.assertTrue(valid_result_name(jid,video,True))
        self.assertTrue(valid_result_name(jid,test))
        self.assertFalse(valid_result_name(jid,test,True))
        self.assertFalse(valid_result_name(uuid.uuid4().hex,video))
        self.assertFalse(valid_result_name(jid,'../'+video))
        self.assertTrue(valid_result_name(jid,'RF_'+jid[:8]+'_wan22_5b.mp4',True))
