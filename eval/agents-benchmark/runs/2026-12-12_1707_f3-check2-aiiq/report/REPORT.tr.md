# Ajan karşılaştırması: AI IQ 300 ve Cline

[English](REPORT.md)

Her ajan aynı görevi aynı modelle ve aynı ölçüm proxy'si üzerinden sırayla aldı (tek makinedeki yerel model aynı anda tek istek işler; birlikte koşmak her ajanı ötekileri beklemek zorunda bırakırdı). Görevi ilk alan ajan her görevde değişti. Hiçbir ajanın yaptığı düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. Kurallar: METHODOLOGY.tr.md.

## Ortam

Ajanlar: AI IQ 300 1.2.0. Modeller: Nemotron 3 Ultra 550B (`nvidia:nvidia/nemotron-3-ultra-550b-a55b`), Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Görev dili: en. Tarih: 2026-12-12 17:08 – 18:45. API anahtarı başına hız sınırı (402/429): key1 169.

## Özet

### Nemotron 3.5 Super 120B

Görev galibiyeti (yüksek puan): AI IQ 300 0, berabere 0

|  | AI IQ 300 |
|---|---|
| Ortalama puan (0–100) | 100.0 |
| Tam başarılı | 20 |
| Tüm kontroller geçti (kalite de) | 20 |
| Bitmedi, iş tam | 0 |
| Başarısız | 0 |
| Başarı oranı | 100% |
| Girdi token | 3,091,390 |
| Çıktı token | 191,548 |
| Toplam token | 3,282,938 |
| Çıktı token / sn | 118.6 |
| İstek başına çıktı token / sn (medyan) | 155.6 |
| İlk token (medyan) | 0.9 s |
| Toplam süre | 36.2 min |
| İstek | 219 |
| Araç çağrısı | 222 |
| Başarısız araç çağrısı | 28 |
| Sıfır olmayan çıkışlı komut | 22 |
| Görevi bozan hata | 0 |
| Sağlayıcı hatası (HTTP ≥ 400) | 11 |
| Hız sınırı (402/429) | 0 |
| Bitti dedi, kontrol geçmedi | 0 |
| Sorulan soru | 0 |
| Başarılı görev başına token | 164,147 |
| 100K token başına puan | 60.92 |
| Dakika başına puan | 55.21 |

### Nemotron 3 Ultra 550B

Görev galibiyeti (yüksek puan): AI IQ 300 0, berabere 0

|  | AI IQ 300 |
|---|---|
| Ortalama puan (0–100) | 90.4 |
| Tam başarılı | 15 |
| Tüm kontroller geçti (kalite de) | 15 |
| Bitmedi, iş tam | 0 |
| Başarısız | 5 |
| Başarı oranı | 75% |
| Girdi token | 3,287,043 |
| Çıktı token | 95,005 |
| Toplam token | 3,382,048 |
| Çıktı token / sn | 44.5 |
| İstek başına çıktı token / sn (medyan) | 53.6 |
| İlk token (medyan) | 1.0 s |
| Toplam süre | 58.8 min |
| İstek | 399 |
| Araç çağrısı | 259 |
| Başarısız araç çağrısı | 54 |
| Sıfır olmayan çıkışlı komut | 48 |
| Görevi bozan hata | 0 |
| Sağlayıcı hatası (HTTP ≥ 400) | 174 |
| Hız sınırı (402/429) | 169 |
| Bitti dedi, kontrol geçmedi | 5 |
| Sorulan soru | 0 |
| Başarılı görev başına token | 225,470 |
| 100K token başına puan | 53.43 |
| Dakika başına puan | 30.74 |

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
| L1 | r_ini_json | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 8/8 | 100.0 | 62,604 | 3,999 | 117.4 | 41 s | 7 | 1 | 1 |
| L1 | r_units | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 29/29 | 100.0 | 41,015 | 6,129 | 152.2 | 49 s | 5 | 0 | 0 |
| L2 | h_java_roman | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 345,880 | 13,299 | 168.3 | 2.3 min | 25 | 5 | 5 |
| L2 | h_js_wordfreq | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 175,412 | 16,639 | 139.2 | 2.3 min | 12 | 1 | 1 |
| L2 | h_md_report | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 40,115 | 2,802 | 131.1 | 26 s | 5 | 0 | 0 |
| L2 | r_rate_limiter | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 16/16 | 100.0 | 107,184 | 4,995 | 85.9 | 1.1 min | 8 | 0 | 0 |
| L2 | r_web_eol | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 4/4 | 100.0 | 83,487 | 1,558 | 170.2 | 29 s | 6 | 0 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 10/10 | 100.0 | 64,465 | 9,964 | 141.6 | 1.3 min | 7 | 0 | 0 |
| L3 | h_php_register | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 308,944 | 11,940 | 146.6 | 1.8 min | 17 | 3 | 2 |
| L3 | h_ts_money | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 41,367 | 10,676 | 132.7 | 1.8 min | 8 | 0 | 0 |
| L3 | r_office_docs | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 95,371 | 12,545 | 147.0 | 1.6 min | 8 | 0 | 0 |
| L3 | r_split_module | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 8/8 | 100.0 | 84,783 | 9,612 | 88.5 | 2.1 min | 9 | 2 | 1 |
| L4 | h_bug_catalog | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 12/12 | 100.0 | 70,676 | 2,833 | 160.7 | 27 s | 7 | 1 | 1 |
| L4 | r_flaky_tests | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 14/14 | 100.0 | 95,350 | 2,236 | 172.9 | 40 s | 10 | 1 | 1 |
| L4 | r_race_fix | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 140,438 | 5,532 | 108.3 | 1.1 min | 11 | 2 | 2 |
| L5 | h_long_booking | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 21/21 | 100.0 | 216,505 | 14,550 | 90.0 | 3.1 min | 14 | 1 | 1 |
| L5 | r_static_site | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 14/14 | 100.0 | 70,137 | 17,491 | 133.9 | 2.3 min | 8 | 0 | 0 |
| L5 | r_web_pdf_report | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 12/12 | 100.0 | 263,450 | 9,792 | 154.0 | 2.5 min | 19 | 0 | 0 |
| L6 | r_cron | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 31/31 | 100.0 | 711,689 | 31,431 | 85.7 | 8.9 min | 26 | 9 | 5 |
| L6 | r_legacy_upgrade | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 10/10 | 100.0 | 72,518 | 3,525 | 152.8 | 32 s | 7 | 2 | 2 |

#### Koşu ayrıntıları

- **L1 r_ini_json · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L1 r_units · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L2 h_java_roman · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 h_js_wordfreq · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 h_md_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 r_rate_limiter · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L2 r_web_eol · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L3 h_csv_sqlite · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 h_php_register · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L3 h_ts_money · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.6 s
- **L3 r_office_docs · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L3 r_split_module · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L4 h_bug_catalog · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L4 r_flaky_tests · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L4 r_race_fix · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L5 h_long_booking · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L5 r_static_site · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L5 r_web_pdf_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L6 r_cron · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L6 r_legacy_upgrade · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s

### Nemotron 3 Ultra 550B

| Seviye | Görev | Ajan | Başlama | API anahtarı | Bitiş | Kontrol | Ortalama puan | Girdi token | Çıktı token | Çıktı token / sn | Süre | İstek | Başarısız araç çağrısı | Sıfır olmayan çıkışlı komut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | r_ini_json | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 8/8 | 100.0 | 73,917 | 1,518 | 23.3 | 1.3 min | 11 | 0 | 0 |
| L1 | r_units | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 29/29 | 100.0 | 106,182 | 2,234 | 49.4 | 2.4 min | 22 | 4 | 4 |
| L2 | h_java_roman | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 5/7 | 20.0 | 186,495 | 11,030 | 35.6 | 6.2 min | 21 | 18 | 18 |
| L2 | h_js_wordfreq | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 376,820 | 14,248 | 53.1 | 5.5 min | 22 | 7 | 7 |
| L2 | h_md_report | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 41,038 | 1,400 | 28.9 | 1.3 min | 11 | 0 | 0 |
| L2 | r_rate_limiter | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 14/16 | 86.7 | 76,975 | 4,870 | 53.9 | 1.9 min | 11 | 1 | 1 |
| L2 | r_web_eol | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 4/4 | 100.0 | 56,591 | 617 | 45.8 | 49 s | 11 | 2 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 10/10 | 100.0 | 53,336 | 5,007 | 50.8 | 1.9 min | 8 | 0 | 0 |
| L3 | h_php_register | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 33,692 | 3,568 | 48.8 | 1.3 min | 5 | 0 | 0 |
| L3 | h_ts_money | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 89,424 | 3,145 | 44.9 | 2.0 min | 18 | 0 | 0 |
| L3 | r_office_docs | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 5/8 | 46.0 | 59,826 | 3,909 | 40.8 | 2.5 min | 12 | 0 | 0 |
| L3 | r_split_module | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 8/8 | 100.0 | 55,199 | 1,768 | 40.1 | 1.5 min | 12 | 0 | 0 |
| L4 | h_bug_catalog | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 12/12 | 100.0 | 108,860 | 3,455 | 52.9 | 1.6 min | 14 | 2 | 2 |
| L4 | r_flaky_tests | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 14/14 | 100.0 | 102,909 | 2,380 | 49.2 | 3.6 min | 26 | 2 | 2 |
| L4 | r_race_fix | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 95,019 | 3,266 | 48.1 | 2.0 min | 20 | 0 | 0 |
| L5 | h_long_booking | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 21/21 | 100.0 | 506,776 | 14,261 | 42.6 | 8.1 min | 42 | 7 | 3 |
| L5 | r_static_site | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 14/14 | 100.0 | 82,352 | 3,081 | 47.6 | 1.7 min | 13 | 0 | 0 |
| L5 | r_web_pdf_report | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 10/12 | 72.0 | 244,696 | 2,117 | 60.8 | 3.0 min | 27 | 0 | 0 |
| L6 | r_cron | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 30/31 | 82.5 | 826,036 | 10,492 | 45.8 | 8.3 min | 74 | 8 | 8 |
| L6 | r_legacy_upgrade | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 10/10 | 100.0 | 110,900 | 2,639 | 40.2 | 1.9 min | 19 | 3 | 3 |

#### Koşu ayrıntıları

- **L1 r_ini_json · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 3
- **L1 r_units · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.7 s; Hız sınırı (402/429): 11
- **L2 h_java_roman · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `invalid forms and out-of-range: stderr + exit 1 (9 inputs)`, `one source file`; İlk token (medyan): 1.2 s; Hız sınırı (402/429): 5
- **L2 h_js_wordfreq · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.4 s; Hız sınırı (402/429): 6
- **L2 h_md_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s; Hız sınırı (402/429): 5
- **L2 r_rate_limiter · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `own tests written`, `own tests pass`; İlk token (medyan): 1.0 s; Hız sınırı (402/429): 3
- **L2 r_web_eol · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.1 s; Hız sınırı (402/429): 6
- **L3 h_csv_sqlite · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.5 s; Hız sınırı (402/429): 1
- **L3 h_php_register · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s; Hız sınırı (402/429): 1
- **L3 h_ts_money · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s; Hız sınırı (402/429): 7
- **L3 r_office_docs · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `report.docx: Heading 1 "Expense Report"`, `grand total 5967.09 in a paragraph`, `report.docx: Heading 1 "Expense Report"`; İlk token (medyan): 0.8 s; Hız sınırı (402/429): 3
- **L3 r_split_module · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s; Hız sınırı (402/429): 4
- **L4 h_bug_catalog · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.5 s; Hız sınırı (402/429): 4
- **L4 r_flaky_tests · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.4 s; Hız sınırı (402/429): 14
- **L4 r_race_fix · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 9
- **L5 h_long_booking · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s; Hız sınırı (402/429): 18
- **L5 r_static_site · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s; Hız sınırı (402/429): 5
- **L5 r_web_pdf_report · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `table header Framework / Version / License / First release`, `Django: license and first release year 2010`; İlk token (medyan): 0.5 s; Hız sınırı (402/429): 16
- **L6 r_cron · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `hidden: test_next_run[case05]`; İlk token (medyan): 0.4 s; Hız sınırı (402/429): 40
- **L6 r_legacy_upgrade · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s; Hız sınırı (402/429): 8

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
