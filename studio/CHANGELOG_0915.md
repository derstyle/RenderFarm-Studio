# 0.9.15 – Comfy Desktop Start

- Expliziter lokaler ComfyUI-Start öffnet den eindeutig erkannten Desktop-Launcher. Desktop-eigene Autostart-Option für die zuletzt verwendete lokale Instanz einmalig selbst aktivieren.
- Lokaler API-Status wird nach Start abgefragt. Keine zweite Instanz bei bereits erreichbarer API, keine Änderung an Desktop-Konfiguration, keine fremden Python-Umgebungen, kein Windows-Autostart.
- Portable Startpfade bleiben unverändert. Mehrdeutige oder unbekannte Launcher erfordern manuelles Öffnen.
