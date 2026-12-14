import unittest,tempfile,hashlib
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
import update_hub as u,install,service_lifecycle as l

class AutoUpdate0914(unittest.TestCase):
    def test_digest_must_match_official_release(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'package.zip';p.write_bytes(b'fake');digest=hashlib.sha256(b'fake').hexdigest()
            with patch.object(u,'download_path',return_value=(p,{'version':'0.9.15','sha256':digest,'size':4})),patch.object(u,'official_digest',return_value=('a'*64,4)):
                with self.assertRaisesRegex(ValueError,'offiziellen'):u.stage_verified_update(t,'0.9.15',digest,'0.9.14')
    def test_verified_package_staged(self):
        import shutil
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'package.zip'
            with ZipFile(p,'w') as z:
                for name in ('app.py','install.py','service_manager.py','INSTALL_WINDOWS.cmd','launcher.pyw'):
                    z.writestr('RenderFarm-Studio-0.9.15/'+name,'test payload')
            digest=hashlib.sha256(p.read_bytes()).hexdigest();size=p.stat().st_size
            with patch.object(u,'download_path',return_value=(p,{'version':'0.9.15','sha256':digest,'size':size})),patch.object(u,'official_digest',return_value=(digest,size)):
                folder=u.stage_verified_update(t,'0.9.15',digest,'0.9.14')
                try:self.assertEqual((folder/'install.py').read_text(),'test payload')
                finally:shutil.rmtree(folder.parent)
    def test_archive_path_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'x.zip'
            with ZipFile(p,'w') as z:z.writestr('RenderFarm-Studio-0.9.15/../evil.py','bad')
            with self.assertRaises(ValueError):u.extract_verified_zip(p,Path(t)/'stage','0.9.15')
            self.assertFalse((Path(t)/'evil.py').exists())
    def test_same_version_rejected(self):
        with self.assertRaises(ValueError):u.stage_verified_update('x','0.9.14','a'*64,'0.9.14')
    def test_elevated_restart_not_launched(self):
        with patch.object(install.platform,'system',return_value='Windows'),patch.object(install,'is_elevated',return_value=True),patch.object(install.subprocess,'Popen') as start:
            self.assertFalse(install.restart_studio(Path('dummy')))
            start.assert_not_called()
    def test_mismatched_instance_never_stopped(self):
        with patch.object(l,'read_record',return_value={'port':8765,'instance':'a','install_dir':'x'}),patch.object(l,'build_info',return_value={'product':'renderfarm-studio','instance':'b','install_dir':'x'}),patch.object(l.urllib.request,'urlopen') as request:
            self.assertFalse(l.stop_owned_service()[0]);request.assert_not_called()
