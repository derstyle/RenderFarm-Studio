"""Build the same Farmcheck Python source into portable Windows and Linux test packages.

This is intentionally NOT the complete RenderFarm Studio installer.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
OUT=HERE/'out'
OUT.mkdir(exist_ok=True)
SRC=HERE/'src'/'farmcheck.pyw'
README=HERE/'README.txt'

def archive_zip(name, entries):
    target=OUT/name
    with ZipFile(target,'w',ZIP_DEFLATED) as z:
        for source, dest in entries:
            z.write(source,dest)
    return target

win=archive_zip('RenderFarm_Studio_FARMTEST_WINDOWS_0.1.0.zip',[(SRC,'FARM_CHECK_STARTEN.pyw'),(README,'LESEN.txt')])
print('Windows:',win)

if shutil.which('dpkg-deb'):
    with TemporaryDirectory(prefix='rf-farmcheck-') as temp:
        base=Path(temp)/'pkg'
        ctr=base/'DEBIAN'
        dest=base/'usr'/'share'/'renderfarm-studio-farmcheck'
        menu=base/'usr'/'share'/'applications'
        for d in [ctr,dest,menu]:d.mkdir(parents=True,exist_ok=True)
        (ctr/'control').write_text('Package: renderfarm-studio-farmcheck\nVersion: 0.1.0\nSection: utils\nPriority: optional\nArchitecture: all\nDepends: python3 (>= 3.10), python3-tk\nMaintainer: RenderFarm Studio <support@example.invalid>\nDescription: Temporary RenderFarm NAS and ComfyUI GUI test helper\n Safe additive tool. Does not modify existing Studio.\n')
        shutil.copyfile(SRC,dest/SRC.name)
        (menu/'renderfarm-studio-farmcheck.desktop').write_text('[Desktop Entry]\nVersion=1.0\nType=Application\nName=RenderFarm Studio – Farmcheck\nComment=NAS und ComfyUI prüfen\nExec=python3 /usr/share/renderfarm-studio-farmcheck/farmcheck.pyw\nIcon=network-workgroup\nTerminal=false\nCategories=Utility;\nStartupNotify=true\n')
        deb=OUT/'renderfarm-studio-farmcheck_0.1.0_all.deb'
        subprocess.run(['dpkg-deb','--build','--root-owner-group',str(base),str(deb)],check=True)
        linux=archive_zip('RenderFarm_Studio_FARMTEST_LINUX_0.1.0.zip',[(deb,deb.name),(README,'LESEN.txt')])
        combined=archive_zip('RenderFarm_Studio_FARMTEST_WIN_LINUX_0.1.0.zip',[(win,'windows/'+win.name),(linux,'linux/'+linux.name),(SRC,'source/farmcheck.pyw'),(README,'README.txt')])
        print('Linux:',linux,'Combined:',combined)
else:
    print('Linux .deb build requires dpkg-deb on a Debian-based machine.')

for f in sorted(OUT.iterdir()):
    if f.is_file():print(f.name,hashlib.sha256(f.read_bytes()).hexdigest())