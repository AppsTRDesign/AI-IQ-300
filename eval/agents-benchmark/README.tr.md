# Ajan karşılaştırması: AI IQ 300, Cline, OpenCode, Roo Code ve Continue

[English](README.md)

Kodlama ajanları aynı görevlerde, aynı modelle, aynı ölçüm vekilinden geçerek. Sonuç ilk denemedir: hiçbir şey yeniden
denenmez ya da düzeltilmez. Hangi ajan işi gerçekten ne sıklıkla bitiriyor ve bunun maliyeti ne? 1. ve 2. tur
(2026-12-09 / 10) AI IQ 300'ü altı seviyedeki 12 görevde Cline ile karşılaştırdı. 2026-12-11'den beri her görevde beş
ajan sırayla koşuyor; 3. tur (`r3`, 2026-12-12) hiçbir düzeltmenin göre ayarlanmadığı 20 görevden oluşuyor.

- **Kurallar:** [METHODOLOGY.tr.md](METHODOLOGY.tr.md) (hiçbir sonuç görülmeden önce sabitlendi)
- **Sonuçlar:** her koşu kendi klasöründe, liste [runs/INDEX.tr.md](runs/INDEX.tr.md); her birinde
  `report/report.tr.html` ve `report/REPORT.tr.md`
- **Bulgular:** her turun bulduğu ve nasıl düzeltildiği, İngilizce ve Türkçe:
  [FINDINGS.tr.md](FINDINGS.tr.md) (1-2. turlar, 1-35. maddeler), [FINDINGS2.tr.md](FINDINGS2.tr.md) (beş ajanlı
  2. tur), [FINDINGS3.tr.md](FINDINGS3.tr.md) (3. tur ve son denetimler), [FINDINGS4.tr.md](FINDINGS4.tr.md) (araştırma
  kanıtı, istem önbelleği, arka plan işleri; `f4` paketi), [FINDINGS5.md](FINDINGS5.md) (ana model olarak kodlama
  ajanları: bağlam, bellek, token sayımı, yerel CLI karşılaştırması, kurulum sihirbazı ve modül yöneticisi). 2026-12-12 / 13 tarihli `f4` koşuları AI IQ 300 1.3.1
  gösterir: sürüm numarası yükseltilmeden önce, v1.3.2'ye dönüşen geliştirme koduyla koştular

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

## Yerel model, beş ajan

```
..\..\.venv\Scripts\python.exe setup_agents.py
..\..\.venv\Scripts\agbpy.exe benchmark_runner.py --models ollama:cyber-coder-uncensored:latest --ollama-ctx 32768 --agents aiiq,cline --suite simple --timeout-scale 2 --label simple-cyber
..\..\.venv\Scripts\agbpy.exe benchmark_runner.py --models ollama:cyber-coder-uncensored:latest --ollama-ctx 32768 --agents aiiq,cline,opencode,roo,continue --suite full --timeout-scale 2 --label full-5-agents
```

- `setup_agents.py` Cline, OpenCode, Roo Code ve Continue'yu denetler; eksik olanları kurar.
- Yerel modelde anahtar gerekmez ve ajanlar sırayla koşar; `--ollama-ctx` hepsine aynı bağlam penceresini verir.
  Ayrıntı: [METHODOLOGY.tr.md](METHODOLOGY.tr.md).
- `--suite`: `default`, `simple`, `web`, `full`, `hidden`, `r3`, `cli` (altı seviye görevi + dört terminal ajanı görevi: c1_git_regression, c2_sql_report, c3_fix_ci, c4_pdf_report).
- `codex-cli:`, `claude-code:` ya da `antigravity-cli:` modeliyle `--agents native,aiiq` abonelik ajanını tek başına ve AI IQ 300 içinde karşılaştırıyor; `--effort low|medium|high` iki tarafın akıl yürütme düzeyini belirliyor.
- Koşular bu bilgisayarda kalıyor (`runs/` depoya girmiyor): sorun bulup düzeltmek için, yayımlamak için değil.
- `r3` (3. tur, 2026-12-12): hiçbir düzeltmenin ayarlanmadığı 20 görev. 12 yeni görev (`tasks/round3/`, denetimler
  `validators/round3.py`): birim çevirici, INI'den tipli JSON'a, hız sınırlayıcı, bir betiği pakete bölme, yarış
  durumu, kararsız testler, statik site üreteci, eski kodu Python 3.12'ye güncelleme, cron çözümleyici, web'den destek
  bitiş tarihleri, web araştırmasından PDF rapor ve veriden Word + Excel belgeleri. Artı H7'nin 8 gizli görevi
  (`tasks/hidden/`: Node.js, TypeScript, PHP, Java, CSV'den SQLite'a, Markdown raporu, bilinmeyen projede hata, uzun
  rezervasyon paketi). Her görevin referans çözümü `selftest.py`'de tam puan alıyor.

## Yapı

| Yol | İçerik |
|---|---|
| `tasks/level-1` … `tasks/level-6` | Başlangıç klasörleri |
| `validators/`, `fixtures/` | Kontroller, gizli testler, referans çözümler, veri üreticiler |
| `runs/INDEX.tr.md` | Bütün koşular: tarih, ajanlar, modeller, ortalama puanlar, her raporun bağlantısı |
| `runs/<id>/results/` | Ajan çalıştırması başına bir JSON, yeniden puanlama için çalışma klasörü zip'leri |
| `runs/<id>/report/` | HTML ve Markdown rapor (EN ve TR), JPG grafikler, `summary.json` |
| `runs/<id>/run.json` | Neyin koşulduğu: ajanlar ve sürümleri, modeller, görevler, diller, başlangıç ve bitiş |
