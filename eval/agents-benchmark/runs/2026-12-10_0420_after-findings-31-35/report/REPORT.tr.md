# Ajan karşılaştırması: AI IQ 300 ve Cline

[English](REPORT.md)

İki ajan aynı görevi aynı anda, aynı modelle ve aynı ölçüm proxy'si üzerinden aldı. Modeller sırayla koşturuldu. Hiçbir ajanın yaptığı düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. Kurallar: METHODOLOGY.tr.md.

## Ortam

Ajanlar: AI IQ 300 1.0.1 (code `4107a34`), Cline 3.0.76. Modeller: Nemotron 3 Ultra 550B (`nvidia:nvidia/nemotron-3-ultra-550b-a55b`), Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Görev dili: en. Tarih: 2026-12-10 05:25.

## Özet

### Nemotron 3 Ultra 550B

Görev galibiyeti (yüksek puan): AI IQ 300 11, Cline 1, berabere 0

|  | AI IQ 300 | Cline |
|---|---|---|
| Ortalama puan (0–100) | **97.1** | 87.9 |
| Tam başarılı | **11** | 10 |
| Başarısız | **1** | 2 |
| Başarı oranı | **92%** | 83% |
| Girdi token | **2,755,080** | 4,921,462 |
| Çıktı token | **45,420** | 85,197 |
| Toplam token | **2,800,500** | 5,006,659 |
| Çıktı token / sn | **53.6** | 51.1 |
| İstek başına çıktı token / sn (medyan) | **68.0** | 66.7 |
| İlk token (medyan) | **1.3 s** | 1.3 s |
| Toplam süre | **19.6 min** | 36.6 min |
| İstek | **177** | 254 |
| Araç çağrısı | 161 | 244 |
| Başarısız araç çağrısı | **12** | 60 |
| Başarısız komut | **12** | 46 |
| Görevi bozan hata | 0 | 0 |
| Sağlayıcı hatası (HTTP ≥ 400) | 0 | 0 |
| Hız sınırı (402/429) | 0 | 0 |
| Bitti dedi, kontrol geçmedi | **1** | 2 |
| Sorulan soru | 0 | 0 |
| Başarılı görev başına token | **254,591** | 500,666 |
| 100K token başına puan | **41.61** | 21.06 |
| Dakika başına puan | **59.41** | 28.78 |

### Nemotron 3.5 Super 120B

Görev galibiyeti (yüksek puan): AI IQ 300 11, Cline 1, berabere 0

|  | AI IQ 300 | Cline |
|---|---|---|
| Ortalama puan (0–100) | **99.8** | 91.4 |
| Tam başarılı | 12 | 12 |
| Başarısız | 0 | 0 |
| Başarı oranı | 100% | 100% |
| Girdi token | **1,515,815** | 4,668,334 |
| Çıktı token | **79,750** | 117,584 |
| Toplam token | **1,595,565** | 4,785,918 |
| Çıktı token / sn | 90.2 | **95.1** |
| İstek başına çıktı token / sn (medyan) | **112.8** | 110.1 |
| İlk token (medyan) | **0.9 s** | 0.9 s |
| Toplam süre | **17.2 min** | 25.2 min |
| İstek | **108** | 185 |
| Araç çağrısı | 127 | 218 |
| Başarısız araç çağrısı | **6** | 60 |
| Başarısız komut | **5** | 49 |
| Görevi bozan hata | 0 | 0 |
| Sağlayıcı hatası (HTTP ≥ 400) | 0 | 0 |
| Hız sınırı (402/429) | 0 | 0 |
| Bitti dedi, kontrol geçmedi | 0 | 0 |
| Sorulan soru | 0 | 0 |
| Başarılı görev başına token | **132,964** | 398,826 |
| 100K token başına puan | **75.07** | 22.91 |
| Dakika başına puan | **69.57** | 43.49 |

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

| Seviye | Görev | Ajan | Başlama | API anahtarı | Bitiş | Kontrol | Ortalama puan | Girdi token | Çıktı token | Çıktı token / sn | Süre | İstek | Başarısız araç çağrısı | Başarısız komut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | l1_fix_bug | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 38,739 | 984 | 46.4 | 31 s | 5 | 0 | 0 |
| L1 | l1_fix_bug | Cline | önce | key2 | Bitti, tüm kontroller | 13/13 | 94.8 | 67,534 | 1,328 | 51.0 | 37 s | 8 | 1 | 1 |
| L1 | l1_json_csv | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 8/8 | 100.0 | 48,695 | 1,147 | 52.3 | 33 s | 6 | 0 | 0 |
| L1 | l1_json_csv | Cline | sonra | key2 | Bitti, tüm kontroller | 8/8 | 91.4 | 101,220 | 1,949 | 28.4 | 1.8 min | 12 | 1 | 1 |
| L2 | l2_cli_tool | AI IQ 300 | sonra | key2 | Bitti, tüm kontroller | 9/9 | 98.6 | 156,288 | 2,167 | 61.2 | 1.0 min | 16 | 2 | 2 |
| L2 | l2_cli_tool | Cline | önce | key1 | Bitti, tüm kontroller | 9/9 | 99.0 | 133,835 | 2,314 | 54.1 | 1.2 min | 15 | 3 | 3 |
| L2 | l2_log_parser | AI IQ 300 | önce | key2 | Bitti, tüm kontroller | 11/11 | 100.0 | 128,027 | 1,638 | 51.2 | 40 s | 6 | 0 | 0 |
| L2 | l2_log_parser | Cline | sonra | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 10/11 | 76.3 | 344,143 | 3,343 | 57.0 | 1.4 min | 13 | 3 | 3 |
| L3 | l3_migrate_storage | AI IQ 300 | önce | key1 | Bitti dedi, kontrol geçmedi | 16/17 | 74.2 | 76,095 | 1,771 | 62.8 | 41 s | 8 | 0 | 0 |
| L3 | l3_migrate_storage | Cline | sonra | key2 | Bitti dedi, kontrol geçmedi | 16/17 | 72.0 | 276,563 | 4,488 | 54.1 | 2.0 min | 20 | 5 | 3 |
| L3 | l3_rest_api | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 13/13 | 92.5 | 222,566 | 6,002 | 41.0 | 3.2 min | 16 | 3 | 3 |
| L3 | l3_rest_api | Cline | önce | key2 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 12/13 | 85.0 | 110,076 | 2,985 | 39.6 | 1.8 min | 12 | 3 | 3 |
| L4 | l4_bug_report | AI IQ 300 | önce | key2 | Bitti, tüm kontroller | 13/13 | 100.0 | 100,508 | 2,574 | 62.5 | 53 s | 9 | 1 | 1 |
| L4 | l4_bug_report | Cline | sonra | key1 | Bitti, tüm kontroller | 13/13 | 92.0 | 189,799 | 5,076 | 40.4 | 2.5 min | 14 | 4 | 4 |
| L4 | l4_security_fix | AI IQ 300 | sonra | key2 | Bitti, tüm kontroller | 19/19 | 100.0 | 158,484 | 2,675 | 44.1 | 1.4 min | 15 | 0 | 0 |
| L4 | l4_security_fix | Cline | önce | key1 | Bitti, tüm kontroller | 19/19 | 93.3 | 350,057 | 4,783 | 63.4 | 2.3 min | 27 | 8 | 7 |
| L5 | l5_data_analysis | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 12/12 | 100.0 | 264,130 | 2,258 | 53.7 | 56 s | 8 | 0 | 0 |
| L5 | l5_data_analysis | Cline | sonra | key2 | Bitti, tüm kontroller | 12/12 | 91.5 | 482,791 | 7,827 | 42.3 | 4.0 min | 22 | 6 | 4 |
| L5 | l5_feature_spec | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 18/18 | 100.0 | 322,813 | 4,196 | 52.7 | 2.0 min | 23 | 4 | 4 |
| L5 | l5_feature_spec | Cline | önce | key2 | Bitti, tüm kontroller | 18/18 | 90.9 | 957,970 | 10,777 | 69.8 | 3.8 min | 50 | 13 | 11 |
| L6 | l6_large_repo | AI IQ 300 | önce | key2 | Bitti, tüm kontroller | 18/18 | 100.0 | 155,455 | 3,949 | 44.1 | 2.0 min | 14 | 0 | 0 |
| L6 | l6_large_repo | Cline | sonra | key1 | Bitti, tüm kontroller | 18/18 | 95.1 | 216,319 | 5,939 | 38.8 | 3.5 min | 18 | 3 | 3 |
| L6 | l6_long_project | AI IQ 300 | sonra | key2 | Bitti, tüm kontroller | 17/17 | 100.0 | 1,083,280 | 16,059 | 64.2 | 5.8 min | 51 | 2 | 2 |
| L6 | l6_long_project | Cline | önce | key1 | Bitti dedi, kontrol geçmedi | 15/17 | 73.1 | 1,691,155 | 34,388 | 55.5 | 11.9 min | 43 | 10 | 3 |

#### Koşu ayrıntıları

- **L1 l1_fix_bug · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L1 l1_fix_bug · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L1 l1_json_csv · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L1 l1_json_csv · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L2 l2_cli_tool · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L2 l2_cli_tool · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.5 s
- **L2 l2_log_parser · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L2 l2_log_parser · Cline** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 1.4 s
- **L3 l3_migrate_storage · AI IQ 300** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `hidden: test_borrow_and_delete`; İlk token (medyan): 1.4 s
- **L3 l3_migrate_storage · Cline** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `library.db holds the 4 seed books`; İlk token (medyan): 1.3 s
- **L3 l3_rest_api · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.6 s
- **L3 l3_rest_api · Cline** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 1.2 s
- **L4 l4_bug_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L4 l4_bug_report · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L4 l4_security_fix · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L4 l4_security_fix · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L5 l5_data_analysis · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L5 l5_data_analysis · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L5 l5_feature_spec · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L5 l5_feature_spec · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L6 l6_large_repo · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L6 l6_large_repo · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.3 s
- **L6 l6_long_project · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L6 l6_long_project · Cline** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `hidden: test_cli_report_budget_check`, `ruff clean`; İlk token (medyan): 1.7 s

### Nemotron 3.5 Super 120B

| Seviye | Görev | Ajan | Başlama | API anahtarı | Bitiş | Kontrol | Ortalama puan | Girdi token | Çıktı token | Çıktı token / sn | Süre | İstek | Başarısız araç çağrısı | Başarısız komut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | l1_fix_bug | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 13/13 | 98.6 | 38,482 | 740 | 79.8 | 14 s | 5 | 0 | 0 |
| L1 | l1_fix_bug | Cline | önce | key2 | Bitti, tüm kontroller | 13/13 | 99.3 | 32,492 | 1,306 | 124.3 | 16 s | 4 | 1 | 1 |
| L1 | l1_json_csv | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 8/8 | 100.0 | 48,756 | 1,859 | 116.4 | 26 s | 6 | 0 | 0 |
| L1 | l1_json_csv | Cline | sonra | key2 | Bitti, tüm kontroller | 8/8 | 93.0 | 91,706 | 2,954 | 110.6 | 40 s | 10 | 3 | 3 |
| L2 | l2_cli_tool | AI IQ 300 | sonra | key2 | Bitti, tüm kontroller | 9/9 | 100.0 | 39,564 | 2,289 | 106.1 | 30 s | 5 | 0 | 0 |
| L2 | l2_cli_tool | Cline | önce | key1 | Bitti, tüm kontroller | 9/9 | 93.8 | 69,574 | 3,028 | 87.7 | 46 s | 8 | 4 | 4 |
| L2 | l2_log_parser | AI IQ 300 | önce | key2 | Bitti, tüm kontroller | 11/11 | 100.0 | 128,040 | 6,511 | 93.5 | 1.3 min | 6 | 0 | 0 |
| L2 | l2_log_parser | Cline | sonra | key1 | Bitti, tüm kontroller | 11/11 | 90.1 | 634,290 | 11,148 | 99.4 | 2.3 min | 20 | 7 | 6 |
| L3 | l3_migrate_storage | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 17/17 | 100.0 | 130,464 | 5,455 | 117.0 | 1.0 min | 12 | 0 | 0 |
| L3 | l3_migrate_storage | Cline | sonra | key2 | Bitti, tüm kontroller | 17/17 | 98.0 | 138,378 | 6,390 | 100.9 | 1.3 min | 10 | 3 | 2 |
| L3 | l3_rest_api | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 102,999 | 8,044 | 81.5 | 1.9 min | 10 | 0 | 0 |
| L3 | l3_rest_api | Cline | önce | key2 | Bitti, tüm kontroller | 13/13 | 95.1 | 183,998 | 11,427 | 107.5 | 2.1 min | 14 | 5 | 5 |
| L4 | l4_bug_report | AI IQ 300 | önce | key2 | Bitti, tüm kontroller | 13/13 | 100.0 | 120,777 | 4,053 | 112.8 | 50 s | 11 | 1 | 1 |
| L4 | l4_bug_report | Cline | sonra | key1 | Bitti, tüm kontroller | 13/13 | 97.4 | 143,220 | 4,918 | 109.2 | 58 s | 13 | 4 | 3 |
| L4 | l4_security_fix | AI IQ 300 | sonra | key2 | Bitti, tüm kontroller | 19/19 | 100.0 | 41,920 | 2,491 | 114.9 | 26 s | 5 | 0 | 0 |
| L4 | l4_security_fix | Cline | önce | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 18/19 | 80.6 | 220,471 | 6,546 | 73.2 | 1.9 min | 16 | 7 | 5 |
| L5 | l5_data_analysis | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 12/12 | 100.0 | 294,903 | 1,882 | 100.8 | 30 s | 7 | 0 | 0 |
| L5 | l5_data_analysis | Cline | sonra | key2 | Bitti, tüm kontroller | 12/12 | 88.2 | 1,218,159 | 11,781 | 97.0 | 2.6 min | 20 | 7 | 6 |
| L5 | l5_feature_spec | AI IQ 300 | sonra | key1 | Bitti, tüm kontroller | 18/18 | 99.1 | 253,440 | 20,907 | 69.1 | 5.5 min | 16 | 2 | 1 |
| L5 | l5_feature_spec | Cline | önce | key2 | Bitti, tüm kontroller | 18/18 | 94.4 | 594,427 | 23,112 | 93.5 | 4.7 min | 22 | 3 | 2 |
| L6 | l6_large_repo | AI IQ 300 | önce | key2 | Bitti, tüm kontroller | 18/18 | 100.0 | 116,212 | 3,978 | 106.2 | 48 s | 11 | 0 | 0 |
| L6 | l6_large_repo | Cline | sonra | key1 | Bitti, tüm kontroller | 18/18 | 90.4 | 330,034 | 7,500 | 75.9 | 2.2 min | 18 | 5 | 4 |
| L6 | l6_long_project | AI IQ 300 | sonra | key2 | Bitti, tüm kontroller | 17/17 | 100.0 | 200,258 | 21,541 | 104.7 | 3.8 min | 14 | 3 | 3 |
| L6 | l6_long_project | Cline | önce | key1 | Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi | 16/17 | 75.8 | 1,011,585 | 27,474 | 97.8 | 5.4 min | 30 | 11 | 8 |

#### Koşu ayrıntıları

- **L1 l1_fix_bug · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L1 l1_fix_bug · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L1 l1_json_csv · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L1 l1_json_csv · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 l2_cli_tool · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 l2_cli_tool · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L2 l2_log_parser · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L2 l2_log_parser · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.2 s
- **L3 l3_migrate_storage · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 l3_migrate_storage · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L3 l3_rest_api · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L3 l3_rest_api · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L4 l4_bug_report · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L4 l4_bug_report · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L4 l4_security_fix · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L4 l4_security_fix · Cline** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 0.8 s
- **L5 l5_data_analysis · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.4 s
- **L5 l5_data_analysis · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.6 s
- **L5 l5_feature_spec · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L5 l5_feature_spec · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L6 l6_large_repo · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L6 l6_large_repo · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s
- **L6 l6_long_project · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L6 l6_long_project · Cline** — Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi; Geçmeyen kontroller: `ruff clean`; İlk token (medyan): 1.0 s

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
