"""Portable regression tests; Windows Shell COM UI requires real Windows QA."""
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import desktop_dialog
import windows_explorer_picker

class ModernExplorerPickerTests(unittest.TestCase):
    def test_guid_is_valid_little_endian_windows_layout(self):
        guid='D57C7288-D4AD-4768-BE02-9D969532D960'
        self.assertEqual(bytes(windows_explorer_picker.GUID.parse(guid)), uuid.UUID(guid).bytes_le)

    def test_windows_native_picker_not_powershell_or_old_winforms(self):
        cmd=desktop_dialog.picker_command('Windows', Path('C:/'))
        self.assertTrue(cmd[1].endswith('windows_explorer_picker.py'))
        self.assertNotIn('powershell', ' '.join(cmd).lower())
        code=Path(cmd[1]).read_text(encoding='utf-8')
        self.assertIn('FOS_PICKFOLDERS', code)
        self.assertIn('SIGDN_FILESYSPATH', code)
        self.assertNotIn('FolderBrowserDialog', code)

    def test_successful_folder_selection_including_spaces_and_umlauts(self):
        with tempfile.TemporaryDirectory() as folder:
            special=Path(folder)/'Meine Filme Ä';special.mkdir()
            p=type('Completed',(),{'returncode':0,'stdout':str(special)+'\n','stderr':''})()
            with patch.object(desktop_dialog.platform,'system',return_value='Windows'),patch.object(desktop_dialog.subprocess,'run',return_value=p) as run:
                result=desktop_dialog.pick_folder(folder)
            self.assertEqual(result,{'path':str(special),'cancelled':False})
            cmd=run.call_args.args[0]
            self.assertTrue(cmd[1].endswith('windows_explorer_picker.py'))
            self.assertEqual(run.call_args.kwargs['env']['PYTHONIOENCODING'],'utf-8')

    def test_cancel_does_not_modify_path(self):
        p=type('Completed',(),{'returncode':1,'stdout':'','stderr':''})()
        with patch.object(desktop_dialog.platform,'system',return_value='Windows'),patch.object(desktop_dialog.subprocess,'run',return_value=p):
            result=desktop_dialog.pick_folder()
        self.assertEqual(result,{'path':'','cancelled':True})

    def test_native_failure_returns_inline_error_not_browser_alert(self):
        p=type('Completed',(),{'returncode':2,'stdout':'','stderr':'DIALOG_ERROR: HRESULT 0x80040154'})()
        with patch.object(desktop_dialog.platform,'system',return_value='Windows'),patch.object(desktop_dialog.subprocess,'run',return_value=p):
            result=desktop_dialog.pick_folder()
        self.assertIn('HRESULT',result['error'])

    def test_no_old_modal_browser_alert_in_frontend(self):
        web=(Path(__file__).resolve().parents[1]/'web/index.html').read_text(encoding='utf-8')
        section=web.split('async function chooseNativeFolder(inputId,purpose){',1)[1].split('\nasync function checkHardwareNow(',1)[0]
        self.assertNotIn('alert(',section)
        self.assertIn('folder-status-',section)

if __name__ == '__main__': unittest.main()
