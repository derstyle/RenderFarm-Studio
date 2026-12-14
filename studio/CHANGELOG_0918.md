# 0.9.18 – Renderstation standardmäßig aktiv

- Authentifizierte Oberfläche aktiviert eine eingerichtete Renderstation automatisch einmal pro Farm/Anmeldung und öffnet bei Bedarf die vorhandene lokale ComfyUI-Engine.
- Bewusste Pause wird lokal gespeichert und bleibt nach Neustart/Update bestehen. Play hebt sie auf. Sender und Solo starten nicht automatisch.
- Abmelden stoppt neue Jobannahmen; aktive GPU-Jobs werden nicht gewaltsam unterbrochen. Kein Windows-Autostart, keine Engine-Installation, keine Modell-Downloads.
- Comfy Desktop benötigt weiterhin seine einmalige lokale Auto-start-Einstellung. Bestehende Warteschlangen und Farm-Daten unverändert.
