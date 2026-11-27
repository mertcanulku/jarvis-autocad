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
- Python 3.10 ya da üstü ([python.org](https://www.python.org/downloads/), kurarken **Add to PATH** işaretli olsun).
- Bir Telegram hesabı.

## Kurulum (10 dakika)

### 1. Telegram botu aç
1. Telegram'da **@BotFather**'a yaz: `/newbot`.
2. Bota bir ad ve `..._bot` ile biten bir kullanıcı adı ver.
3. Verdiği anahtarı (`123456789:AA...`) kopyala. Bu anahtar şifre gibidir, kimseyle paylaşma.

### 2. Jarvis'i kur
1. Bu depoyu indir (yeşil **Code → Download ZIP**) ve bir klasöre çıkar.
2. `kur.bat` dosyasına çift tıkla. Paketleri kurar ve `ayarlar.yaml` dosyasını Not Defteri'nde açar.
3. Şu alanları doldur:
   - `bot_token`: BotFather'ın verdiği anahtar
   - `cizim_klasoru`: DWG'lerinin olduğu klasör (ağ yolu da olur)
   - `izinli_kullanicilar`: şimdilik örnek numara kalsın, bir sonraki adımda değiştireceksin

### 3. Telegram numaranı öğren
1. `jarvis.bat` ile başlat ve telefondan bota herhangi bir şey yaz.
2. Bot "yetkin yok, kullanıcı numaran: 98765..." diye cevap verir.
3. O numarayı `izinli_kullanicilar` altına yaz ve `jarvis.bat`'ı kapatıp yeniden aç.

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
- Requirements: Windows, full AutoCAD (not LT) and Python 3.10+.
- Setup: run `kur.bat`, fill in `ayarlar.yaml` (bot token, your Telegram user id, drawings folder), then run `jarvis.bat`.
- Commands are in Turkish. `/say katman=LAYER tur=ARC blok=NAME` works in any language.
