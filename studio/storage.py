"""Safe storage validation and user-requested export. No cloud credentials or raw FTP."""
from pathlib import Path
import os, shutil, uuid, hashlib
from farm_core import root_path, load_json, load_job_state, reject_transfer_path, is_transfer_path

PROVIDERS = [
    {'id':'local','name':'Lokaler Ordner','purpose':'queue_or_archive','state':'supported','note':'Für Solo oder lokale Tests; andere Stationen brauchen denselben Pfad.'},
    {'id':'nas','name':'NAS über SMB/NFS','purpose':'queue_or_archive','state':'supported_when_mounted','note':'Vorher im Betriebssystem als Ordner oder Laufwerk einbinden.'},
    {'id':'google_drive','name':'Google Drive (lokal synchronisierter Ordner)','purpose':'archive_only','state':'mounted_folder_only','note':'Nur Export; keine native Google-Anmeldung und keine verteilte Live-Queue.'},
    {'id':'icloud','name':'iCloud Drive (lokal synchronisierter Ordner)','purpose':'archive_only','state':'mounted_folder_only','note':'Nur Export; keine native Apple-ID-Anmeldung und keine verteilte Live-Queue.'},
    {'id':'sftp','name':'SFTP / SSHFS-Mount','purpose':'archive_only','state':'os_mount_only','note':'Nur bereits sicher eingebundene Ordner; keine Schlüssel oder Zugangsdaten in RenderFarm speichern.'},
    {'id':'ftp','name':'FTP','purpose':'not_supported','state':'not_implemented','note':'Unsicheres FTP wird nicht als aktive Job-Queue angeboten. SFTP/SSHFS empfohlen.'},
]
ARCHIVE_TYPES={'local','nas','google_drive','icloud','sftp'}

def archive_target(archive_root, archive_type='local'):
    if archive_type not in ARCHIVE_TYPES: raise ValueError('Archivzieltyp nicht unterstützt')
    if not archive_root: raise ValueError('Kein Archivziel eingestellt')
    reject_transfer_path(archive_root)
    path=Path(archive_root).expanduser().resolve()
    if not path.is_dir() or not os.access(path, os.W_OK): raise ValueError('Archivziel existiert nicht oder ist nicht schreibbar')
    return path

def capacity(path):
    if not path:return {'available':False,'detail':'Kein Ordner ausgewählt'}
    if is_transfer_path(path):return {'available':False,'detail':'Externer Transfer-Ordner ausgeschlossen'}
    try:
        folder=Path(path).expanduser()
        if not folder.is_dir():return {'available':False,'detail':'Ordner offline oder nicht verbunden'}
        usage=shutil.disk_usage(folder)
        return {'available':True,'total_gib':round(usage.total/1024**3,1),
                'used_gib':round(usage.used/1024**3,1),
                'free_gib':round(usage.free/1024**3,1)}
    except (OSError,ValueError) as ex:
        return {'available':False,'detail':'Kapazität konnte nicht ermittelt werden: '+str(ex)[:110]}

def test_farm(shared):
    if not shared: raise ValueError('Farm-Ordner fehlt')
    root=root_path(shared)
    root.mkdir(parents=True, exist_ok=True)
    folder=root/'diagnostics'
    folder.mkdir(exist_ok=True)
    ticket='test-'+uuid.uuid4().hex
    test=folder/ticket
    try:
        test.write_bytes(ticket.encode('ascii'))
        if test.read_bytes()!=ticket.encode('ascii'):raise OSError('Schreib-/Lesetest fehlgeschlagen')
        # Critical test: a queue needs to replace an ALREADY EXISTING JSON.
        temp=folder/(ticket+'.replace')
        try:
            temp.write_bytes(b'next')
            try:os.replace(temp,test)
            except PermissionError:
                return {'ok':False,'rename_supported':False,'capacity':capacity(shared),
                        'detail':'Schreiben/Lesen OK, ABER vorhandene JSON-Datei konnte nicht atomisch ersetzt werden (SMB/FRITZ!NAS). 0.8.8 nutzt bei Jobstatus einen unveraenderlichen Fallback. Fuer produktive Mehrrechner-Queues NAS-Rechte/SMB testen.'}
        finally:
            try:temp.unlink(missing_ok=True)
            except OSError:pass
        return {'ok':True,'rename_supported':True,'capacity':capacity(shared),
                'detail':'Lesen, Schreiben und atomisches Ersetzen im Testordner erfolgreich. Kein Nachweis fuer andere Worker.'}
    finally:test.unlink(missing_ok=True)

def export_video(shared,job_id,archive_root,archive_type='local'):
    from farm_core import safe_id
    if not safe_id(job_id): raise ValueError('Job-ID ungültig')
    root=root_path(shared)
    status=load_job_state(root/'queue'/job_id) or {}
    job=load_json(root/'queue'/job_id/'job.json',{}) or {}
    if job.get('id')!=job_id or job.get('kind')!='comfy_video' or status.get('state')!='DONE':
        raise ValueError('Nur fertige und bestätigte Videojobs können exportiert werden')
    name=status.get('output','')
    from pathlib import PurePath
    import re
    if not isinstance(name,str) or not re.fullmatch(r'RF_[a-f0-9]{8}_(?:wan22_5b|wan21_gguf)\.(?:mp4|webm|mov|gif)',name):
        raise ValueError('Ungültiger Videodateiname')
    src=root/'outputs'/name
    if not src.is_file() or not src.stat().st_size:raise ValueError('Ergebnisdatei fehlt')
    archive=archive_target(archive_root,archive_type)
    folder=archive/'RenderFarmStudio-Exports'
    reject_transfer_path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/name
    if dest.exists(): raise ValueError('Datei liegt bereits im Archiv; nicht überschrieben')
    temp=folder/(name+'.'+uuid.uuid4().hex+'.partial')
    try:
        with src.open('rb') as inp, temp.open('xb') as out:
            while block:=inp.read(1024*1024):out.write(block)
            out.flush();os.fsync(out.fileno())
        if temp.stat().st_size != src.stat().st_size:raise OSError('Archivkopie ist unvollständig')
        os.replace(temp,dest)
    finally:temp.unlink(missing_ok=True)
    return {'ok':True,'filename':dest.name,'bytes':dest.stat().st_size,'detail':'Video in das ausdrücklich konfigurierte Archiv kopiert; Original bleibt erhalten.'}
