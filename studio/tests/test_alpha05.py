import unittest, tempfile, json, uuid
from pathlib import Path
from unittest.mock import patch
import farm_core, storage

class UnifiedV05(unittest.TestCase):
 def test_isolated_queue_namespace(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=farm_core.ensure(tmp)
   self.assertEqual(root.name,'.renderfarm-unified-alpha-08')
   self.assertEqual(json.loads((root/'protocol.json').read_text())['protocol'],1)
   self.assertFalse((Path(tmp)/'.renderfarm-unified-alpha-03').exists())
 def test_shared_storage_diagnostic_only_own_folder(self):
  with tempfile.TemporaryDirectory() as tmp:
   r=storage.test_farm(tmp)
   self.assertTrue(r['ok'])
   self.assertFalse(list((farm_core.root_path(tmp)/'diagnostics').iterdir()))
 def test_supported_providers_honest(self):
  p={x['id']:x for x in storage.PROVIDERS}
  self.assertEqual(p['google_drive']['purpose'],'archive_only')
  self.assertEqual(p['icloud']['purpose'],'archive_only')
  self.assertEqual(p['ftp']['state'],'not_implemented')
 def test_archive_rejects_nonexistent_job(self):
  with tempfile.TemporaryDirectory() as farm,tempfile.TemporaryDirectory() as archive:
   farm_core.ensure(farm)
   with self.assertRaises(ValueError):storage.export_video(farm,uuid.uuid4().hex,archive)
 def test_archive_copies_finished_video_only_once(self):
  with tempfile.TemporaryDirectory() as farm,tempfile.TemporaryDirectory() as archive:
   root=farm_core.ensure(farm);jid=uuid.uuid4().hex
   jf=root/'queue'/jid;jf.mkdir()
   filename='RF_'+jid[:8]+'_wan22_5b.mp4'
   farm_core.atomic_json(jf/'job.json',{'id':jid,'kind':'comfy_video'})
   farm_core.atomic_json(jf/'state.json',{'state':'DONE','output':filename})
   (root/'outputs'/filename).write_bytes(b'fake-test-video-content')
   d=storage.export_video(farm,jid,archive)
   self.assertEqual(d['bytes'],23)
   self.assertEqual((Path(archive)/'RenderFarmStudio-Exports'/filename).read_bytes(),b'fake-test-video-content')
   self.assertTrue((root/'outputs'/filename).exists())
   with self.assertRaises(ValueError):storage.export_video(farm,jid,archive)
 def test_archive_rejects_pending_or_invalid_path(self):
  with tempfile.TemporaryDirectory() as farm,tempfile.TemporaryDirectory() as archive:
   root=farm_core.ensure(farm);jid=uuid.uuid4().hex
   jf=root/'queue'/jid;jf.mkdir();farm_core.atomic_json(jf/'job.json',{'id':jid,'kind':'comfy_video'})
   farm_core.atomic_json(jf/'state.json',{'state':'PENDING','output':'../../bad.mp4'})
   with self.assertRaises(ValueError):storage.export_video(farm,jid,archive)
   with self.assertRaises(ValueError):storage.archive_target(archive,'ftp')
 def test_protocol_version_rejects_mismatch(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=farm_core.ensure(tmp)
   farm_core.atomic_json(root/'protocol.json',{'protocol':999})
   with self.assertRaises(ValueError):farm_core.ensure(tmp)

if __name__=='__main__':unittest.main()
