<div align="center">

<img src="docs/gorseller/kapak.png" alt="Jarvis: Telegram'dan yaz, AutoCAD saysın" width="100%">

# Jarvis: Telegram'dan yaz, AutoCAD saysın

**Ofiste değilken telefondan "kapıları say" yaz; ofisteki AutoCAD sayar, sayıyı ve çizimin görüntüsünü sana yollar.**

[![Sürüm](https://img.shields.io/github/v/release/mertcanulku/jarvis-autocad?label=s%C3%BCr%C3%BCm&color=5b5bf0)](https://github.com/mertcanulku/jarvis-autocad/releases/latest)
[![İndirme](https://img.shields.io/github/downloads/mertcanulku/jarvis-autocad/total?label=indirme&color=14b8d6)](https://github.com/mertcanulku/jarvis-autocad/releases)
[![Lisans: MIT](https://img.shields.io/badge/lisans-MIT-16a34a)](LICENSE)
![Platform](https://img.shields.io/badge/platform-Windows%20%2B%20AutoCAD-0078d4)
![Python](https://img.shields.io/badge/python-3.10%2B-3776ab)
[![Yıldız](https://img.shields.io/github/stars/mertcanulku/jarvis-autocad?style=social)](https://github.com/mertcanulku/jarvis-autocad/stargazers)

[**⬇️ İndir (Windows)**](https://github.com/mertcanulku/jarvis-autocad/releases/latest) · [Nasıl çalışır](#nasıl-çalışır) · [Güvenlik](#güvenlik-ve-gizlilik) · [SSS](#sss) · [English](#english)

</div>

> "Kapıları ben saymadım. Jarvis saydı: 13 kapı."

<table>
<tr>
<td width="38%" align="center"><img src="docs/gorseller/telefon.png" alt="Telegram'da kapıları say: 13 kapı saydım ve AutoCAD görüntüsü" width="100%"><br><sub>Telefonda: soru, sayı ve AutoCAD'in seçili gösterdiği kapılar<br>(örnek çizimle, gerçek AutoCAD 2023 çıktısı)</sub></td>
<td width="62%" align="center"><img src="docs/gorseller/sihirbaz.gif" alt="Kurulum sihirbazı adım adım" width="100%"><br><sub>Kurulum sihirbazı: 7 adımda, kod yazmadan</sub></td>
</tr>
</table>

## Neden Jarvis?

- 🎯 **Sayıyı AutoCAD verir.** Yapay zekâ tahmini yok: sayı, AutoCAD'in kendi filtreli seçiminden gelir.
- 🔒 **Asıl dosyana dokunmaz.** Çizimin kopyası alınır, salt okunur açılır, hiçbir şey kaydedilmez.
- 📱 **Ofise gitmeden cevap.** Şantiyede, toplantıda, yolda: Telegram'dan yaz, birkaç saniyede sayı gelsin.
- 🧙 **5 dakikada kurulum.** Python yok, komut satırı yok. Sihirbaz bot açmayı bile ekran ekran anlatır.
- 🏷️ **Senin katman adlarınla çalışır.** Sihirbaz çizimini okur, kapı/pencere/kolon katmanını kendisi tahmin eder.
- 🆓 **Ücretsiz ve açık kaynak (MIT).** Abonelik, hesap, bulut sunucusu yok. Her şey senin bilgisayarında.

## 1 dakikada başla

1. **[Releases](https://github.com/mertcanulku/jarvis-autocad/releases/latest)** sayfasından `JarvisKurulum-0.2.2.exe` dosyasını indir (~23 MB).
2. Çalıştır. Windows mavi bir **"Windows bilgisayarınızı korudu"** penceresi gösterebilir:
   **Ek bilgi** (More info) → **Yine de çalıştır** (Run anyway).
   > Dürüst olalım: bu uyarı, dosyanın ücretli bir kod imzası sertifikası olmadığı için çıkıyor; virüs olduğu anlamına gelmez. İçeriğinden emin olmak istersen: kaynak kod bu depoda, sürüm sayfasında dosyanın **SHA256** özeti var, kurulum dosyasını `paket\derle.bat` ile kendin de üretebilirsin.
3. Yönetici izni istemez. Kurulum bitince **sihirbaz** açılır ve seni götürür:

| Adım | Ne olur |
|---|---|
| 1. Hoş geldin | Jarvis'in neye eriştiği açıkça yazar. **Okudum, onaylıyorum** demeden ilerlenmez. AutoCAD kurulu mu, kontrol eder. |
| 2. Telegram botu | BotFather'da bot açmayı telefon çizimiyle adım adım anlatır (Telegram'ı hiç kullanmadıysan indirme bağlantıları ve QR kod da var). Anahtarı yapıştırırsın, anında doğrulanır. |
| 3. Kendini tanıt | Telefondan bota "merhaba" yazarsın, numaran kendiliğinden yakalanır. Botu yalnız izin verdiğin kişiler kullanabilir. |
| 4. Çizim klasörü | DWG'lerin durduğu klasörü seçersin (ağ klasörü de olur). |
| 5. Neyi sayalım | Bir çizim seçersin; Jarvis katmanlarını okur, kapı/pencere/kolon katmanını tahmin eder ve katmanda ne olduğunu gösterir ("24 yay, 24 çizgi"). |
| 6. Açılışta başlat | İstersen Windows açılınca Jarvis kendiliğinden başlar. |
| 7. Hazır | İstersen asistana başka bir ad verirsin; Bitir'e basınca telefonuna deneme mesajı gelir. |

Sonra bota yaz: `/cizimler` → `/cizim 1` → `kapıları say`. Bu kadar.

<details>
<summary>📸 Sihirbaz ekranlarını büyük gör</summary>

| | |
|---|---|
| ![Hoş geldin ve bilgilendirme](docs/gorseller/sihirbaz_1_hosgeldin.png) | ![BotFather anlatımı](docs/gorseller/sihirbaz_2_botfather.png) |
| ![Numara otomatik yakalanır](docs/gorseller/sihirbaz_3_tanit.png) | ![Katmanlar okunur, tahmin edilir](docs/gorseller/sihirbaz_5_katman.png) |
| ![Özet ve asistanın adı](docs/gorseller/sihirbaz_7_bitti.png) | |

Görsellerdeki bot adı, numara ve klasör örnektir.
</details>

## Gerekenler

- **Windows** ve **tam AutoCAD** (AutoCAD 2023'te denendi; COM destekleyen diğer sürümlerde de çalışması beklenir).
- **AutoCAD LT desteklenmez**: dışarıdan kumanda (COM) LT'de yok.
- Telefonda **Telegram** (ücretsiz).
- Python **gerekmez**: kurulum dosyası her şeyi içinde getirir.
- Sayım sırasında bilgisayar açık ve oturum açık olmalı.

## Ne sayabilir?

| Yazdığın | Ne yapar |
|---|---|
| `kapıları say` / `kaç kapı var` | Sihirbazda seçtiğin **kapı** katmanındaki yaylar |
| `kaç pencere var` / `kolonları say` | Diğer hazır kısayollar (istediğin kadar ekleyebilirsin) |
| `DUVAR katmanını say` | O katmandaki her şey, türe göre kırılımla (LINE: 40, ARC: 2) |
| `PENCERE-90 bloklarını say` | O adlı blok (dinamik bloklar dahil) |
| `/say katman=KAPI* tur=ARC` | Açık filtre. `katman`, `blok`, `tur` birlikte kullanılabilir |
| `/cizimler`, `/cizim 2` | Klasördeki çizimleri listele, birini seç |
| `/yardim` | Komutların kısa listesi |

Türkçe harf farkı sorun olmaz: `kolon_cizgi` yazsan da `KOLON_ÇİZGİ` bulunur. Katman yoksa benzer adları önerir.

## Nasıl çalışır?

```
 Telefon (Telegram)                     Ofis bilgisayarı
 ──────────────────                     ─────────────────────────────────────────────
 "kapıları say"  ──── Telegram ────►  jarvis/bot.py
                                         │  jarvis/komut.py: cümle → filtre (katman, blok, tür)
                                         ▼
                                       jarvis/autocad.py (COM)
                                         DWG'yi kopyala → salt okunur aç
                                         SelectionSet.Select(tümü, filtre) → say
                                         ZOOM E + seçili göster → yalnız AutoCAD penceresinin görüntüsü
 "13 kapı saydım" ◄─── Telegram ─────    │
  + görüntü
```

- Bot, Telegram'a **long-polling** ile bağlanır: bilgisayarına dışarıdan bağlantı açılmaz, port yönlendirme gerekmez.
- Sayım tamamen yerelde, AutoCAD'in kendi seçim kümesiyle yapılır. Model alanındaki nesneler sayılır.
- Ayarlar `%APPDATA%\Jarvis\ayarlar.yaml` dosyasında durur.

## Güvenlik ve gizlilik

Kurulumun ilk ekranında da aynen yazan kurallar:

- **Asıl dosyaya yazmaz.** Her sayımda çizimin **kopyası** geçici klasöre alınır ve salt okunur açılır; kaydetmez, silmez.
- **İnternette yalnız Telegram'a** (`api.telegram.org`) bağlanır. Sayım sonucu, ekran görüntüsü ve çizim adları dışında hiçbir şey gönderilmez; çizim dosyaları hiçbir yere gitmez. **Yapay zekâ servisi kullanmaz.**
- **Ekran görüntüsünde yalnız AutoCAD olur.** AutoCAD öne gelemezse görüntü hiç gönderilmez; başka pencere sızmaz.
- **Yalnız izinli kişiler.** Bot, yalnız sihirbazda izin verdiğin Telegram hesaplarına cevap verir; diğerlerine "yetkin yok" der.
- **Bot anahtarını kimseyle paylaşma.** Ele geçiren botu kendi adına kullanabilir (izinli kişi listesi yine de sayım yaptırmasını engeller). Şüphelenirsen BotFather'da `/revoke` ile yenile.
- Telemetri, analitik, reklam yok. Açık kaynak: her satırı okuyabilirsin.

Bir güvenlik açığı bulursan lütfen herkese açık issue yerine [SECURITY.md](SECURITY.md)'deki yolu kullan.

## Kendi ofisine uyarla

Sihirbaz çoğu ofiste yeter. Daha fazlası için `ayarlar.yaml` içindeki `kisayollar` bölümüne kendi kısayolunu ekle:

```yaml
kisayollar:
  kapilar:
    anahtar_kelimeler: [kapı]   # cümlede bu kelime geçerse...
    katman: "KAPILAR_KAD"       # ...bu katmanda (joker olur: KAPI*)
    tur: ARC                    # ...bu türdeki nesneler sayılır
    etiket: kapı                # cevapta "13 kapı saydım"
  lavabolar:
    anahtar_kelimeler: [lavabo]
    blok: "LAVABO*"
    etiket: lavabo
```

Ayarları sonradan değiştirmek için Başlat menüsünden **Jarvis ayarları**'nı aç.

**Asistanın adı:** "Jarvis" demek istemiyorsan sihirbazın son adımında (ya da `ayarlar.yaml` > `asistan_adi`) başka bir ad ver; bot kendini o adla tanıtır. Telegram'da görünen bot adı ayrıdır, onu BotFather'da `/setname` ile değiştirirsin.

## SSS

<details><summary><b>Ücretli mi? Bir hesap açmam gerekiyor mu?</b></summary>

Hayır. Jarvis ücretsiz ve açık kaynak (MIT). Tek gereken ücretsiz bir Telegram hesabı ve kendi açacağın (ücretsiz) Telegram botu. Jarvis'in sunucusu yok; her şey senin bilgisayarında çalışır.
</details>

<details><summary><b>Windows "bilgisayarınızı korudu" diyor, güvenli mi?</b></summary>

Uyarı, dosyanın ücretli kod imzası olmamasından. Kaynak kodu bu depoda, sürüm sayfasında SHA256 özeti var; istersen `paket\derle.bat` ile kendin derle. **Ek bilgi → Yine de çalıştır** ile devam edebilirsin.
</details>

<details><summary><b>AutoCAD LT ile çalışır mı?</b></summary>

Hayır. LT'de dışarıdan kumanda (COM/ActiveX) yok. Tam AutoCAD (ya da AutoCAD Architecture gibi tam sürüm tabanlı ürünler) gerekir.
</details>

<details><summary><b>Çizimim bozulur mu?</b></summary>

Hayır. Jarvis asıl dosyayı hiç açmaz: kopyasını geçici klasöre alır, salt okunur açar, işi bitince kaydetmeden kapatır. Asıl çizime yazan kod projeye kabul edilmez.
</details>

<details><summary><b>Yapay zekâ kullanıyor mu? Çizimim bir yere gidiyor mu?</b></summary>

Hayır. Cümleyi basit Türkçe kurallarla filtreye çevirir, sayıyı AutoCAD verir. İnternette yalnız Telegram'a bağlanır; giden tek şey sayım cevabı, AutoCAD penceresinin görüntüsü ve çizim adlarıdır.
</details>

<details><summary><b>Ofisten başkası da kullanabilir mi?</b></summary>

Evet. Sihirbazın 3. adımında o kişi de bota "merhaba" yazar, listeye eklersin. Listede olmayan kimse cevap alamaz.
</details>

<details><summary><b>Blok içindeki ya da xref'teki nesneleri sayar mı?</b></summary>

Şimdilik hayır: yalnız model alanındaki nesneler sayılır. Kapıların bir bloğun içindeyse bloğu say: `KAPI bloklarını say`.
</details>

<details><summary><b>Bilgisayar uyurken çalışır mı?</b></summary>

Hayır. Jarvis çalışırken bilgisayar açık ve oturum açık olmalı. Ekran kilitliyse sayı yine gelir, ekran görüntüsü gelmez.
</details>

<details><summary><b>Nasıl kaldırırım?</b></summary>

**Ayarlar → Uygulamalar → Jarvis → Kaldır.** Botu da istersen BotFather'da `/deletebot` ile silersin.
</details>

## Sorun giderme

| Mesaj | Çözüm |
|---|---|
| `AutoCAD bulunamadı` | Tam AutoCAD kurulu mu? LT çalışmaz. AutoCAD'i bir kez elle açıp kapat. |
| `'X' katmanı bu çizimde yok` | Önerilen benzer adlardan birini yaz ya da kısayolu düzelt. |
| `Bu botu kullanma yetkin yok` | Numaran izinli listede değil: **Jarvis ayarları**'ndan ekle. |
| Bot cevap vermiyor | Jarvis çalışıyor mu (görev çubuğu)? Bilgisayar uyumuş olabilir. İş yerinde Telegram engelliyse bilgi işleme `api.telegram.org` adresini sor. |

Çözemediysen bir [issue aç](https://github.com/mertcanulku/jarvis-autocad/issues/new/choose).

## Yol haritası

Sıradaki güncellemelerde gelmesi düşünülenler:

- [ ] **Tek cümlede birden fazla sayım:** "kapıları ve pencereleri say" → ayrı ayrı sonuç
- [ ] **Cümleden çizim seçme:** "birinci kat planındaki kapıları say" → doğru çizimi kendisi bulur
- [ ] **İsteğe bağlı yapay zekâ** (varsayılan kapalı): serbest cümleleri filtreye çevirmek için; sayıyı yine her zaman AutoCAD verir
- [ ] Uzunluk ve alan metrajı (katmandaki çizgilerin toplam uzunluğu, kapalı alanlar)
- [ ] Birden fazla çizimde toplu sayım, sonuçları Excel'e yazma

Bir fikrin mi var? [Öneri aç](https://github.com/mertcanulku/jarvis-autocad/issues/new/choose).

## Geliştiriciler için

```
git clone https://github.com/mertcanulku/jarvis-autocad.git
cd jarvis-autocad
kur.bat                                   :: .venv kurar, bağımlılıkları yükler
.venv\Scripts\python -m jarvis.kurulum    :: sihirbaz (ya da ayarlar.ornek.yaml → ayarlar.yaml)
jarvis.bat                                :: botu başlat
.venv\Scripts\python -m pytest            :: testler AutoCAD ve Telegram olmadan çalışır
```

Örnek çizimle denemek için `ornek\ornek_cizim_uret.py` (ezdxf gerekir) bir plan üretir: `kapıları say` → 13, `PENCERE-90 bloklarını say` → 2, `DUVAR katmanını say` → 5.
Kurulum dosyası üretmek: `pip install pyinstaller`, [Inno Setup](https://jrsoftware.org/isdl.php) kur, `paket\derle.bat`.

## Katkı

Katkılar çok değerli: hata bildirimi, yeni komut kalıbı, farklı AutoCAD sürümünde deneme sonucu, belge düzeltmesi... Başlamadan önce [CONTRIBUTING.md](CONTRIBUTING.md)'ye bak. Üç değişmez kural: **sayıyı AutoCAD verir**, **asıl çizime yazılmaz**, **ekran görüntüsü yalnız AutoCAD penceresinden alınır**.

## Lisans

[MIT](LICENSE). İstediğin gibi kullan, değiştir, dağıt. Hiçbir garanti verilmez: önemli işlerde sayıları çizimden de kontrol et.
AutoCAD, Autodesk, Inc.'in tescilli markasıdır; bu proje Autodesk ya da Telegram ile bağlantılı değildir.

---

## English

**Jarvis lets you count things in your AutoCAD drawings from Telegram.** Text "count the doors" from your phone; the office PC opens a read-only copy of the DWG through COM, counts with a filtered selection set and sends back the number plus a screenshot of the AutoCAD window with the counted objects selected.

- **The number comes from AutoCAD**, not from an AI guess (layer, block name and entity type filters).
- **Never writes to your drawing**: it always works on a read-only temp copy.
- **Only talks to Telegram** (`api.telegram.org`, long-polling: no open ports). No AI services, no telemetry.
- **Only allowed users**: the bot ignores anyone not on your list.
- **Requirements:** Windows + full AutoCAD (tested on 2023; **LT is not supported**, it has no COM). No Python needed.
- **Install:** download `JarvisKurulum-0.2.2.exe` from [Releases](https://github.com/mertcanulku/jarvis-autocad/releases/latest). It is unsigned, so SmartScreen may warn: *More info → Run anyway* (SHA256 is on the release page). A setup wizard (Turkish UI) walks you through BotFather, captures your Telegram user id, reads your drawing's layers to map doors/windows/columns and can start with Windows.
- Commands are Turkish, but `/say katman=LAYER tur=ARC blok=NAME` works in any language.

---

<div align="center">

**Sana zaman kazandırdıysa sağ üstten bir ⭐ ver:** başka mimar ve mühendislerin de bulmasını sağlıyor.
Bir ofis arkadaşına göndermek de çok yardımcı olur. 🙏

<sub>If Jarvis saved you time, a ⭐ helps other architects and engineers find it.</sub>

</div>
