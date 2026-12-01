"""AutoCAD algılama: sihirbaz 2023 öncesi sürümleri de görmeli (kayıt defteri sahte, AutoCAD gerekmez)."""
import sys
import types

import pytest

from jarvis import autocad
from jarvis.kurulum import sistem


class _Anahtar:
    def __init__(self, yol):
        self.yol = yol

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


def _sahte_winreg(degerler: dict[str, dict[str, str]]):
    """degerler: {"HKLM\\SOFTWARE\\...": {"ProductName": "...", "": "varsayılan"}}; ara anahtarlar kendiliğinden var sayılır."""
    tum = set()
    for yol in degerler:
        parca = yol.split("\\")
        for i in range(1, len(parca) + 1):
            tum.add("\\".join(parca[:i]).lower())
    w = types.ModuleType("winreg")
    w.HKEY_CLASSES_ROOT, w.HKEY_LOCAL_MACHINE = "HKCR", "HKLM"

    def tam(kok, yol):
        return (kok.yol if isinstance(kok, _Anahtar) else kok) + ("\\" + yol if yol else "")

    def OpenKey(kok, yol):
        t = tam(kok, yol)
        if t.lower() not in tum:
            raise OSError(2, "yok", t)
        return _Anahtar(t)

    def cocuklar(k):
        on = k.yol.lower() + "\\"
        adlar = {}
        for yol in degerler:
            parca = yol.split("\\")
            for i in range(1, len(parca) + 1):
                ara = "\\".join(parca[:i])
                if ara.lower().startswith(on) and "\\" not in ara[len(on):]:
                    adlar[ara.lower()] = ara[len(on):]
        return sorted(adlar.values())

    def QueryValueEx(k, ad):
        for yol, d in degerler.items():
            if yol.lower() == k.yol.lower() and ad in d:
                return d[ad], 1
        raise OSError(2, "değer yok", ad)

    w.OpenKey = OpenKey
    w.CloseKey = lambda k: None
    w.EnumKey = lambda k, i: cocuklar(k)[i]
    w.QueryInfoKey = lambda k: (len(cocuklar(k)), 0, 0)
    w.QueryValueEx = QueryValueEx
    return w


def _acad(r, ad, exe, progidler, clsid):
    d = {rf"HKLM\SOFTWARE\Autodesk\AutoCAD\{r}\ACAD-0001:409": {"ProductName": ad},
         rf"HKCR\CLSID\{clsid}\LocalServer32": {"": f'"{exe}" /Automation'}}
    for p in progidler:
        d[rf"HKCR\{p}\CLSID"] = {"": clsid}
    return d


@pytest.fixture
def kayit(monkeypatch):
    def kur(degerler):
        monkeypatch.setitem(sys.modules, "winreg", _sahte_winreg(degerler))
    return kur


def test_2020_genel_kayit_olmadan_gorulur(kayit, tmp_path):
    (exe := tmp_path / "acad.exe").write_text("")
    kayit(_acad("R23.1", "AutoCAD 2020 - English", exe,
                ["AutoCAD.Application.23.1", "AutoCAD.Application.23"], "{2020}"))
    assert sistem.autocad_durumu() == ("var", "AutoCAD 2020 - English")
    assert autocad.kurulu_acadlar() == [("AutoCAD.Application.23.1", "AutoCAD 2020 - English")]


def test_genel_kayit_kaldirilmis_surumu_gosterirse_eski_surum_bulunur(kayit, tmp_path):
    (exe := tmp_path / "acad.exe").write_text("")
    d = _acad("R23.1", "AutoCAD 2020 - English", exe, ["AutoCAD.Application.23.1"], "{2020}")
    d |= {r"HKCR\AutoCAD.Application\CLSID": {"": "{2025}"},   # kaldırılmış 2025'in artığı
          r"HKCR\CLSID\{2025}\LocalServer32": {"": r'"C:\Yok\AutoCAD 2025\acad.exe" /Automation'}}
    kayit(d)
    assert autocad.kurulu_acadlar() == [("AutoCAD.Application.23.1", "AutoCAD 2020 - English")]
    assert sistem.autocad_durumu() == ("var", "AutoCAD 2020 - English")


def test_birden_cok_surumde_en_yenisi_once(kayit, tmp_path):
    (eski := tmp_path / "2019.exe").write_text("")
    (yeni := tmp_path / "2023.exe").write_text("")
    d = _acad("R23.0", "AutoCAD 2019 - English", eski, ["AutoCAD.Application.23"], "{2019}")
    d |= _acad("R24.2", "AutoCAD 2023 - English", yeni, ["AutoCAD.Application.24.2", "AutoCAD.Application"], "{2023}")
    kayit(d)
    assert autocad.kurulu_acadlar() == [("AutoCAD.Application.24.2", "AutoCAD 2023 - English"),
                                        ("AutoCAD.Application.23", "AutoCAD 2019 - English"),
                                        ("AutoCAD.Application", "AutoCAD 2023 - English")]
    assert sistem.autocad_durumu() == ("var", "AutoCAD 2023 - English")


def test_yalniz_genel_kayit_varsa_eskisi_gibi_gorulur(kayit, tmp_path):
    (exe := tmp_path / "acad.exe").write_text("")
    kayit({r"HKCR\AutoCAD.Application\CLSID": {"": "{x}"},
           r"HKCR\CLSID\{x}\LocalServer32": {"": f'"{exe}" /Automation'}})
    assert sistem.autocad_durumu() == ("var", "AutoCAD")


def test_lt_ve_yok(kayit):
    kayit({r"HKLM\SOFTWARE\Autodesk\AutoCAD LT\R28.0\ACADLT-0001:409": {"ProductName": "AutoCAD LT 2020"}})
    assert sistem.autocad_durumu() == ("lt", "AutoCAD LT 2020")
    kayit({})
    assert sistem.autocad_durumu() == ("yok", "")


def test_baglan_genel_kayit_calismazsa_surume_ozel_dener(kayit, tmp_path, monkeypatch):
    (exe := tmp_path / "acad.exe").write_text("")
    kayit(_acad("R23.1", "AutoCAD 2020 - English", exe, ["AutoCAD.Application.23.1"], "{2020}"))
    denenen = []

    def aktif(p):
        denenen.append(("aktif", p))
        raise OSError("çalışmıyor")

    def ac(p):
        denenen.append(("ac", p))
        if p != "AutoCAD.Application.23.1":
            raise OSError("sınıf kayıtlı değil")
        return "acad2020"

    client = types.ModuleType("win32com.client")
    client.GetActiveObject, client.Dispatch = aktif, ac
    paket = types.ModuleType("win32com")
    paket.client = client
    monkeypatch.setitem(sys.modules, "win32com", paket)
    monkeypatch.setitem(sys.modules, "win32com.client", client)
    assert autocad.baglan() == "acad2020"
    assert denenen == [("aktif", "AutoCAD.Application"), ("aktif", "AutoCAD.Application.23.1"),
                       ("ac", "AutoCAD.Application"), ("ac", "AutoCAD.Application.23.1")]
