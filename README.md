# Jarvis: Telegram'dan yaz, AutoCAD saysın

> "Kapıları ben saymadım. Jarvis saydı: 13 kapı."

Ofiste değilken telefondan tek cümle yazarsın: **"Birinci kat planındaki kapıları say"**.
Ofisteki bilgisayarda AutoCAD açılır, kapı yaylarını seçer, sayar. Sayı ve seçili hâlin ekran görüntüsü Telegram'dan telefonuna gelir.

- **Sayıyı AutoCAD verir.** Yapay zekâ tahmini yok, sayı filtreli seçim kümesinden gelir.
- **Asıl dosyana dokunmaz.** Çizimin kopyası alınır ve salt okunur açılır. Hiçbir şey kaydedilmez.
- **Yalnız sen kullanırsın.** Bot sadece ayarlara yazdığın Telegram hesaplarına cevap verir.
- **Ekran görüntüsünde yalnız AutoCAD olur.** AutoCAD öne gelemezse görüntü hiç gönderilmez, ekrandaki başka bir pencere sızmaz.

## Ne sayabilir?

| Yazdığın | Ne yapar |
|---|---|
| `kapıları say` / `kaç kapı var` | Ayarlardaki **kapı** kısayolu: KAPI* katmanındaki yaylar |
| `kaç pencere var` / `kolonları say` | Diğer hazır kısayollar (istediğin kadar ekleyebilirsin) |
| `DUVAR katmanını say` | O katmandaki her şey, türe göre kırılımla (LINE: 40, ARC: 2) |
| `PENCERE-90 bloklarını say` | O adlı blok (dinamik bloklar dahil) |
| `/say katman=KAPI* tur=ARC` | Açık filtre. `katman`, `blok`, `tur` birlikte kullanılabilir |
| `/cizimler`, `/cizim 2` | Klasördeki çizimleri listele, birini seç |

Katman adında Türkçe harf farkı sorun olmaz: `kolon_cizgi` yazsan da `KOLON_ÇİZGİ` bulunur. Katman yoksa benzerlerini önerir.

## Gerekenler

- Windows ve **tam AutoCAD** (AutoCAD 2023'te denendi; COM destekleyen diğer sürümlerde de çalışması beklenir). **AutoCAD LT desteklenmez**, çünkü dışarıdan kumanda (COM) LT'de yok.
- Telefonda Telegram.
- Python gerekmez: kurulum dosyası her şeyi içinde getirir.

## Kurulum (5 dakika)

1. **Releases** sayfasından `JarvisKurulum-<sürüm>.exe` dosyasını indir ve çalıştır.
2. Windows mavi bir **"Windows bilgisayarınızı korudu"** penceresi gösterebilir. Bunun nedeni dosyanın ücretli kod imzası olmaması, virüs olduğu anlamına gelmez: **Ek bilgi → Yine de çalıştır**'a bas. (İçinde ne olduğunu görmek istersen kaynak kod bu depoda; kurulum dosyasını `paket\derle.bat` ile kendin de üretebilirsin.)
3. Kurulum yönetici izni istemez. Bitince **kurulum sihirbazı** kendiliğinden açılır ve seni adım adım götürür:
   - **Bilgilendirme:** Jarvis'in bu bilgisayarda neye eriştiği yazar (AutoCAD'i açar, çizimin kopyasını okur, yalnız AutoCAD penceresinin görüntüsünü Telegram'a yollar, internette yalnız Telegram'a bağlanır). Okuyup **Okudum, onaylıyorum** demeden ilerlenmez.
   - **Telegram botu:** BotFather'da bot açmayı anlatır. Verdiği anahtarı yapıştırırsın, sihirbaz hemen doğrular.
   - **Kendini tanıt:** telefondan bota "merhaba" yazarsın, numaran kendiliğinden yakalanır. Ofisten başkası da kullanacaksa o da yazar.
   - **Çizim klasörü:** DWG'lerin durduğu klasörü seçersin (ağ klasörü de olur).
   - **Neyi sayalım:** bir çizim seçersin, Jarvis katmanlarını okur ve kapı/pencere/kolon katmanını tahmin eder. Katmanda ne olduğunu gösterir ("13 yay, 13 çizgi"), sen onaylar ya da değiştirirsin.
   - **Açılışta başlasın mı:** işaretlersen Windows açılınca Jarvis küçük bir pencere olarak kendiliğinden başlar.
   - **Bitti:** ayarlar kaydedilir, telefonuna deneme mesajı gelir.

Ayarları sonradan değiştirmek için Başlat menüsünden **Jarvis ayarları**'nı aç. Kaldırmak için **Ayarlar → Uygulamalar → Jarvis → Kaldır**.

### Geliştirici kurulumu (Python ile)
1. Python 3.10+ kur, depoyu indir, `kur.bat`'ı çalıştır.
2. Ya `.venv\Scripts\python -m jarvis.kurulum` ile sihirbazı aç ya da `ayarlar.yaml` dosyasını elle doldur (`bot_token`, `izinli_kullanicilar`, `cizim_klasoru`). Numaranı bilmiyorsan bota yaz, "yetkin yok, kullanıcı numaran: ..." diye söyler.
3. `jarvis.bat` ile başlat.
4. Kurulum dosyası üretmek için: `.venv\Scripts\pip install pyinstaller`, [Inno Setup](https://jrsoftware.org/isdl.php) kur, `paket\derle.bat`.

### 4. Dene
Bota `/cizimler` yaz, bir çizim seç (`/cizim 1`), sonra `kapıları say` yaz.

Gerçek çizimine geçmeden denemek istersen örnek bir çizim üretebilirsin:

```
.venv\Scripts\pip install ezdxf
.venv\Scripts\python ornek\ornek_cizim_uret.py
```

Ürettiği `ornek\ornek_plan.dxf` dosyasını çizim klasörüne kopyala. Beklenen sonuçlar: `kapıları say` → 13, `PENCERE-90 bloklarını say` → 2, `DUVAR katmanını say` → 5.

## Kendi ofisine uyarla

Her ofisin katman adları farklıdır. `ayarlar.yaml` dosyasındaki `kisayollar` bölümünü kendine göre düzenle:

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

Katman adını bilmiyorsan, AutoCAD'de bir kapı yayını seçip Özellikler panelindeki **Katman** satırına bak.

### Asistanın adı

"Jarvis" demek istemiyorsan sihirbazın son adımında (ya da `ayarlar.yaml` > `asistan_adi`) başka bir ad ver: bot kendini o adla tanıtır. Telegram'da sohbetin üstünde görünen bot adı ayrıdır; onu BotFather'da `/setname` ile değiştirirsin. Program, kısayollar ve klasörler yine "Jarvis" adıyla durur.

## Bilmen gerekenler

- **Yalnız model alanı sayılır.** Pafta ya da yerleşimlerdeki çizimler sayılmaz.
- **Blok içindeki ve dış referanstaki (xref) nesneler sayılmaz.** Kapıların bir bloğun içindeyse o bloğu say: `KAPI bloklarını say`.
- **Sayım sırasında AutoCAD açık ve boşta olmalı.** Bir komut ya da iletişim kutusu açıksa bekler, yine olmazsa hata yazar.
- **Bilgisayar uyumamalı.** Jarvis çalışırken bilgisayar açık ve oturum açılmış olmalı. AutoCAD öne getirilemezse (ör. ekran kilitli) sayı yine gelir, ekran görüntüsü gelmez.

## Sorun giderme

| Mesaj | Çözüm |
|---|---|
| `AutoCAD bulunamadı` | Tam AutoCAD kurulu mu? LT çalışmaz. AutoCAD'i bir kez elle açıp kapat. |
| `'X' katmanı bu çizimde yok` | Önerilen benzer adlardan birini yaz ya da kısayolu düzelt. |
| `bot_token boş ya da hatalı` | Anahtarı tırnak içinde, boşluksuz yapıştır. |
| Türkçe harfler bozuk | `jarvis.bat` ile başlat (konsolu UTF-8'e alır). |

## Nasıl çalışır?

```
Telegram ──> jarvis/bot.py ──> jarvis/komut.py (cümle -> filtre)
                    │
                    └──> jarvis/autocad.py: DWG kopyala -> salt okunur aç
                         -> SelectionSet.Select(tümü, filtre) -> say
                         -> ZOOM E + seçili göster -> yalnız AutoCAD penceresinin görüntüsü
```

Geliştirme ve testler için [CONTRIBUTING.md](CONTRIBUTING.md) dosyasına bak. Testler AutoCAD olmadan çalışır.

## Lisans

MIT. İstediğin gibi kullan, değiştir, dağıt. Hiçbir garanti verilmez: sayıları önemli işlerde elle de kontrol et.

---

## English (short)

**Jarvis** counts things in your AutoCAD drawings when you message it on Telegram ("count the doors" → "13 doors, 16 s" plus a screenshot).

- It opens a read-only copy of your DWG through COM and counts with a filtered selection set (layer, block name, entity type), so the number comes from AutoCAD itself, not from an AI guess.
- Requirements: Windows and full AutoCAD (not LT). No Python needed for the installer.
- Setup: download `JarvisKurulum-<version>.exe` from Releases (unsigned: SmartScreen → More info → Run anyway). A setup wizard shows what Jarvis can access and asks for consent, validates your BotFather token, captures your Telegram user id when you message the bot, reads your drawing's layers to map doors/windows/columns, and can start Jarvis with Windows.
- From source: `kur.bat`, then `python -m jarvis.kurulum` (wizard) or edit `ayarlar.yaml` by hand, then `jarvis.bat`.
- Commands are in Turkish. `/say katman=LAYER tur=ARC blok=NAME` works in any language.
