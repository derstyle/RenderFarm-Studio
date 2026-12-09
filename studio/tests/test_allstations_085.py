import io,json,os,sys,tarfile,tempfile,unittest,zipfile,hashlib,threading,http.client
from pathlib import Path
from unittest.mock import patch
import project_import,update_hub,comfy_service,install

class UpgradeAllStations085(unittest.TestCase):
    def test_portable_nested_and_bat_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            base=home/'AI'/'ComfyUI_NVIDIA'/'ComfyUI_windows_portable'
            root=base/'ComfyUI';(root/'models').mkdir(parents=True)
            (root/'main.py').touch()
            (base/'python_embeded').mkdir();(base/'python_embeded'/'python.exe').touch()
            bat=base/'run_nvidia_gpu.bat';bat.write_text('echo do not execute')
            with patch.object(comfy_service.Path,'home',return_value=home):
                self.assertEqual(comfy_service.discover(),root.resolve())
            self.assertEqual(comfy_service.discover(str(bat)),root.resolve())
            self.assertEqual(Path(comfy_service.choose_python(root)),base/'python_embeded'/'python.exe')

    def test_generic_nas_model_suggestion(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)/'RenderFarm';base.mkdir()
            farm=base/'FarmStorage';farm.mkdir()
            models=base/'Modelle';(models/'diffusion_models').mkdir(parents=True)
            self.assertEqual(comfy_service.suggested_shared_model_dirs(str(farm)),[str(models)])

    def test_install_location_pointer(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp);root=home/'RenderFarmStudioUnified';root.mkdir()
            legacy=home/'AnotherPlace'/'RenderFarm';legacy.mkdir(parents=True)
            (legacy/'app.py').write_text('')
            (legacy/install.MARKER).write_text('{}')
            (root/'install_location.json').write_text(json.dumps({'product':'renderfarm-studio','install_dir':str(legacy)}))
            with patch.object(install,'ROOT',root),patch.object(install,'STABLE',root/'app'):
                where,existing=install.find_target()
            self.assertTrue(where.samefile(legacy));self.assertTrue(existing)

    def test_project_import_stage_no_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'farm').mkdir()
            z=p/'project.zip'
            png=b'\x89PNG\r\n\x1a\n'+b'x'*100
            with zipfile.ZipFile(z,'w') as a:
                a.writestr('shots/frame.png',png)
                a.writestr('prompts/intro.txt','Slow moving camera')
                a.writestr('refs/scene.blend',b'sample blend contents')
            info=project_import.import_project(p/'farm',z,z.name)
            self.assertEqual(info['files'],3)
            self.assertEqual(info['images'],['shots/frame.png'])
            self.assertEqual(len(project_import.list_projects(p/'farm')),1)
            ref=project_import.stage_image(p/'farm',info['id'],'shots/frame.png')
            self.assertEqual(ref['filename'],'reference.png')
            self.assertEqual((p/'farm'/'.renderfarm-unified-alpha-08'/'assets'/ref['asset_id']/ref['filename']).read_bytes(),png)
            self.assertEqual(len(list((p/'farm'/'.renderfarm-unified-alpha-08'/'queue').glob('*/job.json'))),0)

    def test_reject_zip_slip_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'farm').mkdir()
            for bad in ('../evil.py','C:/Users/me/test.png','/root/data'):
                z=p/'bad.zip'
                with zipfile.ZipFile(z,'w') as a:a.writestr(bad,'evil')
                with self.assertRaises(ValueError):project_import.import_project(p/'farm',z)
            self.assertFalse((p/'evil.py').exists())
            self.assertFalse(any((p/'farm'/'.renderfarm-unified-alpha-08'/'projects').iterdir()))

    def test_update_offer_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'farm').mkdir()
            z=p/'update.zip'
            with zipfile.ZipFile(z,'w') as a:
                a.writestr('RenderFarm-Studio/app.py','pass')
                a.writestr('RenderFarm-Studio/INSTALL_WINDOWS.cmd','@echo off')
            m=update_hub.announce(p/'farm',z,'0.8.5','All-stations update')
            self.assertEqual(m['mode'],'manual-consent')
            path,meta=update_hub.download_path(p/'farm')
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),meta['sha256'])
            path.write_bytes(b'tampered')
            with self.assertRaises(ValueError):update_hub.download_path(p/'farm')

    def test_no_auto_execution_in_update_hub(self):
        s=Path(update_hub.__file__).read_text()
        self.assertNotIn('subprocess.',s)
        self.assertNotIn('exec(',s)

if __name__=='__main__':unittest.main()
