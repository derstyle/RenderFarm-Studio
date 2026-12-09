# RenderFarm Studio Unified 0.8.6 – Sender & Queue

Dampfrad Labs · experimentelle Test-Alpha · 27.11.2026

## Das ist neu
- **Aufträge & Ergebnisse** als eigener Hauptmenüpunkt, immer verfügbar für Sender, Renderstation und Solo. Statusfilter, Stationszuordnung, Fortschritt, Storno und sichere Bereinigung.
- **Projekt-ZIP-Import** mit Erkennung bereits importierter Inhalte, auch bei umbenanntem ZIP und alten 0.8.5-Projekten. Keine zweite Speicherung desselben Projekts.
- **Shot-Vorschau** für bekannte JSON-Manifeste (`projekt_manifest.json`, `project_manifest.json`, `shots.json`) mit Bildern/Regie. Bilder aus dem importierten Projekt werden bei jedem Job einzeln referenziert.
- **Einzelshot oder alle Shots senden**, nach ausdrücklicher Bestätigung. Ein vorhandener Projekt/Shot-Job wird nicht erneut eingereiht, auch wenn ein Knopf doppelt gedrückt wird.
- **Abschließende Bereinigung je Job**: nur bei DONE, ERROR, CANCELLED, und nur, wenn keine aktive Renderstation den Job meldet. Löscht ausschließlich den Jobordner, jobeigene Referenzdateien und ausdrücklich für diesen Job erzeugte Ausgabedateien. Andere Projekte/Modelle unberührt.
- Bei transienten Windows-SMB-Sperren wird der atomare JSON-Rename kurz wiederholt. Dauerhaft fehlende NAS-Schreibrechte bleiben ein Konfigurationsproblem und werden als Fehler angezeigt.

## Grenzen
- Importierte Projekt-ZIPs **starten keine Jobs automatisch**, außer wenn der Nutzer ausdrücklich „ZIP laden & alle Shots senden“ anklickt und bestätigt.
- Batchstart setzt ein bekanntes Shot-JSON-Manifest mit gültigen Referenzbildern voraus. Derzeit wird Wan 2.2 TI2V 5B verwendet. Nicht jedes fremde ZIP besitzt ein kompatibles Manifest; für solche Archive bleibt der Einzelbildimport erhalten.
- Der Batch legt **Jobs** an. Ob der Worker tatsächlich Videos rendert, hängt weiterhin vom lokalen ComfyUI, Modell, Nodes, GPU und NAS-Schreibrechten ab.
- Bereits laufende ComfyUI-Jobs werden **nicht hart beendet**. „Stornieren“ fordert kooperativen Abbruch/Verwerfen an. Erst nach terminalem Status ist Entfernen erlaubt.
- Ein abgeschlossener Job und seine eigenen Ausgabedateien werden beim bestätigten Entfernen unwiderruflich aus der Farm gelöscht; zuvor wichtige Videos sichern.
- Freigaben und Zugriffe auf eine gemeinsam beschreibbare NAS-Queue gelten ausschließlich für vertraute Geräte. Kein öffentliches Remote-Rendering.
- Native Windows-Praxistests und echtes Multi-OS-Rendering ausstehend.

## Installation
- Windows: gleiches ZIP vollständig **lokal** entpacken, bei inaktiven Jobs bestehende RenderFarm über ⏻ Beenden schließen, anschließend `INSTALL_WINDOWS.cmd` ausführen. Es wird derselbe bestehende Installationsordner weiterverwendet.
- Linux Debian/Kali: `.deb` per Paketverwaltung aktualisieren; nicht als ZIP ausführen.
- macOS: portablen Starter mit Python 3.10+ nutzen; keine signierte .dmg-App.
- Nach Start sollte oben **v0.8.6** sichtbar sein.
