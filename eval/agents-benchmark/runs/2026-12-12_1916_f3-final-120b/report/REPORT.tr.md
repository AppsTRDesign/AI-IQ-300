# Ajan karşılaştırması: AI IQ 300 ve Cline

[English](REPORT.md)

Her ajan aynı görevi aynı modelle ve aynı ölçüm proxy'si üzerinden sırayla aldı (tek makinedeki yerel model aynı anda tek istek işler; birlikte koşmak her ajanı ötekileri beklemek zorunda bırakırdı). Görevi ilk alan ajan her görevde değişti. Hiçbir ajanın yaptığı düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. Kurallar: METHODOLOGY.tr.md.

## Ortam

Ajanlar: AI IQ 300 1.2.0. Modeller: Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Görev dili: en. Tarih: 2026-12-12 19:18 – 19:35. API anahtarı başına hız sınırı (402/429): key1 0.

## Özet

### Nemotron 3.5 Super 120B

Görev galibiyeti (yüksek puan): AI IQ 300 0, berabere 0

|  | AI IQ 300 |
|---|---|
| Ortalama puan (0–100) | 100.0 |
| Tam başarılı | 10 |
| Tüm kontroller geçti (kalite de) | 10 |
| Bitmedi, iş tam | 0 |
| Başarısız | 0 |
| Başarı oranı | 100% |
| Girdi token | 1,647,427 |
| Çıktı token | 124,516 |
| Toplam token | 1,771,943 |
| Çıktı token / sn | 136.8 |
| İstek başına çıktı token / sn (medyan) | 156.3 |
| İlk token (medyan) | 1.0 s |
| Toplam süre | 17.9 min |
| İstek | 109 |
| Araç çağrısı | 105 |
| Başarısız araç çağrısı | 8 |
| Sıfır olmayan çıkışlı komut | 8 |
| Görevi bozan hata | 0 |
| Sağlayıcı hatası (HTTP ≥ 400) | 0 |
| Hız sınırı (402/429) | 0 |
| Bitti dedi, kontrol geçmedi | 0 |
| Sorulan soru | 0 |
| Başarılı görev başına token | 177,194 |
| 100K token başına puan | 56.44 |
| Dakika başına puan | 55.93 |

![score_level](charts/tr/score_level.jpg)

![success](charts/tr/success.jpg)

![tokens](charts/tr/tokens.jpg)

![speed](charts/tr/speed.jpg)

![task_score](charts/tr/task_score.jpg)

![time](charts/tr/time.jpg)

![errors](charts/tr/errors.jpg)

![ends](charts/tr/ends.jpg)

## Tüm koşular

### Nemotron 3.5 Super 120B

| Seviye | Görev | Ajan | Başlama | API anahtarı | Bitiş | Kontrol | Ortalama puan | Girdi token | Çıktı token | Çıktı token / sn | Süre | İstek | Başarısız araç çağrısı | Sıfır olmayan çıkışlı komut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L2 | h_java_roman | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 30,028 | 11,199 | 114.0 | 1.8 min | 4 | 0 | 0 |
| L2 | h_js_wordfreq | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 180,980 | 15,068 | 141.5 | 2.1 min | 12 | 1 | 1 |
| L2 | r_rate_limiter | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 16/16 | 100.0 | 118,835 | 4,178 | 116.3 | 48 s | 10 | 1 | 1 |
| L3 | h_php_register | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 186,444 | 17,048 | 131.2 | 2.4 min | 11 | 1 | 1 |
| L3 | r_office_docs | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 110,809 | 7,021 | 145.6 | 60 s | 9 | 0 | 0 |
| L4 | r_race_fix | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 98,079 | 4,980 | 100.8 | 1.0 min | 9 | 1 | 1 |
| L5 | h_long_booking | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 21/21 | 100.0 | 398,852 | 18,359 | 165.0 | 2.4 min | 20 | 2 | 2 |
| L5 | r_static_site | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 14/14 | 100.0 | 80,026 | 13,203 | 134.6 | 1.9 min | 8 | 1 | 1 |
| L5 | r_web_pdf_report | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 12/12 | 100.0 | 197,920 | 5,472 | 151.2 | 53 s | 10 | 0 | 0 |
| L6 | r_cron | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 31/31 | 100.0 | 245,454 | 27,988 | 142.6 | 3.6 min | 16 | 1 | 1 |

#### Koşu ayrıntıları

- **L2 h_java_roman · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 h_js_wordfreq · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L2 r_rate_limiter · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 h_php_register · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L3 r_office_docs · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L4 r_race_fix · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L5 h_long_booking · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L5 r_static_site · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L5 r_web_pdf_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L6 r_cron · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s

## Neler ölçülüyor

- **Puan (0–100)** = 40·F + 20·R + F·(15·Q + 10·A + 10·Tok + 5·Tm): F işlev kontrolleri, R gereksinimler, Q kalite, A özerklik, Tok ve Tm aynı görevin en iyi geçen koşusuna göre token ve süre. Bitmeyen koşu: yarıya iner. Başka programları öldüren: 0.
- **Tam başarılı** = işi kendisi bitirdi ve tüm işlev ve gereksinim kontrolleri geçti.
- **Görevi bozan hata** = bitmeyen koşular: süre sınırı, çökme / ajan hatası, süreç öldürme.
- **Sıfır olmayan çıkışlı komut** = kabuk komutu çalıştırıp 0 dışında bir çıkış koduyla biten araç çağrıları; kasıtlı hata durumu testleri de dahil (kötü girdiyi reddetmesi gereken bir CLI 1 ya da 2 ile çıkar); **başarısız araç çağrısı** = tümü.
- **Çıktı token / sn** = çıktı token ÷ sağlayıcının yanıt akıttığı süre (çakışmalar bir kez sayılır).
- **İstek başına çıktı token / sn (medyan)** = her isteğin çıktı tokeni ÷ kendi akış süresi, tüm isteklerin medyanı: tek bir uzun, kontrolden çıkmış istek onu aşağı çekemez.
- **İlk token** = istekten yanıtın ilk baytına kadar bekleme medyanı (sağlayıcının payı).
- **100K token / dakika başına puan** = maliyet verimi: her token ve dakikanın ne getirdiği.
- **Bitti dedi, kontrol geçmedi** = ajan işi bitmiş diye kapattı, doğrulayıcılar iş bitmedi diyor.
- **Tüm kontroller geçti (kalite de)** = kalite kontrolleri (ruff, konsol hataları) dahil her kontrol geçti.
- **Bitmedi, iş tam** = koşu bitmeden kapandı (sağlayıcı hatası, süre sınırı, çökme), ama tüm işlev ve gereksinim kontrolleri geçiyor: iş yapıldı, kapanış yapılmadı.
- **—** başarısız araç çağrısı / komut satırlarında = ölçülmedi: ajanın CLI'si bir komutun kalıp kalmadığını bildirmiyor (Roo Code çıkış kodu vermiyor); sahte bir 0 yerine sayı gösterilmiyor. **≥N (k ölçülmedi)** = ölçülen koşularda N hata, k koşu ölçülmedi.
