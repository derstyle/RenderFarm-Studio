"""RenderFarm Studio Unified 0.9.25: one-folder private farm setup."""
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
import argparse,json,uuid,threading,os,sys,platform,time,re,html,tempfile,subprocess
from desktop_browser import open_renderfarm
from farm_core import load_json,atomic_json,list_jobs,list_nodes,create_job,cancel,request_force_cancel,finalize_stale_cancel,remove_finished_job,retry_pending_cleanup,ensure,is_transfer_path,reject_transfer_path,valid_result_name
from hardware import detect,recommendations
from worker import Worker,preflight,cached_preflight
from comfy_service import ComfyManager,discover,shared_models_dir,diagnostic,suggested_shared_model_dirs,valid_port,desktop_info
from model_hub import DownloadManager,catalog_public,farm_model_inventory
from model_library import ModelLibrary
from model_requirements import inventory,assess
from desktop_dialog import pick_folder,pick_model_file
from result_library import list_results,get_result,byte_range,MIME
from farm_learning import review_get,review_save,learning_projects,dataset_manifest
from storage import PROVIDERS,ARCHIVE_TYPES,archive_target,test_farm,export_video,capacity
from farm_setup import inspect_base,prepare_base,farm_key
from farm_social import create_farm,join_farm,profile,leave_farm,list_members,list_model_members,list_messages,send_message,write_presence,mark_offline,save_farm_profile
from identity import Sessions,cookie_header,google_client_id,google_available
from service_lifecycle import register, unregister
from project_import import import_project,list_projects,stage_image,submit_project_shots,delete_project,import_frame_sequence,project_media_path,MAX_ZIP
from update_hub import announce,current,download_path,stage_verified_update,check_official_update,stage_official_update
from install import is_elevated

APP=Path(__file__).resolve().parent
CFG=Path.home()/'.renderfarm_studio_unified_alpha08'/'config.json'
OLD_CFG=Path.home()/'.renderfarm_studio_unified_alpha07'/'config.json'
OLDER_CFG=Path.home()/'.renderfarm_studio_unified_alpha06'/'config.json'
SUPPORT_URL='https://buymeacoffee.com/dampfradlabs'
PROJECT_URL='https://github.com/derstyle/RenderFarm-Studio'
DEFAULT={'role':None,'shared_root':'','station_id':'rf'+uuid.uuid4().hex[:12], 'station_name':'Renderstation','onboarded':False,'model_policy':'manual','comfy_path':'','comfy_port':0,'comfy_autostart':False,'station_paused':False,'archive_root':'','archive_type':'local','shared_models_root':'','model_download_root':'','known_farms':[],'farm_history':{},'farm_preferences':{}}

def load_cfg():
    data=load_json(CFG,None)
    if data is None:
        previous=load_json(OLD_CFG,None)
        if previous is None:previous=load_json(OLDER_CFG,{}) or {}
        data={key:value for key,value in previous.items() if key in DEFAULT}
    data={**DEFAULT,**data}
    # Never inherit automatic GPU process startup from older builds.
    data['comfy_autostart']=False
    data['station_paused']=data.get('station_paused') is True
    try:data['comfy_port']=valid_port(data.get('comfy_port'))
    except ValueError:data['comfy_port']=0
    if not isinstance(data.get('farm_history'),dict):data['farm_history']={}
    if not isinstance(data.get('farm_preferences'),dict):data['farm_preferences']={}
    # Never reconnect to the external transfer folder after an update.
    if is_transfer_path(data.get('shared_root')):
        data.update(shared_root='',onboarded=False)
    for key in ('archive_root','shared_models_root','model_download_root','comfy_path'):
        if is_transfer_path(data.get(key)):data[key]=''
    data['known_farms']=[p for p in (data.get('known_farms') or []) if isinstance(p,str) and not is_transfer_path(p)]
    for key,prefs in list(data['farm_preferences'].items()):
        if is_transfer_path(key) or not isinstance(prefs,dict):data['farm_preferences'].pop(key);continue
        for name in ('archive_root','shared_models_root','model_download_root'):
            if is_transfer_path(prefs.get(name)):prefs[name]=''
    if data.get('shared_root'):
        key=farm_key(data['shared_root'])
        if key not in data['farm_preferences']:
            data['farm_preferences'][key]={k:data.get(k,'') for k in ('archive_root','archive_type','shared_models_root','model_download_root')}
    if data.get('shared_root'):
        data['known_farms']=[data['shared_root']]+[p for p in data['known_farms'] if farm_key(p)!=farm_key(data['shared_root'])]
    return data
CONFIG=load_cfg()
# Read-only discovery, never overwrite a user-selected path.
if not CONFIG.get('comfy_path'):
    _auto_comfy=discover()
    if _auto_comfy:CONFIG['comfy_path']=str(_auto_comfy)
# Read-only NAS model search: prefer user's existing explicit selection.
if not CONFIG.get('shared_models_root') and CONFIG.get('shared_root'):
    _proposals=suggested_shared_model_dirs(CONFIG['shared_root'])
    if len(_proposals)==1:CONFIG['shared_models_root']=_proposals[0]
# persist station identity even before initial setup
atomic_json(CFG,CONFIG)
C_LOCK=threading.RLock()
WORKER=Worker(lambda:{**CONFIG,'_inventory':inventory(LAST_HARDWARE['value'])})
COMFY_MANAGER=ComfyManager()
DOWNLOAD_MANAGER=DownloadManager()
MODEL_LIBRARY=ModelLibrary(CFG.parent/'model_library')
SESSIONS=Sessions(CFG.parent)
# Hardware is inventory, not a heartbeat.  Detect once per app process;
# `/api/hardware?refresh=1` is the user-triggered refresh endpoint.
LAST_HARDWARE={'value':None}
LAST_PREFLIGHT={'checked_at':0,'profiles':{}}
MODEL_INVENTORY_CACHE={'key':None,'at':0,'data':None}
PRESENCE_PROBE={'key':None,'at':0,'ready':False,'note':'ComfyUI-Prüfung ausstehend'}
PRESENCE_WRITE_LOCK=threading.RLock()
SHUTDOWN_LOCK=threading.RLock()
SHUTTING_DOWN=threading.Event()
SERVICE_INFO={}
SERVER_REF={'server':None}
UPDATE_LOCK=threading.Lock()
UPDATE_DRAINING=threading.Event()
UPDATE_PROCESS=None
STATION_START_LOCK=threading.RLock()

def station_action(action,nas_only=False):
    with STATION_START_LOCK:
        if action in ('start','auto') and (UPDATE_DRAINING.is_set() or (UPDATE_PROCESS is not None and UPDATE_PROCESS.poll() is None)):
            if action=='auto':return False
            raise ValueError('Update wird vorbereitet; Station startet danach wieder.')
        if CONFIG.get('role') not in ('worker','solo'):raise ValueError('Worker nur in Rolle Renderstation/Solo')
        if action=='auto':
            if CONFIG.get('role')!='worker' or not CONFIG.get('onboarded') or not CONFIG.get('shared_root') or CONFIG.get('station_paused') or SHUTTING_DOWN.is_set():return False
            if WORKER.running():return not WORKER.stop.is_set()
        elif action=='stop':
            CONFIG['station_paused']=True
            atomic_json(CFG,CONFIG)
            WORKER.close();return False
        elif action!='start':raise ValueError('Aktion unbekannt')
        if not CONFIG.get('shared_root'):raise ValueError('Farm-Speicher zuerst verbinden')
        if SHUTTING_DOWN.is_set():raise ValueError('RenderFarm wird beendet')
        if WORKER.running() and WORKER.stop.is_set():raise ValueError('Pause wird noch abgeschlossen')
        if not WORKER.running() and not nas_only:
            COMFY_MANAGER.start(CONFIG.get('comfy_path',''),CONFIG.get('shared_models_root',''),CONFIG.get('comfy_port',0))
        if action=='start':
            CONFIG['station_paused']=False
            atomic_json(CFG,CONFIG)
        WORKER.start()
        return True
def cached_hardware():
    if LAST_HARDWARE['value'] is None:
        LAST_HARDWARE['value']=detect()
    return LAST_HARDWARE['value']

def model_storage_path():
    selected=CONFIG.get('model_download_root','') or CONFIG.get('shared_models_root','')
    if selected:return selected
    detected=discover(CONFIG.get('comfy_path',''))
    return str(detected/'models') if detected else ''

def station_setup_status(root):
    cfg=CONFIG.copy()
    comfy=COMFY_MANAGER.status(cfg.get('comfy_path',''),cfg.get('comfy_port',0))
    steps=[]
    if not root or not Path(root).is_dir():
        steps.append({'ok':False,'title':'Farm-Speicher verbinden','detail':'Vorhandenen lokalen/NAS-Ordner waehlen; Sender und Worker nutzen dieselbe Farm-Basis.'})
    else:
        steps.append({'ok':True,'title':'Farm-Speicher verbunden','detail':'Ordner vorhanden. Fuer Mehrrechnerbetrieb Schreibrechte auf beiden PCs pruefen.'})
    steps.append({'ok':bool(comfy.get('found')),'title':'ComfyUI-Installation erkennen',
                  'detail':comfy.get('path') or (comfy.get('url')+' antwortet; Installationspfad optional' if comfy.get('reachable') else 'ComfyUI Desktop/Portable nicht erkannt. Lokale Instanz starten oder Pfad wählen.')})
    steps.append({'ok':bool(comfy.get('reachable')),'title':'ComfyUI laeuft lokal',
                  'detail':comfy.get('detail','ComfyUI prüfen'),'action':'comfy_help' if not comfy.get('reachable') else None})
    path=cfg.get('shared_models_root','')
    if path:
        steps.append({'ok':bool(shared_models_dir(path)),'title':'Gemeinsame Modelle',
                      'detail':'Gemeinsamer Modellordner erreichbar' if shared_models_dir(path) else 'NAS-Modellordner nicht erreichbar; Laufwerksverbindung pruefen.'})
    else:
        steps.append({'ok':True,'title':'Modelle',
                      'detail':'Lokale ComfyUI-Modelle verwenden oder optional einen NAS-Modellordner verbinden.'})
    if not path:
        suggestions=suggested_shared_model_dirs(root)
        if suggestions:
            steps.append({'ok':True,'title':'NAS-Modelle gefunden',
                          'detail':'Vorhandene Ordner in der Nähe der Farm: '+', '.join(suggestions[:2])+'; unter Modelle & Installation übernehmen.'})
    fresh=bool(time.monotonic()-LAST_PREFLIGHT['checked_at']<300 and LAST_PREFLIGHT.get('url')==comfy.get('url'))
    ready_5b=fresh and bool(LAST_PREFLIGHT['profiles'].get('wan22_5b',{}).get('ready'))
    if comfy.get('reachable') or comfy.get('rechecking'):
        if comfy.get('rechecking'):
            note='Letzte API-Verbindung bekannt; erneute Prüfung läuft. Keine neue Renderfreigabe.'
        elif fresh:
            note=LAST_PREFLIGHT['profiles'].get('wan22_5b',{}).get('detail','Noch nicht geprueft')
        else:
            note='Automatische Prüfung bei aktivierter Station; alternativ ComfyUI / Modelle prüfen anklicken.'
        steps.append({'ok':ready_5b,'title':'Wan 2.2 5B · Modell & Nodes geprueft','detail':note})
    last_models=LAST_PREFLIGHT['profiles'].get('wan22_5b',{}).get('models',[]) if fresh else []
    if path:
        for kind,name in [('diffusion_models','wan2.2_ti2v_5B_fp16.safetensors'),('text_encoders','umt5_xxl_fp8_e4m3fn_scaled.safetensors'),('vae','wan2.2_vae.safetensors')]:
            try:
                base=shared_models_dir(path);file=base/kind/name if base else None;on_nas=bool(file and file.is_file() and file.stat().st_size>1024*1024)
            except OSError:on_nas=False
            api_state=next((m['state'] for m in last_models if m['name']==name),'unverified')
            steps.append({'ok':api_state=='recognized','title':name,'detail':('NAS-Datei vorhanden' if on_nas else 'NAS-Datei nicht bestätigt')+' · '+{'recognized':'ComfyUI erkennt Namen','missing':'ComfyUI meldet Datei nicht','unverified':'API-Prüfung ausstehend'}[api_state]})
    steps.append({'ok':WORKER.running() and not WORKER.stop.is_set(),'title':'Renderstation aktiviert','action':'worker_toggle',
                  'detail':'Pause angefordert – aktiver Job endet sicher' if WORKER.running() and WORKER.stop.is_set() else 'Worker aktiv – klicken zum Pausieren' if WORKER.running() else 'Station starten – hier klicken'})
    return {'steps':steps,'ready_to_render':bool(root and comfy.get('reachable') and WORKER.running() and not WORKER.stop.is_set() and ready_5b),
            'comfy':comfy,'note':'Modelle und Nodes geprüft bedeutet noch keinen bestätigten GPU-Rendertest.'}

def respond(handler,code,data,cookie=None):
    raw=json.dumps(data,ensure_ascii=False).encode('utf-8')
    handler.send_response(code)
    if cookie:handler.send_header('Set-Cookie',cookie)
    handler.send_header('Referrer-Policy','no-referrer')
    for k,v in [('Content-Type','application/json; charset=utf-8'),('Content-Length',str(len(raw))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff')]:handler.send_header(k,v)
    handler.end_headers();handler.wfile.write(raw)

def safe_farm_profile(root):
    try:return profile(root) if root else None
    except (OSError,ValueError):return None

def known_farms_public(cfg):
    out=[];seen=set()
    for folder in cfg.get('known_farms',[])[:25]:
        if not isinstance(folder,str):continue
        key=farm_key(folder)
        if key in seen:continue
        seen.add(key)
        data=safe_farm_profile(folder)
        meta=cfg.get('farm_history',{}).get(key,{})
        if not isinstance(meta,dict):meta={}
        out.append({'path':folder,'reachable':data is not None,'profile':data,
                    'last_visited':meta.get('last_visited',''),'name':meta.get('name','')})
    return out

def remember_farm(folder):
    key=farm_key(folder)
    paths=[p for p in CONFIG.get('known_farms',[]) if isinstance(p,str) and farm_key(p)!=key]
    CONFIG['known_farms']=([folder]+paths)[:25]
    history=CONFIG.setdefault('farm_history',{})
    data=safe_farm_profile(folder) or {}
    history[key]={'last_visited':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'name':data.get('name') or Path(folder).name}
    keep={farm_key(p) for p in CONFIG['known_farms']}
    CONFIG['farm_history']={k:v for k,v in history.items() if k in keep}

def sync_identity(user):
    if not user:return
    name=str(user.get('name') or 'Mitglied').strip()[:40]
    if name and CONFIG.get('station_name')!=name:
        with C_LOCK:
            CONFIG['station_name']=name
            atomic_json(CFG,CONFIG)

def cached_model_inventory(cfg):
    key=tuple(cfg.get(k,'') for k in ('shared_root','comfy_path','shared_models_root','model_download_root','role'))
    cache=MODEL_INVENTORY_CACHE
    if cache['key']!=key or time.monotonic()-cache['at']>=45:
        root=discover(cfg.get('comfy_path',''))
        desk=desktop_info()
        data=farm_model_inventory(root,cfg.get('shared_models_root'),cfg.get('model_download_root'),desk['model_roots'],MODEL_LIBRARY.public()['models'])
        cache.update(key=key,at=time.monotonic(),data=data,checked_at=time.strftime('%Y-%m-%dT%H:%M:%S+00:00',time.gmtime()))
    return cache['data']

FARM_LOCAL_KEYS=('archive_root','archive_type','shared_models_root','model_download_root')
def keep_farm_preferences():
    old=CONFIG.get('shared_root','')
    if old:
        CONFIG.setdefault('farm_preferences',{})[farm_key(old)]={k:CONFIG.get(k,'') for k in FARM_LOCAL_KEYS}

def activate_farm(base):
    """Store per-station choices for old farm, restore new farm choices.
    Nothing is moved or removed from either Farm. Only the local profile changes.
    """
    old=CONFIG.get('shared_root','')
    keep_farm_preferences()
    if old and old!=base and not WORKER.running() and not WORKER.active_job:
        leave_farm(old,CONFIG['station_id'])
    CONFIG['shared_root']=base
    prefs=CONFIG.setdefault('farm_preferences',{}).get(farm_key(base))
    if prefs is None:
        folder=Path(base)/'Archiv'
        hints=suggested_shared_model_dirs(base)
        prefs={'archive_root':str(folder) if folder.is_dir() else '',
               'archive_type':'nas' if str(base).startswith('\\') else 'local',
               'shared_models_root':hints[0] if len(hints)==1 else '',
               'model_download_root':''}
    for k in FARM_LOCAL_KEYS:CONFIG[k]=prefs.get(k,'')
    keep_farm_preferences()
    remember_farm(base)

# Liveness never waits for GPU probing, model inventory scans or job cleanup.
def presence_probe_key(cfg):
    return tuple(cfg.get(k) for k in ('shared_root','station_id','role','comfy_path','comfy_port','shared_models_root','model_download_root'))

def presence_probe_loop():
    while not SHUTTING_DOWN.is_set():
        cfg=CONFIG.copy();root=cfg.get('shared_root','');key=presence_probe_key(cfg)
        if cfg.get('onboarded') and root and cfg.get('role') in ('worker','solo'):
            try:
                if WORKER.running() and not WORKER.stop.is_set():
                    if PRESENCE_PROBE.get('key')!=key or time.monotonic()-PRESENCE_PROBE['at']>=(35 if PRESENCE_PROBE['ready'] else 10):
                        comfy=COMFY_MANAGER.status(cfg.get('comfy_path',''),cfg.get('comfy_port',0))
                        d=cached_preflight('wan22_5b',base=comfy['url']) if comfy.get('reachable') else {'ready':False,'detail':'ComfyUI nicht erreichbar'}
                        if key==presence_probe_key(CONFIG):
                            PRESENCE_PROBE.update(key=key,at=time.monotonic(),ready=bool(d.get('ready')),note=d.get('detail','Modellstatus unbekannt'))
                            LAST_PREFLIGHT.update(checked_at=time.monotonic(),profiles={'wan22_5b':d},url=comfy.get('url',''))
                else:PRESENCE_PROBE.update(key=None,at=0,ready=False,note='Worker pausiert')
            except Exception:
                PRESENCE_PROBE.update(key=None,at=0,ready=False,note='ComfyUI-Prüfung fehlgeschlagen')
            try:cached_model_inventory(cfg)
            except Exception:pass  # No inventory scan may terminate liveness.
        SHUTTING_DOWN.wait(5)

def farm_cleanup_loop():
    while not SHUTTING_DOWN.is_set():
        root=CONFIG.get('shared_root','')
        if CONFIG.get('onboarded') and root:
            try:retry_pending_cleanup(root,WORKER.active_job,limit=2)
            except (ValueError,OSError):pass
        SHUTTING_DOWN.wait(60)

def presence_loop():
    while not SHUTTING_DOWN.is_set():
        cfg=CONFIG.copy();root=cfg.get('shared_root','')
        if cfg.get('onboarded') and root:
            try:
                running=WORKER.running() and not WORKER.stop.is_set()
                probe=PRESENCE_PROBE.copy();cache=MODEL_INVENTORY_CACHE.copy()
                valid=probe['key']==presence_probe_key(cfg) and time.monotonic()-probe['at']<=75
                ready=bool(running and valid and probe['ready'])
                note='Sender online' if cfg['role']=='sender' else 'Worker pausiert' if not running else probe['note'] if valid else 'ComfyUI-Prüfung läuft / ausstehend'
                cachekey=tuple(cfg.get(k,'') for k in ('shared_root','comfy_path','shared_models_root','model_download_root','role'))
                models=cache['data'] if cfg['role'] in ('worker','solo') and cache['key']==cachekey and time.monotonic()-cache['at']<=120 else None
                with PRESENCE_WRITE_LOCK:
                    if not SHUTTING_DOWN.is_set() and presence_probe_key(cfg)==presence_probe_key(CONFIG):
                        write_presence(root,cfg['station_id'],cfg['station_name'],cfg['role'],running,WORKER.active_job,ready,note,models,cache.get('checked_at') if models is not None else None)
            except (ValueError,OSError,TypeError,KeyError):pass
        SHUTTING_DOWN.wait(7)

def graceful_shutdown():
    """Never stop a live render; pause idle workers, remove presence, close HTTP server."""
    with SHUTDOWN_LOCK:
        if SHUTTING_DOWN.is_set():return False,'RenderFarm wird bereits beendet'
        if MODEL_LIBRARY.busy or DOWNLOAD_MANAGER.status().get('state')=='downloading':return False,'Modellimport oder Download läuft. Bitte erst abschließen.'
        if WORKER.active_job:return False,'Lokaler Worker verarbeitet Renderjob '+str(WORKER.active_job)[:10]+'. Bitte Storno anfordern und ComfyUI-Queue lokal pruefen. Alte Farm-Eintraege allein blockieren das Update nicht.'
        WORKER.close()
        if WORKER.thread and WORKER.thread.is_alive():WORKER.thread.join(timeout=4)
        if WORKER.active_job or WORKER.running():return False,'Worker ist noch aktiv. RenderFarm bleibt offen.'
        SHUTTING_DOWN.set()
        root=CONFIG.get('shared_root','')
        if root:
            try:
                with PRESENCE_WRITE_LOCK:mark_offline(root,CONFIG['station_id'])
            except (ValueError,OSError):pass
        server=SERVER_REF.get('server')
        if server:threading.Thread(target=server.shutdown,name='rf-shutdown',daemon=True).start()
        return True,'RenderFarm wird beendet. NAS-Auftraege und Modelle bleiben erhalten.'

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def _local_only(self):
        host=self.headers.get('Host','').split(':')[0].strip('[]')
        if host not in ('127.0.0.1','localhost','::1'):return False
        origin=self.headers.get('Origin')
        if origin and not re.fullmatch(r'http://(?:127\.0\.0\.1|localhost|\[::1\]):\d+',origin):return False
        return True
    def _user(self):
        return SESSIONS.get(self.headers.get('Cookie',''))
    def _redirect(self,url,cookie=None):
        self.send_response(303)
        self.send_header('Location',url)
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        if cookie:self.send_header('Set-Cookie',cookie)
        self.send_header('Content-Length','0')
        self.end_headers()
    def _login_error(self,detail):
        message=html.escape(str(detail)[:350])
        raw=('<!doctype html><html lang="de"><meta charset="utf-8"><title>Login fehlgeschlagen</title>'
             '<body style="font:16px system-ui;background:#081022;color:#eaf3ff;max-width:680px;margin:70px auto">'
             '<h1>Anmeldung nicht abgeschlossen</h1><p>'+message+'</p><p><a style="color:#54e3ef" href="/">Zurück zur RenderFarm</a></p></body></html>').encode()
        self.send_response(400);self.send_header('Content-Type','text/html; charset=utf-8')
        self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(raw)))
        self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        if not self._local_only():return respond(self,403,{'error':'Nur lokaler Zugriff erlaubt'})
        path=urlparse(self.path).path
        if path=='/api/build-info':
            return respond(self,200,{'product':'renderfarm-studio','version':'0.9.25-unified','install_dir':str(APP),'instance':SERVICE_INFO.get('instance')})
        if path=='/api/auth/status':
            user=self._user()
            sync_identity(user)
            return respond(self,200,{'signed_in':bool(user),'user':user,'options':{
                'local':True,'google':google_available(),'apple':False,'github':False},
                'note':'Lokales Profil ist keine verifizierte Online-Identität. Google erfordert eine registrierte App. Apple benötigt einen sicheren HTTPS-Anmeldedienst.'})
        if path=='/auth/google/start':
            try:
                if not google_available():raise ValueError('Google-Anmeldung ist noch nicht eingerichtet. Siehe LOGIN_SETUP.md.')
                client_id=google_client_id()
                remember=parse_qs(urlparse(self.path).query).get('remember',['0'])[0]=='1'
                url=SESSIONS.begin_google(client_id,f'http://127.0.0.1:{self.server.server_port}/auth/google/callback',remember)
                return self._redirect(url)
            except (ValueError,OSError) as e:return self._login_error(e)
        if path=='/auth/google/callback':
            query=parse_qs(urlparse(self.path).query)
            if 'error' in query:return self._login_error('Anmeldung abgebrochen oder von Google abgelehnt')
            try:
                token,remember=SESSIONS.finish_google(google_client_id(),query.get('state',[''])[0],query.get('code',[''])[0])
                sync_identity(SESSIONS.get(f'renderfarm_local_session={token}'))
                return self._redirect('/',cookie_header(token,remember))
            except Exception as e:return self._login_error('Google-Anmeldung nicht möglich: '+str(e))
        if path.startswith('/api/') and not self._user():
            return respond(self,401,{'error':'Bitte zuerst anmelden'})
        if path=='/api/update/check':
            if platform.system()!='Windows':return respond(self,200,{'notice':None,'status':'unsupported'})
            return respond(self,200,check_official_update('0.9.25'))
        if path=='/api/update/download':
            try: source,meta=download_path(CONFIG['shared_root'])
            except (OSError,ValueError) as ex:return respond(self,404,{'error':str(ex)})
            self.send_response(200)
            self.send_header('Content-Type','application/zip')
            self.send_header('Content-Disposition','attachment; filename="'+source.name+'"')
            self.send_header('Content-Length',str(source.stat().st_size))
            self.send_header('Cache-Control','no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            self.end_headers()
            with source.open('rb') as f:
                while part:=f.read(1024**2):self.wfile.write(part)
            return
        if path=='/api/farm/chat/history':
            root=CONFIG.get('shared_root','')
            before=parse_qs(urlparse(self.path).query).get('before',[None])[0]
            try:messages=list_messages(root,limit=80,before=before)
            except ValueError as ex:return respond(self,400,{'error':str(ex)})
            return respond(self,200,{'chat':messages,'shared_root':root})
        if path=='/api/project/list':
            root=CONFIG.get('shared_root','')
            try:return respond(self,200,{'projects':list_projects(root)})
            except (OSError,ValueError) as exc:return respond(self,400,{'error':'Projektliste: '+str(exc)[:240]})
        if path=='/api/project/media':
            from urllib.parse import quote
            q=parse_qs(urlparse(self.path).query)
            try:
                source=project_media_path(CONFIG.get('shared_root',''),q.get('project_id',[''])[0],q.get('file',[''])[0])
                size=source.stat().st_size
                stream=source.open('rb')
            except (OSError,ValueError,TypeError) as exc:return respond(self,404,{'error':str(exc)[:240]})
            with stream:
                self.send_response(200)
                self.send_header('Content-Type','application/octet-stream')
                self.send_header('Content-Disposition',"attachment; filename*=UTF-8''"+quote(source.name,safe=''))
                self.send_header('Content-Length',str(size));self.send_header('Cache-Control','no-store')
                self.send_header('X-Content-Type-Options','nosniff');self.end_headers()
                while part:=stream.read(1024**2):self.wfile.write(part)
            return
        if path=='/api/activity':
            root=CONFIG.get('shared_root','')
            members=list_members(root)
            return respond(self,200,{'jobs':list_jobs(root,limit=500),'nodes':list_nodes(root),
                'members':members,'model_members':list_model_members(root,members),'farm_profile':safe_farm_profile(root),
                'update_notice':current(root),'worker_running':WORKER.running(),
                'worker_pause_pending':WORKER.running() and WORKER.stop.is_set(),
                'active_job':WORKER.active_job,'monitor_job':WORKER.monitor_job,'worker_error':WORKER.last_error,'station_setup':station_setup_status(root),
                'station_id':CONFIG.get('station_id'),'shared_root':root,
                'chat':list_messages(root,limit=40),'server_time':__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat()})
        if path=='/api/state':
            root=CONFIG['shared_root']
            members=list_members(root)
            h={**cached_hardware(),'comfy_reachable':COMFY_MANAGER.status(CONFIG.get('comfy_path',''),CONFIG.get('comfy_port',0))['reachable']};data={'config':CONFIG,'hardware':h,'models':recommendations(h),'worker_running':WORKER.running(),'worker_pause_pending':WORKER.running() and WORKER.stop.is_set(),'worker_error':WORKER.last_error,'active_job':WORKER.active_job,'monitor_job':WORKER.monitor_job,'jobs':list_jobs(root),'nodes':list_nodes(root),'members':members,'model_members':list_model_members(root,members),'farm_profile':safe_farm_profile(root),'known_farms':known_farms_public(CONFIG),'chat':list_messages(root),'version':'0.9.25-unified','mode':'PRIVATER COMMUNITY-TEST – LOGIN','comfy':COMFY_MANAGER.status(CONFIG.get('comfy_path',''),CONFIG.get('comfy_port',0)),'model_catalog':catalog_public(discover(CONFIG.get('comfy_path','')),CONFIG.get('shared_models_root','')),'model_download':DOWNLOAD_MANAGER.status(),'storage_capacity':{'farm':capacity(root),'archive':capacity(CONFIG.get('archive_root','')),'models':capacity(model_storage_path())},'storage_providers':PROVIDERS,'support':{'url':SUPPORT_URL,'label':'Dampfrad Labs'},'project_url':PROJECT_URL,'projects':list_projects(root), 'update_notice':current(root),
                 'station_setup':station_setup_status(root)}
            return respond(self,200,data)
        if path in ('/api/learning/review','/api/learning/projects'):
            try:
                root=CONFIG.get('shared_root','')
                if path.endswith('/projects'):return respond(self,200,{'projects':learning_projects(root)})
                q=parse_qs(urlparse(self.path).query)
                return respond(self,200,{'review':review_get(root,q.get('id',[''])[0])})
            except (OSError,ValueError,TypeError) as exc:return respond(self,400,{'error':str(exc)[:240]})
        if path=='/api/results':
            q=parse_qs(urlparse(self.path).query)
            try:
                return respond(self,200,list_results(CONFIG.get('shared_root',''),q.get('q',[''])[0],
                    q.get('media',['all'])[0],q.get('page',['1'])[0],24,q.get('order',['newest'])[0]))
            except (OSError,ValueError,TypeError) as exc:return respond(self,400,{'error':str(exc)[:240]})
        if path=='/api/results/detail':
            q=parse_qs(urlparse(self.path).query)
            try:
                _,meta=get_result(CONFIG.get('shared_root',''),q.get('id',[''])[0])
                return respond(self,200,{'result':meta})
            except (OSError,ValueError,TypeError) as exc:return respond(self,404,{'error':str(exc)[:240]})
        if path.startswith('/api/result/'):
            from urllib.parse import quote
            jid=path.split('/')[-1]
            try:
                result,meta=get_result(CONFIG.get('shared_root',''),jid)
                stream=result.open('rb')
                size=os.fstat(stream.fileno()).st_size
            except (OSError,ValueError,TypeError) as exc:return respond(self,404,{'error':str(exc)[:240]})
            with stream:
                try:start,end,partial=byte_range(self.headers.get('Range'),size)
                except ValueError:
                    self.send_response(416);self.send_header('Content-Range',f'bytes */{size}')
                    self.send_header('Content-Length','0');self.end_headers();return
                inline=parse_qs(urlparse(self.path).query).get('inline',['0'])[0]=='1'
                length=end-start+1
                self.send_response(206 if partial else 200)
                self.send_header('Content-Type',MIME[result.suffix.lower()])
                self.send_header('X-Content-Type-Options','nosniff')
                self.send_header('Cache-Control','private, no-store')
                self.send_header('Accept-Ranges','bytes')
                self.send_header('Content-Length',str(length))
                self.send_header('Content-Disposition',('inline' if inline else 'attachment')+"; filename*=UTF-8''"+quote(meta['download_name'],safe=''))
                if partial:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
                self.end_headers();stream.seek(start)
                try:
                    while length:
                        chunk=stream.read(min(length,1024*1024))
                        if not chunk:break
                        self.wfile.write(chunk);length-=len(chunk)
                except (BrokenPipeError,ConnectionResetError):pass
            return
        if path=='/api/storage-providers':return respond(self,200,{'providers':PROVIDERS,'archive_root':CONFIG.get('archive_root',''),'archive_type':CONFIG.get('archive_type','local'),'farm_capacity':capacity(CONFIG.get('shared_root',''))})
        if path=='/api/model-library':
            data=MODEL_LIBRARY.public()
            resources=inventory(LAST_HARDWARE['value'])
            nodes=list_nodes(CONFIG.get('shared_root',''))
            stations=[{'name':CONFIG.get('station_name','Lokal'),'local':True,'resources':resources}]
            stations += [{'name':str(n.get('hostname','Station'))[:100],'local':False,'resources':n.get('inventory') if isinstance(n.get('inventory'),dict) else {}} for n in nodes if n.get('fresh') and n.get('online') and n.get('station')!=CONFIG.get('station_id')]
            for m in data['models']:
                m['compatibility']=[{'name':n['name'],'local':n['local'],**assess(m['requirements'],n['resources'])} for n in stations]
            return respond(self,200,data)
        if path=='/api/model-catalog':return respond(self,200,{'catalog':catalog_public(discover(CONFIG.get('comfy_path','')),CONFIG.get('shared_models_root','')),'download':DOWNLOAD_MANAGER.status()})
        if path=='/api/hardware':
            if 'refresh=1' in urlparse(self.path).query:LAST_HARDWARE.update(value=None)
            h=cached_hardware();return respond(self,200,{'hardware':h,'models':recommendations(h),'checked_at':time.time()})
        if path=='/api/preflight':
            comfy=COMFY_MANAGER.status(CONFIG.get('comfy_path',''),CONFIG.get('comfy_port',0))
            profiles={p:cached_preflight(p,base=comfy['url']) if comfy['reachable'] else {'ready':False,'detail':comfy['detail']} for p in ('wan22_5b','wan21_gguf')}
            LAST_PREFLIGHT.update(checked_at=time.monotonic(),profiles=profiles,url=comfy['url'])
            return respond(self,200,{'profiles':profiles,'comfy':comfy,'station_setup':station_setup_status(CONFIG.get('shared_root',''))})
        if path=='/':path='/index.html'
        if path.startswith('/assets/'):
            p=(APP/'web'/path.lstrip('/')).resolve()
        elif path=='/index.html':p=APP/'web'/'index.html'
        else:return respond(self,404,{'error':'Unbekannter Pfad'})
        try:
            if not p.is_relative_to((APP/'web').resolve()) or not p.is_file():raise OSError()
            data=p.read_bytes()
        except OSError:return respond(self,404,{'error':'Datei fehlt'})
        m='text/html' if p.suffix=='.html' else 'image/png' if p.suffix=='.png' else 'text/plain'
        self.send_response(200);self.send_header('Content-Type',m);self.send_header('Content-Length',str(len(data)));self.send_header('X-Content-Type-Options','nosniff');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
    def do_POST(self):
        if not self._local_only():return respond(self,403,{'error':'Nur lokaler Zugriff erlaubt'})
        try:size=int(self.headers.get('Content-Length','0'))
        except ValueError:return respond(self,400,{'error':'Dateigröße ungueltig'})
        path=urlparse(self.path).path
        binary=path in ('/api/upload','/api/project/import','/api/update/announce')
        max_size=MAX_ZIP if path in ('/api/project/import','/api/update/announce') else 32*1024*1024
        if size<=0 or size>max_size:return respond(self,413,{'error':'Ungültige Dateigröße (Projekt/Update max. 256 MiB)'})
        if binary:
            if path=='/api/upload':
                if self.headers.get('Content-Type','').split(';')[0].lower() not in ('image/png','image/jpeg','image/webp','application/octet-stream'):
                    pass # Legacy image upload checks content signatures below.
            elif self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/zip':
                return respond(self,415,{'error':'ZIP-Datei erforderlich'})
        elif self.headers.get('Content-Type','').split(';')[0].strip().lower()!='application/json':
            return respond(self,415,{'error':'JSON Content-Type erforderlich'})
        if path=='/api/service/shutdown':
            import secrets
            provided=self.headers.get('X-RenderFarm-Control','')
            expected=SERVICE_INFO.get('control_token','')
            if not expected or not secrets.compare_digest(provided,expected):
                return respond(self,403,{'error':'Nur der lokale RenderFarm-Dienstmanager darf diese Funktion nutzen.'})
            self.rfile.read(size)
            ok,note=graceful_shutdown()
            return respond(self,200 if ok else 409,{'ok':ok,'note':note,'error':note if not ok else None})
        if path=='/api/auth/login-local':
            try:
                payload=json.loads(self.rfile.read(size))
                remember=payload.get('remember') is True
                token=SESSIONS.local(payload.get('name',''),remember)
                user=SESSIONS.get(f'renderfarm_local_session={token}')
                sync_identity(user)
                return respond(self,200,{'ok':True,'user':user},cookie_header(token,remember))
            except (ValueError,TypeError) as e:return respond(self,400,{'error':str(e)})
        if path=='/api/auth/logout':
            with STATION_START_LOCK:
                WORKER.close()
            SESSIONS.logout(self.headers.get('Cookie',''))
            return respond(self,200,{'ok':True},cookie_header(clear=True))
        if not self._user():return respond(self,401,{'error':'Bitte zuerst anmelden'})
        if path in ('/api/project/import','/api/update/announce'):
            root=CONFIG.get('shared_root','')
            if not root:return respond(self,400,{'error':'Farm-Speicher fehlt'})
            if CONFIG.get('role') not in ('sender','solo'):
                return respond(self,403,{'error':'Nur Sender oder Solo duerfen Pakete bereitstellen'})
            temp=None;phase='Datei empfangen'
            try:
                with tempfile.NamedTemporaryFile(prefix='rf-upload-',suffix='.zip',delete=False) as tmp:
                    temp=Path(tmp.name)
                    remaining=size
                    while remaining:
                        buf=self.rfile.read(min(1024**2,remaining))
                        if not buf:raise ValueError('Upload unvollstaendig')
                        tmp.write(buf);remaining-=len(buf)
                phase='Projekt auf Farm-Speicher importieren' if path=='/api/project/import' else 'Update-Paket prüfen'
                if path=='/api/project/import':
                    from urllib.parse import unquote
                    filename=unquote(self.headers.get('X-File-Name','Projekt.zip'))
                    result=import_project(root,temp,filename)
                    return respond(self,200,{'ok':True,'project':result})
                version=self.headers.get('X-RenderFarm-Version','')
                notes=self.headers.get('X-Update-Notes','')
                result=announce(root,temp,version,notes)
                return respond(self,200,{'ok':True,'update':result})
            except (ValueError,OSError,TypeError) as exc:
                return respond(self,400,{'error':phase+': '+str(exc)[:260]})
            finally:
                if temp:
                    try:temp.unlink(missing_ok=True)
                    except OSError:pass
        if path=='/api/upload':
            root=CONFIG['shared_root']
            if not root:return respond(self,400,{'error':'Farm-Speicher fehlt'})
            ext=self.headers.get('X-File-Ext','.png').lower()
            if ext not in ('.png','.jpg','.jpeg','.webp'):return respond(self,400,{'error':'Nur Bilder erlaubt'})
            blob=self.rfile.read(size)
            check={'.png':blob[:8]==b'\x89PNG\r\n\x1a\n','.jpg':blob[:3]==b'\xff\xd8\xff','.jpeg':blob[:3]==b'\xff\xd8\xff','.webp':blob[:4]==b'RIFF' and blob[8:12]==b'WEBP'}
            if not check[ext]:return respond(self,400,{'error':'Dateiformat stimmt nicht'})
            token=uuid.uuid4().hex;dir=ensure(root)/'assets'/token;dir.mkdir(parents=True,exist_ok=True)
            (dir/('reference'+ext)).write_bytes(blob)
            # stage key is used by job submit; clean only on explicit request
            return respond(self,200,{'asset_id':token,'filename':'reference'+ext})
        try:payload=json.loads(self.rfile.read(size))
        except (ValueError,UnicodeDecodeError):return respond(self,400,{'error':'Ungültiges JSON'})
        try:
            if path=='/api/update/install':
                global UPDATE_PROCESS
                if platform.system()!='Windows' or is_elevated():raise ValueError('Automatisches Update nur als normaler Windows-Benutzer.')
                if payload.get('confirmed') is not True:raise ValueError('Lokale Zustimmung erforderlich')
                if MODEL_LIBRARY.busy or DOWNLOAD_MANAGER.status().get('state')=='downloading':raise ValueError('Modellimport/Download zuerst abschliessen.')
                abort_job=payload.get('abort_active') is True
                if WORKER.active_job and not abort_job:raise ValueError('Renderjob aktiv. Alternativ Renderjob abbrechen & aktualisieren wählen.')
                with UPDATE_LOCK:
                    if UPDATE_PROCESS is not None and UPDATE_PROCESS.poll() is None:raise ValueError('Update laeuft bereits')
                    root=CONFIG.get('shared_root','')
                    source=payload.get('source','farm')
                    version=str(payload.get('version',''));digest=payload.get('sha256')
                    if source=='github':folder=stage_official_update(version,digest,'0.9.25')
                    elif source=='farm':
                        if not root:raise ValueError('Keine Farm verbunden')
                        folder=stage_verified_update(root,version,digest,'0.9.25')
                    else:raise ValueError('Unbekannte Updatequelle')
                    if root!=CONFIG.get('shared_root') or MODEL_LIBRARY.busy or DOWNLOAD_MANAGER.status().get('state')=='downloading':raise ValueError('Farm oder Modellstatus hat sich geaendert. Update erneut bestaetigen.')
                    with STATION_START_LOCK:
                        UPDATE_DRAINING.set()
                        try:
                            if WORKER.active_job and not abort_job:raise ValueError('Renderjob aktiv. Abbruch ausdrücklich bestätigen.')
                            WORKER.close()
                            deadline=time.monotonic()+50
                            requested=set()
                            while WORKER.running() and time.monotonic()<deadline:
                                jid=WORKER.active_job
                                if jid and jid not in requested:
                                    if not abort_job:raise ValueError('Renderjob aktiv. Abbruch ausdrücklich bestätigen.')
                                    request_force_cancel(root,jid,True);requested.add(jid)
                                if WORKER.thread:WORKER.thread.join(timeout=.5)
                            if WORKER.active_job or WORKER.running():raise ValueError('Lokaler Worker antwortet noch nicht. Update nicht gestartet; Station bleibt pausiert. Bitte erneut versuchen oder RenderFarm nach lokalem Renderstopp beenden.')
                            if root!=CONFIG.get('shared_root') or MODEL_LIBRARY.busy or DOWNLOAD_MANAGER.status().get('state')=='downloading':raise ValueError('Farm oder Modellstatus hat sich geaendert.')
                            logdir=Path.home()/'RenderFarmStudioUnified'/'logs';logdir.mkdir(parents=True,exist_ok=True)
                            with (logdir/'update.log').open('a',encoding='utf-8') as log:
                                UPDATE_PROCESS=subprocess.Popen([sys.executable,str(folder/'install.py'),'--farm-update'],cwd=str(folder),stdout=log,stderr=subprocess.STDOUT)
                        finally:UPDATE_DRAINING.clear()
                return respond(self,200,{'ok':True,'note':'Offizielles Paket geprueft. Update und Neustart angestossen. Bei Fehler: logs/update.log.'})
            if path=='/api/project/start-shots':
                if CONFIG.get('role') not in ('sender','solo'):raise ValueError('Nur Sender/Solo duerfen Projekt-Shots verteilen')
                if not CONFIG.get('shared_root'):raise ValueError('Farm-Speicher fehlt')
                result=submit_project_shots(CONFIG['shared_root'],str(payload.get('project_id','')),
                    payload.get('shot_ids'),str(payload.get('worker','auto')),str(payload.get('profile','wan22_5b')),
                    str(payload.get('aspect_ratio','16:9')),str(payload.get('render_quality','balanced')))
                return respond(self,200,{'ok':not result['errors'],'result':result})
            if path=='/api/project/stage-image':
                if CONFIG.get('role') not in ('sender','solo'):raise ValueError('Projektbilder nur in Sender/Solo-Rolle bereitstellen')
                if not CONFIG.get('shared_root'):raise ValueError('Farm-Speicher fehlt')
                result=stage_image(CONFIG['shared_root'],str(payload.get('project_id','')),str(payload.get('image','')))
                return respond(self,200,{'ok':True,'reference':result})
            if path=='/api/app/quit':
                ok,note=graceful_shutdown()
                return respond(self,200 if ok else 409,{'ok':ok,'note':note,'error':note if not ok else None})
            if path=='/api/farm/profile':
                if not CONFIG.get('shared_root'):raise ValueError('Keine Farm verbunden')
                result=save_farm_profile(CONFIG['shared_root'],CONFIG['station_id'],str(payload.get('name','')),str(payload.get('description','')))
                return respond(self,200,{'ok':True,'profile':result,'note':'Farmname gespeichert. Alle Stationen in dieser Farm sehen ihn beim naechsten Statusabruf.'})
            if path=='/api/farm/create':
                if WORKER.running() or WORKER.active_job:raise ValueError('Worker und aktiven GPU-Job vor Farmwechsel sicher beenden')
                wanted=inspect_base(str(payload.get('shared_root','')).strip())
                if wanted['status']=='existing':raise ValueError('Bereits vorhandene Farm erkannt: bitte Verbinden wählen. Keine Daten verändert.')
                root=prepare_base(wanted['path'])['path']
                p=create_farm(root,CONFIG['station_id'],str(payload.get('name','')),str(payload.get('description','')),str(payload.get('category','general')))
                activate_farm(root)
                CONFIG['onboarded']=True
                atomic_json(CFG,CONFIG)
                return respond(self,200,{'ok':True,'profile':p})
            if path=='/api/farm/join':
                if WORKER.running() or WORKER.active_job:raise ValueError('Worker und aktiven GPU-Job vor Farmwechsel sicher beenden')
                root=inspect_base(str(payload.get('shared_root','')).strip())['path']
                p=join_farm(root)
                activate_farm(root)
                CONFIG['onboarded']=True
                atomic_json(CFG,CONFIG)
                return respond(self,200,{'ok':True,'profile':p})
            if path=='/api/farm/forget':
                folder=str(payload.get('shared_root','')).strip()
                if not folder:raise ValueError('Farm auswählen')
                key=farm_key(folder)
                if CONFIG.get('shared_root') and key==farm_key(CONFIG['shared_root']):raise ValueError('Aktive Farm zuerst verlassen')
                CONFIG['known_farms']=[p for p in CONFIG.get('known_farms',[]) if farm_key(p)!=key]
                CONFIG.setdefault('farm_history',{}).pop(key,None)
                atomic_json(CFG,CONFIG)
                return respond(self,200,{'ok':True,'note':'Nur aus dem Verlauf entfernt. Keine Farm-Daten gelöscht.'})
            if path=='/api/farm/leave':
                if WORKER.running() or WORKER.active_job:raise ValueError('Worker und aktiven Job zuerst sicher beenden. Keine Jobs werden gelöscht.')
                old=CONFIG.get('shared_root','')
                keep_farm_preferences()
                leave_farm(old,CONFIG['station_id'])
                CONFIG['shared_root']=''
                for k in FARM_LOCAL_KEYS:CONFIG[k]='' if k!='archive_type' else 'local'
                if payload.get('forget') is True:
                    CONFIG['known_farms']=[f for f in CONFIG.get('known_farms',[]) if farm_key(f)!=farm_key(old)]
                    CONFIG.setdefault('farm_history',{}).pop(farm_key(old),None)
                atomic_json(CFG,CONFIG)
                return respond(self,200,{'ok':True,'note':'Farm getrennt – keine NAS-Daten gelöscht'})
            if path=='/api/farm/chat':
                if not CONFIG.get('shared_root'):raise ValueError('Zuerst einer Farm beitreten')
                doc=send_message(CONFIG['shared_root'],CONFIG['station_id'],CONFIG['station_name'],payload.get('message',''))
                return respond(self,200,{'ok':True,'message':doc})
            if path=='/api/farm/inspect':
                found=inspect_base(str(payload.get('shared_root','')).strip())
                return respond(self,200,{'folder':found,'profile':safe_farm_profile(found['path']) if found['status']=='existing' else None})
            if path=='/api/pick-folder':
                purpose=str(payload.get('purpose',''))
                if purpose not in ('farm','archive','comfy','models','model_target'):raise ValueError('Unbekannter Ordnerzweck')
                initial={'farm':CONFIG.get('shared_root',''),'archive':CONFIG.get('archive_root',''),'comfy':CONFIG.get('comfy_path',''),'models':CONFIG.get('shared_models_root',''),'model_target':CONFIG.get('model_download_root','')}[purpose]
                return respond(self,200,pick_folder(initial))
            if path=='/api/settings':
                role=payload.get('role',CONFIG['role'])
                if role not in ('sender','worker','solo'):raise ValueError('Ungültige Rolle')
                shared=str(payload.get('shared_root',CONFIG['shared_root'])).strip()
                if not shared and role in ('sender','worker'):
                    raise ValueError('Gemeinsamen Farm-Ordner auswählen – Sender und Renderstation müssen denselben Ordner nutzen.')
                if not shared and role=='solo':
                    shared=CONFIG.get('shared_root','')
                    if not shared:
                        local=Path.home()/'RenderFarmStudioUnified'/'LocalFarmAlpha08'
                        if not local.is_dir() and payload.get('create_new') is not True:raise ValueError('Vorhandene Farm wählen oder lokale Farm ausdrücklich anlegen')
                        local.mkdir(parents=True,exist_ok=True)
                        shared=str(local)
                # Validate and locate EXISTING farm before touching any data. A user
                # choosing the parent of an existing farm must not get a new queue.
                found=inspect_base(shared) if shared else None
                resolved=found['path'] if found else ''
                if WORKER.running() and (resolved!=CONFIG.get('shared_root') or role!=CONFIG.get('role')):
                    raise ValueError('Worker zuerst pausieren, bevor Rolle oder Farm-Speicher geändert wird')
                if WORKER.active_job and (resolved!=CONFIG.get('shared_root') or role!=CONFIG.get('role')):
                    raise ValueError('Farmwechsel nicht erlaubt, solange ein GPU-Job aktiv ist')
                station=str(self._user().get('name') or 'Mitglied').strip()[:40]
                if found and found['status']=='new' and payload.get('create_new') is not True:raise ValueError('Keine vorhandene Farm gefunden. Neue Farm ausdrücklich bestätigen.')
                if 'archive_root' in payload:
                    archive_root=str(payload.get('archive_root','')).strip()
                    archive_type=str(payload.get('archive_type','local'))
                    if archive_type not in ARCHIVE_TYPES:raise ValueError('Archivtyp unbekannt')
                    if archive_root:archive_target(archive_root,archive_type)
                if resolved:
                    prepared=prepare_base(resolved)
                    if found['status']=='new':
                        # A new Farm gets one shared persistent ID, independent of
                        # whether members mount its NAS folder as X: or /mnt/nas.
                        if safe_farm_profile(resolved) is None or safe_farm_profile(resolved).get('legacy'):
                            create_farm(resolved,CONFIG['station_id'],str(payload.get('farm_name','')).strip() or 'Meine RenderFarm')
                    elif str(payload.get('farm_name','')).strip() and (safe_farm_profile(resolved) or {}).get('legacy'):
                        save_farm_profile(resolved,CONFIG['station_id'],str(payload['farm_name']))
                    if resolved!=CONFIG.get('shared_root'):
                        activate_farm(resolved)
                    elif not CONFIG.get('archive_root'):
                        CONFIG['archive_root']=prepared['archive']
                        CONFIG['archive_type']='nas' if str(resolved).startswith('\\') else 'local'
                    if 'archive_root' in payload:
                        CONFIG.update(archive_root=archive_root or prepared['archive'],archive_type=archive_type if archive_root else ('nas' if str(resolved).startswith('\\') else 'local'))
                with C_LOCK:
                    CONFIG.update({'role':role,'shared_root':resolved,'station_name':station,'onboarded':True})
                    keep_farm_preferences()
                    if resolved:remember_farm(resolved)
                    atomic_json(CFG,CONFIG)
                return respond(self,200,{'ok':True,'config':CONFIG,
                    'folder':prepared if resolved else None,
                    'note':('Farm wiedererkannt und verbunden. Bestehende Daten wurden nicht verändert.' if found and found['status']=='existing' else 'Farm-Struktur eingerichtet. Keine vorhandenen Daten gelöscht.')})
            if path=='/api/storage-test':
                return respond(self,200,{'result':test_farm(CONFIG.get('shared_root',''))})
            if path=='/api/learning/review':
                if not isinstance(payload,dict):raise ValueError('Ungültiges Lernjournal.')
                return respond(self,200,{'review':review_save(CONFIG.get('shared_root',''),payload.get('job_id'),
                    payload.get('ratings'),payload.get('notes'),payload.get('correction'),payload.get('approved'),
                    (self._user() or {}).get('name',''),payload.get('revision'))})
            if path=='/api/learning/manifest':
                if not isinstance(payload,dict):raise ValueError('Ungültige Projektauswahl.')
                return respond(self,200,dataset_manifest(CONFIG.get('shared_root',''),payload.get('project_id')))
            if path=='/api/result/open-folder':
                result,_=get_result(CONFIG.get('shared_root',''),str(payload.get('job_id','')))
                if platform.system()=='Windows':subprocess.Popen(['explorer.exe','/select,'+str(result)])
                elif platform.system()=='Darwin':subprocess.Popen(['open','-R',str(result)])
                else:subprocess.Popen(['xdg-open',str(result.parent)])
                return respond(self,200,{'ok':True,'note':'Ergebnisordner geöffnet.'})
            if path=='/api/archive-export':
                return respond(self,200,{'result':export_video(CONFIG['shared_root'],str(payload.get('job_id','')),CONFIG.get('archive_root',''),CONFIG.get('archive_type','local'))})
            if path=='/api/comfy':
                action=payload.get('action')
                if action=='configure':
                    hint=str(payload.get('path','')).strip()
                    reject_transfer_path(hint)
                    if hint and not discover(hint):raise ValueError('ComfyUI-Ordner nicht erkannt; bei Desktop den Pfad leer lassen und lokale Instanz starten.')
                    port=valid_port(payload.get('port',CONFIG.get('comfy_port',0)))
                    if WORKER.active_job:raise ValueError('Server während eines Renderjobs nicht wechseln')
                    flag=payload.get('autostart',False)
                    if not isinstance(flag,bool):raise ValueError('Auto-Start muss true/false sein')
                    CONFIG.update(comfy_path=hint,comfy_port=port,comfy_autostart=False)
                    LAST_PREFLIGHT.update(checked_at=0,profiles={},url='')
                    atomic_json(CFG,CONFIG)
                    return respond(self,200,{'ok':True,'comfy':COMFY_MANAGER.status(hint,port)})
                if action=='start':
                    if CONFIG.get('role') not in ('worker','solo'):raise ValueError('ComfyUI nur auf Renderstation/Solo bewusst starten')
                    return respond(self,200,{'comfy':COMFY_MANAGER.start(CONFIG.get('comfy_path',''),CONFIG.get('shared_models_root',''),CONFIG.get('comfy_port',0))})
                if action=='shared_models':
                    folder=str(payload.get('path','')).strip()
                    if folder and not shared_models_dir(folder):raise ValueError('Modellordner nicht erreichbar – NAS zuvor im System verbinden')
                    if WORKER.running():raise ValueError('Worker vor Änderung des Modellpfads pausieren')
                    CONFIG['shared_models_root']=folder;LAST_PREFLIGHT.update(checked_at=0,profiles={},url='');keep_farm_preferences();atomic_json(CFG,CONFIG)
                    return respond(self,200,{'ok':True,'shared_models_root':folder,'note':'Der Modellordner wird beim nächsten von RenderFarm gestarteten ComfyUI-Lauf eingebunden. Bereits laufendes ComfyUI ggf. neu starten.'})
                raise ValueError('ComfyUI-Aktion unbekannt')
            if path=='/api/sequence/create':
                if CONFIG.get('role') not in ('sender','solo'):raise ValueError('Bildserien nur in Sender- oder Solo-Rolle')
                if not CONFIG.get('shared_root'):raise ValueError('Farm-Speicher fehlt')
                project=import_frame_sequence(CONFIG['shared_root'],payload.get('frames'),payload.get('title','Bildsequenz'))
                return respond(self,200,{'ok':True,'project':project})
            if path=='/api/project/delete':
                if CONFIG.get('role') not in ('sender','solo'):raise ValueError('Nur Sender oder Solo koennen Projektarchive entfernen')
                return respond(self,200,delete_project(CONFIG.get('shared_root',''),str(payload.get('id',''))))
            if path=='/api/pick-model-file':return respond(self,200,pick_model_file())
            if path=='/api/model-library':
                action=payload.get('action')
                if action=='add':
                    MODEL_LIBRARY.add(str(payload.get('path','')),payload.get('title',''),payload.get('category','other'),payload.get('kind','other'),payload.get('base_model',''),payload.get('license',''),payload.get('source_url',''),payload.get('description',''),payload.get('managed') is True,payload.get('ack') is True,payload.get('requirements'))
                    return respond(self,200,{'ok':True,'note':'Modell registriert. Noch kein getesteter Renderadapter.'})
                if action in ('remove','restore','purge','unregister'):
                    if action!='unregister':
                        if WORKER.running() or WORKER.active_job:raise ValueError('Renderstation vor Änderung eigener Modellkopien pausieren')
                        status=COMFY_MANAGER.status(CONFIG.get('comfy_path',''),CONFIG.get('comfy_port',0))
                        if status.get('reachable') or status.get('managed_running'):raise ValueError('ComfyUI zuerst bewusst beenden. Kein fremder Prozess wird gestoppt.')
                        if DOWNLOAD_MANAGER.thread is not None and DOWNLOAD_MANAGER.thread.is_alive():raise ValueError('Modelldownload zuerst abschließen')
                    note=MODEL_LIBRARY.change(str(payload.get('id','')),action,payload.get('confirmed') is True)
                    return respond(self,200,{'ok':True,'note':note})
                raise ValueError('Unbekannte Modellaktion')
            if path=='/api/model-target':
                if CONFIG.get('role') not in ('worker','solo'):raise ValueError('Modellziel nur auf Renderstation konfigurieren')
                if DOWNLOAD_MANAGER.thread is not None and DOWNLOAD_MANAGER.thread.is_alive():raise ValueError('Laufenden Modelldownload erst beenden')
                if WORKER.running():raise ValueError('Renderstation vor Modellordner-Wechsel pausieren')
                dest=str(payload.get('path','')).strip()
                reject_transfer_path(dest)
                if dest:
                    folder=Path(dest).expanduser()
                    if not folder.is_dir() or not os.access(folder,os.W_OK):raise ValueError('Modell-Ziel muss ein existierender beschreibbarer Ordner sein')
                    # A custom target is also an extra model root; no files are moved.
                    comfy=discover(CONFIG.get('comfy_path',''))
                    if not comfy or folder.resolve()!=(comfy/'models').resolve():
                        CONFIG['shared_models_root']=dest
                CONFIG['model_download_root']=dest
                keep_farm_preferences()
                atomic_json(CFG,CONFIG)
                return respond(self,200,{'ok':True,'model_download_root':dest,'note':'Zielordner gespeichert. ComfyUI muss fuer externe Modellpfade von der RenderFarm neu gestartet werden; ein fremder laufender ComfyUI-Prozess wird nicht beendet.'})
            if path=='/api/model-download':
                if CONFIG['role'] not in ('worker','solo'):raise ValueError('Modelle nur auf lokaler Renderstation installieren')
                action=payload.get('action','start')
                if action=='cancel':return respond(self,200,{'download':DOWNLOAD_MANAGER.stop()})
                if action!='start':raise ValueError('Unbekannte Download-Aktion')
                d=DOWNLOAD_MANAGER.start(str(payload.get('model_id','')),discover(CONFIG.get('comfy_path','')),payload.get('license_ack') is True, CONFIG.get('model_download_root','') or None)
                return respond(self,200,{'download':d})
            if path=='/api/worker':
                action=payload.get('action')
                station_action(action,payload.get('nas_only') is True)
                return respond(self,200,{'worker_running':WORKER.running(),'pause_pending':WORKER.running() and WORKER.stop.is_set(),'note':('Pausieren vorgemerkt: aktueller GPU-Auftrag wird geschuetzt beendet' if WORKER.running() and WORKER.stop.is_set() else ('Station aktiv' if WORKER.running() else 'Station pausiert'))})
            if path=='/api/job':
                if CONFIG['role'] not in ('sender','solo','worker'):raise ValueError('Zuerst Rolle einrichten')
                if not CONFIG['shared_root']:raise ValueError('Farm-Speicher fehlt')
                kind=payload.get('kind','connectivity')
                # Stage reference uploaded separately. Rename stage dir to job id after submit.
                asset_id=payload.get('asset_id')
                if kind=='comfy_video' and (not asset_id or not re.fullmatch('[a-f0-9]{32}',asset_id)):
                    raise ValueError('Referenzbild für Videorender erforderlich')
                job=create_job(CONFIG['shared_root'],payload.get('title',''),payload.get('prompt',''),payload.get('worker','auto'),kind, payload.get('filename') if kind=='comfy_video' else None,asset_id, payload.get('profile','wan22_5b'), int(payload.get('duration_s',5)),aspect_ratio=str(payload.get('aspect_ratio','16:9')),render_quality=str(payload.get('render_quality','balanced')))
                return respond(self,200,{'job':job})
            if path=='/api/job/remove':
                if not CONFIG.get('shared_root'):raise ValueError('Farm-Speicher fehlt')
                result=remove_finished_job(CONFIG['shared_root'],str(payload.get('id','')),WORKER.active_job,payload.get('confirm_gpu_stopped') is True)
                return respond(self,200,result)
            if path=='/api/job/force-cancel':
                jid=payload.get('id');root=CONFIG.get('shared_root','')
                if CONFIG.get('role')=='worker':
                    own=next((j for j in list_jobs(root,limit=500) if j['id']==jid),None)
                    if not own or (own.get('status') or {}).get('station')!=CONFIG.get('station_id'):raise ValueError('Nur eigene Aufträge abbrechen')
                elif CONFIG.get('role') not in ('sender','solo'):raise ValueError('Nur Sender, Solo oder zuständige Station')
                request_force_cancel(root,jid,payload.get('confirmed'))
                return respond(self,200,{'ok':True,'note':'Sofortabbruch angefordert. Lokaler Worker gibt den Auftrag frei; GPU-Bestätigung wird separat angezeigt.'})
            if path=='/api/job/release-local':
                if CONFIG.get('role') not in ('worker','solo') or payload.get('confirmed') is not True:raise ValueError('Nur lokale Renderstation nach bestätigtem Renderstopp')
                jid=payload.get('id');root=CONFIG.get('shared_root','')
                if not root or WORKER.active_job!=jid:raise ValueError('Kein passender lokaler aktiver Auftrag')
                with STATION_START_LOCK:
                    cancel(root,jid)
                    CONFIG['station_paused']=True;atomic_json(CFG,CONFIG)
                    WORKER.request_monitor_release(jid)
                return respond(self,200,{'ok':True,'note':'Lokale Überwachung wird beendet; Station pausiert. Sobald der Worker frei ist, kann das Update starten.'})
            if path=='/api/job/finalize-cancel':
                if CONFIG.get('role')=='worker':
                    jid=payload.get('id');own=next((j for j in list_jobs(CONFIG.get('shared_root'),limit=500) if j['id']==jid),None)
                    if not own or (own.get('status') or {}).get('station')!=CONFIG.get('station_id'):raise ValueError('Renderstation darf nur eigene Stornos abschliessen')
                elif CONFIG.get('role') not in ('sender','solo'):raise ValueError('Nur Sender, Solo oder zuständige Station')
                result=finalize_stale_cancel(CONFIG['shared_root'],payload.get('id'),payload.get('confirmed'),WORKER.active_job)
                return respond(self,200,{'ok':True,'status':result,'note':'Storno abgeschlossen. Auftrag kann jetzt entfernt werden.'})
            if path=='/api/cancel':
                cancel(CONFIG['shared_root'],payload.get('id'))
                return respond(self,200,{'ok':True,'note':'Storno notiert. Eigener Prompt wird gezielt abgebrochen, wenn unterstützt; kein globaler Interrupt.'})
            return respond(self,404,{'error':'Unbekannte Aktion'})
        except (ValueError,OSError,FileNotFoundError,TypeError) as e:return respond(self,400,{'error':str(e)[:450]})

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--no-browser',action='store_true');parser.add_argument('--port',type=int,default=8765);args=parser.parse_args()
    # Binds only to 127.0.0.1 – remote UI must use explicitly configured VPN/proxy (not supported yet).
    port=args.port
    server=None
    # No silent fallback to another port: old tabs must never appear as if updated.
    try:
        server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    except OSError as exc:
        raise RuntimeError(f'Port {port} ist belegt. Bitte alte RenderFarm beenden, bevor das Update gestartet wird.') from exc
    SERVER_REF['server']=server
    SERVICE_INFO.update(register(APP,port))
    url=f'http://127.0.0.1:{port}/'
    print('RenderFarm Studio Unified 0.9.25 NAS & Sender:',url,flush=True)
    threading.Thread(target=presence_loop,daemon=True).start()
    threading.Thread(target=presence_probe_loop,daemon=True).start()
    threading.Thread(target=farm_cleanup_loop,daemon=True).start()
    if not args.no_browser:threading.Timer(0.7,lambda:open_renderfarm(url)).start()
    try:server.serve_forever(poll_interval=.5)
    except KeyboardInterrupt:pass
    finally:
        SHUTTING_DOWN.set()
        WORKER.close()
        server.server_close()
        unregister(SERVICE_INFO.get('instance'))
if __name__=='__main__':main()


