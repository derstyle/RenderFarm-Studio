import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from farm_core import ensure,create_job,NAMESPACE
from farm_setup import inspect_base,prepare_base,farm_key
from farm_social import profile,join_farm

class OneFolderSetup089(unittest.TestCase):
    def test_find_legacy_queue_when_parent_selected_without_moving(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)/'RenderFarm'; nested=base/'RENDER FARM STORAGE';nested.mkdir(parents=True)
            ensure(str(nested));(base/'Modelle').mkdir();(base/'Software').mkdir()
            marker= nested/NAMESPACE/'queue'/'hello.txt';marker.write_text('keep') if marker.parent.is_dir() else None
            chosen=inspect_base(base)
            self.assertEqual(chosen['path'],str(nested.resolve()))
            self.assertTrue(chosen['nested'])
            setup=prepare_base(base)
            self.assertEqual(setup['status'],'existing')
            self.assertEqual(marker.read_text(),'keep')
            self.assertFalse((base/NAMESPACE).exists())
            self.assertTrue((nested/'Archiv').is_dir())
            self.assertTrue((base/'Modelle').is_dir())
    def test_new_base_creates_namespaced_queue_and_archive_only(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)/'Farm B';base.mkdir();(base/'MyPhotos.txt').write_text('KEEP')
            found=prepare_base(str(base))
            self.assertEqual(found['status'],'new')
            self.assertTrue((base/NAMESPACE/'queue').is_dir())
            self.assertTrue((base/'Archiv').is_dir())
            self.assertFalse((base/'Modelle').exists())
            self.assertEqual((base/'MyPhotos.txt').read_text(),'KEEP')
    def test_two_farms_selected_by_parent_requires_explicit_selection(self):
        with tempfile.TemporaryDirectory() as t:
            base=Path(t)/'Farms';base.mkdir()
            for name in ('Public','Adult'):
                path=base/name;path.mkdir();ensure(str(path))
            with self.assertRaisesRegex(ValueError,'Mehrere Farmen'):
                inspect_base(base)
            self.assertEqual(inspect_base(base/'Adult')['status'],'existing')
    def test_incompatible_protocol_rejected_without_change(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'Farm';folder=root/NAMESPACE;folder.mkdir(parents=True)
            (folder/'protocol.json').write_text('{"protocol":999}')
            with self.assertRaisesRegex(ValueError,'nicht kompatibel'):prepare_base(root)
            self.assertFalse((root/'Archiv').exists())
    def test_return_to_old_farm_restores_choices(self):
        with tempfile.TemporaryDirectory() as t:
            import app
            a=Path(t)/'Farm A';b=Path(t)/'Farm B';a.mkdir();b.mkdir()
            ensure(str(a));ensure(str(b));(a/'Archiv').mkdir();(b/'Archiv').mkdir()
            current=dict(app.CONFIG)
            with patch.object(app.WORKER,'running',return_value=False),patch.object(app.WORKER,'active_job',None):
                try:
                    app.CONFIG.clear();app.CONFIG.update({**current,'role':'sender','shared_root':str(a),
                        'archive_root':str(a/'Custom Export'),'archive_type':'local',
                        'shared_models_root':str(a/'Modelle'), 'model_download_root':str(a/'SSD'),
                        'farm_preferences':{},'known_farms':[str(a)],'station_id':'rf123456789012'})
                    app.activate_farm(str(b));self.assertEqual(app.CONFIG['archive_root'],str(b/'Archiv'))
                    app.CONFIG['model_download_root']=str(b/'Local Models')
                    app.activate_farm(str(a));self.assertEqual(app.CONFIG['archive_root'],str(a/'Custom Export'))
                    self.assertEqual(app.CONFIG['shared_models_root'],str(a/'Modelle'))
                    self.assertEqual(app.CONFIG['model_download_root'],str(a/'SSD'))
                    app.activate_farm(str(b));self.assertEqual(app.CONFIG['model_download_root'],str(b/'Local Models'))
                finally:app.CONFIG.clear();app.CONFIG.update(current)

if __name__=='__main__':unittest.main()
