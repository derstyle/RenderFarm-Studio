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


# Automatic installation is limited to official, published, exact GitHub release assets.
# NAS announcement and its digest alone are not authorization to execute a package.
OFFICIAL_REPO='derstyle/RenderFarm-Studio'

def numeric_version(value):
    match=re.fullmatch(r'(\d+)\.(\d+)\.(\d+)(?:-unified)?',str(value))
    if not match:raise ValueError('Ungueltige Updateversion')
    return tuple(map(int,match.groups()))

def official_digest(version):
    import json,urllib.request
    if not re.fullmatch(r'\d+\.\d+\.\d+',version):raise ValueError('Nur offizielle Versionsnummern erlaubt')
    # Fixed origin and repository; no URL from NAS metadata.
    url=f'https://api.github.com/repos/{OFFICIAL_REPO}/releases/tags/v{version}-test'
    req=urllib.request.Request(url,headers={'Accept':'application/vnd.github+json','User-Agent':'RenderFarm-Studio-Update'})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=12) as response:
            data=json.loads(response.read(2*1024*1024))
    except (OSError,ValueError,TypeError) as e:
        raise ValueError('Offizielles Release nicht abrufbar. Nur manuelles Update moeglich.') from e
    if not isinstance(data,dict) or data.get('draft') is not False or data.get('tag_name')!=f'v{version}-test':
        raise ValueError('Offizielles Release nicht verifiziert')
    name=f'RenderFarm-Studio-{version}-Windows-TEST.zip'
    assets=[a for a in data.get('assets',[]) if isinstance(a,dict) and a.get('name')==name and a.get('state')=='uploaded']
    if len(assets)!=1:raise ValueError('Offizielles Windows-Releasepaket fehlt')
    digest=assets[0].get('digest','')
    if not isinstance(digest,str) or not re.fullmatch(r'sha256:[a-f0-9]{64}',digest):raise ValueError('Offizielle Paketpruefsumme fehlt')
    size=assets[0].get('size')
    if type(size) is not int or not 0<size<=MAX_ZIP:raise ValueError('Offizielle Paketgroesse ungueltig')
    return digest[7:],size

def extract_verified_zip(source,target,version):
    import stat
    from pathlib import PurePosixPath
    prefix=f'RenderFarm-Studio-{version}'
    target=Path(target)
    with ZipFile(source) as z:
        items=z.infolist()
        if len(items)>6000 or sum(i.file_size for i in items)>512*1024*1024:raise ValueError('Updatearchiv zu gross')
        seen=set()
        for i in items:
            raw=i.filename;parts=PurePosixPath(raw).parts
            if not parts or parts[0]!=prefix or '\\' in raw or any(x in ('.','..') or ':' in x or x.endswith(('.', ' ')) for x in raw.rstrip('/').split('/')) or raw.startswith('/') or stat.S_ISLNK(i.external_attr>>16):
                raise ValueError('Ungueltiger Archivpfad')
            key=raw.rstrip('/').casefold()
            if key in seen:raise ValueError('Doppelter Archivpfad')
            seen.add(key)
            dst=target.joinpath(*parts)
            if not dst.resolve().is_relative_to(target.resolve()):raise ValueError('Ungueltiger Archivpfad')
            if i.is_dir():dst.mkdir(parents=True,exist_ok=True)
            else:
                dst.parent.mkdir(parents=True,exist_ok=True)
                with z.open(i) as src,dst.open('xb') as out:shutil.copyfileobj(src,out)
    folder=target/prefix
    for name in ('app.py','install.py','service_manager.py','INSTALL_WINDOWS.cmd','launcher.pyw'):
        if not (folder/name).is_file():raise ValueError('Updatepaket unvollstaendig')
    return folder

def stage_verified_update(root,version,digest,installed):
    import tempfile
    if numeric_version(version)<=numeric_version(installed):raise ValueError('Update muss neuer als installierte Version sein')
    if not isinstance(digest,str) or not re.fullmatch(r'[a-f0-9]{64}',digest):raise ValueError('Ungueltige Pruefsumme')
    path,info=download_path(root)
    if info.get('version')!=version or info.get('sha256')!=digest:raise ValueError('Updateangebot hat sich geaendert. Bitte neu pruefen.')
    expected,size=official_digest(version)
    if expected!=digest or size!=info.get('size'):raise ValueError('NAS-Paket entspricht nicht dem offiziellen GitHub-Release. Automatische Installation gesperrt.')
    temp=Path(tempfile.mkdtemp(prefix='rf-verified-update-'))
    try:
        local=temp/'package.zip';h=hashlib.sha256();count=0
        with path.open('rb') as src,local.open('xb') as dst:
            for chunk in iter(lambda:src.read(1024**2),b''):
                count+=len(chunk)
                if count>size:raise ValueError('Paketgroesse geaendert')
                h.update(chunk);dst.write(chunk)
        if count!=size or h.hexdigest()!=expected:raise ValueError('Paket wurde veraendert')
        return extract_verified_zip(local,temp,version)
    except Exception:
        shutil.rmtree(temp,ignore_errors=True)
        raise


def official_release_notice(releases,installed):
    """Choose newest published Windows test release with an exact asset digest."""
    found=[]
    if not isinstance(releases,list):raise ValueError('Release-Liste ungueltig')
    for release in releases:
        if not isinstance(release,dict) or release.get('draft') is not False:continue
        tag=release.get('tag_name','')
        match=re.fullmatch(r'v(\d+\.\d+\.\d+)-test',tag) if isinstance(tag,str) else None
        if not match:continue
        version=match.group(1)
        if numeric_version(version)<=numeric_version(installed):continue
        name=f'RenderFarm-Studio-{version}-Windows-TEST.zip'
        assets=release.get('assets',[])
        if not isinstance(assets,list):continue
        matches=[a for a in assets if isinstance(a,dict) and a.get('name')==name and a.get('state')=='uploaded']
        if len(matches)!=1:continue
        a=matches[0];digest=a.get('digest');size=a.get('size')
        if not isinstance(digest,str) or not re.fullmatch(r'sha256:[a-f0-9]{64}',digest) or type(size) is not int or not 0<size<=MAX_ZIP:continue
        found.append({'version':version,'sha256':digest[7:],'size':size,'source':'github','notes':'Offizielles GitHub-Testrelease · Windows'})
    return max(found,key=lambda n:numeric_version(n['version'])) if found else None

def check_official_update(installed):
    import json,urllib.request
    req=urllib.request.Request(f'https://api.github.com/repos/{OFFICIAL_REPO}/releases?per_page=100',headers={'Accept':'application/vnd.github+json','User-Agent':'RenderFarm-Studio-Update'})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs):return None
    try:
        with urllib.request.build_opener(NoRedirect()).open(req,timeout=5) as response:
            data=json.loads(response.read(4*1024*1024))
        return {'notice':official_release_notice(data,installed),'latest':official_release_notice(data,'0.0.0'),'status':'checked'}
    except (OSError,ValueError,TypeError):
        return {'notice':None,'status':'unavailable'}

def official_download_url(version):
    if not isinstance(version,str) or not re.fullmatch(r'\d+\.\d+\.\d+',version):raise ValueError('Ungueltige Updateversion')
    return f'https://github.com/{OFFICIAL_REPO}/releases/download/v{version}-test/RenderFarm-Studio-{version}-Windows-TEST.zip'

def stage_official_update(version,digest,installed):
    import tempfile,urllib.request
    from urllib.parse import urlsplit
    if numeric_version(version)<=numeric_version(installed):raise ValueError('Update muss neuer als installierte Version sein')
    expected,size=official_digest(version)
    if expected!=digest:raise ValueError('Offizielles Update hat sich geaendert. Bitte erneut pruefen.')
    class AssetRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,req,fp,code,msg,headers,newurl):
            url=urlsplit(newurl)
            if url.scheme!='https' or url.username or url.password or url.port not in (None,443) or url.hostname not in ('github.com','release-assets.githubusercontent.com','objects.githubusercontent.com'):
                raise ValueError('Nicht erlaubtes Downloadziel')
            return super().redirect_request(req,fp,code,msg,headers,newurl)
    temp=Path(tempfile.mkdtemp(prefix='rf-official-update-'))
    try:
        local=temp/'package.zip';h=hashlib.sha256();count=0
        request=urllib.request.Request(official_download_url(version),headers={'User-Agent':'RenderFarm-Studio-Update'})
        with urllib.request.build_opener(AssetRedirect()).open(request,timeout=20) as src,local.open('xb') as dst:
            for chunk in iter(lambda:src.read(1024**2),b''):
                count+=len(chunk)
                if count>size:raise ValueError('Offizielle Paketgroesse stimmt nicht')
                h.update(chunk);dst.write(chunk)
        if count!=size or h.hexdigest()!=expected:raise ValueError('Offizielle Paketpruefsumme stimmt nicht')
        return extract_verified_zip(local,temp,version)
    except Exception:
        shutil.rmtree(temp,ignore_errors=True)
        raise

