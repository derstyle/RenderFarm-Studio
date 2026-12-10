# Technische Modell-Registry (0.9.9)

Die lokale Bibliothek speichert Einträge unter `%USERPROFILE%/.renderfarm_studio_unified_alpha08/model_library/entries/`. Eigene Kopien liegen daneben unter models/; externe Dateien werden nicht verschoben. Die vorhandenen privaten Farmen sind durch separate Basisordner getrennt, aber kein serverseitiges Berechtigungssystem.

## Metadaten-Beispiel (technisch, fiktives Modell)

```json
{"title":"Lokales Testmodell","category":"image","kind":"checkpoints","base_model":"SDXL","license":"zu prüfen","requirements":{"backend":"comfyui","min_vram_gib":8,"recommended_vram_gib":12,"min_ram_gib":16,"quantization":"FP16","features":["text-to-image"],"workflow_ref":"test-template-v1","evidence":"user_estimate","execution_status":"not_validated"}}
```

Die Zahlen sind Beispielwerte und keine geprüften Anforderungen eines konkreten Modells. Jede Quantisierung als eigener Varianteneintrag; Quellenrevision, SHA256, Dateigröße und Lizenznachweis dokumentieren. Unbekannte Werte bleiben null. Der Workflow-Verweis ist Text, kein ausführbares Template.

## Stationsvergleich und zukünftiges Routing

Der implementierte Vergleich nutzt zuletzt erhobenen Gesamt-RAM und maximalen einzelnen GPU-VRAM, bei frischen Stationsmeldungen. Kein Addieren mehrerer GPUs. Er liefert Kandidat, unter Minimum oder unbekannt; er startet keinen Job. Für künftiges automatisches Routing müssen zusätzlich Modell-Hash, Backendversion, freie Ressourcen, geprüfter Workflow, Ausgabeformat und Stationsberechtigung übereinstimmen. Bei fehlender Information nicht automatisch zuweisen. Erst danach atomar claimen. Keine Befehle aus der Queue ausführen.

## Template-Checkliste

- Lokale, versionierte Templates unter studio/templates; bereits vorhandene Wan-Adapter nicht verändern.
- ComfyUI: API-Graph separat vom UI-Graph dokumentieren; Node-Typen und Modellnamen gegen /object_info prüfen; nur geprüfte Nodes und lokale API. Jobabschluss über History und validierte Ergebnisdatei.
- Forge: eigener Adapter und versionsgebundene API-Spezifikation erforderlich; kein Austausch eines ComfyUI-Graphs gegen Forge-Payload.
- Keine automatische Installation von Erweiterungen, kein Download von Gewichten, kein Ausführen importierter Skripte oder Templates. Lizenz und tatsächliche Testresultate vor Freigabe prüfen.
- Bild/Video/Audio jeweils eigene Ausgabevalidierung, Speicherreserve und reproduzierbarer Test mit dokumentierter Auflösung/Dauer/Präzision.
- Quellen: https://github.com/Comfy-Org/docs/blob/main/development/comfyui-server/comms_routes.mdx und https://github.com/lllyasviel/stable-diffusion-webui-forge

## Windows-Neuinstallation

Python 3.10+ inklusive pythonw muss vorhanden sein; offizieller Download https://www.python.org/downloads/windows/. Windows-Artefakt einmal vollständig extrahieren, INSTALL_WINDOWS.cmd doppelklicken. Bei Neuinstallation Desktop- und Startmenü-Verknüpfungen, bei Update vorhandene Verknüpfungen und Daten erhalten. Keine GPU-Engine automatisch installieren oder starten. CI prüft die extrahierte Vollversion in einem temporären Profil mit Starttest und Update. Linux-Build bleibt standardmäßig pausiert.
