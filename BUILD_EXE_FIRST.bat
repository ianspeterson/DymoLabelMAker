@echo off
setlocal
cd /d "%~dp0"

echo =============================================
echo Label Station - Windows EXE Builder
echo =============================================
echo.

echo Checking Python...
py -3 --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python 3 was not found.
    echo Install Python from https://www.python.org/downloads/windows/
    echo Make sure "Add python.exe to PATH" is checked.
    pause
    exit /b 1
)

if not exist .venv (
    echo Creating build virtual environment...
    py -3 -m venv .venv
    if errorlevel 1 goto :fail
)
call .venv\Scripts\activate.bat
if errorlevel 1 goto :fail

python -m pip install --upgrade pip
if errorlevel 1 goto :fail
pip install -r requirements.txt
if errorlevel 1 goto :fail
pip install -r requirements-build.txt
if errorlevel 1 goto :fail

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo Building LabelStation.exe...
pyinstaller --clean LabelStation.spec
if errorlevel 1 goto :fail

copy /Y Start_LabelStation_Real_Print.bat dist\LabelStation\Start_LabelStation_Real_Print.bat >nul
copy /Y Start_LabelStation_Simulate.bat dist\LabelStation\Start_LabelStation_Simulate.bat >nul
copy /Y Check_DYMO_Service.bat dist\LabelStation\Check_DYMO_Service.bat >nul
copy /Y README.md dist\LabelStation\README.md >nul
if exist ma_plugins robocopy ma_plugins dist\LabelStation\ma_plugins /E >nul
if not exist dist\LabelStation\data mkdir dist\LabelStation\data

if exist dist\LabelStation_Windows_Portable.zip del /q dist\LabelStation_Windows_Portable.zip
powershell -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -Path 'dist\LabelStation\*' -DestinationPath 'dist\LabelStation_Windows_Portable.zip' -Force"
if errorlevel 1 goto :fail

echo.
echo =============================================
echo BUILD COMPLETE
echo =============================================
echo Test with:
echo   dist\LabelStation\Start_LabelStation_Real_Print.bat
echo.
echo Give users:
echo   dist\LabelStation_Windows_Portable.zip
echo.
pause
exit /b 0

:fail
echo.
echo =============================================
echo BUILD FAILED
echo =============================================
echo Copy the first real error above this line for troubleshooting.
pause
exit /b 1
