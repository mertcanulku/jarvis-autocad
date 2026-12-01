"""Sihirbazın Windows'a, AutoCAD'e ve Telegram'a dokunan kısmı."""
from __future__ import annotations

import queue
import subprocess
import sys
import threading
from pathlib import Path

import requests

from ..telegram import Telegram, TelegramHatasi
from . import mantik

_MUTEX = "Local\\JarvisAcikBot"


# ---------- AutoCAD kontrolü ----------

def autocad_durumu() -> tuple[str, str]:
    """('var'|'lt'|'yok', ürün adı). Kayıt defterine bakar, AutoCAD'i başlatmaz."""
    import winreg

    def anahtar_var(kok, yol):
        try:
            winreg.CloseKey(winreg.OpenKey(kok, yol))
            return True
        except OSError:
            return False

    def urun_adi(kok_yol):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, kok_yol) as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    surum = winreg.EnumKey(k, i)
                    with winreg.OpenKey(k, surum) as sk:
                        for j in range(winreg.QueryInfoKey(sk)[0]):
                            with winreg.OpenKey(sk, winreg.EnumKey(sk, j)) as urun:
                                try:
                                    return str(winreg.QueryValueEx(urun, "ProductName")[0])
                                except OSError:
                                    pass
        except OSError:
            pass
        return ""

    from .. import autocad
    if acadlar := autocad.kurulu_acadlar():  # 2023 öncesi sürümler genel 'AutoCAD.Application' kaydı olmadan da görülür
        return "var", acadlar[0][1]
    if anahtar_var(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Autodesk\AutoCAD LT"):
        return "lt", urun_adi(r"SOFTWARE\Autodesk\AutoCAD LT") or "AutoCAD LT"
    return "yok", ""


# ---------- Telegram ----------

def _hata_metni(e: Exception) -> str:
    m = str(e)
    if isinstance(e, requests.RequestException):
        return "İnternete ulaşamadım. Bağlantını kontrol edip tekrar dene."
    if "Unauthorized" in m or "Not Found" in m:
        return "Telegram bu anahtarı tanımadı. BotFather'dan kopyalarken eksik/fazla karakter kalmış olabilir."
    if "Conflict" in m:
        return ("Bu bot şu an başka bir yerde çalışıyor (Jarvis açık olabilir). "
                "Görev çubuğundaki Jarvis penceresini kapatıp tekrar dene.")
    return f"Telegram hatası: {m}"


def bot_dogrula(token: str) -> dict:
    """getMe; hata varsa anlaşılır Türkçe mesajla ValueError."""
    try:
        return Telegram(token.strip()).ben()
    except (TelegramHatasi, requests.RequestException) as e:
        raise ValueError(_hata_metni(e)) from e


class KisiDinleyici:
    """Bota yazan kişileri arka planda yakalar. Gelenler `kuyruk`a (kimden sözlüğü ya da hata metni) düşer."""

    def __init__(self, token: str):
        self.tg = Telegram(token.strip())
        self.kuyruk: queue.Queue = queue.Queue()
        self._dur = threading.Event()
        self._is = threading.Thread(target=self._calis, daemon=True)

    def baslat(self):
        self._is.start()

    def _calis(self):
        try:
            self.tg.webhook_kaldir()
        except Exception:
            pass
        while not self._dur.is_set():
            try:
                for m in self.tg.mesajlar(bekle=5):
                    if m.get("from") and not m["from"].get("is_bot"):
                        self.kuyruk.put(m["from"])
            except Exception as e:
                self.kuyruk.put(_hata_metni(e))
                self._dur.wait(5)
        try:
            self.tg.onayla()  # "merhaba" mesajları bot başlayınca yeniden cevaplanmasın
        except Exception:
            pass

    def durdur(self):
        self._dur.set()


def deneme_mesaji(token: str, kullanicilar: list[int], ornek: str, ad: str = "Jarvis") -> list[str]:
    """Her kişiye kurulum bitti mesajı. Dönen: gönderilemeyenler için hata metinleri."""
    tg = Telegram(token.strip())
    hatalar = []
    for k in kullanicilar:
        try:
            tg.gonder(k, f"✅ {ad} kuruldu. Denemek için bana \"{ornek}\" yaz.\n/yardim ile tüm komutları görürsün.")
        except Exception as e:
            hatalar.append(f"{k}: {_hata_metni(e)}")
    return hatalar


# ---------- AutoCAD katman okuma (tek COM iş parçacığı) ----------

class AcadIsci:
    """AutoCAD COM nesneleri iş parçacıkları arasında taşınamaz: tüm AutoCAD işi tek iş parçacığında yapılır.
    is_ver(fonk, *arg) -> sonuçlar `sonuclar` kuyruğuna (etiket, sonuç|Exception) olarak düşer."""

    def __init__(self):
        self.sonuclar: queue.Queue = queue.Queue()
        self._isler: queue.Queue = queue.Queue()
        self._acad = self._belge = None
        threading.Thread(target=self._dongu, daemon=True).start()

    def is_ver(self, etiket: str, fonk, *arg):
        self._isler.put((etiket, fonk, arg))

    def _dongu(self):
        import pythoncom
        pythoncom.CoInitialize()
        while True:
            etiket, fonk, arg = self._isler.get()
            if fonk is None:
                break
            try:
                self.sonuclar.put((etiket, fonk(self, *arg)))
            except Exception as e:
                self.sonuclar.put((etiket, e))
        pythoncom.CoUninitialize()

    # aşağıdakiler yalnız COM iş parçacığında çalışır (is_ver ile)
    def ac(self, cizim: Path) -> list[str]:
        from .. import autocad as a
        self.kapat()
        self._acad = self._acad or a.baglan()
        self._belge = a._kopyala_ac(self._acad, Path(cizim))
        adlar = [str(k.Name) for k in a._dene(lambda: a._ogeler(self._belge.Layers))]
        return sorted(adlar, key=lambda s: mantik.sadele(s))

    def turler(self, katman: str) -> dict[str, int]:
        from .. import autocad as a
        secim = a._yeni_secim(self._belge)
        sifir = a._dizi("sayi", [0.0, 0.0, 0.0])
        a._dene(lambda: secim.Select(a._TUM, sifir, sifir, a._dizi("kisa", [410, 8]),
                                     a._dizi("deger", ["Model", a._wc_kacir(katman)])))
        sayim: dict[str, int] = {}
        for n in a._ogeler(secim):
            t = a._tur_adi(n)
            sayim[t] = sayim.get(t, 0) + 1
        return sayim

    def kapat(self, *_):
        if self._belge is not None:
            try:
                self._belge.Close(False)  # kopya; asla kaydedilmez
            except Exception:
                pass
            self._belge = None

    def bitir(self):
        self.is_ver("kapat", AcadIsci.kapat)
        self._isler.put(("", None, ()))


# ---------- Windows ----------

UYGULAMA_KIMLIGI = "MertBuilds.Jarvis.Kurulum"


def pencere_kimligi() -> None:
    """Görev çubuğu sihirbazı python.exe'nin altına toplamasın, kendi (Jarvis) ikonuyla göstersin."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(UYGULAMA_KIMLIGI)
    except Exception:
        pass


def baslangica_ekle(exe: Path) -> Path:
    """Başlangıç klasörüne simge durumunda açılan Jarvis kısayolu."""
    import win32com.client

    from ..yollar import baslangic_kisayolu
    lnk = baslangic_kisayolu()
    lnk.parent.mkdir(parents=True, exist_ok=True)
    k = win32com.client.Dispatch("WScript.Shell").CreateShortcut(str(lnk))
    k.TargetPath = str(exe)
    k.WorkingDirectory = str(exe.parent)
    k.WindowStyle = 7  # simge durumunda
    k.Description = "Jarvis: Telegram'dan AutoCAD sayımı"
    k.Save()
    return lnk


def baslangictan_kaldir() -> None:
    from ..yollar import baslangic_kisayolu
    baslangic_kisayolu().unlink(missing_ok=True)


def bot_calisiyor_mu() -> bool:
    import win32api
    import win32event
    try:
        h = win32event.OpenMutex(win32event.SYNCHRONIZE, False, _MUTEX)
    except Exception:
        return False
    win32api.CloseHandle(h)
    return True


def tek_kopya_kilidi():
    """Jarvis.exe açılışında: ikinci kopya aynı botu dinlerse Telegram ikisini de keser. None: zaten çalışıyor."""
    import win32api
    import win32event
    import winerror
    h = win32event.CreateMutex(None, False, _MUTEX)
    if win32api.GetLastError() == winerror.ERROR_ALREADY_EXISTS:
        return None
    return h


def botu_yeniden_baslat(exe: Path) -> None:
    if bot_calisiyor_mu():
        subprocess.run(["taskkill", "/IM", exe.name, "/F"], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    subprocess.Popen([str(exe)], cwd=str(exe.parent), creationflags=subprocess.CREATE_NEW_CONSOLE)
