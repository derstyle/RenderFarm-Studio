"""Local per-user RenderFarm service lifecycle. Never kills other processes."""
from pathlib import Path
import json, os, secrets, tempfile, time, urllib.request, urllib.error, socket

VERSION = "0.9.24-unified"
RUNTIME = Path.home() / "RenderFarmStudioUnified" / "runtime"
RECORD = RUNTIME / "service.json"

def _write_atomic(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=".rf-", dir=str(path.parent))
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            json.dump(data,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
        if os.name != "nt":os.chmod(tmp,0o600)
        os.replace(tmp,path)
    finally:
        try:os.unlink(tmp)
        except FileNotFoundError:pass

def register(install_dir, port):
    instance=secrets.token_hex(18)
    data={"product":"renderfarm-studio", "version":VERSION,"instance":instance,
          "pid":os.getpid(), "port":port, "install_dir":str(Path(install_dir).resolve()),
          "control_token":secrets.token_urlsafe(48), "created":time.time()}
    _write_atomic(RECORD,data)
    return data

def read_record():
    try:
        data=json.loads(RECORD.read_text(encoding="utf-8"))
        if data.get("product")!="renderfarm-studio" or not isinstance(data.get("port"),int):return None
        return data
    except (OSError,ValueError,TypeError):return None

def unregister(instance):
    data=read_record()
    if data and data.get("instance")==instance:
        try:RECORD.unlink()
        except FileNotFoundError:pass

def build_info(port, timeout=1.0):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/build-info",timeout=timeout) as r:
            return json.load(r)
    except (OSError,urllib.error.HTTPError,ValueError,TimeoutError):return None

def port_listening(port):
    try:
        with socket.create_connection(("127.0.0.1",port),timeout=.4):return True
    except OSError:return False

def other_renderfarms():
    """Detect old instance; never stop anything unidentified or on unrelated ports."""
    found=[]
    for port in range(8765,8775):
        b=build_info(port)
        if b and b.get("product")=="renderfarm-studio":found.append({"port":port,"version":b.get("version"),"managed":bool(b.get("instance"))})
        elif port_listening(port):
            # A pre-lifecycle alpha may not have build-info.
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/",timeout=.4) as r:
                    html=r.read(7000).decode('utf-8','replace')
                if 'RenderFarm' in html: found.append({"port":port,"version":"legacy","managed":False})
                elif port==8765: found.append({"port":port,"version":"other","managed":False})
            except OSError:
                if port==8765:found.append({"port":port,"version":"unknown","managed":False})
    return found

def stop_owned_service():
    """Request graceful shutdown of the exact service in the local record."""
    rec=read_record()
    if rec is None:return (False,"Keine steuerbare RenderFarm gefunden. Aeltere Alphas bitte einmal manuell beenden.")
    port=rec["port"]
    info=build_info(port)
    if not info or info.get("product")!="renderfarm-studio" or not rec.get("instance") or info.get("instance")!=rec.get("instance"):
        return (False,"Dienstkennung stimmt nicht mit dem aktiven Prozess ueberein. In der alten RenderFarm auf Beenden klicken; danach Installer erneut starten. Kein Eingriff.")
    try:
        same_path=bool(info.get("install_dir") and rec.get("install_dir")) and os.path.normcase(str(Path(info["install_dir"]).resolve()))==os.path.normcase(str(Path(rec["install_dir"]).resolve()))
    except (OSError,ValueError,TypeError,RuntimeError):same_path=False
    if not same_path:
        return (False,"Installationspfad stimmt nicht ueberein. Alte RenderFarm ueber Beenden schliessen; danach Installer erneut starten. Kein Eingriff.")
    try:
        payload=json.dumps({"action":"stop"}).encode('utf-8')
        req=urllib.request.Request(f'http://127.0.0.1:{port}/api/service/shutdown',data=payload,method="POST",
            headers={"Content-Type":"application/json","X-RenderFarm-Control":rec['control_token']})
        with urllib.request.urlopen(req,timeout=6) as resp:doc=json.load(resp)
    except urllib.error.HTTPError as ex:
        try:message=json.loads(ex.read().decode('utf-8')).get('error','')
        except Exception:message=str(ex)
        return (False,message or 'Service hat den Stopp verweigert')
    except OSError as ex:return (False,str(ex))
    if not doc.get('ok'):return (False,'Shutdown nicht bestaetigt')
    # The server cleans up asynchronously, no indefinite polling.
    for _ in range(60):
        if build_info(port,timeout=.2) is None and not port_listening(port):return (True,'RenderFarm sicher beendet.')
        time.sleep(.2)
    return (False,'RenderFarm hat den Stopp nicht bestaetigt. Bitte Diagnose pruefen.')


