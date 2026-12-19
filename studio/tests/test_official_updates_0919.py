import unittest, hashlib, io
from unittest.mock import patch
from zipfile import ZipFile
import update_hub as u

def release(version,draft=False,digest='sha256:'+'a'*64):
    return {'tag_name':f'v{version}-test','draft':draft,'assets':[{'name':f'RenderFarm-Studio-{version}-Windows-TEST.zip','state':'uploaded','digest':digest,'size':1024}]}

class OfficialUpdates0919(unittest.TestCase):
    def test_select_latest_numeric_prerelease(self):
        rows=[release('0.9.20'),release('0.9.100',True),release('0.9.21',digest='bad'),release('0.9.9')]
        self.assertEqual(u.official_release_notice(rows,'0.9.19')['version'],'0.9.20')
        self.assertIsNone(u.official_release_notice(rows,'0.9.20'))
    def test_offline_nonblocking(self):
        with patch('urllib.request.build_opener') as opener:
            opener.return_value.open.side_effect=OSError('offline')
            self.assertEqual(u.check_official_update('0.9.19'),{'notice':None,'status':'unavailable'})
    def test_latest_available_even_if_local_build_is_newer(self):
        import json
        with patch('urllib.request.build_opener') as opener:
            opener.return_value.open.return_value=io.BytesIO(json.dumps([release('0.9.24'),release('0.9.25',True)]).encode())
            result=u.check_official_update('0.9.25')
            self.assertIsNone(result['notice'])
            self.assertEqual(result['latest']['version'],'0.9.24')
    def test_changed_digest_rejected_before_download(self):
        with patch.object(u,'official_digest',return_value=('a'*64,10)),patch('urllib.request.build_opener') as op:
            with self.assertRaises(ValueError):u.stage_official_update('0.9.20','b'*64,'0.9.19')
            op.assert_not_called()
    def test_download_verified_without_farm(self):
        import shutil
        buf=io.BytesIO()
        with ZipFile(buf,'w') as z:
            for name in ('app.py','install.py','service_manager.py','INSTALL_WINDOWS.cmd','launcher.pyw'):
                z.writestr('RenderFarm-Studio-0.9.20/'+name,'test')
        data=buf.getvalue();digest=hashlib.sha256(data).hexdigest()
        with patch.object(u,'official_digest',return_value=(digest,len(data))),patch('urllib.request.build_opener') as op:
            op.return_value.open.return_value=io.BytesIO(data)
            folder=u.stage_official_update('0.9.20',digest,'0.9.19')
            try:self.assertTrue((folder/'install.py').is_file())
            finally:shutil.rmtree(folder.parent)

