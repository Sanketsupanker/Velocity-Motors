@echo off
cd /d "%~dp0"
echo Starting VELOCITY MOTORS Django + MySQL Server on http://127.0.0.1:8001/
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8001
pause
