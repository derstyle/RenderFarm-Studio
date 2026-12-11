import tempfile,unittest,datetime as dt
from pathlib import Path
from farm_core import ensure,atomic_json,load_json
from farm_social import write_presence,list_members,list_model_members,leave_farm

class OfflineInventory0912(unittest.TestCase):
    def test_history_survives_clean_exit_and_is_not_live_member(self):
        with tempfile.TemporaryDirectory() as t:
            root=ensure(t)
            inv={'files':[{'name':'sdxl.safetensors','kind':'checkpoints','location':'local','bytes':42}],'packages':[]}
            write_presence(t,'rfstation','Sani','worker',model_inventory=inv,inventory_checked_at='2026-12-10T12:00:00Z')
            self.assertFalse(list_model_members(t)[0]['inventory_stale'])
            leave_farm(t,'rfstation')
            self.assertEqual(list_members(t),[])
            row=list_model_members(t)[0]
            self.assertEqual(row['status'],'OFFLINE')
            self.assertTrue(row['inventory_stale'])
            self.assertEqual(row['inventory_checked_at'],'2026-12-10T12:00:00Z')
            self.assertEqual(row['model_inventory']['files'][0]['name'],'sdxl.safetensors')
            write_presence(t,'rfstation','Sani','worker',model_inventory={'files':[],'packages':[]})
            self.assertEqual(list_model_members(t)[0]['model_inventory']['files'],[])
            self.assertFalse(list_model_members(t)[0]['inventory_stale'])
    def test_old_client_heartbeat_timeout(self):
        with tempfile.TemporaryDirectory() as t:
            root=ensure(t)
            write_presence(t,'rfold','Old','worker',model_inventory={'files':[],'packages':[]})
            p=root/'members'/'rfold.json';row=load_json(p);row['last_seen']='2020-01-01T00:00:00+00:00';atomic_json(p,row)
            self.assertTrue(list_model_members(t)[0]['inventory_stale'])
            self.assertEqual(list_model_members(t)[0]['status'],'OFFLINE')
