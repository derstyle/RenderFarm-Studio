# RenderFarm Studio Unified Alpha 0.8.7 – NAS, Sender, Modellhub & UI

**Stand: 27.11.2026 – Test-Alpha, noch kein Produktionsrelease.**

## Neu

- **SMB/FRITZ!NAS:** kurzzeitige Zugriffsprobleme beim Ersetzen bestehender `state.json`-Dateien werden bei Jobstatus durch eindeutige neue Status-Ereignisdateien abgefangen. Lesen berücksichtigt diese Ereignisse. Ein eigener Speichertest prüft zusätzlich das kritische **Ersetzen einer existierenden Datei**; reine Lese-/Schreibrechte reichen nicht.
- **Job-Bereinigung:** Terminal-Jobs können weiter einzeln vollständig entfernt werden. Gesperrte Dateien werden ehrlich als **Bereinigung vorgemerkt** markiert und nach Aufheben der Dateisperre erneut probiert. Keine Löschung fremder Aufträge oder Modelle.
- **Projektarchive:** importierte ZIP-Projekte können separat und nach Bestätigung gelöscht werden. Keine automatische Löschung zugehöriger bereits gesendeter Jobs. Aktive Projektjobs blockieren das Entfernen des Projekts.
- **Sender:** ein Startframe pro Wan-Videoauftrag ist sichtbar; optionales Endframe und Videoreferenz werden klar als **noch nicht renderfähig** angezeigt und bei Einreichung mit einer verständlichen Meldung abgefangen.
- **Bildserie / Daumenkino:** 2–24 aufeinanderfolgende Bilder werden als geordnetes Storyboard-Projekt gesichert, ohne vorzutäuschen, dass der aktuelle Wan-5B-Adapter daraus echte Bewegungssteuerung erzeugt. Temporäre Uploadkopien dieser Bildserie werden erst nach erfolgreichem Import entfernt.
- **Speicher:** NAS-/Farm-, Archiv- und Modell-Ziel zeigen Kapazität/Freiwerte, soweit das Betriebssystem sie bereitstellt. Die Renderstation kann den Downloadort für Modelle (lokal oder gemountetes NAS) selbst wählen; der gewählte Modellordner wird für das von RenderFarm gestartete ComfyUI als zusätzlicher Suchpfad konfiguriert. Ein *bereits fremd laufendes* ComfyUI muss nach dessen eigener Modellpfad-Anpassung neu gestartet werden.
- **Modellkatalog:** weitere Modellfamilien (u.a. LTX, HunyuanVideo, Wan S2V, Mochi, CogVideoX, FLUX.2, AnimateDiff). Ein Katalogeintrag ist **kein** fertiger Renderadapter. Lizenzen, Zugang, Workflows und Hardwarebedarf sind je Modell zu prüfen; keine stillen Custom-Node-Installationen.
- **UI:** kompakte, konsistente Kopfzeile, dezenter offizieller Dampfrad-Labs-Unterstützungslink. Eigenständiger Auftrags-Tab und Community-Chat bleiben erhalten.

## Sichere Aktualisierung

1. Aktive Videojobs beenden lassen, Worker pausieren, RenderFarm in der App mit `Beenden` sauber herunterfahren.
2. Auf allen Stationen dieselbe **0.8.7** installieren (Windows: ZIP lokal entpacken -> `INSTALL_WINDOWS.cmd`; Linux Debian/Kali/Ubuntu: `.deb`; macOS: portabler Installer aus ZIP, noch nicht signiert).
3. Bestehenden Farm-Basisordner weiterverwenden, keine neue Queue anlegen. `NAMESPACE=.renderfarm-unified-alpha-08` bleibt absichtlich erhalten, damit alte Fehlerjobs und importierte Projekte auffindbar bleiben.
4. **Einstellungen & Speicher -> Farm-Speicher prüfen** ausführen und den *neuen* Ersetzungstest beachten.
5. Gesperrte Fehlerjobs ggf. aus dem Haupt-Tab `Aufträge` einmalig auf `Entfernen` setzen; die App merkt sich die Bereinigungsabsicht und versucht nach Freigabe der Datei erneut zu entfernen.

**Kompatibilität:** 0.8.7 nutzt neue Fallback-Statusdateien. Alte 0.8.6-Stationen können diese nicht zuverlässig lesen. Erst alle Worker aktualisieren, dann wieder produktiv Aufträge versenden.

**Nicht validiert:** echte FRITZ!NAS-SMB-Locks am Nutzergerät, Videoerzeugung mit mehreren Keyframes, fertige Renderer für neue Katalogmodelle, vollautomatische Cloud-Farm und echtes heterogenes Windows/Linux/macOS-GPU-Rendering. 66 Softwaretests + lokaler HTTP-Dateiflow und browserseitige Darstellung/Syntaxprüfung waren erfolgreich. Die Leistung realer Netzwerkfreigaben hängt von Zugriffsrechten und SMB-Implementierung ab.
