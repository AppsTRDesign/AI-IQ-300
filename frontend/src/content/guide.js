// Wiki-style Guide (TR/EN): categories -> articles written in Markdown. Other languages fall back to English.
// Article ids are shared by both languages, so the open article stays the same when the language changes.

const tr = {
  title: "Rehber",
  intro: "AI IQ 300'ün her özelliği konu konu: soldan bir başlık seçin ya da arayın.",
  search: "Rehberde ara…",
  results: "{n} sonuç",
  empty: "Sonuç bulunamadı. Başka bir sözcük deneyin.",
  toc: "Bu sayfada",
  prev: "Önceki",
  next: "Sonraki",
  topics: "Konular",
  cats: [
    { id: "start", icon: "rocket", title: "Başlarken", articles: [
      { id: "install", title: "Kurulum ve ilk çalıştırma", summary: "install.bat, run.bat ve ilk açılış.", md: `
## Kurulum
1. Proje klasöründe **install.bat** dosyasını çalıştırın. Önce bir **kurulum profili** sorulur: **AI Chat** (sohbet ve araştırma, en az bağımlılık), **Developer** (Git, GitHub CLI, PHP + MySQL / WSL2, mobil test), **Creator** (FFmpeg, yerel sesler, Türkçe ses paketleri), **Ultimate** (hepsi). Seçilmeyen modüller kurulmaz; sonradan install.bat'ı yeniden çalıştırıp daha büyük bir profil seçince yalnızca eksikler eklenir (\`AIIQ_PROFILE=chat|developer|creator|ultimate\` sormadan seçer; seçilen profil Hakkında sayfasında görünür). Python ve Node bağımlılıkları (tokenizer dahil) kurulur; her adım, ilerleme çubuğu, geçen ve kalan süre ekranda görünür, ayrıntılı kayıt \`data/logs\` klasörüne yazılır. Türkçe Windows'ta Türkçe, diğerlerinde İngilizce konuşur.
2. **run.bat** ile uygulamayı başlatın. Sunucu hazır olduğunda (yanıt verdiği an) tarayıcıda **http://127.0.0.1:8300** açılır. Pencerede okunaklı, renkli bir kayıt akar; sık yoklamalar gizlidir (\`run.bat --verbose\` hepsini gösterir, \`run.bat 8400\` başka port).
3. Güncellemeden sonra install.bat'ı bir kez daha çalıştırın ve tarayıcıda **Ctrl+F5** yapın.

## Klasörler
| Klasör | İçerik |
|---|---|
| \`data/\` | Ayarlar, sohbet veritabanı, gizli anahtarlar |
| \`chat/<id>/\` | Projesiz her sohbetin klasörü: dosyaları, indirilenler, üretilen her şey (sohbet silinince silinir) |
| \`chat/<id>/.session/\` | O sohbetin gizli oturum kaydı: mesajlar, özetler, betikler |
| \`chat/projects/\` | Klasör seçilmeden oluşturulan projeler |
| \`skills/\`, \`agents/\` | Yetenek ve ajan dosyaları |
| \`languages/\` | Arayüz dil dosyaları (tr.json, en.json…) |

> Anahtarlar yalnızca \`data/secrets.json\` içinde tutulur ve arayüze hiçbir zaman açık olarak gönderilmez.
` },
      { id: "providers", title: "Sağlayıcı ekleme", summary: "Yerel ve bulut model kaynakları, anahtarlar, Test.", md: `
## Yerel modeller
- **Ollama** ve **LM Studio** anahtar istemez; uygulama açıkken modeller otomatik listelenir. Sağlayıcının anahtarı sunucuyu da yönetir: açınca Ollama ve LM Studio başlar, kapatınca modeller RAM'den çıkar ve sunucu kapanır. Colibri ve llama.cpp, model seçilince başlar.
- **Ortak model havuzu** (Sağlayıcılar, yerel modellerin altında): bir modeli hangi program indirmiş olursa olsun diğerleri de kullanır; dosya kopyalanmaz.
- **Colibri**'de model olarak bir Colibri klasörü ya da diskinizdeki bir \`.gguf\` dosyası verilir; dosya kopyalanmadan okunur.
- LM Studio anlamsız metin üretiyorsa ekran kartınız Vulkan motoruyla uyuşmuyor olabilir: LM Studio'da **Runtime** bölümünden CPU motorunu seçin.
- **Sağlayıcı ekle > Hazır yerel sağlayıcı**: Ollama, LM Studio ya da Colibri seçilince kimlik, adres ve yerel ayarlar kendiliğinden dolar. Zaten ekli olanı yeniden seçerseniz ikinci bir örnek olarak eklenir (ör. \`ollama-2\`); başka bir portta çalışıyorsa adresi değiştirin. Colibri yalnızca bir kez eklenebilir.
- Var olan bir kimlikle kayıt yapılamaz: uygulama uyarır, eski sağlayıcının üzerine yazılmaz.
- Yerel bir modele geçildiğinde diğer yerel modeller bellekten boşaltılır.

## Bellek koruması (RAM / VRAM)
- Yüklemeden önce: modelin ağırlıkları ve bağlam penceresi boş belleğe sığmıyorsa pencere sığacak boyuta indirilir; ağırlıklar tek başına sığmıyorsa model yüklenmez.
- Çalışırken boş bellek azalırsa sırayla: uygulamanın kendi önbellekleri boşaltılır, kullanılmayan modeller bellekten çıkarılır, sonra çalışan modelin bağlam penceresi küçültülür (ör. 16K → 8K).
- **Çalışan model kapatılmaz** ve sohbet hafızası silinmez: mesajlar, özet ve görev ilerlemesi uygulamada tutulur; görev küçük pencerede kaldığı yerden sürer.
- Ekran kartı olan bilgisayarlarda VRAM de izlenir (NVIDIA, AMD, Intel; Windows ve Linux). Eşikler bilgisayarın toplam belleğine göre kendiliğinden ayarlanır.
- Ayarlar > Sağlayıcılar > "Bellek koruması" bölümünden korumayı kapatabilir ya da "acil durumda modeli çıkar" seçeneğini açabilirsiniz (varsayılan kapalı).

## İlk istem boyutu
- Yavaş modeller (CPU'da yerel modeller, yoğun ücretsiz bulut modelleri) görevin ilk isteğindeki kuralları ve araç tanımlarını okurken bekletir. **Yalın istem** aynı bilgiyi yaklaşık yarı token ile verir: kısa kurallar, tek paragraflık yetenek dizini, kısa araç tanımları.
- Model yeteneklerini bu dizinden bilir; gereken araç grubunu \`need_tools\`, beceriyi \`use_skill\` ile kendisi açar. Bir sohbette açılan gruplar o sohbetin sonraki görevlerinde açık kalır.
- Ayarlar > Ajan ve güvenlik > "İlk istem boyutu": Otomatik (yerel, küçük pencereli ve yavaş ölçülen modellerde yalın), Yalın ya da Tam.

## Bulut API'leri
1. **Ayarlar > Sağlayıcılar**'ı açın, sağlayıcıyı etkinleştirin.
2. API anahtarını girin ve **Test**'e basın. Test model listesini ve hata varsa nedenini gösterir.
3. Desteklenenler: OpenAI, Anthropic, Gemini, OpenRouter, Groq, DeepSeek, Hugging Face, **NVIDIA NIM**, **Cloudflare Workers AI**, EVREN, Ollama Cloud ve 20'den fazlası.

## İnternet kesilirse
- Uygulama internet bağlantısını arka planda izler. Bağlantı gidince **"İnternet bağlantısı kesildi"**, gelince **"geri geldi (N sn kesik kaldı)"** bildirimi çıkar.
- Bulut modelle çalışan bir görev yarıda **bitmez**: duraklar, sohbette "İnternet yok — bağlantı bekleniyor" kutusu geçen süreyle görünür. Bağlantı gelince **aynı model**, aynı konuşma ve yapılacaklar listesiyle kaldığı yerden kendiliğinden devam eder; yarım yazılan dosya korunur. Kesinti kotadan deneme harcamaz ve başka modele geçilmez, yani model hiçbir şeyi unutmaz.
- İnternet isteyen araçlar (web araması, sayfa okuma, görsel üretimi…) da bağlantıyı bekler; localhost sayfaları ve yerel modeller kesintiden etkilenmez.
- Bekleme süre sınırı yoktur; isterseniz görevi durdurabilirsiniz. Uygulama kapanırsa görev "yarıda kaldı" olarak işaretlenir ve devam ettirilebilir.

## Akış susarsa (bağlantı denetimi)
- Model cevap yazarken akış 20 sn susarsa uygulama aynı modele küçük, ayrı bir istek gönderir. "Hazırlanıyor" adımında sonucu görünür.
- **Sağlayıcı hemen yanıt veriyor ama akış hâlâ susuyorsa** akış kopmuştur: kesme süresi akışın kendi temposuna göre ayarlanır (en az 90 sn; parça parça gönderen Evren gibi sağlayıcılarda daha uzun), sunucu bağlantıyı canlı tutma sinyalleriyle açık tutuyorsa hiç kesilmez. Yazılan kısım korunur ve model kaldığı yerden sürer.
- Kısa sessizlikler (5-12 sn'lik normal parça araları) artık "veri gelmiyor" uyarısı vermez ve canlı düşünce akışını kapatmaz.
- **Sağlayıcı yavaşsa** model hâlâ çalışıyordur, beklenir. **Hiç ulaşılamıyorsa** internet kontrol edilir; kesikse bağlantı beklenir.

## Belge şablonları ve mod çipleri
- (+) menüsünde Görsel üret, Tanıtım videosu, AI klip, Resimden video, Word, PDF, Excel ve PowerPoint seçilince mesaj kutusuna renkli bir **çip** eklenir; ne istediğinizi çipin yanına yazarsınız. Çip × ile ya da boş kutuda Backspace ile kalkar.
- Belge çiplerinde o formata özel **şablon galerisi** açılır (gerçek önizlemeler). Bir şablon seçilince renkleri, yazı tipi, kapağı ve bölüm düzeni belgeye uygulanır.
- **Şablon oluştur** Şablon Oluşturucu'yu başlatır: model önce şablonları anlatır, sizden bir referans dosyası (PDF, Word, PowerPoint veya görsel) ister; dosyanın renk paletini, yazı tiplerini, başlıklarını ve kapak düzenini tek adımda çıkarıp yeni şablonu kaydeder. Galeride görünür, kendi şablonlarınız silinebilir.
- 35 hazır şablon ve 8 sayfa düzeni vardır: kapaklı rapor, antetli resmî yazı, not, akademik, dergi, fatura/teklif, özgeçmiş, minimal (faaliyet raporu, vaka çalışması, teknik makale, fiyat teklifi, prosedür, iş planı, satış hunisi, stok takibi, ürün lansmanı...). Kapak stilleri: hero, bant, minimal, koyu, fotoğraf, split, editoryal, köşe; numaralı / alt çizgili / büyük harfli başlıklar ve dolu / çizgili / yumuşak tablolar.
- Gönderilen mesajda mod ve şablon, mesaj kutusundaki gibi **çip** olarak görünür.
- Galerideki oklar uçlarda pasifleşir; **Tümünü gör** kartı formatın tüm şablonlarını bir pencerede açar (aşağı kaydırdıkça devamı yüklenir). Şablon yalnızca tasarımdır: başlık, bölümler ve antet satırları belgenin kendi içeriğinden gelir.
- **Resimden video** sohbetin çalışma klasöründeki resimleri ve mesaja eklenenleri gösterir; yeni resim de yüklenebilir.

## Sesler (yerel ve çevrimiçi)
- **Ayarlar > Sesler** altı sekmedir: **Varsayılan ses** (dili seçin, **Değiştir** ile sesi; altında hız ve duygu, perde ve stüdyo **Gelişmiş**'te), **Yerel sesler**, **Bulut sesleri**, **Kendi sesim** (klonlama), **Yedek sırası** (ses konuşamazsa sıradaki) ve **Duygu rehberi**. Dil bütün sekmelerde aynıdır. Sesli yanıtlar, yazıyı sese çevirme, video seslendirme ve Video Stüdyo aynı sesi kullanır.
- **Yerel motorlar (internetsiz):** Piper (hızlı, 50+ dil; Türkçe: Fettah kadın, Eren / Dfki / Fahrettin erkek), Kokoro (çok doğal İngilizce + 5 dil), Chatterbox (en doğal ve duygulu, 23 dil, kendi sesiniz; ayrı ortama kurulur, ~4 GB, işlemcide yavaş). Microsoft'un çevrimiçi sesleri yedektir.
- Sesler ilk dinlemede ya da seçildiğinde indirilir (data/tts). Cinsiyet bilgisi olmayan seslerin kadın/erkek etiketi, sesin perdesi ölçülerek otomatik belirlenir.
- **Stüdyo:** Doğal, Podcast, Yayın (-23 LUFS), Video (-14 LUFS), Sıcak anlatım veya Ham. EQ, de-esser, sıkıştırma ve ses düzeyi standardı tek geçişte uygulanır; isteğe bağlı oda yankısı.
- **Yedek sırası:** motorlar aynı anda çalışmaz. Seçilen ses başarısız olursa aynı dil ve cinsiyetteki sonraki ses kullanılır; kapalı motorlar hiç kullanılmaz.
- **Diyalog:** "Ayşe: ..." / "Can: ..." satırları farklı seslerle okunur (kadın/erkek otomatik ya da konuşmacı başına ses).
- **Video:** seslendirme altında müzik otomatik kısılır; "Altyazı ekle" seçilirse cümleler gerçek zamanlamalarıyla videoya yazılır ve yanına .srt kaydedilir.
- **Kendi sesiniz (Chatterbox):** 5–30 saniyelik kayıt; yalnızca kendi sesiniz ya da izinli bir ses için.

## Kapatılan modeller
- Bir sağlayıcı modeli yeni kullanıcılara kapattığında ("no longer available"), uygulama modeli listeden gizler ve sağlayıcının önerdiği yeni modele kendiliğinden geçer; etkin model de güncellenir.
- Gömme (embedding), ses, koruma (guard) ve yalnızca görsel üreten modeller sohbet model listesinde gösterilmez.

## Cloudflare Workers AI
- API anahtarının yanında **Hesap kimliği (Account ID)** gerekir: Cloudflare panelinde sağ üstteki 32 karakterlik onaltılık kod.
- Ücretsiz plan günde 10.000 nöron verir; bitince (hata 3036) gece yarısına kadar beklenir. Bazı modeller ücretli plan ister (hata 5035): bu model 24 saat atlanır.

## NVIDIA NIM
- \`nvapi-\` ile başlayan anahtarı girin; 80'den fazla model listelenir. Hız sınırında uygulama bekleyip yeniden dener.

## EVREN
- İlk kullanımda 403 alırsanız **Test > Şartları oku ve kabul et** ile kullanım şartlarını onaylayın.
` },
      { id: "models", title: "Model seçimi ve profiller", summary: "Model seçici, bağlam boyutu, çaba, model profilleri.", md: `
## Model seçici
Mesaj kutusunun altındaki seçiciden modeli seçin. Yanındaki boyut etiketi (ör. **33K**) modelin bağlam penceresidir; yerel modellerde buradan değiştirilebilir.

## Çaba
Gösterge simgeli **Çaba** menüsü modelin desteklediği düşünme seviyelerini gösterir. API'sinde bu ayar olan modele kendi seviyesi gider, ötekilere talimat olarak iletilir. **Kapalı** en hızlısıdır; düşünmeyi kapatamayan modelde en düşük seviye seçilir. Seçim o model nerede çalışırsa geçerlidir: sohbet, ekip, otomasyon, MCP. Ofisteki kişiye ve otomasyonun yapay zekâ adımına ayrı seviye verebilirsiniz.

## Model profilleri
**Ayarlar > Modeller > Model profilleri**: model başına düşünme, görsel girdi, akış, araç çağrı biçimi, sıcaklık ve en fazla çıktı uzunluğu. **Otomatik** sağlayıcının bildirdiğini kullanır.

## Yardımcı modeller
**Ayarlar > Modeller > Yardımcı modeller** etkin modelin yapamadığını tamamlar. Model havuzu açıksa ikisi de **Otomatik** çalışır:

- **Görsel model:** etkin model resim göremiyorsa resimleri ona anlatır. Yerel modelde resimler yalnız burada sizin seçtiğiniz modele gider.
- **Yedek model:** etkin model yanıt vermezse, meşgulse ya da kotası dolarsa işi sürdürür. Seçtiğiniz yedek önce, havuz sonra denenir.

## Model performansı
**Ayarlar > Model performansı** her modelin bu bilgisayardaki işlerinden ölçülür:

- **Hangi işte kim iyi:** her iş türünde en yüksek notlu üç model (0–100). Takım üyelerini buna göre seçer.
- **Modeller:** her satırda not, iş sayısı, başarı ve hız. **Sohbet**, **Takım** ve **Danışma** ile ayırabilirsiniz.
- **Ayrıntı:** satıra dokununca iş türüne göre notlar, sonuçlar, ilk token, okuma ve yazma hızı, token ve son işler açılır.

Bütün modeller bu notları bilir. MCP ile bağlanan programlar \`model_performance\` aracıyla sorabilir.
` },
      { id: "tour", title: "Arayüz turu", summary: "Kenar çubuğu, sohbet, adım listesi, paneller.", md: `
- **Sol menü:** projeler, sohbetler, Dosyalar, Yetenekler, Ajanlar, Ayarlar, Rehber, Hakkımızda.
- **Sohbet:** cevabın üstünde **adım grubu** (düşünme, notlar, araçlar), altında yapılacaklar listesi, üretilen dosya kartları ve görev panosu yer alır.
- **Mesaj kutusu:** + menüsü, izin modu, model seçici, bağlam halkası, çaba, sesli komut, mikrofon ve gönder.
- **Sağ paneller:** kod editörü, uygulama içi tarayıcı, belge önizleme, süreç paneli.
` },
    ] },
    { id: "chat", title: "Sohbet ve projeler", icon: "folder", articles: [
      { id: "projects", title: "Projeler ve sohbetler", summary: "Proje klasörü, sabitleme, arşiv.", md: `
- Sol menüde **+** ile proje oluşturun; bilgisayarınızdan bir klasör seçin veya yeni klasör açın. Ajanın tüm çıktıları o klasöre yazılır.
- Projesiz her sohbet kendi klasöründe çalışır (\`chat/<sohbet kimliği>/\`); sohbetler birbirinin dosyalarını görmez. Yeni sohbetin klasörü ilk mesajla oluşur.
- Sohbet ve projelere **sağ tıklayarak** sabitleyin, yeniden adlandırın, arşivleyin veya silin.
- Proje menüsündeki **Proje kuralları** o projedeki her sohbetin uyacağı kuralları yazar (bkz. *Proje hafızası*).
` },
      { id: "files", title: "Dosyalar ve zaman makinesi", summary: "Dosya yöneticisi, git anlık görüntüleri, önizleme.", md: `
- **Dosyalar**: klasör ağacı, türe göre filtre, önizleme, yükleme, yeniden adlandırma ve sağ tık menüsü.
- Proje klasörlerinde her çalışmadan sonra otomatik **git anlık görüntüsü** alınır; **Zaman makinesi** ile istediğiniz noktaya dönün.
- Model mevcut dosyada yalnızca değişen kısmı düzenler; adımı açınca eklenen satırlar yeşil, silinenler kırmızı görünür.
- HTML sayfaları ve localhost adresleri **uygulama içi tarayıcıda** açılır (masaüstü/tablet/mobil görünüm).
` },
      { id: "attachments", title: "Ekler, çizim ve resim düzenleme", summary: "Dosya/klasör ekleme, çizim ekranı, resim üstüne çizim.", md: `
- Dosya ve klasörleri sohbetin herhangi bir yerine **sürükleyip bırakın** ya da + menüsünden yükleyin.
- **Çizim ekranı** (+ menüsü): çizip resim olarak gönderin.
- Eklediğiniz bir resme tıklayın: kalem, çizgi, ok, dikdörtgen, elips, yazı ve silgi. **Uygula ve ekle** resmi orijinal çözünürlükte değiştirir.
` },
      { id: "documents", title: "Belgeler ve önizleme", summary: "Word, Excel, PDF, PowerPoint üretimi.", md: `
- Model **make_doc** aracıyla Word, Excel, PDF ve PowerPoint üretir.
- Belgeler sohbette **kart** olarak görünür; karta tıklayınca uygulama içinde önizlenir.
- **/web-to-doc** yeteneği web araştırmasını mevcut bir Word/Excel/Markdown belgesine yazar.
` },
    ] },
    { id: "agents", title: "Ajanlar ve yetenekler", icon: "bot", articles: [
      { id: "roles", title: "Ajanlar (@)", summary: "Hazır roller ve rol değiştirme.", md: `
Varsayılan asistan sohbete göre davranır: sohbet ederseniz sohbet eder, iş isterseniz araçlarla gerçekten yapar.

| Ajan | Görevi |
|---|---|
| @coder | Kod yazar ve düzenler |
| @tester | Test eder |
| @debugger | Hataları ayıklar |
| @planner | Plan çıkarır |
| @researcher | Web araştırması ve ürün karşılaştırma |
| @reviewer | Biten işi kanıtla denetler, hiçbir şeyi değiştirmez |
| @writer | Makale yazar |
| @skill-maker / @agent-maker | Yeni yetenek / ajan üretir |

Bir komut hata verirse **hata ayıklayıcı** rolü kendiliğinden devreye girer.
` },
      { id: "skills", title: "Yetenekler (/)", summary: "Hazır yetenekler ve otomatik seçim.", md: `
- Araştırma ve yazı: **/web-research** (cevap, özet, rapor, belgeye ekleme), **/compare** (karşılaştırma ve katalog), **/place-research** (mekân, bölge ve rakip araştırması), **/docs** (belge ve makale), **/prompt**, **/flowchart**.
- Yazılım: **/localhost-project** (proje kurma ve çalıştırma), **/web-design** (site, yönetim paneli, üye girişi, uygulama ekranı), **/mobile-app-test**, **/site-test**, **/code-review**, **/git** (Git ve GitHub), **/packages**, **/mcp-servers**, **/remote-server**.
- Medya ve hesaplar: **/video-studio**, **/graphics**, **/social-media**, **/ads-manager**, **/google**.
- Eski adlar (ör. /web-report, /github, /webapp) çalışmaya devam eder.
- **Hazır araçlar:** Becerilerin ve ajanların kendi araçları vardır: site ve panel şablonları, uygulama ekranları, SEO denetimi, güvenlik taraması, form ve erişilebilirlik denemesi, PDF, Excel, altyazı, paylaşım takvimi. Model işe uyan beceriyi kendisi seçer; **/seo** gibi yazarak siz de seçebilirsiniz. Bütün modeller, takım üyeleri, Codex, Claude Code, Antigravity ve MCP programları aynı araçları kullanır.
- Yetenek yazmanız şart değil: model isteğinize uyan yeteneği kendisi seçip yükler. Yetenekler yalnızca gerektiğinde yüklenir.
` },
      { id: "custom", title: "Kendi ajan ve yeteneğiniz", summary: "Oluşturma, içe aktarma, tools: satırı.", md: `
- **Yetenekler** ve **Ajanlar** sayfalarından yenilerini oluşturun, Monaco ile düzenleyin, dosyadan veya GitHub adresinden içe aktarın.
- Dosyaya bir **tools:** satırı eklerseniz o seçildiğinde modele yalnızca bu araçlar gönderilir: araç tanımları %60–85 küçülür, küçük modeller daha az yanlış çağrı yapar.
- @skill-maker ve @agent-maker yeni dosyayı doğrular ve onayınızla ekler; hemen / veya @ ile kullanılabilir.
` },
    ] },
    { id: "auto", title: "Otonom çalışma", icon: "wrench", articles: [
      { id: "tools", title: "Araçlar", summary: "Modelin kullanabildiği araçlar.", md: `
| Araç | Ne yapar |
|---|---|
| write_file / edit_file / read_file | Dosya yazar, kısmen düzenler, okur |
| run / start / stop | Komut çalıştırır, arka plan süreci başlatır/durdurur |
| search_code / symbols / impact | Kod arama, tanım haritası, etki analizi (Tree-sitter) |
| research / web_search / fetch_url | Web araştırması |
| places | Harita ve mekân araması, etkileşimli harita sayfası |
| web_screenshot / browser_check | Sayfa görüntüsü ve görsel test |
| make_doc | Word/Excel/PDF/PPT üretimi |
| todo | Canlı yapılacaklar listesi |
| ask_model / team | Başka modele sorma, ajan takımı (bkz. *Çoklu model ve takımlar*) |
| remember | Belleğe kalıcı not kaydetme, güncelleme, silme |
| mcp | Bağlı MCP sunucularının araçları |
` },
      { id: "review", title: "Değişiklik inceleme kartı", summary: "Bir turun klasörde bıraktığı tüm farklar.", md: `
Her görevin altında **N dosya değişti** kartı çıkar: görev başladığından beri çalışma klasöründe eklenen, değişen ve silinen **her** dosya.

- Kaynak her satırda yazar: **araç** (yaz, düzenle, belge) ya da **komut** (terminal komutu, betik, biçimlendirici, \`npm install\`, kod üreticileri).
- Satıra tıklayınca renkli fark açılır; **Tüm farkları aç** hepsini gösterir; ok simgesi dosyayı editörde açar.
- İkili ya da çok büyük dosyalarda boyut değişimi gösterilir.
- Klasörün görüntüsü görev başlarken arka planda alınır (model ilk cevabını yazarken), değişmeyen dosyalar önbellekten gelir; bu yüzden görev yavaşlamaz. \`node_modules\`, \`.git\`, \`dist\` gibi klasörler sayılmaz.
` },
      { id: "timing", title: "Süre ve performans", summary: "Bir görevin süresi nerede geçti.", md: `
Biten her görevin adım başlığında toplam süre görünür; açınca dağılımı:

| Kalem | Anlamı |
|---|---|
| İlk yanıt | Mesajı gönderdiğiniz andan modelin ilk düşünce/metin/araç çağrısına kadar |
| Model | Modelin tüm turlarının süresi; *ilk token beklemesi* sağlayıcının cevaba başlamadan geçirdiği süre |
| Araçlar | Araç türüne göre (run, write_file, research…), kaç kez çağrıldığıyla |
| Takım | Ajan takımının toplam süresi |
| Ek çağrılar | Özetleme, dil düzeltme, sıkıştırma |
| Uygulama | Geri kalan: uygulamanın kendi işi |

Son görevlerin yüzdelik değerleri (p50 / p95 / en yüksek) \`/api/perf\` adresinde, kısa özeti \`/api/health\` içinde. Böylece yavaşlığın modelde mi, bir araçta mı, takımda mı olduğu ayrı ayrı görülür.
` },
      { id: "steps", title: "Adımlar, notlar ve yapılacaklar", summary: "Adım grubu nasıl okunur.", md: `
- Arka planda olan her şey cevabın üstündeki **adım grubunda** toplanır; iş sürerken yalnızca o anki adım görünür, tıklayınca hepsi açılır.
- **Düşünüyor**: modelin düşünmesi. **Not**: model araçlar arasında yazdığı kısa açıklama; cevap değildir, soluk renkte görünür.
- Çok adımlı işlerde canlı bir **yapılacaklar** listesi açılır ve maddeler ilerledikçe işaretlenir.
- Model bir sonraki adımı söyleyip durursa devam ettirilir; yarıda kalan işi **devam et** ile sürdürün.
- **Hedef modu** (+ menüsü) hedefe ulaşana kadar kendi başına çalışır; **Plan modu** önce plan çıkarır.
` },
      { id: "commands", title: "Komutlar ve sistem sürümü", summary: "Sistem envanteri, kabuklar, argv, betikler, heredoc.", md: `
Komutlar bilgisayarınızda doğrudan, yalıtımsız çalışır; Codex ve Claude Code gibi. Hızlı ve doğru olmaları için model bilgisayarı tanır.

## Sistem envanteri
Uygulama açılırken bir kez (arka planda, yarım saniyede) şunları tespit eder ve modele verir:
- İşletim sistemi, sürümü ve derleme numarası (ör. *Windows 10 Pro 22H2, build 19045*), işlemci mimarisi
- Kabuklar ve sürümleri: Windows PowerShell 5.1, PowerShell 7, cmd, Git Bash
- Kurulu araçlar ve sürümleri: git, Node, npm, Python, PHP, Java, .NET, Docker, winget/brew…

Listede olmayan bir araç kurulu değildir; model önce kontrol eder ya da kurulum komutunu verir.

## Kabuk seçimi
| Kabuk | Ne zaman |
|---|---|
| \`argv=["git","status"]\` | Tek program, düz argümanlar: kabuk yok, tırnak sorunu yok, en hızlısı |
| \`powershell\` | PowerShell 7 kuruluysa o, değilse 5.1 |
| \`powershell5\` / \`pwsh\` | Belirli PowerShell sürümü |
| \`cmd\` | Toplu iş (.bat) ve cmd komutları |
| \`bash\` | Windows'ta Git Bash (WSL değil), Linux/macOS'ta bash |
| \`python\` / \`node\` | Çok satırlı betik: kaynak bir betik dosyasına yazılıp çalıştırılır |

## Windows PowerShell 5.1 uyumu
- \`&&\` ve \`||\` 5.1'de yoktur; uygulama soldan sağa anlamıyla çevirir.
- \`rm -rf\`, \`mkdir -p a b\`, \`ls -la\`, \`del /s /q\`, \`touch\` gibi alışkanlıklar yalnız bu biçimde yazıldığında yakalanır. Yerel kullanım (\`ls -Filter *.txt\`, \`Remove-Item -Recurse\`, \`dir | Where-Object …\`) gerçek cmdlet'e olduğu gibi gider; anlamı değişmez.
- Başarısız komut gerçek çıkış koduyla döner.

## Heredoc ve çok satırlı içerik
- \`cat > dosya <<'EOF'\` gibi bash heredoc'ları PowerShell'e gönderilirse Git Bash'te çalıştırılır. Git Bash yoksa dosyaya yazma ya da girdi olarak aktarmaya çevrilir.
- PowerShell here-string'inin içeriden yazılmış kapanışı (\`    '@\`) otomatik düzeltilir.
- Dosya içerikleri her zaman write_file ile yazılır, komutla değil.

## Arka plan süreçleri
- \`start\` (ör. \`npm run dev\`) sunucu "hazır" satırını yazdığı anda döner (ör. *Local: http://localhost:5173*); eskiden sabit 6 sn bekliyordu.
- Arka plan sunucuları normal komutların sırasını kapatmaz; 9 sunucu açıkken bile komutlar beklemeden çalışır.

## Sürüme uygun komut yeteneği
\`/host-commands\` (otomatik de seçilir): bir bayrak ya da cmdlet o sürümde var mı emin değilse, model önce yerel yardıma (\`--help\`, \`Get-Help\`, \`man\`), sonra o sürümün resmî belgesine bakar (Microsoft Learn, git-scm.com, docs.python.org, nodejs.org…). Eski sürümler için o sürümün belgesini seçer. Sonucu doğrular, hata tekrar ederse teşhis yazar.
` },
      { id: "testing", title: "Projeyi localhost'ta ve mobilde test etme", summary: "localhost-project ve mobile-app-test yetenekleri, mobile_env, WSL2 PHP / MySQL sunucusu (wsl_env).", md: `
**Web projeleri (PHP, ASP.NET, Node, Python, Ruby, Java, Go, Rust, statik, Docker Compose):** "şu projeyi localhost'ta kur ve test et" deyin; **localhost-project** yeteneği kendiliğinden yüklenir:
1. Depoyu bulur ya da sizinkini alır (ZIP tek adımda indirilir, git şart değil), yığını tanır.
2. Eksik çalışma ortamını ve paketleri kurar; veritabanında önce SQLite. Veritabanı sunucusu, XAMPP, Docker gibi büyük kurulumlar için önce size sorar.
3. Python paketleri her zaman doğru ortama gider: uygulamanın kendi \`.venv\`'i, ya da proje kendi venv'ini kullanıyorsa o venv (önce içinde ne kurulu olduğu sorgulanır).
4. Sunucuyu başlatır (port doluysa kendi eski sunucusunu kapatır ya da boş port seçer), sayfaları, formları, girişleri gerçek tarayıcıda dener; projenin kendi testlerini çalıştırır, rapor yazar.

**Mobil uygulamalar (Android, iOS, Flutter, React Native, Expo, Capacitor):** **mobile-app-test** yeteneği:
- Hızlı yol: web derlemesi tarayıcıda telefon boyutunda test edilir.
- Tam yol: \`mobile_env\` aracı Android emülatörünü (Windows, macOS, Linux) kurar ve başlatır, APK'yı yükler, ekran görüntüsü alır, **Maestro** UI akışlarını çalıştırır. Mac'te Xcode varsa aynı araç (\`platform=ios\`) iPhone simülatörünü açar, projeyi derler, kurar, ekran görüntüsü alır.
- **Android Studio** kuruluysa sürümü Ayarlar > Modüller > Android sürümleri'nde yazar; SDK, JDK, Gradle, Flutter ve sanal telefonları oradan alınır. \`open_studio\` projeyi Studio'da açar.
- Kurulum: \`install.bat\` / \`install.sh\` başta sorar (\`AIIQ_MOBILE=1\` sormadan kurar) ve bilgisayarda zaten olanı gösterir: Android Studio'nun SDK'sı, JDK'sı veya daha önce kurulmuş araçlar yeniden indirilmez, sadece eksikler eklenir ve eskiler güncellenir (JDK 21, Gradle 8.13, platform-tools, build-tools, Android 36 imajı). Ajan da gerektiğinde \`mobile_env action=setup\` ile kurabilir.
- \`mobile_env action=status\` tüm yolları (ANDROID_HOME, JAVA_HOME, gradle, adb, emülatör, sdkmanager), kurulu platform / build-tools / imajları ve compileSdk 36 / 37 için doğrulanmış sürüm setlerini verir; \`action=gradle\` Gradle'ı, \`action=sdk\` SDK paketlerini kurar.

**PHP / MySQL siteleri (Windows, WSL2):** uygulamanın kendi Linux test sunucusu: Ubuntu + Apache + PHP 8 + MySQL (ya da kurulu MariaDB) + phpMyAdmin + Composer.
- Kurulum: \`install.bat\` sorar (\`AIIQ_WSL=1\` sormadan kurar), bulunanı gösterir ve yalnızca eksikleri ekler; canlı ilerleme çubuğu ve kalan süre ile. WSL'in kendisi yoksa Windows bir kez yönetici izni ister ve yeniden başlatma gerekir. Model de eksik görürse \`wsl_env action=setup\` ile kendisi kurar.
- PHP, Laravel, WordPress ya da MySQL geçen her işte \`wsl_env\` aracı kendiliğinden açılır: \`status\` (kurulu olanlar, adresler, veritabanı kullanıcısı), \`site\` (bir klasörü kendi portunda yayınlar: http://localhost:8090/ ...; \`copy=true\` Linux içine kopyalar: daha hızlı ve yazılabilir), \`db\` (utf8mb4 veritabanı + DSN), \`sql\` (SQL ya da döküm içe aktarma), \`run\` (composer, artisan, phpunit), \`test\` (her dosyada \`php -l\`, PHPUnit / Pest, sayfa isteği, sayfadaki ve Apache kaydındaki PHP hataları), \`logs\`.
- phpMyAdmin: http://localhost:8088/phpmyadmin/ (kullanıcı \`aiiq\`, şifre \`wsl_env action=status\` sonucunda). Windows yolları Linux'ta \`/mnt/e/...\` olur.

**Takılmazlar:** aynı hata tekrar gelince model denediği komutları görür ve farklı bir yol seçmek zorundadır; yaygın hatalar için bilinen çözümler (program PATH'te yok, yanlış yol, izin, dolu port, eksik paket) otomatik verilir.
` },
      { id: "settings-buttons", title: "Ayar düğmeleri: ∞, Kapalı, Otomatik", summary: "Kaydırıcıda zor seçilen özel değerler tek dokunuşla.", md: `
- Sayısal ayarlarda kaydırıcının yanında **∞** (sınırsız) ya da **Kapalı** düğmesi vardır: özel değeri tek dokunuşla seçer; seçiliyken vurgulu görünür.
- **Otomatik** (↺) düğmesi ayarı uygulamanın kendi seçtiği değere döndürür.
- Kutuya elle de yazabilirsiniz; Enter ya da kutudan çıkmak kaydeder. Telefonda düğmeler yalnızca simgeyle görünür.
` },
    ] },
    { id: "multi", title: "Çoklu model ve takımlar", icon: "users", articles: [
      { id: "multi-overview", title: "Genel bakış", summary: "Tek model, başka modele sorma, ajan takımı: farkları.", md: `
AI IQ 300'de birden fazla model üç şekilde birlikte çalışır:

| Yöntem | Ne zaman | Kim yapar | Araç kullanır mı? |
|---|---|---|---|
| **Otomatik model değişimi** | Kota/hız sınırı dolunca | Havuzdaki en müsait model kaldığı yerden sürdürür | Evet |
| **Başka modele sorma** (\`ask_model\`) | İnceleme, analiz, ikinci görüş | Havuzdan seçilen tek bir model | Hayır, yalnızca metin döner |
| **Ajan takımı** (\`team\`) | "takım", "ekip", "çoklu ajan" istendiğinde, büyük işlerde | Her üye ayrı bir modelde çalışan gerçek bir ajan | Evet: dosya, komut, belge, web |

Hepsi için önce bir **çoklu model havuzu** kurmanız gerekir (bkz. *Havuz kurulumu*). Yerel modeller havuza girmez.
` },
      { id: "pool", title: "Havuz kurulumu", summary: "Ayarlar > Çoklu model, etiketler, ajan başına model.", md: `
1. **Ayarlar > Çoklu model**'i açın ve **Etkin** yapın.
2. **Havuza** bulut modelleri ekleyin. Her modele yetenek etiketi verin: \`code\`, \`reasoning\`, \`fast\`, \`writing\`, \`vision\`, \`long_context\`.
3. **Otomatik geçiş**: kota dolunca görev en müsait modelle sürer. **Görev devri**: model işin bir kısmını başka modele verebilir (ask_model ve team bunu gerektirir).
4. **Ajan başına model**: örneğin @coder için bir model, @tester için başka bir model atayın.
5. **Kotalar** bölümü her sağlayıcının son 5 saatlik ve haftalık kullanımını gösterir; sınır girerseniz dolunca o sağlayıcı atlanır.

> **Yerel araç çağrısı** olmayan bir model de üye olabilir: araç çağrısını metin olarak yazar, uygulama çalıştırır.
` },
      { id: "ask-model", title: "Başka modele sorma (ask_model)", summary: "Tek bir alt işi başka modele vermek.", md: `
Model, kendi içinde çözmek yerine bir alt işi havuzdaki başka bir modele verebilir: kod incelemesi, analiz, uzun metin, ikinci görüş.

- Yeteneğe (\`need\`) göre **en müsait model** seçilir (kota, hız sınırı, bağlam).
- Seçilen model meşgulse sıradakine geçilir (en fazla 3 deneme).
- Diğer model **yalnızca metin** döndürür; dosya yazamaz ve komut çalıştıramaz. Bu yüzden bu bir takım çalışması değil, **danışmadır**.
- Adım listesinde **Başka modele soruldu · model-adı** olarak görünür.

**Örnek:** *"index.html'i oku ve başka bir modele erişilebilirlik açısından incelet."*
` },
      { id: "team", title: "Ajan takımı (paralel)", summary: "Bağımsız parçaları aynı anda farklı modellerde çalıştırmak.", md: `
Model büyük bir işi parçalara böler; her parça **ayrı bir ajan** tarafından, **havuzdaki farklı bir modelde**, aynı anda yapılır.

## Nasıl çalışır
1. Ana model \`team\` aracını çağırır: her üyenin **başlığı**, **görevi** ve **yeteneği** (code, reasoning, fast, writing).
2. Her üye için farklı bir model ayrılır; havuz küçükse bir model paylaşılır.
3. Üyeler aynı klasörde dosya okur/yazar, komut çalıştırır, belge üretir, web'e bakar.
4. Bir model hata verirse (kota, hız sınırı) üye başka modele geçer.
5. Bitince ana model her üyenin **raporunu, dosyalarını ve modelini** alır ve size özetler.

## Görev panosu
Sohbette canlı bir **Ajan takımı** panosu açılır. Her kartta:
- üyenin adı ve durumu (sırada, çalışıyor, bitti, hata)
- kullandığı **model**
- adım sayısı ve son yaptığı iş
- değiştirdiği dosyalar ve tıklayınca açılan **rapor**

Alt kısımda ortak **görev listesi** ve üyeler arası **mesajlar** görünür.

**Örnek:** *"Takım kur: biri Flask API'yi (api/app.py), biri HTML arayüzü (web/index.html), biri README'yi yazsın."*
` },
      { id: "factory", title: "Web Fabrikası", summary: "Tek komutla çalışan, test edilmiş, paketlenmiş web sitesi / web uygulaması: 8 aşama.", md: `
Mesaj kutusundaki **+** menüsünden **Web Fabrikası**'nı seçip isteği yazın (ör. *PHP ve MySQL tabanlı, Türkçe ve İngilizce destekleyen bir emlak ilan platformu oluştur*). Görev, sekiz sabit aşamalı bir **fabrika panosu** ile başlar; her aşama sırayla gerçekten yapılır:
1. **Sistem mimarı:** yığın, klasör yapısı, veri modeli; \`docs/ARCHITECTURE.md\`.
2. **Backend ajanı:** sunucu kodu / API, doğrulama, hazırlanmış sorgular, istenen her dil.
3. **Frontend ajanı:** her sayfa çalışır ve mobil uyumlu.
4. **Veritabanı ajanı:** \`database/schema.sql\` + \`seed.sql\`; veritabanı oluşturulup içe aktarılır.
5. **Sunucu ajanı:** PHP / MySQL için WSL2 sunucusunda (\`wsl_env site\`), diğerleri \`start\` ile çalışır.
6. **QA ajanı:** sayfalar, formlar ve API gerçekten test edilir, hatalar düzeltilir.
7. **Güvenlik ajanı:** SQL enjeksiyonu, XSS, CSRF, parola saklama, oturum, dosya yükleme; bulgular düzeltilir, \`docs/SECURITY.md\`.
8. **Yayın ajanı:** README, örnek ayar dosyası, SQL ve \`dist/<ad>-<sürüm>.zip\` paketi.

Panonun altındaki düğmeler: **Canlı önizleme** (çalışan site), **Sunucu logları** (Süreçler paneli), **Veritabanı** (phpMyAdmin ya da SQL dosyası), **Proje paketi** (zip). Çok modelli havuz varsa model bir aşamanın bağımsız parçalarını \`team\` ile paralel yaptırabilir.
` },
      { id: "app-factory", title: "Uygulama Fabrikası (Android / iPhone)", summary: "Tek komutla telefonda çalışan uygulama ve APK: 8 aşama.", md: `
Mesaj kutusundaki **+** menüsünden **Uygulama Fabrikası**'nı seçip isteği yazın (ör. *Android ve iPhone için, internetsiz de çalışan bir harcama takip uygulaması yap*). Sekiz aşama sırayla yapılır:
1. **Uygulama mimarı:** platform ve çatı seçimi (ikisi birden: Flutter ya da Expo, yalnız Android: Kotlin), ekranlar, veri modeli; \`docs/PLAN.md\`.
2. **Tasarım ajanı:** tema (açık / koyu), gezinme, uygulama adı ve simgesi, istenen diller.
3. **Özellik ajanı:** her ekran gerçek içerikle çalışır; boş, yükleniyor ve hata durumları vardır.
4. **Veri ajanı:** cihazda saklama; uygulama kapanınca veri kaybolmaz.
5. **Derleme ajanı:** kod denetimi, testler ve Android APK.
6. **Test ajanı:** uygulama emülatöre kurulur, ana akışlar denenir, ekran görüntüleri alınır.
7. **İnceleme ajanı:** izinler, gizlilik, erişilebilirlik; \`docs/REVIEW.md\`.
8. **Yayın ajanı:** \`dist/\` içinde APK / AAB, iPhone projesi ve README.

Panonun altındaki düğmeler: **Cihazda çalıştır** (APK'yı emülatöre kurar ve açar), **Süreçler**, **Ekran görüntüleri**, **Uygulama dosyası**. iPhone derlemesi yalnız Mac'te yapılabilir; başka bilgisayarda proje derlemeye hazır teslim edilir.
` },
      { id: "pipeline", title: "Aşamalı takım (sıralı iş akışı)", summary: "1. takımın çıktısını 2. takımın kullandığı zincirler.", md: `
Bazı işler birbirine bağlıdır: 2. takım 1. takımın çıktısına ihtiyaç duyar. Model bunun için parçaya **hangi parçaları beklediğini** (\`after\`) ya da **aşamasını** (\`stage\`) yazar.

- Aynı aşamadaki üyeler **aynı anda** çalışır.
- Bir aşama, öncekiler **bitince** başlar.
- Sonraki aşamadaki üyeye önceki aşamaların **raporları, modelleri ve dosya adları** otomatik verilir; gerekirse dosyaları kendisi okur.
- Görev panosunda her kartın başında **Aşama 1, Aşama 2…** etiketi görünür.
- \`after\` ile bağlı parça yalnız kendi beklediklerini bekler: onlar biter bitmez başlar, yavaş bir komşu onu durdurmaz.
- Beklediği parça başarısız olursa parça başlamaz ve kartında nedeni yazar.

## Örnek: HTML → analiz → Word
İstem: *"Çoklu model ve ajanla takım çalışması yap: 1. takım basit bir HTML sayfası yazsın, 2. takım bu kodu analiz etsin, 3. takım analizi Word belgesine yazsın."*

| Aşama | Üye | Model (örnek) | Çıktı |
|---|---|---|---|
| 1 | HTML Kodlama | nvidia:nemotron… | ciktı/1_takim/index.html |
| 2 | Kod Analizi | groq:gpt-oss-120b | analiz raporu |
| 3 | Word Raporu | cloudflare:glm-4.7-flash | ciktı/3_takim/HTML_Analiz_Raporu.docx |

Üç üye üç farklı modelde çalışır ve her biri kendi araçlarını kullanır. Ana model yalnızca takımı kurar ve sonucu özetler.

> İpucu: İsteminizde "takım", "ekip", "grup" ya da "çoklu ajan" demeniz yeterli; aşamaları model kurar. Belirli bir sıra istiyorsanız "önce…, sonra…" diye yazın.
` },
      { id: "team-grades", title: "Notlar ve iş dağıtımı", summary: "Hangi model hangi işi iyi yapıyor, parça kime gider.", md: `
Uygulama her modelin ve kodlama ajanının işini **türüne göre** ölçer: kod, test, denetim, araştırma, analiz, yazı, çeviri, belge.

| Sonuç | Nota etkisi |
|---|---|
| Görevin denetimleri geçti | Tam puan |
| Bitti, denetim yok | Tama yakın |
| Adım sınırında kaldı | Yarım |
| Lider dosyasını düzeltmek zorunda kaldı | Az |
| Hata verdi | Sıfır |

- Not **0–100** arasıdır ve son 30 işten çıkar. Az denenmiş model 75'e yakın başlar.
- Parça, o işte **en iyi notu alan** modele gider. Az denenmiş modellere ara sıra iş verilir, böylece yeni bir model de kendini gösterir.
- **(+) > Çoklu ajan** penceresinde notları görürsünüz. **Önerilen ekip** her iş türünün en iyisini seçer.
- Ayrıntı: **Ayarlar > Model performansı**.
` },
      { id: "team-experience", title: "Ajan deneyimi", summary: "Ajanların projede öğrendikleri ve yeniden kullanılması.", md: `
Ekipteki ajanlar çalışırken öğrendiklerini kısa derslere çevirir ve **projede** saklar (projesiz sohbette o sohbette).

- Ders iki yoldan gelir: ajan raporunun sonuna yazar ya da uygulama "bu komut burada çalışmadı, şu çalıştı" durumunu kendisi görür.
- Aynı türden bir iş gelince ajan **işiyle ilgili** birkaç dersi alır.
- İşe yarayan ders yükselir. Verildiği işler başarısız olan ders silinir.
- **Ortam > Bellek > Ajan deneyimi** sekmesinde hepsini okur, istemediğinizi silersiniz. **Otomatik bellek** kapalıysa ders tutulmaz.

Dosyalar düz metindir: belleğin klasöründeki \`agents/\`.
` },
      { id: "team-chat", title: "Takım içi haberleşme", summary: "Üyeler arası mesajlar ve ortak görev listesi.", md: `
- **team_message**: bir üye başka bir üyeye (adıyla) ya da herkese mesaj gönderir; örneğin API'nin adresini, dosya adını ya da biten bir parçayı bildirir.
- Mesajlar alıcının bir sonraki araç sonucuyla birlikte ona ulaşır. Cevap bekleyen bir soruyu, uzun bir adımın ortasındaki ya da işini bitirmiş kişi işinin yanında yanıtlar. **lead** adına yazılan soru müdüre gider.
- **team_return**: hata bulan üye, bitmiş parçayı raporuyla yapan kişiye geri verir ve düzeltilmesini bekler; başkasının dosyasını kendisi düzeltmez. Bir parça en çok üç kez geri gider.
- **team_tasks**: ortak görev listesi. Üyeler görev **ekler**, **üstlenir** (başkasının görevini alamaz) ve **bitirir**.
- Panoda mesajlar *gönderen → alıcı* biçiminde, görevler durumlarıyla canlı görünür.
` },
      { id: "verify", title: "Hangi model ne yaptı?", summary: "Takım sonucunu doğrulamak.", md: `
- **Görev panosu** her üyenin modelini gösterir. Adım listesinde takım adımı da tıklanınca aynı bilgiyi verir.
- Ana model raporunda modelleri araç sonuçlarındaki gibi yazmak zorundadır. Kendisi yaptığı işi takım işi gibi sunamaz.
- Sonraki mesajlarda da model önceki turda hangi ajanın hangi modelle çalıştığını bilir; "hangi takım hangi modeli kullandı?" diye sorabilirsiniz.
- **Başka modele soruldu** adımı bir **danışmadır**, takım değildir: o model dosya üretmez.
` },
      { id: "quota", title: "Kota, hız sınırı ve otomatik geçiş", summary: "Sınır dolunca ne olur?", md: `
| Durum | Uygulama ne yapar |
|---|---|
| Hız sınırı (429) | Sağlayıcının istediği süre kadar bekler (en fazla 2 dk) ve yeniden dener |
| Aşırı yük (503), ağ hatası, zaman aşımı | 5, 15, 30, 60, 90 sn arayla yeniden dener |
| Bulut model 3 dk sessiz | İsteği keser ve yeniden dener |
| Kota bitti / kredi yok (402) | Çoklu model açıksa havuzdaki en müsait modelle **kaldığı yerden** sürer |
| Bağlam aşıldı | Eski içeriği kırpar veya özetler, yeniden dener |
| Ücretli plan gerekli | Modeli 24 saat atlar |

Bütün hata mesajları etkin dilde gösterilir.
` },
      { id: "subscription-agents", title: "Abonelik ajanları: Codex CLI, Claude Code, Antigravity CLI", summary: "Kurulum, giriş, ana model olarak seçme, bizim araçlarımız ve sistemimiz (MCP), birlikte çalışma, token ve kota.", md: `
Bu bilgisayarda kurulu **Codex CLI** (OpenAI), **Claude Code** (Anthropic) ve **Antigravity CLI** (Google, komutu \`agy\`), kendi aboneliğinizle bu uygulamanın içinde çalışır. API ücreti ödemezsiniz; kullanım, ChatGPT, Claude ya da Google planınızın kotasından düşer.

**Kurulum:** \`install.bat\` (installer.py) üçünü de üreticinin kendi winget paketiyle kurar (\`OpenAI.Codex\`, \`Anthropic.ClaudeCode\`, \`Google.AntigravityCLI\`); kurulu olanlara dokunmaz.

## 1. Giriş

**Ayarlar > Sağlayıcılar > Abonelik ajanları** kartı programı bulur ve sürümünü, oturum durumunu gösterir. Oturum kapalıysa **Giriş yap**'a basın:

| Nereden | Codex CLI | Claude Code |
|---|---|---|
| Bu bilgisayardan | Tarayıcı açılır, ChatGPT hesabınızla girersiniz | Tarayıcı açılır, Claude hesabınızla girersiniz |
| Telefondan / başka bilgisayardan (uzaktan kontrol, tünel, yerel ağ) | Bir bağlantı ve tek kullanımlık kod çıkar: bağlantıyı açın, kodu yazın | Bir bağlantı çıkar: girişten sonra sayfanın verdiği kodu karttaki kutuya yapıştırın |

**Antigravity CLI** girişini yalnızca kendi ekranında yapar: **Giriş yap** bu bilgisayarda bir pencere açar, orada Google hesabınızla girip karttaki **Yenile**'ye basarsınız. Telefondan ya da tünelden bu giriş yapılamaz; bir kez bilgisayarda girmeniz yeter. Çıkış da kendi ekranındaki \`/logout\` ile yapılır.

Şifreniz her zaman OpenAI'nin, Anthropic'in ya da Google'ın kendi sayfasına yazılır; bu uygulamadan geçmez. Oturum ve kimlik dosyaları bu uygulama tarafından okunmaz. Oturum açıkken **Yeniden giriş** önce sorar, çünkü yeni giriş başlayınca şu anki oturum kapanır. Claude Code için oturum yerine **Anthropic API anahtarı** da seçilebilir (API ücretiyle).

## 2. Ana model olarak

Oturum açılınca mesaj kutusunun altındaki model seçicide **Codex CLI**, **Claude Code** ve **Antigravity CLI** grupları görünür (ör. \`codex-cli:gpt-6.1-sol\`, \`claude-code:sonnet\`, \`antigravity-cli:<model>\`). Seçtiğinizde görevi baştan sona o program yürütür:

- Dosyaları kendi araçlarıyla okur, yazar, komut çalıştırır; sohbetin klasöründe çalışır.
- Sohbet kendi oturumundan sürer: sonraki mesajda önceki konuşmayı yeniden göndermez.
- Adımlar (komut, dosya, tarayıcı...) ve canlı yazı sohbette her model gibi görünür; Durdur düğmesi programı durdurur.

## 3. Bizim araçlarımız ve sistemimiz (MCP köprüsü)

Görev sürerken uygulama üç programa da **bütün araçlarını MCP ile** açar: gerçek tarayıcı (\`browser_navigate\`, \`browser_click\`, \`browser_snapshot\`...), \`browser_check\`, belge üretimi (\`make_doc\`), görsel (\`generate_image\`, \`stock_photo\`), web araştırması, harita, ses, bağladığınız MCP servisleri, hafıza (\`remember\` / \`recall\`), sohbetin yapılacaklar listesi (\`todo\`), yetenekler (\`use_skill\`), İşlemler panelinde görünen komut ve sunucular (\`run\` / \`start\`), korumalı dosya araçları (\`write_file\` / \`edit_file\`), proje haritası (\`symbols\` / \`impact\`), model havuzu ve ekipler (\`team\`, \`ask_model\`) ve diğer kurulu ajanlar (\`external_agent\`). Bu araçlar bu uygulamada çalışır ve sohbette adım olarak görünür.

İlk mesajla birlikte programa sizin kurallarınız (Ayarlar + \`AIIQ.md\`), bu proje / sohbetin hafıza notları ve yüklenebilecek yetenekler listesi gider; mesajda \`/yetenek\` ya da \`@ajan\` yazarsanız onun yönergeleri de eklenir. Önbellek her programın kendisinde çalışır: devam mesajları kendi oturumundan sürdüğü için girdinin büyük kısmı önbellekten okunur (not satırında görünür).

**Birlikte çalışma:** ana model olarak seçtiğiniz program, \`external_agent\` ile diğerine iş verebilir (ör. Codex yazar, Claude Code inceler) ya da Çoklu ajan modunda ikisi aynı ekipte çalışır.

## 4. Onaylar ve erişim modu

| Erişim modu | Claude Code | Codex CLI |
|---|---|---|
| Onay iste | Dosya yazma ve komutlar için onay kartı burada çıkar | Yalnız sohbet klasörüne yazar, ağ kapalı |
| Benim için onayla | Dosya düzenlemeleri serbest; tehlikeli komutlar sorulur | Klasöre yazar, ağ açık |
| Tam erişim | Sormadan çalışır | Korumasız tam erişim |

Codex'in kendi onay kartı yoktur; erişim modu kendi korumalı çalışma ayarına çevrilir.

## 5. Token, bağlam ve kota

Her yanıtın altındaki **Uygulama notu**: girdi / önbellek / çıktı tokenları, bağlamın doluluğu (ör. *16.721 / 475.000, %4*), Claude Code'da bildirilen maliyet ve planın kullanımı (Codex ve Claude Code 5 saatlik + haftalık, Antigravity yalnız haftalık). Bağlam halkası da bu sayıyla güncellenir.

**Ayarlar > Çoklu model > Kotalar**'da her abonelik ajanı **Abonelik** etiketiyle, kullanılan payı ve sıfırlanma zamanını gösteren ilerleme çubuklarıyla görünür (%75'te sarı, %90'da kırmızı). Codex kendi oturum günlüklerinden (uygulama dışındaki kullanımı da sayılır) ve Antigravity \`agy usage\` ile ekran yenilendikçe okunur; Claude Code kotasını yalnız bir istek sırasında bildirdiği için her Claude görevinden sonra ve **Senkronize et** düğmesiyle güncellenir (düğme kota gelir gelmez durdurulan tek kelimelik çok küçük bir istek gönderir).

Model seçicide bu ajanların modelleri bulut modelleri gibi bütün özellikleriyle görünür: araç, görsel, düşünme ve bağlam penceresi (Codex'in bildirdiği, Claude Code'un ölçülen 1M penceresi; Antigravity pencere bildirmez). Mesaj kutusundaki **Çaba** menüsü programın sunduğu bütün seviyeleri gösterir (Codex: düşükten ultraya, Claude Code ve Antigravity: düşükten en yükseğe) ve seçilen seviye çalışmaya iletilir. Eklediğiniz resimleri üçü de görür. **Sıkıştır** sohbetin geçmişi programın kendi oturumunda olduğu için ona göre çalışır: Claude Code oturumunu kendi \`/compact\` komutuyla sıkıştırır; Codex ve Antigravity'de program sohbetin özetini yazar, sonraki mesaj bu özet ve sonraki mesajlarla yeni bir oturumda başlar. Antigravity'den **Çıkış yap** bu bilgisayarda kendi penceresini açar; orada \`/logout\` yazılır.

## 6. Alt ajan olarak

Ana model başka bir model olsa da Codex ve Claude Code iş alabilir: \`external_agent\` aracı (okuma ya da yazma, arka planda da) ve (+) menüsündeki **Çoklu ajan** modu. Bkz. *Ajan takımı*.
` },
    ] },
    { id: "context", title: "Bağlam ve hafıza", icon: "gauge", articles: [
      { id: "ring", title: "Bağlam halkası ve token sayımı", summary: "Gerçek token sayımı, canlı sayaç.", md: `
- Mesaj kutusundaki **halka** bağlam doluluğunu gösterir; tıklayınca kalem kalem dağılımı (sistem, araçlar, yetenekler, proje, mesajlar), çıktıları ve arka plan görevlerini görürsünüz.
- Sayım gömülü bir **tokenizer** ve sağlayıcının kendi bildirdiği sayı ile yapılır; araç tanımları da sayılır, gizli düşünme tokenları sayılmaz.
- Sayaç model düşünürken ve yazarken de **canlı** ilerler.
` },
      { id: "compress", title: "Sıkıştırma", summary: "Eşik, görev içi özet, elle sıkıştırma.", md: `
- Bağlam eşiğe (varsayılan **%80**) ulaşınca eski mesajlar otomatik özetlenir; **Şimdi sıkıştır** ile elle de yapılabilir.
- Uzun görevlerde önce eski dosya içerikleri kırpılır, gerekirse adımlar özetlenir.
- Özetin sonuna **yapılmış araç çağrılarının kesin listesi** eklenir; model aynı adımları tekrarlamaz ve yapmadığı bir şeyi yaptım demez.
` },
      { id: "memory", title: "Bellek ve kurallar", summary: "Otomatik notlar, projenin ortak belleği, içe aktarma, AIIQ.md.", md: `
Model her sohbette öğrendiği kalıcı bilgileri kendisi saklar; "bunu hatırla" demeniz gerekmez.
- **Yeri:** projesiz sohbetin belleği yalnızca o sohbete aittir (\`chat/<sohbet>/.session/memory/\`). Bir projenin belleğini projedeki bütün sohbetler paylaşır (\`data/memory/projects/\`). Bir sohbetin ya da projenin belleği başka yerde görünmez; her sohbette geçerli olmasını istediğiniz kuralları **Ayarlar > Genel > Genel kurallar**'a yazın.
- **Ne saklanır:** sizin hakkınızda bilgiler ve tercihleriniz, düzeltmeleriniz ve nedenleri, proje kararları, adresler. Dosyalarda zaten görünen şeyler, yapılan adımlar, şifre ve anahtarlar saklanmaz.
- **Nasıl:** her not ayrı bir \`.md\` dosyasıdır; \`MEMORY.md\` **not listesidir** ve her görevin başında okunur. Sığmayan notların yalnızca satırı gider, model gerekeni \`recall\` ile açar. Bir karar başka sohbette değişirse projedeki eski sohbet yeni kararı kullanır.
- **Görev bitince:** cevabın altında ne kaydedildiğini gösteren bir kart çıkar; notu orada silebilirsiniz.
- **Token:** hangi mesajın saklanacak bilgi içerebileceğini, ilgili notları ve kopyaları uygulama kendisi belirler; model yalnızca küçük bir çağrı yapar, arka arkaya gelen mesajlar tek çağrıda işlenir. Bulutta havuzdaki hafif model kullanılır. Yerel modelde hiçbir şey bilgisayarınızdan çıkmaz: aynı model, siz ara verince son isteğin devamında çalışır ve yeni mesajınızda hemen durur.
- **Ekip:** ekip üyeleri, havuz modelleri, Codex, Claude Code ve Antigravity aynı belleği okur; üyelerin notları görev sonunda birleştirilip bir kez yazılır. MCP ile bağlanan programların kendi belleği vardır (**Ayarlar > MCP > Başka programlar**).
- **İçe aktar:** **Ortam > Bellek > İçe aktar**, bu bilgisayardaki Claude Code, Codex, Gemini CLI, Cursor, Windsurf, Copilot, Cline ve diğer ajanların \`.md\` hafıza ve kural dosyalarını bulur; kendi \`.md\` dosyalarınızı da ekleyebilirsiniz. Notları önce görür, istediklerinizi seçersiniz. Öteki programların dosyaları değişmez, şifre ve anahtarlar gizlenir.
- **Defter ile farkı:** defter uygulamanın o sohbette gerçekten yapılanları (dosyalar, komutlar, hatalar) yazdığı kayıttır; bellek sonraki sohbetlerde de gereken bilgidir.
- **Proje kuralları** (proje menüsü ya da **Ortam paneli > Talimatlar**) proje kökünde \`AIIQ.md\` dosyasındadır; **Ayarlar > Genel > Genel kurallar** her sohbete eklenir.
` },
      { id: "places", title: "Komutların çalıştığı yer (WSL, SSH, Codespaces)", summary: "Bu bilgisayar, Ubuntu (WSL), uzak makine, GitHub Codespaces ve Dev Tunnel arasında seçim.", md: `
Modellerin komutları varsayılan olarak bu bilgisayarda çalışır. Yer düğmesiyle başka bir yer seçebilirsiniz: yeni sohbette başlığın altında, süren sohbette mesaj kutusunun altında durur. Projede seçilen yer projenin bütün sohbetleri için, projesiz sohbette seçilen yer yalnızca o sohbet için geçerlidir.
- **Bu bilgisayar:** Windows, macOS ya da Linux'un kendisi.
- **WSL:** kurulu Linux dağıtımlarınız (ör. Ubuntu-24.04) açık ya da kapalı durumuyla listelenir; kapalı olan seçilince açılır. Aynı dosyaların üzerinde çalışır.
- **SSH ile bağlan:** \`kullanıcı@sunucu\`, \`~/.ssh/config\` içindeki bir ad ya da bütün \`ssh\` komutu yazılır. SSH anahtarınız varsa o kullanılır. Yoksa **İlk giriş** penceresi açılır: oradaki şifrenizi bir kez yazarsınız, uygulama makineye bir anahtar ekler, şifre saklanmaz ve bir daha sorulmaz. Şifreyle girişi kapalı sunucular için aynı pencerede anahtar dosyası seçme ve anahtarı elle ekleme seçenekleri vardır. İlk bağlantıda makinenin anahtarı gösterilir ve onayınız istenir; anahtar sonradan değişirse bağlantı durur.
- **GitHub Codespaces:** hesabınızdaki codespace'ler listelenir (\`gh\` programı gerekir; giriş ve izin aynı pencereden, GitHub sayfasına yazılan bir kodla verilir). Pencereden bağlanır, durdurur, siler ya da deponuz için yenisini oluşturursunuz. Açık codespace GitHub kotanızı kullanır; buradan oluşturulan 30 dakika boş kalınca kapanır, uygulama kendiliğinden oluşturmaz.
- **Dev Tunnel:** adresi olmayan başka bir Linux, macOS ya da Windows bilgisayara (ör. evdeki) bağlanır; adresi olan sunucu için SSH yeterlidir. Pencerede bu bilgisayarda giriş yapılır ve **Satırı hazırla** denir: uygulama tüneli açar, öbür bilgisayar için 24 saat geçerli tek bir satır verir. Satır **öbür bilgisayarda** çalıştırılır (Windows'ta yönetici olarak açılmış PowerShell'de); orada giriş gerekmez, satır kullanıcı adını da yazar. Tünel açılınca listede kendiliğinden görünür.
- **Uzak Windows:** SSH ya da Dev Tunnel ile bağlanılan makine Windows ise (OpenSSH Sunucusu açık olmalı) komutlar orada PowerShell'de çalışır; dosyalar, sunucular ve klasör seçimi Linux'taki gibidir. Kullanıcı adında boşluk olabilir (ör. \`Ayşe Yılmaz@sunucu\`).
- **Bağlanınca** oradaki klasörler ve dosyalar gösterilir. Var olan bir projenin klasörünü seçin, **Yeni klasör** ile yenisini oluşturun ya da yeni iş için klasörü uygulamaya bırakın; siz seçmeden hiçbir dosya taşınmaz.
- **Dosyalar:** uzak yerde sohbetin klasörü oradaki bir klasörle eşit tutulur. Değişen dosyalar her komuttan önce gider, sonra değişenler geri gelir. \`.git\`, \`node_modules\` ve sanal ortamlar taşınmaz. Oradaki klasörü menüden kendiniz de seçebilirsiniz.
- **Sunucular:** orada başlatılan bir web sunucusu bu bilgisayarda \`http://localhost:PORT\` adresinde açılır; durdurunca orada da kapanır.
- **Bütün modeller bilir:** bulut ve yerel modeller, ekip üyeleri, Codex ve Claude Code komutlarını seçtiğiniz yerde çalıştırır. "Bu makine" diye sorulan bilgi (ad, çekirdek, disk) o yerin bilgisidir; kendi bilgisayarınızı ayrıca sorabilirsiniz. MCP ile bağlanan programların yeri ayrı seçilir: **Ayarlar > MCP > Başka programlar**.
- Yere ulaşılamazsa komut başka yerde çalıştırılmaz; nedeni söylenir. Yeri yalnızca siz değiştirebilirsiniz.
` },
      { id: "remote", title: "Uzaktan kontrol (telefondan)", summary: "QR ile eşleştirme, yerel ağ ya da tünel, onay modu, bildirimler.", md: `
Bilgisayar açık kaldıkça uygulamayı telefondan kullanabilirsiniz: görev verin, ilerlemeyi izleyin, adımları onaylayın.
- **Ayarlar > Uzaktan kontrol > Uzaktan kontrolü aç.** Varsayılan olarak kapalıdır. Açılınca uygulama yerel ağda ayrı bir portta da yayınlanır (varsayılan 8301); 8300'deki ana uygulama yalnızca bu bilgisayarda kalır. Windows güvenlik duvarı sorarsa "Özel ağlar"a izin verin.
- **Telefon eşleştir:** QR kodu telefonun kamerasıyla okutun ya da bağlantıyı açıp 8 karakterlik kodu yazın. Kod 10 dakika geçerli ve tek kullanımlıktır. Eşleşen her cihaz listede görünür; çöp kutusuyla erişimi hemen kaldırılır. Eşleşmemiş bir cihaz hiçbir veriye ulaşamaz.
- **Güvenlik:** telefondan gönderilen görevler varsayılan olarak **Onay iste** modunda çalışır. Uzaktan kontrol ayarları yalnızca bilgisayarda değiştirilir. **Bilgisayarı uyanık tut** açıkken Windows uykuya geçmez.
- **Ev dışından (Cloudflare tüneli):** ücretsiz, hesap gerektirmeyen bir https adresi verir; mobil veriyle de bağlanılır. \`cloudflared\` yoksa aynı yerden kurulur. Adres her açılışta değişir: yeniden eşleştirmek gerekebilir.
- **Bildirimler:** yalnızca **Ayarlar > Bildirimler**'de açık olan kanallardan gelir; hepsi kapalıysa hiçbir yerden gelmez. Hangi olayların bildirileceğini de oradan seçersiniz. Sohbet ve onay bildirimleri uygulama ekranda değilken gelir. Tarayıcı bildirimi yalnızca https'te (tünel) ya da bilgisayarın kendisinde açılabilir.
` },
      { id: "environment", title: "Ortam paneli", summary: "Çalışma alanı, klasörler, talimatlar, bellek, uzaktan kontrol, bağlam ve çıktılar; Claude'daki gibi.", md: `
Üst çubuktaki **panel düğmesi** sohbetin yanına **Ortam** panelini açar; açık/kapalı durumu ve açık bölümler hatırlanır. Geniş ekranda sohbetin yanında sütundur (başlıktaki düğmeyle **sola ya da sağa** taşınır), tablette sohbetin üstüne açılan çekmece, telefonda alt sayfadır; açılan her pencere telefonda tam ekrandır.
- **Çalışma alanı:** proje adı ya da "Bu sohbetin klasörü". Dişli düğmesi **Ortamı düzenle** penceresini açar: ad, **Klasörler** (**+ Ekle** bu bilgisayarda Gezgin'in klasör penceresini açar; telefonda Yeni klasör seçenekli uygulama içi gezgin gelir), Bellek ve Ortam değişkenleri.
- **Eklenen klasörler** panelde ana klasörün altında görünür, gezginde açılır ya da çıkarılır; model onları istemde görür ve araçlar ana klasör gibi okuyup yazabilir.
- **Klasör:** sohbetin çalıştığı klasör; menüsünde **Gezginde göster**, **Yolu kopyala**, **Dosyalar**, **Terminalde aç**.
- **Talimatlar:** klasörün \`AIIQ.md\` dosyası (projesiz sohbette de); model her görevin başında okur. **Yapay zekâ ile taslak** klasörü okuyup bir taslak yazar. **Kişisel talimatlar** her sohbette geçerli genel kurallardır.
- **Bellek:** bu sohbetin ya da projenin notları (başlık, tür, kimin yazdığı, tarih) ve **not listesi** (\`MEMORY.md\`). Notu açın, düzenleyin, silin; **Yeni not** ile ekleyin, **İçe aktar** ile Claude Code, Codex ve diğer ajanların notlarını alın. Uygulama ayrıca site, veritabanı, sunucu ve biten görevleri geçmiş notuna yazar. **Otomatik bellek** kapalıyken yalnızca sizin notlarınız kullanılır.
- **Uzaktan kontrol:** telefondan kullanımı tek dokunuşla açar / kapatır.
- **Tur bitince bildir:** yalnızca bu sohbet için; açıkken her yanıt bittiğinde, Ayarlar > Bildirimler'de açık olan kanallardan bildirim gelir. Zilin altında o kanalların adı yazar. Telefonun, uygulama kapalıyken de bildirim alması için telefonda Ayarlar > Bildirimler > **Telefon ve tarayıcı bildirimi**'ni açın (https tüneli gerekir).
- **Ortam değişkenleri** (Ortamı düzenle içinde): \`DATABASE_URL\`, API anahtarları gibi değerler \`run\`, \`start\` ve \`wsl_env run\` komutlarına verilir; \`data/\` içinde saklanır, adında KEY, TOKEN, SECRET, PASS geçenler geri gösterilmez.
- **Sunucular:** görevlerin başlattığı sunucular ve WSL PHP siteleri \`localhost:port\` adresleriyle; adrese tıklayınca sayfa uygulama içi tarayıcıda açılır (çerçeveye izin vermeyen PHP sayfaları da), kare düğme durdurur; durdurulan site kaydını, portunu, dosyalarını ve veritabanını korur, ▶ ile yeniden başlar. Yeni sunucular ve yazılan dosyalar panele anında gelir. Sunucular görev bitince de açık kalır; WSL siteleri uygulama yeniden başlasa bile saniyeler içinde geri gelir. **Arka plan görevleri:** bu sohbetin çalışan komutları (süre, Durdur), biten ve başarısız sayısı; satır süreç panelini açar.
- **Bağlam:** her kategorinin payı, boş alan, **sıkıştırma eşiği** ve **Şimdi sıkıştır**. **Çıktılar:** bu sohbette yazılan dosyalar.
- **Yeni proje:** ad, **Ne üzerinde çalışmak istiyorsunuz?** (projenin AIIQ.md dosyası olur) ve **Bağlam** + menüsü: Dosya yükle, Klasör yükle, Yerel klasör bağla (ilk klasör proje klasörü olur), Yeni klasör oluştur; dosya ve klasörleri sürükleyip bırakabilirsiniz. Proje oluşunca panel hemen ona geçer.
` },
      { id: "language", title: "Dil", summary: "Etkin dil, başka dil sızıntısı.", md: `
- Etkin dil her yerde geçerlidir: düşünme, planlar, notlar, takım raporları ve cevap o dilde yazılır.
- Cevapta başka bir dilde sözcük çıkarsa (ör. Çince bir kelime) model yeniden düşünmez. Kısa bir istekle yalnızca cevap düzeltilir, bağlam büyümez. Adım listesinde bir not olarak görünür.
` },
    ] },
    { id: "safety", title: "Güvenlik", icon: "shield", articles: [
      { id: "permissions", title: "İzin modları", summary: "Onay iste, benim için onayla, tam erişim.", md: `
| Mod | Ne sorar |
|---|---|
| **Onay iste** | Dosya yazma, komut ve internet işlemlerinden önce |
| **Benim için onayla** | Yalnızca proje dışı ve riskli işlemleri |
| **Tam erişim** | Hiçbir şey (yıkıcı komutlar hariç) |

- Onay kartında dosya farkı önce görünür: eklenecek satırlar yeşil, silinecekler kırmızı. Reddederseniz dosyaya dokunulmaz.
- \`rm -rf\`, \`format\`, \`os.remove\` gibi yıkıcı komutlar tam erişimde bile onay ister; disk biçimlendirme hiç çalıştırılmaz.
- Model kendi oluşturmadığı dosyaları silmez.
- Komutlar bilgisayarınızda doğrudan çalışır; filtre bir yalıtım (sandbox) değildir. Asıl kontrol onay modudur.
` },
    ] },
    { id: "web", title: "Web ve entegrasyonlar", icon: "globe", articles: [
      { id: "research", title: "Web araştırması nasıl çalışır", summary: "Arama katmanları, birleştirme, arşiv yedeği.", md: `
Model **web_search** (sonuç listesi), **research** (arar ve en iyi kaynakları paralel okur) ve **fetch_url** (tek sayfa okur) araçlarını kullanır.

## Arama sırası
| Sıra | Kaynak | Ne zaman |
|---|---|---|
| 1 | **Anahtarlı API'ler**: Google, Yandex, Bing, Brave, Tavily, SearXNG | Ayarlar > Web ve medya'da anahtar girildiyse; yeterli sonuç verirse başka motora sorulmaz |
| 2 | **ddgs kütüphanesi**: Google, Yahoo, Bing, Yandex, Brave arka uçları paralel | API yoksa veya az sonuç verdiyse; ücretsiz, anahtarsız |
| 3 | **Wikipedia ve Wikidata** | Her aramada başvuru kaynağı olarak |
| 4 | **Yerleşik motorlar** (DuckDuckGo, Bing sayfaları) | 2. adımla birlikte |
| 5 | **Arka plan tarayıcısı** (Playwright) | Hepsi yetersiz kalırsa arama sayfasını gerçek tarayıcıda açar |

## Sonuçlar nasıl sıralanır
- Birden çok motorun bulduğu sayfa öne geçer (sıra birleştirme).
- Sorguyla hiçbir anahtar sözcüğü ortak olmayan sonuçlar elenir.
- Konu dışı sonuç ya da doğrulama sayfası döndüren motor bir süre **dinlendirilir**, aramalar yavaşlamaz.
- Aynı arama 10 dakika önbellekte tutulur.

## Sayfa okuma
- JavaScript ile oluşan sayfalar arka plan tarayıcısında açılır. Tarayıcı bir kez başlar, açık kalır, 5 dk boşta kalınca kapanır. Resim ve yazı tipi yüklenmez, bu yüzden hızlıdır.
- Sayfadaki **yapısal veri** (JSON-LD) öne alınır: ürün adı, fiyat, puan, adres, telefon, çalışma saatleri.
- Okunamayan veya kaldırılmış sayfa için **Wayback Machine arşiv kopyası** kullanılır ve tarihi yazılır.
- Bot doğrulaması (CAPTCHA vb.) çözülmeye çalışılmaz; model başka kaynağa geçer ve uydurmaz.
- Güncel bilgi ya da kaynak isteyen bir soruyu model ezberden cevaplarsa (fiyat, haber, hava durumu), cevap bir kez geri çevrilir ve önce araştırma yapması sağlanır.

**Test:** Ayarlar > Web ve medya > Aramayı test et her motorun durumunu (çalıştı, sonuç yok, konu dışı, dinleniyor) gösterir.
` },
      { id: "doc-reading", title: "Belge okuma, OCR ve sayfa numaraları", summary: "PDF, Office, OpenDocument, CSV; taranmış sayfalar.", md: `
Model belgeleri **read_document** (bilgisayardaki dosyalar) ve **fetch_url** (web'deki belgeler) ile okur; web araştırması da kaynak olarak bulduğu belgeleri okur.

| Biçim | Alıntı birimi |
|---|---|
| PDF | sayfa (s. 3) |
| Word (.docx), OpenDocument metin (.odt) | paragraf aralığı |
| Excel (.xlsx), OpenDocument tablo (.ods), CSV | sayfa adı ve satır aralığı |
| PowerPoint (.pptx), OpenDocument sunu (.odp) | slayt |
| Metin, Markdown, HTML, JSON | satır aralığı |
| Resim (png, jpg, tiff…) | OCR ile |

- **Taranmış sayfalar** (metin katmanı olmayan) OCR ile okunur: Windows'ta yerleşik Windows OCR (çevrimdışı, sayfa başına ~0,1 sn, Türkçe karakterler korunur), Linux/macOS'ta Tesseract varsa o, yoksa RapidOCR.
- **Uzun belgeler** tamamen dökülmez: bir soru verilirse en uygun pasajlar sayfa numaralarıyla gelir (nadir sözcükler ve sayılar daha ağır basar), \`pages="3-7"\` ile istenen sayfalar okunur, yoksa sayfa sayfa içindekiler listesi gelir.
- Cevaplar alıntıladığı yerin etiketini yazar ([s. 5], [slayt 2]); kaynağı kontrol etmeniz kolaylaşır.
- Web'de engellenen ya da kaldırılmış bir belgenin **tarihli Wayback kopyası** belge olarak okunur.
- Eski ikili Office biçimleri (.doc, .xls, .ppt) için önce .docx/.xlsx/.pptx ya da PDF olarak kaydetmeniz istenir.
` },
      { id: "search-apis", title: "Arama API'lerini kurma", summary: "Google, Yandex, Bing, Brave, Tavily, SearXNG adım adım.", md: `
Hiçbir anahtar şart değil; ücretsiz katman yeterli değilse aşağıdakilerden birini ekleyin. Anahtarlar **Ayarlar > Web ve medya**'ya girilir ve yalnızca bilgisayarınızda saklanır.

## Brave Search API
1. **api-dashboard.search.brave.com** adresinde hesap açın ve bir plan seçin (ücretsiz katman mevcut).
2. **API Keys**'ten anahtarı kopyalayın (\`BSA…\`) ve **Brave Search API** alanına yapıştırın.

## Tavily
1. **app.tavily.com**'da kaydolun; ücretsiz aylık kredi verir.
2. \`tvly-…\` anahtarını **Tavily API** alanına girin. Yapay zekâ ajanları için özetli sonuç döndürür.

## SearXNG (kendi arama motorunuz)
1. Docker ile çalıştırın: \`docker run -d -p 8888:8080 searxng/searxng\`
2. \`settings.yml\` içinde \`search.formats\` listesine \`json\` ekleyip yeniden başlatın.
3. **SearXNG** alanına \`http://127.0.0.1:8888\` yazın. Sınırsız ve ücretsizdir; onlarca motoru birleştirir.

## Google Programmable Search
1. **programmablesearchengine.google.com**'da bir arama motoru oluşturun ve **Tüm web'de ara**'yı açın; **arama motoru kimliğini (cx)** kopyalayın.
2. Google Cloud'da **Custom Search API**'yi etkinleştirip bir API anahtarı oluşturun (günde 100 sorgu ücretsiz).
3. Anahtarı **Google Programmable Search**, kimliği **Google arama motoru kimliği (cx)** alanına girin.

## Yandex Search API
1. **console.yandex.cloud**'da bir klasör açın ve **Search API**'yi etkinleştirin.
2. Bir servis hesabı ve **API anahtarı** oluşturun (\`search-api.webSearch.user\` rolü).
3. Anahtarı **Yandex Search API**, klasör kimliğini (\`b1g…\`) **Yandex Cloud klasör kimliği** alanına girin. Türkçe sonuçlarda güçlüdür.

## Bing Web Search API
Microsoft 2025'te yeni satışı durdurdu. Elinizde geçerli bir Azure anahtarı varsa **Bing Web Search API** alanına girin; yoksa ddgs zaten Bing sonuçlarını getirir.
` },
      { id: "places", title: "Harita ve mekân araması", summary: "places aracı, OpenStreetMap, Google/Yandex Places, harita sayfası.", md: `
Model **places** aracıyla bir semt, adres ya da koordinat çevresindeki mekânları bulur: kafe, restoran, otel, eczane, market, spor salonu, rakip işletmeler…

## Ne getirir
- Ad, tür, adres, **mesafe**, telefon, web sitesi, çalışma saatleri.
- Google veya Yandex anahtarı varsa ek olarak **puan, yorum sayısı ve fiyat seviyesi**.
- \`map: true\` ile \`maps/…html\` adında **etkileşimli harita sayfası**: solda liste, sağda işaretli harita. Uygulama içi tarayıcıda açılır.

## Sağlayıcılar
| Sağlayıcı | Anahtar | Notlar |
|---|---|---|
| **OpenStreetMap** (Nominatim + Overpass) | Gerekmez | Her zaman açık; Overpass yoğunsa Nominatim'e geçer |
| **Google Places API (New)** | Ayarlar > Web ve medya > Harita servisleri | Google Cloud'da Places API (New) etkin olmalı |
| **Yandex Places API** | Aynı yer | developer.tech.yandex.com'dan alınır; Türkiye'de işletme bilgisi zengindir |

## Anlık konum
- "Yakınımdaki eczaneler", "buralarda iyi bir kafe" gibi isteklerde model **my_location** ile konumunuzu alır: uygulama tarayıcının konum servisini kullanır (Windows'ta Wi-Fi/GPS, metre düzeyinde; tarayıcı ilk seferde izin sorar).
- İzin verilmezse ya da konum alınamazsa internet adresinden **yaklaşık** (şehir düzeyi) konum kullanılır ve bu açıkça yazılır.
- Konum birkaç dakika hatırlanır, sokak adresine çevrilir; mesafeler ve yol tarifi bulunduğunuz yerden hesaplanır.

## Harita sayfası
- Solda filtrelenebilir, mesafe / puan / ada göre sıralanabilir **detay kartları**: numara, tür simgesi, puan yıldızları ve yorum sayısı, mesafe, adres, bugünkü çalışma saati, telefon.
- Her kartta **Yol tarifi** (konumunuzdan), **Ara**, **Web** ve **Haritada** düğmeleri; karta tıklayınca harita o yere uçar.
- "Buradasınız" işareti ve doğruluk çemberi, numaralı iğneler, koyu tema ve telefon görünümü.

## Örnek istemler
- *"Yakınımdaki eczaneleri bul, haritada göster."*
- *"Moda, Kadıköy'de 1 km içindeki kahvecileri bul, haritada göster."*
- *"Taksim meydanına en yakın 5 eczaneyi telefonlarıyla listele."*
- *"41.0369,28.9850 çevresinde açık restoranlar."*
` },
      { id: "place-skills", title: "Mekân, karşılaştırma ve pazarlama yetenekleri", summary: "/place-research, /compare.", md: `
| Yetenek | Ne yapar |
|---|---|
| **/place-research** | Bir konumdaki mekânları bulur ve araştırır; iki veya daha fazla mekânı karşılaştırır; bir işletme için bölgenin rakiplerini, boşluklarını ve talebini çözümler (SWOT, strateji, ölçütler) |
| **/compare** | Ürün veya hizmet karşılaştırması (tablo, artı/eksi, net öneri) ya da ürün kataloğu: Excel, Word/PDF veya aramalı/filtreli HTML sayfası |

Yetenek adını yazmanız şart değil; model isteğe uyanı kendisi seçer. @researcher ajanı da harita aracını kullanır.

**Örnekler**
- */place-research Bostancı'da butik kahve dükkânı açmak istiyorum, rakipleri ve fırsatları analiz et, rapor Word olsun.*
- */place-research Kızılay'daki iki burger dükkânını karşılaştır: X ve Y.*
- */compare 2026 Audi modellerinin fiyat kataloğunu Excel olarak hazırla.*
` },
      { id: "screenshot", title: "Web ekran görüntüsü", summary: "Masaüstü, tablet, telefon; PNG/JPEG/PDF.", md: `
- Model gerektiğinde bir sayfanın görüntüsünü kendisi alır; + menüsündeki **Web ekran görüntüsü** ile de isteyebilirsiniz.
- Masaüstü, tablet veya telefon görünümü, tam sayfa, tek öğe, koyu tema ve PNG/JPEG/PDF desteklenir.
- Görüntü adım listesinin altında küçük resim olarak çıkar; tıklayınca görüntüleyicide açılır.
` },
      { id: "social", title: "Sosyal hesaplar", summary: "Giriş, paylaşma, istatistik, rakip karşılaştırma.", md: `
**Ayarlar > Bağlantılar > Sosyal hesaplar.** **Bağlan**'a basınca sitenin giriş sayfası bilgisayarda ayrı bir tarayıcı penceresinde açılır. Giriş tamamlanınca pencere kendiliğinden kapanır ve kartta **Bağlı** yazar; açık kalırsa siz kapatın.

- **Modeller bilir:** hangi hesapların bağlı olduğunu MCP araçları gibi listesinde görür. Giriş yaptığınızda, çıktığınızda ya da hesap değiştirdiğinizde çalışan işler de o anda öğrenir. Bulut, yerel, Codex, Claude Code, ekip, ofis ve otomasyonlar aynı bilgiyi alır.
- **Girişi model de başlatır:** "TikTok hesabımdaki videolara bak" yazın; hesap bağlı değilse model giriş penceresini açar, siz girersiniz, o işe devam eder.
- **Yapabildikleri:** YouTube, TikTok, Instagram, X ve LinkedIn'de video ve gönderi paylaşmak; her açık hesabın takipçi, izlenme ve etkileşim rakamlarını okumak; rakipleri karşılaştırmak; konu aramak; kendi istatistik, yorum ve mesaj sayfalarınızı okumak. LinkedIn'de kişi, şirket ve iş ilanı da arar.
- **Paylaşmadan önce sorar:** metni, dosyayı ve hesabı gösterir. Tam erişim modunda sormaz; o modda yalnız istediğiniz şeyi yazın.
- **Parola saklanmaz.** Oturum yalnız uygulamanın tarayıcısında durur; **Bağlantıyı kes** onu oradan siler, hesabınıza dokunmaz.
- **Doğrulama kodu ya da robot kontrolü** çıkarsa o pencerede siz tamamlarsınız. Pencere açıkken modeller tarayıcıyı kullanmaz.
- **YouTube** Google hesabıyla açılır. Google yine de reddederse Ayarlar > Web ve medya'da tarayıcı olarak bilgisayarınızdaki Chrome'u seçip yeniden deneyin.

**Örnekler**
- *@hesap1, @hesap2 ve @hesap3 YouTube kanallarını karşılaştır, en iyi videolarını ve bana beş fikir yaz.*
- *Şu videoyu YouTube'a liste dışı yükle, başlığını ve açıklamasını sen yaz, önce bana göster.*
- *LinkedIn'de bu hafta "yapay zekâ" hakkında en çok konuşulanları topla.*
` },
      { id: "mcp", title: "MCP sunucuları", summary: "Harici araçları bağlamak.", md: `
- **Ayarlar > MCP**: komut (stdio) ya da HTTP adresiyle bir MCP sunucusu ekleyin.
- Araçları her sohbette modele sunulur; salt okunur araçlar onaysız, diğerleri onayla çalışır.
- Tokenlar gizli anahtar deposunda saklanır.
- **Hazır sunucular** (16, kategorili, aramalı): DeepWiki, Context7, Microsoft Learn, Cloudflare Docs, Hugging Face, GitHub (jeton), Sentry / Notion / Linear (oturum), Git, Playwright, Fetch, Time, Memory, Sequential Thinking, Everything. Tek tıkla eklenir; açık olanlar hemen çalışır.
- **Kayıt defterinde bul**: resmi MCP kayıt defteri, npm ve GitHub'da arayın; anahtar istemeyen sunucu tek tıkla eklenir, isteyende form açılır.
- **Dene**: bir sunucunun araç etiketine tıklayın, argümanları doldurun, **Çalıştır** ile sonucu görün (modelin yaptığı çağrının aynısı). **Sohbette kullan** aracı sohbet kutusuna çip olarak koyar.
- **Sohbette \`#\` kısayolu**: \`/\` yetenek ve \`@\` ajan gibi, \`#\` yazınca çalışan MCP araçları listelenir; seçtiğiniz aracın değişkenleri çipin altında alan olarak açılır (çipe tıklayıp değiştirin), model o aracı bu değerlerle çağırır. (+) menüsünde **MCP aracı** da aynı listeyi açar. Kopyalanan mesajdaki çipler yapıştırınca yine çip olur.
- Ajan gerektiğinde \`mcp_search\` ile resmi kayıt / npm / GitHub'da sunucu bulup \`mcp_add\` ile kendisi bağlar; oturum isteyenlerde (OAuth) Oturum aç düğmesi çıkar.
` },
      { id: "browser", title: "Tarayıcı ajanı: gerçek bir pencerede gezinme", summary: "Siteye girip tıklama, form doldurma, giriş yapma; proje testi.", md: `
Model artık **gerçek, görünür bir tarayıcı penceresinde** bir kullanıcı gibi gezinebilir: sayfa açar, elemanları okur, tıklar, form doldurur, tuş basar, bekler, ekran görüntüsü alır — kendi sitenizi test ederken ya da bir web uygulamasını kullanırken siz nasıl yapardınız, model de öyle yapar.

## Pencere ve oturum
- Pencere **kalıcı bir profille** açılır (\`data/browser-profile\`): bir sitede bir kez elle giriş yaparsanız, çerezler bu profilde kalır ve **sonraki görevlerde model sizi zaten giriş yapmış bulur**.
- Profil yalnızca bu bilgisayarda saklanır, hiçbir yere gönderilmez. **Ayarlar > Web ve medya > Ajanın tarayıcısı**'ndan pencereyi kapatabilir, görünür/gizli yapabilir veya tüm girişleri tek tıkla unutturabilirsiniz (profili siler).
- Modelin kendi okuma tarayıcısından (araştırma, fetch_url) tamamen ayrıdır: o hep gizli çalışır ve hiçbir çerez tutmaz.

## Nasıl "görür"
Model ekran görüntüsünden tahmin etmez: sayfayı **erişilebilirlik ağacı** olarak okur — her tıklanabilir/yazılabilir öğenin rolü, adı, değeri ve kısa bir referansı (\`[e12]\`) ile. Bu referansla doğrudan o düğmeye tıklar veya o kutuya yazar; sayfa tasarımı değişse de bozulmaz. Her eylemden sonra sayfayı yeniden okur ve gerçekten olanı doğrular.

| Araç | Ne yapar |
|---|---|
| **browser_navigate** | Bir adres açar (http(s) veya çalışma klasöründeki bir .html dosyası) |
| **browser_snapshot** / **browser_find** | Sayfayı okur; metinle eleman arar |
| **browser_click** / **browser_type** / **browser_key** / **browser_form** | Tıklar, yazar, tuş basar, birkaç alanı birden doldurur |
| **browser_scroll** / **browser_wait** | Kaydırır; bir metnin çıkmasını/kaybolmasını bekler |
| **browser_inspect** | Konsol hataları, başarısız ağ istekleri, çerez adları (giriş yapılmış mı?) |
| **browser_screenshot** | Sekmenin görüntüsünü sohbette gösterir |
| **browser_tabs** / **browser_batch** | Sekmeleri yönetir; birkaç adımı tek seferde çalıştırır |
| **browser_handoff** | Pencereyi size bırakır (aşağıya bakın) |

## Güvenlik kuralları
- **Kart ve banka bilgisini model gerçek sitelerde asla yazmaz.** Ödeme gerektiğinde **browser_handoff** çağırır: pencere öne gelir, siz girersiniz, model "bitti" dediğinizde kaldığı yerden devam eder.
- **Şifre:** **Tam erişim** kipinde, isteğinizde adını verdiğiniz sitede (ör. "siteadi.com'a şu e-posta ve şifreyle üye ol") model şifreyi kendisi yazar, kayıt/giriş düğmelerine onay sormadan basar. Diğer sitelerde ve diğer kiplerde girişi size bırakır.
- Test şifreleri yalnızca **localhost / 127.0.0.1** gibi yerel geliştirme adreslerinde veya isteğinizde açıkça adını verdiğiniz bir *staging/dev/test* adresinde, projenin kendi örnek verisinden yazılabilir — gerçek bir sitede asla.
- **Gönder, sil, satın al, yayınla, abonelikten çık** gibi geri dönüşü olmayan bir düğmeye tıklamadan önce sizden onay ister (yerel test ortamınız ve Tam erişimde adını verdiğiniz site hariç; ödeme her zaman size kalır).
- **CAPTCHA veya bot doğrulaması model tarafından çözülmez**: model browser_handoff ile pencereyi size verir (tarayıcı gizli çalışıyorsa görünür pencere kendiliğinden açılır). Siz çözdüğünüz anda bu algılanır ve model "bitti" demenizi beklemeden kaldığı yerden devam eder.
- confirm()/alert() gibi tarayıcı pencereleri varsayılan olarak reddedilir; onaylaması gerektiğinde açıkça belirtir.
- **Açılır pencereler kendiliğinden kapanır:** her sitede bülten, kampanya, cinsiyet seçimi, uygulama reklamı gibi sayfanın önüne çıkan modallar algılanır ve kapatma düğmesiyle (×, Kapat, Şimdi değil…) ya da Escape ile kapatılır; çerez bandında her zaman **Tümünü Reddet** seçilir. Şifre/kart alanı olan pencerelere dokunulmaz. Ayarlar > Tarayıcı ajanı > Açılır pencereleri kapat.

## Projeyi gerçek kullanıcı gibi test etmek
"Projeyi test et" dediğinizde model artık yalnızca kod okumaz: projeyi başlatır (gerekirse), **gerçek tarayıcı penceresinde açar**, formları doldurur, düğmelere tıklar, sonucu kontrol eder, konsol hatalarına ve başarısız isteklere bakar — tıpkı sizin test ettiğiniz gibi. @tester ajanı bu akışı izler; bir takımda test aşaması da bu araçları kullanabilir.

## Örnek istemler
- *"localhost:5173'teki giriş formunu test et: yanlış şifreyle hata gösteriyor mu?"*
- *"example.com sitesinde ürünü sepete ekle, fiyatı doğru mu kontrol et."*
- *"Bu projeyi çalıştır ve ana sayfadaki tüm bağlantıları gerçek tarayıcıda dene."*
` },
    ] },
    { id: "create", title: "Oluşturma ve medya", icon: "film", articles: [
      { id: "studio", title: "Video Stüdyosu", summary: "Zaman çizelgesi, sürüklenen yazılar, efektler, müzik, AI ile canlı düzenleme.", md: `
**Açmak:** (+) > Oluştur > **Video Stüdyosu**, ya da sohbetteki bir video kartında **Stüdyo**.

- **Önizleme:** her yazı, logo ve görsel katmanı resmin üstünde sürüklenir; köşedeki mavi noktayla boyutlanır.
- **Neye tıklarsanız o açılır:** önizlemedeki bir yazı, görsel ya da resmin kendisi; zaman çizelgesindeki bir blok. Sağdaki (telefonda alttaki) panelde o öğenin ayarları açılır, oynatma başlığı oraya atlar.
- **Yazı stili:** yazı tipi, boyut, renk, kutu rengi ve saydamlığı, kontur, gölge, hizalama, animasyon. **Yazı ▾** menüsünde hazır stiller: başlık, alt yazı, fiyat, alıntı, sosyal, harekete çağrı.
- **Görsel / logo:** medya kutusundan bir resmi katman olarak ekleyin; Logo yapıcıda kaydettiğiniz saydam PNG'ler de burada.
- **Seslendirme:** metni yazın, 400+ doğal sesten birini seçin; ses klibi oynatma başlığına eklenir.
- **Müzik:** 8 stilde çevrimdışı üretilen özgün müzik (her basışta yeni varyasyon) ya da telifsiz kütüphane (Openverse / Jamendo; lisans ve kaynak \`music/CREDITS.txt\` dosyasına yazılır). Ses varken müzik otomatik kısılır.
- **Efektler:** film greni, VHS, glitch, ışık sızıntısı, sinema bantları… sahneye ya da tüm videoya; önizlemede canlı.
- **AI ile canlandır:** fotoğraf sahneleri render sırasında gerçek hareketli klibe dönüşür (ücretsiz Wan 2.2; foto başına ~1 dk).
- **Sohbet:** zaman çizelgesinin yanındaki **Sohbet** sekmesine "logoyu sağ üste koy, alt yazıyı sarı yap" yazın. Modeli, çabayı ve düşünmeyi kutunun altında seçersiniz; sahneler, yazılar ve müzik model çalışırken zaman çizelgesinde değişir.
- **Medya kutusu:** dosyaya sağ tıklayın: önizle, işaretle, sil. **Bu sohbetin video projeleri** menüsünden başka projeye geçer ya da yenisini açarsınız.
- **Render al:** ffmpeg ile MP4; proje \`<ad>.timeline.json\` olarak otomatik kaydedilir, geri al/yinele (Ctrl+Z / Ctrl+Y) çalışır.
` },
      { id: "ai-video", title: "AI klip: yazıdan / resimden gerçek video", summary: "generate_video, animate_image, ücretsiz video motorları.", md: `
- **(+) > Oluştur > AI klip** ya da "şu sahneden video üret" deyin: model \`generate_video\` aracını kullanır.
- **Yazıdan video:** önce açıklamadan ilk kare üretilir (anahtarlı görsel servisleri, yoksa ücretsiz FLUX), sonra Wan 2.2 ile gerçek hareket eklenir. **Resimden video:** \`image=\` ile verilen fotoğraf canlandırılır.
- Klip 1,5-5 sn; daha uzun bir film için birkaç klip Video Stüdyosunda müzik, ses ve yazıyla birleştirilir.
- **Ayarlar > Web ve medya > Görsel ve video:** Wan 2.2 ve AnimateLCM-SVD'nin canlı durumu (çalışıyor / uykuda). Kurulum ve ücret yok.
- **Kota:** anahtarsız paylaşılan ücretsiz kota kullanılır; **Görsel üretimi > Hugging Face** kartına ücretsiz bir anahtar girerseniz kendi günlük kotanız kullanılır.
` },
      { id: "voices", title: "Ses kütüphanesi, yazıdan ses, sesten yazı", summary: "400+ doğal ses, arama, dinleme, MP3 ve SRT.", md: `
- **(+) > Yazıdan ses:** metni yazın, sesi adına, diline ya da ülkesine göre arayın, cinsiyet filtreleyin, ▶ ile dinleyin, hızı ayarlayın; **Seslendir** MP3 üretir; indirin ya da sohbet klasörüne kaydedin.
- **(+) > Sesten yazı:** bir ses/video dosyası seçin ya da mikrofonla kaydedin; çevrimdışı faster-whisper döküm ve **SRT altyazı** üretir (tiny en hızlı, medium en doğru).
- Aynı ses kütüphanesi Video Stüdyosunun seslendirmesinde ve modelin \`text_to_speech\` aracında kullanılır.
` },
      { id: "logo", title: "Logo yapıcı", summary: "AI yönleri, AI sembolleri, saydam PNG.", md: `
1. (+) > Oluştur > **Logo yapıcı**. Marka adı, slogan ve sektör / anahtar kelimeler yazın.
2. **AI ile 3 yön öner:** model üç marka yönü (yazı tipi, renkler, yerleşim) önerir; birine tıklayın.
3. **AI ile sembol üret:** görsel servisleri sembol çizer, arka planı otomatik temizlenir. **Kendi sembolünü yükle** de arka planı temizler.
4. Yazı tipi, kalınlık, yerleşim (sembol solda/üstte, yalnız yazı, rozet), şekil, renkler, harf aralığı, sembol boyutu.
5. **PNG indir (saydam)** ya da **Sohbet klasörüne kaydet** (\`logos/\`). Kayıtlı logo Video Stüdyosunda logo katmanı olur.
` },
      { id: "image-services", title: "Görsel üretim ve stok fotoğraf servisleri", summary: "Anahtarlar, kota, otomatik geçiş, ücretsiz yedek.", md: `
**Ayarlar > Web ve medya:**
- **Görsel üretimi:** Google Gemini, Cloudflare (FLUX), Hugging Face, Together, OpenAI, Stability. Kartı açın, anahtarı kaydedin, **Test** edin; anahtarlı servisler sırayla denenir.
- Bir servisin kotası / hız sınırı dolarsa sıfırlanana kadar atlanır, sıradaki kullanılır; hepsi kapalıysa ücretsiz **Pollinations (FLUX)** devreye girer. Onu da kartındaki anahtardan kapatabilirsiniz; kapalıyken hiç kullanılmaz.
- **Stok fotoğraf:** Pexels, Pixabay, Unsplash (anahtarla), sonra Openverse ve Wikimedia Commons. Adım satırında fotoğrafın hangi sağlayıcıdan geldiği yazar; sayfalara yazar/lisans satırı eklenir.
- Hatalar (hız sınırı, kota, eksik anahtar, engel) Türkçe ve İngilizce gösterilir.
` },
    ] },
    { id: "flows", title: "Otomasyonlar", icon: "flow", articles: [
      { id: "workflows", title: "İş akışı stüdyosu", summary: "Araçları sürükle-bırak adımlarla zincirleyin; tek tıkla ya da zamanında çalışsın.", md: `
**Açmak:** sol çubukta **Otomasyonlar** simgesi.

Bir iş akışı, uygulamanın araçlarını (web araması, resim üretimi, seslendirme, video kurgu, belge, Google Drive, MCP…) sırayla çalıştıran adımlardan oluşur. Ajanların kullandığı araçların aynısıdır; model sohbetine gerek kalmadan, her seferinde aynı düzende çalışır.

**Adım türleri**
- **Tetikleyici:** akışın nasıl başladığı: **elle**, **her gün belirli saatte** (gün seçimiyle), **N dakikada bir** ya da **cron ifadesi** (\`0 9 * * 1-5\` = hafta içi 09:00).
- **Yapay zekâ:** bir modele istem gönderir (otomatik ya da seçtiğiniz model). **JSON cevap** açıksa sonraki adımlar alanları \`{{adım.json.alan}}\` olarak okur.
- **Araç:** kayıtlı her araç; argümanlar aracın şemasından form olarak gelir.
- **Koşul:** bir değeri karşılaştırır (içerir, eşittir, kalıba uyar, büyüktür…); yeşil nokta **evet**, kırmızı nokta **hayır** dalıdır.
- **Bekle:** sonraki adımdan önce saniye cinsinden bekler.
- **Bildirim:** açık her uygulama penceresine ve Ayarlar > Bildirimler'de açık kanallara (bilgisayar bildirimi, push, Discord, Telegram, SMS) mesaj.

**Tuval**
- Adımı sürükleyerek taşıyın; alttaki noktadan başka bir adıma sürükleyerek bağlayın. Bir bağlantıya tıklayıp **Delete** ile silin.
- Fare tekerleği yakınlaştırır, boş alanı sürüklemek kaydırır, **Ekrana sığdır** hepsini gösterir.
- Telefonda tuval yerine adım listesi görünür; bir adıma dokununca ayarları alttan açılır.

**Değerler (şablonlar)**
- \`{{adım}}\` ya da \`{{adım.output}}\`: o adımın ürettiği metin. \`{{adım.files}}\`: yazdığı dosyalar, \`{{adım.file}}\`: ilki.
- \`{{trigger.date}}\`, \`{{trigger.time}}\`, \`{{now}}\`: çalıştırmanın başlangıç zamanı; \`{{workflow.name}}\`: akışın adı.
- Alanın altındaki **Değer ekle** çipleri imlecin olduğu yere ekler. JSON metinlerde (video zaman çizelgesi, MCP argümanları) eklenen değerler otomatik kaçışlanır.

**Çalıştırma**
- **Çalıştır** akışı şimdi başlatır; adımlar canlı olarak mavi (çalışıyor), yeşil (bitti), kırmızı (hata) ya da gri (atlandı) olur.
- Her adımın **Yeniden deneme** (0-5) ve **Süre sınırı** ayarı vardır. Kapalı bir adım atlanmadan geçilir.
- **Çalıştırma geçmişi** son 40 çalıştırmayı adım adım çıktılar ve dosya bağlantılarıyla gösterir.
- Dosyalar akışın kendi klasörüne kaydedilir (**İş akışı ayarları > Dosya klasörü**).
` },
      { id: "workflow-schedule", title: "Zamanlanmış çalıştırma ve izinler", summary: "Açık/Kapalı, kaçan çalıştırmalar, uyku modu, onay gereken adımlar.", md: `
- Zamanlı bir akış yalnızca **Açık** iken ve uygulama çalışırken kendiliğinden çalışır. Listede bir sonraki çalıştırma saati görünür.
- **Kaçan çalıştırmayı yap:** planlanan saatte uygulama kapalıysa açıldığında bir kez çalışır; kapalıysa o çalıştırma atlanır.
- **Bilgisayarı açık tut** (Ayarlar > Bildirimler): zamanlı bir akış açıkken ya da bir çalıştırma sürerken bilgisayar uyku moduna geçmez (Windows, Linux, macOS); ekran yine kapanabilir. Seçenekler: *Kapalı*, *Otomasyon çalışırken*, *Zamanlanmış otomasyon varken*.
- **Bildirim kanalları** (Ayarlar > Bildirimler): bilgisayarın kendi bildirimleri (Windows 10/11, Linux, macOS), uygulama sekmesi kapalıyken de gelen **push** bildirimleri (bu bilgisayar ve uzaktan modda eşlenen telefonlar), **Discord**, **Telegram** ve **SMS** (Netgsm, İleti Merkezi, Verimor, Mutlucell, Twilio, Vonage, Plivo, MessageBird, Infobip, Sinch, Telnyx, ClickSend). Her kanalın **Dene** düğmesi vardır; bir Bildirim adımı açık kanallar arasından kendi seçimini de yapabilir. Kapalı bir kanala hiçbir şey gönderilmez.
- **İzinler** sohbetteki modların aynısıdır: **Onay iste**, **Benim için onayla**, **Tam erişim**. *Onay iste* modunda onay gereken her adım editörün üstünde ve bildirimle sizi bekler.
- Şablonlar ve cümleden oluşturulan akışlar **kapalı** başlar: adımlarına bakın, sonra açın.
` },
      { id: "workflow-templates", title: "Şablonlar ve cümleden akış", summary: "Günlük haber videosu, site kontrolü, haftalık rapor; tek cümleyle yeni akış.", md: `
**Şablonlar** (Otomasyonlar > Şablonlar):
- **Günlük haber videosu:** her gün 09:00'da haberleri arar, bir model senaryo yazar, üç resim ve seslendirme üretir, videoyu kurgular ve bildirir.
- **Site kontrolü:** 30 dakikada bir bir adresi açar; hata görürse bildirir.
- **Haftalık rapor:** pazartesi 09:00'da bir konuyu araştırır, Word raporu yazar, Google Drive'a yükler.
- **Rakip takibi:** her pazartesi yazdığınız hesapların rakamlarını okur ve kısa bir rapor yazar.
- **Günlük gönderi:** her gün bir gönderi taslağı hazırlar; siz onaylayınca paylaşılır.

**Cümleden** düğmesi: *"Hafta içi her gün 08:30'da dolar kurunu ara, 40'ın üstündeyse bana bildir"* gibi bir cümle yazın; model bunu adımlara çevirir; araç argümanlarını, \`{{adım.json.alan}}\` değerlerini ve adım sırasını denetleten kontrolden geçemezse iki kez düzeltir ve akışı tuvale yerleştirir. Çalışırken bir değer boş gelirse adım, hangi değerin hangi adımdan gelmediğini söyleyerek durur. Açmadan önce adımları kontrol edin.
` },
      { id: "office", title: "Sanal ofis", summary: "Ekibinizi kurun, iş verin, 3B ofiste izleyin ve yönetin.", md: `
**Açmak:** sol çubukta **Otomasyonlar**'ın altındaki **Ofis** simgesi. Üç sayfası vardır: **Ofis**, **Pano**, **Ekip**.

## Ofis
Her kişi gerçek bir ajandır. Adının altında rolü ve o anda ne yaptığı yazar; kişiye basınca bütün adımları açılır: her adımda ne düşündüğü, ne yaptığı ve ne çıktığı görünür. Konuşmaları, görevi ve raporu da oradadır. Masadakiler çalışır, elini kaldıran onayınızı bekler, işler, biten parçalar ve geri verilen hatalar masadan masaya kâğıt uçakla gider; sorular ve kısa sözler konuşma balonunda görünür.

Sağdaki **Ekip sohbeti** her şeyi yazılı gösterir: kim kime ne dedi, toplantı, karar, teslim edilen dosyalar ve sonuç. **Konuşmalar** ile **Dosyalar ve sonuçlar** süzgeçleri uzun işlerde yardımcı olur. Bir isme basınca o kişinin iş akışı açılır; düşünen bir modelin düşüncesi orada yazıldıkça akar. Test eden kişi hata bulursa işi yapana geri verir; bu, sohbette kırmızı, düzeltme yeşil görünür.

## İş vermek
Alttaki kutuya isteğinizi yazın.
- **İşin türü:** Web sitesi, Mobil uygulama, Hata düzeltme, Araştırma gibi bir tür seçince uygun ekip kurulur. Seçmezseniz müdür bütün ekipten seçer. O iş için kişi ekleyebilir, çıkarabilir, rol değiştirebilirsiniz.
- **Ne zaman:** şimdi, seçtiğiniz tarih ve saatte kendiliğinden, siz başlatınca ya da tekrarlanarak. Tarih seçmezseniz iş o anki tarih ve saatle kaydedilir.
- **Hazır sosyal medya görevleri:** panodaki **Yeni görev** penceresinde sekiz iş hazır durur: içerik planı, rakip raporu, hesap incelemesi, video yayınlama, gönderi, yorumlar, LinkedIn, haftalık istatistik. Köşeli ayraçlı yerleri doldurun; ekip ve zaman hazır gelir.
- **Soru sormak:** **Bu iş** seçiliyken müdüre, tek kişiye ya da herkese yazın. İşini bırakmadan hemen yanıtlar. Bir değişiklik istediyseniz işine eklenir; mesajınızın altında yazar. Bir üyeden araştırma gibi ayrı bir iş de isteyebilirsiniz, kendi parçasının yanında yapar. İş bittikten sonra **İşe devam et** aynı ekiple, aynı sohbette sürdürür. Müdüre "ekibe sor" derseniz sorar ve size özetler. Kısa cevap modelden küçük bir pay kullanır.
- **Onay ve durdurma:** soru sohbette çıkar. Kişide **Bu üyeyi durdur**, işin başlığında kırmızı kare vardır.

## Müdür ne yapar
İşi verince ekip toplantı odasına geçer; müdür işi orada böler ve rollere göre dağıtır, sonra herkes masasına döner. Biten her parçanın raporuna ve dosyalarına bakar; sohbette **Denetledi** yazar. Eksik varsa parçayı sahibine geri verir, sıradaki kişi ondan sonra başlar. Dört dakikadan uzun adım atmayana ne olduğunu sorar. Biten birinden değişiklik isterseniz müdüre yazmanız yeter; işi ona yeniden açar. Gerek görürse ekibi **toplantıya** çağırır: herkes görüşünü söyler, sonraki turda birbirine yanıt verir, müdür karar verir. Karar ekibin hafızasına yazılır. Üyeler çalışırken birbirine soru sorar ve yanıtı bekler.

## Pano
Pano bir takvimdir, **Ay** ve **Hafta** görünümü vardır. Her iş yapıldığı günde, yapılacak işler planlandığı günde, tekrarlananlar geleceği günlerde durur. Bir güne basınca o günün işleri yanda açılır; işe basınca ne istendiği, kimin yaptığı, ne kadar sürdüğü, dosyalar ve sonuç görünür. Üstteki renkli düğmeler duruma, yüzler kişiye göre süzer.

Bugüne ya da sonraki bir güne çift tıklayınca o güne iş eklenir. Geçmiş günler yalnız yapılanları gösterir; iş yapılmamış geçmiş bir gün seçilemez. Başlamamış bir işi başka güne sürükleyebilirsiniz. Aynı anda bir iş yürür, ötekiler sırada bekler; isterseniz **Hemen başlat** ile yan yana çalışır. Zamanı gelen iş, uygulama açıkken başlar; kapalıyken zamanı geçtiyse işte yazar ve sizi bekler.

**Bir işin düzenli takibi:** yeni görevde ya da açtığınız işte dört anahtar vardır ve yalnız o iş için çalışırlar. **Mesai** 2 saatte bir işe döner ve sıradaki eksiği tamamlar, **Sabah toplantısı** günü planlar, **Akşam özeti** ne bittiğini ve ne kaldığını yazar, **Haftalık rapor** cuma günü belge hazırlar. Kapalı gelirler. **Planlı** düğmesi bütün planları, bağlı oldukları işle listeler. Planlar Otomasyonlar'da da görünür; orada **Ekibe görev ver** adımını başka adımlara bağlayabilirsiniz. Uygulama açıkken çalışırlar. Her çalışma model kotanızı kullanır.

## Ekip
- **Kişiler:** ad, yüz, rol, model ve o kişiye özel not. Genel müdür sabittir; adını, yüzünü ve modelini değiştirebilirsiniz. Müdürün modeli ana sohbetin modelidir.
- **Roller ve görev tanımları:** her rolün ne yaptığını siz yazarsınız, yeni rol eklersiniz. Müdür işi buna göre dağıtır.
- **İş türleri:** hangi iş için hangi rollerin gerektiği.
- **Hazır ekipler:** kişilerinizden adlı ekipler kurun (**Ekip kur**). Ofiste iş verirken ya da sohbette **(+) > Çoklu ajan > Ofis ekibim** bölümünde istediğinizi seçin. Ekibi silmek kişileri silmez.
- **Silmek:** kişi kartındaki silme düğmesi önce sorar; rolü, notları ve ses ayarı gider, yaptığı işler kalır.
- **Ekibin hafızası:** kararlar, öğrenilenler ve sizin notlarınız. Ekip her işe bunları bilerek başlar. **İşe göre** ya da **Türe göre** gruplanır, içinde aranır. Ekibin projesi de buradan, aranabilen bir listeden seçilir.

## Kim üye olabilir
Etkin bütün bulut modelleri, Codex, Claude Code ve Antigravity. Bilgisayarınızdaki yerel model müdür olabilir, üye olamaz.

## Görüntüyle denetim
İş bitmeden her sayfa bilgisayar, tablet ve telefon boyunda, uygulamanın her ekranı çalışan emülatörde görüntülenir. Gören bir model kusurları yazar, liste işi yapana gider. O düzeltir, denetçi yeniden bakar, kalanı müdür düzeltir. Bunun için havuzda **Görsel** simgesi açık bir model olmalıdır; hangisinin bakacağını **Ayarlar > Modeller > Yardımcı modeller** bölümünden seçebilirsiniz.

## Sesler
Kişi kartından her üyeye ve müdüre ses seçin. Sağ üstteki **Görüntü ve ses** düğmesinden konuşmayı ve kısa ses efektlerini açıp kapatabilir, düzeyini ayarlayabilirsiniz.

## Bilgisayar yavaşsa
Sağ üstteki **Görüntü kalitesi** düğmesinden **Düşük** seçin ya da **Hareketler ve yürüyüşler** anahtarını kapatın; liste görünümü 3B kullanmaz. Ofis kapalıyken iş sürer.

## Uzun işler
**Ayarlar > Güvenlik**: onayın kaç dakika bekleyeceği ve **Yarıda kalan görevi kendiliğinden sürdür** (kapalı gelir). Biten parçalar yinelenmez.
` },
    ] },
    { id: "voice", title: "Ses", icon: "mic", articles: [
      { id: "emotion", title: "Duygulu seslendirme ve bulut sesleri", summary: "Duygu, satır içi etiketler, ElevenLabs kütüphanesi, klon, bakiye.", md: `
## Tek duygu sistemi
Her seslendirme (sesli yanıt, yazıdan ses, Video Stüdyosu seslendirmesi, \`text_to_speech\` aracı, klon stüdyosu, önizlemeler) aynı üç ayarı kullanır:
- **Duygu (ruh hâli):** Doğal, Mutlu, Heyecanlı, Sakin, Üzgün, Kızgın, Şaşkın, Fısıltı, Meraklı, Gizemli, Alaycı, Korkmuş, Şefkatli, Ciddi. Varsayılanı **Ayarlar > Sesler > Varsayılan ses** sekmesinde seçilir; her pencerede ayrıca değiştirilebilir.
- **Duygu yoğunluğu:** 0 sakin … 1 çok canlı.
- **Satır içi etiketler:** cümlenin başına \`[laughs]\`, \`[sighs]\`, \`[whispers]\`, \`[sad]\`, \`[excited]\`… yazın (metin kutusunun altındaki düğmeler ekler). Etiket hiçbir zaman sesli okunmaz; altyazıda da görünmez.

## Hangi model nasıl uygular?
| Tür | Motorlar | Ne olur |
|---|---|---|
| Ses etiketleri | ElevenLabs **v3 / v4** | Etiketler oyunlaştırılır (gülme, iç çekme, fısıltı); duygu, cümlenin başına uygun etiketi ekler |
| Yönerge | **Gemini TTS**, OpenAI **gpt-4o-mini-tts** | Duygu ve etiketler konuşma yönergesine çevrilir ("üzgün, yumuşak ve yavaş konuş") |
| SSML stil | **Azure Speech** | express-as stili (destekleyen seslerde) + perde/hız |
| Paket stili | Yerel paketler: **Seda, Ahenk, Kızagan, Trendyol, Ahenk Cep, Fish S2, Pocket** | Duygu paketin kendi stiline eşlenir; cümle başındaki etiket o cümlenin duygusu olur |
| Yoğunluk | **Chatterbox** | Abartı (exaggeration) duyguya göre artar/azalır |
| Sonradan işleme | Piper, Kokoro, Google, Microsoft çevrimiçi, diğer paketler | Duygu, bitmiş sese perde, hız ve tınıyla verilir; fısıltı, iç çekme ve durak işaretleri de çalışır |

Seçili sesin yanında yeşil rozet duyguyu tam uyguladığını, gri rozet yalnızca hız/perde kullandığını gösterir.

## Efekt ve ses karakteri
- Ses paneli ve video klibindeki **Efekt** listesi: telefon, telsiz, megafon, robot, canavar, çocuk, mağara, stadyum… 26 karakter ve gücü.
- Video Stüdyosu'nda **Ses efektleri** düğmesi: 54 hazır ses, ücretsiz kayıtlarda arama ve ElevenLabs ile yeni ses. Modeller aynı sesleri \`sound_effect\` aracıyla kullanır.
- **Hazır parçalar > AI IQ** sekmesinde 19 video şablonu: formu doldurun, **Proje oluştur** deyin.

## ElevenLabs tam entegrasyon
- **Modeller:** hesabınızın kullanabildiği tüm metinden sese modeller (v4, v4 Turbo, v3, v3 Conversational, Multilingual v2, Flash/Turbo v2.5…) canlı listelenir; yeni model güncelleme beklemeden görünür.
- **Ses kütüphanesi:** ElevenLabs'in topluluk kütüphanesi uygulamanın içinde: arama, dil, aksan, kullanım alanı (sohbet, anlatı, karakter, sosyal medya, eğitim, reklam, eğlence), cinsiyet, yaş, plan ve sıralama (öne çıkanlar, en yeni, en çok kullanılan, en çok karakter). ▶ dinleyin, **Ekle** ile hesabınıza ekleyin, ★ ile varsayılan yapın.
- **Hesabımdakiler:** dinleme, varsayılan yapma, sesi hesaptan çıkarma (yuva boşaltır). Kütüphaneden eklediğiniz ses *kütüphaneden*, kendi klonunuz *kendi klonum* etiketiyle görünür.
- **Ayarlar:** model, stabilite, benzerlik, stil, konuşmacı güçlendirme, dil zorlama ve ses kalitesi **Bulut sesleri** sekmesindeki ElevenLabs bölümünde. Varsayılan ses ElevenLabs'tense modeli ve kalan kredi onun altında da görünür. Otomatik bırakılan ayar duygu gücünü izler.
- **Kapatınca** servis hiçbir listede görünmez ve kredi harcamaz; seçtiğiniz ses, servisi yeniden açınca geri gelir.
- **Klon:** Klon stüdyosunda temizlenen kayıt ya da kayıtlı kendi sesiniz **ElevenLabs'e gönder** ile anlık ses klonu olur (ücretli plan ve boş ses yuvası gerekir; isteğe bağlı ElevenLabs gürültü temizliği).

## Kalan kredi / bakiye
**Ayarlar > Sesler > Bulut sesleri sekmesi > Kalan kredi**: ElevenLabs gerçek bakiyeyi verir (kalan karakter, yenilenme tarihi, ses yuvaları, klon izni). OpenAI, Google, Gemini ve Azure anahtarla bakiye yayımlamaz: bu uygulamanın bu ayki harcaması (karakter, istek) ve Google/Azure ücretsiz kotasına göre tahmini kalan gösterilir; servisin fatura sayfası bir tıkla açılır.

> İpucu: anahtarınızda **user_read** izni yoksa ElevenLabs bakiyesi okunamaz; anahtarı bu izinle yeniden oluşturun.
` },
      { id: "speech", title: "Sesli yanıt ve sesli komut", summary: "Okutma, ses seçimi, komutlar.", md: `
## Sesli yanıt
Cevabın altındaki hoparlöre basın veya **Ayarlar > Genel > Sesli yanıt**'tan otomatik okumayı açın. Okuyan ses, **Ayarlar > Sesler**'deki varsayılan sestir. Emojiler ve semboller okunmaz.

## Sesli komut
Mesaj kutusundaki **dalga** simgesi:

| Söyleyin | Ne olur |
|---|---|
| gönder | Mesajı gönderir |
| durdur | Görevi durdurur |
| onayla / reddet | Bekleyen onayı yanıtlar |
| yeni sohbet, oku, sus | İlgili işlemi yapar |
` },
    ] },
    { id: "help", title: "Sorun giderme", icon: "help", articles: [
      { id: "errors", title: "Hata mesajları", summary: "API hatalarının anlamı ve çözümü.", md: `
| Hata | Anlamı | Ne yapmalı |
|---|---|---|
| Geçersiz anahtar (401) | Anahtar yanlış ya da iptal edilmiş | Ayarlar > Sağlayıcılar'dan yenileyin |
| Kredi / kota bitti (402) | Hesapta bakiye ya da günlük ücretsiz kota kalmamış | Hesabı doldurun veya çoklu modeli açın |
| Hız sınırı (429) | Dakikalık istek/token sınırı | Uygulama bekleyip yeniden dener |
| Model bulunamadı (404) | Model kaldırılmış veya adı değişmiş | Başka model seçin |
| Aşırı yük (503) | Sağlayıcı yoğun | Uygulama yeniden dener |
| Ücretli plan gerekli | Model ücretsiz planda yok | Başka model seçin |
| Şartlar (403) | Kullanım şartları onaylanmamış | Test > Şartları oku ve kabul et |
` },
      { id: "faq", title: "Sık sorulanlar", summary: "Kısa çözümler.", md: `
**Model listesi boş.** Sağlayıcı etkin mi, anahtar kayıtlı mı? Ayarlar > Sağlayıcılar > Test sonucuna bakın.

**Arayüz eski görünüyor.** Güncellemeden sonra tarayıcıda bir kez Ctrl+F5 yapın.

**Model takım kurmadı, işi kendi yaptı.** Çoklu model açık mı ve havuzda araç destekli başka bir model var mı? İsteminizde "takım" ya da "çoklu ajan" deyin.

**"Başka modele soruldu" yazıyor ama takım panosu yok.** Bu bir danışmadır (ask_model); gerçek takım için *Ajan takımı* sayfasına bakın.

**Yerel model çok yavaş.** Ekran kartınız desteklenmiyorsa model CPU'da çalışır; daha küçük bir model veya bulut modeli seçin.
` },
    ] },
  ],
};

const en = {
  title: "Guide",
  intro: "Every feature of AI IQ 300, topic by topic: pick a page on the left or search.",
  search: "Search the guide…",
  results: "{n} results",
  empty: "Nothing found. Try another word.",
  toc: "On this page",
  prev: "Previous",
  next: "Next",
  topics: "Topics",
  cats: [
    { id: "start", icon: "rocket", title: "Getting started", articles: [
      { id: "install", title: "Install and first run", summary: "install.bat, run.bat and the first start.", md: `
## Install
1. Run **install.bat** in the project folder. It first asks for a **setup profile**: **AI Chat** (chat and research, the fewest dependencies), **Developer** (Git, GitHub CLI, PHP + MySQL / WSL2, mobile testing), **Creator** (FFmpeg, local voices, Turkish voice packs), **Ultimate** (everything). Modules you leave out are not installed; run install.bat again and pick a bigger profile to add only what is missing (\`AIIQ_PROFILE=chat|developer|creator|ultimate\` picks without asking; the chosen profile shows on the About page). It installs the Python and Node dependencies (the tokenizer too) and shows each step with a progress bar, elapsed and remaining time; the full log goes to \`data/logs\`. It speaks Turkish on a Turkish Windows and English elsewhere.
2. Start the app with **run.bat**. The browser opens **http://127.0.0.1:8300** as soon as the server answers. The window shows a readable, coloured log; frequent polling is hidden (\`run.bat --verbose\` shows everything, \`run.bat 8400\` uses another port).
3. After an update run install.bat once more and press **Ctrl+F5** in the browser.

## Folders
| Folder | Contents |
|---|---|
| \`data/\` | Settings, chat database, secret keys |
| \`chat/<id>/\` | Each chat without a project: its files, downloads and everything made (deleted with the chat) |
| \`chat/<id>/.session/\` | That chat's hidden session record: messages, summaries, scripts |
| \`chat/projects/\` | Projects created without choosing a folder |
| \`skills/\`, \`agents/\` | Skill and agent files |
| \`languages/\` | UI language files (tr.json, en.json…) |

> Keys are kept only in \`data/secrets.json\` and are never sent to the UI in plain text.
` },
      { id: "providers", title: "Adding providers", summary: "Local and cloud model sources, keys, Test.", md: `
## Local models
- **Ollama** and **LM Studio** need no key; their models are listed automatically while they run. A provider's switch also runs its server: on starts Ollama and LM Studio, off takes the models out of the RAM and stops the server. Colibri and llama.cpp start when you pick a model.
- **Shared model pool** (Providers, under the local models): whichever program downloaded a model, the others can use it too; the file is not copied.
- **Colibri** takes a Colibri model folder or a \`.gguf\` file on your disk; the file is read in place, without a copy.
- If LM Studio writes meaningless text, your graphics card may not work with its Vulkan engine: choose the CPU engine under **Runtime** in LM Studio.
- **Add provider > Ready local provider**: picking Ollama, LM Studio or Colibri fills in the id, address and local settings. Picking one that is already added adds a second instance (e.g. \`ollama-2\`); change the address if it runs on another port. Colibri can be added only once.
- An id that already exists cannot be saved: the app warns you, and the existing provider is never overwritten.
- Switching to a local model unloads the other local models from memory.

## Memory guard (RAM / VRAM)
- Before loading: when a model's weights and context window do not fit in the free memory, the window is reduced to what fits; when the weights alone do not fit, the model is not loaded.
- While running, when free memory gets low, in this order: the app's own caches are released, unused models are unloaded, then the context window of the model in use is made smaller (e.g. 16K → 8K).
- **The model in use is not closed** and no chat memory is lost: messages, the summary and the task's progress live in the app; the task continues in the smaller window where it stopped.
- On computers with a graphics card, VRAM is watched too (NVIDIA, AMD, Intel; Windows and Linux). The limits follow the computer's total memory by themselves.
- Settings > Providers > "Memory guard" turns the guard off or turns "unload the model in an emergency" on (off by default).

## First prompt size
- Slow models (local models on a CPU, busy free cloud models) make you wait while they read the rules and tool definitions of a task's first request. The **lean prompt** says the same in about half the tokens: short rules, a one-paragraph capability index, short tool definitions.
- The model knows its abilities from that index; it opens the tool group it needs with \`need_tools\` and a skill with \`use_skill\`. Groups opened in a chat stay open for that chat's next tasks.
- Settings > Agent and security > "First prompt size": Automatic (lean for local models, small windows and models measured as slow), Lean or Full.

## Cloud APIs
1. Open **Settings > Providers** and enable the provider.
2. Enter the API key and press **Test**. It shows the model list, or the reason when something is wrong.
3. Supported: OpenAI, Anthropic, Gemini, OpenRouter, Groq, DeepSeek, Hugging Face, **NVIDIA NIM**, **Cloudflare Workers AI**, EVREN, Ollama Cloud and 20+ more.

## If the internet drops
- The app watches the internet connection in the background. When it drops you see **"Internet connection lost"**; when it returns, **"back (it was down for N s)"**.
- A task running on a cloud model does **not** end half-way: it pauses, and the chat shows a "No internet — waiting for the connection" box with the time passed. Once the connection is back it continues by itself on the **same model**, with the same conversation and to-do list, where it stopped; a half-written file is kept. The drop uses no retries against the quota and does not switch models, so the model forgets nothing.
- Tools that need the internet (web search, reading pages, image generation…) wait for the connection too; localhost pages and local models are not affected.
- There is no time limit on the wait; you can stop the task. If the app is closed, the task is marked as interrupted and can be resumed.

## When a stream goes silent (connection check)
- If the stream is silent for 20 s while the model writes, the app sends a tiny separate request to the same model. The "Preparing" step shows the result.
- **The provider answers at once but the stream stays silent:** the stream was lost. The cut follows the stream's own pace (at least 90 s; longer for providers that send in batches, such as Evren), and a stream the server keeps alive with keep-alives is never cut. What was written is kept and the model continues where it stopped.
- Short pauses (the normal 5-12 s gaps between batches) no longer show "no data" and no longer close the live reasoning.
- **The provider is slow:** the model is still working, so the app waits. **It cannot be reached:** the internet is checked; if it is down, the app waits for the connection.

## Document templates and mode chips
- Choosing Make an image, Promo video, AI clip, Image to video, Word, PDF, Excel or PowerPoint in the (+) menu puts a coloured **chip** into the message box; you write what you want next to it. × or Backspace in an empty box removes it.
- Document chips open that format's **template gallery** (real previews). A chosen template gives the document its colours, type, cover and section layout.
- **Create template** starts the Template Creator: the model explains templates and asks for a reference file (PDF, Word, PowerPoint or an image); it reads the file's colour palette, fonts, headings and cover look in one step and saves the new template. It appears in the gallery and your own templates can be deleted.
- 35 built-in templates in 8 page layouts: report with cover, official letter, memo, academic, magazine, invoice / quote, résumé, minimal (annual report, case study, white paper, price quote, SOP, business plan, sales pipeline, inventory, product launch...). Cover styles: hero, band, minimal, dark, photo, split, editorial, corner; numbered / underlined / caps headings and solid / line / soft tables.
- In the sent message the mode and template show as **chips**, as in the message box.
- The gallery arrows grey out at the ends; the **View all** card opens every template of the format in a dialog (more load while you scroll). A template is only the design: the title, sections and letterhead lines come from the document's own content.
- **Image to video** shows the pictures in the chat's working folder and the ones attached to the message; you can also upload a new one.

## Voices (local and online)
- **Settings > Voices** has six tabs: **Default voice** (pick the language, then the voice with **Change**; speed and emotion below, pitch and studio under **Advanced**), **Local voices**, **Cloud voices**, **My own voice** (cloning), **Backup order** (who speaks when a voice fails) and **Emotion guide**. The language is the same on every tab. Spoken replies, text to speech, video voice-overs and the Video Studio all use the same voice.
- **Local engines (offline):** Piper (fast, 50+ languages; Turkish: Fettah female, Eren / Dfki / Fahrettin male), Kokoro (very natural English + 5 languages), Chatterbox (the most natural and expressive, 23 languages, your own voice; installed into its own environment, ~4 GB, slow on a CPU). Microsoft's online voices are the fallback.
- Voices download the first time they are played or chosen (data/tts). A voice without gender metadata is labelled female/male by measuring its pitch.
- **Studio:** Natural, Podcast, Broadcast (-23 LUFS), Video (-14 LUFS), Warm narration or Raw. EQ, de-esser, compression and a loudness standard in one pass; optional room echo.
- **Fallback order:** engines never run at the same time. If the chosen voice fails, the next voice of the same language and gender is used; engines switched off are never used.
- **Dialogs:** "Anna: ..." / "Ben: ..." lines are read by different voices (female/male automatically, or a voice per speaker).
- **Video:** the music is ducked under the voice-over; with "Add subtitles" the sentences are written on the video with their real timings and a .srt is saved next to it.
- **Your own voice (Chatterbox):** a 5–30 second clip; only your own voice or one you have permission to use.

## Retired models
- When a provider retires a model for new users ("no longer available"), the app hides it and moves to the successor the provider names; the active model is updated too.
- Embedding, speech, guard and image-only models are not shown in the chat model list.

## Cloudflare Workers AI
- Besides the API token it needs the **Account ID**: the 32-character hex code at the top right of the Cloudflare dashboard.
- The free plan gives 10,000 neurons a day; when they run out (error 3036) the app waits until midnight UTC. Some models need the paid plan (error 5035): that model is skipped for 24 hours.

## NVIDIA NIM
- Enter the key that starts with \`nvapi-\`; 80+ models are listed. On rate limits the app waits and retries.

## EVREN
- If the first call returns 403, accept the terms with **Test > Read & accept terms**.
` },
      { id: "models", title: "Choosing models and profiles", summary: "Model picker, context size, effort, model profiles.", md: `
## Model picker
Pick the model under the message box. The size chip next to it (e.g. **33K**) is the model's context window; for local models you can change it there.

## Effort
The **Effort** menu (gauge icon) shows the thinking levels the model supports. A model whose API has this setting gets its own level, others get it as an instruction. **Off** is the fastest; for a model that cannot stop thinking choose the lowest level. The choice holds wherever that model works: chat, team, automation, MCP. A person in the office and an automation's AI step can have a level of their own.

## Model profiles
**Settings > Models > Model profiles**: per-model thinking, image input, streaming, tool-call format, temperature and maximum output length. **Auto** uses what the provider reports.

## Helper models
**Settings > Models > Helper models** fill in where the active model cannot. With the model pool on, both work on **Automatic**:

- **Vision model:** describes pictures to an active model that cannot see them. With a local model, pictures go only to the model you choose here.
- **Fallback model:** carries on when the active model does not answer, is busy or out of quota. Your own choice comes first, then the pool.

## Model performance
**Settings > Model performance** is measured from each model's work on this computer:

- **Who is good at what:** the three models with the best grade (0–100) for each kind of work. Teams choose their members by it.
- **Models:** each row has the grade, number of jobs, success and speed. **Chat**, **Team** and **Consulted** show them apart.
- **Details:** select a row for grades per kind of work, results, first token, reading and writing speed, tokens and recent work.

Every model knows these grades. Programs connected over MCP can ask with the \`model_performance\` tool.
` },
      { id: "tour", title: "A tour of the UI", summary: "Sidebar, chat, step list, panels.", md: `
- **Sidebar:** projects, chats, Files, Skills, Agents, Settings, Guide, About.
- **Chat:** the **step group** (thinking, notes, tools) sits above the answer; the to-do list, file cards and the task board below it.
- **Message box:** + menu, permission mode, model picker, context ring, effort, voice commands, microphone and send.
- **Side panels:** code editor, in-app browser, document preview, process panel.
` },
    ] },
    { id: "chat", title: "Chats and projects", icon: "folder", articles: [
      { id: "projects", title: "Projects and chats", summary: "Project folder, pinning, archive.", md: `
- Create a project with **+** in the sidebar; choose a folder on your computer or create a new one. All agent output is written there.
- Each chat without a project works in its own folder (\`chat/<chat id>/\`); chats never see each other's files. A new chat's folder is made with its first message.
- **Right-click** chats and projects to pin, rename, archive or delete them.
- **Project rules** in the project menu sets the rules every chat of the project follows (see *Project memory*).
` },
      { id: "files", title: "Files and time machine", summary: "File manager, git snapshots, preview.", md: `
- **Files**: folder tree, type filters, preview, upload, rename and right-click menus.
- Project folders get an automatic **git snapshot** after each run; go back to any point with the **Time machine**.
- The model edits only the changed part of an existing file; open the step to see added lines in green and removed ones in red.
- HTML pages and localhost links open in the **in-app browser** (desktop/tablet/mobile views).
` },
      { id: "attachments", title: "Attachments, drawing and image editing", summary: "Files/folders, drawing pad, drawing on images.", md: `
- **Drag and drop** files and folders anywhere on the chat, or upload them from the + menu.
- **Drawing pad** (+ menu): sketch and send it as an image.
- Click an attached image: pen, line, arrow, rectangle, ellipse, text and eraser. **Apply and attach** replaces it at the original resolution.
` },
      { id: "documents", title: "Documents and preview", summary: "Word, Excel, PDF, PowerPoint.", md: `
- The model creates Word, Excel, PDF and PowerPoint files with the **make_doc** tool.
- Documents appear as **cards** in the chat; click one to preview it inside the app.
- The **/web-to-doc** skill writes web research into an existing Word/Excel/Markdown document.
` },
    ] },
    { id: "agents", title: "Agents and skills", icon: "bot", articles: [
      { id: "roles", title: "Agents (@)", summary: "Built-in roles and switching roles.", md: `
The default assistant adapts to the conversation: it chats when you chat and does the work with tools when you ask for it.

| Agent | Job |
|---|---|
| @coder | Writes and edits code |
| @tester | Tests |
| @debugger | Fixes errors |
| @planner | Makes a plan |
| @researcher | Web research and product comparison |
| @reviewer | Checks finished work with evidence, changes nothing |
| @writer | Writes articles |
| @skill-maker / @agent-maker | Creates new skills / agents |

When a command fails, the **debugger** role takes over by itself.
` },
      { id: "skills", title: "Skills (/)", summary: "Built-in skills and automatic choice.", md: `
- Research and writing: **/web-research** (answer, summary, report, into a document), **/compare** (comparison and catalog), **/place-research** (places, areas and competitors), **/docs** (documents and articles), **/prompt**, **/flowchart**.
- Software: **/localhost-project** (set up and run a project), **/web-design** (site, admin panel, member sign-in, app screens), **/mobile-app-test**, **/site-test**, **/code-review**, **/git** (Git and GitHub), **/packages**, **/mcp-servers**, **/remote-server**.
- Media and accounts: **/video-studio**, **/graphics**, **/social-media**, **/ads-manager**, **/google**.
- Older names (such as /web-report, /github, /webapp) keep working.
- **Ready tools:** skills and agents bring their own tools: site and panel templates, app screens, SEO audit, security scan, form and accessibility tests, PDF, Excel, subtitles, posting plans. The model picks the skill that fits; you can choose one yourself by typing **/seo** and the like. Every model, team member, Codex, Claude Code, Antigravity and MCP program uses the same tools.
- You don't have to type one: the model picks and loads the skill that matches your request. Skills are loaded only when needed.
` },
      { id: "custom", title: "Your own agents and skills", summary: "Create, import, the tools: line.", md: `
- Create new ones on the **Skills** and **Agents** pages, edit them with Monaco, or import them from a file or a GitHub URL.
- Add a **tools:** line and only those tools are sent while it is in use: tool definitions shrink by 60–85% and small models make fewer wrong calls.
- @skill-maker and @agent-maker validate the new file and add it with your approval; use it at once with / or @.
` },
    ] },
    { id: "auto", title: "Autonomous work", icon: "wrench", articles: [
      { id: "tools", title: "Tools", summary: "What the model can use.", md: `
| Tool | What it does |
|---|---|
| write_file / edit_file / read_file | Writes, partly edits, reads files |
| run / start / stop | Runs commands, starts/stops background processes |
| search_code / symbols / impact | Code search, definition map, impact analysis (Tree-sitter) |
| research / web_search / fetch_url | Web research |
| places | Map and place search, interactive map page |
| web_screenshot / browser_check | Page screenshots and visual tests |
| make_doc | Word/Excel/PDF/PPT files |
| todo | Live to-do list |
| ask_model / team | Asking another model, agent teams (see *Multi-model and teams*) |
| remember | Saves, updates or removes a lasting note |
| mcp | Tools of connected MCP servers |
` },
      { id: "review", title: "Change review card", summary: "Every difference a turn left in the folder.", md: `
Under every task a **N files changed** card appears: **every** file added, modified or deleted in the working folder since the task started.

- Each row says its source: **tool** (write, edit, document) or **command** (a terminal command, script, formatter, \`npm install\`, code generators).
- Click a row for its colored diff; **Expand all diffs** shows them all; the arrow icon opens the file in the editor.
- Binary or very large files show their size change.
- The folder snapshot is taken in the background when the task starts (while the model writes its first reply) and unchanged files come from a cache, so tasks do not slow down. Folders like \`node_modules\`, \`.git\` and \`dist\` are not counted.
` },
      { id: "timing", title: "Timing and performance", summary: "Where a task's time went.", md: `
Every finished task shows its total time in the step header; open it for the split:

| Item | Meaning |
|---|---|
| First reply | From sending the message to the model's first thought, text or tool call |
| Model | All model turns; *waiting for first token* is the time the provider took before it started answering |
| Tools | Per tool (run, write_file, research…), with the number of calls |
| Team | The agent team's total time |
| Side calls | Summaries, language fixes, compression |
| App | The rest: the app's own work |

Percentiles of recent tasks (p50 / p95 / max) are at \`/api/perf\`, a short summary in \`/api/health\`. So you can see whether a slowdown is in the model, a tool or the team.
` },
      { id: "steps", title: "Steps, notes and to-dos", summary: "How to read the step group.", md: `
- Everything that happens in the background is grouped in the **step group** above the answer; while a task runs only the current step shows, and a click opens them all.
- **Thinking**: the model's reasoning. **Note**: a short remark the model writes between tools; it is not the answer and is shown dimmed.
- Multi-step work opens a live **to-do** list that is ticked off as it goes.
- A model that announces the next step and stops is made to continue; resume an interrupted task with **continue**.
- **Goal mode** (+ menu) works on its own until the goal is reached; **Plan mode** makes a plan first.
` },
      { id: "commands", title: "Commands and system version", summary: "System inventory, shells, argv, scripts, heredocs.", md: `
Commands run directly on your computer, with no isolation, like Codex and Claude Code. To make them fast and correct, the model knows the machine.

## System inventory
At start (once, in the background, in about half a second) the app detects and gives the model:
- The OS, its release and build number (e.g. *Windows 10 Pro 22H2, build 19045*) and CPU architecture
- The shells and their versions: Windows PowerShell 5.1, PowerShell 7, cmd, Git Bash
- Installed tools and versions: git, Node, npm, Python, PHP, Java, .NET, Docker, winget/brew…

A tool that is not listed is not installed; the model checks first or gives the install command.

## Choosing the shell
| Shell | When |
|---|---|
| \`argv=["git","status"]\` | One program with plain arguments: no shell, no quoting problems, fastest |
| \`powershell\` | PowerShell 7 when installed, else 5.1 |
| \`powershell5\` / \`pwsh\` | A specific PowerShell version |
| \`cmd\` | Batch files and cmd commands |
| \`bash\` | Git Bash on Windows (not WSL), bash on Linux/macOS |
| \`python\` / \`node\` | Multi-line scripts: the source is written to a script file and run |

## Windows PowerShell 5.1 compatibility
- \`&&\` and \`||\` do not exist in 5.1; the app translates them with their left-to-right meaning.
- Habits like \`rm -rf\`, \`mkdir -p a b\`, \`ls -la\`, \`del /s /q\` and \`touch\` are handled only when written that way. Native use (\`ls -Filter *.txt\`, \`Remove-Item -Recurse\`, \`dir | Where-Object …\`) goes to the real cmdlet unchanged; its meaning never changes.
- A failing command returns its real exit code.

## Heredocs and multi-line content
- A bash heredoc such as \`cat > file <<'EOF'\` sent to PowerShell runs in Git Bash. Without Git Bash it becomes a file write or piped input.
- An indented closing mark of a PowerShell here-string (\`    '@\`) is fixed automatically.
- File contents are always written with write_file, never with commands.

## Background processes
- \`start\` (e.g. \`npm run dev\`) returns as soon as the server prints its ready line (e.g. *Local: http://localhost:5173*); it used to wait a fixed 6 s.
- Background servers do not take the slots of normal commands; even with 9 servers running, commands start at once.

## Version-aware command skill
\`/host-commands\` (also picked automatically): when the model is not sure a flag or cmdlet exists in this version, it checks the local help first (\`--help\`, \`Get-Help\`, \`man\`), then the official docs of that exact version (Microsoft Learn, git-scm.com, docs.python.org, nodejs.org…). For older releases it opens that release's documentation. It verifies the result and writes a diagnosis when a failure repeats.
` },
      { id: "testing", title: "Testing a project on localhost and on mobile", summary: "The localhost-project and mobile-app-test skills, mobile_env, the WSL2 PHP / MySQL server (wsl_env).", md: `
**Web projects (PHP, ASP.NET, Node, Python, Ruby, Java, Go, Rust, static, Docker Compose):** say "set up this project on localhost and test it"; the **localhost-project** skill loads by itself:
1. It finds the repository or takes yours (the ZIP comes in one step, git is not required) and detects the stack.
2. It installs the missing runtimes and packages; SQLite first for the database. Big installs (database servers, XAMPP, Docker) are asked first.
3. Python packages always go to the right environment: the app's own \`.venv\`, or the project's own venv when it has one (what it already holds is checked first).
4. It starts the server (a busy port: its own earlier server is stopped, or a free port is used), tries pages, forms and logins in a real browser, runs the project's own tests and writes a report.

**Mobile apps (Android, iOS, Flutter, React Native, Expo, Capacitor):** the **mobile-app-test** skill:
- Fast path: the web build is tested in the browser at phone size.
- Full path: the \`mobile_env\` tool sets up and starts the Android emulator (Windows, macOS, Linux), installs the APK, takes screenshots and runs **Maestro** UI flows. With Xcode on a Mac the same tool (\`platform=ios\`) starts the iPhone simulator, builds, installs and takes screenshots.
- With **Android Studio** installed its version is shown in Settings > Modules > Android versions; the SDK, JDK, Gradle, Flutter and virtual phones come from there. \`open_studio\` opens the project in Studio.
- Setup: \`install.bat\` / \`install.sh\` ask at the start (\`AIIQ_MOBILE=1\` installs without asking) and show what the computer already has: Android Studio's SDK and JDK or tools installed earlier are not downloaded again; only missing parts are added and old ones updated (JDK 21, Gradle 8.13, platform-tools, build-tools, the Android 36 image). The agent can also run \`mobile_env action=setup\` when needed.
- \`mobile_env action=status\` returns every path (ANDROID_HOME, JAVA_HOME, gradle, adb, emulator, sdkmanager), the installed platforms / build-tools / images and the verified version sets for compileSdk 36 / 37; \`action=gradle\` installs Gradle, \`action=sdk\` installs SDK packages.

**PHP / MySQL sites (Windows, WSL2):** the app's own Linux test server: Ubuntu + Apache + PHP 8 + MySQL (or the MariaDB already there) + phpMyAdmin + Composer.
- Setup: \`install.bat\` asks (\`AIIQ_WSL=1\` installs without asking), shows what is found and adds only what is missing, with a live progress bar and time left. Without WSL itself Windows asks for admin permission once and a restart is needed. The model also installs it with \`wsl_env action=setup\` when it finds it missing.
- Any request with PHP, Laravel, WordPress or MySQL opens the \`wsl_env\` tool by itself: \`status\` (what is installed, urls, the database user), \`site\` (serves a folder on its own port: http://localhost:8090/ ...; \`copy=true\` copies it into Linux: faster and writable), \`db\` (a utf8mb4 database + DSN), \`sql\` (SQL or a dump import), \`run\` (composer, artisan, phpunit), \`test\` (\`php -l\` on every file, PHPUnit / Pest, the page requested, PHP errors in it and in the Apache log), \`logs\`.
- phpMyAdmin: http://localhost:8088/phpmyadmin/ (user \`aiiq\`, the password in \`wsl_env action=status\`). Windows paths are \`/mnt/e/...\` in Linux.

**No loops:** when the same error comes back the model sees the commands it already tried and must take a different route; known fixes for common errors (program not on PATH, wrong path, permission, busy port, missing package) are given automatically.
` },
      { id: "settings-buttons", title: "Setting buttons: ∞, Off, Auto", summary: "Special values that were hard to hit on a slider, in one tap.", md: `
- Numeric settings have an **∞** (unlimited) or **Off** button next to the slider: it picks that special value in one tap and is highlighted while selected.
- The **Auto** (↺) button returns the setting to the value the app chooses itself.
- You can also type in the box; Enter or leaving the box saves it. On a phone the buttons show as icons.
` },
    ] },
    { id: "multi", title: "Multi-model and teams", icon: "users", articles: [
      { id: "multi-overview", title: "Overview", summary: "One model, asking another model, agent teams: the differences.", md: `
In AI IQ 300 several models work together in three ways:

| Way | When | Who does it | Uses tools? |
|---|---|---|---|
| **Automatic model switch** | A quota or rate limit runs out | The most available pool model continues where it stopped | Yes |
| **Asking another model** (\`ask_model\`) | A review, analysis or second opinion | One model picked from the pool | No, text only |
| **Agent team** (\`team\`) | You ask for a "team", "group", "several agents", or a big job | Each member is a real agent on its own model | Yes: files, commands, documents, web |

All of them need a **multi-model pool** first (see *Setting up the pool*). Local models never join the pool.
` },
      { id: "pool", title: "Setting up the pool", summary: "Settings > Multi-model, tags, per-agent models.", md: `
1. Open **Settings > Multi-model** and turn it **on**.
2. Add cloud models to the **pool**. Give each a capability tag: \`code\`, \`reasoning\`, \`fast\`, \`writing\`, \`vision\`, \`long_context\`.
3. **Auto switch**: when a quota runs out the task continues on the most available model. **Delegation**: the model may hand parts of the work to others (ask_model and team need it).
4. **Per-agent models**: e.g. one model for @coder and another for @tester.
5. The **Quotas** section shows each provider's last 5 hours and week of usage; with a limit set, a provider is skipped once it is used up.

> A model without **native tool calling** can be a member too: it writes its tool calls as text and the app runs them.
` },
      { id: "ask-model", title: "Asking another model (ask_model)", summary: "Handing one sub-task to another model.", md: `
Instead of doing everything itself, the model can hand a sub-task to another pool model: a code review, an analysis, a long text, a second opinion.

- The **most available model** for the capability (\`need\`) is chosen (quota, rate limit, context).
- If it is busy the next one is tried (up to 3 attempts).
- The other model returns **text only**: it cannot write files or run commands. So this is a **consultation**, not teamwork.
- It shows in the step list as **Asked another model · model-name**.

**Example:** *"Read index.html and have another model review it for accessibility."*
` },
      { id: "team", title: "Agent team (parallel)", summary: "Running independent parts at once on different models.", md: `
The model splits a big job into parts; each part is done by **its own agent** on **a different pool model**, all at the same time.

## How it works
1. The main model calls the \`team\` tool with each member's **title**, **task** and **capability** (code, reasoning, fast, writing).
2. Each member gets a different model; with a small pool a model is shared.
3. Members read/write files in the same folder, run commands, create documents and use the web.
4. When a model fails (quota, rate limit) the member switches to another one.
5. The main model gets every member's **report, files and model** back and sums them up for you.

## Task board
A live **Agent team** board opens in the chat. Each card shows:
- the member's name and state (queued, running, done, error)
- the **model** it runs on
- its step count and last action
- the files it changed, and its **report** on click

The shared **task list** and the **messages** between members are shown below.

**Example:** *"Form a team: one writes the Flask API (api/app.py), one the HTML UI (web/index.html), one the README."*
` },
      { id: "factory", title: "Web Factory", summary: "One command: a running, tested, packaged website or web app in 8 stages.", md: `
Pick **Web Factory** in the **+** menu of the message box and write the request (e.g. *build a real-estate listing platform on PHP and MySQL, in Turkish and English*). The task starts with a **factory board** of eight fixed stages, each really done in order:
1. **System architect:** stack, folder layout, data model; \`docs/ARCHITECTURE.md\`.
2. **Backend agent:** server code / API, validation, prepared statements, every language asked.
3. **Frontend agent:** every page working and mobile-friendly.
4. **Database agent:** \`database/schema.sql\` + \`seed.sql\`; the database is created and imported.
5. **Server agent:** PHP / MySQL runs on the WSL2 server (\`wsl_env site\`), others with \`start\`.
6. **QA agent:** pages, forms and the API tested for real, failures fixed.
7. **Security agent:** SQL injection, XSS, CSRF, password storage, sessions, uploads; findings fixed, \`docs/SECURITY.md\`.
8. **Release agent:** README, a sample config, the SQL and a \`dist/<name>-<version>.zip\` package.

The buttons under the board: **Live preview** (the running site), **Server logs** (the Processes panel), **Database** (phpMyAdmin or the SQL file), **Project package** (the zip). With a multi-model pool the model may run independent parts of a stage in parallel with \`team\`.
` },
      { id: "app-factory", title: "App Factory (Android / iPhone)", summary: "One command: an app running on a phone, and its APK, in 8 stages.", md: `
Pick **App Factory** in the **+** menu of the message box and write the request (e.g. *build an expense tracker for Android and iPhone that also works offline*). Eight stages are done in order:
1. **App architect:** platforms and framework (both: Flutter or Expo; Android only: Kotlin), screens, data model; \`docs/PLAN.md\`.
2. **Design agent:** theme (light / dark), navigation, app name and icon, the languages asked for.
3. **Feature agent:** every screen works with real content, with empty, loading and error states.
4. **Data agent:** storage on the device; closing the app loses nothing.
5. **Build agent:** code check, tests and the Android APK.
6. **Test agent:** the app is installed on the emulator, its main flows are tried, screenshots are taken.
7. **Review agent:** permissions, privacy, accessibility; \`docs/REVIEW.md\`.
8. **Release agent:** the APK / AAB in \`dist/\`, the iPhone project and a README.

The buttons under the board: **Run on device** (installs the APK on the emulator and opens it), **Processes**, **Screenshots**, **App file**. An iPhone build needs a Mac; on another computer the project is delivered ready to build.
` },
      { id: "pipeline", title: "Staged team (a pipeline)", summary: "Chains where team 2 uses team 1's output.", md: `
Some jobs depend on each other: team 2 needs what team 1 made. For that the model writes down **which parts a part waits for** (\`after\`) or its **stage** (\`stage\`).

- Members of the same stage run **at the same time**.
- A stage starts when the earlier ones are **finished**.
- A later member automatically gets the earlier stages' **reports, models and file names**, and reads the files when it needs them.
- On the task board every card starts with a **Stage 1, Stage 2…** label.
- A part tied with \`after\` waits only for the ones it names: it starts as soon as they are done, and a slow neighbour does not hold it up.
- When a part it waits for fails, it does not start and its card says why.

## Example: HTML → analysis → Word
Prompt: *"Do a team job with several models and agents: team 1 writes a simple HTML page, team 2 analyzes that code, team 3 writes the analysis into a Word document."*

| Stage | Member | Model (example) | Output |
|---|---|---|---|
| 1 | HTML coding | nvidia:nemotron… | output/1_team/index.html |
| 2 | Code analysis | groq:gpt-oss-120b | analysis report |
| 3 | Word report | cloudflare:glm-4.7-flash | output/3_team/HTML_Analysis_Report.docx |

Three members run on three different models, each with its own tools. The main model only forms the team and sums up the result.

> Tip: just say "team", "group" or "several agents" in your prompt; the model sets the stages. For a fixed order write "first…, then…".
` },
      { id: "team-grades", title: "Grades and who gets the work", summary: "Which model does which work well, and where a part goes.", md: `
The app measures every model and coding agent **per kind of work**: code, tests, review, research, analysis, writing, translation, documents.

| Result | Effect on the grade |
|---|---|
| The task's checks passed | Full points |
| Finished, nothing checked it | Almost full |
| Stopped at the step limit | Half |
| The lead had to repair its file | Little |
| Failed | None |

- The grade goes from **0 to 100** and comes from the last 30 pieces of work. A model with little work starts near 75.
- A part goes to the model with the **best grade** in that work. Models with little work get a part now and then, so a new model can show what it does.
- **(+) > Multi-agent** shows the grades. **Suggested team** picks the best member for each kind of work.
- Details: **Settings > Model performance**.
` },
      { id: "team-experience", title: "Agent experience", summary: "What agents learned in a project, used again.", md: `
Agents of a team turn what they learn into short lessons and keep them **in the project** (in the chat when there is no project).

- A lesson comes in two ways: the agent writes it under its report, or the app sees that one command did not run here and another one did.
- When work of the same kind comes up, the agent gets the few lessons **about its part**.
- A lesson that helps moves up. One given to parts that failed is dropped.
- Read them all and delete what you do not want under **Environment > Memory > Agent experience**. With **Auto memory** off no lessons are kept.

The files are plain text: \`agents/\` in the memory's folder.
` },
      { id: "team-chat", title: "Team messages", summary: "Messages between members and the shared task list.", md: `
- **team_message**: a member sends a message to one teammate (by name) or to all, e.g. an API address, a file name or a finished part.
- Messages reach the receiver together with its next tool result. A question that waits for its answer is answered beside the work by somebody in the middle of a long step or already finished. A question to **lead** goes to the one who leads.
- **team_return**: a member that finds a fault gives the finished part back to its maker with a report and waits for the repair; it does not repair somebody else's file itself. A part goes back three times at most.
- **team_tasks**: the shared task list. Members **add**, **claim** (never someone else's) and **finish** tasks.
- The board shows messages as *sender → receiver* and the tasks with their state, live.
` },
      { id: "verify", title: "Which model did what?", summary: "Checking a team's result.", md: `
- The **task board** shows each member's model; the team step in the step list shows the same on click.
- The main model must name the models as the tool results list them, and cannot present its own work as teamwork.
- In later messages the model still knows which agent ran on which model in an earlier turn; just ask "which team used which model?".
- An **Asked another model** step is a **consultation**, not a team: that model creates no files.
` },
      { id: "quota", title: "Quotas, rate limits and auto switch", summary: "What happens when a limit is hit?", md: `
| Situation | What the app does |
|---|---|
| Rate limit (429) | Waits as long as the provider asks (up to 2 min) and retries |
| Overload (503), network error, timeout | Retries after 5, 15, 30, 60, 90 s |
| Cloud model silent for 3 min | Cuts the request and retries |
| Quota used up / no credit (402) | With multi-model on, continues **where it stopped** on the most available pool model |
| Context exceeded | Trims or summarizes old content and retries |
| Paid plan required | Skips the model for 24 hours |

Every error message is shown in the active language.
` },
      { id: "subscription-agents", title: "Subscription agents: Codex CLI, Claude Code, Antigravity CLI", summary: "Setup, sign-in, picking them as the main model, this app's tools and system (MCP), working together, tokens and quota.", md: `
**Codex CLI** (OpenAI), **Claude Code** (Anthropic) and **Antigravity CLI** (Google, command \`agy\`) installed on this computer run inside this app with your own subscription. You pay no API fees; the use comes out of your ChatGPT, Claude or Google plan's quota.

**Setup:** \`install.bat\` (installer.py) installs all three from their makers' own winget packages (\`OpenAI.Codex\`, \`Anthropic.ClaudeCode\`, \`Google.AntigravityCLI\`); installed ones are left as they are.

## 1. Sign-in

The **Settings > Providers > Subscription agents** card finds the program and shows its version and sign-in state. If it is signed out, press **Sign in**:

| From | Codex CLI | Claude Code |
|---|---|---|
| This computer | A browser opens; sign in with your ChatGPT account | A browser opens; sign in with your Claude account |
| A phone / another computer (remote control, tunnel, local network) | A link and a one-time code show: open the link, enter the code | A link shows: after signing in, paste the code the page gives you into the box on the card |

**Antigravity CLI** signs in only in its own screen: **Sign in** opens a window on this computer; sign in there with your Google account, then press **Refresh** on the card. This sign-in cannot be done from a phone or over the tunnel; signing in once on the computer is enough. Signing out is also done there, with \`/logout\`.

Your password is always typed on OpenAI's, Anthropic's or Google's own page; it never passes through this app. This app never reads the sign-in or credential files. While signed in, **Sign in again** asks first, because a new sign-in ends the current one. For Claude Code, the **Anthropic API key** can be chosen instead of a sign-in (billed by the API).

## 2. As the main model

Once signed in, the model picker under the message box shows **Codex CLI**, **Claude Code** and **Antigravity CLI** groups (e.g. \`codex-cli:gpt-6.1-sol\`, \`claude-code:sonnet\`, \`antigravity-cli:<model>\`). When you pick one, that program runs the whole task:

- It reads and writes files and runs commands with its own tools, in the chat's folder.
- The chat goes on in its own session: the next message does not resend the conversation.
- Steps (commands, files, browser...) and the live text show in the chat like any model's; Stop stops the program.

## 3. This app's tools and system (the MCP bridge)

While a task runs, the app lends all three programs **all of its tools over MCP**: the real browser (\`browser_navigate\`, \`browser_click\`, \`browser_snapshot\`...), \`browser_check\`, documents (\`make_doc\`), images (\`generate_image\`, \`stock_photo\`), web research, maps, speech, the MCP services you connected, memory (\`remember\` / \`recall\`), the chat's task list (\`todo\`), skills (\`use_skill\`), commands and servers shown in the Processes panel (\`run\` / \`start\`), the guarded file tools (\`write_file\` / \`edit_file\`), project maps (\`symbols\` / \`impact\`), the model pool and teams (\`team\`, \`ask_model\`) and the other installed agents (\`external_agent\`). They run in this app and show as steps in the chat.

With the first message the program also gets your rules (Settings + \`AIIQ.md\`), the memory notes of this project / chat and the list of skills it can load; a \`/skill\` or \`@agent\` in the message adds its instructions. Caching works inside each program: follow-ups go on in its own session, so most of the input is read from its cache (shown in the note line).

**Working together:** the program picked as the main model can hand work to another with \`external_agent\` (e.g. Codex writes, Claude Code reviews), or both work in one team in Multi-agent mode.

## 4. Approvals and access mode

| Access mode | Claude Code | Codex CLI |
|---|---|---|
| Ask | The approval card for file writes and commands shows here | Writes only in the chat folder, no network |
| Approve for me | File edits are free; dangerous commands are asked | Writes in the folder, network on |
| Full access | Runs without asking | Full access without a sandbox |

Codex has no approval card of its own; the access mode becomes its own sandbox setting.

## 5. Tokens, context and quota

The **App note** under each answer: input / cached / output tokens, how full the context is (e.g. *16,721 / 475,000, 4%*), the cost Claude Code reports and the plan's use (Codex and Claude Code 5-hour + weekly, Antigravity weekly only). The context ring follows the same count.

In **Settings > Multi-model > Quotas** every subscription agent shows with a **Subscription** label and progress bars of the used share and the reset time (amber at 75%, red at 90%). Codex is read from its own session logs (its use outside this app counts too) and Antigravity with \`agy usage\` whenever the screen refreshes; Claude Code reports its quota only inside a request, so it is updated after each Claude task and with the **Sync** button (which sends a one-word, very small request stopped as soon as the quota arrives).

In the model picker these agents' models show every feature, like cloud models: tools, vision, thinking and the context window (the one Codex reports, Claude Code's measured 1M window; Antigravity reports none). The **Effort** menu in the message box lists every level the program offers (Codex: low to ultra, Claude Code and Antigravity: low to max) and the chosen level is passed to the run. All three see the pictures you attach. **Compress** works with the program's own session, where the chat's history lives: Claude Code compacts it with its own \`/compact\`; with Codex and Antigravity the program writes the chat's summary and the next message starts a new session from it and the messages after it. **Sign out** for Antigravity opens its own window on this computer; type \`/logout\` there.

## 6. As a sub-agent

With another main model, Codex and Claude Code can still take work: the \`external_agent\` tool (read or write, also in the background) and **Multi-agent** mode in the (+) menu. See *Agent team*.
` },
    ] },
    { id: "context", title: "Context and memory", icon: "gauge", articles: [
      { id: "ring", title: "Context ring and token counting", summary: "Real token counts, live meter.", md: `
- The **ring** in the message box shows how full the context is; click it to see each category (system, tools, skills, project, messages), outputs and background tasks.
- Counting uses a bundled **tokenizer** and the provider's own count; tool definitions are counted, hidden reasoning tokens are not.
- The meter moves **live** while the model thinks and writes.
` },
      { id: "compress", title: "Compression", summary: "Threshold, in-task summaries, manual compression.", md: `
- At the threshold (default **80%**) old messages are summarized automatically; use **Compress now** to do it by hand.
- In long tasks old file bodies are trimmed first, then steps are summarized if needed.
- The summary ends with an **exact list of the tool calls already made**, so the model does not repeat steps or claim things it did not do.
` },
      { id: "memory", title: "Memory and rules", summary: "Automatic notes, the project's shared memory, import, AIIQ.md.", md: `
In every chat the model keeps lasting facts by itself; you do not have to say "remember this".
- **Where:** the memory of a chat without a project belongs to that chat alone (\`chat/<chat>/.session/memory/\`). A project's memory is shared by all its chats (\`data/memory/projects/\`). The memory of a chat or project is not seen anywhere else; write rules that should hold in every chat into **Settings > General > Global rules**.
- **What is kept:** facts about you and your preferences, your corrections and their reasons, project decisions, addresses. What the files already show, the steps that were done, passwords and keys are not kept.
- **How:** every note is a \`.md\` file of its own; \`MEMORY.md\` is the **note list**, read at the start of every task. Of notes that do not fit only the line goes along, and the model opens the one it needs with \`recall\`. When a decision changes in another chat, the project's older chat uses the new one.
- **When a task ends:** a card under the answer shows what was saved; you can delete the note there.
- **Tokens:** the app itself decides which messages can hold something to keep, which notes are related and which are doubles; the model makes one small call, and messages that follow each other quickly share it. In the cloud a light model of the pool does it. With a local model nothing leaves your computer: the same model works on the end of its last request while you pause, and stops at once when you write.
- **Teams:** team members, pool models, Codex, Claude Code and Antigravity read the same memory; the members' notes are merged and written once when the task ends. Programs connected over MCP have a memory of their own (**Settings > MCP > Other programs**).
- **Import:** **Environment > Memory > Import** finds the \`.md\` memory and rule files of Claude Code, Codex, Gemini CLI, Cursor, Windsurf, Copilot, Cline and other agents on this computer; you can add \`.md\` files of your own. You see the notes first and pick the ones you want. The other programs' files stay unchanged, passwords and keys are hidden.
- **Not the ledger:** the ledger is the app's record of what was really done in the chat (files, commands, errors); memory is what later chats need too.
- **Project rules** (project menu or **Environment panel > Instructions**) are in \`AIIQ.md\` at the project root; **Settings > General > Global rules** are added to every chat.
` },
      { id: "places", title: "Where commands run (WSL, SSH, Codespaces)", summary: "Choose between this computer, Ubuntu (WSL), a remote machine, GitHub Codespaces and a Dev Tunnel.", md: `
The models' commands run on this computer by default. The place button chooses another place: in a new chat it is under the title, in a running chat below the message box. A place chosen in a project counts for all its chats, one chosen in a chat without a project for that chat alone.
- **This computer:** Windows, macOS or Linux itself.
- **WSL:** your installed Linux distributions (for example Ubuntu-24.04), shown as running or stopped; a stopped one starts when you choose it. It works on the same files.
- **Connect with SSH:** type \`user@server\`, a name from \`~/.ssh/config\` or a whole \`ssh\` command. Your SSH key is used when you have one. Otherwise the **First sign-in** window opens: you type your password for that machine once, the app adds a key there, and the password is neither stored nor asked for again. For servers that take no passwords the same window lets you choose a key file or add the key by hand. The first connection shows the machine's key and asks you to confirm it; if the key changes later, the connection stops.
- **GitHub Codespaces:** your account's codespaces are listed (this needs the \`gh\` program; signing in and the permission happen in the same window with a code you type on GitHub's page). From the window you connect, stop, delete or create one for a repository of yours. An open codespace uses your GitHub quota; one created here stops after 30 idle minutes, and the app never creates one by itself.
- **Dev Tunnel:** reaches another Linux, macOS or Windows computer without an address of its own (at home, say); for a server with an address SSH is enough. You sign in on this computer and press **Prepare the line**: the app opens the tunnel and gives one line for the other computer that works for 24 hours. Run it **on the other computer** (on Windows in PowerShell opened as administrator); no sign-in is needed there and the line prints the user name too. The tunnel appears in the list by itself once it is open.
- **Remote Windows:** when the machine reached over SSH or a Dev Tunnel runs Windows (with OpenSSH Server on), commands run there in PowerShell; files, servers and the folder choice work as on Linux. A user name may hold spaces (\`Jane Doe@server\`, say).
- **Once connected,** the folders and files there are shown. Choose the folder of an existing project, make one with **New folder**, or leave the folder to the app for new work; no file is carried before you choose.
- **Files:** at a remote place the chat's folder is kept equal to a folder there. Changed files go over before every command, and what changed comes back after it. \`.git\`, \`node_modules\` and virtual environments are not carried. You can also choose the folder there from the menu.
- **Servers:** a web server started there opens on this computer at \`http://localhost:PORT\`; stopping it closes it there too.
- **Every model knows:** "this machine" (its name, cores, disk) means the place; you can still ask about your own computer. Cloud and local models, team members, Codex and Claude Code run their commands at the place you chose. Programs connected over MCP have a place of their own: **Settings > MCP > Other programs**.
- When a place cannot be reached, the command is not run somewhere else; you are told why. Only you can change the place.
` },
      { id: "remote", title: "Remote control (from your phone)", summary: "QR pairing, local network or tunnel, ask mode, notifications.", md: `
While this PC stays on you can use the app from your phone: give tasks, watch progress, approve steps.
- **Settings > Remote control > Turn on remote control.** Off by default. When on, the app is also served on the local network on its own port (default 8301); the main app on 8300 stays on this computer only. If the Windows firewall asks, allow "Private networks".
- **Pair a phone:** scan the QR code with the phone's camera, or open the link and type the 8-character code. A code works once, for 10 minutes. Every paired device is listed; the bin removes its access at once. A device that is not paired reaches no data.
- **Safety:** tasks sent from the phone run in **Ask** mode by default. Remote control settings can only be changed on the computer. With **Keep the PC awake** on, Windows does not go to sleep.
- **From outside (Cloudflare tunnel):** a free https address with no account; works on mobile data too. Without \`cloudflared\` it is installed from the same place. The address changes on each start, so you may need to pair again.
- **Notifications:** they come only through the channels switched on in **Settings > Notifications**; with all of them off, none comes from anywhere. What is announced is chosen there too. Chat and approval notifications come while the app is not in view. A browser notification can be switched on only on https (the tunnel) or on the computer itself.
` },
      { id: "environment", title: "Environment panel", summary: "Workspace, folders, instructions, memory, remote control, context and outputs, as in Claude.", md: `
The **panel button** in the top bar opens the **Environment** panel next to the chat; open/closed and the open sections are remembered. On wide screens it is a column beside the chat (the button in its header moves it **left or right**), on tablets a drawer over the chat, on phones a bottom sheet; every dialog it opens is full screen on phones.
- **Workspace:** the project name or "This chat's folder". The gear opens **Edit environment**: name, **Folders** (**+ Add** opens Explorer's folder dialog on this computer; a phone gets the in-app browser with New folder), Memory and Environment variables.
- **Added folders** show under the main folder in the panel and can be revealed or removed; the model sees them in its prompt and the tools read and write there like in the main folder.
- **Folder:** the folder the chat works in; its menu has **Show in Explorer**, **Copy path**, **Files**, **Open in terminal**.
- **Instructions:** the folder's \`AIIQ.md\` (also for a chat without a project); the model reads it at the start of every task. **Draft with AI** reads the folder and writes a draft. **Personal instructions** are the global rules for every chat.
- **Memory:** the notes of this chat or project (title, type, who wrote it, date) and the **note list** (\`MEMORY.md\`). Open, edit or delete a note, add one with **New note**, or take over the notes of Claude Code, Codex and other agents with **Import**. The app also writes sites, databases, servers and finished tasks to the history note. With **Auto memory** off only your own notes are used.
- **Remote Control:** turns use from your phone on or off.
- **Notify when a turn ends:** this chat only; while it is on, a notification comes through the channels switched on in Settings > Notifications when each answer is finished. Their names stand under the bell. For a phone to get them with the app closed too, switch on Settings > Notifications > **Phone and browser notification** on the phone (needs the https tunnel).
- **Environment variables** (in Edit environment): values like \`DATABASE_URL\` or API keys go to \`run\`, \`start\` and \`wsl_env run\`; stored in \`data/\`, names with KEY, TOKEN, SECRET or PASS are never shown back.
- **Servers:** servers tasks started and WSL PHP sites with their \`localhost:port\`; the address opens the page in the in-app browser (PHP pages that refuse frames too), the square stops it; a stopped site keeps its record, port, files and database and ▶ starts it again. New servers and written files reach the panel at once. Servers keep running after the task; WSL sites come back within seconds even after the app restarts. **Background tasks:** this chat's running commands (time, Stop) and how many finished and failed; a row opens the process panel.
- **Context:** each category's share, free space, the **compression threshold** and **Compress now**. **Outputs:** the files this chat wrote.
- **New project:** name, **What are you working on?** (becomes the project's AIIQ.md) and **Context** with a + menu: Upload files, Upload a folder, Link a local folder (the first one is the project folder), Create a new folder; files and folders can be dropped in. Once created, the panel switches to the project.
` },
      { id: "language", title: "Language", summary: "Active language, words in other languages.", md: `
- The active language applies everywhere: thinking, plans, notes, team reports and the answer are written in it.
- When a reply contains words in another language (e.g. a Chinese word), the model does not think again. Only the reply is fixed by a short request, so the context does not grow. It shows as a note in the step list.
` },
    ] },
    { id: "safety", title: "Safety", icon: "shield", articles: [
      { id: "permissions", title: "Permission modes", summary: "Ask, approve for me, full access.", md: `
| Mode | What it asks about |
|---|---|
| **Ask for approval** | File writes, commands and internet actions |
| **Approve for me** | Only actions outside the project and risky ones |
| **Full access** | Nothing (except destructive commands) |

- The approval card shows the diff first: lines to add in green, to remove in red. Deny and the file is untouched.
- Destructive commands such as \`rm -rf\`, \`format\` or \`os.remove\` always ask, even in full access; disk formatting never runs.
- The model never deletes files it did not create.
- Commands run directly on your computer; the filter is not a sandbox. The approval mode is the real control.
` },
    ] },
    { id: "web", title: "Web and integrations", icon: "globe", articles: [
      { id: "research", title: "How web research works", summary: "Search layers, fusion, archive fallback.", md: `
The model uses **web_search** (a result list), **research** (searches and reads the best sources in parallel) and **fetch_url** (reads one page).

## Search order
| Step | Source | When |
|---|---|---|
| 1 | **APIs with a key**: Google, Yandex, Bing, Brave, Tavily, SearXNG | When a key is set in Settings > Web and media; if they find enough, nothing else is asked |
| 2 | **ddgs library**: Google, Yahoo, Bing, Yandex, Brave backends in parallel | No API, or too few results; free, no key |
| 3 | **Wikipedia and Wikidata** | In every search, as reference sources |
| 4 | **Built-in engines** (DuckDuckGo, Bing pages) | Together with step 2 |
| 5 | **Background browser** (Playwright) | When all of these find too little, it opens the search page in a real browser |

## How results are ranked
- A page that several engines found ranks higher (rank fusion).
- Results that share no keyword with the query are dropped.
- An engine that returns off-topic results or a check page is **rested** for a while, so searches stay fast.
- The same search is cached for 10 minutes.

## Reading pages
- Pages built with JavaScript open in the background browser. It starts once, stays open and closes after 5 idle minutes. Images and fonts are not loaded, so it is fast.
- **Structured data** on the page (JSON-LD) comes first: product names, prices, ratings, addresses, phones, opening hours.
- A page that cannot be read or was removed is taken from its **Wayback Machine archived copy**, with the date.
- Bot checks (CAPTCHAs etc.) are never solved; the model moves to other sources instead of guessing.
- When the model answers a question about current facts or sources (prices, news, weather) from memory, the answer is sent back once and it researches first.

**Test:** Settings > Web and media > Test search shows each engine's state (ok, no results, off-topic, resting).
` },
      { id: "doc-reading", title: "Reading documents, OCR and page numbers", summary: "PDF, Office, OpenDocument, CSV; scanned pages.", md: `
The model reads documents with **read_document** (files on the computer) and **fetch_url** (documents on the web); web research reads the documents it finds as sources too.

| Format | Quote unit |
|---|---|
| PDF | page (p. 3) |
| Word (.docx), OpenDocument text (.odt) | paragraph range |
| Excel (.xlsx), OpenDocument sheet (.ods), CSV | sheet name and row range |
| PowerPoint (.pptx), OpenDocument presentation (.odp) | slide |
| Text, Markdown, HTML, JSON | line range |
| Images (png, jpg, tiff…) | by OCR |

- **Scanned pages** (no text layer) are OCR'd: Windows' built-in OCR on Windows (offline, ~0.1 s per page, keeps Turkish and other diacritics); on Linux/macOS Tesseract when installed, else RapidOCR.
- **Long documents** are not dumped whole: with a question you get the best passages with their page numbers (rare words and numbers weigh more), \`pages="3-7"\` reads those pages, otherwise a page-by-page outline comes back.
- Answers quote the label of the place they used ([p. 5], [slide 2]), so you can check the source easily.
- A web document that is blocked or removed is read from its **dated Wayback copy**, as a document.
- Old binary Office formats (.doc, .xls, .ppt) must be saved as .docx/.xlsx/.pptx or PDF first.
` },
      { id: "search-apis", title: "Setting up search APIs", summary: "Google, Yandex, Bing, Brave, Tavily, SearXNG step by step.", md: `
No key is required; if the free layer is not enough, add one of these. Keys go in **Settings > Web and media** and stay on your computer.

## Brave Search API
1. Sign up at **api-dashboard.search.brave.com** and pick a plan (a free tier exists).
2. Copy the key (\`BSA…\`) from **API Keys** into the **Brave Search API** field.

## Tavily
1. Sign up at **app.tavily.com**; it gives free monthly credits.
2. Enter the \`tvly-…\` key in the **Tavily API** field. It returns summarized results built for AI agents.

## SearXNG (your own search engine)
1. Run it with Docker: \`docker run -d -p 8888:8080 searxng/searxng\`
2. Add \`json\` to \`search.formats\` in \`settings.yml\` and restart it.
3. Enter \`http://127.0.0.1:8888\` in the **SearXNG** field. Unlimited and free; it merges dozens of engines.

## Google Programmable Search
1. Create a search engine at **programmablesearchengine.google.com**, turn on **Search the entire web** and copy the **search engine ID (cx)**.
2. Enable the **Custom Search API** in Google Cloud and create an API key (100 queries a day free).
3. Enter the key in **Google Programmable Search** and the ID in **Google search engine ID (cx)**.

## Yandex Search API
1. Open a folder at **console.yandex.cloud** and enable the **Search API**.
2. Create a service account and an **API key** (role \`search-api.webSearch.user\`).
3. Enter the key in **Yandex Search API** and the folder ID (\`b1g…\`) in **Yandex Cloud folder ID**. Strong for Turkish and Russian results.

## Bing Web Search API
Microsoft stopped selling it in 2025. If you still have a valid Azure key, enter it in **Bing Web Search API**; otherwise ddgs already brings Bing results.
` },
      { id: "places", title: "Maps and place search", summary: "The places tool, OpenStreetMap, Google/Yandex Places, map pages.", md: `
With the **places** tool the model finds venues around a district, address or coordinates: cafes, restaurants, hotels, pharmacies, shops, gyms, competing businesses…

## What it returns
- Name, kind, address, **distance**, phone, website, opening hours.
- With a Google or Yandex key also **rating, review count and price level**.
- With \`map: true\` an **interactive map page** \`maps/…html\`: a list on the left, a marked map on the right. It opens in the in-app browser.

## Providers
| Provider | Key | Notes |
|---|---|---|
| **OpenStreetMap** (Nominatim + Overpass) | None | Always on; falls back to Nominatim when Overpass is busy |
| **Google Places API (New)** | Settings > Web and media > Map services | Enable Places API (New) in Google Cloud |
| **Yandex Places API** | Same place | From developer.tech.yandex.com; rich business data in Türkiye |

## Current location
- For requests like "pharmacies near me" or "a good cafe around here" the model gets your position with **my_location**: the app uses the browser's location service (Wi-Fi/GPS on Windows, metre level; the browser asks for permission once).
- If permission is refused or no position is available, an **approximate** (city-level) location from the internet address is used, and the answer says so.
- The position is remembered for a few minutes and turned into a street address; distances and directions start where you are.

## The map page
- On the left, **detail cards** you can filter and sort by distance, rating or name: number, type icon, rating stars and review count, distance, address, today's opening hours, phone.
- Every card has **Directions** (from your position), **Call**, **Website** and **On map** buttons; clicking a card flies the map to it.
- A "you are here" marker with its accuracy circle, numbered pins, dark mode and a phone layout.

## Example prompts
- *"Find pharmacies near me and show them on a map."*
- *"Find coffee shops within 1 km of Moda, Kadıköy and show them on a map."*
- *"List the 5 pharmacies closest to Taksim Square with their phone numbers."*
- *"Restaurants open around 41.0369,28.9850."*
` },
      { id: "place-skills", title: "Place, comparison and marketing skills", summary: "/place-research, /compare.", md: `
| Skill | What it does |
|---|---|
| **/place-research** | Finds and researches places at a location; compares two or more of them; for a business analyses an area's competitors, gaps and demand (SWOT, strategy, figures to measure) |
| **/compare** | Product or service comparison (table, pros and cons, a clear recommendation) or a product catalog: Excel, Word/PDF, or an HTML page with search and filters |

You don't have to type the skill; the model picks the one that fits. The @researcher agent uses the map tool too.

**Examples**
- */place-research I want to open a specialty coffee shop in Bostancı; analyze competitors and opportunities, report as Word.*
- */place-research Compare two burger places in Kızılay: X and Y.*
- */compare Prepare a price catalog of the 2026 Audi models as Excel.*
` },
      { id: "screenshot", title: "Web screenshots", summary: "Desktop, tablet, phone; PNG/JPEG/PDF.", md: `
- The model takes a page screenshot on its own when it helps; you can also ask with **Web screenshot** in the + menu.
- Desktop, tablet or phone view, full page, one element, dark mode and PNG/JPEG/PDF are supported.
- The image shows as a thumbnail under the step list and opens in the viewer on click.
` },
      { id: "social", title: "Social accounts", summary: "Sign in, post, statistics, compare competitors.", md: `
**Settings > Connections > Social accounts.** Press **Connect** and the site's sign-in page opens in its own browser window on the computer. It closes by itself when you are in and the card says **Connected**; if it stays open, close it yourself.

- **The models know:** they see the connected accounts in their list, like MCP tools. When you sign in, sign out or change the account, running work learns it at once. Cloud, local, Codex, Claude Code, teams, the office and automations get the same information.
- **A model can start the sign-in:** write "look at the videos on my TikTok account"; if it is not connected, the model opens the sign-in window, you sign in and it goes on.
- **What they can do:** post and upload videos on YouTube, TikTok, Instagram, X and LinkedIn; read followers, views and engagement of any public account; compare competitors; search a topic; read your own statistics, comments and messages. On LinkedIn they also search people, companies and jobs.
- **They ask before they post:** you see the text, the file and the account. In full access mode they do not ask; there, only write what you really want.
- **No password is stored.** The session stays only in the app's browser; **Disconnect** removes it there and does not touch your account.
- **A code or a robot check** is yours to complete in that window. While it is open the models do not use the browser.
- **YouTube** opens with a Google account. If Google still refuses, choose your computer's Chrome as the browser in Settings > Web and media and try again.

**Examples**
- *Compare the YouTube channels @one, @two and @three, list their best videos and give me five ideas.*
- *Upload this video to YouTube as unlisted, write the title and description, show me first.*
- *Collect what people discuss most about "AI" on LinkedIn this week.*
` },
      { id: "mcp", title: "MCP servers", summary: "Connecting external tools.", md: `
- **Settings > MCP**: add an MCP server by command (stdio) or HTTP address.
- Its tools are offered in every chat; read-only tools run without asking, the others ask.
- Tokens are kept in the secret store.
- **Ready servers** (16, by category, searchable): DeepWiki, Context7, Microsoft Learn, Cloudflare Docs, Hugging Face, GitHub (token), Sentry / Notion / Linear (sign-in), Git, Playwright, Fetch, Time, Memory, Sequential Thinking, Everything. One click adds one; public ones work at once.
- **Find in registry**: search the official MCP registry, npm and GitHub; a server that needs no key is added with a click, the others open the form.
- **Try**: click a tool's label on a server, fill in its arguments, **Run** shows the result (the same call the model makes). **Use in chat** puts the tool into the message box as a chip.
- **\`#\` in the message box**: like \`/\` skills and \`@\` agents, typing \`#\` lists the running MCP tools; the arguments of the tool you pick open as fields under its chip (click the chip to change them) and the model calls that tool with them. **MCP tool** in the (+) menu opens the same list. Chips in a copied message come back as chips when pasted.
- When needed the agent finds a server with \`mcp_search\` (official registry / npm / GitHub) and connects it with \`mcp_add\` itself; servers that need a sign-in (OAuth) get a Sign in button.
` },
      { id: "browser", title: "Browser agent: acting in a real window", summary: "Opening a site, clicking, filling forms, signing in; testing a project.", md: `
The model can now navigate a **real, visible browser window** like a person: open a page, read what is on it, click, fill forms, press keys, wait, take a screenshot - the same way you would when testing your own site or using a web app.

## Window and sign-ins
- The window opens with a **lasting profile** (\`data/browser-profile\`): sign in once by hand on a site, and the cookies stay in that profile, so **later tasks find you already signed in**.
- The profile is kept only on this computer and never sent anywhere. **Settings > Web and media > The agent's browser** can close the window, make it visible or hidden, and forget every sign-in with one click (deletes the profile).
- It is entirely separate from the model's own reading browser (research, fetch_url): that one always runs hidden and never keeps cookies.

## How it "sees" the page
The model does not guess from a screenshot: it reads the page as an **accessibility tree** - every clickable/typable element's role, name, value and state, each with a short reference (\`[e12]\`). It clicks or types using that reference directly, so a redesigned page does not break it. After every action it reads the page again and checks what really happened.

| Tool | What it does |
|---|---|
| **browser_navigate** | Opens an address (http(s), or a .html file in the working folder) |
| **browser_snapshot** / **browser_find** | Reads the page; finds an element by its text |
| **browser_click** / **browser_type** / **browser_key** / **browser_form** | Clicks, types, presses keys, fills several fields at once |
| **browser_scroll** / **browser_wait** | Scrolls; waits for a text to appear/disappear |
| **browser_inspect** | Console errors, failed requests, cookie names (are you signed in?) |
| **browser_screenshot** | Shows the tab in the chat |
| **browser_tabs** / **browser_batch** | Manages tabs; runs several steps at once |
| **browser_handoff** | Hands the window to you (see below) |

## Safety rules
- **The model never types card or bank details on a real site.** When a payment is needed it calls **browser_handoff**: the window comes to the front, you enter them, and the model continues once you say it is done.
- **Passwords:** in **Full access** mode, on the site your request names (e.g. "sign me up on mysite.com with this e-mail and password"), the model types the password itself and presses the sign-up/sign-in buttons without asking. On other sites and in the other modes it hands the sign-in to you.
- Test credentials are typed only on **localhost / 127.0.0.1** (or a *staging/dev/test* address you explicitly name in your request), from the project's own test data - never on a real site.
- It asks for your OK before clicking an irreversible button - **send, delete, buy, publish, unsubscribe** - except on your own local test environment and, in Full access, on the site you named (payments always stay with you).
- **CAPTCHAs and bot checks are never solved by the model**: it hands the window to you with browser_handoff (a hidden browser opens a visible window by itself). As soon as you solve it this is detected and the model continues without waiting for you to say "done".
- Browser dialogs (confirm()/alert()) are dismissed by default; it says plainly when one needs your confirmation.
- **Pop-ups close by themselves:** on every site, modals in front of the page (newsletter, campaign, gender picker, app ads...) are detected and closed with their close button (×, Close, Not now...) or Escape; cookie banners always get **Reject all**. Windows with a password/card field are left alone. Settings > Browser agent > Close pop-ups.

## Testing a project like a real user
When you say "test this", the model no longer just reads code: it starts the project (if needed), **opens it in the real browser window**, fills forms, clicks through, checks the result, and looks at console errors and failed requests - the way you would test it yourself. The @tester agent follows this flow; a team's testing stage can use these tools too.

## Example prompts
- *"Test the sign-in form at localhost:5173: does a wrong password show an error?"*
- *"Add the product to the cart on example.com and check the price is right."*
- *"Run this project and try every link on the home page in the real browser."*
` },
    ] },
    { id: "create", title: "Create and media", icon: "film", articles: [
      { id: "studio", title: "Video Studio", summary: "Timeline, draggable texts, effects, music, live AI edits.", md: `
**Open it:** (+) > Create > **Video Studio**, or **Studio** on a video card in the chat.

- **Preview:** every text, logo and picture layer is dragged on the picture and resized with the blue dot in its corner.
- **Click anything to open it:** a text, a picture or the picture itself on the preview, or a block on the timeline. Its settings open in the panel on the right (below on a phone) and the playhead jumps into it.
- **Text style:** font, size, colour, box colour and opacity, outline, shadow, alignment, animation. Presets in the **Text ▾** menu: heading, caption, price, quote, social, call to action.
- **Picture / logo:** add a picture from the media bin as a layer; transparent PNGs saved in the Logo maker are there too.
- **Voice-over:** type the text and pick one of 400+ natural voices; the clip is added at the playhead.
- **Music:** original music generated offline in 8 styles (a new variation on every press) or a royalty-free library (Openverse / Jamendo; licence and source go to \`music/CREDITS.txt\`). Music ducks under the voice automatically.
- **Effects:** film grain, VHS, glitch, light leak, letterbox… per scene or for the whole video, previewed live.
- **Animate with AI:** photo scenes become real moving clips when rendering (free Wan 2.2; ~1 min per photo).
- **Chat:** write "put the logo top right, make the subtitle yellow" in the **Chat** tab beside the timeline. The model, its effort and thinking are chosen under the box; scenes, texts and music change on the timeline while the model works.
- **Media box:** right-click a file: preview, mark, delete. The menu **This chat's video projects** opens another project or a new one.
- **Render:** MP4 with ffmpeg; the project saves itself as \`<name>.timeline.json\`, undo/redo (Ctrl+Z / Ctrl+Y) works.
` },
      { id: "ai-video", title: "AI clip: text / image to real video", summary: "generate_video, animate_image, the free video engines.", md: `
- **(+) > Create > AI clip**, or say "make a video clip of …": the model uses the \`generate_video\` tool.
- **Text to video:** the first frame is generated from the description (keyed image services, else free FLUX), then Wan 2.2 adds real motion. **Image to video:** the photo given with \`image=\` is animated.
- A clip is 1.5-5 s; for a longer film several clips are joined with music, voice and titles in the Video Studio.
- **Settings > Web and media > Images and video:** the live state of Wan 2.2 and AnimateLCM-SVD (running / sleeping). Nothing to install or pay.
- **Quota:** without a key the shared free quota is used; a free key in the **Image generation > Hugging Face** card uses your own daily quota.
` },
      { id: "voices", title: "Voice library, text to speech, speech to text", summary: "400+ natural voices, search, listen, MP3 and SRT.", md: `
- **(+) > Text to speech:** type the text, search voices by name, language or country, filter by gender, listen with ▶, set the speed; **Speak** makes an MP3 to download or save to the chat folder.
- **(+) > Speech to text:** pick an audio/video file or record with the microphone; offline faster-whisper writes the transcript and **SRT subtitles** (tiny is fastest, medium most accurate).
- The same voice library is used by the Video Studio's voice-over and the model's \`text_to_speech\` tool.
` },
      { id: "logo", title: "Logo maker", summary: "AI directions, AI symbols, transparent PNG.", md: `
1. (+) > Create > **Logo maker**. Type the brand name, a tagline and the industry / keywords.
2. **3 AI directions:** the model suggests three brand directions (font, colours, layout); click one.
3. **AI symbols:** the image services draw symbols and their background is removed. **Upload your own symbol** removes the background too.
4. Font, weight, layout (symbol left/top, text only, badge), shape, colours, letter spacing, symbol size.
5. **Download PNG (transparent)** or **Save to the chat folder** (\`logos/\`). A saved logo becomes a logo layer in the Video Studio.
` },
      { id: "image-services", title: "Image generation and stock photo services", summary: "Keys, quotas, automatic switching, free backup.", md: `
**Settings > Web and media:**
- **Image generation:** Google Gemini, Cloudflare (FLUX), Hugging Face, Together, OpenAI, Stability. Open a card, save the key, press **Test**; keyed services are tried in order.
- A service out of quota or rate limited is skipped until it resets and the next one is used; when all are off the free **Pollinations (FLUX)** steps in. You can switch that off on its card too; while off it is never used.
- **Stock photos:** Pexels, Pixabay, Unsplash (with keys), then Openverse and Wikimedia Commons. The step line names the provider a photo came from; pages get an author/licence line.
- Errors (rate limit, quota, missing key, blocked) are shown in English and Turkish.
` },
    ] },
    { id: "flows", title: "Automations", icon: "flow", articles: [
      { id: "workflows", title: "Workflow Studio", summary: "Chain tools into drag-and-drop steps that run with one click or on a schedule.", md: `
**Open it:** the **Automations** icon in the left rail.

A workflow is a set of steps that run the app's tools in order (web search, image generation, voice-over, video editing, documents, Google Drive, MCP…). They are the same tools the agents use; a workflow runs them the same way every time, without a chat with a model.

**Step types**
- **Trigger:** how the workflow starts: **by hand**, **every day at a time** (with weekdays), **every N minutes**, or a **cron expression** (\`0 9 * * 1-5\` = weekdays at 09:00).
- **AI prompt:** sends a prompt to a model (automatic or the one you pick). With **JSON answer** on, later steps read fields as \`{{step.json.field}}\`.
- **Tool:** any registered tool; its arguments come as a form built from the tool's schema.
- **Condition:** compares a value (contains, equals, matches a pattern, greater than…); the green dot is the **yes** branch, the red dot the **no** branch.
- **Wait:** waits a number of seconds before the next step.
- **Notification:** a message on every open app window and on the channels switched on in Settings > Notifications (computer notification, push, Discord, Telegram, SMS).

**Canvas**
- Drag a step to move it; drag from its bottom dot onto another step to connect them. Click a connection and press **Delete** to remove it.
- The mouse wheel zooms, dragging empty space pans, **Fit to screen** shows everything.
- On a phone the canvas becomes a step list; tap a step to open its settings in a sheet.

**Values (templates)**
- \`{{step}}\` or \`{{step.output}}\`: the text that step produced. \`{{step.files}}\`: the files it wrote, \`{{step.file}}\`: the first one.
- \`{{trigger.date}}\`, \`{{trigger.time}}\`, \`{{now}}\`: when the run started; \`{{workflow.name}}\`: the workflow's name.
- The **Insert a value** chips under a field insert at the cursor. In JSON texts (a video timeline, MCP arguments) inserted values are escaped for you.

**Running**
- **Run** starts the workflow now; steps turn blue (running), green (done), red (failed) or grey (skipped) live.
- Every step has **Retries** (0-5) and a **Time limit**. A switched-off step is passed through.
- **Run history** shows the last 40 runs step by step, with outputs and file links.
- Files are saved in the workflow's own folder (**Workflow settings > Files folder**).
` },
      { id: "workflow-schedule", title: "Scheduled runs and permissions", summary: "On/off, missed runs, sleep, steps that need approval.", md: `
- A timed workflow runs by itself only while it is switched **On** and the app is running. The list shows the next run time.
- **Catch up missed runs:** if the app was closed at the scheduled time, the workflow runs once when it opens; otherwise that run is skipped.
- **Keep the computer awake** (Settings > Notifications): while a timed workflow is on or a run is going on, the computer does not go to sleep (Windows, Linux, macOS); the screen may still turn off. Choices: *Off*, *While an automation runs*, *While one is scheduled*.
- **Notification channels** (Settings > Notifications): the computer's own notifications (Windows 10/11, Linux, macOS), **push** notifications that arrive also with no app tab open (this computer and phones paired in remote mode), **Discord**, **Telegram** and **SMS** (Netgsm, İleti Merkezi, Verimor, Mutlucell, Twilio, Vonage, Plivo, MessageBird, Infobip, Sinch, Telnyx, ClickSend). Each channel has a **Test** button; a Notify step can also pick its own among the ones that are on. Nothing is sent to a channel that is off.
- **Permissions** are the same modes as the chat: **Ask for approval**, **Approve for me**, **Full access**. With *Ask for approval*, each step that needs it waits for you above the editor and as a notification.
- Templates and workflows made from a sentence start **switched off**: check their steps, then switch them on.
` },
      { id: "workflow-templates", title: "Templates and workflows from a sentence", summary: "Daily news video, uptime check, weekly report; a new workflow from one sentence.", md: `
**Templates** (Automations > Templates):
- **Daily news video:** every day at 09:00 it searches the news, a model writes a script, it makes three images and a voice-over, edits the video and notifies you.
- **Uptime check:** opens an address every 30 minutes and notifies you when it sees an error.
- **Weekly report:** on Mondays at 09:00 it researches a topic, writes a Word report and uploads it to Google Drive.
- **Competitor watch:** every Monday it reads the figures of the accounts you name and writes a short report.
- **Daily post:** drafts one post a day; it is published when you approve it.

The **From a sentence** button: write a sentence such as *"Every weekday at 08:30 search the dollar rate, and notify me if it is above 40"*; the model turns it into steps; if the check of tool arguments, \`{{step.json.field}}\` values and step order finds a problem it fixes it up to twice, then lays the workflow out on the canvas. When a value comes out empty during a run, the step stops and says which value did not come from which step. Check the steps before switching it on.
` },
      { id: "office", title: "Virtual office", summary: "Build your team, give it work, watch and run it in a 3D office.", md: `
**Open it:** the **Office** icon below **Automations** in the left bar. It has three pages: **Office**, **Board** and **Team**.

## Office
Every person is a real agent. The name tag shows the role and what the person does right now; press a person for all steps: each one shows what it thought, did and got. The talk, the task and the report are there too. People at the desks work, a raised hand waits for your approval, and work, finished parts and faults that go back fly from desk to desk as paper planes; questions and short words show in speech bubbles.

The **Team chat** on the right has everything in writing: who said what to whom, the meeting, the decision, the files handed over and the result. The filters **Talk** and **Files and results** help with long jobs. Press a name to open that person's work flow; what a thinking model thinks runs along there as it is written. Whoever tests gives a faulty part back to its maker; this shows in red in the chat, the repair in green.

## Giving work
Write what you want in the box at the bottom.
- **Kind of job:** choose one such as Website, Mobile app, Bug fix or Research, and the right team is put together. Without it the manager picks from the whole team. For that job you can add or remove people and change roles.
- **When:** now, by itself at the date and time you choose, when you start it, or again and again. Without a date the job is saved with the current date and time.
- **Ready social media tasks:** the **New task** window of the board has eight of them: content plan, competitor report, account review, publish a video, post, comments, LinkedIn, weekly statistics. Fill in the parts in square brackets; the team and the time are set.
- **Ask something:** with **This task** chosen, write to the manager, one person or everybody. The answer comes at once and the work goes on. If you asked for a change, it joins the work; your message says so. You can also ask a member for something of its own, a bit of research for example; it does that beside its part. After the end, **Go on with the task** continues in the same chat with the same team. Tell the manager to ask the team, and you get a summary of the answers. A short answer uses a little of the model's quota.
- **Approve and stop:** the question shows in the chat. A person has **Stop this member**, the job's title has a red square.

## What the manager does
When you give a job, the team goes to the meeting room; there the manager splits the work and hands it out by role, then everybody returns to their desk. It looks at the report and the files of every part that ends; the chat says **Checked**. What is missing goes back to its maker, and the next person starts after that. Whoever makes no step for more than four minutes is asked why. To change something somebody has finished, just write to the manager; the part opens again for that person. When it helps, the manager calls the team into a **meeting**: everyone gives a view, they answer each other in the next round, and the manager decides. The decision goes into the team's memory. While they work, members ask each other questions and wait for the answer.

## Board
The board is a calendar with a **Month** and a **Week** view. Every job stands on the day it was done, jobs to come on the day they are planned for, repeated ones on every day they fall on. Press a day and its jobs open beside it; press a job for what was asked, who did it, how long it took, the files and the result. The coloured buttons filter by state, the faces by person.

Double-click today or a later day to add a job to it. Past days only show what was done; a past day without work cannot be chosen. A job that has not started can be dragged to another day. One job runs at a time and the others wait their turn; with **Start now** they run side by side. A job whose time comes starts while the app is open; if the app was closed then, the job says so and waits for you.

**Regular follow-up of a job:** a new task and every open job have four switches, and they work for that job only. **On duty** returns to it every 2 hours and finishes what is missing next, **Morning meeting** plans the day, **Evening summary** says what is done and what is left, **Weekly report** makes a document on Friday. They come switched off. The **Planned** button lists every plan with the job it belongs to. Plans also show in Automations, where the step **Give the team a task** can be joined to other steps. They run while the app is open, and every run uses your model quota.

## Team
- **People:** name, face, role, model and a note for that person. The manager is fixed; the name, face and model can be changed. The manager's model is the main chat's model.
- **Roles and duties:** you write what each role does and add new ones. The manager hands out the work by them.
- **Kinds of jobs:** which roles a job needs.
- **Saved teams:** build named teams from your people (**New team**). Choose one when you give work in the office, or in a chat under **(+) > Multi-agent > My office team**. Deleting a team does not delete its people.
- **Deleting:** the delete button on a person's card asks first; the role, notes and voice go, the finished work stays.
- **The team's memory:** decisions, lessons and your notes. The team starts every job knowing them. They are grouped **By task** or **By kind** and can be searched. The team's project is chosen here too, from a list you can search.

## Who may be a member
Every active cloud model, Codex, Claude Code and Antigravity. A local model of your computer can be the manager, but not a member.

## Checked by picture
Before the work ends every page is photographed at computer, tablet and phone size, every app screen on the running emulator. A model that sees writes down the faults and the list goes to the maker. The maker repairs them, the reviewer looks again, the manager repairs what is left. This needs a model with its **Vision** icon on; you choose which one looks in **Settings > Models > Helper models**.

## Voices
Choose a voice for every member and the manager on the person's card. The **View and sound** button at the top right turns speech and the short sounds on or off and sets how loud they are.

## On a slow computer
Choose **Low** with the **Picture quality** button at the top, or switch **Movement and walking** off; the list view uses no 3D. The work goes on when the office is closed.

## Long tasks
**Settings > Security**: how many minutes an approval waits, and **Continue interrupted tasks by itself** (off by default). Finished parts are not repeated.
` },
    ] },
    { id: "voice", title: "Voice", icon: "mic", articles: [
      { id: "emotion", title: "Emotional voice-over and cloud voices", summary: "Mood, inline cues, ElevenLabs library, cloning, balance.", md: `
## One emotion system
Every reading (spoken replies, text to speech, the Video Studio voice-over, the \`text_to_speech\` tool, the clone studio, previews) uses the same three settings:
- **Mood:** Neutral, Happy, Excited, Calm, Sad, Angry, Surprised, Whisper, Curious, Mysterious, Sarcastic, Fearful, Tender, Serious. The default is set in **Settings > Voices > Default voice**; every window can change it.
- **Intensity:** the emotion slider, 0 calm … 1 vivid.
- **Inline cues:** put \`[laughs]\`, \`[sighs]\`, \`[whispers]\`, \`[sad]\`, \`[excited]\`… in front of a sentence (the buttons under the text box add them). A cue is never read aloud and never shows in subtitles.

## How each model acts it out
| Kind | Engines | What happens |
|---|---|---|
| Audio tags | ElevenLabs **v3 / v4** | Cues are performed (laughs, sighs, whispers); the mood adds its tag in front |
| Direction | **Gemini TTS**, OpenAI **gpt-4o-mini-tts** | Mood and cues become a speaking direction ("speak sadly, softly and slower") |
| SSML style | **Azure Speech** | express-as style (voices that have it) + pitch/rate |
| Pack style | Local packs: **Seda, Ahenk, Kızagan, Trendyol, Ahenk Cep, Fish S2, Pocket** | The mood maps to the pack's own style; a leading cue is that sentence's mood |
| Intensity | **Chatterbox** | Exaggeration follows the mood |
| Shaped afterwards | Piper, Kokoro, Google, Microsoft online, other packs | The mood is put on the finished voice with pitch, pace and tone; whisper, sigh and pause cues work too |

A green badge next to the chosen voice means it really acts the emotion; a grey one means pace/pitch only.

## Effects and voice characters
- The **Effect** list in the voice panel and on an audio clip: telephone, walkie-talkie, megaphone, robot, monster, child, cave, stadium… 26 characters and their strength.
- The **Sound effects** button in the Video Studio: 54 ready sounds, search in free recordings, and new sounds with ElevenLabs. Models use the same sounds through the \`sound_effect\` tool.
- 19 video templates under **Ready parts > AI IQ**: fill in the form and press **Create project**.

## ElevenLabs, fully integrated
- **Models:** every text-to-speech model your account can use (v4, v4 Turbo, v3, v3 Conversational, Multilingual v2, Flash/Turbo v2.5…) is listed live; new models appear without an update.
- **Voice library:** ElevenLabs' community library inside the app: search, language, accent, use case (conversational, narration, characters, social media, educational, advertisement, entertainment), gender, age, plan and sort (trending, newest, most users, most characters). ▶ listen, **Add** to your account, ★ make it the default.
- **In my account:** listen, make default, take a voice out of the account (frees a slot). A voice added from the library is marked *from the library*, your own clone *my clone*.
- **Settings:** model, stability, similarity, style, speaker boost, force language and audio quality are in the ElevenLabs part of the **Cloud voices** tab. When the default voice is an ElevenLabs one, its model and the credit left also show under it. A setting left on automatic follows the emotion strength.
- **Switched off**, the service shows in no list and spends no credits; the voice you chose comes back when you switch it on again.
- **Cloning:** a recording cleaned in the clone studio, or a saved own voice, becomes an Instant Voice Clone with **Send to ElevenLabs** (needs a paid plan and a free voice slot; optional ElevenLabs noise removal).

## Credit left / balance
**Settings > Voices > Cloud voices tab > Credit left**: ElevenLabs reports the real balance (characters left, reset date, voice slots, cloning allowed). OpenAI, Google, Gemini and Azure publish no balance through a key: this app's own spend this month (characters, requests) and the estimated remainder of the Google/Azure free tier are shown, with a link to the service's billing page.

> Tip: without the **user_read** permission on the key ElevenLabs cannot report the balance; create the key again with it.
` },
      { id: "speech", title: "Spoken replies and voice commands", summary: "Reading aloud, voices, commands.", md: `
## Spoken replies
Press the speaker under an answer, or turn on automatic reading in **Settings > General > Spoken replies**. The voice is the default one of **Settings > Voices**. Emoji and symbols are not read.

## Voice commands
The **wave** icon in the message box:

| Say | What happens |
|---|---|
| send | Sends the message |
| stop | Stops the task |
| approve / deny | Answers a waiting approval |
| new chat, read, quiet | Does that |
` },
    ] },
    { id: "help", title: "Troubleshooting", icon: "help", articles: [
      { id: "errors", title: "Error messages", summary: "What API errors mean and what to do.", md: `
| Error | Meaning | What to do |
|---|---|---|
| Invalid key (401) | The key is wrong or revoked | Renew it in Settings > Providers |
| Credit / quota used up (402) | No balance or daily free quota left | Top up, or turn on multi-model |
| Rate limit (429) | Per-minute request/token limit | The app waits and retries |
| Model not found (404) | The model was removed or renamed | Pick another model |
| Overloaded (503) | The provider is busy | The app retries |
| Paid plan required | The model is not on the free plan | Pick another model |
| Terms (403) | Terms of use not accepted | Test > Read & accept terms |
` },
      { id: "faq", title: "FAQ", summary: "Quick fixes.", md: `
**The model list is empty.** Is the provider enabled and the key saved? Check Settings > Providers > Test.

**The UI looks outdated.** Press Ctrl+F5 once after an update.

**The model did the work itself instead of forming a team.** Is multi-model on, with another tool-capable model in the pool? Say "team" or "several agents" in your prompt.

**It says "Asked another model" but there is no task board.** That is a consultation (ask_model); for real teamwork see *Agent team*.

**A local model is very slow.** If your graphics card is not supported the model runs on the CPU; pick a smaller model or a cloud model.
` },
    ] },
  ],
};

export const GUIDE = { tr, en };
export const guideFor = (lang) => GUIDE[lang] || GUIDE.en;
