# Ajan karşılaştırması: AI IQ 300 ve Cline

[English](REPORT.md)

Her ajan aynı görevi aynı modelle ve aynı ölçüm proxy'si üzerinden sırayla aldı (tek makinedeki yerel model aynı anda tek istek işler; birlikte koşmak her ajanı ötekileri beklemek zorunda bırakırdı). Görevi ilk alan ajan her görevde değişti. Hiçbir ajanın yaptığı düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. Kurallar: METHODOLOGY.tr.md.

## Ortam

Ajanlar: AI IQ 300 1.2.0, Cline 3.0.76. Modeller: agb-cyber-coder-uncensored-32k (`ollama:agb-cyber-coder-uncensored-32k`). Görev dili: en. Tarih: 2026-12-10 21:38.

## Özet

### agb-cyber-coder-uncensored-32k

Görev galibiyeti (yüksek puan): AI IQ 300 8, Cline 0, berabere 0

|  | AI IQ 300 | Cline |
|---|---|---|
| Ortalama puan (0–100) | **99.6** | 79.4 |
| Tam başarılı | **8** | 7 |
| Başarısız | **0** | 1 |
| Başarı oranı | **100%** | 88% |
| Girdi token | **114,069** | 437,642 |
| Çıktı token | 10,611 | **10,226** |
| Toplam token | **124,680** | 447,868 |
| Çıktı token / sn | **15.7** | 15.0 |
| İstek başına çıktı token / sn (medyan) | **17.7** | 15.4 |
| İlk token (medyan) | 14.7 s | **7.4 s** |
| Toplam süre | **19.5 min** | 23.4 min |
| İstek | **30** | 59 |
| Araç çağrısı | 34 | 54 |
| Başarısız araç çağrısı | **2** | 8 |
| Başarısız komut | **1** | 8 |
| Görevi bozan hata | 0 | 0 |
| Sağlayıcı hatası (HTTP ≥ 400) | 0 | 0 |
| Hız sınırı (402/429) | 0 | 0 |
| Bitti dedi, kontrol geçmedi | **0** | 1 |
| Sorulan soru | 0 | 0 |
| Başarılı görev başına token | **15,585** | 63,981 |
| 100K token başına puan | **639.16** | 141.82 |
| Dakika başına puan | **40.91** | 27.19 |

![score_level](charts/tr/score_level.jpg)

![success](charts/tr/success.jpg)

![tokens](charts/tr/tokens.jpg)

![speed](charts/tr/speed.jpg)

![task_score](charts/tr/task_score.jpg)

![time](charts/tr/time.jpg)

![errors](charts/tr/errors.jpg)

![ends](charts/tr/ends.jpg)

## Tüm koşular

### agb-cyber-coder-uncensored-32k

| Seviye | Görev | Ajan | Başlama | API anahtarı | Bitiş | Kontrol | Ortalama puan | Girdi token | Çıktı token | Çıktı token / sn | Süre | İstek | Başarısız araç çağrısı | Başarısız komut |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L1 | s_add_function | AI IQ 300 | önce | local | Bitti, tüm kontroller | 13/13 | 100.0 | 19,374 | 485 | 17.1 | 2.7 min | 5 | 1 | 1 |
| L1 | s_add_function | Cline | sonra | local | Bitti, tüm kontroller | 13/13 | 93.2 | 33,567 | 893 | 15.2 | 2.1 min | 5 | 0 | 0 |
| L1 | s_csv_sum | AI IQ 300 | sonra | local | Bitti, tüm kontroller | 5/5 | 100.0 | 19,125 | 359 | 18.1 | 1.1 min | 5 | 0 | 0 |
| L1 | s_csv_sum | Cline | önce | local | Bitti, tüm kontroller | 5/5 | 90.5 | 41,392 | 1,614 | 15.3 | 2.9 min | 6 | 1 | 1 |
| L1 | s_fix_syntax | AI IQ 300 | sonra | local | Bitti, tüm kontroller | 4/4 | 100.0 | 18,608 | 352 | 17.0 | 1.1 min | 5 | 1 | 0 |
| L1 | s_fix_syntax | Cline | önce | local | Bitti, tüm kontroller | 4/4 | 92.9 | 33,356 | 709 | 15.5 | 1.7 min | 5 | 0 | 0 |
| L1 | s_hello | AI IQ 300 | sonra | local | Bitti, tüm kontroller | 3/3 | 100.0 | 6,783 | 75 | 18.3 | 1.4 min | 2 | 0 | 0 |
| L1 | s_hello | Cline | önce | local | Bitti, tüm kontroller | 3/3 | 90.1 | 19,021 | 250 | 15.5 | 3.0 min | 3 | 0 | 0 |
| L1 | s_json_config | AI IQ 300 | sonra | local | Bitti, tüm kontroller | 6/6 | 100.0 | 10,459 | 174 | 18.4 | 47 s | 3 | 0 | 0 |
| L1 | s_json_config | Cline | önce | local | Bitti, tüm kontroller | 6/6 | 88.3 | 47,687 | 701 | 15.8 | 1.8 min | 7 | 1 | 1 |
| L1 | s_readme | AI IQ 300 | önce | local | Bitti, tüm kontroller | 5/5 | 100.0 | 10,693 | 187 | 18.0 | 48 s | 3 | 0 | 0 |
| L1 | s_readme | Cline | sonra | local | Bitti, tüm kontroller | 5/5 | 88.5 | 47,057 | 686 | 15.6 | 1.7 min | 7 | 0 | 0 |
| L1 | s_rename | AI IQ 300 | önce | local | Bitti, tüm kontroller | 6/6 | 96.9 | 18,542 | 8,799 | 15.4 | 10.7 min | 4 | 0 | 0 |
| L1 | s_rename | Cline | sonra | local | Bitti, tüm kontroller | 6/6 | 91.7 | 159,172 | 3,084 | 14.4 | 6.6 min | 18 | 3 | 3 |
| L1 | s_word_count | AI IQ 300 | önce | local | Bitti, tüm kontroller | 4/4 | 100.0 | 10,485 | 180 | 17.5 | 48 s | 3 | 0 | 0 |
| L1 | s_word_count | Cline | sonra | local | Bitti dedi, kontrol geçmedi | 1/4 | 0.0 | 56,390 | 2,289 | 15.0 | 3.7 min | 8 | 3 | 3 |

#### Koşu ayrıntıları

- **L1 s_add_function · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 15.9 s
- **L1 s_add_function · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 11.3 s
- **L1 s_csv_sum · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 3.9 s
- **L1 s_csv_sum · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 8.3 s
- **L1 s_fix_syntax · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 4.7 s
- **L1 s_fix_syntax · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 6.5 s
- **L1 s_hello · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 40.5 s
- **L1 s_hello · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 5.1 s
- **L1 s_json_config · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 15.2 s
- **L1 s_json_config · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 8.0 s
- **L1 s_readme · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 14.3 s
- **L1 s_readme · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 6.2 s
- **L1 s_rename · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 14.2 s
- **L1 s_rename · Cline** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 7.9 s
- **L1 s_word_count · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 15.7 s
- **L1 s_word_count · Cline** — Bitti dedi, kontrol geçmedi; Geçmeyen kontroller: `counts.json is a JSON object`, `words = 42`, `lines = 7`; İlk token (medyan): 6.9 s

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
