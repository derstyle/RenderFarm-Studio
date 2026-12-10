"""Technical inventory only. No inference, downloads, job submission or arbitrary code."""
import math
BACKENDS={'unknown','comfyui','forge','other'}
def _number(value):
    if value is None or value=='':return None
    if isinstance(value,bool):raise ValueError('Speicherwert muss eine Zahl sein')
    try:n=float(value)
    except (ValueError,TypeError):raise ValueError('Speicherwert muss eine Zahl sein')
    if not math.isfinite(n) or not 0<=n<=4096:raise ValueError('Speicherwert außerhalb 0–4096 GiB')
    return n
def normalize(raw=None):
    raw={} if raw is None else raw
    if not isinstance(raw,dict):raise ValueError('Technische Daten müssen ein Objekt sein')
    backend=raw.get('backend','unknown')
    if backend not in BACKENDS:raise ValueError('Unbekanntes Backend')
    minimum=_number(raw.get('min_vram_gib'));recommended=_number(raw.get('recommended_vram_gib'))
    if minimum is not None and recommended is not None and recommended<minimum:raise ValueError('Empfohlener VRAM darf nicht kleiner als Minimum sein')
    features=raw.get('features',[])
    if not isinstance(features,list) or any(not isinstance(x,str) for x in features):raise ValueError('Features müssen Textliste sein')
    return {'backend':backend,'min_vram_gib':minimum,'recommended_vram_gib':recommended,
            'min_ram_gib':_number(raw.get('min_ram_gib')),'quantization':str(raw.get('quantization') or '')[:80],
            'features':[x.strip()[:80] for x in features[:20] if x.strip()],
            'workflow_ref':str(raw.get('workflow_ref') or '')[:250],
            'evidence':'user_estimate','execution_status':'not_validated'}
def inventory(hw):
    hw=hw or {}
    values=[]
    for g in hw.get('gpu',[]):
        n=g.get('vram_gib')
        if type(n) in (int,float) and math.isfinite(n) and n>=0:values.append(n)
    ram=hw.get('ram_gib')
    return {'ram_gib':ram if type(ram) in (int,float) and math.isfinite(ram) and ram>=0 else None,
            'vram_gib':max(values,default=None)}
def assess(requirements,resources):
    r=normalize(requirements);low=[];unknown=[]
    for key,actual,label in [('min_vram_gib','vram_gib','VRAM'),('min_ram_gib','ram_gib','RAM')]:
        need=r[key];have=resources.get(actual)
        if need is None:unknown.append(label+'-Anforderung offen')
        elif need==0:continue
        elif type(have) not in (int,float) or not math.isfinite(have):unknown.append(label+' nicht ermittelt')
        elif have<need:low.append(label+' unter angegebenem Minimum')
    state='insufficient' if low else 'unknown' if unknown else 'candidate'
    return {'state':state,'reasons':low+unknown,'execution_status':'not_validated',
            'note':'Nur statisches Inventar; freier Speicher, Backend, Gewichte und Testlauf fehlen.'}
