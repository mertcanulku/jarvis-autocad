"""Çalıştır: python -m jarvis [ayarlar.yaml]"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import requests

from .ayarlar import AyarHatasi, yukle
from .bot import Bot
from .telegram import Telegram, TelegramHatasi


def main(argv: list[str]) -> int:
    yol = Path(argv[1]) if len(argv) > 1 else Path("ayarlar.yaml")
    try:
        ayarlar = yukle(yol)
    except AyarHatasi as e:
        print(f"[Ayar hatası] {e}")
        return 2

    tg = Telegram(ayarlar.bot_token)
    try:
        ben = tg.ben()
    except (TelegramHatasi, requests.RequestException) as e:
        print(f"[Telegram] Bağlanamadım: {e}. bot_token doğru mu, internet var mı?")
        return 3

    bot = Bot(ayarlar, gonder=tg.gonder, foto=tg.foto)
    print(f"Jarvis hazır: @{ben.get('username')}  (çizim klasörü: {ayarlar.cizim_klasoru})")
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
