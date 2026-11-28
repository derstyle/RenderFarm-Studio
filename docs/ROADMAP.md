# RenderFarm Studio · Entwickler-Taskliste

**Stand: 26.11.2026 · Unified Alpha 0.6 RC2 lokal verfügbar · noch kein validiertes Produktionsrelease**

## Nächster Meilenstein: gemeinsame Farm und Community

| Prio | Aufgabe | GitHub | Stand |
|---|---|---|---|
| P0 | Echter Wan-2.2-5B-GPU-Videotest | [#1](https://github.com/derstyle/RenderFarm-Studio/issues/1) | Noch ausstehend |
| P0 | Installation unter Linux, Windows und macOS prüfen | [#2](https://github.com/derstyle/RenderFarm-Studio/issues/2) | Softwaretests, Praxistest unvollständig |
| P0 | Windows↔Linux über denselben NAS-Farmordner | [#7](https://github.com/derstyle/RenderFarm-Studio/issues/7) | Noch nicht bestätigt |
| P1 | Farm-Cockpit mit Online/Busy/Renderbereit/Offline | [#4](https://github.com/derstyle/RenderFarm-Studio/issues/4) | Heartbeat und einfache Liste vorhanden, Feinstatus fehlt |
| P1 | Sicheres Ausklinken, Pausieren, Wiederverbinden | [#6](https://github.com/derstyle/RenderFarm-Studio/issues/6) | Geplant |
| P1 | Kompakter Farm-Chat für verbundene PCs | [#5](https://github.com/derstyle/RenderFarm-Studio/issues/5) | Geplant |
| P1 | Queue-Sicherheit, Jobabbruch, Update-Zustimmung | [#3](https://github.com/derstyle/RenderFarm-Studio/issues/3) | Geplant |

## Danach: besseres Produkt

- [ ] Vollständige Shots-/Regie-/Action-Director-Funktionen aus Studio 1.8.x übernehmen
- [ ] Benutzerfreundliche Installer für Windows/Linux/macOS mit Desktop-Icon-Option
- [ ] Modellquelle und GPU-Kompatibilität direkt pro Station prüfen
- [ ] NAS, Cloud-Export und lokale Modellcaches sauber trennen
- [ ] Zustimmungsbasierte signierte Updateangebote pro Station
- [ ] Projektweise isoliertes Korrekturgedächtnis – keine Übernahme zwischen Projekten
- [ ] Optionales LoRA-Training erst nach realistischen Hardwaretests

## Begriffe, die nicht verwechselt werden dürfen

- **Online:** Frischer Worker-Heartbeat, nicht bloß NAS-Zugriff.
- **Verbunden:** Gleicher Farmordner und kompatibles Queue-Protokoll.
- **Renderbereit:** Worker läuft, ComfyUI/Profil/Modell technisch bereit und keine Sperre.
- **Test erfolgreich:** Ein NAS-Textbericht ist kein Videorender.

**Keine produktive Queue ohne getestete Versionskompatibilität migrieren.** `1.8.x` und Unified Alpha werden getrennt betrieben. GitHub Projects ist unser Aufgabenboard; beim manuellen Hinzufügen von Issues zum Board bleiben die Issues selbst die Datenquelle.

## Community-Farm-Lobby · spätere Ausbaustufe

- [ ] [#8](https://github.com/derstyle/RenderFarm-Studio/issues/8): Öffentliche/private Farmen wie Gaming-Server entdecken, Farm-Profile und Einladungen.
- [ ] Standardmäßig private Farm, Beitritt nur mit ausdrücklicher Zustimmung, getrennte Projekte und Rechte.
- [ ] Online-Verzeichnis und Renderzugriff strikt trennen; kein direktes Öffnen von NAS-/ComfyUI-Zugängen ins Internet.
- [ ] Premium-UI erhalten: eigener Lobby-Bereich statt Überladung der bestehenden Seiten.
- [ ] Erst nach sicherer Authentifizierung, Relay und Freigabemechanismus fremdes Remote-Rendering.

## Benutzerkonten und Anmeldung

- [x] [#9](https://github.com/derstyle/RenderFarm-Studio/issues/9): Lokales Offline-Profil und „Angemeldet bleiben“ im Alpha-0.8-Testpaket umgesetzt.
- [ ] Google OAuth Desktop-App für Dampfrad Labs registrieren/verifizieren und Ende-zu-Ende testen.
- [ ] Apple Login über sichere HTTPS-Rückrufadresse und registrierte Services ID implementieren.
- [ ] Optional GitHub Login hinzufügen.
- [ ] Verifizierte Nutzerkonten **nicht** mit Renderfarm-Berechtigungen verwechseln; öffentliche Farmen brauchen getrennte Rollen-/Einwilligungsprüfung.

## Dienststeuerung / zuverlässige Updates

- [x] [#10](https://github.com/derstyle/RenderFarm-Studio/issues/10): In lokal gebauter Alpha 0.8.4 geordneten App-Stopp, Windows-Startmenü-Stopp und tokenbasierte Updateübergabe implementiert.
- [x] 51 Softwaretests sowie lokaler Start-/Stopp-/Neustart-/Updater-Test bestanden.
- [ ] Einmaligen 0.8.3-zu-0.8.4-Übergang auf Windows praktisch validieren.
- [ ] Ab 0.8.4 automatische sichere Updateübergabe auf Windows, Linux und macOS praktisch validieren.
- [ ] Aktive GPU-Aufträge, ComfyUI-Fremdnutzung und NAS-Ausfälle auf realer Hardware testen.

## Unified 0.8.5 – lokaler All-Stations-Teststand

- [x] [#11](https://github.com/derstyle/RenderFarm-Studio/issues/11): Portable ComfyUI-Erkennung, eingebettetes Python und Stations-Checkliste (Softwaretests).
- [x] [#12](https://github.com/derstyle/RenderFarm-Studio/issues/12): ZIP-Projekte importieren und Projektbilder für Shots nutzen (noch kein Auto-Batch).
- [x] [#13](https://github.com/derstyle/RenderFarm-Studio/issues/13): Installationsort migrierter Stationen beim normalen Update respektieren; Farm-Updateangebote zur manuellen Bestätigung.
- [ ] Windows/Linux/Mac-Upgrades auf echten PCs bestätigen; Wan 2.2 5B und Wan 2.1 GGUF in ComfyUI real testen.
- [ ] Signierte Pakete, sichere Online-Farm-Authentifizierung und zustimmungsbasierte automatische Installation entwickeln.

## Unified 0.8.6 – gemeinsame Auftragsliste und Projektserien

- [x] [#14](https://github.com/derstyle/RenderFarm-Studio/issues/14): **Aufträge** als eigener Haupttab für alle Rollen, inklusive Statusfiltern, Storno und sicherem Entfernen einzelner beendeter Jobs (61 Softwaretests).
- [x] [#12](https://github.com/derstyle/RenderFarm-Studio/issues/12): Bereits importierte ZIP-Projekte erkennen; Shots aus JSON-Manifests vorschauen, einzeln oder gemeinsam einreihen. Doppelte Projekt-Shots vermeiden.
- [ ] Auf FRITZ!NAS SMB-Schreibrechte/`WinError 5` unter realem Mehrrechnerbetrieb prüfen. Die App wiederholt temporär gesperrte atomare Schreibvorgänge, ersetzt aber keine Freigaberechte.
- [ ] Echte GPU-Videorender auf Windows/Linux bestätigen; laufende ComfyUI-Jobs nicht hart stoppen.

## Unified Alpha 0.8.7 – NAS-Stabilität, Sender-Eingaben, Modellziel & UI

- [x] [#15](https://github.com/derstyle/RenderFarm-Studio/issues/15): SMB-Statusereignis-Fallback, echte Rename-Speicherprobe, Aufräumvormerkung bei WinError 32, Projektarchiv-Löschen, NAS-/SSD-Kapazität, Modellziel pro Station, Sender-Startframe und Storyboard-Bildserien (66 Tests, lokaler HTTP- und Chromium-Layoutcheck).
- [ ] Realen FRITZ!NAS-Schreib-/Ersetzungstest und tatsächliche nachträgliche Bereinigung am Windows-PC prüfen.
- [ ] Multi-PC-Protokoll und 0.8.7-Worker-Kompatibilität auf Windows/Linux mit echten GPU-Jobs nachweisen.
- [ ] Endframe, Referenzvideo und Bildsequenz erst nach gesonderter Implementierung und E2E-Validierung als Renderinput freigeben.

## Unified Alpha 0.8.8 – Live-Farm, Update-Dialog, Farmprofile

- [x] [#16](https://github.com/derstyle/RenderFarm-Studio/issues/16): Eigener leichter Live-Status für alle Jobs/Stationen, Names statt kryptischen IDs, Farm-ID und editierbarer Farmname, Premium-Updatehinweis, klarer Pausenstatus, einheitlicher Header.
- [x] 72 Softwaretests + lokaler Zwei-Prozess-Test mit gemeinsamer Queue, Farmprofil-Update, gemeinsamer Farm-ID und Update-Ankündigung; Chromium-Layout bei 1600/1280/950 px geprüft.
- [x] Basisordner-Trennung für reguläre/18+-Farmen konkret erklärt und unbeabsichtigte Umklassifizierung alter Queue verhindert.
- [ ] Auf echter FRITZ!NAS-Freigabe mit Sender + Windows-Worker + Linux-Worker prüfen, dass alle dieselbe Farm-ID und ihre Live-Aufträge sehen.
- [ ] Stornierte, aber eventuell noch in ComfyUI laufende Jobs nur nach sicherem Abschluss entfernen (kein unsicherer Remote-Hardkill).
- [ ] Vor Veröffentlichung prüfen, ob neue Updateangebote auf echten Clients sichtbar erscheinen; Downloader installiert nicht automatisch.

## Unified Alpha 0.8.9 – Ein-Ordner-Einrichtung und Farm-Rückwechsel

- [x] [#17](https://github.com/derstyle/RenderFarm-Studio/issues/17): Ein Farm-Basisordner genügt; Unterordner und feste ID bei neuen Farmen automatisch anlegen, kompatible vorhandene Farmen inklusive einzigartiger direkter Unterordner erkennen, ohne vorhandene Daten zu löschen.
- [x] Archivoptionen in der Einrichtung ausblenden (bei Bedarf Expertenbereich), Modelle pro Station gesondert konfigurieren und pro Farm merken.
- [x] Farm A → B → A stellt lokale Speicher-/Modellkonfiguration wieder her, ohne Projekt-/Queue-Dateien zu kopieren; Worker/GPU-Job blockiert Wechsel.
- [x] 78 Softwaretests inkl. HTTP-API-Einrichtung + JavaScript-Syntax geprüft, ZIP und Linux-.deb erstellt.
- [ ] Sicht-/Installationsprüfung auf echten Geräten und erneuter NAS-/SMB-GPU-Auftragsversuch mit passenden Farm-IDs.
- [ ] Testdateien nur nach gezielter Auswahl und Sicherheitsausschluss aktiver Jobs bereinigen; keine automatische Massenlöschung.

## Unified Alpha 0.9.0 – Sender Studio und Ausgabeprofile

- [x] [#19](https://github.com/derstyle/RenderFarm-Studio/issues/19): Medienart Bild/Video/Audio, Eingaben Einzelshot/Bildserie/Projekt-ZIP, zentrale Ausgabe-/Stationswahl und responsives UI.
- [x] Vier echte Seitenverhältnisse für Wan-Renderjobs; Schnell/Standard/Detail verändern Sampling-Schritte, nicht nur Labels.
- [x] 88 Softwaretests und lokaler Drei-Shot-Batch mit 9:16/Detail; ältere Jobs behalten 16:9/Standard. ZIP-/Debian-Integrität geprüft.
- [ ] Audio-/Bild-Renderadapter, echtes Keyframe-Video, Auflösung/Codec/FPS/Seed als getrennte, validierte Features ergänzen.
- [ ] Echte Wan-GPU-Tests und Windows-/Linux-Installationsprüfung, alle Farm-Worker müssen die neuen Felder verstehen.

## Unified 0.9.0 R1 – einfacher Start & Creator-Workflow

- [x] [#20](https://github.com/derstyle/RenderFarm-Studio/issues/20): Windows-App-Fenster direkt über Edge oder Chrome mit eigenem Browserprofil statt Chrome-Profilauswahl (95 Softwaretests; echter Windows-Praxistest offen).
- [ ] [#21](https://github.com/derstyle/RenderFarm-Studio/issues/21): Einfacher Gesamtweg Planen → Rendern → Vorschau/Prüfen → Freigabe → Weitergeben/Exportieren → freiwillig Veröffentlichen über autorisierte Social-Konten. Noch nicht als fertige Funktion ausliefern.
