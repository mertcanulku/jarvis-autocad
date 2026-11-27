# Güvenlik

## Desteklenen sürümler

Yalnız [son sürüm](https://github.com/mertcanulku/jarvis-autocad/releases/latest) güvenlik düzeltmesi alır.

## Açık bildirme

Bir güvenlik açığı bulduysan **herkese açık issue açma**. Bunun yerine GitHub'ın özel bildirim yolunu kullan:
**Security → Report a vulnerability** ([buradan](https://github.com/mertcanulku/jarvis-autocad/security/advisories/new)).

Lütfen şunları yaz: ne oldu, nasıl tekrarlanır, hangi sürüm, etkisi ne. Bildirimine birkaç gün içinde dönmeye çalışırım.

**Bildirime asla bot anahtarı (token), Telegram kullanıcı numarası, gerçek çizim ya da kişisel bilgi ekleme.** Anahtarın sızdığını düşünüyorsan önce BotFather'da `/revoke` ile yenile.

## Kapsam

Özellikle ilgilendiklerimiz:
- İzinli listede olmayan birinin bota sayım yaptırabilmesi
- Asıl çizime yazılması, çizimin ya da başka dosyaların Telegram'a gitmesi
- AutoCAD dışındaki bir pencerenin ekran görüntüsünün gönderilmesi
- Bot anahtarının loglara, ekran görüntüsüne ya da dışarıya sızması

İmzasız kurulum dosyası için SmartScreen uyarısı bilinen bir durumdur (README'de anlatılıyor), açık sayılmaz.
