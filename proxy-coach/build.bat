@echo off
REM Build a single exe. Requires Python 3.11+.
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm ProxyCoach.spec
echo.
echo Done: dist\ProxyCoach.exe
pause
