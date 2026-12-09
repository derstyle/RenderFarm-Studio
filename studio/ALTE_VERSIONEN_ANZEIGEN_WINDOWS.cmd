@echo off
setlocal
set "R=%USERPROFILE%\RenderFarmStudioUnified"
echo RenderFarm Studio - Alte Programmversionen (nur Anzeige)
echo.
echo AKTIVE PROGRAMMVERSION: %R%\app
if not exist "%R%\app\app.py" echo WARNUNG: %R%\app ist noch nicht installiert!
for /d %%F in ("%R%\unified-alpha-*") do echo ALT (nach Funktionstest manuell pruefen): %%~fF
for /d %%F in ("%R%\unified-alpha-*") do if exist "%%~fF" dir /-c "%%~fF" | findstr /c:"Datei(en)"
echo.
echo Nichts geloescht. Modelle, NAS und Konfiguration liegen ausserhalb dieser Programmordner.
pause
