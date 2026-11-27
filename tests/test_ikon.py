"""Jarvis ikonu: sihirbaz penceresi, tkinter yedeği, exe'ler ve kurulum dosyası Python logosu yerine bunu kullanır."""
import sys
import types
from pathlib import Path

from PIL import Image

from jarvis.kurulum import web

KOK = Path(__file__).resolve().parents[1]


def test_ikon_cok_boyutlu():
    assert web.IKON.is_file() and web.IKON.parent == web.WEB  # web klasörüyle pakete girer
    with Image.open(web.IKON) as im:
        boyutlar = set(im.info["sizes"])
    assert {(16, 16), (24, 24), (32, 32), (48, 48), (256, 256)} <= boyutlar


def test_paketleme_ikonu_kullanir():
    spec = (KOK / "paket" / "jarvis.spec").read_text(encoding="utf-8")
    assert spec.count("icon=IKON") == 2 and "icon=None" not in spec
    assert '"jarvis" / "kurulum" / "web" / "jarvis.ico"' in spec
    iss = (KOK / "paket" / "jarvis.iss").read_text(encoding="utf-8")
    assert r"SetupIconFile=..\jarvis\kurulum\web\jarvis.ico" in iss


def test_pencere_ikonla_ve_kendi_kimligiyle_acilir(monkeypatch):
    cagri = {}

    class Olay:
        def __iadd__(self, f):
            return self

    class Pencere:
        events = types.SimpleNamespace(closed=Olay())

    sahte = types.ModuleType("webview")
    sahte.create_window = lambda *a, **k: Pencere()
    sahte.start = lambda **k: cagri.update(k)
    monkeypatch.setitem(sys.modules, "webview", sahte)
    monkeypatch.delenv("JARVIS_KLASIK", raising=False)
    monkeypatch.setattr(web, "webview2_var", lambda: True)
    kimlik = []
    monkeypatch.setattr(web.sistem, "pencere_kimligi", lambda: kimlik.append(1))
    assert web.main() == 0
    assert cagri["icon"] == str(web.IKON) and kimlik == [1]


def test_tkinter_yedegi_de_ikonu_koyar():
    kod = (KOK / "jarvis" / "kurulum" / "arayuz.py").read_text(encoding="utf-8")
    assert "self.iconbitmap(default=str(ikon))" in kod and "pencere_kimligi()" in kod
