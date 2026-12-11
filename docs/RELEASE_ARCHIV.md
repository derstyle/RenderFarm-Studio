# Dauerhafte Versionssicherung

## Regeln
- Git main enthält den vollständigen Studio-Source. Ein Release-Tag fixiert exakt den erfolgreich gebauten Commit.
- Dauerhafte GitHub-Test-Releases werden nur für bewusst ausgewählte erfolgreiche kanonische Build-Läufe erstellt. Nicht jeder Entwicklungsbuild wird veröffentlicht.
- Der Archivierungsworkflow übernimmt Original-Artefakt-ZIPs, prüft die GitHub-SHA256-Digests, Source-Commit und Paketstruktur, lädt in einen Entwurf hoch und vergleicht die erneut heruntergeladenen Dateien bytegenau. Erst dann wird der Test-Release veröffentlicht. Existierende Releases werden nicht überschrieben.
- Windows + Source sind Pflicht. Linux wird nur archiviert, wenn im gewählten Lauf vorhanden; Linux-Produktion bleibt pausiert.
- Vor Actions-Cleanup prüfen, ob der betreffende Release vollständig abrufbar ist. Keine Tags, Releases oder Repository-Dateien im Cleanup löschen. Ein lokales/NAS-Backup der Release-Dateien und ein externes Git-Backup sind zusätzlich sinnvoll.
- Test-Releases sind keine Sicherheitsfreigabe. Issue #30 bleibt offen.
- Neue Hauptversion archivieren: Actions → RenderFarm Studio | Archive verified test releases → Run workflow → Version und erfolgreicher kanonischer Run-ID. Der Workflow benötigt nur für diesen Job contents:write und actions:read.
- Nach erfolgreicher Erstarchivierung kann die Retention temporärer Builds auf 3 Tage reduziert werden. Nicht vor Verifikation.
- Persönliche Konfigurationen, gemeinsame Farmdaten und Modellgewichte sind nicht Teil dieses Release-Archivs.
