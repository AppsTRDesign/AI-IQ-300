# AI IQ 300 · Özellikler

Bütün özellik listesi, mimari ve beceri içe aktarma. [README](../README.tr.md) sayfasına dön · [English](FEATURES.md)

## 🚀 Özellikler

**Ajan ve orkestrasyon**
- **Gerçek araç kullanımı:** Ollama, OpenAI uyumlu API'ler ve Anthropic için native function calling. Qwen-XML, Hermes-JSON ve Mistral biçimlerini tanıyan evrensel ayrıştırıcı; ham araç sözdizimi sohbete sızmaz.
- **Çoklu ajan:** Asistan, Planlayıcı, Kodlayıcı, Hata ayıklayıcı ve Test uzmanının yanında hazır profesyonel ajanlar: `@researcher` (kaynaklı web araştırması), `@comparer` (tablo ve net öneriyle ürün karşılaştırma), `@writer` (makale; mevcut Word/Markdown dosyasına da yazar), `@prompt-wizard`, `@skill-maker` ve `@agent-maker`. Komut hata verince otomatik hata ayıklama döngüsü devreye girer. `@ajan` ile rol değiştirilir.
- **Kesintisiz görevler:** Uzun işler bitene kadar sürer. Model bir sonraki adımı söyleyip durursa, boş cevap verirse ya da listede açık madde kalırsa görev devam ettirilir. Yarıda kalan iş "devam et" ile kaldığı yerden sürer.
- **Görev sürerken mesaj:** mesajlar yazı kutusunun üstündeki kuyrukta bekler (düzenle, sil, hemen oku) ve modelin okuduğu yerde bir adım olur; bir yanıtın iki dosyası arasında da okunur.
- **Canlı yapılacaklar listesi:** Çok adımlı işlerde model gerektiğinde listeyi kendisi açar, maddeleri ilerledikçe işaretler; liste sohbetle senkron kalır.
- **Otomatik yetenek algılama:** Model, isteğe uyan yeteneği kendisi seçip yükler; yüklenene kadar her yetenekten talimatta yalnızca bir satır bulunur. Hazır olanlar: `/web-research`, `/web-summary`, `/web-report`, `/web-to-doc` (mevcut Word/Excel/Markdown belgesine yazar), `/compare`, `/article`, `/prompt`, `/docs`, `/webapp`, `/git`. Yetenek çağrıldığında son istek hedeflenir, önceki sohbet konusuna kayılmaz.
- **Token tasarruflu araç setleri:** bir ajan ya da yetenek kendi araçlarını listeleyebilir (dosyasında `tools:`); kullanılırken modele yalnızca bu araçların tanımı gider, %60–85 daha küçük; küçük modeller daha az yanlış araç çağırır.
- **Yetenek ve ajan üreticiler:** `@skill-maker` / `@agent-maker` anlattığınızı profesyonel bir yetenek ya da ajana dönüştürür, doğrular (biçim, araçlar, uzunluk) ve onayınızla `skills/` ya da `agents/` klasörüne ekler; hemen `/` veya `@` ile kullanılır.
- **Web sayfası ekran görüntüsü:** Claude'daki gibi model gerektiğinde görüntü alır: bir sayfayı yapınca ya da değiştirince (masaüstü ve telefon görünümü) veya bir sitenin nasıl göründüğü sorulunca. Cihaz, tam sayfa, tek öğe, koyu tema, PNG/JPEG/PDF seçilebilir. Görüntü adımların altında küçük resim olarak çıkar, tıklayınca görüntüleyicide açılır; resim göremeyen modellere sayfanın gerçek metni verilir, sayfada olmayanı uydurmazlar.
- **Hedef ve plan modları:** Hedef modunda model, hedefe ulaşana kadar kendi başına çalışır; plan modunda önce plan çıkarır.
- **Ajan takımları (paralel ve aşamalı):** Çoklu model havuzu açıkken model büyük bir işi 1–6 parçaya böler; her üye farklı bir bulut modelde çalışır. Bağımsız parçalar aynı anda, birbirine bağlı parçalar aşama aşama çalışır; sonraki aşama öncekilerin sonucunu alır (kendi araç döngüsüyle okur, yazar, düzenler, komut çalıştırır). Üyeler birbirine mesaj atar ve ortak görev listesini kullanır (ekler, üstlenir, bitirir). Canlı görev panosu her üyenin modelini, durumunu, adımlarını, dosyalarını, raporunu, mesajları ve ortak listeyi gösterir.
- **MCP sunucusu:** Ayarlar > MCP > Başka programlar, uygulamanın araçlarını bilgisayardaki diğer yapay zekâ programlarına `http://127.0.0.1:<port>/mcp` adresinden sunar (Streamable HTTP, token, yalnızca bu bilgisayar, salt okuma / standart / tam erişim). Tek tıkla Claude Desktop, Claude Code, Codex, Antigravity CLI, Cursor, VS Code, VS Code Insiders, Windsurf ve Gemini CLI'a eklenir. Uygulamanın araçlarının yanında `list_models` (havuz ve kodlama ajanları, canlı kota ve performansla, iş türüne göre de), `ask_model` / `ask_models` (havuz modellerine bir ya da altıya kadar parça aynı anda, isteğe bağlı başka bir modelin denetimiyle) ve `health_check` sunar.
- **İnternet adresi (ngrok):** Ayarlar > MCP > Başka programlar > İnternet adresi, aynı araçları MCP destekleyen her programa (Claude, Claude Desktop, Claude Duet, Codex, Cursor...) başka bilgisayarlardan da dört adımda açar: ngrok'u kurun, ücretsiz ngrok hesabının authtoken'ını bir kez yapıştırın, bağlantıyı açın, gizli adresi programa ekleyin. Hesabın sabit adresi bir kez yapıştırılınca adres bir daha değişmez. Uygulama ngrok'u arka planda kendisi başlatır ve her açılışta yeniden bağlanır. İnternetten yalnızca gizli adrese ve araçların oluşturduğu her dosyanın 24 saatlik indirme bağlantısına ulaşılır, uygulamanın sayfalarına ulaşılmaz. Erişim salt okuma, standart veya tamdır. Adres 10 dakikada bir denetlenir. Engellenen ya da değişen adres ve bu sürümün yanıtlayamadığı bir istek hem o sayfada hem bildirimle gösterilir. Duet uygulamada model olarak seçilemez ve kredisi okunamaz, çünkü Claude ikisi için de bir arayüz sunmuyor.
- **AI programlarının klasörleri:** Her MCP programı kendi klasöründe, her konuşma için ayrı bir klasörde çalışır. Dosyalar > AI programları bunları telefonda da gösterir ve yönetir.
- **Arka planda çalışma:** Terminali kapattıktan sonra da, bilgisayar açık kaldıkça MCP ve uzaktan kontrol pencere olmadan sürer (Ayarlar > MCP > Başka programlar ya da Uzaktan kontrol).
- **Konteynerler için tek komut:** `python backend/mcp_start.py` uygulamayı penceresi olmadan başlatır ve araçlarını stdio üzerinden sunar; veri klasörü ayrıdır (`AIIQ_DATA`). Kendi bilgisayarınızda bunun yerine Başka programlar'ı kullanın.
- **MCP istemcisi:** Ayarlar > MCP'den Model Context Protocol sunucularını bağlayın: her birinde tek Bağlan düğmesi olan 74 bağlayıcılı dizin (Google Workspace, Notion, GitHub, Figma, Stripe…), resmî kayıt defteri, `.zip` / `.mcpb` / `.dxt` dosyası, yerel bir porttaki sunucu ya da kendi stdio komutunuz veya HTTP adresiniz. Araçları her sohbette modele sunulur. Salt okunur araçlar onaysız, diğerleri onayla çalışır; tokenlar şifreli anahtar deposunda kalır. Çöken sunucu bir sonraki çağrıda yeniden başlar. Yerel program olan sunucular ilk kullanımda başlar, boş kalınca kapanır (Ayarlar > Genel > Performans).
- **Akıllı kod düzenleme:** Dosyanın tamamını yeniden yazmak yerine kısmi düzenleme (`edit_file`, SEARCH/REPLACE blokları, girinti toleranslı eşleşme), proje içi kod arama ve satır aralığıyla okuma.
- **Söz dizimi ağacı (Tree-sitter):** 20'den fazla dilde kesin fonksiyon/sınıf/metot bilgisi, her proje sohbetinde kod haritası ve etki analizi: model bir değişiklikten önce dokunduğu şeyi kullanan dosyaları görür (yorum ve metin içindeki eşleşmeler sayılmaz). Gramer çevrimdışı indirilemezse regex'e döner.
- **Her yazmadan sonra kod denetimi:** gerçek bir dil sunucusu ya da derleyici (pyright, TypeScript, PHPStan, javac, Kotlin derleyicisi) her değişikliği onu kullanan dosyalara karşı denetler; model yalnız yeni ve kesin hataları satırlarıyla alır, her mesajla projenin kesin haritası da gider. Takım üyeleri, Codex ve Claude Code için de aynı.
- **Akıllı korumalar:** Aynı sayfanın tekrar tekrar indirilmesi, asılsız "dosya oluşturdum" iddiaları, uydurma mutlak yollar ve yanlış dilde cevap otomatik düzeltilir. Bilgi sorularında yalnızca okuma araçları verilir, istenmeyen dosya yazılmaz.

**Bağlam ve modeller**
- **Canlı bağlam:** Bağlam görev sürerken her adımda sayılır. Uzun görevlerde eski dosya içerikleri kırpılır, gerekirse adımlar özetlenir; görev pencere dolduğu için kopmaz. Kategori bazlı istatistikler, %80 eşikte sıkıştırma ve kalıcı oturum özetleri.
- **Model seçiciden bağlam ayarı:** Yerel modellerin bağlam boyutu model seçicideki etiketten kaydırıcıyla ya da hazır düğmelerle (8K–262K) değiştirilir; Ayarlar ve bağlam paneliyle anında senkron kalır. Bu, modelin penceresidir: yerel modelin istekleri onu doldurabilir. Bulut modellerinde bunun yerine istek başına ayrı bir bütçe var (normalde 96K, en çok 200K, Ayarlar > Bağlam); 1M'lik pencere her isteğin o kadar taşıması gerektiği anlamına gelmez.
- **33 sağlayıcı:** dördü yerel (Ollama, LM Studio, llama.cpp, Colibri), 29'u bulut: OpenAI, Anthropic, Gemini, OpenRouter, Groq, NVIDIA NIM, Cloudflare Workers AI, DeepSeek, Mistral, xAI, Together, EVREN ve diğerleri. Modeller sağlayıcı bazında paralel ve anlık yüklenir; araç/görsel/düşünme rozetleri görünür. **Sağlayıcı ekle** hazır yerel sağlayıcıları (Ollama, LM Studio, Colibri) adres ve ayarları dolu olarak sunar ve var olan bir kimliğin üzerine asla yazmaz.
- **Model performansı** (Ayarlar > Modeller): model başına görev, hata, yarım kalan görev, ilk token bekleme, tur süresi, istem okuma hızı ve yazma hızı (tk/sn); telefonda her model bir kart olarak görünür.
- **Çoklu model ve kotalar:** Yetenek etiketli bulut modeli havuzu. Kota, kredi ya da hız sınırı dolunca görev en müsait modelle sürer; ajanlara ayrı model atanabilir; model bir alt işi başka modele verebilir (`ask_model`). Yenilenme zamanlarıyla 5 saatlik ve haftalık kullanım, kendi sınırlarınız. Yerel modeller havuza girmez.
- **Çaba ayarı:** Model seçicinin yanındaki gösterge menüsü, modelin gerçekten desteklediği düşünme seviyelerini API verisinden alır: OpenRouter `reasoning.effort`, OpenAI `reasoning_effort`, Anthropic düşünme bütçesi, Gemini `thinkingBudget`, Ollama `think`. API'si bunu sunmayan modellere (çoğu yerel model) seviye talimat olarak iletilir. Anthropic'te genişletilmiş düşünme araç kullanan görevlerde de çalışır (imzalı düşünme blokları araç turları boyunca korunur).
- **Model profilleri:** Model başına düşünme, görsel girdi, akış ve araç çağrı biçimi (yerel / etiket) açma-kapama; sıcaklık ve en fazla çıktı ayarı.
- **Yeniden deneme:** Meşgul (503) ya da hız sınırına takılan sağlayıcılar artan bekleme süreleriyle yeniden denenir, gerekirse model değişir; görev tek hatada ölmez.
- **Yerel programlar uygulamadan:** Ollama, LM Studio, llama.cpp ve Colibri'nin anahtarı programı başlatır ve durdurur; yanında yeniden başlatma düğmesi var. Dördü tek model havuzunu paylaşır; birinde indirilen model kopyalanmadan ötekilerde de listelenir.
- **Bellek dostu:** Başka bir yerel modele geçince ya da yerel program kapatılınca yüklü model RAM'den ve VRAM'den çıkar.
- **Her model kendi biçiminde:** araç çağrısının biçimi, düşünme anahtarı, düzeyleri ve örnekleme modelin kendi sohbet şablonundan okunur; yeni bir açık model uygulama güncellemesi beklemeden çalışır, sunucunun reddettiği ayar gönderilmez.
- **Kararı model verir:** mesajınızdaki hiçbir kelime araç açmaz ya da kural eklemez. Model araç gruplarını görür ve işin gerektirdiğini açar; `/beceri`, `@ajan`, `#MCP` ve + menüsü sizin doğrudan seçiminizdir.
- **Yalnızca değişen gönderilir:** değişmeyen bağlam yinelenmez, uzun test çıktısı model için kısaltılır, isteğin başı aynı kalır ve ön bellek tutar. Yerel modelde istem siz yazarken önceden okunur.
- **Yavaş donanıma dayanıklı:** Model bir dosyayı sessizce yazarken "Hazırlanıyor · N sn" göstergesi çıkar; uzun üretimler zaman aşımına düşmez.

**Çalışma alanı**
- **Profesyonel IDE:** Monaco editör, klasör ağaçlı ve türe göre filtreli dosya yöneticisi, süreç paneli, git zaman makinesi.
- **Belge üretimi ve önizleme:** Word, Excel, PDF ve PowerPoint. Üretilen belgeler sohbette türüne göre renkli kart olarak görünür; karta ya da cevaptaki belge yoluna tıklayınca uygulama içinde önizlenir (Excel: SheetJS, Word: docx-preview, PDF: tarayıcı görüntüleyicisi, PowerPoint: slayt kartları).
- **Çizim ekranı ve resim düzenleyici:** Kalem, çizgi, ok, dikdörtgen, elips, yazı, silgi, renkler, geri al/yinele. Eklenen bir resme tıklayıp üzerine işaret koyun; düzenlenen resim orijinal çözünürlükte ekin yerine geçer (silgi fotoğrafa dokunmaz).
- **Ekler:** Dosya ve klasör yükleme (klasör yapısı korunur), sohbetin her yerine tam ekran bırakma alanıyla sürükle-bırak, yapıştırma ve sesle yazma.
- **Web araştırması:**
  - Önce sizin arama API'leriniz kullanılır: Google, Yandex, Bing, Brave, Tavily, SearXNG.
  - Yoksa ücretsiz ddgs (Google, Yahoo, Bing, Yandex, Brave) Wikipedia ve Wikidata ile birlikte çalışır; en son çare arka planda hazır bekleyen tarayıcıdır.
  - Sonuçlar motorlar arasında birleştirilir, konu dışı olanlar elenir. Sorun çıkaran motor dinlendirilir.
  - Sayfalar yapısal verileriyle okunur; okunamayan sayfa için arşiv kopyası kullanılır.
  - Cevaplar kaynaklıdır. Bot doğrulamaları çözülmez.
- **Harita ve mekânlar:**
  - `places` aracı semt, adres ya da koordinat çevresindeki mekânları bulur: mesafe, adres, telefon, web sitesi ve saatler.
  - Ücretsiz OpenStreetMap ile çalışır; anahtar girilirse Google/Yandex Places ile puan ve yorum da gelir.
  - Etkileşimli harita sayfaları çizer.
  - Yetenekler: `/place-research`, `/place-compare`, `/map-market` (rakipler, boşluklar, SWOT, pazarlama stratejisi) ve `/catalog`.
- **Bellek:** her sohbetin kendi belleği, her projenin de bütün sohbetlerinin paylaştığı bir belleği var; model kalıcı bilgileri (kararlar ve nedenleri, düzeltmeleriniz, tercihler, adresler) görev bitince kendisi saklar, cevabın altındaki kart ne kaydedildiğini gösterir. Notlar `.md` dosyalarıdır; not listesi (`MEMORY.md`) her görevin başında okunur, `recall` notları açar ve arar. Ekip üyeleri, Codex, Claude Code, Antigravity ve MCP ile bağlanan programlar aynı belleği kullanır; Claude Code, Codex, Gemini CLI, Cursor, Windsurf, Copilot ve Cline'ın hafıza ve kural dosyaları **içe aktarılır** (anahtar ve şifreler gizlenir). Kurallar `AIIQ.md` (Proje kuralları) ve Ayarlar'da kalır. Sohbetin yanındaki **Ortam paneli** her notu gösterir, düzenler ve siler, talimatları düzenler, yapay zekâyla AIIQ.md taslağı yazar ve komutlar için proje başına ortam değişkenlerini tutar.
- **Komutların çalıştığı yer:** sohbet ya da proje için yer seçilir: bu bilgisayar, WSL'deki bir Linux dağıtımı, SSH ile bağlanılan bir makine, GitHub Codespace, Dev Tunnel ya da uzak bir Windows makine (PowerShell). Şifre bir kez sorulur ve saklanmaz. Dosyalar iki yönde eşit tutulur, orada başlatılan sunucu `localhost` adresinde açılır; bütün modeller, ekip üyeleri, kodlama ajanları ve MCP programları seçilen yerde çalışır.
- **Resim ve sayfalar:** Üretilen resimler yakınlaştırılabilir görüntüleyicide, HTML sayfaları uygulama içi tarayıcıda açılır.
- **Bildirimler:** bilgisayar, telefon ve tarayıcı, Discord, Telegram ve SMS; her birinin Ayarlar > Bildirimler'de kendi anahtarı var. "Bir sohbet bitince" ve "Onayınız beklenince" ayrı ayrı açılır. Bütün kanallar kapalıysa hiçbir şey gönderilmez.
- **Kurulu parçaların güncellemesi:** Ayarlar > Modüller 17 parçanın (kodlama ajanları, JDK, Gradle, Kotlin, Flutter, Ollama, LM Studio, Docker…) kurulu ve en yeni sürümünü gösterir, düğmeyle ya da günde bir kez kendiliğinden günceller. Android SDK düzeyleri tek tek açılıp kapanır.
- **Ses ile yönetim:** Cevaplar otomatik ya da her cevabın altındaki hoparlörle okunur. Doğal Microsoft sinir ağı sesleri (edge-tts, ücretsiz, anahtarsız) kadın/erkek etiketiyle listelenir ve her dil için ayrı seçilir; çevrimdışıyken tarayıcı sesleri kullanılır. Emojiler, semboller ve metin ifadeleri okunmaz. Sesli komut modunda konuşma kutuya yazılır, sesli komutlar uygulamayı yönetir: "gönder", "durdur", "onayla", "reddet", "yeni sohbet", "oku", "sus".
- **Yerel Türkçe ses paketleri:** 18 açık kaynak Türkçe TTS motoru (Seda, Supertonic 3, Pocket-TTS, XTTS v2, Kızagan, Fish S2 Pro ...) Ayarlar > Sesler'den ya da kurulumdan, her biri kendi ortamına kuruluyor; uygulama bilgisayarın onları çalıştırıp çalıştıramayacağına bakıyor. Sesler kurulumda ölçülüyor (kadın/erkek gerçek perdeden), bazılarında duygu ya da referans sesten klonlama var, lisanslar görünüyor. Aynı anda en fazla üç ses modeli yüklü kalıyor; en uzun süredir boşta olan önce kapatılıyor.
- **Bulut sesleri:** kendi anahtarınızla ElevenLabs, OpenAI TTS, Google Cloud TTS, Gemini TTS ve Azure AI Speech (sohbet sağlayıcıları gibi anahtar, test ve model). Sesleri tüm ses seçicilere katılıyor ve yalnızca seçildiğinde kullanılıyor. Her seçici motora göre süzüyor: her yerel motor, her kurulu ses paketi ve her bulut servisi, ses sayılarıyla.
- **Uzaktan kontrol:** telefonu QR kodla eşleştirin (Ayarlar > Uzaktan kontrol) ve bilgisayar açıkken uygulamayı oradan kullanın: telefondan gelen görevler onay ister, Cloudflare tüneli ev dışında çalışır, görev bitince bildirim gelir. Varsayılan olarak kapalı.
- **Web Fabrikası:** **+ > Web Fabrikası** tek isteği sekiz aşamada (mimari, backend, frontend, veritabanı, sunucu, QA, güvenlik, yayın) canlı bir panoda web sitesine ya da web uygulamasına dönüştürür.
- **Uygulama Fabrikası:** **+ > Uygulama Fabrikası** tek isteği sekiz aşamada (plan, tasarım, özellikler, veri, derleme, cihaz testi, inceleme, yayın) emülatörde denenmiş bir Android / iPhone uygulamasına ve APK'ya dönüştürür.
- **PHP / MySQL test sunucusu (WSL2, Windows):** Ubuntu + Apache + PHP + MySQL + phpMyAdmin + Composer; `install.bat` ya da modelin kendisi kurar. `wsl_env` aracı her projeyi kendi portunda yayınlar, veritabanı oluşturur, Linux komutlarını (composer, artisan, phpunit) çalıştırır ve siteleri arka planda test eder.
- **Tam ElevenLabs:** anahtarınızın tüm modelleri, uygulama içinde topluluk ses kütüphanesi (arama, dil, aksan, kullanım alanı, cinsiyet, yaş, sıralama), ses ekleme / silme, temizlenmiş klon kaydını anlık ses klonu olarak gönderme ve pro ses ayarları (stabilite, benzerlik, stil, konuşmacı güçlendirme, dil zorlama, kalite). Her bulut ses servisi için **kalan kredi** (ElevenLabs'te gerçek bakiye, diğerlerinde uygulamanın harcaması ve ücretsiz kota).
- **Her yerde duygulu seslendirme:** sesli yanıtlarda, yazıdan seste, Video Stüdyosu'nda ve klon stüdyosunda tek duygu, yoğunluk ve satır içi etiketler (`[laughs]`, `[whispers]` ...). ElevenLabs v3/v4 bunları oynar, Gemini ve gpt-4o-mini-tts yönerge, Azure SSML stili olarak alır, duygulu yerel paketler ve Chatterbox kendi yoluyla uygular; Ayarlar > Sesler > Duygu rehberi hangi motorunuzun ne yaptığını gösterir.
- **Ses klonlama stüdyosu:** sesinizi kaydedin ya da yükleyin, kalite puanını görün (gürültü, kırpılma, süre, perde), temizleyin (gürültü, uğultu, tık, sert s, sessizlikler, seviye), orijinalle temizlenmişi karşılaştırın, her klonlama motorunda dinleyin, sonra seslendirici olarak saklayın ya da varsayılan ses yapın.
- **Oturum sistemi:** Her sohbet için `chat/<id>-session/` klasöründe transcript, özetler, durum dosyası ve yüklemeler.
- **Güvenlik:** API anahtarları ve giriş jetonları diskte şifreli durur (Windows DPAPI; macOS ve Linux'ta Keychain ya da Secret Service); Google bağlantısını kesmek Google'daki erişimi de iptal eder. Üç izin modu (Onay iste / Benim için onayla / Tam erişim). Tam erişimde bile yıkıcı komutlar için akıllı güvenlik çiti. **Onaydan önce fark:** bir dosya değişikliği onay istediğinde kart, karar vermeden önce tam olarak neyin değişeceğini gösterir (eklenecek satırlar yeşil, silinecekler kırmızı; yeni dosyada tüm içerik, silmede silinecek içerik).
- **Arayüz:** Gece/gündüz teması, tam mobil uyum (ayarlar ve paneller kendi sütun genişliğine göre düzenlenir; dar pencerede metin sıkışmaz), tıklayınca açılıp kapanan menüler, yukarı kaydırınca en son mesaja indiren düğme ve otomatik düzen denetimi (4 genişlik × TR/EN: taşma, üst üste binme ve yapışık düğme yok); Türkçe, İngilizce, Almanca, Fransızca, Portekizce, Arapça, Japonca ve Çince hazır, yeni diller tek tıkla otomatik çevrilir (ajan ve yetenek metinleri dahil).

**Otomasyonlar**
- **İş akışı stüdyosu:** **Otomasyonlar** sayfası araçları sürükle-bırak tuvalde adımlara bağlar: kayıtlı her araç bir adımdır (argümanları aracın şemasından form olarak gelir); ayrıca yapay zekâ istemi (isteğe bağlı JSON cevap), koşul (birkaç kural ya da modele soru), bekleme (süre ya da belirli saate kadar), Google (Drive'a yükle, e-posta, tablo satırı), bildirim (dosyayla) ve yanıt adımları. Araç açıklamaları, ipuçları ve sorunlar uygulamanın dilinde. Değerler adımlar arasında `{{adım.output}}`, `{{adım.files}}` ve `{{adım.json.alan}}` ile akar.
- **Zamanlama ve mesajlar:** elle, gün seçimiyle her gün belirli saatte, bir kez, her ay, N dakikada bir, cron ifadesiyle ya da Telegram, Discord, WhatsApp, SMS veya bir web kancasından mesaj gelince (yanıt adımı gönderene cevap verir); açık bir zamanlı akış uygulama açıkken çalışır, kaçan çalıştırmayı yapabilir ve çalıştırmalar kaçmasın diye Windows'u uyanık tutar.
- **Çalıştırmalar:** canlı adım durumları, adım başına yeniden deneme ve süre sınırı, onaylarıyla sohbetteki izin modları, önce sonucu gösteren son 40 çalıştırmalık geçmiş. Tek bir adım denenebilir, yarıda kalan çalıştırma kaldığı yerden sürer. Şablonlar (müşteriye otomatik yanıt, Telegram asistanı, mesajla bilgisayar durumu, günlük haber videosu, site kontrolü, Drive'a haftalık rapor) ve modelin tek cümleyi iş akışına çevirdiği **Cümleden**.

## 🏗️ Mimari

> Klasör yapısı ve tam özellik geçmişi: [PROJECT_STATE.tr.md](PROJECT_STATE.tr.md) · [English](PROJECT_STATE.md)

```
backend/   FastAPI · ajan orkestratörü · ajan takımları · sağlayıcı adaptörleri · MCP istemcisi · Tree-sitter · süreç yöneticisi · politika
           Playwright ekran görüntüleri · edge-tts sesleri · iş akışı motoru ve zamanlayıcı (backend/app/workflows)
frontend/  React + Vite + Tailwind · Monaco · Zustand · SheetJS · docx-preview
agents/    Ajan rolleri (Markdown)        skills/    Yetenekler (Markdown)
languages/ tr.json · en.json · de.json · fr.json · pt.json · ar.json · ja.json · zh.json
chat/      Her sohbete bir klasör: chat/<sohbet kimliği>/ (dosyaları) + .session/ (kaydı); chat/projects/ (klasör seçilmeden açılan projeler)
screenshots/ Bu README'deki banner ve ekran görüntüleri
```

### 🔀 Bir mesaj nasıl işlenir

> Tur tur sıralama şeması ve ajan ekibi akışıyla tam çalışma şeması (GitHub şemaları çizer):
> [WORKFLOW.tr.md](WORKFLOW.tr.md) · [English](WORKFLOW.md)

<p align="center"><img src="../screenshots/workflow-tr.png" width="640" alt="AI IQ 300 çalışma şeması"></p>

## 🧩 Başka araçların komutlarıyla beceri ekleme (npx skills, hf skills, gradio skills)

Beceri kurulum komutları `SKILL.md` talimatlarını bir ajanın beceri klasörüne kopyalayıp kapanır; bunlar **MCP sunucusu değildir**, o yüzden sunucu olarak başlatılamaz. AI IQ 300 bu komutları tanır ve **Beceriler** olarak içe aktarır:

| Komut | Ne içe aktarılır |
|---|---|
| `npx skills add sahip/depo` (`npx -y`, `bunx`, `pnpm dlx`, `yarn dlx` da olur) | O GitHub deposundaki tüm `SKILL.md` dosyaları, seçmeniz için (`--skill ad` seçili gelir) |
| `sahip/depo`, `https://github.com/sahip/depo`, `…/tree/main/klasor` | Aynısı: tüm depo ya da bir klasörü |
| `hf skills add [ad]` | Hugging Face beceri pazaryeri (25 beceri); ad yoksa `hf` komutundaki gibi `hf-cli` |
| `gradio skills add` | Gradio'nun kendi becerisi (Gradio arayüzleri kurmak) |
| `gradio skills add kullanici/space` | O Hugging Face Space'in API'sinden üretilen beceri: her uç nokta, parametreleri ve hazır Python çağrısı |

**Nerede:** Komutu **Beceriler** sayfasındaki içe aktarma kutusuna ya da MCP sunucu formuna yapıştırın; formda Kaydet yerine **Becerileri içe aktar** düğmesi çıkar. Böyle bir komutla "Başlatılamadı" olan sunucu kartında da aynı düğme vardır (içe aktarmadan sonra işe yaramayan sunucu kaydı silinebilir).

**Nasıl çalışır:** Bir seçim penceresi becerileri listeler (gruplu, aranabilir, açıklamalı; daha önce aktarılanlar işaretli). Seçilen her beceri kaynağıyla kaydedilir; tekrar içe aktarmak kopya oluşturmaz, günceller. Aynı adlı yerleşik bir beceri asla ezilmez (yenisinin önüne sahibinin adı eklenir). Becerinin yanındaki dosyalar (referanslar, betikler) bağlantı olarak eklenir; beceri onlara yönlendirince model açar. Her beceri modelin istemine kısa bir satır ekler (~40 token); pencere toplamı gösterir ve tek seferde en fazla 60 beceriye izin verir - yalnızca kullanacaklarınızı seçin. `--global`, `--force`, `--cursor`, `--claude`, `--dest` gibi bayraklar yok sayılır: beceriler her zaman uygulamanın kendi Beceriler bölümüne gider.
