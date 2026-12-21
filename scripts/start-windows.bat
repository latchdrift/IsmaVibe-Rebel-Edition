@echo off
REM VibeDeck Rebel Edition - start on Windows. Open Pear Desktop first (Plugins - API Server on).
cd /d "%~dp0.."
if not exist config.json copy config.example.json config.json >nul
python -m pip install -q -r requirements.txt
python -m vibedeck %*
pause
