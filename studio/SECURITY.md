# Sicherheit – RenderFarm Studio Unified Alpha

Dieses Projekt ist eine experimentelle Datei-Queue für **vertrauenswürdige private Systeme**. Die Ordner-Freigabe autorisiert alle, die schreiben dürfen, faktisch zur Einspeisung von Testjobs. Es gibt aktuell **keine Authentifizierung oder kryptografische Auftragssignatur**. Keine Freigabe ins öffentliche Internet! Nutze LAN oder abgesichertes VPN und getrennte Berechtigungen.

ComfyUI bindet die App ausschließlich unter `127.0.0.1:8188` an. RenderFarm selbst bindet `127.0.0.1:8765`. Es wird kein Shell-Code aus Jobs ausgeführt und es werden nur zwei lokal mitgelieferte Workflow-Profile geladen; **manipulierte lokal installierte ComfyUI-Nodes** sind außerhalb des Sicherheitsmodells. Drittanbieter-Modell-/Node-Pakete vor Installation prüfen.

**Nicht ins GitHub-Repository:** API-Schlüssel, Zugangsdaten, SSH-/WireGuard-Konfigurationen, lokale/vertrauliche NAS-Pfade, personenbezogene Projektdateien, KI-Modellgewichte ohne Lizenzprüfung, private Renderaufträge/Ergebnisse, private Bild-/Video-Assets.

Ein einzelner abgesendeter Stornowunsch an einen bereits laufenden ComfyUI-Job kann derzeit nicht zuverlässig einen GPU-Prozess stoppen. Auch bei einer getrennten Station werden fremde Jobs bewusst nicht per globalem Interrupt beendet.

Bitte Sicherheitslücken vor öffentlicher Diskussion privat an die Maintainer melden, sobald Kontaktadressen im Repository festgelegt sind. Keine privaten Daten oder schädlichen Testpakete in Issues hochladen.
