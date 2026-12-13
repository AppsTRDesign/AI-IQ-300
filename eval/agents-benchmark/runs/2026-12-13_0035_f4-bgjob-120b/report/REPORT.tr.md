# Ajan karşılaştırması: AI IQ 300 ve Cline

[English](REPORT.md)

İki ajan aynı görevi aynı anda, aynı modelle ve aynı ölçüm proxy'si üzerinden aldı. Modeller sırayla koşturuldu. Hiçbir ajanın yaptığı düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. Kurallar: METHODOLOGY.tr.md.

## Ortam

Ajanlar: AI IQ 300 1.3.1. Modeller: Nemotron 3.5 Super 120B (`nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`). Görev dili: en. Tarih: 2026-12-13 00:42. API anahtarı başına hız sınırı (402/429): key1 0.

## Özet

### Nemotron 3.5 Super 120B

Görev galibiyeti (yüksek puan): AI IQ 300 0, berabere 0

|  | AI IQ 300 |
|---|---|
| Ortalama puan (0–100) | 100.0 |
| Tam başarılı | 1 |
| Tüm kontroller geçti (kalite de) | 1 |
| Bitmedi, iş tam | 0 |
| Başarısız | 0 |
| Başarı oranı | 100% |
| Girdi token | 28,778 |
| Çıktı token | 1,534 |
| Toplam token | 30,312 |
| Çıktı token / sn | 123.3 |
| İstek başına çıktı token / sn (medyan) | 130.0 |
| İlk token (medyan) | 0.9 s |
| Toplam süre | 6.7 min |
| İstek | 4 |
| Araç çağrısı | 2 |
| Başarısız araç çağrısı | 0 |
| Sıfır olmayan çıkışlı komut | 0 |
| Görevi bozan hata | 0 |
| Sağlayıcı hatası (HTTP ≥ 400) | 0 |
| Hız sınırı (402/429) | 0 |
| Bitti dedi, kontrol geçmedi | 0 |
| Sorulan soru | 0 |
| Başarılı görev başına token | 30,312 |
| 100K token başına puan | 329.90 |
| Dakika başına puan | 14.99 |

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
| L3 | f4_bg_download | AI IQ 300 | önce | key1 | Bitti, tüm kontroller | 5/5 | 100.0 | 28,778 | 1,534 | 123.3 | 6.7 min | 4 | 0 | 0 |

#### Koşu ayrıntıları

- **L3 f4_bg_download · AI IQ 300** — Bitti, tüm kontroller; Geçmeyen kontroller: yok; İlk token (medyan): 0.9 s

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
