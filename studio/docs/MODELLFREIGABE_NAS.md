# Lokales ComfyUI und gemeinsam genutzte Modelle

## Was sinnvoll gemeinsam genutzt werden kann

Ein NAS, eine externe SSD oder ein gemeinsam eingebundenes Laufwerk kann große Modellgewichte speichern. Jede Renderstation kann denselben Ordner mit eigenem Betriebssystem-Mount verwenden.

## Was lokal bleiben sollte

Die laufende ComfyUI-Anwendung, Python-Umgebung, CUDA/Torch, Cache, temporäre Frame-Daten und GPU-Ausführung bleiben in der jeweiligen Renderstation. Das ist stabiler und reduziert OS-/Berechtigungskonflikte als das Ausführen derselben Netzwerk-Programmkopie auf Linux, Windows und macOS.

## Nutzung in RenderFarm 0.8 Community + Login

1. NAS/SSD über Betriebssystem verbinden (keine NAS-Kennwörter in RenderFarm eingeben).
2. Unter **Modelle & Installation** ein bereits installiertes lokales ComfyUI-Verzeichnis auswählen (enthält `main.py` und `models`).
3. **Gemeinsamen Modellordner** auswählen. Übliche Unterverzeichnisse: `diffusion_models`, `vae`, `text_encoders`, `checkpoints`, `loras`.
4. Auf **Modellordner übernehmen** klicken. Das schreibt nur die RenderFarm-Benutzereinstellung.
5. Wenn RenderFarm ComfyUI **selbst neu startet**, erzeugt sie die lokale Datei `~/.renderfarm_studio_unified_alpha08/renderfarm_shared_models.yaml` und übergibt sie mit `--extra-model-paths-config`.
6. Falls ComfyUI bereits läuft oder per Desktop-App verwaltet wird: Den generierten Modellpfad dort selbst eintragen oder den verwalteten Start entsprechend anpassen. Keine laufende Instanz wird ungefragt beendet.

**Wichtig:** Gemeinsame Modelle können gelesen werden, aber diese Alpha schreibt neue Modelldownloads weiterhin in die lokale ComfyUI-Installation. Mehrere gleichzeitige Downloader sollten nicht dieselbe NAS-Datei verändern. Ein aus dem Netz gemountetes ComfyUI-Programm ausführen ist auf eigenes Risiko möglich, aber **kein getestetes Feature**.

Offizielle Referenz: https://github.com/Comfy-Org/ComfyUI/blob/master/extra_model_paths.yaml.example
