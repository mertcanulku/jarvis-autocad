"""Telegram Bot API, yalnız ihtiyacımız olan kadarı (long-polling, mesaj, fotoğraf)."""
from __future__ import annotations

import time
from pathlib import Path

import requests


class TelegramHatasi(Exception):
    pass


class Telegram:
    def __init__(self, token: str):
        self._url = f"https://api.telegram.org/bot{token}/"
        self._oturum = requests.Session()
        self._sira = 0

    def _cagir(self, yontem: str, zaman_asimi: float = 30, **kw):
        r = self._oturum.post(self._url + yontem, timeout=zaman_asimi, **kw)
        try:
            veri = r.json()
        except ValueError as e:
            raise TelegramHatasi(f"{yontem}: HTTP {r.status_code}") from e
        if not veri.get("ok"):
            raise TelegramHatasi(f"{yontem}: {veri.get('description', r.status_code)}")
        return veri["result"]

    def ben(self) -> dict:
        return self._cagir("getMe")

    def mesajlar(self, bekle: int = 50) -> list[dict]:
        sonuc = self._cagir("getUpdates", zaman_asimi=bekle + 10,
                            data={"offset": self._sira, "timeout": bekle, "allowed_updates": '["message"]'})
        for g in sonuc:
            self._sira = max(self._sira, g["update_id"] + 1)
        return [g["message"] for g in sonuc if "message" in g]

    def onayla(self) -> None:
        """Okunan mesajları Telegram'a "alındı" de: sonradan başlayan bot onları yeniden işlemesin."""
        if self._sira:
            self._cagir("getUpdates", zaman_asimi=15, data={"offset": self._sira, "timeout": 0})

    def webhook_kaldir(self) -> None:
        """Bot daha önce başka bir yerde webhook ile kullanıldıysa getUpdates çalışmaz."""
        self._cagir("deleteWebhook", zaman_asimi=15)

    def gonder(self, sohbet: int, metin: str) -> None:
        for parca in [metin[i:i + 4000] for i in range(0, len(metin), 4000)] or [""]:
            self._dene(lambda p=parca: self._cagir("sendMessage", data={"chat_id": sohbet, "text": p}))

    def foto(self, sohbet: int, yol: Path, aciklama: str = "") -> None:
        def gonder():
            with open(yol, "rb") as f:
                self._cagir("sendPhoto", zaman_asimi=60, data={"chat_id": sohbet, "caption": aciklama[:1000]},
                            files={"photo": f})
        self._dene(gonder)

    @staticmethod
    def _dene(is_, kez: int = 3):
        for i in range(kez):
            try:
                return is_()
            except (requests.RequestException, TelegramHatasi):
                if i == kez - 1:
                    raise
                time.sleep(2 * (i + 1))
