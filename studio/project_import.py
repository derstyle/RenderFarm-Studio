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
AUDIO_EXT={'.wav','.mp3','.flac','.ogg','.m4a','.aac'}
VIDEO_EXT={'.mp4','.webm','.mov','.mkv','.avi'}
MEDIA_EXT={'image':IMAGE_EXT,'audio':AUDIO_EXT,'video':VIDEO_EXT}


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


def _project_manifest(parent):
    """Recognize root manifest or an unambiguous single outer project folder."""
    contents=parent/'files'
    if not contents.is_dir():return {},'.'
    names=('projekt_manifest.json','project_manifest.json','shots.json')
    candidates=[contents/name for name in names]
    if not any(p.is_file() for p in candidates):
        children=[p for p in contents.iterdir() if p.is_dir() and not p.is_symlink()]
        if len(children)==1:
            candidates=[children[0]/name for name in names]
    for source in candidates:
        if not source.is_file() or source.is_symlink() or source.stat().st_size>512*1024:continue
        try:
            manifest=json.loads(source.read_text(encoding='utf-8-sig'))
        except (ValueError,UnicodeError):continue
        if isinstance(manifest,dict):return manifest,source.parent.relative_to(contents).as_posix()
    return {},'.'


def _media_details(parent, doc):
    contents=parent/'files'
    media=doc.get('media')
    if not isinstance(media,dict):
        media={key:[] for key in MEDIA_EXT}
        for path in sorted(contents.rglob('*')):
            if not path.is_file() or path.is_symlink():continue
            suffix=path.suffix.lower()
            for key,exts in MEDIA_EXT.items():
                if suffix in exts and len(media[key])<250:media[key].append(path.relative_to(contents).as_posix());break
    manifest,prefix=_project_manifest(parent)
    raw=manifest.get('persona')
    persona=raw if isinstance(raw,str) else raw.get('name','') if isinstance(raw,dict) else ''
    return {'media':media,'persona_name':str(persona)[:120],
            'source_system':str(manifest.get('source_system') or manifest.get('source') or '')[:100]}


def _safe_shots_from_project(parent, include_blocked=False):
    doc=load_json(parent/'project.json',{})
    images=set(doc.get('images',[]))
    manifest,prefix=_project_manifest(parent)
    raw=manifest.get('shots')
    if not isinstance(raw,list):return []
    shots=[];seen=set()
    persona=manifest.get('persona')
    persona_rules=persona.get('identity_instructions','') if isinstance(persona,dict) else ''
    for index,item in enumerate(raw[:100]):
        if not isinstance(item,dict):continue
        sid=str(item.get('id') or f'SHOT_{index+1:02d}')[:55]
        if not re.fullmatch(r'[a-zA-Z0-9_-]{1,55}',sid) or sid in seen:continue
        seen.add(sid)
        title=str(item.get('name') or sid)[:110]
        kind=str(item.get('media_type') or item.get('output_type') or 'video').strip().lower()
        reason=''
        ref=item.get('reference') or item.get('image') or item.get('reference_image')
        if kind!='video':
            reason='Kein geprüfter Renderadapter für '+kind+'. Auftrag bleibt im Projekt erhalten.'
        elif not isinstance(ref,str):
            reason='Startbild fehlt.'
        else:
            if ref not in images and prefix!='.':ref=prefix+'/'+ref
            if ref not in images:reason='Startbild nicht im Paket gefunden.'
        try:duration=int(item.get('duration_seconds',item.get('duration',5)))
        except (ValueError,TypeError):duration=5
        if not reason and duration not in (2,3,5,10):reason='Videodauer muss 2, 3, 5 oder 10 Sekunden sein.'
        if reason:
            if include_blocked:shots.append({'id':sid,'title':title,'media_type':kind,'ready':False,'reason':reason})
            continue
        pieces=[]
        for key,label in [('action','Bewegung'),('prompt','Regie'),('camera','Kamera'),('start_state','Ausgangslage'),('end_state','Zielzustand'),('style','Look')]:
            v=item.get(key)
            if isinstance(v,str) and v.strip():pieces.append(label+': '+v.strip())
        if isinstance(persona_rules,str) and persona_rules.strip():pieces.insert(0,'Persona: '+persona_rules.strip()[:400])
        prompt='\n'.join(pieces)[:1200] or title
        shots.append({'id':sid,'title':title,'reference':ref,'prompt':prompt,'duration_s':duration,'media_type':'video','ready':True})
    return shots


def _enrich_project(parent, doc):
    result={**doc,**_media_details(parent,doc)}
    result['shots']=_safe_shots_from_project(parent)
    result['blocked_shots']=[x for x in _safe_shots_from_project(parent,True) if not x['ready']]
    return result

def project_result_metadata(root,project_id):
    """Small identity snapshot for search/archive; compatible with older imports."""
    if not safe_id(project_id):return {}
    parent=ensure(root)/'projects'/project_id
    if parent.is_symlink():return {}
    doc=load_json(parent/'project.json',{})
    if not isinstance(doc,dict) or doc.get('id')!=project_id:return {}
    manifest,_=_project_manifest(parent)
    raw=manifest.get('persona')
    persona=raw if isinstance(raw,str) else raw.get('name','') if isinstance(raw,dict) else ''
    return {'project_name':str(manifest.get('project_name') or manifest.get('name') or doc.get('name') or '')[:120],
            'persona_name':str(persona or '')[:120],
            'source_system':str(manifest.get('source_system') or manifest.get('source') or '')[:100]}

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
    if requested is None:
        parent=ensure(root)/'projects'/project_id
        if any(not x['ready'] for x in _safe_shots_from_project(parent,True)):
            raise ValueError('Projekt enthält blockierte Aufträge. Bitte freigegebene Video-Shots einzeln auswählen.')
    if not shots:raise ValueError('Kein kompatibles Shot-Manifest in diesem Projekt-ZIP. Bilder koennen einzeln verwendet werden.')
    if requested is not None:
        if not isinstance(requested,list) or len(requested)>100:raise ValueError('Shot-Auswahl ungueltig')
        keys=set(requested)
        if len(keys)!=len(requested) or not keys.issubset({s['id'] for s in shots}):raise ValueError('Unbekannte Shot-ID')
        shots=[s for s in shots if s['id'] in keys]
    existing={(j.get('project_id'),j.get('shot_id')):j for j in list_jobs(root,limit=1000)}
    created=[];skipped=[];errors=[]
    labels=project_result_metadata(root,project_id)
    for shot in shots:
        key=(project_id,shot['id'])
        if key in existing:
            skipped.append({'shot':shot['id'],'job':existing[key]['id']});continue
        try:
            staged=stage_image(root,project_id,shot['reference'])
            try:
                job=create_job(root,shot['title'],shot['prompt'],station=worker,kind='comfy_video',
                    filename=staged['filename'],asset_id=staged['asset_id'],profile=profile,duration=shot['duration_s'],
                    project_id=project_id,shot_id=shot['id'],aspect_ratio=aspect_ratio,render_quality=render_quality,**labels)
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
        if existing:return {**_enrich_project(base/existing['id'],existing),'already_exists':True}
        safe_name=Path(filename).name[:120]
        metadata={'id':project_id,'contents_fingerprint':fingerprint,'name':safe_name.rsplit('.',1)[0] or 'Projekt',
                  'source':safe_name,'imported':datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
                  'files':len(entries),'bytes':total,
                  'images':[str(rel) for _,rel in entries if rel.suffix.lower() in IMAGE_EXT][:250],
                  'note':'Dateien nur gespeichert, niemals ausgefuehrt; keine Jobs automatisch gestartet.'}
        metadata['media']={k:[str(rel) for _,rel in entries if rel.suffix.lower() in exts][:250] for k,exts in MEDIA_EXT.items()}
        atomic_json(stage/'project.json',metadata)
        stage.rename(final)
        return _enrich_project(final,metadata)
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
            data.append(_enrich_project(path,x))
    return data


def project_media_path(root,project_id,filename):
    if not safe_id(project_id):raise ValueError('Projekt-ID ungültig')
    parent=ensure(root)/'projects'/project_id
    doc=load_json(parent/'project.json',{})
    if not isinstance(doc,dict) or doc.get('id')!=project_id:raise ValueError('Projekt nicht vorhanden')
    path=_safe_relative(filename)
    if path.suffix.lower() not in set().union(*MEDIA_EXT.values()):raise ValueError('Nur Medien können heruntergeladen werden')
    src=parent/'files'/str(path)
    if not src.is_file() or src.is_symlink() or not src.resolve().is_relative_to((parent/'files').resolve()):
        raise ValueError('Mediendatei fehlt oder ist unsicher')
    return src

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
        return _enrich_project(base/project_id,metadata)
    finally:
        if stage.exists():shutil.rmtree(stage)

