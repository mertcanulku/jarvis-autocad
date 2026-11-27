"""Görsel sihirbazın Python köprüsü (web.Api): arayüz açmadan denenir."""
from pathlib import Path

from jarvis.ayarlar import yukle
from jarvis.kurulum import mantik, sistem, web

TOKEN = "123456789:AAHk2Jx_abcdefghijklmnopqrstuvwxyz12"


def test_arayuz_dosyasi_paketle_gelir_ve_onay_zorunlu():
    html = (web.WEB / "index.html").read_text(encoding="utf-8")
    assert "Okudum, onaylıyorum" in html
    assert "D.onay ? null" in html  # onaysız İleri geçilmez
    assert "pywebviewready" in html


def test_baslangic_bilgilendirmeyi_aynen_verir(tmp_path, monkeypatch):
    monkeypatch.setattr(web.yollar, "ayar_yolu", lambda: tmp_path / "yok.yaml")
    monkeypatch.setattr(web.sistem, "autocad_durumu", lambda: ("var", "AutoCAD 2023"))
    b = web.Api().baslangic()
    assert b["bilgilendirme"] == mantik.BILGILENDIRME
    assert b["autocad"] == {"durum": "var", "urun": "AutoCAD 2023"}
    assert [n["ad"] for n in b["nesneler"]] == list(mantik.NESNELER)
    assert b["eski"]["token"] == ""


def test_baslangic_eski_ayarlari_doldurur(tmp_path, monkeypatch):
    yol = tmp_path / "ayarlar.yaml"
    mantik.yaz(yol, mantik.ayar_metni(TOKEN, [42], tmp_path, None, {"kapilar": ("A[1]", "ARC")}))
    monkeypatch.setattr(web.yollar, "ayar_yolu", lambda: yol)
    monkeypatch.setattr(web.sistem, "autocad_durumu", lambda: ("yok", ""))
    e = web.Api().baslangic()["eski"]
    assert e["token"] == TOKEN and e["kisiler"] == [{"id": 42, "ad": "42"}]
    assert e["secimler"]["kapilar"] == {"katman": "A[1]", "tur": "ARC"}


def test_dogrula_bicim_hatasi_aga_gitmez(monkeypatch):
    def ag(_t):
        raise AssertionError("ağa gitti")
    monkeypatch.setattr(web.sistem, "bot_dogrula", ag)
    s = web.Api().dogrula("merhaba")
    assert s["ok"] is False and "biçiminde" in s["hata"]


def test_dogrula_basarili_anahtari_saklar(monkeypatch):
    monkeypatch.setattr(web.sistem, "bot_dogrula", lambda t: {"username": "ofis_bot", "first_name": "Ofis"})
    api = web.Api()
    assert api.dogrula("  " + TOKEN + " ") == {"ok": True, "bot_adi": "ofis_bot", "ad": "Ofis"}
    assert api._token == TOKEN


def test_klasor_bilgi(tmp_path):
    (tmp_path / "b.DWG").write_text("x")
    (tmp_path / "a.dxf").write_text("x")
    (tmp_path / "not.txt").write_text("x")
    api = web.Api()
    assert api.klasor_bilgi(str(tmp_path)) == {"var": True, "cizimler": ["a.dxf", "b.DWG"]}
    assert api.klasor_bilgi(str(tmp_path / "yok")) == {"var": False, "cizimler": []}
    assert api.klasor_bilgi("") == {"var": False, "cizimler": []}


def test_acad_olaylari_tahmin_ve_tur_onerisi():
    api = web.Api()
    o = api._acad_olayi("ac", ["0", "A-DOOR", "PENCERE-90", "DUVAR"])
    assert o["ok"] and o["tahmin"] == {"kapilar": "A-DOOR", "pencereler": "PENCERE-90", "kolonlar": None}
    t = api._acad_olayi("tur:kapilar|A-DOOR", {"ARC": 13, "LINE": 26})
    assert t["oneri"] == "ARC" and t["ozet"] == "26 çizgi, 13 yay" and t["katman"] == "A-DOOR"
    h = api._acad_olayi("ac", RuntimeError("AutoCAD açılamadı"))
    assert h == {"tur": "katmanlar", "ok": False, "hata": "AutoCAD açılamadı"}


def test_tur_oku_bilinmeyen_katmani_reddeder():
    assert web.Api().tur_oku("kapilar", "X") is False  # AutoCAD işçisi yok


IZINLI = [
    "https://t.me/BotFather", "https://t.me/ofis_jarvis_bot",
    "tg://resolve?domain=BotFather", "tg://resolve?domain=ofis_jarvis_bot",
    "https://telegram.org/apps", "https://desktop.telegram.org/", "https://web.telegram.org/",
    "https://apps.apple.com/app/telegram-messenger/id686449807",
    "https://play.google.com/store/apps/details?id=org.telegram.messenger",
]
YASAK = [
    "file:///C:/Windows/system32/calc.exe", "http://t.me/BotFather", "https://t.me.kotu.com/x",
    "https://kotu.com/?https://t.me/", "https://t.me@kotu.com/", "https://u:p@t.me/x", "https://t.me:8443/x",
    "https://my.telegram.org/", "https://api.telegram.org/bot123/getMe", "javascript:alert(1)",
    "tg://resolve?domain=Bot Father", "tg://resolve?domain=a", "tg://resolve?domain=x&start=1",
    "tg://msg?text=x", "tg://resolve/x?domain=BotFather", "ms-settings:", "https://t.me/a\nb",
    "https://t.me/\"onclick", "", None, "https://t.me/" + "x" * 300,
]


def test_izinli_baglanti_listesi():
    for u in IZINLI:
        assert web.izinli_baglanti(u), u
    for u in YASAK:
        assert not web.izinli_baglanti(u), u


def test_bagla_ac_yalniz_izin_listesi(monkeypatch):
    acilan = []
    monkeypatch.setattr(web.webbrowser, "open", acilan.append)
    api = web.Api()
    for u in IZINLI:
        assert api.bagla_ac(u) is True
    for u in YASAK:
        assert api.bagla_ac(u) is False
    assert acilan == IZINLI


def test_qr_yalniz_https_izinli_adres():
    svg = web.Api().qr("https://t.me/ofis_jarvis_bot")
    assert svg.startswith("<svg") and "viewBox" in svg and "<path" in svg
    assert "<script" not in svg
    assert web.qr_svg("tg://resolve?domain=BotFather") == ""
    assert web.qr_svg("https://kotu.com/") == ""


def test_baslangic_telegram_masaustu_bilgisi(tmp_path, monkeypatch):
    monkeypatch.setattr(web.yollar, "ayar_yolu", lambda: tmp_path / "yok.yaml")
    monkeypatch.setattr(web.sistem, "autocad_durumu", lambda: ("yok", ""))
    monkeypatch.setattr(web, "telegram_masaustu_var", lambda: True)
    assert web.Api().baslangic()["telegram_masaustu"] is True


def test_arayuz_telegram_yardimi_ve_baglantilari():
    html = (web.WEB / "index.html").read_text(encoding="utf-8")
    for u in ["https://telegram.org/apps", "https://desktop.telegram.org/", "https://web.telegram.org/",
              "https://apps.apple.com/app/telegram-messenger/id686449807",
              "https://play.google.com/store/apps/details?id=org.telegram.messenger",
              "tg://resolve?domain=", "https://t.me/BotFather"]:
        assert u in html, u
        if not u.endswith("="):
            assert web.izinli_baglanti(u), u
    for konu in ["/mybots", "API Token", "Unauthorized", "already taken", "my.telegram.org", "api.telegram.org"]:
        assert konu in html, konu


def test_bitir_dogrulanmamis_anahtarla_yazmaz(tmp_path, monkeypatch):
    monkeypatch.setattr(web.yollar, "ayar_yolu", lambda: tmp_path / "ayarlar.yaml")
    s = web.Api().bitir({"kisiler": [1], "klasor": str(tmp_path)})
    assert s["ok"] is False
    assert not (tmp_path / "ayarlar.yaml").exists()


def test_bitir_ayar_yazar_ve_deneme_mesaji_gonderir(tmp_path, monkeypatch):
    (tmp_path / "plan.dwg").write_text("x")
    yol = tmp_path / "Jarvis" / "ayarlar.yaml"
    giden = []
    monkeypatch.setattr(web.yollar, "ayar_yolu", lambda: yol)
    monkeypatch.setattr(web.yollar, "jarvis_exe", lambda: None)
    monkeypatch.setattr(web.sistem, "baslangictan_kaldir", lambda: None)
    monkeypatch.setattr(web.sistem, "deneme_mesaji", lambda t, k, o, ad: giden.append((t, k, o, ad)) or [])
    api = web.Api()
    api._token = TOKEN
    s = api.bitir({"kisiler": [111, "222"], "klasor": str(tmp_path), "varsayilan": "plan.dwg",
                   "secimler": {"kapilar": ["KAPI", "ARC"], "pencereler": None, "kolonlar": ["  ", None]},
                   "baslangic": False, "simdi_baslat": False})
    assert s == {"ok": True, "uyarilar": [], "ornek": "kapıları say", "ad": "Jarvis"}
    assert giden == [(TOKEN, [111, 222], "kapıları say", "Jarvis")]
    a = yukle(yol, kontrol_et=False)
    assert a.bot_token == TOKEN and a.izinli_kullanicilar == [111, 222]
    assert a.varsayilan_cizim == "plan.dwg"
    assert list(a.kisayollar) == ["kapilar"] and a.kisayollar["kapilar"].tur == "ARC"


def test_webview2_yoksa_tkintere_duser(monkeypatch):
    monkeypatch.setattr(web, "webview2_var", lambda: False)
    monkeypatch.setattr(web, "_klasik", lambda: 7)
    assert web.main() == 7
    monkeypatch.setenv("JARVIS_KLASIK", "1")
    monkeypatch.setattr(web, "webview2_var", lambda: True)
    assert web.main() == 7


def test_mantik_ve_sistem_ayni_modul():
    assert web.sistem is sistem and web.mantik is mantik
    assert Path(web.__file__).parent == Path(sistem.__file__).parent


def test_arayuz_betigi_sozdizimi_dogru(tmp_path):
    """Tek bir tırnak hatası tüm sihirbazı boş bırakır: betik node ile denetlenir (node yoksa atlanır)."""
    import re
    import shutil
    import subprocess

    import pytest
    node = shutil.which("node")
    if not node:
        pytest.skip("node yok")
    html = (web.WEB / "index.html").read_text(encoding="utf-8")
    betik = tmp_path / "s.js"
    betik.write_text(re.findall(r"<script>(.*?)</script>", html, re.S)[-1], encoding="utf-8")
    s = subprocess.run([node, "--check", str(betik)], capture_output=True, text=True, encoding="utf-8")
    assert s.returncode == 0, s.stderr
