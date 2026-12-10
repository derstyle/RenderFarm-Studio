# RenderFarm Studio – Modell- und Hardwareleitfaden 0.9.5

Orientierung, keine gemessenen Benchmarks. Treiber, Quantisierung, Backend, freier RAM/VRAM, Kontext und Workflow bestimmen die tatsächliche Leistung. Katalogeintrag ist keine Renderfreigabe.

| Hardware | Bild | Video | Voice | Analyse |
|---|---|---|---|---|
| CPU/iGPU, 16 GiB RAM | SD 1.5 experimentell, CPU langsam | Nicht für produktives Rendering empfohlen | Piper/Kokoro | 2B quantisiert, kurzer Kontext |
| GPU 4–6 GiB | SD 1.5, kleine Auflösung, Batch 1 | Kleine Varianten nur nach Test | Kleine Stimmen | 2B–4B quantisiert |
| GPU 8–12 GiB | SDXL / kompakte Modelle, Offload | Wan 2.2 5B, kurze Clips, Offloading | Größere Stimmen je Modell | kleine Modelle oder MoE mit zusätzlichem RAM |
| GPU 16–24 GiB | Größere Modelle und Auflösungen prüfen | 14B quantisiert/offloaded prüfen | Mehr Durchsatz möglich | 35B MoE quantisiert ab 24 GiB VRAM aussichtsreicher |
| GPU 48+ GiB | Große Modelle und Batches | Größere Varianten, Auflösungen und längere Clips nach Workflow | größere Batches möglich | höhere Präzision/längere Kontexte, keine 1M-Garantie |

## Qualität vs. Tempo

- Bild: SD 1.5 als leichter Einstieg, SDXL für höhere native Auflösung, FLUX Schnell und Z-Image Turbo für wenige Schritte; Qwen-Image/Edit und FLUX dev für größere Workflows. Varianten und Lizenz prüfen.
- Video: Wan 2.2 5B ist der aktuelle Einstieg; Wan 14B, LTX und Hunyuan sind andere Workflows, keine pauschale Rangliste. Mehr VRAM reduziert Offloading, höhere Auflösung und längere Dauer kosten Rechenzeit. Studio-Profile sind begrenzt.
- Voice: Piper/Kokoro sind kleine Kandidaten; Chatterbox, Qwen3-TTS und F5-TTS bieten andere Ausdrucks- und Referenzfunktionen. Stimme und Modell bestimmen die Qualität, nicht allein die GPU.
- Analyse: Qwen4-35B-A3B verarbeitet Text/Bilder/Videos und erzeugt Text. 35B Gesamtparameter, 3B aktiv je Token, natives Kontextfenster 1 Mio. Token. Theoretische 4-Bit-Gewichte ~17,5 GB ohne Metadaten, Vision, Cache oder OS. Kein vernünftiger Start auf einem 16-GiB-Windows-Laptop. Kleinere quantisierte Qwen3.5-2B-Variante mit 2–4k Kontext als erster CPU-Test; tatsächliche Backend-Unterstützung separat prüfen.

## Vergleichsmessung

Dasselbe Modell, dieselbe Quantisierung, derselbe Prompt/Seed, Auflösung, Schritte und Dauer. Zeit bis Ergebnis, Spitzen-RAM/VRAM, Fehler und subjektive Qualität festhalten. Bei LLM zusätzlich Prompt-/Ausgabe-Tokens pro Sekunde, Kontextgröße und Bildanzahl; bei TTS Sekunden Audio pro Sekunde Rechenzeit. Nie automatisch einen Benchmark starten.

Quellen: [Qwen4-Modellkarte](https://huggingface.co/Qwen/Qwen4-35B-A3B), [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B), [ComfyUI](https://github.com/Comfy-Org/ComfyUI), [Wan 2.2](https://github.com/Wan-Video/Wan2.2). Stand 10.12.2026.
