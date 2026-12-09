import importlib.util
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('validate_deb',ROOT/'packaging/linux/validate_deb.py')
validator = importlib.util.module_from_spec(spec);spec.loader.exec_module(validator)
class PackageSafety(unittest.TestCase):
    def test_bad_root_is_rejected(self):
        with self.assertRaises(ValueError): validator.check('./',0o700,True,False)
        validator.check('./',0o755,True,False)
    def test_boot_paths_are_rejected(self):
        for path in ('etc/systemd/system/a.service','etc/xdg/autostart/a.desktop','etc/fstab','boot/grub/grub.cfg','../outside'):
            with self.subTest(path=path),self.assertRaises(ValueError): validator.check(path,0o644,False,True)
    def test_windows_no_legacy_script_or_auto_launch(self):
        self.assertFalse(any(p.suffix.lower() in {'.vbs','.vbe','.wsf'} for p in ROOT.rglob('*') if p.is_file()))
        self.assertNotIn('start "" "%RF_SHORTCUT%"',(ROOT/'INSTALL_WINDOWS.cmd').read_text())
