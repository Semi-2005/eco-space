@echo off
chcp 65001 >nul
title EcoSpace demo
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo .venv yok. Kurulum: README.md
  pause
  exit /b 1
)
".venv\Scripts\python.exe" demo_baslat.py %*
pause
