@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Create .venv and install requirements.txt first. See README.md.
    exit /b 1
)
start "Task API" ".venv\Scripts\python.exe" start.py
".venv\Scripts\python.exe" start_web.py
