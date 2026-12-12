# Ajan karşılaştırması: AI IQ 300 ve Cline

[English](REPORT.md)

Her ajan aynı görevi aynı modelle ve aynı ölçüm proxy'si üzerinden sırayla aldı (tek makinedeki yerel model aynı anda tek istek işler; birlikte koşmak her ajanı ötekileri beklemek zorunda bırakırdı). Görevi ilk alan ajan her görevde değişti. Hiçbir ajanın yaptığı düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. Kurallar: METHODOLOGY.tr.md.

## Ortam

Ajanlar: AI IQ 300 1.2.0. Modeller: Nemotron 3 Ultra 550B (`nvidia:nvidia/nemotron-3-ultra-550b-a55b`). Görev dili: en. Tarih: 2026-12-12 19:25 – 20:02. API anahtarı başına hız sınırı (402/429): key1 186.

## Özet

### Nemotron 3 Ultra 550B

Görev galibiyeti (yüksek puan): AI IQ 300 0, berabere 0

|  | AI IQ 300 |
|---|---|
| Ortalama puan (0–100) | 90.5 |
| Tam başarılı | 6 |
| Tüm kontroller geçti (kalite de) | 6 |
| Bitmedi, iş tam | 0 |
| Başarısız | 4 |
| Başarı oranı | 60% |
| Girdi token | 2,891,880 |
| Çıktı token | 70,178 |
| Toplam token | 2,962,058 |
| Çıktı token / sn | 53.0 |
| İstek başına çıktı token / sn (medyan) | 64.1 |
| İlk token (medyan) | 0.6 s |
| Toplam süre | 44.5 min |
| İstek | 362 |
| Araç çağrısı | 154 |
| Başarısız araç çağrısı | 38 |
| Sıfır olmayan çıkışlı komut | 34 |
| Görevi bozan hata | 0 |
| Sağlayıcı hatası (HTTP ≥ 400) | 187 |
| Hız sınırı (402/429) | 186 |
| Bitti dedi, kontrol geçmedi | 4 |
| Sorulan soru | 0 |
| Başarılı görev başına token | 493,676 |
| 100K token başına puan | 30.54 |
| Dakika başına puan | 20.32 |

![score_level](charts/tr/score_level.jpg)

![success](charts/tr/success.jpg)

![tokens](charts/tr/tokens.jpg)

![speed](charts/tr/speed.jpg)

![task_score](charts/tr/task_score.jpg)

![time](charts/tr/time.jpg)

![errors](charts/tr/errors.jpg)

![ends](charts/tr/ends.jpg)

## Tüm koşular

### Nemotron 3 Ultra 550B

| Seviye | Görev | Ajan | Başlama | API anahtarı | Bitiş | Kontrol | Ortalama puan | Girdi token | Çıktı token | Çıktı token / sn | Süre | İstek | Başarısız araç çağrısı | Sıfır olmayan çıkışlı komut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L2 | h_java_roman | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 503,348 | 10,062 | 55.1 | 8.2 min | 76 | 16 | 15 |
| L2 | h_js_wordfreq | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 287,315 | 5,312 | 34.6 | 5.0 min | 41 | 4 | 3 |
| L2 | r_rate_limiter | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 16/16 | 100.0 | 95,452 | 5,021 | 39.1 | 3.4 min | 20 | 1 | 1 |
| L3 | h_php_register | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 40,611 | 1,865 | 63.3 | 37 s | 6 | 0 | 0 |
| L3 | r_office_docs | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 89,664 | 2,268 | 42.9 | 1.4 min | 12 | 0 | 0 |
| L4 | r_race_fix | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 123,199 | 4,760 | 61.5 | 2.0 min | 19 | 1 | 1 |
| L5 | h_long_booking | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 20/21 | 80.9 | 952,493 | 22,802 | 56.8 | 11.5 min | 80 | 11 | 9 |
| L5 | r_static_site | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 13/14 | 79.1 | 192,728 | 6,798 | 67.0 | 4.6 min | 42 | 0 | 0 |
| L5 | r_web_pdf_report | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 10/12 | 72.0 | 213,929 | 2,688 | 74.6 | 1.9 min | 17 | 0 | 0 |
| L6 | r_cron | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 29/31 | 72.5 | 393,141 | 8,602 | 53.8 | 5.9 min | 49 | 5 | 5 |

#### Koşu ayrıntıları

- **L2 h_java_roman · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 42
- **L2 h_js_wordfreq · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 22
- **L2 r_rate_limiter · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 11
- **L3 h_php_register · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s; Hız sınırı (402/429): 2
- **L3 r_office_docs · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 5
- **L4 r_race_fix · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s; Hız sınırı (402/429): 9
- **L5 h_long_booking · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `hidden: test_cancel_promotes_in_order_skipping_misfits`; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 37
- **L5 r_static_site · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `bold, italic, inline code`; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 25
- **L5 r_web_pdf_report · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `table header Framework / Version / License / First release`, `Django: license and first release year 2010`; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 6
- **L6 r_cron · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `hidden: test_next_run[case05]`, `own tests written`; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 27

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
