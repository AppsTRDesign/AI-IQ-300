# Yapılacaklar — 9 Aralık 2026 (17:55 taraması)

Kapsam: yalnız tarama, kodda hiçbir değişiklik yapılmadı. Kanıt olarak kullanılan gerçek görev izi:
`chat/4bbccecf2c99/.session/traces/340736fd61fe.jsonl` ("bu pc'de tüm donanım ve yetenekleri pdf olarak raporla",
ollama:cyber-coder-uncensored, 16K pencere, 33 dk 56 sn).

O görevin süre dağılımı (izden):

| Kalem | Süre |
|---|---|
| Toplam | 2036 sn |
| Modelin üretimi (`model_ms`) | 1737 sn |
| Prefill bekleme (`model_wait_ms`) | **829 sn** (toplamın %41'i) |
| Yan çağrı (özet sıkıştırma) | 96 sn |
| Araçlar (çoğu make_doc) | 202 sn |
| Prefill hızı | ~33–47 token/sn |
| Üretim hızı | 12–17 token/sn |

En pahalı turlar şunlar: tur 4'te 12.122 token yeniden okundu (prefill 283 sn), tur 2'de 157 sn, tur 5'te 117 sn,
tur 1'de 91 sn.

Sıralama: önce yanlış sonuç üretenler, sonra hız, sonra görünüm.

---

## 1. Bağlam sınırı ve otomatik sıkıştırma

- [x] **Görev bitince gösterge "sonraki istek" yerine canlı tepe değeri gösteriyor (%100 görünüp öyle kalıyor)**:
  `orchestrator.py:2845` `used = run.session.get("context_used") or next_estimate` diyor. Yorum satırı (2846) ise
  göstergenin bir sonraki mesajın taşıyacağı boyutu göstereceğini söylüyor. `context_used`, akış sırasında modelin
  yazdığı her şeyi ekleyerek büyüyor (`streaming.py:69-90`). Uzun bir write_file/make_doc çıktısından sonra
  pencereyi aşıyor. Arayüz `Math.min(100, ...)` ile %100'de kesiyor (`ContextPanel.jsx:58`).
  **Düzeltme:** Bitişte `used = next_estimate` kaydedilmeli; tepe değer `_peak` olarak zaten saklanıyor.
  Canlı sayaç pencereyle sınırlanmalı, ya da üretilen çıktı yalnız bir sonraki istekte gerçekten gidecek kısmıyla
  sayılmalı.
- [x] **Sıkıştırma ancak bir sonraki mesajda çalışıyor; boşta %100 görünen sohbet kendiliğinden küçülmüyor**:
  Görevler arası sıkıştırma yalnız yeni bir görev başlarken yapılıyor (`orchestrator.py:533-548`). Kullanıcı
  %100'ü görüyor ama hiçbir şey olmuyor.
  **Düzeltme:** Görev bitiminde `next_estimate > eşik` ise sıkıştırma arka planda hemen başlatılmalı (yerel modelde
  model boştayken). Ya da gösterge "sonraki mesajda otomatik sıkıştırılacak" demeli.
- [x] **Kullanıcının %80 eşiği yerel modelde uygulanmıyor**: `_budget` (`orchestrator.py:372-383`) yerel modelde
  payı en fazla %75 yapıyor ve yanıt payını (`min(8192, n//5)`) düşüyor. 16K pencerede görev içi bütçe yaklaşık
  9K, yani %55 oluyor. Görevler arası kontrol (`orchestrator.py:533`) ise yanıt payı düşmeden %80 kullanıyor. Aynı
  ayar iki farklı anlama geliyor, ayar ekranı da ikisini anlatmıyor.
  **Düzeltme:** Eşik tek formülle hesaplanmalı ve görev içinde de, görevler arasında da aynı olmalı. Yanıt payı
  açıkça gösterilmeli (ContextPanel'deki "buffer" satırı yanıt payıyla tutarlı olmalı).
- [x] **Görev içi özet 8 mesaj beklemeye bağlı** *(yapılan: kırpma yer açamazsa özet 4 mesajdan sonra; dev çıktıyı kısaltma yapılmadı)*: `due = ... > (3 if est > hard else 8)` (`orchestrator.py:1343`).
  Az mesaj ama uzun çıktı olan görevlerde (tek büyük dosya) eşik aşılıyor, özet yapılmıyor. Kırpma
  (`shrink_messages`) son 4 mesajı koruduğu için de bir şey kazanamıyor (1329). Sonuç: istek pencereye dayanıyor,
  yerelde pencere büyütülüyor (1366-1373); bellek yetmezse büyütülemiyor ve sunucu baştan sessizce kesiyor.
  **Düzeltme:** `due` koşulu mesaj sayısına değil kazanılabilecek token'a bakmalı. Son mesajdaki dev araç
  çıktısı/argümanı (yazılmış dosya içeriği) "dosya diskte, N karakter" özetine indirilmeli.
- [x] **Sabit kısım bütçeyi aşınca sıkıştırma hiç tetiklenmiyor**: Özet koşulu `est - fixed > limit_now * 0.2`
  (1346), yerel özet koşulu `est - fixed > 2000` (1359). Sistem istemi ve araç tanımları büyükse konuşma ne kadar
  büyürse büyüsün özet devreye girmiyor.
  **Düzeltme:** Sabit kısım pencerenin %50'sini geçerse araç grupları daraltılmalı (lean/compact); kullanıcıya
  sebebi söyleyen bir adım yazılmalı.
- [x] **Yerel özet çok pahalı (96 sn)**: `_summarize_progress` yerel modelle 512 token'lık özet yazdırıyor (yan çağrı
  96 sn) ve ardından tüm geçmiş yeniden prefill ediliyor.
  **Düzeltme:** Yerelde model özeti yerine motorun kendi kayıtlarından (`progress.py`: yazılan dosyalar, komutlar,
  todo) çıkarımsal özet kullanılmalı. Model çağrısı yalnız bulutta yapılmalı.
- [x] **`context_used` bitişte ve canlıda farklı birimlerde** *(yapılan: tek dönüşüm _shown_tokens her yerde; canlı sayaç pencereyle sınırlı)*: Canlıda `base + written * ratio`, bitişte
  `next_estimate` (oran × tahmin + statik) hesaplanıyor; statik kısım `run.stats`'tan geliyor ve bazen zaten
  sağlayıcı biriminde (2836-2839). Gösterge görev sonunda zıplıyor.
  **Düzeltme:** Tek bir "gerçek birim" fonksiyonu (`real_of`) her yerde kullanılmalı.

## 2. Yerel modellerin hızı (CPU, RX 580 desteklenmiyor)

- [x] **Çalışma belleği notu son mesaja eklendiği için her turda prefix önbelleği kırılıyor**:
  `workmem.attach` (`workmem.py:307-321`) notu yalnız giden isteğin son mesajına ekliyor ve geçmişe yazmıyor. Bir
  sonraki istekte o not kalkıyor, önbellek tam o noktada ayrılıyor ve modelin arkasından yazdığı uzun yanıt
  (örnekte 6223 token) baştan prefill ediliyor. Tur 4'teki 283 sn'lik prefill bu yüzden.
  **Düzeltme:** Not geçmişe kalıcı yazılmalı (bir sonraki istekte aynı yerde aynı baytlarla kalmalı) ya da en sona
  ayrı bir mesaj olarak eklenmeli; her iki durumda da önceki notlar silinmemeli. Yerelde yalnız değişen satırlar
  gönderilmeli.
- [x] **Görev içi kırpma ve özet geçmişi yeniden yazıyor ve tam prefill'e yol açıyor** *(yapılan: geçmiş zaten yeniden yazıldıysa (salvage) yerel kırpma aynı turda daha düşük eşikle yapılıyor)*: Örnekteki kırpma 12.825'ten
  7.841 token'a indi, ardından tur 5'te 117 sn prefill geldi. `orchestrator.py:1295` yerelde %85'e kadar
  bekliyor, ama kurtarma (salvage) notu, döngü notu ve sıkıştırma birlikte geldiğinde üst üste iki tam prefill
  oluyor.
  **Düzeltme:** Yerelde kırpma, eşiğe yakın tek bir seferde ve "yalnız en eski adımlar" kuralıyla yapılmalı.
  Kurtarma ve döngü notları kırpmadan sonra değil, aynı turda tek mesaj olarak eklenmeli.
- [x] **İlk tur her görevde baştan okunuyor (4287 token, 91 sn)** *(yapılan: isteğe bağlı kurallar sona taşındı; açılan araç kümesine bağlı parçalar yerinde)*: Sistem istemi istek metnine bağlı parçalar
  içeriyor (`_system_prompt(..., request=...)`, tool hint, açılan gruplar). Ayrıca saat 30 dakikada bir değişiyor
  (`prompting.py:155-166`). Aynı sohbette bir sonraki görev aynı öneki bulamıyor.
  **Düzeltme:** İsteğe özgü her şey (tool hint, grup açıklamaları) sistem isteminden çıkarılıp kullanıcı mesajının
  sonuna taşınmalı. Saat sistem isteminin en sonuna konmalı ya da günlük sabitlenmeli.
- [x] **Düşünme açıkken yerel model uzun düşünüyor**: Örnekte 127 sn düşünüp eylem yapmadı, döngü olarak kesildi.
  Bir sonraki turda 72 sn ve 33 sn daha düşündü. Araç turlarında düşünme yerelde pahalı.
  **Düzeltme:** Yerel modellerde araç sonucu sonrası turlarda `think=False` (ya da düşük effort) olmalı; düşünme
  yalnız ilk planlama turunda açık kalmalı. Ayarlarda "yerelde düşünme: sadece ilk tur" seçeneği eklenmeli
  (`router.py:168`, `providers.py:449-452`).
- [x] **Rapor tek seferde, satır içi CSS'li HTML olarak yazılıyor** *(yapılan: ipucu Markdown/stil yok diyor; hazır sistem raporu şablonu yapılmadı)*: 6223 çıktı token'ı ile 521 sn üretim yapıldı ve
  çıktı sınırına takılıp kesildi. Her `<h2 style="color:#2c5364;border-bottom:...">` gibi satır içi stil, token
  sayısını yaklaşık iki katına çıkarıyor.
  **Düzeltme:** make_doc için Markdown + şablon (doc_template) önerilmeli; tool hint'te "satır içi style yazma,
  şablon stil verir" denmeli. Sistem raporları için `system_info → make_doc` hazır şablonu (veriden otomatik tablo)
  eklenmeli; model yalnız yorum paragraflarını yazmalı.
- [x] **Dört sistem aracının her biri aynı `now` bloğunu döndürüyor ve veriler tekrarlıyor**:
  `sysinfo.py:508` (`"now": now_info()`) her araçta ~150 token. system_info ile hardware_info diskleri, RAM'i ve
  VRAM'i iki kez veriyor. software_info 30 skill ve 11 ajan listesini döküyor (~1,5K token). Tur 2 bu yüzden
  4,3K'dan 9,5K'ya çıktı.
  **Düzeltme:** `now` yalnız system_info'da olmalı (tarih zaten sistem isteminde var). hardware_info, system_info'da
  olanı tekrarlamamalı. software_info skill/ajan listesini yalnız `query=` ile vermeli.
- [x] **İkinci make_doc 130 sn sürdü (ilki 15 sn)** *(yapılan: make_doc sonucu ve izi onay bekleme / çizim / kontrol sürelerini ayrı yazıyor; bu görevde sürenin onay beklemesi olduğu görüldü)*: Aynı kaynak, aynı motor (chromium). O sırada RAM %91 doluydu
  (2,7 GB boş); model RAM'deyken Chromium açılınca takas oluyor olabilir.
  **Düzeltme:** make_doc süre dökümü (render / read-back / doğrulama) izde ayrı ayrı yazılmalı. Bellek baskısında
  Chromium yerine hafif motor seçilmeli ya da tarayıcı örneği yeniden kullanılmalı.
- [x] **Prefill hızı çok düşük (33–47 token/sn)** *(yapılan: Ayarlar > yerel çalışma zamanında "İstem hızını ölç" düğmesi; en hızlı num_batch/num_thread kaydedilip her istek ve ön yüklemede kullanılıyor; ölçüm henüz çalıştırılmadı)*: 6 çekirdekli i5-12400F'de 7–8B q4 için 80–150 token/sn
  beklenir. `num_thread` yalnız "bir çekirdek boş bırak" seçiliyken gönderiliyor (`providers.py:440-442`).
  `num_batch` hiç ayarlanmıyor.
  **Düzeltme:** Ollama ile aynı model ve istemle `num_batch` 512/1024 ve `num_thread` 6/12 için ölçüm yapılmalı
  (`OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0` dahil). En iyi değer yerel profile
  (`local_runtime.py:51-56`) yazılmalı. Model boyutu ve quant da kontrol edilmeli (cyber-coder büyükse daha küçük
  bir varsayılan önerilmeli).
- [x] **RAM %91 doluyken yerel model çalışıyor** *(yapılan: %88 üstünde uyarı notu TR+EN; geçici süreçleri kapatma yapılmadı)*: KV önbelleği ve Chromium aynı RAM'i paylaşıyor; takas prefill'i
  yavaşlatır.
  **Düzeltme:** Görev başında boş RAM < %15 ise kullanıcıya not gösterilmeli. Görev sırasında açılan geçici
  süreçler (Chromium, sunucular) iş bitince kapatılmalı (memguard'a bağlanmalı).
- [x] **Yanlış notlar boşa turlar ürettiyordu** *(15:48'de yapıldı; canlı test yapılmadı)*: 33 dakikanın yaklaşık 12 dakikası (tur 5–10) yanlış "dosya yok" ve
  "yanlış yerde" notlarından geldi. 15:48'de düzeltildi.
  **Düzeltme:** Canlı testle doğrulanmalı (aynı istek, aynı model). Hedef süre < 15 dk.
- [x] **Onay adımları süreyi uzatıyor** *(yapılan: onay bekleme süresi araç süresinden ve ek yükten ayrılıp approval_ms olarak yazılıyor; tam erişimde dosya yazma zaten sorulmuyor, bu görevde mod tam erişim değildi)*: Her yazma ve make_doc adımında "Onay gerekiyor" adımı kaydedildi. "Tam
  erişim" modunda bile bekleme olup olmadığı ölçülmeli.
  **Düzeltme:** Tam erişimde onay adımı izde "auto" olarak işaretlenmeli ve bekleme süresi 0 olmalı. Değilse
  düzeltilmeli.

## 3. Silinen dosyaların listelerde görünmesi

- [x] **Bağlam panelinin "Çıktılar" listesi silinen dosyaları gösteriyor**: `main.py:933-943` adımlardaki
  write_file/edit_file/make_doc yollarını topluyor ama delete_file'a ve diske bakmıyor.
  **Düzeltme:** Her yol için son işlemin delete_file olup olmadığına bakılmalı ve `is_file()` kontrolü yapılmalı.
- [x] **ledger.json `documents` silinen belgeyi PASS olarak tutuyor**: Örnekte `PC_Raporu.pdf` silindi ama ledger'da
  hâlâ PASS. Sonraki görev bu belgeyi var sanıyor.
  **Düzeltme:** Ledger yazılırken diskte olmayan belgeler "deleted" olarak işaretlenmeli ya da düşürülmeli
  (`ledger.py:223` çevresi).
- [x] **PROJECT_STATE.md "Changed files" listesi tekrar ediyor ve silinenleri de içeriyor**: `workspace.py:204`
  `files[-50:]` tekrar ayıklamadan yazıyor. Örnekte aynı dosya iki kez yazılmış, silinen `PC_Raporu.pdf` de iki kez
  listelenmiş.
  **Düzeltme:** `dict.fromkeys` ile tekrarlar ayıklanmalı; silinenler "(silindi)" etiketiyle ayrı satırda
  gösterilmeli.
- [x] **Hafıza olayı silinen dosyayı "oluşturulan dosya" olarak yazıyor**: `orchestrator.py:2780-2785`
  `ctx.files_changed`'i olduğu gibi yazıyor (silinenler dahil).
  **Düzeltme:** Yalnız diskte olan dosyalar yazılmalı; silinenler "silindi:" ile ayrılmalı.
- [x] **Çalışma belleği "Deleted / not on disk any more" satırı her turda tekrarlanıyor** *(yapılan: metin değişti; yerelde yalnız değişen satırlar gittiği için tekrar etmiyor)*: `workmem.py:271-272`
  bilerek silinen kopyayı her turda listeliyor; zayıf model bunu "yeniden oluştur" diye okuyabilir.
  **Düzeltme:** Satır yalnız silindiği turda bir kez yazılmalı ve "bu görevde bilerek silindi; yeniden oluşturma"
  denmeli.
- [x] **Run izi `files` alanı silineni de oluşturulmuş gibi sayıyor**: `traces/*.jsonl` `files` listesi. Raporlar ve
  benchmark sayımları bunu "yazılan dosya" olarak alıyor.
  **Düzeltme:** `files` ve `deleted` ayrı alanlar olmalı.
- [x] **Diğer kartlar kontrol edilmeli** *(kod incelendi: OutputGallery görev sonundaki disk farkından geliyor; değişiklik gerekmedi)*: ChangesCard silineni "deleted" olarak gösteriyor (doğru). OutputGallery
  (`withoutShots(m.meta.outputs)`) ve FilesView diskten okuyor mu? Aynı görevde oluşturulup silinen bir resim veya
  video için testle doğrulanmalı.

## 4. Modeli yönlendiren notlar (yanlış, aşırı kesin ya da çelişkili)

- [x] **"Bağlantı koptu" notu, çıktı sınırı kesmelerinde de gönderiliyor**: `continuity.py:407` ve `:429` sebep ne
  olursa olsun "The connection dropped" yazıyor. Kullanıcıya ise "çıktı sınırı kesti" deniyor. Model ağ sorunu
  sanıp boşa düşündü (127 sn).
  **Düzeltme:** Sebep (`output_limit` / `connection` / `stall`) nota geçirilmeli. Çıktı sınırında "çıktı sınırına
  ulaştın, daha küçük parçalarla ekle" denmeli.
- [x] **Kurtarma notundaki "Do not read the file first" talimatı belirsizlik yaratıyor**: `continuity.py:400` ve
  `:433`. Kuyruktaki 1200 karakter veriliyor ama dosyanın HTML parçası mı, tam belge mi olduğu söylenmiyor. Model
  `</body></html>` eklemeli mi diye 6000 karakter düşündü.
  **Düzeltme:** Nota "make_doc kaynağı bir HTML/Markdown parçasıdır; açılış ve kapanış etiketi gerekmez" cümlesi ve
  açık etiket sayısı (bir `<div>` açık mı) eklenmeli.
- [x] **Teslim notu aşırı kesin ve suçlayıcı**: `orchestrator.py:2045-2053` "does NOT exist - nothing created it in
  this task, so your answer is false" diyor. Bu sezgisel bir kontrol; yanılınca model gerçek dosyayı
  taşıyor/siliyor. 15:48 düzeltmesiyle yanlış pozitifler azaldı ama ton aynı.
  **Düzeltme:** "Uygulama X'i bu yolda bulamadı. Başka bir yerde oluşturduysan gerçek yolu yaz; oluşturmadıysan
  şimdi oluştur" denmeli. Bulunan benzer adlar (`find_by_name`) nota eklenmeli.
- [x] **"Kodu yazdın ama hiçbir dosya yok" notu mutlak iddia ediyor**: `orchestrator.py:2024-2025` "nothing exists on
  disk" diyor. Önceki görevlerde yazılmış ya da komutla oluşturulmuş dosyalar olabilir.
  **Düzeltme:** "Bu görevde write_file çağrılmadı" denmeli; diskte ne olduğu iddia edilmemeli.
- [x] **"Yalnız duyurdun, hiçbir dosya oluşturulmadı" notu mutlak**: `orchestrator.py:1948-1950` "no file, image or
  document was created or changed" diyor. Komutla (run) değişen dosyalar olabilir.
  **Düzeltme:** "Bu yanıtta araç çağrısı yok" denmeli; önceki turların işi inkâr edilmemeli.
- [x] **"Dosyayı değiştirmedin, yalnız komut çalıştı" notu**: `orchestrator.py:2005-2007` "the file on disk is
  unchanged" diyor. sed/python ile değişen dosyalar `new_outputs`/mtime ile görülmeli.
  **Düzeltme:** İddiadan önce mtime kontrolü yapılmalı.
- [x] **Hesap verisi notu "answer is invented" diyor**: `orchestrator.py:2198-2200`. Yalnız MCP/google aracı
  çağrılmadığında bile model "uydurdun" diye suçlanıyor.
  **Düzeltme:** "Bu veri yalnız X aracıyla okunabilir; çağırmadan yazılan değer doğrulanmamıştır" denmeli.
- [x] **NOT_MADE filtresi fazla geniş**: `checks.py:898-901` "failed", "kota", "unavailable", "quota" içeren her
  satırı iddia dışı sayıyor. "Testler failed=0 ile geçti; rapor.pdf hazır" satırı da atlanıyor ve gerçek bir sahte
  iddia kaçıyor.
  **Düzeltme:** Olumsuzluk, dosya adının bulunduğu yan cümleye bağlanmalı (aynı yan cümlede dosya adı + olumsuz
  fiil).
- [x] **Son cevaptaki sayılar araç verisiyle karşılaştırılmıyor**: Örnek cevapta "5 depolama birimi" (gerçekte 4),
  "12 MCP sunucusu" (0), "80+ paket" (223), "22H2 (19045.6466)", "2.5–4.0 GHz" yazdı; bunların hiçbiri araç
  sonuçlarında yok. Uyarı çıkmadı.
  **Düzeltme:** system_info/hardware_info/software_info sonuçlarında olan sayısal alanlar için cevap ve üretilen
  belge taranmalı. Çelişen değerlerde (disk sayısı, MCP sayısı, paket sayısı) tek bir düzeltme notu verilmeli.
- [x] **Ledger `env` kayıtları bozuk**: `ledger.py:145-165` `env_line`, JSON çıktısının sonuna not eklendiği için
  `json.loads` hata veriyor ve ham metnin ilk 240 karakterini, yani yalnız `now` bloğunu yazıyor. hardware_info ve
  software_info olgularının hiçbiri saklanmıyor. Sonraki görev "biliyorum" sanıp aracı çağırmayabilir.
  **Düzeltme:** `json.JSONDecoder().raw_decode` ile ilk JSON nesnesi alınmalı. Test eklenmeli.
- [x] **Görev "budget" (yarım) olarak kaydedildi** *(15:48 düzeltmesiyle; uyarı zaten eklenmeden önce yeniden kontrol ediliyor)*: Yanlış teslim uyarısı yüzünden `open_warning` görevi yarım
  saydı. ledger `task_log` ve model istatistiği (partial) bozuldu.
  **Düzeltme:** Son uyarı yalnız disk kontrolü hâlâ başarısızsa yazılmalı (15:48 düzeltmesi). Ayrıca model cevabında
  "Disk teyidi geldi: PDF mevcut" dediyse ve kontrol geçiyorsa uyarı geri alınmalı.
- [x] **Uyarı ile cevap çelişiyor ve ikisi birlikte gösteriliyor** *(mevcut yeniden kontrol + 15:48 isim düzeltmesi yeterli)*: Kullanıcı aynı mesajda hem "⚠️ oluşturulmadı" hem
  "✅ doğrulandı" gördü. `flag_unresolved` (`orchestrator.py:961-971`) uyarıyı, cevap üretildikten sonraki disk
  durumuna bakmadan, en başa ekliyor.
  **Düzeltme:** Uyarı eklenmeden hemen önce `missing_deliverables` yeniden çalıştırılmalı (şu an yapılıyor), cevapta
  geçen gerçek yollar da `fix_claimed_names` ile düzeltilmeli. Kalan çelişkide uyarı değil, düzeltilmiş cevap
  gösterilmeli.
- [x] **Tüm notlar için ortak sözleşme yok** *(yapılan: normalize_app_notes her [App note]'a tek bir "uygulamadan" sonu ekliyor ve "cevabın yanlış/uydurma" ifadelerini kaldırıyor; etiketsiz iki not da [App note] yapıldı)*: 44 `[App note]` var (orchestrator 28, tooling 8, continuity 3,
  pw_bridge 4, ledger 1). Bazıları "This note is from the app, not the user" diyor, bazıları demiyor; bazıları
  "answer only...", bazıları "then the final answer" diyor.
  **Düzeltme:** Tek bir `app_note(kind, facts, ask)` yardımcısı yazılmalı: ölçülen gerçek → istenen tek eylem; asla
  "your answer is false/invented" yok. Hepsi `languages/*.json` `ai_*` anahtarlarına bağlanmalı.

## 5. Komut, skill, ajan ve araç taraması

- [x] **github skill'i yalnız MCP'ye dayanıyor; gh CLI kurulu olduğu halde kullanmıyor**: `skills/github.md:11-13`
  "MCP yoksa kullanıcıya bağlamasını söyle" diyor. software_info ise `gh 2.104.0` var diyor ve
  `fetch_url api.github.com` yolunu öneriyor. Model MCP yokken iş yapamıyor.
  **Düzeltme:** MCP yoksa `gh issue list`, `gh pr create` vb. komutlara düşülmeli; skill'e iki yol da yazılmalı.
- [x] **software_info, skill/ajan listesini her çağrıda döküyor**: Sistem isteminde zaten bir yetenek dizini var;
  ikinci liste bağlamı şişiriyor (bkz. 2. bölüm).
  **Düzeltme:** Yalnız sayılar ve `query=` ipucu döndürülmeli.
- [x] **tool_hint donanım raporunda dört aracı birden çağırtıyor**: `checks.py:670-672` "hardware_info /
  software_info / mobile_info give the details" diyor. "Donanım ve yetenek" isteğinde mobile_info gereksiz (~600
  token).
  **Düzeltme:** İstekte mobil/Android geçmiyorsa mobile_info önerilmemeli.
- [x] **make_doc ipucu ile kurtarma yolu çelişiyor** *(yapılan: HTML içerik .partial.html adıyla saklanıyor; cevapta kaynak yolunu gizleme yapılmadı)*: tool_hint "content as an HTML fragment, or write it once to a
  .html file and pass source=" diyor. Kesilince uygulama kaynağı `.doc-sources/X.pdf.partial.md` (uzantı .md ama
  içerik HTML) olarak saklıyor; model bu adı cevapta kullanıyor ve kontrolleri şaşırtıyordu.
  **Düzeltme:** Kurtarma kaynağı içerik türüne göre `.partial.html` / `.partial.md` uzantısı almalı. Cevapta kaynak
  yolu gösterilmemeli (`.doc-sources` kullanıcıya gizli).
- [x] **Not içinde adı geçen ama yerleşik kayıtta olmayan tarayıcı araçları** *(kontrol edildi: notların önerdiği adların hepsi yerleşik; PAGE_STEPS yalnız tespit için)*: `PAGE_STEPS` (`checks.py:877-878`)
  `browser_select_option`, `browser_press_key`, `browser_hover` içeriyor; bunlar yalnız Playwright MCP'de var
  (yerleşik karşılıkları `browser_form`, `browser_key`). İki motor açıkken sorun yok, MCP kapalıyken bu adlar
  modele önerilirse çağrı başarısız olur.
  **Düzeltme:** Notlardaki araç adları o turda gerçekten sunulan araçlardan seçilmeli (`offer` kümesi).
- [x] **graphics ve remote-server skill'lerindeki işlev adları** *(kontrol edildi: vtracer, drawsvg, paramiko kurulu)*: `vtracer.convert_image_to_svg_py`,
  `d.save_svg` (graphics), `paramiko exec_command/open_sftp` (remote-server). Bunlar araç değil, Python kütüphane
  çağrıları, ve skill'de öyle anlatılıyor. Sorun yok; ancak `vtracer`/`drawsvg` uygulama .venv'inde kurulu mu,
  doğrulanmalı.
  **Düzeltme:** `software_info query=vtracer,drawsvg,paramiko` ile kontrol edilmeli; eksikse skill "önce pip
  install" demeli.
- [x] **SKILL_BASE ile skill `tools:` alanları uyumu** *(use_skill araçları zaten açıyor: tooling.py skill_tools_opened; CI testi aşağıdaki maddede)*: `orchestrator.py:71-72` `system_info`'yu her skill'e
  açıyor; `use_skill` ise skill'in `tools:` listesini açmıyor (DENETIM_2026-12-09'daki madde hâlâ açık mı?).
  **Düzeltme:** Her skill için `tools:` alanındaki her ad registry'de veya bağlı MCP'de var mı, bir CI testi
  yazılmalı. Açılan araçlar use_skill'den sonraki turda sunulmalı.
- [x] **Ajan ve skill taraması için otomatik test yok** *(test yazıldı, çalıştırılmadı)*: Bu tarama tek seferlik bir betikle yapıldı.
  **Düzeltme:** `tests/test_catalog_consistency.py` yazılmalı: skill/agent md'lerinde geçen araç adları,
  `tools:` alanları, TR/EN açıklama eşleşmesi, var olmayan araç adı.

---

### Doğrulama planı (düzeltmelerden sonra)

1. Aynı istek ("bu pc'de tüm donanım ve yetenekleri pdf olarak raporla"), aynı model, 16K pencere ile canlı test.
   Hedefler: < 15 dk, yanlış not 0, kart 1, ledger'da silinen belge yok.
2. Uzun görev (tek büyük dosya yazımı): gösterge %80'i geçince görev içinde sıkıştırma çalışmalı, görev bitince
   gösterge sonraki isteğin boyutunu göstermeli.
3. İz karşılaştırması: `model_wait_ms` / toplam oranı %41'den %20'nin altına inmeli.
