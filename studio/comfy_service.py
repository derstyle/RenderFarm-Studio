"""Local ComfyUI discovery and opt-in supervised launch. No shell commands; never installs drivers."""
from pathlib import Path
from farm_core import is_transfer_path
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler
import json
import subprocess, sys, os, platform, threading, time

URL='http://127.0.0.1:8188/system_stats'
CONFIG_DIR=Path.home()/'.renderfarm_studio_unified_alpha08'
class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def valid_port(value):
    if value in ('',None,0,'0'):return 0
    if isinstance(value,bool) or not str(value).isdigit():raise ValueError('Port muss eine Zahl von 1 bis 65535 sein')
    port=int(value)
    if not 1<=port<=65535:raise ValueError('Port muss zwischen 1 und 65535 liegen')
    return port

def probe(port,timeout=3.0):
    # No proxy, redirects, external URL or server supplied host.
    try:
        opener=build_opener(ProxyHandler({}),_NoRedirect())
        with opener.open(f'http://127.0.0.1:{port}/system_stats',timeout=timeout) as r:
            data=json.loads(r.read(1024*1024))
        return isinstance(data,dict) and isinstance(data.get('system'),dict) and isinstance(data.get('devices'),list)
    except (OSError,ValueError,TypeError):return False

def resolve_endpoint(port=0):
    port=valid_port(port)
    candidates=[port] if port else [8188,8000]
    matches=[p for p in candidates if probe(p)]
    return {'port':matches[0] if len(matches)==1 else None,'url':f'http://127.0.0.1:{matches[0]}' if len(matches)==1 else '',
            'reachable':len(matches)==1,'ambiguous':len(matches)>1,'candidates':matches,'checked_ports':candidates}

def reachable(timeout=0.85):
    # Legacy helper retained for tests and diagnostics; real station uses configured endpoint.
    return probe(8188,timeout)

def desktop_info():
    """Read known desktop metadata only. Never run or edit the desktop app."""
    home=Path.home()
    if platform.system()!='Windows':return {'found':False,'roots':[],'model_roots':[],'path':'','launchers':[]}
    roaming=Path(os.environ.get('APPDATA') or home/'AppData/Roaming')
    local=Path(os.environ.get('LOCALAPPDATA') or home/'AppData/Local')
    roots=[];models=[];evidence=[];launchers=[]
    def add(seq,p):
        try:
            p=Path(p).expanduser()
            if p.is_absolute() and not is_transfer_path(p) and p.is_dir() and p not in seq:seq.append(p)
        except (OSError,RuntimeError,ValueError):pass
    def read(p):
        try:
            if p.is_file() and p.stat().st_size<=2*1024*1024:return json.loads(p.read_text(encoding='utf-8-sig'))
        except (OSError,ValueError,TypeError):pass
        return None
    old=read(roaming/'ComfyUI/config.json')
    if isinstance(old,dict) and isinstance(old.get('basePath'),str):
        base=Path(old['basePath']);add(models,base/'models')
        if base.is_dir() and not is_transfer_path(base):evidence.append(base)
    for folder in (roaming/'Comfy Desktop',roaming/'comfyui-desktop-2'):
        records=read(folder/'installations.json')
        if isinstance(records,dict):records=records.get('installations',[])
        if isinstance(records,list):
            for rec in records[:80]:
                if not isinstance(rec,dict) or rec.get('sourceId')=='remote':continue
                value=rec.get('installPath') or rec.get('installDir')
                if isinstance(value,str):
                    p=Path(value);add(roots,p)
                    if p.is_dir() and not is_transfer_path(p):evidence.append(p)
    for parent in (local/'Programs/ComfyUI',local/'Programs/comfyui-electron',local/'Programs/@comfyorgcomfyui-electron',local/'Programs/Comfy Desktop'):
        for p in (parent/'resources/ComfyUI',parent/'ComfyUI'):
            if (p/'main.py').is_file():add(roots,p);evidence.append(p)
        for name in ('ComfyUI.exe','Comfy Desktop.exe'):
            exe=parent/name
            if exe.is_file() and not is_transfer_path(exe):
                evidence.append(parent);launchers.append(exe)
    for parent in (local/'Comfy-Desktop/ComfyUI-Installs',home/'ComfyUI-Installs'):
        try:
            for p in list(parent.iterdir())[:40]:
                if p.is_dir():add(roots,p)
        except OSError:pass
    for p in (local/'Comfy-Desktop/ComfyUI-Shared/models',home/'ComfyUI-Shared/models'):
        add(models,p)
    for p in roots:
        if any((q/'main.py').is_file() for q in (p,p/'ComfyUI')):evidence.append(p)
    return {'found':bool(evidence),'roots':roots,'model_roots':models,'path':str(evidence[0]) if evidence else '', 'launchers':launchers}

def is_desktop_root(root,info):
    if not root:return False
    try:
        root=Path(root).resolve()
        return any(root==p.resolve() or root==(p/'ComfyUI').resolve() for p in info['roots'])
    except (OSError,RuntimeError):return False

def _valid_root(path):
    return not is_transfer_path(path) and not is_transfer_path(path/'models') and path.is_dir() and (path/'main.py').is_file() and (path/'models').is_dir()

def _root_variants(candidate):
    """Accept existing ComfyUI, portable parent folder or its trusted batch launcher *as a path hint*.

    The .bat is never executed. We launch only a recognized main.py with a known interpreter.
    """
    path=Path(candidate).expanduser()
    if path.is_file():
        if path.name.lower() not in ('run_nvidia_gpu.bat','run_cpu.bat','run_amd_gpu.bat'):
            return []
        path=path.parent
    return [path,path/'ComfyUI',path/'comfyui',path/'ComfyUI_windows_portable'/'ComfyUI',
            path/'ComfyUI_windows_portable',path/'app'/'ComfyUI',path/'resources'/'ComfyUI']

def discover(hint=''):
    home=Path.home()
    candidates=[]
    if hint:candidates.append(Path(hint).expanduser())
    candidates.extend(desktop_info()['roots'])
    for name in ('ComfyUI','comfyui','Documents/ComfyUI','Downloads/ComfyUI',
                 'AI/ComfyUI','AI/ComfyUI_NVIDIA','AI/ComfyUI_windows_portable',
                 'Applications/ComfyUI','Documents/AI/ComfyUI'):
        candidates.append(home/name)
    if platform.system()=='Windows':
        for drive in ('C:','D:'):
            for part in ('ComfyUI','ComfyUI_windows_portable','AI/ComfyUI','AI/ComfyUI_NVIDIA'):
                candidates.append(Path(drive+'/')/part)
    # Limited scan of typical user-chosen AI dirs. No recursive disk scan or network crawl.
    for name in ('AI','Documents/AI','ComfyUI-Installs'):
        folder=home/name
        if folder.is_dir():
            try:
                candidates.extend(x for x in list(folder.iterdir())[:40] if x.is_dir())
            except OSError:pass
    seen=set()
    for candidate in candidates:
        for path in _root_variants(candidate):
            try:path=path.resolve()
            except (OSError,RuntimeError):continue
            key=str(path).casefold()
            if key in seen:continue
            seen.add(key)
            if _valid_root(path):return path
    return None

def choose_python(root):
    """Portable embedded interpreter lives next to ComfyUI/, not inside ComfyUI/."""
    root=Path(root)
    for base in (root,root.parent):
        for name in ('python_embeded/python.exe','python_embedded/python.exe',
                     '.venv/bin/python','venv/bin/python',
                     '.venv/Scripts/python.exe','venv/Scripts/python.exe'):
            p=base/name
            if p.is_file():return str(p)
    return sys.executable

def diagnostic(hint=''):
    root=discover(hint)
    result={'found':bool(root),'path':str(root) if root else '', 'reachable':reachable(),
            'python':choose_python(root) if root else '', 'portable':False,
            'steps':[],'ready_to_render':False}
    if not root:
        result['steps'].append('ComfyUI nicht gefunden. Installationsordner oder die portable run_nvidia_gpu.bat waehlen.')
    else:
        result['portable']=any((root.parent/name).is_dir() for name in ('python_embeded','python_embedded'))
        if result['portable'] and Path(result['python']).resolve()==Path(sys.executable).resolve():
            result['steps'].append('Portable ComfyUI erkannt, aber eingebettetes Python fehlt. Installation pruefen.')
    if not result['reachable']:
        result['steps'].append('ComfyUI auf 127.0.0.1:8188 nicht aktiv. Ueber "ComfyUI jetzt starten" starten; Log ggf. pruefen.')
    return result

def shared_models_dir(path):
    if not path or is_transfer_path(path):return None
    base=Path(path).expanduser()
    if (base/'models').is_dir() and not (base/'diffusion_models').is_dir():base=base/'models'
    if is_transfer_path(base) or not base.is_dir():return None
    return base

def suggested_shared_model_dirs(farm_path):
    """Read-only, limited search around an existing Farm base. No NAS crawl."""
    if not farm_path or is_transfer_path(farm_path):return []
    folder=Path(farm_path).expanduser()
    if not folder.is_dir():return []
    paths=[];seen=set()
    for base in (folder,folder.parent,folder.parent.parent):
        for name in ('Modelle','models','Models','SharedModels','ComfyUI_models'):
            candidate=base/name
            try:resolved=candidate.resolve()
            except (OSError,RuntimeError):continue
            if str(resolved).casefold() in seen:continue
            seen.add(str(resolved).casefold())
            if is_transfer_path(candidate) or not candidate.is_dir():continue
            inner=shared_models_dir(str(candidate))
            if not inner:continue
            # A folder named Modelle is a useful candidate even if only checkpoints are present.
            if any((inner/child).is_dir() for child in ('checkpoints','diffusion_models','vae','loras','text_encoders','unet','clip')):
                paths.append(str(candidate))
    return paths[:8]

def shared_model_config(path):
    """Make a per-user config for ComfyUI; never modify the shared NAS folder."""
    base=shared_models_dir(path)
    if base is None:raise ValueError('Gemeinsamer Modellordner muss bereits im System verbunden sein')
    cfg=CONFIG_DIR/'renderfarm_shared_models.yaml'
    cfg.parent.mkdir(parents=True,exist_ok=True)
    # Avoid YAML injection/escaping of source path; JSON-quoted strings are valid YAML scalars.
    import json
    content=('renderfarm_shared_models:\n'
             '  base_path: '+json.dumps(str(base),ensure_ascii=False)+'\n'
             '  checkpoints: checkpoints\n'
             '  diffusion_models: diffusion_models\n'
             '  vae: vae\n'
             '  text_encoders: text_encoders\n'
             '  clip: text_encoders\n'
             '  loras: loras\n')
    if not cfg.is_file() or cfg.read_text(encoding='utf-8')!=content:
        cfg.write_text(content,encoding='utf-8')
    return cfg

class ComfyManager:
    def __init__(self):
        self.lock=threading.RLock();self.process=None;self.note='';self.launched_at=None;self.desktop_process=None;self.desktop_requested_at=None
        self.endpoint_lock=threading.Lock();self.endpoint_cache={};self.last_endpoint_success={}
    def display_endpoint(self,port=0,force=False):
        key=valid_port(port)
        with self.endpoint_lock:
            now=time.monotonic();cached=self.endpoint_cache.get(key)
            if not force and cached and now-cached[0]<4:return dict(cached[1])
            value=resolve_endpoint(key);now=time.monotonic()
            if value['reachable']:self.last_endpoint_success[key]=(now,value['url'])
            previous=self.last_endpoint_success.get(key)
            recent=bool(previous and now-previous[0]<25 and not value['reachable'] and not value['ambiguous'])
            value.update(rechecking=recent,last_confirmed_url=previous[1] if previous else '',connection_state='reachable' if value['reachable'] else 'ambiguous' if value['ambiguous'] else 'rechecking' if recent else 'unreachable')
            self.endpoint_cache={key:(now,value)}
            return dict(value)
    def status(self,hint='',port=0,force=False):
        with self.lock:
            running=self.process is not None and self.process.poll() is None
            note=self.note
        root=discover(hint)
        desktop=desktop_info()
        endpoint=self.display_endpoint(port,force)
        mode='desktop' if desktop['found'] and (not hint or not root or is_desktop_root(root,desktop)) else 'portable_or_manual' if root else 'external' if endpoint['reachable'] else 'unknown'
        if endpoint['ambiguous']:note='Zwei lokale ComfyUI-Server antworten. Bitte den gewünschten Port speichern.'
        elif endpoint['reachable']:note='ComfyUI antwortet auf '+endpoint['url']
        elif endpoint['rechecking']:note='ComfyUI antwortet verzögert. Letzte Verbindung: '+endpoint['last_confirmed_url']+' · erneute Prüfung, keine neue Jobfreigabe.'
        elif mode=='desktop':
            if self.desktop_requested_at is not None and time.monotonic()-self.desktop_requested_at<120:
                note='Comfy Desktop geöffnet. Warte auf die lokale Renderengine; wenn nur Home/Builds sichtbar ist, Anleitung unten befolgen.'
            elif self.desktop_requested_at is not None:
                note='Desktop geöffnet, lokale API noch nicht erreichbar. Build starten oder lokalen Port prüfen. Anleitung unten.'
            elif not note:
                note='Comfy Desktop erkannt. Startknopf öffnet Desktop; Auto start einmal am lokalen Build einstellen.'
        elif self.process is not None and self.process.poll() is not None:note='ComfyUI beendet. Startlog: '+str(CONFIG_DIR/'comfy-start.log')
        return {**endpoint,'found':bool(root or desktop['found'] or endpoint['reachable']),'path':str(root) if root else desktop['path'],
                'mode':mode,'model_roots':[str(p) for p in desktop['model_roots']],'managed_running':running,'desktop_start_pending':mode=='desktop' and self.desktop_requested_at is not None and time.monotonic()-self.desktop_requested_at<120 and not endpoint['reachable'],
                'start_pending':not endpoint['reachable'] and (running or (mode=='desktop' and self.desktop_requested_at is not None and time.monotonic()-self.desktop_requested_at<120)),
                'detail':note or 'ComfyUI noch nicht gestartet'}
    def start(self,hint='', shared_models='',port=0):
        with self.lock:
            stat=self.status(hint,port,force=True)
            if stat['reachable'] or stat['ambiguous'] or stat['rechecking']:return stat
            # Also check default endpoints before starting a manually configured server.
            other=resolve_endpoint()
            if other['reachable'] or other['ambiguous']:
                self.note='Anderer ComfyUI-Server bereits aktiv. Bitte dessen Port verwenden.'
                return {**stat,'detail':self.note}
            if stat['mode']=='desktop':
                # Explicit local click only. Use Desktop's own launcher and settings;
                # no bundled main.py, foreign venv, UI automation or config changes.
                choices=desktop_info().get('launchers',[])
                if self.desktop_requested_at is not None and time.monotonic()-self.desktop_requested_at<120:
                    return stat
                if len(choices)!=1:
                    self.note='Comfy Desktop erkannt, aber kein eindeutiger offizieller lokaler Launcher gefunden. Bitte Desktop einmal über das Startmenü öffnen.'
                    return self.status(hint,port)
                exe=choices[0]
                try:
                    self.desktop_process=subprocess.Popen([str(exe)],cwd=str(exe.parent),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,close_fds=True)
                    self.desktop_requested_at=time.monotonic()
                    self.note='Desktop-Start angefordert. Lokale API wird geprüft.'
                except (OSError,ValueError) as ex:
                    self.note='Comfy Desktop konnte nicht geöffnet werden: '+str(ex)[:240]
                return self.status(hint,port)
            root=discover(hint)
            if not root:
                self.note='ComfyUI-Ordner nicht gefunden. Installationslink öffnen oder ComfyUI-Pfad angeben.'
                return self.status(hint,port)
            if self.process is not None and self.process.poll() is None:
                return self.status(hint,port)
            py=choose_python(root)
            portable=Path(py).parent.name.lower() in ('python_embeded','python_embedded')
            args=[py]
            if portable:args+=['-s']
            args+=[str(root/'main.py')]
            if portable:args+=['--windows-standalone-build']
            args+=['--listen','127.0.0.1','--port',str(valid_port(port) or 8188)]
            if shared_models:
                try: args.extend(['--extra-model-paths-config',str(shared_model_config(shared_models))])
                except ValueError as ex:
                    self.note=str(ex);return self.status(hint,port)
            log_path=CONFIG_DIR/'comfy-start.log'
            log_path.parent.mkdir(parents=True,exist_ok=True)
            try:
                f=log_path.open('wb')  # bounded to one start, no unlimited growth
                flags=subprocess.CREATE_NO_WINDOW if platform.system()=='Windows' else 0
                try:
                    self.process=subprocess.Popen(args,cwd=str(root),stdin=subprocess.DEVNULL,stdout=f,
                        stderr=subprocess.STDOUT,creationflags=flags,close_fds=True)
                finally:f.close()
                self.launched_at=time.monotonic()
                self.note='ComfyUI-Start angefordert; Ladezeit moeglich. Log: '+str(log_path)
            except (OSError,ValueError) as ex:
                self.note='ComfyUI konnte nicht gestartet werden: '+str(ex)[:240]
            return self.status(hint,port)
    def close(self):
        # Do not terminate ComfyUI on app close: users may work on it outside RenderFarm.
        pass
