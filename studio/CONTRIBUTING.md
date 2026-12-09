# Mitmachen an RenderFarm Studio

Beiträge willkommen! Melde reproduzierbare Bugs oder sende PRs zu Windows/Linux/macOS, UI, ComfyUI-Profilen, Worker-Zuverlässigkeit oder anschaulichen GPU-Benchmarks. Bitte Tests mit Angaben zu OS, GPU/VRAM, ComfyUI-Version, Workflow, Steps und tatsächlicher Dauer dokumentieren, ohne sensible Daten zu posten.

## Entwicklung

- Python 3.10+; keine zusätzlichen App-Abhängigkeiten.
- `python -m unittest discover -s tests -p 'test_v03.py'` für Queue/Worker-Integration.
- Keine produktiven NAS-Warteschlangen in Tests verwenden; immer neuen lokalen Testordner anlegen.
- UI-Code befindet sich in `web/index.html`; neue Buttons müssen funktionierende Aktionen auslösen.
- Niemals private Modelle, fertige Filme, Zugangsdaten oder externe Inhalte ohne Rechte einchecken.
- GitHub Issues: Bugreport oder Verbesserungsvorschlag wählen, möglichst mit minimalen Repro-Schritten.

Prioritäten: Claim-/Recovery-Sicherheit, macOS-/AMD-Tests, dedizierte ComfyUI-Abbruchsteuerung, aktuelle Vorlagen pro Modell und einfache lokale Installation.
