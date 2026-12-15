# KV önbellek planı: uygulama ve test bulguları (2026-12-10)

Plan: [KV_ONBELLEK_PLANI_2026-12-10.md](KV_ONBELLEK_PLANI_2026-12-10.md)

Durum (güncelleme, 10 Aralık akşam): Katman 1, 1.4 ve Katman 3 (llama-server) uygulandı. B1–B12'nin hepsi kapandı; B3, B8, B9 ve B12 canlı ölçümle bulunan nedenlere göre düzeltildi (§3). B11'in ekran kartı yolu da ölçüldü: Vulkan derlemesi bu makinede (RX 580) toplamda yavaş, varsayılan CPU derlemesi kalıyor.

---

## 1. Yapılanlar

| Madde | Ne değişti | Dosya | Kimleri etkiler |
|---|---|---|---|
| 1.1 + 1.2 | Sistem istemi ikiye bölündü. **Sohbet boyu sabit kısım** sistem mesajında kalır: kimlik, kurallar, yetenek haritası, ajanlar, çekirdek araçlar, skill listesi. **Görev bağlamı** görevin kendi isteğinin önüne konur ve görev boyunca yerinden oynamaz: MCP bölümü, açılan araç grupları, konu kuralları, saat/ortam, kullanıcı kuralları, bellek, dosya ağacı, ledger, aktif skill, plan, dil kuralı ve sağlayıcı süre notu. Görev bağlamı veritabanına yazılmaz. | `prompting.py` (`TASK_SPLIT_MARK`, `split_prompt`, `split_mode`, `with_task_context`), `orchestrator.py` | Varsayılan yalnız **yerel** modeller. Ayar: `context.task_context` = `local` / `all` / `off` |
| 1.3 | İstekle giden `keep_alive` 10 dakikadan **30 dakikaya** çıktı. Model yüklüyken boş RAM %8'in altına düşerse 10 dakika kalır. Önerilen profil uygulanmışsa o profilin değeri geçerli. | `llm/providers.py` | Yalnız Ollama |
| 1.4 | Yerel sohbetin geçmiş özetini, kurulu bir bulut yan model varsa (sohbet başlıklarını yazan model) o yazar. Yan model hata verirse (kota, ağ) özet yine yerel modelle yazılır. Ayar: `context.local_summary` = `side` (varsayılan) / `local`. | `history.py` (`summary_model`, `compress`) | Yalnız yerel sohbetler. Bulut sohbetler eskisi gibi kendi modeliyle. |
| 3 (yeni) | llama.cpp `llama-server` yerel sağlayıcı olarak eklendi (`llamacpp`, varsayılan kapalı, Ayarlar > Sağlayıcılar). Ollama'nın indirdiği GGUF dosyalarını kullanır; yeniden indirme yok. Her sohbetin KV önbelleği sohbet değişince diske yazılır, sohbete dönünce geri okunur. Ayrıntı §6. | `llm/llamacpp.py` (yeni), `providers.py` (`LlamaCppProvider`, `timings`), `router.py`, `orchestrator.py` (`CURRENT_CHAT`), `main.py`, `SettingsView.jsx`, `languages/*.json` | Yalnız bu sağlayıcı seçilince. Ollama, bulut ve Cline benchmark'ı değişmez. |
| 1.5 | Her görevin ilk isteğinde önceki görevle karşılaştırma yapılır. Sonuç trace'e yazılır: `cache` = `first` / `model` / `system` / `tools` / `history` / `ok` ve kaç mesajın aynı kaldığı. Trace'in tur satırlarına `cached_tokens` / `fresh_tokens`, `timing` alanına `first_turn_cache` eklendi. | `agents/cachediag.py` (yeni), `streaming.py`, `trace.py`, `runstate.py` | Tüm modeller, ama yalnız kayıt amaçlı (modele giden hiçbir şey değişmez) |
| 1.6 (yeni) | Yerel modelde geçmiş penceresi her görevde 1 mesaj kaymıyor, **6 mesajlık adımlarla** kayıyor (12–17 mesaj). Böylece pencerenin başı 3 görev boyunca aynı kalıyor. | `history.py` (`history_step`, `_history(stepped=)`) | Yalnız yerel. Bulut eskisi gibi tam 30 mesaj (testle doğrulandı) |
| 1.7 (yeni) | Native araç çağrısı yapan yerel modelde, bir sonraki görev önceki görevin araç listesiyle **aynı sırada** başlıyor. Ollama araç tanımlarını geçmişten önce koyduğu için liste değişince tüm sohbet yeniden okunuyordu. Sohbet özeti çıkınca liste sıfırlanıyor. | `orchestrator.py` (`LOCAL_OFFER`) | Yalnız yerel + native araç |


## 2. Testler

- Yeni test dosyası `tests/test_kv_cache_plan.py`: 8 test (bölme, görev bağlamının yeri, saatin sabit kısımda olmaması, teşhis nedenleri, adımlı pencere, bulut penceresinin değişmemesi, keep_alive).
- **Tüm test takımı (yeni testler ve bulut kısıtı dahil): 1137 test geçti.**

### Sahte yerel modelle ölçüm

Uygulama gerçek haliyle çalıştırıldı, istekler her şeyi kaydeden sahte bir yerel sunucuya gitti. Aynı sohbette 10 görev, her biri bir dosya yazdı; yani dosya ağacı ve ledger her görevde değişti. Ölçülen şey, her görevin ilk isteğinin **önceki görevin ilk isteğiyle baştan itibaren aynı kalan** kısmı. Ollama'nın KV önbelleğinden yeniden kullanabileceği kısım tam olarak bu.

| Görev | Eski (`off`): sistem mesajı | Eski: kırılma nedeni | Yeni (`local`): sistem mesajı | Yeni: kırılma nedeni |
|---|---|---|---|---|
| 2 | 13.038 karakter (değişiyor) | `system` | 10.189 (sabit) | `ok`, 0 mesaj |
| 5 | 13.357 | `system` | 10.189 | `ok`, 6 mesaj |
| 9 | 13.757 | `system` | 10.189 | `ok`, 14 mesaj |
| 10 | 13.970 | `system` | 10.189 | `history` (pencere planlı olarak kaydı) |

- **Eski davranışta** sistem mesajı her görevde değişiyor ve önbellek tam orada kırılıyor. Yeniden okunan kısım geçmiş uzadıkça büyüyor: 2. görevde 3.875 karakter, 10. görevde 5.866 karakter. Testteki mesajlar çok kısaydı; gerçek bir sohbette bu, geçmişin tamamı yani binlerce token demek.
- **Yeni davranışta** her görevde yeniden okunan kısım sabit kalıyor (~4.000 karakter, yaklaşık 1.000 token). Bu kısım önceki görevin isteği ve cevabı, yeni görev bağlamı ve yeni istekten oluşuyor; geçmiş ne kadar uzarsa uzasın büyümüyor.
- **Görev içi turlarda** iki modda da önceki istek %100 yeniden kullanılıyor, yani bölme mevcut davranışı bozmadı.
- **1.5 teşhis kaydı** trace'lerde doğru çıkıyor: eski davranışta 9/9 görev `system`, yenide 8 görev `ok` ve 1 görev `history`.

Betikler ve ham sonuç: `eval/kv-cache/` (`live_fake.py`, `fake_local.py`, `diffreq.py`, `withintask.py`, `live_kv.py`, `load_bench.py`, `fake_result_2026-12-10.json`; bulgu turu: `adhere.py` + `adhere_*_2026-12-10.json` (B4), `think_switch_probe.py` (B8, doğrudan Ollama), `wirediff.py` (ardışık istek gövdelerinin ayrıldığı yer)).

## 3. Bulgular

- [x] **B1 — RAM yetmediği için canlı test yapılamadı.** *(Çözüldü: yeniden başlatma sonrası paged pool 0,6 GB, boş RAM 25,5 GB; test §5'te.)*
  **Sorun:** Windows'un paged pool alanı **5,6 GB** (normalde 1 GB'ın altında). Toplam 31,8 GB RAM'in yalnız 18–19,6 GB'ı boş. Cyber Coder ağırlıklar için 22 GB artı güvenlik payı istiyor ve uygulamanın RAM koruması modeli yüklemedi (`no_memory`). Koruma doğru çalıştı; zorla yüklemek 0xBE mavi ekran riskini geri getirir. Muhtemel neden aynı günkü 1,5 milyon dosyalık E:→D: taşıması (NTFS kayıtları). İşlemlerin toplam belleği yalnızca 6,8 GB.
  **Çözüm:** Bilgisayarı yeniden başlatıp paged pool'un düştüğünü kontrol etmek, sonra canlı testi çalıştırmak: `eval/kv-cache/live_kv.py "ollama:cyber-coder-uncensored:latest" <çıktı.json> off,local`. Test, her görevin ilk turunda `cached_tokens` / `fresh_tokens` / `prefill_ms` değerlerini eski ve yeni davranış için yan yana verir.

- [x] **B2 — 2.1 (model yükleme süresi, Windows önbelleği) ölçülemedi.** *(Ölçüldü.)*
  **Sonuç:** `load_bench.py`: Ollama `load_duration` sıcak 21,4 / 20,9 sn, 56,6 GB başka dosya okunduktan sonra (soğuk) 22,6 sn. Fark %8. Yüklemeyi NVMe değil CPU tarafı (bellek kopyası) belirliyor. Windows önbelleğini yönetmek (2.1) kazanç getirmez; madde kapatıldı. llama-server'da `-lm none` ile yükleme + ilk istek 82,6 sn sürdü (§7); bunun ~20 sn'si yükleme.

- [x] **B3 — Görev bağlamının her görevdeki maliyeti.** *(Çözüldü.)*
  **Sorun:** Görev bağlamı her yeni görevde ~760 token olarak yeniden okunuyordu (ölçüm: ortam 156, "This computer" 218, bellek 117, ledger 200, dosyalar 16, dil 43). Bunun yarısından çoğu sohbet boyunca değişmiyor.
  **Çözüm (uygulandı):** `prompting.stable()` / `clocked()`: makine bilgisi, kullanıcı kuralları ve saat dışındaki ortam bölümü, bölme açıkken sabit sistem mesajının sonuna taşınıyor; saat görev bağlamında `# Date` satırı olarak kalıyor. Görev bağlamı **758 → 304 token**. Bölme kapalıyken (bulut, `off`) istem bayt bayt eskisi gibi (testle doğrulandı). Bellek notları görev bağlamında kaldı: canlı testte uygulamanın kendi olay kayıtları belleği neredeyse her görevde değiştirdi; sabit kısımda olsaydı her görevde önbelleği baştan kırardı. Not: makine bilgisi uygulama açıldıktan sonra bir kez değişebiliyor (araç taraması bitince "composer" eklendi); bu, açılıştan sonraki ilk görevde tek seferlik bir kırılma.

- [x] **B4 — Modelin talimatlara uyumu ölçülmedi.** *(Ölçüldü: düşüş yok.)*
  **Sorun:** Kurallar, plan ve aktif skill sistem mesajında değil, kullanıcı isteğinin önünde gidiyordu. Bazı modeller sistem dışındaki talimatlara daha az uyabilir.
  **Ölçüm:** Eski mağaza/çeviri düzeneği 9 Aralık'ta depodan kaldırıldığı için aynı sohbette 4 görevlik bir uyum testi yazıldı. Görevler: dosya oluştur, satır say, satır ekle, Python yazıp çalıştır. Kullanıcı kuralı (Ayarlar > kurallar): "her cevabın son satırı `-- AIIQ`". Her görevde iş doğru mu, kural uygulanmış mı, cevap Türkçe mi diye bakıldı. Cyber Coder, Ollama: `off` 4/4 iş, 4/4 kural, 4/4 Türkçe; `local` 4/4, 4/4, 4/4. EVREN bulut modeli olduğu için varsayılan `local` modda bölme ona uygulanmıyor, ölçülmedi. Not: B3'ten sonra kullanıcı kuralları bölme açıkken de sistem mesajında.

- [x] **B5 — 1.4: yan çağrılar için karar gerekiyor.** *(Karar verildi ve uygulandı: yan model özetler, varsayılan açık; `context.local_summary = local` ile kapanır.)*
  **Sorun:** Kalan tek yan çağrı, sohbet uzayınca yapılan geçmiş özeti; yerel ana modelle çalışıyor. Özet geçmişi zaten yeniden yazdığı için önbellek nasılsa kırılıyor, kayıp yalnızca özetin kendi prefill süresi. Bu çağrıyı bir bulut "yan model"e vermek hızlandırır, ama yerel sohbetin içeriğini buluta gönderir.
  **Çözüm:** Kodu değiştirmedim. İstenirse bir ayar eklenebilir: "Yerel sohbetlerin özetini yan modele yaptır" (varsayılan kapalı).

- [x] **B6 — Katman 3 (llama-server ile KV'yi diske kaydetme/yükleme) uygulanmadı.** *(Uygulandı, §6–§7.)*
  **Sorun:** `llama-server` uygulamada yok; çalıştırılabilir dosyasının indirilmesi gerekiyor. Bu indirme senin onayını gerektiriyor.
  **Çözüm:** Onay verilirse ayrı bir sürüm olarak, plandaki 3.1–3.4 maddeleriyle yapılır. Önce B1 sonrası canlı ölçümle Katman 1'in kazancı görülürse, Katman 3'ün gerekliliği daha net değerlendirilir.

- [x] **B7 — Tur sonu temizliği yapılmadı.** *(Yapıldı: v1.2.0 CHANGELOG TR/EN, sürüm, README, PROJECT_STATE, `data/` + `chat/` temizliği, `AI_IQ_300_v1.2.0.zip`.)*

- [x] **B8 — Ollama, Cyber Coder'da önceki istemi çoğu zaman yeniden kullanmıyor.** *(Nedeni bulundu ve çözüldü.)*
  **Önceki tahmin yanlıştı:** Düşünme metnini geri göndermenin etkisi yok. Doğrudan Ollama ölçümünde iki durumda da 2. tur önekten okundu (1,1 sn).
  **Gerçek neden:** Uygulama yerel modelde 1. turda düşünmeyi açık bırakıp sonraki turlarda `think=false` gönderiyor. Bu modelin şablonu düşünme kapalıyken sistem metninin **ilk cümlesini** değiştiriyor ("Answer directly, after thinking" → "Answer directly and concisely"). İstek gövdeleri kaydedilip karşılaştırıldı: görev içi istekler bayt bayt uzuyor, değişen tek şey `think`. Bu turlar 21–22 sn, `think` değişmeyen turlar 2 sn sürüyor. Aynı şey görev başında da oluyor (önceki görevin son turu kapalı, yenisinin ilk turu açık).
  **Çözüm (uygulandı):** `learning.learn_think_switch()`: uygulama her model için ilk düşünme değişiminde, değişen turun okuma süresini bir sonraki (yine kapalı) turunkiyle karşılaştırıyor. 8 sn'den uzun ve 4 katından fazlaysa model `data/think_switch.json` içine `breaks: true` olarak yazılıyor ve o modelde düşünme turlar boyunca açık kalıyor. Bozmayan modellerde davranış aynı. Canlı: Ollama/Cyber Coder `breaks: true` (21,6 sn'ye 2,0 sn); sonraki görevlerde 2. turlar 21 sn → 5,4 / 1,7 sn. llama.cpp/Cyber Coder `breaks: false` (1,6 sn'ye 2,9 sn), orada değişim önbelleği bozmuyor. Tur kayıtlarında `think_off` alanı var.

- [x] **B9 — Eski modda (`off`) 4. görev döngüye girdi.** *(Çözüldü.)*
  **Sorun:** Model 60 tur boyunca her turda aynı 23 token'ı yazdı; hiçbir araç çalışmadı, adım kaydı yok. Ham çıktı kaydedilerek aynı 4 görev yeniden koşuldu: döngü tekrarlamadı (4. görev 2 turda "2 satır"), yani rastgele. Asıl açık, hiçbir korumanın onu durdurmamasıydı. Mevcut "aynı çağrılar" koruması yalnız çalışan araç çağrılarını sayıyor.
  **Çözüm (uygulandı):** `orchestrator.py`: art arda 3 turda aynı ham çıktı gelirse araçlar kapanıyor (model cevaba zorlanıyor), 6. turda görev `same_output_loop` notuyla bitiyor (`ai_note_same_output`, TR/EN). Sahte modelle uygulamada denendi: aynı `todo` çağrısı 3 turda, aynı `read_file` 4 turda durdu (eskiden en az 8 tur), sunucu hatası yok.

- [x] **B10 — Model "okuyorum" deyip araç çağırmadan bitirdi, uygulama bunu cevap saydı.**
  **Sorun:** llama-server'daki ilk testte, sohbete dönüş görevinde Cyber Coder yalnız "`notes.txt` dosyasını okuyorum." yazıp durdu. Duyuru denetimi bu fiili tanımıyordu; Türkçe listede yalnız oluştur/yaz/ekle/kur/başla/geç/düzenle/devam et vardı, İngilizcede "reading/checking" yoktu.
  **Çözüm (uygulandı):** `checks.py`: ANNOUNCE'a oku/incele/bak/kontrol et/çalıştır/test et/güncelle/indir/ara, PROMISE'a reading/checking/opening/running/looking at eklendi. Yanlış pozitif örnekleri ("2 satır var", "okudum", "çalıştırdım", "Anlıyorum") testte geçmiyor. Ayarlı tekrar testte aynı görev doğru bitti.

- [x] **B11 — llama.cpp'nin prompt okuma hızı bu modelde Ollama'nın yarısı.** *(İşlemci ve ekran kartı yolu ölçüldü; CPU derlemesi kalıyor.)*
  **Yeni ölçüm:** llama-bench, `-ub` 512 / 1024 / 2048 × 6 / 12 iş parçacığı: toplu işleme boyutunun etkisi yok (±1 t/s); 12 iş parçacığı 78 t/s, 6 iş parçacığı 70–72 t/s. Uygulamanın varsayılanı (`-tb` = mantıksal çekirdek) zaten en iyisi. İşlemcide ayarlanacak bir şey kalmadı.
  **Sonuç:** B12 sonrası llama.cpp, çok görevli sohbette Ollama'dan hızlı: aynı 4 görev 83 (yükleme dahil) / 31 / 43 / 28 sn; Ollama 45 / 66 / 67 / 30 sn. Okuma hızını artırmak için kalan tek yol llama.cpp'nin Vulkan derlemesiydi; aşağıda ölçüldü.
  **Vulkan ölçümü (onaylı indirme, b13146 `win-vulkan-x64`, geçici klasörde; `-p 1024 -n 32 -fa on -ctk/-ctv q8_0 -t 12`):**

  | Düzen | Okuma t/s | Yazma t/s |
  |---|---:|---:|
  | CPU derlemesi (bugünkü varsayılan) | 83 | **22,1** |
  | Vulkan, ağırlıklar CPU'da (`-ngl 0`) | 81 | 2,8 |
  | Vulkan, uzmanlar CPU'da (`-ngl 99 -ncmoe 99`) | 94 | 8,4 |
  | aynısı, `-ub 2048` | 115 | 8,2 |
  | Vulkan, 30 katmanın uzmanı CPU'da (`-ncmoe 30`) | **198** | 8,9 |
  | aynısı, 6 iş parçacığı | 191 | 8,9 |
  | `-ncmoe 24` | — | 8 GB'a sığmadı |

  **Sonuç:** Ekran kartı okumayı 2,4 kat hızlandırıyor ama yazmayı 22'den 9 t/s'ye düşürüyor; iş parçacığı sayısı fark etmiyor, darboğaz kartın kendisi (fp16 ve int-dot yok). B12'den sonra bir görev başında taze okunan istem 700–900 token; tur başına yazılan çıktı yüzlerce token. Örnek görev (3.000 token taze okuma + 1.500 token çıktı): CPU ≈ 36 + 68 = 104 sn, Vulkan ≈ 15 + 168 = 183 sn. Vulkan yalnız önbelleksiz ilk istekte öne geçiyor (8.000 token + 300 çıktı: 110'a karşı 74 sn); onu da llama.cpp'nin diskten KV geri yüklemesi zaten 1 sn'ye indiriyor. Karar: bu makinede CPU derlemesi kalıyor; kurulum betiği `--variant vulkan` seçeneğini zaten sunuyor (fp16'lı yeni kartlarda sonuç farklı olabilir). Uygulama `-ngl` / `-ncmoe` göndermiyor; GPU desteği ayrı bir iş.
  **İlk ölçüm (eski metin):**
  **Sorun:** llama-bench (i5-12400F, Cyber Coder Q4_K_M): mmap ile 60, RAM'e yükleyerek 76, 12 iş parçacığıyla 87 token/sn. Ollama aynı makinede ~150 token/sn okuyor (kendi Go motoru). Üretim hızları denk (21–22 vs 19). Yeniden kullanım sayesinde görevler yine de daha hızlı bitiyor (§7), ama hiç önbelleği olmayan ilk istek daha yavaş (3.266 token: 48 sn / Ollama 21,5 sn).
  **Çözüm:** Varsayılanlar ölçüme göre ayarlandı: `-lm none` (RAM'e yükleme), `-t` fiziksel çekirdek, `-tb` mantıksal çekirdek. llama.cpp yeni sürümlerinde hız artarsa Ayarlar'daki Güncelle düğmesi yeni derlemeyi indirir. Kısa sohbetlerde Ollama, uzun ve gidip gelinen sohbetlerde llama.cpp seçilmesi önerilir.

- [x] **B12 — Görev bağlamı önceki görevin isteğinden ayrılıyor.** *(Çözüldü; Ollama'da hibrit modelde sınır var.)*
  **Sorun (ölçümle düzeltildi):** Maliyet "~1.200 token" değil, hibrit modelde **istemin tamamı**. Ollama ve llama.cpp hibrit modeli yalnız önceki bir istemin bittiği yere geri sarabiliyor. Önceki istek geçmişte bağlamsız (ve hatırlatmasız, çalışma belleği notsuz) durunca istem o isteğin ortasında ayrılıyor ve her şey baştan okunuyor (Ollama'da görev başı 20–28 sn).
  **Çözüm (uygulandı):** `history.save_sent_request()`: yerel + bölme açıkken görevin 1. turunda modele giden istek, gönderildiği haliyle mesajın `meta.sent` alanına yazılıyor; yerel geçmiş (`_history(stepped=True)`) onu aynen kullanıyor. Bulut geçmişi ve arayüz değişmiyor (`/messages` cevabından çıkarılıyor). Bedeli: geçmişte görev başına ~300–500 token.
  **Canlı:** Görev başında istem artık önceki görevin 1. tur isteminin sonuna kadar bayt bayt aynı. llama.cpp'de görev başı yeniden kullanım 3.274 / 4.000 / 4.935 token, yeni okunan 730–939 token. **Ollama'da hibrit modelde fayda yok:** Ollama yalnız son durumu tutuyor; birkaç tur önceki bir noktaya geri saramıyor, görev başı yine 20–40 sn. Üstelik B4 testinde uzun istekler orada yalnız maliyet çıkardı (4. görevin istemi 4.202 yerine 5.787 token). Bu yüzden saklanan istek yalnız geri sarabilen sunucuda kullanılıyor: `router.context_info` → `rewind` (Ollama'nın `/api/show` model bilgisinde `*.ssm.*` / `*.full_attention_interval` varsa hibrit → `rewind: false`; llama.cpp, LM Studio ve hibrit olmayan Ollama modelleri `true`). Gerçek modellerde denetlendi: Cyber Coder hibrit, GLM 4.7 Flash değil. Öneri: Cyber Coder gibi hibrit modellerde çok görevli sohbetlerde llama.cpp sağlayıcısı.

## 4. Cline benchmark'ı ve bulut modelleri

- Benchmark'ın varsayılan modelleri NVIDIA bulut modelleri (550B, 120B). 1.1, 1.3, 1.6 ve 1.7 bulut modellerinde devreye girmez; 1.5 yalnızca trace'e alan ekler.
- Trace'e yeni alanlar eklendi, mevcut alanlar değişmedi. Puanlama betikleri etkilenmez.
- Cline tarafına dokunulmadı.
- 1.4 ve Katman 3 yalnız yerel modellerde devreye girer. `providers.py`'deki `timings` okuması yalnız bu alanı gönderen sunucularda (llama-server) çalışır; bulut cevaplarında bu alan yok.
- **Tek istisna B10:** duyuru denetimi (`checks.py`) tüm modeller için ortak. "X'i okuyorum / I'm reading X" ile biten, araç çağrısız kısa cevaplar artık "bitti" sayılmıyor, model devam etmeye yönlendiriliyor. Bu bulut modellerini de etkiler, ama yalnız bu yanlış bitiş durumunda.

## 5. Canlı test: Ollama (yeniden başlatma sonrası, RAM koruması kapalı)

Model `ollama:cyber-coder-uncensored:latest`, pencere 16K, aynı sohbette 4 görev. Koruma yalnız testin geçici `settings.json`'unda kapatıldı (`local_guard.enabled: false`), gerçek `data/` klasörüne dokunulmadı. Ham sonuç: `eval/kv-cache/live_kv_result_2026-12-10.json`.

| Görev | Eski (`off`) süre | Eski: ilk tur prefill | Yeni (`local`) süre | Yeni: ilk tur prefill | Yeni: teşhis |
|---|---|---|---|---|---|
| 1 notes.txt oluştur | 114,8 sn (21 sn model yükleme dahil) | 62,4 sn | 52,1 sn | 21,6 sn | `first` |
| 2 satır ekle | 66,1 sn | 29,4 sn | 66,9 sn | 27,9 sn | `ok` |
| 3 todo.md | 78,3 sn | 35,0 sn | 91,8 sn | 34,9 sn | `ok` |
| 4 satır say | **60 adım sınırı** (234 sn, döngü) | 45,8 sn | 82,6 sn, doğru ("2 satır") | 36,3 sn | `ok` |

- Görevlerin hepsi yeni modda doğru tamamlandı (4/4); eski modda 3/4.
- Ama Ollama'da yeni mod hız kazandırmadı: önek bizim tarafta aynı olsa da Ollama bu modelde yeniden okuyor (B8).

## 6. Katman 3: nasıl çalışıyor

- **Kurulum:** `backend/llamacpp_setup.py` llama.cpp'nin resmi GitHub sürümünü (`bNNNNN` etiketleri; "latest" etiketi derleme değil) platforma göre indirir: Windows cpu-x64/arm64, Linux ubuntu, macOS. `data/bin/llama.cpp/` içine açar, `--version` ile çalıştığını doğrular, sonra eskisinin yerine koyar. Kurulu derleme: b13145, 24,5 MB zip, açılınca 64 MB. MSI yok, yönetici izni yok.
  - `installer.py`: yeni `llamacpp` adımı tüm profillerde var (çekirdek küme). Hata verirse uyarı olarak geçer, Ollama çalışmaya devam eder.
  - `requirements.txt`: pip paketi olmadığı için not olarak eklendi.
  - Ayarlar > Sağlayıcılar > llama.cpp: Kur/Güncelle düğmesi, derleme, çalışan model, kayıtlı KV dosyaları (TR + EN).
- **Model dosyaları:** GGUF yolu Ollama'nın kendisinden alınır (`/api/show` → modelfile `FROM` satırları; büyük olan ağırlık, küçük olan görüntü projektörü). Ollama kapalıysa manifest dosyaları okunur. Bu makinede `OLLAMA_MODELS` ortam değişkeni tanımlı değil (Ollama kendi ayarında tutuyor); bu yüzden yol tahmin edilmiyor, sorulup alınıyor. Dört modelin dördü de bulundu.
- **Sunucu:** `llama-server -m <gguf> -c <pencere> -np 1 -fa on -ctk q8_0 -ctv q8_0 -t <fiziksel> -tb <mantıksal> -lm none --jinja --slot-save-path <kv klasörü>`, boş bir porta, yalnız 127.0.0.1. Ollama'da yüklü model RAM'e sığmıyorsa önce boşaltılır. RAM koruması açıksa ağırlık sığmadığında yükleme reddedilir.
- **KV kaydet/yükle:** Görev başlarken sohbet kimliği bir context değişkeniyle isteğe taşınır. Sunucu başka bir sohbeti tutuyorsa önce onun KV'si diske yazılır, sonra bu sohbetin dosyası varsa geri okunur. Dosya adı sohbet + model + pencere + KV türünden oluşur; başka ayarla yapılmış dosya okunmaz. Başka yerel modele geçerken, model/pencere değişirken ve uygulama kapanırken o anki sohbet kaydedilir. Sohbet silinince dosyaları da silinir. Toplam boyut 20 GB ile sınırlı, en eski önce silinir.
- **Kapanış güvenliği:** Windows'ta uygulama zorla kapanırsa alt süreç kapanmaz. Sunucunun PID'i `data/llamacpp.pid`'e yazılır; bir sonraki açılışta o PID hâlâ aynı llama-server programıysa durdurulur.

## 7. Canlı test: llama-server (Katman 3)

Aynı 4 görev + sohbet değiştirme: 5. görev yeni bir B sohbetinde, 6. görev A sohbetine dönüş. Ham sonuçlar: `eval/kv-cache/live_llamacpp_result_2026-12-10.json` (ilk ayarlar: mmap, 6 iş parçacığı) ve `live_llamacpp2_result_2026-12-10.json` (ayarlı: `-lm none`, `-tb 12`).

| Görev | Ollama yeni mod | llama-server ilk | llama-server ayarlı | Ayarlı: ilk turda önbellekten / toplam token |
|---|---|---|---|---|
| 1 | 52,1 sn | 139,0 sn | 82,6 sn (ağırlıkları RAM'e okuma dahil) | 0 / 3.266 |
| 2 | 66,9 sn | 42,1 sn | **36,5 sn** | 2.761 / 3.862 |
| 3 | 91,8 sn | 57,1 sn | **45,9 sn** | 2.856 / 4.161 |
| 4 | 82,6 sn | 36,0 sn | **30,2 sn** | 2.955 / 4.277 |
| 5 (B sohbeti) | — | 21,7 sn | **18,0 sn** | 2.761 / 3.264 |
| 6 (A'ya dönüş) | — | 33,0 sn, yanlış bitiş (B10) | **35,0 sn, doğru** | 3.079 / 4.331 |

- **Görev içi turlar:** önceki istemin neredeyse tamamı yeniden kullanılıyor. Örnek: 2. görev 2. tur, 3.929 token'ın 3.858'i önbellekten, 1,7 sn. Ollama'da aynı tür turlar 23–29 sn sürüyordu.
- **Diskten geri yükleme:** A sohbetine dönüşte 4.352–4.372 token'lık KV **0,6–1,3 sn**'de okundu (9 bağlam kontrol noktası dahil). Aynı token'ları baştan okumak llama-server'da ~50 sn, Ollama'da ~29 sn sürerdi.
- **KV dosyası boyutu:** sohbet başına 413–674 MB (4K token, q8_0, kontrol noktalarıyla). 20 GB sınırı ~30–45 uzun sohbet tutar.
- **Görevlerin hepsi doğru tamamlandı** (ayarlı test 6/6). Test sonunda llama-server PID'iyle kapatıldı, açık süreç kalmadı.

Yeni betikler: `eval/kv-cache/turns.py` (trace'ten tur tur prefill), `live_kv.py` (llamacpp modeli ve `KV_SWITCH=1` ile sohbet değiştirme senaryosu).
