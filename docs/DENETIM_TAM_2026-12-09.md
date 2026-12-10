# Tam denetim ve onarım planı — 9 Aralık 2026 (akşam)

Kaynak: kullanıcının üç adım dosyası (`steps-2026-12-09-19-14.md` guidexy PDF/DOCX/HTML döngüsü, `19-16.md` guidexy PASS,
`19-25.md` donanım raporu), yedi ekran görüntüsü ve kodun baştan sona taranması.
Kapsam: belge kontrolü, bağlam ölçümü, todo senkronu, orkestratörün modele gönderdiği tüm notlar, araç sonuç notları,
skill / ajan / komut talimatları, doğrulama motoru, backend ↔ frontend olay uyumu.

İlke (tüm maddeler için): **Uygulamanın kontrolü yalnız kesin, ölçülmüş bir hata gördüğünde modeli geri gönderir.**
Tahmine dayalı kontrol ya uyarı olarak sessiz kalır ya da kaldırılır. Kullanıcı "her şey doğru" dediğinde uygulamanın
şüphesi biter.

Biçim: `- [ ] **Bulgu N — başlık**: çözüm açıklaması`. Henüz hiçbir madde yapılmadı; komut bekleniyor.

---

## A. Örnek hatalar (guidexy 19:14 — belge döngüsü)

- [x] **Bulgu 1 — Doğru belge "FAILED" sayıldı (Markdown bağlantısı)**: `doc_check.content_blocks` Markdown bağlantısını
  açmadan karşılaştırıyor. Kaynaktaki `Giriş sayfası: [https://guidexy.com/login](https://guidexy.com/login)` satırında
  adres iki kez geçiyor; dosyada bir kez var. Bu yüzden 4'lü kelime eşleşmesi %60'ın altında kalıyor ve satır "kayıp"
  sayılıyor. Çözüm: bloklar karşılaştırılmadan önce `[metin](adres)` → `metin`'e (metin ile adres farklıysa
  `metin adres`'e) çevrilecek; `<a href>`, düz URL ve `**`/`_` işaretleri de aynı biçime getirilecek. Örnek satırla
  birim testi.
- [x] **Bulgu 2 — 23 bloktan 1'inin eksikliği belgeyi "başarısız" yapıyor**: `CONTENT_LOST` her durumda `error`
  düzeyinde, yani tek satır bile FAILED sonucunu veriyor. Bu da sonda "Tamamlanmadı" notuna dönüşüyor. Çözüm: içeriğin
  %10'undan azı eksikse veya başlık/tablo kaybı yoksa sonuç `warning` (PARTIAL) olacak; durum bloğuna ve todo'ya
  yansımayacak. FAILED yalnız büyük kayıpta (≥%20, başlık veya tablo kaybı) verilecek.
- [x] **Bulgu 3 — "Başka bir biçim seç" notu modeli format döngüsüne sokuyor**: CONVERTER ERROR notu "run make_doc again
  or choose another format" diyor. Model PDF → DOCX → HTML → PDF zincirine girdi ve aynı HTML'i üç kez yazdı. Çözüm:
  dönüştürücü kaynaklı bulgularda model hiçbir şeye yönlendirilmeyecek. Not yalnız şunu söyleyecek: "Dosya üretildi;
  okumada şu satır bulunamadı. Bu dönüştürücüyle ilgili; yeniden üretme." Kullanıcıya gösterilen sonuç da buna göre
  sadeleşecek.
- [x] **Bulgu 4 — Tekrar sınırı (REPAIR_LIMIT) hiç devreye girmiyor**: Sınır dosya yolu ve bulgu imzasına bağlı. Model
  biçimi değiştirince (pdf→docx→html) yol da değişiyor, sayaç sıfırlanıyor. Çözüm: sayaç kaynak içeriğin özetine (hash)
  bağlanacak; biçim değişse de aynı içerik aynı belge sayılacak. İkinci denemeden sonra make_doc bir daha önerilmeyecek.
- [x] **Bulgu 5 — Belge yedeği olarak yazılan HTML "site açılmadı" notunu tetikledi**: `looked_nudged`
  (orchestrator ~2248) yalnız dosya türüne bakıyor (`page_changed`). Rapor isteğinde yazılan `guidexy_raporu.html`
  site sanıldı ve model tarayıcıda açmaya zorlandı. Çözüm: istenen teslimat belge (pdf/docx/rapor) olduğunda veya HTML
  bir make_doc kaynağıyla aynı içerikteyse bu not gönderilmeyecek. Not yalnız site/uygulama işlerinde (server,
  JS/PHP dosyaları, istekte site/uygulama geçmesi) çalışacak.
- [x] **Bulgu 6 — Kullanıcının "her şey doğru" yönlendirmesi uygulamanın kontrollerini durdurmuyor**: Yönlendirme
  işlendi, ama ardından "Web sayfaları açılmadı" notu yine gönderildi ve sonda "Tamamlanmadı" yazıldı. Çözüm: görev
  sırasında kullanıcı onay verirse ("doğru", "tamam", "oldu", "yeterli", "bitir"; dil dosyalarındaki kelimelerle) bekleyen
  tüm notlar iptal edilecek. Durum bloğundaki belge ve doğrulama satırları gösterilmeyecek, görev "ok" bitecek.
- [x] **Bulgu 7 — Aynı dosya üç kez aynı içerikle yazıldı ve hiçbir şey fark etmedi**: `write_file` aynı içerikte de
  "yazıldı" diyor. Çözüm: içerik diskteki dosyayla aynıysa sonuç "değişiklik yok: dosya zaten bu içerikte" olacak ve bu
  tekrar sayılacak (A-B-A döngü sayacı). Üçüncü kezde araç çağrıları kapanacak.
- [x] **Bulgu 8 — Cevap ile durum bloğu birbirini yalanlıyor**: Cevap "HTML açıldı, sorun yok" derken altında
  "Tamamlanmadı: belge istendiği gibi değil" yazıyor. Çözüm: durum bloğuna yalnız kesin hatalar girecek (komut başarısız,
  dosya yok, ayrıştırılamayan kod, uygulanmayan düzenleme). Belge uyarıları ve PARTIAL sonuçlar bloğa girmeyecek.
  Kullanıcı onayı (Bulgu 6) bloğu kapatacak.
- [x] **Bulgu 9 — Model aynı açıklamayı iki kez yazdı**: Adım dosyasının 18. ve 170. satırlarındaki "PDF ve Word…
  HTML'e geçiyorum" paragrafı aynı. Döngü belirtisi. Çözüm: Bulgu 3, 4 ve 7 ile kendiliğinden kalkacak. Ayrıca A-B-A
  dedektörü aynı model metnini de tekrar sayacak.

## B. Örnek hatalar (guidexy 19:16 — web araması)

- [x] **Bulgu 10 — Alan adı içeren aramada konuyla ilgisiz sonuçlar geldi**: "guidexy.com nedir…" araması "Harita nedir",
  Wix, Netflix ve ChatGPT fiyatlandırması döndürdü. "Read for you" ChatGPT fiyat sayfasını okuyup bağlama ~2K boşa token
  ekledi. Çözüm: sorguda alan adı varsa önce o site doğrudan okunacak (`fetch_url https://alanadi`), arama `site:alanadi`
  ile ve alan adı tırnak içinde yapılacak. Otomatik okuma yalnız alan adı veya sorgunun ana kelimeleri sayfa başlığında ya
  da adresinde geçiyorsa yapılacak.

## C. Örnek hatalar (donanım raporu 19:25)

- [x] **Bulgu 11 — Todo bütün görev boyunca 0/5'te kaldı**: system_info, hardware_info, software_info ve mobile_info
  bitti ama liste hiç ilerlemedi; madde adlarında araç adı bile yazıyor ("(system_info)"). Bütün maddeler görev sonunda
  `settle_open_todos` ile topluca kapandı. Kod tarafında `auto_tick` yalnız dosya yazma, komut ve test kanıtıyla madde
  kapatıyor; sadece okuma yapan araçlar (`*_info`, web_search, research, fetch_url, read_file) hiçbir maddeyi kapatmıyor.
  Çözüm: şu anda yürüyen madde ya adındaki araç (`(system_info)`, "araştır" → research/web_search, "oku" → read_file)
  başarıyla bitince kapanacak. Bir sonraki maddeye ait araç başladığında da önceki madde kapanıp sıradaki "yürüyor"
  olacak. Her değişiklik anında `todos` olayıyla gönderilecek.
- [x] **Bulgu 12 — Sonda boş bir ek model turu oluştu**: Model "son maddeyi kapatayım" diye düşündü ama todo çağırmadı;
  0,1 saniyelik ikinci bir düşünme turu oluştu (açık todo için "devam et" notu). Çözüm: teslimat PASS ise ve geriye
  sadece todo kaydı kaldıysa maddeler ek tur açılmadan kapanacak. Bulgu 11 ile bu tur zaten oluşmayacak.
- [x] **Bulgu 13 — system_info ile hardware_info aynı veriyi iki kez gönderiyor**: Sürücüler, VRAM, RAM ve işletim
  sistemi iki çıktıda da var (yaklaşık 1,5K token tekrar). Ayrıca `cpu_brand: "Intel64 Family 6 Model 151…"` ham değeri
  ve `VideoModeDescription: "1920 x 1080 x 4294967296 renk"` gibi anlamsız alanlar dönüyor. Çözüm: aynı görevde
  system_info zaten okunduysa hardware_info yalnız ek ayrıntıları (RAM modülleri, anakart, BIOS, ağ, monitör) döndürecek.
  Ham ve anlamsız alanlar atılacak; ekran çözünürlüğü "1920×1080, 75 Hz" biçiminde verilecek.
- [x] **Bulgu 14 — PDF başlığı okumada ikiye bölündü**: Başlık "Bilgisayar Donanım ve Yetenekler | Raporu" diye iki ayrı
  başlık olarak okundu (iki satıra sarılmış h1). Çözüm: PDF okuyucu aynı yazı boyutu ve kalınlığındaki ardışık başlık
  satırlarını tek başlıkta birleştirecek. Aksi hâlde "başlık eksik" gibi yanlış bulgular çıkabilir.
- [x] **Bulgu 15 — Çıktılar panelinde başka sohbetin dosyası görünüyor olabilir**: 19:05 ekranında guidexy görevi
  sürerken Çıktılar'da `donanim-raporu.pdf` görünüyor. Donanım raporu `f0c3530cc68f`, guidexy ise `612fbdd12175`
  klasöründe. Çözüm: önce sohbet değişiminde ve görev bittiğinde panelin hangi oturumun çıktılarını gösterdiği
  doğrulanacak. Frontend'deki `newOut` listesi oturum kimliğine göre ayrılacak; sohbet değişince eski oturumun
  çıktıları temizlenecek. (Aynı sohbette sırayla çalıştırıldıysa sorun yok; doğrulama ilk iş.)

## D. Bağlam ölçümü (21K görevde → 13K bitince)

- [x] **Bulgu 16 — Bitişte başlıktaki sayı ile ayrıntılar birbirini tutmuyor**: Bitişte başlık `next_estimate` (geçmiş
  + sabit kısım) = 13K gösteriyor. Ayrıntı listesi ise son turun dökümü (Mesajlar 6K + Araç girdi/çıktıları 9K + Araç
  tanımları 5K + Sistem 5K… ≈ 26K). Yani panel kendi içinde çelişkili. Çözüm: görev bitince ayrıntı listesi de
  "sonraki mesajın taşıyacağı" içerikten yeniden hesaplanacak: `context_breakdown(_history)` + sabit parçalar.
  Başlıktaki sayı ile kalemlerin toplamı her zaman eşit olacak.
- [x] **Bulgu 17 — Görev sırasında ölçülen fazla değil; görev içi araç trafiği görev bitince düşüyor ama bu
  gösterilmiyor**: Görev sırasındaki 21K, o anda modele gerçekten gönderilen boyut (araç çıktıları dahil). Görev bitince
  araç trafiği bir sonraki mesaja taşınmadığı için 13K'ya iniyor. İki sayı da doğru, ama ekranda ayrılmadıkları için
  "fazla ölçüyor" gibi görünüyor. Çözüm: canlı panelde araç trafiği ayrı bir kalem olacak ("Bu görevin araç trafiği —
  görev bitince düşer"). Başlıkta iki değer yazacak: "Şu an 21K · sonraki mesaj ≈13K". Sıkıştırma eşiği "sonraki
  mesaj" değerine bakacak.
- [x] **Bulgu 18 — Canlı sayaç tahminden geliyor, sağlayıcının gerçek sayısı kullanılmıyor**: Sağlayıcı istem token
  sayısını (`usage.prompt_tokens`) döndürdüğünde canlı sayaç tahmin yerine o sayıyı gösterecek. Ölçek çarpanı (`CTX_RATIO`)
  yalnız gerçek sayı yokken kullanılacak. Böylece canlı ve bitiş sayıları aynı birimde olacak.
  *Yapılan: koda bakınca bu zaten vardı (streaming.py: sağlayıcının `input` sayısı tahminin yerine geçiyor); değişiklik
  gerekmedi.*

## E. Todo senkronu (bazen anlık, bazen görev sonunda)

- [x] **Bulgu 19 — Liste yalnız modelin todo çağrısıyla ve birkaç dar otomatik kuralla ilerliyor**: Frontend `todos`
  olayını doğru işliyor (store.js 908); sorun backend'de. Olay yalnız model `todo` çağırınca, dosya yazımında, komutta
  veya test kanıtında gönderiliyor. Model todo'yu güncellemeyi unutunca liste görev sonuna kadar donuyor. Çözüm:
  Bulgu 11'deki araç ↔ madde eşleşmesi ve her adım bittiğinde tek bir "liste değişti mi" kontrolü; değiştiyse anında olay
  gönderilecek.
- [x] **Bulgu 20 — Aynı turda todo ile diğer araçlar birlikte çağrılınca sıra belirsiz**: Paralel çağrılarda todo
  güncellemesi diğer araçların ardından işlenip gecikebiliyor. Çözüm: bir turdaki `todo` çağrısı her zaman önce işlenecek
  ve olayı hemen gönderilecek.
- [x] **Bulgu 21 — Görev sonundaki toplu kapatma (`settle_open_todos`) sorunu gizliyor**: Bütün maddeler aynı anda
  "bitti" oluyor; kullanıcı bunu "görev bitince güncelleniyor" diye görüyor. Çözüm: 11 ve 19 yapıldıktan sonra toplu
  kapatma yalnız güvenlik ağı olarak kalacak ve kaç maddeyi kendisinin kapattığını izde kaydedecek.

## F. Orkestratörün modele gönderdiği notlar (tek tek)

Not bütçesi: `nudge_ok` yalnız 16 notu sayıyor (essential < 2, soft < 1). leak, code_not_run, promise, unread,
research, visual, edit_retry ve kullanıcı yönlendirmesinden sonraki notlar bütçeye hiç girmiyor.

- [x] **Bulgu 22 — Tüm notlar için tek bütçe**: Görev başına modeli geri gönderen not sayısı toplamda en fazla 3 olacak
  (araç sözdizimi sızıntısı hariç). Kullanıcı yönlendirme yazdığında bütçe sıfıra inecek (Bulgu 6).
- [x] **Bulgu 23 — `not_looked` (site açılmadı)**: Bulgu 5'teki gibi yalnız site/uygulama işlerinde çalışacak.
- [x] **Bulgu 24 — `not_verified` (çalıştır ve test et)**: Tetikleyici istekteki kelimeler (`asks_test`). "Raporu test
  et" gibi belge isteklerinde de çalışabiliyor. Çözüm: yalnız çalıştırılabilir bir şey üretildiyse (`runnable_changed`)
  ve teslimat bir belge değilse gönderilecek.
- [x] **Bulgu 25 — `not_interacted` (sayfa açıldı ama tıklanmadı)**: Yalnız istekte açıkça "test et / dene / tıkla"
  geçiyorsa ve sayfa bir uygulamaysa gönderilecek; rapor veya HTML belgede gönderilmeyecek.
- [x] **Bulgu 26 — `open_todos` (açık maddeler)**: Todo donduğunda (Bulgu 11) bitmiş işi "açık" sanıp modeli geri
  gönderiyor. Çözüm: teslimatlar diskteyse ve kontroller geçtiyse gönderilmeyecek; maddeler sessizce kapanacak.
- [x] **Bulgu 27 — `calc` (sayı kodla hesaplanmadı)**: İstek hesap içerirken cevapta herhangi bir rakam görünce
  tetikleniyor; araç çıktısından alınmış sayıları da "zihinden hesap" sayıyor. Çözüm: yalnız cevaptaki sayı hiçbir araç
  çıktısında yoksa gönderilecek.
- [x] **Bulgu 28 — `dead_links` (açılmayan bağlantılar)**: Bot engelleyen siteler (403, 429, Cloudflare) "yok" sayılıyor.
  Çözüm: yalnız 404/410 ve DNS hatası "ölü" sayılacak; 403/429/5xx "doğrulanamadı" olarak sessiz kalacak.
- [x] **Bulgu 29 — `no_visual` (görsel istendi ama yok)**: `VISUAL_ASK` "görsel tasarım", "görsel olarak anlat" gibi
  ifadelerde de tetikleniyor. Çözüm: yalnız "grafik / şema / resim / görsel ekle" gibi nesne isteyen ifadelerde
  çalışacak.
- [x] **Bulgu 30 — `research_retry` (bellekten cevap)**: `needs_research` kalıpları genel sohbet sorularında da
  tetiklenebiliyor. Çözüm: kalıplar gözden geçirilecek; fiyat, tarih, güncel olay ve kaynak isteyen sorularla
  sınırlanacak.
- [x] **Bulgu 31 — Kalan notlar doğru amaçlı, yalnız dil düzeltmesi**: `not_delivered` (önceki turda düzeltildi),
  `unresolved`, `tests_not_run`, `data`, `source`, `edit`, `facts`, `method`, `promise`, `unread`, `leak`,
  `code_not_run`. Bunlar ölçülmüş bir olguya dayandığı için kalacak. Ortak sözleşme (`normalize_app_notes`) zaten
  uygulandı. Her biri bütçeye (Bulgu 22) bağlanacak.
  *Yapılan: taramayla doğrulandı; her not dalı `nudge_ok` ile açılıyor ve `nudges_sent` sayacını artırıyor. Ek olarak
  "kaynak kod / source code / open source" artık araştırma isteği sayılmıyor (Fransızca "source" kelimesi de İngilizce
  metni yakalıyordu).*

## G. Araçların sonuç notları

- [x] **Bulgu 32 — make_doc "rakamlar hiçbir kaynakta yok" uyarısı biçim farkında yanılıyor**: `unverified_figures`
  binlik ayıracı farkını tanımıyor (18.475 ile 18475, 4.4/5 ile 4,4). Çözüm: sayılar karşılaştırılmadan önce
  normalleştirilecek (binlik/ondalık ayıraçları, yüzde, birim). Bu uyarı model için bilgi notu olarak kalacak.
- [x] **Bulgu 33 — make_doc'un "NOT AS ASKED" yolu**: Gerçek istek eksikleri (istenen başlık, sayfa veya kelime sayısı)
  için kalacak. Dönüştürücü kaynaklı her bulgu (CONTENT_LOST, TABLES_LOST, TEMPLATE_NOT_APPLIED) modeli
  yönlendirmeyecek (Bulgu 2, 3).
- [x] **Bulgu 34 — Doğrulama motorunun tarayıcı bulguları**: Başkasının sitesindeki konsol hataları (`browser_verify`)
  depoya FAILED olarak yazılıp durum bloğunda "kontrol başarısız" diye çıkabiliyor. Çözüm: yalnız görevin kendi
  dosyalarından açılan sayfalar (localhost / file://) durum bloğuna girecek.

## H. Skill / ajan talimatları

- [x] **Bulgu 35 — `skills/docs.md` ile uygulama notu çelişiyor**: Skill "HTML yaz (parça)" diyor. `checks.tool_hint`
  (önceki turda değiştirildi) "satır içi stil olmadan Markdown" diyor. Çözüm: tek kural olacak. Öneri: Markdown
  varsayılan; KPI, grafik ve sütun bileşenleri gerektiğinde HTML parçası. Skill ve not aynı cümleyle güncellenecek
  (TR/EN açıklama da).
- [x] **Bulgu 36 — `docs.md` 8. madde döngüye çağırıyor**: "NOT AS ASKED listesi boşalana kadar kaynağı düzelt ve
  make_doc'u yeniden çalıştır" diyor. Çözüm: "Yalnız istekle ilgili eksikleri düzelt; dönüştürücü notlarında yeniden
  üretme; en fazla bir yeniden deneme" diye değişecek.
- [x] **Bulgu 37 — `web-to-doc.md` gereksiz ek okuma istiyor**: "read_document ile dosyayı geri oku" diyor; make_doc
  bunu zaten yapıyor. Çözüm: bu adım kaldırılacak.
- [x] **Bulgu 38 — Skill ve ajanların `tools:` listeleri doğrulanmalı**: Sistemde 62 araç var. 30 skill ve 11 ajanın
  listelerindeki her ad gerçek bir araç adı olmalı. `tests/test_catalog_consistency.py` yazıldı ama hiç çalıştırılmadı.
  Çözüm: test çalıştırılacak, bozuk adlar düzeltilecek.
- [x] **Bulgu 39 — Site/uygulama skill'lerindeki "her zaman tarayıcıda aç" kuralları**: `web-design`,
  `mobile-app-test`, `site-test`, `tester`, `localhost-project`. Bunlar kendi işleri için doğru; kalacak. Ancak skill
  zaten tarayıcı testi istiyorsa orkestratörün aynı şeyi isteyen notu (Bulgu 23–25) gönderilmeyecek; aynı iş iki kez
  istenmeyecek.
  *Yapılan: koda dokunulmadı. Bu notlar zaten yalnız model test etmediğinde gidiyor; artık belge işlerinde hiç
  gönderilmiyor (`doc_task`) ve görev başına 3 notluk ortak bütçeye bağlılar.*
- [x] **Bulgu 40 — Komutlar (/komut menüsü) ile skill eşleşmesi**: Frontend'in / menüsünde görünen komutlarla
  backend'in `use_skill` / katalog listesinin aynı olduğu kontrol edilecek. Yalnız birinde olan ad bulunursa
  düzeltilecek. Bu turda ayrıntılı taranmadı; ilk iş olarak bakılacak.
  *Yapılan: / menüsü (`/api/skills`), `use_skill`, sistem istemi ve system_info aynı kaynaktan (`catalog.skills()`)
  okuyor; ayrışamazlar, değişiklik gerekmedi. Bulgu 38: adlar doğruydu, test yanlış modülden okuyordu
  (`pw_bridge.PLAYWRIGHT_NAMES`); düzeltildi, 3/3 geçiyor.*

## I. Backend ↔ frontend ↔ orkestratör uyumu

- [x] **Bulgu 41 — Modelin ara metni ile uygulamanın notu aynı görünüyor**: Adım listesinde ikisi de "Not" başlığıyla ve
  aynı simgeyle çıkıyor; kullanıcı hangisinin modelden, hangisinin uygulamadan geldiğini ayıramıyor. Çözüm: uygulama
  notları "Uygulama notu" etiketi ve ayrı simgeyle, model metni "Model" etiketiyle gösterilecek (TR+EN).
- [x] **Bulgu 42 — "Yönlendirmen işlendi" ile davranış uyumsuz**: Frontend yönlendirmenin uygulandığını gösteriyor, ama
  orkestratör kendi notlarına devam ediyor. Bulgu 6 ile çözülecek; ayrıca yönlendirme geldiğinde izde (trace) hangi
  notların iptal edildiği yazılacak.
- [x] **Bulgu 43 — Bağlam paneli bitişte iki farklı kaynaktan okuyor**: `done` olayındaki `context_used` ve
  `loadContext()` ile gelen eski `context_stats`. Bulgu 16 ile tek kaynağa inecek.
- [x] **Bulgu 44 — Uzaktan kontrol (telefon) ile masaüstü aynı olayları almalı**: Todo ve bağlam düzeltmeleri telefon
  arayüzünde de aynı olaylarla çalışıyor mu, uzaktan bağlantıyla bir kez denenecek.
  *Yapılan: kodda doğrulandı. Uzaktan sunucu (remote.py) aynı uygulamayı sarıyor: aynı sayfa, aynı store.js, aynı /ws
  olayları. Telefonla canlı deneme yapılmadı (kullanıcıda).*

## Uygulama sırası (önerilen)

1. Bulgu 1, 2, 3, 4, 7, 8, 33, 36 — belge döngüsü (en çok zarar veren).
2. Bulgu 5, 6, 22–26, 39, 42 — modeli gereksiz yere geri gönderen notlar ve kullanıcı onayı.
3. Bulgu 11, 12, 19–21 — todo senkronu.
4. Bulgu 16–18, 43 — bağlam paneli.
5. Bulgu 10, 13, 14, 27–30, 32, 34 — arama, araç çıktıları ve kalan notlar.
6. Bulgu 35, 37, 38, 40 — skill / ajan / komut tutarlılığı.
7. Bulgu 15, 41, 44 — arayüz.
8. Ardından gerçek modelle bu üç örnek görev (guidexy PDF, donanım raporu, sohbet içi yönlendirme) yeniden denenecek.
