# 0.9.14 – Update und Neustart

- Windows-Installer startet nach erfolgreicher Installation die neue Version als normaler Benutzer. Kein Start aus erhoehtem Installer.
- Lokale Zustimmung fuer Ein-Klick-Farmupdate; nur exakte Windows-Release-ZIPs aus dem festgelegten offiziellen GitHub-Repository, Digest und Groesse unabhaengig vom NAS geprueft. Entwicklungsartefakte manuell installieren.
- Lokales Staging, sicherer Dienststopp, Installation und Versionskontrolle beim Start. Keine fremden Prozesse, keine Auto-Freigabe vom Sender, kein Windows-Schutz-Bypass. Updateprotokoll logs/update.log.
- Alte Dienstkennung bleibt verbindlich. Bei Konflikt alte App bewusst beenden. Kein automatischer Worker-Neustart. Kein automatischer Rollback.
