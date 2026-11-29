# RenderFarm Studio: ein Link fuer alle Stationen

**Status: GitHub-Pipeline vorbereitet, noch keine freigegebenen Installationsdateien.**
Die Hauptanwendung v0.8.9 R1 muss zuerst mit dem vollstaendigen Quellcode und ihrer echten Weboberflaeche hierher uebernommen und geprueft werden. Ein reines Community-, Farmcheck- oder Dokumentationspaket wird vom Release-Guard blockiert.

## Gewuenschte Auslieferung

- Eine GitHub-Releases-Seite: https://github.com/derstyle/RenderFarm-Studio/releases
- Ein **Windows-Vollinstaller** `RenderFarm_Studio_Windows_<version>.exe`
- Ein **Linux-Vollinstaller** `RenderFarm_Studio_Linux_<version>_amd64.deb` (Debian-/Ubuntu-/Kali-Familie, nicht jede Linux-Distribution)
- SHA256SUMS.txt
- Pro Station eine Studio-Installation, Rolle in der App waehlbar, Autostart nur nach ausdruecklicher Einstellung.
- Kumulative Upgrades: alte PROGRAMMdateien ersetzen, aber Queue, Modelle, Videodateien, Einstellungen, NAS-Pfade und ComfyUI-Installationen erhalten.
- Keine Tools als separate Hauptanwendungen ausgeben.

## Aktivierungsvoraussetzungen (noch zu implementieren)

Die echte Applikation liefert folgendes **zusaetzlich** zu dieser Release-Vorbereitung:

1. `packaging/studio-release.json` mit `name`, `version`, `entrypoint`, `ui_file`, `source_root` und `tested_upgrades`.
2. Den tatsaechlichen Studio-Quellcode samt Weboberflaeche. Die Pfade im Manifest muessen im Repo existieren.
3. `packaging/windows/build.ps1`: erzeugt `dist/RenderFarm-Studio-Setup.exe`, einen echten grafischen Windows-Vollinstaller.
4. `packaging/linux/build.sh`: erzeugt `dist/renderfarm-studio_amd64.deb`, einen echten Installations- und Upgrade-DEB.
5. `packaging/windows/smoke.ps1` und `packaging/linux/smoke.sh`: nicht nur Dateien auflisten; App-Start, Konfigurationsmigration, Browser-Studio-UI und Queue-Integritaet pruefen.
6. Reproduzierbare lokale/CI-Tests fuer Upgrade ab **0.8.9-R1** und **0.9.0-R1**, uebersprungene Zwischenversionen, frische Installation, Linux-Worker, einzelne Jobs stoppen, Queue-Lock, Backup/Rollback, keine veraenderten Modelle.
7. Live-Abnahme auf dampfrad420, Chili-Salz und san1y inklusive echtem ComfyUI-GPU-Render, bevor ein Draft-Release als stabil veroeffentlicht wird.

Schema-Beispiel (ausdruecklich nur Platzhalter, keine freigegebene Manifestdatei):

```json
{
  "name": "RenderFarm Studio",
  "version": "0.9.1",
  "entrypoint": "<PFAD-ZUR-TATSAECHLICHEN-STUDIO-ANWENDUNG>",
  "ui_file": "<PFAD-ZUR-VORHANDENEN-STUDIO-WEBOBERFLAECHE>",
  "source_root": "<VERZEICHNIS-MIT-VOLLSTAENDIGEM-STUDIO-SOURCE>",
  "tested_upgrades": ["0.8.9-R1", "0.9.0-R1"]
}
```

## Release-Schritte (nach Quellintegration)

1. Aenderungen in einem PR pruefen, Tests bestehen lassen.
2. Einen echten Tag `studio-v0.9.1` auf dem freigegebenen Quellstand setzen.
3. GitHub Actions baut Windows und Linux separat. **Kein** Paket wird gebaut, wenn die Vollversion oder Build-Skripte fehlen.
4. Nur nach beiden erfolgreichen Builds samt Smoke-Tests entsteht ein **Draft-Release** mit beiden Installern und SHA256-Datei.
5. Erst nach realem Stationstest das Draft-Release im GitHub-Releases-Dialog veroeffentlichen und den einen Releases-Link verteilen.

## Sicherheit / Quellcode

**Das derzeitige Repository ist oeffentlich.** Die vollstaendige Projektquelle inklusive privater Inhalte oder Zugangsdaten darf nicht versehentlich dort hochgeladen werden. Vor Integration zuerst festlegen, ob der Source in ein privates Repository gehoert oder explizit oeffentlich sein soll. Niemals NAS-Credentials, Zugangstokens, persoenliche Daten oder Modellgewichte einchecken.

GitHub Actions kann automatisch bauen und Releases erzeugen; es kann aber weder die GPU-Funktionsfaehigkeit fremder PCs noch eine erfolgreiche NAS-Verbindung allein garantieren. Die realen Stationstests bleiben ein eigener Abnahmeschritt.
