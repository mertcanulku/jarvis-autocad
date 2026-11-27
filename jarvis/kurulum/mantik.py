"""Sihirbazın arayüzsüz kısmı: tahminler, doğrulama, ayar dosyası üretimi. Windows/AutoCAD gerektirmez."""
from __future__ import annotations

import re
import shutil
from pathlib import Path

import yaml

from ..ayarlar import VARSAYILAN_AD, asistan_adi_hatasi, asistan_adi_temizle
from ..komut import sadele

_TOKEN = re.compile(r"^\d{5,15}:[A-Za-z0-9_-]{30,}$")

# ayar anahtarı -> (etiket, anahtar kelimeler, katman adında aranacak kökler)
NESNELER: dict[str, tuple[str, list[str], list[str]]] = {
    "kapilar": ("kapı", ["kapı"], ["kapi", "door", "dr"]),
    "pencereler": ("pencere", ["pencere"], ["pencere", "window", "win", "pen"]),
    "kolonlar": ("kolon", ["kolon"], ["kolon", "column", "col", "kol"]),
}

TUR_ADLARI = {"LINE": "çizgi", "ARC": "yay", "CIRCLE": "daire", "INSERT": "blok", "LWPOLYLINE": "çoklu çizgi",
              "POLYLINE": "çoklu çizgi", "HATCH": "tarama", "TEXT": "yazı", "MTEXT": "yazı",
              "DIMENSION": "ölçü", "ELLIPSE": "elips", "SPLINE": "eğri", "SOLID": "dolgu"}


def token_bicimi_dogru(token: str) -> bool:
    return bool(_TOKEN.match((token or "").strip()))


def _parcalar(ad: str) -> list[str]:
    return [p for p in re.split(r"[^a-z0-9]+", sadele(ad)) if p]


def katman_tahmin(adlar: list[str], nesne: str) -> str | None:
    """Katman adından kapı/pencere/kolon katmanını tahmin et. Puan: tam ad > parça tam > parça başı.
    Yazı/ölçü katmanları (KAPI YAZI) geride kalır."""
    kokler = NESNELER[nesne][2]
    en_iyi, en_puan = None, 0
    for ad in adlar:
        parcalar = _parcalar(ad)
        puan = 0
        for k in kokler:
            if sadele(ad).strip() in (k, k + "lar", k + "ler", k + "s"):
                puan = max(puan, 100)
            elif k in parcalar:
                puan = max(puan, 60)
            elif any(p.startswith(k) for p in parcalar) and len(k) >= 3:
                puan = max(puan, 40)
        if puan and any(p in ("yazi", "text", "txt", "olcu", "dim", "tag") for p in parcalar):
            puan -= 30
        if puan > en_puan or (puan == en_puan and puan and len(ad) < len(en_iyi)):
            en_iyi, en_puan = ad, puan
    return en_iyi if en_puan > 0 else None


def tur_oner(nesne: str, turler: dict[str, int]) -> str | None:
    """Katmandaki nesne türlerine göre neyin sayılacağını öner. None: katmandaki her şey sayılır."""
    if turler.get("INSERT"):
        return "INSERT"
    if nesne == "kapilar" and turler.get("ARC"):
        return "ARC"  # blok yoksa kapı = kanat yayı
    if nesne == "kolonlar":
        for t in ("LWPOLYLINE", "CIRCLE"):
            if turler.get(t):
                return t  # tarama + kontur ikiye saymasın
    return None


def tur_ozeti(turler: dict[str, int]) -> str:
    if not turler:
        return "bu katmanda model alanında nesne yok"
    sirali = sorted(turler.items(), key=lambda kv: (-kv[1], kv[0]))
    return ", ".join(f"{n} {TUR_ADLARI.get(t, t.lower())}" for t, n in sirali)


def tur_adi(tur: str | None) -> str:
    return "hepsi" if not tur else TUR_ADLARI.get(tur, tur.lower())


def _joker_kacir(ad: str) -> str:
    """fnmatch için: katman adındaki [ ] joker sanılmasın (AutoCAD katman adında * ? olamaz)."""
    return re.sub(r"([\[\]])", r"[\1]", ad)


def ayar_metni(token: str, kullanicilar: list[int], klasor: Path | str, varsayilan: str | None,
               secimler: dict[str, tuple[str, str | None] | None], asistan_adi: str = "Jarvis") -> str:
    kisayollar = {}
    for ad, secim in secimler.items():
        if not secim or not secim[0]:
            continue
        katman, tur = secim
        etiket, kelimeler, _ = NESNELER[ad]
        k = {"anahtar_kelimeler": kelimeler, "katman": _joker_kacir(katman)}
        if tur:
            k["tur"] = tur
        k["etiket"] = etiket
        kisayollar[ad] = k
    ad = asistan_adi_temizle(asistan_adi)
    veri = {
        "asistan_adi": ad if not asistan_adi_hatasi(ad) else VARSAYILAN_AD,
        "bot_token": token.strip(),
        "izinli_kullanicilar": [int(k) for k in kullanicilar],
        "cizim_klasoru": str(Path(klasor)).replace("\\", "/") if not str(klasor).startswith("\\\\") else str(klasor),
        "varsayilan_cizim": varsayilan or "",
        "kisayollar": kisayollar,
    }
    bas = ("# Jarvis ayarları: kurulum sihirbazı yazdı. Değiştirmek için 'Jarvis ayarları'nı yeniden çalıştır\n"
           "# ya da bu dosyayı Not Defteri ile düzenle. Bot anahtarı bu bilgisayarda kalır, kimseyle paylaşma.\n")
    return bas + yaml.safe_dump(veri, allow_unicode=True, sort_keys=False, default_flow_style=False)


def yaz(yol: Path, metin: str) -> None:
    """Ayar dosyasını yaz; eskisi varsa .yedek olarak sakla."""
    yol.parent.mkdir(parents=True, exist_ok=True)
    if yol.exists():
        shutil.copy2(yol, yol.with_name(yol.name + ".yedek"))
    gecici = yol.with_name(yol.name + ".yeni")
    gecici.write_text(metin, encoding="utf-8")
    gecici.replace(yol)


def kisi_adi(kimden: dict) -> str:
    ad = " ".join(x for x in (kimden.get("first_name"), kimden.get("last_name")) if x)
    if kimden.get("username"):
        ad = f"{ad} (@{kimden['username']})" if ad else f"@{kimden['username']}"
    return ad or str(kimden.get("id"))


# Kurulumda gösterilen ve "Okudum, onaylıyorum" ile kabul edilen bilgilendirme.
# paket/BILGILENDIRME.txt aynı metni taşır (Inno Setup kabul sayfası); test ikisini eşit tutar.
BILGILENDIRME = """\
• AutoCAD'i açar ve seçtiğin klasördeki çizimleri okur. Her sayımda çizimin KOPYASINI geçici klasöre alıp salt okunur açar; asıl dosyaya yazmaz, kaydetmez, silmez.
• Sayım sonucunu gösterirken AutoCAD penceresinin ekran görüntüsünü alır ve Telegram'a gönderir. AutoCAD öne gelemezse görüntü göndermez; başka pencerelerin görüntüsünü almaz.
• İnternette yalnız Telegram'a (api.telegram.org) bağlanır. Sayım sonucu, ekran görüntüsü ve çizim adları dışında hiçbir bilgi gönderilmez; çizim dosyaları ve bilgisayardaki diğer dosyalar hiçbir yere gitmez. Yapay zekâ servisi kullanmaz.
• Botu yalnız senin izin verdiğin Telegram kullanıcıları kullanabilir; onlar bu bilgisayarda AutoCAD'e sayım yaptırabilir ve çizim adlarını görebilir.
• Bot anahtarını kimseyle paylaşma: anahtarı ele geçiren botu kendi adına kullanabilir (izinli kişi listesi yine de sayım yaptırmasını engeller).
• Ayarlar bu bilgisayarda (%APPDATA%\Jarvis) durur. İstersen Windows açılışına kısayol ekler.
• Açık kaynaklıdır (MIT lisansı), olduğu gibi sunulur, hiçbir garanti verilmez. Önemli işlerde sayıları çizimden kontrol et.
• Kaldırmak için: Ayarlar > Uygulamalar > Jarvis > Kaldır.
"""
