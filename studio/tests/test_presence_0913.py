import unittest,tempfile
from farm_core import ensure,atomic_json,load_json,utc,PROTOCOL_VERSION
from farm_social import write_presence,list_members,mark_offline,leave_farm

class Presence0913(unittest.TestCase):
    def heartbeat(self,root,station='rfold',version='0.9.7-unified',seen=None,online=True):
        atomic_json(root/'stations'/(station+'.json'),{'station':station,'hostname':'Sani','app_version':version,'protocol':PROTOCOL_VERSION,'last_seen':seen or utc(),'online':online})
    def test_legacy_worker_overrides_stale_member_not_readiness(self):
        with tempfile.TemporaryDirectory() as t:
            root=ensure(t)
            write_presence(t,'rfold','Old label','worker',True,comfy_ready=True)
            p=root/'members'/'rfold.json';d=load_json(p);d['last_seen']='2020-01-01T00:00:00+00:00';atomic_json(p,d)
            self.heartbeat(root)
            rows=list_members(t);self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['status'],'LEGACY_ONLINE')
            self.assertTrue(rows[0]['online']);self.assertEqual(rows[0]['app_version'],'0.9.7-unified')
    def test_legacy_without_member_and_clean_shutdown(self):
        with tempfile.TemporaryDirectory() as t:
            root=ensure(t);self.heartbeat(root)
            self.assertEqual(list_members(t)[0]['status'],'LEGACY_ONLINE')
            mark_offline(t,'rfold')
            self.assertFalse(list_members(t)[0]['online'])
            self.assertEqual(list_members(t)[0]['app_version'],'0.9.7-unified')
            leave_farm(t,'rfold')
            self.assertEqual(list_members(t),[])
    def test_current_paused_member_beats_worker_heartbeat(self):
        with tempfile.TemporaryDirectory() as t:
            root=ensure(t);self.heartbeat(root)
            write_presence(t,'rfold','Sani','worker',False)
            self.assertEqual(list_members(t)[0]['status'],'PAUSED')
            self.assertTrue(list_members(t)[0]['online'])
            mark_offline(t,'rfold')
            self.assertEqual(list_members(t)[0]['status'],'OFFLINE')
    def test_expired_worker_not_online(self):
        with tempfile.TemporaryDirectory() as t:
            root=ensure(t);self.heartbeat(root,seen='2020-01-01T00:00:00+00:00')
            self.assertFalse(list_members(t)[0]['online'])
