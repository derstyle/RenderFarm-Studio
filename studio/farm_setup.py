"""Safe, minimal setup of one existing or new private Farm in an OS-mounted folder.

No deletion, network credentials or automatic model downloads. Model storage is a
separate, per-station choice. Existing compatible queues are never overwritten.
"""
from pathlib import Path
import os
from farm_core import NAMESPACE, PROTOCOL_VERSION, ensure, load_json, is_transfer_path, reject_transfer_path


def inspect_base(selected):
    if not selected or not str(selected).strip():
        raise ValueError('Bitte einen gemeinsamen Farm-Ordner auswählen')
    reject_transfer_path(selected)
    folder = Path(selected).expanduser().resolve()
    if not folder.is_dir():
        raise ValueError('Der Ordner ist nicht verbunden oder existiert nicht')
    # Do not create a farm in a filesystem drive root, home, or the NAS root.
    if folder == folder.parent or folder == Path.home().resolve():
        raise ValueError('Bitte einen eigenen Farm-Unterordner auswählen, nicht das Laufwerk oder Benutzerverzeichnis')
    candidates = []
    def check(base):
        if is_transfer_path(base):return
        marker = base/NAMESPACE
        reject_transfer_path(marker)
        if not marker.exists(): return
        info = load_json(marker/'protocol.json')
        if not isinstance(info,dict) or info.get('protocol') != PROTOCOL_VERSION:
            raise ValueError('Vorhandene RenderFarm-Version im Ordner ist nicht kompatibel. Nichts wurde verändert.')
        candidates.append(base)
    check(folder)
    try:
        children = [x for x in folder.iterdir() if not is_transfer_path(x) and not x.is_symlink() and x.is_dir()]
    except OSError as exc:
        raise ValueError('Farm-Ordner kann nicht gelesen werden: '+str(exc)) from exc
    if len(children)>120:
        raise ValueError('Dieser Ordner enthält zu viele Unterordner. Bitte den eigentlichen Farm-Ordner auswählen.')
    for sub in children:
        if folder in candidates:
            try:check(sub)
            except (OSError,ValueError):continue
        else:check(sub)
    # Explicitly selected existing farm wins; never merge nested independent farms.
    if folder in candidates:
        others=[x.name for x in candidates if x != folder]
        return {'path':str(folder),'status':'existing','nested':False,
                'note':'Gewählter Farm-Ordner erkannt. Andere vorhandene Farmen bleiben unverändert.' if others else 'Bestehende Farm erkannt – Aufträge und Projekte bleiben erhalten.',
                'other_farms':others,'archive':str(folder/'Archiv'),'model_directory':str(folder/'Modelle')}
    if len(candidates)>1:
        names=', '.join(x.name for x in candidates[:5])
        raise ValueError('Mehrere Farmen gefunden ('+names+'). Bitte den gewünschten Farm-Unterordner direkt auswählen.')
    actual = candidates[0] if candidates else folder
    return {'path':str(actual), 'status':'existing' if candidates else 'new',
            'nested': bool(candidates and actual != folder),
            'note':('Bestehende Farm erkannt – Aufträge und Projekte bleiben erhalten.' if candidates else
                    'Noch keine Unified-Farm in diesem Ordner. Die benötigten Unterordner werden einmalig angelegt.'),
            'archive':str(actual/'Archiv'), 'model_directory':str(actual/'Modelle')}


def prepare_base(selected):
    """Validate first, then create only our own namespaced queue and optional archive.
    Returns a report; does not touch models, videos, third-party folders or other farms.
    """
    found=inspect_base(selected)
    base=Path(found['path'])
    archive=base/'Archiv'
    reject_transfer_path(archive)
    if archive.exists() and not archive.is_dir():
        raise ValueError('Archivpfad ist keine Ordnerstruktur; bitte den Zielordner in den Experteneinstellungen wählen')
    ensure(str(base))
    archive.mkdir(exist_ok=True)
    # DO NOT create empty shared 'Modelle' folders. Those can mask an existing
    # local library or a NAS model folder adjacent to the farm.
    return {**found,'archive':str(archive), 'created_archive':archive.is_dir()}


def farm_key(base):
    path=str(Path(base).expanduser().resolve()) if base else ''
    return path.casefold() if os.name=='nt' else path
