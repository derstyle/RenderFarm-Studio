"""Authenticated app-facing inventory of confirmed, job-owned farm results.
Never scans arbitrary user folders, renames queue files or follows result symlinks.
"""
from pathlib import Path
from farm_core import root_path, safe_id, load_json, load_job_state, valid_result_name, list_jobs, name_slug, result_day
from project_import import project_result_metadata

MIME={'.mp4':'video/mp4','.webm':'video/webm','.mov':'video/quicktime','.gif':'image/gif','.txt':'text/plain; charset=utf-8'}

def result_job(shared,jid):
    if not safe_id(jid):raise ValueError('Job-ID ungültig')
    root=root_path(shared)
    folder=root/'queue'/jid
    if folder.is_symlink() or (root/'queue').is_symlink():raise ValueError('Unsicherer Auftragsordner')
    job=load_json(folder/'job.json') or load_json(folder/'descriptor.json')
    if not isinstance(job,dict) or job.get('id')!=jid or job.get('kind') not in ('comfy_video','connectivity'):
        raise ValueError('Auftrag nicht vorhanden')
    status=load_job_state(folder)
    if status.get('state')!='DONE':raise ValueError('Auftrag ist noch nicht erfolgreich abgeschlossen')
    return root,job,status

def owned_result_path(root,job,status):
    name=status.get('output','')
    if not valid_result_name(job['id'],name,video_only=job.get('kind')=='comfy_video') or (job.get('kind')=='connectivity' and not str(name).endswith('.txt')):
        raise ValueError('Keine bestätigte Ergebnisdatei')
    base=root/'outputs';p=base/name
    if base.is_symlink() or p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(root.resolve()) or p.suffix.lower() not in MIME:
        raise ValueError('Ergebnisdatei fehlt oder ist unsicher')
    if not p.stat().st_size:raise ValueError('Ergebnisdatei ist leer')
    return p

def labels(shared,job,cache=None):
    pid=job.get('project_id')
    if not safe_id(pid):return {'project_name':'','persona_name':'','source_system':''}
    data={}
    if not job.get('project_name'):
        if cache is not None and pid in cache:data=cache[pid]
        else:
            try:data=project_result_metadata(shared,pid)
            except (OSError,ValueError,TypeError):data={}
            if cache is not None:cache[pid]=data
    return {k:str(job.get(k) or data.get(k) or '')[:120] for k in ('project_name','persona_name','source_system')}

def result_export_name(job,status,suffix,meta,include_project=False):
    """Human-friendly artifact name; the full ID stays in the internal record."""
    fragments=[result_day(job,status)]
    if include_project and meta.get('project_name'):fragments.append(name_slug(meta['project_name'],36,'Projekt'))
    if job.get('shot_id'):fragments.append(name_slug(job['shot_id'],24,'Shot'))
    fragments.append(name_slug(job.get('title'),45,'Auftrag'))
    return '__'.join(fragments)+'__'+job['id'][:12]+suffix

def project_folder(job,meta):
    pid=job.get('project_id')
    if not safe_id(pid):return 'Einzelauftraege'
    project=meta.get('project_name') or 'Projekt'
    persona=meta.get('persona_name') or ''
    label=(persona+' - ' if persona and persona.casefold() not in project.casefold() else '')+project
    return name_slug(label,64,'Projekt')+'--'+pid[:12]

def describe(shared,root,job,status,cache=None):
    meta=labels(shared,job,cache)
    media='video' if job.get('kind')=='comfy_video' else 'test'
    available=False;filename='';download='';archive_name='';size=0;reason=''
    try:
        p=owned_result_path(root,job,status)
        filename=p.name;size=p.stat().st_size;available=True
        archive_name=result_export_name(job,status,p.suffix,meta)
        download=result_export_name(job,status,p.suffix,meta,include_project=True)
    except (OSError,ValueError) as exc:reason=str(exc)[:180]
    from farm_learning import review_label
    return {'review_label':review_label(root,job) if media=='video' else '', 'id':job['id'],'title':str(job.get('title') or 'Auftrag')[:120],
            'project_id':job.get('project_id') if safe_id(job.get('project_id')) else None,**meta,
            'project_folder':project_folder(job,meta),'shot_id':str(job.get('shot_id') or '')[:55],
            'media_type':media,'format':Path(filename).suffix.lstrip('.'),'available':available,
            'filename':filename,'download_name':download,'bytes':size,'reason':reason,
            'station':str(status.get('station_name') or status.get('station') or job.get('station') or '')[:120],
            'station_id':str(status.get('station') or job.get('station') or '')[:45],
            'created':str(job.get('created') or ''),'finished':str(status.get('finished') or status.get('updated') or ''),
            'duration_s':job.get('duration_s') if media=='video' else None,'aspect_ratio':job.get('aspect_ratio') if media=='video' else None,
            'archive_relative':str(Path('RenderFarmStudio-Exports')/project_folder(job,meta)/result_day(job,status)/archive_name) if available and media=='video' else ''}

def list_results(shared,query='',media='all',page=1,page_size=24,order='newest'):
    if media not in ('all','video','test') or order not in ('newest','oldest'):raise ValueError('Unbekannter Ergebnisfilter')
    page=int(page);page_size=int(page_size)
    if page<1 or not 1<=page_size<=50:raise ValueError('Ungültige Seitengröße')
    if not shared:return {'results':[],'total':0,'page':1,'pages':1,'connected':False}
    root=root_path(shared)
    if (root/'queue').is_symlink():raise ValueError('Unsicherer Auftragsordner')
    cache={};rows=[];terms=str(query)[:180].casefold().split()
    # Deliberately independent of the live queue's 250/500-row display cap.
    # Scan descriptors on demand, but stat actual media only on the visible page.
    for job in list_jobs(shared,limit=None):
        state=job.get('status') or {}
        if state.get('state')!='DONE' or job.get('kind') not in ('comfy_video','connectivity'):continue
        kind='video' if job['kind']=='comfy_video' else 'test'
        if media!='all' and kind!=media:continue
        meta=labels(shared,job,cache)
        hay=' '.join(str(v or '') for v in (job.get('title'),meta.get('project_name'),meta.get('persona_name'),meta.get('source_system'),job.get('shot_id'),state.get('station_name'),state.get('station'),job.get('station'),state.get('output'),job.get('created'),state.get('finished'),job.get('id'))).casefold()
        if not all(term in hay for term in terms):continue
        rows.append((job,state))
    rows.sort(key=lambda pair:(str(pair[1].get('finished') or pair[1].get('updated') or pair[0].get('created') or ''),pair[0]['id']),reverse=order=='newest')
    total=len(rows);pages=max(1,(total+page_size-1)//page_size);page=min(page,pages)
    return {'results':[describe(shared,root,j,s,cache) for j,s in rows[(page-1)*page_size:page*page_size]],
            'total':total,'page':page,'pages':pages,'connected':True}

def get_result(shared,jid):
    root,job,status=result_job(shared,jid)
    path=owned_result_path(root,job,status)
    meta=describe(shared,root,job,status)
    return path,meta

def byte_range(value,size):
    """Single HTTP byte interval including suffix ranges; invalid -> ValueError."""
    import re
    if not value:return 0,size-1,False
    m=re.fullmatch(r'bytes=(\d{0,20})-(\d{0,20})',value.strip())
    if not m or not any(m.groups()) or size<=0:raise ValueError('Ungültiger Bytebereich')
    start,end=m.groups()
    if not start:
        length=int(end)
        if length<=0:raise ValueError('Ungültiger Bytebereich')
        return max(0,size-length),size-1,True
    a=int(start);b=min(size-1,int(end)) if end else size-1
    if a>=size or b<a:raise ValueError('Ungültiger Bytebereich')
    return a,b,True
