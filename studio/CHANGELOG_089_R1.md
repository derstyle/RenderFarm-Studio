# RenderFarm Studio Unified 0.8.9 R1 – Windows-Explorer-Ordnerwahl

## Behoben
- Windows: alten PowerShell-/WinForms-FolderBrowserDialog entfernt. Neuer Explorer-artiger Ordnerdialog über das native Windows-API `IFileOpenDialog` mit `FOS_PICKFOLDERS`.
- Beim Auswählen keine PowerShell, keine schwarzen Konsolen, keine zusätzlichen Abhängigkeiten.
- Die Oberfläche zeigt einen lokalen Statushinweis statt einer Browser-Alarmmeldung; nach 6 Sekunden Hinweis auf Alt+Tab, falls das Windows-Dialogfenster verdeckt ist.
- Abbrechen verändert vorhandene Pfade nicht; manuelles Einfügen bleibt möglich.
- Installation aktualisiert unverändert den bisherigen Unified-App-Ordner und berührt keine Farm-, Modell- oder NAS-Daten.

## Tests und Grenzen
- 84 automatische Tests unter Linux, einschließlich ausgewählter Ordner mit Umlauten, Abbruch, Fehlermeldung, COM-GUID-Struktur und Installer-Dateiliste.
- Browser-JavaScript durch Node-Syntaxprüfung geprüft.
- **Der grafische IFileOpenDialog lässt sich hier nicht unter Windows ausführen.** Das erste Öffnen auf einem tatsächlichen Windows-PC muss noch bestätigt werden.
- Linux/macOS-Ordnerdialoge sind in ihrer Funktion unverändert.
