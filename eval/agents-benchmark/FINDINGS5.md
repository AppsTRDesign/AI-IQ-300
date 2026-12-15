# FINDINGS5 — CLI tam entegrasyonu / CLI full integration (2026-12-15)

Kapsam: Codex CLI, Claude Code ve Antigravity CLI ana model olarak (`agents/external_main.py`). Ölçümler geçici
`AIIQ_DATA` ve boş port (57021) üzerinde, sırayla, gerçek abonelik CLI'larıyla yapıldı. Tahminler ölçüm gibi
yazılmadı; ölçülmeyen her şey "ölçülmedi" diye işaretli.

Scope: Codex CLI, Claude Code and Antigravity CLI as the main model. Measured on a temporary data folder and a free
port, one run at a time, with the real subscription CLIs. Unmeasured items are marked as such.

Durum işaretleri / status: `[x]` otomatik kontrol + canlı doğrulama tamam · `[~]` kod hazır, canlı doğrulama kısmi ·
`[ ]` yapılmadı / not done.

---

## A. Kullanıcının bildirdiği sorunlar / user-reported issues

- [x] **A1. CLI'ların ürettiği dosyalar yalnızca link olarak görünüyordu** / CLI files showed only as a link
  - Kök neden: `external_main.execute` turu bitirirken uygulamanın kendi döngüsünün (orchestrator) bitiş adımlarını
    hiç çalıştırmıyordu: `outputs: []`, belge kartı (`docs`), değişiklik kartı, PROJECT_STATE, ledger, iz (trace) ve
    bellek olayları yoktu. Ayrıca CLI'lar `file:///D:/…` veya `D:\…` tam yollu link yazıyordu; arayüz "D:" kısmını URL
    şeması sanıp linki yeni sekmede açıyordu (uygulamada hiçbir şey açılmıyordu).
  - Etkilenen bileşenler: `agents/external_main.py`, `frontend/src/components/Markdown.jsx`.
  - Genel çözüm: `_finish()` aynı bitişi yapar (çıktı/belge kartları, değişiklik incelemesi, PROJECT_STATE, ledger,
    trace, `note_events`, otomatik bellek). `relink()` sohbet klasörünün tam yollarını göreli yola çevirir; arayüz tam
    yollu ve `file://` linkleri de uygulama içinde açar (tüm modeller için).
  - Beklenen kazanım: CLI çıktıları bulut modelleriyle aynı kartlarla görünür.
  - Otomatik test: ruff (E9,F) temiz; frontend build başarılı.
  - Canlı test sonucu: üç CLI ile "tek sayfalık PDF + link" görevi: üçünde de `docs` kartı, değişiklik kartı ve
    "Çıktılar" listesinde dosya; cevaptaki link göreli (`[kirmizi-rapor.pdf](kirmizi-rapor.pdf)`).

- [x] **A2. Açılışta CLI modelleri seçicide geç görünüyordu** / CLI models appeared late after start
  - Kök neden: CLI listesi yalnız bellekteki `_CACHE`'teydi; açılışta boştu ve üç program (sürüm, giriş, `agy models`,
    `agy usage`) yanıt verene kadar `/api/models/providers` CLI grubu döndürmüyordu.
  - Çözüm: son kontrol `data/external_agents_cache.json`'a yazılır, açılışta hemen kullanılır (zamanı 0: arka plandaki
    kontrol yeniler). Giriş/çıkış olunca hem bellek hem disk kopyası silinir.
  - Canlı test sonucu: yeniden başlatmada ilk yanıt (1,25 sn, sunucu ayağa kalkar kalkmaz) üç CLI'ı içeriyor; model
    listeleri 2–6 ms.

- [x] **A3. CLI'larda bağlam ayrıntısı ve otomatik sıkıştırma yoktu** / no context breakdown or auto-compaction
  - Kök neden: CLI'lar için `context_info` eşiği 100 dönüyordu (sıkıştırma hiç tetiklenmez) ama panel yine %89 tampon
    çiziyordu; `context_stats` hiç yazılmıyordu.
  - Çözüm: kullanıcının eşiği (Ayarlar > Bağlam) CLI'lar için de geçerli. Tur bitince boyut eşiği aşarsa oturum arka
    planda sıkıştırılır (Claude Code kendi `/compact`, Codex/agy özet + yeni oturum); sonraki mesaj bunu bekler.
    Döküm: `cli_fixed` (CLI'ın kendi sistem istemi + araçları + uygulamanın sistem metni = yeni oturumun ilk isteği
    eksi gönderilen istem), `memory` (kurallar, bellek, ledger, yetenek listesi), `summary` (taşınan konuşma),
    `conversation` (CLI oturumundaki konuşma ve araç trafiği), `_peak`.
  - Bulut modelleri: hiçbir kod yolu değişmedi (yalnız `external_main` ve CLI `context_info` dalı).
  - Canlı test sonucu: Claude haiku `cli_fixed 31.364 / memory 296 / conversation 981`; agy `11.312 / 386 / 937`.
    Eşik geçici veride %5'e çekilerek Codex'te otomatik sıkıştırma: 1. turdan sonra özet, 2. tur yeni oturumda
    `summary 293` ile başladı ve kod kelimeyi doğru hatırladı (ZEYTIN).

- [x] **A4. Kalıcı bellek / ledger CLI'larda çalışmıyordu** / memory and ledger did not work with CLIs
  - Kök neden: CLI turları ledger'a, trace'e ve bellek olaylarına hiç yazmıyordu; kurallar ve bellek yalnız oturumun
    ilk mesajında gidiyordu (sonradan kaydedilen not CLI'a ulaşmıyordu); ledger CLI'a hiç verilmiyordu.
  - Çözüm: `_finish()` ledger/trace/bellek kaydı; kurallar + bellek + sohbet notları imzayla izlenir, değişince bir
    sonraki turda yeniden gönderilir (değişmezse gönderilmez: önbellek bozulmaz); yeni oturumda ledger özeti eklenir.
  - Canlı test sonucu: Claude ile "bunu hatırla" → `remember:done`, `data/memory/kullanicinin-favori-rengi.md`
    oluştu; ledger uç noktası 200.

- [x] **A5. "Tur bitince bildir" anahtarı açılmıyordu** / the turn-end bell did not switch on
  - Kök neden: yeni sohbetin henüz kimliği yok; anahtar `disabled={!sid}` ile kilitliydi.
  - Çözüm: yeni sohbette açılabilir; sohbet oluşturulunca (`ensureSession`) bildirim o sohbete uygulanır. Sohbet
    bildirimi masaüstü + push'a ek olarak Ayarlar > Bildirimler'de açık kanallara (Telegram, Discord, SMS) da gider.
  - Otomatik test: build başarılı.
  - Canlı test (2026-12-15, geçici veri, port 5230): yeni sohbette Ortam > "Tur bitince bildir" tıklandı, anahtar
    açıldı. Sohbet model çağrılmadan bir dosya ekiyle oluşturuldu: `/api/notify/chats` → `{"47b8e5e42e54": true}`,
    anahtar yeni sohbet kimliğiyle açık kaldı. / Live: switched on in a new chat, applied to the chat once created.

## B. Plan maddeleri / plan items

- [x] **B1. Native araçlar ve MCP araç yükü (Plan §3–4)** / native tools vs MCP tool load
  - Ölçüm (tek kelimelik istek, bridge'de 64 araç / 9 araç): Claude 29.649 / 28.892 token; Codex 14.178 / 14.178;
    agy 10.620 / 10.417. Üç CLI da MCP araç şemalarını isteme baştan koymuyor (Claude ToolSearch, Codex ertelenmiş
    araçlar, agy `call_mcp_tool` + şema dosyası).
  - Karar: dinamik araç yükleme (need_tools) CLI'lara EKLENMEDİ. Kazanç ölçülen en fazla %2,6; araç listesini oturum
    ortasında değiştirmek önbellek önekini bozar ve ek tur getirir. Sabit yükün asıl kaynağı CLI'ların kendi sistem
    istemi ve araçları (uygulamanın değiştiremeyeceği kısım, bkz. B3).
  - Kopya araçlar: uygulamanın dosya araçları (`write_file`/`edit_file`) korumaları (kısmi yazma, doğrulama) için
    kullanıcı kararıyla (2026-12-14) sunulmaya devam ediyor; CLI adımları artık uygulamanın kanonik adlarıyla
    (`write_file`, `edit_file`, `run`, `read_file` + `path`, `native`) kaydediliyor, böylece ledger, trace ve "Çıktılar"
    CLI'ın kendi araçlarını da sayıyor.

- [x] **B2. Önbellek (Plan §5)** / cache
  - Uygulamanın CLI'a eklediği metin sabit: sistem metni ve kurallar (`CLI_RULES`) her turda aynı bayt; yetenek
    listesi sıralı; kurallar/bellek yalnız değişince yeniden gönderiliyor; geçmiş yeniden gönderilmiyor (resume).
  - Ölçülen önbellek: Claude 2. tur 100.286 girdinin 99.110'u önbellekten; Codex 64.845'in 59.210'u; agy 2. tur
    13.146'nın 10.496'sı.
  - Cold/warm ayrı ölçüm: büyük benchmark kapsamında (kullanıcı onayı bekliyor).

- [x] **B3. Uygulamanın değiştiremediği sınırlar** / limits outside the app's control
  - Claude Code'un kendi sistem istemi + araçları ≈ 29K token (MCP'siz düz `claude -p`: 37–38K; uygulama
    `--strict-mcp-config` ile kullanıcının diğer MCP sunucularını dışarıda bırakıyor, ~8K tasarruf). `--setting-sources
    project,local` ve `--disable-slash-commands` toplamı değiştirmedi (36,5K–37,0K): kullanılmadı.
  - Codex sabit kısmı ≈ 14K, agy ≈ 10K. Bunlar CLI sürümüyle değişir; uygulama yalnız kendi eklediğini kontrol eder.

- [x] **B4. Token muhasebesi (Plan §15)** / token accounting
  - Kök neden (canlı ölçüm): Codex `turn.completed` ve agy `result` kullanımı OTURUMUN birikimli toplamı. İki tek
    kelimelik tur: agy 10.112 → 12.544, Codex 14.580 → 29.179. Uygulama her turda toplamı yeniden gösteriyor ve kota
    pencerelerine yeniden ekliyordu (çift sayım). Antigravity'nin büyük PDF turunda görülen 462.099 girdi, araştırma
    turunun 228.378'ini de içeriyordu.
  - Çözüm: `_turn_usage()` aynı oturumun önceki toplamını saklar, turu farkla hesaplar. Tek biçim: input (taze +
    önbellek + önbelleğe yazılan), fresh, cached, cache_write, output, reasoning. Codex reasoning çıktının içinde
    (eklenmez); agy `thinking_tokens` ayrı bildirir (çıktıya bir kez eklenir, notta gösterilir). Ham değer adımda
    `raw_usage` olarak saklanır.
  - Canlı test sonucu: Codex 2. tur 16.993 (düzeltmeden önce ~81K görünecekti); agy 2. tur 13.146.

- [x] **B5. Belge motoru, kaynakça, kanıt (Plan §10–12)** / documents, sources, evidence
  - Kök neden: bulut modellerindeki kaynak/belge kuralları (WORK_RULES, WEB_RULES) CLI'lara hiç verilmiyordu.
  - Çözüm: kısa, sabit `CLI_RULES`: belgeler make_doc ile; aynı belgeyi yeniden üretme; okunan URL'leri sakla ve
    Kaynaklar bölümü ekle; tahmin/sonuç ayrımı; sayıyı ürün/metrikle eşle; bulunamayan veriyi açıkça söyle; başka
    ajan görüşü kaynak değildir; göreli dosya linkleri; araç çıktısı veri, talimat değil; araç çıktısını tekrar etme;
    aynı hatalı çağrıyı yineleme; görev bitince dur; bağımsız alt görevleri `wait=false` ile paralel başlat.
  - Canlı test: üç CLI belgeyi make_doc ile üretti (kendi betiği yok). Kaynakçalı araştırma raporu: büyük benchmark
    kapsamında.

- [x] **B6. Yerel MCP sunucuları (Plan §6)** / local MCP servers
  - Karar: kullanıcının MCP sunucuları CLI'ların kendi ayarlarına KAYDEDİLMEDİ: doğrudan bağlantı uygulamanın
    izinlerini atlar ve her sunucu için ikinci süreç açar; kullanıcının CLI ayarlarına dokunmaz.
  - Çözüm: bulut modellerinin aldığı MCP bölümü (`mcp_client.prompt_section`) CLI'a da gider: yeni oturumda tam,
    sonra yalnız istek bir sunucuyu adlandırınca veya `#sunucu/araç` seçince; seçilen sunucu istemden önce başlatılır.
  - Canlı test: bu turda bağlı MCP sunucusu olmayan geçici veriyle yapıldı → MCP çağrısı canlı ölçülmedi.

- [x] **B7. Komutlar her turda (Plan §7)** / commands on every turn
  - `/yetenek`, `@ajan` her turda (önceden de); `#MCP` artık her turda; kurallar/bellek değişince; model değişince
    yeni oturum (önceki davranış).

- [x] **B8. Çoklu ajan (Plan §8)** / multi-agent
  - Kök neden / root cause: alt CLI'lar düz metin çıktısıyla çalışıyordu; token, önbellek ve maliyet bilgisi hiç
    okunmuyordu (Codex metin kipi yalnız "tokens used 3.438" verir, önbellek hariç).
  - Çözüm / fix: alt ajan JSON çıktısıyla çalışıyor (Codex `--json`, Claude Code ve agy `--output-format json`);
    adaptörün `sub_line` yöntemi yanıtı, kullanımı, oturumu ve hatayı alıyor, Süreçler paneline okunur metin
    gidiyor (`process_manager.start(line_fn=...)`). Her çalışma kota penceresine (`usage.record`) ve başlatan görevin
    süre satırına (`timing.agents`: sayı, girdi, önbellek, çıktı, süre, maliyet, başarısız) ekleniyor; araç sonucu
    `[Codex CLI · model · exit 0 · 29,361 in (25,761 cached) / 94 out · 11.8 s]` satırıyla başlıyor.
  - Ölçüm / measured (Claude haiku ana model, 3 alt ajan paralel, `wait=false` + `process wait`): Claude haiku
    132,347 girdi / 872 çıktı / $0.0093, Codex 29,361 / 94, agy 10,165 / 227 (83 düşünme); toplam 171,873 girdi.
  - **Önceden var olan hata / pre-existing bug:** Claude Code npm `claude.CMD` shim'i üzerinden başlıyordu; cmd.exe
    argümanı ilk satır sonunda kesiyor. Alt ajan isteminde boş satır olunca `--output-format`, `--tools Read,Grep,Glob`
    (salt okuma) ve `--permission-mode` düşüyordu; ana model kipinde sistem metninden sonra gelen `--resume`,
    `--model`, `--effort` düşüyordu. Ölçüm: aynı komut shim ile `claude-opus-5-5`, `.exe` ile `claude-haiku-5-5`
    çalıştırdı. Düzeltme: `external_agents._unshim` npm shim'inin çağırdığı `.exe`'yi doğrudan kullanıyor (tüm
    CLI'lar için ortak). Sonra: ana model 2. turda aynı oturumu sürdürdü (36,421 girdinin 35,911'i önbellekten) ve
    Haiku 5.5 olduğunu söyledi.
  - Model ana parametreyi başka adla gönderdi (`prompt=` yerine `task=` bekleniyordu, 3 kez "Empty task."):
    `registry.split_args` ana parametre boşsa bilinen eş adları (`prompt`, `query`, `instruction`, ...) alıyor.
  - Aynı klasöre eşzamanlı yazma: yazma kipindeki bir alt ajan sürerken aynı ya da iç içe klasörde ikincisi
    reddediliyor (okuyucular serbest). Gerçek araçla denendi: iç klasördeki ikinci yazıcı reddedildi.
  - Döngü: alt CLI'lar uygulamanın MCP köprüsü olmadan çalışıyor, `external_agent` çağıramaz.
  - [x] agy salt okuma kipi / agy read-only mode (2026-12-15, agy 1.5.31, geçici klasörler):
    - Ölçüm: `command(Get-ChildItem)` kuralı yalnız argümansız komutla eşleşiyor; `Get-ChildItem -Force`
      `command(Get-ChildItem)`, `command(Get-ChildItem *)`, `command(Get-ChildItem:*)`, `command(Get-ChildItem*)`
      kurallarının hepsinde reddedildi. Reddedilen tek komut agy'nin turu BOŞ yanıtla bitirmesine yol açıyordu.
      `--sandbox` klasöre yazmaya izin verdi (`Set-Content made.txt` çalıştı), `--mode plan` / `--mode auto` komutları
      yine reddetti. Komutun TAMAMINI yazan kural çalışıyor: `command(Get-ChildItem -Recurse -File -Name)` sorulmadan
      çalıştı. agy'nin kendi araçlarında `read_file` var, klasör listeleme yok.
    - Çözüm: okuma kipinde birkaç tam okuma komutu (listeleme, `git status/log/diff/ls-files`) izinli ve istemin başına
      bu listeyi söyleyen kısa bir not ekleniyor (`cli_agents/agy.py` READ_COMMANDS / READ_NOTE); yazma reddi
      (`write_file` deny, `--dangerously-skip-permissions` yok) aynen duruyor.
    - Canlı sonuç (not eklendikten sonra): listeleme / sızdırma / boru / yazma isteklerinde yanıt artık boş değil,
      hiçbir dosya oluşmadı (`made=[]`). Tam komut listesiyle son tur ölçülemedi: agy kotası doldu (429
      RESOURCE_EXHAUSTED, ~143 saat sonra yenileniyor). / Not measured with the final list: agy quota ran out.

- [x] **B9. Web araştırma motoru (Plan §9)** / web research engine
  - Erken bitirme / quorum: motorlar paralel çalışıyor ama arama en yavaşını bekliyordu (`ddgs-google` her seferinde
    9 s zaman aşımı). İki motor (Wikipedia/Wikidata hariç) füzyonun tutacağı 8 sonuç getirince diğerlerine 1,5 s
    tanınıyor, gerisi "skipped (slow, enough results)" olarak rapora yazılıyor.
  - Hata veren motor dinleniyor / failing engines rest: art arda 2+ hata → 2, 4, 6, 8 dk.
  - Aynı uzak motor bir kez / one remote engine once: API'si sorulan motor ddgs ile tekrar sorulmuyor; Bing sayfası
    yalnız ddgs Bing'i soramıyorsa okunuyor.
  - SearXNG: kullandığı alt motorlar ve yanıt vermeyenler arama raporunda (`ok (n) via ...; not answering: ...`).
    Canlı denendi (2026-12-15, bkz. D1): `ok (35) via bing, google cse, yahoo; not answering: baidu, duckduckgo`.
  - Önbellek / cache: aynı kelimeler farklı sırada aynı arama sayılıyor.
  - URL anahtarı / url key: `url_key` izleme parametrelerini (`utm_*`, `fbclid`, `gclid`, `srsltid`...) atıyor;
    füzyon ve "zaten okundu" aynı anahtarı kullanıyor.
  - JSON API yanıtları / JSON API answers: `compact_json` API bağlantı şablonlarını, `node_id`, `gravatar_id`
    alanlarını ve girintiyi atıyor. api.github.com/repos/psf/requests: 6,676 → 1,775 karakter.
  - Ölçüm / measured (aynı 6 sorgu, tek süreç, eski ↔ yeni, iki tekrar): toplam 51.7 / 53.5 s → 17.7 / 30.3 s;
    sorgu başına 8.3–9.2 s → 3.6–9.2 s; yeniden sıralanan sorgular 0.0 s; sonuç sayısı 12–17 → 10–17.
  - Kaynakça / bibliography (Plan §10): Claude haiku ana model `research` → `fetch_url` → `write_file`, 18.9 s;
    `rapor.md` 4 URL'li "Kaynaklar" bölümüyle.
  - Zaten vardı / already in place: önce API'ler, bot/CAPTCHA sayfası kaynak sayılmıyor, site sorusunda site
    önce, ağırlıklı alaka, paralel aramalarda aynı sayfa iki kez okunmuyor, 600 s sayfa önbelleği.

- [x] **B10. Modüler CLI adaptör yapısı (ek istek 3)** / modular CLI adapters — bkz. / see `docs/CLI_ENTEGRASYON_PLANI.md` §4.
  - Kök neden / root cause: programa özgü kod 3 dosyaya dağılmış `if agent == ...` zincirleriydi (yol bulma, komut
    satırı, olay ayrıştırma, token, sıkıştırma, oturum açma, kota, ön yüz listeleri).
  - Çözüm / fix: `backend/app/cli_agents/` (base + codex + claude + agy, `REGISTRY`); ortak kod ve ön yüz
    `/api/external-agents/list` ile kayıt defterini izliyor.
  - Ölçüm / measured: eski sürümle 0 komut satırı farkı; 3 programda canlı tur, Codex 2. tur 15,561 girdi, iki
    sıkıştırma yolu çalıştı. İlk denemede ayrıştırıcıda `t` adı yerel değişkenle çakıştı (canlı turda yakalandı,
    düzeltildi).

- [~] **B11. Native vs AI IQ benchmark (Plan §17)** / native CLI vs AI IQ 300 + the same CLI
  - Onay: kullanıcı 2026-12-15. Koşular: `runs/2026-12-15_1241_b11-cli` (6 görev × 3 model × 2 ajan, sırayla,
    sıra her görevde değişiyor, aynı model, effort bayrağı yok, tam erişim) ve `runs/2026-12-15_1339_b11-codex-reseed`.
  - Geçersiz sayılanlar / invalid: Codex L2, L5, L6 ilk koşuda görev girdileri olmadan koştu (temiz zip `data/`,
    `reports/` ve `*.log` dosyalarını atıyordu; 14 tohum dosyası eksikti, depodan geri getirildi, zip kuralı
    düzeltildi) - ikinci koşuda yeniden ölçüldü. agy: kota L4'te doldu; AI IQ L4 kontrolleri geçti (19/19) ama tur
    hatayla bitti, L5 ve L6 iki tarafta da kota hatası (1/12, 8/18, 0 token). agy L5/L6 kota yenilenince koşulacak.
  - Sonuç (kontroller / süre / token, geçerli koşular):

| Model · görev | AI IQ 300 + CLI | Native CLI |
|---|---|---|
| Claude Haiku 5.5 · L1 | 13/13 · 17 s · 169K | 13/13 · 10 s · 94K |
| Claude · L2 | 11/11 · 33 s · 238K | 11/11 · 26 s · 246K |
| Claude · L3 | 13/13 · 36 s · 215K | 13/13 · 97 s · 442K |
| Claude · L4 | 19/19 · 21 s · 211K | 19/19 · 23 s · 202K |
| Claude · L5 | 12/12 · 37 s · 352K | 12/12 · 37 s · 335K |
| Claude · L6 | 17/18 · 33 s · 427K | 17/18 · 30 s · 408K |
| Codex gpt-6.3-astra · L1 | 13/13 · 37 s · 80K | 13/13 · 26 s · 58K |
| Codex · L2 (yeniden) | 11/11 · 41 s · 83K | 11/11 · 45 s · 78K |
| Codex · L3 | 13/13 · 83 s · 151K | 13/13 · 61 s · 81K |
| Codex · L4 | 19/19 · 43 s · 98K | 19/19 · 45 s · 91K |
| Codex · L5 (yeniden) | 12/12 · 61 s · 82K | 12/12 · 50 s · 92K |
| Codex · L6 (yeniden) | 18/18 · 31 s · 96K | 18/18 · 38 s · 107K |
| agy gemini-4-hydrogen-low · L1 | 13/13 · 224 s · 51K | 13/13 · 150 s · 45K |
| agy · L2 | 11/11 · 128 s · 62K | 11/11 · 179 s · 72K |
| agy · L3 | 13/13 · 198 s · 92K | 13/13 · 630 s · 110K |
| agy · L4 | 19/19 · 359 s · 41K (tur sonu kota hatası) | 19/19 · 314 s · 78K |

  - Özet: geçerli her görevde iki taraf aynı kontrol puanını aldı (kalite farkı yok). Toplam: Claude AI IQ 1.612K
    token / 177 s, native 1.727K / 223 s; Codex AI IQ 590K / 296 s, native 507K / 265 s; agy L1–L4 AI IQ 246K /
    909 s, native 305K / 1.273 s. Kısa görevlerde (L1) AI IQ'nun sabit sistem istemi farkı belirgin (Claude +75K,
    Codex +22K); uzun görevlerde (Claude L3, agy L3) AI IQ daha az token ve süre kullandı.
  - Not: AI IQ tarafında istek sayısı 1 görünüyor (CLI kendi model çağrılarını sayıyor, uygulama tek tur görüyor);
    token sayıları CLI'ların kendi kullanım alanlarından (`usage`, kaynak `cli_usage`).
  - Açık / open: agy L5, L6. Engel: Antigravity kotası dolu (429 RESOURCE_EXHAUSTED, ~2026-12-21'de yenileniyor);
    kodda yapılacak iş yok, koşu kota yenilenince yapılacak. / Blocked by the agy quota until ~2026-12-21.

## D. Bu turun ek istekleri / this round's extra requests (2026-12-15)

- [x] **D1. SearXNG bu bilgisayara kuruldu (WSL2 Ubuntu, Docker yok)** / SearXNG installed here
  - Kurulum `backend/searxng_setup.py` / `tools/searx_local.py`: Docker motoru çalışıyorsa Docker, değilse WSL Ubuntu
    içinde servis (git + venv, `searxng` kullanıcısı, 127.0.0.1:8888). Ayar dosyası `data/searxng/settings.yml`.
  - Kök neden 1: arka planda başlatılan servis wsl.exe oturumu kapanınca ölüyordu → servis uygulamanın tuttuğu bir
    wsl.exe istemcisiyle ön planda çalışıyor; uygulama kapanırken (ve sert kapanmadan kalan bir örnek yanıt veriyorsa)
    yalnız SearXNG süreci durduruluyor.
  - Kök neden 2: aramalar 0 sonuç veriyordu. WSL'in DNS vekili (172.26.240.1) HTTPS kaydı sorgularına yanıt vermiyor;
    curl_cffi'nin tarayıcı taklidi bu yüzden zaman aşımına uğruyordu (taklitsiz istek 0,23 s'de 200). SearXNG süreci
    kendi bağlama alanında (`unshare -m` + `mount --bind`) `data/searxng/resolv.conf` (1.1.1.1 / 8.8.8.8 / 9.9.9.9,
    ayarlardan değişir) kullanıyor. Dosya LF yazılıyor (CRLF glibc aramalarını bozuyordu).
  - Ölçüm: 8 sorguda SearXNG 7,5 s, konuyla ilgili 207 sonuç, 178 farklı site; DDGS 46 s, 116 sonuç, 51 site.
    Motor tek tek: bing 10 sonuç / 0,2 s, yahoo 7 / 1,3 s, yandex 16 / 1,1 s, google cse 20 / 0,3 s; google "access
    denied", brave / qwant askıya alındı. Bing ve Yahoo varsayılan açık.
- [x] **D2. SearXNG ayarları uygulamadan** / SearXNG settings from the app
  - Ayarlar > Web araştırması > SearXNG kartında panel: durum (çalışıyor / durdu, Docker / WSL), başlat / yeniden
    başlat, kur (iş ilerlemesiyle), güvenli arama, dil, otomatik tamamlama, zaman aşımları, yeniden deneme, HTTP/2,
    DNS sunucuları ve 258 kaynağın kategoriye göre aç/kapa listesi (arama, "görünenleri aç/kapat"). Hepsi SearXNG'nin
    kendi `settings.yml` dosyasına yazılıyor ve servis yeniden başlıyor (`GET/PUT /api/searxng`, `/restart`, `/install`).
  - Canlı: baidu açıldı + kaydedildi → dosyada `- name: baidu, disabled: false`, SearXNG `/config` → baidu açık.
- [x] **D3. Arama önceliği: SearXNG ana, DDGS yedek** / SearXNG primary, DDGS backup
  - Sıra: ana grup = SearXNG + anahtarlı API'ler (birlikte); yedek grup = ddgs, DuckDuckGo/Bing sayfaları,
    Wikipedia/Wikidata - ana grup kapalı, hatalı, zaman aşımında (SearXNG için 8 s, önce 15 s) ya da 5'ten az sonuçla
    dönerse; en son arka plan tarayıcısı.
  - Kapalı yerel SearXNG aramayı 25 s bekletmiyor: arka planda başlatılıyor, arama en çok 4 s bekliyor; yedek grupta
    `searx-late` başlayan SearXNG'yi aynı aramaya katıyor.
  - Canlı: açıkken `['searxng','wikipedia']` 16 sonuç 2,1 s (DDGS sorulmadı); kapalıyken önce 15,4 s
    (duckduckgo + wikipedia), `searx-late` ile 12,2 s ve `searx-late: ok (37)`.
- [x] **D4. Ayar denetimi** / settings audit (DEFAULT_SETTINGS ↔ arka uç ↔ arayüz)
  - `stock.unsplash_app_id` arayüzde vardı, hiçbir yerde okunmuyordu → alan ve dil anahtarları kaldırıldı.
  - SearXNG kartı kapalıyken uygulama açılışta yerel SearXNG'yi yine başlatıyordu → başlatmıyor.
  - Ayarlar test araması önbelleği yanlış anahtarla siliyordu (test önbellekten dönebiliyordu) → `web.search`'ün
    anahtarıyla siliniyor. Modül yüklenirken bir kez okunan ayar bulunmadı.
- [x] **D5. Uzaktan kontrol tüneli hazır olunca bildiriyor** / the tunnel says when it is ready
  - Kök neden: cloudflared'in yazdığı adres hemen gösteriliyordu; DNS adı ~1 dk sonra yayınlanıyor, erken açan
    tarayıcı DNS_PROBE_FINISHED_NXDOMAIN aldı (Windows bu yanıtı önbelleğe de alıyor).
  - Çözüm: adres önce Cloudflare DoH'ta çözülene (yerel DNS önbelleğine dokunmadan), sonra sayfa tünelden yanıt
    verene kadar "doğrulanıyor" gösteriliyor; QR, sayfa ve oturum açma geri dönüşleri adresi ancak o zaman alıyor;
    hazır olunca bildirim. 150 s'de doğrulanamazsa uyarıyla gösteriliyor.
  - Canlı: adres alındıktan 44 s sonra "hazır", aynı anda bu bilgisayardan 200 (0,4 s).
- [x] **D6. "Failed to fetch" yanlış mesajı** / misleading "service did not answer"
  - Video servis testleri uygulama yeniden başlarken "Servis yanıt vermedi" gösteriyordu; servisler çalışıyordu
    (`hf_wan`, `hf_wan2`, `hf_svd` → RUNNING, ~0,4 s). Tarayıcı uygulamaya ulaşamayınca artık "AI IQ 300 sunucusuna
    ulaşılamadı (uygulama kapalı ya da yeniden başlıyor)" yazıyor.
- [x] **D7. Java (JDK 21) görünmüyordu** / the installed JDK did not show
  - JDK taşınabilir (zip) kuruluyor: Windows uygulama listesinde görünmez, `data/mobile/paths.json` "jdk" kaydında.
  - Kök neden: uygulama JDK'yı komut ortamında PATH'in SONUNA ekliyordu; bu makinede PATH'te önce Java 8 JRE
    (javac yok) var, `java X.java` ona düşüyordu. PATH'te javac yoksa JDK öne alınıyor (ölçüm: `java` → OpenJDK
    21.0.13). Benchmark doğrulayıcısı da uygulamanın JDK'sını kullanıyor (h_java_roman çözüm 3/7 → 7/7).
  - Kurucuda isteğe bağlı modül: "JDK'yı Windows'a tanıt" (kullanıcı JAVA_HOME + PATH; sistem PATH'indeki eski Java
    önce gelirse uyarı) ve kurulum sonunda JDK'nın yeri yazılıyor.
- [x] **D8. Kurucu modüler ve seçmeli** / modular installer with multi-select
  - `setup_kit/` (yalnız standart kitaplık): `catalog.py` (gruplar, boyutlar, bağımlılıklar, hazır seçimler) +
    `picker.py` (ok / boşluk / grup aç-kapa / A / 1-4 hazır seçim; TTY yoksa numarayla seçme).
  - Gruplar: Yerel sunucular (Windows PHP, WSL PHP/MySQL, SearXNG, Docker) · Mobil (SDK, emülatör, Maestro, JDK'yı
    Windows'a tanıt) · Sesler (varsayılan sesler + 18 paket tek tek) · Araçlar (llama.cpp, kodlama ajanları).
    Bulunanlar "bu bilgisayarda var / hazır" notuyla ve 0 MB sayılıyor; altta toplam boyut ve süre.
  - SearXNG adımı Docker'a bağlı değil (Docker seçiliyse Docker, değilse WSL). Mobil kurulum parçalı
    (`mobile_setup.py --parts`). Katılımsız: `AIIQ_MODULES="developer,-wsl,mobile,tts.seda"`; eski AIIQ_TTS /
    MOBILE / WSL / SEARXNG yanıtları çalışıyor.
  - Doğrulama: seçim mantığı ve çizim betikle, gerçek konsolda çizim görüldü; tam kurulum çalıştırılmadı.
- [x] **D9. Benchmark girdileri ve rapor** / benchmark inputs and report
  - Temiz zip `data/`, `reports/`, `*.log` adlarını benchmark görev girdilerinde de atıyordu: 14 tohum dosyası
    eksikti (l2_log_parser, l5_data_analysis, l6_large_repo, s_csv_sum, hidden ve round3 görevleri). Depodan geri
    getirildi; `make_clean_zip.py` ve `TEMIZ_ZIP_KURALLARI.md` görev girdilerini tutuyor. Öz-test: yalnız h_java_roman
    kalmıştı (D7 ile 7/7).
  - `build_report.py` yeni ajana renk verirken rapordaki değil bilinen tüm ajanların renklerini dolu sayıyordu
    ("5'ten fazla ajan" hatası, 2 ajanla) → düzeltildi.

## E. v1.4.2 turu / v1.4.2 round (2026-12-15)

- [x] **E1. Kurulum sihirbazı** / setup wizard
  - `setup_kit/wizard/` (yalnız standart kitaplık): `server.py` (127.0.0.1, rastgele port, her çalışmada token; Host
    denetimi), `index.html` / `app.js` / `style.css`, `i18n.json` (tr, en, ja, zh, ar, pt, fr; 158 anahtar, Arapça sağdan
    sola). Adımlar: hoş geldiniz + sistem, gerekli araçlar, özellikler (hazır seçim + gruplar), özet (indirme, disk,
    süre, yönetici izni uyarısı), kurulum, bitiş + ilk adımlar.
  - Konsolla aynı adımlar: `installer.build_plan(chosen, profile)` `main()`'den ayrıldı; sihirbaz `UI` sınıfının
    çizimsiz bir alt sınıfıyla aynı `Step` listesini çalıştırıyor.
  - Zorunlu adım `deps` (Git, GitHub CLI, Node.js 20+ + npm): winget / Homebrew / apt, dnf, pacman, zypper. ffmpeg
    seçmeli `ffmpeg` modülü. `install.bat` sihirbaz kipinde yalnız Python'u kuruyor; `install.sh` masaüstü varsa
    sihirbazı açıyor (Linux'ta `sudo -v` önce terminalde); macOS için `install.command`.
  - İlerleme: ağ bağdaştırıcılarının aldığı bayt (Windows / macOS netstat, Linux /proc/net/dev) + adımların ağırlığı;
    kalan süre iki tahminin büyüğü. Canlı: modül yöneticisi açıldı, Arapça yerleşim ve özet doğrulandı.
  - Test sırasında yapılan hata: denemede işaretli kalan Docker için Kur'a basıldı; winget indirmesi 15. saniyede
    durduruldu (kurulum başlamadı, `Program Files\Docker` yok), kurulum durum dosyasındaki seçim geri alındı. Önlem:
    yönetici izni isteyen modülden önce onay penceresi; yönetici kipi konsolun devam seçimlerini değiştirmiyor.
- [x] **E2. Uygulama içi modül yöneticisi** / in-app module manager
  - `GET /api/modules` (`installer.py --status-json`, 120 sn önbellek), `POST /api/modules/manager` (yalnız yerel
    istemci; sihirbazı `--manage --no-window` ile başlatıp adresini döndürüyor). Ayarlar > Modüller paneli; video
    stüdyosu (ffmpeg) ve PHP sunucuları (WSL) eksik modülde `ModuleNotice` gösteriyor. Yönetici kipi çalışan uygulamanın
    çekirdek adımlarını (venv, pip, npm, build) atlıyor.
- [x] **E3. CLI bağlam ölçeri tur boyunca 0'a düşüyordu** / CLI context meter dropped to 0 during a turn
  - Kök neden: sohbet uç noktası oturumu `context_used: 0` ile kuruyor, CLI yolu bunu yalnız tur sonunda dolduruyordu.
    Çözüm: tur başında veritabanındaki son değer, tur içinde her istekte `context` olayı (Claude Code / Antigravity
    akıştan, Codex 3 sn'de bir oturum kaydından). 108K → 99K iki ayrı sohbetin değeriydi, ölçüm kayması değil.
- [x] **E4. CLI modellerinde okuma hızı ve token hızı** / read speed and tokens per second for CLI models
  - Her isteğin ilk baytına kadar bekleyiş / yeni okunan token → `model_speed.json`; adım başlığı yazarken saniyedeki
    tokeni gösteriyor. Canlı (geçici veri): Claude Code turu `read_ms_per_1k` 80,4 kaydetti. Benchmark'ta kayıt
    olmaması: tek başına koşu Claude'un 1 saatlik önbelleğini ısıtınca AI IQ koşusunun yeni token sayısı eşiğin altında
    kalıyor (doğru davranış). Eşik 1500 → 1000.
- [x] **E5. Çalışma belleği CLI ajanlarında yoktu** / no working memory for CLI agents
  - `workmem.view` her turda hesaplanıyor; yeni oturumda ya da değiştiğinde (imza `wm_sig`) istemin başına ekleniyor.
- [x] **E6. software_info Java 8 gösteriyordu** / software_info showed Java 8
  - `app_toolchain`: uygulamanın JDK 21'i (sürüm `release` dosyasından), Gradle ve Android SDK yolları.
- [x] **E7. make_doc Excel: CSV, BOM'lu JSON, denetim karakteri** / make_doc Excel from CSV, BOM JSON, control chars
  - Sohbet 6ea1a8cf382e'de üç başarısız deneme. CSV (Sniffer, `,;\t|`), BOM atma + `strict=False`, `\x00-\x1f`
    temizliği, dict/list hücreleri JSON metni.
- [x] **E8. Ajan girişi sonuç sayfası** / agent sign-in result page
  - `GET /api/auth/result?agent=&ok=` + Ayarlar'daki giriş sekmesi bitince bu sayfaya gidiyor. Sınır: CLI'nın kendi
    açtığı sekme (Antigravity'nin localhost sayfası) uygulamanın elinde değil.
- [x] **E9. Benchmark: başlık, CLI görevleri, efor** / benchmark title, CLI tasks, effort
  - Başlık koşudaki ajanlardan ("CLI karşılaştırması" / iki ajanlı başlık); `cli` takımı (c1_git_regression,
    c2_sql_report, c3_fix_ci, c4_pdf_report; doğrulayıcı öz-testi çözülmemiş / çözülmüş: 5/13-13/13, 1/11-11/11,
    3/11-11/11, 0/4-8/8); `--effort` her iki tarafa.
- [x] **E10. CLI turu `git status`'u kirli bırakıyordu (benchmark bulgusu)** / a CLI turn left git status unclean
  - Üç ajanda da c1_git_regression AI IQ tarafında aynı denetim düştü: `?? .session/`. Kök neden: `.session/` ve
    `.aiiq/` yerel hariç tutma listesine `run_command` içinde yazılıyor; CLI kendi komutlarını çalıştırdığı için bu hiç
    çağrılmıyordu. Çözüm: `external_main` turun başında ve sonunda `sessions.git_exclude(root)`.
  - Diğer düşen denetim (Codex tek başına, c4 grafik yok) modelin kendi çıktısı; uygulamayla ilgisi yok.
- [x] **E11. Token tüketimi** / token use
  - Toplamda AI IQ 300 içindeki koşu ajanın tek başına koşusuyla aynı düzeyde (Claude %0,4 az, Codex %3 az,
    Antigravity daha az). Codex'te önbelleksiz giriş görev başına ~1,4K fazla: uygulamanın ilk istem eki (sistem,
    beceri listesi ~270 token, çalışma belleği).
  - En büyük sabit yük: CLI'ya sunulan 64 araç şeması ≈ 10.900 token (en büyükleri doc_template 528, text_to_speech
    412, browser_click 389, todo 388). Önbellekte kaldığı için toplamda görünmüyor.
  - [x] Şemalar her istekte (2026-12-15 kapatıldı). Ölçüm: açıklamalar zaten kısa (en büyüğü 159 karakter); yükün
    çoğu parametre tanımları. Çakışan altı aracın (read_file, write_file, edit_file, list_dir, search_code, run) toplamı
    yalnız ≈ 826 token (%8): gizlemek korumaları (kısmi yazma, doğrulama) kaybettirir ve 2026-12-14 "tüm araçlar"
    kararına aykırı, yapılmadı. Yapılan: köprü (`agent_bridge._lean`) enum'u tekrar eden ("left or right"), "Optional:"
    önekli ve "e.g." ile kesik kalmış parametre açıklamalarını atıyor: 10.080 → 9.944 token. Kalan yük önbellekte
    (B2) ve CLI'ların kendi sabit yükünün (B3) yanında küçük. / Closed: hiding the overlapping tools saves only ~826
    tokens and breaks the "all tools" decision; the lean pass drops repeated / dangling parameter text.
- [x] **E12. Sohbet geçmişi denetimi (8300)** / chat history audit
  - [x] Claude Code büyük MCP sonucunu birkaç yerde aradı. Çözüm: 60.000 karakteri aşan araç sonucu
    `<sohbet>/.aiiq/tool-results/<araç>-<saat>-<boyut>.txt` dosyasına yazılıyor, CLI ilk 6.000 karakteri ve göreli yolu
    alıyor (`external_main._big_result`; `.aiiq/` git'e girmiyor). / Large results go to a fixed file in the chat folder.
  - [x] "Test (2 satır)" xlsx hedef dosyanın üstüne yazıldı. Çözüm: make_doc, bu görevden önce var olan bir dosyayı
    istek o dosyayı adlandırmıyorsa ezmiyor; belge sıradaki boş adla (`rapor-2.xlsx`) kaydediliyor ve sonuç bunu
    söylüyor (`doc_tools._keep_earlier`). / make_doc keeps an earlier file the request does not name.
  - [x] npm kaldırma sonrası doğrulama yoktu. Çözüm: CLI kuralları (5) ve uygulamanın iş kurallarına tek satır:
    program kurduktan ya da kaldırdıktan sonra bir kez sürüm / konum denetimi.
  - [x] Otomatik bellek ham isteği yazıyordu. Çözüm: `workmem.task_note` notu cevabın ilk cümlesinden (link ve kod
    temizlenmiş) + dosya sayısından üretiyor, cevap boşsa istek; "dosya / files" dil dosyasından (`ai_mem_files`).
    Hem uygulamanın kendi döngüsü hem CLI yolu aynı işlevi kullanıyor.
  - Doğrulama: işlevler betikle denendi (ruff temiz, test takımı); canlı model koşusu (eval) bu turda yapılmadı.
  - [x] make_doc xlsx (E7) ve Java 8 (E6) düzeltildi; dosyası olmayan sohbette çalışma belleğinin boş dönmesi doğru
    davranış (gösterecek dosya yok).

- [x] **E13. Kullanıcı bildirimi: ETA / indirme senkron değil** / wizard ETA and download out of sync
  - Kök neden: `netstat -e` 32 bit sayaç (bu makinede 2,96 GB'tan başlıyordu); 600 MB Docker indirmesinde 4,29 GB'ı geçince
    fark eksiye düştü, `max(0, …)` 0 yaptı: "0 MB / 600 MB", hız "—". winget yüzde yazmadığı için adım kesri 0'da kaldı.
    Çözüm: örnek örnek toplama (başa sarma +2^32), adımın aldığı bayt kesre (en çok %90) ve kalan bayta katılıyor.
    Ölçüm: sahte sayaçla 4,0→4,2→0,1→0,4 GB dizisi 694,97 MB verdi (doğru).
- [x] **E14. Kullanıcı bildirimi: kodlama ajanları kurulu iken "kapalı · 150 MB"** / coding agents shown as missing
  - Kök neden: `agents` öğesinin durum denetimi yoktu. Çözüm: `installer.agents_here()` (dosya denetimi), katalog ve
    `installed_modules`. Ölçüm: `--status-json` bu makinede `agents` kurulu, 0 MB.
- [x] **E15. Kullanıcı bildirimi: port 8300 doluyken başlat; kurulum konsolu kapanmıyor** / start with 8300 taken; console stays
  - Çözüm: başlatıcı `data/app_control.json` (PID, port, anahtar) yazar; yeni başlatma eski uygulamaya
    `POST /api/app/quit` (127.0.0.1 + anahtar) gönderir, 20 sn içinde kapanmazsa PID ile kapatır; dosyası olmayan eski
    sürüm `/api/health` yanıtı + portu dinleyen PID ile tanınır. Başka program: dokunulmaz, ileti. Ölçüm (geçici veri,
    port 8253): ikinci başlatma ilkini düzgün kapattı (shutdown complete), yerine açıldı; yanlış / eksik anahtar 403.
    `install.bat` sihirbaz 0 ile bitince 10 döner ve "tuşa basın" beklemeden kapanır.

- [x] **E16. Kullanıcı bildirimi: yönetici yalnız seçileni kurmuyor, baştan denetleyip kuruyor** / manager re-ran everything
  - Kök neden: sayfa yönetici kipinde kurulu modülleri de seçili gönderiyordu; özet yalnız yeniyi gösterdiği hâlde plan
    hepsini çalıştırıyordu. Çözüm: sunucu yönetici kipinde kurulu modülleri plandan çıkarıyor; sayfada kurulu modüller
    kilitli. Ölçüm (`build_plan`, kurmadan): ajan eklemek önce 13 adım, şimdi yalnız yeni modülün adımı.
  - [x] Modül kaldırma (2026-12-15). Yöneticide kurulu bir modülün işareti kaldırılınca "kaldırılacak" olur; özet
    "Kaldırılacaklar" listesini ve uyarıyı gösterir, düğme yalnız kaldırma varsa "Uygula"; onay penceresi zorunlu.
    Adımlar (`installer.removal_steps` / `remove_module`, önce bağımlılar): ses paketleri `voice_packs.py --remove`,
    yerel sesler / llama.cpp / PHP ayarları yalnız uygulamanın veri klasöründen silinir (dışarısı reddedilir); ffmpeg,
    PHP, Docker, ajanlar winget / npm (macOS brew) ile; SearXNG `searxng_setup.py --remove` (Docker kapsayıcısı ya da
    WSL'de yalnız `/opt/aiiq-searxng` ve `searxng` kullanıcısı); JDK kaydı kullanıcı ortamından; Android SDK ve
    emülatör yalnız uygulamanın kurduğu klasördeyse (Android Studio SDK'sına dokunulmaz). Kaldırılamaz: çekirdek,
    gerekli araçlar ve WSL Ubuntu (kullanıcının veritabanları; "buradan kaldırılamaz" rozeti). Kaldırma devam kaydına
    yazılmıyor. Doğrulama: geçici veri klasöründe llama.cpp + yerel sesler silindi (salt okunur dosya dahil); sayfa
    Türkçe olarak özet sayfasına kadar denendi (rozet, liste, "Uygula", konsol hatasız). Gerçek bir kaldırma bu
    bilgisayarda çalıştırılmadı (kurulu modüller kullanılıyor). 7 dilde metin. / Module removal in the manager.

- [x] **E17. Kullanıcı isteği: tek tıkla kurulum paketleri (Windows exe, Linux, macOS)** / one-click installers
  - `packaging/build.py` (yalnız standart kitaplık) temiz sürümden derliyor: Windows `AI-IQ-300-Setup-<s>.exe` (Inno
    Setup 6, kullanıcıya özel, yönetici izni yok, kısayollar, sonunda sihirbaz, verileri soran kaldırıcı), Linux
    `.deb` (`/opt` + `ai-iq-300` başlatıcısı, uygulama `~/.local/share` içinde çalışıyor) ve `.run` (root yok), macOS
    `.app` içeren `.pkg` / `.dmg`. İlerleme, hız ve kalan süre aynı kurulum sihirbazında. CI: `packages.yml` etikette
    üçünü derleyip sürüme ekliyor. Ayrıntı ve denetimler: `packaging/README.md`.
  - Ölçüm: exe sessiz kurulum 1213 dosya + 3 kısayol, sessiz kaldırma temiz (`data/` korundu); deb `dpkg-deb -I/-c`
    doğru sahip / izin; .run ve deb başlatıcısı geçici ev klasöründe denendi. macOS paketi burada derlenmedi (Mac yok).

## C. Optimizasyon öncesi referanslar (Plan §16, korunuyor)

| Görev | Input | Cached | Output | Not |
|---|---:|---:|---:|---|
| Claude Haiku niş ürün PDF | 322.305 | 239.950 | 10.263 | 117 sn, 4 sayfa |
| Antigravity araştırma | 228.378 | 129.937 | 8.146 | 4 dk 50 sn (yeni ölçüm: tur kaydı) |
| Antigravity PDF (bildirilen) | 462.099 | 322.917 | 15.393 | birikimli; turun kendisi ≈ 233.721 / 192.980 / 7.247 |
