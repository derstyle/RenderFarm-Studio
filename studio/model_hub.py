"""Curated download catalog. Download only explicitly selected public HuggingFace files, never run model code."""
from pathlib import Path
from farm_core import reject_transfer_path
from urllib.request import Request,urlopen,HTTPRedirectHandler,build_opener
from urllib.parse import urlparse
import shutil,threading,os,uuid,time

HF22='https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged/resolve/main/split_files/'
HF21='https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/main/split_files/'
def file_spec(kind,name,origin,gb):return {'kind':kind,'name':name,'url':origin+kind+'/'+name,'gb':gb}
ENC=file_spec('text_encoders','umt5_xxl_fp8_e4m3fn_scaled.safetensors',HF21,6.27)
VAE5=file_spec('vae','wan2.2_vae.safetensors',HF22,1.31)
VAE14=file_spec('vae','wan_2.1_vae.safetensors',HF22,0.24)
CATALOG=[
 {'id':'wan22_5b','title':'Wan 2.2 TI2V 5B','category':'video','tier':'free','level':'Einstieg für 8 GB (Offloading)','needs_gb':17.0,'render_profile':'wan22_5b','source':'https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged','description':'Text/Bild zu Video. Offizieller ComfyUI-Workflow; rund 17 GB Downloads, GPU-Laufzeit offen.','files':[file_spec('diffusion_models','wan2.2_ti2v_5B_fp16.safetensors',HF22,9.31),VAE5,ENC]},
 {'id':'wan22_i2v_14b','title':'Wan 2.2 I2V A14B (FP8)','category':'video','tier':'free','level':'Hoher Speicherbedarf','needs_gb':35.0,'render_profile':None,'source':'https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged','description':'Bild zu Video, High/Low Noise. Dateien installierbar, Video-Workflow dieser Alpha noch nicht freigegeben.','files':[file_spec('diffusion_models','wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors',HF22,14.0),file_spec('diffusion_models','wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors',HF22,14.0),VAE14,ENC]},
 {'id':'wan22_t2v_14b','title':'Wan 2.2 T2V A14B (FP8)','category':'video','tier':'free','level':'Hoher Speicherbedarf','needs_gb':35.0,'render_profile':None,'source':'https://huggingface.co/Comfy-Org/Wan_2.2_ComfyUI_Repackaged','description':'Text zu Video, High/Low Noise. Dateien installierbar, Video-Workflow dieser Alpha noch nicht freigegeben.','files':[file_spec('diffusion_models','wan2.2_t2v_high_noise_14B_fp8_scaled.safetensors',HF22,14.0),file_spec('diffusion_models','wan2.2_t2v_low_noise_14B_fp8_scaled.safetensors',HF22,14.0),VAE14,ENC]},
 {'id':'wan21_gguf','title':'Wan 2.1 GGUF 14B – Legacy','category':'video','tier':'external','level':'Quantisiert, zusätzliche Nodes','needs_gb':None,'render_profile':'wan21_gguf','source':'https://github.com/city96/ComfyUI-GGUF','description':'Bestehender Legacy-Workflow bleibt verfügbar. GGUF-Variante und passende Nodes müssen separat geprüft werden.','files':[]},
 {'id':'sdxl','title':'Stable Diffusion XL','category':'image','tier':'external','level':'Bilder – moderater Speicherbedarf','needs_gb':None,'render_profile':None,'source':'https://huggingface.co/stabilityai/stable-diffusion-xl-base-1.0','description':'Bildmodell; in dieser Alpha kein eigener SDXL-Renderadapter. Modellquelle und Lizenz prüfen.','files':[]},
 {'id':'flux1dev','title':'FLUX.1-dev','category':'image','tier':'locked','level':'Bilder – hochqualitative Checkpoints','needs_gb':None,'render_profile':None,'source':'https://huggingface.co/black-forest-labs/FLUX.1-dev','description':'Modellzugriff und Lizenzbedingungen beim Anbieter prüfen; Zugriff kann Anmeldung oder Zustimmung verlangen.','files':[]},
 {'id':'ltx23','title':'LTX-2.3 · Video + Audio','category':'video','tier':'external','level':'Viele Workflows, Community-Lizenz','needs_gb':None,'render_profile':None,'source':'https://huggingface.co/Lightricks/LTX-2.3','description':'Text/Bild zu Video mit Audiofunktionen je Workflow. Lizenz- und Hardwareanforderungen vor Nutzung prüfen; kein RenderFarm-Adapter.','files':[]},
 {'id':'hunyuan15','title':'HunyuanVideo 1.5','category':'video','tier':'external','level':'Eigenständige Video-Workflows','needs_gb':None,'render_profile':None,'source':'https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5','description':'Video-Generator. Regional- und kommerzielle Nutzungsrechte der aktuellen Lizenz vor Download prüfen.','files':[]},
 {'id':'cogvideox','title':'CogVideoX','category':'video','tier':'external','level':'ComfyUI-Integration abhängig vom Workflow','needs_gb':None,'render_profile':None,'source':'https://github.com/THUDM/CogVideo','description':'Video-Modellfamilie; separates Setup und validierten ComfyUI-Workflow erforderlich.','files':[]},
 {'id':'mochi1','title':'Mochi 1','category':'video','tier':'external','level':'Aufwendige Video-Erzeugung','needs_gb':None,'render_profile':None,'source':'https://github.com/genmoai/models','description':'Offene Videomodellfamilie; keine automatisierte Installation oder getesteter Adapter.','files':[]},
 {'id':'svd','title':'Stable Video Diffusion','category':'video','tier':'external','level':'Kürzere Bild-zu-Video-Clips','needs_gb':None,'render_profile':None,'source':'https://huggingface.co/stabilityai/stable-video-diffusion-img2vid-xt','description':'Bild-zu-Video mit separatem Workflow; Modell-Lizenz prüfen, nicht als fertig getestetes Profil verwenden.','files':[]},
 {'id':'animatediff','title':'AnimateDiff · Animation','category':'video','tier':'external','level':'Bildsequenzen und Motion-Workflows','needs_gb':None,'render_profile':None,'source':'https://github.com/guoyww/AnimateDiff','description':'Animations-Techniken, teils mit zusätzlichen Nodes; geeignet für spätere Keyframe-/Storyboard-Adapter.','files':[]},
 {'id':'wan22_s2v','title':'Wan 2.2 S2V · Audio-zu-Video','category':'video','tier':'external','level':'Audio-gesteuert, 14B','needs_gb':None,'render_profile':None,'source':'https://github.com/Wan-Video/Wan2.2','description':'Spezialmodell für audio-getriebene Videos; eigenständiges Workflowprofil erforderlich.','files':[]},
 {'id':'flux2dev','title':'FLUX.2 [dev]','category':'image','tier':'locked','level':'Neueres großes Bildmodell','needs_gb':None,'render_profile':None,'source':'https://huggingface.co/black-forest-labs/FLUX.2-dev','description':'Bildmodell. Zugang/Zustimmung und Lizenz beachten; kein getesteter RenderFarm-Adapter.','files':[]},
 {'id':'sd15','title':'Stable Diffusion 1.5','category':'image','tier':'external','level':'Leichtes Legacy-Bildmodell','needs_gb':None,'render_profile':None,'source':'https://huggingface.co/runwayml/stable-diffusion-v1-5','description':'Legacy-Bildgenerierung für viele LoRA- und Animationsworkflows, keine eigene RenderFarm-Pipeline.','files':[]},
 {'id':'flux2klein','title':'FLUX.2 Klein','category':'image','tier':'external','level':'Kompaktere Bildmodell-Familie','needs_gb':None,'render_profile':None,'source':'https://huggingface.co/collections/black-forest-labs/flux2','description':'Mehrere Varianten mit unterschiedlichen Lizenz-/Hardwareanforderungen; vor Einrichtung Variante wählen.','files':[]},
 {'id':'paid_video','title':'Cloud-Videoanbieter (optional)','category':'paid','tier':'locked','level':'Anbieterabhängig','needs_gb':None,'render_profile':None,'source':'https://leonardo.ai/models','description':'Kostenpflichtige oder zugangsbeschränkte Cloud-Angebote – kein lokales Modellpaket, keine Zahlung innerhalb der RenderFarm.','files':[]},
]
# Reference-only entries: no downloads or code execution by the Studio.
# Bands are conservative editorial orientation, NOT measured requirements.
def reference(id,title,category,level,description,source,band,tier='external'):
    return dict(id=id,title=title,category=category,tier=tier,level=level,description=description,source=source,hardware_band=band,needs_gb=None,render_profile=None,files=[])
COMFY_MODELS='https://github.com/Comfy-Org/ComfyUI#features'
CATALOG += [
 reference('flux1schnell','FLUX.1 Schnell','image','Schnelle Bilder','Wenige Sampling-Schritte; Entwürfe und Startframes.','https://huggingface.co/black-forest-labs/FLUX.1-schnell','heavy'),
 reference('sd35','Stable Diffusion 3.5','image','Text zu Bild','Medium/Large: Komposition, Prompttreue und Bildgestaltung.','https://huggingface.co/stabilityai/stable-diffusion-3.5-medium','medium'),
 reference('qwenimage','Qwen-Image','image','Text zu Bild','Komplexe Bildgestaltung und Textdarstellung; großes Modell.','https://huggingface.co/Qwen/Qwen-Image','heavy'),
 reference('qwenimageedit','Qwen-Image-Edit','image','Bildbearbeitung','Motiv, Objekte und Bildinhalte nach Textanweisung bearbeiten.','https://huggingface.co/Qwen/Qwen-Image-Edit','heavy'),
 reference('zimageturbo','Z-Image Turbo','image','Schnelle Startframes','Text zu Bild mit wenigen Schritten, für Entwürfe und fotorealistische Motive.','https://huggingface.co/Tongyi-MAI/Z-Image-Turbo','medium'),
 reference('hidream','HiDream Image','image','Bildgenerierung','Detailreiche Bilder, Varianten mit verschiedenen Sampling-Kosten. ',COMFY_MODELS,'heavy'),
 reference('hunyuanimage','Hunyuan Image 2.1','image','Bildgenerierung','Text zu Bild; konkrete Checkpoints und Workflow prüfen.',COMFY_MODELS,'heavy'),
 reference('lumina','Lumina Image 2.0','image','Bildgenerierung','Text zu Bild; für Szenen- und Stilvariationen.',COMFY_MODELS,'medium'),
 reference('chroma','Chroma','image','Bildgenerierung','FLUX-verwandte Bildworkflows, genaue Variante beachten.',COMFY_MODELS,'heavy'),
 reference('anima','Anima','image','Illustration','Bildmodell für illustrative Workflows; konkrete Modellkarte prüfen.',COMFY_MODELS,'medium'),
 reference('longcat','LongCat Image','image','Bildgenerierung','Textbasierte Bildworkflows; konkrete Modellkarte prüfen.',COMFY_MODELS,'heavy'),
 reference('kandinsky5image','Kandinsky 5 Image','image','Bildgenerierung','Bildvarianten der Modellfamilie; passende Workflows wählen.',COMFY_MODELS,'heavy'),
 reference('ltx2','LTX-2','video','Video mit Audio','Text/Bild zu Video mit synchronem Audio je Workflow.','https://huggingface.co/Lightricks/LTX-2','heavy'),
 reference('wan21','Wan 2.1','video','Text/Bild zu Video','Modellfamilie mit unterschiedlichen Größen für kurze Clips.','https://github.com/Wan-Video/Wan2.1','variant'),
 reference('cosmos','Cosmos Predict2','video','Video / Weltmodell','Bild- und textgesteuerte Szenenentwicklung je Variante.',COMFY_MODELS,'heavy'),
 reference('kandinsky5video','Kandinsky 5 Video','video','Video','Videoerzeugung, Workflow und Gewichte separat prüfen.',COMFY_MODELS,'heavy'),
 reference('scail2','SCAIL 2','video','Video / Bewegung','Spezialisierte Video-Workflows für Bewegungssteuerung.',COMFY_MODELS,'heavy'),
 reference('piper','Piper TTS','voice','CPU-freundlich','Lokale Sprachausgabe mit herunterladbaren Stimmen; auch Deutsch je Stimme.','https://github.com/OHF-Voice/piper1-gpl','cpu'),
 reference('kokoro','Kokoro 82M','voice','Kompakte Sprachausgabe','Kurze Voiceovers mit vorgegebenen Stimmen; Sprachliste beachten.','https://huggingface.co/hexgrad/Kokoro-82M','cpu'),
 reference('chatterbox','Chatterbox Multilingual','voice','Mehrsprachige Sprachausgabe','Ausdrucksstarke Sprache und Stimmenanpassung mit autorisierten Referenzen.','https://github.com/resemble-ai/chatterbox','medium'),
 reference('qwen3tts','Qwen3-TTS','voice','Voice Design / TTS','Stimmen per Beschreibung, vorgegebene Stimmen oder autorisierte Referenzen je Variante; Deutsch möglich.','https://github.com/QwenLM/Qwen3-TTS','variant'),
 reference('f5tts','F5-TTS','voice','Referenzbasierte TTS','Sprachausgabe nach einer autorisierten Referenz; Gewichte und Nutzungsrechte separat prüfen.','https://github.com/SWivid/F5-TTS','medium'),
 reference('elevenlabs','ElevenLabs','voice','Cloud / optional','Online-Sprachausgabe und Voice Design; separates Konto und Tarif. Keine API-Anbindung in dieser Version.','https://elevenlabs.io','cloud','locked'),
]
CATALOG += [
 reference('qwen4_35b','Qwen4-35B-A3B','assistant','Multimodale Analyse · 35B / 3B aktiv','Text, Bild und Video verstehen; Textausgabe, Regie, Storyboards und Qualitätsanalyse. Nativ bis 1 Mio. Token, kein lokales Leistungsversprechen. 4-Bit-Gewichte allein rechnerisch ca. 17,5 GB; Backend und Quantisierung separat prüfen.','https://huggingface.co/Qwen/Qwen4-35B-A3B','moe35'),
 reference('qwen35_2b','Qwen3.5-2B','assistant','Kompakte multimodale Assistenz','Kleiner Kandidat für lokale Text- und Bildanalyse; Videoeingaben nur bei unterstütztem Backend. Quantisierung und kurzer Kontext für Laptop-Tests. Kein Renderadapter.','https://huggingface.co/Qwen/Qwen3.5-2B','assistant_small'),
]
CATALOG += [
 reference('flux2klein4b','FLUX.2 Klein 4B','image','Kompakte Bildgenerierung und Bearbeitung','Destillierte 4B-Variante für schnelle Entwürfe. Backend und Speicherbedarf prüfen.','https://huggingface.co/black-forest-labs/FLUX.2-klein-4B','medium'),
 reference('flux2kleinbase4b','FLUX.2 Klein Base 4B','image','Basisvariante für kreative Workflows','Nicht destillierte 4B-Basisvariante; flexible Sampling-Einstellungen und Anpassung.','https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B','medium'),
 reference('zimagebase','Z-Image Base 6B','image','Bildgenerierung und Anpassung','6B-Basismodell, nicht die Turbo-Variante. Sampling und Speicherbedarf separat testen.','https://huggingface.co/Tongyi-MAI/Z-Image','heavy'),
 reference('wan21_t2v_13b','Wan 2.1 T2V 1.3B','video','Kleineres Text-zu-Video-Modell','Hersteller nennt 8,19 GB VRAM für seinen Referenzworkflow. Kleines Videomodell für kurze Clips; kein eigener Studio-Adapter.','https://huggingface.co/Wan-AI/Wan2.1-T2V-1.3B','medium'),
]
# Verified open-weight editions; license is not an output-filter or safety claim.
OPEN_EDITIONS={
 'flux1schnell':('https://huggingface.co/black-forest-labs/FLUX.1-schnell','Apache-2.0'),
 'flux2klein4b':('https://huggingface.co/black-forest-labs/FLUX.2-klein-4B','Apache-2.0'),
 'flux2kleinbase4b':('https://huggingface.co/black-forest-labs/FLUX.2-klein-base-4B','Apache-2.0'),
 'zimageturbo':('https://huggingface.co/Tongyi-MAI/Z-Image-Turbo','Apache-2.0'),
 'zimagebase':('https://huggingface.co/Tongyi-MAI/Z-Image','Apache-2.0'),
 'wan21_t2v_13b':('https://huggingface.co/Wan-AI/Wan2.1-T2V-1.3B','Apache-2.0'),
 'wan22_5b':('https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B','Apache-2.0'),
 'wan22_t2v_14b':('https://huggingface.co/Wan-AI/Wan2.2-T2V-A14B','Apache-2.0'),
}
for m in CATALOG:
    if m['id'] in OPEN_EDITIONS:
        m['open_weights']=True
        m['license_source'],m['license_name']=OPEN_EDITIONS[m['id']]
        m['filter_status']='Nicht bewertet; offene Gewichte sind keine Aussage zur Inhaltsfilterung.'
# Existing catalog entries get bands without changing download/adapter behavior.
for m in CATALOG:
    if 'hardware_band' not in m:
        m['hardware_band'] = {'sd15':'light','sdxl':'medium','flux1dev':'heavy','flux2dev':'heavy','flux2klein':'variant','wan22_5b':'wan5','wan22_i2v_14b':'heavy','wan22_t2v_14b':'heavy','wan21_gguf':'heavy','wan22_s2v':'heavy','paid_video':'cloud','ltx23':'heavy','hunyuan15':'heavy','mochi1':'heavy','svd':'medium','animatediff':'medium'}.get(m['id'],'variant')
REGISTRY={m['id']:m for m in CATALOG}
def catalog_public(root=None, extra_models=None):
    out=[]
    for m in CATALOG:
        x={k:v for k,v in m.items() if k!='files'}
        search_roots=[Path(root)/'models'] if root else []
        if extra_models and Path(extra_models).is_dir():
            extra=Path(extra_models); extra=extra/'models' if (extra/'models').is_dir() and not (extra/'diffusion_models').is_dir() else extra
            search_roots.append(extra)
        def found(f):return any((base/f['kind']/f['name']).is_file() and (base/f['kind']/f['name']).stat().st_size>1024*1024 for base in search_roots)
        files=m['files'];x['download_gb']=round(sum(f['gb'] for f in files),2) if files else None
        x['installed']=bool(files and all(found(f) for f in files))
        x['missing']=[f['name'] for f in files if not found(f)]
        out.append(x)
    return out

def allowed_host(url):
    u=urlparse(url)
    if u.scheme!='https' or u.username or u.password or u.port not in (None,443):return False
    host=(u.hostname or '').lower()
    return any(host==d or host.endswith('.'+d) for d in ('huggingface.co','hf.co','xethub.hf.co'))
class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not allowed_host(newurl):raise RuntimeError('Downloadumleitung auf unbekannte Domain blockiert')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

class DownloadManager:
    def __init__(self):
        self.lock=threading.Lock();self.cancel=threading.Event();self.thread=None
        self.state={'state':'idle','detail':'Noch kein Modelldownload','progress':0}
    def status(self):
        with self.lock:return dict(self.state)
    def update(self,**fields):
        with self.lock:self.state={**self.state,**fields}
    def start(self,model_id,comfy_root,license_ack=False,models_root=None):
        model=REGISTRY.get(model_id)
        if not model or model['tier']!='free' or not model['files']:raise ValueError('Dieses Modell kann nicht automatisch installiert werden')
        if not license_ack:raise ValueError('Vorher Quelle, Lizenz und Speicherbedarf bestätigen')
        root=Path(comfy_root) if comfy_root else None
        if not root or not (root/'main.py').is_file() or not (root/'models').is_dir():raise ValueError('ComfyUI-Pfad zuerst einrichten (Ordner mit main.py und models)')
        if self.thread is not None and self.thread.is_alive():raise ValueError('Bereits ein Modelldownload aktiv')
        dest=Path(models_root).expanduser() if models_root else root/'models'
        reject_transfer_path(dest)
        for f in model['files']:reject_transfer_path(dest/f['kind']/f['name'])
        if not dest.is_dir():raise ValueError('Modell-Zielordner nicht verbunden oder nicht vorhanden')
        if not os.access(dest,os.W_OK):raise ValueError('Keine Schreibrechte auf Modell-Zielordner')
        required=sum(f['gb'] for f in model['files'] if not (dest/f['kind']/f['name']).is_file())
        free=shutil.disk_usage(dest).free/1e9
        if free < required+3:raise ValueError(f'Zu wenig freier Platz am Modell-Laufwerk: {free:.1f} GB, empfohlen >{required+3:.1f} GB')
        self.cancel.clear();self.update(state='downloading',model_id=model_id,detail='Download startet',progress=0,bytes_done=0)
        self.thread=threading.Thread(target=self._run,args=(dest,model),daemon=True);self.thread.start()
        return self.status()
    def stop(self):
        self.cancel.set();return self.status()
    def _run(self,models_root,model):
        opener=build_opener(SafeRedirect())
        files=model['files'];total_expected=sum(f['gb'] for f in files)*1e9;bytes_done=0
        try:
            for f in files:
                if self.cancel.is_set():raise InterruptedError('Download vom Benutzer abgebrochen')
                target=models_root/f['kind']/f['name']
                reject_transfer_path(target)
                if target.is_file() and target.stat().st_size>1024*1024:
                    bytes_done+=f['gb']*1e9;continue
                target.parent.mkdir(parents=True,exist_ok=True)
                if not allowed_host(f['url']):raise ValueError('Unbekannte Modellquelle')
                tmp=target.with_name(target.name+'.'+uuid.uuid4().hex+'.part')
                try:
                    with opener.open(Request(f['url'],headers={'User-Agent':'RenderFarmStudio/0.4'}),timeout=60) as response,tmp.open('xb') as out:
                        length=int(response.headers.get('Content-Length','0'))
                        if length and length>max(1.5e9, f['gb']*1.5e9):raise ValueError('Download-Größe unerwartet hoch')
                        while True:
                            if self.cancel.is_set():raise InterruptedError('Download vom Benutzer abgebrochen')
                            part=response.read(1024*1024)
                            if not part:break
                            out.write(part);bytes_done+=len(part)
                            if bytes_done>total_expected*1.5+1e9:raise ValueError('Downloadmenge über Sicherheitsgrenze')
                            self.update(current_file=f['name'],bytes_done=int(bytes_done),progress=min(99,round(bytes_done/total_expected*100,1)),detail='Lade '+f['name'])
                        out.flush();os.fsync(out.fileno())
                    if tmp.stat().st_size<1024*1024:raise ValueError('Modelldatei verdächtig klein; Download abgebrochen')
                    if target.exists():raise FileExistsError('Zieldatei existiert inzwischen')
                    os.replace(tmp,target)
                finally:tmp.unlink(missing_ok=True)
            self.update(state='done',progress=100,detail='Modellpaket geladen. ComfyUI ggf. neu starten und Modellprüfung ausführen.')
        except InterruptedError as e:self.update(state='cancelled',detail=str(e))
        except Exception as e:self.update(state='error',detail=str(e)[:450])


# Farm inventory: read-only, bounded and intentionally does not publish paths.
def farm_model_inventory(root=None, shared=None, target=None, desktop_roots=(), own=()):
    from itertools import islice
    from farm_core import is_transfer_path
    roots=[]
    for value,location in [(Path(root)/'models' if root else None,'local'),
                           (shared,'shared'),(target,'external')]+[(p,'local') for p in desktop_roots]:
        if not value or is_transfer_path(value):continue
        try:
            p=Path(value).expanduser().resolve()
            if (p/'models').is_dir() and not (p/'checkpoints').is_dir():p=p/'models'
            if p.is_dir() and all(p!=x[0] for x in roots):roots.append((p,location))
        except (OSError,ValueError,RuntimeError):continue
    rows=[];seen=set()
    kinds=('checkpoints','diffusion_models','unet','loras','vae','text_encoders','clip','controlnet','audio_encoders','upscale_models')
    for base,location in roots[:8]:
        budget=400
        for kind in kinds:
            pending=[(base/kind,0)]
            while pending and budget>0 and len(rows)<160:
                folder,depth=pending.pop()
                try:
                    if folder.is_symlink() or not folder.is_dir():continue
                    for p in islice(folder.iterdir(),budget):
                        budget-=1
                        if p.is_symlink():continue
                        if depth<2 and p.is_dir():pending.append((p,depth+1));continue
                        if p.suffix.lower() not in ('.safetensors','.gguf','.ckpt','.pt','.pth','.bin') or not p.is_file():continue
                        n=p.stat().st_size
                        if n<=0:continue
                        key=(p.name.casefold(),kind,location,n)
                        if key not in seen:
                            seen.add(key);rows.append({'name':p.name[:180],'kind':kind,'location':location,'bytes':n,'evidence':'file'})
                        if len(rows)>=160:break
                except (OSError,ValueError):continue
    for m in (own if isinstance(own,(list,tuple)) else [])[:80]:
        if m.get('status')!='available' or len(rows)>=160:continue
        rows.append({'name':str(m.get('title') or 'Eigenes Modell')[:180],'kind':str(m.get('kind') or 'other')[:40],
                     'location':'local' if m.get('managed') else 'external','bytes':m.get('bytes',0),'evidence':'registered'})
    packages=[]
    for m in CATALOG:
        files=m['files']
        if not files:continue
        locations=set();ok=True
        for f in files:
            hits=[]
            for base,location in roots:
                try:
                    p=base/f['kind']/f['name']
                    if p.is_file() and p.stat().st_size>1024*1024:hits.append(location)
                except OSError:pass
            if not hits:ok=False;break
            locations.update(hits)
        if ok:packages.append({'id':m['id'],'locations':sorted(locations)})
    return {'files':rows,'packages':packages,'limited':len(rows)>=160}

def clean_farm_inventory(data):
    # NAS presence is untrusted metadata. Never use these values as filesystem paths or commands.
    if not isinstance(data,dict):return None
    files=[];packages=[]
    for row in (data.get('files') if isinstance(data.get('files'),list) else [])[:160]:
        if not isinstance(row,dict):continue
        name=row.get('name');location=row.get('location');kind=row.get('kind');size=row.get('bytes')
        if not isinstance(name,str) or not name or '/' in name or chr(92) in name or location not in ('local','shared','external'):continue
        files.append({'name':name[:180],'kind':str(kind)[:40],'location':location,'bytes':size if type(size) is int and 0<=size<10**13 else 0,'evidence':'registered' if row.get('evidence')=='registered' else 'file'})
    for row in (data.get('packages') if isinstance(data.get('packages'),list) else [])[:80]:
        if isinstance(row,dict) and isinstance(row.get('id'),str) and row['id'] in REGISTRY and isinstance(row.get('locations'),list):
            locations=[x for x in ('local','shared','external') if x in row['locations']]
            if locations:packages.append({'id':row['id'],'locations':locations})
    return {'files':files,'packages':packages,'limited':data.get('limited') is True}
