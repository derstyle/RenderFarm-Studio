#!/usr/bin/env bash
set -euo pipefail
src=$(cd -- "$(dirname -- "$0")/../.." && pwd)
output=${1:-"$src/dist/RenderFarm_Studio_Linux_0.9.24_all.deb"}
mkdir -p "$(dirname "$output")"
stage=$(mktemp -d); trap 'rm -rf -- "$stage"' EXIT
mkdir -p "$stage/DEBIAN" "$stage/usr/bin" "$stage/usr/share/applications" "$stage/usr/share/icons/hicolor/256x256/apps" "$stage/usr/share/renderfarm-studio-unified"
python3 - "$src" "$stage/usr/share/renderfarm-studio-unified" <<'PY'
import sys, shutil
from pathlib import Path
src,dst=map(Path,sys.argv[1:]);sys.path.insert(0,str(src))
import install
for name in install.FILES:
    source=src/name;target=dst/name
    if source.is_dir():shutil.copytree(source,target,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    else:shutil.copy2(source,target)
for name in ['README.md','LICENSE','CHANGELOG_091.md','CHANGELOG_092.md','CHANGELOG_093.md']:shutil.copy2(src/name,dst/name)
PY
cat > "$stage/DEBIAN/control" <<'EOF'
Package: renderfarm-studio-unified
Version: 0.9.24
Section: graphics
Priority: optional
Architecture: all
Depends: python3 (>= 3.10)
Suggests: python3-tk, zenity
Maintainer: Dampfrad Labs
Description: RenderFarm Studio Unified 0.9.24 (Test-Alpha)
 Private RenderFarm, Sender, GPU-Worker und Wan 2.2 TI2V 5B Modellverwaltung.
 Ein gemeinsamer Farm-Ordner; externe Transfer-Ordner bleiben unberuehrt.
 ComfyUI, GPU-Treiber und Modellgewichte sind separate Voraussetzungen.
EOF
cat > "$stage/usr/bin/renderfarm-studio" <<'EOF'
#!/bin/sh
cd /usr/share/renderfarm-studio-unified || exit 1
exec /usr/bin/python3 /usr/share/renderfarm-studio-unified/launcher.pyw "$@"
EOF
cat > "$stage/usr/share/applications/renderfarm-studio.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=RenderFarm Studio
GenericName=Community GPU Render Farm
Comment=Dampfrad Labs - Videoauftraege und Renderstation
Exec=renderfarm-studio
Icon=renderfarm-studio
Terminal=false
Categories=Graphics;AudioVideo;
StartupNotify=true
EOF
cp "$src/web/assets/icon_256.png" "$stage/usr/share/icons/hicolor/256x256/apps/renderfarm-studio.png"
# mktemp creates a 0700 root; never encode that mode in a system package.
# Only staging contents are touched, never actual system directories.
find "$stage" -type d -exec chmod 00755 {} +
find "$stage" -type f -exec chmod 0644 {} +
chmod 0755 "$stage/usr/bin/renderfarm-studio"
python3 "$src/packaging/linux/validate_deb.py" --stage "$stage"
dpkg-deb --root-owner-group -Zxz --build "$stage" "$output"
if ! python3 "$src/packaging/linux/validate_deb.py" "$output"; then
    rm -f -- "$output"
    exit 1
fi


