# 0.9.16 – Geführter Stationsstart

- Bewusster Play-Klick startet vorhandene lokale ComfyUI-Engine über den bisherigen Manager. Kein Start beim App- oder Windows-Boot.
- Desktop-spezifische Hilfe in Renderstation und Modelle & Installation: lokale Build-Kachel, Auto start, globale Alternativen, Launch, Portprüfung. Kein Umschreiben fremder Einstellungen.
- Videojobs bleiben bei fehlender API oder fehlendem Workflow/Modell vor Claim offen. NAS-Testjobs benötigen kein ComfyUI. Nach Claim bleibt bisherige Fehlerbehandlung gültig.
- Automatische Modellprüfung beim aktiven Worker aktualisiert die Checkliste. Windows-Testbuild; keine GPU-Abnahme.
