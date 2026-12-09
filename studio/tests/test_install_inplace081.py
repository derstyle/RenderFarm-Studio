import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import install

class InPlaceInstallTests(unittest.TestCase):
    def _mount(self,home):
        root=Path(home)/'RenderFarmStudioUnified'
        return patch.multiple(install,ROOT=root,STABLE=root/'app')

    def test_first_install_and_update_keep_single_directory(self):
        with tempfile.TemporaryDirectory() as temp,self._mount(temp),patch.object(install.platform,'system',return_value='Linux'),patch.object(install,'_app_ports_active',return_value=None),patch.object(install.Path,'home',return_value=Path(temp)):
            dest=install.install('no')
            self.assertEqual(dest,Path(temp)/'RenderFarmStudioUnified/app')
            self.assertEqual(json.loads((dest/install.MARKER).read_text())['desktop'],False)
            sent=dest/'my_unmanaged_file.txt';sent.write_text('keep')
            before=list((Path(temp)/'RenderFarmStudioUnified').iterdir())
            again=install.install('yes')
            self.assertEqual(dest,again)
            self.assertEqual(list((Path(temp)/'RenderFarmStudioUnified').iterdir()),before)
            self.assertEqual(sent.read_text(),'keep')
            self.assertFalse(json.loads((dest/install.MARKER).read_text())['desktop'])

    def test_legacy_versioned_install_moved_without_duplication(self):
        with tempfile.TemporaryDirectory() as temp,self._mount(temp),patch.object(install.platform,'system',return_value='Linux'),patch.object(install,'_app_ports_active',return_value=None),patch.object(install.Path,'home',return_value=Path(temp)):
            r=Path(temp)/'RenderFarmStudioUnified'
            for version in ('0.5','0.8'):
                folder=r/('unified-alpha-'+version);folder.mkdir(parents=True)
                (folder/'app.py').write_text('legacy')
            target=install.install('yes')
            self.assertEqual(target,r/'app')
            self.assertNotEqual((target/'app.py').read_text(),'legacy')
            self.assertFalse((r/'unified-alpha-0.8').exists())
            self.assertTrue((r/'unified-alpha-0.5'/'app.py').is_file())

    def test_running_app_blocks_update_before_changes(self):
        with tempfile.TemporaryDirectory() as temp,self._mount(temp),patch.object(install,'_app_ports_active',return_value=8765):
            with self.assertRaisesRegex(RuntimeError,'Port 8765'):
                install.install('no')
            self.assertFalse((Path(temp)/'RenderFarmStudioUnified').exists())

if __name__=='__main__':unittest.main()
