# Ajan karşılaştırması: AI IQ 300 ve Cline

[English](README.md)

Kolaydan zora altı seviyede aynı 12 kodlama görevi; her görevde iki ajan aynı anda; aynı modeller sırayla. Hangi ajan
işi gerçekten ne sıklıkla bitiriyor ve bunun maliyeti ne?

- **Kurallar:** [METHODOLOGY.tr.md](METHODOLOGY.tr.md) (hiçbir sonuç görülmeden önce sabitlendi)
- **Sonuçlar:** her koşu kendi klasöründe, liste [runs/INDEX.tr.md](runs/INDEX.tr.md); her birinde
  `report/report.tr.html` ve `report/REPORT.tr.md`
- **Bulgular:** `FINDINGS.md` (koşuların hataları ve bulguları; yalnız İngilizce)

## Çalıştırma

```
cd eval\agents-benchmark
$env:AGB_KEY_1 = "<birinci API anahtarı>"; $env:AGB_KEY_2 = "<ikinci API anahtarı>"
..\..\.venv\Scripts\python.exe selftest.py
..\..\.venv\Scripts\python.exe preflight.py
..\..\.venv\Scripts\agbpy.exe benchmark_runner.py --dry-run
..\..\.venv\Scripts\agbpy.exe benchmark_runner.py --label after-fixes
..\..\.venv\Scripts\python.exe build_report.py
```

- `selftest.py` her doğrulayıcıyı referans çözümüne karşı sınar.
- `preflight.py` görev koşmadan iki anahtarı, iki modeli, proxy'yi ve iki ajanı denetler.
- `--dry-run` takvimi yazar: her görevde ajanların başlama sırası ve anahtarı.
- Koşucu, `.venv` Python'unun başka adlı bir kopyası olan `agbpy.exe`'yi kullanır; `python` adlı her süreci durduran bir
  ajan benchmark'ı durduramaz.
- Varsayılanlar: önce `nvidia/nemotron-3-ultra-550b-a55b`, sonra `nvidia/nemotron-3.5-super-vl-120b-a12b` modeli;
  İngilizce istemler; `SUITE`'teki 12 görev. `--models`, `--langs`, `--tasks` ile değiştirilir.
- Cline CLI (`npm install -g cline`) ve `data/settings.json` içindeki AI IQ 300 sağlayıcı ayarları gerekir. Anahtarlar
  yalnızca ortam değişkeninden gelir; hiçbir şey dosyaya anahtar yazmaz.
- Her koşu kendi klasörünü alır: `runs/<tarih>_<saat>[_etiket]/` içinde `results/`, `report/` ve `run.json`
  (ajanlar ve sürümleri, modeller, görevler, tarihler; asla anahtar yok). Yeni koşu öncekilerin üzerine yazmaz;
  her koşunun sonuçları ayrı yayımlanabilir. `build_report.py` en yeni koşunun raporunu yazar (başkası için
  `--run <id>`) ve `runs/INDEX.md` / `INDEX.tr.md` listesini yeniler.
- Yarıda kalan koşu kaldığı yerden sürer: `benchmark_runner.py --run <id>`; biten sonuç dosyaları atlanır.
- Başka ajanlar: `--agents aiiq,cline,...` `AGENT_TYPES` (benchmark_runner.py) içindeki her ajanı alır. Yeni bir
  ajan (opencode, ...) Cline'ın arayüzüne (`name`, `version`, `proxy_id`, `run`, `stop`) sahip bir sınıf ve
  oraya bir satırdır; sonuçları `results/<adı>/` altına gider, rapor onu sıradaki palet rengiyle ekler.

## Yapı

| Yol | İçerik |
|---|---|
| `tasks/level-1` … `tasks/level-6` | Başlangıç klasörleri |
| `validators/`, `fixtures/` | Kontroller, gizli testler, referans çözümler, veri üreticiler |
| `runs/INDEX.tr.md` | Bütün koşular: tarih, ajanlar, modeller, ortalama puanlar, her raporun bağlantısı |
| `runs/<id>/results/` | Ajan çalıştırması başına bir JSON, yeniden puanlama için çalışma klasörü zip'leri |
| `runs/<id>/report/` | HTML ve Markdown rapor (EN ve TR), JPG grafikler, `summary.json` |
| `runs/<id>/run.json` | Neyin koşulduğu: ajanlar ve sürümleri, modeller, görevler, diller, başlangıç ve bitiş |
