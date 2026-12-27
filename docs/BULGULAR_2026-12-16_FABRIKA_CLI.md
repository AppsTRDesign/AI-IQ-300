# Bulgular — 16 Aralık 2026 (tanıtım filmi çekimleri)

Tanıtım filmi için yapılan gerçek görevlerde görülen sorunlar. `[x]` olanlar 16 Aralık akşamı düzeltildi ("Düzeltme"
satırı ne yapıldığını söyler); `[ ]` olanlar açık.
Kanıtlar: `D:\Claude\Video\launch\evidence\` (run_state, ledger, proje kopyası), kullanıcının adım dökümleri
`steps-2026-12-16-19-11.md` (Codex, belge paketi) ve `steps-2026-12-16-19-11 (1).md` (Codex, Hedef modu, kahve sitesi).

## A. CLI modellerinin ilk komutları hep hatalı başlıyor (kullanıcı bulgusu)

Uygulamanın CLI ajanlarına gönderdiği tanıtım (`backend/app/agents/external_main.py` `_system()` + `CLI_RULES`) MCP
araçlarını ve belge/kaynak kurallarını anlatıyor; **çalışma ortamını anlatmıyor**. Model kendi alışkanlığıyla başlıyor
ve ilk 1–2 komutu boşa gidiyor.

- [x] Sorun: Codex her görevde ilk komut olarak `rg --files ...` çalıştırıyor; `rg` (ripgrep) PATH'te yok → "rg is not
  recognized" (iki dökümde de 1. komut). Çözüm: tanıtıma ortam satırı ekle (işletim sistemi, kabuk = Windows PowerShell
  5.1, PATH'te olan araçlar: python yolu, node, git, gh; olmayanlar: rg) — ya da ripgrep'i data/bin ile birlikte getirip
  CLI'nin PATH'ine koy (Codex'in kendi paketindeki rg de kullanılabilir).
  Düzeltme: `external_main._env_line()` CLI sistem metnine bu bilgisayarın satırını ekler (işletim sistemi, kabuk,
  PATH'te olanlar, kurulu olmayanlar: rg / grep / sed / jq ve yerine ne kullanılacağı). Makineye göre hesaplanır.
- [x] Sorun: `Get-Content AIIQ.md; Get-Command node,python -ErrorAction SilentlyContinue; Get-Ch...` çıktısı doğru
  geldiği hâlde "Komut başarısız" diye işaretlendi (PowerShell'de bulunamayan bir öğe `$?`'i false yapıyor, çıkış kodu 1).
  Çözüm: çıktı geldiyse ve tek hata "bulunamadı" türü bir uyarıysa adımı "uyarıyla tamamlandı" göster; model de
  başarısız sanıp aynı şeyi tekrar okumasın.
  Düzeltme: `cli_agents/base.quiet_exit()`: Windows'ta çıkış kodu 1 + çıktı var + çıktıda hiçbir hata izi yok
  (error / exception / fail / traceback / not recognized / cannot / denied / assert...) ise adım tamamlandı sayılır.
- [x] Sorun: Python betiği PowerShell here-string içinde `'$env:TEMP\kahve-plan-1.png'` kullandı; değişken Python'a
  açılmadan geçti → pymupdf "cannot remove file '$env:TEMP\...'". Çözüm: tanıtımda "Python'u `python -c`/here-string ile
  değil dosyaya yazıp çalıştır; geçici dosyalar için çalışma klasöründe .tmp/ kullan" kuralı.
  Düzeltme: ortam satırındaki kural: çok satırlı Python dosyaya yazılıp çalıştırılır, geçici dosyalar `.tmp/`.
- [x] Sorun: Codex proje klasörünün dışına çıkıp uygulamanın kendi kaynağını okudu (`D:/Claude/AI IQ 300/backend/app/
  tools/docs_gen.py`, uygulama kökünü listeledi: zip'ler, packages/). Çözüm: tanıtıma "çalışma klasörü dışını okuma;
  make_doc'un nasıl davrandığını sonucundan öğren" kuralı; make_doc sonucuna sayfa/slayt/sayfa adı özetini ekle (model
  doğrulamak için kaynağa gitmesin).
  Düzeltme: ortam satırı "çalışma klasörünün dışında uygulamanın klasörlerini ya da başka projeleri okuma" der.
- [x] Sorun: Codex kendi gömülü becerilerini (`~/.codex/plugins/cache/openai-primary-runtime/{spreadsheets,
  presentations,pdf,documents}/SKILL.md`) okuyarak başladı, sonra uygulamanın `docs` becerisini yükledi — iki yol yarıştı,
  belgeler iki kez üretildi (docx/pdf/pptx 2–3 kez). Çözüm: tanıtımda "belge işleri için önce make_doc / use_skill docs;
  kendi belge becerilerini kullanma" net kuralı.
  Düzeltme: ortam satırı belgeler için make_doc + docs becerisini zorunlu kılar, kendi belge becerilerini yasaklar.
- [x] Sorun: Doğrulama betikleri kendi `assert`'leriyle iki kez düştü (AssertionError), model betiği yeniden yazdı.
  Çözüm: make_doc sonucunda kontrol özeti (sayfa sayısı, başlıklar, formül sayısı) zaten verilsin; ayrı doğrulama betiğine
  gerek kalmasın.
  Düzeltme: ortam satırı make_doc sonucunun sayfa/slayt/sayfa adlarını zaten verdiğini, ek betik gerekmediğini söyler.

## B. Küçük resimler listeleniyor, büyütünce bazıları açılmıyor (kullanıcı bulgusu)

- [x] Sorun: Hedef modu sohbetinde 6 ekran görüntüsü (390×2445 mobil, 1440×1797 masaüstü) küçük resim olarak görünüyor;
  görüntüleyicide (1/6) bazıları kırık resim simgesiyle açılmıyor. Çözüm: görüntüleyicinin kullandığı adresi küçük
  resimle karşılaştır (çok uzun görsellerde küçültülmüş önizleme var, tam boyut yolu farklı olabilir; proje dışı
  `screenshots/` yolu veya Türkçe/boşluklu ad), tam boyut yüklenemezse küçük resmi göster.
  Kök neden aşağıdaki maddeyle aynı: ajan `screenshots/` klasörüne kendi dosyalarını yazıp uygulamanın görüntüsünü
  sildi; küçük resim önbellekteydi, tam boyut 404 verdi. `keep_shot()` kopyası ikisini de karşılar.

- [x] Sorun (B'nin devamı, EN Hedef modu "Coffee Club", Codex): 4 ekran görüntüsü kartından ikisi (390×2586 mobil,
  1440×1862 masaüstü) küçük resimde bile kırık: yalnız `alt` metni ("Coffee Club | Neighborhood Coffee Shop") görünüyor;
  diğer ikisi düzgün. Boyut küçültme (küçük resim / önizleme üretimi) eklendikten sonra başladı. Çözüm: küçük resim
  üreten yolu kontrol et (çok uzun görsellerde kırpma/ölçek hatası, henüz yazılmamış dosyanın okunması, aynı adlı iki
  görüntünün önbellek anahtarı çakışması); üretim başarısızsa özgün görseli göster; küçük resim ve büyük görüntüleyici
  aynı adresi doğrulasın.
  Kök neden (canlı ölçüm): kırık iki kartın yolu `screenshots/127.0.0.1-8765-…png` sunucuda 404 veriyordu; Codex aynı
  klasöre kendi `desktop.png` / `mobile.png` dosyalarını yazıp uygulamanın görüntülerini kaldırmış. Küçük resim kodu
  sağlam (diğer ikisi 200). Düzeltme: `registry.keep_shot()` her ekran görüntüsünün kopyasını sohbetin `.aiiq/shots/`
  klasöründe tutar; kart ve görüntüleyici bu kopyayı açar (ajan dosyayı silse de geçmiş bozulmaz). Eski sohbetlerde
  dosyası olmayan kart kırık simge yerine soluk görünür (`ActivityTrace` `shotGone`).

## B2. Hugging Face (FLUX) görsel üretimi sürekli "Servis yanıt vermedi" (kullanıcı bulgusu)

- [x] Sorun: Ayarlar > Görsel servisleri > Hugging Face (FLUX), anahtar kayıtlı ve "şu an kullanılıyor" iken Test her
  seferinde "Servis yanıt vermedi" diyor. Kod (`backend/app/tools/imagegen.py` `_huggingface`) isteği sabit olarak
  `https://router.huggingface.co/hf-inference/models/<model>` adresine gönderiyor. Tahmin (doğrulanmadı): FLUX.1-schnell
  artık HF'nin kendi `hf-inference` sağlayıcısında sunulmuyor ya da soğuk başlatmada zaman aşımına düşüyor; model
  yalnız fal-ai / nebius / replicate / together gibi sağlayıcılarda çalışıyor olabilir. Çözüm: "Ayrıntılar"daki gerçek
  durum kodunu ve gövdeyi oku; modelin sağlayıcı listesini HF API'den al (`/api/models/<id>?expand=inferenceProviderMapping`)
  ve isteği çalışan sağlayıcının yoluna gönder; 503 "loading" için `estimated_time` kadar bekle; zaman aşımında
  "yanıt vermedi" yerine nedenini (404 / 410 / 503 / zaman aşımı) göster. Test başarısızken bu servis "şu an
  kullanılıyor" diye işaretlenmesin; sıradaki servise (Pollinations) geçilsin.
  Kök neden (canlı ölçüm): `HTTP 410: The requested model is deprecated and no longer supported by provider
  hf-inference`. HF eşlemesine göre FLUX.1-schnell yalnız fal-ai ve wavespeed'de canlı. Düzeltme: `_hf_route()`
  modelin sağlayıcı eşlemesini okur (1 saat önbellek), hf-inference canlıysa onu, değilse fal-ai'yi HF yönlendiricisi
  üzerinden kullanır. Arayüz 410 / "deprecated" için "Servis bu modeli artık sunmuyor" der (8 dil). Bu hesapla
  yeni yol `HTTP 402: Purchase pre-paid credits` döndürüyor: HF hesabında üçüncü taraf sağlayıcı kredisi yok; ekranda
  artık kota/kredi hatası olarak görünür. Kullanmak için HF'de kredi ya da PRO gerekir.

## B3. .md dosyası yalnız kod olarak açılıyor (kullanıcı isteği)

- [x] Sorun: Çıktılar / dosya kartından açılan `.md` dosyası (ör. `pricing.md`) yalnız Monaco kod görünümünde
  açılıyor; başlıklar, tablolar ve bağlantılar ham Markdown olarak okunuyor. Çözüm: `.md` için düzenleyici başlığına
  "Kod | Önizleme" (isteğe bağlı "Yan yana") geçişi ekle; önizleme sohbetteki Markdown oluşturucusuyla (tablo, bağlantı,
  kod bloğu, LaTeX) çizilsin, kaydedilmemiş değişiklikleri de canlı göstersin; seçim dosya türü başına hatırlansın.
  TR/EN etiketler.
  Düzeltme: `EditorPane`: `.md/.markdown/.mdx` için Kod | Önizleme | Yan yana; önizleme sohbetin Markdown
  oluşturucusu, kaydedilmemiş değişikliği canlı gösterir; seçim hatırlanır (localStorage `aiiq_md_view`); 8 dil.

## B4. "Cümleden" iş akışı taslağı yanlış dilde çıkıyor

- [x] Sorun: EN arayüzden İngilizce cümleyle istenen taslağın adları Türkçe geldi ("Sabah kahve endüstrisi raporu",
  "Kısa İngilizce özet yaz"). `backend/app/workflows/api.py` `_lang()` dili isteği gönderen arayüzden değil, sunucunun
  genel `settings.language` ayarından alıyor; aynı anda açık olan başka bir dildeki sekme bu ayarı kendi diline
  çeviriyor. Çözüm: `/api/workflows/draft` (ve dil kullanan diğer yan çağrılar) isteğin dilini gövdede ya da
  `Accept-Language` başlığında alsın; ayar yalnız varsayılan olsun. Aynı genel ayarı okuyan diğer uçları da tara.
  Düzeltme: her API isteği sekmenin dilini `X-AIIQ-Lang` başlığında gönderir (`frontend/src/lib/api.js`); orta katman
  bunu `config.REQUEST_LANG`'a koyar; `config.ui_lang()` önce isteğin dilini, yoksa kayıtlı ayarı okur. İş akışları
  (taslak, şablonlar, denetim, motor), main.py'deki 10 uç, bildirim, tarayıcı ve ses aynı işlevi kullanır.

## C. App Factory — NVIDIA bulut modeli (nemotron-3.5-super 120B), TR

Ayrıntı: `D:\Claude\Video\launch\evidence\FACTORY_NVIDIA_FINDINGS.md`.

- [x] Sorun: 20 dk / 255 adım sonra sonuç stilsiz tek giriş formu. Model `views/layout.php`'yi (CSS bağlantısı, menü)
  yazdı ama kendi `render()` fonksiyonu bunu hiç kullanmıyor; `Router.php` controller'ları `require` etmedi; form
  `/auth/login/`'e gidiyor, router'da yok; `DashboardController.php:23` SQL tırnak hatası. Model kendi yazdığı dosyaları
  birbirine bağlamayı unuttu. Çözüm: aşama sonu birleştirme kontrolü (yazılan her view/controller bir yerden çağrılıyor mu,
  giriş sayfası CSS ile açılıyor mu); uzun görevde ajan "dosya haritası"nı (ledger) her aşama başında görsün.
  Düzeltme: çalışma belleği (her turda diskten, `workmem.py`) artık şunları "sorun" olarak yazar: `views/ templates/
  partials/ layouts/ components/ pages/` altındaki, adı başka hiçbir dosyada geçmeyen view/şablon ("yazıldı ama hiçbir
  dosya kullanmıyor"); `render_template` / `{% extends/include %}` / `url_for('static')` / `res.render` / Python
  `from .x import` hedefi diskte olmayanlar; tanımlı route'u olmayan `url_for()` adları. Örnek klasörde
  `views/layout.php` yakalandı; çalışan 3. koşunun klasöründe yanlış uyarı yok. Dosya haritası her turda zaten görünür.
- [x] Sorun: Mimari, Backend, Frontend, Veritabanı, Sunucu aşamaları "Tamamlandı" işaretlendi, çıktı çalışmıyordu.
  Çözüm: Frontend aşaması gerçek tarayıcıda bir sayfanın stiliyle açıldığını görmeden kapanmasın; Sunucu aşaması
  HTTP 200 + boş olmayan sayfa görmeden kapanmasın.
  Düzeltme: `start` aracı sunucu portu açılınca ilk sayfayı ister (yönlendirme izlenir) ve sonucu yazar
  ("HTTP 500 … sunucu çıktısını okuyup düzelt"); Sunucu aşaması (`run`) yalnız port + 5xx olmayan, boş olmayan ilk
  sayfayla "doğrulandı" olur, kanıt satırında HTTP kodu görünür. Frontend aşaması sırada Sunucu'dan önce geldiği için
  tarayıcı kapısı orada değil, QA aşamasında (`check: browser`) kalır; frontend'in kopuk parçalarını yukarıdaki
  çalışma belleği raporu yakalar.
- [x] Sorun: QA aşaması önceki aşamaların entegrasyon hatalarını 15+ dk döngüyle ayıkladı. Çözüm: yukarıdaki aşama
  kapıları; ağır işler (App Factory) için varsayılan önerinin CLI modeli olması.
  Düzeltme: yukarıdaki iki madde + G bölümündeki bağlam/döngü düzeltmeleri; aynı istemde 3. koşu 15,7 dk, 8/8 aşama.

Karşılaştırma (aynı istem): Codex GPT-6.2-Sol (medium) TR 7 dk, 11 dosya, testler + README, çalışan uygulama;
Claude Code Opus 5.5 (medium) EN 8 dk 53 sn, 29 dosya, 45/45 test, çalışan uygulama (abonelik sınırında durdu).

## D. CLI çalışmalarında görülen diğerleri

- [x] Sorun: Ana model CLI iken Fabrika kartı 8 aşamayı değil CLI'nin kendi 3 maddelik listesini gösteriyor.
  Çözüm: CLI'ye 8 aşamayı todo olarak ver ya da kartı aşama kimliklerine eşle.
  Kök neden: `orchestrator.py` `factory_mode`'u yalnız uygulamanın kendi modelleri için işliyordu; CLI yolu
  (`external_main.py`) bu seçeneği hiç okumuyor, bitişte `factory=False` yazıyordu. CLI ile yapılan "fabrika"
  görevleri aslında düz görevdi. Düzeltme: CLI yolunda da `run.factory=True`, 8 aşama listesi + `factory.NOTE` +
  CLI notu (aşamalar yalnız aiiq MCP todo aracıyla ilerler); Codex `todo_list` ve Claude Code `TodoWrite` fabrika
  modunda listeyi değiştirmez; bitiş ve kayıt `factory=run.factory`.
- [x] Sorun: Codex'in yazdığı dosyalar çalışma sürerken canlı kartta "M +0 −0" görünüyor (son kart doğru: A, +797).
  Çözüm: canlı kartta da önce/sonra karşılaştırmasını yeni dosya için "A" ve satır sayısıyla göster.
  Düzeltme: Codex `file_change` add → `created` + satır sayısı; Claude Code Write / Edit → eklenen/silinen satırlar.
- [x] Sorun: Claude Code abonelik sınırına takılınca sohbet başlığı "Usage Limit Reached" oldu. Çözüm: hata metni başlık
  olarak kullanılmasın; başlık ilk kullanıcı mesajından kalsın.
  Kök neden: Claude Code sınırı "You've hit your 5-hour limit · resets 6:50pm" diye normal yanıt (sonuç ok) olarak
  verdi. Düzeltme: `LIMIT_REPLY` böyle kısa bir yanıtı `quota:` hatası sayar; tur hata olur, başlık yazılmaz.
- [x] Sorun: Ajanın başlattığı geliştirme sunucusu (Team Compass, 3417) görev bitince açık kaldı. Çözüm: geçici sunucular
  Süreçler panelinde görünsün ve görev sonunda kapatılsın (ya da kullanıcıya sorulsun).
  Düzeltme: CLI turu bitince görev klasöründe çalışan ya da oradan başlatılmış, tur başladıktan sonra açılmış ve bir
  TCP portu dinleyen programlar (`process_manager.stray_servers`) sohbetin arka plan süreci olarak alınır
  (`manager.adopt`): Sunucular listesinde adresiyle görünür, oradan, sohbetin Durdur'uyla ya da sohbet silinince
  süreç ağacıyla kapanır. Denendi: dışarıdan başlatılan `http.server` bulundu, listeye alındı, durduruldu.
- [x] Sorun: Monaco, README'deki Türkçe ı/ş/ğ harflerini sarı "ambiguous unicode" kutularıyla işaretliyor.
  Çözüm: editörde `unicodeHighlight.ambiguousCharacters` kapalı ya da `allowedLocales: { tr: true }`.
  Düzeltme: `EditorPane` `unicodeHighlight: { ambiguousCharacters: false, nonBasicASCII: false }`.

## E. Fabrika kartı bağlantıları ve gömülü tarayıcı (kullanıcı bulgusu, 16 Aralık akşamı)

- [x] Sorun: "Canlı önizleme" boş açılıyor; adres satırında `http://127.0.0.1:4180⟧`, "yeni pencerede aç" `about:blank#blocked`.
  Kök neden: adres görev defterinin `⟦ ⟧` veri işaretli satırından okunuyor, `factory.URL_RX` kapanış işaretini de alıyordu.
  Düzeltme: `URL_RX` köşeli/özel işaretlerde durur, sondaki noktalama atılır; `store.browse` her adresi aynı şekilde temizler.
- [x] Sorun: "Veritabanı" düğmesi giriş bilgisi vermeden phpMyAdmin açıyor; Codex'in uygulaması SQLite kullanıyordu.
  Düzeltme: `factory.info` projenin veritabanını bulur: yapılandırmada MySQL adı varsa phpMyAdmin + giriş penceresi
  (kullanıcı, parola, veritabanı, sunucu; kopyalama düğmeleri); SQLite dosyası varsa uygulama içinde salt okunur tablo
  görüntüleyici (`/api/sessions/{sid}/sqlite`). 8 dil.
- [x] Sorun: Uygulamanın tarayıcı paneli bir iframe; iframe'e izin vermeyen siteler, girişler ve yeni pencere düzgün
  çalışmıyor. İstek: gömülü **Playwright** tarayıcı (gerçek sekmeler, adres çubuğu, ileri/geri, cihaz boyutu; görüntü
  panele akıtılır, tıklama/klavye geri gönderilir). Durum (17 Aralık): v1.4.7'de yok; ayrı bir sürümün işi (arka uçta
  henüz screencast kodu yok). Çözüm planı: Playwright CDP screencast + giriş iletimi, mevcut
  iframe yalnız yedek; ajanın tarayıcısıyla aynı motor (browser dual engine).
  Kapandı (27 Aralık denetimi): `backend/app/live_browser.py` (Chromium sayfası, /ws/browser soketi, JPEG akışı, fare/klavye geri) + `frontend/src/components/LiveBrowser.jsx`; ajanla aynı profil.

## F. Kota, kapalı sunucu, ham index.html, phpMyAdmin (kullanıcı bulgusu, 16 Aralık gece)

- [x] Sorun: CLI ajanı (Claude Code) görev ortasında 5 saatlik plan sınırına takılınca görev hata ile bitiyor; kullanıcı
  sınır sıfırlanınca "devam" yazmayı hatırlamak zorunda.
  Düzeltme: `agents/quota_resume.py` sınır mesajındaki sıfırlanma zamanını okur ("resets 11:50pm (Europe/Istanbul)",
  "try again at 3:05 PM", "try again in 2 hours 15 minutes", "resets Mon 9am"). Görev o saatte +1 dk kendiliğinden
  sürer: aynı model, aynı CLI oturumu, fabrika aşamaları durumlarıyla korunur. Plan `data/quota_resume.json` içinde
  tutulur, uygulama yeniden açılınca kurulur; kullanıcı kendi mesajını yazarsa iptal olur. Hata notunda devam saati
  yazar. 8 dil. Canlı deneme: Punch Card sohbeti (Opus) sıfırlanınca uygulama mesajıyla kendiliğinden başladı.
- [x] Sorun: Görevin geçici sunucusu kapanınca (ya da uygulama yeniden başlayınca) "Canlı önizleme" devre dışı.
  Düzeltme: `factory.start_command` README'deki çalıştırma satırını, yoksa package.json / server.js / app.py / PHP'yi
  bulur; düğme "Çalışmıyor - tıklayınca şu komutla başlar" der, `POST /api/sessions/{sid}/factory/start` uygulamayı
  sohbetin süreci olarak başlatıp adresini tarayıcı panelinde açar.
- [x] Sorun: Fabrika cevabının altında `index.html` dosya kartı; tıklayınca sayfa dosya sunucusundan ham açılıyor,
  tasarım ve veri yok.
  Düzeltme: fabrika mesajlarında sunucunun sunduğu sayfa/varlık dosyaları (html, css, js, svg, ico) çıktı kartı olmaz;
  uygulama "Canlı önizleme"den açılır.
- [x] Sorun: phpMyAdmin giriş sayfası açılıyor, parola yazılmıyor.
  Düzeltme: WSL kurulumu `/etc/phpmyadmin/conf.d/aiiq-autologin.php` yazar (yalnız bu bilgisayardaki test veritabanı,
  kullanıcı aiiq); eski kurulumlara ilk açılışta bir kez eklenir. "Veritabanı" düğmesi phpMyAdmin'i doğrudan projenin
  veritabanında açar; ipucunda kullanıcı/parola görünür. SQLite projelerde tablo görüntüleyici kalır. Bu bilgisayarda
  denendi: giriş formu çıkmadan oturum açık geliyor.
- [x] Sorun: Uygulamanın kendi devam mesajı sohbet başlığı oldu ("Claude Code Plan Limit Reset"): ilk tur sınırda
  bittiği için başlık yazılmamıştı.
  Düzeltme: `_make_title` başlığı her zaman kullanıcının ilk isteğinden yazar; uygulama mesajları başlık olmaz.
- [x] Sorun: Değişiklik kartında `data/punchcard.db` tıklanınca kod editöründe NUL karakterleriyle açılıyor.
  Düzeltme: `.db/.sqlite/.sqlite3/.db3` (ve `-wal/-shm/-journal` yan dosyaları) metin sayılmaz; her yerden
  (değişiklik kartı, dosya listesi, "kod editöründe aç", fabrika Veritabanı düğmesi) SQLite editöründe açılır.
- [x] İstek: Fabrikada SQLite için canlı düzenleme, profesyonel SQLite editörü.
  Yapıldı: `SqliteEditor.jsx` + `/sqlite`, `/sqlite/edit`, `/sqlite/sql`. Tablolar/görünümler ve satır sayıları,
  sayfalama (100), sütuna tıklayıp sıralama, tüm sütunlarda arama, hücrede çift tıklayıp düzenleme (Enter kaydeder,
  Esc vazgeçer, NULL yap), satır ekleme formu (NOT NULL işaretli, varsayılanlar ipucu), seçili satırları silme
  (onaylı), "Canlı" (uygulama yazarken 3 sn'de bir yenileme), Yapı sekmesi (sütunlar, PK, NOT NULL, varsayılan,
  indeksler, yabancı anahtarlar, CREATE), SQL konsolu (Ctrl+Enter, sorgu sonucu tablo, betik tek işlemde, hata
  geri alınır). 8 dil. Denendi: Punch Card veritabanında hücre düzenleme, SQL ile geri alma (1 satır değişti), yapı.

## G. Senkron, Antigravity penceresi, büyük görevlerde bağlam kaybı (kullanıcı bulgusu, 17 Aralık gece)

- [x] Sorun: Görevden kalan sunucular, geçmiş silinse de Sunucular bölümünde kalıyor ("g-rev-pilotu-0674 · WSL PHP
  durduruldu").
  Kök neden: sohbet/proje silinince WSL sitesi (`data/wsl_env.json` "sites", Apache vhost, `/var/www/aiiq/<ad>`) ve
  sohbetin arka plan süreçleri bırakılmıyordu; liste sahibi olmayan kayıtları da gösteriyordu.
  Düzeltme: sohbet silinince (projesiz sohbet) `s:<sohbet>` sahipli siteler ve süreçler, proje silinince `p:<proje>`
  siteleri, sohbetlerinin süreçleri ve görevleri kapatılır; bekleyen kota devam planları iptal edilir; oturum kayıtları
  arka planda silinir. `/api/servers` sahibi artık olmayan siteleri (`wsl.orphans`) ve süreçleri listelemez, arka
  planda kapatır. Arayüz silinen sohbetten sonra sunucu listesini yeniler. Denendi: liste boşaldı, vhost ve kopya
  silindi, proje dosyaları yerinde.
- [x] Sorun: Uygulama her kapanışta (pencere kapatma, yeni sürümün eskisini kapatması) bir `cloudflared` tüneli
  bırakıyor; aynı anda üç tünel açık kaldı.
  Düzeltme: `childguard.py`: tünel Windows'ta "uygulama bitince kapan" iş nesnesine bağlanır; her tünel açılışında
  aynı komutla açılmış ve açanı artık yaşamayan eski tüneller PID ile kapatılır (kullanıcının kendi komutlarına
  dokunulmaz). Denendi: bağlı süreç, ebeveyni ani kapanınca kapandı; bağlanmamış yetim bulunup kapatıldı.
- [x] Sorun: Eski bir uygulama örneği (12-16 sihirbaz açılışı) 8300'ü tutmadan çalışmaya devam edip agy ve wsl.exe
  çalıştırıyordu.
  Düzeltme: `launcher.py` sunucu bitince süreci kesin kapatır (`os._exit`, takılan iş parçacıkları onu yaşatmaz);
  açılışta aynı klasör ve veri klasörüyle çalışan, portunu dinlemeyen eski launcher süreçlerini kapatır (yalnız
  launcher.py süreçleri; cloudflared, Ollama, Docker, WSL'e dokunulmaz).
- [x] Sorun: Antigravity cmd penceresi anlık açılıp kapanıyor (ikinci kez bildirildi).
  Kök neden: uygulamanın agy çağrıları değil, agy'nin kendi otomatik güncelleyicisi: son kontrol
  (`~/.gemini/antigravity-cli/last_check.timestamp`) 15 dakikadan eskiyse görünür bir agy.exe konsolu açıyor
  (agy günlüğü: "Spawned background update process"; pencere aynı saniyede yakalandı).
  Düzeltme: `AGY_CLI_DISABLE_AUTO_UPDATE=true` (yalnız küçük harf "true" çalışıyor; "1"/"TRUE" çalışmadı) uygulamanın
  ve başlattığı her agy'nin ortamında; agy'yi uygulama günde bir kez gizli `agy update` ile güncel tutar
  (`data/agy_update.json`, agy çalışırken atlanır). Denendi: zaman damgası geriye alınınca "true" ile pencere çıkmadı,
  güncelleme kod 0, pencere 0.
- [x] Sorun: Hugging Face indirmelerinde symlink uyarısı ve "unauthenticated requests" uyarısı konsola düşüyor.
  Düzeltme: `config.hf_env()`: symlink ve telemetri uyarıları kapalı; kayıtlı Hugging Face anahtarı varsa `HF_TOKEN`
  olarak kullanılır, yoksa hub uyarıları yalnız hata düzeyinde. Denendi: boş önbellekte iki uyarı da çıkmadı.
- [x] Sorun: Ajanın `pip install` komutu uygulamanın kendi `.venv`'ine gidiyor (tasarım gereği: docx, openpyxl hazır
  orada); canlı denemede Flask oraya kuruldu. Projenin eski bir sürüm sabitlemesi uygulamanın paketlerini değiştirip
  uygulamayı bozabilirdi.
  Düzeltme: `venvlock.py` açılışta uygulama paketlerinin sürümlerini `.venv/aiiq-app-packages.txt` dosyasına yazar ve
  `.venv/pip.ini` onu kısıt olarak kullanır: yeni paket eklenir, var olan değişmez. Kurulum aracı kendi
  güncellemelerinde `PIP_CONSTRAINT=os.devnull` ile kilidi aşar. Denendi (atılabilir venv): değiştirme
  `ResolutionImpossible`, ekleme tamam, kurulum aracının güncellemesi tamam.

### Büyük görevlerde bağlam kaybı, aynı hatada çırpınma, tutarsız kod (bulut, App Factory)

Ölçüm: aynı istek (Flask + SQLite kütüphane ödünç takibi, personel girişi, CRUD, 14 gün / 3 kitap kuralları, REST API,
pytest, README), aynı model (NVIDIA nemotron-3.5-super 120B), yalıtılmış veri klasörü.

- Önce (çalışma 1): 25 dakikada 8 aşamanın 1'i; son 10 dakika olmayan bir hata üzerinde 6 hata ayıklama turu ve aynı
  düşüncenin kelimesi kelimesine tekrarı; ilk dakikalarda 3 yanlış "döngü" kesmesi. Elle durduruldu.
- Sonra (çalışma 3): 15,7 dakikada 8/8 aşama, durum ok; testler 12/12 (çalışma bittikten sonra kopyada ayrıca
  çalıştırıldı: 12 geçti); 7 başarısız test çalıştırmasının her birinde farklı hata (400 → uygulama bağlamı → tek
  test), aynı hatada dönme yok; yanlış döngü kesmesi 0. Tek ölçüm, istatistik değil.

- [x] Sorun: Model kendi yazdığı `seed.sql`'i (iki demo ödünç ekliyordu) düşüncesinde "seed'de ödünç yok" diye
  hatırladı; taze test veritabanında "kitap zaten ödünçte" hatasını hayalet bir hata sanıp iki uzun düşünce turu
  harcadı, sonra testi kendine uydurdu. Dosyayı hiç okumadı.
  Düzeltme: çalışma belleği her `.sql` dosyası için hangi tabloya kaç INSERT yaptığını gösterir
  ("inserts into books×5, members×3, loans×2").
- [x] Sorun: Uygulama uzun düşünceyi kesince onu "senin planın, hâlâ geçerli, ona göre davran" diye geri veriyordu;
  yanlış inanç sonraki turun gerçeği oldu. Not, model davrandıktan sonra da konuşmada kaldı ve 8 tur sonra aynı 9.000
  karakterlik düşünce kelimesi kelimesine yeniden yazıldı.
  Düzeltme: döngü kesmesinde not "doğrulanmış plan değil, dosyalar hakkındaki bilgisi hafızadan" der, düşüncenin
  andığı görev dosyalarını adıyla sayar ve önce onları diskten okumasını ister; bu not yalnız bir tur taşınır, model
  davranınca tek satıra iner. Kullanıcıya görünen not 8 dilde güncellendi.
- [x] Sorun: Turlar arası tekrar yakalanmıyordu: her tur kendi içinde döngü değildi, yalnız uzunluk sınırı kesiyordu.
  Düzeltme: bir turun düşüncesinde önceki turlardan birinin 600 karakteri kelimesi kelimesine geçerse tur döngü
  olarak kesilir (bağlantı kopmasıyla tekrarlanan istek sayılmaz).
- [x] Sorun: İlk dakikalarda 3 "düşüncede tekrar" kesmesi yanlıştı: düşüncede taslağı yazılan 4 tablolu şemada
  `id INTEGER PRIMARY KEY AUTOINCREMENT,` satırı 4 kez geçti, kapanmış kod bloğu döngü sayıldı (yalnız açık blok
  atlanıyordu). Gerçek metinle yeniden üretildi (978 karakterde kesiyordu, canlı çalışmayla aynı).
  Düzeltme: kapalı kod bloklarındaki satırlar sayılmaz; aynı kod bloğunun 3 kez yazılması ayrıca döngü sayılır.
  Denendi: şema taslağı kesilmiyor, düzyazı döngüsü ve 3 kez aynı kod bloğu kesiliyor.
- [x] Sorun: İlk kopmada uygulamanın kaydı yalnız yapılacaklar listesini taşırken "Bunların hepsi YAPILDI" diyordu;
  model "klasör boş ama her şey bitmiş" çelişkisine bir tur harcadı.
  Düzeltme: hiçbir şey yapılmadıysa kayıt bunu açıkça söyler; yapılacaklarda [x] bitti, [>] şimdiki, [ ] açık
  (açık iş bitmiş sayılmaz) diye yazar.
- [x] Sorun: Flask/Python projelerinde dosyalar arası bağlar çalışma belleğinde görünmüyordu (yalnız PHP/HTML/JS):
  yazılmamış şablonu render eden rota, olmayan rota adına `url_for` veren sayfa "tam" görünüyordu.
  Düzeltme: çalışma belleği `render_template`, Jinja `extends/include`, `url_for('static', ...)`, göreli Python
  importları ve Express `res.render` bağlarını izler; eksik dosyayı ve rotası olmayan `url_for` adını (tanımlı rota
  adlarıyla) söyler; her Python dosyasında rota adları listelenir. Denendi: örnek klasörde eksik şablon, eksik modül,
  eksik static ve yanlış `url_for('book_list')` yakalandı; canlı çalışmanın kodunda yanlış bulgu yok.
