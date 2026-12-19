@echo off
setlocal
cd /d "%~dp0"
if not exist "%~dp0service_manager.py" (
 echo INSTALLATION NICHT GESTARTET: Das ZIP muss zuerst vollstaendig entpackt werden.
 echo Im Windows Explorer: Rechtsklick auf das ZIP ^> Alle extrahieren.
 pause
 exit /b 1
)
if not exist "%~dp0farm_setup.py" (
 echo INSTALLATION NICHT GESTARTET: Paket unvollstaendig entpackt. Bitte alle Dateien entpacken.
 pause
 exit /b 1
)
title RenderFarm Studio - Sicheres Update
set "PY_CMD=py -3"
where py >nul 2>nul
if errorlevel 1 set "PY_CMD=python"
%PY_CMD% -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>nul
if errorlevel 1 (
 echo Python 3.10+ fehlt oder ist zu alt. Bitte zuerst die offizielle Windows-Version installieren.
 echo https://www.python.org/downloads/windows/
 echo Danach diesen Installer erneut starten.
 pause
 exit /b 1
)
echo RenderFarm Studio 0.9.25 - Geordnetes Update, ein Installationsordner
echo Keine allgemeine PowerShell-Prozesssuche und kein taskkill.
%PY_CMD% service_manager.py update
if errorlevel 1 (
 echo Update NICHT gestartet. Bitte obige Meldung beachten.
 pause
 exit /b 1
)
set "DESKTOP=keep"
for /f "delims=" %%A in ('%PY_CMD% install.py --mode') do set "MODE=%%A"
if "%MODE%"=="FIRST" (
 set "DESKTOP=yes"
)
%PY_CMD% install.py --desktop %DESKTOP% --restart
if errorlevel 1 (
 echo Installation nicht abgeschlossen.
 pause
 exit /b 1
)
set "RF_SHORTCUT=%APPDATA%\Microsoft\Windows\Start Menu\Programs\RenderFarm Studio.lnk"
if not exist "%RF_SHORTCUT%" (
 echo Startmenue-Verknuepfung fehlt: %RF_SHORTCUT%
 pause
 exit /b 1
)
echo Falls der automatische Start nicht moeglich war: RenderFarm Studio ueber das Startmenue starten.
echo Update installiert. Neue Version: 0.9.25. Studio kann in der App mit Beenden beendet werden.
endlocal


