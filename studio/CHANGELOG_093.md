# 0.9.3 Test-Alpha – manueller GPU-Start und Modellkatalog

- Kein ComfyUI-Start beim Öffnen des Studios, auch mit alter Autostart-Konfiguration. ComfyUI nur über expliziten Startbutton einer Renderstation/Solo; Worker erst nach eigener Aktivierung. Bereits separat laufendes ComfyUI wird nicht beendet. Keine OS-Dienste oder Autostart-Registrierung.
- Bestehende Ein-Ordner-Farm-Einrichtung, Windows-Verknüpfungen, Queue und Projekte bleiben erhalten.
- Bild-, Video- und Voice-Katalog mit groben Hardwareklassen und Quellen. Nicht alle Modelle der Welt; keine neuen Renderadapter oder automatische Modellinstallation. Nur bestehende Wan-Pakete können nach Bestätigung heruntergeladen werden.
- Hardwareklassen sind konservative redaktionelle Orientierung, keine gemessenen Minima. Quellen: ComfyUI README, offizielle Modellkarten/Repos (siehe Modellkatalog).
- DEB weiterhin ohne Maintainer-Skripte, mit validierten Dateipfaden und Berechtigungen. Keine Freigabe zur Installation auf Sanis Rechner, bis dessen Fehler diagnostiziert und echte Stationstests erfolgt sind.
