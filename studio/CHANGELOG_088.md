# RenderFarm Studio 0.8.8 – Farm-Live-Cockpit, Namensprofile und Updatehinweise

**Gemeinsame Test-Alpha für Windows, Linux und macOS – noch nicht als stabiles Produktionsrelease freigegeben.**

## Neu und verbessert

- **Live-Aufträge:** Für alle Rollen abrufbare Auftrags-/Stationsmeldungen über einen eigenen kurzen HTTP-Abruf alle ca. 4 Sekunden. Der restliche umfangreiche Status samt Modellkatalog wird nur noch ungefähr einmal pro Minute aktualisiert. Das vermeidet unnötige NAS-/Hardwareabfragen.
- **Klar erkennbare Stationen:** Aufträge zeigen den frei gewählten Stationsnamen statt einer kryptischen `rf...`-Kennung. Veraltete Statusmeldungen werden mit Alter und nicht als gesichert laufender GPU-Render bezeichnet.
- **Gemeinsame Farm-ID:** Der Farmname und die Farm-ID stehen direkt bei der Auftragsliste. Bei zwei getrennten PCs müssen Name und ID identisch sein; sonst sind sie nicht derselben konfigurierten Farm zugeordnet. Eine noch nicht benannte alte Farm wird zur Benennung aufgefordert, damit ihre ID auf unterschiedlichen OS-Mounts stabil ist.
- **Farmnamen bearbeiten:** Unter Farmen & Community -> Meine Farmen den bestehenden NAS-Farmordner einmalig benennen und Beschreibung pflegen, ohne Jobdateien zu verschieben. Änderungen werden als neue NAS-Dateien abgelegt statt bestehende Profilmetadaten ständig zu überschreiben. Besitzerstatus ist nur eine lokale Kennung; sichere Online-Rollenrechte sind noch nicht implementiert.
- **Mehrere private Farmen:** Neue Farmen können in jeweils gesonderten Basisordnern angelegt und gewechselt werden. Eine 18+-Farm muss einen **anderen Basisordner** als allgemeine Projekte verwenden. Bestehende Jobs können nicht versehentlich in eine neu deklarierte 18+-Farm übernommen werden. Das ist Ordnerisolation, noch kein sicheres mehrmandantenfähiges Benutzer-Rechtesystem.
- **Update-Hinweis wie Premium-Dialog:** Für eine höhere angebotene Version erscheint beim Öffnen der App bzw. beim nächsten Live-Statusabruf ein sichtbarer Dialog für jede Station. „Später“ blendet nur für die aktuelle Sitzung aus; Updates bleiben lokal und **nur nach eigener Zustimmung** installierbar. Ein SHA256-Hash allein beweist keine Paket-Herkunft; nur vertrauenswürdige Pakete akzeptieren.
- **Aufgeräumter Header:** Von rechts: Beenden, Abmelden, Vollbild, Aktualisieren, Dampfrad Labs, Version; links daneben Speicherart/Verbindung und aktives Profil. Einheitliche Knopfhöhe und dynamische Umbrüche für schmalere Displays.
- **SMB-Leseausfallschutz:** Neue Jobs bekommen einen zusätzlich unveränderlichen `descriptor.json`, falls `job.json` auf einem Windows/NAS-Client zeitweise lesegesperrt ist. Die alte `job.json` wird nicht gelöscht. Gezielte Cleanup-Aufträge aus 0.8.7 bleiben erhalten.
- **Pausieren:** Wenn ein Worker noch einen GPU-Job beendet, steht eindeutig „Pause angefordert“, nicht „bereit zum Neustart“. Ein unterbrochener aktiver ComfyUI-Job wird nicht blind global abgebrochen. Nach dessen Ende kann die Station wieder gestartet werden.

## Update für alle Stationen

1. Bei jeder Station laufende GPU-Jobs beenden lassen. RenderFarm Studio über **⏻ Beenden** geordnet schließen.
2. **Windows:** ZIP lokal entpacken und `INSTALL_WINDOWS.cmd` ausführen. Der vorhandene Unified-Installationsordner wird aktualisiert; Konfiguration, NAS, Modelle, installierte Software anderer Programme werden nicht überschrieben. **Linux (Debian/Kali/Ubuntu):** `.deb` lokal installieren. **macOS:** Portabler Python-Starter aus ZIP (noch nicht signiert und nicht auf Zielhardware getestet).
3. Nach Neustart muss jede Station **v0.8.8** anzeigen. Unter `Aufträge` die **gleiche Farm-ID** vergleichen. Wenn diese nicht identisch ist, zunächst im Farm-Menü die richtigen Ordner verbinden. Für eine alte namenlose Farm zuerst am Sender „Farm benennen“ verwenden.
4. Ein angekündigtes Update poppt erst **ab 0.8.8** als eigener Dialog auf. Eine alte 0.8.7 kann einen solchen Hinweis noch nicht automatisch anzeigen. Die Installation erfolgt nicht ungefragt.
5. Fehlgeschlagene alte Jobs auf dem gemeinsamen NAS werden **nicht** automatisch gelöscht. Storno `CANCEL_REQUESTED` benötigt den sicheren Abschluss auf der ausführenden Station; bei gesperrten Dateien erfolgt nur vorgemerkte Bereinigung.

## Tests und Grenzen

- 72 automatisierte Softwaretests; erfolgreiche Multi-Prozess-HTTP-Integration mit zwei getrennten lokalen App-Instanzen auf derselben Test-Farmbasis, Auftragsübertragung, Farm-ID, Umbenennung und Update-Hinweis.
- Chromium-Darstellung und JavaScript-Syntax bei 1600/1280/950 px geprüft; Desktop-Knöpfe nicht abgeschnitten, Update-Dialog kann angezeigt und quittiert werden.
- **Noch nicht bestätigt:** Echte Windows-/Linux-NAS-Umgebung von Chili-Salz/Sani7, ein realer Wan-GPU-Videorender, sichere Abwicklung bei instabiler SMB-Verbindung und endgültiges Beenden eines bereits laufenden ComfyUI-GPU-Jobs. Fremde Geräte erhalten nur mit eigenen NAS-Berechtigungen Zugriff; die Farm ist ausschließlich für vertrauenswürdige Teilnehmer vorgesehen.
