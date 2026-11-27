"""AutoCAD sayıcı (Windows, tam AutoCAD; COM ile).

Kurallar:
  - Asıl çizime dokunulmaz: geçici klasöre kopyalanır, kopya SALT OKUNUR açılır, hiçbir zaman kaydedilmez.
  - Sayı AutoCAD seçim kümesinden gelir (filtreli "tümünü seç"), tahmin yok.
  - Yalnız model alanı sayılır (yerleşimlerdeki/paftalardaki çizimler sayılmaz).
"""
from __future__ import annotations

import difflib
import fnmatch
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


def baglan():
    """Açık AutoCAD'e bağlan; yoksa başlat."""
    try:
        import win32com.client
    except ImportError as e:
        raise SayimHatasi("pywin32 kurulu değil: kur.bat dosyasını çalıştır.") from e
    try:
        return win32com.client.GetActiveObject("AutoCAD.Application")
    except Exception:
        pass
    try:
        return win32com.client.Dispatch("AutoCAD.Application")
    except Exception as e:
        raise SayimHatasi("AutoCAD bulunamadı. Bu bilgisayarda tam AutoCAD kurulu olmalı (AutoCAD LT desteklenmez).") from e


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
                _dene(lambda d=d: d.Close(False))
        except Exception:
            pass
    try:
        shutil.copy2(cizim, kopya)
    except OSError as e:
        raise SayimHatasi(f"Çizim kopyalanamadı ({e.strerror}). Dosya başka yerde açık ya da erişim yok olabilir.") from e
    _dene(lambda: setattr(acad, "Visible", True))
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

    try:
        _dene(lambda: secim.Highlight(True))
        _dene(lambda: acad.ZoomExtents())
    except Exception:
        pass  # görsel; sayıyı etkilemez

    ekran = None
    if ekran_al:
        ekran = _ekran_goruntusu()
    return Sonuc(toplam=len(nesneler), kirilim=kirilim, sure=time.time() - basla, ekran=ekran, cizim=cizim.name)


def _ekran_goruntusu() -> Path | None:
    try:
        from PIL import ImageGrab
        time.sleep(0.7)
        _KOPYA_KLASORU.mkdir(parents=True, exist_ok=True)
        yol = _KOPYA_KLASORU / "ekran.png"
        ImageGrab.grab(all_screens=False).save(yol)
        return yol
    except Exception:
        return None
