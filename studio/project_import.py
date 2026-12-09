"""Inert ZIP project import. Never executes, imports as Python modules, or opens embedded scripts."""
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, BadZipFile
import json,os,shutil,uuid,datetime,re,stat,hashlib
from farm_core import ensure,load_json,atomic_json,safe_id,create_job,list_jobs

MAX_ZIP=256*1024**2
MAX_TOTAL=1024**3
MAX_FILES=1200
MAX_SINGLE=512*1024**2
IMAGE_EXT={'.png','.jpg','.jpeg','.webp'}


def _safe_relative(name):
    if not isinstance(name,str) or '\\' in name or '\x00' in name or ':' in name or name.startswith('/'):
        raise ValueError('Unsicherer Archivpfad')
    path=PurePosixPath(name)
    if not path.parts or any(p in ('..','.') or p.startswith('~') for p in path.parts):
        raise ValueError('Archiv enthält einen unsicheren Pfad')
    if len(name)>400 or len(path.parts)>14:raise ValueError('Projektpfad zu tief oder lang')
    return path


def _files_fingerprint(folder, entries):
    h=hashlib.sha256()
    for path in sorted(entries):
        file=folder/path
        if not file.is_file() or file.is_symlink():raise ValueError('Projektinhalt unvollstaendig')
        h.update(path.encode('utf-8'));h.update(b'\0')
        with file.open('rb') as stream:
            while chunk:=stream.read(1024*1024):h.update(chunk)
        h.update(b'\0')
    return h.hexdigest()


def _project_from_fingerprint(base, fingerprint, file_count, size):
    for path in base.iterdir():
        if not path.is_dir() or not safe_id(path.name):continue
        meta=load_json(path/'project.json',{})
        if not isinstance(meta,dict) or meta.get('id')!=path.name:continue
        if meta.get('files')!=file_count or meta.get('bytes')!=size:continue
        if meta.get('contents_fingerprint')==fingerprint:return meta
        if meta.get('contents_fingerprint'):continue
        # Legacy 0.8.5 projects lacked content hashes. Reconstruct from the
        # original project files, without changing/moving them.
        contents=path/'files'
        entries=[str(f.relative_to(contents)).replace('\\','/') for f in contents.rglob('*') if f.is_file()]
        if len(entries)!=file_count:continue
        try:
            if _files_fingerprint(contents,entries)==fingerprint:return meta
        except (OSError,ValueError):continue
    return None


def _safe_shots_from_project(parent):
    doc=load_json(parent/'project.json',{})
    images=set(doc.get('images',[]))
    # Only known descriptive JSON files are parsed. Never import/execute ZIP scripts.
    for relative in ('projekt_manifest.json','project_manifest.json','shots.json'):
        source=parent/'files'/relative
        if not source.is_file() or source.stat().st_size>512*1024:continue
        try:manifest=json.loads(source.read_text(encoding='utf-8'))
        except (ValueError,UnicodeError):continue
        raw=manifest.get('shots') if isinstance(manifest,dict) else None
        if not isinstance(raw,list):continue
        shots=[];seen=set()
        for index, item in enumerate(raw[:100]):
            if not isinstance(item,dict):continue
            ref=item.get('reference') or item.get('image') or item.get('reference_image')
            if not isinstance(ref,str) or ref not in images:continue
            try:duration=int(item.get('duration_seconds',item.get('duration',5)))
            except (ValueError,TypeError):duration=5
            if duration not in (2,3,5,10):continue
            sid=str(item.get('id') or f'SHOT_{index+1:02d}')[:55]
            if not re.fullmatch(r'[a-zA-Z0-9_-]{1,55}',sid) or sid in seen:continue
            seen.add(sid)
            title=str(item.get('name') or sid)[:110]
            pieces=[]
            for key,label in [('action','Bewegung'),('prompt','Regie'),('camera','Kamera'),('start_state','Ausgangslage'),('end_state','Zielzustand'),('style','Look')]:
                v=item.get(key)
                if isinstance(v,str) and v.strip():pieces.append(label+': '+v.strip())
            prompt='\n'.join(pieces)[:1200] or title
            shots.append({'id':sid,'title':title,'reference':ref,'prompt':prompt,'duration_s':duration})
        return shots
    return []


def project_shots(root,project_id):
    if not safe_id(project_id):raise ValueError('Projekt-ID ungueltig')
    parent=ensure(root)/'projects'/project_id
    doc=load_json(parent/'project.json',{})
    if not isinstance(doc,dict) or doc.get('id')!=project_id:raise ValueError('Projekt nicht vorhanden')
    return _safe_shots_from_project(parent)


def submit_project_shots(root,project_id,requested=None,worker='auto',profile='wan22_5b',aspect_ratio='16:9',render_quality='balanced'):
    """Queue reviewed shot instructions from a known project, no script execution."""
    if profile!='wan22_5b':raise ValueError('Projekt-Batch vorerst nur mit Wan 2.2 5B')
    shots=project_shots(root,project_id)
    if not shots:raise ValueError('Kein kompatibles Shot-Manifest in diesem Projekt-ZIP. Bilder koennen einzeln verwendet werden.')
    if requested is not None:
        if not isinstance(requested,list) or len(requested)>100:raise ValueError('Shot-Auswahl ungueltig')
        keys=set(requested)
        if len(keys)!=len(requested) or not keys.issubset({s['id'] for s in shots}):raise ValueError('Unbekannte Shot-ID')
        shots=[s for s in shots if s['id'] in keys]
    existing={(j.get('project_id'),j.get('shot_id')):j for j in list_jobs(root,limit=1000)}
    created=[];skipped=[];errors=[]
    for shot in shots:
        key=(project_id,shot['id'])
        if key in existing:
            skipped.append({'shot':shot['id'],'job':existing[key]['id']});continue
        try:
            staged=stage_image(root,project_id,shot['reference'])
            try:
                job=create_job(root,shot['title'],shot['prompt'],station=worker,kind='comfy_video',
                    filename=staged['filename'],asset_id=staged['asset_id'],profile=profile,duration=shot['duration_s'],
                    project_id=project_id,shot_id=shot['id'],aspect_ratio=aspect_ratio,render_quality=render_quality)
            except Exception:
                stage=ensure(root)/'assets'/staged['asset_id']
                if stage.exists():shutil.rmtree(stage)
                raise
            created.append({'shot':shot['id'],'job':job['id']});existing[key]=job
        except (OSError,ValueError) as exc:
            errors.append({'shot':shot['id'],'reason':str(exc)[:200]})
            # Do not queue later shots in an unexpectedly unwritable NAS.
            break
    return {'created':created,'skipped':skipped,'errors':errors,'total':len(shots)}


def import_project(root,zip_path,filename='project.zip'):
    zip_path=Path(zip_path)
    if not zip_path.is_file() or zip_path.stat().st_size>MAX_ZIP:raise ValueError('Projekt-ZIP zu gross (max. 256 MiB)')
    base=ensure(root)/'projects';base.mkdir(exist_ok=True)
    project_id=uuid.uuid4().hex
    stage=base/('.import-'+project_id)
    stage.mkdir()
    final=base/project_id
    seen=set()
    total=0
    entries=[]
    try:
        try:z=ZipFile(zip_path)
        except BadZipFile:raise ValueError('Kein gültiges ZIP-Projektpaket')
        with z:
            items=z.infolist()
            if len(items)>MAX_FILES:raise ValueError('Maximal 1200 Eintraege je Projekt')
            for item in items:
                rel=_safe_relative(item.filename)
                key=str(rel).casefold()
                if key in seen:raise ValueError('Doppelte Dateinamen (Gross/Kleinschreibung) im ZIP')
                seen.add(key)
                kind=(item.external_attr>>16)&0o170000
                if kind==stat.S_IFLNK:raise ValueError('Symbolische Links im Projekt-ZIP nicht erlaubt')
                if item.flag_bits&1:raise ValueError('Verschluesseltes ZIP wird nicht akzeptiert')
                if item.is_dir():continue
                if item.file_size>MAX_SINGLE:raise ValueError('Einzeldatei zu gross (max. 512 MiB)')
                total+=item.file_size
                if total>MAX_TOTAL:raise ValueError('Projekt entpackt zu gross (max. 1 GiB)')
                if item.file_size>max(20*1024**2,item.compress_size*500):
                    raise ValueError('Verdaechtig hohe Kompressionsrate')
                entries.append((item,rel))
            if not entries:raise ValueError('ZIP enthaelt keine Dateien')
            for item,rel in entries:
                dest=stage/'files'/str(rel)
                dest.parent.mkdir(parents=True,exist_ok=True)
                with z.open(item) as src,dest.open('xb') as out:
                    shutil.copyfileobj(src,out,length=1024**2)
                if dest.stat().st_size!=item.file_size:raise ValueError('Projektdatei unvollstaendig')
        contents=[str(rel) for _,rel in entries]
        fingerprint=_files_fingerprint(stage/'files',contents)
        existing=_project_from_fingerprint(base,fingerprint,len(entries),total)
        if existing:return {**existing,'already_exists':True}
        safe_name=Path(filename).name[:120]
        metadata={'id':project_id,'contents_fingerprint':fingerprint,'name':safe_name.rsplit('.',1)[0] or 'Projekt',
                  'source':safe_name,'imported':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
                  'files':len(entries),'bytes':total,
                  'images':[str(rel) for _,rel in entries if rel.suffix.lower() in IMAGE_EXT][:250],
                  'note':'Dateien nur gespeichert, niemals ausgefuehrt; keine Jobs automatisch gestartet.'}
        atomic_json(stage/'project.json',metadata)
        stage.rename(final)
        metadata['shots']=_safe_shots_from_project(final)
        return metadata
    finally:
        if stage.exists():shutil.rmtree(stage)


def list_projects(root,limit=30):
    if not root:return []
    try:folder=ensure(root)/'projects'
    except (ValueError,OSError):return []
    if not folder.is_dir():return []
    data=[]
    for path in sorted(folder.iterdir(),key=lambda f:f.stat().st_mtime,reverse=True):
        if len(data)>=limit:break
        if not path.is_dir() or not safe_id(path.name):continue
        x=load_json(path/'project.json',{})
        if isinstance(x,dict) and x.get('id')==path.name:
            x['shots']=_safe_shots_from_project(path)
            data.append(x)
    return data


def stage_image(root,project_id,filename):
    if not safe_id(project_id):raise ValueError('Projekt-ID ungueltig')
    parent=ensure(root)/'projects'/project_id
    doc=load_json(parent/'project.json',{})
    if not isinstance(doc,dict) or doc.get('id')!=project_id:raise ValueError('Projekt nicht vorhanden')
    path=_safe_relative(filename)
    if str(path) not in doc.get('images',[]):raise ValueError('Referenzbild nicht im Projektkatalog')
    src=(parent/'files'/str(path)).resolve()
    if not src.is_relative_to((parent/'files').resolve()) or not src.is_file():raise ValueError('Referenzbild fehlt')
    ext=path.suffix.lower()
    if ext not in IMAGE_EXT or src.stat().st_size>30*1024**2:raise ValueError('Referenzbildformat oder Dateigroesse unzulaessig')
    with src.open('rb') as f:prefix=f.read(12)
    valid={'.png':prefix[:8]==b'\x89PNG\r\n\x1a\n','.jpg':prefix[:3]==b'\xff\xd8\xff','.jpeg':prefix[:3]==b'\xff\xd8\xff','.webp':prefix[:4]==b'RIFF' and prefix[8:12]==b'WEBP'}
    if not valid[ext]:raise ValueError('Referenzbild stimmt nicht mit Dateiformat ueberein')
    token=uuid.uuid4().hex;target=ensure(root)/'assets'/token
    target.mkdir(parents=True,exist_ok=False)
    dest=target/('reference'+ext)
    shutil.copyfile(src,dest)
    return {'asset_id':token,'filename':dest.name,'project_id':project_id,'image':str(path)}


def delete_project(root,project_id):
    """Remove a stored imported ZIP project, not its submitted jobs."""
    if not safe_id(project_id):raise ValueError('Projekt-ID ungueltig')
    folder=ensure(root)/'projects'/project_id
    doc=load_json(folder/'project.json',{}) or {}
    if doc.get('id')!=project_id or folder.is_symlink():raise ValueError('Projekt nicht vorhanden oder unsicher')
    active=[j for j in list_jobs(root,limit=1000) if j.get('project_id')==project_id and
            (j.get('status') or {}).get('state',j.get('state','PENDING')) not in ('DONE','ERROR','CANCELLED')]
    if active:raise ValueError('Projekt hat noch offene/laufende Jobs. Diese zuerst abschliessen oder stornieren.')
    if not folder.resolve().is_relative_to((ensure(root)/'projects').resolve()):raise ValueError('Projektpfad unsicher')
    from farm_core import _try_remove
    for child in folder.iterdir():
        if child.name=='project.json':continue
        _try_remove(child,folder=child.is_dir() and not child.is_symlink())
    _try_remove(folder/'project.json')
    folder.rmdir()
    return {'ok':True,'note':'Importiertes Projektarchiv geloescht. Bereits erzeugte Jobs und Modelle bleiben unveraendert.'}


def import_frame_sequence(root,frames,title='Bildsequenz'):
    """Save pre-uploaded images as inert ordered storyboard; NOT a video adapter."""
    if not isinstance(frames,list) or not 2<=len(frames)<=24:
        raise ValueError('Bildsequenz benötigt 2 bis 24 Frames')
    base=ensure(root)/'projects'
    base.mkdir(exist_ok=True)
    project_id=uuid.uuid4().hex
    stage=base/('.import-'+project_id)
    stage.mkdir()
    refs=[];total=0
    try:
        for i,frame in enumerate(frames,1):
            if not isinstance(frame,dict):raise ValueError('Frame-Format ungültig')
            asset_id=frame.get('asset_id')
            fname=frame.get('filename')
            if not safe_id(asset_id) or fname not in ('reference.png','reference.jpeg','reference.jpg','reference.webp'):
                raise ValueError('Frame-Referenz ungültig')
            src=ensure(root)/'assets'/asset_id/fname
            if not src.is_file() or src.is_symlink():raise ValueError('Frame fehlt in der Farm')
            total+=src.stat().st_size
            if total>200*1024**2:raise ValueError('Bildserie zu groß (max. 200 MiB)')
            name=f'frames/frame_{i:03d}'+src.suffix
            dst=stage/'files'/name
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,dst)
            refs.append(name)
        # The sequence manifest is descriptive and cannot be misread as
        # an executable project batch by the legacy shot importer.
        sequence={'version':1,'type':'ordered_storyboard','note':'Nur Bildfolge. Kein automatischer Motion- oder Interpolations-Workflow.',
                  'frame_count':len(refs),'frames':refs}
        (stage/'files'/'sequence.json').write_text(json.dumps(sequence,ensure_ascii=False,indent=2),encoding='utf-8')
        metadata={'id':project_id,'name':str(title).strip()[:110] or 'Bildsequenz',
                  'source':'Lokale Bildserie','imported':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
                  'files':len(refs)+1,'bytes':total,'images':refs,'shots':[],
                  'note':'Storyboard / Daumenkino. Für das Rendern aller Keyframes fehlt noch ein Adapter.'}
        atomic_json(stage/'project.json',metadata)
        stage.rename(base/project_id)
        # The uploaded staging images are already stored in this new project.
        # Remove only the exact staging IDs used by this successful import;
        # otherwise a storyboard consumes twice the NAS capacity.
        # A failed import never deletes the user's uploaded images.
        for frame in frames:
            asset_id=frame['asset_id']
            staged=ensure(root)/'assets'/asset_id
            if staged.is_dir() and not staged.is_symlink() and staged.resolve().is_relative_to((ensure(root)/'assets').resolve()):
                try:shutil.rmtree(staged)
                except OSError:pass  # A NAS lock is harmless; project is safely saved.
        return metadata
    finally:
        if stage.exists():shutil.rmtree(stage)
