# RenderFarm Studio 0.9.24 – Projekttransport & Farm-Chat

- ZIP und Einzelbild werden vor dem lokalen API-Upload als Bytes gelesen. Meldungen unterscheiden Lesefehler, nicht bestätigte HTTP-Übertragung und konkrete Importfehler. Ein bestätigter Import wird sofort angezeigt; gezielte Projektlisten-Aktualisierung ohne Hardware-/Modellabfrage.
- Projektmanifest am ZIP-Stamm oder in einem eindeutigen äußeren Ordner; UTF-8 mit/ohne BOM. Import dedupliziert weiterhin über Inhalt, startet keine Jobs automatisch.
- Gemeinsame Projektbibliothek für vorhandene Bild-, Audio- und Videodateien; authentifizierte Downloads der Media-Assets, keine Ausführung eingebetteter Dateien. Persona-Name und explizite Identitätsregie werden übernommen, Quellsystem kann Postverra sein.
- Freigegebener Renderadapter bleibt Wan 2.2 5B Bild-zu-Video. Explizite Bild-/Audio-Renderaufträge ohne validierten Adapter werden im Projekt angezeigt und blockiert, nicht als Videos fehlgeleitet. Ein gemischtes Projekt kann freigegebene Video-Shots einzeln starten. Keine Behauptung, dass noch nicht validierte Bild-/Audio-Modelle bereits rendern.
- Leiser optionaler Farm-Chat-Ton für neue eingehende Nachrichten, lokal abschaltbar; kein Ton bei Historie, Farmwechsel oder eigenen Nachrichten.
- Keine Änderung am Farm-Protokoll oder bestehenden Installationsordner. Windows-GPU-Praxistest steht separat aus.

## Postverra-Projektformat
ZIP mit `projekt_manifest.json` am Stamm, tatsächlichen Medien und optionalem README. Manifest:
```json
{
  "source_system": "Postverra",
  "persona": {"name": "Valerie Vesper", "identity_instructions": "Identität der mitgelieferten Referenz unverändert lassen."},
  "shots": [{"id":"VIDEO_01","name":"Samt","media_type":"video","reference":"referenzen/01.jpg","duration_seconds":5,"prompt":"Single continuous shot."}]
}
```
`media_type`: video, image oder audio. Fehlendes Feld ist für alte Manifeste video. Unterstützte Video-Dauern 2/3/5/10 Sekunden; Codec-/Modellkompatibilität muss die echte Renderstation bestätigen. Für Bild/Audio sind derzeit Import und Verwaltung möglich, nicht ungeprüfte Generierung.
