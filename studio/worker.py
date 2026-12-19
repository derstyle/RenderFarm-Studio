"""Local ComfyUI renderer and cooperative NAS worker. No code from queue is executed."""
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode
import urllib.error, json, time, uuid, random, threading, platform, os
from farm_core import utc,load_json,load_job_state,atomic_json,list_jobs,claim,ensure,root_path,PROTOCOL_VERSION,result_filename

COMFY='http://127.0.0.1:8188'
WORKFLOWS={
 'wan22_5b':('wan22_5b_local_api.json',{'UNETLoader':'wan2.2_ti2v_5B_fp16.safetensors','VAELoader':'wan2.2_vae.safetensors'}),
 'wan21_gguf':('wan21_legacy_approved_workflow.json',{'UnetLoaderGGUF':'wan2.1-i2v-14b-480p-Q3_K_S.gguf','VAELoader':'wan_2.1_vae.safetensors'})
}

def _get(path, timeout=7, base=None):
    with urlopen((base or COMFY)+path,timeout=timeout) as r:return json.loads(r.read())
def _post(path, data, timeout=15, base=None):
    body=json.dumps(data).encode('utf-8')
    with urlopen(Request((base or COMFY)+path,body,headers={'Content-Type':'application/json'}),timeout=timeout) as r:
        raw=r.read();return json.loads(raw) if raw.strip() else {}

def workflow(profile):
    if profile not in WORKFLOWS:raise ValueError('Unbekanntes Videoprofil')
    path=Path(__file__).resolve().parent/'templates'/WORKFLOWS[profile][0]
    doc=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(doc,dict) or not all(isinstance(v,dict) and 'class_type' in v for v in doc.values()):
        raise ValueError('Workflow im Paket ungültig')
    return doc

_PREFLIGHT_LOCK=threading.RLock()
_PREFLIGHT_CACHE={}

def preflight(profile,base=None):
    with _PREFLIGHT_LOCK:
        return _preflight(profile,base)

def cached_preflight(profile,base=None):
    key=(profile,base or COMFY)
    with _PREFLIGHT_LOCK:
        old=_PREFLIGHT_CACHE.get(key)
        if old and time.monotonic()-old[0]<10:return dict(old[1])
        result=preflight(profile,base=base)
        if len(_PREFLIGHT_CACHE)>=16:_PREFLIGHT_CACHE.clear()
        _PREFLIGHT_CACHE[key]=(time.monotonic(),result)
        return dict(result)

def _preflight(profile,base=None):
    """Verify local ComfyUI node classes and required model filenames; never download."""
    wf=workflow(profile)
    try:
        info=_get('/object_info',timeout=14,**({'base':base} if base else {}))
    except (OSError,ValueError,urllib.error.URLError,TimeoutError) as e:
        return {'ready':False,'detail':'ComfyUI nicht erreichbar: '+str(e)[:160]}
    if not isinstance(info,dict):return {'ready':False,'detail':'ComfyUI API lieferte keine gültigen Node-Daten'}
    missing=sorted(set(x['class_type'] for x in wf.values())-set(info))
    if missing:
        note='ComfyUI-Nodes fehlen: '+', '.join(missing)
        if 'UnetLoaderGGUF' in missing:
            note+=' · Wan 2.1 GGUF benoetigt die optionale Erweiterung ComfyUI-GGUF (city96). Wan 2.2 5B ist davon unabhaengig.'
        return {'ready':False,'detail':note}
    missing_models=[];unverified=[];models=[]
    for node in wf.values():
        model_type=node['class_type'];inp=node.get('inputs',{})
        for key in ('unet_name','clip_name','vae_name'):
            if key not in inp:continue
            val=inp[key]
            if not isinstance(val,str):continue
            spec=(info.get(model_type,{}).get('input') or {}).get('required',{}).get(key)
            known=isinstance(spec,list) and bool(spec) and isinstance(spec[0],list)
            ok=known and val in spec[0]
            models.append({'name':val,'node':model_type,'state':'recognized' if ok else 'missing' if known else 'unverified'})
            if not known:unverified.append(f'{model_type}: {val}')
            elif not ok:missing_models.append(f'{model_type}: {val}')
    if missing_models:return {'ready':False,'models':models,'detail':'Modelle nicht im lokalen ComfyUI gefunden: '+', '.join(missing_models)}
    if unverified:return {'ready':False,'models':models,'detail':'Modellliste durch ComfyUI nicht bestätigt: '+', '.join(unverified)}
    return {'ready':True,'models':models,'detail':'Nodes und Modellnamen in ComfyUI erkannt; GPU-Rendertest noch offen'}

def _upload_image(path,base=None):
    path=Path(path);ext=path.suffix.lower()
    if ext not in ('.png','.jpg','.jpeg','.webp'):raise ValueError('Unzulässiges Bildformat')
    if path.stat().st_size>30*1024*1024:raise ValueError('Bild >30 MiB')
    boundary='rf'+uuid.uuid4().hex
    mime='jpeg' if ext in ('.jpg','.jpeg') else ext[1:]
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="image"; filename="{path.name}"\r\nContent-Type: image/{mime}\r\n\r\n').encode()+path.read_bytes()+f'\r\n--{boundary}--\r\n'.encode()
    with urlopen(Request((base or COMFY)+'/upload/image',data=body,headers={'Content-Type':'multipart/form-data; boundary='+boundary}),timeout=45) as r:
        response=json.loads(r.read())
    name=response.get('name')
    if not isinstance(name,str) or not name:raise RuntimeError('ComfyUI Bild-Upload fehlgeschlagen')
    return name

OUTPUT_DIMENSIONS={'16:9':(512,288),'9:16':(288,512),'4:5':(320,400),'1:1':(384,384)}
OUTPUT_QUALITY_STEPS={'fast':16,'balanced':24,'detail':32}

def configure_video_output(wf,job):
    """Explicit bounded output profiles, backwards-compatible with old jobs."""
    aspect=job.get('aspect_ratio','16:9');quality=job.get('render_quality','balanced')
    if aspect not in OUTPUT_DIMENSIONS or quality not in OUTPUT_QUALITY_STEPS:
        raise RuntimeError('Unbekanntes Ausgabe-/Qualitätsprofil. Bitte Job aktualisieren.')
    w,h=OUTPUT_DIMENSIONS[aspect]
    wf['55']['inputs']['width'],wf['55']['inputs']['height']=w,h
    wf['3']['inputs']['steps']=OUTPUT_QUALITY_STEPS[quality]
    return {'width':w,'height':h,'steps':OUTPUT_QUALITY_STEPS[quality]}

def queue_prompt_state(pid,base=None,timeout=12):
    """Only trust complete queue snapshots with the known ComfyUI row format."""
    q=_get('/queue',timeout=timeout,base=base)
    if not isinstance(q,dict):return 'unknown'
    for key in ('queue_running','queue_pending'):
        rows=q.get(key)
        if not isinstance(rows,list) or any(not isinstance(row,(list,tuple)) or len(row)<2 or not isinstance(row[1],str) for row in rows):return 'unknown'
    if any(row[1]==pid for row in q['queue_running']):return 'running'
    if any(row[1]==pid for row in q['queue_pending']):return 'pending'
    return 'absent'

def cancel_running_prompt(pid,base=None,timeout=12):
    # The dedicated endpoint is atomic and scoped to one job. Never fall back
    # to /interrupt, which is global on older ComfyUI versions.
    import re
    if not isinstance(pid,str) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,128}',pid):raise ValueError('Ungueltige Prompt-ID')
    try:
        result=_post('/api/jobs/'+pid+'/cancel',{},timeout=timeout,base=base)
        return isinstance(result,dict) and result.get('cancelled') is True
    except urllib.error.HTTPError as exc:
        if exc.code in (404,405,501):return False
        raise

def force_stop_prompt(pid,base=None):
    """Bounded best effort; a detached monitor is not proof of GPU cancellation."""
    try:
        # Atomic per-job API handles the pending/running race. Older engines
        # only get the targeted pending-delete fallback, never global interrupt.
        supported=cancel_running_prompt(pid,base=base,timeout=4)
        if not supported and queue_prompt_state(pid,base=base,timeout=4)=='pending':
            _post('/queue',{'delete':[pid]},timeout=4,base=base)
        if queue_prompt_state(pid,base=base,timeout=4)=='absent':
            time.sleep(.25)
            if queue_prompt_state(pid,base=base,timeout=4)=='absent':
                return {'cancelled':True,'note':'Sofortabbruch: eigener Prompt nicht mehr in der ComfyUI-Queue.','prompt_id':pid}
    except (OSError,ValueError,TypeError,KeyError):pass
    return {'cancelled':True,'note':'Sofortabbruch: RenderFarm-Überwachung beendet; GPU-Stopp nicht bestätigt. ComfyUI lokal prüfen.','prompt_id':pid,'gpu_stop_unconfirmed':True}

def render(shared,job,progress,cancel_requested,stopping,base=None,monitor_release=None,force_requested=None):
    opts={'base':base} if base else {}
    profile=job.get('profile','wan22_5b');wf=workflow(profile)
    ready=preflight(profile,**opts)
    if not ready['ready']:raise RuntimeError(ready['detail'])
    jid=job['id'];root=root_path(shared)
    filename=job.get('filename')
    if filename not in ('reference.png','reference.jpeg','reference.jpg','reference.webp'):raise RuntimeError('Referenzbild fehlt')
    source=root/'assets'/jid/filename
    if not source.is_file():raise RuntimeError('Bild nicht im Farm-Speicher')
    if cancel_requested():return {'cancelled':True,'note':'Abbruch vor GPU-Start'}
    wf['56']['inputs']['image']=_upload_image(source,**opts)
    wf['6']['inputs']['text']=job['prompt']
    wf['3']['inputs']['seed']=random.randrange(1,2**32)
    configure_video_output(wf,job)
    if profile=='wan22_5b':
        duration=job.get('duration_s',5)
        wf['55']['inputs']['length']=16*duration+1
    wf['58']['inputs']['filename_prefix']='RenderFarm_'+jid[:12]
    if cancel_requested():return {'cancelled':True,'note':'Abbruch vor GPU-Start'}
    progress(0,'ComfyUI-Workflow wird geprüft und eingesendet')
    response=_post('/prompt',{'prompt':wf,'client_id':'rf-'+jid},timeout=30,**opts)
    pid=response.get('prompt_id')
    if not pid:raise RuntimeError('ComfyUI hat Workflow abgelehnt: '+str(response.get('node_errors') or response)[:350])
    progress(0,'ComfyUI rendert (kein verlässlicher Prozentwert verfügbar)',prompt_id=pid)
    start=time.monotonic();last_heartbeat=0;warned=False;absent_count=0;delete_sent=False;interrupt_sent=False
    while time.monotonic()-start<7200:
        if force_requested and force_requested():return force_stop_prompt(pid,base=base)
        # Worker stop = pause new tasks, do not globally interrupt ComfyUI.
        if monitor_release and monitor_release(pid):return {'cancelled':True,'note':'Lokaler Benutzer hat Renderstopp bestaetigt; Worker-Ueberwachung beendet.'}
        if cancel_requested() and not warned:
            warned=True
            progress(0,'Storno angefordert; eigener Prompt wird gezielt abgebrochen, wenn unterstützt.',prompt_id=pid,state='CANCEL_REQUESTED')
        if time.monotonic()-last_heartbeat>8:
            progress(0,'GPU arbeitet; Fortschritt wird erst bei Ergebnis bestätigt' if not warned else 'Storno wartet auf sicheren Abschluss',prompt_id=pid,state='CANCEL_REQUESTED' if warned else 'RUNNING')
            last_heartbeat=time.monotonic()
        try:history=_get('/history/'+pid,timeout=12,**opts)
        except (urllib.error.URLError,OSError,TimeoutError):
            history=None
            if not warned:time.sleep(3);continue
        if force_requested and force_requested():return force_stop_prompt(pid,base=base)
        record=(history or {}).get(pid)
        if warned and not record:
            try:
                position=queue_prompt_state(pid,base=base)
                if position=='pending' and not delete_sent:
                    _post('/queue',{'delete':[pid]},**opts);delete_sent=True
                if position=='running' and not interrupt_sent:
                    cancel_running_prompt(pid,base=base);interrupt_sent=True
                absent_count=absent_count+1 if position=='absent' else 0
                if absent_count>=2:return {'cancelled':True,'note':'Storno abgeschlossen: eigener Prompt nicht mehr in der ComfyUI-Queue; kein Ergebnis vorhanden.'}
            except (OSError,ValueError,TypeError,KeyError):absent_count=0
        if record:
            if monitor_release and monitor_release(None):return {'cancelled':True,'note':'Lokaler Benutzer hat Renderstopp bestaetigt; Worker-Ueberwachung beendet.'}
            status=record.get('status') or {}
            if status.get('status_str')=='error':
                if warned and queue_prompt_state(pid,base=base)=='absent':return {'cancelled':True,'note':'ComfyUI meldet Abschluss nach Storno.'}
                raise RuntimeError('ComfyUI-Fehler: '+str(status.get('messages',[]))[:240])
            out=[]
            for outputs in (record.get('outputs') or {}).values():
                for key in ('videos','gifs','images'):out.extend(outputs.get(key) or [])
            matches=[x for x in out if isinstance(x,dict) and str(x.get('filename','')).lower().endswith(('.mp4','.webm','.mov','.gif'))]
            if not matches:
                if warned and status.get('completed') is True:return {'cancelled':True,'note':'ComfyUI-Auftrag beendet; kein Video vorhanden'}
                raise RuntimeError('ComfyUI hat keine Videodatei in der History gemeldet')
            item=matches[0];file=str(item.get('filename',''));suffix=Path(file).suffix.lower()
            query=urlencode({'filename':file,'subfolder':item.get('subfolder',''),'type':item.get('type','output')})
            output=root/'outputs'/result_filename(job,suffix)
            tmp=output.with_name(output.name+'.partial.'+uuid.uuid4().hex)
            try:
                with urlopen((base or COMFY)+'/view?'+query,timeout=90) as response,tmp.open('xb') as f:
                    total=0
                    while True:
                        chunk=response.read(1024*1024)
                        if not chunk:break
                        total+=len(chunk)
                        if total>1024**3:raise RuntimeError('Video über 1 GiB – Transfer abgebrochen')
                        f.write(chunk)
                    f.flush();os.fsync(f.fileno())
                if total==0:raise RuntimeError('Videoausgabe leer')
                os.replace(tmp,output)
            finally:tmp.unlink(missing_ok=True)
            return {'output':output.name,'late_cancel':bool(warned)}
        time.sleep(3)
    raise TimeoutError('ComfyUI meldet nach 2 Stunden noch kein Ergebnis; manueller Check erforderlich')

def video_job_endpoint(job,cfg):
    """Check eligibility before claiming. Connectivity jobs never need GPU or ComfyUI."""
    from comfy_service import resolve_endpoint
    endpoint=resolve_endpoint(cfg.get('comfy_port',0))
    if not endpoint['reachable']:return '', 'Warte auf eindeutigen lokalen ComfyUI-Server'
    profile=job.get('profile','wan22_5b')
    result=cached_preflight(profile,base=endpoint['url'])
    return (endpoint['url'],'') if result.get('ready') else ('',result.get('detail','Modelle fehlen'))

class Worker:
    def __init__(self,get_config):
        self.get_config=get_config;self.stop=threading.Event();self.thread=None;self.last_error='';self.active_job=None;self.monitor_job=None;self.monitor_lock=threading.Lock();self.release_monitor=threading.Event()
    def request_monitor_release(self,jid):
        with self.monitor_lock:
            if self.active_job!=jid or self.monitor_job!=jid:raise ValueError('Auftrag ist nicht in der lokalen Renderüberwachung; bitte Status erneut prüfen.')
            self.stop.set();self.release_monitor.set()
    def running(self):return bool(self.thread and self.thread.is_alive())
    def start(self):
        if self.running():
            if self.stop.is_set():
                raise ValueError('Worker wartet noch auf sicheren Abschluss des aktuellen Jobs. Bitte erst danach erneut starten.')
            return
        self.stop.clear();self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start();threading.Thread(target=self.heartbeat,daemon=True).start()
    def close(self):self.stop.set()
    def heartbeat(self):
        while self.running():
            cfg=self.get_config()
            try:
                root=ensure(cfg['shared_root'])
                station=cfg['station_id']
                atomic_json(root/'stations'/(station+'.json'),{
                    'station':station,'hostname':cfg.get('station_name',station),
                    'platform':platform.system(),'protocol':PROTOCOL_VERSION,'app_version':'0.9.25-unified','last_seen':utc(),
                    'online':True,'busy':self.active_job,'inventory':cfg.get('_inventory',{}),'profiles':['wan21_gguf','wan22_5b']})
            except (OSError,ValueError,TypeError) as exc:self.last_error=str(exc)
            time.sleep(12)
    def loop(self):
        checks={}
        while not self.stop.is_set():
            cfg=self.get_config();shared=cfg.get('shared_root');station=cfg['station_id']
            try:
                root=ensure(shared)
                atomic_json(root/'stations'/(station+'.json'),{'station':station,'hostname':cfg.get('station_name',station),
                    'platform':platform.system(),'protocol':PROTOCOL_VERSION,'app_version':'0.9.25-unified','last_seen':utc(),'online':True,'busy':self.active_job,
                    'inventory':cfg.get('_inventory',{}),'profiles':['wan21_gguf','wan22_5b']})
                for job in list_jobs(shared):
                    if self.stop.is_set():break
                    if job.get('station') not in ('auto',station):continue
                    state=(job.get('status') or {}).get('state') or job.get('state','PENDING')
                    if state!='PENDING':continue
                    jid=job['id'];folder=root/'queue'/jid
                    base=''
                    if job.get('kind')=='comfy_video' and 'comfy_port' in cfg:
                        # Short negative cache avoids hammering the API while Desktop boots.
                        key=(shared,cfg.get('comfy_port'),job.get('profile','wan22_5b'))
                        old=checks.get(key)
                        if old and time.monotonic()-old[0]<10 and not old[1]:
                            self.last_error=old[2];continue
                        try:base,note=video_job_endpoint(job,cfg)
                        except (OSError,ValueError,TypeError,KeyError) as exc:base,note='',str(exc)[:240]
                        checks={key:(time.monotonic(),base,note)}
                        if not base:self.last_error=note;continue
                        self.last_error=''
                    if self.stop.is_set():break
                    if not claim(shared,jid,station):continue
                    self.active_job=jid
                    started=utc()
                    def update(percent,detail,state='RUNNING',prompt_id=None,output=None,gpu_stop_unconfirmed=False):
                        atomic_json(folder/'state.json',{'state':state,'station':station,'updated':utc(),
                            'progress':percent,'detail':detail,'prompt_id':prompt_id,'gpu_stop_unconfirmed':gpu_stop_unconfirmed,'started':started,**({'finished':utc()} if state in ('DONE','ERROR','CANCELLED') else {}),'station_name':cfg.get('station_name',station),**({'output':output} if output else {})})
                    try:
                        if (folder/'cancel.json').exists():update(0,'Vor Start storniert','CANCELLED')
                        elif job['kind']=='connectivity':
                            report='RenderFarm NAS-TEST (KEIN VIDEO)\nStation: '+station+'\nJob: '+jid+'\nUTC: '+utc()+'\n'
                            name=result_filename(job,'.txt')
                            (root/'outputs'/name).write_text(report,encoding='utf-8')
                            update(100,'Dateiübertragung bestätigt; kein KI-Video erzeugt','DONE',output=name)
                        elif job['kind']=='comfy_video':
                            opts={}
                            if base:opts={'base':base}
                            def monitor_release(pid):
                                with self.monitor_lock:
                                    self.monitor_job=jid if pid is not None else None
                                    return self.release_monitor.is_set()
                            with self.monitor_lock:self.release_monitor.clear();self.monitor_job=None
                            outcome=render(shared,job,update,lambda:(folder/'cancel.json').exists(),self.stop,monitor_release=monitor_release,force_requested=lambda:(folder/'force_cancel.json').is_file(),**opts)
                            if outcome.get('cancelled'):update(0,outcome['note'],'CANCELLED',prompt_id=outcome.get('prompt_id'),gpu_stop_unconfirmed=outcome.get('gpu_stop_unconfirmed',False))
                            else:
                                note='Video: '+outcome['output']
                                if outcome.get('late_cancel'):note+=' · Storno zu spät: Render wurde beendet'
                                update(100,note,'CANCELLED' if outcome.get('late_cancel') else 'DONE',output=outcome['output'])
                        else:raise ValueError('Unbekannter Jobtyp')
                    except Exception as exc:update(0,str(exc)[:400],'ERROR')
                    finally:
                        with self.monitor_lock:self.monitor_job=None;self.release_monitor.clear();self.active_job=None
            except (OSError,ValueError,TypeError) as exc:self.last_error=str(exc)
            self.stop.wait(2)


