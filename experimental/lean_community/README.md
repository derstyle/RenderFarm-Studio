# RenderFarm Studio – Lean Community Adapter (Staging)

**Status:** Entwicklungsmodul, nicht produktiv installiert, keine vollständige RenderFarm-Studio-0.8.9-Ausgabe. Die 0.8.9-R1-Originalquellen müssen vor einem Upgrade mit dem laufenden Studio abgeglichen werden.

## Architekturentscheidung

- **Eine einzige Anwendung mit Rollenwahl:** Sender / Renderstation / Solo. Keine nach Rollen getrennten Programme, keine zusätzlichen Desktop-Symbole.
- **Build-Artefakte:** ein Windows-Paket, ein Linux-Paket; macOS erst auf Anfrage.
- **Farm-Ordner:** frei wählbares gemeinsames Laufwerk (NAS, freigegebenes PC-Verzeichnis, synchronisierte Cloud nur mit getesteten Konsistenzregeln). Der Speicherpfad muss auf jedem Gerät zum **selben physischen Speicher** zeigen.
- **Chat- und Präsenzprotokoll:** gemeinsames Community-Verzeichnis `RenderFarmCommunity/v1/` mit getrennten `presence/`- und `messages/`-Daten; andere Produktionsverzeichnisse bleiben unangetastet.
- **Autostart:** standardmäßig AUS, später ausschließlich durch expliziten Opt-in unter Einstellungen; keine versteckten Skripte, keine automatischen Anmeldeobjekte.
- **Identitäten:** Stationsname frei editierbar, Standardnamen `dampfrad420`, `Chili-Salz`, `san1y`; Rolle davon unabhängig.
- **UI:** Community innerhalb der bestehenden Studio-Seite „Farmen & Community“ und des bestehenden Renderstationsbereichs; ausdrücklich **kein** externes Chatfenster.
- **Rollen- und Gerätefähigkeit:** ‚Chat online‘ ist nicht dasselbe wie ‚GPU renderbereit‘. Der Status muss klar unterscheiden.

## Integrationsvertrag

Das reine Python-Modul `renderfarm_lean.community_protocol` enthält keine UI und keinen Launcher. Die bestehende Anwendung soll beim Öffnen der Farm-Webseite oder des Linux-UI-Reiters seine Methoden `pulse`, `active_nodes`, `send`, `recent_messages`, `leave` über ihre bestehenden lokalen Backend-Routen anbinden. Keinen neuen Server veröffentlichen; keine Ports am Router öffnen.

Es wird absichtlich **kein automatischer Update-Installer** und keine Migration bestehender Chat-Dateien ausgeliefert: der aktuelle v0.8.9-R1-Anwendungscode fehlt im geprüften Repository und der aktuelle Farm-Konfigurationsvertrag kann sonst nicht zuverlässig erhalten werden.

## Sicherheitsgrenzen

- Gemeinsamer Ordner ist ein Vertrauensbereich: **kein** End-to-End-verschlüsselter Chat, keine Passwörter oder Zugangsdaten senden.
- Jeder mit Schreibzugriff kann Community-Dateien ändern oder löschen. Für unvertraute Mitglieder sind später Identitäten, Autorisierung und sichere Replikation nötig.
- Datum/Uhrzeit der Stationen müssen stimmen; ‚online‘ ergibt sich aus kurzlebigen Zeitstempeln.
- Cloud-Synchronisierung kann Präsenz und Chat verzögern oder Konfliktdateien erzeugen; Live-Betrieb zuerst auf NAS prüfen.
- Der Code verändert keine Renderjobs, Modelle oder ComfyUI-Konfiguration.

## Abnahme vor Windows-/Linux-Upgrade

1. Original 0.8.9 R1 vollständig sichern und vergleichen (UI, Backend, Pfade, Konfiguration, Rollenauswahl).
2. Adapter in die existierende Studio-App integrieren – nicht als zweites Programm starten.
3. Versions- und Protokollkompatibilität auf Windows und Linux automatisiert prüfen.
4. Nachweis: drei Stationen melden sich im gleichen Farm-Ordner; jede sieht alle anderen; Nachrichten in beide Richtungen; Offline-Status nach Schließen.
5. Start, Stop, Queue, Modelle, ComfyUI, Einzelabbruch und Update-Mechanismus bleiben funktional; Linux-/Windows-Installations-Smoketest inklusive Security-Scanner.
6. Erst dann **ein** Windows- und **ein** Linux-Paket veröffentlichen. Keine funktionsarmen Schein-Updates.
