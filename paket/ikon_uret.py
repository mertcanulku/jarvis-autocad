"""Jarvis ikonunu (jarvis/kurulum/web/jarvis.ico) sihirbazdaki logo çizgisiyle üretir.
Logo (index.html, viewBox 48): mor→turkuaz yuvarlak kare, soluk halka, J kancası, sağ üstte nokta.
Çalıştır: .venv\\Scripts\\python paket\\ikon_uret.py [önizleme.png]   (yalnız ikon değişirse; .ico depoda durur)
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

KOK = Path(__file__).resolve().parent.parent
HEDEF = KOK / "jarvis" / "kurulum" / "web" / "jarvis.ico"
BOYUTLAR = (16, 20, 24, 32, 40, 48, 64, 128, 256)
ALT, UST = (0x81, 0x8C, 0xF8), (0x22, 0xD3, 0xEE)


def _gecis(n: int) -> Image.Image:
    """Sol üstten sağ alta mor→turkuaz geçiş."""
    yatay = Image.linear_gradient("L").rotate(90).resize((n, n))  # soldan sağa 0→255
    dikey = Image.linear_gradient("L").resize((n, n))             # yukarıdan aşağı 0→255
    t = Image.blend(yatay, dikey, 0.5)
    kanallar = [t.point(lambda v, a=a, b=b: round(a + (b - a) * v / 255)) for a, b in zip(ALT, UST)]
    return Image.merge("RGB", kanallar).convert("RGBA")


def ciz(boyut: int, n: int = 1024) -> Image.Image:
    s = n / 48  # logo 48 birimlik
    kucuk = boyut <= 24  # küçükte ince halka gürültü yapar; çizgiler kalınlaşır, kenar boşluğu daralır
    pay = 0.5 if kucuk else 1.5
    maske = Image.new("L", (n, n), 0)
    ImageDraw.Draw(maske).rounded_rectangle([pay * s, pay * s, (48 - pay) * s, (48 - pay) * s],
                                            radius=(12 if kucuk else 13.5) * s, fill=255)
    resim = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    resim.paste(_gecis(n), (0, 0), maske)

    ust = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(ust)
    beyaz = (255, 255, 255, 255)
    if not kucuk:
        d.ellipse([10 * s, 10 * s, 38 * s, 38 * s], outline=(255, 255, 255, 80), width=round(2 * s))
    kal = (5.4 if kucuk else 4.4) * s
    # J: dikey çizgi (28,13.5)->(28,27), sonra merkez (21.5,26.94) r=6.5 yay 0.5°->147.8° (saat yönü)
    d.line([(28 * s, 13.5 * s), (28 * s, 27 * s)], fill=beyaz, width=round(kal))
    r, mx, my = 6.5 * s, 21.5 * s, 26.94 * s
    d.arc([mx - r - kal / 2, my - r - kal / 2, mx + r + kal / 2, my + r + kal / 2], 0, 148, fill=beyaz,
          width=round(kal))
    uc = (21.5 + 6.5 * math.cos(math.radians(147.8)), 26.94 + 6.5 * math.sin(math.radians(147.8)))
    for x, y in ((28, 13.5), uc):  # yuvarlak uçlar
        d.ellipse([x * s - kal / 2, y * s - kal / 2, x * s + kal / 2, y * s + kal / 2], fill=beyaz)
    nr = (3.8 if kucuk else 3.2) * s
    d.ellipse([35.5 * s - nr, 12.5 * s - nr, 35.5 * s + nr, 12.5 * s + nr], fill=beyaz)
    return Image.alpha_composite(resim, ust).resize((boyut, boyut), Image.LANCZOS)


def main() -> int:
    buyuk = ciz(256)
    resimler = [ciz(b, 512) if b <= 24 else buyuk.resize((b, b), Image.LANCZOS) for b in BOYUTLAR]
    HEDEF.parent.mkdir(parents=True, exist_ok=True)
    resimler[-1].save(HEDEF, format="ICO", sizes=[(b, b) for b in BOYUTLAR], append_images=resimler[:-1])
    if len(sys.argv) > 1:  # önizleme: tüm boyutlar yan yana
        on = Image.new("RGBA", (sum(BOYUTLAR) + 10 * len(BOYUTLAR), 256), (240, 240, 240, 255))
        x = 0
        for r in resimler:
            on.alpha_composite(r, (x, 0))
            x += r.width + 10
        on.save(sys.argv[1])
    print(f"Yazıldı: {HEDEF}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
