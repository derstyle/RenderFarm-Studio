"""Windows background launcher: no console, one local RenderFarm per user."""
from pathlib import Path
from urllib.request import urlopen
from urllib.error import HTTPError,URLError
import json,os,runpy,sys
from desktop_browser import open_renderfarm
HERE=Path(__file__).resolve().parent
URL='http://127.0.0.1:8765/'
VERSION='0.9.24-unified'

def message(title,text):
    try:
        from tkinter import messagebox,Tk
        root=Tk();root.withdraw();messagebox.showwarning(title,text,parent=root);root.destroy()
    except Exception:pass



def init_logging():
    """pythonw.exe has no console; keep a small diagnostic log instead of failing silently."""
    try:
        log_dir=Path.home()/'RenderFarmStudioUnified'/'logs'
        log_dir.mkdir(parents=True,exist_ok=True)
        log=log_dir/'start.log'
        if log.exists() and log.stat().st_size>1024*1024:
            log.write_text('[older startup log truncated]\n',encoding='utf-8')
        stream=open(log,'a',encoding='utf-8',buffering=1)
        sys.stdout=stream
        sys.stderr=stream
    except OSError:
        pass

def main():
    init_logging()
    if '--stop' in sys.argv:
        from service_lifecycle import stop_owned_service
        try:
            from tkinter import messagebox,Tk
            root=Tk();root.withdraw()
            answer=messagebox.askyesno('RenderFarm Studio beenden','RenderFarm jetzt geordnet beenden? Laufende Renderjobs bleiben geschuetzt.',parent=root)
            root.destroy()
        except Exception:answer=False
        if answer:
            ok,note=stop_owned_service()
            message('RenderFarm Studio',note)
        return
    try:
        with urlopen(URL+'api/build-info',timeout=.6) as response:
            meta=json.load(response)
        if meta.get('product')=='renderfarm-studio' and meta.get('version')==VERSION and Path(meta.get('install_dir',''))==HERE:
            open_renderfarm(URL)
            return
        message('RenderFarm Studio – bereits gestartet',
                'Eine andere RenderFarm-Version ist noch aktiv. Bitte zuerst diese Anwendung beenden; andernfalls öffnet sich weiterhin die alte Oberfläche. Aktive Renderjobs vorher abschließen.')
        return
    except (OSError,ValueError,HTTPError,URLError,json.JSONDecodeError):
        # Older alpha did not provide build-info; check for presence before binding.
        try:
            with urlopen(URL+'api/auth/status',timeout=.35):pass
            message('RenderFarm Studio – alte Version läuft','Eine ältere RenderFarm-Version läuft bereits auf Port 8765. Bitte diese zuerst beenden und danach das Studio erneut starten.')
            return
        except HTTPError:
            message('RenderFarm Studio – Port belegt','Port 8765 wird bereits verwendet. Bitte die andere RenderFarm beenden.')
            return
        except (OSError,URLError):pass
    os.chdir(HERE)
    sys.argv=[str(HERE/'app.py')]
    try:runpy.run_path(str(HERE/'app.py'),run_name='__main__')
    except Exception as exc:
        message('RenderFarm Studio – Start fehlgeschlagen',str(exc)[:450])

if __name__=='__main__':main()


