"""Isolated, cooperative file queue. No commands from jobs are executed."""
from pathlib import Path
import datetime as dt, json, os, re, uuid, shutil, time, unicodedata
NAMESPACE='.renderfarm-unified-alpha-08'
PROTOCOL_VERSION=1
ID_RE=re.compile(r'^[a-f0-9]{32}$')
STATION_RE=re.compile(r'^[a-zA-Z0-9_-]{2,45}$')
def utc():return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def safe_id(x):return isinstance(x,str) and bool(ID_RE.fullmatch(x))
def is_transfer_path(path):
    """The external TRANSFER ORDNER is never a RenderFarm storage location."""
    if not path:return False
    def reserved(value):
        return any(re.sub(r'[\s_-]+','',part).casefold()=='transferordner'
                   for part in re.split(r'[/\\]+',str(value)))
    if reserved(path):return True
    try:return reserved(Path(path).expanduser().resolve())
    except (OSError,RuntimeError,ValueError):return False

def reject_transfer_path(path):
    if is_transfer_path(path):
        raise ValueError('TRANSFER ORDNER ist ein externer Ordner und kein RenderFarm-Speicherort.')

def root_path(shared):
    if not shared:raise ValueError('Farm-Speicher fehlt')
    reject_transfer_path(shared)
    base=Path(shared).expanduser().resolve()
    if not base.is_dir():raise ValueError('Farm-Speicher existiert nicht')
    root=base/NAMESPACE
    reject_transfer_path(root)
    return root
def ensure(shared):
    root=root_path(shared)
    for sub in ('queue','assets','outputs','stations','members','chat'):(root/sub).mkdir(parents=True,exist_ok=True)
    protocol_path=root/'protocol.json'
    info=load_json(protocol_path) if protocol_path.exists() else None
    if info is not None and (not isinstance(info,dict) or info.get('protocol')!=PROTOCOL_VERSION):
        raise ValueError('Unbekanntes Farm-Protokoll. Bitte andere Version oder einen separaten Farm-Ordner nutzen.')
    if info is None:
        atomic_json(protocol_path,{'protocol':PROTOCOL_VERSION,'purpose':'RenderFarm Studio Unified Alpha 0.8','compatibility':'Nur getestete kompatible Clients verbinden'})
    return root
def atomic_json(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        with tmp.open('x',encoding='utf-8') as f:
            json.dump(obj,f,ensure_ascii=False,indent=2);f.flush();os.fsync(f.fileno())
        # SMB/FRITZ!NAS on Windows may briefly lock an existing target while it is
        # being read.  Retry only transient access errors; never treat the write
        # as successful before os.replace actually succeeds.
        for attempt in range(5):
            try:
                os.replace(tmp,path)
                break
            except PermissionError:
                if attempt==4:raise
                time.sleep(.075*(attempt+1))
    except PermissionError as exc:
        # Some SMB servers (notably Windows clients against inexpensive NAS
        # boxes) reject replace-over-existing even though creation works.
        # Only job status uses immutable fallback entries.  Never silently
        # rewrite the old target in-place: another worker may be reading it.
        if path.name=='state.json' and path.parent.parent.name=='queue':
            events=path.parent/'status_events'
            events.mkdir(exist_ok=True)
            event=events/(f'{time.time_ns():020d}-'+uuid.uuid4().hex+'.json')
            with event.open('x',encoding='utf-8') as fp:
                json.dump(obj,fp,ensure_ascii=False);fp.flush();os.fsync(fp.fileno())
        elif path.parent.name in ('stations','members') and path.suffix=='.json':
            # Heartbeats are best-effort presence, NOT authoritative job data.
            # An in-place retry prevents some SMB redirectors rejecting an
            # overwrite-by-rename. Readers ignore a briefly partial heartbeat.
            for retry in range(4):
                try:
                    with path.open('w',encoding='utf-8') as fp:
                        json.dump(obj,fp,ensure_ascii=False);fp.flush();os.fsync(fp.fileno())
                    break
                except PermissionError:
                    if retry==3:raise
                    time.sleep(.18*(retry+1))
        else:
            raise PermissionError(f'NAS verweigert atomisches Ersetzen von {path.name}. '+
                'Bitte NAS-Freigabe und Datei-Sperren prüfen; Operation nicht als erfolgreich gewertet.') from exc
    finally:tmp.unlink(missing_ok=True)
def load_json(path,default=None):
    try:return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError,ValueError,TypeError):return default
def load_job_state(folder):
    """Read newest reliable status from state.json or immutable fallback event."""
    folder=Path(folder)
    state_file=folder/'state.json'
    state=load_json(state_file,{}) or {}
    try: stamp=state_file.stat().st_mtime_ns
    except OSError:stamp=-1
    events=folder/'status_events'
    if events.is_dir():
        # Bounded latest-event scan avoids traversing unrelated NAS data.
        for event in sorted(events.glob('*.json'),reverse=True)[:30]:
            try:
                if event.stat().st_mtime_ns>=stamp:
                    newer=load_json(event)
                    if isinstance(newer,dict):return newer
            except OSError:pass
    return state

def _try_remove(path, folder=False):
    """Wait briefly for transient SMB locks; never remove unrelated paths."""
    for retry in range(6):
        try:
            if folder:shutil.rmtree(path)
            elif Path(path).exists():Path(path).unlink()
            return
        except (PermissionError,OSError) as e:
            if not isinstance(e,(PermissionError,)) and getattr(e,'winerror',None) not in (5,32,33):raise
            if retry==5:raise
            time.sleep(.16*(retry+1))

def _remove_job_directory_last(jobdir):
    """Leave job.json as the final file: locked deletions remain retryable."""
    jobdir=Path(jobdir)
    if jobdir.is_symlink():raise ValueError('Unsicherer Jobordner')
    if not jobdir.exists():return
    # No user-provided symlinks are followed.  rmtree itself refuses a
    # symlink directory, and symlink files are simply removed as files.
    for child in sorted(jobdir.iterdir(),key=lambda x:x.name=='job.json'):
        if child.name in ('job.json','state.json'):continue
        if child.is_dir() and not child.is_symlink():_try_remove(child,folder=True)
        else:_try_remove(child)
    # Keep the human-readable job file until last for progress/retry visibility.
    _try_remove(jobdir/'state.json')
    _try_remove(jobdir/'job.json')
    for retry in range(5):
        try:jobdir.rmdir();return
        except PermissionError:
            if retry==4:raise
            time.sleep(.2*(retry+1))

def _cleanup_notice(root,jid,detail,state=None):
    pending=root/'cleanup_requests'
    pending.mkdir(parents=True,exist_ok=True)
    # Unique request file does not replace a locked SMB entry.
    if any(pending.glob(jid+'-*.json')):return
    notice=pending/(jid+'-'+uuid.uuid4().hex+'.json')
    with notice.open('x',encoding='utf-8') as f:
        json.dump({'id':jid,'requested':utc(),'detail':str(detail)[:260],'status':state or {}},f,ensure_ascii=False)

def name_slug(value,limit=60,fallback='Auftrag'):
    """Readable ASCII valid on Windows, SMB and Unix; no path components."""
    title=str(value or '')
    for a,b in (('ä','ae'),('ö','oe'),('ü','ue'),('Ä','Ae'),('Ö','Oe'),('Ü','Ue'),('ß','ss')):
        title=title.replace(a,b)
    slug=re.sub(r'[^A-Za-z0-9]+','-',unicodedata.normalize('NFKD',title).encode('ascii','ignore').decode()).strip('-')[:limit].strip('-') or fallback
    if slug.upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}:slug='RF-'+slug
    return slug

def result_day(job,status=None):
    """Stable date in UTC from submitted job, or actual completion for legacy jobs."""
    for value in (job.get('created'),(status or {}).get('finished'),(status or {}).get('updated')):
        try:return dt.datetime.fromisoformat(str(value).replace('Z','+00:00')).date().isoformat()
        except (ValueError,TypeError):pass
    return 'Datum-unbekannt'

def result_filename(job,suffix):
    jid=job.get('id','')
    if not safe_id(jid):raise ValueError('Ungültige Job-ID')
    # Keep the existing flat, full-ID ownership format for mixed-version clients.
    # Place date and shot before the title so the short prefix stays useful.
    day=result_day(job);parts=([day] if day!='Datum-unbekannt' else [])
    if job.get('shot_id'):parts.append(name_slug(job['shot_id'],18,'Shot'))
    parts.append(str(job.get('title') or 'Auftrag'))
    slug=name_slug('-'.join(parts))
    kind='NAS-Test' if suffix=='.txt' else job.get('profile','wan22_5b')
    name=f'RF_{slug}__{jid}__{kind}{suffix}'
    if not valid_result_name(jid,name,video_only=suffix!='.txt'):raise ValueError('Ungültiger Ausgabename')
    return name

def valid_result_name(jid,name,video_only=False):
    if not safe_id(jid) or not isinstance(name,str):return False
    legacy_video=r'RF_'+jid[:8]+r'_(?:wan22_5b|wan21_gguf)\.(?:mp4|webm|mov|gif)'
    video=r'RF_[A-Za-z0-9-]{1,60}__'+jid+r'__(?:wan22_5b|wan21_gguf)\.(?:mp4|webm|mov|gif)'
    test=r'RF_[A-Za-z0-9-]{1,60}__'+jid+r'__NAS-Test\.txt'
    return bool(re.fullmatch(legacy_video+'|'+video,name) or (not video_only and (name==jid[:8]+'_connectivity.txt' or re.fullmatch(test,name))))

def create_job(shared,title,prompt,station='auto',kind='connectivity',filename=None,asset_id=None,profile='wan22_5b',duration=5,project_id=None,shot_id=None,aspect_ratio='16:9',render_quality='balanced',project_name=None,persona_name=None,source_system=None):
    root=ensure(shared)
    if kind not in ('connectivity','comfy_video'):raise ValueError('Jobtyp unbekannt')
    if station!='auto' and not STATION_RE.fullmatch(str(station)):raise ValueError('Station ungültig')
    title=str(title).strip()[:120];prompt=str(prompt).strip()[:1200]
    if not title or not prompt:raise ValueError('Titel und Regie erforderlich')
    if profile not in ('wan21_gguf','wan22_5b'):raise ValueError('Workflow-Profil unbekannt')
    if aspect_ratio not in ('16:9','9:16','4:5','1:1'):raise ValueError('Ausgabeformat unbekannt')
    if render_quality not in ('fast','balanced','detail'):raise ValueError('Qualitätsprofil unbekannt')
    if duration not in (2,3,5,10):raise ValueError('Unzulässige Dauer')
    if profile=='wan21_gguf' and duration!=2:raise ValueError('Wan 2.1 Legacy: nur 2 Sekunden freigegeben')
    jid=uuid.uuid4().hex
    if kind=='comfy_video':
        if not safe_id(asset_id):raise ValueError('Bildreferenz fehlt')
        if filename not in ('reference.png','reference.jpeg','reference.jpg','reference.webp'):raise ValueError('Dateiname ungültig')
        staged=root/'assets'/asset_id
        if not (staged/filename).is_file():raise ValueError('Bild fehlt auf Farm-Speicher')
        staged.rename(root/'assets'/jid)
    doc={'id':jid,'title':title,'prompt':prompt,'station':station,'kind':kind,'filename':filename,
         'profile':profile,'duration_s':duration,'aspect_ratio':aspect_ratio,'render_quality':render_quality,'created':utc(),'state':'PENDING', 'project_id':project_id,'shot_id':shot_id}
    # Snapshot project labels in the immutable job so completed results retain
    # their identity even after the imported source project has been removed.
    if safe_id(project_id):
        doc.update(project_name=str(project_name or '')[:120],persona_name=str(persona_name or '')[:120],source_system=str(source_system or '')[:100])
    jobfolder=root/'queue'/jid
    atomic_json(jobfolder/'job.json',doc)
    # Duplicate immutable metadata for SMB servers locking job.json during reads.
    # Never modify this descriptor once written; authoritative status lives elsewhere.
    try:atomic_json(jobfolder/'descriptor.json',doc)
    except OSError:pass  # job.json has already been committed; never falsely retry the job.
    return doc
def list_jobs(shared,limit=250):
    if not shared:return []
    try:root=root_path(shared)
    except (OSError,ValueError):return []
    if not root.is_dir():return []
    jobs=[]
    folder=root/'cleanup_requests'
    pending={f.name.split('-',1)[0] for f in folder.glob('*.json')} if folder.is_dir() else set()
    def by_mtime(p):
        try:return p.stat().st_mtime
        except OSError:return 0
    for p in sorted((root/'queue').glob('*/job.json'),key=by_mtime,reverse=True)[:limit]:
        if not safe_id(p.parent.name) or p.parent.is_symlink() or p.is_symlink():continue
        # Shared SMB files may be temporarily locked by another Windows process.
        doc=load_json(p) or load_json(p.parent/'descriptor.json',{})
        if not isinstance(doc,dict) or doc.get('id')!=p.parent.name:continue
        status=load_job_state(p.parent)
        if (p.parent/'cancel.json').exists() and (not status or status.get('state') in ('PENDING','CLAIMED','RUNNING')):
            status={**(status or {}),'state':'CANCEL_REQUESTED'}
        jobs.append({**doc,'status':status or {},'force_cancel_requested':(p.parent/'force_cancel.json').is_file(),'cleanup_pending':p.parent.name in pending})
    return jobs
def list_nodes(shared):
    if not shared:return []
    try:folder=root_path(shared)/'stations'
    except (OSError,ValueError):return []
    if not folder.is_dir():return []
    found=[]
    for p in folder.glob('*.json'):
        if not STATION_RE.fullmatch(p.stem):continue
        d=load_json(p,{})
        if not isinstance(d,dict) or d.get('station')!=p.stem:continue
        try:
            age=(dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(str(d.get('last_seen','')).replace('Z','+00:00'))).total_seconds()
            d['fresh']=d.get('online') is not False and -5<=age<35
        except (ValueError,TypeError):d['fresh']=False
        found.append(d)
    return found[:100]
def claim(shared,jid,station):
    if not safe_id(jid) or not STATION_RE.fullmatch(station):return False
    folder=root_path(shared)/'queue'/jid
    if (folder/'cancel.json').exists():return False
    try:(folder/'claim').mkdir()
    except (OSError,FileExistsError):return False
    atomic_json(folder/'state.json',{'state':'CLAIMED','station':station,'updated':utc(),'progress':0})
    return True
def cancel(shared,jid):
    if not safe_id(jid):raise ValueError('Ungültiger Job')
    p=root_path(shared)/'queue'/jid
    if not (p/'job.json').is_file():raise ValueError('Job nicht vorhanden')
    state=load_job_state(p) or {}
    if state.get('state') in ('DONE','ERROR','CANCELLED'):raise ValueError('Abgeschlossener Job kann nicht storniert werden')
    atomic_json(p/'cancel.json',{'requested':utc()})
    if not (p/'claim').exists():atomic_json(p/'state.json',{'state':'CANCELLED','updated':utc(),'detail':'Vor Annahme abgebrochen','progress':0})
    return True


def request_force_cancel(shared,jid,confirmed=False):
    """Durable request, acknowledged by the responsible worker; never fake a GPU stop."""
    if confirmed is not True:raise ValueError('Sofortabbruch zuerst bestätigen')
    if not safe_id(jid):raise ValueError('Ungültiger Job')
    root=root_path(shared);folder=root/'queue'/jid
    if folder.is_symlink() or not folder.resolve().is_relative_to((root/'queue').resolve()):raise ValueError('Unsicherer Auftragsordner')
    job=load_json(folder/'job.json',{})
    if not isinstance(job,dict) or job.get('id')!=jid:raise ValueError('Auftrag nicht vorhanden')
    if (load_job_state(folder) or {}).get('state') in ('DONE','ERROR','CANCELLED'):raise ValueError('Auftrag bereits abgeschlossen')
    atomic_json(folder/'force_cancel.json',{'id':jid,'requested':utc()})
    cancel(shared,jid)
    return True

def finalize_stale_cancel(shared,jid,confirmed=False,worker_active=None):
    """Explicit administrative reconciliation, not a remote GPU interrupt."""
    if confirmed is not True:raise ValueError('Renderstopp an der Station zuerst bestaetigen')
    if not safe_id(jid):raise ValueError('Ungueltige Job-ID')
    root=root_path(shared);folder=root/'queue'/jid
    if folder.is_symlink() or not folder.resolve().is_relative_to((root/'queue').resolve()):raise ValueError('Unsicherer Auftragsordner')
    job=load_json(folder/'job.json',{})
    if not isinstance(job,dict) or job.get('id')!=jid:raise ValueError('Auftrag nicht vorhanden')
    def age(value):
        try:return (dt.datetime.now(dt.timezone.utc)-dt.datetime.fromisoformat(str(value).replace('Z','+00:00'))).total_seconds()
        except (ValueError,TypeError,OverflowError):return -1
    state=load_job_state(folder) or {}
    if not (folder/'cancel.json').is_file() or state.get('state') not in ('PENDING','CLAIMED','RUNNING','CANCEL_REQUESTED'):
        raise ValueError('Nur offene Stornos koennen aufgeloest werden')
    if age(state.get('updated'))<120:raise ValueError('Letzte Auftragsmeldung noch aktuell oder Zeit unbekannt')
    if worker_active==jid:raise ValueError('Dieser Worker verarbeitet den Auftrag noch')
    for node in list_nodes(shared):
        if node.get('fresh') and node.get('busy')==jid:raise ValueError('Renderstation meldet diesen Auftrag noch als aktiv')
    for p in (root/'members').glob('*.json'):
        m=load_json(p,{})
        if isinstance(m,dict) and m.get('online') is not False and m.get('busy')==jid and -5<=age(m.get('last_seen'))<=45:
            raise ValueError('Mitglied meldet diesen Auftrag noch als aktiv')
    # Re-read immediately before writing; never reopen the claim or remove data.
    if load_job_state(folder)!=state:raise ValueError('Auftragsstatus hat sich geaendert. Neu pruefen.')
    result={**state,'state':'CANCELLED','updated':utc(),'finished':utc(),'detail':'Verwaistes Storno manuell abgeschlossen; Renderstopp durch Benutzer bestaetigt. Keine GPU-Fernausfuehrung.','reconciled':True}
    atomic_json(folder/'state.json',result)
    return result


TERMINAL_STATES = frozenset(('DONE', 'ERROR', 'CANCELLED'))

def remove_finished_job(shared, jid, worker_active=None, confirm_gpu_stopped=False):
    """Delete one terminal job plus exclusively owned assets/outputs.

    Never delete PENDING/CLAIMED/RUNNING/CANCEL_REQUESTED jobs.  A live worker
    can still be doing postprocessing after writing its last status; check its
    in-process activity (worker_active) and the farm heartbeats too.
    """
    if not safe_id(jid):raise ValueError('Ungueltige Job-ID')
    root=root_path(shared)
    jobdir=root/'queue'/jid
    folder=root/'cleanup_requests'
    markers=list(folder.glob(jid+'-*.json')) if folder.is_dir() else []
    saved=load_json(markers[0],{}) if markers else {}
    job=load_json(jobdir/'job.json')
    # A previously explicit cleanup may have already removed part of the job
    # directory. The cleanup ticket is the durable user authorization.
    if (not isinstance(job,dict) or job.get('id')!=jid) and not (saved.get('id')==jid):
        raise ValueError('Auftrag nicht vorhanden')
    state=load_job_state(jobdir)
    if (not state or state.get('state') not in TERMINAL_STATES) and saved.get('id')==jid:
        state=saved.get('status') or {}
    if not isinstance(state,dict) or state.get('state') not in TERMINAL_STATES:
        raise ValueError('Auftrag erst nach Abschluss/Fehler/Abbruch entfernen. Laufende Jobs zuerst stornieren und den Abschluss abwarten.')
    if state.get('gpu_stop_unconfirmed') and confirm_gpu_stopped is not True and saved.get('gpu_stop_confirmed') is not True:raise ValueError('GPU-Stopp nicht bestätigt. Vor Entfernen an der Station prüfen.')
    if worker_active==jid:raise ValueError('Renderstation verarbeitet diesen Auftrag noch')
    for station in list_nodes(shared):
        if station.get('fresh') and station.get('busy')==jid:
            raise ValueError('Renderstation meldet den Auftrag noch als aktiv; bitte kurz warten')
    if jobdir.is_symlink():raise ValueError('Unsicherer Auftragsordner')
    if not jobdir.resolve().is_relative_to((root/'queue').resolve()):raise ValueError('Unsicherer Auftragsordner')
    if confirm_gpu_stopped is True and state.get('gpu_stop_unconfirmed'):
        state={**state,'gpu_stop_unconfirmed':False,'gpu_stop_confirmed_by_user':True}
        atomic_json(jobdir/'state.json',state)
    _cleanup_notice(root,jid,'Bereinigung angefordert',state)
    # Remove job-owned assets/output FIRST and the job directory LAST.
    # A locked job.json is not considered a successful delete.
    asset=root/'assets'/jid
    names=[jid[:8]+'_connectivity.txt']
    output=state.get('output')
    if valid_result_name(jid,output) and output not in names:names.append(output)
    try:
        if asset.is_dir() and not asset.is_symlink() and asset.resolve().is_relative_to((root/'assets').resolve()):
            _try_remove(asset,folder=True)
        for name in names:
            target=root/'outputs'/name
            if target.is_file() and not target.is_symlink():_try_remove(target)
        _remove_job_directory_last(jobdir)
    except (PermissionError,OSError) as exc:
        if not isinstance(exc,PermissionError) and getattr(exc,'winerror',None) not in (5,32,33):raise
        _cleanup_notice(root,jid,exc,state)
        return {'ok':False,'pending':True,'id':jid,'note':'NAS-Datei noch von anderer Anwendung gesperrt. Auftrag ist NICHT vollständig gelöscht. Bereinigung vorgemerkt: nach Freigabe erneut versuchen.'}
    # Remove stale pending cleanup notices belonging to this job only.
    folder=root/'cleanup_requests'
    if folder.is_dir():
        for note in folder.glob(jid+'-*.json'):
            try:note.unlink()
            except OSError:pass
    return {'ok':True,'id':jid,'note':'Auftrag und zugehoerige Farm-Eingabe-/Ergebnisdateien entfernt; keine Modelle oder anderen Jobs angefasst'}


def retry_pending_cleanup(shared,worker_active=None,limit=3):
    """Reattempt only explicitly requested terminal job removal; never delete active jobs."""
    if not shared:return []
    root=root_path(shared)
    folder=root/'cleanup_requests'
    if not folder.is_dir():return []
    results=[];seen=set()
    for notice in folder.glob('*.json'):
        if len(results)>=limit:break
        jid=notice.name.split('-',1)[0]
        if jid in seen or not safe_id(jid):continue
        seen.add(jid)
        try:
            result=remove_finished_job(shared,jid,worker_active=worker_active)
            results.append(result)
        except (ValueError,OSError):pass
    return results

