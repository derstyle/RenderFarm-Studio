# Konten und Anmeldung · Unified Alpha 0.8

Die Anwendung zeigt beim Start einen **Profilbildschirm**. Für alle Plattformen gibt es einen **lokalen Offline-Modus** mit wählbarem Anzeigenamen, „Angemeldet bleiben“, Abmelden und erneutem Einloggen. Eine gemerkte Sitzung bleibt maximal 30 Tage gültig und ist nur auf dem jeweiligen Rechner gespeichert. Die Sitzungsdatei enthält **SHA-256-Hashes der zufälligen Session-Tokens**, nicht die Browser-Tokens selbst. Unter Unix wird die Datei mit Berechtigung `0600` geschrieben.

**Achtung:** Ein lokales Profil weist **keine Identität gegenüber anderen Rechnern** nach. Ebenso autorisiert eine erfolgreich erfolgte Google-Anmeldung **nicht automatisch den Beitritt zu einer beliebigen RenderFarm**. Die heutige private Farm-Mitgliedschaft basiert auf dem getrennt zugewiesenen Zugriff auf einen bereits sicher eingebundenen gemeinsamen Ordner. Für öffentlich zugängliche Farmen fehlen ein zentraler Authentifizierungs-/Berechtigungsdienst und eine verschlüsselte, authentifizierte Jobvermittlung.

## Google-Anmeldung (echter optionaler OAuth/OIDC-Anschluss)

Der Code enthält einen Google-Desktop-OAuth-2.0-Flow mit **Authorization Code + PKCE (S256)**, zufälligem `state` und `nonce`, lokalem Loopback-Callback und **Signatur-/Issuer-/Audience-/Ablaufprüfung des Google ID-Tokens** durch die offizielle Bibliothek `google-auth`. Keine Google-Access- oder Refresh-Tokens werden aufbewahrt. Bei unvollständiger Einrichtung ist die Google-Schaltfläche bewusst deaktiviert.

### Für die spätere offizielle Dampfrad-Labs-App

1. Im [Google Cloud Console](https://console.cloud.google.com/apis/credentials) ein eigenes OAuth-Projekt und einen **Desktop-App-Client** für RenderFarm Studio registrieren. Branding, Datenschutzangaben und etwaige Google-Verifizierung abschließen.
2. Die freigegebene **Client-ID** als Umgebungsvariable `RENDERFARM_GOOGLE_CLIENT_ID` konfigurieren. Für Desktop-OAuth kann zusätzlich, falls von Google verlangt, `RENDERFARM_GOOGLE_CLIENT_SECRET` gesetzt werden. Ein Client-Secret innerhalb einer Desktop-App darf **nicht** als vertraulich gelten und darf keine geheimen Backend-Zugriffe autorisieren.
3. In der installierten Python-Umgebung die optionale Abhängigkeit installieren:
   `python -m pip install -r requirements-google-login.txt`
4. RenderFarm Studio neu starten. Wenn die Bibliothek und die Client-ID erkannt werden, wird „Mit Google anmelden“ aktiviert. Die Anmeldung öffnet den **Systembrowser**, nutzt den Loopback-Port der laufenden App und kehrt danach zur Oberfläche zurück.

**Nicht behaupten:** Die Google-OAuth-Anmeldung wurde hier **noch nicht mit einer real registrierten App** durchgeführt. Der Code und lokale Sicherheitstests sind vorbereitet, aber die Anmeldung ist im allgemeinen Paket standardmäßig nicht freigeschaltet.

Referenz: https://developers.google.com/identity/protocols/oauth2/native-app

## Apple-Anmeldung

„Mit Apple anmelden“ für Websites / andere Plattformen braucht eine **registrierte Services ID, App-ID und HTTPS-Return-URL**. Apple akzeptiert keine bloße `localhost`-Callback-URL. Ein eigener sicherer HTTPS-Anmeldedienst mit Session-/Callback-/Tokenprüfung müsste hierfür zuerst betrieben werden.

Deshalb ist die Apple-Schaltfläche zunächst **„Vorbereitung“** und absichtlich nicht anklickbar. Wir veröffentlichen keinen simulierten Apple-Login.

Referenz: https://developer.apple.com/documentation/signinwithapple/configuring-your-environment-for-sign-in-with-apple

## Sicherheit und Datenschutz

- Die Anwendung bindet ihre Weboberfläche weiterhin nur an `127.0.0.1` und kontrolliert die `Host`-/`Origin`-Header.
- Lokale API-Methoden und Video-Downloads verlangen eine gültige Sitzung; Cookies sind `HttpOnly` und `SameSite=Strict`.
- Der lokale Offline-Modus ist **kein Passwortschutz gegen andere Programme desselben Windows-/Linux-Benutzers**. Für fremde Personen braucht jedes Betriebssystem eigene Benutzerkonten.
- Es werden **keine Kontodaten an den Farmordner** übertragen. Farm-Nachrichten und die bisherige Präsenzliste basieren auf Stationsnamen und bleiben für Teilnehmer des jeweiligen gemeinsamen Ordners zugänglich.
- Für echtes öffentliches Community-Rendering sind ein gesonderter Identitäts- und Berechtigungsdienst, gesicherter Transport, Missbrauchsschutz und explizite Einwilligungen erforderlich.
- Keine Google-/Apple-/NAS-Zugangsdaten in GitHub oder im freigegebenen Modellordner speichern.
