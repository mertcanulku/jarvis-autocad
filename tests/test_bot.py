import threading
from pathlib import Path

import pytest

from jarvis.autocad import SayimHatasi, Sonuc
from jarvis.ayarlar import Ayarlar, Kisayol
from jarvis.bot import Bot

SAHIP = 42


def _mesaj(metin, kim=SAHIP):
    return {"from": {"id": kim}, "chat": {"id": kim}, "text": metin}


@pytest.fixture
def klasor(tmp_path):
    for ad in ("1. KAT PLANI.dwg", "ZEMIN.dwg"):
        (tmp_path / ad).write_bytes(b"x")
    return tmp_path


def _bot(klasor, sayici=None, varsayilan=None):
    giden, fotolar, cagri = [], [], []

    def varsayilan_sayici(yol, istek):
        cagri.append((Path(yol).name, istek))
        return Sonuc(toplam=13, kirilim={"ARC": 13}, sure=16.2, ekran=None, cizim=Path(yol).name)

    ayar = Ayarlar(bot_token="1:a", izinli_kullanicilar=[SAHIP], cizim_klasoru=klasor, varsayilan_cizim=varsayilan,
                   kisayollar={"kapilar": Kisayol(("kapı",), katman="KAPI*", tur="ARC", etiket="kapı")})
    b = Bot(ayar, gonder=lambda c, m: giden.append(m), foto=lambda c, y, m: fotolar.append(m),
            sayici=sayici or varsayilan_sayici, arka_plan=False)
    return b, giden, cagri


def test_yetkisiz(klasor):
    b, giden, cagri = _bot(klasor)
    b.isle(_mesaj("kapıları say", kim=7))
    assert cagri == []
    assert "yetkin yok" in giden[0] and "7" in giden[0]


def test_cizim_secilmeden_sorar(klasor):
    b, giden, cagri = _bot(klasor)
    b.isle(_mesaj("kapıları say"))
    assert cagri == []
    assert "/cizim" in giden[-1] and "ZEMIN.dwg" in giden[-1]


def test_cizim_secip_say(klasor):
    b, giden, cagri = _bot(klasor)
    b.isle(_mesaj("/cizim 1"))
    assert "1. KAT PLANI.dwg" in giden[-1]
    b.isle(_mesaj("Birinci kat planındaki kapıları say"))
    assert cagri[0][0] == "1. KAT PLANI.dwg"
    assert giden[-1] == "1. KAT PLANI.dwg: 13 kapı saydım. Süre: 16 sn."


def test_cizim_adla_secilir(klasor):
    b, giden, cagri = _bot(klasor)
    b.isle(_mesaj("/cizim zemin"))
    b.isle(_mesaj("kaç kapı var"))
    assert cagri[0][0] == "ZEMIN.dwg"


def test_varsayilan_cizim(klasor):
    b, giden, cagri = _bot(klasor, varsayilan="ZEMIN.dwg")
    b.isle(_mesaj("kapıları say"))
    assert cagri[0][0] == "ZEMIN.dwg"


def test_tek_cizim_varsa_onu_kullanir(tmp_path):
    (tmp_path / "TEK.dwg").write_bytes(b"x")
    b, giden, cagri = _bot(tmp_path)
    b.isle(_mesaj("kapıları say"))
    assert cagri[0][0] == "TEK.dwg"


def test_kirilim_birden_fazla_tur(klasor):
    sonuc = Sonuc(toplam=14, kirilim={"ARC": 13, "LINE": 1}, sure=3, cizim="ZEMIN.dwg")
    b, giden, _ = _bot(klasor, sayici=lambda y, i: sonuc, varsayilan="ZEMIN.dwg")
    b.isle(_mesaj("KAPILAR katmanını say"))
    assert giden[-1] == "ZEMIN.dwg: 14 nesne saydım (ARC: 13, LINE: 1). Süre: 3 sn."


def test_sayim_hatasi_iletilir(klasor):
    def hata(y, i):
        raise SayimHatasi("'KAPI_ESKI' katmanı bu çizimde yok.")
    b, giden, _ = _bot(klasor, sayici=hata, varsayilan="ZEMIN.dwg")
    b.isle(_mesaj("KAPI_ESKI katmanını say"))
    assert "KAPI_ESKI" in giden[-1]


def test_beklenmeyen_hata_cokmez(klasor):
    b, giden, _ = _bot(klasor, sayici=lambda y, i: 1 / 0, varsayilan="ZEMIN.dwg")
    b.isle(_mesaj("kapıları say"))
    assert "hata" in giden[-1].lower()
    b.isle(_mesaj("kapıları say"))  # kilit bırakıldı mı
    assert "sürüyor" not in giden[-1]


def test_tek_sayim_kilidi(klasor):
    basladi, bitir = threading.Event(), threading.Event()

    def yavas(y, i):
        basladi.set()
        bitir.wait(5)
        return Sonuc(toplam=1, kirilim={"ARC": 1}, sure=1, cizim="ZEMIN.dwg")

    b, giden, _ = _bot(klasor, sayici=yavas, varsayilan="ZEMIN.dwg")
    b.arka_plan = True
    b.isle(_mesaj("kapıları say"))
    assert basladi.wait(5)
    b.isle(_mesaj("kapıları say"))
    assert "sürüyor" in giden[-1]
    bitir.set()


def test_anlamadim(klasor):
    b, giden, _ = _bot(klasor)
    b.isle(_mesaj("merhaba"))
    assert "Örnek" in giden[-1]


def test_cizimler_listesi(klasor):
    b, giden, _ = _bot(klasor)
    b.isle(_mesaj("/cizimler"))
    assert "1. 1. KAT PLANI.dwg" in giden[-1] and "2. ZEMIN.dwg" in giden[-1]
