from pathlib import Path

from jarvis.ayarlar import yukle
from jarvis.kurulum import mantik


def test_token_bicimi():
    assert mantik.token_bicimi_dogru("123456789:AAHk2Jx_abcdefghijklmnopqrstuvwxyz12")
    assert mantik.token_bicimi_dogru("  123456789:AAHk2Jx_abcdefghijklmnopqrstuvwxyz12\n")
    assert not mantik.token_bicimi_dogru("")
    assert not mantik.token_bicimi_dogru("merhaba")
    assert not mantik.token_bicimi_dogru("123:kisa")


def test_katman_tahmini_turkce_ve_ingilizce():
    adlar = ["0", "DUVAR", "A-DOOR", "PENCERE-90", "Kolonlar", "KAPI YAZI", "Defpoints"]
    assert mantik.katman_tahmin(adlar, "kapilar") == "A-DOOR"
    assert mantik.katman_tahmin(adlar, "pencereler") == "PENCERE-90"
    assert mantik.katman_tahmin(adlar, "kolonlar") == "Kolonlar"


def test_katman_tahmini_tam_eslesme_once():
    adlar = ["KAPI_YAZI", "KAPI", "KAPI-ESKI"]
    assert mantik.katman_tahmin(adlar, "kapilar") == "KAPI"
    assert mantik.katman_tahmin(["KAPİ"], "kapilar") == "KAPİ"


def test_katman_tahmini_yoksa_none():
    assert mantik.katman_tahmin(["0", "DUVAR"], "kapilar") is None


def test_tur_onerisi():
    assert mantik.tur_oner("kapilar", {"INSERT": 4, "ARC": 9}) == "INSERT"
    assert mantik.tur_oner("kapilar", {"ARC": 13, "LINE": 26}) == "ARC"
    assert mantik.tur_oner("kolonlar", {"LWPOLYLINE": 8, "HATCH": 8}) == "LWPOLYLINE"
    assert mantik.tur_oner("pencereler", {"LINE": 40}) is None


def test_tur_ozeti_metni():
    assert mantik.tur_ozeti({"ARC": 13, "LINE": 26}) == "26 çizgi, 13 yay"
    assert mantik.tur_ozeti({}) == "bu katmanda model alanında nesne yok"


def test_ayar_metni_yukle_ile_okunur(tmp_path):
    klasor = tmp_path / "planlar"
    klasor.mkdir()
    metin = mantik.ayar_metni(
        token="123456789:AAHk2Jx_abcdefghijklmnopqrstuvwxyz12",
        kullanicilar=[111, 222],
        klasor=klasor,
        varsayilan="zemin kat.dwg",
        secimler={"kapilar": ("A-DOOR", "INSERT"), "pencereler": ("PENCERE: 90", None), "kolonlar": None},
    )
    yol = tmp_path / "ayarlar.yaml"
    yol.write_text(metin, encoding="utf-8")
    a = yukle(yol)
    assert a.izinli_kullanicilar == [111, 222]
    assert a.cizim_klasoru == klasor
    assert a.varsayilan_cizim == "zemin kat.dwg"
    assert a.kisayollar["kapilar"].katman == "A-DOOR" and a.kisayollar["kapilar"].tur == "INSERT"
    assert a.kisayollar["kapilar"].anahtar_kelimeler == ("kapı",)
    assert a.kisayollar["pencereler"].katman == "PENCERE: 90" and a.kisayollar["pencereler"].tur is None
    assert "kolonlar" not in a.kisayollar


def test_ayar_metni_joker_kacirilir(tmp_path):
    """Katman adındaki [ ] gibi işaretler joker sanılmasın."""
    metin = mantik.ayar_metni("1234567:AAHk2Jx_abcdefghijklmnopqrstuvwxyz12", [1], tmp_path, None,
                              {"kapilar": ("KAPI[1]", None)})
    yol = tmp_path / "a.yaml"
    yol.write_text(metin, encoding="utf-8")
    from jarvis.autocad import katman_eslestir
    desen = yukle(yol).kisayollar["kapilar"].katman
    assert katman_eslestir(desen, ["KAPI[1]", "KAPI1"]) == ["KAPI[1]"]


def test_yedekle_ve_yaz(tmp_path):
    yol = tmp_path / "Jarvis" / "ayarlar.yaml"
    mantik.yaz(yol, "ilk: 1\n")
    mantik.yaz(yol, "ikinci: 2\n")
    assert yol.read_text(encoding="utf-8") == "ikinci: 2\n"
    assert (tmp_path / "Jarvis" / "ayarlar.yaml.yedek").read_text(encoding="utf-8") == "ilk: 1\n"


def test_kisi_adi():
    assert mantik.kisi_adi({"id": 5, "first_name": "Ali", "last_name": "Veli", "username": "av"}) == "Ali Veli (@av)"
    assert mantik.kisi_adi({"id": 5}) == "5"


def test_bilgilendirme_kurulum_dosyasiyla_ayni():
    kok = Path(__file__).resolve().parents[1]
    dosya = (kok / "paket" / "BILGILENDIRME.txt").read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    assert mantik.BILGILENDIRME in dosya
    for kelime in ("KOPYASINI", "ekran görüntüsünü", "api.telegram.org", "izin verdiğin", "garanti"):
        assert kelime in mantik.BILGILENDIRME


def test_tum_moduller_derlenir():
    """PyInstaller derlenemeyen modülü sessizce atlar: exe'de 'modül yok' hatası çıkmasın."""
    import importlib
    for ad in ("jarvis.uygulama", "jarvis.yollar", "jarvis.kurulum.sistem", "jarvis.kurulum.arayuz",
               "jarvis.kurulum.web"):
        importlib.import_module(ad)
