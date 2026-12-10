"""Cross-platform folder selection used only by the local RenderFarm UI.

Windows uses the native Shell Explorer-style picker (IFileOpenDialog) without
PowerShell. Other operating systems use their native picker when available.
"""
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

_TK_SCRIPT = r'''import sys
try:
 import tkinter as tk
 from tkinter import filedialog
 root=tk.Tk()
 root.withdraw()
 root.attributes('-topmost',True)
 path=filedialog.askdirectory(parent=root,title='RenderFarm Studio - Ordner auswählen',mustexist=True,initialdir=sys.argv[1])
 if path:print(path)
 root.destroy()
except Exception as e:
 print('DIALOG_ERROR: '+str(e),file=sys.stderr)
 sys.exit(2)
'''


def picker_command(system, start):
    if system == 'Windows':
        return [sys.executable, str(Path(__file__).with_name('windows_explorer_picker.py')), str(start)]
    if system == 'Linux' and shutil.which('zenity'):
        return ['zenity','--file-selection','--directory','--title=RenderFarm Studio - Ordner auswählen']
    if system == 'Linux' and shutil.which('kdialog'):
        return ['kdialog','--getexistingdirectory',str(start)]
    if system == 'Darwin' and shutil.which('osascript'):
        return ['osascript','-e','POSIX path of (choose folder with prompt "RenderFarm Studio: Ordner auswählen")']
    return [sys.executable,'-c',_TK_SCRIPT,str(start)]


def pick_folder(initial=None):
    home = Path.home()
    start = Path(initial).expanduser() if initial else home
    if not start.is_dir():
        start = home
    system = platform.system()
    args = picker_command(system, start)
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0) if system == 'Windows' else 0
    env = {**os.environ,'PYTHONIOENCODING':'utf-8'}
    try:
        # Keep the window invisible behind the picker (no black Python console).
        p = subprocess.run(args,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE,text=True,encoding='utf-8',errors='replace',
                           timeout=90,check=False,cwd=str(home),creationflags=flags)
    except subprocess.TimeoutExpired:
        return {'path':'','cancelled':False,'error':'Ordnerauswahl hat nicht reagiert. Du kannst den Pfad direkt ins Feld einfügen.'}
    except OSError as exc:
        return {'path':'','cancelled':False,'error':'Explorer-Ordnerauswahl konnte nicht gestartet werden: '+str(exc)[:170]}
    if p.returncode==0 and p.stdout.strip():
        result = p.stdout.strip().splitlines()[-1].strip()
        if Path(result).is_dir():
            return {'path':result,'cancelled':False}
        return {'path':'','cancelled':False,'error':'Der gewählte Ordner ist nicht erreichbar. Bitte Laufwerk oder NAS-Verbindung prüfen.'}
    if p.returncode in (0,1):
        return {'path':'','cancelled':True}
    return {'path':'','cancelled':False,'error':'Explorer-Ordnerauswahl fehlgeschlagen: '+(p.stderr.strip()[:180] or 'Bitte Ordnerpfad manuell einfügen.')}

def pick_model_file():
    """Explicit local dialog; returns a path, never uploads weights through the browser."""
    home=Path.home()
    system=platform.system()
    if system=='Windows':
        args=[sys.executable,str(Path(__file__).with_name('windows_explorer_picker.py')),str(home),'--model-file']
    elif system=='Linux' and shutil.which('zenity'):
        args=['zenity','--file-selection','--title=Safetensors auswählen','--file-filter=Safetensors | *.safetensors']
    else:
        script="import tkinter as tk; from tkinter import filedialog; r=tk.Tk(); r.withdraw(); r.attributes('-topmost',True); p=filedialog.askopenfilename(parent=r,filetypes=[('Safetensors','*.safetensors')]); print(p); r.destroy()"
        args=[sys.executable,'-c',script]
    try:
        p=subprocess.run(args,env={**os.environ,'PYTHONIOENCODING':'utf-8'},stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',errors='replace',timeout=120,check=False,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0) if system=='Windows' else 0)
    except (OSError,subprocess.TimeoutExpired):return {'path':'','error':'Dateiauswahl nicht verfügbar. Pfad manuell eingeben.'}
    if p.returncode==0 and p.stdout.strip():
        result=Path(p.stdout.strip().splitlines()[-1])
        if result.is_file() and result.suffix.lower()=='.safetensors':return {'path':str(result)}
        return {'path':'','error':'Bitte eine vorhandene Safetensors-Datei auswählen.'}
    if p.returncode in (0,1):return {'path':'','cancelled':True}
    return {'path':'','error':'Dateiauswahl fehlgeschlagen. Pfad manuell eingeben.'}
