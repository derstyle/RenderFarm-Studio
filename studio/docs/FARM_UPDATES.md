# Updates für jede RenderFarm-Station

## Normale Farm-Mitglieder (Sender, Renderstation, Solo)
Benutze **Einstellungen → Updates**. Windows-Stationen prüfen den offiziellen
RenderFarm-Release-Katalog automatisch beim Start und regelmäßig im Betrieb.
Sobald ein neueres vollständiges Paket verfügbar ist, erscheint ein Angebot.
Warte auf das Ende deiner Renderaufträge, bestätige **Installieren & neu starten**.
Eine offline geschaltete Station prüft beim nächsten Start. Kein GitHub-Konto,
kein Token und keine manuelle ZIP-Verteilung pro Rechner erforderlich.

## Farm-Leitung
Unter **Versionen in deiner Farm** wird die installierte Version jeder Station
neben dem letzten tatsächlich veröffentlichten offiziellen Paket verglichen.
Eine Entwicklungsinstallation kann neuer sein als das offiziell verfügbare
Paket. Das ist noch kein Updateangebot. Ein vollständiges neues Paket kann
auch ältere kompatible Installationen direkt aktualisieren; Zwischenversionen
sind nicht generell ein Pflichtschritt. Die Station entscheidet lokal, wann sie
installiert. Ältere Clients ohne offiziellen Updatecheck benötigen eventuell
ein einmaliges manuelles Upgrade. Automatische Installation ist derzeit Windows.

Optional kann Sender/Solo ein bereits offiziell veröffentlichtes ZIP im
gemeinsamen Farm-Speicher anbieten. Die Station prüft Größe und SHA-256 gegen
das offizielle GitHub-Release; ein NAS-Angebot allein autorisiert keine
Ausführung. Kein Update während eines aktiven Jobs ohne bewusste Zustimmung.

## Software-Herausgeber / eigene Builds
Der Maintainer baut, testet und veröffentlicht **einmal** das unveränderte
Windows-ZIP mit Versionsnummer und Prüfsumme über die offizielle Release-Quelle.
Die Updatefunktion akzeptiert nur die fest konfigurierte offizielle Quelle
`derstyle/RenderFarm-Studio`. Die normale Farm-Einrichtung braucht keinen
GitHub-Schreibzugriff. Für einen eigenen Fork oder private Entwicklungsbuilds
ist ein bewusst manuell installierter eigener Build bzw. eine separat
implementierte und geprüfte vertrauenswürdige Updatequelle nötig.

In einer privaten Buildverra-Pipeline kann der Herausgeber einmalig ein
repositoriespezifisches Fine-grained Token mit **Contents: Read and write**
im Secret-Speicher seiner privaten Build-Pipeline hinterlegen, nie im Farm-Chat,
in einem NAS-Ordner, in der Client-Konfiguration oder im Quellcode. Nur der
Veröffentlichungsschritt benötigt es. Veröffentlichte Versionspakete bleiben
unverändert; ein geändertes Paket braucht eine neue Version.
