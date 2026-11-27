"""Botun ana döngüsü. Çalıştır: python -m jarvis [ayarlar.yaml] ya da Jarvis.exe"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import requests

from .ayarlar import AyarHatasi, yukle
from .bot import Bot
from .telegram import Telegram, TelegramHatasi
from .yollar import ayar_yolu, paketli


def _bekle_kapat(kod: int) -> int:
    """Exe'de pencere hemen kapanmasın, kullanıcı hatayı okuyabilsin."""
    if paketli():
        try:
            input("\nKapatmak için Enter'a bas.")
        except EOFError:
            pass
    return kod


def main(argv: list[str]) -> int:
    yol = Path(argv[1]) if len(argv) > 1 else ayar_yolu()
    if paketli() and not yol.is_file():
        print("Jarvis henüz ayarlanmamış. Başlat menüsünden 'Jarvis ayarları'nı çalıştır.")
        return _bekle_kapat(2)
    try:
        ayarlar = yukle(yol)
    except AyarHatasi as e:
        print(f"[Ayar hatası] {e}")
        return _bekle_kapat(2)

    if sys.platform == "win32":
        from .kurulum.sistem import tek_kopya_kilidi
        kilit = tek_kopya_kilidi()  # noqa: F841  (süreç boyunca açık kalmalı)
        if kilit is None:
            print("Jarvis zaten çalışıyor (görev çubuğuna bak). İkinci kopya açılmadı.")
            return _bekle_kapat(4)

    tg = Telegram(ayarlar.bot_token)
    bekleme = 5
    while True:  # Windows açılışında internet birkaç saniye geç gelir: bekle, vazgeçme
        try:
            ben = tg.ben()
            break
        except TelegramHatasi as e:
            print(f"[Telegram] Bot anahtarı kabul edilmedi: {e}. 'Jarvis ayarları'ndan anahtarı yeniden gir.")
            return _bekle_kapat(3)
        except requests.RequestException:
            print(f"[Telegram] İnternete ulaşamadım; {bekleme} sn sonra yeniden denenecek.")
            time.sleep(bekleme)
            bekleme = min(bekleme * 2, 60)

    bot = Bot(ayarlar, gonder=tg.gonder, foto=tg.foto)
    print(f"{ayarlar.asistan_adi} hazır: @{ben.get('username')}  (çizim klasörü: {ayarlar.cizim_klasoru})")
    print("Telegram'dan bota yaz. Kapatmak için bu pencereyi kapat ya da Ctrl+C.")
    bekleme = 1
    while True:
        try:
            for m in tg.mesajlar():
                metin = (m.get("text") or "")[:80]
                print(f"[{time.strftime('%H:%M:%S')}] {m.get('from', {}).get('id')}: {metin}")
                try:
                    bot.isle(m)
                except Exception as e:  # tek mesaj botu düşürmesin
                    print(f"[hata] {e!r}")
            bekleme = 1
        except KeyboardInterrupt:
            print("Kapatıldı.")
            return 0
        except (TelegramHatasi, requests.RequestException) as e:
            print(f"[Telegram] {e}; {bekleme} sn sonra yeniden denenecek.")
            time.sleep(bekleme)
            bekleme = min(bekleme * 2, 60)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
