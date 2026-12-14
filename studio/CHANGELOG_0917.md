# 0.9.17 – Stabilere ComfyUI-Diagnose

- API-Timeout 3 statt 0,55 Sekunden, kurz gepufferte Anzeige, Zustand erneute Prüfung bei temporär ausgebliebener Antwort. Kein erreichbarer Server wird aus historischen Daten erfunden.
- Modellprüfungen serialisiert, kurzer Cache für Worker und Status; Render prüft weiterhin erneut. Unbestätigte Modelllisten sind nicht renderbereit.
- NAS-Dateifund und ComfyUI-Modellname getrennt für drei Wan-Dateien. Vorhanden/prüfen startet keinen Download.
- Windows-Testbuild; keine Änderungen an Comfy Desktop, Modellgewichten oder NAS-Daten. Echter GPU-/NAS-Test ausstehend.
