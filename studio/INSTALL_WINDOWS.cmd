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
%PY_CMD% --version >nul 2>nul
if errorlevel 1 (
 echo Python 3.10+ fehlt. Bitte zuerst Python installieren.
 pause
 exit /b 1
)
echo RenderFarm Studio 0.9.3 - Geordnetes Update, ein Installationsordner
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
 choice /C JN /N /M "Bei der ERSTINSTALLATION Desktop-Verknuepfung erstellen? [J/N] "
 if errorlevel 2 (set "DESKTOP=no") else (set "DESKTOP=yes")
)
%PY_CMD% install.py --desktop %DESKTOP%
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
echo Bitte RenderFarm Studio bewusst ueber das Startmenue starten.
echo Update installiert. Neue Version: 0.9.3. Studio kann in der App mit Beenden beendet werden.
endlocal
