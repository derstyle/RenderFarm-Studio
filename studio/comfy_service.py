"""Local ComfyUI discovery and opt-in supervised launch. No shell commands; never installs drivers."""
from pathlib import Path
from farm_core import is_transfer_path
from urllib.request import urlopen
import subprocess, sys, os, platform, threading, time

URL='http://127.0.0.1:8188/system_stats'
CONFIG_DIR=Path.home()/'.renderfarm_studio_unified_alpha08'
def reachable(timeout=0.85):
    try:
        with urlopen(URL,timeout=timeout) as r:return r.status==200
    except Exception:return False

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
            path/'ComfyUI_windows_portable',path/'app'/'ComfyUI']

def discover(hint=''):
    home=Path.home()
    candidates=[]
    if hint:candidates.append(Path(hint).expanduser())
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
        self.lock=threading.RLock();self.process=None;self.note='';self.launched_at=None
    def status(self,hint=''):
        with self.lock:
            running=self.process is not None and self.process.poll() is None
            note=self.note
        root=discover(hint)
        if self.process is not None and self.process.poll() is not None and not reachable():
            note='ComfyUI wurde beendet. Bitte Startlog pruefen: '+str(CONFIG_DIR/'comfy-start.log')
        return {'reachable':reachable(),'found':bool(root),'path':str(root) if root else '',
                'managed_running':running,'detail':note or ('ComfyUI reagiert' if reachable() else 'ComfyUI noch nicht gestartet')}
    def start(self,hint='', shared_models=''):
        with self.lock:
            if reachable():self.note='Vorhandener ComfyUI-Dienst ist erreichbar';return self.status(hint)
            root=discover(hint)
            if not root:
                self.note='ComfyUI-Ordner nicht gefunden. Installationslink öffnen oder ComfyUI-Pfad angeben.'
                return self.status(hint)
            if self.process is not None and self.process.poll() is None:
                return self.status(hint)
            py=choose_python(root)
            portable=Path(py).parent.name.lower() in ('python_embeded','python_embedded')
            args=[py]
            if portable:args+=['-s']
            args+=[str(root/'main.py')]
            if portable:args+=['--windows-standalone-build']
            args+=['--listen','127.0.0.1','--port','8188']
            if shared_models:
                try: args.extend(['--extra-model-paths-config',str(shared_model_config(shared_models))])
                except ValueError as ex:
                    self.note=str(ex);return self.status(hint)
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
            return self.status(hint)
    def close(self):
        # Do not terminate ComfyUI on app close: users may work on it outside RenderFarm.
        pass
