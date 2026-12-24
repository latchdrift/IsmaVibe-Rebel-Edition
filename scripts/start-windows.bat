@echo off
REM IsmaVibe Rebel Edition - start on Windows. Open Pear Desktop first (Plugins - API Server on).
cd /d "%~dp0.."
if not exist config.json copy config.example.json config.json >nul
REM newer version on GitHub? update the program files (your settings are kept)
python -I scripts\update.py
python -m pip install -q -r requirements.txt
python -m vibedeck %*
pause
