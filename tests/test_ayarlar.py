from pathlib import Path

import pytest

from jarvis.ayarlar import AyarHatasi, yukle

KOK = Path(__file__).resolve().parents[1]


def _yaz(tmp_path, metin):
    yol = tmp_path / "ayarlar.yaml"
    yol.write_text(metin, encoding="utf-8")
    return yol


def test_ornek_ayarlar_yuklenir():
    a = yukle(KOK / "ayarlar.ornek.yaml", kontrol_et=False)
    assert "kapilar" in a.kisayollar
    k = a.kisayollar["kapilar"]
    assert k.tur == "ARC" and "kapı" in k.anahtar_kelimeler


def test_token_bos_ise_hata(tmp_path):
    yol = _yaz(tmp_path, "bot_token: ''\nizinli_kullanicilar: [1]\ncizim_klasoru: .\n")
    with pytest.raises(AyarHatasi, match="bot_token"):
        yukle(yol)


def test_izinli_kullanici_yoksa_hata(tmp_path):
    yol = _yaz(tmp_path, "bot_token: '123:abc'\nizinli_kullanicilar: []\ncizim_klasoru: .\n")
    with pytest.raises(AyarHatasi, match="izinli_kullanicilar"):
        yukle(yol)


def test_cizim_klasoru_yoksa_hata(tmp_path):
    yol = _yaz(tmp_path, f"bot_token: '123:abc'\nizinli_kullanicilar: [1]\ncizim_klasoru: '{tmp_path / 'yok'}'\n")
    with pytest.raises(AyarHatasi, match="cizim_klasoru"):
        yukle(yol)


def test_dosya_yoksa_hata(tmp_path):
    with pytest.raises(AyarHatasi, match="bulunamadı"):
        yukle(tmp_path / "yok.yaml")


def test_kisayol_okunur(tmp_path):
    yol = _yaz(tmp_path, f"""
bot_token: '123:abc'
izinli_kullanicilar: [42]
cizim_klasoru: '{tmp_path}'
kisayollar:
  kolonlar:
    anahtar_kelimeler: [kolon]
    katman: KOLON
    etiket: kolon
""")
    a = yukle(yol)
    assert a.izinli_kullanicilar == [42]
    assert a.kisayollar["kolonlar"].katman == "KOLON"
    assert a.kisayollar["kolonlar"].tur is None
