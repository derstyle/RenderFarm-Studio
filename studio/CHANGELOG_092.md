# RenderFarm Studio 0.9.2 – Sicherheitskorrektur / NICHT freigegeben

- Linux-Paket: explizite Berechtigungen 0755 fuer alle Paketverzeichnisse einschliesslich `./`, 0644 fuer normale Dateien und 0755 fuer den Starter. Kontrolle vor und nach Paketbau. Keine Systemdienste, Autostart-Eintraege oder Maintainer-Skripte im DEB.
- Windows: keine VBS/VBE/WSF-Dateien im Paket; Paketbau blockiert solche Dateien. Kein automatischer Programmstart am Installationsende. Normale Startmenue-Verknuepfungen bleiben erhalten (PowerShell/COM, kein VBS und kein Betriebssystem-Autostart).
- Keine Aenderung an ComfyUI-Modellen, Treibern, Bootloader oder NAS-Daten. ComfyUI-Start innerhalb des manuell gestarteten Studios bleibt unveraendert.
- Sanis Linux-Startfehler ist nicht diagnostiziert; kein Reparaturpaket fuer ein defektes Betriebssystem. Keine Installation auf realen Stationen, bis Ursache und Freigabe geklaert sind. Windows/Avira und GPU-Tests stehen aus.
