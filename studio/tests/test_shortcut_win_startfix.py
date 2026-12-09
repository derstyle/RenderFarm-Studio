
import unittest
from pathlib import Path
from unittest.mock import patch
import install

class ShortcutRegression(unittest.TestCase):
    def test_windows_shortcut_passes_real_quoted_script_argument(self):
        captured={}
        def spy(script,extra=None):
            captured['script']=script
            captured['env']=extra
            return ''
        with patch.object(install,'_ps',spy):
            install._windows_shortcut(Path('C:/my icon.lnk'),Path('C:/Python/pythonw.exe'),Path('C:/Farm/launcher.pyw'),Path('C:/Farm/app.ico'))
        self.assertIn("$s.Arguments='\"'+$env:RF_SCRIPT+'\"'", captured['script'])
        self.assertNotIn("$s.Arguments='+$env:RF_SCRIPT+'", captured['script'])
        self.assertEqual(captured['env']['RF_SCRIPT'],str(Path('C:/Farm/launcher.pyw')))
if __name__=='__main__':unittest.main()
