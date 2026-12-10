"""User-owned local model registry. No code loading, no implicit download or deletion."""
from pathlib import Path
import hashlib, json, os, re, shutil, threading, uuid
from farm_core import atomic_json, load_json, reject_transfer_path, safe_id, utc
from model_requirements import normalize

KINDS={'checkpoints','diffusion_models','loras','vae','text_encoders','other'}
CATEGORIES={'image','video','voice','assistant','other'}
MAX_HEADER=16*1024*1024

def inspect_weights(source):
    raw=Path(source).expanduser()
    reject_transfer_path(raw)
    if raw.suffix.lower()!='.safetensors' or raw.is_symlink() or not raw.is_file():
        raise ValueError('Nur vorhandene .safetensors-Dateien, keine Skripte oder Verknüpfungen.')
    path=raw.resolve()
    size=path.stat().st_size
    with path.open('rb') as f:
        n=int.from_bytes(f.read(8),'little')
        if not 2<=n<=MAX_HEADER or 8+n>=size:raise ValueError('Ungültiger Safetensors-Header')
        try:header=json.loads(f.read(n).decode('utf-8'))
        except (ValueError,UnicodeError) as exc:raise ValueError('Ungültiger Safetensors-Header') from exc
    if not isinstance(header,dict):raise ValueError('Ungültiger Safetensors-Header')
    spans=[]
    for name,t in header.items():
        if name=='__metadata__':continue
        if not isinstance(t,dict) or not isinstance(t.get('dtype'),str) or not isinstance(t.get('shape'),list):
            raise ValueError('Ungültige Tensorbeschreibung')
        if any(type(x) is not int or x<0 for x in t['shape']):raise ValueError('Ungültige Tensorform')
        offsets=t.get('data_offsets')
        if not isinstance(offsets,list) or len(offsets)!=2 or any(type(x) is not int for x in offsets):raise ValueError('Ungültige Tensorposition')
        a,b=offsets
        if not 0<=a<=b<=size-8-n:raise ValueError('Tensor ausserhalb der Datei')
        spans.append((a,b))
    end=0
    for a,b in sorted(spans):
        if a!=end:raise ValueError('Nicht zusammenhängende Tensordaten')
        end=b
    if not spans or end!=size-8-n:raise ValueError('Unvollständige Tensordaten')
    return path,size,len(spans)

def _label(value,maximum=120):
    return ''.join(x for x in str(value or '').strip() if ord(x)>=32)[:maximum]

class ModelLibrary:
    def __init__(self,root):
        self.root=Path(root).absolute()
        self.lock=threading.RLock()
        self.busy=False
    def _safe(self,path):
        path=Path(path)
        # Reject redirected managed directories and file symlinks. No external originals touched.
        if self.root.resolve()!=self.root or path.resolve()!=path or not path.is_relative_to(self.root):
            raise ValueError('Unsicherer Bibliothekspfad / Verknüpfung')
        reject_transfer_path(path)
        return path
    def _record_path(self,mid):
        if not safe_id(mid):raise ValueError('Ungültige Modell-ID')
        return self._safe(self.root/'entries'/(mid+'.json'))
    def _record(self,mid):
        d=load_json(self._record_path(mid))
        if not isinstance(d,dict) or d.get('id')!=mid:raise ValueError('Modell nicht in der Bibliothek')
        return d
    def _owned_paths(self,d):
        mid=d['id'];kind=d['kind'];name=d['managed_name']
        if not safe_id(mid) or kind not in KINDS or not re.fullmatch(mid+r'-[A-Za-z0-9_-]{1,70}\.safetensors',name):
            raise ValueError('Ungültiger eigener Modellpfad')
        return self._safe(self.root/'models'/kind/name),self._safe(self.root/'trash'/mid/name)
    def public(self):
        rows=[]
        with self.lock:
            for f in sorted(self._safe(self.root/'entries').glob('*.json')):
                try:
                    d=self._record(f.stem)
                    if d.get('managed'):
                        live,trash=self._owned_paths(d)
                        status='available' if live.is_file() else 'trash' if trash.is_file() else 'missing'
                        path=live if status!='trash' else trash
                    else:
                        path=Path(d['source_path']);status='available' if path.is_file() else 'missing'
                    rows.append({**d,'requirements':normalize(d.get('requirements')),'status':status,'path':str(path)})
                except (ValueError,OSError,KeyError,TypeError):continue
        return {'models':rows,'root':str(self.root/'models')}
    def add(self,source,title,category,kind,base_model,license_name,source_url,description,managed,ack,requirements=None):
        technical=normalize(requirements)
        if ack is not True:raise ValueError('Herkunft und Nutzungsrechte zuerst bestätigen')
        if category not in CATEGORIES or kind not in KINDS:raise ValueError('Unbekannte Modellkategorie')
        if not _label(license_name):raise ValueError('Lizenz oder Nutzungsrecht angeben')
        if source_url and not str(source_url).startswith('https://'):raise ValueError('Quellenlink muss HTTPS verwenden')
        path,size,count=inspect_weights(source)
        with self.lock:
            self.busy=True
            try:
                existing=self.public()['models']
                if any(not x['managed'] and not managed and x['source_path']==str(path) for x in existing):
                    raise ValueError('Datei ist bereits registriert')
                mid=uuid.uuid4().hex
                name=_label(title) or path.stem[:120]
                slug=re.sub('[^A-Za-z0-9_-]+','-',path.stem).strip('-')[:70] or 'model'
                d={'id':mid,'title':name,'category':category,'kind':kind,'base_model':_label(base_model),
                   'license':_label(license_name),'source_url':_label(source_url,500),'description':_label(description,500),
                   'source_path':str(path),'managed':bool(managed),'managed_name':mid+'-'+slug+'.safetensors',
                   'bytes':size,'tensors':count,'created':utc(),'requirements':technical}
                if not managed:
                    atomic_json(self._record_path(mid),d)
                    return d
                live,trash=self._owned_paths(d)
                live.parent.mkdir(parents=True,exist_ok=True)
                if shutil.disk_usage(live.parent).free<size+256*1024**2:raise ValueError('Nicht genügend freier Speicher für eine eigene Kopie')
                tmp=self._safe(live.with_suffix('.partial'))
                if live.exists() or trash.exists():raise ValueError('Modellziel existiert bereits')
                try:
                    digest=hashlib.sha256()
                    with path.open('rb') as src,tmp.open('xb') as dst:
                        while block:=src.read(4*1024*1024):
                            dst.write(block);digest.update(block)
                        dst.flush();os.fsync(dst.fileno())
                    if tmp.stat().st_size!=size or path.stat().st_size!=size:raise ValueError('Quelldatei während des Kopierens verändert')
                    d['sha256']=digest.hexdigest()
                    # Write record first: interrupted copy cannot become an untracked live model.
                    atomic_json(self._record_path(mid),d)
                    os.replace(tmp,live)
                finally:tmp.unlink(missing_ok=True)
                return d
            finally:self.busy=False
    def change(self,mid,action,confirmed=False):
        with self.lock:
            d=self._record(mid)
            record=self._record_path(mid)
            if action=='unregister':
                if d.get('managed'):raise ValueError('Eigene Kopie zuerst entfernen und dann Papierkorb leeren')
                record.unlink()
                return 'Eintrag entfernt. Originaldatei unverändert.'
            if not d.get('managed'):raise ValueError('Externe Modelle können nur ausgetragen werden. Original bleibt geschützt.')
            live,trash=self._owned_paths(d)
            if action=='remove':
                if not live.is_file() or trash.exists():raise ValueError('Eigene aktive Kopie nicht gefunden')
                trash.parent.mkdir(parents=True,exist_ok=True)
                live.rename(trash)
                return 'Eigene Kopie in den Modell-Papierkorb verschoben. Wiederherstellung möglich.'
            if action=='restore':
                if not trash.is_file() or live.exists():raise ValueError('Wiederherstellung nicht möglich')
                live.parent.mkdir(parents=True,exist_ok=True)
                trash.rename(live)
                return 'Eigene Kopie wiederhergestellt.'
            if action=='purge':
                if confirmed is not True:raise ValueError('Endgültiges Löschen separat bestätigen')
                if live.exists() or not trash.is_file():raise ValueError('Nur eigene Kopien im Papierkorb löschbar')
                trash.unlink();record.unlink()
                return 'Eigene Kopie endgültig gelöscht. Speicher freigegeben.'
            raise ValueError('Unbekannte Modellaktion')
