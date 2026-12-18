@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" main.py
) else if exist "..\.py311\Scripts\python.exe" (
  "..\.py311\Scripts\python.exe" main.py
) else (
  py -3.11 main.py
)
if errorlevel 1 pause
