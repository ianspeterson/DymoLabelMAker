@echo off
setlocal
cd /d "%~dp0"
set DYMO_SIMULATE=0
echo =============================================
echo Label Station - DYMO Service Diagnostic
echo =============================================
echo.
if exist LabelStation.exe (
    LabelStation.exe --dymo-test
) else (
    python app.py --dymo-test
)
echo.
echo Label Station normally starts DYMO.WebApi.Win.Host.exe automatically.
echo If diagnostics still fail, verify DYMO Connect is installed and can print normally.
echo.
pause
