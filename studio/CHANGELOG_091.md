# RenderFarm Studio 0.9.1 – Integrationsstand (Test-Alpha)

Basis: vollständiges Original 0.9.0 R1, keine Ersatzanwendung.
- Sender und Renderstation benötigen denselben über das Betriebssystem eingebundenen Farm-Ordner. Solo darf eine lokale Farm anlegen.
- Bestehendes Farm-Protokoll 1 und Namespace bleiben unverändert. Vorhandene Queues werden erkannt.
- TRANSFER ORDNER (auch abweichende Groß-/Kleinschreibung, Unterstriche/Bindestriche) ist kein Farm-, Archiv- oder Modellziel. Er wird bei Farm-Erkennung ausgelassen; alte Konfigurationsverweise darauf werden entfernt, keine Dateien gelöscht.
- Rolle/Worker und Farm-Ordner können nachträglich über Einstellungen geändert werden. Aktive Worker/Jobs blockieren Rollen- oder Farm-Wechsel.
- Windows-Installation weiterhin über vollständig entpacktes ZIP und INSTALL_WINDOWS.cmd mit lokalem Python 3.10+; keine signierte native EXE in diesem Paket.
- Linux-DEB benutzt denselben Paketnamen wie R1. Vor dem Update Studio geordnet beenden.
- App- und Paketversion konsistent 0.9.1; volle Unit-Test-Suite.

Keine nachgewiesene GPU-/NAS-Abnahme auf realen Windows-/Linux-Stationen. Kein stabiler Release. Windows-Installer nicht auf Windows ausgeführt. Modelle, Treiber und ComfyUI sind nicht Bestandteil des Pakets.
