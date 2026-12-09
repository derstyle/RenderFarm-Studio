"""Offline unit tests for the fail-closed installer release gate.

These tests do NOT validate a real Studio installer or GPU functionality.
"""
from __future__ import annotations

import importlib.util
import pathlib
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "tools" / "release" / "guard.py"
SPEC = importlib.util.spec_from_file_location("renderfarm_guard", SCRIPT)
guard = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(guard)


class ReleaseGuardTests(unittest.TestCase):
    def test_release_refuse_when_full_studio_source_missing(self):
        with tempfile.TemporaryDirectory() as td, patch.object(guard, "ROOT", pathlib.Path(td)):
            with self.assertRaisesRegex(ValueError, "Original-Quelldatei fehlt"):
                guard.validate_source("studio-v0.9.1")

    def test_reject_non_release_tag(self):
        with self.assertRaisesRegex(ValueError, "Release-Tags"):
            guard.validate_source("experimental-0.1.0")

    def test_reject_path_escape(self):
        with tempfile.TemporaryDirectory() as td, patch.object(guard, "ROOT", pathlib.Path(td)):
            with self.assertRaisesRegex(ValueError, "Nicht erlaubter Dateipfad"):
                guard.require_local_file("../secrets.env")

    def test_no_fake_windows_zip_as_installer(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td, "RenderFarm-Studio-Setup.exe")
            with p.open("wb") as fh:
                fh.write(b"PK\\x03\\x04")
                fh.truncate(3_000_000)
            with self.assertRaisesRegex(ValueError, "PE-EXE"):
                guard.validate_asset("windows", str(p))

    def test_no_fake_linux_zip_as_deb(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td, "renderfarm-studio_amd64.deb")
            with p.open("wb") as fh:
                fh.write(b"PK\\x03\\x04")
                fh.truncate(3_000_000)
            with self.assertRaisesRegex(ValueError, "echtes DEB"):
                guard.validate_asset("linux", str(p))

    def test_reject_tiny_installer(self):
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td, "installer.deb")
            p.write_bytes(b"!<arch>\\n")
            with self.assertRaisesRegex(ValueError, "vollstaendiges Installationspaket"):
                guard.validate_asset("linux", str(p))


if __name__ == "__main__":
    unittest.main()
