"""AutoCAD'siz test: sahte COM nesneleri gerçek arayüzün kullandığımız kısmını taklit eder."""
import fnmatch
from types import SimpleNamespace as NS

import pytest

from jarvis import autocad
from jarvis.autocad import SayimHatasi, katman_eslestir, say
from jarvis.komut import Istek


def _deger(v):
    return getattr(v, "value", v)


def _wc(desen, ad):
    return any(fnmatch.fnmatchcase(ad.upper(), d.replace("`", "").upper()) for d in desen.split(","))


class Liste:
    def __init__(self, ogeler):
        self.ogeler = list(ogeler)

    @property
    def Count(self):
        return len(self.ogeler)

    def Item(self, i):
        if isinstance(i, str):
            for o in self.ogeler:
                if o.Name == i:
                    return o
            raise KeyError(i)
        return self.ogeler[i]


class SahteSecim(Liste):
    def __init__(self, ad, doc):
        super().__init__([])
        self.Name, self.doc, self.vurgu = ad, doc, False

    def Select(self, mod, p1, p2, ft, fd):
        assert mod == 5
        kosul = dict(zip(_deger(ft), _deger(fd)))
        for e in self.doc.varliklar:
            if 0 in kosul and not _wc(kosul[0], e.tur):
                continue
            if 8 in kosul and not _wc(kosul[8], e.Layer):
                continue
            if 410 in kosul and e.alan != kosul[410]:
                continue
            self.ogeler.append(e)

    def AddItems(self, dizi):
        self.ogeler.extend(_deger(dizi))

    def Highlight(self, v):
        self.vurgu = v

    def Delete(self):
        self.doc.SelectionSets.ogeler.remove(self)


class SahteSecimler(Liste):
    def __init__(self, doc):
        super().__init__([])
        self.doc = doc

    def Add(self, ad):
        if any(s.Name == ad for s in self.ogeler):
            raise RuntimeError("zaten var")
        s = SahteSecim(ad, self.doc)
        self.ogeler.append(s)
        return s


def _varlik(tur, katman, blok=None, alan="Model"):
    return NS(tur=tur, ObjectName="AcDb" + {"ARC": "Arc", "LINE": "Line", "INSERT": "BlockReference"}[tur],
              Layer=katman, EffectiveName=blok, alan=alan)


class SahteBelge:
    def __init__(self, yol, varliklar, katmanlar):
        self.FullName = yol
        self.varliklar = varliklar
        self.Layers = Liste(NS(Name=k) for k in katmanlar)
        self.SelectionSets = SahteSecimler(self)
        self.kapandi = None

    def Close(self, kaydet):
        self.kapandi = kaydet


class SahteAcad:
    def __init__(self, varliklar, katmanlar):
        self.Visible = False
        self.acilan = []
        self.varliklar, self.katmanlar = varliklar, katmanlar
        self.Documents = NS(Open=self._ac, Count=0, Item=lambda i: self.acilan[i])

    def _ac(self, yol, salt_okunur):
        self.acilan.append(SahteBelge(yol, self.varliklar, self.katmanlar))
        self.acilan[-1].salt_okunur = salt_okunur
        self.Documents.Count = len(self.acilan)
        return self.acilan[-1]

    def GetAcadState(self):
        return NS(IsQuiescent=True)

    def ZoomExtents(self):
        pass


PLAN = [_varlik("ARC", "KAPILAR_KAD") for _ in range(13)] + [
    _varlik("LINE", "KAPILAR_KAD"),
    _varlik("ARC", "DUVAR"),
    _varlik("ARC", "KAPILAR_KAD", alan="Layout1"),
    _varlik("INSERT", "PENCERE", "PENCERE-90"),
    _varlik("INSERT", "PENCERE", "PENCERE-90"),
    _varlik("INSERT", "PENCERE", "WC"),
]
KATMANLAR = ["0", "KAPILAR_KAD", "DUVAR", "PENCERE", "KOLON_ÇİZGİ"]


@pytest.fixture
def cizim(tmp_path, monkeypatch):
    monkeypatch.setattr(autocad, "_KOPYA_KLASORU", tmp_path / "kopya")
    yol = tmp_path / "1. KAT PLANI.dwg"
    yol.write_bytes(b"AC1032 sahte")
    return yol


def test_kapi_yaylari_13(cizim):
    acad = SahteAcad(PLAN, KATMANLAR)
    s = say(cizim, Istek(katman="KAPI*", tur="ARC", etiket="kapı"), acad=acad, ekran_al=False)
    assert s.toplam == 13
    assert s.kirilim == {"ARC": 13}
    assert acad.acilan[0].SelectionSets.Item("JARVIS").vurgu is True


def test_asil_dosya_acilmaz_kopya_salt_okunur(cizim):
    acad = SahteAcad(PLAN, KATMANLAR)
    say(cizim, Istek(katman="KAPILAR_KAD"), acad=acad, ekran_al=False)
    acilan = acad.acilan[0]
    assert acilan.FullName != str(cizim)
    assert acilan.salt_okunur is True
    assert cizim.read_bytes() == b"AC1032 sahte"


def test_katman_tum_turler_kirilim(cizim):
    s = say(cizim, Istek(katman="kapilar_kad"), acad=SahteAcad(PLAN, KATMANLAR), ekran_al=False)
    assert s.toplam == 14 and s.kirilim == {"ARC": 13, "LINE": 1}


def test_blok_adi_effective_name(cizim):
    s = say(cizim, Istek(blok="pencere-90", tur="INSERT"), acad=SahteAcad(PLAN, KATMANLAR), ekran_al=False)
    assert s.toplam == 2 and s.kirilim == {"PENCERE-90": 2}


def test_katman_yok_oneri(cizim):
    with pytest.raises(SayimHatasi) as h:
        say(cizim, Istek(katman="KAPI_ESKI"), acad=SahteAcad(PLAN, KATMANLAR), ekran_al=False)
    assert "KAPI_ESKI" in str(h.value) and "KAPILAR_KAD" in str(h.value)


def test_cizim_bulunamadi(tmp_path):
    with pytest.raises(SayimHatasi, match="bulunamadı"):
        say(tmp_path / "yok.dwg", Istek(katman="X"), acad=SahteAcad(PLAN, KATMANLAR), ekran_al=False)


def test_onceki_kopya_kaydetmeden_kapanir(cizim):
    acad = SahteAcad(PLAN, KATMANLAR)
    say(cizim, Istek(katman="DUVAR"), acad=acad, ekran_al=False)
    say(cizim, Istek(katman="DUVAR"), acad=acad, ekran_al=False)
    assert acad.acilan[0].kapandi is False


def test_katman_eslestir_turkce():
    assert katman_eslestir("kolon_cizgi", KATMANLAR) == ["KOLON_ÇİZGİ"]
    assert katman_eslestir("KAPI*", KATMANLAR) == ["KAPILAR_KAD"]
    assert katman_eslestir("YOK", KATMANLAR) == []
