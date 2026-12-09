# Download genau wie bei Postverra: GitHub Actions -> Artifacts

**Ziel:** ein Build-Link fuer alle drei Dateien: Source, Windows, Linux.

## Wo erscheinen die Pakete?

1. [RenderFarm Studio – GitHub Actions](https://github.com/derstyle/RenderFarm-Studio/actions/workflows/renderfarm-preview-build.yml)
2. Den neuesten **erfolgreichen** Lauf "RenderFarm Studio | Windows + Linux + Source Preview" anklicken.
3. Ganz unten bei **Artifacts** drei Downloads finden:
   - `RenderFarm-Source-<version>` – Quellcode aus genau diesem Git-Commit (ZIP)
   - `RenderFarm-Windows-<version>` – vollstaendiger Windows-Installer (EXE)
   - `RenderFarm-Linux-<version>` – Kali/Debian/Ubuntu Linux-Paket (DEB)

Die Dateien werden **aus dem gleichen Quellstand** gebaut. Ein Build ohne die vollstaendige Hauptanwendung, ohne Studio-Web-UI oder ohne echte Build- und Smoke-Testskripte wird abgebrochen, nicht gruen angezeigt.

**Achtung:** GitHub-Actions-Artifacts sind zeitlich begrenzt (derzeit Workflow-Einstellung 30 Tage) und das Herunterladen kann eine GitHub-Anmeldung erfordern. Fuer die unkomplizierte Weitergabe an Chili-Salz und san1y nehmen wir deshalb die dauerhaft herunterladbaren, freigegebenen [GitHub Releases](https://github.com/derstyle/RenderFarm-Studio/releases).

## Was ist bereits gemacht / was fehlt?

- [x] Getrennte Windows- und Linux-Runner sowie Quellcode-ZIP in GitHub Actions definiert
- [x] Gleichzeitige Artefakte pro erfolgreichem Build vorbereitet
- [x] Pruefung auf echte Installerdateien und Mindestgroesse
- [x] Pruefsummen fuer jeden Build
- [ ] **Vollstaendiger Studio-0.9.0-Originalcode ins Repository uebernommen**
- [ ] Buildskripte und Upgrade-Smoke-Tests der echten Hauptversion vorhanden
- [ ] Lauf auf GitHub erfolgreich mit allen drei Artefakten
- [ ] Reale Installation und Farm-Queue auf Windows + Kali Linux bestaetigt
- [ ] Offizielles stabiles Release veroeffentlicht

Die alten, nur in der ChatGPT-Bibliothek sichtbaren ZIP/DEB-Pakete lassen sich von dieser Umgebung derzeit nicht als Originalbytes auslesen. **Keine Downloadlinks auf nicht existente Builds erfinden.**

GitHub wurde als Single Source of Truth festgelegt: [Regeln](SINGLE_SOURCE_OF_TRUTH.md).

## Installation und Upgrade

Die fertigen Installer ersetzen nur Programmdateien. Farm, Jobs, Modelle, Ergebnisse, Konfigurationen und ComfyUI bleiben bestehen; Autostart nur per ausdruecklicher Freigabe. GUI-Einrichtung braucht **nur einen Farm-Ordner**. TRANSFER ORDNER ist kein Teil der App. Diese Eigenschaften muessen vor dem offiziellen Release mit echten Upgradetests belegt sein.
