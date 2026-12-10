# 0.9.6 – Update ohne doppelte Bestätigung

Der explizite Start des Windows-Installers ist die Zustimmung zum geordneten Beenden der registrierten lokalen Studio-Instanz. Aktive Renderjobs, unidentifizierte Instanzen und nicht bestätigte Stopps blockieren das Update weiterhin. Kein erzwungener Prozessabbruch, keine neuen Systemdienste. Manuelles Beenden über service_manager stop behält seine Sicherheitsabfrage.
