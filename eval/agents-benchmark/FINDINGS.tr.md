# Bulgular — benchmark 2. koşu (2026-12-10) + model ailesi araştırması

[English](FINDINGS.md) · **Türkçe**

Her madde: `[ ] N. Sorun: çözüm yöntemi`. Onarılan maddeler işaretli (`[x]`), üstü çizili ve bir **Yapıldı**
satırı taşıyor (2026-12-10, testler `tests/test_findings_20261210.py` içinde). Artık her madde onarıldı (ilk geçişte
açık kalanlar ikinci geçişte bitti). Onarımlardan sonraki canlı koşular: 3. koşu (E bölümü, bulguları 31-35 onarıldı)
ve onlardan sonra 4. koşu: 550B'de AI IQ 300 97,1, Cline 87,9; 120B'de 99,8'e 91,4; iki modelde de 12 görevin 11'i
kazanıldı ([runs/INDEX.tr.md](runs/INDEX.tr.md)). Bu dosya İngilizce sürümün çevirisidir.

2. koşu özeti (AI IQ 300 ile Cline, 12 görev, ilk denemeler):

| | AI IQ 300 | Cline |
|---|---|---|
| Nemotron 3 Ultra 550B — puan / tam biten / token / süre | 96,2 / 12'de 12 / 1,71M / 16,6 dk | 87,6 / 12'de 11 / 7,34M / 40,0 dk |
| Nemotron 3.5 Super 120B — puan / tam biten / token / süre | 88,8 / 12'de 9 / 6,26M / 28,3 dk | 93,4 / 12'de 12 / 4,44M / 23,1 dk |

AI IQ 300'ün 120B'deki bütün kayıpları aynı birkaç uygulama hatasına (A1–A4) dayanıyor. Tek başına 5M tokenlık REST
API görevi, AI IQ 300'ün 120B toplam tokenının %80'i.

---

## A. 5M tokenlık REST API görevi (120B `l3_rest_api`) — bütün nedenleri

Koşu: durum `budget`, 769 sn, 96 istek, 99 adım, 5.023.401 istem tokenı (3.928.416'sı NVIDIA'nın istem önbelleğinden)
ve 57.827 çıktı tokenı. Bağlam 10K'dan 96K tokena, adım başına yaklaşık 1K büyüdü; 99 adım 5M'ye mal oldu. Cline aynı
görevi normal sayıda adımda yaptı. Hastalık adım sayısı, bağlam boyutu onu çarpıyor. Kanıt: son çalışma alanı zip'i
(`results/_workspaces/.../l3_rest_api__r1.zip`) ve istek kaydıyla bir teşhis koşusu (`bench_proxy.py` `AGB_CAPTURE`):
4 koşu daha, hepsi `ok` bitti — 9 istek / 87K token, 7 / 63K, 22 / 373K (41 adımın 16'sı başarısız: madde 4), 12 /
126K. 5M patlaması tekrarlanmadı, ama aynı mekanizmalar (madde 2, 4, 6, 7) tekrar koşularında daha küçük ölçekte
görüldü.

- [x] ~~1. **Yerel biçimin dosya içeriğine sızması (bu koşunun kök nedeni).**~~ Nemotron 3.5 Super'in kendi araç biçimi
  Qwen3-Coder XML'i (`<function=…><parameter=…>…</parameter></function>`; NIM ve vLLM onu `qwen3_coder` araç
  ayrıştırıcısıyla sunuyor). AI IQ 300, NVIDIA'da metin protokolünü (`<tool name=… path=…>gövde</tool>`) kullandırıyor
  ve model ikisini karıştırdı: bir `write_file` gövdesini `</parameter>\n<parameter>\ncwd\nC:\…\appdata\chat\…\n</parameter>`
  ile bitirdi. Ayrıştırıcı `<parameter=name>` ve `<parameter name="x">` bloklarını kaldırıyor, ama bu çıplak
  `<parameter>` + ilk satırda ad biçimini kaldırmıyordu; bu yüzden etiketler ve uygulamanın sohbet klasörü yolu
  `tests/test_server.py` içine yazıldı. Sonraki her adım (SyntaxError → düzenleme → çalıştırma → aynı kuyruğu taşıyan
  düzeltme betiği `fix_test.py`) bu çöpe harcandı; teslim edilen test dosyası hâlâ onunla bitiyor. `python` / `bash` /
  `cmd` üzerindeki `run` hataları da aynı kalıbı izliyor. **Çözüm:** (a) yerel protokolü sağlayıcıda çalışan ailelerde
  yerel araç çağrısı kullanmak (madde 9) — argümanlar JSON alanı olunca sızıntı olamaz; (b) metin ayrıştırıcısında
  gövdenin sonundaki her parametre biçimini ayıklayıp kaldırmak: tek başına `</parameter>`,
  `<parameter>\nAD\nDEĞER\n</parameter>`, `<parameter=AD>…` ve `<parameter name="AD">…`; aracın argümanı olmayan bir ad
  (burada `cwd`) atılır, asla yazılmaz; (c) içeriği araç işaretlemesiyle (`</parameter>`, `</function>`,
  `</tool_call>`, `<|…|>`) biten bir yazma, var olan yer tutucu korumasındaki gibi temizlenmiş metin önerilerek
  reddedilir; (d) `write_file`, `edit_file` ve `run` için tam bu kuyrukla bir gerileme testi.
  **Yapıldı (2026-12-10):** `stream_parser.strip_param_tail` gövde sonundaki her parametre biçimini kaldırıyor/ayıklıyor (tek başına `</parameter>`, çıplak `<parameter>`+ad satırı, `<parameter=AD>`, `name="…"`); `_lift_args` ve `write_file`'ın kendisi kullanıyor (sonuç işaretlemenin yazılmadığını söylüyor); XML lehçeli aileler için yerel çağrılar (madde 9). Testler F1.

- [x] ~~2. **"Eksik `=======`" tahmini yarım bir bloğu silmeye çeviriyor ve dosyayı bozuyor.**~~
  `file_tools.missing_divider_pair` (Y10), dosyada bulunan en uzun baştaki satır dizisini eski metin, kalanını yeni
  metin sayıyor. Model yalnız SEARCH yarısını gönderince her satır dosyada olduğundan tahmin N−1 satırı son satırla
  değiştiriyor (kayıtta `+1 -5 satır`: `def`/`conn = …` satırları silindi, `).commit()` iki kez yazıldı). Aynı tahmin
  120B `l4_security_fix`'te `def find_user(con, name):` satırını sildi (madde 5) ve 1. tekrar koşusunda
  `tests/test_api.py`'yi bozdu (`def _client():` silindi). **Çözüm:** (a) bloğun bütün satırları dosyada art arda
  bulunuyorsa bu yalnız SEARCH yarısıdır — asla uygulanmaz; "bloğunda yalnız eski metin var; old= ve new= gönder" diye
  reddedilir; (b) tahmin yalnız yeni kısım dosyada yoksa ve sonuç eski metnin her tanımını koruyorsa uygulanır
  (istek bir silme değilse `_defs(old) ⊆ _defs(new)`); (c) son güvenlik ağı olarak madde 3.
  **Yapıldı (2026-12-10):** `missing_divider_pair` yalnız SEARCH yarısını (bütün satırları dosyada) ve bir tanımı düşüren tahmini reddediyor; ret yarım bloğu açıklıyor. Testler F2.

- [x] ~~3. **Sözdizimini bozan bir düzenleme yine de kaydediliyor.**~~ Sonuç "SYNTAX ERROR … hemen düzelt" diyor, ama
  bozuk dosya diskte ve sonraki çalıştırma/test modelin istemediği bir nedenle başarısız oluyor. **Çözüm:** denetleyicisi
  olan dosyalarda (Python `compile`, JSON, var olan jscheck ile JS) dosya önce ayrıştırılabiliyor da sonra
  ayrıştırılamıyorsa kaydetme; "Kaydedilmedi: bu düzenleme N. satırı bozuyor (<hata>)" ve çevresindeki satırları
  döndür. Bütün çağrı atomik (bir çağrının bütün blokları birlikte denetlenir), bu yüzden doğru bir çok bloklu
  düzenleme asla reddedilmez.
  **Yapıldı (2026-12-10):** `breaks_syntax`: önce ayrıştırılabilen, sonra ayrıştırılamayacak bir Python/JSON dosyası kaydedilmiyor; sonuç satırı, hatayı ve ±3 satırı veriyor. Zaten bozuk bir dosya yine adım adım düzeltilebiliyor. Testler F3.

- [x] ~~4. **Tek bir SEARCH/REPLACE bloğu iki `edit_file` çağrısına bölünüyor.**~~ Kaydedilen ham akış (2. tekrar
  koşusu): model `<tool name="edit_file" path=X>\n<<<<<<< SEARCH\neski\n</tool>\n<tool name="edit_file" path=X>\n=======\nyeni\n</tool>`
  yazdı. O koşunun her düzenlemesinde oldu (adım 8/9, 12/13, 17/18, 19/20, 28/29, 32/33, 36/37): ilk yarı dosyayı
  bozdu (madde 2), ikinci yarı "SEARCH satırı yok" diye başarısız oldu ve koşu adımlarını ikiye katladı.
  **Çözüm:** araç çağrısı grubunda, aynı yoldaki art arda `edit_file` çağrılarından A'da ayraçsız bir SEARCH işareti,
  B'de SEARCH işaretsiz bir ayraçla başlayan gövde varsa ikisini tek blokta birleştir (A gövdesi + B gövdesi). Yerel
  araç çağrıları (madde 9) işaretleri tamamen kaldırıyor (`old` / `new` ayrı JSON alanları).
  **Yapıldı (2026-12-10):** `join_split_edits`, grup çalışmadan önce aynı yoldaki art arda `edit_file` çağrılarını (ayraçsız SEARCH + SEARCH'süz ayraç) birleştiriyor. Testler F4.

- [x] ~~5. **Her başarısız düzenlemenin dosya içeriği geçmişte sonsuza dek kalıyor.**~~ `_current_file_note` her
  başarısız düzenlemeye bütün dosyayı ekliyor (1. tekrar koşusunda 3K'lık bir dosya için 4,3K karakter) ve aynı
  dosyanın her `read_file`'ı bir tam kopya daha ekliyor. İki dosyada 20'den fazla hata/okumayla 96K bağlamın çoğu
  `server.py` ve `test_server.py`'nin eski kopyalarıydı. **Çözüm:** aynı yolun daha yeni bir okuma/yazma/düzenleme
  sonucu varsa, araç sonuçlarındaki eski dosya gövdeleri her istekten önce tek satırlık bir işaretle ("[N. adımdaki
  okumayla geçersiz]") değiştirilir; güncel dosya notu yalnız dosya modelin gördüğü son kopyadan beri değiştiyse
  eklenir ve ~120 satırdan büyük dosyalarda bütün dosya değil, yalnız başarısız SEARCH metninin çevresindeki ±30 satır
  verilir.
  **Yapıldı (2026-12-10):** `history.shrink_old_steps`, başarısız düzenlemelerin eski "X'in güncel içeriği" anlık görüntüsünü atıyor (metin ve yerel yollar, bir kez, işaretli) ve artık tutulmayan okumaları kısaltıyor. Test F5.

- [x] ~~6. **Kopan bir akıştan sonra aynı isteğin tekrar gönderilmesi.**~~ 5M koşusunda dört istek çiftinin istem
  boyutu aynı (istek 0/1, 29/30, 44/45, 52/53). Kayıt nedenini gösteriyor: yalnız `reasoning_content` taşıyan bir akış
  (10,5K karakter; model bütün sunucuyu ve test dosyasını düşünmesinin içinde taslak olarak yazıyor) 23 sn sonra
  `finish_reason` ve `[DONE]` olmadan bitti. Uygulama bunu sağlayıcı kopması saydı, aynı isteği 9,5K karakterlik bir
  "[Uygulama notu: kopmadan önceki düşünmen]" mesajıyla yeniden gönderdi ve model her şeyi yeniden yazdı. **Çözüm:**
  (a) izde kesin bitiş nedenini kaydetmek (`[DONE]` olmadan sağlayıcı EOF'u, uygulama koruması adı, durma zamanlayıcısı),
  böylece bir kopma asla belirsiz kalmaz; (b) NVIDIA'da araç turlarında aile profilinin verdiği düşünme anahtarını /
  bütçesini göndermek (madde 9, madde 17), böylece bir tur bütün akışını düşünme kanalında dosya taslağı yazarak
  harcayamaz; (c) düşünmeyi görev başına yalnız bir kez taşımak ve sınırlamak (örneğin 3K karakter, planın son kısmı),
  bütün taslağı asla yeniden göndermemek.
  **Yapıldı (2026-12-10):** (a) düşünmenin içinde finish_reason / [DONE] / usage olmadan duran bir akış artık nedenini söyleyen bir `network` hatası; (b) her sunucuda aileye göre düşünme denetimi (madde 14-17b); (c) taşınan düşünme, üzerine iş yapıldıktan sonra başına kısaltılıyor. Testler F6.

- [x] ~~7. **Tırnaksız öznitelikler "Malformed tool call" sayılıyor.**~~ `<tool name=todo>` ve `<tool name=run shell=python>`
  (1. tekrar koşusu) iki kez başarısız oldu ve bir tura mal oldu. **Çözüm:** etiket ayrıştırıcısı tırnaksız öznitelik
  değerlerini kabul eder (`name=todo`, `path=api/x.py`, boşlukta ya da `>`'de biter); her araç başı biçimi için bir test.
  **Yapıldı (2026-12-10):** `ATTR` tırnaksız değerleri kabul ediyor (`name=todo`, `path=api/x.py`). Test F7.

- [x] ~~8. **Bir hata zincirinin tavanı yok.**~~ 99 adım, 44'ü başarısız. Takılma koruması devreye girdi ("art arda 4 araç
  çağrısı başarısız") ama yalnız sonuca bir not ekledi; koşu token bütçesi bitirene kadar sürdü.
  **Çözüm:** aynı dosyada N düzenleme (örneğin 4) başarısız olunca uygulama (model değil) o dosyaya düzenleme kabul
  etmeyi bırakır ve bütün dosyanın tek bir `write_file`'ını ister (yalnız o zaman izinli); ve görevin boyutundan
  ölçeklenen kesin bir görev başına adım tavanı, sonrasında koşu bütçe durması yerine dürüst bir kısmi raporla biter.
  **Yapıldı (2026-12-10):** `tooling.edit_fail_note`: bir dosyanın 4. başarısız düzenlemesinden itibaren (ve sonra her 2. düzenlemede) sonuç modele dosyayı bir kez okumasını ve TEK bir bütün `write_file` göndermesini söylüyor. Bilerek bir yönlendirme; engel ya da kesin adım tavanı değil (2026-11-18 tarihli "hata ayıklama devre kesicisi yok" kuralı). Test F8.

## B. 2. koşunun diğer bulguları

- [x] ~~9. **NVIDIA'da (ve `_STREAMS_ARGS` dışındaki her sağlayıcıda) yerel araçlar hiç kullanılmıyor.**~~ `router.native_tools`
  `streams_tool_args(provider)` istiyor; bu yalnız yerel bir `tool_call_progress`'ten öğreniliyor, o da yalnız yerel
  araçlar zaten açıkken oluyor — bu yüzden NVIDIA, OpenRouter, Groq, Together, Fireworks, Cerebras… onu hiç açamıyor
  ve NVIDIA'ya giden kaydedilmiş isteklerde `tools` yoktu. NVIDIA'da şimdi ölçüldü: yerel çağrılar iki Nemotron
  modelinde de çalışıyor (`finish_reason: tool_calls`, 3,3K ve 2,5K karakter argüman), ama argümanlar **sonda tek bir
  parçada** geliyor (argüman akışı yok). **Çözüm:** iki soruyu ayırmak: "yerel araç çağrıları çalışıyor" (aile
  profilinden + sağlayıcı:model başına bir kerelik, önbelleğe alınan bir deneme) ve "argümanlar akıyor" (şimdiki gibi
  öğrenilir, yalnız canlı ilerleme görünümü ve durma zamanlayıcısı için). İlki doğruysa yerel açık; argümanlar
  akmıyorsa bir araç turunun durma zamanlayıcısı sessizlik yerine ailenin ölçülen hızını kullanır.
  **Yapıldı (2026-12-10):** `families.prefers_native` (Nemotron 3/3.5, Qwen3.5+, Qwen4, Qwen3-Coder): `router.native_tools` argümanların bütün geldiği yerde de yerel çağrıları açıyor; öğrenilen "çağrıları sonda gönderir" bilgisi onları artık kapatmıyor, yalnız gerçek bir hata kapatıyor (`disable_native_tools(failed=True)`). Var olan sessiz çağrı işleyişi (bütün bir çağrı yazılırken kesme yok; sağlayıcı istek sınırı) geçerli. Test F9.

- [x] ~~10. **120B `l4_security_fix`'te yanlış "bütün testler geçiyor".**~~ Teslim edilen `webapp/users.py` ayrıştırılamıyor
  (madde 2 `def find_user` satırını sildi), yine de cevap "dört testin hepsi geçiyor (çıkış kodu 0)" diyor. Son `run`
  `ok`'tu, ama iz komuttan yalnız `{"shell": "python"}` tutuyor, bu yüzden neyin çalıştığı görülemiyor. **Çözüm:**
  (a) benchmark her `run` çıktısının komutunu ve ilk/son satırlarını adım kaydında tutar; (b) uygulamanın bitiş
  denetimi "testler geçiyor"u kabul etmeden önce görevde değişen her Python dosyasında `compile` çalıştırır ve
  ayrıştırılamayan bir dosyayı engelleyici bir sorun olarak bildirir (kesin, üzerine iş yapılabilir bir denetim —
  aşırı denetim yok kuralı altında izinli).
  **Yapıldı (2026-12-10):** (a) izler her run/start çıktısının `out_head` / `out_tail`'ini, benchmark adım kaydı komutu, çıktı başını/sonunu ve hatayı tutuyor; (b) değişen ve derlenmeyen bir Python dosyası üzerine verilen son cevap, dosya ve satırla bir kez geri gönderiliyor (`file_tools.broken_files`). Testler F10, F13.

- [x] ~~11. **"Kullanılmayan import'lar" yumuşak satırı model tarafından yok sayılıyor.**~~ F401, 550B `l1_json_csv`,
  `l2_log_parser`, `l6_long_project` ve 120B `l6_long_project`'te kaldı; yumuşak not gösterildi (bkz. 2. tekrar koşusu
  çıktısı) ve hiç uygulanmadı. **Çözüm:** onu modelin metninden tamamen çıkarıp model turu olmadan düzeltmek: görev
  sonunda görevin oluşturduğu ya da değiştirdiği `.py` dosyalarında `ruff check --select F401 --fix` (güvenli bir
  düzeltme) çalıştırmak; `__init__.py`'yi ve kullanıcının ajana değiştirtmediği dosyaları atlamak; özette "N
  kullanılmayan import kaldırıldı" demek.
  **Yapıldı (2026-12-10):** Yumuşak satır modelin metninden çıktı; görev sonunda `registry.drop_unused_imports` görevin değişen `.py` dosyalarında ruff'ın güvenli F401 düzeltmesini çalıştırıyor (`__init__.py` hariç) ve bir adım notu kaç tanesinin kaldırıldığını söylüyor (TR/EN anahtarı `ai_note_unused_imports`).

- [x] ~~12. **120B `l3_migrate_storage` — model hatası, uygulama hatası yok.**~~ Depolama SQLite'a geçerken
  `Storage.__init__(self, path="books.json")` olduğu gibi kaldı, bu yüzden `Storage()` SQLite'ı `books.json` üzerinde
  açıyor; gizli test `test_default_storage_is_sqlite_file` başarısız. Verilen testler açık yollar veriyor, bu yüzden
  bunu yakalayamazdı. **Çözüm:** uygulamada yok (genel bir "varsayılanları denetle" notu aşırı denetim olurdu). Model
  kalitesi veri noktası olarak tutuluyor.
  **Yapıldı (2026-12-10):** Uygulama değişikliği gerekmedi (model hatası); veri noktası olarak tutuldu.

- [x] ~~13. **Benchmark: bir `run` adımının ne yaptığı kaydedilmiyor.**~~ Adımlar `args`'ı komut gövdesi olmadan tutuyor;
  bu yüzden madde 10'daki yanlış iddia ve madde 1'deki `run` hataları yalnız çalışma alanı zip'lerinden ve kayıtlardan
  açıklanabildi. **Çözüm:** `benchmark_runner.py` her adım için gövdenin başını (300 karakter), sonucun başını/sonunu
  (her biri 300 karakter) ve hata metnini saklar; kayıtlar (`AGB_CAPTURE`) tam teşhis için isteğe bağlı kalır.
  **Yapıldı (2026-12-10):** `benchmark_runner.py` her adımda komutu, `out_head`, `out_tail` ve hatayı tutuyor (AI IQ 300 izden, Cline araç çıktısından). Test F13.

## C. Model ailesi uyumluluğu (araştırma 2026-12-10) — `families.py`'de yanlış ya da eksik olanlar

`families.py` ad kalıbı başına tek bir düz profil tutuyor ve birkaç davranış **aileye** göre değil **sağlayıcı
sunucusuna** göre anahtarlanmış (düşünmenin geri gönderilmesi yalnız `api.deepseek.com` için; `chat_template_kwargs`
yalnız EVREN / NVIDIA için; düşünme anahtarları `_thinking_switch` içinde sunucu başına). Aynı aile birçok sağlayıcıda
çalışıyor, bu yüzden bu yaklaşım çoğunu kaçırıyor.

- [x] ~~14. **Düşünmenin geri gönderilmesi ailenin bütününde gerekli, yalnız DeepSeek API'sinde değil.**~~ Düşünme
  modunda araçlarla bu aileler önceki asistan turunun düşünmesinin geri gönderilmesini istiyor, yoksa HTTP 400
  döndürüyor / bağlamı kaybediyor: DeepSeek V3.2/V4 (`reasoning_content`, araçlar olduktan sonraki her istekte), Kimi
  K2.6 / K3 (`reasoning_content`; `thinking: {type, keep: "all"}`), MiniMax M2/M3 (`reasoning_content`, ya da M2 için
  içerikte tutulan `<think>`), Xiaomi MiMo V2/V2.6 (`tool_calls` ile `reasoning_content`), GLM-4.5+ korunan düşünme
  (`clear_thinking: false` + değiştirilmemiş düşünme; Z.ai'de GLM-5.4'ten itibaren varsayılan açık), Qwen3.6 / Qwen4
  (`preserve_thinking`; o olmadan Qwen3.6 boş argümanlı araç çağrılarında döngüye giriyor), gpt-oss (son tur bir araç
  çağrısıyken analysis / `reasoning` tutulur), Anthropic (`tool_use` ile aynı asistan turunda `signature`'lı düşünme
  blokları), Gemini 3 (`thought_signature`, güncel turda eksikse 400; OpenAI katmanında `extra_content` içinde gider).
  **Çözüm:** bir profil alanı `reasoning_back: none | field | content_think | signature | preserve_flag` ve alan adı;
  `providers.stream` onu URL'ye göre değil, o aileyi sunan her sunucu için uygular (yerel araç turları).
  **Yapıldı (2026-12-10):** Profil alanı `reasoning_back` (field / content_think / signature); `providers.stream` yerel araç turlarında düşünmeyi her sunucu için aileye göre geri gönderiyor (`reasoning_content`, gpt-oss için `reasoning`, MiniMax M2 için içerikte `<think>`); `preserve` bayrakları (Qwen3.6/Qwen4 `preserve_thinking`, GLM `clear_thinking=false`). Test F14.

- [x] ~~15. **Nemotron tek bir kayıt ama üç davranış.**~~ Nemotron 3 / 3.5 Super ve Ultra: `qwen3_coder` XML biçimiyle
  yerel araçlar, düşünme ayrıştırıcısı `nemotron_v3`, anahtar `chat_template_kwargs.enable_thinking`, düşünme bütçesi
  denetimi (NIM / Together "token bütçesi"); 3.5 Super VL görsel. Nemotron 3.5 Bolt (E2B): `gemma4` araç ve düşünme
  ayrıştırıcıları. Llama-Nemotron (Nano/Super/Ultra v1.x): anahtar sistem satırı `detailed thinking on/off` ve araçlar
  yalnız düşünme kapalıyken. **Çözüm:** `nemotron-3` (`text_format` = Qwen3-Coder XML, ayrıştırıcı onu beklesin diye;
  bütçe anahtarı), `nemotron-bolt` (Gemma 4 biçimi) ve `llama-nemotron` (sistem satırı anahtarı, araçlar ⇒ düşünme
  kapalı) olarak bölmek.
  **Yapıldı (2026-12-10):** `nemotron` (Qwen3-Coder XML lehçesi, native_pref, bütçe anahtarı), `nemotron-bolt` (Gemma 4) ve `llama-nemotron` (sistem satırı `detailed thinking off`, araç turlarında zorla kapalı) olarak bölündü.

- [x] ~~16. **Gemma profili Gemma 4 için yanlış.**~~ Kayıt "Gemma'nın fonksiyon çağırma tokenları yok: yalnız metin
  protokolü" diyor. Gemma 3 için doğru; Gemma 4'ün yerel araç tokenları var (`<|tool>`, `<|tool_call>`,
  `<|tool_response>`, vLLM/SGLang ayrıştırıcısı `gemma4`), `enable_thinking` ile düşünme (varsayılan kapalı; ilk sistem
  turunun başında `<|think|>`), bir tur içindeki araç çağrıları boyunca korunan düşünceler ve 12B/26B-A4B/31B'de "hayalet"
  düşünce kanallarını durdurmak için boş bir düşünme tokenı. Bazı çalışma ortamları (llama-cpp-python) ham tokenları
  `content` içinde döndürüyor. **Çözüm:** `gemma3` (şimdiki gibi) ve `gemma4` (onu ayrıştıran sağlayıcılarda yerel;
  metin ayrıştırıcısı içerikteki ham `<|tool_call>…<tool_call|>`'ı da tanır; düşünme anahtarı `enable_thinking`)
  olarak bölmek.
  **Yapıldı (2026-12-10):** `gemma4` (yerel, enable_thinking, ayrıştırıcının okuduğu `<|tool_call>` lehçesi) ve `gemma` (2/3, metin protokolü).

- [x] ~~17. **Qwen kayıtları Qwen3.5/3.6/3.8 ve Qwen4'ü kaçırıyor.**~~ `qwen3` her `qwen3.x`'i Qwen3 (2025) profiliyle
  yakalıyor: Hermes `<tool_call>{json}` biçimi ve `enable_thinking`. Qwen3.6 çok turlu araçlar için `preserve_thinking`
  istiyor; Qwen3-Coder(-Next) ve daha yeni Qwen XML `<function=…><parameter=…>` biçimini (`qwen3_coder` ayrıştırıcısı)
  kullanıyor. Qwen4'ün (tam profil 17b'de) **hiç kaydı yok** (kalıpların hiçbiri `qwen4` ile eşleşmiyor): sohbet
  şablonunda `reasoning_effort` = `off | low | high | xhigh` ile varsayılan olarak düşünüyor (varsayılan `high`,
  `preserve_thinking` açık; resmî şablonun `medium`'u, bir effort ile birlikte `enable_thinking`'i ve JSON dizesi
  argümanları reddettiği bildiriliyor; vLLM'in istemci yolu kapalı için `none` bekliyor); Alibaba Model Studio ise
  `qwen4-*`'ü üst düzey `enable_thinking` ile açıp kapatıyor. **Çözüm:** `qwen4` (effort değerleri, preserve açık,
  DashScope için sağlayıcı kuralı), `qwen3.5+` (XML biçimi, preserve bayrağı), `qwen3` (2025 karma), `qwen3-coder`,
  `qwen2` kayıtları; tek `think_key` yerine kayıt başına `think_values`.
  **Yapıldı (2026-12-10):** `qwen4`, `qwen3.5` (3.5–3.9: XML, preserve), `qwen-coder`, `qwen3`, `qwen2` kayıtları; düşünme kapalıyken düşünmesiz örnekleme ayarları kullanılıyor.

- [x] ~~17b. **Qwen4 (yeni aile, 2026-11/12'de çıktı) — tam profil.**~~ Model kartından, HF tanıtım yazısından,
  vLLM / SGLang belgelerinden ve Model Studio'dan bilgiler:
  - Modeller: açık ağırlıklı `Qwen4-35B-A3B` (MoE, ~3B etkin; BF16 + FP8) şimdilik tek resmî açık sürüm; Alibaba
    Model Studio'da `qwen4-max` (kararlı 2026-11-16); `qwen4-35b-a3b` de orada sunuluyor. HF'deki "Qwen4-9B-Preview"
    bir topluluk kontrol noktası, resmî değil.
  - Bağlam yerel olarak 1.048.576 token; düşünme ve cevap sınırları ayrı olduğunda önerilen son cevap sınırı 131.072
    token.
  - Araç biçimi: Qwen3-Coder XML (`<tool_call><function=AD><parameter=ANAHTAR>değer</parameter></function></tool_call>`);
    sunucular: vLLM `--tool-call-parser qwen4 --reasoning-parser qwen4`, SGLang `qwen4` (ya da `auto`). Bir çağrı
    yalnız `<tool_call>` denetim tokenıyla açılıyor, bu yüzden yalnız çağrıya benzeyen metin içerik olarak kalıyor.
    vLLM/SGLang'de **argümanlar akmıyor** (ad + argümanlar sonda tek parçada geliyor; açık SGLang sorunu), llama.cpp
    onları akıtıyor.
  - Düşünme: varsayılan açık, sohbet şablonu üzerinden `reasoning_effort` = `off | low | high | xhigh` (varsayılan
    `high`); `preserve_thinking` varsayılan açık (geçmiş düşünme tutulur — yeniden oynatmada çıkarılmamalı). Bildirilen:
    resmî şablon `medium`'u, bir effort ile birlikte `enable_thinking`'i ve JSON dizesi olarak gönderilen araç
    argümanlarını reddediyor (geçmişte nesne olmalılar); vLLM'in istemci yolu kapalı için `none` kullanıyor; bir sunucu
    `preserve_thinking` / `reasoning_effort`'u yanlışlıkla reddediyor (şablon yetenek denetimi hatası). Model Studio ise
    `qwen4-*` için üst düzey `enable_thinking` kullanıyor.
  - Örnekleme: düşünmeli 1.0 / top_p 0.95 / top_k 20 / presence 0.0; düşünmesiz 0.7 / 0.8 / 20 / presence 1.5.
  - Düşük bitli (1 bit) nicemlemeler araç çağrılarında daha zayıf (Unsloth); bir çağrıyı argümanlarının ortasında
    kesen çıktı sınırları onu bozuyor.

  **AI IQ 300'deki sorun:** hiçbir kalıp `qwen4` ile eşleşmiyor, bu yüzden profil almıyor: yanlış örnekleme (hiç yok),
  düşünme kapalı yolu `chat_template_kwargs: {enable_thinking: false, thinking: false}` gönderiyor (bilinmeyen
  modeller için yedek — Qwen4 şablonu reddedebilir), geçmiş araç argümanlarını JSON dizesi olarak yeniden oynatabilir,
  düşünme korunmuyor ve metin ayrıştırıcısı XML biçimini beklemiyor. **Çözüm:** bir `qwen4` kaydı: yerel açık,
  `text_format` Qwen3-Coder XML, `think` = şablon kwargs üzerinden `reasoning_effort` değerleri `off/low/high/xhigh`
  (vLLM istemcisi için `none`, DashScope'ta `enable_thinking`), `reasoning_back: preserve_flag` (`preserve_thinking:
  true` + düşünme tutulur), geçmişte araç argümanları her zaman nesne, yukarıdaki örnekleme çiftleri, `max_output`
  131072, argüman akışı = yok (madde 9 durma kuralı). Profil doğrulandı diye işaretlenmeden önce canlı bir deneme
  (onu sunan EVREN / OpenRouter / yerel Ollama) eklenir.
  **Yapıldı (2026-12-10):** Tam `qwen4` profili: native_pref, XML lehçesi, şablon kwargs üzerinden `reasoning_effort` off/low/high/xhigh (medium→high takma adı), preserve_thinking, max_output 131072 (araç argümanları bizim geçmişimizde nesne kalıyor; hatta bir JSON dizesi oluyorlar, vLLM / SGLang onları şablondan önce geri ayrıştırıyor), iki örnekleme ayarı; şablon sunucularında arayüzde effort düzeyleri sunuluyor. Canlı deneme henüz yapılmadı (test sağlayıcılarında Qwen4 yok). Test F17b.

- [x] ~~18. **GLM kaydı korunan/araya giren düşünmeyi ve effort'u kaçırıyor.**~~ GLM-4.5+ her araç çağrısından önce
  düşünüyor (araya giren); korunan düşünme `clear_thinking: false` + geri gönderilen düşünme istiyor (Z.ai'de ve Coding
  Plan'da GLM-5.4+ için varsayılan açık); vLLM'de GLM-5.x `glm47` araç ayrıştırıcısını kullanıyor; EVREN'in `glm-5.3`'ü
  takma adlarla (`medium→high`, `minimal→low`) `reasoning_effort` alıyor ve görseli yok. **Çözüm:**
  `reasoning_back: preserve_flag`, sunucu başına effort değerleri ve sağlayıcının model bilgisinden görsel bayrağı
  eklemek.
  **Yapıldı (2026-12-10):** GLM: `reasoning_back`, korunan düşünme (Z.ai araç turlarında `clear_thinking: false`, başka yerde şablon kwarg'ı); EVREN effort değerleri model bilgisinden geliyor (madde 27).

- [x] ~~19. **Xiaomi MiMo'nun kaydı yok.**~~ MiMo-V2-Flash / V2.6-Pro / V2.6-Flash: yerel araçlar, `thinking.type` ile
  varsayılan açık düşünme, `reasoning_content` araç çağrılarıyla geri gitmeli (yoksa 400), düşünme modunda sabit
  örnekleme (bildirilen), 1M bağlam. **Çözüm:** `mimo` profili eklemek.
  **Yapıldı (2026-12-10):** `mimo` profili (yerel, düşünme alan olarak geri gönderiliyor).

- [x] ~~20. **GPT kayıtları eski.**~~ `gpt-[45]` kalıbı GPT-6 kimliklerini kaçırıyor. GPT-5.x effort değerleri modele
  bağlı (`none | minimal | low | medium | high | xhigh | max`; GPT-5.5: `none…xhigh`, varsayılan `medium`); bir rapora
  göre bir effort ayarlıyken Chat Completions GPT-5.5 için fonksiyon araçlarını reddediyor (Responses API çalışıyor);
  GPT-6 sürümlerinin her zaman düşündüğü ve `none`'ı reddettiği bildiriliyor (resmî olarak doğrulanmadı). Kod
  `["minimal","low","medium","high"]`'ı yalnız addan eşliyor. **Çözüm:** model kuşağı başına profilden effort
  değerleri; Chat Completions reddettiğinde GPT-5.4+ araç turları Responses API üzerinden (Codex tarzı uç noktalar için
  zaten kullanılıyor); `always_thinks` ile `gpt-6` kalıbı eklenir.
  **Yapıldı (2026-12-10):** `gpt-6` kaydı (her zaman düşünür), kuşak başına effort değerleri (GPT-5.2+ / GPT-6: low…xhigh) ve bir Responses API yolu: OpenAI'nin Chat Completions'ı araçlı bir isteği reddettiğinde (fonksiyon araçları + reasoning'i ya da /v1/responses'ı anan 400), aynı istek `/v1/responses` üzerinden gidiyor (instructions, input öğeleri, function_call / function_call_output, akan metin, düşünme özeti ve çağrı argümanları, usage, kesilen çağrılar) ve model oturum boyunca orada kalıyor. Yalnız o hatada devreye giriyor. Test 20 (sahte akış; canlıda henüz görülmedi).

- [x] ~~21. **Anthropic profili boş.**~~ Gerekenler: uyarlanabilir düşünme (Opus 4.6+/Sonnet 4.6+/5.x: `thinking:
  {type: "adaptive"}`, `output_config.effort` ile effort; uyarlanabilir altında araya giren düşünme otomatik), 4.5
  kuşağı modeller için eski `budget_tokens`, araç döngülerinde değiştirilmeden tutulan `signature`'lı düşünme blokları,
  birkaç modelde ayarlanana kadar varsayılan kapalı düşünme. **Çözüm:** kuşağa göre `thinking_style: adaptive | budget`,
  `reasoning_back: signature` ve effort değerleriyle `claude` profili.
  **Yapıldı (2026-12-10):** Anthropic sağlayıcısı zaten uyarlanabilir düşünme / effort (4.6+) ve budget_tokens (daha eski) gönderiyor ve imzalı düşünme bloklarını geri veriyor; `claude` profili artık bunu kaydediyor (`reasoning_back: signature`).

- [x] ~~22. **Gemini profili yalnız bir not.**~~ Gemini 3: fonksiyon çağrısı turlarında `thought_signature` zorunlu
  (minimal düşünmede de; paralel çağrılardan yalnız ilki taşıyor), OpenAI katmanı `reasoning_effort`'u `thinking_level`'a
  eşliyor (Flash'ta `none`→`minimal`), `reasoning_effort` ile `thinking_level/budget` birleştirilemez; yeni modellerde
  `thinking_budget` kullanımdan kalkıyor. **Çözüm:** effort eşlemesi ve `reasoning_back: signature (extra_content)` için
  profil alanları; OpenAI uyumlu yolun `extra_content`'i koruduğunu doğrulamak.
  **Yapıldı (2026-12-10):** Doğrulandı: OpenAI uyumlu yol her çağrıyla `extra_content`'i (thought_signature) geri veriyor; profil `reasoning_back: signature`. Test 22.

- [x] ~~23. **Kimi / MiniMax / DeepSeek kayıtlarının sürümlere bölünmesi gerekiyor.**~~ Kimi K2.6 (`thinking.type`,
  `keep`), K3 (`reasoning_effort`, düşünme her zaman geri gönderilir), kimi-k2.7-code (düşünmeyi her zaman tutar).
  MiniMax M3 (`reasoning_content`) ile M2 (içerikte `<think>`). DeepSeek V4 (`deepseek-v4-pro`, `-flash`; düşünme
  bütçeli EVREN `deepseek-v4.1-flash`, max_tokens düşünmeyle paylaşılıyor: ≥ 2048, önerilen 4096; istemdeki düz bir
  `<think>` / `</think>` düşünmesini bitiriyor — kaçışlanmalı). **Çözüm:** yukarıdaki alanlarla kuşak başına ayrı
  kayıtlar.
  **Yapıldı (2026-12-10):** Sürüm kayıtları: `kimi-k3` (effort), `kimi`, `kimi-thinking`, `minimax-m3` (field), `minimax` (M2, content_think), `deepseek-v3` (V3.1+/V4: field, istemlerde `<think>` kaçışlanıyor, şablon sunucularında max_tokens ≥ 2048). Test F23.

- [x] ~~24. **Eklenecek ya da denetlenecek diğer aileler.**~~ Devstral 2 / Devstral Small 2 (`mistral` araç ayrıştırıcısı,
  yeni bir vLLM gerekir; llama.cpp/Ollama araç çağrılarının hatalı olduğu bildiriliyor), Magistral (düşünme parçaları),
  Llama 4 (JSON/pythonic çağrılar), gpt-oss (harmony: `analysis` kanalına düşen bir araç çağrısı bazı sağlayıcılarda
  atılıyor — metin ayrıştırıcısı içerikteki harmony `to=functions.AD`'ı da okumalı), Grok, Command A, Granite, Hunyuan,
  Seed-OSS, ERNIE, InternLM, Phi-4 (düşünme sürümleri). **Çözüm:** model kartından alınan, yeni bir kuşak çıkınca
  yeniden denetlenen `native`, `text_format`, `think` denetimi ve `reasoning_back` ile her biri için bir kayıt.
  **Yapıldı (2026-12-10):** magistral, mistral/devstral, llama, gpt-oss (harmony lehçesi, effort), grok, command, granite, seed-oss, hunyuan, ernie, internlm, phi kayıtları; içerikteki harmony `to=functions.AD` ayrıştırılıyor (test 25a).

- [x] ~~25. **Bir model çağrılan her yerde, çağrı başına tek aile profili.**~~ Bugün profil dört yerde okunuyor
  (örnekleme, native_tools, NVIDIA/EVREN düşünme anahtarı, frontier). Ekip ajanları, çoklu model geçişleri,
  `ask_model`, başlık/özet yardımcıları ve kota yedekleri her biri kendi modelini seçiyor ve `evren:auto` uygulamanın
  hiç görmediği bir modelle cevap veriyor. **Çözüm:** tam profili (araç protokolü + ayrıştırıcı için metin biçimi
  ipucu, değerleriyle düşünme denetimi, düşünmeyi geri gönderme kuralı, örnekleme, çıktı/bağlam sınırları, görsel,
  tuhaflıklar) döndüren tek bir `families.resolve(provider, model, routed=None)`; gerçekten kullanılan modelden
  **her** istek için `providers.stream` içinde çağrılır; profil istek kaydına konur, böylece ayrıştırıcı, geçmiş
  oluşturucu (geri gönderme) ve korumalar aynı profili kullanır. Bir test matrisi her aile profilini sahte bir
  sağlayıcıdan geçirir (tek, ekip, çoklu model, görev ortasında geçiş).
  **Yapıldı (2026-12-10):** `families.resolve(model, routed)` tam profili veriyor; `providers.stream` onu her istek için çözüyor (ana, ekip, ask_model, yardımcılar, yedek — hepsi `router.stream_chat` üzerinden gidiyor), örnekleme `profile_opts` üzerinden.

## C2. Aile ↔ AI IQ 300 eşitlemesi (her alt sistem aynı profili kullanmalı)

Bugün `families.py` yalnız altı yerde okunuyor (`router.sampling`, `router.native_tools`, NVIDIA/EVREN düşünme
anahtarı, `orchestrator` frontier denetimi ve İngilizce düşünme notu). `text_format`'ı ve notların çoğunu hiçbir kod
kullanmıyor: araç istemi, evrensel akış ayrıştırıcısı, beceriler, ajanlar, komutlar, sistem araçları ve MCP her
modelde aynı davranıyor. Profil, her çağrıda bunların hepsini yönetmeli.

- [x] ~~25a. **Evrensel ayrıştırıcı hangi biçimi bekleyeceğini bilmiyor.**~~ `StreamSplitter(TOOL_NAMES)` (streaming.py,
  team.py) her modelde bilinen her sözdizimini deniyor; metin protokolümüze karışan bir modelin yerel sözdizimi yalnız
  tesadüfen bir kural varsa yakalanıyor (madde 1 olmayan birini gösteriyor). **Çözüm:** ayrıştırıcı ailenin
  `text_format`'ını birincil lehçe olarak alır (Qwen3-Coder/Qwen4/Nemotron XML, Hermes `<tool_call>{json}`, GLM
  `<arg_key>`, Kimi `<|tool_call_begin|>`, MiniMax `<invoke>`, DeepSeek DSML, harmony, Mistral `[TOOL_CALLS]`, Gemma 4
  `<|tool_call>`, Llama `<|python_tag|>`) ve bütün dilbilgisini (her parametre biçimi, kapanış etiketleri, iç içe JSON)
  bizim çağrımıza aktarır; diğer lehçeler yedek kalır. Her lehçe, karışık biçimler de dahil (bizim `<tool>` başımız +
  yerel `<parameter>` kuyruğu), gerçek kaydedilmiş bir akışla bir fixture testi alır.
  **Yapıldı (2026-12-10):** Ayrıştırıcı her aile lehçesini (lehçe başına fixture testi) ve madde 1'in karışık biçimini okuyor; ayrı bir "birincil lehçe" sırası gerekmedi (hiçbir lehçe bir diğeriyle çakışmıyor).

- [x] ~~25b. **Yerel ve metin yolları eşit değil.**~~ Yerel çağrılar registry'deki JSON şemalarını izliyor; metin yolu
  sistem istemi örneklerini izliyor. Bulunan farklar: `edit_file` blokları ile `old`/`new` alanları (madde 2–4),
  argümanları nesne olması gereken JSON gövdeli araçlar (`mcp`, `google`, `todo`, `team`, `browser_batch`), gövdesi
  serbest metin olan araçlar (`run`, `write_file`). **Çözüm:** araç başına tek bir sözleşme (registry), aynı kaynaktan
  iki şekilde üretilir: yerel aileler için JSON şeması, metin aileleri için ailenin kendi lehçesinde örnekler; aynı
  normalleştirici (`tooling` argüman onarımı) iki yolda da çalışır; bir test her registry aracının her aile profili
  için iki yoldan da gidip geldiğini doğrular.
  **Yapıldı (2026-12-10):** Tek bir sözleşme (`ToolSpec`: usage, params, main) iki şekilde üretiliyor, 62 aracın hepsi için denetlendi: her kullanım satırı yalnız bilinen argümanlarla kendi aracının geçerli bir çağrısı ve etiket olarak yazılan yerel argümanlar (`history._tag_call`, bir görev protokol değiştirdiğinde kullanılıyor) `split_args`'ın yerel yola verdiğiyle tam aynı geri okunuyor. İki gerçek uyuşmazlık düzeltildi: yerel bir `true` "True" oluyordu (etiketteki "true"), ve `"` içeren bir değer etiketi bozuyordu (artık `&quot;`). Testler 25b.

- [x] ~~25c. **Sistem istemi ve araç talimatları her ailede aynı.**~~ Zayıf ya da XML yerli bir model Claude ile aynı
  `<tool name=…>` talimatlarını alıyor; aileye özgü kısımlar yalnız İngilizce düşünme ve frontier bayrakları.
  **Çözüm:** istem oluşturucu (prompting.py / prompts.py) aileye göre seçer: örneklerde gösterilen çağrı lehçesi (yerel
  ise hiç), yalnız paralel çağrıyı destekleyen ailelere paralel çağrı önerisi, ailenin anahtarına uyan düşünme
  talimatları (her zaman düşünen modellere "adım adım düşün" yok) ve küçük pencereler için kompakt araç seti (yalın
  dinamik araçlar kuralı).
  **Yapıldı (2026-12-10):** Yerel turlar: düzenleme kuralı SEARCH/REPLACE işaretleri yerine `old` / `new` alanlarından söz ediyor. Kendi çağrı biçimi olan bir ailenin (Qwen3-Coder XML, Hermes, GLM, Kimi, MiniMax, DSML, harmony, Gemma 4, Mistral, Llama) metin protokolü turları: o biçimi adlandıran ve onu asla karıştırmamayı ya da bir dosyaya koymamayı söyleyen tek satır — madde 1'in sızıntısı. Ana ajan ve ekip üyeleri. Test 25c.

- [x] ~~25d. **Beceriler (`use_skill`, `/skill`) aileyi görmüyor.**~~ Beceri gövdeleri bizim metin sözdizimimizde örnek
  çağrılar ve kod blokları içeriyor; yerel bir model metin sözdizimini yerel bir çağrı gövdesine kopyalayabilir, XML
  yerli bir model ikisini karıştırır. **Çözüm:** beceri talimatları 25b ile aynı oluşturucu üzerinden yüklenir (çağrı
  örnekleri etkin lehçeye / yerel için "X aracını şu alanlarla çağır …" biçimine çevrilir) ve `SKILL_BASE` araçları
  ailenin şema biçimiyle sunulur.
  **Yapıldı (2026-12-10):** Beceriler araçları ve argümanları adlandırıyor (`run` ile shell="exec", `google` method + url), hiçbir protokolün sözdizimini değil: her beceri için denetlendi (`<tool ` etiketi yok, SEARCH işareti yok). Bir becerinin açtığı araçlar herhangi bir araç gibi aynı `tool_schemas` / `tools_prompt` üzerinden sunuluyor. Test 25d.

- [x] ~~25e. **Ajanlar ve ekip üyeleri profili yalnız yerel aç/kapa için kullanıyor.**~~ team.py `router.native_tools`'u
  çağırıyor ama `member_tools()` ile kendi ayırıcısını, kendi mesaj geçmişini kuruyor; üyenin ailesinden düşünme geri
  gönderme, örnekleme ya da düşünme anahtarı yok; `ask_model`, başlık/özet yardımcıları ve kota geçişindeki yedek
  model de aynı. **Çözüm:** her model çağrısı (ana, ekip üyesi, `ask_model`, yardımcı, geçişten sonraki yedek,
  `evren:auto` yönlendirilen model) `families.resolve`'tan (madde 25) örnekleme, düşünme denetimi, düşünme geri
  gönderme, araç protokolü ve sınırları uygulayan tek bir `call_model(profile, …)` üzerinden gider; görev ortasında
  bir geçiş geçmişi yeni ailenin kurallarına çevirir (yeni ailenin almaması gereken düşünmeyi çıkarır, istediğini
  tutar, araç çağrısı kayıtlarını çevirir).
  **Yapıldı (2026-12-10):** Her çağrı (ana, ekip üyesi, ask_model, yardımcılar, yedek) `stream_chat` → `providers.stream` üzerinden gidiyor; o da ailenin örneklemesini, düşünme denetimini, düşünme geri göndermesini ve sınırlarını uyguluyor. Ekip üyeleri artık düşünmelerini yerel çağrılarıyla birlikte tutuyor (DeepSeek / Kimi / MiMo / GLM üyelerinin buna ihtiyacı vardı) ve 25c'nin aile satırını alıyor. Görev ortasındaki bir geçişte geçmiş çevriliyor (`_for_model`: yerel çağrılar → tam geri okunan etiketler; başka bir modelin imzaları ve düşünme blokları atılıyor; düşünme yalnız ona ihtiyaç duyan ailelere gönderiliyor). Testler 25h.

- [x] ~~25f. **Komutlar (`/skill`, `@agent`, eğik çizgi komutları) ve sistem araçları.**~~ `run`, `wsl`, tarayıcı, dosya
  araçları ve sistem bilgisi bir kez anlatılıyor; aileler yolları ve çok satırlı gövdeleri tırnaklama biçiminde
  farklılaşıyor (yerel argümanlarda JSON dizesi kaçışı, XML değerleri olduğu gibi, `\n` ile Hermes JSON'u). Görülen
  hatalar: iki kez kaçışlanmış `\n` gövdeleri, JSON'da bozulan ters eğik çizgili Windows yolları. **Çözüm:** argüman
  normalleştiricisi lehçeye göre çözer (bir kez kaçışlanmış, asla iki kez) ve komut genişletme (`/skill`, `@agent`)
  aile ne olursa olsun aynı iç isteği üretir.
  **Yapıldı (2026-12-10):** İki yolda da tek çözme kuralı: yerel JSON içindeki ham bir Windows yolu (`"C:\Users\a"`, geçersiz kaçışlar) çağrıyı "kesik" bir çağrıya çevirmek yerine düz ters eğik çizgi olarak okunuyor; düz `\n`'li tek satır olarak gönderilen bütün bir `write_file` gövdesi bir kez çözülüyor (metin yolunun yaptığı gibi), veri dosyalarında (.json, .csv, .txt, .min.*) asla; `edit_file` kendi kuralını koruyor. Testler 25f.

- [x] ~~25g. **MCP araçları modele tek bir genel `mcp` aracıyla ulaşıyor.**~~ Yerel aileler `server` / `tool` /
  `arguments` içeren bir şema alıyor (argümanlar iç içe bir nesne, çoğu zaman JSON dizesi olarak gönderiliyor), metin
  aileleri bir JSON gövdesi alıyor; sunucuların kendi araç şemaları yerel modellere verilmiyor, bu yüzden model argüman
  adlarını tahmin ediyor (`mcp_route` modeller `github/search_repositories`'i doğrudan çağırdığı için var). **Çözüm:**
  yerel aileler için etkin her MCP sunucu aracını kendi yerel fonksiyonu olarak (`server__tool`, şema sunucudan,
  yalın araçlar bütçesi içinde) sunmak ve `mcp`'ye geri yönlendirmek; metin aileleri için sunucunun şemasını ailenin
  lehçesinde göstermek; iç içe `arguments` iki yolda da nesne ya da JSON dizesi olarak kabul edilir. (MCP dinamik
  kalıyor: MCP kuralına göre etkin sunucular her zaman modele gider.)
  **Yapıldı (2026-12-10):** Yerel turlarda isteğin adlandırdığı ya da seçtiği MCP sunucu(lar)ının araçları kendi fonksiyonları olarak sunuluyor (`server__tool`, sunucunun kendi şeması ve açıklaması, en çok 24, seçilen araç önce) ve `tooling.mcp_route` ile `mcp`'ye geri yönlendiriliyor; etkin diğer her sunucuya `mcp` aracıyla ulaşılabiliyor ve istemde listeleniyor (MCP dinamik kalıyor). İç içe `arguments` iki yolda da nesne ya da JSON dizesi. Test 25g.

- [x] ~~25h. **Eşitleme testi yok.**~~ **Çözüm:** kaydedilmiş gerçek akışlarla aile × mod (tek, ekip, çoklu model, görev
  ortasında geçiş) × yol (yerel, metin) × özellik (araç çağrısı, düzenleme, MCP çağrısı, beceri yükleme, düşünme geri
  gönderme, düşünme kapalı) test matrisi (sahte sağlayıcı); yeni her aile kaydı kullanılmadan önce bunu geçmeli.
  **Yapıldı (2026-12-10):** Sahte sağlayıcıyla matris: 16 aile kaydı × yerel / metin yolu × düşünme geri gönderme, düşünme kapalı ve araç tanımları; görev ortasında geçiş (yerel geçmiş metin yolunda geri okunuyor, imzalar atılıyor); lehçe başına fixture'lar; sözleşme gidiş-dönüşü (25b); MCP yerel fonksiyonları (25g). Yeni bir aile kaydı aynı test dosyasındaki `SAMPLE_MODELS`'e ekleniyor. Canlı kaydedilmiş akışlar: yalnız benchmark'ınkiler (madde 1, 4).

## D. EVREN (EVREN API belgelerinden, evren.html)

- [x] ~~26. **`evren:auto` ailesi bilinmiyor.**~~ Yönlendirilen model `X-Evren-Routed-Model` başlığında dönüyor; uygulama onu
  yok sayıyor, bu yüzden auto turları genel profili alıyor. **Çözüm:** başlığı okuyup aileyi ondan çözmek (madde 25);
  izde ve hız tablosunda göstermek.
  **Yapıldı (2026-12-10):** `X-Evren-Routed-Model` okunuyor (`providers.ROUTED`); sonraki istek yönlendirilen modelin ailesini çözüyor; yönlendirilen model tur kaydında tutuluyor (iz). Test F26.

- [x] ~~27. **Yetenekler adlardan tahmin ediliyor.**~~ `GET /v1/models/{id}` `context_length`,
  `default_max_output_tokens` ve `capabilities` (`tools`, `thinking`, `reasoning_effort` + değerler + takma adlar,
  `vision`, `max_images_per_request`, `response_format`, `seed`, `top_k`, `stop`) veriyor. `capabilities.tools`'u
  olmayan bir modele gönderilen araçlar 400 döndürüyor. **Çözüm:** model bilgisini model başına okuyup önbelleğe almak,
  aile tablosundan önce kullanmak.
  **Yapıldı (2026-12-10):** `/models/{id}` her bulut OpenAI uyumlu sunucuda (EVREN, OpenRouter, vLLM, ağ geçitleri) model başına bir kez okunuyor (boş bir cevap da tutuluyor, böylece ikinci istek yok) ve ad tahminlerinden önce kullanılıyor: bağlam, cevap sınırı, araçlar, düşünme, effort değerleri, görsel, resim sınırı. Test 27.

- [x] ~~28. **EVREN'de düşünme anahtarı.**~~ Belgelenen anahtar üst düzey `thinking: false` (bütün sohbet modelleri);
  uygulama aileye göre `chat_template_kwargs` gönderiyor. **Çözüm:** EVREN'de belgelenen alanı kullanmak; şablon
  anahtarını yalnız diğer vLLM/NIM sunucuları için tutmak.
  **Yapıldı (2026-12-10):** EVREN'de düşünme kapalı, şablon anahtarıyla birlikte üst düzey `thinking: false` gönderiyor. Test F28.

- [x] ~~29. **Kota ve hata kodları ayırt edilmiyor.**~~ 429'un `concurrency | fair_share | rate | token_rate | daily`,
  503'ün `model_capacity_exhausted | auto_pool_exhausted | execution_unknown`, 403'ün `terms_not_accepted` türleri var.
  Günlük kota (günde 25M token, önbellekten gelen tokenlar %3 sayılıyor) durup bunu söylemeli; `fair_share` /
  `concurrency` beklemeli; kapasite hataları model değiştirmeli. **Çözüm:** her kodu kullanıcıya dönük bir mesajla
  bekle / değiştir / dur'a eşlemek.
  **Yapıldı (2026-12-10):** `EVREN_CODES`: daily → quota (dur), concurrency / fair_share / rate / token_rate → rate_limit (bekle), model_capacity_exhausted / auto_pool_exhausted → overloaded (değiştir), execution_unknown → server, terms_not_accepted → terms. Test F29.

- [x] ~~30. **Resimler ve canlı tutma.**~~ En çok 8 resim, yalnız data URL'leri; atılan resimler
  `X-Evren-Images-Dropped` içinde listeleniyor. `: keep-alive` her 10 sn'de geliyor; okuma zaman aşımı ≥ 120 sn olmalı.
  **Çözüm:** resimleri modelin `max_images_per_request` değeriyle sınırlamak ve atılanları kullanıcıya söylemek;
  durma zamanlayıcısının keep-alive yorumlarını ilerleme değil yalnız "canlı" saydığını denetlemek.
  **Yapıldı (2026-12-10):** Modelin sınırını (EVREN varsayılanı 8 ya da `max_images_per_request`) aşan resimler en eskiden başlayarak atılıyor ve söyleniyor; `X-Evren-Images-Dropped` bir adım notu olarak gösteriliyor (TR/EN anahtarı). Keep-alive ping'leri sessizlik saatini zaten hiç sıfırlamıyor (router `_heartbeat`). Test F30.

---

## E. Benchmark 3. koşu (2026-12-10, yukarıdaki onarımlardan sonra)

Aynı 12 görev, iki Nemotron modeli, 48 çalıştırma. AI IQ 300 10–2 (550B) ve 9–3 (120B) kazandı; ortalama puan 87,7'ye
karşı 96,6 ve 93,8'e karşı 94,3; token 6,36 M'ye karşı 2,73 M ve 3,55 M'ye karşı 2,01 M. AI IQ 300'ün tam başarılı
olmayan iki çalıştırması ve 34 başarısız araç çağrısı (18 + 16) vardı; `results/` ve çalışma alanı zip'lerinden
okundu:

- [x] ~~31. **Doğru bir görev "bitmedi" olarak bitti (120B, l1_json_csv: 8/8 denetim, puan 38,9).**~~ Cevabın kullanım
  satırı `` `python export.py source.json target.csv` `` bir `target.csv` sözü sanıldı; uygulama doğru bir cevabın
  üstüne "bu dosya oluşturulmadı" koydu ve görevi `budget` olarak bitirdi (2026-12-09 onarımı yalnız köşeli
  ayraçtaki `<target.csv>`'yi kapsıyordu). Çözüm: `code` içinde gösterilen bir komut argümanları adlandırır, cevabın
  yaptığı dosyaları değil.
  **Yapıldı (2026-12-10):** `checks.missing_deliverables`, söz verilen dosyaları aramadan önce bir komutla (`CMD_START`)
  başlayan satır içi kod parçalarını atıyor; cevabın yazdığını söylediği bir dosya yine denetleniyor. Test 31.
- [x] ~~32. **Dosya ağacı kök dosyalarını son klasörün altına koyuyordu (550B, l6_large_repo).**~~ Önce klasörler, her
  klasörün dosyaları da alt klasörlerinden sonra geliyordu; bu yüzden kökteki `ISSUE.md`, `QUESTIONS.md`, `pytest.ini`
  son satırlardı ve `📁 tests` altına girintilenmişti; model `tests/ISSUE.md`, `tests/QUESTIONS.md`, `tests/pytest.ini`
  okudu (iki modelin koşularında üçer, toplam yedi başarısız çağrı), sınır da `tests/test_erp.py`'yi listeden attı.
  Çözüm: dosyalar alt klasörlerden önce, girdiler sığdan başlayarak seçilir.
  **Yapıldı (2026-12-10):** `workspace.summarize_tree` (istem ve PROJECT_STATE.md): önce kökün dosyaları, her
  klasörün dosyaları alt klasörlerinden önce, sınır düzey düzey dolduruluyor; böylece derin bir paket kökün
  dosyalarını ve diğer üst düzey klasörleri dışarı itemiyor. `tree()`'nin kendisi (arayüz, diğer çağıranlar)
  değişmedi. Test 32.
- [x] ~~33. **Yanlış klasördeki bir okuma, başarısız bir çağrıya ve bir gidiş-dönüşe mal oldu.**~~ `read_file tests/ISSUE.md`
  "bulunamadı … ISSUE.md'de var" diye cevap verdi ve model yeniden okudu. Çözüm: o adda tam bir dosya varsa onu okumak
  ve bunu söylemek. Ayrıca olmayan bir dosyanın `delete_file`'ı "dosya değil" diye cevap verdi (120B, l2_cli_tool).
  **Yapıldı (2026-12-10):** `read_file` aynı addaki tek dosyayı okuyor, çıktının başında "[x yok; bu y … o yolu
  kullan]" yazıyor; iki ya da daha fazla aday listeyle birlikte başarısızlık olarak kalıyor. `delete_file`: olmayan
  bir dosya "silinecek bir şey yok" (ok), meğer o adda bir dosya başka yerde olsun (o zaman onu adlandıran bir
  başarısızlık); bir klasör kendi mesajını alıyor. Test 33.
- [x] ~~34. **Bash alışkanlıkları PowerShell 5.1'de başarısız oldu (5 başarısız komut).**~~ `cd x 2>/dev/null` →
  "C:\dev\null bulunamadı" (iki kez, 550B l6_long_project); içinde `\"` olan (bash tırnaklaması) çok satırlı
  `python -c "…"` → ayrıştırma hatası (l4_security_fix, l6_large_repo); tırnaklı kodu sonraki satırlara taşan `&&`'li
  bir satır bozuk bir zincire bölündü. Çözüm: bunları run aracının yazdığı PowerShell betiğinde çevirmek.
  **Yapıldı (2026-12-10):** `shell_tools.ps_script`: `>/dev/null`, `2>/dev/null`, `&>/dev/null` `$null` / `*>$null`
  oluyor; `\"` içeren ya da birden çok satıra yayılan bir `python -c "…"`, kodu (bash kaçışları geri alınmış) düz bir
  here-string içinde tutan `$__pyN | python -X utf8 -` oluyor; `&&` / `||` mantıksal satırlarda bölünüyor (birden çok
  satıra yayılan tırnaklı bir dize bütün kalıyor). Basit `python -c "print(1)"` yazıldığı gibi kalıyor. Gerçek Windows
  PowerShell 5.1 ile denetlendi (çıkış kodları, UTF-8, çağrıdan önce `$env:`). Testler 34.
- [x] ~~35. **Modelin kendi denetimi teslim edilen veritabanına test verisi yazdı (550B, l3_migrate_storage).**~~ 4
  kitabı `library.db`'ye taşıdıktan sonra sonraki kimliği görmek için `Storage('library.db').add('New Book', …)`
  çalıştırdı; dosyada 5 satır kaldı ve "library.db 4 başlangıç kitabını tutuyor" denetimi başarısız oldu (Cline da
  aynı denetimde başarısız oldu). Çözüm: tek bir çalışma kuralı.
  **Yapıldı (2026-12-10):** `WORK_RULES`: veri yazan kodu geçici bir dosyada ya da kopyada dene, teslim ettiğin veride
  asla. Test 35. Uygulama tarafında bir denetim değil (aşırı denetim yok): değişikliğin tamamı bu kural.

Uygulama hatası değil, karşılaştırma için kaydedildi: aynı 550B koşusunda `Storage`, `borrowed`'ı `0/1` olarak
döndürürken cevabı "`borrowed` bool" diyordu (gizli test `test_borrow_and_delete` `is True` denetliyor). Görevin kendi
testleri geçti; bunu yalnız sözleşmeyi okuyan bir model yakalardı. Diğer başarısız çağrılar bilerek yapılmıştı (bir
CLI'nin hata yolları bilerek test edildi: "kupon süresi doldu", "5 numaralı todo yok") ya da modelin sonra düzelttiği
gerçek test hatalarıydı.

## Kaynaklar (araştırma 2026-12-10)

- NVIDIA Nemotron 3.5 Super VL model kartı ve NIM kılavuzu — [HF](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16), [NIM](https://docs.nvidia.com/nim/large-language-models/2.0.13/get-started/advanced/get-started-nemotron-3.5-super-vl); Nemotron 3 Ultra — [HF](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16), [vLLM blog](https://vllm.ai/blog/2026-06-04-nemotron-3-ultra-vllm); NIM fonksiyon çağırma — [belgeler](https://docs.nvidia.com/nim/large-language-models/latest/function-calling.html); Nemotron 3.5 Bolt — [HF](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Bolt-E2B-BF16)
- Qwen3.6 — [HF kartı](https://huggingface.co/Qwen/Qwen3.6-27B), [SGLang](https://lmsysorg.mintlify.app/cookbook/autoregressive/Qwen/Qwen3.6), [boş argüman döngüsü sorunu](https://github.com/earendil-works/pi/issues/3325); Qwen4 — [HF kartı](https://huggingface.co/Qwen/Qwen4-35B-A3B-FP8), [HF blog](https://huggingface.co/blog/qwen4), [vLLM qwen4 ayrıştırıcısı](https://docs.vllm.ai/en/latest/api/vllm/parser/qwen4/), [vLLM araç çağırma](https://docs.vllm.ai/en/latest/features/tool_calling/), [vLLM tarifi](https://recipes.vllm.ai/Qwen/Qwen4-35B-A3B), [SGLang tarif kitabı](https://docs.sglang.io/cookbook/autoregressive/Qwen/Qwen4-35B-A3B), [SGLang akış sorunu](https://github.com/sgl-project/sglang/issues/55434), [Unsloth](https://unsloth.ai/docs/models/qwen4), [şablon denetimi sorunu](https://github.com/Headmaster218/MoE4All/issues/259), [Wikipedia](https://en.wikipedia.org/wiki/Qwen), [Model Studio](https://www.alibabacloud.com/help/en/model-studio/deep-thinking), [Tokios notları](https://docs.tokios.com/models/qwen4); qwen3_coder ayrıştırıcısı — [vLLM](https://docs.vllm.ai/en/v0.23.0/api/vllm/tool_parsers/qwen3coder_tool_parser/)
- GLM-5 — [vLLM tarifi](https://docs.vllm.ai/projects/recipes/en/stable/GLM/GLM5.html), [Z.ai düşünme modu](https://docs.bigmodel.cn/cn/guide/capabilities/thinking-mode), [makale](https://arxiv.org/html/2602.15763v2)
- Gemma 4 — [fonksiyon çağırma](https://gemma.ai/get-started/capabilities/function-calling/), [düşünme](https://gemma.ai/get-started/capabilities/thinking/), [vLLM tarifi](https://docs.vllm.ai/projects/recipes/en/stable/Google/Gemma4.html), [ham token sorunu](https://github.com/abetlen/llama-cpp-python/issues/2227)
- DeepSeek düşünme modu — [belgeler](https://api-docs.deepseek.com/guides/thinking_mode/); MiMo — [belgeler](https://mimo.mi.com/docs/en-US/quick-start/usage-guide/text-generation/deep-thinking), [GitHub](https://github.com/xiaomimimo/MiMo-V2-Flash); Kimi — [düşünme](https://platform.kimi.com/docs/guide/use-kimi-k2-thinking-model); MiniMax M3 — [araç kullanımı](https://platform.minimax.io/docs/guides/text-m3-function-call)
- OpenAI — [reasoning kılavuzu](https://developers.openai.com/api/docs/guides/reasoning), [GPT-5.5](https://developers.openai.com/api/docs/models/gpt-5.5), [harmony](https://developers.openai.com/cookbook/articles/openai-harmony), [gpt-oss ham CoT](https://developers.openai.com/cookbook/articles/gpt-oss/handle-raw-cot)
- Anthropic — [uyarlanabilir düşünme](https://platform.claude.com/docs/en/build-with-claude/adaptive-thinking), [düşünme](https://platform.claude.com/docs/en/build-with-claude/thinking)
- Gemini 3 — [geliştirici kılavuzu](https://ai.google.dev/gemini-api/docs/gemini-3), [düşünce imzaları](https://ai.google.dev/gemini-api/docs/generate-content/thought-signatures), [OpenAI uyumluluğu](https://ai.google.dev/gemini-api/docs/openai)
- Devstral 2 — [HF](https://huggingface.co/mistralai/Devstral-2-123B-Instruct-2512)

"Bildirilen" diye işaretli maddeler tek bir üçüncü taraf kaynaktan geliyor ve bir onarım onlara dayanmadan önce
sağlayıcıya karşı denetleniyor.
