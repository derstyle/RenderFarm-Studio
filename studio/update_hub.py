"""Farm-wide *notifications* for manual, consent-based upgrades. Never executes NAS code."""
from pathlib import Path
from zipfile import ZipFile,BadZipFile
import hashlib,shutil,uuid,re,os
from farm_core import ensure,load_json,atomic_json,utc
from project_import import MAX_ZIP
VERSION_RE=re.compile(r'^\d+\.\d+\.\d+(?:[-.][A-Za-z0-9]+)?$')

def _updates(root):
    path=ensure(root)/'updates';path.mkdir(exist_ok=True)
    return path

def announce(root,source,version,notes=''):
    if not VERSION_RE.fullmatch(version):raise ValueError('Version ungültig')
    source=Path(source)
    if not source.is_file() or source.stat().st_size>MAX_ZIP:raise ValueError('Updatepaket ist zu gross (256 MiB)')
    try:
        with ZipFile(source) as z:
            names=z.namelist()
            if not any(x.endswith('/app.py') for x in names) or not any(x.endswith('/INSTALL_WINDOWS.cmd') for x in names):
                raise ValueError('ZIP ist kein vollständiges RenderFarm-Paket')
    except BadZipFile:raise ValueError('Kein gültiges ZIP')
    h=hashlib.sha256()
    with source.open('rb') as f:
        for chunk in iter(lambda:f.read(1024**2),b''):h.update(chunk)
    digest=h.hexdigest();updates=_updates(root)
    dest=updates/('renderfarm_'+version+'_'+digest[:12]+'.zip')
    if not dest.exists():
        tmp=updates/(dest.name+'.'+uuid.uuid4().hex+'.tmp')
        try:
            shutil.copyfile(source,tmp)
            with tmp.open('rb') as f:
                hh=hashlib.sha256()
                for chunk in iter(lambda:f.read(1024**2),b''):hh.update(chunk)
            if hh.hexdigest()!=digest:raise ValueError('Update-Kopie beschädigt')
            os.replace(tmp,dest)
        finally:tmp.unlink(missing_ok=True)
    meta={'version':version,'filename':dest.name,'sha256':digest,'size':dest.stat().st_size,
          'notes':str(notes)[:500],'created':utc(),'mode':'manual-consent',
          'warning':'NAS-Ordner ist nicht kryptografisch authentifiziert. Paket nur aus vertrauter, offiziell verifizierter Quelle installieren.'}
    atomic_json(updates/'current.json',meta)
    return meta

def current(root):
    if not root:return None
    try:folder=_updates(root)
    except (ValueError,OSError):return None
    data=load_json(folder/'current.json',None)
    if not isinstance(data,dict):return None
    p=folder/str(data.get('filename',''))
    if not p.is_file() or p.name!=data.get('filename') or not p.name.endswith('.zip'):return None
    return data

def download_path(root):
    info=current(root)
    if not info:raise ValueError('Kein Update angekündigt')
    path=_updates(root)/info['filename']
    # Verify again because another participant may modify NAS files.
    hh=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024**2),b''):hh.update(chunk)
    if hh.hexdigest()!=info['sha256']:raise ValueError('Updatepaket stimmt nicht mit der Ankuendigung ueberein')
    return path,info
