RENDERFARM STUDIO – FARM-CHECK 0.1.0 (29.11.2026)
===================================================

Dieses Paket ist ein TEMPORÄRES Prüfwerkzeug für die VORHANDENE RenderFarm.
Es ist KEIN vollständiges Studio-v0.8.9-Update und ersetzt KEIN Programm.
Der originale Studio-0.8.9-R1-Quellstand fehlt derzeit als installierbares Archiv.

WAS KANN DER CHECK?
* Gemeinsamen NAS-/Farm-Ordner per Dateiauswahl prüfen (lesen + schreiben)
* Vorhandene 01_INBOX/02_STATUS/03_FINISHED finden
* ComfyUI über localhost ansprechen und erkannte GPU samt VRAM zeigen
* OPTIONAL: echten GPU-Render mit einem vorhandenen ComfyUI-API-Workflow auslösen
* Prüfbericht lokal speichern

WAS TUT ER NICHT?
* Er ändert KEINE Studio-, Worker-, ComfyUI-, Modell- oder Queue-Dateien
* Er installiert KEINEN Community-Chat
* Er legt KEINEN Autostart und KEINE Windows-Desktop-Verknüpfung an
* Er schaltet andere Stationen nicht automatisch auf RUNNING
* Er sendet keine persönlichen Daten an uns und öffnet keine Router-Ports

WINDOWS (Chili-Salz und dampfrad420; gleiche Datei):
1. Windows-ZIP vollständig entpacken.
2. FARM_CHECK_STARTEN.pyw doppelklicken.
3. Bei Dateizuordnung "Python (default windowed)" auswählen.
   Python 3 mit Tkinter muss auf dem Gerät bereits installiert sein.
4. NAS-Ordner wählen und auf "NAS + ComfyUI prüfen" klicken.

LINUX (san1y und jede andere Linux-Station):
1. Die .deb-Datei im grafischen Paketmanager installieren.
   Benötigt Python 3 und python3-tk. Paketmanager installiert dies ggf. nach.
2. Im Anwendungsmenü "RenderFarm Studio – Farmcheck" öffnen.
3. Den gemeinsamen Farmordner und die lokale ComfyUI-URL prüfen.

ECHTER GPU-TEST:
In ComfyUI den erprobten Workflow als "API Format" abspeichern.
Im Farmcheck diesen JSON-Workflow auswählen, dann "GPU-Render testen".
Nur mit ausdrücklicher Klick-Bestätigung wird ein ComfyUI-Job ausgelöst.
Der Job ist lokal und nicht automatisch ein RenderFarm-Queue-Auftrag.
Ein erfolgreicher Job beweist daher NOCH NICHT die komplette Farm-Kompatibilität.

SICHERHEIT:
Vorhandene Job-/Modelldateien bleiben unangetastet.
Ein einzelner zufälliger Testeintrag wird im Farmordner erstellt und sofort gelöscht.
Der Prüfer verbindet sich mit ComfyUI ausschließlich über localhost.
Keine VBS-/PowerShell-Installer, keine versteckten Starts, kein Autostart.

AUSLIEFERUNG:
Eine gemeinsame Python-Quelle für Windows und Linux. Keine rollenspezifischen Editionen.
Der Prüfcode ist vom eigentlichen RenderFarm-Quellcode getrennt.