# Fertige Aufträge und Ergebnisse

Im Arbeitsmenü **Ergebnisse** öffnen (oder bei einem fertigen Auftrag **Ansehen**).
Die Mediathek durchsucht bestätigte fertige Jobs aus der aktuell verbundenen
Farm – unabhängig vom begrenzten Ausschnitt der Live-Auftragsliste.
Suche nach Auftrag, Projekt, Persona, Shot, Station oder Datum. Sortiere nach
neu/alt oder filtere Videos und NAS-Testberichte; ein Testbericht ist kein
gerendertes KI-Video.

**Ansehen** öffnet die Datei in RenderFarm. Videos lassen sich abspielen
und bei geeigneten Browser-Codecs auch spulen. GIFs und NAS-Berichte erscheinen
direkt. Bei nicht unterstützten Videoformaten: **Herunterladen** und im lokalen
Player öffnen. Fehlende Dateien werden ausdrücklich als fehlend angezeigt.
**Ordner öffnen** öffnet den tatsächlichen Ausgabeordner des Jobs (Windows:
Datei ausgewählt, soweit Explorer verfügbar ist).

**Ins Archiv kopieren** verwendet das unter Rolle & Speicher eingerichtete
Ziel. Beispiel:
`RenderFarmStudio-Exports/Valerie-Vesper-Samt-Studie--a1b2c3d4e5f6/2026-12-19/2026-12-19__SAMT-01__Licht-auf-Samt__123456789abc.mp4`.
Einzeljobs landen unter Einzelauftraege. Der kurze ID-Zusatz verhindert
versehentliche Namensgleichheit; intern bleibt die volle Job-ID erhalten.
Archivkopien und heruntergeladene Dateien werden nicht automatisch gelöscht.
Vor dem bewussten Löschen eines fertigen Farm-Auftrags ggf. archivieren.

Vorhandene alte Ergebnisnamen und Queue-Ordner werden nicht umbenannt,
damit ältere Stationen kompatibel bleiben. Die Mediathek zeigt alte,
bestätigte Jobs genauso an wie neue. Neue Aufträge speichern Projekt-,
Persona- und Shot-Informationen zusätzlich im eigenen unveränderlichen
Jobdokument; die Zuordnung bleibt auch nach Entfernen des importierten
Projektpakets verständlich.

Ein leerer Ergebniskatalog bedeutet: In dieser verbundenen Farm gibt es
keinen bestätigten fertigen Auftrag (oder der Filter schließt ihn aus).
Er behauptet nicht, dass andere Farmen oder manuell verschobene Dateien leer
sind. Bereits gelöschte Aufträge kann RenderFarm nicht wiederherstellen.
Bild- und Audio-Generierung werden erst mit den entsprechenden geprüften
Renderadaptern unterstützt; reine Projektimporte sind noch keine Ergebnisse.

## Lernjournal und Trainingsvorbereitung

1. Fertigen Clip in **Ergebnisse → Ansehen** abspielen.
2. **Qualitätsprüfung & Lernjournal** aufklappen: Motiv, Bewegung, Regie und
   Artefaktfreiheit bewerten (1–5, 0 = nicht bewertet), Notizen und Korrekturen
   für den nächsten Versuch erfassen. Speichern. Alle Farm-Mitglieder sehen
   dieselbe zuletzt gespeicherte Prüfung samt Anzeigename.
3. Nur bewusst ausgewählte gute Beispiele mit mindestens 4/5 in jeder Kategorie
   freigeben. Ein zugeordnetes Projekt, die ursprüngliche Bildreferenz und
   eine vorhandene MP4/WebM-Datei sind erforderlich. Einzelaufträge können
   bewertet, aber nicht projektübergreifend für Training ausgewählt werden.
4. In **Ergebnisse → Lernjournal & Trainingsvorbereitung** ein Projekt wählen
   und ein Datensatzmanifest herunterladen. Der Export vergleicht SHA-256 der
   Referenz und des Videos mit der Freigabe. Geänderte oder fehlende Dateien
   werden ausgeschlossen. Er enthält relative Pfade innerhalb des Farm-
   Datenordners, Regie, Bewertung und getrennte Workflow-Gruppen.
   Gleiche Referenzen bleiben im gleichen Train-/Validierungs-Split. Ein
   Workflow ohne beide Splits wird als unzureichend markiert.

Nur Metadaten werden gespeichert; Medien bleiben am Farm-Speicherort.
Beim Löschen eines Auftrags bleiben Bewertungsnotizen erhalten, seine
fehlenden Eingaben/Ergebnisse eignen sich aber nicht mehr für den Export.
Das Manifest ist Datensatzvorbereitung, **kein ausführbares Training**:
kein LoRA-Trainer, keine Modelländerungen, keine automatischen
Promptänderungen und keine Übertragung an externe Dienste.
