"""Best effort read-only local hardware inventory; zero third-party dependencies."""
import os, platform, shutil, subprocess, re, ctypes, json
from pathlib import Path

def _cmd(args, timeout=4):
    try:
        # pythonw.exe does not suppress consoles opened by child executables.
        # Suppress only the child console; an explicit folder chooser remains visible.
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) if platform.system() == 'Windows' else 0
        startup = None
        if platform.system() == 'Windows' and hasattr(subprocess, 'STARTUPINFO'):
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= getattr(subprocess, 'STARTF_USESHOWWINDOW', 0)
            startup.wShowWindow = getattr(subprocess, 'SW_HIDE', 0)
        r = subprocess.run(args, capture_output=True, text=True, errors='replace', timeout=timeout, check=False,
                           creationflags=flags, startupinfo=startup)
        return r.stdout.strip() if r.returncode == 0 else ''
    except (OSError, subprocess.TimeoutExpired):
        return ''

def _ram_gib():
    if os.name=='nt':
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_=[('dwLength',ctypes.c_ulong),('dwMemoryLoad',ctypes.c_ulong),('ullTotalPhys',ctypes.c_ulonglong),('ullAvailPhys',ctypes.c_ulonglong),('ullTotalPageFile',ctypes.c_ulonglong),('ullAvailPageFile',ctypes.c_ulonglong),('ullTotalVirtual',ctypes.c_ulonglong),('ullAvailVirtual',ctypes.c_ulonglong),('ullAvailExtendedVirtual',ctypes.c_ulonglong)]
        try:
            x=MEMORYSTATUSEX(); x.dwLength=ctypes.sizeof(x)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(x)):
                return round(x.ullTotalPhys/2**30,1)
        except (OSError,AttributeError):pass
    if Path('/proc/meminfo').exists():
        m=re.search(r'^MemTotal:\s+(\d+)',Path('/proc/meminfo').read_text(),re.M)
        if m:return round(int(m.group(1))/2**20,1)
    if platform.system()=='Darwin':
        x=_cmd(['sysctl','-n','hw.memsize'])
        if x.isdigit():return round(int(x)/2**30,1)
    return None

def _nvidia_smi():
    paths=['nvidia-smi']
    if platform.system()=='Windows':
        for base in (os.environ.get('ProgramFiles',''),os.environ.get('ProgramW6432',''),os.environ.get('ProgramFiles(x86)','')):
            if base:paths.append(str(Path(base)/'NVIDIA Corporation'/'NVSMI'/'nvidia-smi.exe'))
    for candidate in dict.fromkeys(paths):
        result=_cmd([candidate,'--query-gpu=name,memory.total,driver_version','--format=csv,noheader,nounits'],7)
        if result:return result
    return ''

def _windows_video_controllers():
    """WMI/CIM fallback for GPU *identity*, not reliable VRAM for >4 GB devices."""
    powershell=shutil.which('powershell.exe') or shutil.which('powershell')
    if not powershell:return []
    script=('Get-CimInstance Win32_VideoController | '
            'Select-Object Name,AdapterRAM,DriverVersion | ConvertTo-Json -Compress')
    out=_cmd([powershell,'-NoProfile','-NonInteractive','-Command',script],12)
    if not out:return []
    try:data=json.loads(out)
    except (ValueError,TypeError):return []
    if isinstance(data,dict):data=[data]
    result=[]
    for item in data if isinstance(data,list) else []:
        name=str(item.get('Name') or '').strip()
        if not name:continue
        # AdapterRAM is a 32-bit WMI field: do NOT interpret it as real VRAM on modern GPUs.
        result.append({'name':name,'vram_gib':None,'driver':str(item.get('DriverVersion') or 'unbekannt'), 'source':'Windows CIM', 'vram_note':'Windows-Systemabfrage meldet keine verlässliche VRAM-Größe; Treiber-/GPU-Tool prüfen'})
    return result

def detect():
    distro=platform.platform()
    if platform.system()=='Linux' and Path('/etc/os-release').exists():
        import shlex
        lines=Path('/etc/os-release').read_text(encoding='utf-8',errors='replace').splitlines()
        for line in lines:
            if line.startswith('PRETTY_NAME='):
                distro=line.split('=',1)[1].strip().strip('\"');break
    cpu=platform.processor() or os.environ.get('PROCESSOR_IDENTIFIER','')
    if platform.system()=='Linux' and Path('/proc/cpuinfo').exists():
        import re as _re
        match=_re.search(r'^model name\s*:\s*(.+)$',Path('/proc/cpuinfo').read_text(errors='replace'),_re.M)
        if match:cpu=match.group(1).strip()
    if platform.system()=='Darwin':cpu=_cmd(['sysctl','-n','machdep.cpu.brand_string']) or cpu
    details={'os':platform.system(),'os_version':platform.release(),'os_label':distro,'cpu':cpu or 'unbekannt',
             'architecture':platform.machine(),'python':platform.python_version(), 'ram_gib':_ram_gib(), 'gpu':[], 'drivers':[], 'comfy_reachable':False}
    try:
        d=shutil.disk_usage(Path.home())
        details['home_disk_free_gib']=round(d.free/2**30,1)
    except OSError:details['home_disk_free_gib']=None
    out=_nvidia_smi()
    for line in out.splitlines():
        parts=[x.strip() for x in line.split(',')]
        if len(parts)>=3:
            try:mb=float(parts[1]); vg=round(mb/1024,1)
            except ValueError:vg=None
            details['gpu'].append({'name':parts[0],'vram_gib':vg,'driver':parts[2], 'source':'nvidia-smi'})
    if not details['gpu'] and platform.system()=='Windows':
        details['gpu']=_windows_video_controllers()
        details['gpu'].sort(key=lambda g:(not ('NVIDIA' in g['name'].upper() or 'RADEON' in g['name'].upper()),'INTEL' in g['name'].upper()))
    if not details['gpu'] and platform.system()=='Darwin':
        out=_cmd(['system_profiler','SPDisplaysDataType'],6)
        for match in re.finditer(r'Chipset Model:\s*(.+)',out):details['gpu'].append({'name':match.group(1).strip(),'vram_gib':None,'driver':'Metal / system'})
    if not details['gpu'] and platform.system()=='Linux':
        out=_cmd(['lspci'],4)
        details['gpu']=[{'name':line.split(': ',1)[-1][:110],'vram_gib':None,'driver':'unverified'} for line in out.splitlines() if any(t in line.lower() for t in ('vga compatible controller','3d controller'))][:3]
    details['gpu_detection_note'] = ('Grafikkarte erkannt. VRAM noch nicht auslesbar; passenden Herstellertreiber/GPU-Tool prüfen.' if details['gpu'] and all(g.get('vram_gib') is None for g in details['gpu']) else 'Automatische GPU-Erkennung abgeschlossen.' if details['gpu'] else 'Keine GPU gefunden. Grafiktreiber bzw. NVIDIA-SMI prüfen.')
    # HTTP only to loopback; never expose ComfyUI on a public port.
    import urllib.request
    try:
        with urllib.request.urlopen('http://127.0.0.1:8188/system_stats',timeout=.7) as r: details['comfy_reachable']=(r.status==200)
    except Exception:pass
    return details

def recommendations(info):
    gpus=info.get('gpu') or []
    known=[g.get('vram_gib') for g in gpus if isinstance(g.get('vram_gib'),(int,float))]
    vr=max(known,default=None)
    items=[('SDXL','Bildgenerierung','Wahrscheinlich geeignet' if vr and vr>=6 else 'Technisch prüfen','Modell und Workflow prüfen; kein Qualitätsversprechen'),
           ('Wan 2.2 TI2V 5B','Kurze Videos','VRAM-schonend testen' if vr and vr>=8 else 'Nur nach Hardwaretest','Mit ComfyUI-Offloading dokumentierter Einstieg für 8 GB; Renderdauer offen'),
           ('Wan 2.1/2.2 14B','Anspruchsvolle Videos','Mit Offloading / Quantisierung testen' if vr and vr>=8 else 'Sehr hoher Speicherbedarf','Kein garantierter 10-Sekunden-Render; lokale Benchmark nötig'),
           ('FLUX.1-dev','Detailreiche Bilder','Standard / quantisiert prüfen' if vr and vr>=16 else 'Quantisierte Variante prüfen','Exakter Workflow, Lizenz und verfügbare VRAM-Reserven entscheidend'),
           ('Eigene / weniger gefilterte Checkpoints','Spezialmodelle','Abhängig vom Basismodell','Nur rechtmäßig bezogene, lizenzierte Modellgewichte; keine generelle Hardwareklasse')]
    return [{'model':n,'usage':u,'assessment':a,'note':note} for n,u,a,note in items]
