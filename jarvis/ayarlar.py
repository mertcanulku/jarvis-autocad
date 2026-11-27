"""ayarlar.yaml okuma ve doğrulama. Hata mesajları kullanıcının düzeltebileceği şekilde Türkçe."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import yaml


class AyarHatasi(Exception):
    pass


VARSAYILAN_AD = "Jarvis"
AD_EN_UZUN = 20
_IZINLI_ISARET = set(" -'.")


def asistan_adi_temizle(ad) -> str:
    """Baştaki/sondaki boşluğu at, aradaki boşlukları teke indir."""
    return " ".join(unicodedata.normalize("NFC", str(ad or "")).split())


def asistan_adi_hatasi(ad) -> str | None:
    """Asistanın kendine hitap ettiği ad (bot mesajlarında). None: geçerli. Kural: 2-20 karakter,
    harfle başlar; harf, rakam, boşluk ve - ' . olabilir (Türkçe harfler dahil; emoji, tırnak, < > yok)."""
    a = asistan_adi_temizle(ad)
    if not a:
        return "Asistanın adını boş bırakma (istersen Jarvis kalsın)."
    if len(a) < 2:
        return "Ad en az 2 harf olmalı."
    if len(a) > AD_EN_UZUN:
        return f"Ad en fazla {AD_EN_UZUN} karakter olabilir."
    if not a[0].isalpha():
        return "Ad bir harfle başlamalı."
    garip = sorted({c for c in a if not (c.isalpha() or c.isdigit() or c in _IZINLI_ISARET)})
    if garip:
        return "Adda yalnız harf, rakam, boşluk ve - ' . kullan (" + " ".join(garip) + " olmaz)."
    if re.search(r"[-'.]{2}", a):
        return "Adda işaretler yan yana gelmesin."
    return None


@dataclass(frozen=True)
class Kisayol:
    anahtar_kelimeler: tuple[str, ...]
    katman: str | None = None
    blok: str | None = None
    tur: str | None = None
    etiket: str = "nesne"


@dataclass(frozen=True)
class Ayarlar:
    bot_token: str
    izinli_kullanicilar: list[int]
    cizim_klasoru: Path
    varsayilan_cizim: str | None = None
    kisayollar: dict[str, Kisayol] = field(default_factory=dict)
    asistan_adi: str = VARSAYILAN_AD


def _bos_degil(d: dict, ad: str) -> str | None:
    v = d.get(ad)
    if v is None:
        return None
    v = str(v).strip()
    return v or None


def yukle(yol: Path | str, kontrol_et: bool = True) -> Ayarlar:
    """kontrol_et=False: zorunlu alan/klasör denetimi atlanır (örnek dosyayı okumak için)."""
    yol = Path(yol)
    if not yol.is_file():
        raise AyarHatasi(f"Ayar dosyası bulunamadı: {yol}. ayarlar.ornek.yaml dosyasını ayarlar.yaml adıyla kopyala.")
    try:
        ham = yaml.safe_load(yol.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise AyarHatasi(f"ayarlar.yaml okunamadı (girinti/tırnak hatası olabilir): {e}") from e
    if not isinstance(ham, dict):
        raise AyarHatasi("ayarlar.yaml beklenen biçimde değil.")

    token = _bos_degil(ham, "bot_token") or ""
    try:
        izinli = [int(x) for x in (ham.get("izinli_kullanicilar") or [])]
    except (TypeError, ValueError) as e:
        raise AyarHatasi("izinli_kullanicilar yalnız sayı içermeli (Telegram kullanıcı numarası).") from e
    klasor = Path(_bos_degil(ham, "cizim_klasoru") or ".")

    kisayollar: dict[str, Kisayol] = {}
    for ad, k in (ham.get("kisayollar") or {}).items():
        if not isinstance(k, dict):
            raise AyarHatasi(f"kisayollar.{ad} beklenen biçimde değil.")
        kelimeler = tuple(str(x).strip() for x in (k.get("anahtar_kelimeler") or [ad]) if str(x).strip())
        tur = _bos_degil(k, "tur")
        ks = Kisayol(
            anahtar_kelimeler=kelimeler,
            katman=_bos_degil(k, "katman"),
            blok=_bos_degil(k, "blok"),
            tur=tur.upper() if tur else None,
            etiket=_bos_degil(k, "etiket") or str(ad),
        )
        if not (ks.katman or ks.blok or ks.tur):
            raise AyarHatasi(f"kisayollar.{ad}: katman, blok ya da tur'dan en az biri dolu olmalı.")
        kisayollar[str(ad)] = ks

    if kontrol_et:
        if not token or ":" not in token:
            raise AyarHatasi("bot_token boş ya da hatalı. BotFather'dan aldığın anahtarı yaz (123456:ABC... biçiminde).")
        if not izinli:
            raise AyarHatasi("izinli_kullanicilar boş. En az bir Telegram kullanıcı numarası yaz.")
        if not klasor.is_dir():
            raise AyarHatasi(f"cizim_klasoru bulunamadı: {klasor}")

    # Ad yalnız görünüş: bozuksa bot durmasın, Jarvis'e dönsün (eski ayar dosyalarında alan yok).
    ad = asistan_adi_temizle(ham.get("asistan_adi"))
    if asistan_adi_hatasi(ad):
        ad = VARSAYILAN_AD

    return Ayarlar(
        bot_token=token,
        izinli_kullanicilar=izinli,
        cizim_klasoru=klasor,
        varsayilan_cizim=_bos_degil(ham, "varsayilan_cizim"),
        kisayollar=kisayollar,
        asistan_adi=ad,
    )
