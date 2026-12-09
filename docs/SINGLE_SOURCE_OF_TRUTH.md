# RenderFarm Studio — SINGLE SOURCE OF TRUTH

**Verbindlich seit 09.12.2026:** Die einzige offizielle Bezugsquelle fuer neue RenderFarm-Studio-Versionen ist dieses GitHub-Repository **und dessen Releases**.

- Quellcode: https://github.com/derstyle/RenderFarm-Studio
- Download fuer Windows UND Linux: https://github.com/derstyle/RenderFarm-Studio/releases
- GitHub Actions: baut aus **demselben Quellstand** beide Installationspakete.
- Jedes veroeffentlichte Release bekommt genau eine Versionsnummer, 2 Systempakete und SHA256-Pruefsummen; GitHub bietet automatisch den Quellcode-ZIP und den Quellcode-Tarball pro Tag an.
- Keine offiziellen Versionsdateien ausschliesslich in ChatGPT-Chats, NAS-Transferordnern oder privaten USB-Kopien verteilen.
- Der **TRANSFER ORDNER** ist kein Bestandteil der App, der Einrichtung oder der Release-Verteilung.

## Wichtig: aktueller Stand

**Die offizielle GitHub-Release-Kette ist NOCH NICHT live.** Am 09.12.2026 fehlen im oeffentlichen Repository weiterhin die vollstaendige Hauptanwendung v0.9.0 und ihre native Installationsquelle; es gibt noch keinen freigegebenen Release-Installer. Die bestehenden historischen Pakete liegen in der ChatGPT-Bibliothek, ihre Originalbytes konnten von dieser Arbeitssitzung nicht gelesen werden. Sie wurden **nicht** nach GitHub migriert.

Auf Windows und Linux wurden laufende Studio-v0.9.0-Oberflaechen beobachtet. Dies bestaetigt noch keinen getesteten kompletten Farm-Render und keinen freigegebenen GitHub-Release.

## Produktionsregel: Nie wieder Version ohne GitHub

1. **Vollstaendigen Hauptcode inklusive Weboberflaeche** aus den tatsaechlich installierten Dateien oder dem lesbaren Originalpaket wiederherstellen.
2. Quelldateien auf vertrauliche Daten (Token, Logins, NAS-Pfade, persoenliche Daten, Medien, Modelldateien) pruefen. Fuer nicht zur Veroeffentlichung bestimmte Quellteile ein **privates** GitHub-Repository verwenden und nur freigegebene Pakete oeffentlich veroeffentlichen.
3. **Eine Ordnerauswahl** fuer alle Stationen (Sender, Renderstation, Solo). Queue/Output/Archiv automatisch innerhalb derselben Farm verwalten; das bestehende Jobformat respektieren. Der NAS-Pfad kann auf Windows und Linux anders aussehen, muss aber auf die identische Farm zeigen.
4. App- und Pakettests auf beiden Betriebssystemen durchfuehren. Ein Upgrade muss direkt von allen unterstuetzten Vorgaengerversionen moeglich sein (auch 3–4 verpasste Updates). Vorher Konfiguration und Jobstatus sichern; keine Modell- oder Ergebnisdateien ueberschreiben.
5. Version im Studio, Quellmanifest und Git-Tag muessen uebereinstimmen: `studio-vX.Y.Z`.
6. GitHub Actions erzeugt einen Windows-Installer und eine Linux-DEB-Datei, prueft beide und speichert sie im **gleichen GitHub-Release-Entwurf** zusammen mit einer Pruefsummenliste.
7. **Erst nach echten Stationstests** (dampfrad420, Chili-Salz, san1y) den Entwurf zur offiziellen Freigabe veroeffentlichen. Ungepruefte Builds bleiben Entwuerfe und duerfen nicht als `latest` angeboten werden.

## Daten und Einrichtung

- Je Station **ein** RenderFarm Studio, Rollenwahl im Studio.
- **Ein** gemeinsam erreichbarer Farm-Ordner; keine gesonderte Archiv- oder Transfer-Ordnerauswahl im Setup.
- Autostart ist standardmaessig ausgeschaltet.
- Alte Programme nur sicher und nachvollziehbar ersetzen; Jobs, Modelle, Ergebnisse, NAS-/ComfyUI-Konfiguration und Historie bleiben erhalten.
- Wenn ein Update misslingt, vorherigen Programmstand und gesicherte Einstellungen wiederherstellbar halten.

## Verantwortliche Abnahme

Das automatisierte Bauen alleine beweist noch keine GPU-Kompatibilitaet. Releases duerfen nur den tatsaechlichen Teststand nennen. Der bestehende GitHub-Workflow ist absichtlich **fail closed**: Fehlt der Quellstand, bleibt der Release gesperrt.

Siehe [Installer-Release-Pipeline](INSTALLER_RELEASE_PIPELINE.md) sowie [ein-Ordner-Einrichtung](https://github.com/derstyle/RenderFarm-Studio/issues/28).
