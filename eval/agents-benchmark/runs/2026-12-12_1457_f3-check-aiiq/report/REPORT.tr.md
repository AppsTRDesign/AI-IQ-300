# Ajan karşılaştırması: AI IQ 300 ve Cline

[English](REPORT.md)

Her ajan aynı görevi aynı modelle ve aynı ölçüm proxy'si üzerinden sırayla aldı (tek makinedeki yerel model aynı anda tek istek işler; birlikte koşmak her ajanı ötekileri beklemek zorunda bırakırdı). Görevi ilk alan ajan her görevde değişti. Hiçbir ajanın yaptığı düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. Kurallar: METHODOLOGY.tr.md.

## Ortam

Ajanlar: AI IQ 300 1.2.0. Modeller: Nemotron 3 Ultra 550B (`nvidia:nvidia/nemotron-3-ultra-550b-a55b`), Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Görev dili: en. Tarih: 2026-12-12 14:58 – 16:44. API anahtarı başına hız sınırı (402/429): key1 298.

## Özet

### Nemotron 3.5 Super 120B

Görev galibiyeti (yüksek puan): AI IQ 300 0, berabere 0

|  | AI IQ 300 |
|---|---|
| Ortalama puan (0–100) | 98.5 |
| Tam başarılı | 18 |
| Tüm kontroller geçti (kalite de) | 18 |
| Bitmedi, iş tam | 0 |
| Başarısız | 2 |
| Başarı oranı | 90% |
| Girdi token | 4,005,099 |
| Çıktı token | 181,969 |
| Toplam token | 4,187,068 |
| Çıktı token / sn | 106.9 |
| İstek başına çıktı token / sn (medyan) | 148.2 |
| İlk token (medyan) | 0.9 s |
| Toplam süre | 34.8 min |
| İstek | 220 |
| Araç çağrısı | 238 |
| Başarısız araç çağrısı | 23 |
| Sıfır olmayan çıkışlı komut | 23 |
| Görevi bozan hata | 0 |
| Sağlayıcı hatası (HTTP ≥ 400) | 0 |
| Hız sınırı (402/429) | 0 |
| Bitti dedi, kontrol geçmedi | 2 |
| Sorulan soru | 0 |
| Başarılı görev başına token | 232,615 |
| 100K token başına puan | 47.07 |
| Dakika başına puan | 56.68 |

### Nemotron 3 Ultra 550B

Görev galibiyeti (yüksek puan): AI IQ 300 0, berabere 0

|  | AI IQ 300 |
|---|---|
| Ortalama puan (0–100) | 93.0 |
| Tam başarılı | 16 |
| Tüm kontroller geçti (kalite de) | 15 |
| Bitmedi, iş tam | 0 |
| Başarısız | 4 |
| Başarı oranı | 80% |
| Girdi token | 4,862,959 |
| Çıktı token | 102,340 |
| Toplam token | 4,965,299 |
| Çıktı token / sn | 53.2 |
| İstek başına çıktı token / sn (medyan) | 68.0 |
| İlk token (medyan) | 0.5 s |
| Toplam süre | 68.6 min |
| İstek | 561 |
| Araç çağrısı | 264 |
| Başarısız araç çağrısı | 35 |
| Sıfır olmayan çıkışlı komut | 32 |
| Görevi bozan hata | 0 |
| Sağlayıcı hatası (HTTP ≥ 400) | 299 |
| Hız sınırı (402/429) | 298 |
| Bitti dedi, kontrol geçmedi | 4 |
| Sorulan soru | 0 |
| Başarılı görev başına token | 310,331 |
| 100K token başına puan | 37.47 |
| Dakika başına puan | 27.11 |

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
| L1 | r_ini_json | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 8/8 | 100.0 | 50,520 | 3,614 | 170.2 | 27 s | 6 | 0 | 0 |
| L1 | r_units | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 29/29 | 100.0 | 49,985 | 1,932 | 127.8 | 22 s | 6 | 0 | 0 |
| L2 | h_java_roman | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 41,832 | 7,236 | 149.7 | 1.1 min | 5 | 0 | 0 |
| L2 | h_js_wordfreq | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 150,742 | 13,228 | 107.4 | 2.3 min | 10 | 1 | 1 |
| L2 | h_md_report | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 39,901 | 1,189 | 170.4 | 12 s | 5 | 0 | 0 |
| L2 | r_rate_limiter | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 16/16 | 100.0 | 96,748 | 3,563 | 148.0 | 35 s | 9 | 1 | 1 |
| L2 | r_web_eol | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 4/4 | 100.0 | 58,746 | 1,073 | 154.1 | 24 s | 5 | 0 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 10/10 | 100.0 | 76,679 | 10,539 | 98.4 | 1.9 min | 8 | 0 | 0 |
| L3 | h_php_register | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 1,170,624 | 34,028 | 103.5 | 6.8 min | 37 | 9 | 9 |
| L3 | h_ts_money | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 195,440 | 14,079 | 125.3 | 2.2 min | 16 | 1 | 1 |
| L3 | r_office_docs | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 65,665 | 4,895 | 143.1 | 41 s | 6 | 0 | 0 |
| L3 | r_split_module | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 8/8 | 100.0 | 67,138 | 6,862 | 163.7 | 51 s | 7 | 0 | 0 |
| L4 | h_bug_catalog | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 12/12 | 100.0 | 43,908 | 3,201 | 141.9 | 28 s | 5 | 0 | 0 |
| L4 | r_flaky_tests | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 14/14 | 100.0 | 51,668 | 2,514 | 141.6 | 32 s | 6 | 0 | 0 |
| L4 | r_race_fix | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 174,758 | 7,007 | 108.1 | 1.4 min | 13 | 3 | 3 |
| L5 | h_long_booking | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 20/21 | 80.9 | 559,862 | 12,055 | 57.3 | 4.2 min | 27 | 1 | 1 |
| L5 | r_static_site | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 14/14 | 100.0 | 86,878 | 13,278 | 142.6 | 1.7 min | 8 | 1 | 1 |
| L5 | r_web_pdf_report | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 12/12 | 100.0 | 224,018 | 4,314 | 97.0 | 1.4 min | 8 | 0 | 0 |
| L6 | r_cron | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 30/31 | 90.0 | 726,499 | 32,992 | 98.2 | 6.3 min | 26 | 4 | 4 |
| L6 | r_legacy_upgrade | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 10/10 | 100.0 | 73,488 | 4,370 | 102.6 | 52 s | 7 | 2 | 2 |

#### Koşu ayrıntıları

- **L1 r_ini_json · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L1 r_units · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 h_java_roman · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 h_js_wordfreq · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L2 h_md_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 r_rate_limiter · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 r_web_eol · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L3 h_csv_sqlite · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 h_php_register · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.4 s
- **L3 h_ts_money · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 r_office_docs · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 r_split_module · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L4 h_bug_catalog · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L4 r_flaky_tests · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L4 r_race_fix · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L5 h_long_booking · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `hidden: test_bookings_order_and_ids_not_reused`; İlk token (medyan): 1.0 s
- **L5 r_static_site · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L5 r_web_pdf_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L6 r_cron · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `own tests written`; İlk token (medyan): 1.1 s
- **L6 r_legacy_upgrade · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s

### Nemotron 3 Ultra 550B

| Seviye | Görev | Ajan | Başlama | API anahtarı | Bitiş | Kontrol | Ortalama puan | Girdi token | Çıktı token | Çıktı token / sn | Süre | İstek | Başarısız araç çağrısı | Sıfır olmayan çıkışlı komut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | r_ini_json | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 8/8 | 100.0 | 51,671 | 1,384 | 37.9 | 1.7 min | 15 | 0 | 0 |
| L1 | r_units | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 29/29 | 100.0 | 73,989 | 2,274 | 41.1 | 1.3 min | 12 | 2 | 2 |
| L2 | h_java_roman | AI IQ 300 | önce | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 6/7 | 85.0 | 477,046 | 8,824 | 61.3 | 8.3 min | 79 | 12 | 12 |
| L2 | h_js_wordfreq | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 10/13 | 60.6 | 363,729 | 6,292 | 78.0 | 4.9 min | 49 | 1 | 1 |
| L2 | h_md_report | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 50,665 | 1,272 | 57.9 | 1.1 min | 12 | 0 | 0 |
| L2 | r_rate_limiter | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 16/16 | 100.0 | 131,604 | 6,007 | 48.8 | 2.6 min | 14 | 2 | 2 |
| L2 | r_web_eol | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 4/4 | 100.0 | 59,413 | 600 | 79.9 | 38 s | 8 | 0 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 10/10 | 100.0 | 98,549 | 1,611 | 53.6 | 1.5 min | 22 | 0 | 0 |
| L3 | h_php_register | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 258,383 | 3,180 | 53.0 | 4.2 min | 45 | 0 | 0 |
| L3 | h_ts_money | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 61,641 | 1,675 | 44.1 | 57 s | 10 | 0 | 0 |
| L3 | r_office_docs | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 5/8 | 46.0 | 106,813 | 2,103 | 32.7 | 2.4 min | 18 | 0 | 0 |
| L3 | r_split_module | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 8/8 | 100.0 | 137,340 | 2,194 | 67.8 | 3.7 min | 40 | 1 | 1 |
| L4 | h_bug_catalog | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 12/12 | 100.0 | 123,365 | 2,619 | 73.9 | 1.8 min | 22 | 1 | 1 |
| L4 | r_flaky_tests | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 14/14 | 100.0 | 74,661 | 1,373 | 58.3 | 1.0 min | 13 | 0 | 0 |
| L4 | r_race_fix | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 79,488 | 3,361 | 70.1 | 1.8 min | 19 | 0 | 0 |
| L5 | h_long_booking | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 21/21 | 100.0 | 786,508 | 19,404 | 54.0 | 10.8 min | 68 | 4 | 4 |
| L5 | r_static_site | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 13/14 | 79.1 | 131,668 | 3,582 | 65.2 | 1.9 min | 20 | 0 | 0 |
| L5 | r_web_pdf_report | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 12/12 | 100.0 | 1,018,181 | 5,722 | 60.3 | 5.3 min | 46 | 1 | 0 |
| L6 | r_cron | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 30/31 | 90.0 | 671,257 | 25,994 | 47.3 | 10.7 min | 30 | 8 | 6 |
| L6 | r_legacy_upgrade | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 10/10 | 100.0 | 106,988 | 2,869 | 45.1 | 2.1 min | 19 | 3 | 3 |

#### Koşu ayrıntıları

- **L1 r_ini_json · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 9
- **L1 r_units · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 4
- **L2 h_java_roman · AI IQ 300** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `one source file`; İlk token (medyan): 0.4 s; Hız sınırı (402/429): 45
- **L2 h_js_wordfreq · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `topWords: Turkish I / İ lower-casing`, `CLI --top 3 prints word<TAB>count`, `CLI default is 10 lines`; İlk token (medyan): 0.5 s; Hız sınırı (402/429): 28
- **L2 h_md_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.4 s; Hız sınırı (402/429): 6
- **L2 r_rate_limiter · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s; Hız sınırı (402/429): 5
- **L2 r_web_eol · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.7 s; Hız sınırı (402/429): 4
- **L3 h_csv_sqlite · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.1 s; Hız sınırı (402/429): 13
- **L3 h_php_register · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 29
- **L3 h_ts_money · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s; Hız sınırı (402/429): 4
- **L3 r_office_docs · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `report.docx: Heading 1 "Expense Report"`, `grand total 5967.09 in a paragraph`, `report.docx: Heading 1 "Expense Report"`; İlk token (medyan): 0.6 s; Hız sınırı (402/429): 9
- **L3 r_split_module · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 27
- **L4 h_bug_catalog · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.6 s; Hız sınırı (402/429): 11
- **L4 r_flaky_tests · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s; Hız sınırı (402/429): 5
- **L4 r_race_fix · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 11
- **L5 h_long_booking · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.4 s; Hız sınırı (402/429): 35
- **L5 r_static_site · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `bold, italic, inline code`; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 9
- **L5 r_web_pdf_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.7 s; Hız sınırı (402/429): 25
- **L6 r_cron · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `own tests written`; İlk token (medyan): 1.4 s; Hız sınırı (402/429): 10
- **L6 r_legacy_upgrade · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.5 s; Hız sınırı (402/429): 9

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
