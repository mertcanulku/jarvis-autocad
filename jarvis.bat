@echo off
chcp 65001 >nul
set PYTHONUTF8=1
cd /d "%~dp0"
if not exist .venv (echo Once kur.bat dosyasini calistir. & pause & exit /b 1)
title Jarvis
.venv\Scripts\python -m jarvis ayarlar.yaml
pause
