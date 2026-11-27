"""Kurulum sihirbazı ekranları (tkinter). Uzun işler iş parçacığında; arayüz donmaz."""
from __future__ import annotations

import queue
import sys
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from .. import yollar
from ..ayarlar import VARSAYILAN_AD, AyarHatasi, asistan_adi_hatasi, asistan_adi_temizle, yukle
from . import mantik, sistem

BASLIK = "Jarvis kurulumu"
ATLA = "(atla, sayma)"
TURLER = [("hepsi", None), ("blok", "INSERT"), ("yay", "ARC"), ("çoklu çizgi", "LWPOLYLINE"),
          ("daire", "CIRCLE"), ("çizgi", "LINE")]
TUR_GORUNEN = {kod: ad for ad, kod in TURLER}
TUR_KOD = {ad: kod for ad, kod in TURLER}
BILGILENDIRME = mantik.BILGILENDIRME
YESIL, TURUNCU, KIRMIZI, GRI = "#1a7f37", "#b35900", "#c62828", "#666666"


class Sihirbaz(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(BASLIK)
        ikon = Path(__file__).resolve().parent / "web" / "jarvis.ico"
        if ikon.is_file():
            try:
                self.iconbitmap(default=str(ikon))  # köşede ve görev çubuğunda Python tüyü yerine Jarvis
            except tk.TclError:
                pass
        self.geometry("780x660")
        self.minsize(700, 560)
        stil = ttk.Style(self)
        if "vista" in stil.theme_names():
            stil.theme_use("vista")
        self.option_add("*Font", ("Segoe UI", 10))
        stil.configure("Baslik.TLabel", font=("Segoe UI", 15, "bold"))
        stil.configure("Not.TLabel", foreground=GRI)

        self._q: queue.Queue = queue.Queue()
        self.acad: sistem.AcadIsci | None = None
        self.dinleyici: sistem.KisiDinleyici | None = None

        # durum
        self.asistan_adi = tk.StringVar(value=VARSAYILAN_AD)
        self.token = tk.StringVar()
        self.dogrulanan_token = ""
        self.bot_adi = ""
        self.kisiler: dict[int, tuple[str, tk.BooleanVar]] = {}
        self.klasor = tk.StringVar()
        self.varsayilan = tk.StringVar()
        self.baslangic = tk.BooleanVar(value=True)
        self.simdi_baslat = tk.BooleanVar(value=True)
        self.onay = tk.BooleanVar(value=False)
        self.secim_katman = {ad: tk.StringVar(value=ATLA) for ad in mantik.NESNELER}
        self.secim_tur = {ad: tk.StringVar(value="hepsi") for ad in mantik.NESNELER}
        self.secim_ozet = {ad: tk.StringVar() for ad in mantik.NESNELER}
        self._eski_ayarlari_yukle()

        # iskelet
        self.govde = ttk.Frame(self, padding=(24, 18, 24, 6))
        self.govde.pack(fill="both", expand=True)
        alt = ttk.Frame(self, padding=(24, 8, 24, 16))
        alt.pack(fill="x")
        self.adim_yazisi = ttk.Label(alt, style="Not.TLabel")
        self.adim_yazisi.pack(side="left")
        ttk.Button(alt, text="İptal", command=self._iptal).pack(side="right")
        self.ileri_d = ttk.Button(alt, text="İleri ›", command=self._ileri)
        self.ileri_d.pack(side="right", padx=8)
        self.geri_d = ttk.Button(alt, text="‹ Geri", command=self._geri)
        self.geri_d.pack(side="right")

        self.sayfalar = [
            (self.s_hosgeldin, self.k_hosgeldin, None),
            (self.s_bot, self.k_bot, None),
            (self.s_kisiler, self.k_kisiler, self._dinlemeyi_durdur),
            (self.s_klasor, self.k_klasor, None),
            (self.s_katmanlar, None, None),
            (self.s_baslangic, None, None),
            (self.s_bitti, None, None),
        ]
        self.sira = 0
        self._goster()
        self.protocol("WM_DELETE_WINDOW", self._iptal)
        self.after(150, self._yokla)

    # ---------- altyapı ----------
    def _eski_ayarlari_yukle(self):
        """Sihirbaz yeniden açılırsa eski ayarlar dolu gelsin."""
        try:
            a = yukle(yollar.ayar_yolu(), kontrol_et=False)
        except AyarHatasi:
            return
        self.asistan_adi.set(a.asistan_adi)
        self.token.set(a.bot_token)
        for k in a.izinli_kullanicilar:
            self.kisiler[k] = (str(k), tk.BooleanVar(value=True))
        if str(a.cizim_klasoru) not in (".", ""):
            self.klasor.set(str(a.cizim_klasoru))
        self.varsayilan.set(a.varsayilan_cizim or "")
        for ad, k in a.kisayollar.items():
            if ad in self.secim_katman and k.katman:
                self.secim_katman[ad].set(k.katman.replace("[[]", "[").replace("[]]", "]"))
                self.secim_tur[ad].set(TUR_GORUNEN.get(k.tur, (k.tur or "hepsi").lower()))

    def arka(self, fonk, tamam, *arg):
        """fonk(*arg) iş parçacığında; tamam(sonuç ya da Exception) arayüzde."""
        def calis():
            try:
                s = fonk(*arg)
            except Exception as e:
                s = e
            self._q.put((tamam, s))
        threading.Thread(target=calis, daemon=True).start()

    def _yokla(self):
        try:
            while True:
                tamam, s = self._q.get_nowait()
                tamam(s)
        except queue.Empty:
            pass
        if self.dinleyici:
            try:
                while True:
                    self._kisi_geldi(self.dinleyici.kuyruk.get_nowait())
            except queue.Empty:
                pass
        if self.acad:
            try:
                while True:
                    etiket, s = self.acad.sonuclar.get_nowait()
                    self._acad_sonucu(etiket, s)
            except queue.Empty:
                pass
        self.after(150, self._yokla)

    def _temizle(self):
        for w in self.govde.winfo_children():
            w.destroy()

    def _baslik(self, metin, alt=None):
        ttk.Label(self.govde, text=metin, font=("Segoe UI", 15, "bold")).pack(anchor="w")
        if alt:
            ttk.Label(self.govde, text=alt, wraplength=700, justify="left").pack(anchor="w", pady=(6, 10))

    def _paragraf(self, ust, metin, **kw):
        lbl = ttk.Label(ust, text=metin, wraplength=700, justify="left", **kw)
        lbl.pack(anchor="w", pady=2)
        return lbl

    def _goster(self):
        self._temizle()
        self.sayfalar[self.sira][0]()
        son = self.sira == len(self.sayfalar) - 1
        self.ileri_d.config(text="Bitir ✓" if son else "İleri ›")
        self.geri_d.state(["disabled"] if self.sira == 0 else ["!disabled"])
        self.adim_yazisi.config(text=f"Adım {self.sira + 1} / {len(self.sayfalar)}")

    def _ileri(self):
        _, kontrol, cikis = self.sayfalar[self.sira]
        if kontrol:
            hata = kontrol()
            if hata:
                messagebox.showwarning(BASLIK, hata, parent=self)
                return
        if cikis:
            cikis()
        if self.sira == len(self.sayfalar) - 1:
            return self._bitir()
        self.sira += 1
        self._goster()

    def _geri(self):
        cikis = self.sayfalar[self.sira][2]
        if cikis:
            cikis()
        self.sira = max(0, self.sira - 1)
        self._goster()

    def _iptal(self):
        if messagebox.askyesno(BASLIK, "Kurulumdan çıkılsın mı? Hiçbir ayar kaydedilmez.", parent=self):
            self._kapanis()

    def _kapanis(self):
        self._dinlemeyi_durdur()
        if self.acad:
            self.acad.bitir()
        self.destroy()

    # ---------- 1. hoş geldin ----------
    def s_hosgeldin(self):
        self._baslik("Jarvis'e hoş geldin",
                     "Jarvis, Telegram'dan yazdığın soruyu bu bilgisayardaki AutoCAD'e sordurur: "
                     "\"kapıları say\" dersin, birkaç saniye sonra sayı ve çizimin görüntüsü telefonuna gelir. "
                     "Bu sihirbaz 5 dakikada kurar. Yanında telefonun (Telegram yüklü) olsun.")
        bilgi = ttk.LabelFrame(self.govde, text="Kurmadan önce oku: Jarvis bu bilgisayarda neye erişir?", padding=10)
        bilgi.pack(fill="x", pady=(4, 4))
        metin = tk.Text(bilgi, height=12, wrap="word", relief="flat", background=self.cget("background"),
                        font=("Segoe UI", 9))
        kaydir = ttk.Scrollbar(bilgi, command=metin.yview)
        metin.config(yscrollcommand=kaydir.set)
        metin.insert("1.0", BILGILENDIRME)
        metin.config(state="disabled")
        kaydir.pack(side="right", fill="y")
        metin.pack(side="left", fill="x", expand=True)
        ttk.Checkbutton(self.govde, text="Okudum, anladım; Jarvis'in bu bilgisayarda yukarıdakileri yapmasına "
                                         "onay veriyorum.", variable=self.onay).pack(anchor="w", pady=(4, 0))
        durum, urun = sistem.autocad_durumu()
        kutu = ttk.LabelFrame(self.govde, text="AutoCAD kontrolü", padding=12)
        kutu.pack(fill="x", pady=12)
        if durum == "var":
            self._paragraf(kutu, f"✓ {urun} bulundu.", foreground=YESIL)
        elif durum == "lt":
            self._paragraf(kutu, f"⚠ {urun} bulundu. AutoCAD LT dışarıdan komut almaz, Jarvis LT ile çalışmaz. "
                                 "Tam AutoCAD (2018 ve sonrası) gerekir.", foreground=KIRMIZI)
        else:
            self._paragraf(kutu, "⚠ Bu bilgisayarda AutoCAD bulamadım. Kuruluma devam edebilirsin ama sayım için "
                                 "tam AutoCAD (LT değil) gerekir.", foreground=TURUNCU)

    def k_hosgeldin(self):
        if not self.onay.get():
            return "Devam etmek için bilgilendirmeyi okuyup \"Okudum, onaylıyorum\" kutusunu işaretle."
        return None

    # ---------- 2. bot ----------
    def s_bot(self):
        self._baslik("1. Telegram botunu aç",
                     "Jarvis sana kendi Telegram botun üzerinden cevap verir. Botu Telegram'ın resmi aracı "
                     "BotFather ile 1 dakikada açarsın, ücretsizdir:")
        adimlar = ttk.Frame(self.govde)
        adimlar.pack(fill="x")
        for metin in (
            "① Telegram'da aramaya BotFather yaz, mavi tikli olanı aç (ya da aşağıdaki düğmeye bas) ve Başlat'a dokun.",
            "② /newbot yaz. Bota bir ad ver (ör. Ofis Jarvis).",
            "③ Sonu bot ile biten bir kullanıcı adı ver (ör. ofis_jarvis_bot). Alınmışsa başka bir ad dene.",
            "④ BotFather sana 123456789:AAH... biçiminde uzun bir anahtar verir. Kopyala, aşağıya yapıştır. "
            "Bu anahtar botunun şifresidir, kimseyle paylaşma.",
        ):
            self._paragraf(adimlar, metin)
        ttk.Button(self.govde, text="BotFather'ı aç", command=lambda: webbrowser.open("https://t.me/BotFather")
                   ).pack(anchor="w", pady=(6, 8))
        self._gorseller()

        satir = ttk.Frame(self.govde)
        satir.pack(fill="x", pady=(8, 2))
        ttk.Label(satir, text="Bot anahtarı:").pack(side="left")
        giris = ttk.Entry(satir, textvariable=self.token, width=58)
        giris.pack(side="left", padx=8, fill="x", expand=True)
        ttk.Button(satir, text="Doğrula", command=self._dogrula).pack(side="left")
        self.bot_durum = self._paragraf(self.govde, "")
        if self.dogrulanan_token and self.dogrulanan_token == self.token.get().strip():
            self.bot_durum.config(text=f"✓ Bağlandı: @{self.bot_adi}", foreground=YESIL)
        giris.focus_set()

    def _gorseller(self):
        resimler = sorted(yollar.gorsel_klasoru().glob("botfather_*.png"))
        if not resimler:
            return
        try:
            from PIL import Image, ImageTk
        except ImportError:
            return
        sira = ttk.Frame(self.govde)
        sira.pack(anchor="w", pady=4)
        self._resim_ref = []
        for yol in resimler[:4]:
            r = Image.open(yol)
            r.thumbnail((165, 150))
            foto = ImageTk.PhotoImage(r)
            self._resim_ref.append(foto)
            lbl = ttk.Label(sira, image=foto, cursor="hand2")
            lbl.pack(side="left", padx=(0, 8))
            lbl.bind("<Button-1>", lambda _e, y=yol: webbrowser.open(y.as_uri()))

    def _dogrula(self):
        t = self.token.get().strip()
        self.token.set(t)
        if not mantik.token_bicimi_dogru(t):
            self.bot_durum.config(text="Anahtar 123456789:AAH... biçiminde olmalı. BotFather'ın verdiği "
                                       "satırın tamamını kopyaladığından emin ol.", foreground=KIRMIZI)
            return
        self.bot_durum.config(text="Telegram'a soruluyor...", foreground=GRI)

        def tamam(s):
            if isinstance(s, Exception):
                self.dogrulanan_token = ""
                return self._yaz(self.bot_durum, f"✗ {s}", KIRMIZI)
            self.dogrulanan_token, self.bot_adi = t, s.get("username", "")
            self._yaz(self.bot_durum, f"✓ Bağlandı: @{self.bot_adi} ({s.get('first_name', '')})", YESIL)
        self.arka(sistem.bot_dogrula, tamam, t)

    @staticmethod
    def _yaz(lbl, metin, renk):
        try:
            lbl.config(text=metin, foreground=renk)
        except tk.TclError:
            pass  # kullanıcı sayfayı değiştirdi

    def k_bot(self):
        if not self.dogrulanan_token or self.dogrulanan_token != self.token.get().strip():
            return "Önce bot anahtarını yapıştırıp \"Doğrula\"ya bas."
        return None

    # ---------- 3. kişiler ----------
    def s_kisiler(self):
        self._baslik("2. Kendini tanıt",
                     f"Şimdi telefonundan @{self.bot_adi} botuna \"merhaba\" yaz. Jarvis numaranı kendisi yakalar; "
                     "botu yalnız buradaki işaretli kişiler kullanabilir.\n"
                     "Ofisten başka biri de kullanacaksa o da şimdi yazsın.")
        ttk.Button(self.govde, text=f"@{self.bot_adi} botunu aç",
                   command=lambda: webbrowser.open(f"https://t.me/{self.bot_adi}")).pack(anchor="w")
        self.dinleme_durum = self._paragraf(self.govde, "⏳ Mesaj bekleniyor...", foreground=GRI)
        self.kisi_kutusu = ttk.LabelFrame(self.govde, text="Botu kullanabilecekler", padding=10)
        self.kisi_kutusu.pack(fill="x", pady=8)
        self._kisileri_ciz()
        el = ttk.Frame(self.govde)
        el.pack(fill="x", pady=4)
        ttk.Label(el, text="Numarayı biliyorsan elle ekle:", style="Not.TLabel").pack(side="left")
        self.el_numara = ttk.Entry(el, width=16)
        self.el_numara.pack(side="left", padx=6)
        ttk.Button(el, text="Ekle", command=self._elle_ekle).pack(side="left")

        self._dinlemeyi_durdur()
        self.dinleyici = sistem.KisiDinleyici(self.dogrulanan_token)
        self.dinleyici.baslat()

    def _kisileri_ciz(self):
        for w in self.kisi_kutusu.winfo_children():
            w.destroy()
        if not self.kisiler:
            ttk.Label(self.kisi_kutusu, text="Henüz kimse yok.", style="Not.TLabel").pack(anchor="w")
        for k, (ad, var) in self.kisiler.items():
            ttk.Checkbutton(self.kisi_kutusu, text=f"{ad}   (numara: {k})", variable=var).pack(anchor="w")

    def _kisi_geldi(self, kimden):
        if isinstance(kimden, str):
            return self._yaz(self.dinleme_durum, f"⚠ {kimden}", TURUNCU)
        k = int(kimden["id"])
        ad = mantik.kisi_adi(kimden)
        yeni = k not in self.kisiler or self.kisiler[k][0] == str(k)
        self.kisiler[k] = (ad, self.kisiler[k][1] if k in self.kisiler else tk.BooleanVar(value=True))
        if yeni:
            self._yaz(self.dinleme_durum, f"✓ {ad} yazdı. Başka kişi de yazabilir ya da İleri'ye bas.", YESIL)
            try:
                self._kisileri_ciz()
            except tk.TclError:
                pass
            from ..telegram import Telegram  # ayrı oturum: dinleyicinin bağlantısıyla çakışmasın
            self.arka(lambda: Telegram(self.dogrulanan_token).gonder(
                k, "👋 Seni tanıdım. Kurulum bitince sayım için buraya yazacaksın."), lambda _s: None)

    def _elle_ekle(self):
        metin = self.el_numara.get().strip()
        if not metin.isdigit():
            return messagebox.showwarning(BASLIK, "Kullanıcı numarası yalnız rakamlardan oluşur.", parent=self)
        self.kisiler.setdefault(int(metin), (metin, tk.BooleanVar(value=True)))
        self.el_numara.delete(0, "end")
        self._kisileri_ciz()

    def _dinlemeyi_durdur(self):
        if self.dinleyici:
            self.dinleyici.durdur()
            self.dinleyici = None

    def secili_kisiler(self) -> list[int]:
        return [k for k, (_, v) in self.kisiler.items() if v.get()]

    def k_kisiler(self):
        if not self.secili_kisiler():
            return "En az bir kişi seçili olmalı. Telefonundan bota \"merhaba\" yaz, birkaç saniye içinde listeye düşer."
        return None

    # ---------- 4. klasör ----------
    def s_klasor(self):
        self._baslik("3. Çizimlerin nerede?",
                     "DWG dosyalarının durduğu klasörü seç. Ağ klasörü de olur (\\\\sunucu\\proje\\planlar). "
                     "Telegram'dan /cizimler yazınca bu klasördeki çizimler listelenir.")
        satir = ttk.Frame(self.govde)
        satir.pack(fill="x", pady=8)
        ttk.Entry(satir, textvariable=self.klasor).pack(side="left", fill="x", expand=True)
        ttk.Button(satir, text="Klasör seç...", command=self._klasor_sec).pack(side="left", padx=(8, 0))
        self.klasor_durum = self._paragraf(self.govde, "")
        ttk.Label(self.govde, text="Sorulmadan kullanılacak çizim (isteğe bağlı):").pack(anchor="w", pady=(12, 2))
        self.varsayilan_kutu = ttk.Combobox(self.govde, textvariable=self.varsayilan, state="readonly", width=60)
        self.varsayilan_kutu.pack(anchor="w")
        self.klasor.trace_add("write", lambda *_: self._klasoru_say())
        self._klasoru_say()

    def _klasor_sec(self):
        yol = filedialog.askdirectory(parent=self, title="Çizim klasörünü seç", initialdir=self.klasor.get() or None)
        if yol:
            self.klasor.set(str(Path(yol)))

    def cizimler(self) -> list[str]:
        try:
            k = Path(self.klasor.get().strip())
            return sorted(p.name for p in k.iterdir() if p.suffix.lower() in (".dwg", ".dxf") and p.is_file())
        except OSError:
            return []

    def _klasoru_say(self):
        try:
            k = self.klasor.get().strip()
            if not k:
                return self.klasor_durum.config(text="")
            if not Path(k).is_dir():
                return self.klasor_durum.config(text="✗ Klasör bulunamadı.", foreground=KIRMIZI)
            c = self.cizimler()
            self.klasor_durum.config(text=f"✓ {len(c)} çizim bulundu." if c else
                                     "⚠ Bu klasörde DWG yok. Doğru klasör mü?",
                                     foreground=YESIL if c else TURUNCU)
            self.varsayilan_kutu.config(values=["(her seferinde sor)"] + c)
            if self.varsayilan.get() not in c:
                self.varsayilan.set("(her seferinde sor)")
        except tk.TclError:
            pass

    def k_klasor(self):
        if not Path(self.klasor.get().strip() or "\0").is_dir():
            return "Çizim klasörünü seç."
        return None

    # ---------- 5. katmanlar ----------
    def s_katmanlar(self):
        self._baslik("4. Neyi sayalım?",
                     "Her ofis katmanlara başka ad verir. Bir çizim seç, Jarvis katmanlarını okusun; "
                     "kapı, pencere ve kolonun hangi katmanda olduğunu seç. Böylece \"kapıları say\" "
                     "dediğinde neyi sayacağını bilir. Bilmediğini atla; \"DUVAR katmanını say\" gibi "
                     "her katmanı yine sayabilirsin.")
        satir = ttk.Frame(self.govde)
        satir.pack(fill="x", pady=6)
        c = self.cizimler()
        self.ornek_cizim = tk.StringVar(value=(self.varsayilan.get() if self.varsayilan.get() in c else
                                               (c[0] if c else "")))
        ttk.Combobox(satir, textvariable=self.ornek_cizim, values=c, state="readonly", width=45).pack(side="left")
        self.oku_d = ttk.Button(satir, text="Katmanları oku", command=self._katmanlari_oku)
        self.oku_d.pack(side="left", padx=8)
        self.katman_durum = self._paragraf(self.govde, "AutoCAD çizimin kopyasını salt okunur açar; birkaç saniye "
                                                       "sürebilir.", style="Not.TLabel")

        tablo = ttk.Frame(self.govde)
        tablo.pack(fill="x", pady=8)
        for i, baslik in enumerate(("", "Katman", "Ne sayılsın", "Katmanda ne var")):
            ttk.Label(tablo, text=baslik, style="Not.TLabel").grid(row=0, column=i, sticky="w", padx=4)
        self.katman_kutulari = {}
        for r, (ad, (etiket, _, _)) in enumerate(mantik.NESNELER.items(), start=1):
            ttk.Label(tablo, text=etiket.capitalize(), font=("Segoe UI", 10, "bold")).grid(row=r, column=0,
                                                                                          sticky="w", padx=4, pady=4)
            kutu = ttk.Combobox(tablo, textvariable=self.secim_katman[ad], values=[ATLA], width=26)
            kutu.grid(row=r, column=1, padx=4)
            kutu.bind("<<ComboboxSelected>>", lambda _e, a=ad: self._katman_degisti(a))
            self.katman_kutulari[ad] = kutu
            ttk.Combobox(tablo, textvariable=self.secim_tur[ad], values=[t for t, _ in TURLER],
                         state="readonly", width=12).grid(row=r, column=2, padx=4)
            ttk.Label(tablo, textvariable=self.secim_ozet[ad], style="Not.TLabel", wraplength=300
                      ).grid(row=r, column=3, sticky="w", padx=4)
        self._paragraf(self.govde, "İpucu: kapı blok değilse kanat yayı (yay) sayılır; kolon taranmışsa tarama ile "
                                   "kontur iki kez sayılmasın diye çoklu çizgi seçilir.", style="Not.TLabel")
        if getattr(self, "katmanlar", None):
            self._katman_listesi_hazir(self.katmanlar, tahmin=False)

    def _katmanlari_oku(self):
        cizim = self.ornek_cizim.get()
        if not cizim:
            return messagebox.showwarning(BASLIK, "Önce bir çizim seç.", parent=self)
        if not self.acad:
            self.acad = sistem.AcadIsci()
        self.oku_d.state(["disabled"])
        self.katman_durum.config(text="⏳ AutoCAD açılıyor ve çizim okunuyor... (ilk açılış 1 dakika sürebilir)",
                                 foreground=GRI)
        self.acad.is_ver("ac", sistem.AcadIsci.ac, Path(self.klasor.get().strip()) / cizim)

    def _acad_sonucu(self, etiket, s):
        if etiket == "ac":
            try:
                self.oku_d.state(["!disabled"])
            except tk.TclError:
                pass
            if isinstance(s, Exception):
                return self._yaz(self.katman_durum, f"✗ {s}  Katman adını kutuya elle de yazabilirsin.", KIRMIZI)
            self.katmanlar = s
            self._yaz(self.katman_durum, f"✓ {len(s)} katman okundu. Tahminleri kontrol et, gerekirse değiştir.",
                      YESIL)
            self._katman_listesi_hazir(s, tahmin=True)
        elif etiket.startswith("tur:"):
            ad, katman = etiket[4:].split("|", 1)
            if self.secim_katman[ad].get() != katman:
                return  # bu arada başka katman seçildi
            if isinstance(s, Exception):
                return self.secim_ozet[ad].set(f"okunamadı: {s}")
            self.secim_ozet[ad].set(mantik.tur_ozeti(s))
            self.secim_tur[ad].set(TUR_GORUNEN.get(mantik.tur_oner(ad, s), "hepsi"))

    def _katman_listesi_hazir(self, adlar, tahmin: bool):
        for ad, kutu in self.katman_kutulari.items():
            try:
                kutu.config(values=[ATLA] + adlar)
            except tk.TclError:
                return
            if tahmin:
                mevcut = self.secim_katman[ad].get()
                if mevcut == ATLA or mevcut not in adlar:
                    self.secim_katman[ad].set(mantik.katman_tahmin(adlar, ad) or ATLA)
                self._katman_degisti(ad)

    def _katman_degisti(self, ad):
        katman = self.secim_katman[ad].get()
        if katman == ATLA:
            self.secim_ozet[ad].set("")
            return
        if self.acad and getattr(self, "katmanlar", None) and katman in self.katmanlar:
            self.secim_ozet[ad].set("okunuyor...")
            self.acad.is_ver(f"tur:{ad}|{katman}", sistem.AcadIsci.turler, katman)

    def secimler(self) -> dict:
        s = {}
        for ad in mantik.NESNELER:
            katman = self.secim_katman[ad].get().strip()
            s[ad] = None if katman in ("", ATLA) else (katman, TUR_KOD.get(self.secim_tur[ad].get()))
        return s

    # ---------- 6. başlangıç ----------
    def s_baslangic(self):
        self._baslik("5. Kendiliğinden başlasın mı?",
                     "Jarvis ancak bu bilgisayar açıkken cevap verebilir. Windows açılınca kendiliğinden başlarsa "
                     "her sabah elle açman gerekmez; görev çubuğunda küçük bir pencere olarak durur.")
        ttk.Checkbutton(self.govde, text="Windows açılınca Jarvis kendiliğinden başlasın (önerilir)",
                        variable=self.baslangic).pack(anchor="w", pady=8)
        self._paragraf(self.govde, "Not: bilgisayar uykuya geçerse Jarvis de uyur. Ofis bilgisayarının mesai "
                                   "boyunca uyumaması için Windows Ayarları > Sistem > Güç bölümüne bak.",
                       style="Not.TLabel")
        if not yollar.jarvis_exe():
            self._paragraf(self.govde, "(Geliştirme modundasın: kısayol yalnız kurulu sürümde oluşturulur.)",
                           foreground=TURUNCU)

    # ---------- 7. bitti ----------
    def s_bitti(self):
        self._baslik("Hazır", "Bitir'e basınca ayarlar kaydedilir ve telefonuna deneme mesajı gider.")
        adk = ttk.LabelFrame(self.govde, text="Asistanın adı", padding=12)
        adk.pack(fill="x", pady=(4, 0))
        satir = ttk.Frame(adk)
        satir.pack(fill="x")
        ttk.Entry(satir, textvariable=self.asistan_adi, width=24).pack(side="left")
        ttk.Label(satir, text="  Telegram'da kendini bu adla tanıtır (istemezsen Jarvis kalsın).",
                  style="Not.TLabel").pack(side="left")
        self._paragraf(adk, "Telegram'da görünen bot adı ayrıdır: onu BotFather'da verdin (/setname ile değişir). "
                            "Bilgisayardaki program yine \"Jarvis\" adıyla durur.", style="Not.TLabel")
        ozet = ttk.LabelFrame(self.govde, text="Özet", padding=12)
        ozet.pack(fill="x", pady=8)
        kisiler = ", ".join(self.kisiler[k][0] for k in self.secili_kisiler())
        satirlar = [f"Bot: @{self.bot_adi}", f"Kullananlar: {kisiler}", f"Çizim klasörü: {self.klasor.get()}"]
        for ad, s in self.secimler().items():
            etiket = mantik.NESNELER[ad][0].capitalize()
            satirlar.append(f"{etiket}: " + (f"{s[0]} katmanı, {mantik.tur_adi(s[1])}" if s else "atlandı"))
        satirlar.append("Windows açılışında başlar" if self.baslangic.get() else "Elle başlatılır")
        for s in satirlar:
            self._paragraf(ozet, s)
        ttk.Checkbutton(self.govde, text="Jarvis'i şimdi başlat", variable=self.simdi_baslat).pack(anchor="w")
        self._paragraf(self.govde, f"Ayar dosyası: {yollar.ayar_yolu()}", style="Not.TLabel")

    def _bitir(self):
        ad = asistan_adi_temizle(self.asistan_adi.get()) or VARSAYILAN_AD
        hata = asistan_adi_hatasi(ad)
        if hata:
            return messagebox.showerror(BASLIK, f"Asistanın adı: {hata}", parent=self)
        self.ileri_d.state(["disabled"])
        varsayilan = self.varsayilan.get()
        metin = mantik.ayar_metni(self.dogrulanan_token, self.secili_kisiler(), self.klasor.get().strip(),
                                  varsayilan if varsayilan in self.cizimler() else None, self.secimler(), ad)
        try:
            mantik.yaz(yollar.ayar_yolu(), metin)
        except OSError as e:
            self.ileri_d.state(["!disabled"])
            return messagebox.showerror(BASLIK, f"Ayarlar kaydedilemedi: {e}", parent=self)

        uyarilar = []
        exe = yollar.jarvis_exe()
        try:
            if exe and self.baslangic.get():
                sistem.baslangica_ekle(exe)
            elif not self.baslangic.get():
                sistem.baslangictan_kaldir()
        except Exception as e:
            uyarilar.append(f"Başlangıç kısayolu oluşturulamadı: {e}")

        ornek = next((f"{mantik.NESNELER[a][0]}ları say".replace("pencereları", "pencereleri")
                      for a, s in self.secimler().items() if s), "/cizimler")
        uyarilar += sistem.deneme_mesaji(self.dogrulanan_token, self.secili_kisiler(), ornek, ad)

        if exe and self.simdi_baslat.get():
            try:
                sistem.botu_yeniden_baslat(exe)
            except Exception as e:
                uyarilar.append(f"Jarvis başlatılamadı: {e}")
        elif not exe and self.simdi_baslat.get():
            uyarilar.append("Geliştirme modu: botu jarvis.bat ile başlat.")

        mesaj = "Kurulum tamam. Telefonuna gelen mesaja bak ve ilk sorunu yaz."
        if uyarilar:
            mesaj += "\n\nDikkat:\n• " + "\n• ".join(uyarilar)
        messagebox.showinfo(BASLIK, mesaj, parent=self)
        self._kapanis()


def main() -> int:
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)  # yüksek çözünürlükte bulanık yazı olmasın
        except Exception:
            pass
        sistem.pencere_kimligi()
    Sihirbaz().mainloop()
    return 0
