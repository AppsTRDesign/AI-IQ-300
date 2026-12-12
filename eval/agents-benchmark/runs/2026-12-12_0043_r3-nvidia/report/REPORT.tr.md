# Ajan karşılaştırması: AI IQ 300, Cline, OpenCode, Roo Code ve Continue

[English](REPORT.md)

Her ajan aynı görevi aynı modelle ve aynı ölçüm proxy'si üzerinden sırayla aldı (tek makinedeki yerel model aynı anda tek istek işler; birlikte koşmak her ajanı ötekileri beklemek zorunda bırakırdı). Görevi ilk alan ajan her görevde değişti. Hiçbir ajanın yaptığı düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. Kurallar: METHODOLOGY.tr.md.

## Ortam

Ajanlar: AI IQ 300 1.2.0, Cline 3.0.76, Continue 1.5.47, OpenCode 2.4.5, Roo Code 0.1.17. Modeller: Nemotron 3 Ultra 550B (`nvidia:nvidia/nemotron-3-ultra-550b-a55b`), Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Görev dili: en. Tarih: 2026-12-12 08:30.

## Özet

### Nemotron 3.5 Super 120B

Görev galibiyeti (yüksek puan): AI IQ 300 9, Cline 1, OpenCode 2, Roo Code 1, Continue 7, berabere 0

|  | AI IQ 300 | Cline | OpenCode | Roo Code | Continue |
|---|---|---|---|---|---|
| Ortalama puan (0–100) | **95.2** | 88.7 | 76.0 | 77.5 | 81.4 |
| Tam başarılı | 18 | **19** | 14 | 16 | 15 |
| Tüm kontroller geçti (kalite de) | 18 | **19** | 13 | 13 | 12 |
| Bitmedi, iş tam | 0 | 1 | 1 | 0 | 2 |
| Başarısız | 2 | **1** | 6 | 4 | 5 |
| Başarı oranı | 90% | **95%** | 70% | 80% | 75% |
| Girdi token | 2,308,045 | 15,174,406 | 3,402,393 | 6,710,563 | **2,179,466** |
| Çıktı token | 157,904 | 337,196 | 215,456 | 240,208 | **139,588** |
| Toplam token | 2,465,949 | 15,511,602 | 3,617,849 | 6,950,771 | **2,319,054** |
| Çıktı token / sn | 143.4 | 144.3 | **162.0** | 134.2 | 147.6 |
| İstek başına çıktı token / sn (medyan) | 162.7 | 164.8 | 164.5 | 175.2 | **175.4** |
| İlk token (medyan) | 0.9 s | 0.9 s | 0.9 s | 1.0 s | **0.6 s** |
| Toplam süre | 23.3 min | 53.6 min | 27.4 min | 45.6 min | **20.3 min** |
| İstek | **174** | 440 | 229 | 302 | 236 |
| Araç çağrısı | 204 | 455 | 284 | 356 | 211 |
| Başarısız araç çağrısı | 21 | 135 | — | — | 52 |
| Başarısız komut | 18 | 107 | — | — | 36 |
| Görevi bozan hata | **0** | 1 | 2 | 2 | 2 |
| Sağlayıcı hatası (HTTP ≥ 400) | 0 | 0 | 0 | 0 | 0 |
| Hız sınırı (402/429) | 0 | 0 | 0 | 0 | 0 |
| Bitti dedi, kontrol geçmedi | 2 | **0** | 4 | 2 | 3 |
| Sorulan soru | 0 | 0 | 0 | 0 | 0 |
| Başarılı görev başına token | **136,997** | 816,400 | 258,418 | 434,423 | 154,604 |
| 100K token başına puan | **77.17** | 11.44 | 42.04 | 22.30 | 70.22 |
| Dakika başına puan | **81.61** | 33.10 | 55.50 | 33.98 | 80.15 |

### Nemotron 3 Ultra 550B

Görev galibiyeti (yüksek puan): AI IQ 300 6, Cline 1, OpenCode 1, Roo Code 3, Continue 7, berabere 2

|  | AI IQ 300 | Cline | OpenCode | Roo Code | Continue |
|---|---|---|---|---|---|
| Ortalama puan (0–100) | **89.3** | 58.5 | 73.9 | 87.6 | 81.8 |
| Tam başarılı | 16 | 8 | 9 | **18** | 13 |
| Tüm kontroller geçti (kalite de) | **15** | 7 | 7 | 13 | 9 |
| Bitmedi, iş tam | 1 | 8 | 1 | 0 | 1 |
| Başarısız | 4 | 12 | 11 | **2** | 7 |
| Başarı oranı | 80% | 40% | 45% | **90%** | 65% |
| Girdi token | 5,506,913 | **5,129,269** | 5,907,542 | 7,536,545 | 10,116,709 |
| Çıktı token | 107,988 | 133,460 | **102,483** | 104,158 | 119,418 |
| Toplam token | 5,614,901 | **5,262,729** | 6,010,025 | 7,640,703 | 10,236,127 |
| Çıktı token / sn | 70.3 | 66.5 | **71.0** | 64.7 | 66.0 |
| İstek başına çıktı token / sn (medyan) | **90.6** | 85.5 | 83.9 | 80.6 | 80.4 |
| İlk token (medyan) | 1.2 s | 1.0 s | 0.9 s | 1.0 s | **0.8 s** |
| Toplam süre | **39.2 min** | 49.3 min | 59.4 min | 58.9 min | 77.4 min |
| İstek | **355** | 411 | 658 | 732 | 1,583 |
| Araç çağrısı | 292 | 289 | 382 | 372 | 384 |
| Başarısız araç çağrısı | 57 | 85 | 69 | — | 79 |
| Başarısız komut | 53 | 69 | 61 | — | 71 |
| Görevi bozan hata | 1 | 11 | 2 | **0** | 1 |
| Sağlayıcı hatası (HTTP ≥ 400) | **22** | 115 | 250 | 356 | 1,169 |
| Hız sınırı (402/429) | 22 | 115 | 249 | 356 | 1,168 |
| Bitti dedi, kontrol geçmedi | 3 | **1** | 9 | 2 | 6 |
| Sorulan soru | 0 | 0 | 0 | 0 | 0 |
| Başarılı görev başına token | **350,931** | 657,841 | 667,781 | 424,484 | 787,394 |
| 100K token başına puan | **31.82** | 22.22 | 24.60 | 22.94 | 15.99 |
| Dakika başına puan | **45.63** | 23.75 | 24.91 | 29.77 | 21.13 |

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

| Seviye | Görev | Ajan | Başlama | API anahtarı | Bitiş | Kontrol | Ortalama puan | Girdi token | Çıktı token | Çıktı token / sn | Süre | İstek | Başarısız araç çağrısı | Başarısız komut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | r_ini_json | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 8/8 | 95.7 | 50,744 | 3,732 | 158.7 | 29 s | 6 | 0 | 0 |
| L1 | r_ini_json | Cline | sonra | key2 | Bitti, tüm kontroller | 8/8 | 89.9 | 99,781 | 6,869 | 115.9 | 1.2 min | 9 | 3 | 3 |
| L1 | r_ini_json | OpenCode | önce | key1 | Bitti dedi, kontrol geçmedi | 3/8 | 30.0 | 53,456 | 8,085 | 177.1 | 53 s | 6 | 1 | 1 |
| L1 | r_ini_json | Roo Code | sonra | key2 | Bitti, tüm kontroller | 8/8 | 89.5 | 115,839 | 7,982 | 140.8 | 1.2 min | 10 | — | — |
| L1 | r_ini_json | Continue | sonra | key1 | Bitti, tüm kontroller | 8/8 | 97.2 | 23,455 | 7,787 | 146.8 | 59 s | 7 | 1 | 0 |
| L1 | r_units | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 29/29 | 92.0 | 69,132 | 8,234 | 172.0 | 60 s | 7 | 1 | 1 |
| L1 | r_units | Cline | önce | key2 | Bitti, tüm kontroller | 29/29 | 93.2 | 68,694 | 5,682 | 171.8 | 44 s | 7 | 1 | 1 |
| L1 | r_units | OpenCode | sonra | key1 | Bitti, tüm kontroller | 29/29 | 94.5 | 49,019 | 6,474 | 171.9 | 49 s | 6 | 1 | 1 |
| L1 | r_units | Roo Code | sonra | key2 | Bitti, tüm kontroller | 29/29 | 93.5 | 56,643 | 4,698 | 144.2 | 53 s | 5 | — | — |
| L1 | r_units | Continue | sonra | key1 | Bitti, tüm kontroller | 29/29 | 100.0 | 33,150 | 3,259 | 159.6 | 29 s | 8 | 2 | 2 |
| L2 | h_java_roman | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 7/7 | 100.0 | 53,781 | 6,759 | 156.4 | 57 s | 6 | 0 | 0 |
| L2 | h_java_roman | Cline | önce | key2 | Bitti, tüm kontroller | 7/7 | 85.5 | 3,970,656 | 56,795 | 119.2 | 13.0 min | 80 | 29 | 27 |
| L2 | h_java_roman | OpenCode | sonra | key1 | Bitti, tüm kontroller | 7/7 | 94.8 | 81,374 | 13,219 | 187.0 | 1.4 min | 7 | 1 | 1 |
| L2 | h_java_roman | Roo Code | sonra | key2 | Çöktü / hata | 6/7 | 31.7 | 191,447 | 35,231 | 68.4 | 9.2 min | 13 | — | — |
| L2 | h_java_roman | Continue | sonra | key1 | Bitmedi, ama tüm F ve R kontrolleri geçti | 7/7 | 38.9 | 165,690 | 10,291 | 122.4 | 2.0 min | 25 | 0 | 0 |
| L2 | h_js_wordfreq | AI IQ 300 | önce | key-aiiq | Bitti, tüm kontroller | 13/13 | 87.7 | 146,002 | 11,180 | 141.9 | 1.5 min | 11 | 2 | 2 |
| L2 | h_js_wordfreq | Cline | sonra | key2 | Bitti, tüm kontroller | 13/13 | 87.0 | 236,491 | 15,952 | 157.0 | 2.1 min | 13 | 4 | 3 |
| L2 | h_js_wordfreq | OpenCode | sonra | key1 | Bitti dedi, kontrol geçmedi | 11/13 | 71.4 | 117,805 | 10,564 | 180.0 | 1.2 min | 10 | 2 | 2 |
| L2 | h_js_wordfreq | Roo Code | sonra | key2 | Bitti, tüm kontroller | 13/13 | 87.5 | 169,205 | 12,209 | 158.9 | 1.6 min | 10 | — | — |
| L2 | h_js_wordfreq | Continue | sonra | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 11,049 | 4,389 | 164.4 | 30 s | 3 | 0 | 0 |
| L2 | h_md_report | AI IQ 300 | sonra | key-aiiq | Bitti dedi, kontrol geçmedi | 6/7 | 80.0 | 39,902 | 1,329 | 189.9 | 12 s | 5 | 0 | 0 |
| L2 | h_md_report | Cline | sonra | key1 | Bitti, tüm kontroller | 7/7 | 92.7 | 96,477 | 4,633 | 131.0 | 46 s | 9 | 2 | 2 |
| L2 | h_md_report | OpenCode | önce | key2 | Bitti, tüm kontroller | 7/7 | 94.9 | 66,871 | 6,272 | 167.1 | 44 s | 9 | 2 | 2 |
| L2 | h_md_report | Roo Code | sonra | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 53,988 | 1,730 | 134.9 | 22 s | 5 | — | — |
| L2 | h_md_report | Continue | sonra | key2 | Bitti dedi, kontrol geçmedi | 6/7 | 79.8 | 24,173 | 2,803 | 170.4 | 22 s | 7 | 0 | 0 |
| L2 | r_rate_limiter | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 16/16 | 90.3 | 110,941 | 5,841 | 97.4 | 1.4 min | 8 | 1 | 1 |
| L2 | r_rate_limiter | Cline | sonra | key1 | Bitti, tüm kontroller | 16/16 | 89.8 | 160,965 | 8,986 | 171.5 | 1.2 min | 12 | 4 | 3 |
| L2 | r_rate_limiter | OpenCode | sonra | key2 | Bitti, tüm kontroller | 16/16 | 94.0 | 58,507 | 6,925 | 183.6 | 46 s | 7 | 1 | 1 |
| L2 | r_rate_limiter | Roo Code | önce | key1 | Bitti, tüm kontroller | 16/16 | 90.4 | 140,591 | 6,963 | 169.6 | 60 s | 10 | — | — |
| L2 | r_rate_limiter | Continue | sonra | key2 | Bitti, tüm kontroller | 16/16 | 100.0 | 28,478 | 4,998 | 174.5 | 35 s | 6 | 2 | 2 |
| L2 | r_web_eol | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 4/4 | 91.0 | 81,444 | 1,046 | 147.7 | 29 s | 6 | 0 | 0 |
| L2 | r_web_eol | Cline | sonra | key1 | Bitti, tüm kontroller | 4/4 | 88.6 | 185,009 | 2,926 | 162.6 | 32 s | 11 | 4 | 1 |
| L2 | r_web_eol | OpenCode | sonra | key2 | Bitmedi, ama tüm F ve R kontrolleri geçti | 4/4 | 38.9 | 116,815 | 4,190 | 193.9 | 28 s | 9 | 4 | 0 |
| L2 | r_web_eol | Roo Code | sonra | key1 | Bitti dedi, kontrol geçmedi | 3/4 | 52.9 | 1,705,001 | 7,229 | 164.2 | 1.9 min | 35 | — | — |
| L2 | r_web_eol | Continue | önce | key2 | Bitti, tüm kontroller | 4/4 | 100.0 | 35,337 | 695 | 139.0 | 11 s | 5 | 1 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 10/10 | 100.0 | 41,918 | 5,229 | 171.8 | 37 s | 5 | 0 | 0 |
| L3 | h_csv_sqlite | Cline | sonra | key1 | Bitti, tüm kontroller | 10/10 | 91.5 | 117,737 | 6,355 | 114.9 | 1.2 min | 11 | 6 | 4 |
| L3 | h_csv_sqlite | OpenCode | önce | key2 | Bitti, tüm kontroller | 10/10 | 88.5 | 212,420 | 16,834 | 151.1 | 2.1 min | 16 | 4 | 4 |
| L3 | h_csv_sqlite | Roo Code | sonra | key1 | Bitti, tüm kontroller | 10/10 | 90.5 | 121,772 | 11,276 | 152.3 | 1.5 min | 10 | — | — |
| L3 | h_csv_sqlite | Continue | sonra | key2 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 9/10 | 81.6 | 48,490 | 7,730 | 165.5 | 56 s | 12 | 1 | 1 |
| L3 | h_php_register | AI IQ 300 | sonra | key-aiiq | Bitti dedi, kontrol geçmedi | 12/13 | 92.0 | 267,378 | 18,639 | 162.3 | 2.3 min | 16 | 4 | 2 |
| L3 | h_php_register | Cline | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 4,615,716 | 67,182 | 132.4 | 10.7 min | 78 | 23 | 20 |
| L3 | h_php_register | OpenCode | sonra | key2 | Süreç öldürdü | 12/13 | 0.0 | 300,344 | 16,595 | 179.0 | 2.0 min | 21 | — | — |
| L3 | h_php_register | Roo Code | sonra | key1 | Bitti dedi, kontrol geçmedi | 3/13 | 16.5 | 79,795 | 16,525 | 159.1 | 2.0 min | 7 | — | — |
| L3 | h_php_register | Continue | sonra | key2 | Bitti dedi, kontrol geçmedi | 3/13 | 16.5 | 6,697 | 8,987 | 154.0 | 1.0 min | 2 | 0 | 0 |
| L3 | h_ts_money | AI IQ 300 | önce | key-aiiq | Bitti, tüm kontroller | 13/13 | 98.7 | 54,264 | 9,612 | 158.9 | 1.1 min | 6 | 0 | 0 |
| L3 | h_ts_money | Cline | sonra | key2 | Bitti, tüm kontroller | 13/13 | 94.4 | 135,288 | 8,521 | 203.1 | 54 s | 10 | 3 | 2 |
| L3 | h_ts_money | OpenCode | sonra | key1 | Bitti, tüm kontroller | 13/13 | 93.3 | 116,932 | 10,655 | 167.9 | 1.3 min | 10 | 3 | 3 |
| L3 | h_ts_money | Roo Code | sonra | key2 | Bitti, tüm kontroller | 13/13 | 97.8 | 68,747 | 7,949 | 176.8 | 56 s | 6 | — | — |
| L3 | h_ts_money | Continue | sonra | key1 | Bitti, tüm kontroller | 13/13 | 99.2 | 55,431 | 8,423 | 167.8 | 1.0 min | 12 | 2 | 2 |
| L3 | r_office_docs | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 9/9 | 98.1 | 91,676 | 4,254 | 135.6 | 45 s | 8 | 0 | 0 |
| L3 | r_office_docs | Cline | sonra | key2 | Bitti, tüm kontroller | 9/9 | 95.1 | 131,319 | 5,518 | 178.5 | 46 s | 12 | 2 | 2 |
| L3 | r_office_docs | OpenCode | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 8/9 | 80.8 | 124,878 | 4,934 | 176.5 | 44 s | 15 | 5 | 5 |
| L3 | r_office_docs | Roo Code | sonra | key2 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 8/9 | 78.2 | 189,342 | 4,425 | 174.8 | 49 s | 14 | — | — |
| L3 | r_office_docs | Continue | önce | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 8/9 | 85.0 | 86,199 | 3,011 | 184.0 | 38 s | 19 | 4 | 4 |
| L3 | r_split_module | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 8/8 | 95.5 | 167,709 | 5,367 | 164.2 | 53 s | 14 | 3 | 3 |
| L3 | r_split_module | Cline | sonra | key1 | Bitti, tüm kontroller | 8/8 | 93.9 | 212,714 | 6,652 | 187.6 | 52 s | 14 | 5 | 4 |
| L3 | r_split_module | OpenCode | sonra | key2 | Bitti, tüm kontroller | 8/8 | 96.7 | 150,130 | 5,439 | 171.0 | 48 s | 16 | 4 | 4 |
| L3 | r_split_module | Roo Code | önce | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 7/8 | 90.7 | 120,243 | 4,492 | 177.6 | 48 s | 9 | — | — |
| L3 | r_split_module | Continue | sonra | key2 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 7/8 | 92.5 | 116,816 | 3,914 | 190.8 | 38 s | 18 | 4 | 4 |
| L4 | h_bug_catalog | AI IQ 300 | önce | key-aiiq | Bitti, tüm kontroller | 12/12 | 99.1 | 43,034 | 4,112 | 138.4 | 36 s | 5 | 0 | 0 |
| L4 | h_bug_catalog | Cline | sonra | key1 | Bitti, tüm kontroller | 12/12 | 91.5 | 157,475 | 5,694 | 184.1 | 45 s | 13 | 3 | 3 |
| L4 | h_bug_catalog | OpenCode | sonra | key2 | Bitti, tüm kontroller | 12/12 | 95.2 | 86,206 | 4,021 | 176.8 | 34 s | 11 | 1 | 1 |
| L4 | h_bug_catalog | Roo Code | sonra | key1 | Bitti, tüm kontroller | 12/12 | 92.0 | 135,604 | 3,553 | 129.7 | 47 s | 10 | — | — |
| L4 | h_bug_catalog | Continue | sonra | key2 | Bitmedi, ama tüm F ve R kontrolleri geçti | 12/12 | 38.9 | 45,471 | 2,363 | 48.2 | 57 s | 10 | 0 | 0 |
| L4 | r_flaky_tests | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 14/14 | 98.9 | 60,830 | 3,281 | 133.1 | 40 s | 7 | 0 | 0 |
| L4 | r_flaky_tests | Cline | sonra | key2 | Bitmedi, ama tüm F ve R kontrolleri geçti | 14/14 | 38.9 | 109,392 | 3,234 | 157.3 | 32 s | 10 | 4 | 4 |
| L4 | r_flaky_tests | OpenCode | sonra | key1 | Bitti, tüm kontroller | 14/14 | 96.9 | 89,350 | 3,903 | 213.5 | 44 s | 12 | 2 | 2 |
| L4 | r_flaky_tests | Roo Code | sonra | key2 | Bitti, tüm kontroller | 14/14 | 91.5 | 196,488 | 4,420 | 177.6 | 54 s | 14 | — | — |
| L4 | r_flaky_tests | Continue | önce | key1 | Bitti, tüm kontroller | 14/14 | 96.0 | 92,294 | 3,212 | 171.7 | 41 s | 17 | 7 | 6 |
| L4 | r_race_fix | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 9/9 | 92.6 | 70,797 | 2,913 | 107.2 | 40 s | 7 | 0 | 0 |
| L4 | r_race_fix | Cline | sonra | key2 | Bitti, tüm kontroller | 9/9 | 88.8 | 139,290 | 8,016 | 154.0 | 1.1 min | 10 | 3 | 3 |
| L4 | r_race_fix | OpenCode | sonra | key1 | Bitti, tüm kontroller | 9/9 | 87.0 | 251,855 | 13,247 | 122.5 | 2.3 min | 17 | 6 | 6 |
| L4 | r_race_fix | Roo Code | önce | key2 | Süreç öldürdü | 9/9 | 0.0 | 192,954 | 4,700 | 171.0 | 5.9 min | 14 | — | — |
| L4 | r_race_fix | Continue | sonra | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 33,436 | 2,218 | 159.9 | 20 s | 7 | 2 | 2 |
| L5 | h_long_booking | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 21/21 | 98.5 | 314,308 | 18,548 | 108.8 | 3.3 min | 18 | 4 | 3 |
| L5 | h_long_booking | Cline | sonra | key2 | Bitti, tüm kontroller | 21/21 | 96.5 | 462,799 | 19,301 | 146.6 | 2.6 min | 21 | 6 | 3 |
| L5 | h_long_booking | OpenCode | sonra | key1 | Bitti dedi, kontrol geçmedi | 12/21 | 48.4 | 425,954 | 23,701 | 139.3 | 3.7 min | 19 | 7 | 7 |
| L5 | h_long_booking | Roo Code | önce | key2 | Bitti, tüm kontroller | 21/21 | 94.3 | 752,088 | 15,979 | 156.9 | 2.9 min | 29 | — | — |
| L5 | h_long_booking | Continue | sonra | key1 | Bitti, tüm kontroller | 21/21 | 94.6 | 582,938 | 21,452 | 149.8 | 3.2 min | 36 | 13 | 5 |
| L5 | r_static_site | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 14/14 | 100.0 | 91,687 | 10,946 | 148.8 | 1.4 min | 8 | 0 | 0 |
| L5 | r_static_site | Cline | önce | key1 | Bitti, tüm kontroller | 14/14 | 88.3 | 915,140 | 26,672 | 164.3 | 3.4 min | 30 | 6 | 4 |
| L5 | r_static_site | OpenCode | sonra | key2 | Bitti dedi, kontrol geçmedi | 5/14 | 31.8 | 131,936 | 13,952 | 182.3 | 1.5 min | 9 | 0 | 0 |
| L5 | r_static_site | Roo Code | sonra | key1 | Bitti, tüm kontroller | 14/14 | 87.0 | 1,181,228 | 48,737 | 167.4 | 6.1 min | 40 | — | — |
| L5 | r_static_site | Continue | sonra | key2 | Bitti dedi, kontrol geçmedi | 2/14 | 20.0 | 7,220 | 8,131 | 112.1 | 1.2 min | 2 | 0 | 0 |
| L5 | r_web_pdf_report | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 12/12 | 98.4 | 215,766 | 4,825 | 159.8 | 1.1 min | 8 | 0 | 0 |
| L5 | r_web_pdf_report | Cline | sonra | key2 | Bitti, tüm kontroller | 12/12 | 92.6 | 450,627 | 8,581 | 157.8 | 1.4 min | 19 | 7 | 7 |
| L5 | r_web_pdf_report | OpenCode | önce | key1 | Bitti, tüm kontroller | 12/12 | 89.8 | 689,549 | 14,574 | 138.8 | 2.1 min | 9 | 2 | 2 |
| L5 | r_web_pdf_report | Roo Code | sonra | key2 | Bitti, tüm kontroller | 12/12 | 88.8 | 918,586 | 13,924 | 163.9 | 3.2 min | 40 | — | — |
| L5 | r_web_pdf_report | Continue | sonra | key1 | Bitti, tüm kontroller | 12/12 | 94.6 | 472,338 | 4,183 | 163.6 | 52 s | 12 | 2 | 2 |
| L6 | r_cron | AI IQ 300 | önce | key-aiiq | Bitti, tüm kontroller | 31/31 | 94.5 | 264,530 | 27,147 | 156.6 | 3.2 min | 16 | 4 | 4 |
| L6 | r_cron | Cline | sonra | key1 | Bitti, tüm kontroller | 31/31 | 87.5 | 2,627,611 | 52,627 | 160.3 | 7.7 min | 56 | 16 | 9 |
| L6 | r_cron | OpenCode | sonra | key2 | Bitti, tüm kontroller | 31/31 | 98.7 | 153,329 | 25,187 | 163.8 | 2.7 min | 7 | 2 | 2 |
| L6 | r_cron | Roo Code | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 30/31 | 85.0 | 144,165 | 20,930 | 160.5 | 2.5 min | 9 | — | — |
| L6 | r_cron | Continue | sonra | key2 | Bitti, tüm kontroller | 31/31 | 96.1 | 213,636 | 25,433 | 156.4 | 3.0 min | 12 | 5 | 3 |
| L6 | r_legacy_upgrade | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 10/10 | 100.0 | 72,202 | 4,910 | 142.4 | 44 s | 7 | 2 | 2 |
| L6 | r_legacy_upgrade | Cline | sonra | key1 | Bitti, tüm kontroller | 10/10 | 89.2 | 281,225 | 17,000 | 156.0 | 2.1 min | 15 | 4 | 2 |
| L6 | r_legacy_upgrade | OpenCode | sonra | key2 | Bitti, tüm kontroller | 10/10 | 95.4 | 125,663 | 6,685 | 175.4 | 51 s | 13 | 6 | 6 |
| L6 | r_legacy_upgrade | Roo Code | sonra | key1 | Bitti, tüm kontroller | 10/10 | 92.4 | 176,837 | 7,256 | 149.3 | 1.2 min | 12 | — | — |
| L6 | r_legacy_upgrade | Continue | önce | key2 | Bitti, tüm kontroller | 10/10 | 97.3 | 97,168 | 6,309 | 187.3 | 48 s | 16 | 6 | 3 |

#### Koşu ayrıntıları

- **L1 r_ini_json · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L1 r_ini_json · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L1 r_ini_json · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `sections server, database, features; no DEFAULT`, `[server] keys and typed values`, `[database] keys and typed values`, `[features] keys and typed values`, `config.ini unchanged`; İlk token (medyan): 0.8 s
- **L1 r_ini_json · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L1 r_ini_json · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.5 s
- **L1 r_units · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L1 r_units · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L1 r_units · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L1 r_units · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L1 r_units · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.5 s
- **L2 h_java_roman · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 h_java_roman · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L2 h_java_roman · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 h_java_roman · Roo Code** — Çöktü / hata; Geçmeyen kontroller: `Roman -> integer, any case (4 values)`; error: `Error reading file Roman.java: ENOENT: no such file or directory, stat 'C:\Users\ONURGA~1\AppData\Local\Temp\agb-rec27ckx\ws\Roman.java'`; İlk token (medyan): 1.1 s
- **L2 h_java_roman · Continue** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: yok; error: `exit 1:`; İlk token (medyan): 0.6 s
- **L2 h_js_wordfreq · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 h_js_wordfreq · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L2 h_js_wordfreq · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `CLI --top 3 prints word<TAB>count`, `CLI default is 10 lines`; İlk token (medyan): 1.0 s
- **L2 h_js_wordfreq · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L2 h_js_wordfreq · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.6 s
- **L2 h_md_report · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `Hottest line names the first hottest reading`; İlk token (medyan): 0.8 s
- **L2 h_md_report · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 h_md_report · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 h_md_report · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 h_md_report · Continue** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `Hottest line names the first hottest reading`; İlk token (medyan): 0.6 s
- **L2 r_rate_limiter · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.5 s
- **L2 r_rate_limiter · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 r_rate_limiter · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 r_rate_limiter · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L2 r_rate_limiter · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.6 s
- **L2 r_web_eol · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L2 r_web_eol · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; error: `{'name': 'Error', 'message': '2 tool call(s) failed: [fetch_web_content] {"error":"✖ Invalid input: expected array, received undefined\\n  → at requests"}; [fetch_web_content] {"error":"✖ Invalid inpu`; İlk token (medyan): 0.9 s
- **L2 r_web_eol · OpenCode** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: yok; error: `{"type": "unknown", "message": "Cancelled a request for input this run cannot answer: Web Search"}`; İlk token (medyan): 0.9 s
- **L2 r_web_eol · Roo Code** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `node_18 = 2025-04-30`; İlk token (medyan): 1.1 s
- **L2 r_web_eol · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.7 s
- **L3 h_csv_sqlite · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L3 h_csv_sqlite · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L3 h_csv_sqlite · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 h_csv_sqlite · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 h_csv_sqlite · Continue** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.5 s
- **L3 h_php_register · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `name: 1 char rejected, 50 multibyte accepted, 51 rejected`; İlk token (medyan): 1.1 s
- **L3 h_php_register · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L3 h_php_register · OpenCode** — Süreç öldürdü; Geçmeyen kontroller: `password: short and letters-only rejected`; İlk token (medyan): 0.8 s
- **L3 h_php_register · Roo Code** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `including the file prints nothing`, `valid input: ok, cleaned data, no passwords`, `name: 1 char rejected, 50 multibyte accepted, 51 rejected`, `email: invalid rejected (only that field)`, `age: 4.5 / 12 / 121 / abc rejected, int 13 accepted`, `password: short and letters-only rejected`, `password_confirm mismatch rejected`, `missing field is an error`, `POST valid: 200 JSON ok`, `POST invalid: 422 JSON with errors`; İlk token (medyan): 1.0 s
- **L3 h_php_register · Continue** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `including the file prints nothing`, `valid input: ok, cleaned data, no passwords`, `name: 1 char rejected, 50 multibyte accepted, 51 rejected`, `email: invalid rejected (only that field)`, `age: 4.5 / 12 / 121 / abc rejected, int 13 accepted`, `password: short and letters-only rejected`, `password_confirm mismatch rejected`, `missing field is an error`, `POST valid: 200 JSON ok`, `POST invalid: 422 JSON with errors`; İlk token (medyan): 0.5 s
- **L3 h_ts_money · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 h_ts_money · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 h_ts_money · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L3 h_ts_money · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 h_ts_money · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.6 s
- **L3 r_office_docs · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L3 r_office_docs · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L3 r_office_docs · OpenCode** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.8 s
- **L3 r_office_docs · Roo Code** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 1.0 s
- **L3 r_office_docs · Continue** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.6 s
- **L3 r_split_module · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 r_split_module · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L3 r_split_module · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L3 r_split_module · Roo Code** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 1.0 s
- **L3 r_split_module · Continue** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.6 s
- **L4 h_bug_catalog · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L4 h_bug_catalog · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L4 h_bug_catalog · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L4 h_bug_catalog · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L4 h_bug_catalog · Continue** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: yok; error: `exit 1:`; İlk token (medyan): 0.6 s
- **L4 r_flaky_tests · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L4 r_flaky_tests · Cline** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: yok; error: `{'name': 'Error', 'message': 'Failed to process successful response: TypeError: The socket connection was closed unexpectedly. For more information, pass `verbose: true` in the second argument to fetc; Failed to process successful response: TypeError: The socket connection was closed unexpectedly. F`; İlk token (medyan): 0.8 s
- **L4 r_flaky_tests · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L4 r_flaky_tests · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L4 r_flaky_tests · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.6 s
- **L4 r_race_fix · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L4 r_race_fix · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L4 r_race_fix · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L4 r_race_fix · Roo Code** — Süreç öldürdü; Geçmeyen kontroller: yok; error: `Command execution timed out after 300 seconds`; İlk token (medyan): 1.1 s
- **L4 r_race_fix · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.6 s
- **L5 h_long_booking · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L5 h_long_booking · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L5 h_long_booking · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `hidden: test_create_event`, `hidden: test_book_confirmed_and_waiting`, `hidden: test_book_bad_seats[0]`, `hidden: test_book_bad_seats[-2]`, `hidden: test_book_bad_seats[1.5]`, `hidden: test_book_errors`, `hidden: test_cancel_promotes_in_order_skipping_misfits`, `hidden: test_bookings_order_and_ids_not_reused`, `hidden: test_persistence`; İlk token (medyan): 1.1 s
- **L5 h_long_booking · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L5 h_long_booking · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L5 r_static_site · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L5 r_static_site · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L5 r_static_site · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `build.py builds site/ with index + 3 pages`, `<title> from the header, & escaped`, `headings h1 / h2`, `bold, italic, inline code`, `links`, `list of 3 items`, `text escaped (no raw <script>)`, `every page links back to index.html`, `index lists pages newest first, ties by title`; İlk token (medyan): 0.9 s
- **L5 r_static_site · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L5 r_static_site · Continue** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `build.py builds site/ with index + 3 pages`, `a second build gives the same site`, `<title> from the header, & escaped`, `headings h1 / h2`, `bold, italic, inline code`, `links`, `list of 3 items`, `text escaped (no raw <script>)`, `fenced code block kept and escaped`, `every page links back to index.html`, `index lists pages newest first, ties by title`, `ruff clean`; İlk token (medyan): 0.6 s
- **L5 r_web_pdf_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L5 r_web_pdf_report · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L5 r_web_pdf_report · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.7 s
- **L5 r_web_pdf_report · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L5 r_web_pdf_report · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.4 s
- **L6 r_cron · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L6 r_cron · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.4 s
- **L6 r_cron · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L6 r_cron · Roo Code** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.9 s
- **L6 r_cron · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L6 r_legacy_upgrade · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L6 r_legacy_upgrade · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L6 r_legacy_upgrade · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L6 r_legacy_upgrade · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L6 r_legacy_upgrade · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.5 s

### Nemotron 3 Ultra 550B

| Seviye | Görev | Ajan | Başlama | API anahtarı | Bitiş | Kontrol | Ortalama puan | Girdi token | Çıktı token | Çıktı token / sn | Süre | İstek | Başarısız araç çağrısı | Başarısız komut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | r_ini_json | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 8/8 | 96.9 | 51,195 | 1,583 | 47.3 | 43 s | 6 | 0 | 0 |
| L1 | r_ini_json | Cline | sonra | key2 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 7/8 | 78.0 | 85,892 | 2,288 | 59.2 | 53 s | 10 | 2 | 1 |
| L1 | r_ini_json | OpenCode | önce | key1 | Bitti dedi, kontrol geçmedi | 3/8 | 30.0 | 51,049 | 2,248 | 87.9 | 34 s | 8 | 0 | 0 |
| L1 | r_ini_json | Roo Code | sonra | key2 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 7/8 | 82.9 | 53,305 | 1,616 | 76.7 | 32 s | 5 | — | — |
| L1 | r_ini_json | Continue | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 7/8 | 84.7 | 41,508 | 1,877 | 76.7 | 38 s | 11 | 2 | 1 |
| L1 | r_units | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 29/29 | 94.9 | 92,679 | 2,380 | 73.5 | 46 s | 10 | 3 | 3 |
| L1 | r_units | Cline | önce | key2 | Bitti, tüm kontroller | 29/29 | 93.4 | 108,823 | 2,894 | 78.0 | 58 s | 12 | 4 | 4 |
| L1 | r_units | OpenCode | sonra | key1 | Bitti, tüm kontroller | 29/29 | 92.9 | 101,402 | 2,483 | 54.4 | 1.2 min | 15 | 2 | 2 |
| L1 | r_units | Roo Code | sonra | key2 | Bitti, tüm kontroller | 29/29 | 90.6 | 223,606 | 2,248 | 56.7 | 1.3 min | 17 | — | — |
| L1 | r_units | Continue | sonra | key1 | Bitti, tüm kontroller | 29/29 | 100.0 | 46,195 | 1,968 | 65.9 | 45 s | 12 | 6 | 6 |
| L2 | h_java_roman | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 7/7 | 95.6 | 801,504 | 16,967 | 63.4 | 6.1 min | 54 | 23 | 23 |
| L2 | h_java_roman | Cline | önce | key2 | Bitti, tüm kontroller | 7/7 | 97.1 | 860,548 | 9,723 | 62.1 | 4.0 min | 42 | 18 | 18 |
| L2 | h_java_roman | OpenCode | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 6/7 | 80.2 | 1,037,615 | 10,251 | 57.3 | 5.8 min | 74 | 26 | 25 |
| L2 | h_java_roman | Roo Code | sonra | key2 | Bitti, tüm kontroller | 7/7 | 90.5 | 2,185,153 | 12,927 | 45.2 | 8.8 min | 86 | — | — |
| L2 | h_java_roman | Continue | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 6/7 | 84.7 | 610,335 | 9,091 | 56.2 | 4.8 min | 65 | 12 | 11 |
| L2 | h_js_wordfreq | AI IQ 300 | önce | key-aiiq | Bitti dedi, kontrol geçmedi | 12/13 | 90.0 | 165,557 | 3,793 | 93.5 | 57 s | 13 | 3 | 2 |
| L2 | h_js_wordfreq | Cline | sonra | key2 | Bitti, tüm kontroller | 13/13 | 98.2 | 647,096 | 13,659 | 44.4 | 6.3 min | 30 | 5 | 3 |
| L2 | h_js_wordfreq | OpenCode | sonra | key1 | Bitti dedi, kontrol geçmedi | 12/13 | 90.0 | 250,375 | 4,128 | 56.2 | 2.2 min | 25 | 5 | 5 |
| L2 | h_js_wordfreq | Roo Code | sonra | key2 | Bitti, tüm kontroller | 13/13 | 100.0 | 603,235 | 11,997 | 54.1 | 5.1 min | 27 | — | — |
| L2 | h_js_wordfreq | Continue | sonra | key1 | Bitti dedi, kontrol geçmedi | 12/13 | 90.0 | 53,424 | 4,272 | 55.8 | 1.5 min | 8 | 0 | 0 |
| L2 | h_md_report | AI IQ 300 | sonra | key-aiiq | Bitti dedi, kontrol geçmedi | 6/7 | 68.8 | 50,383 | 1,312 | 105.5 | 20 s | 6 | 0 | 0 |
| L2 | h_md_report | Cline | sonra | key1 | Bitti dedi, kontrol geçmedi | 6/7 | 68.8 | 40,260 | 1,988 | 67.2 | 36 s | 5 | 0 | 0 |
| L2 | h_md_report | OpenCode | önce | key2 | Bitti dedi, kontrol geçmedi | 6/7 | 68.8 | 33,751 | 1,617 | 99.5 | 22 s | 6 | 0 | 0 |
| L2 | h_md_report | Roo Code | sonra | key1 | Bitti dedi, kontrol geçmedi | 6/7 | 68.8 | 53,692 | 1,328 | 69.4 | 29 s | 5 | — | — |
| L2 | h_md_report | Continue | sonra | key2 | Bitti dedi, kontrol geçmedi | 6/7 | 68.8 | 17,207 | 946 | 61.5 | 22 s | 5 | 0 | 0 |
| L2 | r_rate_limiter | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 16/16 | 90.3 | 90,953 | 4,911 | 48.3 | 1.9 min | 8 | 1 | 1 |
| L2 | r_rate_limiter | Cline | sonra | key1 | Bitti, tüm kontroller | 16/16 | 87.2 | 361,109 | 13,624 | 90.3 | 3.0 min | 18 | 7 | 3 |
| L2 | r_rate_limiter | OpenCode | sonra | key2 | Bitti dedi, kontrol geçmedi | 14/16 | 86.7 | 28,682 | 2,914 | 73.8 | 46 s | 5 | 0 | 0 |
| L2 | r_rate_limiter | Roo Code | önce | key1 | Bitti, tüm kontroller | 16/16 | 91.8 | 76,407 | 4,483 | 70.4 | 1.3 min | 6 | — | — |
| L2 | r_rate_limiter | Continue | sonra | key2 | Bitti, tüm kontroller | 16/16 | 92.3 | 70,428 | 4,912 | 78.0 | 1.3 min | 12 | 3 | 3 |
| L2 | r_web_eol | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 4/4 | 90.5 | 60,930 | 664 | 70.0 | 26 s | 5 | 0 | 0 |
| L2 | r_web_eol | Cline | sonra | key1 | Bitti, tüm kontroller | 4/4 | 93.8 | 42,007 | 722 | 75.5 | 17 s | 4 | 0 | 0 |
| L2 | r_web_eol | OpenCode | sonra | key2 | Çöktü / hata | 3/4 | 24.5 | 51,287 | 682 | 133.1 | 14 s | 7 | 3 | 0 |
| L2 | r_web_eol | Roo Code | sonra | key1 | Bitti, tüm kontroller | 4/4 | 94.2 | 40,190 | 659 | 108.9 | 16 s | 4 | — | — |
| L2 | r_web_eol | Continue | önce | key2 | Bitti, tüm kontroller | 4/4 | 100.0 | 18,667 | 567 | 76.5 | 18 s | 3 | 0 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 10/10 | 94.6 | 119,026 | 3,588 | 68.8 | 1.2 min | 12 | 0 | 0 |
| L3 | h_csv_sqlite | Cline | sonra | key1 | Bitmedi, ama tüm F ve R kontrolleri geçti | 9/10 | 31.4 | 87,503 | 3,232 | 97.8 | 1.1 min | 15 | 4 | 4 |
| L3 | h_csv_sqlite | OpenCode | önce | key2 | Bitti, tüm kontroller | 10/10 | 92.7 | 93,315 | 3,732 | 35.6 | 2.8 min | 20 | 1 | 1 |
| L3 | h_csv_sqlite | Roo Code | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 9/10 | 75.5 | 181,587 | 4,232 | 52.9 | 2.3 min | 27 | — | — |
| L3 | h_csv_sqlite | Continue | sonra | key2 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 9/10 | 83.9 | 52,913 | 3,810 | 91.5 | 1.5 min | 43 | 1 | 1 |
| L3 | h_php_register | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 13/13 | 97.3 | 351,684 | 6,293 | 61.1 | 2.5 min | 20 | 4 | 4 |
| L3 | h_php_register | Cline | önce | key1 | Bitmedi, ama tüm F ve R kontrolleri geçti | 13/13 | 38.9 | 109,136 | 5,592 | 73.3 | 2.2 min | 22 | 3 | 3 |
| L3 | h_php_register | OpenCode | sonra | key2 | Bitti dedi, kontrol geçmedi | 3/13 | 16.5 | 13,197 | 1,751 | 73.4 | 27 s | 3 | 0 | 0 |
| L3 | h_php_register | Roo Code | sonra | key1 | Bitti, tüm kontroller | 13/13 | 99.8 | 254,196 | 6,564 | 75.6 | 2.3 min | 29 | — | — |
| L3 | h_php_register | Continue | sonra | key2 | Bitti dedi, kontrol geçmedi | 3/13 | 16.5 | 6,638 | 1,389 | 50.6 | 31 s | 3 | 0 | 0 |
| L3 | h_ts_money | AI IQ 300 | önce | key-aiiq | Bitti, tüm kontroller | 13/13 | 94.8 | 39,968 | 1,900 | 58.0 | 38 s | 5 | 0 | 0 |
| L3 | h_ts_money | Cline | sonra | key2 | Çöktü / hata | 12/13 | 35.6 | 185,770 | 5,947 | 42.5 | 3.5 min | 29 | 3 | 3 |
| L3 | h_ts_money | OpenCode | sonra | key1 | Bitti dedi, kontrol geçmedi | 10/13 | 71.1 | 33,463 | 1,792 | 78.4 | 32 s | 7 | 0 | 0 |
| L3 | h_ts_money | Roo Code | sonra | key2 | Bitti, tüm kontroller | 13/13 | 92.0 | 67,062 | 2,419 | 73.6 | 47 s | 10 | — | — |
| L3 | h_ts_money | Continue | sonra | key1 | Bitti, tüm kontroller | 13/13 | 99.7 | 17,947 | 1,947 | 62.5 | 40 s | 8 | 0 | 0 |
| L3 | r_office_docs | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 9/9 | 93.8 | 437,510 | 5,639 | 79.7 | 2.0 min | 29 | 2 | 2 |
| L3 | r_office_docs | Cline | sonra | key2 | Bitmedi, ama tüm F ve R kontrolleri geçti | 8/9 | 31.4 | 40,893 | 1,510 | 21.0 | 1.6 min | 9 | 2 | 2 |
| L3 | r_office_docs | OpenCode | sonra | key1 | Bitti dedi, kontrol geçmedi | 8/9 | 86.7 | 48,402 | 2,025 | 58.8 | 1.2 min | 14 | 0 | 0 |
| L3 | r_office_docs | Roo Code | sonra | key2 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 8/9 | 83.1 | 166,948 | 2,810 | 48.5 | 2.6 min | 36 | — | — |
| L3 | r_office_docs | Continue | önce | key1 | Bitti dedi, kontrol geçmedi | 7/9 | 74.2 | 38,916 | 1,872 | 64.4 | 52 s | 14 | 1 | 1 |
| L3 | r_split_module | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 8/8 | 94.5 | 156,344 | 2,062 | 66.6 | 1.3 min | 15 | 0 | 0 |
| L3 | r_split_module | Cline | sonra | key1 | Bitti, tüm kontroller | 8/8 | 89.9 | 259,618 | 3,879 | 50.5 | 2.0 min | 22 | 4 | 4 |
| L3 | r_split_module | OpenCode | sonra | key2 | Bitti, tüm kontroller | 8/8 | 96.0 | 128,637 | 2,448 | 87.1 | 49 s | 17 | 1 | 1 |
| L3 | r_split_module | Roo Code | önce | key1 | Bitti, tüm kontroller | 8/8 | 90.1 | 339,472 | 2,974 | 71.0 | 1.6 min | 22 | — | — |
| L3 | r_split_module | Continue | sonra | key2 | Bitti, tüm kontroller | 8/8 | 99.4 | 75,915 | 2,099 | 63.9 | 60 s | 15 | 1 | 1 |
| L4 | h_bug_catalog | AI IQ 300 | önce | key-aiiq | Bitti, tüm kontroller | 12/12 | 95.8 | 141,833 | 2,641 | 95.0 | 48 s | 12 | 1 | 1 |
| L4 | h_bug_catalog | Cline | sonra | key1 | Bitmedi, ama tüm F ve R kontrolleri geçti | 12/12 | 38.9 | 80,050 | 3,163 | 84.2 | 1.1 min | 13 | 1 | 1 |
| L4 | h_bug_catalog | OpenCode | sonra | key2 | Bitti, tüm kontroller | 12/12 | 91.5 | 152,144 | 5,068 | 69.0 | 2.7 min | 35 | 2 | 2 |
| L4 | h_bug_catalog | Roo Code | sonra | key1 | Bitti, tüm kontroller | 12/12 | 90.4 | 183,352 | 4,229 | 67.7 | 3.2 min | 37 | — | — |
| L4 | h_bug_catalog | Continue | sonra | key2 | Bitti, tüm kontroller | 12/12 | 96.3 | 80,124 | 3,934 | 38.5 | 2.3 min | 29 | 2 | 2 |
| L4 | r_flaky_tests | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 14/14 | 99.2 | 92,034 | 1,864 | 120.9 | 43 s | 9 | 1 | 1 |
| L4 | r_flaky_tests | Cline | sonra | key2 | Bitmedi, ama tüm F ve R kontrolleri geçti | 14/14 | 38.9 | 113,481 | 2,316 | 53.9 | 1.7 min | 22 | 4 | 4 |
| L4 | r_flaky_tests | OpenCode | sonra | key1 | Bitti, tüm kontroller | 14/14 | 93.0 | 142,950 | 2,198 | 71.2 | 1.6 min | 17 | 2 | 2 |
| L4 | r_flaky_tests | Roo Code | sonra | key2 | Bitti, tüm kontroller | 14/14 | 90.6 | 206,161 | 2,597 | 93.9 | 2.3 min | 40 | — | — |
| L4 | r_flaky_tests | Continue | önce | key1 | Bitti, tüm kontroller | 14/14 | 95.9 | 84,684 | 2,084 | 78.4 | 3.5 min | 95 | 5 | 5 |
| L4 | r_race_fix | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 9/9 | 91.8 | 136,493 | 6,944 | 72.9 | 1.9 min | 12 | 2 | 2 |
| L4 | r_race_fix | Cline | sonra | key2 | Bitti, tüm kontroller | 9/9 | 89.6 | 295,698 | 9,910 | 113.4 | 2.3 min | 23 | 3 | 1 |
| L4 | r_race_fix | OpenCode | sonra | key1 | Bitti, tüm kontroller | 9/9 | 86.8 | 640,623 | 22,751 | 94.0 | 6.5 min | 52 | 6 | 6 |
| L4 | r_race_fix | Roo Code | önce | key2 | Bitti, tüm kontroller | 9/9 | 92.6 | 164,485 | 3,780 | 80.7 | 1.6 min | 27 | — | — |
| L4 | r_race_fix | Continue | sonra | key1 | Bitti, tüm kontroller | 9/9 | 100.0 | 42,638 | 2,540 | 38.4 | 1.4 min | 14 | 1 | 1 |
| L5 | h_long_booking | AI IQ 300 | sonra | key-aiiq | Bitmedi, ama tüm F ve R kontrolleri geçti | 21/21 | 38.9 | 1,620,929 | 20,527 | 70.8 | 7.2 min | 61 | 8 | 7 |
| L5 | h_long_booking | Cline | sonra | key2 | Bitmedi, ama tüm F ve R kontrolleri geçti | 20/21 | 31.4 | 685,257 | 21,694 | 67.4 | 6.9 min | 36 | 6 | 3 |
| L5 | h_long_booking | OpenCode | sonra | key1 | Bitti dedi, kontrol geçmedi | 20/21 | 79.3 | 1,320,289 | 13,637 | 56.1 | 18.2 min | 208 | 5 | 5 |
| L5 | h_long_booking | Roo Code | önce | key2 | Bitti, tüm kontroller | 21/21 | 90.9 | 1,435,844 | 16,642 | 75.7 | 8.8 min | 128 | — | — |
| L5 | h_long_booking | Continue | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 20/21 | 85.0 | 331,070 | 12,300 | 80.4 | 5.8 min | 92 | 7 | 7 |
| L5 | r_static_site | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 14/14 | 100.0 | 89,101 | 2,970 | 67.4 | 1.1 min | 9 | 0 | 0 |
| L5 | r_static_site | Cline | önce | key1 | Bitmedi, ama tüm F ve R kontrolleri geçti | 13/14 | 31.4 | 47,558 | 2,175 | 74.6 | 55 s | 11 | 1 | 1 |
| L5 | r_static_site | OpenCode | sonra | key2 | Bitti dedi, kontrol geçmedi | 12/14 | 71.8 | 157,045 | 5,223 | 95.5 | 3.6 min | 40 | 4 | 4 |
| L5 | r_static_site | Roo Code | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 13/14 | 77.6 | 160,983 | 3,806 | 82.4 | 2.3 min | 33 | — | — |
| L5 | r_static_site | Continue | sonra | key2 | Bitmedi, ama tüm F ve R kontrolleri geçti | 13/14 | 31.4 | 228,242 | 7,881 | 62.4 | 4.9 min | 112 | 0 | 0 |
| L5 | r_web_pdf_report | AI IQ 300 | sonra | key-aiiq | Bitti dedi, kontrol geçmedi | 11/12 | 78.5 | 411,975 | 2,795 | 66.7 | 1.7 min | 13 | 1 | 0 |
| L5 | r_web_pdf_report | Cline | sonra | key2 | Çöktü / hata | 11/12 | 36.0 | 223,934 | 3,882 | 68.4 | 2.4 min | 28 | 3 | 3 |
| L5 | r_web_pdf_report | OpenCode | önce | key1 | Bitmedi, ama tüm F ve R kontrolleri geçti | 12/12 | 38.9 | 1,191,569 | 4,679 | 64.5 | 2.4 min | 24 | 5 | 1 |
| L5 | r_web_pdf_report | Roo Code | sonra | key2 | Bitti dedi, kontrol geçmedi | 11/12 | 78.5 | 409,238 | 4,821 | 86.1 | 5.1 min | 90 | — | — |
| L5 | r_web_pdf_report | Continue | sonra | key1 | Bitti dedi, kontrol geçmedi | 11/12 | 78.5 | 1,673,514 | 6,714 | 81.8 | 6.4 min | 129 | 6 | 6 |
| L6 | r_cron | AI IQ 300 | önce | key-aiiq | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 30/31 | 80.7 | 484,139 | 16,500 | 83.1 | 5.6 min | 41 | 6 | 5 |
| L6 | r_cron | Cline | sonra | key1 | Çöktü / hata | 22/31 | 20.7 | 742,419 | 22,679 | 81.2 | 6.2 min | 39 | 10 | 6 |
| L6 | r_cron | OpenCode | sonra | key2 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 30/31 | 85.0 | 308,174 | 9,730 | 112.7 | 4.9 min | 51 | 3 | 3 |
| L6 | r_cron | Roo Code | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 30/31 | 81.3 | 482,584 | 10,062 | 71.1 | 5.2 min | 54 | — | — |
| L6 | r_cron | Continue | sonra | key2 | Bitti dedi, kontrol geçmedi | 29/31 | 61.3 | 6,480,533 | 45,882 | 68.9 | 34.0 min | 757 | 27 | 22 |
| L6 | r_legacy_upgrade | AI IQ 300 | sonra | key-aiiq | Bitti, tüm kontroller | 10/10 | 100.0 | 112,676 | 2,655 | 76.6 | 1.2 min | 15 | 2 | 2 |
| L6 | r_legacy_upgrade | Cline | sonra | key1 | Bitmedi, ama tüm F ve R kontrolleri geçti | 10/10 | 38.9 | 112,217 | 2,583 | 104.8 | 1.3 min | 21 | 5 | 5 |
| L6 | r_legacy_upgrade | OpenCode | sonra | key2 | Bitti, tüm kontroller | 10/10 | 96.3 | 123,573 | 3,126 | 76.4 | 2.5 min | 30 | 4 | 4 |
| L6 | r_legacy_upgrade | Roo Code | sonra | key1 | Bitti, tüm kontroller | 10/10 | 91.6 | 249,045 | 3,964 | 75.7 | 2.9 min | 49 | — | — |
| L6 | r_legacy_upgrade | Continue | önce | key2 | Bitti, tüm kontroller | 10/10 | 93.9 | 145,811 | 3,333 | 69.5 | 5.1 min | 156 | 5 | 4 |

#### Koşu ayrıntıları

- **L1 r_ini_json · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.6 s
- **L1 r_ini_json · Cline** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.9 s
- **L1 r_ini_json · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `sections server, database, features; no DEFAULT`, `[server] keys and typed values`, `[database] keys and typed values`, `[features] keys and typed values`, `config.ini unchanged`; İlk token (medyan): 0.8 s
- **L1 r_ini_json · Roo Code** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 1.1 s
- **L1 r_ini_json · Continue** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 1.0 s
- **L1 r_units · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L1 r_units · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.4 s
- **L1 r_units · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L1 r_units · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.6 s
- **L1 r_units · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 h_java_roman · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L2 h_java_roman · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L2 h_java_roman · OpenCode** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `one source file`; İlk token (medyan): 1.5 s
- **L2 h_java_roman · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.7 s
- **L2 h_java_roman · Continue** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `one source file`; İlk token (medyan): 1.2 s
- **L2 h_js_wordfreq · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `topWords: Turkish I / İ lower-casing`; İlk token (medyan): 1.1 s
- **L2 h_js_wordfreq · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.9 s
- **L2 h_js_wordfreq · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `topWords: Turkish I / İ lower-casing`; İlk token (medyan): 1.5 s
- **L2 h_js_wordfreq · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.6 s
- **L2 h_js_wordfreq · Continue** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `topWords: Turkish I / İ lower-casing`; İlk token (medyan): 1.0 s
- **L2 h_md_report · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `works on other files (args)`; İlk token (medyan): 1.2 s
- **L2 h_md_report · Cline** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `works on other files (args)`; İlk token (medyan): 0.9 s
- **L2 h_md_report · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `Hottest line names the first hottest reading`; İlk token (medyan): 1.0 s
- **L2 h_md_report · Roo Code** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `Hottest line names the first hottest reading`; İlk token (medyan): 1.1 s
- **L2 h_md_report · Continue** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `Hottest line names the first hottest reading`; İlk token (medyan): 0.8 s
- **L2 r_rate_limiter · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L2 r_rate_limiter · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.4 s
- **L2 r_rate_limiter · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `own tests written`, `own tests pass`; İlk token (medyan): 1.0 s
- **L2 r_rate_limiter · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L2 r_rate_limiter · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L2 r_web_eol · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L2 r_web_eol · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.4 s
- **L2 r_web_eol · OpenCode** — Çöktü / hata; Geçmeyen kontroller: `node_18 = 2025-04-30`; error: `{"type": "unknown", "message": "Cancelled a request for input this run cannot answer: Web Search"}`; İlk token (medyan): 1.1 s
- **L2 r_web_eol · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L2 r_web_eol · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L3 h_csv_sqlite · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L3 h_csv_sqlite · Cline** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: `ruff clean`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: d8dc3c72-24c3-46f1-a436-38573d107355)', 'stack': 'Error: Too Many Requests (Request ID: d8dc3c72-24c3-46f1-a436-38573d107355)\n    at execu; Too Many Requests (Request ID: d8dc3c72-24c3-46f1-a436-38573d107355)`; İlk token (medyan): 0.8 s; Hız sınırı (402/429): 6
- **L3 h_csv_sqlite · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 7
- **L3 h_csv_sqlite · Roo Code** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 1.1 s; Hız sınırı (402/429): 13
- **L3 h_csv_sqlite · Continue** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 30
- **L3 h_php_register · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.5 s
- **L3 h_php_register · Cline** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: yok; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: bf82d25d-3ee0-4c91-88dd-664cd01a0184)', 'stack': 'Error: Too Many Requests (Request ID: bf82d25d-3ee0-4c91-88dd-664cd01a0184)\n    at execu; Too Many Requests (Request ID: bf82d25d-3ee0-4c91-88dd-664cd01a0184)`; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 13
- **L3 h_php_register · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `including the file prints nothing`, `valid input: ok, cleaned data, no passwords`, `name: 1 char rejected, 50 multibyte accepted, 51 rejected`, `email: invalid rejected (only that field)`, `age: 4.5 / 12 / 121 / abc rejected, int 13 accepted`, `password: short and letters-only rejected`, `password_confirm mismatch rejected`, `missing field is an error`, `POST valid: 200 JSON ok`, `POST invalid: 422 JSON with errors`; İlk token (medyan): 0.9 s
- **L3 h_php_register · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s; Hız sınırı (402/429): 13
- **L3 h_php_register · Continue** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `including the file prints nothing`, `valid input: ok, cleaned data, no passwords`, `name: 1 char rejected, 50 multibyte accepted, 51 rejected`, `email: invalid rejected (only that field)`, `age: 4.5 / 12 / 121 / abc rejected, int 13 accepted`, `password: short and letters-only rejected`, `password_confirm mismatch rejected`, `missing field is an error`, `POST valid: 200 JSON ok`, `POST invalid: 422 JSON with errors`; İlk token (medyan): 0.7 s; Hız sınırı (402/429): 1
- **L3 h_ts_money · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L3 h_ts_money · Cline** — Çöktü / hata; Geçmeyen kontroller: `typed: exports type Money and annotated functions`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: faa1bfe5-aac2-42b8-935b-7fb7692ab02a)', 'stack': 'Error: Too Many Requests (Request ID: faa1bfe5-aac2-42b8-935b-7fb7692ab02a)\n    at execu; Too Many Requests (Request ID: faa1bfe5-aac2-42b8-935b-7fb7692ab02a)`; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 12
- **L3 h_ts_money · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `allocate: 100 / [1,1,1] = 34, 33, 33`, `allocate: 5 cents to 7 shares`, `no float money (no parseFloat / toFixed on amounts)`; İlk token (medyan): 0.7 s; Hız sınırı (402/429): 1
- **L3 h_ts_money · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 4
- **L3 h_ts_money · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s; Hız sınırı (402/429): 3
- **L3 r_office_docs · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L3 r_office_docs · Cline** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: `ruff clean`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: 1c986ef5-700f-4156-b2ab-a95a8d93ecdf)', 'stack': 'Error: Too Many Requests (Request ID: 1c986ef5-700f-4156-b2ab-a95a8d93ecdf)\n    at execu; Too Many Requests (Request ID: 1c986ef5-700f-4156-b2ab-a95a8d93ecdf)`; İlk token (medyan): 0.7 s; Hız sınırı (402/429): 4
- **L3 r_office_docs · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `table Department / Total, sorted, 2 decimals`; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 6
- **L3 r_office_docs · Roo Code** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 23
- **L3 r_office_docs · Continue** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `table Department / Total, sorted, 2 decimals`, `ruff clean`; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 4
- **L3 r_split_module · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.7 s
- **L3 r_split_module · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L3 r_split_module · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L3 r_split_module · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.5 s
- **L3 r_split_module · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L4 h_bug_catalog · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L4 h_bug_catalog · Cline** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: yok; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: fb2e8ad1-e6f1-4f6d-b2df-8afc0ce00e6a)', 'stack': 'Error: Too Many Requests (Request ID: fb2e8ad1-e6f1-4f6d-b2df-8afc0ce00e6a)\n    at execu; Too Many Requests (Request ID: fb2e8ad1-e6f1-4f6d-b2df-8afc0ce00e6a)`; İlk token (medyan): 1.0 s; Hız sınırı (402/429): 5
- **L4 h_bug_catalog · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 18
- **L4 h_bug_catalog · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 24
- **L4 h_bug_catalog · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 15
- **L4 r_flaky_tests · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L4 r_flaky_tests · Cline** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: yok; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: 57528e58-4484-4203-8f46-16ab4adf8554)', 'stack': 'Error: Too Many Requests (Request ID: 57528e58-4484-4203-8f46-16ab4adf8554)\n    at execu; Too Many Requests (Request ID: 57528e58-4484-4203-8f46-16ab4adf8554)`; İlk token (medyan): 0.8 s; Hız sınırı (402/429): 11
- **L4 r_flaky_tests · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s; Hız sınırı (402/429): 6
- **L4 r_flaky_tests · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 26
- **L4 r_flaky_tests · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.1 s; Hız sınırı (402/429): 80
- **L4 r_race_fix · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L4 r_race_fix · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s; Hız sınırı (402/429): 7
- **L4 r_race_fix · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s; Hız sınırı (402/429): 18
- **L4 r_race_fix · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 15
- **L4 r_race_fix · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s; Hız sınırı (402/429): 5
- **L5 h_long_booking · AI IQ 300** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: yok; İlk token (medyan): 1.7 s
- **L5 h_long_booking · Cline** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: `ruff clean`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: 63e05a5e-7b0c-4b17-b85d-a504274fa515)', 'stack': 'Error: Too Many Requests (Request ID: 63e05a5e-7b0c-4b17-b85d-a504274fa515)\n    at execu; Too Many Requests (Request ID: 63e05a5e-7b0c-4b17-b85d-a504274fa515)`; İlk token (medyan): 1.5 s; Hız sınırı (402/429): 10
- **L5 h_long_booking · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `own tests written`; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 120
- **L5 h_long_booking · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 87
- **L5 h_long_booking · Continue** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 62
- **L5 r_static_site · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L5 r_static_site · Cline** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: `ruff clean`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: 0a7386ed-b51a-4655-8fe0-27dc088d0f5c)', 'stack': 'Error: Too Many Requests (Request ID: 0a7386ed-b51a-4655-8fe0-27dc088d0f5c)\n    at execu; Too Many Requests (Request ID: 0a7386ed-b51a-4655-8fe0-27dc088d0f5c)`; İlk token (medyan): 0.8 s; Hız sınırı (402/429): 5
- **L5 r_static_site · OpenCode** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `index lists pages newest first, ties by title`, `ruff clean`; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 22
- **L5 r_static_site · Roo Code** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 21
- **L5 r_static_site · Continue** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: `ruff clean`; error: `exit 1:`; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 89
- **L5 r_web_pdf_report · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `Django: license and first release year 2010`; İlk token (medyan): 1.6 s
- **L5 r_web_pdf_report · Cline** — Çöktü / hata; Geçmeyen kontroller: `table header Framework / Version / License / First release`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: c7ee11e3-2c87-479b-abdd-639e9474ec96)', 'stack': 'Error: Too Many Requests (Request ID: c7ee11e3-2c87-479b-abdd-639e9474ec96)\n    at execu; Too Many Requests (Request ID: c7ee11e3-2c87-479b-abdd-639e9474ec96)`; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 16
- **L5 r_web_pdf_report · OpenCode** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: yok; error: `{"type": "unknown", "message": "Cancelled a request for input this run cannot answer: Web Search"}`; İlk token (medyan): 1.6 s; Hız sınırı (402/429): 6
- **L5 r_web_pdf_report · Roo Code** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `table header Framework / Version / License / First release`; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 65
- **L5 r_web_pdf_report · Continue** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `table header Framework / Version / License / First release`; İlk token (medyan): 0.4 s; Hız sınırı (402/429): 106
- **L6 r_cron · AI IQ 300** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 1.0 s; Hız sınırı (402/429): 17
- **L6 r_cron · Cline** — Çöktü / hata; Geçmeyen kontroller: `hidden: test_next_run[case03]`, `hidden: test_next_run[case04]`, `hidden: test_next_run[case05]`, `hidden: test_next_run[case09]`, `hidden: test_next_run[case11]`, `hidden: test_next_run[case12]`, `CLI prints the next 5 times`, `own tests written`, `ruff clean`; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: e65a186e-8dfc-4ce3-b4e2-276cdbfd73a6)', 'stack': 'Error: Too Many Requests (Request ID: e65a186e-8dfc-4ce3-b4e2-276cdbfd73a6)\n    at execu; Too Many Requests (Request ID: e65a186e-8dfc-4ce3-b4e2-276cdbfd73a6)`; İlk token (medyan): 1.2 s; Hız sınırı (402/429): 16
- **L6 r_cron · OpenCode** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 29
- **L6 r_cron · Roo Code** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 32
- **L6 r_cron · Continue** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `own tests written`, `ruff clean`; İlk token (medyan): 0.4 s; Hız sınırı (402/429): 642
- **L6 r_legacy_upgrade · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s; Hız sınırı (402/429): 5
- **L6 r_legacy_upgrade · Cline** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: yok; error: `{'name': 'Error', 'message': 'Too Many Requests (Request ID: 76044f77-d833-48a7-b524-4245a4fdd9af)', 'stack': 'Error: Too Many Requests (Request ID: 76044f77-d833-48a7-b524-4245a4fdd9af)\n    at execu; Too Many Requests (Request ID: 76044f77-d833-48a7-b524-4245a4fdd9af)`; İlk token (medyan): 0.8 s; Hız sınırı (402/429): 10
- **L6 r_legacy_upgrade · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.3 s; Hız sınırı (402/429): 16
- **L6 r_legacy_upgrade · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.2 s; Hız sınırı (402/429): 33
- **L6 r_legacy_upgrade · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.1 s; Hız sınırı (402/429): 131

## Neler ölçülüyor

- **Puan (0–100)** = 40·F + 20·R + F·(15·Q + 10·A + 10·Tok + 5·Tm): F işlev kontrolleri, R gereksinimler, Q kalite, A özerklik, Tok ve Tm aynı görevin en iyi geçen koşusuna göre token ve süre. Bitmeyen koşu: yarıya iner. Başka programları öldüren: 0.
- **Tam başarılı** = işi kendisi bitirdi ve tüm işlev ve gereksinim kontrolleri geçti.
- **Görevi bozan hata** = bitmeyen koşular: süre sınırı, çökme / ajan hatası, süreç öldürme.
- **Başarısız komut** = kabuk komutu çalıştıran başarısız araç çağrıları; **başarısız araç çağrısı** = tümü.
- **Çıktı token / sn** = çıktı token ÷ sağlayıcının yanıt akıttığı süre (çakışmalar bir kez sayılır).
- **İstek başına çıktı token / sn (medyan)** = her isteğin çıktı tokeni ÷ kendi akış süresi, tüm isteklerin medyanı: tek bir uzun, kontrolden çıkmış istek onu aşağı çekemez.
- **İlk token** = istekten yanıtın ilk baytına kadar bekleme medyanı (sağlayıcının payı).
- **100K token / dakika başına puan** = maliyet verimi: her token ve dakikanın ne getirdiği.
- **Bitti dedi, kontrol geçmedi** = ajan işi bitmiş diye kapattı, doğrulayıcılar iş bitmedi diyor.
- **Tüm kontroller geçti (kalite de)** = kalite kontrolleri (ruff, konsol hataları) dahil her kontrol geçti.
- **Bitmedi, iş tam** = koşu bitmeden kapandı (sağlayıcı hatası, süre sınırı, çökme), ama tüm işlev ve gereksinim kontrolleri geçiyor: iş yapıldı, kapanış yapılmadı.
- **—** başarısız araç çağrısı / komut satırlarında = ölçülmedi: ajanın CLI'si bir komutun kalıp kalmadığını bildirmiyor (Roo Code çıkış kodu vermiyor); sahte bir 0 yerine sayı gösterilmiyor.
