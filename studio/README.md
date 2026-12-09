# RenderFarm Studio 0.9.2 – Test-Alpha

[Änderungen und Installationsgrenzen](CHANGELOG_091.md). Die Original-Studio-Anwendung 0.9.0 R1 ist die Basis.

> **0.8.9 R1 (Windows-Ordnerpicker-Fix):** `Ordner auswählen` öffnet den modernen Explorer-Dialog ohne PowerShell. Auf echten Windows-PCs noch nicht grafisch validiert. Siehe `CHANGELOG_089_R1.md`.

# RenderFarm Studio Unified Alpha 0.9.0 – Easy Farm Setup

**Neuer Stand:** [CHANGELOG_089.md](CHANGELOG_089.md). Ein Farmordner genügt; vorhandene Farmen werden erkannt, nicht kopiert. Daten werden nicht automatisch gelöscht.

# RenderFarm Studio Unified Alpha 0.9.0 – Easy Farm Setup

**Neuer Stand:** [CHANGELOG_089.md](CHANGELOG_089.md). Ein Farmordner genügt; vorhandene Farmen werden erkannt, nicht kopiert. Daten werden nicht automatisch gelöscht.

# RenderFarm Studio Unified Alpha 0.8.8 – All Stations

**Neuerungen und korrekter Updateablauf: [CHANGELOG_087.md](CHANGELOG_087.md)**. Bestehende Installationsordner und NAS-Modelle werden nicht pauschal entfernt.

## Unified 0.8.6 – Import / Aufträge

- Eigener Aufträge-Tab für Sender, Renderstation, Solo.
- Projekt-ZIP-Duplikaterkennung, Shot-Vorschau und gezielter Start je Shot oder gesamt.
- Nach Abschluss einzelner Jobs sichere Bereinigung eigener Job-Dateien.
- SMB-Schreibversuche werden bei transienter Dateisperre kurz wiederholt. Dauerhafte Zugriffsfehler erfordern korrigierte NAS-Rechte.

# RenderFarm Studio Unified 0.8.5 – All Stations (Test-Alpha)

**Dampfrad Labs** · Gemeinsamer Stand für Windows, Linux und macOS · keine Sonderpfade oder Rechnernamen.

## Was ist neu?

- **Portable ComfyUI-Installation finden:** Sucht typische Windows/AI-Strukturen, akzeptiert den portablen Start-BAT-Pfad als *Hinweis* und findet den eingebetteten Python-Interpreter neben dem eigentlichen ComfyUI-Ordner. BAT-Dateien werden nicht durch RenderFarm ausgeführt.
- **Bereitschafts-Checkliste:** Zeigt direkt auf der Renderstation, ob Farm-Speicher, ComfyUI, Modellordner und Worker bereit sind. Ein NAS-Heartbeat allein ist kein echter Videotest.
- **Wan 2.1 GGUF:** `UnetLoaderGGUF` ist eine optionale ComfyUI-Erweiterung aus `ComfyUI-GGUF`. Fehlt sie, ist Wan 2.2 5B trotzdem separat nutzbar.
- **Projektpakete:** Der Sender importiert komplette ZIP-Projekte bis 256 MiB (max. 1 GiB entpackt), bewahrt Ordner/Dateien im separaten Farm-Projektbereich auf und kann daraus Referenzbilder für einzelne Shots auswählen. ZIP-Inhalte werden nie automatisch ausgeführt und keine Jobs beim Import ausgelöst. Gespeicherte Projekte beanspruchen NAS-Speicher.
- **Farm-Updateangebote:** Sender kann ein vertrauenswürdiges Gesamtpaket im gemeinsamen NAS anbieten, Stationen sehen eine Meldung und laden nach Entscheidung herunter. **Keine automatische Fernausführung, kein erzwungenes Installieren.** SHA256 prüft Datei-Integrität, aber ersetzt keine sichere Herausgebersignatur.
- **Ein Installationsordner auch nach Alt-Migration:** Der allgemeine Installer berücksichtigt die vorhandene `install_location.json`-Zuordnung zu einem bereits migrierten Unified-Programmordner, statt eine zweite Kopie anzulegen.

## Installation / Update

Windows: ZIP auf **lokale Festplatte** kopieren, vollständig entpacken, `INSTALL_WINDOWS.cmd` doppelklicken. Erstinstallation fragt nach Desktop-Icon; Updates übernehmen die Entscheidung. Eine aktive RenderFarm wird nur mit Zustimmung geordnet beendet, aktive Renderjobs verhindern den Stopp. Python 3.10+ erforderlich.

Linux Debian/Kali/Mint/Ubuntu: separates `.deb` aus dem Paket installieren; auf anderen Distributionen `INSTALL_LINUX.sh` verwenden. macOS: `INSTALL_MACOS.command` ist ein portabler Starter, kein signierter App-Installer.

**Wichtig:** Bestehende 0.8.4-Stationen kennen noch keine neue Updateanzeige. Für den ersten Umstieg auf 0.8.5 installieren alle einmalig das neue Paket lokal. Danach kann man weiteren Updates in der App eine Ankündigung geben.

Alle Rechner müssen denselben *gemounteten* gemeinsamen Farm-Basisordner benutzen, mit kompatiblem Protokoll. Alte 1.8.x-Aufträge bleiben getrennt. ComfyUI / NVIDIA-Treiber / Modellgewichte sind separate Voraussetzungen.

## Kein falsches Versprechen

Automatische Windows/Linux-Worker-GPU-Rendering-Tests auf echter Hardware sind weiterhin offen. Testberichte und Fehler gerne auf GitHub unter https://github.com/derstyle/RenderFarm-Studio/issues einreichen.

### Grenzen und Sicherheit

- Kein offenes Internet-Rendering; NAS-Farmen nur für vertraute Teilnehmer.
- Nutzerkonten und Farm-Rechte sind im Teststatus, keine echte Authentifizierung zwischen fremden PCs.
- ZIP-Projektpakete dürfen unbekannte Dateien enthalten; Import speichert diese nur, führt sie nie aus. Niemals unbekannte ausführbare Dateien aus Projekt-ZIPs starten.
- Upgradepakete aus dem NAS sind nicht kryptografisch signiert. **Erst die offizielle Quelle unabhängig prüfen** und dann manuell installieren.
- ComfyUI-GGUF und andere Custom Nodes dürfen nur bewusst vom Nutzer aus vertrauenswürdiger Quelle installiert werden.

Dampfrad Labs freiwillig unterstützen: https://buymeacoffee.com/dampfradlabs


## Alpha 0.8.8 – NAS-/UX-Update
Neue Projektarchiv-Löschung, kapazitätsanzeige, getrennte Modell-Download-Ziele, Shot-Startframe und geordnete Bildserien als Storyboards. Die aktuelle Wan-2.2-Pipeline nutzt nur ein Startframe; noch keine Keyframe-Interpolation. NAS-Datei-Sperren können die physische Löschung weiter verzögern; niemals als vollständig gelöscht anzeigen, solange Dateien gesperrt sind.


### Sender Studio 0.9.0
Oben Medienart, Eingabemodus, Ausgabeformat und Qualität wählen. Nur **Video / ComfyUI** hat derzeit einen direkten Renderer. Details: CHANGELOG_090.md.

### Windows-Start ab 0.9.0 R1

Windows-Desktop- und Startmenü-Symbole öffnen RenderFarm in einem separaten Chromium-App-Fenster (bevorzugt Edge, alternativ Chrome). Dabei wird die Chrome-Profil-Auswahl des privaten/betrieblichen Standardbrowsers umgangen. Die angemeldete RenderFarm-Sitzung wird in einem stabilen App-Browserprofil unter `%LOCALAPPDATA%\DampfradLabs\RenderFarm\BrowserProfile` verwaltet. Es gibt keinen zusätzlichen RenderFarm-Installationsordner; vorhandene Farm-/Modell-/Jobdaten bleiben bestehen. Ein separater Plattform-Veröffentlichungsworkflow ist noch nicht implementiert.
