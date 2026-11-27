# PyInstaller: tek klasörde Jarvis.exe (bot, konsollu) + JarvisKurulum.exe (sihirbaz, konsolsuz).
# Çalıştır: paket\derle.bat
from pathlib import Path

KOK = Path(SPECPATH).parent
gizli = ["win32timezone", "pythoncom", "pywintypes", "win32com.client"]
veri = [(str(KOK / "paket" / "gorseller"), "gorseller")]
IKON = str(KOK / "jarvis" / "kurulum" / "web" / "jarvis.ico")  # paket/ikon_uret.py

bot = Analysis([str(KOK / "paket" / "jarvis_giris.py")], pathex=[str(KOK)], hiddenimports=gizli, datas=veri,
               excludes=["pytest", "webview", "clr", "pythonnet", "segno"])
# Sihirbaz: pywebview (WebView2) arayüzü; WebView2 yoksa tkinter'e düşer (ikisi de pakette).
sih = Analysis([str(KOK / "paket" / "kurulum_giris.py")], pathex=[str(KOK)],
               hiddenimports=gizli + ["webview.platforms.edgechromium", "webview.platforms.winforms", "clr", "segno"],
               datas=veri + [(str(KOK / "jarvis" / "kurulum" / "web"), "jarvis/kurulum/web")],
               excludes=["pytest", "PyQt5", "PyQt6", "PySide2", "PySide6", "qtpy", "gi", "cefpython3",
                         "webview.platforms.qt", "webview.platforms.gtk", "webview.platforms.cef",
                         "webview.platforms.cocoa", "webview.platforms.android"])

bot_exe = EXE(PYZ(bot.pure), bot.scripts, [], exclude_binaries=True, name="Jarvis", console=True,
              icon=IKON, version=None)
sih_exe = EXE(PYZ(sih.pure), sih.scripts, [], exclude_binaries=True, name="JarvisKurulum", console=False,
              icon=IKON, version=None)

COLLECT(bot_exe, bot.binaries, bot.datas, sih_exe, sih.binaries, sih.datas, name="Jarvis")
