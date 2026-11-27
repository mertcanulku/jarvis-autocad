@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Jarvis kuruluyor...
where py >nul 2>nul || (echo Python bulunamadi. python.org'dan Python 3.10+ kur, "Add to PATH" kutusunu isaretle. & pause & exit /b 1)
if not exist .venv py -3 -m venv .venv || (echo Sanal ortam kurulamadi. & pause & exit /b 1)
.venv\Scripts\python -m pip install --upgrade pip >nul
.venv\Scripts\python -m pip install -r requirements.txt || (echo Paketler kurulamadi. & pause & exit /b 1)
if not exist ayarlar.yaml (
  copy ayarlar.ornek.yaml ayarlar.yaml >nul
  echo ayarlar.yaml olusturuldu. Not Defteri'nde acip bot_token, izinli_kullanicilar ve cizim_klasoru alanlarini doldur.
  notepad ayarlar.yaml
)
echo.
echo Kurulum tamam. Baslatmak icin: jarvis.bat
pause
