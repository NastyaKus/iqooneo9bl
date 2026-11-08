@echo off
REM Build a single exe. Requires Python 3.11+.
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name ProxyCoach --add-data "config\default_2560x1080.json;config" main.py
echo.
echo Done: dist\ProxyCoach.exe
pause
