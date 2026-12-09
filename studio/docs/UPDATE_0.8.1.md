# Installer-Reparatur 0.8.1

- Vorhandene Unified-Benutzerinstallation wird **in-place** aktualisiert.
- Erstinstallation bekommt einen festen Installationsordner (`RenderFarmStudioUnified/app`).
- Desktop-Symbol **nur bei Erstinstallation abfragen**; bei Updates keine erneute Nachfrage.
- Windows-Startmenü und optionale Desktop-Verknüpfung verwenden `pythonw.exe`, kein sichtbares Konsolenfenster.
- Verbleibender alter RenderFarm-Prozess auf Port 8765 wird **nicht ungefragt beendet**.
- Alte Prozesse führen bei belegtem Port jetzt zu einer klaren Meldung statt zum Öffnen eines falschen Browser-Tabs.
- Konfiguration, Auth-Sitzungen, alte Queue, Modelle und NAS-Daten bleiben erhalten.

**Release-Kennzeichnung:** Installer-Hotfix, keine neuen GPU-Renderzusagen.
