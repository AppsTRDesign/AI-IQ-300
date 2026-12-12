# Ajan karşılaştırması: AI IQ 300, Cline, OpenCode, Roo Code ve Continue

[English](REPORT.md)

Her ajan aynı görevi aynı modelle ve aynı ölçüm proxy'si üzerinden sırayla aldı (tek makinedeki yerel model aynı anda tek istek işler; birlikte koşmak her ajanı ötekileri beklemek zorunda bırakırdı). Görevi ilk alan ajan her görevde değişti. Hiçbir ajanın yaptığı düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. Kurallar: METHODOLOGY.tr.md.

## Ortam

Ajanlar: AI IQ 300 1.2.0, Cline 3.0.76, Continue 1.5.47, OpenCode 2.4.5, Roo Code 0.1.17. Modeller: auto (`evren:auto`). Görev dili: en. Tarih: 2026-12-12 14:37.

## Özet

### auto

Görev galibiyeti (yüksek puan): AI IQ 300 2, Cline 0, OpenCode 3, Roo Code 2, Continue 5, berabere 0

|  | AI IQ 300 | Cline | OpenCode | Roo Code | Continue |
|---|---|---|---|---|---|
| Ortalama puan (0–100) | 89.3 | 89.2 | **92.9** | 86.3 | 88.9 |
| Tam başarılı | 11 | **12** | **12** | 11 | 11 |
| Tüm kontroller geçti (kalite de) | 11 | **12** | 11 | 11 | 10 |
| Bitmedi, iş tam | 1 | 0 | 0 | 0 | 1 |
| Başarısız | 1 | **0** | **0** | 1 | 1 |
| Başarı oranı | 92% | **100%** | **100%** | 92% | 92% |
| Girdi token | **2,194,338** | 5,404,846 | 2,637,866 | 2,383,522 | 3,283,666 |
| Çıktı token | 146,479 | 214,361 | **114,020** | 132,855 | 176,442 |
| Toplam token | **2,340,817** | 5,619,207 | 2,751,886 | 2,516,377 | 3,460,108 |
| Çıktı token / sn | 43.4 | **51.5** | 48.7 | 51.3 | 47.4 |
| İstek başına çıktı token / sn (medyan) | 50.1 | 59.9 | 54.1 | **63.0** | 58.3 |
| İlk token (medyan) | 0.9 s | 0.9 s | 0.9 s | 1.1 s | **0.9 s** |
| Toplam süre | 61.9 min | 77.7 min | **45.1 min** | 59.3 min | 72.4 min |
| İstek | 178 | 227 | 198 | **142** | 219 |
| Araç çağrısı | 181 | 259 | 182 | 137 | 200 |
| Başarısız araç çağrısı | 13 | 45 | — | — | 42 |
| Başarısız komut | 11 | 31 | — | — | 22 |
| Görevi bozan hata | 1 | **0** | **0** | 1 | 1 |
| Sağlayıcı hatası (HTTP ≥ 400) | 0 | 0 | 0 | 0 | 0 |
| Hız sınırı (402/429) | 0 | 0 | 0 | 0 | 0 |
| Bitti dedi, kontrol geçmedi | 0 | 0 | 0 | 0 | 0 |
| Sorulan soru | 0 | 0 | 0 | 0 | 0 |
| Başarılı görev başına token | **212,802** | 468,267 | 229,324 | 228,762 | 314,555 |
| 100K token başına puan | **45.77** | 19.05 | 40.53 | 41.16 | 30.83 |
| Dakika başına puan | 17.29 | 13.79 | **24.73** | 17.46 | 14.74 |

![score_level](charts/tr/score_level.jpg)

![success](charts/tr/success.jpg)

![tokens](charts/tr/tokens.jpg)

![speed](charts/tr/speed.jpg)

![task_score](charts/tr/task_score.jpg)

![time](charts/tr/time.jpg)

![errors](charts/tr/errors.jpg)

![ends](charts/tr/ends.jpg)

## Tüm koşular

### auto

| Seviye | Görev | Ajan | Başlama | API anahtarı | Bitiş | Kontrol | Ortalama puan | Girdi token | Çıktı token | Çıktı token / sn | Süre | İstek | Başarısız araç çağrısı | Başarısız komut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | r_ini_json | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 8/8 | 94.9 | 52,246 | 3,253 | 54.5 | 1.1 min | 8 | 0 | 0 |
| L1 | r_ini_json | Cline | sonra | key1 | Bitti, tüm kontroller | 8/8 | 88.9 | 136,371 | 9,422 | 63.9 | 2.7 min | 11 | 2 | 1 |
| L1 | r_ini_json | OpenCode | önce | key1 | Bitti, tüm kontroller | 8/8 | 89.2 | 171,855 | 5,980 | 68.3 | 1.8 min | 19 | 0 | 0 |
| L1 | r_ini_json | Roo Code | sonra | key1 | Bitti, tüm kontroller | 8/8 | 96.7 | 53,167 | 2,769 | 80.4 | 44 s | 5 | — | — |
| L1 | r_ini_json | Continue | sonra | key1 | Bitti, tüm kontroller | 8/8 | 97.6 | 31,771 | 5,452 | 73.9 | 1.4 min | 9 | 4 | 1 |
| L1 | r_units | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 29/29 | 94.8 | 100,561 | 8,209 | 79.9 | 1.9 min | 10 | 0 | 0 |
| L1 | r_units | Cline | önce | key1 | Bitti, tüm kontroller | 29/29 | 88.2 | 431,178 | 15,408 | 68.5 | 4.3 min | 21 | 2 | 2 |
| L1 | r_units | OpenCode | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 28/29 | 85.0 | 61,514 | 5,969 | 82.0 | 1.4 min | 8 | 0 | 0 |
| L1 | r_units | Roo Code | sonra | key1 | Bitti, tüm kontroller | 29/29 | 92.8 | 167,757 | 7,766 | 89.5 | 1.8 min | 13 | — | — |
| L1 | r_units | Continue | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 28/29 | 76.0 | 195,492 | 11,121 | 83.3 | 2.6 min | 20 | 4 | 2 |
| L2 | h_java_roman | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 7/7 | 92.1 | 188,362 | 12,556 | 57.8 | 4.4 min | 14 | 1 | 1 |
| L2 | h_java_roman | Cline | önce | key1 | Bitti, tüm kontroller | 7/7 | 87.9 | 569,107 | 23,782 | 59.6 | 8.5 min | 24 | 5 | 4 |
| L2 | h_java_roman | OpenCode | sonra | key1 | Bitti, tüm kontroller | 7/7 | 88.3 | 540,152 | 17,421 | 50.2 | 7.7 min | 32 | — | — |
| L2 | h_java_roman | Roo Code | sonra | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 80,154 | 6,511 | 55.2 | 2.6 min | 7 | — | — |
| L2 | h_java_roman | Continue | sonra | key1 | Bitmedi, ama tüm F ve R kontrolleri geçti | 6/7 | 31.4 | 525,579 | 30,934 | 50.1 | 15.0 min | 25 | 0 | 0 |
| L2 | h_js_wordfreq | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 91.0 | 322,602 | 20,492 | 60.5 | 6.2 min | 23 | 1 | 1 |
| L2 | h_js_wordfreq | Cline | sonra | key1 | Bitti, tüm kontroller | 13/13 | 88.0 | 942,728 | 28,576 | 60.5 | 8.5 min | 30 | 4 | 2 |
| L2 | h_js_wordfreq | OpenCode | sonra | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 116,158 | 9,460 | 60.7 | 2.9 min | 10 | 1 | 1 |
| L2 | h_js_wordfreq | Roo Code | sonra | key1 | Bitti, tüm kontroller | 13/13 | 87.8 | 738,999 | 40,225 | 61.4 | 11.8 min | 28 | — | — |
| L2 | h_js_wordfreq | Continue | sonra | key1 | Bitti, tüm kontroller | 13/13 | 88.5 | 657,564 | 29,316 | 62.2 | 8.4 min | 29 | 4 | 2 |
| L2 | h_md_report | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 7/7 | 97.6 | 68,657 | 5,239 | 54.3 | 1.9 min | 9 | 0 | 0 |
| L2 | h_md_report | Cline | sonra | key1 | Bitti, tüm kontroller | 7/7 | 89.9 | 192,576 | 10,628 | 53.2 | 3.6 min | 13 | 3 | 3 |
| L2 | h_md_report | OpenCode | önce | key1 | Bitti, tüm kontroller | 7/7 | 99.7 | 68,831 | 3,315 | 58.9 | 1.2 min | 10 | 1 | 1 |
| L2 | h_md_report | Roo Code | sonra | key1 | Bitti, tüm kontroller | 7/7 | 96.4 | 91,836 | 3,915 | 59.2 | 1.4 min | 8 | — | — |
| L2 | h_md_report | Continue | sonra | key1 | Bitti, tüm kontroller | 7/7 | 97.5 | 63,806 | 6,452 | 55.1 | 2.2 min | 12 | 4 | 2 |
| L2 | r_rate_limiter | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 16/16 | 100.0 | 89,071 | 7,420 | 61.5 | 2.2 min | 10 | 2 | 2 |
| L2 | r_rate_limiter | Cline | sonra | key1 | Bitti, tüm kontroller | 16/16 | 87.9 | 700,641 | 23,831 | 62.8 | 7.0 min | 24 | 9 | 7 |
| L2 | r_rate_limiter | OpenCode | sonra | key1 | Bitti, tüm kontroller | 16/16 | 90.0 | 395,839 | 15,159 | 68.6 | 4.3 min | 24 | 5 | 5 |
| L2 | r_rate_limiter | Roo Code | önce | key1 | Bitti, tüm kontroller | 16/16 | 89.8 | 427,811 | 15,336 | 68.9 | 4.5 min | 19 | — | — |
| L2 | r_rate_limiter | Continue | sonra | key1 | Bitti, tüm kontroller | 16/16 | 88.4 | 492,870 | 22,741 | 58.4 | 7.2 min | 29 | 7 | 5 |
| L2 | r_web_eol | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 4/4 | 93.4 | 60,790 | 1,548 | 56.0 | 35 s | 7 | 0 | 0 |
| L2 | r_web_eol | Cline | sonra | key1 | Bitti, tüm kontroller | 4/4 | 88.9 | 128,748 | 4,407 | 74.1 | 1.2 min | 8 | 3 | 0 |
| L2 | r_web_eol | OpenCode | sonra | key1 | Bitti, tüm kontroller | 4/4 | 93.2 | 66,109 | 1,098 | 41.2 | 32 s | 5 | 0 | 0 |
| L2 | r_web_eol | Roo Code | sonra | key1 | Bitti, tüm kontroller | 4/4 | 90.2 | 98,161 | 3,373 | 87.5 | 56 s | 9 | — | — |
| L2 | r_web_eol | Continue | önce | key1 | Bitti, tüm kontroller | 4/4 | 100.0 | 29,375 | 929 | 52.6 | 24 s | 4 | 0 | 0 |
| L3 | h_csv_sqlite | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 10/10 | 91.0 | 386,210 | 21,777 | 31.5 | 12.5 min | 29 | 1 | 1 |
| L3 | h_csv_sqlite | Cline | sonra | key1 | Bitti, tüm kontroller | 10/10 | 90.2 | 525,288 | 21,735 | 34.4 | 11.3 min | 21 | 4 | 3 |
| L3 | h_csv_sqlite | OpenCode | önce | key1 | Bitti, tüm kontroller | 10/10 | 93.2 | 475,077 | 14,641 | 49.0 | 5.6 min | 30 | 2 | 2 |
| L3 | h_csv_sqlite | Roo Code | sonra | key1 | Bitti, tüm kontroller | 10/10 | 99.2 | 143,981 | 13,127 | 37.6 | 6.6 min | 11 | — | — |
| L3 | h_csv_sqlite | Continue | sonra | key1 | Bitti, tüm kontroller | 10/10 | 96.6 | 159,083 | 15,904 | 28.1 | 10.5 min | 21 | 5 | 3 |
| L3 | h_php_register | AI IQ 300 | sonra | key1 | Bitmedi, ama tüm F ve R kontrolleri geçti | 13/13 | 38.9 | 575,994 | 38,655 | 35.0 | 20.0 min | 38 | 5 | 3 |
| L3 | h_php_register | Cline | önce | key1 | Bitti, tüm kontroller | 13/13 | 91.9 | 945,415 | 37,124 | 42.7 | 16.0 min | 27 | 3 | 1 |
| L3 | h_php_register | OpenCode | sonra | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 345,390 | 20,142 | 35.3 | 10.1 min | 17 | — | — |
| L3 | h_php_register | Roo Code | sonra | key1 | Süreç öldürdü | 13/13 | 0.0 | 299,052 | 20,430 | 36.7 | 20.0 min | 18 | — | — |
| L3 | h_php_register | Continue | sonra | key1 | Bitti, tüm kontroller | 13/13 | 91.7 | 1,004,216 | 33,979 | 37.4 | 16.8 min | 42 | 11 | 4 |
| L3 | h_ts_money | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 93.2 | 127,651 | 10,159 | 40.5 | 4.4 min | 11 | 2 | 2 |
| L3 | h_ts_money | Cline | sonra | key1 | Bitti, tüm kontroller | 13/13 | 90.1 | 222,057 | 18,567 | 48.6 | 6.8 min | 12 | 3 | 2 |
| L3 | h_ts_money | OpenCode | sonra | key1 | Bitti, tüm kontroller | 13/13 | 92.2 | 146,107 | 10,076 | 35.0 | 5.1 min | 12 | 1 | 1 |
| L3 | h_ts_money | Roo Code | sonra | key1 | Bitti, tüm kontroller | 13/13 | 92.9 | 95,160 | 11,605 | 36.1 | 5.9 min | 8 | — | — |
| L3 | h_ts_money | Continue | sonra | key1 | Bitti, tüm kontroller | 13/13 | 99.6 | 32,863 | 10,813 | 40.1 | 4.7 min | 8 | 1 | 1 |
| L3 | r_office_docs | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 9/9 | 88.5 | 139,353 | 9,275 | 39.8 | 4.2 min | 10 | 0 | 0 |
| L3 | r_office_docs | Cline | sonra | key1 | Bitti, tüm kontroller | 9/9 | 90.8 | 93,444 | 6,099 | 52.0 | 2.2 min | 9 | 0 | 0 |
| L3 | r_office_docs | OpenCode | sonra | key1 | Bitti, tüm kontroller | 9/9 | 91.7 | 108,943 | 3,901 | 49.0 | 1.6 min | 14 | 1 | 1 |
| L3 | r_office_docs | Roo Code | sonra | key1 | Bitti, tüm kontroller | 9/9 | 93.3 | 89,843 | 2,987 | 50.4 | 1.3 min | 8 | — | — |
| L3 | r_office_docs | Continue | önce | key1 | Bitti, tüm kontroller | 9/9 | 99.7 | 27,801 | 2,903 | 43.6 | 1.3 min | 7 | 1 | 1 |
| L3 | r_split_module | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 8/8 | 96.0 | 82,841 | 7,896 | 58.5 | 2.6 min | 9 | 1 | 1 |
| L3 | r_split_module | Cline | sonra | key1 | Bitti, tüm kontroller | 8/8 | 87.9 | 517,293 | 14,782 | 52.4 | 5.6 min | 27 | 7 | 6 |
| L3 | r_split_module | OpenCode | sonra | key1 | Bitti, tüm kontroller | 8/8 | 92.9 | 141,891 | 6,858 | 49.3 | 2.9 min | 17 | 0 | 0 |
| L3 | r_split_module | Roo Code | önce | key1 | Bitti, tüm kontroller | 8/8 | 96.8 | 97,601 | 4,811 | 58.9 | 1.8 min | 8 | — | — |
| L3 | r_split_module | Continue | sonra | key1 | Bitti, tüm kontroller | 8/8 | 99.9 | 63,246 | 5,898 | 64.2 | 1.9 min | 13 | 1 | 1 |

#### Koşu ayrıntıları

- **L1 r_ini_json · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.6 s
- **L1 r_ini_json · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L1 r_ini_json · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.6 s
- **L1 r_ini_json · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L1 r_ini_json · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.6 s
- **L1 r_units · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L1 r_units · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L1 r_units · OpenCode** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.7 s
- **L1 r_units · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.7 s
- **L1 r_units · Continue** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.6 s
- **L2 h_java_roman · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 h_java_roman · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 h_java_roman · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L2 h_java_roman · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L2 h_java_roman · Continue** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: `one source file`; İlk token (medyan): 1.0 s
- **L2 h_js_wordfreq · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L2 h_js_wordfreq · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; error: `{'name': 'Error', 'message': '1 tool call(s) failed: [edit] {"error":"Tool call edit was rejected before execution: AI_NoSuchToolError: Model tried to call unavailable tool \'edit\'. Available tools:`; İlk token (medyan): 1.1 s
- **L2 h_js_wordfreq · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 h_js_wordfreq · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 h_js_wordfreq · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 h_md_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 h_md_report · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.7 s
- **L2 h_md_report · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.6 s
- **L2 h_md_report · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L2 h_md_report · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.7 s
- **L2 r_rate_limiter · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.7 s
- **L2 r_rate_limiter · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L2 r_rate_limiter · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 r_rate_limiter · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L2 r_rate_limiter · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 r_web_eol · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 r_web_eol · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; error: `{'name': 'Error', 'message': '3 tool call(s) failed: [fetch_web_content] {"error":"✖ Invalid input: expected array, received undefined\\n  → at requests"}; [fetch_web_content] {"error":"✖ Invalid inpu`; İlk token (medyan): 0.9 s
- **L2 r_web_eol · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 r_web_eol · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 r_web_eol · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L3 h_csv_sqlite · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L3 h_csv_sqlite · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.4 s
- **L3 h_csv_sqlite · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 h_csv_sqlite · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.5 s
- **L3 h_csv_sqlite · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.7 s
- **L3 h_php_register · AI IQ 300** — Bitmedi, ama tüm F ve R kontrolleri geçti; Geçmeyen kontroller: yok; İlk token (medyan): 1.6 s
- **L3 h_php_register · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.4 s
- **L3 h_php_register · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.4 s
- **L3 h_php_register · Roo Code** — Süreç öldürdü; Geçmeyen kontroller: yok; error: `Command execution timed out after 300 seconds; Command execution timed out after 300 seconds`; İlk token (medyan): 1.4 s
- **L3 h_php_register · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L3 h_ts_money · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 h_ts_money · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 h_ts_money · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L3 h_ts_money · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L3 h_ts_money · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 r_office_docs · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L3 r_office_docs · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 r_office_docs · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 r_office_docs · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L3 r_office_docs · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L3 r_split_module · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L3 r_split_module · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L3 r_split_module · OpenCode** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L3 r_split_module · Roo Code** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L3 r_split_module · Continue** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.7 s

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
