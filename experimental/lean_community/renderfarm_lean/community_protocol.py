"""RenderFarm community storage bridge: same source for Windows/Linux, no renderer modifications.

Chat members must be trusted; files on shared storage are not encrypted.
"""
from __future__ import annotations

from pathlib import Path
import datetime as dt
import json
import os
import re
import uuid

VERSION = "0.9.0-lean"
PROTOCOL = 1
ROOT_NAME = "RenderFarmCommunity"
BEAT_TTL = 65
UUID_RE = re.compile(r"^[a-f0-9]{32}$")
NAME_RE = re.compile(r"[^\w\- .äÄöÖüÜß]", re.UNICODE)

def utcnow():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00","Z")

def sanitize_name(value):
    return NAME_RE.sub("", str(value or ""))[:32].strip() or "Station"

def normalize_root(location):
    if not location:
        raise ValueError("Gemeinsamen Speicherort wählen.")
    root = Path(os.path.expandvars(os.path.expanduser(str(location)))).absolute()
    if not root.is_dir():
        raise ValueError("Speicherort nicht erreichbar: "+str(root))
    return root

def area(location):
    return normalize_root(location) / ROOT_NAME / "v1"

def ensure_area(location):
    folder = area(location)
    if folder.is_symlink():
        raise ValueError("Community-Verzeichnis ist eine Verknüpfung.")
    for path in (folder, folder/"presence", folder/"messages"):
        if path.is_symlink():
            raise ValueError("Unsicherer Community-Verzeichnislink.")
        path.mkdir(parents=True,exist_ok=True)
    probe = folder/"presence"/(".probe-"+uuid.uuid4().hex)
    try:
        probe.write_text("ok",encoding="utf-8")
        if probe.read_text(encoding="utf-8")!="ok":
            raise ValueError("Schreib-/Lesetest fehlgeschlagen.")
    finally:
        probe.unlink(missing_ok=True)
    return folder

def atomic_json(path, record):
    path = Path(path)
    if path.parent.is_symlink():
        raise ValueError("Unsicherer Verzeichnislink.")
    body = json.dumps(record,ensure_ascii=False,separators=(",",":")).encode("utf-8")
    if len(body)>6400:
        raise ValueError("Datensatz zu groß.")
    temporary = path.with_name(".tmp-"+uuid.uuid4().hex)
    try:
        with temporary.open("xb") as output:
            output.write(body)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary,path)
    finally:
        temporary.unlink(missing_ok=True)

def read_record(path):
    try:
        if path.is_symlink() or not path.is_file() or path.stat().st_size>6400:
            return None
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError,ValueError,TypeError,UnicodeError):
        return None

def node_id_in_config(config):
    token=str(config.get("node_id",""))
    return token if UUID_RE.fullmatch(token) else uuid.uuid4().hex

def from_timestamp(text):
    try:
        return dt.datetime.fromisoformat(str(text).replace("Z","+00:00")).astimezone(dt.timezone.utc)
    except (ValueError,TypeError,OverflowError):
        return None

def pulse(location,name,role,node_id,render_ready=False):
    if not UUID_RE.fullmatch(node_id):
        raise ValueError("Stationskennung ungültig.")
    folder=ensure_area(location)
    doc={"schema":PROTOCOL,"node_id":node_id,"name":sanitize_name(name),
         "role":str(role)[:32],"timestamp_utc":utcnow(),"online":"chat",
         "render_ready":bool(render_ready),"version":VERSION}
    atomic_json(folder/"presence"/(node_id+".json"),doc)
    return doc

def leave(location,node_id):
    if not UUID_RE.fullmatch(node_id):
        return
    try:
        path=area(location)/"presence"/(node_id+".json")
        current=read_record(path)
        if current and current.get("node_id")==node_id:
            path.unlink(missing_ok=True)
    except (OSError,ValueError):
        pass

def active_nodes(location):
    folder=area(location)/"presence"
    if not folder.is_dir():
        return []
    now=dt.datetime.now(dt.timezone.utc)
    nodes=[]
    for path in list(folder.glob("*.json"))[:500]:
        if not UUID_RE.fullmatch(path.stem):
            continue
        doc=read_record(path)
        if not isinstance(doc,dict) or doc.get("schema")!=PROTOCOL or doc.get("node_id")!=path.stem:
            continue
        timestamp=from_timestamp(doc.get("timestamp_utc"))
        if not timestamp or not (-100 < (now-timestamp).total_seconds() < BEAT_TTL):
            continue
        nodes.append({"name":sanitize_name(doc.get("name")),
                      "role":str(doc.get("role","Station"))[:32],
                      "node_id":path.stem,
                      "render_ready":bool(doc.get("render_ready"))})
    return sorted(nodes,key=lambda x:(x["role"],x["name"].casefold()))

def send(location,name,role,node_id,text):
    message=str(text).strip()
    if not message or len(message)>900 or "\x00" in message:
        raise ValueError("Bitte eine Nachricht mit maximal 900 Zeichen eingeben.")
    if not UUID_RE.fullmatch(node_id):
        raise ValueError("Stationskennung ungültig.")
    folder=ensure_area(location)
    now=dt.datetime.now(dt.timezone.utc)
    directory=folder/"messages"/now.strftime("%Y-%m-%d")
    directory.mkdir(exist_ok=True)
    identifier=uuid.uuid4().hex
    doc={"schema":PROTOCOL,"id":identifier,"node_id":node_id,
         "name":sanitize_name(name),"role":str(role)[:32],
         "timestamp_utc":utcnow(),"text":message,"channel":"Allgemein"}
    atomic_json(directory/("CHAT_"+now.strftime("%Y%m%dT%H%M%S%f")+"_"+identifier+".json"),doc)
    return doc

def recent_messages(location,max_messages=130,days=3):
    folder=area(location)/"messages"
    if not folder.is_dir():
        return []
    now=dt.datetime.now(dt.timezone.utc)
    candidates=[]
    for offset in range(days):
        directory=folder/(now-dt.timedelta(days=offset)).strftime("%Y-%m-%d")
        if directory.is_dir():
            try:
                candidates.extend(path for path in directory.iterdir()
                                  if path.name.startswith("CHAT_") and path.suffix==".json"
                                  and path.is_file() and not path.is_symlink())
            except OSError:
                pass
    result=[]
    for path in sorted(candidates,key=lambda x:x.name)[-max_messages*2:]:
        doc=read_record(path)
        if not isinstance(doc,dict) or doc.get("schema")!=PROTOCOL:
            continue
        if not UUID_RE.fullmatch(str(doc.get("id",""))) or doc.get("channel")!="Allgemein":
            continue
        timestamp=from_timestamp(doc.get("timestamp_utc"))
        message=doc.get("text")
        if not timestamp or not isinstance(message,str) or not message.strip() or len(message)>900:
            continue
        result.append({"id":doc["id"],"name":sanitize_name(doc.get("name")),
                       "role":str(doc.get("role",""))[:32],"text":message,
                       "timestamp_utc":timestamp.isoformat(),"sort_key":timestamp.timestamp()})
    return sorted(result,key=lambda x:(x["sort_key"],x["id"]))[-max_messages:]
