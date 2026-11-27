"""Asistanın adı: kullanıcı "Jarvis" demek istemezse başka ad verir. Dosya/exe/klasör adları değişmez."""
import pytest

from jarvis import yollar
from jarvis.ayarlar import VARSAYILAN_AD, Ayarlar, asistan_adi_hatasi, asistan_adi_temizle, yukle
from jarvis.bot import YARDIM, Bot, yardim_metni
from jarvis.kurulum import mantik, sistem, web

TOKEN = "123456789:AAHk2Jx_abcdefghijklmnopqrstuvwxyz12"


@pytest.mark.parametrize("ad", ["Jarvis", "Ayşe", "Ofis Asistanı", "Dr. Çizim", "Kâtip-2", "O'Neil", "ŞÜĞİÖÇ ışık",
                                "Ab", "x" * 20])
def test_gecerli_adlar(ad):
    assert asistan_adi_hatasi(ad) is None


@pytest.mark.parametrize("ad,parca", [("", "boş"), ("   ", "boş"), ("A", "en az"), ("x" * 21, "en fazla"),
                                      ("1Jarvis", "harfle"), ("-Jarvis", "harfle"), ("Jar<vis>", "<"),
                                      ('Jar"vis', '"'), ("Jarvis \U0001F916", "\U0001F916"), ("Jar/vis", "/"),
                                      ("Jar--vis", "yan yana"), ("Jarvis\x00", "\x00")])
def test_gecersiz_adlar_turkce_neden_soyler(ad, parca):
    hata = asistan_adi_hatasi(ad)
    assert hata and parca in hata


def test_temizle_bosluklari_toplar():
    assert asistan_adi_temizle("  Ofis   Asistanı \n") == "Ofis Asistanı"
    assert asistan_adi_temizle(None) == ""


def _ayar_yaz(tmp_path, ek=""):
    yol = tmp_path / "ayarlar.yaml"
    yol.write_text(f'bot_token: "{TOKEN}"\nizinli_kullanicilar: [1]\ncizim_klasoru: "{tmp_path.as_posix()}"\n' + ek,
                   encoding="utf-8")
    return yol


def test_eski_ayar_dosyasi_jarvis_olur(tmp_path):
    assert yukle(_ayar_yaz(tmp_path)).asistan_adi == "Jarvis" == VARSAYILAN_AD


def test_ayardan_ad_okunur_ve_temizlenir(tmp_path):
    assert yukle(_ayar_yaz(tmp_path, 'asistan_adi: "  Ofis   Asistanı "\n')).asistan_adi == "Ofis Asistanı"


@pytest.mark.parametrize("deger", ['""', '"<script>"', "123", "~", '"' + "a" * 40 + '"'])
def test_bozuk_ad_botu_durdurmaz_jarvise_doner(tmp_path, deger):
    assert yukle(_ayar_yaz(tmp_path, f"asistan_adi: {deger}\n")).asistan_adi == "Jarvis"


def test_ayar_metni_adi_yazar_ve_geri_okunur(tmp_path):
    metin = mantik.ayar_metni(TOKEN, [5], tmp_path, None, {}, "Ayşe")
    assert metin.splitlines()[2] == "asistan_adi: Ayşe"  # başlık yorumundan sonra ilk satır
    yol = tmp_path / "ayarlar.yaml"
    mantik.yaz(yol, metin)
    assert yukle(yol).asistan_adi == "Ayşe"
    # varsayılan: eski çağrılar ad vermeden çalışır
    assert "asistan_adi: Jarvis" in mantik.ayar_metni(TOKEN, [5], tmp_path, None, {})


def _bot(tmp_path, ad=None):
    giden = []
    kw = {"asistan_adi": ad} if ad else {}
    b = Bot(Ayarlar(bot_token="1:a", izinli_kullanicilar=[1], cizim_klasoru=tmp_path, **kw),
            gonder=lambda c, m: giden.append(m), foto=lambda *a: None, sayici=lambda *a: None, arka_plan=False)
    return b, giden


def test_bot_yardimda_kendini_verilen_adla_tanitir(tmp_path):
    b, giden = _bot(tmp_path, "Ayşe")
    b.isle({"from": {"id": 1}, "chat": {"id": 1}, "text": "/yardim"})
    assert giden[0].startswith("Ben Ayşe. ") and "Jarvis" not in giden[0]
    b, giden = _bot(tmp_path)
    b.isle({"from": {"id": 1}, "chat": {"id": 1}, "text": "/start"})
    assert giden[0] == YARDIM == yardim_metni("Jarvis") and YARDIM.startswith("Ben Jarvis. ")


def test_anlamadim_ve_yetkisiz_metni(tmp_path):
    b, giden = _bot(tmp_path, "Ayşe")
    b.isle({"from": {"id": 1}, "chat": {"id": 1}, "text": "bugün hava nasıl"})
    assert giden[0].startswith("Anlamadım.") and "kapıları say" in giden[0]
    b.isle({"from": {"id": 9}, "chat": {"id": 9}, "text": "selam"})
    assert "'Jarvis ayarları'" in giden[1]  # Başlat menüsündeki kısayolun adı değişmez


def test_deneme_mesaji_adi_kullanir(monkeypatch):
    giden = []

    class SahteTelegram:
        def __init__(self, token):
            pass

        def gonder(self, kisi, metin):
            giden.append((kisi, metin))

    monkeypatch.setattr(sistem, "Telegram", SahteTelegram)
    assert sistem.deneme_mesaji(TOKEN, [7], "kapıları say", "Ayşe") == []
    assert giden == [(7, '✅ Ayşe kuruldu. Denemek için bana "kapıları say" yaz.\n/yardim ile tüm komutları görürsün.')]
    sistem.deneme_mesaji(TOKEN, [7], "kapıları say")
    assert giden[1][1].startswith("✅ Jarvis kuruldu.")


def test_api_ad_kontrol():
    assert web.Api.ad_kontrol("  Ofis  Asistanı ") == {"ok": True, "ad": "Ofis Asistanı", "hata": ""}
    s = web.Api.ad_kontrol("<b>")
    assert s["ok"] is False and s["hata"]


def test_baslangic_adi_ve_kurali_verir(tmp_path, monkeypatch):
    monkeypatch.setattr(web.sistem, "autocad_durumu", lambda: ("yok", ""))
    monkeypatch.setattr(web.yollar, "ayar_yolu", lambda: tmp_path / "yok.yaml")
    b = web.Api().baslangic()
    assert b["varsayilan_ad"] == "Jarvis" and b["ad_en_uzun"] == 20 and b["eski"]["asistan_adi"] == "Jarvis"
    yol = tmp_path / "ayarlar.yaml"
    mantik.yaz(yol, mantik.ayar_metni(TOKEN, [1], tmp_path, None, {}, "Kâtip"))
    monkeypatch.setattr(web.yollar, "ayar_yolu", lambda: yol)
    assert web.Api().baslangic()["eski"]["asistan_adi"] == "Kâtip"


def _bitir(tmp_path, monkeypatch, ad):
    yol = tmp_path / "ayarlar.yaml"
    giden = []
    monkeypatch.setattr(web.yollar, "ayar_yolu", lambda: yol)
    monkeypatch.setattr(web.yollar, "jarvis_exe", lambda: None)
    monkeypatch.setattr(web.sistem, "baslangictan_kaldir", lambda: None)
    monkeypatch.setattr(web.sistem, "deneme_mesaji", lambda t, k, o, a: giden.append(a) or [])
    api = web.Api()
    api._token = TOKEN
    veri = {"kisiler": [1], "klasor": str(tmp_path), "secimler": {"kapilar": ["KAPI", None]}, "baslangic": False}
    if ad is not None:
        veri["asistan_adi"] = ad
    return api.bitir(veri), yol, giden


def test_bitir_adi_yazar_ve_deneme_mesajinda_kullanir(tmp_path, monkeypatch):
    s, yol, giden = _bitir(tmp_path, monkeypatch, "  Ofis  Asistanı ")
    assert s["ok"] and s["ad"] == "Ofis Asistanı" and giden == ["Ofis Asistanı"]
    assert yukle(yol, kontrol_et=False).asistan_adi == "Ofis Asistanı"


def test_bitir_ad_gelmezse_jarvis(tmp_path, monkeypatch):
    s, yol, giden = _bitir(tmp_path, monkeypatch, None)
    assert s["ad"] == "Jarvis" and giden == ["Jarvis"]


def test_bitir_gecersiz_adla_hicbir_sey_yazmaz_gondermez(tmp_path, monkeypatch):
    s, yol, giden = _bitir(tmp_path, monkeypatch, "Jar<vis>")
    assert s["ok"] is False and s["hata"].startswith("Asistanın adı:")
    assert not yol.exists() and giden == []


def test_dosya_ve_klasor_adlari_degismez(monkeypatch, tmp_path):
    monkeypatch.setattr(yollar, "paketli", lambda: True)
    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert yollar.ayar_yolu() == tmp_path / "Jarvis" / "ayarlar.yaml"
    assert yollar.baslangic_kisayolu().name == "Jarvis.lnk"


def test_arayuzde_ad_alani_ve_botfather_aciklamasi():
    html = (web.WEB / "index.html").read_text(encoding="utf-8")
    assert 'id="asistan-adi"' in html and "Asistanın adı" in html
    assert "/setname" in html and "BotFather'da verdin" in html
    assert "asistan_adi:D.ad" in html  # bitir'e gider
    assert "kontrol:()=> D.adHata || null" in html  # geçersiz adla Bitir'e basılamaz
