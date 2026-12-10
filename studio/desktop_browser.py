"""Open the local RenderFarm UI as a dedicated Windows app window.

The Windows launcher must not invoke the default Chrome profile selector.  Use
Microsoft Edge's Chromium app mode with an application-owned browser profile.
If Edge isn't present, fall back to the system browser rather than hiding the UI.
The renderer remains a separate, deliberately managed local service.
"""
from __future__ import annotations
import os
from pathlib import Path
import shutil
import subprocess
import sys
import webbrowser
from urllib.parse import urlsplit

DEFAULT_URL = 'http://127.0.0.1:8765/'


def _edge_candidates():
    """Windows installer installs Edge into one of these paths."""
    override = os.environ.get('RENDERFARM_EDGE_EXE')
    if override:
        yield Path(override)
    for key in ('PROGRAMFILES(X86)', 'PROGRAMFILES', 'LOCALAPPDATA'):
        base = os.environ.get(key)
        if base:
            yield Path(base) / 'Microsoft' / 'Edge' / 'Application' / 'msedge.exe'
    found = shutil.which('msedge.exe')
    if found:
        yield Path(found)


def find_edge():
    for candidate in _edge_candidates():
        if candidate.is_file():
            return candidate
    return None


def find_chrome():
    candidates=[]
    for key in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA'):
        base=os.environ.get(key)
        if base:
            candidates.append(Path(base) / 'Google' / 'Chrome' / 'Application' / 'chrome.exe')
    on_path=shutil.which('chrome.exe')
    if on_path:
        candidates.append(Path(on_path))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def open_renderfarm(url=DEFAULT_URL):
    """Open only the local app UI, keeping a stable, isolated browser session.

    Returns 'browser-app' when opened as a standalone Edge/Chrome application window and
    'default-browser' when neither Edge nor Chrome is available.  Never launches PowerShell.
    """
    parsed = urlsplit(url)
    if parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1', 'localhost'):
        raise ValueError('Only local RenderFarm URLs can be opened')
    if sys.platform == 'win32':
        browser_exe = find_edge() or find_chrome()
        if browser_exe:
            profile_root = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData' / 'Local')))
            profile = profile_root / 'DampfradLabs' / 'RenderFarm' / 'BrowserProfile'
            profile.mkdir(parents=True, exist_ok=True)
            cmd = [str(browser_exe), f'--user-data-dir={profile}', '--no-first-run',
                   '--no-default-browser-check', '--start-maximized', '--disk-cache-size=16777216', f'--app={url}']
            try:
                subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL, close_fds=True,
                                 creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                return 'browser-app'
            except OSError:
                # No silent failure: system browser remains an available fallback.
                pass
    if webbrowser.open(url, new=1, autoraise=True):
        return 'default-browser'
    raise RuntimeError('Browser konnte nicht geoeffnet werden. Oeffne '+url+' manuell.')
