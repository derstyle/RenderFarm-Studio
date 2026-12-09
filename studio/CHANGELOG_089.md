# RenderFarm Studio Unified Alpha 0.8.9 – Ein Ordner, eine Farm

Gemeinsames **Test-Update** für Windows, Linux und macOS – noch kein bestätigtes produktives GPU-Release.

## Einrichtung vereinfacht
- Nur **einen gemeinsamen Farm-Ordner** auswählen. Die App prüft vor jeder Änderung, ob darin die Unified-0.8-kompatible Queue bereits vorhanden ist.
- Wählt man das **Elternverzeichnis** einer vorhandenen Farm, wird genau eine kompatible Farm im direkten Unterordner erkannt und wiederverwendet. Bei mehreren gefundenen Farmen muss der gewünschte Unterordner ausdrücklich ausgewählt werden.
- Für neue Farmen werden die ausschließlich app-eigenen Unterordner angelegt: `.renderfarm-unified-alpha-08/{queue,assets,outputs,stations,members,chat}` sowie `Archiv/` im Farm-Basisordner. Eine neue Farm erhält eine feste gemeinsam gespeicherte Farm-ID.
- Vorhandene Aufträge, Projektarchive, andere Verzeichnisse, Modelle und Software werden **nicht** gelöscht, verschoben oder ersetzt. Bestehende Archiv-Einstellungen werden beibehalten.
- Archiv-Ziel, Cloud-Export und Archivtyp sind **optionale Experteneinstellungen** statt zwei gleichberechtigte Pfade beim ersten Start.
- Die ComfyUI-Modellbibliothek und das **Modell-Downloadziel sind unabhängig** von der aktiven Farm-Queue. Bestehende NAS-Modelle können gefunden und optional verbunden werden; neue Gewichte werden nicht automatisch auf das NAS geladen.
- Beim Wechsel zwischen privaten Farmen werden die lokalen Archiv- und Modellpfade **pro Farm** gemerkt. Eine Rückkehr stellt diese wieder her, ohne die Farmdaten zu kopieren.
- Beim Farmwechsel wird nur die eigene vorherige Präsenzmeldung abgemeldet. Ein laufender Worker oder GPU-Auftrag verhindert das Umschalten.

## Unverändert / zu beachten
- Öffentliche Internet-Serverliste, Google-/Apple-Login und vollständig bestätigtes GPU-Rendering sind **nicht** Teil dieses Updates.
- Ein gemountetes NAS braucht weiterhin passende Dateirechte. Die Einrichtungsprüfung kann fehlende SMB-Berechtigungen nicht umgehen; WinError-5-Sonderfälle müssen auf realer FRITZ!NAS geprüft werden.
- Ein vorhandener alter 1.8.x-Ordner ist **keine** automatisch kompatible Unified-Queue. Alte Tryout-Dateien werden nur nach bewusster Bestätigung entfernt.
- Modelle sind ggf. viele Gigabyte groß; Installationsziel wird auf jeder Renderstation separat gewählt.
- Bei Windows das ZIP vor `INSTALL_WINDOWS.cmd` **vollständig entpacken** und aktive GPU-Arbeit vorher abschließen lassen. Es wird das bestehende Unified-Programmverzeichnis aktualisiert, nicht eine neue Kopie installiert.

## Nachweis
- 78 automatisierte Softwaretests; darunter erneute Auswahl vorhandener Farm, Elternordner-Erkennung, zwei Farmen → klare Fehlermeldung, Rückwechsel mit gespeicherten Modellzielen, und API-Setup per HTTP.
- Browser-JavaScript-Syntax mit Node geprüft. Chromium-Screenshot ist in dieser Ausführungsumgebung nicht verfügbar.
- Paketintegrität, ZIP-Dateiliste und Debian-Paketstruktur geprüft. **Noch kein echter FRITZ!NAS-Multi-PC-/GPU-Rendertest dieser Version.**
