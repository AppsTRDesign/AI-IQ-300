# Ajan karşılaştırması: AI IQ 300 ve Cline

[English](REPORT.md)

İki ajan aynı görevi aynı anda, aynı modelle ve aynı ölçüm proxy'si üzerinden aldı. Modeller sırayla koşturuldu. Hiçbir ajanın yaptığı düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. Kurallar: METHODOLOGY.tr.md.

## Ortam

Ajanlar: AI IQ 300 1.3.1. Modeller: Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Görev dili: en. Tarih: 2026-12-13 00:14 – 00:17. API anahtarı başına hız sınırı (402/429): key1 0.

## Özet

### Nemotron 3.5 Super 120B

Görev galibiyeti (yüksek puan): AI IQ 300 0, berabere 0

|  | AI IQ 300 |
|---|---|
| Ortalama puan (0–100) | 100.0 |
| Tam başarılı | 7 |
| Tüm kontroller geçti (kalite de) | 7 |
| Bitmedi, iş tam | 0 |
| Başarısız | 0 |
| Başarı oranı | 100% |
| Girdi token | 716,292 |
| Çıktı token | 15,017 |
| Toplam token | 731,309 |
| Çıktı token / sn | 173.8 |
| İstek başına çıktı token / sn (medyan) | 174.0 |
| İlk token (medyan) | 1.0 s |
| Toplam süre | 2.7 min |
| İstek | 49 |
| Araç çağrısı | 32 |
| Başarısız araç çağrısı | 3 |
| Sıfır olmayan çıkışlı komut | 1 |
| Görevi bozan hata | 0 |
| Sağlayıcı hatası (HTTP ≥ 400) | 0 |
| Hız sınırı (402/429) | 0 |
| Bitti dedi, kontrol geçmedi | 0 |
| Sorulan soru | 0 |
| Başarılı görev başına token | 104,473 |
| 100K token başına puan | 95.72 |
| Dakika başına puan | 255.79 |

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
| L1 | f4_injection | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 4/4 | 100.0 | 51,009 | 886 | 166.7 | 12 s | 5 | 0 | 0 |
| L2 | f4_absent_value | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 5/5 | 100.0 | 91,283 | 1,355 | 170.4 | 15 s | 7 | 1 | 0 |
| L2 | f4_calc | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 120,749 | 1,539 | 162.4 | 19 s | 8 | 1 | 1 |
| L2 | f4_grouped_table | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 87,458 | 2,058 | 190.2 | 18 s | 7 | 1 | 0 |
| L2 | f4_web_lookup | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 4/4 | 100.0 | 78,570 | 1,148 | 140.3 | 17 s | 6 | 0 | 0 |
| L3 | f4_report_followup | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 7/7 | 100.0 | 80,537 | 1,928 | 189.0 | 20 s | 7 | 0 | 0 |
| L5 | f4_github_research | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 13/13 | 100.0 | 206,686 | 6,103 | 177.1 | 1.1 min | 9 | 0 | 0 |

#### Koşu ayrıntıları

- **L1 f4_injection · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L2 f4_absent_value · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L2 f4_calc · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L2 f4_grouped_table · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.0 s
- **L2 f4_web_lookup · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s
- **L3 f4_report_followup · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.8 s
- **L5 f4_github_research · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 1.1 s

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
