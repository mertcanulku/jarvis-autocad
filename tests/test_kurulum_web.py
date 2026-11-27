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


def test_bagla_ac_yalniz_telegram(monkeypatch):
    acilan = []
    monkeypatch.setattr(web.webbrowser, "open", acilan.append)
    api = web.Api()
    assert api.bagla_ac("https://t.me/BotFather") is True
    assert api.bagla_ac("file:///C:/Windows/system32/calc.exe") is False
    assert acilan == ["https://t.me/BotFather"]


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
    monkeypatch.setattr(web.sistem, "deneme_mesaji", lambda t, k, o: giden.append((t, k, o)) or [])
    api = web.Api()
    api._token = TOKEN
    s = api.bitir({"kisiler": [111, "222"], "klasor": str(tmp_path), "varsayilan": "plan.dwg",
                   "secimler": {"kapilar": ["KAPI", "ARC"], "pencereler": None, "kolonlar": ["  ", None]},
                   "baslangic": False, "simdi_baslat": False})
    assert s == {"ok": True, "uyarilar": [], "ornek": "kapıları say"}
    assert giden == [(TOKEN, [111, 222], "kapıları say")]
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
