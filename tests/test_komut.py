from jarvis.ayarlar import Kisayol
from jarvis.komut import Istek, coz, sadele

KISAYOL = {
    "kapilar": Kisayol(anahtar_kelimeler=("kapı",), katman="KAPI*", tur="ARC", etiket="kapı"),
    "kolonlar": Kisayol(anahtar_kelimeler=("kolon",), katman="KOLON*", etiket="kolon"),
}


def test_kisayol():
    assert coz("Birinci kat planındaki kapıları say", KISAYOL) == Istek(katman="KAPI*", tur="ARC", etiket="kapı")


def test_kac_kapi_var():
    assert coz("kaç kapı var", KISAYOL) == Istek(katman="KAPI*", tur="ARC", etiket="kapı")


def test_turkce_harf():
    for metin in ("KAPILARI SAY", "Kapıları say", "KAPİLARİ SAY", "kapilari say"):
        assert coz(metin, KISAYOL).etiket == "kapı", metin
    assert sadele("İŞÇİ ĞÜÖ") == "isci guo"


def test_katman_komutu():
    assert coz("DUVAR_KAD katmanını say", KISAYOL) == Istek(katman="DUVAR_KAD")


def test_katman_acik_komut_kisayoldan_once():
    assert coz("KAPI_ESKI katmanındaki her şeyi say", KISAYOL) == Istek(katman="KAPI_ESKI")


def test_blok_komutu():
    assert coz('"PENCERE-90" bloklarını say', KISAYOL) == Istek(blok="PENCERE-90", tur="INSERT")


def test_eğik_cizgi_komutu():
    assert coz("/say katman=AKS tur=line", KISAYOL) == Istek(katman="AKS", tur="LINE")
    assert coz("/say blok=WC", KISAYOL) == Istek(blok="WC", tur="INSERT")


def test_say_niyeti_yoksa_none():
    assert coz("merhaba", KISAYOL) is None
    assert coz("kapıyı kapat", KISAYOL) is None
    assert coz("/say", KISAYOL) is None


def test_bilinmeyen_nesne():
    assert coz("ağaçları say", KISAYOL) is None
