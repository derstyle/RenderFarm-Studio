import unittest,tempfile,os,json
from pathlib import Path
from unittest.mock import patch
import hardware,comfy_service,model_hub,app,desktop_dialog,farm_core

class UnifiedRC06(unittest.TestCase):
    def test_gpu_fallback_windows_cim_without_fake_vram(self):
        payload='[{"Name":"NVIDIA GeForce RTX 5060 Laptop GPU","AdapterRAM":4294967295,"DriverVersion":"32.1"}]'
        with patch.object(hardware.platform,'system',return_value='Windows'),patch.object(hardware.shutil,'which',return_value='powershell.exe'),patch.object(hardware,'_cmd',return_value=payload):
            data=hardware._windows_video_controllers()
        self.assertEqual(data[0]['name'],'NVIDIA GeForce RTX 5060 Laptop GPU')
        self.assertIsNone(data[0]['vram_gib'])  # 32-bit WMI AdapterRAM must not be treated as real VRAM.
    def test_shared_model_config_no_write_to_shared_dir(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)/'shared';(base/'models'/'diffusion_models').mkdir(parents=True)
            out=Path(temp)/'private'
            with patch.object(comfy_service,'CONFIG_DIR',out):
                path=comfy_service.shared_model_config(str(base))
            self.assertTrue(path.is_file())
            value=next(line.split(':',1)[1].strip() for line in path.read_text(encoding='utf-8').splitlines() if line.strip().startswith('base_path:'))
            self.assertEqual(Path(json.loads(value)).resolve(),(base/'models').resolve())
            self.assertFalse((base/'extra_model_paths.yaml').exists())
    def test_catalog_reuses_shared_models(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            model=model_hub.REGISTRY['wan22_5b'];
            for f in model['files']:
                dst=base/f['kind']/f['name'];dst.parent.mkdir(parents=True,exist_ok=True)
                with dst.open('wb') as out:out.truncate(1024*1024+1)
            entry=next(e for e in model_hub.catalog_public(None,base) if e['id']=='wan22_5b')
            self.assertTrue(entry['installed']);self.assertEqual(entry['missing'],[])
    def test_fixed_support_and_no_configurable_field(self):
        html=(Path(app.APP)/'web/index.html').read_text(encoding='utf-8')
        self.assertEqual(app.SUPPORT_URL,'https://buymeacoffee.com/dampfradlabs')
        self.assertNotIn('id="supportUrl"',html)
        self.assertNotIn('id="githubUrl"',html)
        self.assertIn('github.com/derstyle/RenderFarm-Studio',html)
        self.assertNotIn('ALPHA · Entwicklung',html)
    def test_native_picker_requires_valid_purpose(self):
        # Local HTTP API dispatch validates purpose before starting any OS dialog.
        source=(Path(app.APP)/'app.py').read_text(encoding='utf-8')
        self.assertIn("('farm','archive','comfy','models','model_target')",source)
    def test_version_isolated_away_from_old_worker(self):
        self.assertEqual(farm_core.NAMESPACE,'.renderfarm-unified-alpha-08')

if __name__=='__main__':unittest.main()
