# Katkı

## Geliştirme ortamı

```
py -3.10 -m venv .venv
.venv\Scripts\pip install -r requirements.txt pytest ezdxf
.venv\Scripts\python -m pytest
```

Testler AutoCAD ve Telegram olmadan çalışır. AutoCAD taklit edilmiş sahte COM nesneleriyle denenir (`tests/test_autocad.py`).

Gerçek AutoCAD ile denemek için:

```
.venv\Scripts\python ornek\ornek_cizim_uret.py
.venv\Scripts\python -c "from jarvis.autocad import say; from jarvis.komut import Istek; print(say('ornek/ornek_plan.dxf', Istek(katman='KAPI*', tur='ARC')))"
```

Beklenen sonuç: `toplam=13`.

## Kurallar

- **Sayıyı her zaman AutoCAD verir.** Model ya da sezgisel tahmin sayı üretmez.
- **Asıl çizime yazan hiçbir kod kabul edilmez.** Çizim her zaman kopyadan, salt okunur açılır.
- **Ekran görüntüsü yalnız AutoCAD penceresinden alınır.**
- Kullanıcıya giden metinler Türkçe ve kısa olmalı.
- Yeni bir komut biçimi eklersen `tests/test_komut.py` dosyasına testini de ekle.

## Nasıl katkı verilir?

1. Büyük bir değişiklikse önce bir [öneri issue'su](https://github.com/mertcanulku/jarvis-autocad/issues/new/choose) aç, birlikte konuşalım.
2. Depoyu fork'la, bir dal aç, değişikliği testleriyle yap.
3. Pull request aç; şablondaki kontrol listesini doldur.

Kod yazmadan da katkı verebilirsin: farklı bir AutoCAD sürümünde deneyip sonucu issue olarak yazmak, ofisinizin katman adlandırma alışkanlıklarını paylaşmak (sihirbazın tahminini iyileştirir) ya da README'deki bir yanlışı düzeltmek çok işe yarar.

**Asla ekleme:** bot anahtarı, Telegram kullanıcı numarası, gerçek proje yolu, müşteri çizimi. `ayarlar.yaml` depoya girmez (`.gitignore`'da).

## Yol haritası

README'deki [Yol haritası](README.md#yol-haritası) bölümüne bak. Oradaki maddelerden birine el atmak istersen issue'da haber ver.
