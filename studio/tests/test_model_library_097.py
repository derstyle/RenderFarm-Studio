import json,tempfile,unittest
from pathlib import Path
from model_library import ModelLibrary,inspect_weights

def weights(path):
    h=json.dumps({'x':{'dtype':'F32','shape':[1],'data_offsets':[0,4]}}).encode()
    path.write_bytes(len(h).to_bytes(8,'little')+h+b'1234')
    return path
class ModelLibrary097(unittest.TestCase):
    def add(self,lib,p,managed):
        return lib.add(p,'Test','image','loras','SDXL','Test license','','test',managed,True)
    def test_external_unregister_does_not_delete(self):
        with tempfile.TemporaryDirectory() as t:
            p=weights(Path(t)/'x.safetensors');lib=ModelLibrary(Path(t).resolve()/'lib')
            d=self.add(lib,p,False)
            with self.assertRaises(ValueError):lib.change(d['id'],'remove')
            lib.change(d['id'],'unregister')
            self.assertTrue(p.exists());self.assertEqual(lib.public()['models'],[])
    def test_copy_remove_restore_purge(self):
        with tempfile.TemporaryDirectory() as t:
            p=weights(Path(t)/'x.safetensors');lib=ModelLibrary(Path(t).resolve()/'lib')
            d=self.add(lib,p,True);mid=d['id'];live=Path(lib.public()['models'][0]['path'])
            self.assertEqual(live.read_bytes(),p.read_bytes())
            lib.change(mid,'remove');self.assertFalse(live.exists())
            self.assertEqual(lib.public()['models'][0]['status'],'trash')
            lib.change(mid,'restore');self.assertTrue(live.exists())
            lib.change(mid,'remove')
            with self.assertRaises(ValueError):lib.change(mid,'purge')
            lib.change(mid,'purge',True)
            self.assertEqual(lib.public()['models'],[]);self.assertTrue(p.exists())
    def test_invalid_files_and_path_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'bad.safetensors';p.write_bytes(b'bad')
            with self.assertRaises(ValueError):inspect_weights(p)
            p=weights(Path(t)/'bad.py')
            with self.assertRaises(ValueError):inspect_weights(p)
            lib=ModelLibrary(Path(t).resolve()/'lib')
            with self.assertRaises(ValueError):lib.change('../bad','purge',True)
