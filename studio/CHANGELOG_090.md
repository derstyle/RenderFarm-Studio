# Unified Alpha 0.9.0 · Sender Studio UX / Ausgabeprofile

## Neues Sender-Layout
- Oben Medienart **Bild / Video / Audio**, deutlich als implementiert oder in Entwicklung gekennzeichnet. Nur Video hat einen getesteten lokalen ComfyUI-Renderadapter; Bild-/Audio-Generierung ist noch nicht aktiv.
- Darunter **Einzelshot / Bildserie / Projekt-ZIP**. Bisherige Funktionen einschließlich ZIP-Batch, Projektbild-Auswahl, Einzelshot, NAS-Verbindungstest, Endframe-/Videoreferenz-Vormerkung und Storyboard bleiben vorhanden.
- Gemeinsame Ausgabeparameter: **16:9 (512x288), 9:16 (288x512), 4:5 (320x400), 1:1 (384x384)**; Qualitätsprofile Schnell 16, Standard 24, Detail 32 Sampling-Schritte. Basisgrößen für GPU-Test, keine 4K- oder Qualitätsgarantie.
- Ausgabeeinstellungen gelten auch für Projekt-Batchs mit dem implementierten Wan-2.2-5B-Adapter; bestehende Jobs behalten ihre Einstellungen.
- Stationsauswahl zentral statt doppelt. Nur relevante Eingabeformulare werden gezeigt; ältere Jobs und Farmdaten bleiben im selben Protokoll und Verzeichnis.

## Ehrlich begrenzt
- Audio-Generierung, Speech/TTS/STT und Text-zu-Bild sind **nicht** als Renderadapter implementiert. Die Medienauswahl markiert diese als in Entwicklung und kann keine falschen Aufträge verschicken.
- Bildserie ist derzeit eine geordnete **Storyboard-Ablage**, keine Bewegungsinterpolation und kein Batch-Video-Renderer.
- Die zusätzlichen Seitenverhältnisse ändern Wan-Latent-Auflösung, aber ComfyUI muss mit dem Startbild und Modell umgehen können. Auf eine passende Vorlage zuschneiden, bevor Rendering startet.
- Ein neues Projektformat/Qualitätsprofil wird nur von Worker 0.9.0 oder neuer garantiert berücksichtigt; bitte alle Farmstationen aktualisieren.
- Vollständige Projektdateien werden nicht automatisch ausgeführt. Projektimport ist nur für vertrauenswürdige ZIPs und enthält keine Ausführung von Code.

## Installation
Ein gemeinsamer Installer/Update wie bisher; keine zusätzlichen versionierten Anwendungsordner, keine automatische Bereinigung von NAS-Modellen, Jobs oder Einstellungen. Windows: ZIP vollständig entpacken und `INSTALL_WINDOWS.cmd` ausführen, nachdem RenderFarm über `Beenden` geschlossen wurde. Linux: für Debian-basierte Systeme `.deb`, sonst das Skript aus dem ZIP.
