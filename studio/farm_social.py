"""Private farm lobby, presence and bounded text chat, using an already-mounted trusted folder.
No public directory service, remote execution or authentication is provided.
"""
from pathlib import Path
import datetime as dt
import hashlib, os, re, uuid, time
from farm_core import NAMESPACE, PROTOCOL_VERSION, STATION_RE, root_path, ensure, load_json, atomic_json, utc, list_nodes

FARM_LABEL_MAX=70
CHAT_LIMIT=700
CHAT_KEEP=200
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


def _inventory_history_path(root,station):
    from farm_core import reject_transfer_path
    folder=root/'model_inventory_history'
    path=folder/(station+'.json')
    reject_transfer_path(path)
    if folder.is_symlink() or path.is_symlink():raise ValueError('Inventarverlauf darf keine Verknüpfung sein')
    return path

def _save_inventory_history(root,doc):
    from model_hub import clean_farm_inventory
    if doc.get('role') not in ('worker','solo') or doc.get('protocol')!=PROTOCOL_VERSION:return
    station=doc.get('station')
    if not STATION_RE.fullmatch(str(station)):return
    inventory=clean_farm_inventory(doc.get('model_inventory'))
    if inventory is None:return
    checked=doc.get('inventory_checked_at') or doc.get('last_seen')
    if not isinstance(checked,str):return
    try:dt.datetime.fromisoformat(checked.replace('Z','+00:00'))
    except ValueError:return
    path=_inventory_history_path(root,station)
    old=load_json(path,{})
    row={'station':station,'name':_safe_label(doc.get('name') or 'Station',40),'role':doc['role'],
         'protocol':PROTOCOL_VERSION,'last_seen':checked,'inventory_checked_at':checked,
         'model_inventory':inventory,'app_version':str(doc.get('app_version',''))[:40]}
    if old!=row:
        path.parent.mkdir(exist_ok=True)
        atomic_json(path,row)

def leave_farm(shared,station):
    """Remove only this station's presence; never delete shared jobs, models or chat."""
    if not shared or not STATION_RE.fullmatch(str(station)): return
    try:
        root=existing_root(shared)
        path=root/'members'/(station+'.json')
        data=load_json(path,{})
        if isinstance(data,dict) and data.get('station')==station:
            try:_save_inventory_history(root,data)
            except (OSError,ValueError,TypeError):pass
            path.unlink(missing_ok=True)
        worker=root/'stations'/(station+'.json')
        previous=load_json(worker,{})
        if isinstance(previous,dict) and previous.get('station')==station and not worker.is_symlink():worker.unlink(missing_ok=True)
    except (OSError,ValueError):pass


def mark_offline(shared,station):
    if not shared or not STATION_RE.fullmatch(str(station)):return
    root=existing_root(shared)
    for sub in ('members','stations'):
        p=root/sub/(station+'.json');data=load_json(p,{})
        if isinstance(data,dict) and data.get('station')==station and not p.is_symlink():
            if sub=='members':
                try:_save_inventory_history(root,data)
                except (OSError,ValueError,TypeError):pass
            data.update(online=False,worker_running=False,busy=None,comfy_ready=False)
            atomic_json(p,data)


def write_presence(shared,station,name,role,worker_running=False,busy=None,comfy_ready=False,readiness_note='',model_inventory=None,inventory_checked_at=None):
    if not STATION_RE.fullmatch(str(station)):raise ValueError('Station-ID ungültig')
    if role not in ('sender','worker','solo'):raise ValueError('Rolle ungültig')
    root=existing_root(shared)
    d={'station':station,'name':_safe_label(name,40),'role':role,'worker_running':bool(worker_running),
       'online':True,'busy':busy if isinstance(busy,str) and re.fullmatch('[a-f0-9]{32}',busy) else None,
       'comfy_ready':bool(comfy_ready),'ready_note':str(readiness_note or '')[:240],
       'app_version':'0.9.24-unified','protocol':PROTOCOL_VERSION,'last_seen':utc()}
    if model_inventory is not None:
        d['model_inventory']=model_inventory
        d['inventory_checked_at']=inventory_checked_at or d['last_seen']
    atomic_json(root/'members'/(station+'.json'),d)
    if model_inventory is not None:
        try:_save_inventory_history(root,d)
        except (OSError,ValueError,TypeError):pass
    return d


def list_members(shared,limit=100):
    if not shared:return []
    try:root=existing_root(shared)
    except (OSError,ValueError):return []
    from model_hub import clean_farm_inventory
    out=[]
    now=dt.datetime.now(dt.timezone.utc)
    def seen(value):
        try:return dt.datetime.fromisoformat(str(value).replace('Z','+00:00')).timestamp() if dt.datetime.fromisoformat(str(value).replace('Z','+00:00')).tzinfo is not None else -1
        except (ValueError,TypeError,OverflowError,OSError):return -1
    for f in list((root/'members').glob('*.json'))[:limit*2]:
        if not STATION_RE.fullmatch(f.stem):continue
        data=load_json(f)
        if not isinstance(data,dict) or data.get('station')!=f.stem:continue
        age=now.timestamp()-seen(data.get('last_seen'))
        online=data.get('online') is not False and -5<=age<=PRESENCE_TTL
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
                    'status':state,'online':online,'source':'member','last_seen':data.get('last_seen'),'ready_note':data.get('ready_note','') if online else 'Keine aktuelle Anwesenheitsmeldung',
                    'busy':data.get('busy'),'app_version':str(data.get('app_version') or '')[:60], 'compatible':compatible,'model_inventory':clean_farm_inventory(data.get('model_inventory')) if compatible else None,'inventory_checked_at':str(data.get('inventory_checked_at') or data.get('last_seen') or '')[:40]})
    # Older clients may only publish worker heartbeats. Match by stable ID, never by name.
    by_id={m['station']:m for m in out}
    for node in list_nodes(shared):
        sid=node.get('station')
        if not isinstance(sid,str) or not STATION_RE.fullmatch(sid):continue
        old=by_id.get(sid)
        age=now.timestamp()-seen(node.get('last_seen'))
        live=node.get('online') is not False and -5<=age<35
        if old and (old['online'] or seen(node.get('last_seen'))<=seen(old.get('last_seen'))):continue
        if old and not live:continue
        compatible=node.get('protocol')==PROTOCOL_VERSION
        by_id[sid]={'station':sid,'name':str(node.get('hostname') or (old or {}).get('name') or sid)[:40], 'role':'worker',
                    'status':('LEGACY_ONLINE' if compatible else 'INCOMPATIBLE') if live else 'OFFLINE','online':live,'source':'worker',
                    'last_seen':node.get('last_seen'),'app_version':str(node.get('app_version') or node.get('version') or '')[:60],
                    'ready_note':'Worker meldet sich; ComfyUI-Bereitschaft nicht aktuell bestätigt.' if live else 'Letzte bekannte Worker-Meldung',
                    'compatible':compatible,'busy':None,'model_inventory':(old or {}).get('model_inventory'),'inventory_checked_at':(old or {}).get('inventory_checked_at',''), 'inventory_stale':True}
    return sorted(by_id.values(),key=lambda x:(not x['online'],str(x['name']).casefold()))[:limit]


def list_model_members(shared,members=None,limit=100):
    """Separate planning inventory from live membership and scheduling."""
    from model_hub import clean_farm_inventory
    if not shared:return []
    try:root=existing_root(shared)
    except (OSError,ValueError):return []
    members=list_members(shared) if members is None else members
    current={x['station']:x for x in members}
    out={x['station']:{**x,'inventory_stale':x.get('inventory_stale',False) or x['status'] in ('OFFLINE','INCOMPATIBLE','LEGACY_ONLINE')} for x in members if x['role'] in ('worker','solo')}
    from itertools import islice
    try:
        folder=root/'model_inventory_history'
        if folder.is_symlink():return list(out.values())
        for path in islice(folder.glob('*.json'),limit*2):
            if not STATION_RE.fullmatch(path.stem) or path.is_symlink():continue
            live=current.get(path.stem)
            if live and live.get('model_inventory') is not None:continue
            doc=load_json(path)
            if not isinstance(doc,dict) or doc.get('station')!=path.stem or doc.get('protocol')!=PROTOCOL_VERSION:continue
            inv=clean_farm_inventory(doc.get('model_inventory'))
            if inv is None:continue
            checked=str(doc.get('inventory_checked_at') or doc.get('last_seen') or '')[:40]
            out[path.stem]={'station':path.stem,'name':str(doc.get('name') or 'Station')[:40],
                'role':doc.get('role'),'status':live['status'] if live and live['role'] in ('worker','solo') else 'OFFLINE',
                'model_inventory':inv,'inventory_checked_at':checked,'last_seen':checked,'inventory_stale':True}
    except (OSError,ValueError):pass
    return sorted(out.values(),key=lambda x:(x.get('inventory_stale',True),str(x.get('name','')).casefold()))[:limit]

def _chat_folder(shared):
    folder=existing_root(shared)/'chat';folder.mkdir(exist_ok=True)
    return folder


def list_messages(shared,limit=80,before=None):
    """Read bounded pages; history is never removed by the application."""
    if not shared:return []
    try:folder=_chat_folder(shared)
    except (ValueError,OSError):return []
    if before is not None and not re.fullmatch(r'\d{13}-[a-f0-9]{32}\.json',str(before)):
        raise ValueError('Ungültiger Chat-Verlaufscursor')
    count=max(1,min(CHAT_KEEP,int(limit)))
    items=[]
    for f in sorted(folder.glob('*.json'),key=lambda p:p.name,reverse=True):
        if before is not None and f.name>=before:continue
        if not re.fullmatch(r'\d{13}-[a-f0-9]{32}\.json',f.name):continue
        d=load_json(f)
        if not isinstance(d,dict) or not isinstance(d.get('message'),str):continue
        try:
            created=dt.datetime.fromisoformat(d['created'])
            if created.tzinfo is None:continue
        except (ValueError,KeyError,TypeError):continue
        items.append({**{k:d.get(k) for k in ('id','station','sender','message','created')},'cursor':f.name})
        if len(items)>=count:break
    return list(reversed(items))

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
    # Shared messages are persistent until explicitly managed outside the app.
    return doc


