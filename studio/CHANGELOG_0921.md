# 0.9.21 – Gezielt abbrechen

- Einzelprompt-Abbruch über den dedizierten ComfyUI-Job-Endpunkt, sofern unterstützt. Kein globaler Interrupt als Fallback. Wartende Prompts weiter gezielt aus Queue entfernen.
- Lokale Station kann eigenen Storno auch bei hängender Überwachung nach ausdrücklich bestätigtem manuellem Renderstopp abschließen; pausiert dabei. Keine Freigabe während Prompt-Einsendung oder Ergebnisübertragung. Sender sieht warum Abschluss blockiert ist. Station darf eigene verwaiste Stornos abschließen.
- Update weiter erst bei beendetem Worker; kein Prozess-Kill, keine automatische Datenlöschung. Windows-Teststand.
