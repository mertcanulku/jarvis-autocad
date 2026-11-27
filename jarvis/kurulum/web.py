"""Görsel kurulum sihirbazı: pywebview (WebView2) içinde HTML arayüz, Python köprüsüyle mantik/sistem çağrılır.
WebView2 yoksa (eski Windows 10) ya da açılamazsa tkinter sihirbazına (arayuz.py) düşer.

Köprü kuralları:
- pywebview her JS çağrısını ayrı iş parçacığında çalıştırır; ağ işleri arayüzü dondurmaz.
- AutoCAD işi yine tek COM iş parçacığında (sistem.AcadIsci). Sonuçlar ve bota yazan kişiler
  `olaylar()` ile JS'e aktarılır (JS birkaç yüz ms'de bir yoklar).
- Ayarlara Python tarafında doğrulanan bot anahtarı yazılır.
"""
from __future__ import annotations

import base64
import os
import queue
import re
import sys
import threading
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .. import yollar
from ..ayarlar import (AD_EN_UZUN, VARSAYILAN_AD, AyarHatasi, asistan_adi_hatasi, asistan_adi_temizle,
                       yukle)
from . import mantik, sistem

BASLIK = "Jarvis kurulumu"
WEB = Path(__file__).resolve().parent / "web"
IKON = WEB / "jarvis.ico"  # pencere köşesi + görev çubuğu (paket/ikon_uret.py üretir)
TURLER = [("hepsi", None), ("blok", "INSERT"), ("yay", "ARC"), ("çoklu çizgi", "LWPOLYLINE"),
          ("daire", "CIRCLE"), ("çizgi", "LINE")]
# Sihirbazın açabileceği adresler: Telegram, uygulama mağazaları. Başka hiçbir şey açılmaz.
IZINLI_SITELER = frozenset({"t.me", "telegram.org", "desktop.telegram.org", "web.telegram.org",
                            "apps.apple.com", "play.google.com"})
_KULLANICI_ADI = re.compile(r"[A-Za-z][A-Za-z0-9_]{3,31}")
_WEBVIEW2 = r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"


def izinli_baglanti(url: str) -> bool:
    """Yalnız Telegram/mağaza https adresleri ve tg://resolve?domain=<kullanıcı adı> geçer."""
    url = str(url or "")
    if len(url) > 300 or any(c.isspace() or ord(c) < 32 or c in "\"'<>\\`" for c in url):
        return False
    try:
        u = urlsplit(url)
        port = u.port
    except ValueError:
        return False
    if u.username is not None or u.password is not None or port is not None:
        return False
    if u.scheme == "https":
        return u.hostname in IZINLI_SITELER and u.netloc == u.hostname
    if u.scheme == "tg":
        q = parse_qs(u.query, keep_blank_values=True)
        return (u.netloc == "resolve" and not u.path and not u.fragment and list(q) == ["domain"]
                and len(q["domain"]) == 1 and bool(_KULLANICI_ADI.fullmatch(q["domain"][0])))
    return False


def telegram_masaustu_var() -> bool:
    """Telegram Desktop kuruluysa tg:// bağlantılarını o açar (kayıt defterinde tg protokolü)."""
    try:
        import winreg
    except ImportError:
        return False
    for kok, yol in ((winreg.HKEY_CURRENT_USER, r"Software\Classes	g\shell\open\command"),
                     (winreg.HKEY_CLASSES_ROOT, r"tg\shell\open\command")):
        try:
            with winreg.OpenKey(kok, yol) as k:
                if str(winreg.QueryValueEx(k, "")[0]).strip():
                    return True
        except OSError:
            continue
    return False


def qr_svg(url: str) -> str:
    """Telefondan okutulacak QR kodu (SVG). Yalnız izinli https adresleri için üretilir."""
    if not url.startswith("https://") or not izinli_baglanti(url):
        return ""
    try:
        import segno
        return segno.make(url, error="m").svg_inline(scale=1, border=2, dark="#0f172a", light="#ffffff",
                                                    omitsize=True)
    except Exception:
        return ""


def _cizimler(klasor: str) -> list[str]:
    try:
        k = Path((klasor or "").strip())
        return sorted(p.name for p in k.iterdir() if p.suffix.lower() in (".dwg", ".dxf") and p.is_file())
    except OSError:
        return []


class Api:
    """JS'in `window.pywebview.api` ile çağırdığı yöntemler. `_` ile başlayanlar JS'e açılmaz."""

    def __init__(self):
        self._pencere = None
        self._acad: sistem.AcadIsci | None = None
        self._dinleyici: sistem.KisiDinleyici | None = None
        self._kilit = threading.Lock()
        self._token = ""
        self._bot_adi = ""
        self._selamlanan: set[int] = set()
        self._katmanlar: list[str] = []

    # ---------- açılış ----------
    def baslangic(self) -> dict:
        try:
            durum, urun = sistem.autocad_durumu()
        except Exception:
            durum, urun = "yok", ""
        veri = {
            "bilgilendirme": mantik.BILGILENDIRME,
            "autocad": {"durum": durum, "urun": urun},
            "nesneler": [{"ad": ad, "etiket": e[0]} for ad, e in mantik.NESNELER.items()],
            "turler": [[ad, kod] for ad, kod in TURLER],
            "gelistirme": yollar.jarvis_exe() is None,
            "ayar_yolu": str(yollar.ayar_yolu().resolve()),
            "gorseller": self._gorseller(),
            "telegram_masaustu": telegram_masaustu_var(),
            "varsayilan_ad": VARSAYILAN_AD,
            "ad_en_uzun": AD_EN_UZUN,
            "eski": {"asistan_adi": VARSAYILAN_AD, "token": "", "kisiler": [], "klasor": "", "varsayilan": "", "secimler": {}},
        }
        try:
            a = yukle(yollar.ayar_yolu(), kontrol_et=False)
        except AyarHatasi:
            return veri
        eski = veri["eski"]
        eski["asistan_adi"] = a.asistan_adi
        eski["token"] = a.bot_token or ""
        eski["kisiler"] = [{"id": int(k), "ad": str(k)} for k in a.izinli_kullanicilar]
        if str(a.cizim_klasoru) not in (".", ""):
            eski["klasor"] = str(a.cizim_klasoru)
        eski["varsayilan"] = a.varsayilan_cizim or ""
        for ad, k in a.kisayollar.items():
            if ad in mantik.NESNELER and k.katman:
                eski["secimler"][ad] = {"katman": k.katman.replace("[[]", "[").replace("[]]", "]"), "tur": k.tur}
        return veri

    @staticmethod
    def _gorseller() -> list[str]:
        sonuc = []
        for yol in sorted(yollar.gorsel_klasoru().glob("botfather_*.png"))[:4]:
            try:
                sonuc.append("data:image/png;base64," + base64.b64encode(yol.read_bytes()).decode("ascii"))
            except OSError:
                pass
        return sonuc

    # ---------- asistanın adı ----------
    @staticmethod
    def ad_kontrol(ad: str) -> dict:
        temiz = asistan_adi_temizle(ad)
        hata = asistan_adi_hatasi(temiz)
        return {"ok": hata is None, "ad": temiz, "hata": hata or ""}

    # ---------- bot ----------
    def dogrula(self, token: str) -> dict:
        t = (token or "").strip()
        if not mantik.token_bicimi_dogru(t):
            return {"ok": False, "hata": "Anahtar 123456789:AAH... biçiminde olmalı. BotFather'ın verdiği "
                                         "satırın tamamını kopyaladığından emin ol."}
        try:
            ben = sistem.bot_dogrula(t)
        except Exception as e:
            self._token = ""
            return {"ok": False, "hata": str(e)}
        self._token, self._bot_adi = t, ben.get("username", "")
        return {"ok": True, "bot_adi": self._bot_adi, "ad": ben.get("first_name", "")}

    # ---------- kişiler ----------
    def dinle_baslat(self) -> bool:
        with self._kilit:
            self._dinlemeyi_durdur()
            if not self._token:
                return False
            self._dinleyici = sistem.KisiDinleyici(self._token)
            self._dinleyici.baslat()
        return True

    def dinle_durdur(self) -> bool:
        with self._kilit:
            self._dinlemeyi_durdur()
        return True

    def _dinlemeyi_durdur(self):
        if self._dinleyici:
            self._dinleyici.durdur()
            self._dinleyici = None

    def _selamla(self, kisi: int):
        if kisi in self._selamlanan:
            return
        self._selamlanan.add(kisi)
        token = self._token

        def gonder():
            from ..telegram import Telegram  # ayrı oturum: dinleyicinin bağlantısıyla çakışmasın
            try:
                Telegram(token).gonder(kisi, "👋 Seni tanıdım. Kurulum bitince sayım için buraya yazacaksın.")
            except Exception:
                pass
        threading.Thread(target=gonder, daemon=True).start()

    # ---------- olaylar ----------
    def olaylar(self) -> list[dict]:
        """Arka plandan gelenler: bota yazan kişi, dinleme uyarısı, AutoCAD sonucu."""
        cikti: list[dict] = []
        d = self._dinleyici
        if d:
            try:
                while True:
                    kimden = d.kuyruk.get_nowait()
                    if isinstance(kimden, str):
                        cikti.append({"tur": "uyari", "metin": kimden})
                    else:
                        k = int(kimden["id"])
                        cikti.append({"tur": "kisi", "id": k, "ad": mantik.kisi_adi(kimden)})
                        self._selamla(k)
            except queue.Empty:
                pass
        a = self._acad
        if a:
            try:
                while True:
                    cikti.append(self._acad_olayi(*a.sonuclar.get_nowait()))
            except queue.Empty:
                pass
        return [o for o in cikti if o]

    def _acad_olayi(self, etiket: str, s) -> dict | None:
        if etiket == "ac":
            if isinstance(s, Exception):
                return {"tur": "katmanlar", "ok": False, "hata": str(s) or s.__class__.__name__}
            self._katmanlar = list(s)
            tahmin = {ad: mantik.katman_tahmin(self._katmanlar, ad) for ad in mantik.NESNELER}
            return {"tur": "katmanlar", "ok": True, "katmanlar": self._katmanlar, "tahmin": tahmin}
        if etiket.startswith("tur:"):
            ad, katman = etiket[4:].split("|", 1)
            if isinstance(s, Exception):
                return {"tur": "turler", "ad": ad, "katman": katman, "ok": False, "hata": str(s)}
            return {"tur": "turler", "ad": ad, "katman": katman, "ok": True, "turler": s,
                    "ozet": mantik.tur_ozeti(s), "oneri": mantik.tur_oner(ad, s)}
        return None

    # ---------- klasör ----------
    def klasor_sec(self, baslangic: str = "") -> str:
        import webview
        tur = getattr(getattr(webview, "FileDialog", None), "FOLDER", None) or webview.FOLDER_DIALOG
        dizin = baslangic if baslangic and Path(baslangic).is_dir() else ""
        sec = self._pencere.create_file_dialog(tur, directory=dizin) if self._pencere else None
        if not sec:
            return ""
        return str(Path(sec[0] if isinstance(sec, (list, tuple)) else sec))

    def klasor_bilgi(self, yol: str) -> dict:
        yol = (yol or "").strip()
        var = bool(yol) and Path(yol).is_dir()
        return {"var": var, "cizimler": _cizimler(yol) if var else []}

    # ---------- AutoCAD ----------
    def katman_oku(self, klasor: str, cizim: str) -> bool:
        if not cizim:
            return False
        if not self._acad:
            self._acad = sistem.AcadIsci()
        self._acad.is_ver("ac", sistem.AcadIsci.ac, Path((klasor or "").strip()) / cizim)
        return True

    def tur_oku(self, ad: str, katman: str) -> bool:
        if not self._acad or ad not in mantik.NESNELER or katman not in self._katmanlar:
            return False
        self._acad.is_ver(f"tur:{ad}|{katman}", sistem.AcadIsci.turler, katman)
        return True

    # ---------- bağlantı ----------
    def bagla_ac(self, url: str) -> bool:
        if not izinli_baglanti(url):
            return False
        webbrowser.open(url)
        return True

    def qr(self, url: str) -> str:
        return qr_svg(url)

    # ---------- bitir ----------
    def bitir(self, veri: dict) -> dict:
        """veri: asistan_adi, kisiler [id], klasor, varsayilan, secimler {ad: [katman, tur]|None}, baslangic,
        simdi_baslat."""
        kontrol = self.ad_kontrol(veri.get("asistan_adi") or VARSAYILAN_AD)
        if not kontrol["ok"]:
            return {"ok": False, "hata": "Asistanın adı: " + kontrol["hata"]}
        asistan = kontrol["ad"]
        if not self._token:
            return {"ok": False, "hata": "Bot anahtarı doğrulanmamış. Telegram botu adımına dönüp \"Doğrula\"ya bas."}
        kisiler = [int(k) for k in veri.get("kisiler") or []]
        if not kisiler:
            return {"ok": False, "hata": "En az bir kişi seçili olmalı."}
        klasor = str(veri.get("klasor") or "").strip()
        varsayilan = veri.get("varsayilan") or ""
        secimler = {}
        for ad in mantik.NESNELER:
            s = (veri.get("secimler") or {}).get(ad)
            katman = str(s[0]).strip() if s else ""
            secimler[ad] = (katman, s[1] or None) if katman else None
        metin = mantik.ayar_metni(self._token, kisiler, klasor,
                                  varsayilan if varsayilan in _cizimler(klasor) else None, secimler, asistan)
        try:
            mantik.yaz(yollar.ayar_yolu(), metin)
        except OSError as e:
            return {"ok": False, "hata": f"Ayarlar kaydedilemedi: {e}"}

        uyarilar = []
        exe = yollar.jarvis_exe()
        baslangic = bool(veri.get("baslangic"))
        try:
            if exe and baslangic:
                sistem.baslangica_ekle(exe)
            elif not baslangic:
                sistem.baslangictan_kaldir()
        except Exception as e:
            uyarilar.append(f"Başlangıç kısayolu oluşturulamadı: {e}")

        ornek = next((f"{mantik.NESNELER[a][0]}ları say".replace("pencereları", "pencereleri")
                      for a, s in secimler.items() if s), "/cizimler")
        uyarilar += sistem.deneme_mesaji(self._token, kisiler, ornek, asistan)

        if veri.get("simdi_baslat"):
            if exe:
                try:
                    sistem.botu_yeniden_baslat(exe)
                except Exception as e:
                    uyarilar.append(f"Jarvis başlatılamadı: {e}")
            else:
                uyarilar.append("Geliştirme modu: botu jarvis.bat ile başlat.")
        return {"ok": True, "uyarilar": uyarilar, "ornek": ornek, "ad": asistan}

    # ---------- kapanış ----------
    def kapat(self) -> bool:
        self._temizle()
        if self._pencere:
            self._pencere.destroy()
        return True

    def _temizle(self, *_):
        with self._kilit:
            self._dinlemeyi_durdur()
        if self._acad:
            self._acad.bitir()
            self._acad = None


def webview2_var() -> bool:
    """WebView2 çalışma zamanı kurulu mu (Windows 11 ve güncel Windows 10'da hazır gelir)."""
    try:
        import winreg
    except ImportError:
        return False
    for kok, yol in ((winreg.HKEY_LOCAL_MACHINE, _WEBVIEW2.replace("SOFTWARE\\", "SOFTWARE\\WOW6432Node\\", 1)),
                     (winreg.HKEY_LOCAL_MACHINE, _WEBVIEW2), (winreg.HKEY_CURRENT_USER, _WEBVIEW2)):
        try:
            with winreg.OpenKey(kok, yol) as k:
                surum = str(winreg.QueryValueEx(k, "pv")[0])
            if surum and surum != "0.0.0.0":
                return True
        except OSError:
            continue
    return False


def _klasik() -> int:
    from .arayuz import main as tk_main
    return tk_main()


def main() -> int:
    if os.environ.get("JARVIS_KLASIK") or not webview2_var():
        return _klasik()
    try:
        import webview
    except Exception:
        return _klasik()
    api = Api()
    sistem.pencere_kimligi()
    try:
        pencere = webview.create_window(BASLIK, str(WEB / "index.html"), js_api=api, width=1120, height=780,
                                        min_size=(1000, 700), background_color="#0b1020")
        api._pencere = pencere
        pencere.events.closed += api._temizle
        depo = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Jarvis" / "webview"
        webview.start(gui="edgechromium", debug=bool(os.environ.get("JARVIS_DEBUG")), storage_path=str(depo),
                      icon=str(IKON) if IKON.is_file() else None)
    except Exception:
        api._temizle()
        return _klasik()
    return 0


if __name__ == "__main__":
    sys.exit(main())
