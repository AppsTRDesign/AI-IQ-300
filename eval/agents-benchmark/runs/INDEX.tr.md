# Benchmark koşuları

[English](INDEX.md)

Her koşunun kendi klasörü var; yeni bir koşu öncekileri değiştirmez. En yenisi üstte.

| Koşu | Tarih | Ajanlar | Modeller | Görev | Çalıştırma | Ortalama puan | Rapor |
|---|---|---|---|---|---|---|---|
| 2026-12-10_0420_after-findings-31-35 | 2026-12-10 04:20 | AI IQ 300 1.0.1 (`4107a34`), Cline 3.0.76 | nemotron-3-ultra-550b-a55b, nemotron-3.5-super-vl-120b-a12b | 12 | 48 | nemotron-3-ultra-550b-a55b: AI IQ 300 97.1, Cline 87.9<br>nemotron-3.5-super-vl-120b-a12b: AI IQ 300 99.8, Cline 91.4 | [rapor](2026-12-10_0420_after-findings-31-35/report/REPORT.tr.md) |
| 2026-12-10_0242_after-findings-1-30 | 2026-12-10 02:42 | AI IQ 300 1.0.1, Cline 3.0.76 | nemotron-3-ultra-550b-a55b, nemotron-3.5-super-vl-120b-a12b | 12 | 48 | nemotron-3-ultra-550b-a55b: AI IQ 300 96.6, Cline 87.7<br>nemotron-3.5-super-vl-120b-a12b: AI IQ 300 94.3, Cline 93.8 | [rapor](2026-12-10_0242_after-findings-1-30/report/REPORT.tr.md) |

## Notlar

- **2026-12-10_0420_after-findings-31-35:** 4. koşu: FINDINGS 31-35 onarıldıktan sonra. AI IQ 300, 4107a34 commit'inin (v1.1.0) koduyla çalıştı; koşu sırasında VERSION hâlâ 1.0.1 diyordu, sonrasında yalnız Hakkında sayfası ve belgeler değişti.
- **2026-12-10_0242_after-findings-1-30:** 3. koşu: FINDINGS 1-30 onarıldıktan sonra; kendi bulguları FINDINGS 31-35.

## Önceki koşular (yalnız özet, ham veri saklanmadı)

1. ve 2. koşular aynı 12 görevle ve iki Nemotron modeliyle, FINDINGS.tr.md'deki onarımlardan önce yapıldı. Sonuç klasörleri 3. koşudan önce silindiği için saklanacak rapor ya da ham veri yok; bunlar raporlarının verdiği ortalama puanlar. 2. koşu [FINDINGS.tr.md](../FINDINGS.tr.md) içinde ayrıntılı anlatılıyor.

| Koşu | Tarih | Ortalama puan |
|---|---|---|
| 1. koşu | 2026-12-09 | nemotron-3-ultra-550b-a55b: AI IQ 300 90,0, Cline 85,8<br>nemotron-3.5-super-vl-120b-a12b: AI IQ 300 78,5, Cline 95,0 |
| 2. koşu | 2026-12-10 | nemotron-3-ultra-550b-a55b: AI IQ 300 96,2, Cline 87,6<br>nemotron-3.5-super-vl-120b-a12b: AI IQ 300 88,8, Cline 93,4 |
