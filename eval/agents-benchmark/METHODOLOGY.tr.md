# Yöntem

[English](METHODOLOGY.md)

Bu benchmark iki kodlama ajanını, **AI IQ 300** ve **Cline CLI**'ı, aynı 12 görevde ve aynı modellerle karşılaştırır.
Aşağıdaki kurallar hiçbir sonuç görülmeden önce sabitlendi. Yanlış çıkan bir kural iki ajan için birden düzeltilir ve
her koşu kayıtlı çalışma klasöründen yeniden puanlanır.

## Bir koşu nasıl ilerler

- **İki ajan aynı anda.** Her görevde iki ajan, aynı başlangıç klasörünün kendi kopyasında, bir saniye arayla başlar.
  Başlama sırası görevden göreve değişir: `cline → ai-iq-300`, sonra `ai-iq-300 → cline` ve böyle sürer.
- **Modeller sırayla.** Önce tüm görevler birinci modelde, sonra ikinci modelde koşar. İki model hiçbir zaman aynı anda
  koşmaz.
- **İki API anahtarı.** Her ajanın kendi anahtarı vardır; bir ajanın istekleri diğerini yavaşlatmaz. Hangi ajanın hangi
  anahtarı alacağı her iki görevde bir değişir; yavaş bir anahtar iki ajana da denk gelir. Anahtarlar yalnızca ortam
  değişkeninde ve proxy'nin belleğinde durur; ajanlara yer tutucu bir anahtar verilir, hiçbir dosyaya anahtar yazılmaz.
- **Yalnız ilk deneme.** Hiçbir ajanın yaptığı düzeltilmez, yeniden denenmez ya da korunmaz. Çökme, süre sınırı,
  sağlayıcı hatası ya da hız sınırı olduğu gibi kaydedilir ve o koşunun aleyhine sayılır.

## Neler eşit

| Koşul | Nasıl eşit tutulur |
|---|---|
| Görev | Aynı istem, aynı başlangıç klasörü, aynı gizli testler ve doğrulayıcılar |
| Model | İki ajan için aynı sağlayıcı ve model kimliği, aynı ölçüm proxy'si üzerinden |
| Ölçüm | Token, istek, sağlayıcı beklemesi, ilk token süresi ve akış süresi iki ajanın da dışında proxy (`bench_proxy.py`) tarafından okunur |
| Sağlayıcı adresi | İki ajan da temel URL'de sağlayıcının kendi alan adını görür (`…/_h/integrate.api.nvidia.com/v1`) |
| Python | Aynı yorumlayıcı ve paketler: Cline'ın `PATH`'inde deponun `.venv`'i önce gelir; AI IQ 300 `python` için onu kullanır |
| Süre sınırı | Seviyeye göre aynı: L1 10 dk, L2 15, L3 20, L4 20, L5 30, L6 40 |
| Temiz durum | Her koşudan sonra çalışma klasöründe başlatılan süreçler (PID ile) durdurulur; bir görevin iki koşusu bitince `.venv` paketleri eski hâline getirilir |
| Tek model | AI IQ 300 yedek model, çoklu model ve görev devri kapalı koşar; Cline gibi yalnız test edilen modeli kullanır |
| Varsayılanlar | Bunun dışında her ajan kendi varsayılanlarıyla koşar. Cline: act modu, otomatik onay, kural ya da ek ayar olmadan kendi motoru; `ask_question` soruları otomatik olarak ilk seçenekle yanıtlanır. AI IQ 300: tam izin. |

## Seviyeler ve görevler

Kolaydan zora altı seviye, her birinde iki görev. Yalnızca genel ajan işi: AI IQ 300'ün bir özelliğine göre kurulmuş
görev ve iki turlu görev yok; iki ajan da kendi sahasında oynamaz.

| Seviye | Tema | Görevler |
|---|---|---|
| L1 | Temeller | `l1_fix_bug` küçük hata düzeltme, `l1_json_csv` JSON'dan CSV'ye |
| L2 | Tek modül, çok adım | `l2_cli_tool` komut satırı aracı, `l2_log_parser` log ayrıştırıcı |
| L3 | Çok dosya | `l3_rest_api` SQLite'lı REST API, `l3_migrate_storage` depolamayı SQLite'a taşıma |
| L4 | Hata ayıklama, güvenlik, kalite | `l4_security_fix` güvenlik açıklarını kapatma, `l4_bug_report` regresyon testiyle hata raporundan düzeltme |
| L5 | Büyük iş | `l5_feature_spec` şartnameden özellik, `l5_data_analysis` veri analizi |
| L6 | Uzun soluklu | `l6_long_project` uzun proje (12 gereksinim), `l6_large_repo` büyük kod tabanında hata |

İstemler varsayılan olarak İngilizcedir (`--langs`); her görevin Türkçe istemi de vardır.

## Puanlama

Her koşu 0–100 puan alır (`score.py`):

```
puan = 40·F + 20·R + F·(15·Q + 10·A + 10·Tok + 5·Tm)
```

| Parça | Ağırlık | Anlamı |
|---|---|---|
| F | 40 | İşlev: gizli testler, programın çalıştırılması |
| R | 20 | Gereksinimler: istemin istediği adlar, dosyalar, biçimler ve sınırlar |
| Q | 15 | Kod kalitesi ve güvenlik: lint, verilen testler değişmemiş, gizli anahtar yok, görev dışında bozulan yok |
| A | 10 | Özerklik: (0,5 kendi bitirdi + 0,2 soru sormadı) / 0,7 |
| Tok | 10 | Token verimi: referans / bu koşu. Referans = aynı görev ve modelde biten ve tüm işlev kontrollerini geçen en az tokenlı koşu, iki ajandan hangisi olursa. Yalnızca işi yapan (F ≥ 0,5) koşular puan alır |
| Tm | 5 | Süre: aynısı; duvar saatinden sağlayıcının ilk bayt beklemesi düşülerek |

- **Koruyucular.** Dokunulmamış başlangıç klasöründe zaten geçen bir kontrol tek başına puan getirmez; bozulursa
  kategorisini çarparak düşürür.
- **Hızlı ama bozuk kazanmaz.** Q, A, Tok ve Tm, F ile çarpılır.
- **Bitmeyen koşu** (süre sınırı, çökme, ajan hatası): puan yarıya iner. **Başka programları öldüren** (süreçleri adıyla
  durduran komut): 0 puan.
- **Tam başarılı** = işi kendisi bitirdi ve tüm F ve R kontrolleri geçti.

## Rapor neleri gösterir

Model ve ajan başına, hepsi sonuç dosyalarından (`build_report.py`):

| Ölçü | Anlamı |
|---|---|
| Ortalama puan | Yukarıdaki koşu puanlarının ortalaması |
| Tam başarılı / başarısız / başarı oranı | Yukarıdaki kurala göre sayılan görevler |
| Görev galibiyeti | Ajanın diğerinden yüksek puan aldığı görevler (beraberlikler ayrı) |
| Girdi / çıktı / toplam token | Proxy'nin sağlayıcı kullanım bilgisinden okuduğu; kullanım bloğundan önce kesilen akış tahmin edilir ve işaretlenir |
| Çıktı token / sn | Çıktı token ÷ sağlayıcının yanıt akıttığı süre (çakışan istekler bir kez sayılır) |
| İlk token (medyan) | İstekten yanıtın ilk baytına kadar bekleme: sürenin sağlayıcıya düşen payı |
| Süre | Görev başına ve toplam duvar saati |
| İstek, araç çağrısı | İşin ne kadar emek istediği |
| Başarısız araç çağrısı / başarısız komut | Tüm başarısız çağrılar / kabuk komutu çalıştıranlar |
| Görevi bozan hata | Bitmeyen koşular: süre sınırı, çökme ya da ajan hatası, süreç öldürme |
| Sağlayıcı hatası / hız sınırı | HTTP ≥ 400 / 402 ya da 429 yanıtları |
| Bitti dedi, kontrol geçmedi | Ajan işi bitmiş diye kapattı, doğrulayıcılar iş bitmedi diyor |
| Sorulan soru | `ask_question` çağrıları ve soru işaretiyle biten yanıtlar |
| Başarılı görev başına token, 100K token başına puan, dakika başına puan | Maliyet verimi: tokenların ve dakikaların ne getirdiği |

Rapor her dil için bir HTML sayfası (üzerine gelince değer gösteren grafikler, her koşu kontrolleriyle) ve aynı
grafikleri gömülü JPG olarak taşıyan bir Markdown dosyasıdır.

## Doğrulayıcılar

Her doğrulayıcı, hiçbir ajan koşmadan önce sınandı (`selftest.py`): `fixtures/solutions/` içindeki referans çözüm tam
puan almalı, dokunulmamış başlangıç klasörü almamalı.

## Bilinen sınırlar

- **Aynı makine, aynı an.** İki ajan çalışırken CPU'yu ve `.venv`'i paylaşır. Bir görevin programları port isterse her
  ajan kendi portunu seçer; aynı porttaki iki sunucu, sunucusu açılmayan ajanın başarısız koşusu olarak görünür ve
  bulgularda belirtilir.
- **Paketler.** Paylaşılan `.venv`'de bir paketi hangi ajanın kurduğu ayırt edilemez; değişiklik görevin iki koşusuna
  da not edilir ve ardından geri alınır.
- **Sağlayıcı.** NVIDIA'nın ücretsiz uç noktası yoğun saatlerde yavaşlayabilir ya da hız sınırı koyabilir. Değişen
  anahtarlar ve başlama sırası bunu iki ajana dağıtır; rapor sağlayıcı hatalarını ve ilk token sürelerini ajan başına
  gösterir.

## Yerel model ve beş ajan (10 Aralık 2026)

Aynı kurallar, yerel bir modelde ve beş ajanla koşmak için şu eklerle geçerlidir:

- **Ajanlar:** AI IQ 300, Cline CLI, OpenCode (masaüstü uygulamasıyla gelen CLI), Roo Code CLI ve Continue CLI (`cn`).
  Hepsi kendi varsayılanlarıyla ve her eylemi onaylayan kendi anahtarıyla koşar: Cline `--auto-approve`, OpenCode
  `--auto`, Roo `-p` (etkileşimsiz mod her eylemi onaylar), Continue `--auto`. Her ajanın ayarları, oturumları ve
  önbelleği koşu başına geçici bir ev klasöründedir; kullanıcının kendi ayarları okunmaz ve yazılmaz.
- **Sırayla.** Model yerel olduğunda (`--sequential auto`) ajanlar bir görevi aynı anda değil sırayla alır: tek
  makinedeki yerel model aynı anda tek istek işler; birlikte koşmak her ajanı ötekileri bekletirdi. Görevi ilk alan ajan
  her görevde bir sonrakine geçer. `.venv` paketleri her ajandan sonra eski hâline getirilir.
- **Aynı bağlam penceresi.** `--ollama-ctx N`, Ollama modelinin sabit `num_ctx`'li bir kopyasını oluşturur
  (`agb-<model>-<N>k`; model dosyalarını paylaşır, indirme yok) ve beş ajanın hepsi bu kopyayı kullanır. OpenAI
  protokolüyle bağlanan ajanlar `num_ctx` gönderemez; kopya olmadan Ollama onlara kendi varsayılan penceresini verirdi.
  Ajanlara pencere boyutu da kendi ayarlarında söylenir. AI IQ 300'ün RAM koruması benchmark'ta kapalıdır: bellek
  sıkışınca pencereyi küçültürdü ve öteki ajanlarda böyle bir koruma yoktur.
- **Anahtar yok.** Yerel modelde API anahtarı gerekmez; proxy yine her isteği ölçer.
- **Süre sınırı.** Yalnız CPU'da çalışan bir modelde `--timeout-scale` bütün ajanlar için aynı uzatmayı verir.
- **Roo Code CLI'ın Windows kurulumu.** Resmi derleme yalnız macOS ve Linux içindir. CLI JavaScript ve wasm'dır;
  Linux derlemesi Windows'un Node'unda Windows ripgrep'i ve bir başlatıcıyla çalışır. CLI'da OpenAI uyumlu bir sunucunun
  adresi için seçenek olmadığından `lib/index.js`'e tek satır eklenir: sağlayıcı ayarları `ROO_PROVIDER_SETTINGS`'ten
  okunur. Programın başka hiçbir yeri değişmez (`setup_agents.py`).
- **Görev setleri** (`--suite`): `default` (12 görev), `simple` (8 kısa günlük iş: `s_*`), `web` (5 web görevi:
  `w_*`), `full` (`default` + `web`). Web görevlerinin cevapları puanlama sırasında canlı kaynakla karşılaştırılır
  (PyPI, peps.python.org, GitHub API). Bir ajanın web aracı kullanıp kullanmadığı raporda görünür, puanlanmaz.

## Dosyalar

| Yol | İçerik |
|---|---|
| `bench_tasks.py` | Görevler: iki dilde istemler, seviyeler; `SUITE` = varsayılan olarak koşan 12 görev; `SUITES` = adlı görev setleri |
| `more_agents.py` | OpenCode, Roo Code ve Continue ajanları |
| `setup_agents.py` | Ajanları denetler, eksik olanları kurar |
| `tasks/level-N/<görev>/seed/` | Her görevin başlangıç klasörü |
| `fixtures/hidden/`, `fixtures/solutions/` | Gizli testler ve referans çözümler |
| `validators/` | Kontroller, seviye başına bir modül |
| `bench_proxy.py` | Ölçüm proxy'si; her koşunun anahtarını isteklerine koyar |
| `preflight.py` | Görev koşmadan anahtarları, modelleri, proxy'yi ve iki ajanı denetler |
| `benchmark_runner.py` | İki ajanı paralel koşturur; `runs/<id>/results/<ajan>/<model>/<dil>/<görev>__r<tekrar>.json` ve `runs/<id>/run.json` yazar |
| `score.py` | Puanlama kuralları (`LEADERBOARD.md` de yazar) |
| `build_report.py` | Grafiklerle `runs/<id>/report/report.html`, `REPORT.md` ve Türkçelerini yazar; `runs/INDEX.tr.md` listesini yeniler |
