@echo off
REM VibeDeck - demo mode (no speakers, no keys needed)
cd /d "%~dp0.."
python -m pip install -q -r requirements.txt
python -m vibedeck --demo
pause
