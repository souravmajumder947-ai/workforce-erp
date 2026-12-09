@echo off
cd /d "%~dp0v4_backend"
if not exist ".venv\Scripts\python.exe" (echo Install backend dependencies first. & pause & exit /b 1)
if not exist "..\frontend\node_modules" (echo Run npm ci in frontend first. & pause & exit /b 1)
.venv\Scripts\python.exe start_demo.py
pause
