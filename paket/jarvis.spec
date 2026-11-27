# PyInstaller: tek klasörde Jarvis.exe (bot, konsollu) + JarvisKurulum.exe (sihirbaz, konsolsuz).
# Çalıştır: paket\derle.bat
from pathlib import Path

KOK = Path(SPECPATH).parent
gizli = ["win32timezone", "pythoncom", "pywintypes", "win32com.client"]
veri = [(str(KOK / "paket" / "gorseller"), "gorseller")]

bot = Analysis([str(KOK / "paket" / "jarvis_giris.py")], pathex=[str(KOK)], hiddenimports=gizli, datas=veri,
               excludes=["pytest"])
sih = Analysis([str(KOK / "paket" / "kurulum_giris.py")], pathex=[str(KOK)], hiddenimports=gizli, datas=veri,
               excludes=["pytest"])

bot_exe = EXE(PYZ(bot.pure), bot.scripts, [], exclude_binaries=True, name="Jarvis", console=True,
              icon=None, version=None)
sih_exe = EXE(PYZ(sih.pure), sih.scripts, [], exclude_binaries=True, name="JarvisKurulum", console=False,
              icon=None, version=None)

COLLECT(bot_exe, bot.binaries, bot.datas, sih_exe, sih.binaries, sih.datas, name="Jarvis")
