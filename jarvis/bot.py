"""Telegram mesajı -> komut -> AutoCAD sayımı -> cevap. Telegram'dan bağımsız (gönderici dışarıdan verilir)."""
from __future__ import annotations

import threading
import traceback
from pathlib import Path
from typing import Callable

from . import autocad
from .autocad import SayimHatasi, Sonuc
from .ayarlar import VARSAYILAN_AD, Ayarlar
from .komut import coz, sadele

YARDIM_SABLON = """Ben {ad}. Ofisteki AutoCAD'de çizimini açıp sayarım. Asıl dosyana dokunmam, kopyasını salt okunur açarım.

Örnek:
• kapıları say
• kaç pencere var
• DUVAR katmanını say
• PENCERE-90 bloklarını say
• /say katman=KAPI* tur=ARC

Çizim seçmek için:
/cizimler  çizimleri listeler
/cizim 2   2. çizimi seçer (adı da yazabilirsin: /cizim zemin)"""


def yardim_metni(ad: str = VARSAYILAN_AD) -> str:
    return YARDIM_SABLON.replace("{ad}", ad)


YARDIM = yardim_metni()

UZANTILAR = (".dwg", ".dxf")


class Bot:
    def __init__(self, ayarlar: Ayarlar, gonder: Callable[[int, str], None],
                 foto: Callable[[int, Path, str], None], sayici: Callable = None, arka_plan: bool = True):
        self.ayarlar = ayarlar
        self.gonder, self.foto = gonder, foto
        self.sayici = sayici or autocad.say
        self.arka_plan = arka_plan
        self._kilit = threading.Lock()
        self._secili: dict[int, str] = {}
        self.yardim = yardim_metni(getattr(ayarlar, "asistan_adi", None) or VARSAYILAN_AD)

    # ---------- çizimler ----------
    def cizimler(self) -> list[Path]:
        klasor = self.ayarlar.cizim_klasoru
        try:
            return sorted((p for p in klasor.iterdir() if p.suffix.lower() in UZANTILAR and p.is_file()),
                          key=lambda p: sadele(p.name))
        except OSError:
            return []

    def _liste_metni(self, sohbet: int) -> str:
        c = self.cizimler()
        if not c:
            return f"Çizim klasöründe DWG yok: {self.ayarlar.cizim_klasoru}"
        secili = self._secili.get(sohbet)
        satir = [f"{i}. {p.name}{'  ✓' if p.name == secili else ''}" for i, p in enumerate(c, 1)]
        return "Çizimler:\n" + "\n".join(satir) + "\n\nSeçmek için: /cizim <numara>"

    def _cizim_sec(self, sohbet: int, arg: str) -> str:
        c = self.cizimler()
        arg = arg.strip()
        bulunan = None
        if arg.isdigit() and 1 <= int(arg) <= len(c):
            bulunan = c[int(arg) - 1]
        elif arg:
            adaylar = [p for p in c if sadele(arg) in sadele(p.name)]
            if len(adaylar) == 1:
                bulunan = adaylar[0]
            elif len(adaylar) > 1:
                return "Birden fazla çizim uyuyor, numarayla seç:\n" + "\n".join(
                    f"{c.index(p) + 1}. {p.name}" for p in adaylar)
        if not bulunan:
            return "O çizimi bulamadım.\n\n" + self._liste_metni(sohbet)
        self._secili[sohbet] = bulunan.name
        return f"Tamam, {bulunan.name} seçili. Şimdi ne sayayım? (örnek: kapıları say)"

    def _hangi_cizim(self, sohbet: int) -> Path | None:
        klasor = self.ayarlar.cizim_klasoru
        for ad in (self._secili.get(sohbet), self.ayarlar.varsayilan_cizim):
            if ad and (klasor / ad).is_file():
                return klasor / ad
        c = self.cizimler()
        return c[0] if len(c) == 1 else None

    # ---------- mesaj ----------
    def isle(self, mesaj: dict) -> None:
        metin = (mesaj.get("text") or "").strip()
        kim = (mesaj.get("from") or {}).get("id")
        sohbet = (mesaj.get("chat") or {}).get("id", kim)
        if not metin or sohbet is None:
            return
        if kim not in self.ayarlar.izinli_kullanicilar:
            self.gonder(sohbet, f"Bu botu kullanma yetkin yok. Kullanıcı numaran: {kim}\n"
                                "Botun sahibiysen Başlat menüsünden 'Jarvis ayarları'nı aç ve bu numarayı ekle "
                                "(ya da ayarlar.yaml > izinli_kullanicilar listesine yazıp Jarvis'i yeniden başlat).")
            return

        komut, _, arg = metin.partition(" ")
        komut = sadele(komut.split("@")[0])
        if komut in ("/start", "/yardim", "/help"):
            return self.gonder(sohbet, self.yardim)
        if komut == "/cizimler":
            return self.gonder(sohbet, self._liste_metni(sohbet))
        if komut == "/cizim":
            return self.gonder(sohbet, self._cizim_sec(sohbet, arg) if arg.strip() else self._liste_metni(sohbet))

        istek = coz(metin, self.ayarlar.kisayollar)
        if istek is None:
            return self.gonder(sohbet, "Anlamadım. " + self.yardim.split("\n\n", 1)[1])
        cizim = self._hangi_cizim(sohbet)
        if cizim is None:
            return self.gonder(sohbet, "Önce hangi çizimde sayacağımı seç.\n\n" + self._liste_metni(sohbet))
        if not self._kilit.acquire(blocking=False):
            return self.gonder(sohbet, "Bir sayım sürüyor, bitince tekrar yaz.")

        self.gonder(sohbet, f"Sayıyorum: {cizim.name}. Sonucu buraya yazacağım.")
        if self.arka_plan:
            threading.Thread(target=self._say, args=(sohbet, cizim, istek), daemon=True).start()
        else:
            self._say(sohbet, cizim, istek)

    def _say(self, sohbet, cizim, istek):
        try:
            s: Sonuc = self.sayici(cizim, istek)
            metin = sonuc_metni(s, istek.etiket)
            self.gonder(sohbet, metin)
            if s.ekran:
                self.foto(sohbet, s.ekran, f"{s.toplam} {istek.etiket} seçili")
        except SayimHatasi as e:
            self.gonder(sohbet, str(e))
        except Exception as e:
            traceback.print_exc()
            self.gonder(sohbet, f"Beklenmeyen bir hata oldu: {e!r}. AutoCAD açık ve boşta mı?")
        finally:
            self._kilit.release()


def sonuc_metni(s: Sonuc, etiket: str) -> str:
    kirilim = ""
    if len(s.kirilim) > 1 or (etiket == "nesne" and s.kirilim):
        kirilim = " (" + ", ".join(f"{k}: {v}" for k, v in sorted(s.kirilim.items(), key=lambda x: -x[1])) + ")"
    return f"{s.cizim}: {s.toplam} {etiket} saydım{kirilim}. Süre: {s.sure:.0f} sn."
