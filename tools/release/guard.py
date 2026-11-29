#!/usr/bin/env python3
"""Fail-closed guard for official RenderFarm Studio installer releases.

This is deliberately NOT an installer or the application itself.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
REQUIRED_BUILD_FILES = (
    "packaging/windows/build.ps1",
    "packaging/windows/smoke.ps1",
    "packaging/linux/build.sh",
    "packaging/linux/smoke.sh",
)
REQUIRED_MANIFEST_FIELDS = ("name", "version", "entrypoint", "ui_file", "source_root", "tested_upgrades")


def require_local_file(path: str, *, directory: bool = False) -> Path:
    if not isinstance(path, str) or not path.strip():
        raise ValueError("Leerer oder ungueltiger Pfad im Release-Manifest.")
    relative = Path(path)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Nicht erlaubter Dateipfad: {path!r}")
    candidate = (ROOT / relative).resolve()
    if ROOT not in candidate.parents:
        raise ValueError(f"Dateipfad verlaesst das Repository: {path!r}")
    if not (candidate.is_dir() if directory else candidate.is_file()):
        raise ValueError(f"Original-Quelldatei fehlt: {path}")
    return candidate


def validate_source(tag: str) -> None:
    if not tag.startswith("studio-v") or len(tag) < len("studio-v") + 3:
        raise ValueError("Nur Release-Tags studio-vX.Y.Z sind erlaubt.")
    expected_version = tag.removeprefix("studio-v")
    manifest_file = require_local_file("packaging/studio-release.json")
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    missing = [key for key in REQUIRED_MANIFEST_FIELDS if key not in manifest]
    if missing:
        raise ValueError(f"Release-Manifest unvollstaendig: {', '.join(missing)}")
    if manifest["name"] != "RenderFarm Studio" or manifest["version"] != expected_version:
        raise ValueError("Release-Tag und die Studio-Vollversion im Manifest stimmen nicht ueberein.")
    root = require_local_file(manifest["source_root"], directory=True)
    require_local_file(manifest["entrypoint"])
    require_local_file(manifest["ui_file"])
    if len([p for p in root.rglob("*") if p.suffix in (".py", ".js", ".html", ".css") and p.is_file()]) < 5:
        raise ValueError("Studio-Vollquellcode fehlt: wenige oder keine echten App-Dateien.")
    upgrades = manifest["tested_upgrades"]
    if not isinstance(upgrades, list) or not {"0.8.9-R1", "0.9.0-R1"}.issubset(set(upgrades)):
        raise ValueError("Upgrade-Tests ab 0.8.9-R1 und 0.9.0-R1 muessen dokumentiert sein.")
    for build_file in REQUIRED_BUILD_FILES:
        require_local_file(build_file)
    print(f"Freigabepruefung OK: {manifest['name']} {expected_version}, Quellstand und Buildskripte vorhanden.")


def validate_asset(system: str, path: str) -> None:
    p = Path(path)
    if not p.is_file() or p.stat().st_size < 2_000_000:
        raise ValueError(f"Kein vollstaendiges Installationspaket: {p}")
    with p.open("rb") as handle:
        header = handle.read(8)
    if system == "windows":
        if p.suffix.lower() != ".exe" or not header.startswith(b"MZ"):
            raise ValueError("Windows-Installer muss eine echte PE-EXE sein.")
    elif system == "linux":
        if p.suffix.lower() != ".deb" or header != b"!<arch>\n":
            raise ValueError("Linux-Installer muss ein echtes DEB-Paket sein.")
    else:
        raise ValueError(f"Unbekanntes Betriebssystem: {system}")
    print(f"Dateistruktur OK: {p} ({p.stat().st_size} Bytes). Laufzeit-/GPU-Funktion muss separat getestet werden.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("source", "asset"))
    parser.add_argument("value", help="Tag bei source, Betriebssystem bei asset")
    parser.add_argument("asset_path", nargs="?", help="Datei bei asset")
    args = parser.parse_args()
    try:
        if args.mode == "source":
            validate_source(args.value)
        elif args.asset_path:
            validate_asset(args.value, args.asset_path)
        else:
            raise ValueError("Bei asset muss ein Dateipfad uebergeben werden.")
        return 0
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        print(f"RELEASE GESPERRT: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
