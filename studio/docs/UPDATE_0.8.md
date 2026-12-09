# Unified Alpha 0.8 – Login und Farm Community

Neue Funktionen: Anmeldebildschirm mit optionalem lokal gemerktem Profil, Google-OIDC-Anschluss (nur nach Registrierung der OAuth-App), private Farm-Lobby, Mitglieder-/Bereitschaftsübersicht, begrenzter Farmchat, Farm verlassen und die bewusst deaktivierte öffentliche Serverliste.

**Sicherheit:** Die lokale Anmeldung ist kein Passwortschutz gegen andere Programme desselben Betriebssystem-Nutzers und ersetzt keine Farm-Mitgliedschaftsprüfung. Der aktuelle NAS-Farmordner bleibt nur für vertrauenswürdige Teilnehmer geeignet. Google- und Apple-Anmeldung dürfen nicht als produktiv getestet ausgegeben werden, solange die Anbieter-App nicht registriert und geprüft ist.

**Migration:** Vorherige 0.6/0.7-Konfigurationen können eingelesen werden. Jobs werden *nicht* migriert; das neue Protokollverzeichnis heißt `.renderfarm-unified-alpha-08`. Alte Farmversionen und Modelle bleiben unangetastet.

**Installation:** Windows `INSTALL_WINDOWS.cmd`, Linux `.deb` bzw. `INSTALL_LINUX.sh`, macOS `INSTALL_MACOS.command`. Python 3.10+ erforderlich; signierte Windows/macOS-Installer sind offen.
