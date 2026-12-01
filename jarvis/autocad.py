"""AutoCAD sayıcı (Windows, tam AutoCAD; COM ile).

Kurallar:
  - Asıl çizime dokunulmaz: geçici klasöre kopyalanır, kopya SALT OKUNUR açılır, hiçbir zaman kaydedilmez.
  - Sayı AutoCAD seçim kümesinden gelir (filtreli "tümünü seç"), tahmin yok.
  - Yalnız model alanı sayılır (yerleşimlerdeki/paftalardaki çizimler sayılmaz).
"""
from __future__ import annotations

import difflib
import fnmatch
import re
import shutil
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from .komut import Istek, sadele

_KOPYA_KLASORU = Path(tempfile.gettempdir()) / "jarvis_acik"
_SECIM_ADI = "JARVIS"
_TUM = 5  # acSelectionSetAll
_MESGUL = {-2147418111, -2147417846}  # RPC_E_CALL_REJECTED, RPC_E_SERVERCALL_RETRYLATER
_TUR_ADI = {"BlockReference": "INSERT", "Polyline": "LWPOLYLINE", "2dPolyline": "POLYLINE",
            "MText": "MTEXT", "Text": "TEXT", "Hatch": "HATCH", "Circle": "CIRCLE",
            "Arc": "ARC", "Line": "LINE", "Ellipse": "ELLIPSE", "Spline": "SPLINE"}
_WC_OZEL = set("#@.*?~[]-,`")


class SayimHatasi(Exception):
    pass


@dataclass
class Sonuc:
    toplam: int
    kirilim: dict[str, int] = field(default_factory=dict)
    sure: float = 0.0
    ekran: Path | None = None
    cizim: str = ""


# ---------- COM yardımcıları ----------

def _dene(is_, kez: int = 50, bekle: float = 0.3):
    """AutoCAD meşgulken (komut çalışıyor, iletişim kutusu açık) gelen 'çağrı reddedildi' hatasında tekrar dene."""
    for i in range(kez):
        try:
            return is_()
        except Exception as e:  # pywintypes.com_error
            hr = getattr(e, "hresult", None) or (e.args[0] if e.args and isinstance(e.args[0], int) else None)
            if hr not in _MESGUL or i == kez - 1:
                raise
            time.sleep(bekle)


def _bekle(acad, zaman_asimi: float = 120.0):
    son = time.time() + zaman_asimi
    while time.time() < son:
        try:
            if acad.GetAcadState().IsQuiescent:
                return
        except Exception:
            pass
        time.sleep(0.2)


_PROGID = "AutoCAD.Application"


def kurulu_acadlar() -> list[tuple[str, str]]:
    """Bu bilgisayardaki tam AutoCAD'ler, en yeni önce: [(ProgID, ürün adı)]. Kayıt defterine bakar, AutoCAD'i başlatmaz.

    Genel 'AutoCAD.Application' kaydı 2023 öncesi kurulumlarda eksik olabiliyor ya da kaldırılmış başka bir sürümü
    gösterebiliyor. Bu yüzden her sürüm HKLM\\SOFTWARE\\Autodesk\\AutoCAD\\R<ana>.<ara> altından bulunur ve kendi
    ProgID'siyle (AutoCAD.Application.23.1 ya da .23) eşlenir. Genel kayıt çalışıyorsa listenin sonuna o da eklenir."""
    try:
        import winreg
    except ImportError:
        return []

    def deger(kok, yol, ad=""):
        try:
            with winreg.OpenKey(kok, yol) as k:
                return str(winreg.QueryValueEx(k, ad)[0])
        except OSError:
            return ""

    def alt_anahtarlar(yol):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, yol) as k:
                return [winreg.EnumKey(k, i) for i in range(winreg.QueryInfoKey(k)[0])]
        except OSError:
            return []

    def calisir(progid):  # kayıtlı ve gösterdiği acad.exe diskte (kaldırılmış sürümün artığı değil)
        clsid = deger(winreg.HKEY_CLASSES_ROOT, progid + r"\CLSID")
        if not clsid:
            return False
        sunucu = deger(winreg.HKEY_CLASSES_ROOT, rf"CLSID\{clsid}\LocalServer32")
        m = re.match(r'\s*"?([^"]+?\.exe)', sunucu, re.I)
        return Path(m[1]).exists() if m else not sunucu

    kok = r"SOFTWARE\Autodesk\AutoCAD"
    bulunan = []
    for r in alt_anahtarlar(kok):
        m = re.fullmatch(r"R(\d+)\.(\d+)", r)
        if not m:
            continue
        progid = next((p for p in (f"{_PROGID}.{m[1]}.{m[2]}", f"{_PROGID}.{m[1]}") if calisir(p)), None)
        if progid:
            ad = next((n for u in alt_anahtarlar(rf"{kok}\{r}")
                       if (n := deger(winreg.HKEY_LOCAL_MACHINE, rf"{kok}\{r}\{u}", "ProductName"))), "")
            bulunan.append(((int(m[1]), int(m[2])), progid, ad or f"AutoCAD ({r})"))
    sonuc = [(p, ad) for _, p, ad in sorted(bulunan, reverse=True)]
    if calisir(_PROGID):
        sonuc.append((_PROGID, sonuc[0][1] if sonuc else "AutoCAD"))
    return sonuc


def baglan():
    """Açık AutoCAD'e bağlan; yoksa başlat. Önce genel kayıt, sonra kurulu sürümlerin kendi kayıtları denenir."""
    try:
        import win32com.client
    except ImportError as e:
        raise SayimHatasi("pywin32 kurulu değil: kur.bat dosyasını çalıştır.") from e
    progidler = [_PROGID] + [p for p, _ in kurulu_acadlar() if p != _PROGID]
    for p in progidler:
        try:
            return win32com.client.GetActiveObject(p)
        except Exception:
            pass
    hata = None
    for p in progidler:
        try:
            return win32com.client.Dispatch(p)
        except Exception as e:
            hata = e
    raise SayimHatasi("AutoCAD bulunamadı. Bu bilgisayarda tam AutoCAD kurulu olmalı (AutoCAD LT desteklenmez).") from hata


def _dizi(tur: str, degerler):
    try:
        import pythoncom
        import win32com.client
    except ImportError:
        return list(degerler)
    vt = {"kisa": pythoncom.VT_I2, "deger": pythoncom.VT_VARIANT, "sayi": pythoncom.VT_R8,
          "nesne": pythoncom.VT_DISPATCH}[tur]
    return win32com.client.VARIANT(pythoncom.VT_ARRAY | vt, list(degerler))


def _ogeler(koleksiyon):
    return [koleksiyon.Item(i) for i in range(koleksiyon.Count)]


# ---------- ad eşleştirme ----------

def _wc_kacir(ad: str) -> str:
    return "".join("`" + c if c in _WC_OZEL else c for c in ad)


def katman_eslestir(desen: str, adlar: list[str]) -> list[str]:
    """Kullanıcının yazdığı katmanı (joker olabilir) çizimdeki gerçek adlarla, Türkçe harf farkı gözetmeden eşleştir."""
    d = sadele(desen)
    return [a for a in adlar if fnmatch.fnmatchcase(sadele(a), d)]


def _benzerler(desen: str, adlar: list[str], n: int = 5) -> list[str]:
    sade = {sadele(a): a for a in adlar}
    kok = sadele(desen).strip("*?")
    yakin = difflib.get_close_matches(sadele(desen), list(sade), n=n, cutoff=0.5)
    icerir = [s for s in sade if kok and (kok[:4] in s)]
    return list(dict.fromkeys(sade[s] for s in yakin + icerir))[:n]


def _tur_adi(nesne) -> str:
    ad = str(nesne.ObjectName)
    ad = ad[4:] if ad.startswith("AcDb") else ad
    return _TUR_ADI.get(ad, ad.upper())


# ---------- sayım ----------

def _kopyala_ac(acad, cizim: Path):
    _KOPYA_KLASORU.mkdir(parents=True, exist_ok=True)
    kopya = _KOPYA_KLASORU / cizim.name
    for d in _dene(lambda: _ogeler(acad.Documents)):
        try:
            if Path(str(d.FullName)).resolve() == kopya.resolve():
                _dene(lambda d=d: d.Close(False))  # önceki sayımın kopyası: kaydetmeden kapat
                _bekle(acad)
        except Exception:
            pass
    try:
        shutil.copy2(cizim, kopya)
    except OSError as e:
        raise SayimHatasi(f"Çizim kopyalanamadı ({e.strerror}). Dosya başka yerde açık ya da erişim yok olabilir.") from e
    for _ in range(20):  # pencereyi göster; meşgulken pywin32 AttributeError verir, sayım için şart değil
        try:
            if not acad.Visible:
                acad.Visible = True
            break
        except Exception:
            time.sleep(0.3)
    _bekle(acad)
    belge = _dene(lambda: acad.Documents.Open(str(kopya), True))
    _bekle(acad)
    return belge


def _yeni_secim(belge):
    try:
        _dene(lambda: belge.SelectionSets.Item(_SECIM_ADI)).Delete()
    except Exception:
        pass
    return _dene(lambda: belge.SelectionSets.Add(_SECIM_ADI))


def say(cizim: Path | str, istek: Istek, acad=None, ekran_al: bool = True) -> Sonuc:
    cizim = Path(cizim)
    basla = time.time()
    if not cizim.is_file():
        raise SayimHatasi(f"Çizim bulunamadı: {cizim}")
    if not (istek.katman or istek.blok or istek.tur):
        raise SayimHatasi("Neyi sayacağımı anlamadım: katman, blok ya da nesne türü söyle.")

    acad = acad or baglan()
    belge = _kopyala_ac(acad, cizim)

    kodlar, degerler = [410], ["Model"]
    if istek.katman:
        katmanlar = [str(k.Name) for k in _dene(lambda: _ogeler(belge.Layers))]
        bulunan = katman_eslestir(istek.katman, katmanlar)
        if not bulunan:
            oneri = _benzerler(istek.katman, katmanlar)
            ek = f" Benzer katmanlar: {', '.join(oneri)}" if oneri else ""
            raise SayimHatasi(f"'{istek.katman}' katmanı bu çizimde yok.{ek}")
        kodlar.append(8)
        degerler.append(",".join(_wc_kacir(k) for k in bulunan))
    tur = "INSERT" if istek.blok else istek.tur
    if tur:
        kodlar.append(0)
        degerler.append(tur.upper())

    secim = _yeni_secim(belge)
    sifir = _dizi("sayi", [0.0, 0.0, 0.0])
    _dene(lambda: secim.Select(_TUM, sifir, sifir, _dizi("kisa", kodlar), _dizi("deger", degerler)))
    nesneler = _ogeler(secim)

    if istek.blok:
        desen = sadele(istek.blok)
        nesneler = [n for n in nesneler
                    if fnmatch.fnmatchcase(sadele(str(getattr(n, "EffectiveName", "") or n.Name)), desen)]
        if not nesneler:
            raise SayimHatasi(f"'{istek.blok}' adında blok bu çizimde yok.")
        secim = _yeni_secim(belge)
        _dene(lambda: secim.AddItems(_dizi("nesne", nesneler)))
        kirilim_anahtar = lambda n: str(getattr(n, "EffectiveName", "") or n.Name)
    else:
        kirilim_anahtar = _tur_adi

    kirilim: dict[str, int] = {}
    for n in nesneler:
        k = kirilim_anahtar(n)
        kirilim[k] = kirilim.get(k, 0) + 1

    ekran = None
    if ekran_al:
        ekran = _ekran_goruntusu(acad, belge, nesneler)
    return Sonuc(toplam=len(nesneler), kirilim=kirilim, sure=time.time() - basla, ekran=ekran, cizim=cizim.name)


_VURGU_SINIRI = 3000


def _vurgula(acad, belge, nesneler) -> None:
    """Görsel: tüm çizime yakınlaş ve sayılanları AutoCAD'de seçili göster (mavi tutamaçlar).
    Sayıyı etkilemez; komut satırına yalnız nesne kimlikleri (handle) gider."""
    tutamaclar = [str(_dene(lambda n=n: n.Handle)) for n in nesneler[:_VURGU_SINIRI]]
    _dene(lambda: belge.SendCommand("_.ZOOM _E "))
    _bekle(acad)
    _dene(lambda: belge.SendCommand("(setq jarvis:ss (ssadd)) "))
    for i in range(0, len(tutamaclar), 100):
        liste = " ".join(f'"{h}"' for h in tutamaclar[i:i + 100])
        _dene(lambda l=liste: belge.SendCommand(f"(foreach h (list {l}) (ssadd (handent h) jarvis:ss)) "))
        _bekle(acad)
    _dene(lambda: belge.SendCommand("(sssetfirst nil jarvis:ss) (princ) "))
    _bekle(acad)


def _one_getir(hwnd) -> bool:
    import win32api
    import win32con
    import win32gui

    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    for _ in range(5):
        win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)  # Alt: Windows'un öne getirme kilidini aşar
        win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
        try:
            win32gui.SetForegroundWindow(hwnd)
        except Exception:
            pass
        time.sleep(0.4)
        if win32gui.GetForegroundWindow() == hwnd:
            win32api.keybd_event(win32con.VK_ESCAPE, 0, 0, 0)  # Alt'ın açtığı şerit kısayol harflerini kapat
            win32api.keybd_event(win32con.VK_ESCAPE, 0, win32con.KEYEVENTF_KEYUP, 0)
            return True
    return False


def _ekran_goruntusu(acad, belge, nesneler) -> Path | None:
    """Yalnız AutoCAD penceresinin görüntüsü. AutoCAD öne gelemezse None: üstteki başka pencere
    (e-posta, mesaj, muhasebe...) yanlışlıkla Telegram'a gitmesin."""
    try:
        import win32gui
        from PIL import ImageGrab

        hwnd = int(_dene(lambda: acad.HWND))
        if not _one_getir(hwnd):
            return None
        time.sleep(0.3)
        try:
            _vurgula(acad, belge, nesneler)
        except Exception:
            pass
        time.sleep(0.8)
        if win32gui.GetForegroundWindow() != hwnd:
            return None
        _KOPYA_KLASORU.mkdir(parents=True, exist_ok=True)
        yol = _KOPYA_KLASORU / "ekran.png"
        ImageGrab.grab(bbox=win32gui.GetWindowRect(hwnd), all_screens=True).save(yol)
        return yol
    except Exception:
        return None
