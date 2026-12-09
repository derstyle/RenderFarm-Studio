# Speicheranbindungen – ehrlicher Stand (Alpha 0.5)

## Wichtig: zwei unterschiedliche Aufgaben

1. **Farm-Queue** braucht einen gemeinsam zugänglichen Ordner mit hinreichend zuverlässiger Sichtbarkeit und atomaren Verzeichnisoperationen. Lokal für Solo oder OS-seitig eingebundenes NAS (SMB/NFS) für vertrauenswürdige Worker. Diese Alpha hat noch keine Ende-zu-Ende-Authentifizierung.
2. **Archiv/Export** nimmt nur vom Benutzer ausgewählte und bestätigte **fertige Videos** entgegen. Es müssen nicht alle Worker gleichzeitig den Archivordner sehen können. Die Anwendung kopiert auf Wunsch in ein vorhandenes Dateisystem-Verzeichnis.

## Provider

- **Local / NAS:** Aktive Queue und Archive über bestehende Ordner.
- **Google Drive, iCloud Drive:** Export nur, wenn die jeweilige Desktop-Synchronisation oder ein OS-Mount einen lokalen Ordner bereitstellt. Keine native API, keine Konto-/Tokenverwaltung, kein garantierter Cloud-Upload-Abschluss.
- **SFTP:** Export nur über einen bereits eingebundenen Mount (SSHFS oder OS-Provider). Nicht die verteilte Queue dort betreiben, bevor Locking/Netzwerkverhalten getestet wurde.
- **FTP:** Nicht implementiert; keine Klartext-FTP-Anmeldung eingebaut. SFTP bevorzugen.
- **OneDrive, Nextcloud, Dropbox, WebDAV:** Noch keine native Providerintegration. Ein lokal eingebundener Ordner kann bei Bedarf als **Archiv** verwendet werden, ohne dass RenderFarm dessen Remote-Synchronisation garantiert.

## Sicherheit

RenderFarm speichert keine Cloud-Logins und lädt nicht ungefragt Dateien auf fremde Dienste. Für Archivkopien wird der vom Nutzer konfigurierte Ordner verwendet. Die Quelldatei bleibt erhalten; vorhandene Exportdateien werden nicht überschrieben.

**Hinweis:** Ein erfolgreich lokal erstellter Export in einen Cloud-Sync-Ordner sagt noch nichts über die spätere Übertragung zum Cloud-Server aus.
