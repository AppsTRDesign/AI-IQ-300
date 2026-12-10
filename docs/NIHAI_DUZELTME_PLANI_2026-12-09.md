# Nihai düzeltme planı (2026-12-09)

Kaynak denetimler:
- `DENETIM_KONTROLLER_2026-12-09.md`
- `DENETIM_TAM_2026-12-09.md`
- `YAPILACAKLAR_2026-12-09.md`

**Durum (2026-12-09): 40 maddenin hepsi uygulandı; üzerleri çizildi.** pytest 1072/1072, e2e 58/58 geçti, frontend derlemesi hatasız. Canlı model testi yapılmadı. Uygulama notları dosyanın sonunda.

Satır numaraları denetim anındaki yaklaşık konumlardır (`~`). Düzeltme sırasında yeniden doğrulanmalıdır.

Biçim: **N.) Sorun:** kaynak (dosya:satır) ve ne olduğu → **Çözüm:** ne yapılacağı.

---

## A. Senkron sorunları: todo, App Factory, bağlam sayaçları

### A1. Todo ve belge durumu

~~**1.) Sorun:** Belge todo'su PARTIAL olunca hiç işaretlenmiyor.~~ ✅ Yapıldı

Sorun 2–5 ile belgeler artık varsayılan olarak PARTIAL çıkıyor. Ama todo/teslim kodu hâlâ yalnızca PASS kabul ediyor. Sonuç: `make_doc` başarılı olsa da maddesi işaretlenmiyor, liste görev sonuna kadar donuk kalıyor ve model "belge yapılmadı" sanıp yeniden üretiyor. Etkilenen yerler:
- `backend/app/agents/tooling.py` `_auto_todo` (~638): PASS/PASSED dışındaki her durumda `discard` edip dönüyor.
- `tooling.py` ~672: PASS ya da çıktıda "Verification: PASS" arıyor. Bu metin Sorun 1'den beri yok.
- `reconcile_documents` (~473): `has_passed` PASS istiyor.
- `rebuilt_sources` (~908) ve `side_document` (~920): yalnızca PASS.

**Çözüm:**
- Tek bir yardımcı ekle: `doc_made(status) = status in ("PASS", "PASSED", "PARTIAL")`.
- "Yapılmadı" sayılacak durumlar yalnızca FAILED ya da okunamayan dosya (`doc_check` ölçülen hatalar) olsun.
- Beş yerin hepsi bu yardımcıyı kullansın.
- "Verification: PASS" metin araması silinsin; durum `res.data["verification"]["status"]` alanından okunsun.
- Test: PARTIAL belge todo'yu işaretler, FAILED belge işaretlemez.

~~**2.) Sorun:** `settle_open_todos` maddeleri koşulsuz kapatıyor.~~ ✅ Yapıldı

`backend/app/agents/orchestrator.py`:
- `open_todos` dalı (~2226) ve son `else` dalı (~2259) `deliverables_ready` kontrolü yapmadan açık maddeleri "tamam" yapıyor. ~1951'deki dal ise bu kontrolü yapıyor.
- Bu, ~2649–2652'deki "kimsenin işaretlemediği maddeler sonda açık kalır" yorumuyla çelişiyor.
- Kullanıcı tüm maddeleri tamam görürken `status_block` aynı anda başarısızlık listeliyor.
- Bu yüzden ~2654–2659'daki `unresolved` → bütçe görev sonu kontrolü fiilen hiç çalışmıyor.

**Çözüm:**
- Üç dalı aynı kurala bağla: bir madde yalnızca kanıtla kapatılsın (`deliverables_ready`, işaretlenmiş araç sonucu ya da kullanıcı onayı).
- Kanıtsız maddeler "açık / doğrulanmadı" olarak kalsın, son yanıtın durum satırına yazılsın.
- Test: başarısız bir kontrol varken görev bitince liste "tamam" göstermez.

### A2. App Factory

~~**3.) Sorun:** Factory aşamaları sıra dışı tamamlanabiliyor.~~ ✅ Yapıldı

`STAGE_META["release"]` içinde `paths: ["README.md"]` var. `reconcile_written` ise yalnızca yola bakıp aşamayı işaretliyor, sıraya bakmıyor. Model README'yi erken yazınca 8. aşama, 2–7 bitmeden "tamam" oluyor. ARCHITECTURE.md ve SECURITY.md ile bağlı aşamalarda da aynı durum var.

**Çözüm:** `reconcile_written` bir aşamayı yalnızca kendisinden önceki aşamalar tamamsa işaretlesin. Erken yazılan dosya "hazır, sırası gelince sayılacak" diye bekletilsin; o aşama açılınca otomatik işaretlensin. Test: README ilk turda yazılınca release aşaması tamam olmaz.

~~**4.) Sorun:** Factory aşama süresi ve araç açılışı yanlış.~~ ✅ Yapıldı
- Aşama yer değiştirince `stage_clock` eski işareti koruyor; süre yanlış aşamaya yazılıyor.
- `run.perf["turns"]` tüm turları karıştırıyor, model başına ayrılmıyor. Sorun 15'in ölçülen tur süresi, karışık modellerde yanlış tahmin üretiyor.
- Factory NOTE metni wsl_env, team ve browser_check'ten söz ediyor. Ama `run.factory` iken `tool_hint` ve grup açılışı atlanıyor, yani bu araçlar modele hiç gitmiyor. Not, olmayan aracı öneriyor.

**Çözüm:**
- Aşama değişiminde `stage_clock` yeni aşama için sıfırlansın.
- `perf["turns"]` `(model, aşama türü)` anahtarıyla tutulsun.
- Factory modunda notun andığı gruplar (wsl/team/browser) aşamanın türüne göre açılsın, ya da not yalnızca açık araçları ansın.

~~**5.) Sorun:** `sysinfo_overview` çok erken ve çok uzun yaşıyor.~~ ✅ Yapıldı

`_reconcile_inventory` ve okuma ile işaretleme mevcut (Bulgu 11 tamam). Ama `sysinfo_overview`, `system_info` başarılı olmadan atanıyor. Ayrıca kırpma ya da özetten sonra da kalıyor. Model, ölçülmemiş ya da artık bağlamda olmayan bir donanım özetine dayanıyor.

**Çözüm:** Yalnızca `system_info` ok=True dönünce atansın. Bağlam kırpma/özetleme olduğunda temizlensin ya da yeniden ölçülsün.

### A3. Bağlam penceresi sayaçları

~~**6.) Sorun:** Arayüzdeki tampon, backend'in sıkıştırma eşiğiyle eşleşmiyor.~~ ✅ Yapıldı

`frontend/src/components/ContextPanel.jsx` ~64 tamponu `cap*(100-threshold)/100` ile hesaplıyor. Backend'de iki farklı hesap var:
- `_budget`: eşik% − `min(8192, n/5)`.
- `_bg_compress`: kendi `lim` değeri.

16K pencerede sıkıştırma %60 civarında başlıyor, halka ise %80'de kırmızıya dönüyor. Kullanıcı "daha yer var" görürken bağlam sıkıştırılıyor.

**Çözüm:** Tek kaynak kullanılsın. Backend, `context` olayında ve `/context` yanıtında `compress_at` (token) alanını göndersin. ContextPanel tamponu bu değerden çizsin, yerel formül kaldırılsın.

~~**7.) Sorun:** Canlı akışta parçaların toplamı başlıktaki sayıya eşit değil.~~ ✅ Yapıldı

Akış sırasında gelen `context` olaylarında `stats` yok. Başlıktaki toplam büyürken parçalar (`windowStats`) tur başındaki değerde kalıyor.

**Çözüm:** Akış `context` olayı `stats.output` (o ana kadar üretilen) alanını taşısın. Frontend, olay geldikçe yalnızca çıktı parçasını güncellesin. Toplam her zaman parçaların toplamından hesaplansın.

~~**8.) Sorun:** `/api/sessions/{sid}/context` uzun sohbetlerde darboğaz.~~ ✅ Yapıldı

`backend/app/main.py` ~921–952, her çağrıda tüm asistan mesajlarının meta JSON'unu parse ediyor. Bu çağrı görev bitince, 30 sn'de bir ve panel her açıldığında yapılıyor.

**Çözüm:**
- Son ölçüm oturum başına bellekte önbelleğe alınsın (mesaj sayısı ve son mesaj id anahtarı).
- Yalnızca yeni mesajlar parse edilsin.
- 30 sn'lik yoklama, görev çalışmıyorsa durdurulsun.

~~**9.) Sorun:** Görev sırasında sonraki tur tahmini yanlış.~~ ✅ Yapıldı

`_next_estimate`, görev sürerken `_history(session)` kullanıyor. Bu, çalışan turun araç sonuçlarını ve notları içermiyor.

**Çözüm:** Görev sürerken çalışan `run`'ın gerçek mesaj listesi (`run.messages`) ölçülsün. Görev yoksa `_history` kullanılsın.

---

## B. Modeli yönlendiren notlar

~~**10.) Sorun:** Kullanıcı onayı yanlış algılanıyor (`user_approves`).~~ ✅ Yapıldı

`backend/app/agents/checks.py` `user_approves` (~933–946), 80 karakterden kısa ve olumsuz kelime içermeyen her "tamam / oldu / doğru / bitir / correct / perfect" geçen mesajı onay sayıyor.
- "Tamam, başlığı mavi yap" Sorun 11 kırılımıyla görevi bitiriyor ve yeni talimat kayboluyor.
- "Bu doğru mu?" sorusu da onay sayılıyor.
- Kelimeler TR/EN olarak kodda sabit.

**Çözüm:**
- Onay yalnızca şu durumda sayılsın: mesaj bütünüyle bir onay ifadesi (tam eşleşme ya da onay kelimesi + noktalama), soru işareti yok, ek bir fiil/emir yok.
- Kelime listesi `languages/*.json` dosyalarına (`ai_approve_words`) taşınsın.
- Testler: "Tamam" → onay. "Tamam, başlığı mavi yap" → onay değil, yeni talimat. "doğru mu?" → onay değil.

~~**11.) Sorun:** Uygulamanın etiketsiz mesajları kullanıcı sözü gibi görünüyor.~~ ✅ Yapıldı

orchestrator'da şu mesajlar `[App note]` etiketi taşımadan user rolüyle ekleniyor:
- "Continue the task now…" (~2238)
- "Your last turn produced no answer…" (~2250)
- "If several steps remain, track them with todo…" (~2414)

Model bunları kullanıcının yeni isteği sanıyor (örneğin gereksiz todo listesi açıyor).

**Çözüm:**
- Bunlar ortak `app_note()` yardımcısıyla `[App note]` biçimine getirilsin.
- Metinler etkin dile göre `languages/*.json` `ai_*` anahtarlarından gelsin.
- ~2414'teki todo önerisi tamamen kaldırılabilir (bkz. madde 13).

~~**12.) Sorun:** Hata sonrası web araması dayatılıyor ve araç listesi görev ortasında değişiyor.~~ ✅ Yapıldı

work_mode'da ilk yeni hata için (~2542) "bir sonraki düzeltmeden önce TEK bir web_search yap" notu ekleniyor ve web grubu açılıyor. Aynı hata notlarında da aynısı yapılıyor. İki sorun var:
1. Basit bir yazım hatasında bile model webe yönlendiriliyor (aşırı yönlendirme).
2. Görev ortasında araç eklemek, yerel modellerde prefix/KV önbelleğini bozuyor ve bir sonraki tur baştan prefill yapıyor. Aynı etki `need_tools` ve `skill_tools_opened` ile de oluşuyor.

**Çözüm:**
- Web araması zorunlu olmaktan çıksın. Yalnızca aynı hata 2 kez tekrarlanınca ve hata metni yerel kodla açıklanamıyorsa öneri olarak kalsın.
- Araç grubu açılışları tur sınırında toplu yapılsın (bir turda tek değişiklik). Yerel sağlayıcıda mümkünse görev başında gerekli gruplar bir kez belirlensin.

~~**13.) Sorun:** Bağlamdan bağımsız, alana özgü tavsiyeler.~~ ✅ Yapıldı
- Çözülmemiş komut notu (~2160), her başarısız komut için video tavsiyesi veriyor: "(different options/codec/format, overwrite with -y)".
- Duyuru notu (~2062), istekle ilgisiz olsa da grafik/matplotlib tavsiyesi veriyor.

**Çözüm:** Bu parçalar kaldırılsın ya da yalnızca komut gerçekten ffmpeg/grafik aracıysa (`cmd` içinde `ffmpeg`, istek türü chart) eklensin.

~~**14.) Sorun:** "Diskteki dosya değişmedi" kesin hükmü.~~ ✅ Yapıldı

~2083'teki not, ölçmeden "the file on disk is unchanged" diyor. Kısmi yazım ya da başka bir araçla değişmiş dosyada model yanlış bilgiyle devam ediyor.

**Çözüm:** Not, dosyanın sha/mtime'ı ölçülerek yazılsın ("değişmedi", yalnızca ölçüm aynıysa). Ölçüm yoksa cümle kaldırılsın.

~~**15.) Sorun:** todo aracının dil notu yalnızca TR/EN biliyor.~~ ✅ Yapıldı

`backend/app/agents/agent_tools.py` ~1127–1130: `"Turkish" if tr else "English"` sabit.

**Çözüm:** Etkin dilin adı `languages/<kod>.json` → `language_name` alanından alınsın; diğer diller de doğru adlandırılsın.

~~**16.) Sorun:** Süreklilik notları "Do not read the file first." diyor.~~ ✅ Yapıldı

`continuity` notları (~406–411, ~440–447) modele dosyayı okumadan devam etmesini söylüyor. Yarım kalmış bir dosyada model ek yeri bilmeden yazıp dosyayı bozabiliyor. Bu, "okumadan üzerine yazma" ilkesiyle çelişiyor.

**Çözüm:**
- Cümle kaldırılsın.
- Bunun yerine: "Dosyanın son N satırı aşağıda; buradan devam et" denilsin ve kuyruk eklensin. Model okumaya gerek duymaz ama körlemesine de yazmaz.

~~**17.) Sorun:** Ölü kod ve sahte bayraklar.~~ ✅ Yapıldı
- orchestrator ~799–830'daki bayraklar kullanılmıyor: `verify_nudged`, `looked_nudged`, `interact_nudged`, `repeat_nudged`, `source_nudged`, `tests_nudged`, `calc_nudged`, `method_nudged`, `data_nudged`, `visual_retry`, `read_retry`, `research_retry`, `pending_nudges`.
- `needs_sources` hesaplanıyor (`needs_research` çağrılıyor) ama kullanılmıyor; her turda boşa regex çalışıyor.
- NOTES'taki `code_run` ve `open_todos` anahtarları kullanılmıyor.
- `nudge_ok` yorumu "at most 3" diyor, kod 2 kullanıyor.

**Çözüm:** Hepsi silinsin, yorum düzeltilsin. Yalnızca bu ölü sezgileri kilitleyen testler de silinsin (bkz. madde 24).

~~**18.) Sorun:** Sorun 20 yarım uygulandı.~~ ✅ Yapıldı

Yalnızca yeniden deneme sayısı düşürüldü. İlk token için 300 sn bekleme aynı kaldı. Planlanan 90 sn'lik ikinci deneme ve p95×3 dinamik süre yapılmadı.

**Çözüm:**
- İlk token zaman aşımı sağlayıcı/model başına ölçülen p95×3 olsun (alt sınır 60 sn, üst sınır 300 sn).
- İkinci deneme 90 sn ile yapılsın.
- Ölçüm yoksa mevcut 300 sn kalsın.

---

## C. Modeli yönlendiren komutlar (sistem istemi, `backend/app/agents/prompts.py`)

~~**19.) Sorun:** SYSTEM_CONTRACT'ın "uygulama zorlar" iddiası yanlış.~~ ✅ Yapıldı

Başlık "the app enforces these; calls that break them are refused" diyor. Oysa 6. madde (çalıştır/aç kontrolleri) ve 7. madde (hesabı python ile yap) Sorun 12'den beri zorlanmıyor. Yavaş modeller bu iki kuralı uymak zorunda sanıp her işte fazladan tur harcıyor.

**Çözüm:**
- 6 ve 7. maddeler sözleşmeden çıkarılsın (gerekirse WORK_RULES'a öneri olarak kısa hâli).
- Başlık yalnızca gerçekten zorlanan kuralları kapsasın.
- Test: sözleşmedeki her madde için zorlayan kod noktası var.

~~**20.) Sorun:** CAPABILITIES metni gerçek araçlarla çelişiyor.~~ ✅ Yapıldı
- "doc_template (fill a user's own Word / PowerPoint template)" diyor. Gerçek araç `make_doc` için tasarım şablonu veriyor.
- "system (each starts with today's date and time)" eski. `now` yalnızca `system_info` çıktısında var (`sysinfo.py` ~525).
- hardware_info açıklaması ile NOW_NOTE ifadesi birbirini tutmuyor.

**Çözüm:**
- doc_template satırı aracın gerçek açıklamasıyla aynı olsun.
- system satırı "tarih/saat system_info içinde" diye düzeltilsin.
- NOW_NOTE ile hardware_info metni tek ifadeye bağlansın.

~~**21.) Sorun:** WORK_RULES ağır varsayılanlar dayatıyor.~~ ✅ Yapıldı
- "İstenmese de her zaman tarayıcıda test et … telefon genişliğinde web_screenshot".
- Bellek için "son yanıttan önce önemli olayları kendiliğinden kaydet". Bu, her göreve ek bir `remember` turu ekliyor.

Bu kurallar "fazla kontrol yok" ilkesiyle çelişiyor ve yerel modellerde görev süresini uzatıyor.

**Çözüm:**
- Tarayıcı testi yalnızca web arayüzü üretilen/değiştirilen işlerde ve tek kontrol olarak kalsın; telefon genişliği yalnızca istenirse.
- Bellek kaydı yalnızca kullanıcı bir tercih/karar bildirdiğinde yapılsın; her görev sonunda yapılmasın.

---

## D. Modeli yönlendiren testler ve kanıt

~~**22.) Sorun:** Test komutu tanıma yanlış pozitif veriyor.~~ ✅ Yapıldı

`backend/app/verification/evidence.py` `_RUNNERS` içindeki "py-test-file" deseni `\bpython3?\s+\S*test\S*\.py\b`. Bu desen `python latest.py`, `contest.py` ve `attestation.py` ile de eşleşiyor. Bunlar BLOCKED + "NOT a passing test run" sayılıyor; `unresolved` ayarlanıyor ve "A check of this task still FAILS" notu yanlışlıkla çıkıyor.

**Çözüm:**
- Desen dosya adı sınırına bağlansın: `(?:^|[\\/\s])(test_\w*|\w*_test|tests?)\.py\b`.
- Test: `python latest.py` test sayılmaz; `python test_app.py` ve `python tests.py` sayılır.

~~**23.) Sorun:** Güncellenen testler doğrulanmadı.~~ ✅ Yapıldı (pytest 1072/1072, e2e 58/58 geçti)

Testler Sorun 1–20 beklentilerine göre düzenlendi ama çalıştırılmadı. Etkilenen dosyalar:
- `test_doc_engine`
- `test_stabilization_make_doc`
- `test_verification_engine`
- `test_evren_run_1206`
- `test_round_1121`
- `tests/e2e/mock_llm.py` ve `run_e2e.py`

**Çözüm:** Düzeltmeler bitince tek seferde `pytest` ve e2e çalıştırılsın; kırılanlar düzeltmeyle birlikte ele alınsın.

~~**24.) Sorun:** Testler ölü sezgileri kilitliyor.~~ ✅ Yapıldı

`needs_research`, `VISUAL_ASK` gibi artık kararda kullanılmayan sezgiler hâlâ test ediliyor. Bu, onları silmeyi engelliyor ve "kullanılıyor" izlenimi veriyor.

**Çözüm:** Madde 17 ile birlikte bu testler silinsin. Kullanılan davranışın testi (ör. todo kapanışı) kalsın.

---

## E. Skill, ajan ve araçlar

~~**25.) Sorun:** Büyük skill dosyaları bağlamı dolduruyor.~~ ✅ Yapıldı (genel çözüm: use_skill uzun skill'de ilk bölümleri + kurallar/onay bölümlerini verir, kalanını başlık dizini olarak listeler; part= ile istenen bölüm yüklenir; dosyalar elle yeniden yazılmadı)

Boyutlar:
- `localhost-project.md`: 15,3K karakter
- `mobile-app-test`: 8,4K
- `video-studio`: 6,4K
- `host-commands`: 6,2K
- `google`: 6K
- `flowchart`: 5,5K

Yalnızca `docs` inceltildi. 16K pencereli yerel modellerde tek bir skill bağlamın üçte birini alıyor.

**Çözüm:**
- docs'taki yöntem uygulansın: her skill için tetik, karar kuralları ve araç adları kalsın; örnekler ve açıklayıcı paragraflar `reference` bölümüne alınsın ve yalnızca istenince okunsun.
- Hedef: skill başına ≤ 3K karakter.

~~**26.) Sorun:** `site-test` skill'i yalnızca Playwright MCP'de olan araçları listeliyor.~~ ✅ Yapıldı

Listelenen araçlar: `browser_console_messages`, `browser_press_key`, `browser_take_screenshot`, `browser_fill_form`, `browser_handle_dialog`, `browser_wait_for`. `skill_tools_opened` bunları TOOLS'a göre süzüyor, bu yüzden MCP kapalıyken sessizce hiçbir şey açılmıyor. Model, metinde adı geçen ama olmayan araçları çağırmaya çalışıyor.

**Çözüm:**
- Skill metni iki motorlu yazılsın (çift motor kuralı): yerleşik eşdeğerler (`browser_check`, `web_screenshot` vb.) önce, MCP adları "varsa" diye.
- Skill yüklenirken bulunmayan araç adları metinden çıkarılsın ya da yerleşik karşılığıyla değiştirilsin.

~~**27.) Sorun:** `github.md` adı yerleşik araçla çakışıyor.~~ ✅ Yapıldı

Skill, MCP'nin `search_code` aracından söz ediyor. Yerleşik araç da `search_code`. Model, GitHub araması yerine yerel dosya araması yapıyor ya da tam tersi.

**Çözüm:** Skill metninde MCP aracı tam önekli adıyla anılsın (ör. `github__search_code`). MCP kayıt katmanı, yerleşik adla çakışan MCP araçlarını önekli kaydetsin.

~~**28.) Sorun:** Diğer skill ve araçlarda düzeltme gerekmiyor (bilgi).~~ ✅ Yapıldı (bilgi maddesi; değişiklik gerekmedi)
- `web-to-doc` ve `docs` uyumlu.
- Sorun 18'de kısaltılan `need_tools`, `delete_file` ve `stop` açıklamaları kendi testlerini karşılıyor.

**Çözüm:** Değişiklik yok; madde 25 sonrası skill testleri yeniden çalıştırılsın.

---

## F. Sistem araçları

~~**29.) Sorun:** Belge doğrulama kaydı ile todo uzlaştırması farklı durum sözlüğü kullanıyor.~~ ✅ Yapıldı

`backend/app/verification/engine.py` `apply` (~140–145), make_doc sonucunu `ctx.verifications` içine PARTIAL dahil doğru kaydediyor. Ama madde 1'deki todo/teslim kodu aynı kaydı yalnızca PASS ile okuyor. Yani iki katman aynı sonucu farklı yorumluyor.

**Çözüm:** Madde 1'deki `doc_made` yardımcısı `verification` paketine konsun; engine ve tooling aynı fonksiyonu çağırsın.

~~**30.) Sorun:** Aynı çağrının tekrar notu, başarılı olsa bile tur harcatıyor.~~ ✅ Yapıldı

`tooling.py` ~1206–1228: başarılı bir çağrı 3 kez aynı sonucu verince "the step is done - mark it in the to-do list" deniyor. Ancak madde 2 yüzünden todo kapanışı zaten kanıtsız yapılıyor. Not ile otomatik kapanış birbirini tekrar ediyor ve modele ek bir todo turu yaptırıyor.

**Çözüm:** Madde 2 düzeltilince bu not, ilgili todo maddesini kendisi kanıtla işaretlesin; modelden yalnızca "sonraki açık maddeye geç" istensin.

---

## G. Frontend ve backend uyumu

~~**31.) Sorun:** Olay türleri ve dil anahtarlarında uyumsuzluk yok (bilgi).~~ ✅ Yapıldı (bilgi maddesi; değişiklik gerekmedi)
- Backend'in yaydığı olayların hepsini frontend işliyor: agent, context, delta, done, error, exit, log, reply_mode, reset_text, speed, started, state, step, step_remove, todos.
- `en.json` ve `tr.json` 2782 anahtarla eşit.
- FactoryBoard `stage` anahtarlarını doğru kullanıyor.

**Çözüm:** Değişiklik yok. Madde 6–7'de `context` olayına eklenecek `compress_at` ve `stats.output` alanları için FE/BE birlikte güncellenmeli ve olay sözleşme testine eklenmeli.

---

## H. Başarılı görevin "bitmedi" sayılması (kullanıcı bildirimi, 2026-12-09)

Belirti: Tüm görevler başarılı. Model todo'ları da tamamlandı olarak işaretlemiş. Yine de:
- modele yanlış not gidiyor ("[To-do 1/5 done …]", "açık adımlar var");
- sonunda "Kaldığı yerden devam et" düğmesi ve "Geri al" kartı çıkıyor;
- cevapta "Doğrulanmadı" satırları görünüyor.

Kodda doğrulanan zincir:
1. Tek bir yanlış "açık" kaydı (todo, kontrol ya da durum satırı) oluşuyor.
2. `status` "budget" oluyor.
3. Bunun sonucunda `resumable=True` (devam düğmesi), `undo` kartı (geri al), `modelstats` içinde "partial" kaydı ve korunan checkpoint oluşuyor.

Aşağıdaki maddeler bu zincirin her halkasını ayrı ayrı düzeltir.

~~**32.) Sorun:** Tek bir yanlış açık kayıt, bitmiş görevi "yarım" yapıyor.~~ ✅ Yapıldı

`orchestrator.py` ~2653–2665 ve ~2711–2722:
- Görev sonunda açık bir todo kalırsa (`unresolved_todos`) ya da cevapta "⚠️ Bitmedi" bloğu çıkarsa (`open_warning`), durum `ok` → `budget` yapılıyor.
- `budget` olunca üç şey birden oluyor:
  1. `resumable` true oluyor ve ChatView.jsx ~187'de "Kaldığı yerden devam et" düğmesi çıkıyor.
  2. ~2720'deki `undo` kartı ("Geri al") ekleniyor.
  3. `modelstats.record(..., "partial")` modeli başarısız sayıyor ve checkpoint silinmiyor.
- Başarılı görevde, kullanıcıya dosyalarını geri almayı ve olmayan bir işe devam etmeyi öneriyor.

**Çözüm:**
- "Uyarıyla bitti" için ayrı bir durum eklensin: `status = "ok_warn"`.
- Durum satırı / açık todo yalnızca uyarı olarak gösterilsin; `resumable` ve `undo` yalnızca gerçek yarıda kalmada verilsin: adım sınırı, hata, iptal, döngü kapanışı ya da cevap olmadan bitiş.
- `modelstats` için `ok_warn` başarılı sayılsın.
- Test: kontrol satırı olan ama cevabı yazılmış görevde devam düğmesi ve geri al kartı yok.

~~**33.) Sorun:** Kullanıcı "doğru/tamam" deyince görev "yarım" kaydediliyor.~~ ✅ Yapıldı

`orchestrator.py` ~1162–1174 (`user_ok` → `break`) ve ~938 (`status_block`, `user_ok` iken hemen `""` dönüyor):
- Bu yolda `settle_open_todos` hiç çağrılmıyor.
- Kullanıcı onay verse bile görev sonunda açık maddeler kalıyor (~2654).
- Sonuç: `status = "budget"`, ardından "Kaldığı yerden devam et" + "Geri al" + liste "1/5".

**Çözüm:**
- `user_ok` ile bitişte açık maddeler kapatılsın (`settle_open_todos`) ve durum `ok` kalsın.
- Bu kırılım, madde 10'daki daraltılmış onay algısıyla birlikte uygulansın.

~~**34.) Sorun:** Test todo'su başarısız kaldıktan sonra geçen test onu temizlemiyor.~~ ✅ Yapıldı

`tooling.py` `evidence_todo` (~803–836):
- Başarısız kontrol, "şu an üzerinde çalışılan madde" ya da "son işaretlenen kontrol maddesi" (`cur or claimed[-1]`) üzerine `verify="failed"` yazıyor.
- Sonra geçen test yine `cur or claimed[-1]` seçiyor. O sırada `in_progress` olan başka bir madde (ör. "fix" türü) seçiliyor ve "failed" işaretli madde hiç temizlenmiyor.
- `todo_states` (~855–866) bu yüzden modelin tamamladığı maddeyi görev sonunda yeniden "pending" yapıyor ve liste "1/5 açık" gösteriyor.
- Aynı sorun, `superseded_failure` ile geçersizleşmiş eski hatalarda da var: durum satırı bu hatayı yok sayıyor ama todo bayrağı kalıyor. İki katman birbiriyle çelişiyor.

**Çözüm:**
- Maddeye bayrak yerine başarısız kontrolün kimliği yazılsın (`failed_check = check.t`).
- `todo_states`, maddeyi yalnızca bu kontrol hâlâ `run.evidence.open_failures()` içindeyse ve `superseded_failure` değilse yeniden açsın.
- Böylece todo ve durum satırı aynı kaynaktan karar verir.
- Test: test başarısız → düzeltme → başka bir komutla geçen test → madde tamam kalır.

~~**35.) Sorun:** Farklı komutla geçen test, eski başarısızlığı kapatmıyor.~~ ✅ Yapıldı

`evidence.py` `open_failures` (~235–247): bir FAILED kayıt yalnızca **aynı runner** adıyla geçen bir koşuyla kapanıyor. Örnekler:
- `python test_app.py` (py-test-file) başarısız, sonra `python -m pytest test_app.py` (pytest) geçti.
- `npm test` başarısız, sonra `npx jest` geçti.

Her iki örnekte de ilk hata sonsuza kadar açık kalıyor. Sonuç: "⚠️ Bitmedi: başarısız kontrol: python test_app.py", ardından madde 32'deki zincir. Zayıf modellerin ilk denemesi çoğunlukla tam bu biçimde oluyor.

**Çözüm:**
- Runner aileleri tanımlansın: `{py-test-file, pytest, unittest}`, `{npm-test, jest, vitest, mocha, node-test}`, `{gradle-test}` …
- Aynı aileden, aynı dosyaları (ya da tüm paketi) kapsayan geçen bir koşu eski hatayı kapatsın.
- Test: iki örnekte de durum satırı boş.

~~**36.) Sorun:** Kapanan todo listesi gerçek işaretlemeleri de reddediyor, ama modele "todo advance=true" demeye devam ediyor.~~ ✅ Yapıldı

- `tooling.py` `todo_noop` (~273–282): iki "değişiklik yok" çağrısından sonra liste kapanıyor (`todo_closed`).
- Kapanınca, ~1560'ta sonraki **gerçek** `done=[3]` / `advance=true` çağrıları da uygulanmadan "liste kapalı" diye geri dönüyor.
- `orchestrator.py` ~2407 aynı kapatmayı yapıyor.
- Aynı anda `tooling.py` ~1051'deki `todo_line`, her araç sonucunun sonuna "[To-do 1/5 done; now: X. When this item is finished: todo advance=true …]" eklemeye devam ediyor.

Model bir yandan "todo'yu çağırma", bir yandan "advance=true yap" duyuyor. İşaretlemesi reddediliyor ve 1/5'te kalan listeyi görüp işi yeniden yapıyor.

**Çözüm:**
- Kapalı liste yalnızca listenin yeniden yazılmasını ve boş çağrıları reddetsin; `done` / `advance` sessizce uygulansın.
- `todo_closed` iken `todo_line` eklenmesin; ya da yalnızca "liste uygulamada; sıradaki iş: X" desin, todo çağırmayı istemesin.
- `todo_line` sayısı `todo_states` ile aynı kaynaktan hesaplansın.

~~**37.) Sorun:** Modelin gördüğü "1/5" sayısı, uygulamanın geri kalan işaretlemesini yansıtıyor.~~ ✅ Yapıldı

`continuity.py` `todo_line` (~777–785), `run.todos` durumunu doğrudan veriyor. Madde 1 (PARTIAL belge işaretlenmiyor), 34 ve 36 yüzünden bu liste gerçeğin gerisinde kalıyor. Model "1/5 done" görüp biten adımı yeniden yapıyor. Kullanıcı da arayüzde aynı yanlış sayıyı görüyor.

**Çözüm:** Madde 1, 34 ve 36 düzeltildikten sonra `todo_line`, arayüzdeki `TodoList` ve görev sonu kararı tek fonksiyondan (`todo_states`) beslensin. Kaynak test: üçü aynı sayıyı verir.

~~**38.) Sorun:** Sistem istemi ve notlar, başarılı cevaba "Doğrulanmadı" listesi yazdırıyor.~~ ✅ Yapıldı
- `prompts.py` ~42–43: "what still fails or was not checked is said plainly in the answer".
- `tooling.py` ~1604: "give the final answer (say what was not verified)".

Testi olmayan işlerde (belge, sayfa, çeviri, araştırma) model her cevaba "Doğrulanmadı: …" bölümü ekliyor. Kullanıcı bunu uygulamanın hatası sanıyor. Model de kendi işinden şüphe edip fazladan kontrol turu yapıyor.

**Çözüm:**
- İki metin şöyle değişsin: "yalnızca bir araç sonucunun gösterdiği başarısızlığı yaz; kontrol edilecek bir şey yoksa doğrulama bölümü yazma".
- Ölü anahtarlar silinsin: `ai_status_verify_unverified` ve `ai_status_open_items` (en/tr).

~~**39.) Sorun:** Model işi bitirip boş son tur verince "devam et" isteniyor.~~ ✅ Yapıldı

`orchestrator.py` ~2624–2635: son tur boşsa, tüm todo'lar tamam olsa bile cevap "Model son cevabı yazmadan durdu … devam etmesi için \"devam et\" yazın" oluyor. Kullanıcı bitmiş işe devam komutu veriyor; model işi baştan tekrarlıyor.

**Çözüm:**
- Tüm maddeler tamam ve `deliverables_ready` ise, uygulama kendi kayıtlarından kısa bir bitiş özeti yazsın: yapılan dosyalar, geçen kontroller. "Devam et" önerilmesin.
- "Devam et" yalnızca açık iş varken gösterilsin.

~~**40.) Sorun:** Döngü kapanışı, işi bitmiş görevi de "yarım" yapıyor.~~ ✅ Yapıldı

`orchestrator.py` ~1966–1970: `tools_off` ile bitişte `closed_by` `same_calls_6x` / `bookkeeping_only` / `task_budget` ise, iş tamamen bitmiş olsa da durum `budget` oluyor. Örnek: model işi bitirip yalnızca bir durum sorgusunu tekrarladı (`repeat_ok`). Sonuç: devam + geri al.

**Çözüm:** Kapanış nedeni ne olursa olsun, `deliverables_ready` true ve açık başarısızlık yoksa durum `ok_warn` olsun (madde 32). `budget` yalnızca iş gerçekten eksikse verilsin.

---

## Önerilen uygulama sırası

0. **Başarılı görev "bitmedi" zinciri (H):** 32, 33, 35, 34, 36, 37, 38, 39, 40. Kullanıcının en çok gördüğü hata; 1 ve 2 ile birlikte uygulanmalı.
1. **Senkron çekirdek:** 1, 29, 2, 30. Todo donması ve sahte "tamam" en çok yanıltan sorunlar.
2. **Factory:** 3, 4, 5.
3. **Notlar:** 10, 11, 16, 13, 14, 15, 12, 17.
4. **Sistem istemi:** 19, 20, 21.
5. **Kanıt ve testler:** 22, 24.
6. **Skill'ler:** 26, 27, 25.
7. **Bağlam sayaçları:** 6, 7, 8, 9.
8. **Zaman aşımı:** 18.
9. **Son adım:** 23. Tüm `pytest` ve e2e bir kez çalıştırılsın; sonuçlar bu dosyanın altına işlensin.

Her değişiklik TR + EN (`languages/*.json`) ile birlikte yapılmalı; kodda sabit Türkçe metin bırakılmamalı.

---

## Uygulama notları (2026-12-09)

Plandan sapan ya da ek bilgi gerektiren noktalar:

- **32:** Ayrı bir `ok_warn` durumu yerine durum `ok` kalıyor ve mesaja `meta.warn = true` ekleniyor. Böylece frontend ve istatistiklerde yeni bir durum değeri gerekmedi. Söz verilen dosya diskte yoksa (`not_delivered`) görev, gerçekten eksik iş olduğu için hâlâ "budget" sayılıyor; devam ve geri al yalnızca bu durumda çıkıyor.
- **2:** Açık maddeler, görev sonunda "Bitmedi / teslim edilmedi / çözülmedi" uyarısı yoksa kapatılıyor (`settle_ok`). Önerilen `deliverables_ready` kullanılmadı, çünkü diskte dosya da istiyor; araştırma görevlerinde unutulan işaretler yine "1/5" kalıyordu.
- **10:** Onay ve dolgu kelimeleri koddan çıkarılıp `backend/app/agents/intents.json` dosyasına (`approve`, `approve_filler`) taşındı. `languages/*.json` dosyalarına konmadı: dil çeviri işi sözlük değerlerini düz metne çevirdiği için oradaki bir sözlük yeni dillerde bozulurdu.
- **25:** Altı skill dosyası elle yeniden yazılmadı; tüm skill'ler için genel bir kural eklendi. 3,2K karakteri aşan bir skill, `use_skill` ile yüklenince ilk bölümleriyle ve kural / "önce sor" bölümleriyle birlikte geliyor; kalan bölümler başlık dizini olarak listeleniyor ve `part=` ile istenen bölüm yükleniyor. Örnek: localhost-project 13,6K → 3,3K.
- **12:** İlk hatada web araması notu ve web grubunun açılması kaldırıldı. Aynı hata tekrarlanınca verilen öneri yerinde kaldı.
- **18:** İlk token süresi bulut modellerde ölçülen beklemelere bağlandı: son 30 beklemenin p95 değerinin 3 katı, en az 60 sn, en fazla ayardaki süre. Sessiz kalan bir istekten sonraki deneme en fazla 90 sn bekliyor. Yerel modellerde değişiklik yok.
- **Testler:** Yeni dosya `tests/test_plan_20261209.py`. Güncellenen testler: `test_doc_images`, `test_doc_title_order`, `test_round_20261206b`, `test_doc_engine` (UNVERIFIED belge artık "yapıldı" sayılıyor), `test_round_1121` (VISUAL_ASK kaldırıldı). Testi kırık olan ve düzeltilen iki eski sorun: need_tools açıklamasında memory/mcp grupları ve docs skill metnindeki `doc_template` adı.
- **Canlı test yapılmadı.** Bundan sonraki adım, gerçek bir modelle (EVREN auto) bir sayfa / belge görevinde son mesajda "Kaldığı yerden devam et" ve "Geri al" çıkmadığını ve listenin 5/5 bittiğini görmek.
