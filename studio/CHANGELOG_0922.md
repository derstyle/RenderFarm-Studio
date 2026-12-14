# 0.9.22 – Update hat Vorrang (ausdrücklich bestätigt)

- Sender und zuständige Station können einen Sofortabbruch für einen einzelnen Farm-Auftrag anfordern. Dauerhafter Marker, keine vorgetäuschte GPU-Bestätigung.
- Lokaler Worker versucht gezielten Prompt-Abbruch, beendet danach die Renderüberwachung. Falls GPU-Stopp nicht bestätigt wird, bleibt dies am Auftrag sichtbar und Löschen erfordert Bestätigung. Kein globaler Interrupt oder fremder Prozess-Kill.
- Update-Dialog: Renderjob abbrechen & aktualisieren. Erst verifiziertes Paket bereitstellen, dann keine neuen Jobs annehmen, aktiven Job gezielt abbrechen, bis zu 50 Sekunden auf lokalen Worker warten. Ist Worker weiterhin blockiert, wird Installation sicher verweigert und kann erneut versucht werden. Bewusste Pause bleibt unverändert. Kein Eingriff in andere Farm-Jobs oder Modelle.
- Ältere Clients erkennen den neuen Sofortabbruch nicht; einmaliger herkömmlicher Wechsel erforderlich. Windows-Teststand, kein echter GPU-Test.
