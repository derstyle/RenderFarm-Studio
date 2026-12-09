# RenderFarm Studio 0.9.0 R1 — Windows-App-Start

## Fix: Chrome-Profilwahl beim Programmstart

- Windows startet die lokale RenderFarm-Oberfläche bevorzugt als eigenständiges Microsoft-Edge-App-Fenster ohne Adress-/Profilauswahl. Wenn Edge fehlt, wird lokal installiertes Chrome im gleichen App-Modus verwendet.
- Browserprofil nur für RenderFarm unter `%LOCALAPPDATA%\DampfradLabs\RenderFarm\BrowserProfile`. Diese Browserdaten werden getrennt von privaten/geschäftlichen Browserprofilen gespeichert; dies ist **keine zweite RenderFarm-Programminstallation**.
- Ein erneuter Doppelklick öffnet die bereits laufende RenderFarm-Oberfläche auf Port 8765; eine zweite Server-Instanz wird dadurch nicht erzeugt.
- Das normale Windows-Startmenü/Desktop-Symbol verwendet weiterhin den unsichtbaren `launcher.pyw`/`pythonw.exe`-Starter. Die reguläre Windows-Browseröffnung wird nicht mehr über den Standardbrowser und dessen Chrome-Profil-Auswahl geleitet.
- Falls weder Edge noch Chrome installiert ist, bleibt der Systembrowser als Notfall-Fallback verfügbar.
- Linux und macOS verwenden weiterhin ihren bisherigen Systembrowser.
- Keine Änderungen an Farm-/NAS-Daten, Modellbibliotheken, Renderjobs oder der aktiven Installation. Das Windows-Setup aktualisiert den bestehenden Unified-Ordner.

## Tests

95 Softwaretests inklusive Prüfung von Start bei aktivem Server, neuem Server, Edge/Chrome-Fallback, lokalem Browserprofil und validen lokalen URLs bestanden. **Der endgültige Windows-GUI-Praxistest steht aus.**

## Weiterer Produktpfad (nicht in diesem Hotfix implementiert)

Projekt planen -> Mediajobs produzieren -> Vorschau/Review -> Freigabe -> Export/Weitergabe -> freiwillige Veröffentlichung über verbundene Plattformkonten. Keine Veröffentlichung ohne explizite Freigabe.
