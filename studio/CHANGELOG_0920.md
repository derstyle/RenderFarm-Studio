# 0.9.20 – Storno-Recovery

- Sender/Solo kann verwaiste Stornos nach mindestens 120 Sekunden ohne Auftragsmeldung und ausdrücklicher Bestätigung des lokalen Renderstopps abschließen. Aktive Worker-Meldungen blockieren; Claim und Dateien bleiben erhalten, anschließendes Entfernen ist separat möglich.
- Lokaler Worker prüft bei Storno die eigene Prompt-ID in der ComfyUI-Queue. Wartender eigener Prompt darf gezielt entfernt werden; laufender Prompt wird nicht global unterbrochen. Zwei vollständige Queue-Abfragen ohne Prompt und fehlende History erlauben Abschluss ohne Ergebnis.
- Laufzeit abgeschlossener Aufträge eingefroren; Updateblockade zeigt lokale aktive Job-ID. Kein erzwungener Prozessstopp und keine NAS-Datenmigration.
