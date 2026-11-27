@echo off
rem Kurulum dosyasını üretir: dist\JarvisKurulum-<sürüm>.exe
rem Gerekli: .venv (kur.bat), pip install pyinstaller, Inno Setup 7 ya da 6 (jrsoftware.org)
chcp 65001 >nul
cd /d "%~dp0.."
.venv\Scripts\python -m pytest -q || (echo Testler gecmedi, derleme durdu. & exit /b 1)
.venv\Scripts\pyinstaller --noconfirm --clean --distpath dist --workpath build paket\jarvis.spec || exit /b 1
set ISCC=%LOCALAPPDATA%\Programs\Inno Setup 7\ISCC.exe
if not exist "%ISCC%" set ISCC=%ProgramFiles%\Inno Setup 7\ISCC.exe
if not exist "%ISCC%" set ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" set ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
if not exist "%ISCC%" (echo Inno Setup bulunamadi. dist\Jarvis klasoru hazir, kurulum dosyasi uretilmedi. & exit /b 1)
"%ISCC%" paket\jarvis.iss || exit /b 1
echo Hazir: dist\JarvisKurulum-*.exe
