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

## Yol haritası

- Serbest cümle desteği, isteğe bağlı Claude/OpenAI anahtarıyla ("kapıları ve pencereleri ayrı ayrı say")
- Uzunluk ve alan metrajı (katmandaki çizgilerin toplam uzunluğu, kapalı alanlar)
- Birden fazla çizimde toplu sayım
- Sonuçları Excel'e yazma
