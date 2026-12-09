"""Private farm lobby, presence and bounded text chat, using an already-mounted trusted folder.
No public directory service, remote execution or authentication is provided.
"""
from pathlib import Path
import datetime as dt
import hashlib, os, re, uuid, time
from farm_core import NAMESPACE, PROTOCOL_VERSION, STATION_RE, root_path, ensure, load_json, atomic_json, utc

FARM_LABEL_MAX=70
CHAT_LIMIT=700
CHAT_KEEP=200
CHAT_DAYS=7
PRESENCE_TTL=30


def _safe_label(value, limit=70):
    text=str(value or '').strip()
    text=''.join(ch for ch in text if ch >= ' ' and ch not in '<>')[:limit]
    if not text: raise ValueError('Bezeichnung erforderlich')
    return text


def existing_root(shared):
    if not shared: raise ValueError('Zuerst einen Farm-Ordner wählen')
    root=root_path(shared)
    info=load_json(root/'protocol.json')
    if not isinstance(info,dict) or info.get('protocol')!=PROTOCOL_VERSION:
        raise ValueError('Keine kompatible RenderFarm 0.8 in diesem Ordner. Zum Erstellen „Neue Farm“ nutzen.')
    return root


def _latest_profile(root):
    events=root/'farm_profile_events'
    if events.is_dir():
        for f in sorted(events.glob('*.json'),reverse=True)[:12]:
            v=load_json(f)
            if isinstance(v,dict) and isinstance(v.get('id'),str) and v.get('name'):
                return v
    v=load_json(root/'farm.json')
    return v if isinstance(v,dict) else None


def save_farm_profile(shared,station,name,description=''):
    """Update shared farm display name; never move or mix jobs. Role trust is limited by NAS ACLs."""
    if not STATION_RE.fullmatch(str(station)):raise ValueError('Stations-ID ungueltig')
    root=existing_root(shared)
    prior=_latest_profile(root)
    if prior and prior.get('owner_station') not in (None,station):
        raise ValueError('Nur die Station, die diese Farm angelegt hat, kann deren Profil bearbeiten. Keine zentral gepruefte Internet-Identitaet.')
    if prior and prior.get('category') not in ('general','adult'):
        raise ValueError('Farmkategorie unbekannt')
    # For existing 0.8 farms lacking metadata, let the first local editor name the farm.
    data=dict(prior or {})
    data.update({'id':data.get('id') or uuid.uuid4().hex,'name':_safe_label(name),
                'description':_safe_label(description,180) if description.strip() else '',
                'category':data.get('category','general'),'visibility':'private',
                'created':data.get('created') or utc(),'owner_station':data.get('owner_station') or station,
                'updated':utc()})
    folder=root/'farm_profile_events';folder.mkdir(exist_ok=True)
    name=f'{time.time_ns():020d}-{uuid.uuid4().hex}.json'
    # Unique event files do not need to overwrite existing SMB targets.
    with (folder/name).open('x',encoding='utf-8') as f:
        import json
        json.dump(data,f,ensure_ascii=False)
        f.flush();os.fsync(f.fileno())
    return profile(shared)


def profile(shared):
    root=existing_root(shared)
    d=_latest_profile(root)
    if not isinstance(d,dict) or not isinstance(d.get('id'),str) or not d.get('name'):
        return {'id':'legacy-'+hashlib.sha256(str(root).encode()).hexdigest()[:16], 'name':'Private Farm (noch kein Profil)', 'visibility':'private', 'category':'general', 'description':'Lokale Farm ohne Profil', 'legacy':True}
    return {k:d.get(k) for k in ('id','name','visibility','category','description','created','owner_station')} | {'legacy':False}


def create_farm(shared, station, name, description='', category='general'):
    if not STATION_RE.fullmatch(str(station)): raise ValueError('Station-ID ungültig')
    if category not in ('general','adult'): raise ValueError('Kategorie unbekannt')
    if not shared or not Path(shared).is_dir():raise ValueError('Farm-Basis muss bereits verbunden sein')
    root=ensure(shared)
    dest=root/'farm.json'
    if _latest_profile(root) is not None:
        raise ValueError('Hier existiert bereits ein Farm-Profil. Zum Umbenennen bitte „Farm bearbeiten“ verwenden.')
    queue=root/'queue'
    if any(queue.glob('*/job.json')):
        raise ValueError('Dieser Ordner enthält bereits alte RenderFarm-Aufträge. Bitte die bestehende Farm benennen oder für eine NEUE Farm einen anderen Basisordner wählen.')
    info={'id':uuid.uuid4().hex,'name':_safe_label(name),'description':_safe_label(description,180) if description.strip() else '',
          'owner_station':station,'visibility':'private','category':category,'created':utc()}
    atomic_json(dest,info)
    return profile(shared)


def join_farm(shared):
    root=existing_root(shared)
    p=profile(shared)
    # Existing compatible legacy farms may be joined before being named. No data moves.
    for sub in ('members','chat'): (root/sub).mkdir(parents=True,exist_ok=True)
    return p


def leave_farm(shared,station):
    """Remove only this station's presence; never delete shared jobs, models or chat."""
    if not shared or not STATION_RE.fullmatch(str(station)): return
    try:
        root=existing_root(shared)
        path=root/'members'/(station+'.json')
        data=load_json(path,{})
        if isinstance(data,dict) and data.get('station')==station:path.unlink(missing_ok=True)
    except (OSError,ValueError):pass


def write_presence(shared,station,name,role,worker_running=False,busy=None,comfy_ready=False,readiness_note=''):
    if not STATION_RE.fullmatch(str(station)):raise ValueError('Station-ID ungültig')
    if role not in ('sender','worker','solo'):raise ValueError('Rolle ungültig')
    root=existing_root(shared)
    d={'station':station,'name':_safe_label(name,40),'role':role,'worker_running':bool(worker_running),
       'busy':busy if isinstance(busy,str) and re.fullmatch('[a-f0-9]{32}',busy) else None,
       'comfy_ready':bool(comfy_ready),'ready_note':str(readiness_note or '')[:240],
       'app_version':'0.9.3-unified','protocol':PROTOCOL_VERSION,'last_seen':utc()}
    atomic_json(root/'members'/(station+'.json'),d)
    return d


def list_members(shared,limit=100):
    if not shared:return []
    try:root=existing_root(shared)
    except (OSError,ValueError):return []
    out=[]
    now=dt.datetime.now(dt.timezone.utc)
    for f in list((root/'members').glob('*.json'))[:limit*2]:
        if not STATION_RE.fullmatch(f.stem):continue
        data=load_json(f)
        if not isinstance(data,dict) or data.get('station')!=f.stem:continue
        try:age=(now-dt.datetime.fromisoformat(data['last_seen'])).total_seconds()
        except (ValueError,TypeError,KeyError):age=10**9
        online=0<=age<=PRESENCE_TTL
        compatible=data.get('protocol')==PROTOCOL_VERSION
        role=data.get('role')
        if not online:state='OFFLINE'
        elif not compatible:state='INCOMPATIBLE'
        elif role=='sender':state='SENDER'
        elif not data.get('worker_running'):state='PAUSED'
        elif data.get('busy'):state='BUSY'
        elif data.get('comfy_ready'):state='READY'
        else:state='ONLINE_NOT_READY'
        out.append({'station':data.get('station'),'name':data.get('name','Station'), 'role':role,
                    'status':state,'last_seen':data.get('last_seen'),'ready_note':data.get('ready_note',''),
                    'busy':data.get('busy'),'app_version':data.get('app_version',''), 'compatible':compatible})
    return sorted(out,key=lambda x:(x['status']=='OFFLINE',x['name'].lower()))[:limit]


def _chat_folder(shared):
    folder=existing_root(shared)/'chat';folder.mkdir(exist_ok=True)
    return folder


def list_messages(shared,limit=80):
    if not shared:return []
    try:folder=_chat_folder(shared)
    except (ValueError,OSError):return []
    cutoff=dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=CHAT_DAYS)
    files=sorted(folder.glob('*.json'),key=lambda p:p.name)[-max(1,min(CHAT_KEEP,limit*3)):]
    items=[]
    for f in files:
        if not re.fullmatch(r'\d{13}-[a-f0-9]{32}\.json',f.name):continue
        d=load_json(f)
        if not isinstance(d,dict) or not isinstance(d.get('message'),str):continue
        try:created=dt.datetime.fromisoformat(d['created'])
        except (ValueError,KeyError,TypeError):continue
        if created<cutoff or created>dt.datetime.now(dt.timezone.utc)+dt.timedelta(minutes=5):continue
        items.append({k:d.get(k) for k in ('id','station','sender','message','created')})
    return items[-max(1,min(CHAT_KEEP,limit)):]


def send_message(shared,station,name,message):
    if not STATION_RE.fullmatch(str(station)):raise ValueError('Ungültige Station')
    folder=_chat_folder(shared)
    message=str(message or '').strip()
    if not message or len(message)>CHAT_LIMIT:raise ValueError('Nachricht muss 1–700 Zeichen enthalten')
    if any(ord(ch)<32 and ch not in ('\n','\t') for ch in message):raise ValueError('Ungültige Steuerzeichen')
    # Simple per-station rate limiting. Not a security boundary: shared folders require trust.
    recent=sorted(folder.glob('*.json'))[-30:]
    now=time.time()
    for f in recent:
        d=load_json(f,{})
        if isinstance(d,dict) and d.get('station')==station:
            try:
                if now-dt.datetime.fromisoformat(d['created']).timestamp()<1.5:raise ValueError('Bitte kurz zwischen Nachrichten warten')
            except (KeyError,TypeError):pass
            break
    mid=uuid.uuid4().hex
    doc={'id':mid,'station':station,'sender':_safe_label(name,40),'message':message,'created':utc()}
    atomic_json(folder/(str(int(now*1000)).zfill(13)+'-'+mid+'.json'),doc)
    # Bounded retention: delete ONLY own chat-message files (not jobs or assets).
    # Messages older than 7 days must not silently accumulate when chat is used.
    all_files=sorted(folder.glob('*.json'))
    cutoff=dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=CHAT_DAYS)
    valid=[]
    for p in all_files:
        if not re.fullmatch(r'\d{13}-[a-f0-9]{32}\.json',p.name):continue
        data=load_json(p,{})
        try:created=dt.datetime.fromisoformat(data['created'])
        except (TypeError,KeyError,ValueError):continue
        if created<cutoff:p.unlink(missing_ok=True)
        else:valid.append(p)
    for p in valid[:-CHAT_KEEP]:p.unlink(missing_ok=True)
    return doc
