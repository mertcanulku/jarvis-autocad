"""Türkçe cümle -> sayım isteği. Saf fonksiyonlar, AutoCAD'e dokunmaz.

Tanınan biçimler:
  kapıları say / kaç kapı var           -> ayarlardaki kısayol
  DUVAR katmanını say                    -> katman filtresi
  PENCERE bloklarını say                 -> blok filtresi
  /say katman=X blok=Y tur=Z             -> açık filtre
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .ayarlar import Kisayol

_HARF = str.maketrans("ıİIşŞçÇğĞöÖüÜ", "iiissccggoouu")


def sadele(s: str) -> str:
    """Türkçe harfleri ASCII'ye indirip küçült: 'KAPİLARI' ve 'kapıları' aynı olsun."""
    return s.translate(_HARF).lower()


@dataclass(frozen=True)
class Istek:
    katman: str | None = None
    blok: str | None = None
    tur: str | None = None
    etiket: str = "nesne"


_NIYET = re.compile(r"\bsay|\bkac\b|\bsayar\s*m")
_ANAHTAR = re.compile(r"(katman|blok|tur)\s*=\s*(\"[^\"]+\"|\S+)", re.I)


def _temiz(s: str) -> str:
    return s.strip().strip("\"'“”‘’«»").strip()


def _onceki_kelime(kelimeler: list[str], kok: tuple[str, ...]) -> str | None:
    """'X katmanını say' içinde kökle başlayan kelimeden önceki kelime (X)."""
    for i, k in enumerate(kelimeler):
        if i and sadele(_temiz(k)).startswith(kok):
            onceki = _temiz(kelimeler[i - 1])
            return onceki or None
    return None


def coz(metin: str, kisayollar: dict[str, Kisayol]) -> Istek | None:
    metin = (metin or "").strip()
    if not metin:
        return None

    if sadele(metin).startswith("/say"):
        alanlar = {k.lower(): _temiz(v) for k, v in _ANAHTAR.findall(metin)}
        if not alanlar:
            return None
        tur = alanlar.get("tur", "").upper() or None
        blok = alanlar.get("blok") or None
        if blok and not tur:
            tur = "INSERT"
        return Istek(katman=alanlar.get("katman") or None, blok=blok, tur=tur)

    sade = sadele(metin)
    if not _NIYET.search(sade):
        return None

    kelimeler = metin.split()
    if katman := _onceki_kelime(kelimeler, ("katman",)):
        return Istek(katman=katman)
    if blok := _onceki_kelime(kelimeler, ("blok", "blog")):
        return Istek(blok=blok, tur="INSERT")

    sade_kelimeler = [sadele(_temiz(k)) for k in kelimeler]
    for ks in kisayollar.values():
        for anahtar in ks.anahtar_kelimeler:
            a = sadele(anahtar)
            if any(k.startswith(a) for k in sade_kelimeler):
                return Istek(katman=ks.katman, blok=ks.blok, tur=ks.tur, etiket=ks.etiket)
    return None
