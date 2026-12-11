import tempfile,unittest
from pathlib import Path
from model_hub import farm_model_inventory,clean_farm_inventory
from farm_core import ensure
from farm_social import write_presence,list_members

class FarmInventory0911(unittest.TestCase):
    def test_inventory_and_presence_no_paths(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);root=p/'ComfyUI';folder=root/'models'/'checkpoints';folder.mkdir(parents=True)
            (folder/'sdxl.safetensors').write_bytes(b'weights')
            (folder/'script.py').write_text('pass')
            data=farm_model_inventory(root)
            self.assertEqual(len(data['files']),1)
            self.assertEqual(data['files'][0]['name'],'sdxl.safetensors')
            self.assertEqual(data['files'][0]['location'],'local')
            self.assertNotIn(str(p),str(data))
            farm=p/'farm';farm.mkdir();ensure(str(farm))
            write_presence(str(farm),'rfstation','Sani','worker',model_inventory=data)
            self.assertEqual(list_members(str(farm))[0]['model_inventory']['files'][0]['name'],'sdxl.safetensors')
    def test_registered_model_inventory(self):
        data=farm_model_inventory(own=[{'status':'available','title':'Example','kind':'checkpoints','managed':True,'bytes':42}])
        self.assertEqual(data['files'][0]['bytes'],42)
        self.assertEqual(data['files'][0]['evidence'],'registered')
    def test_reject_path_from_member(self):
        rows={'files':[{'name':'../secret.safetensors','location':'local','kind':'checkpoints'}]}
        self.assertEqual(clean_farm_inventory(rows)['files'],[])
