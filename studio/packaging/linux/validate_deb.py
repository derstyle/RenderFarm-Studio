"""Reject unsafe package paths, metadata and boot-time integration."""
import argparse
import stat
import subprocess
import tarfile
from pathlib import Path, PurePosixPath

ALLOWED_FILES = {'usr/bin/renderfarm-studio', 'usr/share/applications/renderfarm-studio.desktop', 'usr/share/icons/hicolor/256x256/apps/renderfarm-studio.png'}
APP_PREFIX = 'usr/share/renderfarm-studio-unified/'
ALLOWED_DIRS = {'.', 'usr', 'usr/bin', 'usr/share', 'usr/share/applications', 'usr/share/icons', 'usr/share/icons/hicolor', 'usr/share/icons/hicolor/256x256', 'usr/share/icons/hicolor/256x256/apps', APP_PREFIX.rstrip('/')}

def check(name, mode, is_dir, is_file):
    p = PurePosixPath(name)
    if p.is_absolute() or '..' in p.parts:
        raise ValueError(f'Unsafe archive path: {name}')
    key = str(p)
    if is_dir:
        if key not in ALLOWED_DIRS and not key.startswith(APP_PREFIX):
            raise ValueError(f'Unexpected directory: {key}')
        expected = 0o755
    elif is_file:
        if key not in ALLOWED_FILES and not key.startswith(APP_PREFIX):
            raise ValueError(f'Unexpected file: {key}')
        expected = 0o755 if key == 'usr/bin/renderfarm-studio' else 0o644
    else:
        raise ValueError(f'Unexpected special entry: {key}')
    if mode != expected:
        raise ValueError(f'Unsafe permissions {key}: {mode:04o}, expected {expected:04o}')

def stage_check(root):
    root = Path(root)
    for p in [root, *root.rglob('*')]:
        rel = p.relative_to(root)
        if rel.parts and rel.parts[0] == 'DEBIAN':
            continue
        st = p.lstat()
        check(str(rel), stat.S_IMODE(st.st_mode), stat.S_ISDIR(st.st_mode), stat.S_ISREG(st.st_mode))
    if {p.name for p in (root/'DEBIAN').iterdir()} != {'control'}:
        raise ValueError('Unexpected maintainer scripts/control files')

def archive_check(path):
    for option, control in [('--fsys-tarfile', False), ('--ctrl-tarfile', True)]:
        data = subprocess.check_output(['dpkg-deb', option, str(path)])
        import io
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:') as tar:
            entries = tar.getmembers()
            if control:
                if {str(PurePosixPath(e.name)) for e in entries} != {'.', 'control'}:
                    raise ValueError('Unexpected maintainer scripts/control files')
            else:
                if not any(str(PurePosixPath(e.name)) == '.' and e.isdir() for e in entries):
                    raise ValueError('Missing explicit root directory metadata')
                for e in entries:
                    check(e.name, e.mode, e.isdir(), e.isfile())
                    if (e.uid, e.gid) != (0, 0):
                        raise ValueError(f'Unexpected ownership: {e.name}')
    print('DEB paths, ownership, permissions and control entries verified.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('package', nargs='?')
    parser.add_argument('--stage')
    args = parser.parse_args()
    if args.stage: stage_check(args.stage)
    else: archive_check(args.package)
