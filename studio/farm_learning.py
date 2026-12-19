"""Project-isolated human review and dataset preparation; no trainer or GPU jobs."""
from pathlib import Path
import hashlib
from farm_core import root_path, safe_id, atomic_json, load_json, utc, name_slug
from result_library import result_job, owned_result_path, labels

CRITERIA=('motif','motion','direction','artifacts')
UNASSIGNED='_unassigned'

def _safe(base, *parts):
    p=base
    for part in parts:
        p=p/part
        if p.is_symlink():raise ValueError('Unsicherer Lernjournal-/Referenzpfad')
    return p

def _bucket(job):
    return job['project_id'] if safe_id(job.get('project_id')) else UNASSIGNED

def _record(root,job):
    return _safe(root,'learning',_bucket(job),job['id']+'.json')

def _ratings(value):
    if not isinstance(value,dict) or set(value)!=set(CRITERIA) or any(type(v)!=int or not 0<=v<=5 for v in value.values()):
        raise ValueError('Vier Bewertungen von 0 bis 5 erforderlich.')
    return value

def _approved(record):
    try:return record.get('approved') is True and min(_ratings(record.get('ratings')).values())>=4
    except (ValueError,TypeError,AttributeError):return False

def _read(path):
    if not path.exists():return {}
    d=load_json(path)
    if not isinstance(d,dict):raise ValueError('Lernjournal momentan nicht lesbar.')
    return d

def _video(shared,jid):
    root,job,state=result_job(shared,jid)
    if job['kind']!='comfy_video':raise ValueError('Qualitätsprüfung ist nur für fertige Videos verfügbar.')
    return root,job,owned_result_path(root,job,state)

def _source(root,job,video):
    if _bucket(job)==UNASSIGNED:raise ValueError('Für Trainingsauswahl ist ein zugeordnetes Projekt erforderlich.')
    if video.suffix.lower() not in ('.mp4','.webm'):raise ValueError('Trainingsauswahl unterstützt MP4 und WebM.')
    name=job.get('filename')
    if name not in ('reference.png','reference.jpeg','reference.jpg','reference.webp'):raise ValueError('Keine geeignete Bildreferenz.')
    p=_safe(root,'assets',job['id'],name)
    if not p.is_file() or not p.stat().st_size:raise ValueError('Bildreferenz fehlt.')
    if not str(job.get('prompt') or '').strip() or not job.get('profile'):raise ValueError('Regie oder Workflow-Profil fehlt.')
    return p

def _sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()

def _view(root,job,video,record):
    try:_source(root,job,video);eligible=True;reason=''
    except (OSError,ValueError) as e:eligible=False;reason=str(e)
    return {'ratings':record.get('ratings',{k:0 for k in CRITERIA}),
            'notes':record.get('notes',''),'correction':record.get('correction',''),
            'approved':_approved(record),'reviewer':record.get('reviewer',''),
            'updated':record.get('updated',''),'revision':record.get('revision',''),
            'eligible':eligible,'reason':reason}

def review_get(shared,jid):
    root,job,video=_video(shared,jid)
    return _view(root,job,video,_read(_record(root,job)))

def review_save(shared,jid,ratings,notes,correction,approved,reviewer,revision):
    ratings=_ratings(ratings)
    if not isinstance(notes,str) or not isinstance(correction,str) or max(len(notes),len(correction))>1200 or type(approved)!=bool or not isinstance(revision,str):
        raise ValueError('Ungültige Bewertung oder Notiz (max. 1200 Zeichen je Feld).')
    root,job,video=_video(shared,jid);path=_record(root,job)
    if approved and min(ratings.values())<4:raise ValueError('Für die Auswahl müssen alle vier Kriterien mindestens 4/5 erreichen.')
    path.parent.mkdir(parents=True,exist_ok=True)
    # Cooperative cross-station lock; fail explicitly, never overwrite a stale review.
    lock=_safe(path.parent,job['id']+'.lock')
    try:lock.mkdir()
    except FileExistsError:raise ValueError('Bewertung wird bereits gespeichert. Bitte erneut laden.')
    try:
        old=_read(path)
        if old.get('revision','')!=revision:raise ValueError('Bewertung wurde auf einer anderen Station geändert. Bitte neu öffnen.')
        hashes={}
        if approved:
            source=_source(root,job,video)
            hashes={'reference_sha256':_sha(source),'video_sha256':_sha(video)}
        import uuid
        record={'schema':1,'job_id':jid,'project_id':_bucket(job),**labels(shared,job),
                'profile':job.get('profile'),'title':job.get('title'),'ratings':ratings,
                'notes':notes.strip(),'correction':correction.strip(),'approved':approved,
                'reviewer':str(reviewer or 'Farm-Mitglied')[:120],'updated':utc(),'revision':uuid.uuid4().hex,**hashes}
        atomic_json(path,record)
        return _view(root,job,video,record)
    finally:lock.rmdir()

def review_label(root,job):
    try:
        d=_read(_record(root,job))
        if _approved(d):return 'Trainingsauswahl'
        if any(_ratings(d.get('ratings')).values()) or d.get('notes') or d.get('correction'):return 'Bewertet'
    except (OSError,ValueError):pass
    return ''

def _records(folder):
    for p in sorted(folder.glob('*.json')):
        if not safe_id(p.stem) or p.is_symlink():continue
        d=_read(p)
        if d.get('job_id')==p.stem and d.get('project_id')==folder.name:yield d

def learning_projects(shared):
    if not shared:return []
    root=root_path(shared);base=_safe(root,'learning');rows=[]
    for folder in base.iterdir() if base.is_dir() else []:
        if not safe_id(folder.name) and folder.name!=UNASSIGNED:continue
        if folder.is_symlink() or not folder.is_dir():continue
        records=list(_records(folder))
        if not records:continue
        newest=max(records,key=lambda d:d.get('updated',''))
        rows.append({'id':folder.name,'name':newest.get('project_name') or ('Einzelaufträge' if folder.name==UNASSIGNED else 'Projekt '+folder.name[:12]),
                     'persona':newest.get('persona_name') or '','reviewed':len(records),'approved':sum(_approved(d) for d in records)})
    return sorted(rows,key=lambda d:(d['name'].casefold(),d['id']))

def dataset_manifest(shared,pid):
    if not safe_id(pid):raise ValueError('Bitte ein konkretes Projekt wählen.')
    root=root_path(shared);folder=_safe(root,'learning',pid)
    accepted=[];excluded=[]
    for d in _records(folder):
        if not _approved(d):continue
        try:
            actual_root,job,video=_video(shared,d['job_id'])
            if job.get('project_id')!=pid or job.get('profile')!=d.get('profile'):raise ValueError('Projekt oder Workflow stimmt nicht überein.')
            source=_source(actual_root,job,video)
            if _sha(source)!=d.get('reference_sha256') or _sha(video)!=d.get('video_sha256'):raise ValueError('Dateien seit Bewertung geändert. Erneut überprüfen.')
            accepted.append({'job_id':job['id'],'title':job.get('title'),'shot_id':job.get('shot_id'),'profile':job['profile'],
                 'reference':source.relative_to(root).as_posix(),'video':video.relative_to(root).as_posix(),
                 'reference_sha256':d['reference_sha256'],'video_sha256':d['video_sha256'],
                 'prompt':job['prompt'],'ratings':d['ratings'],'notes':d.get('notes',''),'correction':d.get('correction',''),
                 **labels(shared,job)})
        except (OSError,ValueError,KeyError) as e:excluded.append({'job_id':d['job_id'],'title':d.get('title'),'reason':str(e)[:180]})
    if not accepted:raise ValueError('Keine verwendbaren freigegebenen Clips. Fehlende/geänderte Dateien bitte erneut prüfen.')
    # Same reference always in the same split, also across workflow groups.
    refs=sorted({d['reference_sha256'] for d in accepted})
    validation=set(refs[:max(1,len(refs)//5)]) if len(refs)>1 else set()
    groups={}
    for d in accepted:
        d['split']='validation' if d['reference_sha256'] in validation else 'train'
        groups.setdefault(d['profile'],[]).append(d)
    name=accepted[0]['project_name'] or 'Projekt'
    return {'filename':name_slug(name,60,'Projekt')+'--'+pid[:12]+'__Trainingsmanifest.json',
            'manifest':{'schema':'renderfarm-dataset-manifest-v1','project_id':pid,'project_name':name,
                        'created':utc(),'path_base':root.name,'trainer_ready':False,
                        'note':'Nur Dateiverweise und manuelle Bewertungen; kein ausführbarer Trainingsauftrag. Workflow-Gruppen getrennt verwenden.',
                        'groups':[{'profile':profile,'examples':items,
                          'warning':'Trainings- und Validierungsbeispiele erforderlich; Datensatz noch nicht ausreichend.' if len({d['split'] for d in items})<2 else ''} for profile,items in sorted(groups.items())],
                        'accepted_count':len(accepted),'excluded':excluded}}
