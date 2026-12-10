"""Portable updater/diagnostic – never kills Python tasks by process name."""
import argparse,sys
from service_lifecycle import other_renderfarms,stop_owned_service,read_record

def update_handoff():
    found=other_renderfarms()
    if not found:
        print('Kein RenderFarm-Dienst aktiv. Update moeglich.')
        return 0
    record=read_record()
    for entry in found:
        print('Aktiv: Port',entry['port'],'Version',entry['version'])
        if not record or entry['port']!=record.get('port') or not entry['managed']:
            print('Aeltere/andere Instanz ohne sichere Dienststeuerung. Einmalig in der App/Task-Manager beenden.')
            print('Keine fremden Python-Prozesse werden beendet.')
            return 2
    # Launching the update installer already authorizes graceful local shutdown.
    print('RenderFarm wird fuer das Update automatisch geordnet beendet ...')
    ok,note=stop_owned_service();print(note)
    return 0 if ok else 3

def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=('update','stop','status'));args=parser.parse_args()
    if args.action=='status':
        for e in other_renderfarms():print('Port',e['port'],'Version',e['version'],'Steuerbar',e['managed'])
        return 0
    if args.action=='update':return update_handoff()
    rec=read_record()
    if not rec:print('Kein steuerbarer Dienst gefunden.');return 2
    if input('RenderFarm beenden? Tippe JA: ').strip().upper()!='JA':return 3
    ok,note=stop_owned_service();print(note)
    return 0 if ok else 3

if __name__=='__main__':sys.exit(main())
