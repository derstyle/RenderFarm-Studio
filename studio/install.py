"""Stable per-user RenderFarm installer. No duplicate version dirs, no implicit data cleanup."""
from pathlib import Path
import sys, shutil, os, platform, argparse, subprocess, hashlib, json, tempfile, urllib.request, urllib.error, time

SRC=Path(__file__).resolve().parent
VERSION='0.9.25-unified'
ROOT=Path.home()/'RenderFarmStudioUnified'
STABLE=ROOT/'app'
FILES=['install.py','project_import.py','result_library.py','farm_learning.py','update_hub.py','service_lifecycle.py','service_manager.py','app.py','identity.py','desktop_dialog.py','desktop_browser.py','windows_explorer_picker.py','hardware.py','farm_core.py','farm_setup.py','farm_social.py',
       'worker.py','comfy_service.py','model_hub.py','model_library.py','model_requirements.py','storage.py','launcher.pyw','web','templates','RenderFarm_Studio.ico']
MARKER='.renderfarm-install.json'

def find_legacy_install():
    """Return newest unified app directory, but never private app or model directories."""
    candidates=[]
    if ROOT.is_dir():
        for p in ROOT.iterdir():
            if not p.is_dir() or not (p/'app.py').is_file():continue
            if not p.name.startswith('unified-alpha-'):continue
            try:parts=tuple(int(x) for x in p.name[len('unified-alpha-'):].split('.'))
            except ValueError:continue
            if len(parts) == 2:candidates.append((parts,p))
    return max(candidates,key=lambda e:e[0])[1] if candidates else None

def registered_target():
    """Generic one-time migration pointer (no station names), honored by every normal update."""
    pointer=ROOT/'install_location.json'
    if not pointer.is_file():return None
    try:
        doc=json.loads(pointer.read_text(encoding='utf-8'))
        if doc.get('product')!='renderfarm-studio':raise ValueError('Marker fuer anderes Produkt')
        folder=Path(doc['install_dir']).expanduser().resolve()
        if not folder.is_dir() or not (folder/'app.py').is_file() or not (folder/MARKER).is_file():
            raise ValueError('Registrierte Installation nicht vollstaendig')
        return folder
    except (OSError,ValueError,KeyError,TypeError) as exc:
        raise RuntimeError('Installationszuordnung ungueltig. Kein zweiter Ordner angelegt: '+str(exc))

def find_target():
    registered=registered_target()
    if registered:
        if STABLE.is_dir() and (STABLE/'app.py').is_file() and STABLE.resolve()!=registered.resolve():
            raise RuntimeError('Zwei bestehende Unified-Installationen gefunden. Nichts automatisch ueberschrieben.')
        return registered,True
    return STABLE, (STABLE/'app.py').is_file() or find_legacy_install() is not None

def _app_ports_active():
    """Find running RenderFarm backend, including older builds without build-info."""
    for port in range(8765,8775):
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/build-info',timeout=.3) as response:
                data=json.load(response)
            if data.get('product')=='renderfarm-studio':return port
        except (OSError,ValueError,urllib.error.HTTPError):pass
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/',timeout=.3) as response:
                body=response.read(6000).decode('utf-8','replace')
            if '<html' in body.lower() and 'RenderFarm' in body:return port
        except (OSError,ValueError,urllib.error.HTTPError):pass
    return None

def sha256(path):
    with path.open('rb') as f:
        hash=hashlib.sha256()
        for chunk in iter(lambda:f.read(65536),b''):hash.update(chunk)
        return hash.digest()

def copy_if_changed(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.is_file() and src.stat().st_size==dst.stat().st_size and sha256(src)==sha256(dst):return False
    tmp=dst.with_name(dst.name+'.new-'+str(os.getpid()))
    try:
        shutil.copy2(src,tmp)
        os.replace(tmp,dst)
    finally:
        tmp.unlink(missing_ok=True)
    return True

def merge_managed_files(dst):
    count=0
    for name in FILES:
        src=SRC/name
        if not src.exists():raise RuntimeError('Installationsdatei fehlt: '+str(src))
        if src.is_file():
            count+=bool(copy_if_changed(src,dst/name))
        else:
            # Only package-owned files are replaced. No directory removal; user data
            # and anything not present in the update are preserved.
            for file in src.rglob('*'):
                if not file.is_file() or '__pycache__' in file.parts:continue
                count+=bool(copy_if_changed(file,dst/name/file.relative_to(src)))
    return count

def _ps(script,extra=None):
    executable=shutil.which('powershell.exe') or 'powershell.exe'
    result=subprocess.run([executable,'-NoProfile','-NonInteractive','-Command',script],
                          env={**os.environ,**(extra or {})},capture_output=True,text=True,timeout=25)
    if result.returncode:raise RuntimeError('Windows-Verknüpfung: '+result.stderr.strip()[:300])
    return result.stdout.strip()

def _windows_desktop():
    return Path(_ps("[Environment]::GetFolderPath('Desktop')"))

def _windows_shortcut(where, target, dest, icon, extra_args=""):
    # Unicode paths passed via environment, not interpolated in PowerShell source.
    script=("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:RF_LINK);"
            "$s.TargetPath=$env:RF_TARGET;"
            "$s.Arguments='\"'+$env:RF_SCRIPT+'\"'+$env:RF_EXTRA;"
            "$s.WorkingDirectory=$env:RF_DIR;"
            "$s.IconLocation=$env:RF_ICON;"
            "$s.Description='RenderFarm Studio - Dampfrad Labs';$s.Save()")
    _ps(script,{'RF_LINK':str(where),'RF_TARGET':str(target),'RF_SCRIPT':str(dest),
                'RF_DIR':str(dest.parent),'RF_ICON':str(icon),'RF_EXTRA':extra_args})

def _windows_pythonw():
    # Interpreter from this installer; compatible with local Python installation.
    p=Path(sys.executable)
    if p.name.lower() in ('python.exe','pythonw.exe'):
        sibling=p.with_name('pythonw.exe')
        if sibling.is_file():return sibling
    alt=shutil.which('pythonw.exe')
    return Path(alt) if alt else None

def write_start_scripts(dst):
    if platform.system()=='Windows':
        pyw=_windows_pythonw()
        # Diagnostic launcher explicitly uses a visible terminal; normal shortcuts
        # use pythonw and have no black console window.
        (dst/'START_WINDOWS_DIAGNOSE.cmd').write_text('@echo off\r\ncd /d "%~dp0"\r\npy -3 app.py\r\npause\r\n'.replace('\\r','\r').replace('\\n','\n'),encoding='utf-8')
        if pyw is None:raise RuntimeError('pythonw.exe fehlt. Bitte Python 3.10+ vollständig installieren.')
        menu=Path(os.getenv('APPDATA',str(Path.home())))/'Microsoft'/'Windows'/'Start Menu'/'Programs'
        menu.mkdir(parents=True,exist_ok=True)
        _windows_shortcut(menu/'RenderFarm Studio.lnk',pyw,dst/'launcher.pyw',dst/'RenderFarm_Studio.ico')
        _windows_shortcut(menu/'RenderFarm Studio beenden.lnk',pyw,dst/'launcher.pyw',dst/'RenderFarm_Studio.ico',' --stop')
        return pyw
    start=dst/'START_UNIX.sh'
    start.write_text('#!/usr/bin/env bash\ncd -- "$(dirname -- "$0")"\nexec python3 app.py\n',encoding='utf-8')
    start.chmod(0o755)
    if platform.system()=='Linux':
        menu=Path.home()/'.local/share/applications/renderfarm-studio-unified.desktop';menu.parent.mkdir(parents=True,exist_ok=True)
        menu.write_text('[Desktop Entry]\nType=Application\nName=RenderFarm Studio\nExec="'+str(start)+'"\nIcon='+str(dst/'web/assets/icon_256.png')+'\nTerminal=false\nCategories=Graphics;AudioVideo;\n',encoding='utf-8')
    elif platform.system()=='Darwin':
        command=dst/'START_MACOS.command';command.write_text('#!/bin/bash\ncd "$(dirname "$0")"\nexec python3 app.py\n',encoding='utf-8');command.chmod(0o755)
    return None

def install(desktop='keep'):
    if sys.version_info<(3,10):raise RuntimeError('Python 3.10+ erforderlich')
    dst,existing=find_target()
    if SRC.resolve()==dst.resolve():
        print('Das Paket wird bereits im Installationsordner ausgeführt; keine Selbstüberschreibung.')
        return dst
    active=_app_ports_active()
    if active is not None:
        raise RuntimeError(f'Eine RenderFarm läuft noch lokal auf Port {active}. Bitte vor dem Update die Anwendung/ihren Python-Prozess beenden, damit keine alte Version weiterläuft. Laufende Renderjobs vorher fertigstellen!')
    # Migrate exactly one legacy program directory *by rename*; no full disk copy.
    # Do not touch user data, other old installations, NAS or model files.
    legacy=find_legacy_install() if not (dst/'app.py').is_file() else None
    if legacy is not None:
        dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.exists():
            if any(dst.iterdir()):
                raise RuntimeError(f'Zielordner bereits belegt: {dst}. Nichts überschrieben.')
            dst.rmdir()
        legacy.rename(dst)
        print('Vorherigen Unified-Programmordner platzsparend verschoben: '+str(legacy)+' -> '+str(dst))
    marker_path=dst/MARKER
    try:old=json.loads(marker_path.read_text(encoding='utf-8'))
    except (OSError,ValueError):old={}
    # Never prompt or create a new desktop icon on an update. For legacy installs,
    # an existing icon is left in place and retargeted to the updated app.
    if existing:
        if platform.system()=='Windows':
            desk=_windows_desktop()
            icon_exists=(desk/'RenderFarm Studio.lnk').exists()
        else:icon_exists=False
        desktop_pref=bool(old.get('desktop',icon_exists))
    else:
        desktop_pref=(desktop=='yes')
    dst.mkdir(parents=True,exist_ok=True)
    changed=merge_managed_files(dst)
    pyw=write_start_scripts(dst)
    if platform.system()=='Windows':
        desk=_windows_desktop()
        icon=desk/'RenderFarm Studio.lnk'
        # On updates, do not create a desktop shortcut unless it already exists.
        if (desktop_pref and not existing) or icon.exists():
            # An old broken icon is repaired if present, even if metadata is stale.
            _windows_shortcut(icon,pyw,dst/'launcher.pyw',dst/'RenderFarm_Studio.ico')
    install_meta={'version':VERSION,'desktop':desktop_pref,'install_dir':str(dst),'modified_files':changed}
    marker_path.write_text(json.dumps(install_meta,ensure_ascii=False,indent=2),encoding='utf-8')
    print(('AKTUALISIERT' if existing else 'NEU INSTALLIERT')+': '+str(dst))
    print(f'Dateien neu/aktualisiert: {changed}. Modelle, NAS, Konfiguration, Jobs und alte Installationen wurden nicht geloescht.')
    return dst

def is_elevated():
    if platform.system()!='Windows':return False
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:return True

def restart_studio(dst):
    if platform.system()!='Windows':return False
    if is_elevated():
        print('Update installiert. Bitte RenderFarm normal ueber das Startmenue starten (Installer war erhoeht).')
        return False
    pyw=_windows_pythonw()
    if pyw is None:raise RuntimeError('pythonw.exe fehlt; bitte ueber Startmenue starten.')
    subprocess.Popen([str(pyw),str(dst/'launcher.pyw')],cwd=str(dst))
    from service_lifecycle import build_info
    until=time.monotonic()+25
    while time.monotonic()<until:
        info=build_info(8765,timeout=.5)
        if info and info.get('product')=='renderfarm-studio' and info.get('version')==VERSION and os.path.normcase(str(Path(info.get('install_dir','')).resolve()))==os.path.normcase(str(dst.resolve())):
            print('Neue RenderFarm-Version erfolgreich gestartet.')
            return True
        time.sleep(.5)
    raise RuntimeError('Installation abgeschlossen, Neustart nicht bestaetigt. Startmenue und logs/start.log pruefen.')

def apply_farm_update():
    if platform.system()!='Windows' or is_elevated():raise RuntimeError('Farm-Update nur als normaler Windows-Benutzer.')
    from service_manager import update_handoff
    if update_handoff()!=0:raise RuntimeError('Alte RenderFarm konnte nicht sicher beendet werden. Kein Update gestartet.')
    dst,existing=find_target()
    if not existing:raise RuntimeError('Bestehende Installation nicht gefunden.')
    dst=install('keep')
    restart_studio(dst)

def update_error_dialog(message):
    if platform.system()=='Windows':
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None,str(message)[:600]+'\nDetails: RenderFarmStudioUnified/logs/update.log','RenderFarm Studio – Update',0x10)
        except Exception:pass

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',action='store_true')
    parser.add_argument('--desktop',choices=['yes','no','keep'],default='keep')
    parser.add_argument('--restart',action='store_true')
    parser.add_argument('--farm-update',action='store_true')
    args=parser.parse_args()
    try:
        if args.farm_update:apply_farm_update()
        elif args.mode:
            print('UPDATE' if find_target()[1] else 'FIRST')
        else:
            dst=install(args.desktop)
            if args.restart:restart_studio(dst)
    except Exception as exc:
        print('INSTALLATION GESTOPPT:',exc)
        if args.farm_update:update_error_dialog(exc)
        raise SystemExit(1)


