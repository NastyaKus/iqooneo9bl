@echo off
REM Run from source.
cd /d "%~dp0"
python -m pip install -r requirements.txt
python main.py
