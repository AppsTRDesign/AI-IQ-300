# Sürüm notları

[English](CHANGELOG.md) · **Türkçe** · [README](README.tr.md)

AI IQ 300'ün her sürümünün getirdikleri, en yenisi üstte. Projenin tam durumu [PROJECT_STATE.tr.md](docs/PROJECT_STATE.tr.md) dosyasında.

## v1.8.4 ile gelenler (daha açık MCP araç metinleri)

- **Birbirine benzeyen araçlar ayrıldı:** diğer yapay zekâ programları artık 11 aracın her birinde onu ne zaman seçeceğini ve kalan işler için hangi komşu aracın olduğunu okur: web araması, araştırma ve sayfa okuma; bilgisayarın özeti, donanımı ve telefon araçları; tek model, birkaç model, ekip, kodlama ajanı ve model listesi.
- **Başka bir şey değişmez:** 71 araç aynı adlar, parametreler ve izinlerle önceki gibi çalışır. Uygulamanın kendi modelleri kendi metinlerini kullanır.

## v1.8.3 ile gelenler (güvenlik düzeltmeleri)

Başkalarının çalıştırdığı MCP sunucularını ekliyorsanız ya da başkasından gelen proje ve dosyaları açıyorsanız güncelleyin.

- **MCP sunucusunda oturum açma (kritik):** kötü niyetli bir sunucu "Oturum aç" düğmesine, uygulamanın yetkisiyle kod çalıştıran bir adresle karşılık verebiliyordu. Artık yalnız http ve https sayfaları açılır.
- **MCP sunucuları uygulamayı kendi bilgisayarınıza yönlendiremez:** internetteki bir sunucu, bağlanırken ya da oturum açarken uygulamaya bu bilgisayardaki adresleri çağırtabiliyordu. Bu, yönlendirmeden sonra da reddedilir. Ağ adresiyle (192.168…) eklenip girişini `localhost` diye bildiren sunucu da reddedilir: onu `localhost` olarak ekleyin.
- **Başka bilgisayarların ağ yolları** çalışma klasörünün dışındaysa açılmadan önce reddedilir; kodlama ajanına giden mesajda resim olarak yazılsa da.
- **İndirilen bir video projesi** yazı rengi üzerinden klasörünün dışına dosya yazabiliyordu; renkler artık denetlenir.
- **Yedi metin kalıbı** özel hazırlanmış bir metinde uygulamayı donduruyordu; artık milisaniyeler içinde yanıt verir.
- **Küçükler:** yolunda kesme işareti olan yazı tipi videoyu bozmaz; güvenlik becerisi büyük harfli `<SCRIPT>` etiketini de görür.
- **MCP araçları daha açık anlatılır:** her biri ne zaman kullanılacağını ve ne döndüğünü söyler; silebilen araçlar bunu belirtir.

## v1.8.2 ile gelenler (video stüdyosu önizlemesi)

- **Hazır parçalar Video Stüdyosu önizlemesinde oynar:** katmandaki videolar, yani 19 şablonun başlıkları, fiyat etiketleri ve altyazıları ilk karede duruyordu; yazılar render almadan görünmüyordu. Artık zaman çizelgesiyle birlikte oynar, onunla durur, çizelgeyi kaydırınca yerini bulur; kendi süresi bitince de bitmiş videodaki gibi kaybolur.
- **Otomasyonun Çalıştır düğmesinin telefonda adı var:** yalnız simge duruyordu, ekran okuyucu bir şey söyleyemiyordu.
- **Hakkında sayfası** MCP araçlarının doğru sayısını gösterir (71).

## v1.8.1 ile gelenler (baştan sona sosyal medya)

- **Her model hesaplarınızı bilir:** giriş yaptığınız YouTube, TikTok, Instagram, X ve LinkedIn hesapları, MCP araçları gibi hesap adıyla her modelin listesinde durur. Giriş yapın, çıkın ya da hesap değiştirin, çalışan iş de o anda öğrenir. Bulut ve yerel modeller, Codex, Claude Code, ekipler, ofis, otomasyonlar ve bağlanan MCP programları için aynıdır.
- **Girişi model başlatır:** iş, bağlı olmayan bir hesap istiyorsa sitenin giriş penceresini açar; siz girersiniz, o devam eder.
- **Yeni araç `social`:** onayınızla gönderi paylaşır ve video yükler; takipçi, izlenme, beğeni ve paylaşım sıklığını okur, rakipleri tek tabloda karşılaştırır, konu arar, kendi istatistik, yorum ve mesajlarınızı okur. LinkedIn'de kişi, şirket ve iş ilanı da arar. Tablolar CSV ya da JSON olarak kaydedilir.
- **Ofiste hazır görevler:** içerik planı, rakip raporu, hesap incelemesi, video yayınlama, gönderi yazma, yorum yanıtlama, LinkedIn, haftalık istatistik; ekip ve zaman hazır gelir.
- **İki yeni otomasyon:** haftalık rakip takibi ve onayınızı bekleyen günlük gönderi taslağı.
- **Hakkında sayfası** dar pencerede geliştirici yazısını artık sıkıştırmaz.

## v1.8.0 ile gelenler (çalışan kodlama ajanına mesaj)

- **Claude Code ve Codex çalışırken onlara yazın:** mesajınız, resimleriyle birlikte, ellerindeki adım bitince aynı işin içinde okunur. Resimli mesaj eskiden iş bitene kadar bekliyordu, "Hemen oku" da işi 20 saniye sonra kesiyordu; bu ikisinde artık hiçbir şey kesilmez.
- **Cevap mesajınızın altında durur:** model önce cevap verir, sonra işe devam eder. Cevap orada kalır; eskiden sonraki düşünce onun yerini alıyordu.
- **Sohbette canlı düşünceler:** kodlama ajanının düşündükleri ofisteki gibi sohbette de akar. Kutu eskiden ilk cümlede kalıyordu.
- **Doğru sayılar:** Claude Code'un hızı artık saniyede binlerce tokene fırlamaz; MCP aracı `ask_models` toplamında kodlama ajanlarının girdisi ve çıktısı ayrı görünür.
- **Kendi resimleriniz:** iş sürerken gönderdiğiniz resimler artık işin ürettiği dosyalar arasında listelenmez.

## v1.7.9 ile gelenler (sosyal hesaplar gerçek tarayıcı penceresinde)

- **Sosyal hesaplar gerçek tarayıcı penceresinde açılır:** robot kontrolü ve iki aşamalı kod, uygulamanın içindeki sayfa görüntüsünde takılıyordu. Giriş sayfası artık uygulamanın tarayıcısında normal bir pencerede açılır; giriş tamamlanınca kendiliğinden kapanır. Pencere gösterilemeyen yerde sayfa yine uygulamanın içinde açılır.
- **Kendi Chrome'unuz ya da Edge** de tarayıcı olabilir (Ayarlar > Web ve medya); o pencereyi siz kapatırsınız.
- **WORKFLOW ve README şeması** bugünkü sürüme göre yeniden çizildi.

## v1.7.8 ile gelenler (güçlü araçlı beceriler, video şablonları ve sesler, Android Studio ve Xcode, kurulum düzeltmeleri)

### Beceriler ve roller

- **27 becerinin ve 10 rolün tamamı yeniden yazıldı, kendi 101 aracını getiriyor:** hepsi tek komutla (`python skills/kit.py`) çalışır. Tek model, takım, ofis, Codex / Claude Code / Antigravity, bulut ve yerel modeller ve bağlanan MCP programları aynı araçları alır.
- **web-design:** 22 hazır site (fırın, lokanta, mağaza, çiçekçi, klinik, otel, emlakçı, hukuk bürosu, yazılım, düğün ...), 6 yönetim paneli, 9 görünüm ve 21 tekil parça (pencere, yükleme, tarih aralığı, kaydırma ...); erişim, form ve hız denetimleriyle.
- **Yeni: app-design** (dokunularak gezilen uygulama ekranları) ve **sound**. seo, security, code-review, docs, git, marketing ve ötekiler öğüt yerine gerçek denetleyici ve üreticiler taşıyor.
- **Başkalarının beceri paketleri kurulumdan kalktı:** öğrenmeye değer olanlar bu uygulama için baştan yazıldı; kaynaklar [SKILLS.tr.md](docs/SKILLS.tr.md) dosyasında.
- **Daha hafif liste:** model her beceri için tek kısa satır görür, kendisi seçer, tam metni ve araç listesini o zaman alır; beceriler birlikte çalıştıklarının adını verir.

### Video, ses ve resim

- **19 video şablonu** (dikey ve yatay): uygulama tanıtımı, ürün lansmanı, indirim, gezi, haber, müşteri yorumu, önce / sonra, ilk 5 listesi, rakamlar, nasıl yapılır, mesajlaşma hikâyesi, YouTube açılışı ve kapanışı, çöp adam hikâyesi. Kısa bir formu doldurun, stüdyo düzenleyebileceğiniz bir proje oluşturur.
- **HyperFrames, Remotion ve OpenMontage** kuruluysa video stüdyosunun içinde çalışır.
- **54 ses efekti** bilgisayarınızda üretilir; ücretsiz kayıtlarda arama (yapımcının adı saklanır) ve anahtarınızla ElevenLabs ses efektleri.
- **26 ses karakteri** (telefon, robot, canavar, stadyum ...) ve kendisi oynayamayan sesler için **13 duygu**. `[sighs]`, `[whispers]` gibi işaretler artık Piper, Kokoro ve öteki yerel seslerde de çalışır.
- **Yerel resim modelleri:** Ayarlar > Web ve medya > Görsel ve video, kurulu modelleri gösterir, Hugging Face'te uygun olanları arar, kurar, kaldırır; resim, süre ve ayrıntılarla dener.

- **Video Stüdyosu'nun içinde sohbet:** zaman çizelgesinin yanında; model, çaba ve düşünme ana sohbetteki gibi seçilir. Modelin değiştirdiği her şey, çalışırken zaman çizelgesinde görünür.
- **Medya kutusunda** sağ tık menüsü var: önizle, birkaçını işaretle, sil (dosyanın nerede kullanıldığını söyler). Bir sohbette birden çok video projesi olabilir.
- **HyperFrames efektlerinin** önizleme resmi doğru; tek başına bir şey göstermeyen yapı parçaları bunu yazar.
- **Yanıtın altındaki birden çok ses tek listede:** her ses için ayrı büyük oynatıcı yerine çal, ileri sar, indir, sesi değiştir; birden çok video yan yana durur.
- **Pollinations kapatılabilir;** kapalıyken oraya hiçbir şey gitmez.
- **Yerinde sayan video yeniden başlatılır:** ffmpeg 150 saniye ilerlemezse kapatılıp bir kez daha çalıştırılır. Birden çok video içeren HyperFrames filmleri artık eksik kare hatasıyla durmaz.

### Ekipler ve bağlantılar

- **Birden çok ofis ekibi:** kişilerinizden adlı ekipler kurun, her sohbette ve her ofis işinde birini seçin. Kişi ve ekip silinebilir; silinen kişi geri gelmez.
- **Sosyal hesaplar (Ayarlar > Bağlantılar):** Instagram, TikTok, YouTube, LinkedIn ve X'e uygulamanın tarayıcısında, sitenin kendi sayfasında giriş yaparsınız. Modeller bağlı hesapları bilir, paylaşmadan önce sorar. Parola saklanmaz. Google, uygulama içindeki tarayıcıda girişi reddedebilir.
- **MCP sunucuları:** kişiye araç eklerken kurulu olanların adı ve açıklaması görünür.

### Telefonlar

- **Android Studio ile birlikte çalışır:** SDK'sı, JDK'sı, Gradle'ı, Flutter'ı ve sanal telefonları devralınır, Ayarlar > Modüller bulduğu sürümü yazar, proje Studio'da açılır.
- **Xcode ile iPhone uygulamaları (Mac'te):** simülatör, derleme, test, kurma, açma ve ekran görüntüsü aynı araçtan. Gerçek bir Mac'te henüz denenmedi.

### Kodlama ajanları

- **Codex, Claude Code ve Antigravity görsel ve yedek model olabilir;** kartlarında oturum açılan hesap ve plan yazar.
- **Senkron et'e basınca kota** yeniden okunur.
- **Canlı yazarlar:** Codex ve Claude Code'un düşünmesi, adımları ve yanıtı geldikçe görünür; sohbette, takımda ve ofiste.
- **Codex'in kendi uygulaması oturumu tutuyorsa iş durmaz:** konuşmanın bir kopyasında sürer.
- **Durdurduğunuz iş modelin notunu düşürmez** (Model performansı sayfası).

### Kurulum ve modüller

- **PHPStan ilk kurulumda kuruluyor:** PHP adımı, kullandığı Python ortamından önce çalışıyordu. Eksik kalmışsa kurulumu yeniden çalıştırmak da artık onu kuruyor.
- **.NET SDK ve yerel resim motorunun adı ve açıklaması** kurulum sihirbazında 8 dilde görünüyor (`m.dotnet`, `m.imagegen` yazıyordu). .NET, Geliştirici ve Hepsi seçimlerine girdi.
- **Ayarlar > Modüller** PHPStan, .NET SDK ve stable-diffusion.cpp güncellemelerini de gösterip kuruyor.
- **SearXNG** eski bir kapsayıcının üzerine kurulunca her aramayı 403 ile geri çeviriyordu; ayar dosyası kendiliğinden onarılıyor.
- **Fetch, ElevenLabs ve öteki `uvx` MCP sunucuları** uygulama kurulum programının içinden açılınca da başlıyor (`os error 448`).
- **Seda TTS** yeniden kuruluyor (`tokenizers` 1.0 ile çalışmıyordu).
- **Kurulum ilerlemesi tek hesaptan:** genel yüzde, adım çubuğu, inen miktar ve kalan süre birlikte ilerler. SD-Turbo inerken adım %100, genel %77 göstermez. Kısa hız düşüşleri kalan süreyi büyütmez; hız kalıcı düşerse süre bir kez düzeltilir.
- **Android parçaları ayrı ayrı görünür:** SDK, JDK, Gradle, Kotlin, cmdline-tools, emülatör ve sanal telefon (AVD) kendi satırında bulunur ve işaretlenir; birbirine bağlı olanlar birlikte seçilir ve kaldırılır. Bilgisayarda önceden var olanın yolu yazar, uygulama onu silmez.
- **cmdline-tools her sürüm klasöründe bulunur** (yalnız `latest` aranıyordu). Yeni değişkenler: `AIQ_CMDLINE_TOOLS`, `AIQ_AVD_HOME`.
- **Gereksiz Gradle inmez:** SDK'daki `android-37` yüzünden otomatik güncelleme Gradle 9.6.0'ı indiriyor ve sizin 8.13'ünüzün yerine geçiriyordu. Artık yalnız yeni projelerin kullandığı ya da sizin açtığınız seviyeninki iner; Gradle klasörünüz varsa oraya, yoksa `data/mobile/gradle` içine kurulur.
- **Modeller bütün Android seviyelerini görür:** `paths.json` kurulu her Gradle'ı ve SDK'daki her seviyeyi (35, 36, 37) hedef SDK'sı, derleme araçları ve Gradle'ıyla yazar. Android 35 için denenmiş bir sürüm seti eklendi.
- **Windows kaldırıcısı artık bırakmaz:** `backend`, `setup_kit`, önbellek klasörleri ve kurduğu beceri paketleri silinir, uygulamanın açık bıraktığı programlar kapatılır. Sizin eklediğiniz dosyalar kalır; sohbet ve ayarlar yalnız "evet" derseniz silinir.

## v1.7.7 ile gelenler (iş sürerken ulaşan mesajlar, kendi tasarımı olan belgeler, sesli konuşma)

v1.7.6 ayrıca yayımlanmadı: bu sürüm, alttaki bölümle birlikte ikisini de getirir. Denetimin 809–1442 arası bulgularından üçü kaldı; biri emülatör, ikisi oturumu açık bir ElevenLabs hesabı istiyor. 1.060 test geçiyor. Fabrikalar ve ofis gerçek modellerle denendi; mesajlardaki ve durdurmadaki son değişiklikler, Claude Code programının yerine geçen bir deneme programıyla uçtan uca sınandı.

### Mesajlar ve durdurma

- **Mesaj müdüre iş sürerken ulaşır:** müdür Claude Code olsa da. Sıradaki adımında gelir; Codex ve Antigravity'de uygulamanın bir aracını kullandıkları anda.
- **"Hemen oku" artık ekibi kesmez:** üyeler çalışırken müdür yanlarında yanıtlar, istediğiniz iş ekibin sonucuyla birlikte sürer. Ekip yokken tur yalnız 20 saniye içinde adım gelmezse kesilir ve iş kaldığı yerden sürer.
- **Yanıtlanan mesaj sıradan kalkar,** sohbette de ofiste de.
- **Durdurulan iş durur:** durdurulan görevin üyeleri artık çalışıyor görünmez, eski sohbetlerde de.
- **İş ortasında kapanırsa:** Codex, Claude Code ya da Antigravity çalışırken uygulama kapanırsa oturumları saklanır, "devam et" aynı yerden sürer.

### Bilgisayarda zaten olan Android araçları

- **Android Studio kendiliğinden bulunur, hangi sürücüde olursa olsun:** uygulama ve kurulum sihirbazı Studio'nun kendi ayarlarını okur; SDK'sını, sanal cihazlarını, JDK, Gradle, Flutter, Kotlin derleyicisi ve Maestro'yu bulur. Var olan kullanılır, yalnız eksik olan kurulur.
- **Doğru Java:** yeni Android Studio sürümleri Java 25 ile gelir, Gradle 8.13 onunla çalışmaz. JDK 21 ya da 17 öne alınır, ikisi de yoksa JDK 21 kurulur.
- **AIQ_ değişkenleri kendini onarır:** artık var olmayan yol ilk açılışta yenisiyle değişir, sizin yazdığınız geçerli yol kalır.

### Ekipler, ofis ve fabrikalar

- **Müdür dağıtır, dener ve onarır:** fabrikada yalnız kısa bir plan yazar, ortak dosyalar üyelerindir. Gerçek bir koşuda ekip üç dakika yerine 57 saniyede başladı. Sonda müdür sonucu bilgisayar ve telefon boyunda dener, bulduğunu kendisi düzeltir; parçalar artık gidip gelmez.
- **Kimse rapor beklemez:** bekleyen üye, ihtiyaç duyduğu dosya oluşur oluşmaz başlar.
- **Yoğun ya da susan sağlayıcı** ekibi bekletmez: üye başka modelle sürer, kartında yazar. Uzun düşünen kodlama ajanı artık kesilmez.
- **Jetonlar ayrı ayrı:** her kartta önbellek, yeni ve çıktı jetonları görünür.
- **Aynı anda tek iş:** ofiste planlanan işler süren işi bekler; yeniden açılışta ve planın kotası dolduğunda da.
- **Ofis kartları yenilendi:** baş üstü kartlar, kişinin sayfası, müdürün dosya planı ve sonuçlar.

### Belgeler

- **Kendi tasarımı:** Word, PDF ve PowerPoint markanın renklerini ve kapaksız düzeni alır; davetiye artık rapora benzemez. Hizalama, kutular, iç içe tablolar ve SVG çizimler Word'e yazıldığı gibi gelir.
- **İstediğiniz uzunlukta:** kaç sayfa istediğinizi söyleyin; modele kaç sayfa olduğu bildirilir, yalnız eksik kısmı ekler.
- **Metni yazılırken görürsünüz,** model de yaptığı slaytlara bakabilir.

### Konuşma, video ve hazır araçlar

- **Sesli konuşma:** mesaj kutusundaki kulaklık düğmesi. Konuşun; yanıt sesli okunur, sonra uygulama yeniden dinler.
- **Video programları:** HyperFrames, Remotion ve OpenMontage, Ayarlar > Modüller'den eksiksiz kurulur ve tek bir rehberle uygulamanın kendi video düzenleyicisiyle birlikte çalışır.
- **Hazır araçlar:** beceriler ve roller denenmiş küçük programlarla gelir: sayfa iskeleti, simge, yazı tipi, sayfa ve proje denetimi. Bütün modeller, ekipler ve kodlama ajanları kullanır.

### Düzenleyici, tarayıcı ve MCP

- **Solda düzenleyici ya da tarayıcı, sağda sohbet:** açık dosya mesaj kutusunda çip olarak durur; komut çıktısı, son sohbetler ve yer imleri sohbetin içinde.
- **Gömülü tarayıcı:** sitelere giriş yapılabiliyor; bilgisayar, tablet ve telefon boyu var, Jinja şablonları sayfa olarak açılıyor.
- **MCP sunucusu ekleme:** pencere, adresin ne istediğini (oturum, anahtar, OAuth istemcisi) kendisi bulur. Arama sonuçları sıralanıp süzülebilir.
- **Arama kutuları:** bulut API listesinde ve MCP sunucularınızda.
- **Antigravity girişi:** Google doğrulama isteyince sayfa tek düğmeyle açılır.
- **Görev kayıtları** kart oldu: dosyalar, nedeniyle hatalar ve kalan işler.

### Denetimler

- **Yalnız kesin hatalar söylenir:** yazım hatası, olmayan dosya, ölçülen taşma ve kontrast, 404 ve betik hatası. Görünüm hakkındaki görüşler kendiliğinden başlamaz; model isteyince `look_over` ile bakar.
- **Hata, onu yapan adımda:** PHP, Python, JavaScript, TypeScript, Java ve Kotlin'e C# ve Dart katıldı. Olmayan sütun, hiç yüklenmeyen dosya ve silinmiş işlevi çağıran satır hemen bulunur.
- **Giriş gerektiren sayfalar da açılır,** formlar bir kopyada gönderilir.
- **Yaklaşık 30 ret ve yanlış öğüt kalktı:** doğru komut, arama, düzenleme ve Git adımı artık geri çevrilmiyor, başarısız sayılmıyor.
- **Daha hızlı:** ekran görüntüsü bir saniyenin altında, dosya araması sohbeti durdurmuyor, kod yalnız değişince yeniden okunuyor.
- **Güvenlik:** modelin düşüncesindeki bir bağlantı uygulamanın penceresinde kod çalıştırabiliyordu; kapatıldı. axios paketi güncellendi.

## v1.7.6 ile gelenler (sanal ofis, görüntüyle denetlenen sayfalar, unutmayan modeller)

Denetimin 460–808 arası bulguları kapandı. Gerçek modellerle denendi: son ekip üç sayfalık siteyi 710 saniyede, hatalı araç çağrısı olmadan yaptı.

### Sanal ofis

- **Ofis sayfası:** çalışan ekip, Otomasyonlar'ın altındaki 3B ofiste iş başında. Her kişi gerçek bir ajandır; işler, biten parçalar ve geri verilen hatalar masadan masaya kâğıt uçakla gider (rengi ne taşıdığını söyler), ekranlar gerçek adımları gösterir.
- **Kendi ekibiniz:** adı, yüzü, rolü, modeli ve notu olan kişiler. Rollerin görev tanımını siz yazarsınız; işin türünü seçince uygun ekip kurulur.
- **Açılış toplantısı:** iş verilince ekip toplantı odasına geçer. Müdür işi orada planlayıp dağıtır, sonra herkes masasına döner. Toplantı işi bekletmez.
- **Açılış toplantısı canlandı:** müdür masada, ekranda ve tahtada anlatır; ekip söz alır, not tutar, başını sallar.
- **Toplantı ve danışma:** müdür ekibi toplantı odasına çağırır, üyeler birbirine yanıt verir, karar ekibin hafızasına yazılır. Üyeler çalışırken birbirine sorar ve yanıtı bekler.
- **Takvim:** pano gerçek bir takvim (ay ve hafta). Güne basınca o günün işleri, yapanları, süreleri, dosyaları ve sonuçları açılır. Yeni işe tarih ve saat verin, zamanı gelince kendisi başlar; seçmezseniz o an kaydedilir. Geçmişe iş yazılamaz.
- **Düzenli takip işe bağlı:** Mesai, sabah toplantısı, akşam özeti ve haftalık rapor yalnız seçtiğiniz iş için çalışır (kapalı gelir). Otomasyonlarda "Ekibe görev ver" adımı vardır.
- **Kişi kartındaki değişiklik o an geçerli:** ad, model, düşünme seviyesi, rol ve not süren işte de işler, bütün ekip öğrenir, ses yeni adı okur.
- **Yeni ekip sohbeti:** konuşmalar, toplantılar, teslim edilen dosyalar ve sonuçlar tek, okunaklı akışta; izlemek için gerçek bir işin kaydı da var.
- **Anında cevap:** müdüre, bir üyeye ya da herkese yazın; işini bırakmadan saniyeler içinde yanıtlar. Değişiklik isteği sıradaki adıma eklenir ve mesajınızın altında yazar. Üyeden ayrı bir iş (araştırma gibi) isterseniz kendi parçasının yanında yapar.
- **İş bittikten sonra da:** "İşe devam et" aynı ekiple ve aynı sohbette sürer; uygulama yeniden açılmış olsa bile önceki konuşma durur.
- **Her adım açık:** kişiye basınca bütün adımları gelir; her adım açılır: ne düşündü, ne yaptı, ne çıktı. İş bittikten sonra da durur.
- **Müdür işi denetler:** biten her parçanın raporuna ve dosyalarına bakar, bulduğunu sohbete yazar. Eksik varsa sahibine geri verir, sıradaki kişi ondan sonra başlar. Takılana ne olduğunu sorar. Yapılacaklar listesi parçalar bittikçe işaretlenir.
- **Hata sahibine döner:** test eden kişi başkasının işini kendisi düzeltmez. Raporuyla geri verir, işi yapan düzeltir, test eden yeniden bakar. Üç turdan sonra karar müdürün.
- **Herkes herkese sorar:** üyeler birbirine ve müdüre, müdür de çalışan ekibe sorar; cevap saniyeler içinde gelir, iş durmaz. "Ekibe sor" derseniz müdür sorar ve size özetler.
- **Raporların tamamı:** ekip raporları uzun olunca sonu kesilmez; müdür de siz de bütününü görürsünüz. Rapor penceresi baştan tasarlandı: yazan kişi, düzgün tablolar, dosyalar ve kopyalama düğmesi.
- **Canlı düşünce:** düşünen bir modelin düşüncesi yazıldıkça kişinin iş akışında ve görev panosunda akar.
- **Ana sohbetin görünümü:** ofiste yazılar, düşünceler ve adımlar Markdown, formül ve renkli kod bloklarıyla görünür.
- **Müdürün modeli:** Ekip sayfasından seçilir; ana sohbetin modeliyle aynıdır, biri değişince öteki de değişir.
- **Ekip hafızası işe göre gruplu:** solda işler, sağda seçilen işin kararları ve öğrendikleri; isterseniz türe göre, içinde arama var. Ekibin projesi de aranabilen bir listeden seçilir.
- **Yeni görev panosu kartı:** takım mesajları okunaklı bir sohbet, üyeler adımlarına ve raporlarına açılır.
- **Ekibi oradan yönetin:** yeni iş, ekip, tek üyeye mesaj, onay, bir üyeyi ya da hepsini durdurma. Bütün pencereler ve telefon aynı anda yenilenir.
- **Üyeler:** etkin her bulut modeli, kodlama ajanı ve kodlama ajanının tek bir modeli (örneğin Claude Haiku) seçilebilir. Seçtiğiniz model kullanılamıyorsa yerine hangisinin çalıştığı yazar. Bu bilgisayardaki model yalnız yönetir.
- **Kısa iş adları:** adsız verilen işe ekip kısa ve anlaşılır bir ad koyar.
- **Ofisteki işler:** son işler üstte durur, tamamı sohbet başlığından açılır, telefonda da. Eskiler "Geçmiş" penceresinde aranır, istediğiniz ofise geri getirilir.
- **Ofiste sesler:** iş başlayınca, toplantıda, kâğıt uçaklarda, parça teslim edilince, soru ve onayda, iş bitince kısa sesler. Kapatılabilir, düzeyi ayarlanır.
- **Ofiste sesler:** her kişiye ve müdüre ses seçin. Açarsanız iş başlarken, teslim edilirken ve bitince kısa bir cümle söylerler.
- **Ofis kamerası:** birine odaklandıktan sonra "Bütün ofisi göster" ile eski görünüme dönülür. Biten her parça müdüre uçakla gider.
- **Tek ad, tek yüz:** ekip üyesi sohbette ve ofiste aynı görünür. Yüzler ve gövdeler yenilendi; işi olmayanlar kitap okur, sohbet eder, kahve içer ya da yürür.
- **Yeni ofis:** yeni kişiler ve hareketler, her ekranda ortalı; kişi kartı modelin neler yapabildiğini ve yalnız onda olan düşünme seviyelerini gösterir.
- **Hafif:** yalnız bir şey değişince çizer, sayfa kapalıyken hiç çizmez. Liste görünümü, koyu tema, sekiz dil.

### Görüntüyle denetim

- **Her sayfa ve ekran görüntüyle denetlenir:** iş bitmeden her sayfa masaüstü, tablet ve telefonda, uygulamanın her ekranı emülatörde açılıp görüntülenir; gören bir model kusurları düzeltmesiyle bildirir. Tek model, çoklu ajan, ekip, ofis, fabrikalar ve kodlama ajanlarında çalışır; MCP'de aracı `look_over`.
- **Bulunan her kusur yapana ulaşır:** görüntü denetiminin listesi kısaltılmadan, sizin dilinizde sayfayı yapana gider. Tarayıcı PHP hatasını bütün cümlesiyle gösterir; boş form gönderimi ve uyuşmayan stil adları da denetlenir.
- **Resimler denetlenir:** gören bir model, üretilen her resme ve alınan her ekran görüntüsüne kendiliğinden bakar; neyin yanlış olduğunu ve nasıl düzeleceğini söyler. Sohbette, ekipte, kodlama ajanlarında, yerel ve bulut modellerde.
- **Resimler:** göremeyen model, gören bir modelden tam açıklama alır; sohbette, iş ortasında ve ekran görüntülerinde.

### Kod ve hata denetimi

- **Yazılan her dosya, her dilde denetlenir:** PHP, Java, Kotlin, JavaScript, TypeScript ve Python; Codex ya da Claude Code'un yazdıkları da. Yerleştirilen 31 hatanın 31'i bulunuyor (önce 14), üç büyük açık kaynak projede yanlış alarm yok.
- **İş bitmeden site açılıp denetlenir:** uygulama, projenin bir kopyasında her bağlantıyı gerçek tarayıcıda açar ve her hatayı dosya, satır ve koduyla modele verir: 200 dönen sayfanın arkasındaki sunucu hatası, betik hatası, eksik resim, stilsiz sayfa.
- **Formlar da denenir:** iş bitmeden uygulama sitedeki her formu bir kopyada bir kez gönderir, her hatayı satırıyla modele verir.
- **Kendi kendine dolan veritabanı bulunur:** sayfa her açıldığında aynı satırlar yeniden ekleniyorsa modele hangi tabloların büyüdüğü söylenir. Hazırlanıp çalıştırılmayan PHP sorgusu satırıyla bildirilir.
- **Hata yeriyle gelir:** başarısız her komut, derleme ve sayfada hatalı satır ve kodu birlikte gelir; bütün dillerde, Gradle ve PowerShell'de de.
- **Sunucu ve cihaz her an bilinir:** model hangi sunucunun ve emülatörün açık olduğunu görür. Uygulamanın kapattığı sunucu gerekince kendiliğinden açılır. Açılırken çöken Android uygulaması sebebi ve satırıyla bildirilir.

### Modeller, hafıza ve hız

- **Uzun projede unutmak yok:** model yazdığı her dosyayı, penceresi gerçekten dolana kadar bütün olarak görür; aynı sohbette model değişse bile. Sohbet, ekip, ofis, kodlama ajanları ve yerel modeller için geçerli.
- **Düşünme seviyesi her yerde:** müdüre, her üyeye ve otomasyonun yapay zekâ adımına ayrı seçilir; istenirse kapatılır. Sohbetteki seçim o modelin çalıştığı her yerde geçerlidir: ekip, otomasyon, MCP, kodlama ajanları.
- **Daha kısa düşünme:** siz seviye seçmediyseniz Nemotron modelleri orta, GLM 5.3 yüksek seviyede çalışır (önceden ikisi de en yükseğindeydi). Nemotron aynı dosyayı yarı sürede, GLM altıda bir sürede yazdı.
- **Kararı her yerde modelin ailesi verir:** adı ne olursa olsun çağrı biçimi modelin kendi şablonundan okunur; sohbet, takım, ofis ve MCP aynı kaynağı kullanır.
- **Bu bilgisayardaki modeller daha hızlı:** her çekirdeği iki iş parçacığı çalıştıran işlemcilerde artık hepsi kullanılır (6 çekirdekli i5'te gpt-oss 20B ile ölçüm: okuma 52'den 65'e, yazma 15,8'den 18,1 token/sn'ye). Düşünmesi kapatılamayan model sohbet boyunca tek seviyede kalır, istemi baştan okunmaz.
- **gpt-oss bu bilgisayarda kendi biçiminde çalışır:** uygulama bu biçimi kendisi yazar ve okur. Dosyalar yazılırken görünür, tek tuhaf karakter yüzünden çağrı kaybolmaz, eski dosyalar yarısından az yer tutar.
- **Yerel modeller önceki işin dosyalarını hatırlar:** yeniden açmadan yanıtlar.
- **Bir modelin belleği geri gelmeden ikincisi yüklenmez:** sıradaki, bellek boşalana kadar bekler.
- **Herkes bilgisayarı tanır:** ekip ve ofis üyelerine de sistem, kabuk ve kurulu programlar söylenir.
- **Ofis dışındaki ekipler:** işaretlediğiniz modeller gerçekten iş alır, herkesin dayandığı bölüm önce çalışır, müdürün çağrısındaki küçük bir yazım hatası ekibi düşürmez. On sayfalık site 930 yerine 315 saniyede bitti.
- **Beceriler ekibe ulaşır:** müdür beceriyi parçayla birlikte seçer, adımları üyeye hemen gider.
- **Ekip resim, ses ve video üretir:** üyeler bu araçları kendileri açar.
- **Güncel aramalar:** modelin eğitiminden kalan yıllar ve ürün adları aramayı yönlendirmez, her sonuçta tarih yazar.
- **Tarayıcı işlemleri tek seferde:** model önce plan yapar; sayfayı açmak, formu doldurmak ve göndermek tek adımdır.
- **Tarayıcı boşuna beklemez:** sayfada hiçbir şey yüklenmiyor ve değişmiyorsa bir yazıyı bekleme 15 yerine 5 saniyede biter. Toplu adım aynı sayfayı modele iki kez göndermez.
- **Uzun işler:** görev sürerken uyku yok, onay daha uzun bekler (2 saat, ayarlanır), yeniden başlatmayla kesilen iş kendiliğinden sürebilir (kapalı gelir).

### Beceriler, video ve Android

- **Beceri paketleri:** başkalarının yazdığı sekiz koleksiyon, kurulum yöneticisinden ve Ayarlar > Modüller'den eklenir, güncellenir, kaldırılır: Modern Web Guidance, Strix, Marketing Skills, AIQ Claude SEO, GEO SEO, Context7 Becerisi, AIQ Claude-Mem ve AIQ Claude Code Setup. Sohbette, takımda, kodlama ajanlarında ve MCP üzerinden bütün modeller kullanır; yalnız gereken bölüm okunur.
- **Video programları:** HyperFrames, Remotion ve OpenMontage birer modül; ffmpeg onlarla birlikte gelir. Video becerisi işe uygun yolu seçer.
- **Kendi becerilerimiz yenilendi:** aynı işi yapanlar birleşti (31'den 22'ye, ajanlar 12'den 10'a); eski adlar çalışmaya devam eder. Web sitesi, yönetim paneli, üyelik sayfaları ve uygulama için tasarım becerisi baştan yazıldı.
- **Önce test, en son cevap:** sayfalar, ekranlar ve tasarım kapanış metninden önce denetlenir ve onarılır.
- **Fabrika listesi kendiliğinden ilerler:** işi gerçekten ortada olan aşama tiklenir: yazılan dosyalar, geçen testler, oluşan uygulama dosyası, cihazda açılan uygulama, geçen akış. Önceden sona kadar 1/8'de kalıyordu.
- **Android araçları bulunur:** kurulu SDK, JDK, Gradle ve Flutter her komutun yolundadır ve kendi adları vardır (`AIQ_ANDROID_HOME`, `AIQ_JAVA_HOME` ve diğerleri). Flutter'ın NDK'sı Flutter modülüyle gelir, ilk derleme artık onu beklemez.
- **Dosya planı:** iş bölünürken lider her dosyanın sahibini, ötekilere ne verdiğini ve neyi kullandığını baştan yazar. Uygulama eksikleri sayar, kimse başkasının dosyasını yazamaz, ortak dosyayı bekleyen olmaz: herkes aynı anda başlar. Tek model ve MCP programları da aynı planı kullanır.
- **Lider ekip çalışırken de iş başında:** biten parçayı hemen denetler, hatayı o dosyayı yapana geri verir. İstekte adı geçen hesap ve parola, iş bitti denmeden denenir.
- **Mesajlar yanıtsız kalmaz:** üyeler ve lider işini bırakmadan saniyeler içinde yanıt verir; her mesajın altında gönderildi, okundu ya da cevaplandı yazar.
- **Girişin arkasındaki sayfalar da denetlenir:** uygulama sitenin kopyasında giriş yapar, profil ve panel gibi sayfaları da açıp görüntüler.
- **Bir model birkaç parça yapabilir:** lider parça sayısını işe göre seçer, model sayısına göre değil.
- **Liderin kuralı:** hata yapana bir kez geri gider; kalanı lider düzeltir. Yeni istek yeniden dağıtılır.

### Uygulama

- **Düzgün sayaçlar:** saniyeler atlamaz, hız rozeti kaybolmaz; ondalıklar dilinize göre yazılır.
- **Sohbette linkler ve resimler:** link site simgesi ve kısa adla, yapıştırılan resim küçük görsel olarak görünür; sağ tıkla kopyalanır ya da kaydedilir.
- **Sohbetler ve projeler iki sekmede,** uzun listeler her yerde sayfa sayfa gelir.
- **Ayarlar yeniden tasarlandı:** her sayfada tek, düzenli sütun; model performansı, bağlam, çoklu model ve bağlantılar yenilendi.
- **Hakkında sayfası yenilendi:** ne yaptığı, bu sürümle gelenler ve bağlantılar, uygulamanın sekiz dilinde.
- **SQLite penceresi:** tablo ve sütun eklenir, adı değiştirilir, silinir; telefonda yeni görünüm.
- **Sekiz dilde anlaşılır hata:** 55 hata kodunun çevirisi yoktu. Seçili ve üzerine gelinen satırlar artık birbirine değmiyor.
- **Silinen her yerden silinir:** sohbet listesinden, ofisten, takvimden ya da otomasyondan kaldırılan iş hepsinden aynı anda gider.
- **Ücretsiz fotoğraf ve resim:** fotoğraf araması anahtarsız yeniden çalışır; ücretsiz servisin resimleri hata vermek yerine sırayla yapılır.
- **Android derlemesi:** Expo 58 projeleri normal klasörlerde derlenir (C++ dosyalarının yolu Windows'un açamayacağı kadar uzundu); uzun derleme çıktısını sürerken gösterir.

### Düzeltmeler

- **Düzeltme:** uygulama ekip çalışırken kapanınca biten parçalar yeniden yapılıyordu. Artık yalnız kalanlar çalışır.
- **Düzeltme:** bazı bulut modellerinin ekip arkadaşına yazdığı mesajlar "boş mesaj" diye kayboluyordu. Artık ulaşıyor.
- **Düzeltme:** "düşünme kapalı" ve bazı seviyeler Z.ai, Kimi, DeepSeek, Mistral, xAI, Groq ve OpenAI'a hiç gitmiyordu; Gemini 3 ile Claude Opus/Sonnet 5.6'ya da kabul etmedikleri bir istek gidiyordu. Artık her sağlayıcıya kendi alanı gider, modelde olmayan seviye en yakınına çevrilir.
- **Düzeltme:** hiçbir model toplantıya kimin katılacağını ya da işin zamanını seçemiyordu; çağrı reddediliyordu. Artık çalışıyor.
- **Düzeltme:** mesajdaki PHP değişkenleri formül gibi görünüyordu; tek satırlık komuttaki yazım hatası da biten işi "Tamamlanmadı" diye başlatıyordu.
- **Model performansı:** uygulamanın kendi hataları modelin karnesine yazılmaz.

## v1.7.5 ile gelenler (gerçekten çalışan anahtarlar, geniş ayarlar, düşünceleri gösteren canlı kart)

- **Modüller doğruyu söyler:** Ayarlar > Modüller neyin gerçekten çalıştığını gösterir. Docker, SearXNG ve yerel model programlarının anahtarları artık programın kendisini açar ve kapatır; otomatik güncelleme ayrı bir seçimdir.
- **İzlenebilen güncellemeler:** programın indirmesi yüzdeyi, hızı ve kalan süreyi gösterir, iptal edilebilir ve kaldığı yerden sürer. Windows iznine Hayır derseniz dosya kalır, yeniden indirilmez.
- **Ollama ve LM Studio gerekince açılır:** uygulamayla değil, modellerinden birine giden ilk mesajla başlarlar. Kapalı Ollama'nın modelleri yine listelenir.
- **Ayarlar bütün ekranı kullanır:** geniş ekranda iki sütun ve daha büyük yazı; sekiz dilde ve telefonda denetlendi.
- **Canlı kart yeniden sohbetin içinde:** MCP ile bağlanan programlarda açılır ve çalışan her modelin ne düşündüğünü gösterir. Anahtarlar gizlenir, düşünceler kaydedilmez. "Küçük pencerede izle" bu programların içindeki tarayıcılardan da çalışır.
- **Formüller:** matrisler ve denklem takımları sohbette görünür, KaTeX güvenlik düzeltmesiyle güncellendi.
- **Hiçbir şey kaybolmaz:** düzenleyici dosyanın kendi kodlamasını korur ve kaydedilmemiş sekmeyi sormadan kapatmaz. Bozulan ayar dosyası boşuyla değiştirilmez, yedeği alınır. Mesaj yüklenmekte olan dosyayı bekler, kabul edilmeyen mesaj kutuya geri döner.
- **Durdur gerçekten durdurur:** iş akışı adımlarını, video kodlayıcıyı ve Codex, Claude Code ile Antigravity turlarını. Yarıda kesilen Codex turu artık başarısız sayılır.
- **Takım:** bir üyedeki beklenmeyen hata artık bütün takımı bitirmez, başarısız parça nedenini söyler. Yedek model yarım kalmış yanıtın içine yazmaz.
- **Araçlar:** aynı anda okunan iki PDF uygulamayı kapatmaz, yeni Excel dosyaları formüllerini gösterir, tarayıcı özeti sepetteki "0" gibi tek karakterleri de gösterir.
- **Telefon, klavye ve Arapça:** gizli düğmeler dokunmatik ekranda görünür, sohbetlere klavyeyle ulaşılır, Kopyala yerel ağda da çalışır, formüller ve kod Arapçada doğru yönde durur.
- **Masaüstü olmayan Linux:** kurulum, tarayıcının gerek duyduğu sistem kitaplıklarına bakar. Eksikse uygulama adını ve çalıştırılacak komutu yazar.

## v1.7.4 ile gelenler (takım daha az bekler, resim görevi durdurmaz)

- **Takım daha az bekler:** üye parçasını bitti olarak işaretlediği anda onu bekleyen parçalar başlar, raporu kimseyi durdurmaz. Görev listesi kimin beklediğini, çalıştığını, bitirdiğini ve başaramadığını gösterir.
- **Codex, Claude Code ve Antigravity takıma yazar:** havuz modelleri gibi takım mesajı gönderebilir ve ortak görev listesini kullanabilirler. Hiç yazmayan üyenin sonucu mesaj olarak eklenir.
- **Model performansının kendi sayfası var** (Ayarlar > Model performansı): üstte kimin hangi işte iyi olduğu, altında her modelin notları, hızı, güvenilirliği, tokeni ve son işleri. Sohbet, takım ve danışma ayrı görünür.
- **Notları her model bilir:** yerel, bulut ve abonelik modelleri notları havuzun yanında görür, MCP ile bağlanan programlar da. Yeni MCP aracı: `model_performance` (artık 66 araç).
- **Kotalar:** her sağlayıcı kendi kutusunda, sınırları ve modelleri kutunun altında.
- **MCP'deki canlı kart** her üyenin iş türünü, tokenini, kimi beklediğini, takım mesajlarını ve ortak görevleri gösterir. Hiç başlamamış parça artık hata gibi görünmez. Kodlama ajanlarının adımları sizin dilinizde yazılır.
- **Yardımcı modeller kendiliğinden çalışır:** görsel modeli seçilmediyse resim göremeyen bulut modeline havuzdaki gören model yardım eder. Yedek seçilmediyse havuz devreye girer. Yerel modelin resimleri yine yalnız sizin seçtiğiniz görsel modele gider.
- **Resim artık görevi durdurmaz:** görsel servis çalışmıyorsa ya da model resim kabul etmiyorsa resmi uygulama kendisi okur, görev sürer. Ekran görüntülerindeki küçük yazıları ve sayıları artık satır satır okur.

## v1.7.3 ile gelenler (öğrenen ve ölçülen ajan takımları)

- **İş türüne göre not:** her model ve kodlama ajanı; kod, test, denetim, araştırma, analiz, yazı ve benzeri işler için 0–100 arası not alır. Not, bilgisayarınızdaki son 30 işten çıkar. Parça en iyi notu alan modele gider, az denenmiş modeller de ara sıra iş alır. Ayarlar > Modeller > Model performansı.
- **Sonradan bozuk çıkan iş az sayılır:** görevin denetimleri geçerse üyenin işi tam sayılır. Lider dosyayı düzeltmek zorunda kaldıysa az sayılır.
- **Ajan deneyimi:** ajanlar proje başına kısa dersler tutar, benzer işi yapan sonraki ajan ilgili olanları alır. Eskiyen dersler çıkarılır. Ortam > Bellek > Ajan deneyimi bölümünde okuyup silebilirsiniz.
- **İlgisiz işi beklemek yok:** bir parça, bütün aşama değil, gerek duyduğu parçalar bitince başlar. Beklediği parça başarısız olursa başlamaz ve nedenini yazar.
- **Üyeler birbirinin dosyasını görür:** bir üye dosya yazınca ötekiler içindeki fonksiyon adlarını hemen alır, parçalar birbirine uyar.
- **Üye olarak Codex, Claude Code ve Antigravity** artık ekip planını, proje kurallarını, rolünü ve dersleri alır. Claude Code testlerini kendisi çalıştırabilir; komutlar uygulamanın onay kurallarından geçer.
- **Çoklu ajan penceresi:** her üyenin yanında notu var, "Önerilen ekip" her iş türünün en iyisini seçer. Görev panosu iş türünü, tokeni, süreyi, neyi beklediğini ve üyenin o an ne yaptığını gösterir.
- **Bitmeyen düşünme yok:** yalnız düşünen üye işe yönlendirilir, olmazsa parçası başka modele geçer. Önceden bütün ekibi bekletebiliyordu.
- **Lider olarak yerel model:** onayınızla, seçtiğiniz bulut modellerine ve kodlama ajanlarına parça verebiliyor. Yerel modellerin kendisi havuza girmez, çünkü ikisi birden çoğu bilgisayarın belleğine sığmaz.
- **Yeni:** `@reviewer` ajanı biten işi denetler ve hiçbir şeyi değiştirmez; `teamwork` becerisi liderin işi bölmesine yardım eder. Öteki ajanlar ve beceriler bugünkü uygulamaya göre denetlendi.
- **Kötü hazırlanmış metin:** 13 yer daha çok uzun boşluk ya da satır dizilerinde yavaşlamıyor.

## v1.7.2 ile gelenler (güvenlik düzeltmeleri: lütfen güncelleyin)

Bunları GitHub'daki ilk kod taraması (CodeQL ve Dependabot) ile uygulamanın kendi adreslerinin incelenmesi ortaya çıkardı. Kullanıldıklarına dair bildiğimiz bir durum yok.

- **Yeni sekmede açılan dosyalar:** sohbet klasöründeki bir HTML ya da SVG dosyası, örneğin internetten inen biri, uygulamanın kendi adresinde açılınca uygulamaya komut verebiliyordu. Artık uygulamadan yalıtılmış gösteriliyor. Resimler ve önizleme eskisi gibi görünüyor.
- **Yabancı siteler:** uygulama yalnızca bu bilgisayarın kendi adlarına (127.0.0.1, localhost) ve izin verdiğiniz adreslere yanıt veriyor. Önceden, adını bilgisayarınıza yönlendiren bir site uygulamanın verisini okuyabiliyor, başka bir sitenin sayfası arka planda istek gönderebiliyordu.
- **Kötü hazırlanmış metin:** özel hazırlanmış bir README, depo adresi, model yanıtı ya da bellek dosyası uygulamayı dondurabiliyordu. Aynı metinler artık birkaç milisaniye sürüyor.
- **Arayüz paketleri:** bilinen sorunları olan, kullanılmayan altı paket kaldırıldı; `sharp` ve `dompurify` güncel.
- **GitHub'da:** bundan sonra her değişiklik taranıyor, test iş akışının yalnızca okuma yetkisi var.

## v1.7.1 ile gelenler (silinen sohbet hemen gider, indirme adları artık değişmez)

- **Sohbet ya da proje silme:** klasörü hemen gider. Uygulamanın kendi JavaScript, TypeScript ve Python kod denetimi klasörde çalışmayı sürdürüyor ve Windows'ta onu beş dakikaya kadar kilitliyordu; artık sohbetle birlikte kapanıyor (gerçek bir görevde önce 40 saniye sonra da duruyordu, şimdi 1,0 saniyede gitti).
- **Boş uyarı kalktı:** yalnızca boş bir klasör kaldığında "0 dosya silinemedi" uyarısı çıkmıyor; uygulama sessizce yeniden deniyor. Başka bir programın gerçekten açık tuttuğu dosya yine doğru sayıyla bildiriliyor.
- **İndirmeler:** sürüm dosyalarının adında sürüm numarası yok, paylaşılan bağlantı sonraki sürümden sonra da çalışıyor.
- **Tek MCP komutu:** `python backend/mcp_start.py`, AI IQ 300'ü penceresi olmadan, kendine ait bir veri klasörüyle stdio üzerinden MCP sunucusu olarak başlatır; konteynerler ve [Glama](https://glama.ai/mcp/servers/AppsTRDesign/AI-IQ-300) gibi dizinler için.
- **Belgeler:** gerçek bir görevi en başta gösteren yeni README; README, sürüm notları ve lisans dışındaki bütün belgeler artık `docs/` klasöründe.

## v1.7.0 ile gelenler (görev sürerken mesaj, yeni otomasyonlar, çok daha az RAM)

- **Görev sürerken mesaj:** mesajlar yazı kutusunun üstündeki kuyrukta bekler; orada düzenleyebilir, silebilir ya da "Hemen oku"ya basabilirsiniz. Mesaj, modelin onu gerçekten okuduğu yerde bir adım olur ve artık yanıtın son dosyasından sonra değil, iki dosya arasında okunur. Görevi durdurduğunuzda okunmamış mesaj kutuya döner.
- **Biten dosyalar kesintide kaybolmaz:** yanıt kesilince (kopan bağlantı, "Hemen oku", çıktı sınırı) sonuna kadar yazılmış dosyalar kaydedilir, yalnızca yarım kalan sürdürülür. Önceden bitenler kaybolabiliyordu.
- **Adımlar:** başlıklara artık kod girmiyor, boş adımların oku yok, 60 adımı geçen liste her yeni adımda baştan çizilmiyor.
- **Açılışta çok daha az RAM:** yerel program olan MCP sunucuları ilk kullanımda başlar, boş kalınca kapanır; Docker Desktop ilk yerel aramayla açılır. Altı sunucu açılışta 34 programla 1.085 MB tutuyordu, artık hiçbiri çalışmıyor. Anahtarı Ayarlar > Genel > Performans'ta.
- **Otomasyonlar yeniden tasarlandı:** tek "Yeni" penceresi, üç sekme (Adımlar, Çalıştırmalar, Ayarlar) ve önce sonucu gösteren geçmiş. Yeni: birkaç soruyla araştırma, Google adımları (Drive'a yükle, e-posta gönder, tabloya satır ekle), bildirime dosya ekleme, birkaç kurallı ya da modele sorulan koşul, "bir kez" ve "her ay" zamanlaması, belirli saate kadar bekleme, tek adımı deneme, yarıda kalan çalıştırmayı kaldığı yerden sürdürme.
- **Otomasyon düzeltmeleri:** inen dosyalar adını korur, bildirim kendi çalıştırmasını açar, başlayamayan çalıştırma ötekileri durdurmadan geçmişe yazılır, 1.250,50 gibi sayılar doğru okunur, bekleme 10 dakikadan uzun olabilir.
- **Gezginde göster:** her dosya menüsü dosyanın klasörünü Gezgin'de, Finder'da ya da Linux dosya yöneticisinde açar.
- **Daha hızlı kod denetimi:** değişiklik başına Java 1,27'den 0,66 saniyeye, PHP 6,9'dan 2,3–3,1 saniyeye, Kotlin 7,1'den yaklaşık 1,0 saniyeye indi.
- **Yerel modeller:** düşünme sınırı pencerede kalan yere göre belirlenir, eski adımlar toplu kısaltılır; böylece daha az metin yeniden okunur (taklit modelle uzun bir görevde %19 daha az).
- **Bağlam ve defter:** halka yeni bağlam boyutuna hemen uyar, sayaç yalnızca bir şey kısaltılınca düşer, defter süren görevi "çalışıyor" gösterir.

## v1.6.0 ile gelenler (kalıcı bellek, istediğiniz makinede komutlar, daha hızlı modeller)

- **Bellek yeniden kuruldu:** projesiz her sohbetin kendi belleği, her projenin de bütün sohbetlerinin paylaştığı bir belleği var. Notlar `.md` dosyalarıdır; listeleri her görevin başında okunur. Kararlar nedenleriyle birlikte, görev bitince yapılan küçük bir çağrıyla saklanır.
- **Sağlayıcı yavaşken hiçbir şey kaybolmaz:** hiçbir bellek modeline sorulamayan konuşma sonra yeniden denenir.
- **İçe aktarma:** Claude Code, Codex, Gemini CLI, Cursor ve diğer ajanların `.md` hafıza ve kural dosyaları, önizlemeyle; anahtarlar gizlenir.
- **Yalnızca düzenle, kaydet, sil:** notu bütün sohbetlere taşıyan seçenekler kaldırıldı.
- **Komutların çalıştığı yer:** bu bilgisayar, WSL, SSH ile bağlanılan bir makine, GitHub Codespaces ya da Dev Tunnel; sohbet ekranından seçilir. Şifreyle girilen sunucuya şifre bir kez yazılır ve saklanmaz; codespace oluşturma, durdurma ve Dev Tunnel girişi aynı pencerelerdedir; bağlanınca oradaki dosyalar görünür ve orada yeni klasör açılabilir. Dev Tunnel'da öbür bilgisayarda giriş gerekmez: uygulama 24 saat geçerli tek bir satır verir. Uzak Windows makine de PowerShell ile çalışır. Dosyalar eşit tutulur, sunucular `localhost` adresinde açılır. Bütün modeller, ekip üyeleri, kodlama ajanları ve MCP programları yeri bilir.
- **Küçük pencereler:** eski adımlar kısaltılınca uygulama, hâlâ görünen dosyaların okunduğunu da unutuyor ve sonraki yazmayı reddediyordu. Artık yalnızca gerçekten görünmez olan dosya okunmamış sayılır.
- **Kararı kelime listesi değil model veriyor:** mesajda belli bir kelime geçince araç açan ya da kural ekleyen yaklaşık 60 kalıp kaldırıldı. Model hangi araç gruplarının olduğunu görüyor ve gerekeni kendisi açıyor; sizin seçtikleriniz (`/beceri`, `@ajan`, `#MCP`, + menüsü) yine hemen geçerli. "Devam" yazmak sıradan bir mesaj: yarım kalan işin kaydı zaten her istekle gidiyor.
- **Her model kendi biçiminde:** araç çağrısının biçimi, düşünme anahtarı ve düzeyleri ile örnekleme modelin kendi sohbet şablonundan geliyor: yerel modelde kendi dosyasından, açık bulut modelinde yayımcının Hugging Face'teki herkese açık deposundan (yalnızca herkese açık ad gidiyor). GLM 5.2 ve 5.3, Nemotron, Qwen 3.5–3.8, DeepSeek V4.1, MiniMax M3, Kimi K2.5 ve K3 ile MiMo düzeltildi, eksik aileler eklendi, sunucunun reddettiği ayar bir daha gönderilmiyor. DeepSeek V4.1 düşünme kapalıyken artık gerçekten düşünmüyor.
- **Daha az jeton:** değişmeyen bağlam yeniden gönderilmiyor; yerel bir GLM sohbetinin dördüncü mesajı 4.213'ten 2.531 jetona indi. Test çıktısı model için kısaltılıyor (bir koşuda 4.273'ten 579 karaktere), siz hepsini görmeyi sürdürüyorsunuz. İsteğin başı aynı kalıyor, böylece sağlayıcı ön belleği tutuyor: uzun bir EVREN görevinde girdinin %94'ü ön bellekten geldi. Ekip üyeleri tarayıcının bütün araçları yerine dördüyle başlıyor (bir ekip işinde 194.041'den 138.349 jetona).
- **Daha hızlı yerel modeller:** sistem istemi 3.476'dan yaklaşık 1.640 jetona indi ve siz modeli seçerken ya da yazarken okunuyor. Aynı beş mesajlık sohbet: GLM 4.7 Flash 692'den 399 saniyeye, Gemma 4 543'ten 467 saniyeye. Bağlam göstergesi ve sıkıştırma, programın kendi bildirdiği sayıları kullanıyor (en çok %1,9 fark).
- **Yerel programlar uygulamadan:** Ollama, LM Studio, llama.cpp ve Colibri'nin anahtarı programı başlatıyor ve durduruyor; yeniden başlatma düğmesi de var. Dördü tek model havuzunu paylaşıyor: birinde indirilen model kopyalanmadan ötekilerde de listeleniyor. Model değişince ya da program kapatılınca RAM boşalıyor. LM Studio ve deneysel Colibri motoru Ayarlar > Modüller'den kurulabiliyor, Colibri GGUF dosyalarını okuyor.
- **Uygulama Fabrikası ve Web Fabrikası artık ayrı:** Uygulama Fabrikası yalnızca Android ve iPhone uygulaması yapıyor: plandan yayına sekiz aşama, emülatörde deneme, kurulabilir APK. Web Fabrikası siteleri ve web uygulamalarını yapıyor. iPhone derlemesi için hâlâ Mac gerekiyor.
- **Güncellemeler Ayarlar > Modüller'de:** kurulu 17 parça resmî kaynağıyla karşılaştırılıyor (Codex, Claude Code, Antigravity, JDK, Gradle, Kotlin, Flutter, Maestro, llama.cpp, Colibri, LM Studio, Ollama, Docker ve diğerleri), düğmeyle ya da günde bir kez kendiliğinden güncelleniyor; yönetici izni isteyenler ve çalışan işi durduranlar başta elle. Android SDK düzeyleri tek tek açılıp kapanıyor, kodlama ajanlarının yeni modelleri uygulama güncellemesi beklemeden geliyor.
- **İki kurulumda aynı kalan süre:** konsol kurulumu ve sihirbaz, bilgisayarınızda ölçülen hızla hesaplıyor.
- **Çoklu ajan ekibi daha sağlam:** yanıt vermeyen model hatırlanıyor ve yeniden başlatmadan sonra da atlanıyor; ana modelin kendi düzeltmesi işe yaramayınca havuzdaki hata ayıklayıcı devreye giriyor.
- **Daha açık iletiler:** sağlayıcının kestiği bağlantı böyle söyleniyor, onay kartları ne olacağını düz sözlerle yazıyor, canlı adımlar daha derli toplu.
- **Kod araçları:** zayıf modellerin alışılmadık biçimde gönderdiği düzenlemeler kabul ediliyor, `%` ile başlayan satırlar olduğu gibi kalıyor, Gradle ve Kotlin'in arka plan süreçleri iş bitince kapanıyor.
- **Sesler ve Ayarlar yeniden tasarlandı:** varsayılan ses, yerel ve bulut sesler, kendi sesiniz ve yedek sırası tek sayfada; öteki 14 sayfa kısaldı, buton grupları artık ikinci satıra düşmüyor.
- **Bildirim yalnız açık olandan gelir:** sayfa artık kendi tarayıcı bildirimini göstermiyor. Her şey Ayarlar > Bildirimler'de açık olan kanallardan gider; hepsi kapalıysa hiçbir şey gitmez. "Bir sohbet bitince" ve "Onayınız beklenince" ayrı anahtar oldu.
- **Her anahtar, her pencere:** bir yerde yapılan değişiklik öteki pencerelerde yarım saniyede görünür. Kapatılan abonelik ajanı, arama sunucusu ya da yerel program gerçekten durur; Docker'daki SearXNG de.
- **Doğru bağlantı durumu:** Microsoft 365 oturumu bitince kart "Bağlı" yerine bunu yazar.
- **Çeviriler gözden geçirildi:** Almanca, Fransızca, Portekizce, Japonca, Çince ve Arapça metinlerin hepsi yeniden okundu, yaklaşık 11.800'ü düzeltildi.

## v1.5.6 ile gelenler (modeller kendi yazdığı kodu unutmuyor)

- **Her yazmadan sonra kod denetimi:** gerçek bir dil sunucusu ya da derleyici dosyaya değişiklikten önce ve sonra bakıyor. Değişiklik onu kullanan bir dosyayı bozarsa model satırları hemen alıyor: artık olmayan metot, eksik argüman, silinen alan, ad değişikliğinden sonra `Cart::total`, uymayan bir Kotlin tipi. Yalnız yeni ve kesin hatalar söyleniyor: kurulu olmayan bir kütüphanenin sınıfı ya da yalnız bir çatının bildiği ad asla bildirilmiyor. Her dosyası yeni yazılmış sayılan gerçek projeler: Spring Petclinic, Sunflower, Now in Android ve dört WordPress projesi, 0 yanlış alarm.
- **Beş dil:** Python (pyright), JavaScript ve TypeScript (TypeScript), PHP (PHPStan 2.4), Java (JDK'nın kendi javac'ı) ve Kotlin (Kotlin derleyicisi 2.5). Düzenleme başına Java 0,4–1,2 sn, Kotlin 2,5–5 sn, PHP yaklaşık 3 sn.
- **Her mesajda projenin kesin haritası:** parametreleriyle fonksiyonlar, metotlarıyla sınıflar, her sayfanın id'leri ve hangi dosyanın neyi kullandığı; uygulama dosyalardan çıkarıyor. Büyük pencereli bulut modeller daha fazlasını alıyor, eski mesajdan kısaltılan dosyalar özetini koruyor, son görevin araç çalışması bütün gidiyor.
- **Herkes için aynı:** takım üyeleri haritayı alıyor; Codex ve Claude Code haritayı alıyor, değişiklikleri aynı şekilde denetleniyor ve bozulan şey sonraki mesajda onlara söyleniyor.
- **Gerçek modellerle ölçüldü:** aynı ad değişikliği (değişen kodu kullanan 9 dosya) denetimsiz ve denetimli: Nemotron 30B ve 120B Python, PHP, Java ve Kotlin'de 0–3/9'dan 9/9'a, JavaScript'te 2/7'den 7/7'ye; 120B ile Qwen4 takımı Java'da 5/9'dan 9/9'a, Kotlin'de 0/9'dan 9/9'a. Codex, Claude Code ve Qwen4 zaten doğruydu, doğru kaldı ve yavaşlamadı. Qwen4 ile üç mesajlık çiçekçi sitesi: iki seferde de 10/10, 1361 sn ve 204 adım yerine 624 sn ve 99 adım.
- **Kod haritası yeniden çalışıyor:** `impact` ve `symbols` sessizce kapalıydı, PHP ve TypeScript yazım denetimi de; Kotlin'in adları hiç bulunamıyordu.
- **Kurulum sihirbazı ve Ayarlar > Modüller:** PHP modülü artık Linux'ta (apt, dnf, pacman, zypper) ve macOS'ta (brew) da kuruluyor ve PHPStan'ı getiriyor; Android SDK Kotlin derleyicisini, temel kurulum pyright ve TypeScript'i getiriyor. Bir modül denetimiyle birlikte kurulu sayılıyor. Yeni mobil modül: **Flutter SDK** (kararlı sürüm, bu sistem ve işlemciye göre, SHA-256 doğrulanır, uygulamanın Android SDK ve JDK'sıyla ayarlanır, Linux'ta gereken paketlerle). İki ekran sekiz dilde aynı adları ve açıklamaları gösteriyor.
- **"JDK'yı sisteme tanıt" doğruyu söylüyor:** sistem yolunda önde duran eski bir Java (Oracle'ın java8path'i) `java` komutunda Java 8'i açarken adım tamam görünüyordu. Artık yalnız JDK 21 öndeyken tamam; çalıştırınca yönetici onayıyla JDK 21'i sistem yolunun başına ekliyor, hiçbir şey silmiyor.
- **Yanlış "bitti" yok:** model yalnız neyi değiştireceğini yazıp durduğunda uygulama listesini kendisi işaretliyordu. Dosyaları hiç yazılmamış işler açık kalıyor ve bir kez modele geri gidiyor.
- **Yanlış "tamamlanmadı" yok:** zaten var olan dosyalar beklenen çıktı olarak verilen bir listeleme komutu biten işi yarım gösteriyordu.
- **MCP > Etkinlik:** Codex ve VS Code, kimse kullanmadığı halde "az önce" göstermiyor.
- **Kurulum sihirbazı gerçek indirmeyi sayıyor:** toplam, adımın tahmininde duruyordu (Flutter 410 MB'tayken 1,9 GB) ve hız çizgi gösteriyordu; kendi sayısını vermeyen adımlar bilgisayarın bütün trafiğini sayıyordu. Artık her indirme kendi baytını bildiriyor: mobil parçalar, llama.cpp, sesler, PHPStan ve Kotlin derleyicisi (sessiz bekleme yerine canlı çubukla) ve Playwright. Toplam, gerçek boyut belli olur olmaz ona iniyor; hız indirme yapan her adımda görünüyor.
- **Tek kalan süre, daha açık bir ilerleme kartı:** kalan süre bir kez, üstte yüzdenin yanında görünüyor; altında indirilen, hız ve geçen süre, ardından şu an yapılan iş ve baytları, aracın komut satırı yerine. Tahminini aşan son adım, 0:04'te duran bir saat yerine "Son işlemler" yazıyor.
- **VS Code Insiders yalnızca varsa:** bu uygulamanın açtığı bir ayar klasörü kurulu bir VS Code Insiders sanılıyordu, bu yüzden VS Code'un yanında kurulu görünüyordu. Artık yalnızca programın kendi izleri sayılıyor ve bilgisayarda olmayan bir program için ayar dosyası yazılmıyor.
- **Sayfa açıkken temiz kapanış:** uygulama, sayfası açıkken kapatılınca ya da yeniden başlatılınca konsolda uzun bir hata çıkıyordu (`CancelledError`, "timeout graceful shutdown exceeded") ve kapanış 4 saniye sürüyordu. Sayfanın bağlantısı artık kapanışı hemen fark ediyor: ölçülen 1,3 s, hata yok.
- **Gruplu adımlar:** sohbetteki adımlar artık tek uzun liste değil. Modelin her turu açılıp kapanan bir kart: başlığı modelin o turda ne yaptığını söylediği cümle (ya da araçlarının yaptığı iş), yanında her iş türü için simge ve sayı, hatalar ve süre; çalışan tur açık durur, biten turlar kapanır. Canlı kart da aynısını yapar: arka arkaya gelen aynı tür işler sayısı ve süresiyle tek satır olur, açılınca her adımı gösterir. Adım sayısının altındaki performans bilgileri de düzenli: ilk yanıt, model, çıktı ve token bütçesi döşemeler halinde, sürenin nereye gittiği tek renkli çubukta, gerisi etiket / değer satırlarında; telefonda iki sütuna iner.
- **Çeviriler:** Modüller sayfası ngrok, Çekirdek ve sistem paketleri için ham adlar gösteriyordu (`mod_ngrok`, `mod_g_core` ...); artık 8 dilin hepsinde yazılı.

## v1.5.5 ile gelenler (canlı kart her görünümde aynı)

- **Her yerde aynı süre:** Sohbetteki, sohbetin yanındaki, küçük penceredeki ve tarayıcıdaki kart tek saatle çalışır. Önceden kart her yeniden çizildiğinde, örneğin sohbetin yanında açılınca, süre son cevaptaki değere geri atlıyordu. Biten görevden sonraki ara artık çalışma süresine eklenmez.
- **Hepsini göster ve Kısalt:** Tek düğme eski adımları ya da dosyaları açar, aynı düğme kapatır, her görünümde. Sohbetin yanındaki görünüm ve tarayıcı sayfası da kısa başlar; uzun liste açıkken düğme ekranda kalır.
- **Her yerde aynı görünüm:** Art arda gelen aynı adımları (×2, ×3) uygulamanın kendisi birleştirir, böylece her program aynısını gösterir ve her adımın simgesi vardır. 40 yerine en çok 100 satır açılabilir.
- **Kart kendini yeniliyor:** Claude, uygulama güncellendikten sonra da eski kartı saklıyordu, bu yüzden sohbette tarayıcıdakinden eski bir tasarım çıkıyordu. Bu sürümden sonra eskimiş kart yenisini kendisi alır ve aynı görevle sürer. Claude, araç listesini yeniden okuyana kadar elindeki eski kartı gösterir: Claude'da Ayarlar > Bağlayıcılar bölümünden bağlayıcının araçlarını bir kez yenileyin ya da bağlayıcıyı kaldırıp yeniden ekleyin.
- **Her adım kendi kartında:** Sonraki görev, biten görevin klasöründen dosya okuyunca adımları biten karta da yazılıyor, kart yeniden "düşünüyor" oluyordu.
- **Biten iş bitti görünüyor:** Dosya üretmeyen görev, cevap geldikten sonra on dakika "Düşünüyor"da kalıyordu. Kart artık programın haber vermesini beklemiyor: aracın getirdiği kart modellerin cevabıyla, diğerleri cevaptan birkaç saniye sonra kapanıyor (başka adımlarda 30 saniye), her programda aynı. Uygulama ya da bağlantı gidince kart önceki durumu gösterdiğini söylüyor, saati de duruyor.
- **Sonradan açılan kart boş değil:** Program önce çalışıp kartı sonra açınca (VS Code) kart "0 adım, Bitti" diyordu. Artık yapılmış adımlarla başlıyor.
- **Kart her zaman açılıyor:** Bu artık programdaki modele bırakılmıyor. VS Code ve Cursor'da modelleri çalıştıran araçlar kartı kendisi getiriyor; diğer bütün programlarda, yerelde ve internette, AI IQ 300 kart açılmadan bu işleri, bir şey oluşturan ya da değiştiren adımları ve ikinci adımı başlatmıyor.
- **"Adımları göster" hiçbir şeyi yeniden çalıştırmıyor:** Biten kart yeniden gösteriliyor. Ardından gelen yeni görev kendi kartını alıyor.
- **Düğmeler yalnız çalıştıkları yerde:** "Küçük pencerede izle" yalnız gerçek tarayıcıda çıkar; ChatGPT, Codex, Claude ya da VS Code içindeki tarayıcılarda hiçbir şey açmıyordu. Penceresi açılmayan düğme kaybolur.
- **Kartın bağlantıları Codex'te de açılıyor:** Codex, bu bilgisayardaki sayfalara giden bağlantıları haber vermeden atıyor. Bu yüzden yerel bağlantıda "Tarayıcıda canlı izle" ile dosyaların Aç ve İndir düğmeleri çalışmıyordu. AI IQ 300 artık kendi sayfasını tarayıcınızda kendisi açıyor, bağlantıyı reddeden her programda da aynısını yapıyor.
- **Sonradan süren görev:** Sohbetteki biten kart bunu on dakika değil, saatler boyunca fark eder.

- **Yerelde ve internette baştan sona tarandı:** İnternet adresi kapatılınca bu bilgisayardaki programların kartları ve dosya bağlantıları artık silinmiyor. Aynı anda yazılan dosyalar tek klasöre gidiyor. Zip olarak gönderilen klasör, sizin seçtiğiniz çalışma klasöründe de bağlantı alıyor, aynı adlı iki klasör aynı zip'i paylaşmıyor. `health_check` soran bağlantının kendi erişim düzeyini söylüyor. Bozuk istek de cevap alıyor.

## v1.5.4 ile gelenler (sohbette canlı kart, sohbette dosyalar, tek internet adresi, arka planda çalışma)

- **Dosyalar teslim ediliyor:** MCP üzerinden bir aracın oluşturduğu her dosya (belge, resim, ses, video, kod, bir komutun yazdıkları) cevabın sonunda boyutu ve tam yoluyla listelenir. İnternet adresinde her dosyanın ayrıca kendi indirme bağlantısı olur. Bağlantı 24 saat çalışır, bağlantı kapanınca veya gizli adres yenilenince geçersiz olur. Resimler görüntü olarak da gelir. Yeni `send_file` aracı aynısını önceden var olan dosyalar için yapar. Anahtar içeren dosyalara ve uygulamanın kendi verilerine hiç bağlantı verilmez.
- **Sohbetteki dosya kartı ve dosya sayfası yenilendi:** Dosya; ilk sayfasının, resmin ya da metnin büyük önizlemesiyle, ayrı Aç ve İndir düğmeleriyle gelir. Birden çok dosya tek ve düzenli bir kartta durur. Bağlantının açtığı sayfa PDF'in sayfalarını, Word metnini, Excel ve CSV tablolarını, zip'in içindekileri gösterir.
- **Dosya sohbetin içinde açılıyor:** Karta tıklayınca dosyanın tamamı orada, sayfa sayfa görünür; telefonda da çalışır. Kartına bu izni vermeyen programlarda sayfa tarayıcıda açılır. Kart hep en yeni hâliyle gelir, büyük bir önizleme de artık kartın çıkmasını engellemez.
- **Belgeler belge gibi görünüyor:** PDF, Word ve PowerPoint hem kartta hem bağlantının sayfasında gerçek sayfalarıyla açılır: her boyutta net çizim, seçilip kopyalanan yazı, tıklanan bağlantılar, sayfa düğmeleri ve yakınlaştırma. Excel ve CSV satır numaralı gerçek tablodur: okunur genişlikte sütunlar, dosyanın renkleri, birleşik hücreler, sayı biçimleri ve sayfa sekmeleri; sıkışmak yerine kayar. Sohbetteki kart da ilk sayfayı ya da satırları gösterir.
- **En yeni en üstte:** Canlı kart son adımı, sayfayı ve dosyayı en üstte gösterir. Kod artık görünümün dışına kaymaz.
- **Canlı kart sohbetin yanında:** Claude kartı yan panelde açar, tam ekran görünüm sunan diğer programlarda bunun için "Sohbetin yanında izle" düğmesi vardır. Tarayıcıdaki canlı sayfa, her pencerenin üstünde duran küçük bir pencerede izlenebilir. Yandaki kart aynı konuşmanın sonraki görevine kendiliğinden geçer.
- **Canlı kart yeniden başlatmadan etkilenmiyor:** Adımları 24 saat diskte tutulur, böylece uygulama yeniden başladığında sohbetteki kart da bağlantısı da işi yeniden gösterir. Yeni açılan bir sohbet, programı bağlanana kadar birkaç kez daha sorar.
- **Kart her genişliğe uyuyor:** Canlı kart ve dosya kartı dar pencerede ve telefonda yeniden düzenlenir, programın verdiği yüksekliğe sığar ve dosyalar artık kartın altında kaybolmaz. Biten adımlar bittiğini söyler, aynı adımlar birleşir, modeller kendi kutusunda durur. Birden çok dosya açıkken üstteki sekmelerden geçilir, Markdown dosyası önizlemede okunur hâliyle görünür.
- **Programlar ayarlarınıza göre çalışıyor:** Dil ve sürekli kurallar bağlanan her programa ilk cevapla gider; modelleri, ajanları, hizmetleri ve sınırları yeni `app_settings` aracı verir. Anahtarlar, parolalar ve özel adresler hiçbir zaman gösterilmez. Görev verilen modeller ve takım üyeleri de kurallarınıza uyar.
- **Paralel işler daha hızlı:** Güçlü bilgisayarlarda aynı anda daha çok komut çalışır, toplu çağrılar birlikte yürür, internet adresinin cevapları sıkıştırılır, her program kendi tarayıcı sekmesinde kalır, web araması takılan motorları daha kısa bekler. Aynı anda üretilen belgeler artık birbirini bozmaz.
- **Eski anahtar artık görünüyor:** AI IQ 300'e eski anahtarıyla bağlanmaya çalışan program, araçları sessizce eksik kalmak yerine Ayarlar > MCP ekranında çıkar.
- **Kurulum sihirbazı:** İlk sayfa baştan tam gelir, bilgisayar denetimini satır satır gösterir. İlerleme çubukları takılmadan akar, kapattığınız grup kapalı kalır, sorular sihirbazın kendi penceresinde çıkar ve duran kurulumda Yeniden dene düğmesi vardır.
- **VS Code'un Copilot'a taşıması:** VS Code, AI IQ 300'ü Copilot'ın kendi MCP listesine taşıdığında Ayarlar > MCP onu orada da görür, anahtarını günceller ve kaldırabilir. VS Code'u bağlamak, o taşımayı hatayla durduran boş Copilot listesini de onarır.
- **Ne yapıldığı canlı görünüyor:** Yeni `show_progress` aracı işle birlikte ilerleyen bir kart açar: her adım, çalışan modeller ve o an ne yaptıkları, oluşan dosyalar. Aynı görünümün tarayıcı ve telefon için bağlantısı vardır; Etkinlik de o an süren çağrıları listeler.
- **Görev verilen modeller aynı araçlarla çalışıyor:** Havuz modelleri, bilgisayarda kurulu modeller, Codex, Claude Code ve Antigravity artık kendilerine iş veren bağlantının araçlarını (web, dosyalar, komutlar, tarayıcı, belgeler) onun erişim düzeyiyle kullanır; kodlama ajanları kendi araçlarını da kullanmaya devam eder. Salt okuma bağlantısında hepsi yalnızca okur. `team` aracı da MCP programlarına açıldı ve bağlanan her programa bu bilgi verilir. Önceden havuz modeli yalnızca metinle yanıt verebiliyordu.
- **Eksiksiz cevap, uzun işler:** Görev verilen modelin cevabının ortası artık kesilmez. Programın bekleme süresini aşan iş sürer, cevabını `task_result` getirir. Programda iptal etmek işi gerçekten durdurur.
- **MCP'de şablonlar:** Programlar hazır belge şablonlarının kimliklerini artık `make_doc` içinde görür ve uygun olanı seçebilir.
- **Uygulama Claude'dan sonra açılabilir:** Claude Desktop açılırken AI IQ 300 kapalıysa araçlar Claude yeniden başlatılana kadar görünmüyordu. Artık program yine de bağlanır ve uygulama açılınca araçları yeniden okuması söylenir.
- **Claude hesabı için tek kart:** Ayarlar > MCP > Etkinlik, Claude'un internet adresinden gönderdiklerini tek kartta, Claude'un parçalarını da altında gösterir. Claude Desktop'ın yerel kaydı da varsa sayfa araçların neden çift listelendiğini açıklar.
- **İnternet adresi (ngrok):** Claude Duet sekmesinin adı genel oldu, çünkü adresi MCP destekleyen her program kullanabilir: Claude, Claude Desktop, Claude Duet, Codex, Cursor ve diğerleri. Deneme adımı kalktı, yerine adresin nasıl ekleneceğini anlatan kısa bir açıklama geldi. Adresin yolu artık `/duet/` değil `/connect/`: yeni adresi programlarınıza bir kez ekleyin, uygulama da hatırlatır.
- **Adres değişmiyor:** ngrok'un geçici adresi her açılışta değişiyordu. Hesabınızın sabit adresini bir kez yapıştırın; uygulama onu ngrok'un bütün komutunun içinden de alır ve hemen kaydeder. Önceki açılıştan kalan ngrok kapatılır.
- **Her konuşmaya bir klasör:** MCP programları, MCP klasörü içinde `<program>/<konuşma>` klasöründe çalışır; bunun için yeni `open_folder` aracı var. Önceden yapılanlar yerinde kalır.
- **Telefon ve masaüstü için yenilenen Dosyalar:** çoklu seçim, zip olarak indirme, sıralama, liste ya da kutucuk görünümü, dokunmaya uygun menü ve tam ekran önizleme, AI programlarının klasörleri için yeni bir bölüm.
- **Telefon ve masaüstü için yenilenen Süreçler:** her komutun durumu, süresi ve çıkış kodu, çıktıda arama ve kopyalama, durdurma ya da yeniden çalıştırma, yerel sunucunun sayfasını açma, komut geçmişi.
- **Arka planda çalışma:** MCP ekranındaki anahtarı açın; terminali kapattığınızda uygulama penceresiz sürer, MCP ve uzaktan kontrol erişilebilir kalır. Terminal açık kaldıkça hiçbir şey değişmez. Uygulama oturum açılınca da başlar, çökerse geri gelir. Anahtar kapalıyken terminali kapatmak uygulamayı da kapatır. Siz açana kadar kapalıdır.
- **Bildirim araçları Linux ve macOS kurulumunun parçası:** `install.sh`, kurulum sihirbazı ve `.deb` paketi `notify-send` ve `xdg-open` (Linux) ya da `terminal-notifier` (macOS) kurar; bildirime tıklayınca biten sohbet açılır.
- **Bildirim işe götürüyor:** Tıklayınca biten sohbet açılır ve sonuç çerçeveyle gösterilir. Windows'ta bildirimler PowerShell yerine AI IQ 300 adıyla gelir. macOS'ta tıklama için `terminal-notifier` gerekir.
- **Her model kendi adının altında:** Birden çok model aynı anda çalışırken canlı kart her birinin o an ne yaptığını, adımlarını, bulduğu sayfaları ve yazdığı dosyaları ayrı gösterir. Metin ve kod dosyaları kartta Önizleme ve Kod görünümüyle, satır numarası ve aramayla açılır; bağlantının yazma izni varsa düzenlenir.
- **Yerel bağlantıda da aynısı:** Bu bilgisayarda bağlı olan VS Code, Cursor ve Claude Desktop; internet adresindeki canlı kartı, dosya kartlarını ve bağlantıları uygulamanın logosuyla birlikte alır. VS Code'da kart artık "ilk adım bekleniyor" yazısında kalmaz. İnternet adresi sekmesinde VS Code, Cursor, Claude Code, Codex, Antigravity, Windsurf ve Gemini CLI için hazır bağlantı ayarları da var.
- **Sunucusu arızalı ya da yavaş model:** NVIDIA'nın "DEGRADED" yanıtı artık modelin sunucusundaki arıza olarak anlatılır ve görev havuzdaki başka bir modelle sürer. Model listesi arızalı ve yavaş modelleri işaretler; uzun beklemede tek tıkla daha hızlı bir modele geçilir, yazdığınız kaybolmaz. Sohbet edemeyen modeller listelenmez.
- **Silinen sohbetten geriye bir şey kalmıyor:** Notları, fotoğraf ve müzik kopyaları, komut kayıtları, değişkenleri ve Codex, Claude Code ile Antigravity'nin onun için tuttuğu oturumlar da silinir. Ayarlar > Genel, önceki sürümlerden kalanları listeler ve tek düğmeyle siler.
- **Dosyalar: AI programlarında toplu seçim ve sürekli eşitlik:** Konuşmalar birlikte seçilip indirilebilir ve silinebilir. Açık klasör burada, başka bir pencerede ya da Windows'ta silinirse görünüm kalan üst klasöre geçer. Bir pencerede değişen sohbet, proje, dosya ve MCP sunucusu ötekilerde hemen görünür.
- **Yetenekler ve ajanlar araçlarını açıyor:** Seçilen yetenek ya da ajan rolü, metninin söylediği araçlara ilk adımdan sahiptir; `args` ile yazılan bir MCP çağrısı da anlaşılır.
- **"İnternetten bak" denince gerçekten bakılıyor:** Böyle bir istekte web araçları ilk adımdan hazırdır, hiç bakmadan verilen cevap bir kez geri gönderilir. Inkling modelleri sağlayıcının kendi araç çağrısını kullanır; adında boşluk olan hazır bir dosya artık eksik diye bildirilmez.
- **MCP araçları sekiz dilde:** Ayarlar > MCP > Araçlar her aracı uygulamanın dilinde anlatır. Etkinlik, bir çağrının neden başarısız olduğunu gösterir.

## v1.5.3 ile gelenler (Claude Duet AI IQ 300'ü kullanıyor, denetlenen sonuçlar, daha güvenli uzun görevler)

- **Claude Duet bağlantısı:** Claude Duet artık AI IQ 300 üzerinden bu bilgisayarı kullanabiliyor: dosyalar, komutlar, web, tarayıcı, belgeler, model havuzu ve kodlama ajanları, tam erişimde 59 araç. Ayarlar > MCP > AI IQ 300 MCP > Claude Duet ekranı bunu beş adımda kuruyor. Uygulama ngrok'u arka planda başlatıyor, her açılışta yeniden bağlanıyor ve Claude'a özel bağdaştırıcı olarak eklenecek gizli bir https adresi veriyor. İnternetten yalnızca bu adrese ulaşılıyor, uygulamanın sayfalarına ulaşılmıyor. Bağlantı kapalı geliyor, erişim düzeyi salt okuma, standart veya tam, gizli adres tek tıkla yenileniyor.
- **Değişiklikleri fark ediyor:** Adres 10 dakikada bir Claude adıyla denetleniyor. Engellenen ya da değişen adres ve bu sürümün yanıtlayamadığı bir Claude isteği, ne yapılacağıyla birlikte hem Claude Duet ekranında hem bildirimle gösteriliyor.
- **Kurulum sihirbazında ngrok (Windows):** Hepsi seçiminin de içinde olan ayrı bir modül. Sonradan Ayarlar > Modüller'den eklenip kaldırılabiliyor.
- **Her hizmet için MCP girişi:** Otomatik kaydı olmayan hizmetler artık kendi penceresinde erişim anahtarı (access token) ya da kendi istemci kimliğinizi kabul ediyor. Tarayıcıdaki giriş sayfası yalnızca sonucu söylüyor ve kapatılabiliyor, sonucu uygulama da kendisi gösteriyor.
- **Yanlış başarı yok:** Birleşik komutun her adımı kendi sonucunu koruyor, dosya ancak yerinde ve güncelse oluşturulmuş sayılıyor, testler ölçmek için yazıldıkları davranışı koruyor, son denetimi başarısız olan cevap doğrulanmadı diye işaretleniyor.
- **Görünen görev bütçesi:** Sınıra yaklaşınca görev ortasında kesilmek yerine bir cevapla kapanıyor. Sonra bütçeyi artırıp devam etmeyi ya da bu hâliyle bitirmeyi seçiyorsunuz. Devam eden görev önceki harcamayı taşıyor, arada gönderilen mesaj sohbeti artık kilitlemiyor.
- **Arka plan işleri:** İş, sunucu ve izleyici ayrılıyor, yalnız kendini tekrarlayan iş takılmış sayılıyor, durdurulan iş alt işlemleriyle birlikte kapanıyor, tekrarlanan denetimler bağlama yalnız yeni satırları ekliyor.
- **Daha az tekrar ve token:** Başarısız adım hiçbir şey değişmeden tekrarlanmıyor, düzenleme bütün dosyayı yeniden okutmak yerine değişen satırları döndürüyor, uygulama kendi portlarını, görev dışındaki klasörleri ve kurulu araçları biliyor.
- **Android:** Yeni projelerde Gradle, Android eklentisi ve Kotlin için birbirine uyan güncel sürümler, eksiksiz Gradle wrapper, tek adımda üretilip denetlenen simgeler, emülatör, test ve kurulum için ayrı süre sınırları.
- **Bağlam sayacı ve sıkıştırma:** Yan panel ve sohbet aynı sayıyı gösteriyor, sıkıştırma artık iki kez çalışmıyor ve son araç sonuçlarını kesmiyor.
- **Sohbet silme:** Pencere neyin silineceğini ve neyin kalacağını söylüyor. Başka programın açık tuttuğu dosyalar fark edilmeden kalmak yerine sonra yeniden deneniyor.
- **MCP üzerinden web araması:** SearXNG hata verdiğinde ya da kapalıyken arama sıradaki motora geçiyor, cevap hangi motorun yanıtladığını yazıyor.
- **Dışa aktarımda gizli değerler:** Bilinen anahtar biçimleri adım dışa aktarımında, izlerde ve günlüklerde maskeleniyor.

## v1.5.2 ile gelenler (alan seçimi ve kısa MCP yanıtları)

- `system_info`, `hardware_info`, `software_info`, `mobile_info` ve `health_check` artık hem uygulamada hem MCP üzerinden isteğe bağlı `fields` ve `compact` parametrelerini kabul ediyor. Örneğin `software_info` için `{"fields":["git","node"],"compact":true}` yalnızca Git ve Node.js sürümlerini sorgulayıp her birini ayrı satırda döndürür.
- `processor`, `memory` ve `motherboard` sırasıyla `cpu`, `ram` ve `board` yerine kullanılabilir. Bilinmeyen adlar geçerli sonuçları engellemez. Yanıtın sonundaki `valid_fields` kullanılabilen adları gösterir. Parametresiz çağrılar önceki biçimi korur.

## v1.5.1 ile gelenler (MCP üzerinden model havuzu, iş türüne göre performans, yeni README)

- **MCP üzerinden model havuzu:** sunucunun kendi üç aracı. `list_models` çok modelli havuzu (yetenek etiketleri, şu an kullanılabilir mi, değilse neden, bağlam boyutu, son 5 saatte ve 7 günde kullanılan istek ve token, kullanıcının sınırlarıyla) ve kurulu kodlama ajanlarını, her birinin uygulamanın ölçtüğü performansıyla (görev, başarı, ilk token, tur süresi, saniyede token, son hata) listeliyor; yerel ve bulut ana modeller ile kurulu yerel modeller de var. Uygulamanın da aracı: kendi yerel, bulut ve CLI ana modelleri onu takım ve ajan araçlarıyla birlikte çağırıyor; böylece her model, istemi değişmeden canlı kota ve ölçülen hıza göre seçebiliyor. `ask_models` 1-6 parçayı aynı anda havuz modellerine veriyor, havuz yetiyorsa her biri farklı modelde; `review` ile başka bir model her cevabı denetleyip düzeltmeleri yazıyor; her cevapta onu yazan model, tokenları ve süresi, sonunda toplamlar var. `health_check` şu an neyin çalıştığını söylüyor: sağlayıcılar (bekleme süreleri, kota kullanımı), yerel model sunucuları, havuz, bağlı MCP sunucuları (henüz başlatılmamış olan hatadan ayrılıyor), kodlama ajanları ve boş disk alanı. `ask_model` cevapları da tokenlarını ve süresini gösteriyor; devredilen her cevap artık Ayarlar > Modeller'deki model performans kaydına da işleniyor (görev, ilk token, süre, saniyede token). `ask_model` aracında `model` alanı var: havuzdan bir model, kimliğiyle ya da kimliğinden kelimelerle ("nemotron 120b"); boş bırakılırsa yine yeteneğe göre seçiliyor. `team` üyesinin agent alanı da aynı adları alıyor, havuz iki aracın açıklamasında da listeleniyor. Ayarlar > MCP > Etkinlik, çağrının hedefi olarak cevap veren modeli gösteriyor.
- **Kurulum sihirbazı:** Edge artık sihirbazı İngilizceden çevirmeyi önermiyor (sayfa kendi diliyle sunuluyor ve çevrilmeyecek diye işaretli), sayacı duran uzun bir adımda (`npm run build`, 1 / 12 paket) kalan süre artık büyümüyor; bir adımın kalan süresi hiçbir zaman toplam kalan süreden fazla değil.
- **İş türüne göre performans:** bir modelin Ayarlar > Modeller'deki kaydı iş türüne göre de tutuluyor: kod, test, inceleme, araştırma, analiz, yazı, çeviri, belge, tarayıcı, medya, komut, ekip ve sohbet. Ana görevin türü kullandığı araçlardan çıkıyor (yazılan dosyalar, çalışan testler, aranan sayfalar...), devredilen cevap kendi türünü söylüyor (`ask_model` aracında ve her `ask_models` parçasında `kind`, denetçi için `review`). `list_models` bunu "by kind: tests 2x 100% ok 1.3 s ..." diye gösteriyor; böylece bir lider işe en uygun üyeyi seçebiliyor.
- **Claude Desktop ve Codex:** yeni Claude Desktop sürümleri yapılandırmayı `%LOCALAPPDATA%\Claude-Data\claude_<kimlik>` klasöründen okuyor; AI IQ 300 oraya ekleniyor ve programın artık okumadığı kopyalardan çıkarılıyor. Codex açılırken kaynak şablonlarını istiyor ve hata alıyordu, bu yüzden sunucunun araçlarını kullanılamaz sayıyordu; bu liste ve diğer açılış listeleri artık boş cevaplanıyor, Etkinlik de her programın araç listesini alıp almadığını gösteriyor.
- **Yeni README:** AI IQ 300'ün ne olduğunu tek satırda söyleyen kısa bir sayfa: İngilizce ve Türkçe videolar, indirme düğmeleri, en güçlü altı özellik, bir diyagram, gerçek bir MCP ekip çalışması ve üç adımda kurulum. Ekran görüntüleri [SCREENSHOTS.tr.md](docs/SCREENSHOTS.tr.md), bütün özellik listesi, mimari ve beceri içe aktarma [FEATURES.tr.md](docs/FEATURES.tr.md), gereksinimler, kurulum ve kullanım [INSTALL.tr.md](docs/INSTALL.tr.md) dosyasına taşındı.

## v1.5.0 ile gelenler (MCP sunucusu olarak AI IQ 300, abonelik ajanları canlı ölçülüyor, çalışmasını gösteren Çoklu ajan ekibi)

- **MCP sunucusu olarak AI IQ 300:** Ayarlar > MCP'de dördüncü bir sekme var: AI IQ 300 MCP. Uygulamanın kendi araçlarını diğer yapay zekâ programlarına `http://127.0.0.1:<port>/mcp` adresinden sunuyor: MCP Streamable HTTP (JSON-RPC 2.0, 2025-06-18, 2025-03-26 ve 2024-11-05 protokolleri, `Mcp-Session-Id`, toplu istekler), uygulamanın gizli bilgileriyle saklanan bir Bearer token, yalnız bu bilgisayara cevap (tünel, uzaktan kontrol ve yabancı web sayfaları reddediliyor) ve siz açana kadar kapalı. Üç erişim düzeyi: yalnızca okuma (okuma, kod arama, web araması ve araştırma, sistem bilgisi), standart (bütün araçlar; dosyalar çalışma klasöründe değişiyor, uygulamanın riskli saydığı komutlar reddediliyor) ve tam. Çağrılar uygulamanın kendi korumasıyla çalışıyor (yarım yazımlar, korunan dosyalar, tehlikeli komutlar); kimsenin görmediği bir onay kartı beklenmiyor. Her araç tam açıklamasını ve MCP'nin salt okunur / yıkıcı / dış dünya işaretlerini taşıyor, konumunuz hiçbir zaman sunulmuyor.
- **Her programa tek tık:** Programlar sekmesi bu bilgisayardaki Claude Desktop, Claude Code, Codex (uygulama ve CLI), Antigravity CLI, Cursor, VS Code, VS Code Insiders, Windsurf ve Gemini CLI'ı buluyor ve AI IQ 300'ü her programın kendi yapılandırmasına ekleyip kaldırıyor (Claude Code'da `claude mcp add` ile). Diğer bütün kayıtlar kalıyor, dosyanın bir kez yedeği alınıyor (`.aiiq-backup`), geçerli JSON olmayan dosyanın üzerine asla yazılmıyor ve token yenilenince eklendiği her program güncelleniyor. Claude Desktop'ın yapılandırması kurulu sürümün okuduğu yerde bulunuyor: yeni sürümler onu `%LOCALAPPDATA%\Claude-Data\claude_<kimlik>` klasöründe tutuyor (klasörü Store paketinin kimliği seçiyor), eskiler Store paketinin `LocalCache\Roaming\Claude` klasöründe ya da `%APPDATA%\Claude` altında; AI IQ 300 artık okunmayan kopyalardan çıkarılıyor; Store'daki Codex uygulaması `~/.codex/config.toml` dosyasını Codex CLI ile paylaşıyor; Antigravity CLI kaydı kendi listesine (`~/.gemini/config/mcp_config.json`) alıyor ve bu uygulamanın kendi Antigravity görevlerinde, araçlara zaten sahip oldukları için sessiz kalıyor. Gemini CLI, Google'ın ayrı, açık kaynak `gemini` komutu. Her program ne olduğunu anlatan bir satır ve elle kopyalanacak yapılandırmasını gösteriyor (token ekranda gizli). Claude Desktop, UTF-8 okuyup yazan ve uygulama kapalıyken ya da token yanlışken de her isteğe cevap veren paketli bir stdio köprüsü başlatıyor. Uygulama Codex'i kendisi başlattığında Codex'teki AI IQ 300 kopyası kapatılıyor; görevin kendi köprüsü Codex'e uygulamanın araçlarını zaten veriyor.
- **Genel bakış, Araçlar ve Etkinlik:** bir programın gönderdiği initialize ve tools/list isteklerinin aynısını gönderen bağlantı testi, kopyalama, gösterme ve yenileme düğmeleriyle adres ve token, erişim düzeyi ve çalışma klasörü (klasör seçiciyle); arama ve okuma / değiştirme süzgeçleriyle gruplu sunulan araçlar; son 24 saatte bağlanan programlar (program başına bir satır, araç listesini alıp almadığı, çağrıları ve son kullanımı) ve hedefi, programı ve süresiyle son çağrılar.
- **İstek başına canlı hız:** Codex CLI zaman bilgisi akıtmadığından istekleri tur sürerken kendi oturum kaydından okunuyor (`~/.codex/sessions`, her cevabın zamanı ve tokenları); Claude Code'unkiler her mesajın başı ve sonundan, bildirdiği tokenlarla; Antigravity CLI'ınkiler her cevabın kullanımından geliyor. Her istek adım başlığındaki hızı değiştiriyor ve değer istekler arasında 3 yerine 45 saniye ekranda kalıyor. Önceden CLI turu canlı hiçbir şey göstermiyor, sonda tek bir ortalama veriyordu.
- **Codex CLI ve Antigravity CLI için Okuma / 1K:** programın ilk olayına kadar geçen süre isteğin yeni tokenlarına bölünüyor, Claude Code'un message_start olayı da zaten böyle okunuyordu; yeterli isteği olan turda okuma ve yazma süreleri ayrıca hesaplanıyor.
- **Doğru ortalamalar:** Antigravity CLI'ın hızı, metninin parçalar halinde geldiği kısa anlara bölünüyordu (Ayarlar > Modeller ve adım başlığında 1145 ve 4048 token/sn). Artık isteğin tamamı model süresi sayılıyor; bir abonelik ajanı için 400 token/sn üstündeki değerler ortalamaya katılmıyor, kayıtlı istatistiklerden atılıyor.
- **Mesajda Çoklu ajan etiketi:** Çoklu ajan modunda gönderilen mesaj sohbette bunu göstermiyordu. Artık üye sayısıyla bir Çoklu ajan etiketi taşıyor (üstüne gelince isimler), Uygulama fabrikası, Hedef ve Plan modu da etiket alıyor. Bir mesaj en fazla on etiket tutuyor.
- **Ekipteki abonelik ajanlarına canlı adımlar:** Codex CLI, Claude Code ve Antigravity CLI üyeleri çalışırken ve bitince "0 adım" yazıyordu. Claude Code ve Antigravity CLI alt ajanları artık olaylarını akıtıyor; her araç çağrısı kartta bir adım sayılıyor, sonuncusu gösteriliyor, bağlam ve token toplamları da kartta görünüyor.
- **Üyeler aynı anda:** alt ajanlar için klasör başına tek yazar kuralı ekip üyelerini de tutuyordu; ekipteki ikinci abonelik ajanı ya başarısız oluyor ya da birincisini bekliyordu. Ekip üyeleri görev klasörünü bilerek paylaşıyor ve artık tutulmuyor. Aşama algılama "yazılan", "oluşturulan" gibi kelimeleri tek başına "bu parça başka parçaya bağlı" diye okumuyor; bu, bağımsız parçaları sırayla çalıştırıyordu.
- **Adım sınırı:** tüm turlarını kullanan havuz üyesi yalnızca "Stopped after the step limit." diyordu. Artık araçsız son bir çağrıyla bulduklarından raporunu yazıyor (olmazsa uygulama adımlarını ve dosyalarını listeliyor), kartta adım sınırı etiketi çıkıyor ve sınır 16 yerine 24 tur.
- **Kapanan adımlar ve görevler:** Antigravity CLI'ın açıp kapatmadığı adımlar (MCP araç dosyalarını okuması) görev bitince de dönmeye devam ediyor ve öyle kaydediliyordu; biten CLI turu artık açık her adımı kapatıyor, Antigravity CLI'ın MCP araç şemalarının kendi kopyalarını okuması da hiç adım olarak gösterilmiyor. Ortak görevler üyeleri bitince kapanıyor; abonelik ajanlarında ve adım sınırında da.
- **Claude Code alt ajanlarına web:** Claude Code'a verilen araştırma parçalarının web erişimi yoktu; WebSearch ve WebFetch artık izinli.
- **Çeviriler:** ekip kartının adım sayacı Almanca, Japonca, Arapça ve Çincede düzeltildi; yeni metinler sekiz dilin hepsinde.

## v1.4.9 ile gelenler (her model ekibi biliyor, daha anlaşılır Çoklu ajan penceresi)

- **Her model için tek kadro:** uygulamanın yerel ya da bulut her modeli ve sohbetin ana modeli olan Codex CLI, Claude Code ve Antigravity CLI aynı bölümü alıyor: "Birlikte çalışabileceğin modeller ve ajanlar": kim olduğu (sohbetin lideri), yetenek etiketleri ve rolleriyle (kod, akıl yürütme, görsel, uzun bağlam, planlayıcı, kodlayıcı, hata ayıklayıcı, test uzmanı) çoklu model havuzu, modelleriyle birlikte açık olan abonelik ajanları ve onlara nasıl ulaşılacağı (team, ask_model, external_agent). Önceden yerel ya da bulut bir model havuzu yalnız istek team aracını açtığında görüyordu; CLI ana model ise isim olmadan yalnız "model havuzu ve ekipler" sözünü duyuyordu.
- **CLI ana modeller için Çoklu ajan modu:** ana model Codex CLI, Claude Code ya da Antigravity CLI olduğunda + menüsündeki Çoklu ajan modu ve seçtiğiniz üyeler yok sayılıyordu. Artık uygulamanın kendi modelleri gibi her turda ona ulaşıyor; isteği uygulamanın MCP sunucusundaki team aracıyla üyelere bölüyor.
- **Lider hiçbir zaman üye değil:** pencere sohbetin ana modelini üstte lider olarak gösteriyor (işi böler, dağıtır ve sonucu kontrol eder) ve onu üyelerden çıkarıyor; lider bir CLI ajanı olduğunda da. Modele giden not da onu dışarıda bırakıyor.
- **Daha anlaşılır Çoklu ajan penceresi:** üyeler Model havuzu ve Abonelik ajanları olarak gruplu; her grupta tümünü seç / temizle ve sayı var; havuz modellerinin etiketleri ve rolleri sağlayıcılarının yanında çip olarak görünüyor; kısa bir "Nasıl çalışır" dört adımı anlatıyor; alt kısımda seçilen üye sayısı var.
- **Çoklu modele bağlı:** Çoklu ajan modu çoklu model havuzuyla çalışıyor, bu yüzden Çoklu model açıkken hazır. Çoklu model kapalıyken + menüsündeki öğe "Kapalı" diyor, nedenini açıklıyor ve Ayarlar > Çoklu model'i açıyor; daha önce seçilen ekip temizleniyor, böylece sonraki mesaj habersizce bir ekibe gitmiyor.
- **Yalnız ajanlarla team aracı:** Codex CLI, Claude Code ya da Antigravity CLI açıkken team aracı havuz olmadan da sunuluyor; böylece her modele anlatılan ajanlar gerçekten çağrılabiliyor.
- **Sekiz dil:** yeni metinler uygulamanın sekiz dilinde.
- **Kurulum sihirbazı var olanı görüyor:** elle kurulmuş Docker Desktop ve daha önce yapılmış JDK kaydı (JAVA_HOME ve kullanıcı PATH'i) kurulum listesinde sıraları gelene kadar "bekliyor" kalıyordu, çünkü yalnız kurulumcunun kendi önceki çalıştırması sayılıyordu. Docker, JDK kaydı, FFmpeg ve PHP artık plan kurulurken bu bilgisayarda denetleniyor ve baştan kurulu görünüyor. Kurulum günlüğü artık her adımın sonucunu, atlananları ve bir kapanış özetini yazıyor; araçların renk kodları ne günlükte ne sihirbazın ayrıntılarında görünüyor.

## v1.4.8 ile gelenler (tek tıkla bağlayıcılar, dosyadan MCP, tek düğmeyle Google)

- **Bağlayıcı dizini:** Ayarlar > MCP, her biri canlı denetlenmiş 73 servislik bir dizinle açılıyor: Google Workspace (Gmail, Takvim, Drive, Docs, Sheets, Slides, Chat, Kişiler), verimlilik (Notion, Atlassian, Linear, monday.com, ClickUp, Todoist, Airtable, Dropbox, Miro…), tasarım ve medya (Canva, Figma…), geliştirme (GitHub, Supabase, Sentry…), iş (Stripe, PayPal…), belgeler ve arama (Context7, DeepWiki…) ve bu bilgisayarda çalışan sunucular. Önce altı öne çıkan servis geliyor; her grup ne işe yaradığını ve kaç bağlayıcısı olduğunu söylüyor; filtreler sayılarını gösteriyor. Her satırda servisin logosu (bir kez indirilip saklanıyor), geliştiricisi, iki satırda ne yaptığı ve nasıl bağlandığı (hesabınız, API anahtarı, bu bilgisayar, hesap gerekmez) var. Slack, Asana, Box ve HubSpot dışarıda: sunucuları bir uygulamanın kendini kaydetmesine izin vermiyor.
- **Bağlanmadan önce ayrıntı:** bağlayıcının penceresi Bağlan'ın ne yapacağını söylüyor ("servisin kendi giriş sayfasını açar; şifreniz bu uygulamaya gelmez"). Bağlı sunucuda sunucunun kendi açıklamasını, sürümünü, araçlarını ve Dene düğmesini gösteriyor. Kendi eklediğiniz sunucular kendi açıklamalarını, açıklamaları yoksa araçlarını gösteriyor.
- **Dosyadan MCP:** "Ekle > Dosyadan kur" `.zip`, `.mcpb` ve `.dxt` paketlerini kuruyor: manifest'teki ayarlar (anahtarlar, klasörler) bir forma dönüşüyor, sunucu açılan klasörden başlıyor. Blender eklenti zip'i (Blender'ın kendi MCP'si gibi) Blender'a kurma adımlarıyla kopyalanıyor; ardından "Bu bilgisayarda bul" yerel portları tarayıp eklentinin açtığı sunucuyu (`http://localhost:<port>`) ekliyor.
- **Tek düğmeyle Google:** uygulama kendi Google masaüstü istemcisiyle geliyor; Ayarlar > Bağlantılar'daki Google kartında yalnızca "Google ile bağlan" ve seçilecek servisler var, Cloud konsolu kurulumu yok. Giriş `http://127.0.0.1:<port>` adresine dönüyor (masaüstü istemciler her loopback portunu kabul ediyor) ve uzaktan kontrol tünelinden hiç geçmiyor; geri dönüş listesinde artık yalnızca MCP girişleri var. Varsayılan olarak Takvim ve Kişiler seçili; Google'ın ayrıca incelediği izinleri kullanan servislerde (`gmail.*`, `drive.readonly` ve `chat.messages.readonly` üzerinden Gmail, Drive, Docs, Sheets, Slides, Chat ve Workspace araması) kilit ve bir not var, çünkü Google ek güvenlik incelemesi bitene kadar onlar için "doğrulanmamış uygulama" ekranı gösteriyor.
- **Giriş ve kayıt defteri onarımları:** giriş sayfasını kapatmak artık giriş düğmesini kilitli bırakmıyor (sekme tıklamada açılıyor ve bitene kadar izleniyor); kayıt defteri aramasında + düğmesi önce dönen bir simge, sonra kısa bir parıltı ve "bağlandı, N araç" gösteriyor; "Başlatılıyor"da kalan ya da hemen kapanan sunucu nedenini gösteriyor (çıkış kodu ve bağlantı verdiği kurulum rehberi; örneğin Google Drive'ın eksik OAuth dosyası).
- **Modeller ve MCP hataları:** bir sunucu girişinizi bekliyor, başlayamıyor ya da bir ayarı eksikse model uygulamanın dilinde basılacak düğmeyi söyleyen kısa bir not alıyor (Ayarlar > MCP > sunucu > "Oturum aç" / "Anahtar / ayar ekle") ve onu yeniden çağırmaması, başka yol aramaması söyleniyor; hazır olmayan sunucu istemde işaretleniyor. MCP aracının döndürdüğü görsel, ses ve dosyalar kaydedilip çalışma klasöründeki `mcp_media/` içine tam yoluyla kopyalanıyor.
- **Anahtarlar ve girişler şifreli:** `data/secrets.json` (API anahtarları; Google, GitHub ve MCP giriş jetonları) artık düz JSON değil. Windows'ta DPAPI ile mühürleniyor; yalnızca aynı bilgisayardaki aynı Windows hesabı açabiliyor. macOS ve Linux'ta Keychain ya da Secret Service'te tutulan bir anahtarla şifreleniyor (anahtar deposu olmayan Linux'ta yalnızca sahibinin okuyabildiği dosya). Eski düz dosya, uygulama onu ilk okuduğunda şifreleniyor; bu kullanıcının açamadığı bir dosya üzerine yazılmıyor, `secrets.unreadable-<zaman>.json` olarak kenara alınıyor.
- **Google bağlantısını kesmek erişimi Google'da da bitiriyor:** Bağlantıyı kes, jetonu burada silmeden önce Google'da iptal ediyor (`oauth2.googleapis.com/revoke`); AI IQ 300 hesabın üçüncü taraf erişim listesinden çıkıyor. Google'a ulaşılamazsa jetonlar yine siliniyor ve uygulama erişimin elle nereden kaldırılacağını söylüyor.
- **Onarım:** içinde boşluk olan tam yol (`C:\Users\Ad Soyad\...`) yanıtta artık kesilmiyor.
- **Gerçek bir bulut modeliyle denetlendi:** 4 MCP görevinin 4'ü (araç çağrısı, görsel sonucu, oturumu kapalı sunucu, ayarı eksik sunucu), her biri tek çağrıda, görselin tam yolu korunarak.

## v1.4.7 ile gelenler (uzun görevlerde istikrar, kodlama ajanlarıyla App Factory, kapanan sunucular)

- **Bulut modellerle uzun görevler:** çalışma belleği artık Flask, Jinja ve Express projelerini izler (şablonlar, `{% extends %}`, statik dosyalar, göreli içe aktarmalar, route'u olmayan `url_for()` adları) ve başka hiçbir dosyanın kullanmadığı view ve şablonları bildirir; veritabanı görünümü her seed dosyasının eklediği satırları sayar. Döngü koruması kod bloğu taslağı yazan modeli artık kesmez; önceki turdan aynen tekrarlanan düşünce durdurulur; yerinde sayan düşünce plan olarak sonraki tura taşınmaz; görev kaydı yalnız yapılacaklar listesi varken "bunların hepsi yapıldı" demez. Aynı bulut modelle aynı Flask görevinde ölçüldü: önce 25 dakikada hâlâ 8 aşamanın 2.'sindeydi; sonra 15,7 dakikada 8/8 aşama, bağımsız yeniden çalıştırmada 12/12 test geçti.
- **Aşama kontrolleri:** başlatılan sunucunun ilk sayfası istenir; Sunucu aşaması yalnız sayfa hatasız ve boş olmayan yanıt verince doğrulanmış sayılır, başlatma sonucunda HTTP kodu görünür.
- **Kodlama ajanlarıyla App Factory:** Codex CLI, Claude Code ve Antigravity CLI fabrikanın sekiz aşamasını izler; görev klasöründe açık bıraktıkları sunucular Sunucular listesinde görünür ve sohbetle kapanır. Planın sınırı dolunca görev sıfırlanınca kendiliğinden devam eder. Canlı önizleme durmuş uygulamayı başlatır; Veritabanı düğmesi phpMyAdmin'e giriş yapar ya da SQLite'ı yeni tablo düzenleyicisinde açar (satır düzenleme, ekleme, silme, süzme, sıralama); `.md` dosyaları Kod, Önizleme ve Yan yana görünümleriyle açılır.
- **Sunucular ve pencereler:** sohbet ya da proje silinince sunucuları, PHP siteleri ve tünelleri durur, Sunucular listesi artık hiçbir sohbetin olmayanları göstermez; tüneller uygulamayla kapanır, artakalanlar sonraki başlatmada kapatılır; kapanan uygulama pencere sürecini geride bırakmaz; Antigravity'nin otomatik güncelleyicisi artık konsol penceresi yakıp söndürmez (gizli güncelleme günde bir kez çalışır).
- **Düzeltmeler:** sohbet başlıkları her zaman ilk mesajınızdan gelir; önizleme adreslerinden fazladan işaretler atılır; Hugging Face görselleri modeli hâlâ sunan sağlayıcıyı kullanır ve uyarı basmaz; uygulamanın kendi Python ortamındaki paketler sürümlerine kilitlenir, ajanın `pip install` komutu uygulamayı bozamaz.

## v1.4.6 ile gelenler (mesajlara yanıt veren otomasyonlar, her dilde)

- **Mesaj geldiğinde tetikleyicisi:** bir akış, biri **Telegram** (Ayarlar > Bildirimler'deki bot; uzun yoklamayla okunur, genel adres gerekmez), **Discord** (bot anahtarı; gateway üzerinden okunur), **WhatsApp** (Cloud API web kancası), **SMS** (sağlayıcının gelen mesaj web kancası: Twilio, Vonage, Netgsm...) ya da herhangi bir **web kancası** (JSON ya da form; yanıt HTTP cevabında döner) üzerinden yazınca başlayabiliyor. Adımlar `{{trigger.text}}`, `{{trigger.name}}`, `{{trigger.from}}` ve `{{trigger.channel}}` değerlerini okuyor. Akış başına izin verilenler, anahtar kelimeler ve on dakikada en çok 30 çalıştırma. Uygulama kapalıyken bekleyen Telegram mesajları sonradan yanıtlanmıyor.
- **Yanıtla adımı:** gönderene aynı kanaldan cevap veriyor (Telegram yanıtı, Discord mesaj referansı, WhatsApp Cloud API, SMS sağlayıcısı, web kancasının cevabı, Twilio için TwiML). Çalıştır'a basınca tetikleyicinin örnek mesajı deneniyor ve yanıt gönderilmeden gösteriliyor.
- **Web kancası adresleri:** her akışın kendi gizli anahtarı var; adres tetikleyicide uzaktan kontrol tünelinin genel adresiyle ve kopyalama düğmesiyle gösteriliyor; tünel `/api/hooks/` yolunu telefon eşleştirmesi olmadan geçiriyor (koruma anahtarla). WhatsApp'ın doğrulama isteği aynı anahtarla yanıtlanıyor.
- **Ayarlar > Bildirimler > Gelen mesajlar:** Discord bot anahtarı, WhatsApp erişim anahtarı ve telefon numarası kimliği; bir akış Telegram'ı dinlerken "Sohbet kimliğini bul" dinleyicinin gördüğü sohbetleri listeliyor.
- **Şablonlar:** müşteriye otomatik yanıt (yapay zekâ adımı işletme bilgilerinizden `needs_human` alanlı JSON ile yanıtlıyor; şikâyet ya da iade bildirimle size aktarılıyor), Telegram asistanı (web araması + yanıt) ve mesajla bilgisayar durumu ("durum" → sistem bilgisi → özet → yanıt). Şablon adları, açıklamaları ve adım başlıkları sekiz dilde.
- **Uygulamanın dilinde otomasyonlar:** modeller için İngilizce yazılmış araç açıklamaları ve argüman ipuçlarının artık sekiz dilde insanlar için kısa metinleri var; düzenleyicinin sorunları, sıkı denetimin mesajları ve çalıştırma hataları (model yok, boş yanıt, bozuk JSON, boş başvuru...) uygulamanın dilini izliyor; yapay zekâ adımları ve cümleden taslaklar o dilde yazıyor.
- **Düzenleyici onarımları:** adımın aracını değiştirmek, yeni aracın da sahip olduğu argümanları koruyor (araştırma sorgusu `fetch_url`'e geçince kayboluyor ve "fetch_url needs 'url'" kalıyordu); sorunlar adımın kimliği yerine başlığını söylüyor; iki kez bulunan sorun bir kez listeleniyor.
- **Canlı denetlendi:** model olarak Claude Code (haiku) ile yalıtılmış bir uygulama: web kancası bir kargo sorusunu 2,4 sn'de yanıtı cevabında vererek yanıtladı, bir şikâyet "yetkili gerekli" dalına girip bildirim gönderdi, yanlış anahtar 404 aldı, izin listesi dışındaki gönderen hiçbir şey başlatmadı ve mesaj tetikleyicisi olmayan yanıt adımı okunur bir sorunla reddedildi.

## v1.4.5 ile gelenler (WSL adımı yeniden kuruyor)

- **WSL adımı yeniden çalışıyor:** WSL 2 çekirdeğinin güncellenmesi gerektiğinde sihirbazın planı Ubuntu'yu yoklarken hatayı görüyor ("WSL 2 için çekirdek bileşenine yönelik bir güncelleştirme gerekir"), adımı uyarı olarak işaretliyor ve hiç çalıştırmıyordu; bu yüzden adımın kendi `wsl --update` komutu hiç gelmiyordu (sonra SearXNG adımında geliyordu). Artık adım çalışıyor: önce çekirdek güncelleniyor (yönetici izni), sonra Ubuntu, Apache, PHP, MySQL ve phpMyAdmin kuruluyor. Başka WSL hataları yine uyarı olarak gösteriliyor. Plan ve adım bu hatanın kendisiyle, WSL'ye dokunulmadan çalıştırılarak denetlendi.
- **v1.4.4 dahil:** v1.4.4 ayrı yayımlanmadı; değişiklikleri aşağıda ve bu sürümle geliyor.

## v1.4.4 ile gelenler (her yerde abonelik ajanları, uygulamaya dönen giriş, sabırlı tünel, tutarlı ilerleme)

- **Her model çağrısında CLI modelleri:** cümleden taslaklanan iş akışı, iş akışının model adımı, sohbet başlıkları ve özetler, yardımcı ve planlayıcı modeller artık Codex CLI, Claude Code ya da Antigravity CLI seçildiğinde o programla çalışıyor: programın boş bir geçici klasörde salt okunur tek çalıştırması (`external_agents.ask`, program başına aynı anda iki). Önceden bu çağrılar böyle bir sağlayıcısı olmayan API yönlendiricisine gidiyordu: "Unknown provider: claude-code" ve iş akışı penceresinde "Internal Server Error". Bu bilgisayarda ölçülen: kısa bir JSON yanıtı için Claude Code (Haiku) 2,4 sn, Codex CLI 5,3 sn, Antigravity CLI 4,0 sn; cümleden iş akışı taslağı 6,7 sn (Claude Haiku) ve 23 sn (Antigravity).
- **Okunur hatalar:** iş akışı taslağında başarısız olan model "Internal Server Error" yerine kendi mesajını gösteriyor (yanlış model adı, kota, giriş).
- **Takımlar ve Çoklu ajan modu:** ajan alanı bir abonelik ajanının model kimliği olan parça (`claude-code:...`, `codex-cli:...`, `antigravity-cli:...`) ve kendi modeli abonelik ajanı olan sohbetten başlayan takım, görev klasöründe o programa gidiyor (`team.external_of`); önceden havuz koduna gidip aynı şekilde düşüyordu.
- **Uygulamaya dönen giriş:** Antigravity giriş sekmesini Windows üzerinden kendisi açıyor (`rundll32 url.dll`, `BROWSER` değişkenine bakmıyor), bu yüzden uygulama o sekmeyi taşıyamıyor ve sekme programın İngilizce "Sign-in complete" sayfasında kalıyordu. Artık program bitince uygulama kendi sonuç sayfasını bir pencerede gösteriyor; "Kodla giriş yap" ise sekmeyi uygulamadan açıyor (tıklamanın içinde, açılır pencere olarak engellenmesin diye) ve sonunda uygulamanın sayfasına taşıyor. MCP OAuth ve Google Workspace girişleri zaten uygulamanın sayfasında bitiyor. Fikirler Antigravity CLI ve Codex CLI'ye danışıldı; ikisi de bu akışta birleşti.
- **Cloudflare'i bekleyen tünel:** yeni hızlı tünel adları şu an ancak 4-8 dakika sonra yayınlanıyor (cloudflared sorun #1835). 2,5 dakikadan sonra adres "henüz doğrulanmadı" olarak gösteriliyor ve kontrol arka planda 20 dakika sürüyor; sayfa ne kadar beklendiğini gösteriyor ve açıldığında haber veriyor. Kontrol iki DNS-over-HTTPS çözücüsüne sırayla soruyor ve verdikleri adrese adı TLS'te (SNI) vererek gidiyor; böylece bu bilgisayarın önbellekteki "böyle bir ad yok" yanıtı işe karışmıyor. 10 dakikada DNS kaydı çıkmayan ad için bir kez yeni tünel açılıyor. Canlı ölçüm: yeni bir adres 2 dk 45 sn'de "henüz doğrulanmadı" olarak göründü ve yeniden başlatma olmadan 5 dk 45 sn'de kendiliğinden açıldı; eski kontrol 2,5 dakikada durmuştu.
- **Tutarlı sihirbaz ilerlemesi:** yüzde, geçen sürenin geçen süre artı kalan süreye oranı; çubuk, yüzde ve kalan süre hep aynı şeyi söylüyor ve geri gitmiyor. Biten adımlar kalan adımların beklenen süresini ölçekliyor; daha kısa tahmin hızlı, daha uzun tahmin yavaş benimseniyor.
- **Sekiz dilde metinler:** yeni tünel ve giriş metinleri uygulamanın sekiz dilinin hepsinde.

## v1.4.3 ile gelenler (tek tek kodlama ajanları, doğru indirme ilerlemesi, sekiz uygulama dili)

- **Ayrı modül olarak kodlama ajanları:** Codex CLI, Claude Code ve Antigravity CLI sihirbazda, konsol kurulumunda ve Ayarlar > Modüller'de üç ayrı modül; her biri tek başına kuruluyor (önce npm, olmazsa winget) ve kaldırılıyor. `AIIQ_MODULES=agents` hâlâ üçünü birden demek.
- **Masaüstü uygulamasıyla gelen ajanlar:** bir masaüstü uygulamasının içinde gelen CLI (ChatGPT içinde Codex, Claude uygulamasında Claude Code, kendi masaüstü uygulamasında Antigravity) kurulu görünüyor, "X uygulamasıyla geliyor" rozeti ve neden oradan kaldırılamadığını anlatan bir satırla: silinirse o uygulama bozulur, uygulama kaldırılınca o da gider. Masaüstü kopyası yoksa ajan eklenip kaldırılabiliyor.
- **Gerçekten kaldıran kaldırma:** ajan geldiği yere göre kaldırılıyor: npm ise `npm uninstall`, winget ise `winget uninstall --force` (artık "değiştirilmiş" taşınabilir paket reddedilmiyor), ardından kalan klasörü, PATH girdisi ve bağlantısı; Claude Code'un kendi kurulumcusunun dosyaları da. Ayarlar ve oturumlar kalıyor. Kalan kopyalar yerleriyle bildiriliyor.
- **Sihirbaz:** ilk kurulumda kurulu modüller soluk, işaretli ve kilitli; modül yöneticisinde normal görünüyor, işareti kaldırılınca kaldırılmak üzere işaretleniyor (üstü çizili). Bir modülü işaretlemek ihtiyaç duyduklarını da işaretliyor (SearXNG Docker'ı seçiyor), işaret kaldırmak ona bağlı olanları da işaretliyor ve bir satır neyin neden eklendiğini söylüyor. Kısa bir yardım satırı iki sayfayı da anlatıyor.
- **Doğru indirme ilerlemesi:** sayaç her aracın bildirdiği baytları topluyor (pip'in kendi ilerlemesi, winget, docker katmanları); bir araç hiçbir şey yazmazsa ağ sayacına dönüyor, o da adımın boyutuyla sınırlı. Toplam tahminin ötesine büyümek yerine gerçek boyutları izliyor (1,9 GB, 3,9 GB görünüyordu). O anki adım kendi baytlarını, indirilen paketi ve Python paketleri için "n / t paket" gösteriyor; kalan süre her adımın kalanından ve ölçülen hızdan hesaplanıyor ve düzgünce geri sayıyor.
- **Docker ile SearXNG:** Docker kuruluysa SearXNG Docker'a kuruluyor, sihirbaz Docker motorunun açılmasını bekliyor ve eksik WSL 2 çekirdeği ("WSL 2 çekirdek dosyası bulunamadı") hata vermek yerine önce `wsl --update` ile (yönetici izniyle) güncelleniyor; dağıtımlar ve verileri yerinde kalıyor.
- **Sekiz uygulama dili:** uygulama Türkçe ve İngilizceye ek olarak Almanca, Fransızca, Portekizce, Arapça, Japonca ve Çince ile geliyor: arayüzün bütün metinleri (her dilde 3.030, yer tutucular denetlendi) ve 41 ajan ile becerinin başlık ve açıklamaları; kurulum sihirbazı yedi dilinin yanına Almancayı ekliyor.
- **Sağdan sola Arapça:** Arapçada (ve sonradan eklenen her sağdan sola dilde) uygulamanın tamamı aynalanıyor: kenar çubuğu sağda, metin, menüler, kartlar ve oklar ters yönde. Kod, terminaller, düzenleyiciler, dosya yolları, video zaman çizelgesi, iş akışı tuvali ve çizim alanı soldan sağa kalıyor; Arapça metnin içindeki İngilizce bir yanıt ya da dosya adı kendi yönünü koruyor. Dilin yönü ilk çizimden önce ayarlanıyor, sayfa bir an bile yanlış yöne dönmüyor.
- **Temiz zip:** kurulu bir kopyanın kaldırıcısı (`unins000.exe`, `unins000.dat`) hiçbir zaman girmiyor.

## v1.4.2 ile gelenler (kurulum paketleri, kurulum sihirbazı, modül yöneticisi, kodlama ajanları canlı ölçülüyor)

- **Tek tıkla kurulum paketleri:** `python packaging/build.py` temiz sürümden tüm paketleri derler: Windows `AI-IQ-300-Setup-<s>.exe` (Inno Setup; kullanıcıya özel `%LOCALAPPDATA%\Programs\AI IQ 300`, yönetici izni yok, Başlat menüsü / masaüstü kısayolları, sonunda kurulum sihirbazını açar; kaldırıcı çalışan uygulamayı durdurur ve sohbetleri, anahtarları ve modelleri silmeden önce sorar), Linux `ai-iq-300_<s>_all.deb` (`/opt/ai-iq-300`, `ai-iq-300` komutu ve menü girişi; uygulama `~/.local/share/ai-iq-300` klasöründen çalışır) ve `AI-IQ-300-<s>-linux.run` (her dağıtım, root gerekmez), macOS `AI IQ 300.app` içeren `AI-IQ-300-<s>.dmg` / `.pkg`. GitHub Actions hepsini sürüm etiketinde derler.
- **Kurulum sihirbazı:** `install.bat`, `./install.sh` (masaüstlü Linux) ve `install.command` (macOS) Python 3.12'nin olduğundan emin olup adım adım bir sihirbaz açıyor (yalnız standart kitaplık, `setup_kit/wizard/`); Türkçe, İngilizce, Japonca, Çince, Arapça (sağdan sola), Portekizce ve Fransızca: hoş geldiniz ve sistem denetimi, gerekli araçlar, özellikler, özet, kurulum, ilk adımlarla bitiş. Konsol kurulumuyla aynı adımları çalıştırıyor (`installer.build_plan`), ikisi hep aynı şeyi söylüyor.
- **Zorunlu araçlar ve seçmeli ffmpeg:** Git, GitHub CLI ve Node.js + npm sihirbazın kurduğu tek zorunlu adım (winget / Homebrew / apt, dnf, pacman, zypper; Linux'ta parola terminalde bir kez soruluyor); ffmpeg artık seçmeli Medya modülü.
- **Gerçek ilerleme:** indirilen / toplam, hız ve kalan süre ağ bağdaştırıcılarının gerçekten aldığı baytlardan (Windows ve macOS'te netstat, Linux'ta /proc/net/dev) ve her adımın ölçülen payından geliyor; her adımın kendi çubuğu var, günlük bir tık uzakta. Yarıda kalan kurulum kaldığı yerden devam ediyor.
- **Modül yöneticisi:** Ayarlar > Modüller zorunlu araçları sürümleriyle ve her modülü açık / kapalı olarak gösteriyor (ses paketleri sayılıyor), kaynak `installer.py --status-json`; "Modül yöneticisini aç" aynı sihirbazı yönetici kipinde başlatıyor (yalnız 127.0.0.1, her çalışmada bir token). Çalışan uygulamayı yeniden derlemiyor, konsol kurulumunun devam seçimlerini koruyor ve yönetici izni isteyen modülden önce onay soruyor. Video stüdyosu (ffmpeg) ve PHP sunucuları (WSL) modülleri eksikse bunu söylüyor ve yöneticiyi açıyor.
- **Konsol kurulumu:** `AIIQ_CONSOLE=1` ile ya da soru sormadan (`AIIQ_PROFILE`, `AIIQ_MODULES`) duruyor; her parça için modül seçici, SearXNG, Docker ve JDK kaydıyla, bulunan parçalar işaretli ("bu bilgisayarda var", "kaldırılmış", "JDK kurulu ama Windows PATH'inde değil").
- **Kodlama ajanları canlı ölçülüyor:** bağlam ölçeri tur bitene kadar 0'a düşmek yerine turu izliyor (Claude Code ve Antigravity akışlarından, Codex 3 sn'de bir oturum kaydından); okuma hızı (1K yeni token başına ms) her isteğin bekleyişinden öğreniliyor ve adım başlığı ajan yazarken saniyedeki tokeni gösteriyor.
- **Kodlama ajanlarına çalışma belleği:** sohbetin çalışma belleği uygulamanın kendi modellerine gittiği gibi Codex CLI, Claude Code ve Antigravity CLI'ya da gidiyor; yalnız değiştiğinde yeniden.
- **Sistem bilgisinde uygulamanın JDK'sı:** `software_info` uygulamanın kendi JDK 21, Gradle ve Android SDK'sını listeliyor; önceden model yalnız PATH'teki Java 8'i görüyordu.
- **Veri dosyasından Excel:** make_doc CSV'den (ayırıcıyı kendisi buluyor) ve BOM'la yazılmış JSON'dan tablo kuruyor, Excel'in kabul etmediği denetim karakterlerini atıyor (bir sohbetin raporu bunlarda üç kez düşmüştü).
- **Kodlama ajanı turundan sonra temiz git durumu:** uygulamanın `.session/` ve `.aiiq/` klasörleri, uygulamanın kendi komut aracının yaptığı gibi turdan önce ve sonra deponun yerel hariç tutma listesine yazılıyor; CLI ajanının turu `git status`'u kirli bırakıyordu.
- **Başlatma eski uygulamayı kapatır:** `run.bat` / `run.sh` (ve sihirbazın Başlat düğmesi) portu hâlâ tutan bir AI IQ 300'ü kapatır: yalnız başlatıcının bildiği bir anahtarla (`data/app_control.json`) durması istenir, durmazsa PID'si ile kapatılır; eski sürüm `/api/health` yanıtından tanınır. Porttaki başka bir programa dokunulmaz, portu söyleyen bir ileti çıkar. Sihirbaz bitince kurulum konsolu kendiliğinden kapanır.
- **Büyük indirmelerde sihirbaz ilerlemesi:** Windows'un verdiği bayt sayacı 4,29 GB'ta 0'a döner; yoğun bir bilgisayarda 600 MB'lık indirme "0 MB" ve hızsız görünüyordu. Sayaç artık ölçüm ölçüm toplanıyor; yüzde yazmayan bir program (winget) aldığı bayt kadar ilerliyor.
- **Modül yöneticisi yalnız yeniyi kurar:** kurulu modüller işaretli durur, adımları yeniden çalışmaz (kodlama ajanlarını eklemek ffmpeg, PHP, sesler, mobil, JDK kaydı ve Docker'ı yeniden çalıştırıyordu).
- **Modül kaldırma:** yöneticide kurulu bir modülün işaretini kaldırıp onaylayın. Ses paketleri, yerel sesler, llama.cpp ve uygulamanın kurduğu Android parçaları veri klasöründen silinir; ffmpeg, PHP, Docker ve kodlama ajanları winget / npm (macOS'ta brew) ile kaldırılır; SearXNG'nin kapsayıcısı ya da WSL'deki klasörü silinir. Çekirdek, gerekli araçlar ve WSL Ubuntu (veritabanlarınız) orada hiç kaldırılmaz.
- **Kodlama ajanları:** 60.000 karakteri aşan araç sonucu sohbet klasörüne (`.aiiq/tool-results/`) kaydedilir, ajan başını ve yolunu alır; `make_doc` görevden önce var olan bir dosyayı siz adlandırmadıkça ezmez (`rapor-2.xlsx` olarak kaydeder); ajan bir programı kurduktan ya da kaldırdıktan sonra bir kez denetler; sohbet geçmişi notu ham isteği değil, görevin sonucunu yazar; araç şemalarında yalnız seçenek listesini tekrar eden parametre metinleri çıkarıldı.
- **Kodlama ajanları kurulu görünür:** modül listesi ve sihirbaz Codex CLI, Claude Code ve Antigravity CLI'dan hangilerinin bilgisayarda olduğuna bakar (hep eksik, 150 MB görünüyorlardı).
- **Giriş sonuç sayfası:** uygulamanın kodlama ajanı için açtığı giriş sekmesi uygulamanın kendi dilindeki sayfasında bitiyor.
- **Bu bilgisayarda SearXNG:** Docker çalışıyorsa Docker'a, değilse WSL2 Ubuntu servisi olarak kuruluyor, kendi çözümleyici listesiyle (WSL'in DNS vekili 0 sonuç döndürüyordu); Ayarlar > Web araştırması > SearXNG durumu, kurulumu, güvenli aramayı, dili, zaman aşımlarını, DNS'i ve 258 kaynağın her birini yönetiyor. SearXNG ve anahtarlı API'ler ana arama grubu; DDGS, DuckDuckGo / Bing sayfaları ve Wikipedia hata, zaman aşımı ya da 5'ten az sonuçta devreye giriyor.
- **Senkronize etmeden Claude Code kotası**, uygulamanın Python'u ve araç zinciriyle çalışan kodlama ajanları, artık boş bitmeyen Antigravity salt okuma çalışmaları, yalnız yanıt verdiğinde hazır gösterilen uzaktan kontrol tüneli ve artık tüm ekrana yayılmayan pencereler.
- 1149 test geçiyor.

## v1.4.1 ile gelenler (abonelik ajanları tam senkron: seçici, çaba, resimler, sıkıştırma)

- **Kapalıysa görünmez:** Sağlayıcılar'da kapatılan bir abonelik ajanı (Codex CLI, Claude Code, Antigravity CLI) model seçiciden ve kota ekranından hemen kalkıyor, kotası da okunmuyor; yeniden açılınca sayfa yenilenmeden geri geliyor.
- **Seçicide bütün özellikler:** bu modeller artık bulut modelleri gibi araç, görsel, düşünme ve bağlam penceresini gösteriyor (Codex'in kendi değerleri; Claude Code 1M, Haiku / Sonnet / Opus 5.5 takma adları için kendi `modelUsage.contextWindow` değerinden ölçüldü; bir çalışmanın bildirdiği pencere model başına saklanıyor). Bağlam göstergesi aynı satırı okuyor, mesaj kutusunun altındaki düğme de aynı pencereyi gösteriyor.
- **Çaba, bütün seviyeler:** Çaba menüsü programın sunduğu bütün seviyeleri gösteriyor (Codex `ultra`'ya, Claude Code ve Antigravity `max`'a kadar; `--help` çıktılarıyla aynı) ve çalışmaya iletiyor; yeni etiketler Çok yüksek / En yüksek / Ultra.
- **Resimler:** eklenen resimler ajanlara ulaşıyor: Codex `-i` ile alıyor, Claude Code ve Antigravity sohbet klasöründeki kopyayı açıyor (ölçüldü: üçü de bir resimdeki sayıyı ve rengini okudu, 5-12 sn).
- **Sıkıştır ajanın kendi oturumuyla çalışıyor:** Claude Code oturumunu kendi `/compact` komutuyla sıkıştırıyor (yazdırma modunda, aynı oturum); Codex ve Antigravity'nin yazdırma modunda sıkıştırması yok (`/compact` düz metin olarak gitti, ölçüldü), bu yüzden program sohbetin özetini yazıyor, bu sohbetin özeti oluyor ve sonraki mesaj bu özet ve sonraki mesajlarla yeni bir oturum açıyor. Uygulama üzerinden ölçüldü, bilgi her seferinde korundu: Claude Code 33,3K -> 29,9K token (5,3 sn), Codex 18,3K -> 15,7K (10,7 sn), Antigravity 16,7K -> 11,5K (6,6 sn).
- **Antigravity çıkışı:** **Çıkış yap** Antigravity'nin bu bilgisayardaki kendi penceresini açıyor; orada `/logout` çıkış yapıyor (çıkış komutu yok).
- 1149 test geçiyor.

## v1.4.0 ile gelenler (Antigravity CLI, kurulumun yüklediği üç kodlama ajanı, MCP ile uygulamanın tamamı)

- **Antigravity CLI (Google, `agy`):** Codex CLI ve Claude Code'un yanında üçüncü abonelik ajanı. Google'ın kurucusunun ya da winget'in koyduğu yerde bulunuyor; alt ajan (`external_agent agent=agy`), Çoklu ajan ekip üyesi ve sohbetin ana modeli (`antigravity-cli:<model>`, girişin sunduğu Gemini modelleri) olarak çalışıyor; `stream-json` olaylarından (yazı, araç adımları, kullanım) okunuyor ve `--conversation` ile sürüyor. Girişi yalnızca kendi ekranında yapılıyor: **Giriş yap** bu bilgisayarda bir pencere açıyor (telefondan ya da tünelden olmuyor). MCP listesi kendi dosyası olduğu için uygulamanın sunucusu oraya bir kez ekleniyor (`agy mcp add aiiq ...`) ve görevin köprü portunu ve anahtarını ortamdan alıyor; terminalde elle açılınca aracı olmuyor.
- **Kurulum ajanları yüklüyor:** installer.py'de her profilde olan yeni bir adım, eksikse Codex CLI'yi (`OpenAI.Codex`), Claude Code'u (`Anthropic.ClaudeCode`) ve Antigravity CLI'yi (`Google.AntigravityCLI`) üreticilerinin kendi winget paketleriyle kuruyor; kurulu olanlara dokunmuyor. Giriş uygulamada kalıyor.
- **MCP ile uygulamanın tamamı:** köprü artık üç programa da yalnızca eksik olanları değil, bu uygulamanın bütün araçlarını veriyor: sohbetin yapılacaklar listesi (`todo`), yetenekler (`use_skill`), korumalı dosya araçları, İşlemler panelindeki komut ve sunucular, proje haritası, model havuzu ve ekipler, diğer kurulu ajanlar (yalnız `need_tools` dışarıda). İlk mesaj kullanıcının kurallarını (Ayarlar + `AIIQ.md`), proje / sohbet hafıza notlarını ve yetenek listesini de taşıyor; mesajdaki `/yetenek` ve `@ajan` yönergelerini ekliyor. Araç çağrıları 60 dakikaya kadar sürebiliyor (önce 15).
- **Her planın kotası, senkron:** Claude Code abonelikte artık 5 saatlik ve haftalık kullanımını gösteriyor (`rate_limit_event`'ten; ikisini `unifiedWindows` taşıyor); Antigravity haftalık kullanımını `agy usage`'dan gösteriyor (bildirdiği tek pencere). Kotalar'da her abonelik ajanının, uygulamanın istek / token sınırları yerine kullanılan payı ve sıfırlanma zamanını gösteren ilerleme çubukları var; Codex (kendi oturum günlüklerinden, bu yüzden uygulama dışındaki kullanımı da sayılıyor) ve Antigravity ekran her yenilendiğinde (en çok dakikada bir) yeniden okunuyor, Claude Code her çalışmasından sonra ve **Senkronize et** ile (kota gelir gelmez durdurulan tek kelimelik bir istek). Seçici ve kota kartları onları Bulut yerine **Abonelik** diye etiketliyor; bir giriş ya da çıkış (terminalde yapılanı da, 5 dakikada bir denetleniyor) seçiciyi yeniden yüklemeden güncelliyor.
- **Canlı ölçüldü** (geçici veri, kullanıcının kendi girişleri): bu uygulamanın tarayıcı denetimiyle ana model; Codex 24,4 sn (kota %0 / %3), Claude Code Haiku 10,6 sn (%22 / %93), Antigravity Gemini 24,3 sn (hafta %6); Codex tek görevde `todo` (4 çağrı), `use_skill`, `stock_photo`, `web_screenshot` ve `remember` kullandı (116 sn). Birlikte çalışma: Codex → Claude incelemesi → düzeltme 31,8 sn, Claude → Codex incelemesi → düzeltme, Claude → Antigravity incelemesi → düzeltme 32,3 sn; Antigravity devam sorusunu kendi oturumundan 12,3 sn'de cevapladı. 1149 test geçiyor.

## v1.3.7 ile gelenler (ana model olarak Codex CLI ve Claude Code, MCP ile bu uygulamanın araçları, uygulamadan giriş)

- **Ana model olarak:** oturum açılınca Codex CLI ve Claude Code model seçicinin grupları oluyor (`codex-cli:<model>`, `claude-code:<model>`). Görev o programın kendi döngüsünde, sohbetin klasöründe, kullanıcının aboneliğiyle çalışıyor; komutları, dosya değişiklikleri ve canlı yazısı sohbetin adımları olarak görünüyor, Durdur onu durduruyor, sonraki mesaj konuşmayı yeniden göndermek yerine programın kendi oturumundan sürüyor (`codex exec resume`, `claude --resume`). Diğer bütün modeller eskisi gibi çalışıyor: yeni yola yalnızca bu iki kimlik giriyor.
- **MCP ile bu uygulamanın araçları:** böyle bir görev sürerken uygulama 127.0.0.1 üzerinde bir köprü açıyor (rastgele port ve anahtar) ve programa küçük bir stdio MCP sunucusu veriyor: gerçek tarayıcı, `browser_check`, `make_doc`, görseller, web araştırması, harita, ses, kullanıcının MCP servisleri ve hafıza burada, sohbetin adımları olarak çalışıyor. Programın kendi dosya ve kabuk araçları ikinci kez verilmiyor. Claude Code'un izin soruları bu uygulamanın onay kartına geliyor ve sohbetin erişim moduna uyuyor; Codex'te erişim modu kendi korumalı çalışma ayarına çevriliyor.
- **Uygulamadan giriş / çıkış:** Ayarlar > Sağlayıcılar > Abonelik ajanları programın kendi girişini başlatıyor. Bu bilgisayarda tarayıcı açılıyor; telefondan ya da başka bilgisayardan (uzaktan kontrol, tünel, yerel ağ) Codex bir bağlantı ve tek kullanımlık kod, Claude Code bir bağlantı ve sayfanın verdiği kod için bir kutu gösteriyor. Şifre yalnızca OpenAI'nin / Anthropic'in sayfasına yazılıyor; oturum dosyaları hiç okunmuyor. Oturum açıkken yeni giriş önce soruyor.
- **Token, bağlam ve kota:** her cevabın altındaki uygulama notu girdi / önbellek / çıktı tokenlarını ve bağlamın doluluğunu veriyor; Codex'te plan kotası (5 saat ve hafta), Claude Code'da bildirdiği maliyet de var (API anahtarında not plan kotası olmadığını söylüyor). Bu çalışmalar Kotalar'a (plan satırıyla) ve Model performansı'na (ilk token, tur süresi, yazma hızı) da sayılıyor.
- **Rehber:** yeni yazı "Abonelik ajanları: Codex CLI ve Claude Code" (TR / EN).
- **Canlı ölçüldü** (geçici veri): Codex gpt-6.1-sol bir sayfa yazıp bu uygulamanın tarayıcısıyla 19,6 sn'de doğruladı; Claude Code Haiku aynısını 9 sn'de yaptı; ikisi de devam sorusunu dosyayı yeniden okumadan kendi oturumundan cevapladı (6 sn / 4,5 sn); Claude Code `make_doc` ile PDF üretti (12,5 sn). Tarayıcı anlık görüntüleri tıklamadan sonra beklenen yazıyı gösteriyor. 1149 test geçiyor.

## v1.3.6 ile gelenler (ajan olarak Codex ve Claude Code, Çoklu ajan modu, havuzda ajan rolleri, API anahtarı bağlantıları)

- **Abonelik ajanları (Codex CLI · Claude Code):** bu bilgisayarda kurulu kodlama ajanları kullanıcının kendi aboneliğiyle ajan olarak çalışıyor. Ayarlar > Sağlayıcılar onları buluyor (yol, sürüm, programın bildirdiği oturum durumu), Codex'in modellerini kendi model önbelleğinden listeliyor (pencereleri ve düşünme seviyeleriyle 13 model; varsayılan kendi ayarından), Claude Code'un kısa ve tam model adlarını veriyor ve küçük bir istemle test ediyor. Yeni `external_agent` aracı onlara görev klasöründe iş veriyor: okuma (inceleme, ikinci görüş) ya da yazma (orada dosya değiştirir; Tam yetki dışında onay ister); beklenerek ya da arka planda (bitince sohbete haber verilir; her süreç gibi durdurulabilir). Oturum ve kimlik dosyaları hiç okunmuyor; ortamları bu uygulamanın ve üst oturumun değişkenlerinden temizleniyor. Kendi başına oturum açmamış Claude Code, Sağlayıcılar'da kayıtlı Anthropic API anahtarıyla çalışabiliyor.
- **Çoklu ajan modu (+ menüsü):** görevin üyeleri seçiliyor (havuz modelleri, Codex, Claude Code); ana model işi bölüyor, parçaları tek bir ekip çağrısıyla onlara veriyor (aynı anda yapılabilecekler paralel), sonra her raporu ve dosyayı kendisi kontrol ediyor. Bir ekip parçası artık onu kimin yapacağını söyleyebiliyor (`agent`: bir havuz modeli, `codex` ya da `claude`).
- **Havuzda ajan rolleri:** ayrı "Ajan modelleri" listesi kalktı: planlayıcı, kodlayıcı, hata ayıklayıcı ve test uzmanı havuz modellerinin etiketleri; bir ajan, rolünü taşıyan havuz modelinde çalışıyor (önce hızlı ve güvenilir olan). Etiketler model seçilince sağlayıcının model hakkında bildirdiklerinden (görsel, araç kullanımı, düşünme, pencere) ve ailesiyle adından doluyor, Otomatik ile yeniden dolduruluyor; eski bir rol ataması etiket olarak korunuyor.
- **Sağlayıcılar:** her bulut sağlayıcısında API anahtarının alındığı sayfaya bağlantı var. "Anthropic · Gateway" kaldırıldı (doğrudan Anthropic sağlayıcısı aynı işi yapıyor); Bedrock, Vertex AI ve Unbound "(LiteLLM)" olarak görünüyor ve anahtarlarının yerel proxy'nin kendi anahtarı olduğunu söylüyor.
- **Canlı ölçüldü** (ana model EVREN auto, havuz Claude Haiku 5.5 / Nemotron 3.5 Super 120B / DeepSeek V4.1 Flash): ask_model'i Haiku cevapladı; iki üyeli bir ekip iki sağlayıcıda paralel çalıştı (16 sn); Codex bir dosyanın iki hatasını da buldu, ana model düzeltip test etti; Claude Code arka planda docstring ekledi (18 sn), ana model bu sırada başka bir dosya yazdı; Haiku + Codex + Claude Code ile Çoklu ajan modu üç dosyalı bir sayfayı paralel yazdı (ekip 44 sn) ve tarayıcı denetimi beklenen sayıyı konsol hatası olmadan gösterdi. Test düğmesi: Codex 5,5 sn, Claude Code 3,0 sn.

## v1.3.5 ile gelenler (geri / ileri ve konsollu uygulama içi tarayıcı, tünelde önizleme, düzgün butonlar, açılışta ham anahtar yok)

- **Uygulama içi tarayıcı:** adres çubuğu sayfayı izliyor (bir bağlantıya tıklayınca ilk adres kalıyordu); geri / ileri (Alt+← / Alt+→ ile de), ilk sayfa, bulunulan sayfanın yenilenmesi, sayfa başlığı, yakınlaştırma (%50–150) ve döndürülebilen tablet / telefon çerçeveleri var. **Konsol** düğmesi sayfanın hata ve uyarılarını sayıyor, dosya ve satırıyla listeliyor (betik hataları, yüklenemeyen resim ve dosyalar, yakalanmamış promise'ler); her yeni sayfada boş başlıyor. Uygulamanın kendi sayfa sunucularının HTML sayfalara eklediği küçük bir betikle çalışıyor (`browser_bridge.py`); uygulamanın dışındaki sitelerde yalnızca adres ve yenileme kalıyor.
- **Tünelde ve telefonda önizleme:** "Tarayıcıda aç" bir `127.0.0.1` adresi veriyordu; telefonda ya da tünelden bu adres telefonun kendisi olduğundan sayfa boş kalıyordu. Uzak cihaz artık sayfayı uzaktan erişim adresi üzerinden alıyor (`/pv/<anahtar>/…`): çalışma klasörü sayfaları da yerel siteler de (bir geliştirme sunucusu, bir PHP sitesi); kök bağlantılar ve yönlendirmeler içeride kalıyor. Anahtar rastgele ve yalnızca eşleştirilmiş cihazlara veriliyor; sayfa korumalı alanda çalışıyor (uygulamanın API'sine erişemiyor) ve uygulamanın kendi portlarına bu yoldan ulaşılamıyor. Bilgisayarın kendisinde hiçbir şey değişmedi.
- **Butonlar:** dosya panelinin eylemleri (Tarayıcıda aç, Kod editöründe aç, İndir) birkaç satıra kırılıyordu; artık tek satırda kalıyor, panel daralınca birlikte ikinci satıra geçiyor. Dosya listesi sütunlarını ve araç çubuğunu pencerenin değil kendi genişliğine göre ayarlıyor: önizleme açıkken klasör ağacı kenara çekiliyor, filtreler artık kesilmiyor, boyut / tarih sığdığında görünüyor. Tüm görünümler, ayar sekmeleri ve pencereler masaüstü ve telefon genişliğinde (375 px) denetlendi: başka hiçbir buton ya da alan kırılmıyor veya ekrandan taşmıyor.
- **Açılışta dil:** uygulamanın metinleri ayarlar, projeler ve tüm sohbet listesinden sonra geliyordu; bu yüzden her açılışta ham anahtarlar görünüyordu (`new_chat`, `welcome_hi`) ve sunucu yanıt vermediği sürece kalıyordu. Dil artık ilk ve tek başına yükleniyor, sonraki açılış için saklanıyor (hemen çiziliyor); saklanmış kopya yoksa metinler gelene kadar kısa bir açılış ekranı görünüyor: hiçbir anda ham anahtar yok (saklanmış kopyayla ve kopyasız yenilemede ölçüldü).

## v1.3.4 ile gelenler (uzun bir indirme artık modelin süre sınırında öldürülmüyor; büyük dosyalar okunmadan önce tanınıyor)

Uygulamadaki gerçek bir görevden: TÜBİTAK'ın Bilge modelini Ollama'ya kurmak, 5,5 GB'lık bir dosya (Nemotron 3.5 Super 120B).

- **Çalışan indirme modelin süre sınırında öldürülmüyor:** model `curl` komutuna `timeout=600` verdi. Uygulamanın komut sınırından (300 sn) sonra komut arka planda sürdü, ama 600 sn kesin bir sınır olarak kaldı: indirme hâlâ veri alırken %89'da durduruldu ve modelin kaldığı yerden devam ettirmesi gerekti. Artık modelin sınırında hâlâ çıktı veren ya da dosyasını yazan bir iş arka plan işi olarak sürüyor (en fazla 6 saat); hiçbir şey yapmayan bir komut orada yine durduruluyor. Modelin sınırını aşan gerçek bir indirmeyle (bitti, dosyanın tamamı) ve boşta bekleyen bir komutla (sınırında durdu) denetlendi.
- **Büyük dosyalar hemen tanınıyor:** `fetch_url save=` önce sunucunun bildirdiği boyutu okuyor. 5,5 GB'lık bir dosya bir dakika okunuyor, 500 MB boşa gidiyor ve model yalnızca "larger than 500 MB" alıyordu; artık bir saniyeden kısa sürede duruyor, hiçbir şey indirilmiyor ve modele dosyayı nasıl alacağı söyleniyor: ilerlemesini gösteren, `notify` ile bir arka plan `curl` indirmesi. Açıklaması 500 MB sınırını söylüyor.
- **Büyük bir dosyanın bağlantısını okumak belleği doldurmuyor:** `save` olmadan bir sayfa okumak yanıtın tamamını belleğe alıp boyutuna sonra bakıyordu; uzantısı belli olmayan çok GB'lık bir dosyanın bağlantısı RAM'e giriyordu. Sayfalar artık 40 MB sınırıyla akış olarak okunuyor (5,5 GB'lık bağlantı: hemen durdu, bellekte 0 MB) ve model indirmeye yönlendiriliyor.
- **Adım neden başarısız olduğunu söylüyor:** çok büyük dosya, dosya yerine web sayfası döndüren adres ve durdurulan indirme için ayrı satırlar var; hepsi artık "sunucu hatası ya da erişim yok" demiyor.
- **Sunucu listesi:** bir arka plan işinin 6 saatlik üst sınırı artık "360 dk sonra kapanır" olarak görünmüyor; işin kendi kısa sınırı ve sunucularınki görünmeye devam ediyor.

## v1.3.3 ile gelenler (ilerlemesi görünen, iptal edilip kaldırılabilen GitHub içe aktarma; anahtarına uyan uzaktan kontrol ayarları; tünel üzerinden oturum açma geri dönüşleri)

Bağlantılar ve Uzaktan kontrol sayfalarının kullanımından çıkan düzeltmeler; her biri uygulamanın ayrı bir test kopyasında (kendi verisiyle), uzaktan olanlar gerçek bir Cloudflare tüneli üzerinden canlı denendi.

- **GitHub içe aktarma ilerlemesini gösteriyor:** bir deponun içe aktarılması arka planda çalışıyor ve satırında bir çubuk var: yüzde, aşama (sayma, indirme, çözme, dosya yazma), nesneler, boyut, hız ve geçen süre. İptal edilebiliyor; yarım inen klasör siliniyor. İptal önce yalnızca Git'in sarmalayıcı sürecini durduruyordu: asıl indirme sürüyor ve klasör silinemiyordu. Artık bütün süreç ağacı duruyor.
- **İçe aktarılan depolar:** satırda "İçe aktarıldı" yazıyor; Aç (projede sohbet başlatır) ve Kaldır var: yalnızca uygulamadan ya da indirilen dosyalarıyla birlikte. Diskten eklenmiş bir klasör hiçbir zaman silinmiyor. Liste içe aktarma ya da kaldırmadan sonra yerinde güncelleniyor; artık baştan yüklenip kaymıyor.
- **Uzaktan kontrol ayarları anahtarına uyuyor:** uzaktan kontrol kapalıyken Güvenlik ve ev dışından erişim (tünel) ayarları soluk ve değiştirilemez, tünel açılamaz. Uzaktan kontrolü kapatmak tüneli de kapatıyor ve bir sonraki açılışta tünel kapalı başlıyor. Tünel açılırken sayfa bunu söylüyor, sonra https adresini gösteriyor; kapanmış bir adres (cloudflared bittiyse) artık gösterilmiyor.
- **Tünel üzerinden oturum açma geri dönüşleri:** Bağlantılar sayfası uygulamanın bütün geri dönüş (callback) adreslerini listeliyor (Google OAuth, MCP OAuth). Tünel açıkken onun https adresi öneriliyor ve oturum açmada kullanılıyor (Google ve başka servisler https istiyor; telefon da ona ulaşabiliyor); "Yerel" bu bilgisayardaki adresi koruyor. Geri dönüşler uzaktan sunucunun eşleştirme denetiminin arkasındaydı ve reddedilecekti; artık eşleştirmesiz geçiyor ve yalnızca uygulamanın kendi başlattığı oturum açmayı tamamlıyor.
- **Telefondan tam erişim denetlendi:** tünel üzerinden Tam erişimle gönderilen görev komutunu soru sormadan çalıştırdı; varsayılan modda, "Uzaktan görevler onay istesin" ayarının dediği gibi telefonda onay bekledi.

## v1.3.2 ile gelenler (görevin yanında çalışan arka plan işleri; araştırma cevapları kaynaklarına göre denetleniyor; her sağlayıcıda ilk istekten itibaren istem önbelleği)

Gerçek bir görev (GitHub'da araştırma ve PDF rapor) ve Nemotron 3.5 Super 120B ile uygulamada yapılan canlı denetimler eksikleri gösterdi; her madde uygulamada ölçüldü.

- **Arka plan işleri:** uzun bir indirme, kurulum ya da derleme artık görevi bekletmiyor. Uygulamanın süre sınırını geçen ya da modelin `notify` ile başlattığı komut arka plan işi olarak sürüyor (en çok 6 saat). Görev bu sırada başka işe devam ediyor, gönderdiğiniz mesaj hemen işleniyor. İşi çalışan görev bitmiyor: bekliyor ve aynı görevde sonuçla devam ediyor. Yeni `process` aracı bir işin durumunu ve ilerlemesini gösteriyor ve onu bekliyor.
- **Durdur ve Devam et:** Durdur modeli durduruyor, arka plan işlerini değil (onları Süreçler panelinden durdurun). Sohbette "Devam et" ya da yeni bir mesaj hangi işin hâlâ çalıştığını öğreniyor; model indirmeyi yeniden başlatmak yerine onu bekliyor. Görevi hatayla bittikten sonra biten iş sohbeti uyandırıyor, sohbet kendiliğinden devam ediyor.
- **İlerleme çubuğu:** indirme ve kurulumlar inen / toplam boyut, hız, geçen ve kalan süreyle bir çubuk gösteriyor (curl, pip, wget, ollama satırları okunuyor). Çıktı vermeyen iş kayan şerit gösteriyor. Sohbet listesi çalışan işin yüzdesini sohbetin yanında gösteriyor; çubuk işi bekleyen göreve geçiyor.
- **Görev sırasındaki cevaplar:** bir görev çalışırken gönderdiğiniz mesajın cevabı (indirme sürerken web araması) adımlardaki bir not olarak kalmıyor, nihai cevabın parçası oluyor. Uzun canlı not kesilmek yerine sınırlı yükseklikte bir kutuda kaydırılıyor.
- **Tablolar ve uzun sonuçlar:** sorguyla okunan bir tablo başlığıyla bütün olarak geliyor, gruplu satırlar etiketleniyor. Uzun MCP ve JSON sonuçları girdi başına kısaltılıyor; hâlâ uzun olan sonuç sohbet klasörüne bütün olarak kaydediliyor ve model oradan okuyor. Kısmi okuma ne kadarının gösterilmediğini söylüyor; model bir şeye erkenden "kaynakta yok" demiyor.
- **Kanıt:** MCP ile okunan sayılar kanıt sayılıyor; modelin kendi önceki cevabı artık sayılmıyor. Tabloda ya da cümlede yanlış öğenin yanına yazılan bir sayı için kesin bir not çıkıyor.
- **Web araması** sorguya en iyi uyan sayfaları okuyor (sorgunun nadir kelimeleri daha ağır) ve bir görevde aynı adresi iki kez çekmiyor.
- **Sayfaların içindeki talimatlar:** web sayfaları, README'ler ve diğer araç sonuçlarındaki metin veridir; içindeki talimatlar uygulanmıyor, bildiriliyor.
- **Her sağlayıcıda istem önbelleği:** görevden göreve değişen kısım artık her sağlayıcıda sabit kısmın arkasına geliyor; görevin ilk isteği de önbellekten okuyor.
- **Daha az yanlış not:** istekteki bir adres (`.../x.html`) artık yapılacak dosya sanılmıyor; komutun portu indirdiği adresten okunmuyor; paralel çağrılarda araç süresi bir kez sayılıyor.

## v1.3.1 ile gelenler (teslim edilmiş bir sonucun üstünde yanlış "son komut başarısız" yok; uzun komutlar çalışırken kesilmiyor)

Gerçek bir görevden iki düzeltme: AI IQ 300'ü web'de ve GitHub'da araştırıp rakip analiziyle bir PDF rapor yazmak.

- **Yanlış "son komut başarısız" yok:** model daha fazla bağlam için `git clone` denedi; komut başarısız oldu, model okuduklarıyla devam etti ve doğrulanmış bir PDF yazdı. Uygulama yine de klonu "düzeltmesini" istedi, çıktı dosyasının bozuk olduğunu söyledi ve doğru yanıtın üstüne "son komut hâlâ başarısız" koydu. Yalnızca okunacak malzeme getiren başarısız bir komut (git clone / fetch / pull, curl, wget, Invoke-WebRequest, pip download ve benzerleri), iş başka yoldan teslim edildiğinde artık açık sayılmıyor; istek o klonu ya da indirmeyi kendisi istemişse sayılmaya devam ediyor. Not artık bakmadan bozuk çıktı dosyası iddia etmiyor.
- **Uzun komutlar çalışırken kesilmiyor:** modelin bir komuta koyduğu süre sınırı (`timeout="60"`) artık yumuşak. Klasörüne hâlâ yazan ya da çıktı veren bir komut, uygulamanın komut sınırına (varsayılan 300 sn) kadar her seferinde 15 sn daha alıyor; hiçbir şey yapmayan bir komut yine modelin sınırında bitiyor. 41 MB'lık bir deponun sığ `git clone`'u 60 sn'de kesiliyordu; artık yaklaşık 100 sn'de bitiyor. Windows'ta yazılmakta olan bir dosyanın boyutu dosyanın kendisinden okunuyor, çünkü klasör listesi eski boyutu tutuyor.

## v1.3.0 ile gelenler (güvenilirlik düzeltmeleri; 429 beklemeleri sunucuya uyuyor)

Bu sürüm güvenilirlik düzeltmeleri getiriyor. Ayrı yayınlanmayan v1.2.0'ın (aşağıda) hepsini de içeriyor.

- **Araç çağrıları artık kaybolmuyor:** karışık biçimde yazılan, çıplak bir `<tool>` etiketine sarılan ya da çalışan çağrıların yanında gönderilen bir çağrı atılmak yerine çalıştırılıyor; atılan bir çağrı yanıta dönüşmek yerine bildiriliyor. Birkaç satırlık komutla `shell="python"` komut olarak çalışıyor.
- **Adım sınırına varan koşu bir yanıtla biter:** sessizce durmak yerine yapılanı ve kalanı bildiriyor. Sağlayıcı tekrarları (429, 503, kopan akış) artık adım harcamıyor.
- **Hata testleri başarısızlık değil:** bilerek hatayla çıkan bir komut (kötü girdiyle denenen bir CLI) artık başarısız komut sayılmıyor ve hata ayıklama turu başlatmıyor. Çok bloklu bir düzenlemede sonraki blok önceki bloğun metnini yeniden yazınca düzenleme yapılmış sayılıyor. Uygulamanın kendi denetleyicisi bakamadığında (Pillow / ffprobe yok, dosya çok büyük) iş yine "bitmedi" sayılmıyor.
- **Verilen dosyalarda daha güvenli çalışma:** var olan bir dosya değiştirilmeden önce okunuyor, verilen test dosyaları geçsin diye değiştirilmiyor ve teslim edilen veri dosyalarında test verisi bırakılmıyor.
- **Çalışırken kod denetimi:** kullanılmayan importlar ve diğer ruff bulguları iş bittikten sonra değil, sürerken söyleniyor; güvenli otomatik düzeltmesi olan ruff bulguları elle düzenleme yerine `ruff --fix` ipucu alıyor.
- **Bulutta istem önbelleği:** geçmiş yalnızca gerektiğinde kısaltılıyor, böylece sağlayıcının istem önbelleği çalışmayı sürdürüyor. 120B, bütün görevler geçerken düzeltmelerden önceki kadar girdi tokeni kullandı. İstemdeki yetenek listesi daha kısa.
- **Belgeler:** bir raporun başlığı kapak tablosunun hücresi değil, yeniden gerçek bir Heading 1. İngilizce "word" kelimesi ("word frequency") artık Word belgesi sanılmıyor: uygulama bir modelden kimsenin istemediği bir `.docx` üretmesini istemişti.
- **PHP eklentileri:** mbstring, intl, curl, zip, openssl ve diğer paketli eklentiler uygulama ve kurulum aracıyla açılıyor (sizin `php.ini` dosyanızın yanında bir tarama klasörü; dosyanın kendisi hiç değişmiyor).
- **PowerShell:** tırnak ya da `$` içeren `php -r "..."` ve `node -e "..."`, `python -c` gibi çalışıyor. Türkçe bir sistemde Türkçe büyük / küçük harften (`İ`, `ı`) kaynaklanan bir hata `Locale.ROOT` / `InvariantCulture` notu alıyor.
- **429 beklemeleri sunucuya uyuyor:** "çok fazla istek" sonrasında uygulama tam sağlayıcının söylediği kadar bekliyor (Retry-After, hız sınırı sıfırlama başlıkları) ve bunu geri sayım olarak gösteriyor. Süre söylemeyen bir sağlayıcı (NVIDIA) için, yine 429 alan kısa denemeler yerine dakikalık penceresinde yer açılana kadar tek bir bekleme yapılıyor. Ardından aynı istek kaldığı yerden sürüyor.
- **EVREN `auto`:** aile davranışı gerçekten yanıt veren modelden geliyor ve yönlendiriciye modele özgü şablon ayarları gönderilmiyor.
- **Daha az yanıltıcı not:** eskimiş ya da yanlış uygulama notları kaldırıldı, uygulamanın notları görev izinde tutuluyor ve tekrar korumaları zayıf bir modelde görevi artık kapatmıyor.
- **Windows'ta hız:** `localhost` istek başına yaklaşık 2 sn tutuyordu; yerel sunuculara `127.0.0.1` üzerinden ulaşılıyor. Ollama model klasörü doğru yerden okunuyor.

## v1.2.0 ile gelenler (yerel modeller okuduklarını koruyor: sabit istem başı, her sohbetin KV önbelleğini diske yazan llama.cpp, özetler buluttaki yan modelde)

CPU'da yerel modelin beklemesinin çoğu, istemi yeniden okumaktır. Bu sürüm değişmeyen kısmı başta tutuyor, böylece yerel sunucu onu yeniden kullanabiliyor. Ayrıca her sohbetin KV önbelleğini diske yazan llama.cpp'yi ekliyor. Plan, ölçümler ve açık maddeler: [docs/KV_ONBELLEK_UYGULAMA_2026-12-10.md](docs/KV_ONBELLEK_UYGULAMA_2026-12-10.md).

- **Sabit istem başı (yerel modeller):** Sistem mesajında yalnız sohbet boyunca aynı kalanlar var. Her görevde değişenler görevin kendi isteğinin önüne gidiyor: görev için açılan araçlar, kurallar, saat, bellek, dosya ağacı, plan ve benzerleri. Geçmiş penceresi her görevde bir mesaj değil, 6 mesajlık adımlarla kayıyor; araç listesi görevden göreve sırasını koruyor. Ayar: `context.task_context` = `local` (varsayılan) / `all` / `off`. Bulut modelleri değişmedi.
- **llama.cpp sağlayıcısı (deneysel, varsayılan kapalı):** Ayarlar > Sağlayıcılar > llama.cpp, Ollama'nın zaten indirdiği modelleri llama.cpp'nin `llama-server`'ı ile çalıştırır; hiçbir şey ikinci kez inmez. Sohbetten çıkınca KV önbelleği (modelin daha önce okuduğu kısım) diske yazılır. Dönünce tüm sohbet yeniden okunmaz, önbellek yaklaşık bir saniyede geri okunur. Silinen sohbetin önbelleği de silinir, toplam boyut 20 GB ile sınırlıdır. 6 çekirdekli CPU'da Cyber Coder 35B ile ölçüldü: görevler Ollama'da 67-92 sn, llama.cpp'de 30-46 sn sürdü.
- **Uygulamayla birlikte kurulur:** `install.bat` / `installer.py` içinde yeni `llamacpp` adımı var. llama.cpp'nin resmi derlemesini (yaklaşık 25 MB, MSI yok) `data/bin/llama.cpp` içine indirir. Sağlayıcı kartındaki Kur / Güncelle düğmesi de aynısını yapar.
- **Yerel sohbet özetleri yan modelde:** Yerel sohbet uzayınca özeti, sohbet başlıklarını yazan bulut yan modeli yazar. O hata verirse yerel model yazar. `context.local_summary = local` özeti yerel modelde tutar.
- **Daha uzun bekleme süresi:** Ollama modeli 30 dakika yüklü tutar (boş RAM %8'in altındaysa 10 dakika); kısa bir ara yeniden yükleme demek değil.
- **İzlerde önbellek teşhisi:** Her görevin ilk turu, sunucunun önceki istemi neden kullanabildiğini ya da kullanamadığını kaydeder (`first`, `model`, `system`, `tools`, `history`, `ok`); önbellekten gelen ve yeni okunan token sayılarıyla.
- **Yanlış "bitti" yakalanır:** Araç çağırmadan yalnız "dosyayı okuyorum / kontrol ediyorum" diyen kısa bir cevap artık görevi bitirmiyor.
- **Düşünme değişimi model başına öğreniliyor:** Yerel model görevin ilk turunda düşünür, sonraki turlarda düşünmeden çalışır. Bazı sohbet şablonları düşünme kapanınca istemin başını değiştiriyor (Cyber Coder böyle). Bu yüzden her değişimde istemin tamamı yeniden okunuyordu. Uygulama artık bunu her model için ilk değişimde bir kez ölçüyor. Kapatmanın daha pahalı olduğu modellerde düşünmeyi açık tutuyor. Ölçüm: görevin 2. turu 21 sn'den 2-5 sn'ye indi.
- **Daha küçük görev bağlamı:** Bu bilgisayarın bilgisi, kuralların ve ortam (saat dışında) sistem mesajında kalıyor. Böylece her yeni görev 760 yerine yaklaşık 300 token bağlam okuyor.
- **Her istek modelin okuduğu haliyle saklanıyor:** Yerel sohbetin geçmişi önceki istekleri gönderildikleri haliyle aynen tekrarlıyor. Böylece sunucu o isteğin bittiği yere geri dönebiliyor. llama.cpp'de yeni görev artık önceki görevin istemini (3-5K token) yeniden kullanıyor ve yalnız yeni kısmı okuyor. Ollama bunu Cyber Coder gibi hibrit modellerde yapamıyor; uzun sohbetlerde onlar için llama.cpp önerilir.
- **Aynı cevap tekrarı durur:** Art arda üç aynı cevapta araçlar kapanır, altıncısında görev biter. Bir model bir keresinde, hiçbir şey olmadan aynı 23 token'ı 60 kez yazmıştı.

## v1.1.0 ile gelenler (güvenilirlik düzeltmeleri, başarılı görevler artık bitmedi sayılmıyor)

Bu sürümde 9 Aralık denetiminin bulduğu her şey onarıldı.

- **Başarılı görev artık "bitmedi" sayılmıyor:** tek bir yanlış açık kayıt (yapılacak madde, denetim ya da durum satırı) biten bir görevi artık devam düğmesi ve geri al kartıyla "budget" durumuna düşürmüyor. Gerçek bir eksik kalmadıysa unutulan işaretler kapanıyor. Cevapta ters tırnak içinde geçen bir komut, eksik dosya sanılmıyor.
- **Daha güvenli dosya düzenleme:** modelin kendi çağrı biçimi artık dosya içeriğine sızmıyor. Yarım bir SEARCH/REPLACE bloğu silmeye dönüşmüyor; iki çağrıya bölünmüş blok birleştiriliyor. Önceden hatasız olan bir Python ya da JSON dosyasını bozan düzenleme kaydedilmiyor ve başarısız düzenlemelerin dosya içeriği geçmişte kalmıyor.
- **Model aileleri:** her çağrıda tek bir aile profili kullanılıyor (tek sohbet, ekipler, çoklu model, beceriler ve MCP). Qwen 3.5-4, Gemma 4, GLM, MiMo, GPT-6, Claude, Gemini 3, Kimi, MiniMax, DeepSeek ve Devstral profilleri yeni ya da güncel. NVIDIA modellerinde yerel araçlar açılıyor ve ailenin gerektirdiği yerde düşünme geri gönderiliyor.
- **Sağlayıcılar:** araçları yalnız Responses API'de kabul eden OpenAI modelleri kendiliğinden ona geçiyor. Bağlam uzunluğu ve yetenekler adından tahmin edilmek yerine sağlayıcının `/models/{id}` adresinden bir kez okunuyor. EVREN'de yönlendirilen model, düşünme anahtarı ve kota hata kodları işleniyor.
- **MCP:** adını verdiğiniz sunucunun araçları, yerel araç kullanan modellere kendi fonksiyonları olarak gidiyor (en çok 24).
- **Daha az başarısız çağrı:** istemdeki dosya ağacı kök dosyaları önce listeliyor. Yol yanlışsa `read_file` istenen addaki tek dosyayı okuyor. Olmayan bir dosyayı silmek hata sayılmıyor. Windows PowerShell 5.1'de `2>/dev/null`, `&&` / `||` ve tırnak ya da satır sonu içeren `python -c "..."` çalışıyor.
- **Beceriler:** uzun bir beceri ilk bölümleri ve kurallarıyla birlikte, kalanının diziniyle yükleniyor. Model istediği bölümü `part=` ile alıyor.
- **Bekleme:** bulut modellerde ilk token beklemesi, o makinede ölçülen beklemelere göre ayarlanıyor.
- **Hakkında sayfası:** maddelerinin hepsi yapıldığı için yol haritası kaldırıldı.

## v1.0.1 ile gelenler (v1.0.0 test edildi: yeni kurulumda PDF denetimi, doğrulanan PDF denetim maddesini kapatır, Colibri paneli rötuşları)

v1.0.0 test edilmeden yayımlanmıştı; bu sürüm o sürümün test edilip düzeltilmiş halidir (1018 test, sahte modelle değerlendirme 9/9, sahte bir `coli` sunucusuna karşı Colibri paneli).

- **Yeni kurulumda PDF denetimi:** `pymupdf` `requirements.txt` içinde yoktu. Belge denetimi her PDF'i onunla geri okuduğu için yeni bir kurulumda make_doc'un ürettiği her PDF okunamaz diye reddediliyordu. Artık uygulamayla birlikte kuruluyor.
- **Doğrulanan PDF "PDF'i denetle" maddesini kapatır:** "PDF'i okuyup doğrula" gibi bir madde, make_doc'un geri okuması geçtiği halde açık kalıyor ve uygulama görevi bitmemiş sayıyordu. Yine aynı adımda kapanıyor.
- **Colibri paneli:** boş sayı alanları 0 yerine "Otomatik" gösterir; sağlayıcının adı "Colibri" (altındaki uyarı deneysel olduğunu sizin dilinizde söyler); durum denetimi kapalı bir portta Windows'ta yaklaşık 2 sn yerine 0,8 sn sonra vazgeçer.
- **Testler ve CI:** testler v1.0.0 kurallarına uyar (üç sade yapılacak durumu, aynı içerik reddi yerine tekrar sınırı, tek eksik `=======` satırının onarımı, her model için sabit görev istemi); ffprobe yoksa video doğrulanmamış sayılır; CI yeniden yeşil.

## v1.0.0 ile gelenler (ilk kararlı sürüm: dürüst yapılacaklar listesi, metnini koruyan belgeler, daha az yanıltıcı uygulama notu, daha hızlı yerel modeller)

v1.0.0, v0.26.0'dan bu yana yapılan stabilizasyon turlarını (aşağıda) ve 8-9 Aralık incelemesinin düzeltmelerini (`docs/PLAN_2026-12-08b.tr.md`) bir araya getirir.

- **Pencereler:** uzun yollar ve sözcükler her pencerenin içinde satır kırar; pencere gövdesi ekranın en çok %80-90'ı kadardır ve kendi içinde kayar; geri al onayı dosyalarını kaydırılabilir bir listede gösterir.
- **Etiketsiz yapılacaklar listesi:** doğrulandı / doğrulanmadı / başarısız / eskidi rozetleri listeden ve modelin her turda okuduğu metinden kalktı; maddeler yalnız bekliyor / sürüyor / bitti gösterir. Bir madde, onu teslim eden işle aynı adımda kapanır (doğrulanmış belge, yazılan betik, onu yanıtlayan arama).
- **Gereksiz "açık madde" turu yok:** görevin işi diskteyse ve hiçbir kontrol başarısız değilse unutulan işaretler sessizce kapanır. Son "tamamlanmadı" notu yalnız gerçek eksikleri sayar: sonradan başka bir çalıştırmanın geçtiği tek seferlik başarısız komut, yeniden üretilip geçen bir belgenin kaynağı, kimsenin istemediği ek kopya ve yanıtta zaten anlatılan maddeler artık listelenmez.
- **Word belgeleri callout'ları metin olarak korur:** callout'lar Word'de resim yerine gerçek, gölgeli paragraflardır; kaynaktaki kapanmamış etiketler HTML5 ayrıştırıcıyla onarılır; biçimin resme çevirdiği metin (KPI kartları, grafikler) metin olarak beklenmez; yine de eksik kalan, "kaynağı düzelt" olarak değil dönüştürücü hatası olarak bildirilir.
- **Onarım döngüleri:** "aynı içerik, yeniden üretilmedi" reddi kalktı; belge döngüsünü yalnız "aynı bulgu 3 kez" durdurur ve bulgular başlıkları özgün büyük harfleriyle aktarır.
- **Kaybolan rakamlar bitti:** tekrar cezası yalnız düşüncedeki bir döngüden sonra, tek tur için kullanılır; dosya ve kod yazılırken hiç kullanılmaz (koddan ve veriden rakamları siliyordu, model dosyayı 14 kez "onardı").
- **Daha az yanlış alarm:** sistem, donanım, yazılım ve telefon bilgileri sayılar için kaynak sayılır; bölüm numaraları, sürüm numaraları ve kaynak sayıların basit toplam / farkları işaretlenmez; verisinde `uvicorn` ya da `http.server` geçen bir betik artık sunucu olarak başlatılmaz; rapor görevinden belge kaynağı ya da "doğrula" sözcüğü yüzünden "çalıştırıp test et" istenmez; cümle içindeki tek bir `[Marka]` ya da `{{step.output}}` ret değil uyarıdır.
- **Model hataları onarılır:** `web_search {"query": ...}` sorgusunu arar; `</tool_batch>` etiketi artık betiğe girmez; `=======` satırı eksik SEARCH/REPLACE bloğu doğru yerden bölünür; elle yazılan PDF / Word betiği hata verince tek ve net bir make_doc yönlendirmesi ile Türkçe yazı tipi nedeni söylenir.
- **Uygulama notları:** görev başına yanıtı geri gönderen en çok iki not; veri kaybını ya da yanlış "dosya hazır" iddiasını önleyenler önce gelir; öneri niteliğindekiler yalnız ilk not olarak gider; aynı dosyada aynı hata iki kez gelince tek ve net bir yönerge verilir.
- **Yerel hız:** sistem istemi ve araç listesi görev boyunca bayt bayt aynı kalır (istem önbelleği yeniden kullanılır); zamanlama satırı istem token'larının ne kadarının önbellekten geldiğini, ne kadarının yeniden okunduğunu gösterir. **Önerilen yerel profil** düğmesi (Flash Attention, q8_0 KV önbelleği, tek yuva, 30 dk bekletme, tüm fiziksel çekirdekler, model başına sabit pencere) onayınızdan sonra uygulanır; model dosyası yüklenmeden önce sayfa önbelleğine okunur; model klasörü sabit diskteyse uyarı çıkar.
- **Colibri motoru (deneysel, varsayılan kapalı):** RAM'e sığmayan dev MoE modellerini çalıştırır (yoğun kısım RAM'de, sık uzmanlar GPU'da, diğerleri NVMe'den okunur). Ayarlar > Sağlayıcılar > Colibri, OpenAI uyumlu `coli serve` sunucusunu başlatıp durdurur (`COLI_MODEL`, `RAM_GB`, sağlayıcı anahtarından `COLI_API_KEY`, `--model-id`, `--ctx`, `--kv-slots`, `--max-tokens`); `/health` durumunu (hazır / yükleniyor / yeniden başlıyor), `/v1/models` modellerini bağlam uzunluklarıyla, çalışacak komutu ve sunucu günlüğünü gösterir, uygulama kapanınca sunucuyu da kapatır. Metin araç protokolünü kullanır, böylece işlev çağrısı olmayan motorlar da çalışır; RAM koruması ona karışmaz. Modeller Colibri'nin kendi `coli setup` / `coli import` komutlarıyla indirilip dönüştürülür. Küçük modelleri hızlandırmaz.

### v0.26.0 sonrası stabilizasyon turları (dosya bütünlüğü, dürüst bitiş, döngüler, bağlam bütçeleri, tüm sağlayıcılar)

Yeni özellik yok: güvenilirlik düzeltmeleri, yerel ve bulut modellerin hepsi için.

- **Dosyalar:** yarıda kesilen bir yazım, hash'iyle birlikte bir hazırlık dosyasına (`.aiiq/partial`) gider ve devamı geldiğinde çalışma dosyasıyla tek bir atomik yazımda birleşir; çalışma dosyasının üstüne asla yarım içerik yazılmaz. Geçmiş kısaltıldıktan sonra dosyayı yeniden okumaya yine izin var; okuma aralıkları `a:b`, `a..b`, `L40-L120` biçimlerini de kabul eder; eklemeler birleşmiş dosya üzerinde sözdizimi kontrolünden geçer.
- **Dürüst bitiş:** test sonuçları komut ve kapsam başına tutulur (PENDING / PASSED / FAILED / STALE / BLOCKED); bir hata yalnızca onu kapsayan geçen bir çalıştırmayla kapanır, geçtikten sonra değişen dosyalar sonucu STALE yapar. Hiçbir şey toplu işaretlenmez (bu turun yapılacaklar etiketleri v1.0.0'da yeniden kaldırıldı, yukarıya bakın). Başarısız kontroller, sözdizimi hataları, eksik dosyalar veya yarım dosyayla biten bir cevaba uygulamanın kendi "bitmedi" durum bloğu eklenir.
- **Döngüler:** test etmek ve hata ayıklamak döngü değildir. Korumalar görevin dosyalarının gerçek içeriğine bakar (aynı içerikle yeniden yazma ve A→B→A geri dönüşler yakalanır, düzelt-ve-yeniden-test yakalanmaz); azalan hata sayısı ilerleme sayılır; kontroller asla yasaklanmaz; tekrar kesintisi artık kopan bağlantı diye bildirilmez.
- **Kaçak çıktı:** tekrarlardan oluşan sonsuz bir isim veya bir ekran boyu tekrarlanan tek karakter akış sırasında kesilir ve yazımda reddedilir (SQL, base64, SVG yolları ve küçültülmüş kod gibi geçerli uzun satırlar korunur). Claude'un araç argümanları artık bu kontrollere ulaşıyor; Gemini çıktı sınırında kesilmeyi bildiriyor; Claude'un cevap sınırı sabit 8.192 yerine modelin kendi sınırı.
- **Bağlam:** bulut modellerinde bir isteğin yumuşak hedefi var (96K), kısaltma altına indiremezse büyür ve sert sınırı (200K) asla geçmez; yerel modelleri bu bütçe değil, ayarladığınız bağlam penceresi sınırlar (model seçicide 8K–262K); tek bir araç sonucu ve bir cevabın sonuçları bağlama göre sınırlanır; toplam görev bütçesi (token, araç çağrısı, dakika) Ayarlar > Güvenlik'ten ayarlanabilir. Uygulamanın kendi kayıtlarından kurulan görev durumu bloğu her özetten sağ çıkar. Çalışma belleği komutların oluşturduğu dosyaları listeler; görev dosya eklediğinde istemdeki proje ağacı yeniden kurulur.
- **Defter ve bellek paneli:** sohbet defteri her turdan sonra yazılır (bir çökme süren görevin kaydını korur), yedekli ve şema sürümlü atomik yazımla. Ortam > Bellek'te **Notlar | Defter | Çalışma belleği** sekmeleri var: sohbet için notların düzenlenebilir, kaydedilen kanıt salt okunur.
- **Sunucular:** `start` sunucunun portu yanıt verene kadar bekler; hemen kapanan bir sunucu başarısız sayılır; Python sunucuları çıktıyı anında yazar; hâlâ açılmakta olan bir sunucuya tarayıcı çağrısı onu bekler.
- **Kod kontrolleri:** bir Python yazımından sonra ruff, çalışma anı hatalarını (tanımsız isimler ve benzerleri) not olarak bildirir.
- **Çıktıdan test kanıtı:** bir test çalıştırması yalnızca çıktısı koşan testleri bildirdiğinde geçmiş sayılır (pytest, unittest, jest, mocha, go, cargo, phpunit, dotnet, node --test...), nasıl başlatılmış olursa olsun; test raporu olmadan çıkış kodu 0 (düz script olarak çalıştırılan bir test dosyası) veya "hiç test koşmadı" geçmek değildir. İstek testlerin çalıştırılmasını istiyorsa ve hiçbiri geçmediyse cevabın durum bloğu bunu söyler.
- **Belgeler (make_doc yeniden yazıldı):** tek girdi sözleşmesi - belgenin tamamı content olarak ya da bir dosya `source=` ile; içerik olarak verilen bir yol kaynak sayılır; bir başlık veya parça, bu görevde yazılmış metin dosyalarının adlarıyla reddedilir. Üretilen her dosya geri okunur (kelime, başlık, sayfa / slayt / sayfa) ve sonuç, içeriğe ve isteğe göre eksik olanı listeler (tırnak içindeki bölüm adları, kelime sayısı); bunu yok sayan bir cevaba durum satırı eklenir. İsteğin adını verdiği bölümler dosyada başlık olmalı, bir paragrafın içindeki kelimeler değil. Bir belge verilen tarayıcı aracı (`file:///.../report.docx`, `docs/report.pdf`) başarısız bir indirme yerine dosyanın geri okunmuş hâliyle cevap verir.
- **Akmakta olan dosyalar** çağrıları bitene kadar uygulamanın veri klasöründe ayrı bir kopyada tutulur; proje dosyası asla yarım yazılmaz (aynı cevaptaki bir `git add .` yarım bir dosyayı commit etmişti).
- **Git:** çalışma klasörü bir git deposundaysa uygulamanın kendi klasörleri (`.session/`, `.aiiq/`) `.git/info/exclude` dosyasına eklenir (yerel, asla commit edilmez, `.gitignore` dosyana dokunulmaz).
- **Okumalar:** küçük bir dosya hangi aralık istenirse istensin bütün gelir; büyük bir dosyanın birden çok aralığı tek çağrıda gelir (`lines="1-80,200-260"`).
- **Araçlar, skill'ler ve ajanlar gözden geçirildi:** projenin başında yazılmış ve modelleri yanlış yönlendiren metinler bugüne uyarlandı - tek seferde okuma, bir dosyadaki tüm değişiklikler tek düzenlemede, tarayıcı akışları planlanıp tek toplu çağrıda, web sayfaları gerçek tarayıcıda, belgeler geri okumayla (ekran görüntüsüyle değil), testler kendi çalıştırıcılarıyla, bitmeyen yapılacaklar cevapta adıyla.
- **Teslim kontrolü:** isteğin yalnızca okunacak yer olarak andığı bir klasör (\"app/ içindeki kodu incele\") artık başka bir cümlede adı geçen dosyayı eksik saydırmıyor; listede zaten olan bir yapılacak eklenince ikizi oluşmuyor.
- **İzler (trace):** başarısız bir komut hatasının son satırlarını saklar.
- **Tekrarlanan başarılı çağrılar:** üçüncü kez aynı şekilde çalışan bir çağrı onaylanır ("adımı bitti işaretle ve devam et"); artık "beklediğin gibi değil" diye sorgulanmıyor - bu, modeli zaten düzelttiği bir hatayı aramaya göndermişti.
- **Ledger:** aynı görevde aynı çağrının sonraki bir çalıştırmasıyla düzelen hata, sohbetin hatası olarak saklanmaz.
- **Belge Doğrulama Motoru:** her belge yapay zekâ çağrısı olmadan, her sağlayıcıda aynı şekilde kontrol edilir. İstek yapılandırılmış bir şemaya dönüşür: başlık, zorunlu bölümler ve sırası, geçmesi ya da geçmemesi gerekenler, çalışma sayfası adları ve kelime / sayfa / slayt / çalışma sayfası / tablo / satır / sütun sayıları (en az, en fazla, tam veya aralık). Rolü belirtilmemiş tırnaklı bir ifade (commit mesajı, örnek) artık bölüm sayılmıyor. Her biçimin kendi okuyucusu var: DOCX (başlıklar, tablolar, iç içe tablolar, görseller), PPTX (gerçek başlıklar, tablolar, grafikler, resimler, gruplar, boş slaytlar, slayt dışına taşan nesneler), XLSX (çalışma sayfaları, formüller, hata değerleri, olmayan sayfaya başvurular, grafikler), PDF (sayfa sayısı okuyucudan, yazı boyutuna göre başlıklar, metin katmanı yoksa bildirilir) ve HTML (gerçek ayrıştırıcı; script ve style metin sayılmaz). Kaynak metin dosyayla paragraf paragraf karşılaştırılır; başlıklar bütün başlık olarak eşleşir ("1. Introduction" sayılır, "Introduction to Strengths" "Strengths" sayılmaz). Sonuç PASS, PARTIAL, FAILED veya UNVERIFIED olur; bulgular kod, önem, beklenen, gerçek, mesaj ve onarılabilirlik alanlarını taşır. Hesaplanmış değeri olmayan formüller, metni olmayan PDF ve süre / boyut sınırı UNVERIFIED verir, asla PASS değil. Bozuk dosyalar, arşiv bombaları, boyut, hücre ve süre sınırları güvenle ele alınır.
- **make_doc güvenli üretir:** geçici bir dosyaya üretir, doğrular, sonra tek bir yeniden adlandırmayla kaydeder. Çöken bir üretim, bozuk bir dosya veya doğrulamadan geçemeyen bir üretim iyi bir dosyanın yerine asla yazılmaz; metin taslak olarak saklanır. Aynı bulguların üç kez gelmesi onarım döngüsünü bitirir. Sonuçlar durum bloğuna (istendiği gibi değil, DOĞRULANAMADI, güncel değil), Working Memory'ye ve sohbet ledger'ına gider.
- **Her araç için Doğrulama Motoru:** bir araç çalıştıktan sonra kendi türünün doğrulayıcısı gerçekte ne olduğunu kontrol eder; sonuç biçimi belgelerle aynıdır. write_file: diskteki dosya yazılanla aynı ve ayrıştırılabiliyor (Python, JSON, TOML, XML, YAML, JavaScript ve bilinen diğer diller). edit_file: yeni metin dosyada, değiştirilen metin gitmiş, dosya hâlâ ayrıştırılabiliyor. run / start: çıkış kodu, 0 ile biten bir çalıştırmanın yazdırdığı çökme, bitmemiş bir çalıştırma. git: commit oluşturmayan bir commit, dala geçmeyen bir dal değişimi, yeni izlenen gizli dosya (.env, özel anahtarlar). Görseller: dosya açılıyor, tamamı çözülüyor, biçimi adıyla uyuşuyor, boş değil. Ses / video: akışlar ve süre (ffprobe ya da WAV okuyucu). Tarayıcı: konsol hataları, başarısız istekler, sayfanın hata durumu. İş akışları: tanım sorunları ve hiçbir yerden ulaşılmayan adımlar; adımı başarısız olan bir çalıştırma başarısız olarak kaydedilir. FAILED bir kontrol araç çağrısını başarısız yapar; doğrulanmayanlar durum bloğunda, çalışma belleğinde ve sohbet defterinde görünür.
- **Sayfalar ve tablolar:** PDF tabloları sayılır. DOCX sayfa sayısı, Word / LibreOffice’in dosyaya kaydettiği sayfa sayısından (yalnızca kelime sayısı metinle uyuşuyorsa), kuruluysa Word ya da LibreOffice’ten, yoksa bir tahminden gelir. Tahmin asla geçer not sayılmaz: yalnızca istek açıkça ulaşılamazsa başarısız olur, aksi halde doğrulanmadı olarak bildirilir.
- **Komutlar:** kabuk olarak verilen bir program (`shell="git"` ve `init`) "init kurulu değil" hatası yerine tek bir komut satırı olarak çalışır; PowerShell’de tırnaklı bir program yolu (`"C:\Program Files\Git\cmd\git.exe" init`) ayrıştırma hatası yerine çağrı operatörünü alır. İstek testleri çalıştırmayı istediğinde ve hiçbir komut tek bir test bildirmediğinde (test dosyası düz betik gibi çalıştırıldığında) model testleri kendi çalıştırıcısıyla koşması için bir kez geri gönderilir.
- **Dosya araçları ve belgeler:** edit_file artık bir .docx / .pdf / .xlsx / .pptx dosyasını metin gibi açmıyor ("tam yeni metin" bir Word dosyasının üzerine yazabiliyordu); belgenin kaynağına ve make_doc'a yönlendiriyor. Bir belgenin kaynağını düzenlemek, belge yeniden üretilene kadar onu güncel değil olarak işaretler.
- **Sayılar:** her model için bir kural - hesaplanan sayılar (iki tarih arasındaki gün, toplam, yüzde) zihinden değil, çalıştırılan koddan gelir.

## v0.26.0 ile gelenler (İş akışı stüdyosu: zamanlanabilen sürükle-bırak otomasyonlar; topluluk dosyaları)

- **Otomasyonlar sayfası (yeni, sol çubuk):** uygulamanın araçlarını iş akışlarına bağlayın. Ajanların kullandığı her araç (web araması, sayfa okuma, resim üretimi, stok fotoğraf, seslendirme, video kurgu, belge, Google Drive, MCP, komutlar…) bir adımdır; argümanları aracın kendi şemasından form olarak gelir. Yerleşik adımlar: **Tetikleyici**, **Yapay zekâ** (otomatik ya da seçilen model, isteğe bağlı JSON cevap), **Koşul** (içerir, eşittir, kalıba uyar, büyüktür / küçüktür…; evet / hayır dallarıyla), **Bekle** ve **Bildirim** (açık her uygulama penceresi, bilgisayar ve eşleşmiş telefonlar).
- **Tuval:** adımları sürükleyin, noktalarından bağlayın, bir bağlantıya tıklayıp Delete'e basın, tekerlekle yakınlaştırın, kaydırın ve ekrana sığdırın; sorun bandı akışın çalışmasını engelleyen şeyi söyler (tetikleyici yok, istem eksik, döngü…). Telefonda tuval adım listesine döner, adımın ayarları alttan açılır. Değişiklikler kendiliğinden kaydedilir.
- **Adımlar arası değerler:** `{{adım.output}}`, `{{adım.files}}`, `{{adım.file}}`, `{{adım.json.alan}}`, `{{trigger.date}}`, `{{now}}`, `{{workflow.name}}`; çiplerle imlecin olduğu yere eklenir. JSON metinlerde (video zaman çizelgesi, MCP argümanları) eklenen değerler kaçışlanır, modelin cevabındaki bir tırnak JSON'u bozmaz; bilinmeyen bir ad olduğu gibi kalır, yazım hatası görünür.
- **Zamanlama:** elle, her gün belirli saatte (gün seçimiyle), N dakikada bir ya da cron ifadesiyle. Açık bir zamanlı akış uygulama açıkken çalışır; **Kaçan çalıştırmayı yap** planlanan saatte uygulama kapalıysa açılınca bir kez çalıştırır. Zamanlı bir akış açıkken Windows uyku moduna geçmez.
- **Çalıştırmalar:** adımlar canlı olarak mavi, yeşil, kırmızı ya da gri olur; adım başına yeniden deneme (0-5) ve süre sınırı; kapalı bir adım geçilir; **Durdur** çalıştırmayı bitirir. **Çalıştırma geçmişi** son 40 çalıştırmayı her adımın çıktısı ve dosya bağlantılarıyla tutar; dosyalar akışın kendi klasörüne gider.
- **İzinler:** sohbetteki üç mod (Onay iste / Benim için onayla / Tam erişim). Onay iste modunda onay gereken adım editörün üstünde ve bildirimle bekler.
- **Şablonlar:** günlük haber videosu (arama → senaryo → üç resim → seslendirme → video → bildirim), 30 dakikada bir site kontrolü ve hatada bildirim, haftalık rapor (araştırma → Word → Google Drive). **Cümleden:** model tek cümleyi iş akışına çevirir, denetim başarısızsa bir kez düzeltir ve tuvale yerleştirir. Şablonlar ve taslaklar kapalı başlar.
- **Rehber:** yeni Otomasyonlar kategorisi (İş akışı stüdyosu, zamanlanmış çalıştırma ve izinler, şablonlar). **Hakkında:** Otomasyonlar öne çıkanlara eklendi; yol haritası artık sayfa kapalıyken Web Push, webhook / dosya / e-posta tetikleyicileri, döngü adımı ve Telegram / Discord / e-posta bildirimlerini gösteriyor.
- **Topluluk dosyaları, İngilizce ve Türkçe eşleriyle:** `CONTRIBUTING`, `CODE_OF_CONDUCT`, `SECURITY` (GitHub güvenlik bildirimleriyle gizli rapor), `ACCESSIBILITY`, iki dilli sorun şablonları (hata bildirimi, özellik isteği) ve çekme isteği şablonu; README'ler bunlara bağlantı verir.

## v0.25.2 ile gelenler (MCP Dene penceresi araç seçebiliyor, güncel yol haritası)

- **MCP > Dene:** Aracı çalıştır penceresinde listeden başka bir araç seçmek işe yaramıyordu: liste değer göndermiyor, her satırda onay işareti görünüyor ve pencere `echo` ya da `get-sum` için bile "Bu araç argüman almıyor." diyordu. Seçilen araç artık kendi alanlarıyla açılır (her satırda aracın açıklaması görünür); bir aracın argümanlarındaki izinli değer listeleri de aynı şekilde çalışır. Uygulamanın açılır listesi `{ id, label }` biçimindeki seçenekleri de kabul eder, aynı hata başka yerde tekrar çıkamaz.
- **Hakkında > Yol haritası:** zaman çizelgeli video düzenleyici, resim üretimi, stok medya ve WSL2 sunucusu tamamlandı; öne çıkanlara taşındı (Uzaktan kontrol ile birlikte), yol haritası artık sıradakileri gösteriyor: sürükle-bırak iş akışlı otomasyon stüdyosu, zamanlanmış çalıştırmalar, cümleden iş akışı ve sayfa kapalıyken telefona bildirim.

## v0.25.1 ile gelenler (Claude / GPT / Gemini araçları yerel kullanır, WSL siteleri açık kalır, daha güvenli çoklu düzenleme, Claude benzeri Ortam paneli, sohbete özel bellek ve canlı çalışma belleği, her yazımda derlenen JavaScript)

- **Claude, GPT, Gemini, Grok, DeepSeek ve Mistral yerel işlev çağrısı (native tool calling) kullanır.** Yerel araç çağrısı yalnızca EVREN için açıktı; diğer bulut modelleri metin etiketi protokolünü alıyordu ve Claude zaman zaman "bunu yapamam, siz çalıştırın" diyor ya da zaten verilmiş onayı yeniden istiyordu. Bu sağlayıcılar artık araç çağrılarını yerel olarak akış halinde gönderir; eski bir kurulumun bunlar için kaydettiği "araçları sonda gönderir" tahmini silinir.
  - Öncü modeller (Claude, GPT, Gemini, Grok) "bilgiden yanıtla" yumuşak kapısını atlar; görev soru sanılıp bekletilmez.
  - **Anthropic retleri:** uygulamanın modelin kendi düşünmesine dair notları ("Türkçe düşün, kullanıcı düşünmeni görüyor") API'nin bütün görevi reddetmesine yol açıyordu (`stop_reason: refusal`, reasoning_extraction). Claude artık aynı kuralları yalnızca yanıt için alır. Yine de gelen bir ret görevi bitirmez, önceki modele (ya da başka birine) geçer; devir notu artık "başka bir model" demez.
- **WSL PHP / MySQL siteleri açık kalır:** son `wsl.exe` çağrısından birkaç saniye sonra dağıtım kapanıyordu; 8090 portu bir kez yanıt verip testlerde "connection refused" oluyordu. Siteler varken sessiz bir canlı tutma istemcisi WSL'i açık tutar; tarayıcı araçları ve `web_screenshot` reddedilen yerel site portunda WSL'i uyandırıp bir kez yeniden dener.
  - **Bir izleyici onları kalıcı açık tutar:** uygulama 30 sn'de bir site portlarını yoklar; yanıt vermeyen port (uygulama ya da test örneği yeniden başladı ve WSL VM'i kapattı, Apache durduruldu) WSL'i, Apache'yi ve MySQL'i saniyeler içinde yeniden başlatır. Bilerek durdurulan (Sunucular listesinde Durdur, `action=stop`) yeniden başlatılana dek kapalı kalır.
  - Uygulama içi tarayıcı `localhost` adresini yüklemeden önce WSL sitesini uyandırır; "localhost bağlanmayı reddetti" sayfası artık çıkmaz.
  - Kopya olarak sunulan site (`copy=true`) her tarayıcı ziyaretinden, yenilemeden ve `action=test`'ten önce proje klasöründen tazelenir: model dosyaları artık elle `cp` ile taşımaz (her yeni klasörde hata veriyordu). Bir dosya aracına verilen `/var/www/aiiq/<site>/...` yolu o sitenin proje klasörüne yazar; diğer Linux yolları (`/etc`, `/var`, `/home`...) `C:\var\...` altına düşmek yerine `wsl_env action=run` önerisiyle reddedilir. Boş 500 ile düşen WSL sayfası PHP hata günlüğünü de getirir.
  - `/mnt/e/...` yolları (`wsl_env`'in kendi bildirdiği) Windows'ta her dosya aracında çalışır.
  - `wsl_env action=db` adı JSON gövdesinden ya da `name=`'den okur ve ad gelmediğinde açıkça söyler; `action=test` PHP lint hata bulduğunda artık "ok" değildir.
  - `run` (Git Bash) `php` / `mysql`'in WSL'de olduğunu söyler ve `wsl_env action=run`'ı gösterir.
- **Dosya düzenlemeleri artık döngüye girmez ve kodu çoğaltmaz:**
  - SEARCH / REPLACE blokları satır satır okunur: `>>>>>>> REPLACE`'i unutulan blok bir sonraki `<<<<<<< SEARCH`'te biter; tek çağrıdaki birden çok blok "işaretleri yazardı" hatasına düşmez.
  - Yakın eşleşme yalnızca aynı fonksiyonları tanımlıyor ve aynı satırlarla başlayıp bitiyorsa kullanılır; `edit_file` bir fonksiyonu iki kez tanımlayacak düzenlemeyi reddeder.
  - Araç gövdesinde JSON nesnesi olarak gönderilen argümanlar (`{"name": "shop"}`) aracın argümanlarına taşınır.
  - "No edit found" artık eksik olanı söyler (`=======` satırı, `>>>>>>> REPLACE` ya da `<<<<<<< SEARCH` yok); model bloğu aynen yeniden göndermek yerine düzeltir.
  - Yalnızca uydurma tek satırlık bir yer tutucudan oluşan dosya gövdesi (`[content redacted - see disk]`, `<rest of the file unchanged>`, `(body omitted)`) uygulamanın kendi notu gibi reddedilir: 30B model yeni bir sayfaya böyle bir satır yazmış, sonra döngü koruması araçları kapatana kadar tekrarlamıştı. Yalnızca köşeli parantezli düzyazı sayılır (tek satırlık `<input placeholder="...">` bir dosyadır) ve düzenlemelerde yalnızca uygulamanın kendi notlarına bakılır: ilk sürüm bir koşuda gerçek dil dosyası düzenlemelerini 23 kez reddetmişti. Ret mesajı not olan satırı gösterir; var olan bir dosyaya yalnızca notun yazılması hata vermek yerine dosyayı olduğu gibi bırakır, notun kısaltılmış biçimleri (`[older step: file body ...]`) de tanınır.
- **Ortam paneli Claude'daki gibi yeniden yapıldı:** Çalışma alanı (ad ve klasör düzenleme), Klasör (Gezginde göster, Yolu kopyala, Dosyalar, Terminalde aç), **Talimatlar** (klasörün `AIIQ.md` dosyası; projesiz sohbette de; Yapay zekâ ile taslak ve kişisel talimatlara geçiş), **Bellek**, **Uzaktan kontrol** anahtarı, ardından Bağlam (kategori payları, boş alan, sıkıştırma eşiği) ve Çıktılar. Her pencere telefonda tam ekran açılır.
- **Ortam panelinde Claude'daki gibi Sunucular ve Arka plan görevleri:** **Sunucular** görevlerin başlattığı geliştirme sunucularını ve WSL PHP sitelerini `localhost:port` adresleriyle listeler (sayfayı uygulama içi tarayıcıda açar), kapalı siteyi gösterir ve her birini tek tıkla durdurur: site **duraklatılır** (kaydı, portu, dosyaları ve veritabanı kalır), ▶ ile yeniden başlar. Başlatılan, durdurulan ya da yayınlanan sunucular ve görevlerin yazdığı dosyalar (Çıktılar) panele **anında** gelir. **Arka plan görevleri** bu sohbetin çalışan komutlarını süresi ve Durdur düğmesiyle, ayrıca kaç tanesinin bitip kaçının başarısız olduğunu gösterir; satır süreç panelini açar. Bir görevin başlattığı sunucular artık **görev bitince de açık kalır**, siz durdurana dek (Ayarlar > Ajan > Ajan sunucularını otomatik kapat varsayılanı 0 = kapatma).
- **Kalıcı bellek:** `remember` aracı notları `data/memory/` içinde dosya olarak saklar (ad, tek satırlık açıklama, tür kullanıcı / geri bildirim / proje / kaynak, genel ya da proje kapsamı, tarihler); aynı ad notu kopyalamaz, günceller; gizli anahtarlar reddedilir. Notlar her yeni sohbetin istemine girer. Bellek penceresi notları listeler, gösterir, düzenler, ekler ve siler; otomatik bellek anahtarı altındadır.
  - **Model önemli olayları kendisi kaydeder:** alınan kararlar, kurulan ya da yayınlanan şeyler (adres, port, veritabanı), çözülen sorunlar ve kalan işler; projede uygulama ayrıca bir **Proje geçmişi** notu tutar (en yenisi üstte, dosya değiştiren son 25 görev).
  - **Her sohbetin ve projenin kendi belleği:** projeli sohbetin notları o projeye, projesiz sohbetin notları yalnızca o sohbete aittir; sadece kişisel tercihler ve geri bildirimler (ör. "Türkçe yanıt ver") tüm sohbetlerde geçerlidir. Bellek penceresi notları **Bu sohbetin belleği / Projenin belleği / Tüm sohbetler için** diye gruplar; yeni not varsayılan olarak bu sohbete (ya da projesine) kaydedilir. Önceden her not genel kaydediliyor, bir sohbetin bilgileri öbürlerinde de görünüyordu.
  - **Görev sürerken kaydedilir:** site açılınca, veritabanı kurulunca, sunucu başlayınca, plan yazılınca ve her adım bitince bir satır hemen **Sohbet / Proje geçmişi** notuna yazılır; panel bunu anında gösterir. Önceden yalnızca görev sonunda ve yalnızca projede yazılıyordu.
- **Canlı çalışma belleği (her sohbet, her görev, her tur):** uzun görevlerde konuşma eski dosya içeriklerini kısalttığı için modeller hangi dosyaların olduğunu ve birbirine nasıl bağlandığını unutuyordu: hiç yazılmamış dosyaları dahil ediyor, şemada olmayan tabloları ve dil dosyasında olmayan çeviri anahtarlarını kullanıyordu. Artık her turun son mesajına diskten o an okunan bir harita eklenir: dosyalar ve her birinde tanımlı fonksiyon / sınıflar, kullandığı yerel dosyalar, sorguladığı tablolar, plan dosyasının (`docs/ARCHITECTURE.md`) başı ve **eksikler**: adı geçen ama diskte olmayan dosyalar, hiçbir SQL dosyasında oluşturulmayan tablolar, dil dosyalarında olmayan çeviri anahtarları (sayfada ham `app_name` görünmesinin sebebi). Harita saklanan konuşmaya girmez, istem önbelleği bozulmaz.
  - Model uygulamanın "kısaltılmış adım" notunu dosyaya kopyalarsa ret mesajı artık dosyanın **gerçek içeriğini** (yeni dosyada "henüz yok, tam içeriği yaz") verir; büyük dosyalarda satır numaralı bir özet gelir.
- **JavaScript her yazımda gerçek motorla derlenir:** her `.js` dosyası ve HTML / PHP sayfalarındaki her satır içi `<script>` yazıldıktan ya da düzenlendikten sonra Node ile derlenir (kod çalıştırılmaz); hata satır numarası, o satırın kodu ve bilinen hatalar için düzeltme ipucuyla gelir (`x?.y = 1` → "`if (x) x.y = 1` yaz"). Önceki dilbilgisi denetimi bunu geçiriyordu; sayfa çalışmıyor, model 1.200 satırlık dosyada hatayı konsol mesajından arıyordu. Node yoksa eski denetim sürer.
  - Tarayıcının yeri belirtilmeden verdiği "Uncaught SyntaxError" için uygulama sayfanın scriptlerini kendisi derler ve konsol kaydına **dosya:satır ve o satırın kodunu** ekler; modele konsol hatasını o satırı okuyup düzeltme kuralı verildi.
- **Uygulama içi tarayıcı yerel siteleri açar:** `X-Frame-Options` / CSP `frame-ancestors` gönderen yerel siteler (PHP oturum sayfaları) çerçevede boş yüz gösteriyordu; artık uygulamanın yerel çerçeve vekili üzerinden açılır (yönlendirmeler ve form gönderimi dahil).
- **Araç çağrısı biçimleri:** `<|tool_call>call:read_file[{...}]<|tool_call|>` biçimi (Nemotron 3.5 Super, Gemma) sohbete düz metin olarak düşüyordu; artık çalıştırılır. Bozuk JSON (`"lines": 1030-1070`, tırnaksız anahtarlar) tolere edilir; `read_file` satır aralığını `count`, `offset` / `limit`, `start_line` / `end_line` adlarıyla da alır. Tarayıcının `js` adımı kodu `script` / `expression` gibi adlarla da kabul eder; `wsl_env` komutuna karışan `</tool>` kapanış etiketi atılır.
  - Art arda kendini kapatan çağrılar (`<tool name="wsl_env" action="sql" path="db/schema.sql" />` ve ardından seed içe aktarması) ayrı ayrı çalışır: ikincisi önceden birincinin değerine okunuyordu (`'... schema.sql" /> <tool name="wsl_env'` MariaDB'ye SQL olarak gitti) ya da kayboluyordu.
  - `wsl_env action=sql` SQL dosyasını `file=` / `sql="db/schema.sql"` / `SOURCE /mnt/.../schema.sql;` satırı olarak da alır; tahmin edilen mutlak yol başka yeri gösteriyorsa görevin kendi dosyasını bulur, hiçbiri uymazsa o adlı dosyaları sayar. `run` var olmayan bir klasörle çağrılınca bunu açıkça söyler ("WinError 267" yerine), Git Bash `/mnt/...` yollarını WSL için olduğu gibi bırakır.
  - Görevin iz kaydı artık yapılacaklar çağrılarını da tutar; geride kalan aşama panosu açıklanabilir.
  - Araç gövdesindeki GLM tarzı argüman çiftleri (`<arg_key>db</arg_key><arg_value>shop</arg_value>`) çağrının argümanları olur; önceden MariaDB'ye SQL, bash'e komut olarak gidiyordu. Kendi `<sql>...</sql>` etiketine sarılmış SQL açılır; `run` / `start` içindeki yalın `wsl bash -c ...` sunucunun bulunduğu dağıtıma gider (varsayılan `docker-desktop`'a gidiyordu: "bash: not found").
  - `php -S localhost:8000 -t . &` (ya da `nohup` ile) başlatılan sunucu takipte kalır: kabuğun kendi `&` işareti uygulamanın onu kaybetmesine, portu "başka bir program" kullanıyor sanıp sonrakini 8001, 8002 ... üzerinde başlatmasına yol açıyordu (sekiz sunucu görevden sonra açık kaldı). `&` atılır; `start` zaten arka planda çalıştırır.
- **WSL site portları çakışmaz:** port seçilirken Apache'nin tüm yapılandırmalarındaki `Listen` portlarına ve o an yanıt veren portlara bakılır; ikinci bir uygulama kopyasının (ya da test örneğinin) sitesi aynı portu alıp Apache'yi tümden durduruyordu ("Cannot define multiple Listeners").
- **Ortam başına ek klasörler (Ortamı düzenle > Klasörler > Ekle):** bu bilgisayarda sistemin klasör penceresi (Gezgin) açılır; telefonda Yeni klasör seçenekli uygulama içi klasör gezgini gelir. Eklenen klasörler panelde görünür, gezginde açılabilir ya da çıkarılabilir, modelin istemine girer ve araçlar için ana klasör kadar yazılabilirdir.
- **Claude'daki gibi Yeni proje:** Ad, **Ne üzerinde çalışmak istiyorsunuz?** (projenin `AIIQ.md` dosyası olur) ve + menülü **Bağlam**: Dosya yükle, Klasör yükle (yapısı korunur), Yerel klasör bağla (sistem penceresi; ilki proje klasörü, diğerleri ek klasör olur), Yeni klasör oluştur; dosya ve klasörler sürükleyip bırakılabilir. Ortam paneli hemen yeni projeye geçer.
- **Uygulama fabrikası sekiz aşamayı dürüst tutar:** yeniden yazılan liste aşamalara eşlenir, liste model için hiç kapanmaz, açık aşamayla gelen özet işe geri gönderilir ve aşamalar artık çıktısı olmadan sonda işaretlenmez. `wsl_env` yerel `body` argümanını, metin olarak `sql` / `query`'yi kabul eder, SQL'den önce eksik veritabanını oluşturur ve `/C:/...` yolları çalışır.
  - Farklı bir sayfaya aynı tarayıcı bakışı (her gezintiden sonra `browser_snapshot`) artık döngü sayılmaz: sayfanın adresi çağrının parçasıdır, QA aşaması "araçlar kapatıldı" ile kesilmez. Her görevin izi döngünün neden bittiğini de yazar (`end`: neden, son yanıtın sonu, araçları neyin kapattığı).
  - İkinci bir `name=` içeren etiket (`<tool name="wsl_env" action="db" name="task_tracker">`) aracın kendi argümanı olarak okunur; önceden "task_tracker" adlı bilinmeyen bir araç çağrılıyor, model sonunda vazgeçiyordu. Açık aşaması olan fabrika görevinde boş tur, açık aşamanın adıyla en çok dört kez işe geri gönderilir.

## v0.25.0 ile gelenler (telefondan uzaktan kontrol, kurulum profilleri, Uygulama fabrikası, telefonda çalışan terminal)

- **Uzaktan kontrol (Ayarlar > Uzaktan kontrol):** bilgisayar açık kaldıkça uygulamayı telefondan ya da başka bir bilgisayardan kullanın: görev verin, ilerlemeyi izleyin, adımları onaylayın.
  - **Varsayılan olarak kapalı.** Açılınca uygulama yerel ağda ayrı bir portta da yayınlanır (varsayılan 8301); 8300'deki ana uygulama yalnızca bu bilgisayarda kalır.
  - **QR kodla eşleştirme:** 10 dakika geçerli, tek kullanımlık 8 karakterlik kod (10 yanlış denemede geçersiz olur). Her cihaz HttpOnly çerezde kendi anahtarını alır; yalnızca özeti saklanır (`data/remote.json`). Eşleşen cihazlar son ziyaretleriyle listelenir; çöp kutusu erişimi hemen kaldırır. Eşleşmemiş bir cihaz hiçbir veriye ve canlı olaya ulaşamaz.
  - **Güvenlik:** telefondan gönderilen görevler varsayılan olarak **Onay iste** modunda çalışır; uzaktan kontrol ayarları yalnızca bilgisayarda değiştirilir; **Bilgisayarı uyanık tut** açıkken Windows uykuya geçmez.
  - **Ev dışından (Cloudflare tüneli):** hesap gerektirmeyen ücretsiz bir https adresi, mobil veriyle de; `cloudflared` aynı ekrandan kurulur (winget).
  - **Bildirimler:** sayfa arka plandayken biten ya da onay bekleyen görev sistem bildirimi gösterir (https ya da bu bilgisayar).
- **`install.bat` / `install.sh` kurulum profilleri (TR / EN):** ilk soru neyin kurulacağını seçer:
  - **AI Chat:** sohbet ve araştırma, en az bağımlılık
  - **Developer:** Git, GitHub CLI, WSL2'de PHP + MySQL, mobil test
  - **Creator:** FFmpeg, yerel sesler, Türkçe ses paketleri
  - **Ultimate:** bütün modüller
  Daha büyük bir profille yeniden çalıştırınca yalnızca eksikler eklenir; `AIIQ_PROFILE=chat|developer|creator|ultimate` (ya da 1-4) sormadan seçer. Profil Hakkında sayfasında görünür.
- **Uygulama fabrikası (+ menüsü > Uygulama fabrikası):** tek istek, sekiz sabit aşamada bir uygulama; aşamalar fabrika panosunda görünür: sistem mimarı, backend, frontend, veritabanı, sunucu (PHP / MySQL için WSL2), QA, güvenlik, yayın (ZIP, SQL, README, kurulum). Her aşama Tamamlandı / Çalışıyor / Bekliyor gösterir; panonun altındaki düğmeler canlı önizlemeyi, sunucu loglarını, veritabanını (phpMyAdmin ya da SQL dosyası) ve proje paketini açar.
- **Telefonda terminal (Süreçler paneli):** süreç listesi tam genişlikteki terminalin üstünde çip satırına dönüşür, uzun satırlar sarılır, komut satırı rahat yazılacak boyutta (iPhone'da yakınlaştırma yok) ve Çalıştır düğmesi var; Büyüt paneli ekranın çoğuna açar. Süreçler geçici betik adı yerine yazdığınız komutla adlandırılır.
- **`run.bat` / `run.sh` tarayıcıyı ancak sunucu yanıt verince açar;** sabit bekleme yavaş açılışta "bu sayfaya ulaşılamıyor" gösteriyordu.

## v0.24.0 ile gelenler (Ortam paneli: sohbetin yanında klasör, talimatlar, bellek listesi, ortam değişkenleri, bağlam ve çıktılar)

- **Ortam paneli:** üst çubuktaki yeni düğme açar; açık/kapalı durumu ve açık bölümler hatırlanır. Geniş ekranda sohbetin yanında sütun (sola ya da sağa taşınır), tablette ve küçük dizüstünde sohbetin üstüne açılan çekmece, telefonda alt sayfa.
  - **Klasör:** sohbetin çalıştığı klasör; Gezginde göster, Terminal aç (Windows Terminal, yoksa cmd; macOS'ta Terminal), Yolu kopyala, Dosyalar.
  - **Talimatlar:** projenin `AIIQ.md` dosyası ve tüm sohbetler için genel kurallar, yerinde düzenlenir. **Yapay zekâ ile taslak:** seçili model klasörü (README, package.json, composer.json, pyproject...) okuyup yığını ve gerçek kurulum / çalıştırma / test komutlarını içeren bir AIIQ.md taslağı yazar; Kaydet'e basılana kadar hiçbir şey kaydedilmez.
  - **Bellek:** hatırlanan her kural kapsamıyla (Proje / Genel) ayrı satırda; modelin kaydettiklerinde tarih ve 🤖 işareti. Tek kural düzenlenir ya da silinir; dosyanın diğer satırları olduğu gibi kalır.
  - **Otomatik bellek anahtarı:** kapalıyken `remember` aracı hiçbir şey kaydetmez ve modele kuralı size bırakması söylenir.
  - **Proje başına ortam değişkenleri:** `DATABASE_URL`, API anahtarları... `run`, `start` ve `wsl_env run` komutlarına verilir (WSL içinde export edilir). `data/project_env.json` içinde saklanır, proje klasörüne ve git'e asla yazılmaz; adında KEY, TOKEN, SECRET, PASS, AUTH geçenler sayfaya geri gönderilmez (değiştirmek için yeni değeri yazın). Projesiz sohbetin kendi değişkenleri olur; proje silinince değişkenleri de silinir.
  - **Bağlam:** doluluk, kategorilere göre dağılım, sıkıştırma eşiği kaydırıcısı ve Şimdi sıkıştır. **Çıktılar:** bu sohbette yazılan dosyalar.
- **Mesaj kutusu kendi genişliğine uyar:** araç çubuğu (izin, model, çaba, düşünme, ses) artık ekranın değil kutunun genişliğine göre davranır; masaüstünde yan paneller sohbeti daralttığında taşmaz.
- **README:** "Yenilikler" yalnızca son sürümü içerir; eskileri bu dosyada.

## v0.23.0 ile gelenler (WSL2'de PHP / MySQL test sunucusu: install.bat ya da model kurar, her PHP sitesinde kullanılır)

- **`install.bat`'ta tek soru:** WSL2'de PHP / MySQL test sunucusu - Ubuntu 24.04 + Apache + PHP 8 + MySQL + phpMyAdmin + Composer (ve curl, git, unzip, rsync). Kurulum bilgisayarda olanı gösterir ve yalnızca eksikleri kurar; canlı ilerleme çubuğu ve kalan süreyle (her paket açılırken ve kurulurken sayılır). `AIIQ_WSL=1` / `0` sormadan yanıtlar.
  - WSL'de zaten olan Ubuntu kullanılır (Docker Desktop'ın varsayılan dağıtımına dokunulmaz); yoksa Ubuntu 24.04 Linux kullanıcısı sorulmadan kurulur
  - o Ubuntu'da kurulu MariaDB korunur ve kullanılır: yanına MySQL kurulmaz (bu MariaDB'yi ve verisini kaldırırdı)
  - WSL'in kendisi yoksa Windows bir kez yönetici izni ve yeniden başlatma ister; kurulum bunu söyler, sonraki çalıştırma devam eder
- **Modeller bunu tanıyor - `wsl_env` aracı:** PHP, Laravel, WordPress, MySQL, phpMyAdmin ya da Composer işinde kendiliğinden açılır. Önce `status`; hazır değilse model `setup`'ı kendisi çalıştırır. Sonra:
  - `site`: proje klasörünü Apache ile kendi portunda yayınlar (`http://localhost:8090/`, `8091`...), `.htaccess` ve mod_rewrite açık, Laravel / Symfony `public/` kendiliğinden bulunur; `copy=true` Linux içindeki bir kopyayı yayınlar (daha hızlı, yüklemeler yazılabilir)
  - `db`: DSN, kullanıcı ve şifresiyle utf8mb4 veritabanı; `sql`: SQL ya da döküm içe aktarma
  - `run`: proje klasöründe her Linux komutu (composer install, php artisan migrate, phpunit)
  - `test`: her dosyada `php -l`, projede varsa PHPUnit / Pest, sayfa isteği, sayfadaki ve sitenin kendi Apache kaydındaki PHP hataları
  - phpMyAdmin `http://localhost:8088/phpmyadmin/` adresinde; hepsi Windows'tan ve tarayıcı araçlarından açılır
- **İstemler ve yetenek:** çalışma kuralları ve `localhost-project` yeteneği PHP / MySQL sitelerini `php -S` ya da XAMPP yerine WSL sunucusuna yönlendirir (`php -S` WSL kurulamadığında yedek olarak kalır).
- **Gerçek bilgisayarda ölçüldü:** PHP 8.3 ve MariaDB 10.11 olan bir Ubuntu 24.04'e Apache 2.4.58, phpMyAdmin ve Composer 2.7.1 eklendi (110 paket); PHP + MariaDB sayfası Windows'tan 8090 portunda, phpMyAdmin 8088'de açıldı.
- **README:** sürümün öne çıkanları artık "AI IQ 300 nedir?" bölümünün altında; yol haritası kaldırıldı (video düzenleyici, görsel üretimi ve stok servisleri önceki sürümlerde, WSL2 sunucusu bu sürümde geldi).

## v0.22.0 ile gelenler (tam ElevenLabs entegrasyonu, tüm bulut sesleri için kalan kredi, her yerde duygulu seslendirme, gruplanmış Sesler sayfası)

- **ElevenLabs tam entegrasyon:**
  - anahtarınızın kullanabildiği **tüm modeller** canlı listelenir (v4, v4 Turbo, v3, v3 Conversational, Multilingual v2, Flash/Turbo v2.5 ...), adı ve dil sayısıyla; duygu oynayan modeller önce gruplanır
  - **uygulama içinde ses kütüphanesi:** ElevenLabs topluluk kütüphanesi (10.000'den fazla Türkçe ses): arama, dil, aksan, kategori, plan, kullanım alanı, cinsiyet, yaş, öne çıkanlar ve sıralama (popüler, en yeni, en çok kullanan, en çok karakter); dinleyin, hesabınıza **Ekle**yin, ★ ile varsayılan yapın
  - **Seslerim:** dinleme, varsayılan yapma, kendi veya eklenen sesi silme (yuva boşaltır)
  - **ElevenLabs'e klon:** klon stüdyosunda temizlenen kayıt ya da kayıtlı kendi sesiniz **ElevenLabs'e gönder** ile anlık ses klonu olur (isteğe bağlı ElevenLabs gürültü temizliği)
  - **pro ses ayarları:** stabilite (v3: Yaratıcı / Doğal / Sağlam), benzerlik, stil abartısı, konuşmacı güçlendirme, dil zorlama ve ses kalitesi (MP3 128 / 192 / 32 kbps). Siz ayarlayana kadar hepsi otomatiktir (duyguyu izler); modelin kullanmadığı ayarlar soluk görünür, bir ayarı reddeden plan ya da model bir kez sade istekle yeniden denenir
- **Kalan kredi / bakiye:** ElevenLabs gerçek bakiyeyi verir (kalan karakter, yenilenme tarihi, ses yuvaları, klon izni). OpenAI, Google, Gemini ve Azure anahtarla bakiye yayımlamaz; bu yüzden uygulamanın bu ayki harcaması (karakter, istek) ve Google/Azure ücretsiz kotasından kalan gösterilir, servisin fatura sayfası bir tık uzakta.
- **Her motorda ve ses çıkan her yerde duygulu seslendirme:** tek duygu (14 ruh hâli), duygu yoğunluğu ve satır içi etiketler (`[laughs]`, `[sighs]`, `[whispers]` ...) sesli yanıtlarda, yazıdan seste, Video Stüdyosu seslendirmesinde, `text_to_speech` aracında, klon stüdyosunda ve önizlemelerde çalışır. Her motor kendi yoluyla uygular:
  - ElevenLabs v3/v4 ses etiketlerini oynar
  - Gemini TTS ve gpt-4o-mini-tts konuşma yönergesi alır
  - Azure SSML express-as stilini kullanır
  - duygulu yerel paketler (Seda, Ahenk, Ahenk Cep, Kızagan, Trendyol, Fish, Pocket) duyguyu kendi stillerine eşler, cümle cümle
  - Chatterbox abartı (exaggeration) değerini artırır/azaltır
  - diğerleri küçük hız/perde ayarı alır
  Etiket hiçbir zaman sesli okunmaz ve altyazıda görünmez. Seçili sesin yanındaki rozet duyguyu gerçekten oynayıp oynamadığını söyler; **Ayarlar > Sesler > Duygu rehberi** motorlarınızı türe göre listeler, uygulama içi rehberde tam bir makale var.
- **Sesler sayfası gruplandı:** tek uzun sayfa yerine altı sekme - Varsayılan ses ve ton, Motorlar, Yerel paketler, Bulut sesleri, Klon stüdyosu, Duygu rehberi. Son sekme hatırlanır.
- **Bulut motoru ayarları sesi seçtiğiniz yerde:** varsayılan ses seçicisi bir bulut motoruna süzüldüğünde (ya da varsayılan ses bir bulut sesiyse) o motorun modeli, ses ayarları, kalan kredisi ve (ElevenLabs'te) ses kütüphanesi seçicinin hemen altında açılır. Bulut sesleri sekmesiyle aynı ayarlardır.
- **İlk ses listesi daha hızlı:** son bulut ses listeleri saklanır; yeniden başlatmadan sonra seçiciler onlarla hemen açılır, taze listeler arka planda gelir.
- **Telefonda Video Stüdyosu:** sahne, kendisi oluşmadan önce ölçülüyordu; telefonda önizleme ekrandan taşıyordu. Artık göründüğü anda ölçülür ve ekranın içinde kalır.

## v0.21.0 ile gelenler (18 yerel Türkçe ses paketi, bulut sesleri, ses klonlama stüdyosu, sonuna kadar çalışan dil çevirici)

- **Ses paketleri:** 18 açık kaynak Türkçe TTS motoru Ayarlar > Sesler'den ya da kurulumdan kurulabiliyor:
  - hafif (CPU): Seda, Clarvia Tiny, Supertonic 3, EMA Lightning, Ahenk Cep, Pocket-TTS Türkçe
  - orta: MMS-TTS (Meta), Türkçe VITS, VITS-OpenBible, XTTS v2, Anka-TTS, Freya-TTS, Drifting-TTS
  - GPU: Kızagan, Trendyol-TTS, Ahenk (VoxCPM), Nefes 0.5, Fish S2 Pro
- **Her paket kendi ortamında:** `data/tts/<ortam>/venv`, uv ile kuruluyor. PyTorch bilgisayara göre seçiliyor (CUDA, Apple MPS ya da CPU); aynı kütüphaneleri kullanan paketler tek ortamı paylaşıyor. Uygulamanın kendi Python'una dokunulmuyor.
- **Her bilgisayara uyuyor:** uygulama NVIDIA GPU'yu ve belleğini denetliyor. CUDA isteyen paket, CUDA olmayan bilgisayarda işaretleniyor ve kurulmuyor (`--force` yine de kurar). GPU'da daha iyi olan paketlerde "burada yavaş" yazıyor.
- **Kurulumda ölçülüyor:** paketin her sesi bir deneme cümlesi okuyor. Perdesi ölçülüyor; kadın/erkek etiketleri tahmin değil, gerçek.
- **Duygular ve klonlama:** duygu destekleyen paketlere (Seda, Pocket, Ahenk, Kızagan ...) duygu seçici geldi. Klonlayan paketler (XTTS, Anka, Pocket, Kızagan) kendi referans seslerinizi kullanabiliyor.
- **Lisanslar görünüyor:** ticari kullanıma kapalı paketler (MMS, XTTS, Anka, Fish) işaretli. Şartları olan paketler kurulmadan önce onay istiyor.
- **Kurulum:** `install.bat` / `install.sh` hangi ses paketlerinin kurulacağını soruyor:
  - hiçbiri, hafif, hafif + orta, uyan hepsi, GPU paketleri CPU'da da ya da seçilenler (boyut, lisans ve bu bilgisayara uyumla numaralı liste)
  - ilerleme çubuğu ve kalan süre gerçek indirme boyutunu izliyor; kurulu paketler atlanıyor, diske sığmayan paket atlanıyor, kopan indirme bir kez daha deneniyor
  - paketler tek tek kuruluyor, her birinin modeli sonrakinden önce kapatılıyor
  - `AIIQ_TTS` soruyu sormadan cevaplıyor. Komut satırından: `python backend/voice_packs.py light|medium|gpu|all|<adlar> [--force] [--remove] [--measure]`.
- **Ses klonlama stüdyosu (Ayarlar > Sesler):** kendi sesinizin kaydını getirin (dosya ya da mikrofon, onayla):
  - stüdyo kaydı ölçüyor: konuşma süresi, sinyal/gürültü, gürültü tabanı, kırpılma, perde ve 0-100 klon kalitesi puanı; öneriler de veriyor (çok kısa, gürültülü, kırpılmış, kısık)
  - kaydı temizliyor: uğultu filtresi, tık giderme, gürültü azaltma (güç ayarıyla), sert s giderme, sessizlik kırpma ve ses seviyesi; her biri açılıp kapatılabiliyor. Canlı testte gürültü tabanı -31'den -51 dB'e, puan 55'ten 97'ye çıktı
  - orijinali ve temizlenmişi dinliyorsunuz, sonra kurulu her klonlama motorunun (Chatterbox, XTTS v2, Anka, Pocket, Kızagan) istediğiniz metni sizin sesinizle okumasını dinliyorsunuz
  - "Sakla" onu seslendirici olarak ekliyor: her klonlama motoru listeliyor (`xtts:ref-<ad>` ...); "Sakla ve varsayılan yap" onu Türkçe ses yapıyor
  - Anka'ya (F5-TTS) kaydın kendi metni veriliyor (faster-whisper ile bir kez yazıya çevriliyor), böylece sesi gerçekten klonluyor
- **Bulut sesleri (Ayarlar > Sesler):** ElevenLabs, OpenAI TTS, Google Cloud Text-to-Speech, Gemini TTS ve Azure AI Speech; her biri sohbet sağlayıcıları gibi bir kart (API anahtarı, test, ses modeli, aç/kapa; Azure bölgesini de soruyor). Anahtarı girilen servis seslerini tüm ses seçicilere ekliyor, ElevenLabs'teki kendi klonlarınız dahil. Test hiçbir şey okutmadan anahtarı denetliyor. Bulut sesleri yalnızca siz seçtiğinizde kullanılıyor: otomatik yedek sıralama kredinizi asla harcamıyor. Anahtarlar `secrets.json`'da kalıyor ve yalnızca başlıkta gönderiliyor.
- **Her ses seçicide motor filtresi:** gruplu (tüm yerel, ses paketleri, klonlanmış seslerim, bulut, çevrimiçi / Piper, Kokoro, Chatterbox / adıyla her kurulu ses paketi / her bulut servisi), aranabilir ve dil listesi gibi seçili dildeki ses sayısıyla.
- **Motor sırası her motoru listeliyor:** kurulan ses paketleri yedek sıraya kendiliğinden giriyor (çevrimiçi seslerden önce), kaldırılınca çıkıyor; anahtarı girilen bulut servisleri sona ekleniyor ama açılana kadar orada kapalı kalıyor, böylece yedek sıralama kendi başına kredi harcamıyor. "Hızlı" kalitede yavaş büyük paketler, Chatterbox gibi, yedekte atlanıyor.
- **Paket sesleri her yerde:** önizlemede, sesli yanıtlarda, seslendirmede ve video stüdyosunda çalışıyor. Ses seçici "Türkçe ses paketleri" ve "Klonlanmış seslerim" diye süzebiliyor. Adında boşluk olan XTTS konuşmacıları ("Ana Florence") artık "unknown voice" hatası vermiyor; kurulumda perdesi ölçülemeyen ses, ilk konuştuğunda ölçülüyor.
- **Ses modelleri için bellek koruması:** aynı anda en fazla üç model yüklü kalıyor. Yeni model yüklenmeden önce en uzun süredir boşta duran kapatılıyor; yine sığmayan model açık bir mesajla reddediliyor. Aynı anda yüklenen büyük modeller 32 GB'lık bir bilgisayarın belleğini bitirip mavi ekrana yol açmıştı. Boştaki modeller 10 dakika sonra arka planda da kapanıyor.
- **Dil çevirici sonuna kadar çalışıyor:** dil eklemek ~2.000 metni tek istekte çeviriyordu ve istek zaman aşımına uğruyordu. Artık sunucuda parça parça, aynı anda üç parça çevriliyor. Ayarlar > Diller'de ilerleme çubuğu ve alt alta parçalar görünüyor (sırada / çevriliyor / tamam / başarısız), sonunda "Çeviri tamamlandı" yazıyor. Sürekli başarısız olan parça tüm dili bozmak yerine İngilizce kalıyor (Almanca: 44 parça, 2.000 metin, 35 sn).
- **Paket başına bir işçi:** paketin modeli cümleler arasında yüklü kalıyor. Seslendirme ya da `text_to_speech` onu diğer sesler gibi kullanıyor (`seda:v03`, `pocket:female_1`, `supertonic:M1`, `xtts:ref-<ad>`).
- **Sürüm notları taşındı:** README'ler her sürümü taşımak yerine CHANGELOG.md / CHANGELOG.tr.md'ye bağlantı veriyor.

## v0.20.1 ile gelenler (modeller uygulamaya uyuyor: başıboş tur yok, tahmin edilen yol yok)

İki NVIDIA modeliyle çalışırken bulunan sorunlar aşağıda. Hepsi düzeltildi.
- **Başıboş tur yok:** bir model tek turda bir araç çağrısının içine 131.072 token boş çıktı yazdı (995 sn). Sonraki istek bunun hepsini taşıdı (141K token'lık istem) ve görev "unutkan" göründü. Artık:
  - boş akış denetimi araç çağrısı argümanlarına da bakıyor
  - tekrar denetimi her büyük argümana bakıyor
  - çağrılarından sonra uzun süre yazmayı sürdüren modelin akışı kesilip çağrıları çalıştırılıyor
  - boş satır yığınları geri gönderilmiyor

  Aynı beş dosyalı görev 17 dakikadan 36 saniyeye indi.
- **Tahmin değil, gerçek yollar:** düz bir sohbet artık çalışma klasörünün dosya listesini istemde alıyor. Önceden hiç almıyordu ve modeller `shop/models.py` yerine `models/product.py` uyduruyordu. Kurallar artık yolların listeden ya da bir araç sonucundan geldiğini, çağrıdan sonra sonuçların beklendiğini söylüyor.
- **Asla hafızadan düzenleme:** bir kopmadan sonra verilen kayıt, içerikleri artık konuşmada olmasa bile "bu dosyaları yeniden okuma" diyordu; modeller de hafızadan düzenliyordu. Artık bu durumda dosya yeniden okunuyor. Sohbet defteri de "bu bir kayıttır, dosyaların kendisi değil" diyor.
- **Arama sonuçları okunuyor:** modeller 200 karakterlik özetlerden cevap veriyordu (yalnızca `web_search`). Artık en iyi iki kaynak da okunuyor; kartlarda "okundu" görünüyor.
- **Nemotron 3.5'in kendi çağrı biçimi** (`argument key=… type=…`, köşeli ayraçları yolda kaybolmuş) ayrıştırılıyor. Önceden hiçbir şey çalışmıyor, görev bu metni cevap sayıp "ok" bitiyordu.
- **Öğrenen hız sınırı:** hız denetimi altındayken gelen 429, aynı anahtarı başka bir şey de kullandığı için sağlayıcının dakikalık hızını 10 dakikalığına düşürüyor. Tek anahtarla iki koşu, bir görevde 1.171 sn geri çekilme beklemişti.
- **Henüz commit'i olmayan git:** ilk commit'ten önce `git branch` hiçbir şey yazmaz, `git checkout main` de hata verir. Artık uygulama bunu söylüyor; model de git branch/log'u 60 kez çalıştırıp durmuyor.

## v0.20.0 ile gelenler (görev iz kayıtları, temiz belge başlıkları)

- **Görev iz kayıtları:** her görev `chat/<id>/.session/traces/<görev>.jsonl` yazar; model turları (bekleme, süre, çıktı token'ı, hız) ve adımlar sırasıyla (araç, argümanlar, süre, hata) içindedir. Bunu model değil uygulama yazar; `GET /api/sessions/<id>/traces/<görev>` onu sayılarıyla döndürür.
- **Temiz belge başlıkları:** boşluksuz yazılan başlık (`###Ekranlar`, zayıf modellerin yaptığı gibi) PDF'te `###` basılı bir metin satırı oluyordu. Artık PDF, Word, PowerPoint ve HTML'de gerçek başlık; `#etiket`, `#1` ve kod olduğu gibi kalır. HTML içeriğindeki `<p>### Başlık</p>` de başlık olur.
- **Tarayıcı tuşları:** `browser_key` tuşu `key` ya da `ref` alanından da alır. Zayıf bir modelin `{"key": "F5", "keys": ""}` çağrısı üst üste üç kez reddedilmişti.
- **Dosyalar adlandırdığın klasöre gider:** "`todo/` klasöründe: index.html, style.css ve app.js", `todo/index.html` demektir. Bunları sohbetin köküne yazan model görevin sonunda bunu duyar ve dosyaları taşır.

## v0.19.0 ile gelenler (iş kaybı yok: güvenli paralel yazım, geri alma, belgelenmiş uç durumlar, CI)

- **Güvenli dosya yazımı:**
  - Her dosyanın kendi kilidi var; bir ekibin iki ajanı (ya da iki paralel çağrı) bir değişikliği birbirine karıştırmaz.
  - Dosya önce geçici bir dosyaya yazılıp yerine takılır, sonra diskteki baytlar denetlenir. Çökme ya da elektrik kesintisi eski dosyayı ya da yenisini bırakır, asla yarım yarım değil; uyuşmazlıkta eski içerik geri konur.
- **Ajanlar arasında kayıp güncelleme yok:** aynı görevin başka bir ajanının, kendisi son okuduktan sonra değiştirdiği dosyanın tamamını yeniden yazmak isteyen ajan reddedilir. Dosyayı yeniden okuması ve yalnızca kendi bölümünü değiştirmesi söylenir. `edit_file` ve ekleme her zaman dosyanın o anki hâline uygulanır.
- **Kesilen dosyalar bütün kalır:** bağlantı kopunca kaydedilen kısım asla yarım bir karakterle bitmez. Dosyaya tek bir atomik adımda eklenir; yabancı bayt içeren dosya bunları korur.
- **Durdurulan görevi geri alma:**
  - Durdurulan ya da hatayla biten görevde **Bu görevin dosya değişikliklerini geri al (N)** düğmesi çıkar. Düzenlenen dosyalar geri döner, yeni dosyalar silinir, silinenler geri gelir.
  - Yalnızca hâlâ görevin bıraktığı gibi olan dosyalara dokunulur; sonradan değiştirdiğin dosya olduğu gibi kalır ve listelenir.
  - Görevi durdurmak artık sunucularını da hemen kapatır.
- **Aynı hata, daha akıllı yardım; devre kesici yine yok:** aynı türden hata 3., 6.… kez geri gelince model daha önce denediklerinin listesini ve kök nedeni nasıl bulacağını alır. Sohbetin önceki bir görevinin de yaşadığı hata belirtilir. Bunun için hiçbir şey durdurulmaz ya da kapatılmaz.
- **Defter veri olarak gösterilir:** sohbet defterindeki dosya adları, komutlar, hatalar ve mesajlar tırnak içinde veri olarak gösterilir. Böylece bir dosya adına ya da program çıktısına yerleştirilen metin talimat gibi davranamaz.
- **Uç durumlar belgelendi:** [WORKFLOW.tr.md](docs/WORKFLOW.tr.md#4-uç-durumlar) dört şema içerir: durdurma ve geri alma, aynı dosyada iki ajan, görev ortasında model değişimi ve işe yaramayan düzeltme.
- **Kalite denetimleri:**
  - Akış / ayrıştırıcı regresyon paketi: gerçek model akışları 1–64 karakterlik parçalarla verildiğinde aynı çağrıları ve temiz metni üretmeli.
  - GitHub Actions her push'ta sürüm denetimini, frontend derlemesini ve tüm testleri çalıştırır. Sürüm etiketi `VERSION` ile aynı olmalı.

## v0.18.8 ile gelenler (sohbet defteri: model önceki işi unutmaz)

- **Uygulamanın yazdığı sohbet defteri:** her görevden sonra uygulama gerçekte olanı kaydeder. Defteri model yazmaz; çıktı tokenı harcamaz ve uydurma bilgi içeremez. Kaydedilenler:
  - sistem araçlarından ortam bilgileri, her biri tek satır
  - sohbetin oluşturduğu her dosya, boyutuyla (silinenler düşer)
  - komutlar, kullanılan araçlar, hatalar ve açık kalan maddeler
  - her görev için tek satır
- **Her istemde küçük bir özet:** sonraki görev defterin yaklaşık 200–500 tokenlık özetini görür (küçük yerel modellerde daha kısa). Sohbetin hâlâ çalışan sunucuları da canlı olarak okunup listelenir. Böylece model:
  - `system_info`'yu tekrar çağırmaz
  - klasörü tekrar listelemez
  - eski adımlar kısaltılınca dosyalarını unutmaz
- **Kararlı istem:** defter yalnızca görevler arasında değişir; istem önbelleğe uygun kalır.
- **`recall` aracı:** tam kaydı ya da bir bölümünü (dosyalar, komutlar, hatalar, görevler, ortam) okur, istenirse bir kelimeyle süzer. "Daha önce hangi dosyaları yaptın?" gibi sorular aracı kendiliğinden açar.
- Her sohbet için `chat/<id>/.session/ledger.json` dosyasında saklanır ve sohbetle birlikte silinir. Kalıcı kurallar yine `remember` ile `AIIQ.md` dosyasına gider; defter kural değil, olgu tutar.

## v0.18.7 ile gelenler (sohbette şemalar, akış şeması yeteneği, hızlı sistem araçları)

- **Sohbette Mermaid şemaları:**
  - Cevaptaki ```mermaid bloğu ya da mesaja yapıştırılan Mermaid kodu şema olarak çizilir. Stil uygulamayla uyumludur: yuvarlak yumuşak kutular, hap biçimli ok etiketleri, açık ve koyu tema.
  - Üzerine gelince açılan menüden kod kopyalanır, kod gösterilir ya da PNG / SVG indirilir.
  - **Diyagramı genişlet** tam ekran görünümü açar: yakınlaştırma (düğmeler, tekerlek, tuşlar), sürükleyerek kaydırma, sığdırma.
  - **Kodu düzenle** kod düzenleyiciyi canlı önizlemenin yanına koyar; hata satırı ve sıfırlama düğmesi vardır.
- **Akış şeması yeteneği:** modeller doğru şema türünü seçer (akış, sıralama, durum, ER, Gantt, zihin haritası…) ve yerleşim, tırnak ve renk kurallarına uyar; şemalar profesyonel görünür ve hatasız çizilir.
- **`render_diagram` aracı:** şemayı sohbetteki stille PNG ya da SVG dosyası olarak kaydeder; belgeler, PDF'ler ve README'ler için. Şemalar için asla görsel modeli kullanılmaz, çünkü okunamayan sahte yazılar üretir.
- **Çalışma şeması sayfası:** [WORKFLOW.tr.md](docs/WORKFLOW.tr.md) bir mesajın nasıl işlendiğini şemalarla gösterir.
- **Sistem bilgisi hızlı araçlara bölündü:**
  - `system_info` (özet), `hardware_info`, `software_info` ve `mobile_info`; her biri o anki tarih ve saatle başlar.
  - Sonuçlar önbelleğe alınır ve açılışta ısıtılır; tekrar çağrı anında döner.
  - Her sürücü fiziksel diskini ve türünü gösterir (SSD / HDD, NVMe / SATA). İşlemci önbellekleri MB, saat hızı temel saat olarak gösterilir.
- **Gerçek kayıtlardan düzeltmeler:**
  - Aynı son cevap artık üç kez yazılmıyor.
  - Yapılacaklar listesi, maddelerin yeniden yazılmış kopyalarıyla büyümüyor.
  - Düşünme metninde plan listesi olunca cevap birkaç harfe ("Ak") kesilmiyor.
  - `<|close|>message` gibi şablon belirteçleri gizleniyor.
  - Üçüncü neredeyse aynı web araması daha iyi bir yol önerilerek reddediliyor (depo için `gh`).
  - Kendi adıyla çağrılan MCP araçları (`github/search_repositories`) MCP sunucusuna yönlendiriliyor.
  - `file_path` / `filename` argümanları `path` olarak çalışıyor.
  - Arama sayfasının birbirine yapıştırdığı sonuçlar ayrılıyor.
  - Model kendi uygulamasını, sürümünü ve deposunu biliyor.

## v0.18.6 ile gelenler (Google ve GitHub araçları, Drive'a yükleme, bitince bitmiş kalan yanıtlar)

- **Bağlı hesabınızla Google:** Yerleşik `google` aracı Gmail (taslaklar dahil), Drive, Sheets, Docs, Calendar ve Contacts'ı kapsar. Google MCP sunucuları yanıt verirse onlar kullanılır; reddederlerse (Developer Preview) yerleşik araç devreye girer. "API'leri etkinleştirin" uyarısı gerçek bir kontrolden gelir.
- **Drive'a gerçek yükleme:** `google file=` yerel bir dosyayı yükler. 5 MB'a kadar dosyalar tek istekte gider, daha büyükleri 8 MB'lık devam ettirilebilir parçalarla. Drive'ın bildirdiği boyut kontrol edilir. İndirme sırasında gelen JSON yanıtı bir PDF'in üzerine asla yazılmaz; bir web sayfası da .pdf, .zip ya da resim adıyla kaydedilmez. Canlı test: 3 sayfalık donanım raporu PDF'i Drive'a sağlam ulaştı (NVIDIA Nemotron'da 24 sn, evren:auto'da da).
- **GitHub MCP:**
  - Issue, PR, commit ve depo istekleri bağlı GitHub sunucusuna gider.
  - Sahip adı yanlışsa kendi kullanıcı adınızı bulma ipucu verilir.
  - Yanlış yazılmış araç adı için "Bunu mu demek istediniz…" önerisi çıkar.
- **Başka araçların komutlarından beceri:** `npx skills add`, `hf skills add` ve `gradio skills add` desteklenir (yukarıya bakın).
- **Biten yanıt bitmiş kalır:**
  - Geçmiş işle ilgili bir soru ("test ettin mi?") artık bitmiş yanıtı "bir komut yazılmış ama çalıştırılmamıştı" diyerek silmez.
  - Birkaç kez tekrarlanan bir durum sorgusu başarısız komut sayılmaz.
  - Bir adımın başarısız olduğunu zaten söyleyen yanıt, tekrar tekrar yeniden yazılmak yerine korunur.
- **Kaldırma ve temizlik bir dizi hata değil:**
  - `-ErrorAction SilentlyContinue` ve `2>$null` kullanan komutlar başarılı sayılır.
  - Hiçbir şey bulamayan "kurulu mu?" kontrolleri (`Get-Command`, `where`, `npm ls -g`, `pip show`, `Test-Path`) hata değil, cevap sayılır.
  - Arka planda daemon başlatan komut hemen döner.
- **Temiz çıktı:**
  - Her biçimdeki araç çağrısı parçaları gizlenir; model akışı onları ikiye bölse bile. Buna `</minimax:tool_call>`, `<invoke>`, DSML ve Kimi işaretleri de dahildir.
  - PowerShell'de `head` ve `tail` çalışır.
  - Uzun Linear ve Notion metinleri MCP argümanı olarak geçer.
  - Tarayıcıda en üstte `return` olan JavaScript çalışır.
  - Çalışma klasörü dışındaki dosya konsol hatası yerine mesaj gösterir.

## v0.18.5 ile gelenler (kopmadan dev dosyalar, daha güçlü tarayıcı testi, kendini öldürme koruması)

- **Dev dosyalar canlı yazılır:** modelin akıttığı dosya yazılırken 2 sn'de bir diske kaydedilir, büyüdüğünü görürsün. Akış koparsa yazılan kısım kalır, model oradan devam eder, baştan yazılan içerik asla sona eklenmez (tek belge, asla iki `<!DOCTYPE>`). Canlı: NVIDIA Nemotron 3 Ultra 152.690 karakterlik oyunu tek çağrıda yazdı (660 sn), tarayıcıda test etti, tek hatasını küçük bir düzeltmeyle giderdi.
- **Sağlayıcı süre sınırları ölçülür:** bazı sağlayıcılar istek başından ~300 sn sonra bağlantıyı kapatmadan veri göndermeyi bırakıyor (NVIDIA: `max_tokens` ile görüldü). Sınır sağlayıcı başına öğrenilir (oradaki tüm modeller için aynı), akış 90 yerine 12 sn sonra kesilir, o sağlayıcıda dosyalar sınıra sığan parçalarla yazılır.
- **Uygulama kendi görevi tarafından kapatılamaz:** bir model port boşaltmak için `taskkill /f /im python.exe` çalıştırıp uygulamanın kendisini kapattı. python / node süreçlerini adla öldürmek (taskkill /im, Stop-Process -Name, pkill, killall...) her kipte reddedilir; tek PID ya da stop aracı çalışır. `python -m http.server 8080` portları da artık görülüyor.
- **İnsan gibi tarayıcı testi:** tıklama önce yerini denetler; yanıp sönen buton beklemeden tıklanır, üstü örtülü butonda örten katman adıyla söylenir (tıklama başına 6 sn yerine 0,2 sn); oyunlar ve kaydırıcılar için basılı tutma, sürükleme ve tuşu basılı tutma; birden çok ifadeli JavaScript, `undefined` kendi adıyla, öğeler HTML olarak; yakalanmayan hatalar türü ve satırıyla (`ReferenceError ... (at index.html:3106:21)`); eksik favicon ya da önceki sayfanın hatası artık sayfa hatası sayılmaz; gizli (opaklığı 0) ekranlar okunmaz; "1.5s", "200px" gibi değerler adımı durdurmaz.
- **Düzeltmeler:** başlatılan sunucu "tarayıcıda test et ve hataları düzelt" maddesini artık kapatmaz; `timeout /t` ve bozuk eski sunucular için net ipucu; browser_check hiç durulmayan sayfalarda çalışır ve tarayıcısını her zaman kapatır; indirmeler üst üste yazılmaz.

## v0.18.4 ile gelenler (MCP kütüphanesi, # araç kısayolu, arama kartları, hız göstergesi)

- **MCP kütüphanesi:** Ayarlar > MCP'de kategorili (belgeler, geliştirme, verimlilik, yapay zekâ, araçlar) ve aramalı 16 hazır sunucu: DeepWiki, Context7, Microsoft Learn, Cloudflare Docs, Hugging Face, GitHub, Sentry, Notion, Linear, Git, Playwright, Fetch, Time, Memory, Sequential Thinking, Everything. **Kayıt defterinde bul** resmi MCP kayıt defteri, npm ve GitHub'da arar, sunucuyu tek tıkla ekler.
- **MCP araçlarını kendiniz çağırın:** **Dene**, aracın argümanlarından oluşan bir formla aracı çalıştırıp sonucu gösterir; **Sohbette kullan** onu mesaj kutusuna gönderir. Mesaj kutusunda **#** yazın (/ ve @ gibi), çalışan bir aracı seçin: değişkenleri çipin altında alan olarak açılır (çipe tıklayıp değiştirebilirsiniz), değerler mesajla gider ve model tam olarak o aracı çağırır. Kopyalanan mesaj yapıştırınca araç ve değişken çiplerini korur. Seçilen aracın sunucusu kapalıysa önce başlatılır; kurulu olmayan hazır bir sunucuyu model kendisi bağlar (mcp_add), diğerlerini tek cümleyle söyler (tahmin ve tekrar yok). Modelin {"arguments": {...}} diye sardığı değişkenler açılıyor (sunucuya boş gidiyordu).
- **Arama sonuçları kart olarak:** web aramalarında her kaynak site ikonu, başlık, adres ve iki satır özetle gösterilir (modelin açtığı sayfalarda "okundu"); adım satırında site ikonları, ham metin katlanmış alanda. Fotoğraf aramalarında da aynı kart: küçük fotoğraf, yanında site, başlık, yazar, lisans ve boyut.
- **Hız göstergesi:** geçen sürenin yanında model yazarken canlı token/sn (saniyede bir küçük olay, akışın kendisinden ölçülür, modele ek çağrı yok), görev bitince ortalama (ör. 187.60 token/sn ort.); dışa aktarılan adımlarda her adımın süresi ve hızı. Mobil ve gece moduna uygun.
- **Düzeltmeler:** kırmızı KaTeX sızıntıları (bir bloğun kapanış $$'ı sonrakinin açılışıyla eşleşiyordu); modelin "done" diye işaretlediği yapılacaklar açık kalıp döngüye giriyordu (durum kelimeleri artık anlaşılıyor); Openverse fotoğraf lisans filtresi bir yorum satırına kaymıştı, ticari olmayan fotoğraflar geliyordu; doğru Türkçe yanıtlar "çeviriye" gönderiliyordu (para / de / internet gibi kelimeler İspanyolca ya da Felemenkçe sayılıyordu) - ortak kelimeler artık sayılmıyor, araya kaçan yabancı alfabe sözcüğü yalnızca kendi satırında düzeltiliyor, yanıtın tamamı yeniden yazılmıyor; kod örneği sorusunda model artık dosya yazıp derlemeye zorlanmıyor.

## v0.18.3 ile gelenler (her yerde LaTeX, model hızı, daha sağlam akış)

- **Her yerde LaTeX:** formüller ($...$, $$...$$, \(...\), \[...\]) nihai yanıtta, mesajınızda, canlı düşüncede ve "Düşündü"de KaTeX ile çiziliyor; mesaj kutusu yazdığınız formüllerin küçük bir önizlemesini gösteriyor. Para ifadeleri ("$5 ve $10") metin olarak kalıyor.
- **Model hızı:** her görevin süre satırı çıkış hızını gösteriyor (token/sn; sağlayıcı kendi sayısını gönderirse o); canlı düşünce adımı model yazarken gösteriyor. Ölçülen: EVREN deepseek-v4.1-flash 3.479 tokenlık yanıtta ~17 token/sn.
- **Yanıtta yanlış "akış durdu" yok:** Evren yanıtın ortasında 45 sn'den uzun duraklayıp devam edebiliyor; nihai yanıta artık en az 90 sn (kendi temposu x 6, en çok 150 sn), düşünceye 60 sn tanınıyor ve kesmeden hemen önce bağlantı yeniden denetleniyor; az önce yavaşlayan sağlayıcı kopmuş sayılmıyor. 3.479 tokenlık yanıt hiç kesilmeden bitti.
- **Düşüncenin tamamı saklanıyor:** canlı kutu son 6.000 karakteri gösteriyor (hız için); biten "Düşündü" artık 30.000 karaktere kadar saklıyor (önce 6.000'di).
- **WebSocket:** sunucu ping'ine yanıt için 60 sn (meşgul bir an veya arka plandaki sekme olay akışını düşürmüyor); sayfa kendiliğinden yeniden bağlanıyor, kısa kopma tam olarak yeniden oynatılıyor. Ölçüldü: 195 adımlı sohbet ~0,15 sn'de açılıyor (29 MB); 6 KB'lık 1.500 düşünce güncellemesi parti başına 4,8 ms'de, uzun görev olmadan uygulandı; düşünce ayrıştırıcısı güncelleme başına 0,13-1,1 ms.

## v0.18.2 ile gelenler (okunur düşünce, gerçekten farklı şablonlar, Tümünü gör'lü şablon galerisi)

- **Okunur düşünce:** gerçek modellerde ölçüldü - deepseek-v4.1 ve gpt-oss düşünceyi hiç satır sonu olmayan tek blok gönderiyor, Nemotron satır ve liste, qwen3.8 kısa paragraflar kullanıyor. Düz blok artık paragraflara bölünüyor (cümle sonları, "Wait / But / Ama / Şimdi" gibi geçişler); model HTML ya da Markdown gönderirse render ediliyor, kod Monaco çerçevesinde. Başka hiçbir şey eklenmiyor; canlı kutu hızlı modellere yetişiyor.
- **Excel şablonları gerçek tasarımlar:** pano (başlık bandı, canlı =SUM / =AVERAGE formüllü KPI kutuları, çizgi grafik), bütçe (özet kutuları, toplam satırı, sütun grafik), tablodaki tarihleri işaretlenmiş yıllık takvim sayfası, durum renkleri / ilerleme çubukları / haftalık Gantt'lı proje takibi, satış hunisi (KPI sayıları, aşama renkleri, çubuk grafik), performans karnesi (trafik ışıkları), stok (kritik satırlar kırmızı).
- **Galeride her format farklı:** Excel küçük resimleri her düzenin ürettiği şey olarak çiziliyor; sunumlar kendi kapak slaytıyla (koyu, gradyan, split, minimal, köşe) deste görünümünde; PDF / Word sayfaları belge türüne uygun içerikle (memo kararları, fatura kalemleri ve toplam, özgeçmiş, makale, imzalı yazı).
- **Galeri:** oklar iki uçta pasifleşiyor; "Tümünü gör" kartı formatın tüm şablonlarını, aşağı kaydırdıkça devamı yüklenen bir pencerede açıyor.
- **Başlık ve antet içeriğe göre:** şablon yalnızca tasarımdır - make_doc şablonun kendi adını başlık, örnek bölümlerini bölüm başlığı yapan belgeyi reddediyor; antetli şablonlar bu belgenin kendi kurum satırlarını alıyor (make_doc header= / footer=), hazır antet asla yer tutucu satır basmıyor.
- **Denetlendi:** internet kopması ve geri gelmesi (görev bekleyip aynı modelle sürüyor; arayüz çevrimdışı -> çevrimiçi gösteriyor), olay / WebSocket yolu (sınırlı kuyruklar, toplu gönderim, birleştirme).

## v0.18.1 ile gelenler (daha hızlı ve sakin akış, 34 şablon, okunur düşünce)

- **Yanlış "akış koptu" kesmeleri bitti:** Evren / DeepSeek üzerinde ölçüldü: dosya yazan araç çağrısı 5-12 sn arayla parça parça geliyor (yoğunlukta daha uzun). Bağlantı denetimi bu sağlıklı akışları 30-48 sn'de kesiyor ve her yeniden denemede bütün istem yeniden okunuyordu - "modeller yavaşladı"nın asıl nedeni buydu. Kesme artık akışın kendi temposuna göre (en az 90 sn, dosya ortasında 150 sn), sunucu canlı tutma sinyali gönderirken hiç yapılmıyor; kısa normal duraklamalar "sağlayıcıdan veri gelmiyor" uyarısı vermiyor ve canlı düşünceyi cümle ortasında kapatmıyor.
- **Düşünce düzgün görünüyor:** düşüncedeki temel HTML (`<p>`, `<br>`, `<b>`, listeler, başlıklar, bağlantılar) biçimli metne çevriliyor, Markdown render ediliyor, paragraflar boşluklu; modelin düşünürken yazdığı kodlar (Python, HTML sayfası, JS, CSS, SQL, PowerShell, Kotlin) hem canlı düşüncede hem "Düşündü"de Monaco kod çerçevesinde görünüyor.
- **Şablonlar:** 34 hazır şablon (faaliyet raporu, vaka çalışması, teknik makale, fiyat teklifi, prosedür, iş planı, akademik makale, bülten, teknik şartname, pazarlama planı, resmi yazı, satış hunisi, stok takibi, performans karnesi, kişisel bütçe, ürün lansmanı, eğitim, proje başlangıcı, satış teklifi...); yeni kapak stilleri (split, editoryal, köşe), numaralı / alt çizgili / büyük harfli başlıklar, çizgili / yumuşak tablolar. Şablon Oluşturucu artık aracına gerçekten sahip: referans PDF / Word / PowerPoint / görseli tek adımda okuyor (palet, yazı tipleri, başlıklar, kapak) ve şablonu kaydediyor - 8+ dakika yerine yaklaşık 1 dakika.
- **Gönderilen mesajda çipler:** mod ve şablon çipleri sohbette de çip olarak kalıyor (ham talimat metni yok); sohbet başlığı da bunları kullanıyor.
- **Dosyalar:** cevaptaki dosya adı yalnızca dosya gerçekten varsa tıklanır çip oluyor (artık "HTTP 404" açan ".docx" çipleri yok); güncelleme sonrası yenilenme aynı sohbete ve açılmakta olan görüntüleyiciye dönüyor; tüm görüntüleyiciler önceden yükleniyor.
- **Belgeler:** KPI kartları asla taşmıyor (uzun değer küçülüp satır kırıyor), yatay PDF gerçekten yatay, kısa tablolar başlık satırından ayrılmıyor.
- **Tarih ve saat:** `system_info` bugünün tarihi, saati, günü ve saat dilimiyle başlıyor; sistem isteminde güncel saat var.
- **Sağlayıcılar:** MiniMax, Moonshot (Kimi), Z.ai (GLM), Requesty, Vercel AI Gateway, Poe ve Baseten kendi OpenAI uyumlu adreslerini kullanıyor (yerel LiteLLM gerekmez). Canlı anahtarlarla gerçek denetim: Evren, Groq, Gemini (emekli model -> halefi), NVIDIA, Cloudflare, OpenRouter.
- **Şablonlar artık gerçek tasarımlar:** 8 sayfa düzeni (kapaklı rapor, antetli resmî yazı - logo, sağda tarih, altbilgide adres -, not/memo, akademik, iki sütunlu dergi, fatura/teklif, özgeçmiş, minimal), her birinin kendi yazı tipi, kenar boşlukları, başlıkları ve tabloları var - PDF, Word, PowerPoint (kapak ve içerik slaytı görünümleri) ve Excel'de (başlık görünümleri). Galeri küçük resimleri belge motorunun kendisiyle çizilir: seçtiğiniz neyse çıktı odur.
- **Şablon Oluşturucu referansınızı kopyalar:** referansın paletini, yazı tiplerini, her satırın mm cinsinden konumunu / hizasını / bölgesini, kenar boşluklarını okur ve logosunu kesip çıkarır (kılavuz çizgileri silinir); sonra düzeni, kenar boşluklarını, antet ve altbilgi satırlarını, logoyu ve kendi CSS'ini kaydeder; önizleme sayfası referansla karşılaştırılır. Antetli resmî yazı PDF'iyle test edildi.
- **Yazı tipi haritası bozuk PDF'ler her dilde doğru okunur:** dışa aktarıcının yanlış koda bağladığı harfler ("M�llî Eğ�t�m" ya da başka bir yazı sisteminin harfi) OCR oylamasıyla geri kazanılır.
- **Zayıf modeller:** şablon yalnızca tasarımı verir - örnek bölümleri asla başlık yapılmaz, aynı dolgu paragrafının birçok başlık altında tekrarı reddedilir; "söz verilen dosya diskte yok" ve "cevap kelimesi kelimesine tekrar" denetimleri artık yeteneklerin içinde de çalışır (bir qwen3 modeli önce PDF'i üretmeden bitiriyordu).
- **Döngüler:** aynı birkaç öğeyi tekrar tekrar sayan liste ("browser_screenshot, browser_navigate, ..." ya da dakikalarca aynı ağ bağdaştırıcıları) ikinci turunun başında kesilir.
- **Hızlı düşünce:** canlı ve kayıtlı düşünce hafif bir ayrıştırıcı kullanır (satır sonları, temel HTML, Markdown, tablolar, listeler), kod Monaco çerçevesinde; hızlı modellere yetişir (saniyede 10 güncelleme). Bir düşüncenin ortasında duran akış 90 yerine 45 sn sonra sürdürülür.
- **Sohbet:** kopyalanıp yeniden gönderilen mod / şablon mesajı da çip olarak görünür; yapılacaklar listesi uygulamanın talimatlarını madde yapmaz; model seçiciler seçili modelde açılır.

## v0.18 ile gelenler (belge şablonları, mod çipleri, anlaşılır hatalar)

- **Belge şablonları:** her formatın kendi galerisi var - PDF / Word (tasarım raporu, deney analizi, yatırım notu, teklif, toplantı notları, özgeçmiş), Excel (analitik panosu, bütçe, takvim, takip), PowerPoint (iş değerlendirmesi, pazar trendleri, haftalık operasyon, yatırımcı sunumu) - gerçek önizlemelerle. **Template Creator** referans dosyanızdan yeni şablon üretir.
- **Mod çipleri:** "Görsel üret", "Tanıtım videosu", "AI klip", "Resimden video", Word / PDF / Excel / PowerPoint, mesaj kutusuna yazılan metin yerine renkli çiplerdir. Resimden video, sohbet klasöründeki resimleri ve eklerinizi gösteren bir seçici açar.
- **Net adımlar:** "Fotoğraf aranıyor" yerine "Görsel üretiliyor", "AI video klip üretiliyor", "Video hazırlanıyor", "Seslendiriliyor"; biten düşünce "Düşündü" der. Düşünce satır sonlarını, kodu ve tabloları korur.
- **Okunur hatalar:** sağlayıcı hataları sizin dilinizde açıklanır (çok yoğun, dakikalık sınır, günlük kota, GPU kotası, olmayan model...) - JSON yok; ham metin "teknik ayrıntı" altında. Gemini yalnızca gerçek sohbet modellerini gösterir.
- **Medya:** sohbetteki video ve sesler tam oynatıcıyla gelir (sarma, hız, altyazı, dalga formu); seslendirme dosyasının sesi orada ayarlanabilir (hız, perde, duygu, stüdyo).

## v0.17 ile gelenler (yerel stüdyo sesleri, pro seçiciler)

- **Yerel sesler, internetsiz:** Piper (her işlemcide hızlı, 50+ dil; Türkçe kadın Fettah, erkek Eren / Dfki / Fahrettin), Kokoro (çok doğal İngilizce + 5 dil) ve Chatterbox (en doğal ve duygulu, 23 dil, kendi sesiniz; istenince ayrı bir ortama kurulur). Microsoft'un çevrimiçi sesleri yedek olarak kalır.
- **Ayarlar > Sesler:** her dil için varsayılan ses; dil / cinsiyet / motor / kaliteye göre filtre; tek tıkla dinleme ve indirme; ton (hız, perde, duygu, duraklama); stüdyo işlemesi (Doğal, Podcast, Yayın -23 LUFS, Video -14 LUFS, Sıcak, Ham) ile EQ, de-esser, sıkıştırma ve oda yankısı; açılıp kapatılabilen motor sırası.
- **Ölçümle kadın / erkek:** cinsiyet bilgisi yayımlanmayan sesler kurulurken perdesinden etiketlenir.
- **Uygulamanın konuştuğu her yerde:** sesli yanıtlar, yazıyı sese çevirme, `text_to_speech` (birden çok konuşmacılı diyalog, gerçek zamanlamalı .srt), video seslendirme (müzik sesin altında kısılır) ve Video Stüdyo. **Altyazı:** seslendirmedeki cümlelerin gerçek zamanlamalarıyla videoya yazılır.
- **Kurulum:** ilk açılıştan itibaren internetsiz konuşabilmesi için bir Türkçe kadın + erkek ses ve Kokoro'yu (~245 MB) indirir.
- **Sohbet başına taslak:** bir sohbette yazdığınız metin ve eklediğiniz dosyalar, başka sohbete geçince, sayfa yenilenince ya da elektrik kesilince yerinde kalır.
- **Okunur düşünce:** modelin düşüncesindeki kod, HTML ve tablolar hem canlı hem sonradan renkli kod blokları ve tablolar olarak görünür.
- **Pro seçiciler ve form öğeleri:** tüm seçiciler çoklu model ayarlarındaki aranabilir, gruplu seçici oldu (telefonda alttan açılan sayfa); kaydırıcı, onay kutusu, renk ve dosya alanları açık ve gece modunda tek tasarımda.

## v0.15 – v0.16 ile gelenler (internet kesintisi, bağlantı denetimi, ücretli AI video, canlı model listeleri, pro kurulum)

- **İnternet kesintisi:** uygulama bağlantıyı izler. "Bağlantı kesildi" / "N sn sonra geri geldi" bildirimleri; çalışan bulut görevi duraklar (kota harcanmaz, model değişmez, hiçbir şey unutulmaz) ve aynı modelle kaldığı yerden sürer. Web araçları da bağlantıyı bekler.
- **Susan akışlarda bağlantı denetimi:** 20 sn sessizlikten sonra küçük ayrı bir istekle sağlayıcının ayakta olup olmadığı sorulur. Sağlayıcı yanıt verip akış susuyorsa kopan akış 300 sn yerine ~30 sn'de kaldığı yerden sürdürülür; sağlayıcı yavaşsa model hâlâ çalışıyordur, beklenir.
- **AI video (resimden video):** anahtarınızla Google Veo, fal.ai, Replicate ve Runway, ardından Hugging Face'te ücretsiz Wan 2.2 - sırayla denenir, her biri açılıp kapatılabilir. Yeni (+) > **Resimden video**. Her servis yalnızca video modellerini gösterir; varsayılanı kendisi seçer.
- **Görsel üretimi:** sağlayıcılar ve görsel servisleri için tek anahtar (Cloudflare hesap kimliği de). Yalnızca görsel modelleri sunulur; canlı listeler (Gemini, Cloudflare) kaldırılan modelleri düşürür. Cloudflare'in 6 modelinin (FLUX.1 / FLUX.2 / Leonardo) hepsi denendi.
- **Canlı ve dürüst model listeleri:** Gemini kendi API'sinden (pencere, düşünme, görsel, araç); gömme, ses, koruma ve yalnızca görsel üreten modeller tüm sağlayıcılarda gizlenir; sağlayıcının kapattığı model ("yeni kullanıcılara artık sunulmuyor") gizlenir ve istekler önerdiği yeni modele geçer.
- **MCP:** hazır sunucular tek tıkla eklenir ve açılıp kapatılır; kendi eklediğiniz sunucular düzenleme ve silme ile ayrı sekmede.
- **Kurulum:** proxy destekli bağlantı denetimi, otomatik yeniden deneme, Android kurulumunda da canlı ilerleme ve kalan süre; her Windows konsolunun gösterdiği işaretler.
- **Modüler çekirdek:** orchestrator.py ve registry.py modüllere bölündü. 133 birim testi ve 54 uçtan uca denetim geçiyor.

## v0.14.2 ile gelenler (devre kesici yok, gerçek tarayıcıda sayfa denetimi, tasarım denetimi, dürüst bitiş, tanıtım videosu)

Kapsamlı kod taraması ve EVREN `glm-5.3` / `gemma-4-31b` ile **Expo + TypeScript market süper uygulaması** üzerinde 6 büyük gerçek model turu yapıldı; her turda bulunan hatalar giderildi. 90 birim testi ve 43 uçtan uca denetim geçiyor.

- **Devre kesici yok:** hata sayısı artık hiçbir zaman araçları kapatmaz. Model her hatayı görüp düzeltir; aynı hata tekrar gelirse web'de araştırıp denenmemiş bir yol seçmesi istenir. Yalnızca birebir aynı çağrıların inatçı tekrarı durdurulur.
- **Her sayfada console + network denetimi:** tarayıcıda her sayfa yüklemesi ve tıklamadan sonra yeni console hataları ve başarısız istekler (404 dosyalar, 500 / bundle hataları) adresleriyle anında bildirilir; model önce bunları düzeltir.
- **Gerçek tarayıcıda son test:** web ve Expo web projelerinde sunucuyu başlatmak artık "test edildi" sayılmaz; sayfa `browser_navigate` ile açılır, her hata giderilir, telefon genişliğinde ekran görüntüsü alınır.
- **Tasarım denetimi:** stil uygulanmamış sayfa ("düz metin sütunu", derlenmemiş NativeWind sınıfları) **UNSTYLED** olarak yakalanır ve görev bitmiş sayılmaz. Modellere tasarım kuralları öğretildi: stil sistemi, kartlar, ızgara, boşluk, gerçek görseller.
- **Dürüst bitiş:** istekte adı geçen kaynak dosyalar (`data/mockProducts.ts` gibi) diskte yoksa görev bitmez; planlanan maddeler açıkken yazılan "eksikler" özeti cevap sayılmaz, model kalan maddelere devam eder.
- **Yazımda sözdizimi denetimi:** `write_file` / `edit_file` sonrası bozuk dosya (Python, JS, TS, TSX, PHP …) satır numarasıyla bildirilir ve düzeltilene kadar açık kalır.
- **edit_file:** tutan bloklar kaydedilir, tutmayanlar dosyanın güncel içeriğiyle geri döner (model eski hâlinden değil gerçek metinden düzenler).
- **Yapılacaklar:** kısa güncellemeler (`advance`, `done`, `start`, `add`); model listeyi her seferinde yeniden yazmaz, uygulamanın otomatik işaretlemesiyle çift ilerleme olmaz.
- **Her şeyi kurabilme:** `mobile_env action=java` taşınabilir JDK 17'yi MSI'sız, yöneticisiz kurar; Windows Installer kilidi (1618) için başka yol önerilir.
- **Uzun görevler:** bağlam özetine görevde yazılan tüm dosyaların listesi eklenir; adımın dosyaları planlanıp tek cevapta hep birlikte yazılır.
- **Bekleme:** düşünmeden sonraki sessizlik artık "takıldı" sayılıp kesilmez; ekranda "model düşünmeyi bitirdi, cevabını yazıyor" görünür.
- **Sohbet medyası:** cevaptaki dosya bağlantıları ve resimler uygulama içinde açılır (sayfa yenilenmez); görev ekran görüntüleri telefon / tarayıcı çerçeveli kompakt bir şerit.
- **Arayüz:** en alta git düğmesi artık yana kaymıyor; yeniden derlenen uygulama eski dosyaları isteyince sayfa kendini bir kez yeniliyor.

## v0.14.0 – v0.14.1 ile gelenler (mobil uygulama testi, AI video klipleri, pro PowerPoint / Excel önizleme, daha sağlam araç kullanımı)

EVREN `auto` ve `gemma-4-31b` ile canlı testlerde bulunan sorunlar giderildi: 9 senaryoluk canlı paket (sohbet, dosya + çalıştırma, yapılacaklar, web, PDF, PowerPoint, MCP, ajan, mobil) iki modelde de 9/9 geçiyor; 84 birim testi ve 43 uçtan uca denetim geçiyor.

- **Mobil uygulama testi:** `mobile-app-test` yeteneği ve `mobile_env` aracı:
  - Android emülatörü (Windows, macOS, Linux) yönetici yetkisi olmadan kurulur ve başlatılır; APK yüklenir, ekran görüntüsü alınır, **Maestro** UI akışları çalıştırılır.
  - macOS'ta Xcode ile iOS simülatörü kullanılır.
  - Web derlemeleri (Expo web, Flutter web, Capacitor) tarayıcıda telefon boyutunda test edilir.
  - `install.bat` / `install.sh` kurulumun sonunda sorar (`AIIQ_MOBILE=1` sormadan kurar; Java 17+ gerekir).
- **Her localhost projesi:** `localhost-project` Node, Python, PHP, Ruby, Java, Go, Rust, .NET / ASP, statik siteler ve Docker Compose'u kapsar; isteğin kelimelerinden kendiliğinden yüklenir.
- **AI klip, yazıdan / resimden gerçek video:** yeni `generate_video` aracı önce ilk kareyi üretir (anahtarlı görsel servisleri, yoksa ücretsiz FLUX), sonra Wan 2.2 ile canlandırır.
  - (+) > Oluştur > **AI klip**.
  - **Ayarlar > Web araştırması > AI video motorları** ücretsiz motorların canlı durumunu gösterir.
- **Belgeler:**
  - PDF / Word / PowerPoint HTML olarak yazılır (belgenin kendi yapısı, Markdown dönüşümünde kayıp yok).
  - `make_doc` yer tutucuları reddeder (`\pdfiçeriği`, `{{title}}`, `[İçerik buraya]`).
  - Belge yeteneği kendiliğinden yüklenir.
- **Önizleyiciler:**
  - **PowerPoint:** resimler, renk bantları, tablolar ve grafiklerle gerçek slayt yerleşimi; küçük resim şeridi ve klavyeyle gezinme.
  - **Excel:** formül çubuğu, birleştirilmiş hücreler, dosyanın sütun genişlikleri ve dolguları, sabit başlık, sayfa sekmeleri.
- **Araçlar, daha sağlam:**
  - `pip` her zaman uygulamanın `.venv`'ine kurar (ya da projenin kendi venv'ine; önce içinde ne olduğu sorgulanır).
  - argv tırnakları temizlenir; eksik program kurulum komutuyla birlikte söylenir.
  - `fetch_url save=` arşiv ve kurulum dosyalarını diske indirir; dosya dosya okunan bir depo tek bir ZIP indirmesine dönüşür.
  - `cd` görev klasöründen verilen yolları kabul eder; port doluysa bu sohbetin kendi sunucusu yeniden başlatılır.
  - Aynı hata iki kez gelince model farklı bir yol seçer (yaygın hatalar için bilinen çözümlerle).
- **Düzeltmeler:**
  - **Yapılacaklar listesi:**
    - İlk madde sürerken bir komut artık sonraki bir maddeyi tamamlandı işaretlemiyor.
    - Eski bir liste bitmiş maddeleri yeniden açamıyor.
    - Aynı anda tek madde "devam ediyor" görünüyor.
  - **Sohbet başlığı:** başlık bir kez veriliyor, her yanıtta değişmiyor.
  - **Sohbet görünümü:** uygulamanın işlem kaydı artık sohbete sızmıyor; canlı yanıttaki resimler sohbet klasöründen gösteriliyor.
  - **Fotoğraf kaynağı:** stok fotoğraf adımları kaynağını (sağlayıcıyı) gösteriyor; dosya adlarında Türkçe kelimeler okunur kalıyor (`ic-mekan.jpg`).
  - **Dosya düzenleme:** `edit_file` modellerin gönderdiği her biçimi kabul ediyor: SEARCH/REPLACE ve türevleri, `old_string` / `search` adları, JSON listeleri, unified diff ya da dosyanın tamamı. "No edit given" döngüsü bitti.
  - **Araç çağrıları:** tek tırnaklı etiket öznitelikleri okunuyor (`arguments='{...}'` düşüyordu). MCP argümanları her modelin doldurabildiği JSON metni; eksik olanlar örnekle söyleniyor ve DeepWiki test edilen her modelde çalışıyor.
  - **Belgeler:** gerçek HTML etiketleri (`<title>`, `<body>`) artık yer tutucu sanılmıyor. Betikle üretilen PPTX / DOCX / PDF de önizleme kartı alıyor.
  - **Sohbet başlığı:** akıl yürüten modellerde (gemma-4) de başlık veriliyor (düşünmeye yer açan ikinci deneme, sonra yardımcı model).
  - **Mesaj kutusu:** yapıştırma artık tarayıcının iç içe `execCommand` uyarısını tetiklemiyor.
  - **Bağlantı kopması:** kopan akış 1 sn içinde yeniden deneniyor.
- **Büyük görev düzeltmeleri (EVREN `auto`, `gemma-4-31b`, `glm-5.3` ile 15-20 dakikalık PHP sitesi, Expo uygulaması ve çok sayfalı site testleri):**
  - **Model değişimi:**
    - Büyük bir dosyanın ortasında takılma artık modeli hemen değiştirmiyor: önce aynı model iki kez yeniden deneniyor.
    - Takılma sınırı sağlayıcının gerçek hızına uyuyor.
    - Hız sınırı, kota veya ödeme hatasında görev, model havuzu olmasa da yarıda başka modele geçiyor.
  - **Devir teslim:**
    - Yeni model başka bir modelin işini sürdürdüğünü biliyor: dosyaları, adları ve stili koruyor.
    - Yarım kalan dosyayı kaldığı yerden tamamlıyor (ekleme); sıfırdan yazmıyor, yeniden tasarlamıyor.
  - **Üzerine yazma koruması:**
    - Kopmadan sonraki düz yazım, kaydedilen kısmın devamı olarak ekleniyor.
    - Okunmadan üzerine yazılan bitmiş dosya önce yedekleniyor (`.session/backups`).
  - **Üretim döngüsü:**
    - Aynı `<script>` bloğunu yüzlerce kez tekrar eden model, akış sırasında durduruluyor.
    - Tekrar dosyadan siliniyor.
    - Yeniden deneme tekrar cezasıyla çalışıyor.
  - **Önce plan:**
    - Numaralı plan yapılacaklar listesine dönüşüyor.
    - Listesiz yürüyen büyük işten bir kez liste isteniyor.
    - Yeni liste eskisinin yerine geçmiyor, onunla birleşiyor; toplam adım görünür kalıyor.
  - **Dosya okuma:**
    - `read_file`, dosyayı modelin penceresinin ~%15'ine kadar bütün olarak, tam satırlarla veriyor ve sonraki aralığı söylüyor.
    - Dosya artık ortadan kesilip parça parça tekrar tekrar okunmuyor.
    - Değişmemiş aynı aralığın yeniden okunması bellekten yanıtlanıyor.
  - **Yapılanı test et:**
    - Hiçbir şey çalıştırılmadan yanıtlanan "başlat ve test et" isteği bir kez geri gönderiliyor.
    - `npm run web`, `expo start`, `flutter run` gibi geliştirme sunucuları arka planda başlıyor.
    - Java / Android SDK yalnızca emülatör testi istendiyse ve yalnızca paket yöneticisiyle kuruluyor.
  - **Tarayıcı testleri:**
    - Modelin açtığı form veya modal, açılır pencere temizleyicisi tarafından artık kapatılmıyor. Yerel sitelerde yalnızca çerez bannerları kapatılıyor.
    - Sayfa yeniden çizilince eskiyen ref, rolü ve adıyla yeniden bulunuyor.
    - Alanlar etiketi veya placeholder'ı ile hedeflenebiliyor; ref olarak gönderilen CSS seçici de çalışıyor.
    - Alana bağlı olmayan etiket (`for=` yok) yanındaki alana yönlendiriliyor. Elemanı başka anahtarla (`element`, `target`, `locator`) veren adımlar da çalışıyor.
    - Gizli eleman, 8 sn zaman aşımı yerine hemen ve önce neyin açılacağı söylenerek bildiriliyor.
    - Üstü örtülen eleman son çare olarak betikle tıklanıyor ve bu adımda yazıyor.
    - `browser_batch` artık `js`, `fill`, `select`, `press`, `hover` gibi adları anlıyor. Açıklaması modele şunu öğretiyor: sayfayı bir kez oku, akışı planla, tek seferde çalıştır.
    - Açılır listeler seçeneğin metnini veya değerini büyük/küçük harf fark etmeden alıyor; olmayan seçenekte gerçek seçenekler hemen bildiriliyor. Form `{etiket: değer}` biçiminde de gönderilebiliyor.
  - **Sunucular ve düzenlemeler:**
    - Sohbetin betik dosyasıyla başlattığı kendi sunucusu tanınıyor ve aynı portta yeniden başlatılıyor.
    - `stop` port numarasını veya çalışan tek sunucuyu kabul ediyor.
    - Tek başına çalıştırılan betik adı (`create_db.php`) yorumlayıcısıyla çalışıyor. Önceden Windows dosyayı sadece açıp başarılı diyordu.
    - Dosya adı kod olarak gönderildiğinde de böyle (`shell=php` ile `database.php` sadece adı yazdırıyor, hiçbir şey çalışmıyordu).
    - Yanlış dilde yazılan yapılacaklar listesi, kullanıcının dilinde yeniden yazılması için modele geri gönderiliyor.
    - `read_file` SQLite veritabanında tabloları ve satır sayılarını veriyor; diğer ikili dosyalarda nasıl inceleneceğini söylüyor.
    - Aynı çağrı üst üste üç kez aynı sonucu verirse hata sayılıyor ve modelden yol değiştirmesi isteniyor.
    - Hiçbir şeyin çalışmadığı localhost adresinde sayfanın kendi HTML dosyası açılıyor; diğer projelerde modele önce sunucuyu başlatması söyleniyor.
    - Kurulum ve `mkdir` artık "test edildi" sayılmıyor. Dosyaya yazılmayıp cevaba dökülen proje kodu bir kez geri gönderiliyor.
    - Tek komutta `cd klasör` ve ardından gelen satırlar artık yalnız `cd` sanılmıyor ("böyle bir klasör yok" hatası veriyordu).
    - Hiçbir şeyi değiştirmeyen düzenleme, modele asıl nedeni aramasını söylüyor; tekrarı hata sayılıyor.
    - Başarısız araç çağrıları model turu başına sayılıyor: bir turda metin olarak yazılan on fotoğraf artık tüm araçları durdurmuyor (ret mesajı `stock_photo`'yu gösteriyor).
    - Bağlam özeti, yerine geçtiği metinden asla büyük olmuyor (bir kez büyüyüp her turda yeniden yapılıyordu).
    - Hâlâ liste açmayan modele, uygulama isteğin kendi parçalarından bir liste açıyor (modelin listesi gelince onun yerine geçiyor).
  - **Hata mesajları:**
    - Sağlayıcı ve araç hataları kullanıcının dilinde gösteriliyor.
    - Teknik ayrıntı açılır kapanır bir bölümde.
    - Reddedilen ikili dosya yazımı (`.db`, `.jpg`) nedenini gösteriyor.
- **Kuralları sistem koyar, model uyar (v0.14.1 son tur):**
  - **Sistem kuralları:** her model, her görevde aynı kısa kuralları alır:
    - önce plan;
    - dosyalar yalnızca write_file / edit_file ile;
    - resimler yalnızca stock_photo / generate_image ile;
    - sunucu start ile;
    - başarısız çağrı tekrarlanmaz;
    - bitti demek denetlendi demek.
  - **Plan kapısı:** çok parçalı bir işte yapılacaklar listesi açılmadan yazma ve çalıştırma reddedilir ve doğru çağrı gösterilir. Model yine plan yapmazsa listeyi uygulama isteğin kendi parçalarından açar.
  - **Tahmin yok:** uygulama modelin ne demek istediğini artık sessizce "düzeltmiyor" (metin olarak yazılan resme kendisi resim seçmiyor; ret ve doğru stock_photo çağrısı veriyor).
  - **Döngüler, araç ne olursa olsun durur:**
    - aynı çağrı grubu 3. kez gelince uyarı, 4. kez gelince araçlar kapanır;
    - sayma döngüleri (menu_card1 … menu_card34) 6'dan sonra durur;
    - medya araçlarına görev başına sınır var;
    - aynı başarısız komut üçüncü kez çalıştırılmaz;
    - aynı hata kontrolü geçici betik adlarını yok sayar (önceden hiç eşleşmiyordu).
  - **Daha küçük istekler:** eski adımlar (modelin yazdığı dosyaların tamamı, uzun araç çıktıları) sonraki turlarda kısaltılır, son adımlar tam kalır; uzun görev her turda her şeyi yeniden göndermez.
  - **Bağlam sayacı:** son görevin en yüksek değerini de gösterir (görev bitince araç çıktıları sonraki mesaja gitmediği için değer düşer).
  - **Belgeler:** görev klasöründen kaydedilen grafik ya da fotoğraf (images/grafik.png), belge docs/.doc-sources/ içindeki kaynağından yeniden üretildiğinde de PDF, Word ve PowerPoint'e girer.
  - **Sunucular ve komutlar:**
    - `shell=php` ile `-S 127.0.0.1:8000` PHP sunucusunu başlatır (PHP kodu sanılıp hemen kapanıyordu);
    - Python alt süreçleri UTF-8 kullanır (Türkçe çıktı bozuluyordu);
    - internet kesintisinde bağlantı beklenir (en fazla 5 dk).
  - **Dosyalar ve sayfalar:**
    - Uygulamanın kısaltılmış eski dosya notu ("[1202 characters omitted ...]") artık dosyaya yazılamaz. Dosyasını unutan model bunu kopyalıyordu ve sayfada yalnızca o satır görünüyordu; artık modele read_file ile gerçek içeriği okuması söyleniyor.
    - PHP Fatal error, 500 ya da yakalanmamış hata gösteren sayfa, temiz bir kontrol olana kadar görevi açık tutar.
  - **Tarayıcı:**
    - Açılır listedeki seçeneğe tıklamak onu seçer.
    - Kullanıcının kendi yerel sitesinde confirm() pencereleri kabul edilir; testlerde Sil düğmeleri gerçekten siler.
  - **Kod denetimi:** her aracın kendi fonksiyonuna kayıtlı olduğu test edilir (yanlış yere konan bir yardımcı web_screenshot'ın yerine geçmişti); tüm backend pyflakes ile (yıldızlı importlar açılarak) temiz.
- **Ayarlar:** kaydırıcıların yanında **∞ / Kapalı / Otomatik** düğmeleri (tek dokunuş, mobil uyumlu).
- **MCP:** Krea ve Poko hazırları kaldırıldı. Sequential Thinking ve Fetch eklendi; anahtarsız altı hazırın hepsi bağlanıyor ve araçlarını sunuyor.
- **Rehber:** yeni **Oluşturma ve medya** bölümü (Video Stüdyosu, AI klip, sesler, logo yapıcı, görsel / fotoğraf servisleri), ayrıca **Projeyi localhost'ta ve mobilde test etme** ile **Ayar düğmeleri** maddeleri; TR ve EN.

## v0.13.0 ile gelenler (Video Stüdyosu, logo yapıcı, ses kütüphanesi, görsel ve fotoğraf servisleri, kendi kendine MCP, her projeyi localhost'ta kurma)

EVREN `auto` ve GLM 5.3 ile canlı test edildi; 49 birim testi ve 43 uçtan uca denetim geçiyor.

- **Video Stüdyosu (zaman çizelgeli düzenleyici, ffmpeg):**
  - Sahneler, görsel/logo katmanları, yazılar, seslendirme ve müzik zaman çizelgesinde; blokları taşıma, kırpma, uzatma; geri al/yinele; `<ad>.timeline.json` dosyasına otomatik kayıt.
  - **Her yazı resmin üzerinde sürüklenir ve biçimlendirilir** (sahne başlıkları da): yazı tipi, renk, kutu rengi ve saydamlığı, kontur, gölge, hizalama, animasyon (belirme, kayma, zıplama). Hazır yazı stilleri: başlık, alt yazı, fiyat, alıntı, sosyal, harekete çağrı.
  - **Neye tıklarsanız o açılır:** önizlemedeki bir yazı, görsel katmanı veya resmin kendisi ya da zaman çizelgesindeki bir blok, kendi ayarlarını açar; oynatma başlığı oraya atlar ve zaman çizelgesi o bloğa kayar.
  - **Canlı AI düzenleme:** "logoyu sağ üste koy, alt yazıyı sarı yap" yazın; seçili model bir yama döndürür ve anında uygulanır. Model her sahne ve katmanı numarasıyla görür; yanlış katmana gönderilen stil reddedilip yeniden denenir; yeni medya isteyen işler sohbet ajanına gider ve adımları stüdyoda canlı görünür.
  - **Ücretsiz efektler:** film greni, eski film, VHS, glitch, kamera sallantısı, sinema bantları, parlama, ışık sızıntısı, sepya, siyah-beyaz, rüya, vinyet, keskinleştirme, flaşla giriş; sahneye veya tüm videoya, canlı önizlemeyle.
  - **Gerçek resimden video:** "AI ile canlandır" fotoğrafları ücretsiz Hugging Face Space'leriyle (Wan 2.2, AnimateLCM-SVD) hareketli klibe çevirir; olmazsa Ken Burns hareketi.
  - **Müzik:** çevrimdışı üretilen 8 stilde özgün fon müziği (kurumsal, neşeli, lo-fi, sinematik, akustik, elektronik, ambiyans, sakin) ve yeni varyasyonlar ya da telifsiz kütüphane (Openverse: Jamendo ve diğerleri, ticari kullanım lisansları, kaynak bilgisi kaydedilir); ses altında otomatik kısma ve ses seviyesi dengeleme.
  - **Mobil:** telefonda resim, kontroller, zaman çizelgesi ve kayan ayar paneli alt alta; ikonlu araç çubuğu, dokunmatik dostu kırpma tutamaçları.
- **Ses kütüphanesi:** 400+ ücretsiz doğal Microsoft nöral ses; arama (ad, dil, ülke), cinsiyet filtresi, dinleme ve hız. Yazıdan ses, stüdyoda seslendirme ve video anlatımında kullanılır. **Sesten yazı** (çevrimdışı faster-whisper), SRT altyazıyla; dosyadan veya mikrofondan.
- **Logo yapıcı:** AI üç marka yönü önerir, sembol üretir ve arka planını temizler; yazı tipleri, yerleşimler (sembol solda/üstte, yalnız yazı, rozet), şekiller ve renkler; saydam, kırpılmış PNG indirme veya sohbete kaydetme.
- **(+) menüsü** renkli bir Oluştur bölümü aldı: Video Stüdyosu, video üret, logo yapıcı, görsel üret, yazıdan ses, sesten yazı.
- **Görsel üretim servisleri:** anahtarla Hugging Face, Together, OpenAI, Gemini, Stability ve Cloudflare FLUX; her biri kaydet/test kartlı, kota ve hız sınırı takipli. Biri dolunca sıradakine geçilir, hepsi kapalıysa ücretsiz FLUX (Pollinations) devreye girer. **Stok fotoğraf:** anahtarla Pexels, Pixabay, Unsplash; sonra Openverse ve Wikimedia Commons.
- **MCP:** OAuth ile oturum açan sunucular (korumalı kaynak bilgisi, dinamik istemci kaydı, PKCE), kaldırma hatası giderildi, `npx` komutları doğru ayrılıyor; ajan sunucuları kendisi bulur (`mcp_search`: resmi kayıt, npm, GitHub) ve ekler.
- **Yeni yetenekler:** `video-studio` ve yerel sunucu isteyen her proje için `localhost-project`: depoyu bulur (ya da sizinkini alır), yığını tanır (Node, Python, PHP, Ruby, Java, Go, Rust, .NET / ASP, statik, Docker Compose, monorepo), Windows, macOS veya Linux'ta eksik çalışma ortamını, paketleri ve veritabanını kurar, kurulumu düzeltir, tüm süreçleri localhost'ta başlatır ve test eder (duman testi, bağlantı taraması, gerçek tarayıcı akışları, mobil görünüm, projenin kendi test paketi), rapor verir. Yetenekler isteğe uyan tetik kelimeleriyle otomatik önerilir.
- **Hatalar kendi dilinizde:** servis hataları (hız sınırı, kota, engellenen arama, eksik anahtar) ve tüm backend hata kodları Türkçe ve İngilizce. DuckDuckGo engellenince gerçek tarayıcıya geçer; sistem servisleri test etmeden yeşil görünür.
- **Döngü yok, gerçek alternatifler:** aynı hata tekrar gelince modele daha önce denediği komutlar gösterilir ve farklı bir yol seçmesi zorunlu olur (yaygın hatalar için bilinen çözümlerle: PATH'te olmayan program, yanlış yol, izin, dolu port, eksik paket veya PHP eklentisi, sertifika, zaman aşımı); üst üste başarısız olan farklı çağrılar da döngü sayılır (4'te uyarı, 10'da net rapor). `fetch_url` arşivleri ve kurulum dosyalarını diske kaydeder (`save=`), dosya dosya okunan bir depo tek bir ZIP indirmesine çevrilir, `list_dir` yolları çalışma klasöründen verir, olmayan bir yol dosyanın gerçek yerini söyler. Okuma araçları asla kapatılmaz.
- **Daha güvenli testler:** test paketi her zaman geçici bir veri klasörü kullanır, anahtarlarınıza asla dokunmaz.

## v0.12.0 ile gelenler (yalan "bitti" yok, zayıf modellere gerçek araç kullanımı, sohbet araması, model karnesi)

Zayıf modellerle gerçek testler yapıldı: bulutta EVREN `auto`, yerelde Ollama Qwen2.5-Coder 7B (CPU). Bulunan her sorun uygulamada giderildi ve sahte modelle 43 uçtan uca denetimle yeniden test edildi.

- **Yapmadığı işi "yaptım" diyemez:**
  - Zayıf modeller araç çağrısını çoğu zaman kod bloğunun içine düz metin olarak yazar (```` ```write_file path="rapor.py" content="..."``` ````, `run(command="...")`). Bunlar artık tanınıyor ve **gerçekten çalıştırılıyor**.
  - Cevap bir PDF, Word, Excel ya da PowerPoint dosyasını "hazır" diye sunuyorsa ya da adı geçen bir çıktı dosyası diskte yoksa, uygulama **diske bakar**. Dosya yoksa model iki kez gerçekten oluşturmaya zorlanır; yine olmazsa cevabın en başında açık bir uyarı görünür: "⚠️ Bu dosya oluşturulmadı, diskte yok".
  - Yazmadığı bir betiği çalıştırmaya kalkan model ("can't open file 'hesap.py'") web'de hata aramaya gönderilmez; "dosya yok, önce write_file ile oluştur" diye net bir uyarı alır.
- **Zayıf modellere doğru araç:**
  - Yeni `system_info` aracı: işlemci, ekran kartı ve VRAM, RAM modülleri, anakart, BIOS, diskler, ağ bağdaştırıcıları, monitörler ve işletim sistemi tek çağrıda (Windows, Linux, macOS). Türkçe Windows'ta bozulan `systeminfo | findstr "İşlemci"` komutlarına gerek kalmaz; seri numaraları rapora girmez.
  - İsteğe uygun araç modele tek satırla söylenir: "PDF rapor" → `make_doc`, "donanımım" → `system_info`. Elle fpdf/reportlab betiği yazma dönemi bitti.
  - Metin protokolündeki modellere doğru ve yanlış araç çağrısı örneği gösterilir.
  - Gerçek sonuç: EVREN `auto` "bilgisayarımın donanımını PDF rapor olarak yaz" isteğinde `system_info` + `make_doc` ile 22 saniyede gerçek bir PDF üretti. Yerel Qwen2.5 7B de aynı işi yaptı.
- **Bozuk çıktı cevap sayılmaz:** model metin yerine tek bir karakteri tekrarlamaya başlarsa (`@@@@…`, Ollama "token repeat limit"), bu çöp metin ne gösterilir ne kaydedilir. Aynı istek beş kez boşuna tekrarlanmaz: tekrar cezası ve daha düşük sıcaklıkla bir kez denenir, olmazsa nedenini söyleyen açık bir hata verilir (genellikle bozuk GPU arka ucu, ör. Vulkan).
- **Sohbetlerde tam metin araması:** sol menüdeki "Sohbetlerde ara" kutusu her sohbetin her mesajında arar (SQLite FTS5, Türkçe karakterlere duyarsız), eşleşen kelimeler vurgulanır, tıklayınca sohbet açılır.
- **Model karnesi:** Ayarlar > Çoklu model > "Model performansı" her modelin bu bilgisayarda ölçülen kaydını gösterir: görev sayısı, hata oranı (başka modele geçmek zorunda kalınan görevler dahil), ilk token süresi, tur süresi, istem okuma hızı. Havuz artık **hızlı ve güvenilir modeli öne alır** (kapatılabilir).
- **Daha hızlı açılan uzun sohbetler:** yazılan dosyaların tamamı ve uzun komut çıktıları sohbet açılırken kısaltılmış gelir; adıma tıklayınca tamamı yüklenir. Büyük ekler (resim, video) kopyalanırken diğer sohbetlerin akışı artık durmaz.
- **LM Studio için de modeli kapatmayan bellek koruması:** bellek kritik düşünce kullanılan model daha küçük bir pencereyle yeniden yüklenir; çalışan görev ilerlemesini özetleyip sürer.
- **Geliştiriciler için:** `orchestrator.py` bölündü (istem metinleri `prompts.py`, niyet ve dürüstlük denetimleri `checks.py`); depoda otomatik test paketi var: `python tests/e2e/run_e2e.py` (sahte modelle 43 uçtan uca denetim) ve `python -m pytest tests`.

## v0.11.0 ile gelenler (tıkanma yok, unutma yok, yarı boyutta ilk istem, modeli kapatmayan RAM / VRAM koruması)

Arka uç ve ön yüz satır satır tarandı; bulunan her sorun giderildi ve hem sahte modelle (27 denetim) hem gerçek modellerle (EVREN `auto`, GLM 5.3, NVIDIA Nemotron 3 Ultra 550B) yeniden test edildi.

- **Yavaş modeller için yarı boyutta ilk istem:**
  - Önceki ölçüm: bir görevin ilk isteği yerel modelde 3,4-4,8K, bulut modelde 5,4-9,8K token taşıyordu (kurallar, yetenek metinleri, araç tanımları).
  - Yeni **yalın istem** aynı bilgiyi 1,9-2,9K (yerel) ve 3,1-6,1K (bulut, yerel araç çağrısı) ile verir; bir selamlaşma 1,3K yerine 0,6K ister.
  - Model yapabildiği her şeyi tek paragraflık bir dizinden bilir, gerekeni kendisi açar (`need_tools`, `use_skill`).
  - Bir sohbette kullanılan araç grupları ve beceriler o sohbetin sonraki görevlerinde açık kalır: tekrar tekrar yükleme yok.
  - İstemin değişmeyen kısmı en başta durur; yerel sunucu onu bir kez okur ve önbelleğinde tutar. Bir grup açılınca yalnızca sona ekleme yapılır.
  - Otomatik: yerel modellerde, küçük pencerelerde ve yavaş okuduğu ölçülen modellerde yalın. Ayarlar > Güvenlik > "İlk istem boyutu" ile Yalın ya da Tam seçilebilir.
- **Kopma, model değişimi ve elektrik kesintisi (hiçbir şey yeniden yapılmaz, hiçbir şey unutulmaz):**
  - Bağlantı koptuğunda yarıda kalan cevap **devam ettirilir**, baştan yazılmaz: yazılan kısım ekranda kalır, model son sözcükten sürdürür.
  - Her kesintide (kopma, meşgul sağlayıcı, başka modele geçiş, küçülen pencere, devam ettirilen görev) uygulama modele kendi kesin kaydını verir: yazılan ve okunan dosyalar, komutlar, aramalar, yapılacaklar listesi. İlk kim yapmış olursa olsun, hiçbir model aynı şeyi ikinci kez yazmaz, okumaz ya da çalıştırmaz.
  - Yarı yolda başka modele geçen görev, araç geçmişini her modelin kabul ettiği biçimde taşır (gerektiğinde yerel çağrılar metin protokolüyle gösterilir).
  - **Takımlar:** model değiştiren üye ilerlemesini korur; devam ettirilen takım bitmiş parçaları atlar, yarıda kalanı yazdığı dosyalardan sürdürür.
  - Uzun sohbetler: geçmiş penceresinden çıkan mesajlar iz bırakmadan düşüyordu (yerel modelde 12, bulutta 30 mesajdan sonra). Artık sohbet özetine katılır, o zamana kadar kısa bir döküm olarak kalır.
  - Başarısız olan bir özet artık görevi başlamadan bitirmez.
- **Modelinizi kapatmayan RAM / VRAM koruması:**
  - Bellek azaldığında: uygulamanın kendi önbellekleri boşaltılır, kullanılmayan modeller bellekten çıkarılır.
  - Hâlâ kritikse: çalışan modelin bağlam penceresi küçültülür (16K → 8K). Model yüklü kalır; görev ilerlemesini özetleyip sürer. Sohbet hafızası uygulamada tutulduğu için hiçbir şey kaybolmaz.
  - VRAM her ekran kartında izlenir (NVIDIA, AMD, Intel; Windows ve Linux); eşikler ve güvenlik payı bilgisayarın boyutuna göre ayarlanır (8 GB dizüstünden 128 GB iş istasyonuna).
  - Çalışan modeli bellekten çıkarmak varsayılan olarak kapalı bir seçenektir (Ayarlar > Güvenlik).
  - Yerel hız: yerel modele giden her istek artık aynı pencereyi taşır. Yan çağrılar (özet, dil düzeltme) modeli iki kez yeniden yükletiyordu; boş RAM'deki küçük oynamalar da artık pencereyi değiştirmez.
  - Yazarken penceresinin sonuna gelen yerel model, istemin başını sessizce atmak yerine durdurulup devam ettirilir.
- **Canlı bağlantı (WebSocket):**
  - Yavaş ya da askıya alınmış bir tarayıcı sekmesi çalışan görevi çökertebiliyordu (dolan olay kuyruğu görevin içinde hata veriyordu). Giderildi: üretici taraf asla bloklanmaz ve hata almaz.
  - Uygulama yeniden başlatıldığında açık sekme, sayfa yenilenene kadar hiç olay almıyordu. Giderildi: sekme bunu fark edip durumunu yeniden yükler.
  - Yeniden bağlanan sekme çalışan her görevi anlık görüntü olarak alır (metin, adımlar, yapılacaklar, bekleyen onaylar); kısa kopmada yalnızca kaçırdığı olayları alır.
  - Canlı tutma sinyalleri; kapanmadan ölen bağlantı kendiliğinden yeniden açılır. Bekleyen metin parçaları tek mesajda gönderilir.
- **Yarış durumları ve takılmalar:**
  - Görev cevabını kaydederken ikinci kez durdurmak (çift tıklama), sohbeti silmek ya da uygulamayı kapatmak sohbeti sonsuza dek "çalışıyor" bırakabiliyor ve cevabı kaybettiriyordu. Giderildi.
  - Görevi çalışırken silinen sohbetin klasörü geri geliyordu. Giderildi.
  - Sonlandırılamayan bir süreç artık görevi sonsuza dek bekletmez.
  - Modelin yazdığı sohbet başlıkları yeniden çalışıyor (yalnızca ek mesaj gönderilince üretiliyordu).
- **Hız:**
  - Sohbet mesajları için veritabanı dizini: sohbet açmak ve görev başlatmak artık tüm geçmişi taramaz.
  - Ayarlar her adımda diskten okunmaz; uzun canlı cevaplar her karede değil saniyede birkaç kez çizilir.
- **Artık dediğini yapan ayarlar:**
  - Sağlayıcının "paralel istek" değeri anında uygulanır (yalnızca ilk kullanımda okunuyordu).
  - Yedek model yalnızca "bulut yedeği" açıkken kullanılır.
  - Hata veren tek bir sağlayıcı artık tüm model listesini boşaltmaz.

## v0.10.7 ile gelenler (toplu seçme ve silme, ilk mesajda tüm yetenekler, çok dilli araç algılama, bölmeden yazım)

- **Toplu seçme ve silme:**
  - **Sohbet listesi:** "Yakın zamanlar" başlığındaki "Seç" ile sohbetler tek tek ya da "Tümünü seç" ile işaretlenip birlikte silinir. Her sohbet mesajları, özetleri, kayıtları ve çalışma klasörüyle birlikte gider.
  - **Sohbetin içi:** her mesajın altındaki seçme düğmesi seçme modunu açar.
    - Mesajlar tek tek ya da toplu seçilir; "Seçilenleri sil" ve "Tüm mesajları sil" düğmeleri vardır.
    - Silinen mesajlarla birlikte onlardan oluşan geçmiş de gider: sohbet kaydındaki satırları, onları içeren özet, yarıda kalan görevin kayıt noktası. Sohbet boşalırsa tüm kayıt klasörü temizlenir. Çalışma klasöründeki dosyalar korunur.
  - Canlı gönderilen mesajlar kaydedilince gerçek kimliklerini alır; artık hemen seçilebilir ve silinebilir.
  - Sayfa yenilenince biten görevlerin cevapları iki kez görünüyordu; bu düzeltildi.
- **Model ilk mesajda tüm yeteneklerini biliyor:**
  - Sohbet mesajında (araçsız tur) da yetenek haritası, tüm beceriler ve ajanlar (@researcher, @writer, @tester...) istemde yer alır. "Neler yapabilirsin?" sorusuna dosya, komut, web, medya, ses, görsel üretimi, belge, beceri ve ajanlarla eksiksiz cevap verilir (testte 6 sn).
  - Ajan listesi görev istemlerinde de var.
  - İstem boyu: sohbet 1,3K, görev ~4,7K token.
- **Çok dilli araç algılama:** medya (görsel, video, ses, seslendirme, altyazı) ve web tasarımı istekleri 14 ek dilde tanınır (de, fr, es, it, pt, nl, ru, uk, ar, fa, zh, ja, ko, hi). Örneğin "Erstelle eine Landingpage", "この動画の字幕を作って" ve "做一个咖啡店网站" doğru araçları açar.
- **Büyük dosyalar bölünmeden yazılır:**
  - Araç tanımındaki "40K üstünü parçalara böl" kuralı kaldırıldı; model büyük dosyayı bölüp parçaları hatalı sanarak döngüye giriyordu. Dosya boyutu ne olursa olsun tek çağrıda yazılır.
  - İstenirse Ayarlar > Ajan > "Büyük dosyaları bölerek yaz" ile bir sınır seçilebilir (varsayılan: kapalı).
  - Sağlayıcının çıktı sınırı bir dosyayı keserse yazılan kısım kaydedilir ve model kaldığı yerden devam eder; önceden aynı 40K baştan yazılıp yine kesiliyordu.
- **Düzeltmeler:**
  - Ayarlar > Web araştırması açılmıyordu: React #185 (sonsuz yeniden çizim) hatası giderildi.
  - "Hazırlanıyor" satırında karakter sayısı ve model adı iki kez yazılmıyor.
  - Ekler `attachments/` altında çalışma klasörüne kopyalanıyor.
  - Görsel üretiminde Pollinations token desteği var: logosuz görsel.
  - "kadın sesine çevir" gibi istekler ilk mesajda çalışıyor; açılmamış bir grubun aracı çağrılınca grup otomatik açılıyor.

## v0.10.6 ile gelenler (profesyonel web tasarımı, gerçek stok fotoğraflar, test edilen JavaScript, gerçek sayılara çapalı bağlam)

- **Profesyonel web tasarımı:** sayfa yapma isteğinde (bir yapma fiili ve bir sayfa sözcüğü birlikte geçince) modele kıdemli tasarımcı kuralları eklenir:
  - Tasarım sistemi: iki Google Fonts yazı tipi, CSS değişkenleriyle palet (kontrast ≥ 4.5:1), 8 px boşluk ölçeği.
  - Yerleşim: sticky menü, hero, işletmenin ihtiyaç duyduğu bölümler, çalışan mobil menü.
  - Gerçek içerik (lorem ipsum yok), hover/focus durumları, IntersectionObserver ile görünme animasyonları.
  - Ayrıntılı adımlar `/web-design` becerisinde. Başka bir sitenin ekran görüntüsünü almak bu kuralları yüklemez.
- **Gerçek stok fotoğraflar (`stock_photo`):**
  - Openverse ve Wikimedia Commons'ta ticari kullanıma açık lisanslı fotoğrafları arar; anahtar gerekmez.
  - Fotoğrafları 1600 px JPEG'e küçültüp çalışma klasörüne indirir; yazar, lisans ve kaynak bağlantısını döndürür.
  - Model sayfada göreli yolu kullanır ve altbilgiye kaynak satırı ekler. Fotoğraf URL'si bağlamak (hotlink) ve uydurma dosya adı yasak.
  - Ölçüm: 3 fotoğraf 4 sn.
- **Sayfalar gerçekten test ediliyor:** `web_screenshot` sayfanın JavaScript'ini çalıştırır ve şunları listeler:
  - JS hataları ve konsol hataları,
  - yüklenemeyen istekler ve HTTP 4xx/5xx yanıtları,
  - kırık görseller.
  Model bunları düzeltip yeniden görüntü alır; sorun yoksa sonuçta "JavaScript hatasız çalıştı, tüm görseller yüklendi" yazar.
- **Bağlam sayacı sağlayıcının gerçek sayılarına çapalı:**
  - Her tur, sağlayıcının bir önceki isteğin gerçek boyutu için bildirdiği sayıdan başlar ve yalnızca aradaki değişikliği tahmin eder. Kırpma, özetleme ve sınırlar da bu sayıyı kullanır.
  - Ollama'nın `prompt_eval_count` değeri, önbellekten yeniden kullandığı kısmı saymaz. Önceden bu küçük sayı yanlış (düşük) bir oran öğretiyordu. Artık alt sınır olarak işaretleniyor: oran görülen en büyük değer oluyor, önbellek isabetleri bu oranla boyutlanıyor.
  - Düşünme metni bir sonraki isteğe gönderilmediği için sayılmıyor. Önceden canlı sayaç onu da ekliyor, sonra 6K → 5K gibi geri düşüyordu.
- **Yerel pencerede taşma yok:** kısa bir görevde tek büyük bir dosya pencereyi doldurduğunda sıkıştırılacak bir şey kalmıyordu ve Ollama istemin başını sessizce kesiyordu (8K'da %92). Artık kırpma ve özetten sonra hâlâ sığmıyorsa yerel pencere sığacak boyuta büyütülür ve sohbette bildirilir.
- **Yerel modeller için RAM koruması (donma veya mavi ekran yok):**
  - Bir yerel modelin bellek ihtiyacı, ağırlıkları artı bağlam penceresi × paralel yuva × token başına KV belleğidir. KV boyutu Ollama'dan GGUF bilgisiyle alınır: katman, KV başı ve baş boyutu.
  - Her istekten önce pencere boş RAM'e sığan boyutla sınırlanır; sistem için 3 GB pay bırakılır. Otomatik pencere büyütme de bu sınırı aşmaz.
  - Ağırlıkları bile sığmayan bir model hiç yüklenmez; sohbette ne yapılacağı yazılır.
  - Arka planda bir RAM bekçisi 3 sn'de bir kontrol eder:
    - boş RAM %8'in altına inerse boştaki yerel modelleri boşaltır,
    - %4'ün altına inerse çalışan modeli de boşaltır.
    Bunu bir bildirimle haber verir.
  - Ollama paralel istek ayarı varsayılan olarak **1**. Daha yüksek bir değer seçilirse RAM maliyeti TR/EN açıklamayla onaya sunulur ve ayarın altında kalıcı bir uyarı görünür. Önceden 4 olan değer, 35B'lik modelle 32 GB RAM'i aşıyordu.
- **Profesyonel canlı yanıt:**
  - Akan metin her an biçimli Markdown olarak görünür: açık kod bloğu, yarım kalın veya italik yazı ve yarım bağlantı ekranda kapatılır, ham simgeler yanıp sönmez.
  - Düşünme satırı ayrı bir ikon ve italik stille, en fazla iki satır olarak gösterilir; son tamamlanmış cümle, `)*` gibi artıklar olmadan.
- **Hızlı stok fotoğraf:**
  - Bir sayfanın tüm görselleri tek çağrıda gelir: konular virgülle ayrılır ve paralel aranır. Ölçüm: 6 fotoğraf 5,5 sn; aynı sorgu önbellekten 0,1 sn.
  - Türkçe sorgular otomatik İngilizceye çevrilir.
  - Sonuçlar başlık ve etiket uyumuna göre sıralanır, böylece alakasız fotoğraflar elenir.
  - Uzun bir ifade sonuç vermezse otomatik olarak kısaltılmış hâlleri denenir.
  - Her konuya 30 sn süre sınırı vardır.
  - Önceden her fotoğraf ayrı bir model turu harcıyordu ve uzun ifadeler "No usable photo" hatası veriyordu; deepseek görevi 815 sn sürdü.
- **Tekrar döngüsü koruması:** model aynı cümleyi 4 kez ya da daha fazla yazmaya başlarsa akış kesilir, tekrarlar silinir ve sohbette bir not gösterilir. Önceden aynı paragraf dakikalarca onlarca kez yazılıyordu.
- **Sızıntı yok:**
  - Ekran görüntüsü adımında ve sorun listesinde kullanıcının tam `file://` klasör yolu yerine yalnızca dosya adı ya da göreli yol görünür.
  - Eksik bir yerel dosya, ne yapılacağını söyleyen bir mesajla raporlanır: "missing file: images/x.jpg – indir ya da başvuruyu kaldır".
- **Değişiklik kartı işlem işlem toplar (Claude Code gibi):**
  - Her `write_file` ve `edit_file` kendi +/− sayısını taşır. Kart, gruplar ve başlık bu sayıları toplar; örneğin yazılan +597 ve iki düzenleme (+2 −2, +2 −2) birlikte +601 −4 eder.
  - Görsel grubunda +0 −0 yerine toplam boyut görünür.
  - Görev sürerken aynı gruplu kart "Canlı" etiketiyle görünür ve her işlemde anında güncellenir; bitince son inceleme kartına dönüşür.
- **Yerinde "Tüm farkları aç" (modal yok):**
  - Kart içinde açılır.
  - Dosyalar Kod / Belge / Görsel... gruplarında ve her dosya açılıp kapanan bir akordeon.
  - Dosya adı ve kod içinde arama yapılabilir.
  - "Toplam fark" ile "İşlem işlem" görünümleri arasında geçiş yapılabilir.
- **Yazının ortasında tıkanma:** dosya akarken sağlayıcı 120 sn veri göndermezse yazılan kısım kaydedilir ve model oradan devam eder. Önceden 300 sn'lik genel zaman aşımı bekleniyordu (evren/deepseek).
- **Doğru sıralı paralel işler:** aynı cevapta yazılan bir dosyaya bakan ekran görüntüsü ya da okuma, yazmanın bitmesini bekler. Fotoğraf ve medya incelemesi okumalarla paralel çalışır.
- **Görsel model sohbet modeliyle aynıysa da betimleme gelir:** önceden deepseek hem sohbet hem görsel model seçiliyken sayfa hiç betimlenmiyordu.
- **Her model görür ve duyar (`inspect_media`):** resim göremeyen, ses duyamayan modeller bile bir görsel, video ya da ses dosyasını eksiksiz inceler. Hepsi yerel kütüphanelerle yapılır; görsel model betimlemesi isteğe bağlıdır.
  - **Görsel:**
    - boyut ve EXIF bilgisi (kamera, tarih, konum verisi var mı),
    - baskın renkler, parlaklık ve kontrast,
    - netlik ve yüz sayısı (OpenCV),
    - içindeki yazı (OCR: Windows OCR / Tesseract / RapidOCR).
  - **Video:**
    - süre, çözünürlük, fps ve codec bilgisi (ffprobe),
    - sahne değişimlerinden anahtar kareler (ffmpeg) ve numaralı kare sayfası (kullanıcıya da gösterilir),
    - karelerdeki yazılar (OCR),
    - kare sayfasının görsel model betimlemesi,
    - konuşmanın metni.
  - **Sohbete eklenen resimler:** görsel model yoksa ya da hata verirse uygulama resmi kendisi inceler ve bilgileri isteğe ekler.
- **Konuşmayı yazıya çevirme (`speech_to_text`):** ses ve videolarda, çevrimdışı faster-whisper ile (CPU, int8). Zaman damgalı metin döner, `.srt` altyazı ve `.txt` dosyası yazılır. Dil otomatik algılanır; model boyutu tiny, base, small ya da medium seçilebilir.
- **Yazıyı konuşmaya çevirme (`text_to_speech`):** ücretsiz Microsoft sinir ağı sesleriyle `.mp3` üretir. Dil, cinsiyet, ses ve hız seçilebilir, metin uzunluğu sınırsızdır. Seslendirme ffmpeg ile videoya eklenebilir.
- **Yerel modeller için yalın tasarım (hızlı, az RAM):**
  - **Metin protokolü varsayılan:** Ollama, native araç çağrısını dosya tamamen bitince gönderiyordu; 535 sn boyunca sessizlik oluyordu. Artık dosya canlı akar: karakter sayısı görünür ve kopmada kalınan yerden devam edilir. Model profilinden "native" seçilerek eski davranış geri açılabilir.
  - **Daha küçük pencere:** varsayılan bağlam penceresi 32K yerine 16K. Pencere yalnızca gerektiğinde ve RAM'in izin verdiği kadar büyür.
  - **Erken özet:** yerel görevde kırpma ve özet %65'te başlar. Büyütmeden önce özet denenir, çünkü pencere boyutu değişince model yeniden yüklenir ve KV belleği büyür.
  - **Kısa geçmiş:** 30 yerine son 12 mesaj gönderilir. Eskisi sohbet özetinde ve durum dosyasında durur; kesintiden sonra kayıt noktasından devam edilir.
- **Meşgul sağlayıcıda anında geçiş (devre kesici):**
  - 503, hız sınırı ya da tıkanma ikinci kez gelince aynı modelde 15–30 sn'lik beklemeler yapılmaz. Görev sırayla şunlardan birinde sürer:
    1. Ayarlar > Modeller'deki yedek model,
    2. çoklu model havuzunun en müsait modeli,
    3. sağlayıcının kendi yönlendiricisi (`evren:auto`).
  - Görev hiçbir zaman yerel modele taşınmaz (RAM korunur).
  - Meşgul model 90 sn dinlenir; o sırada başlayan görevler de doğrudan alternatifle başlar.
  - İlk meşgul yanıtta tek bir kısa (5 sn) deneme yapılır.
- **Ses stüdyosu:** `text_to_speech` ile üretilen her ses, sohbette oynatıcılı bir kart olarak görünür. "Sesi değiştir" o dildeki tüm sesleri kadın/erkek etiketiyle listeler:
  - ▶ metnin ilk cümlesini o sesle anında okur (canlı önizleme),
  - "Bu sesi kullan" ses dosyasını seçilen sesle yeniden üretir ve oynatıcı yenilenir.
- **Ses ve video kartları:** üretilen mp3/wav ve mp4/webm dosyaları belgeler gibi kart olarak listelenir: gerçek oynatıcı, indirme ve açma düğmeleri.
- **Profesyonel transkript:** `speech_to_text` sonucu zaman aralıklı bir tablo (Zaman | Metin) olarak verilir; konuşma süresi, dil ve dosya adları da yazılır. `inspect_media` aynı whisper modelini kullanır, bellekte tek kopya tutulur.
- **Ücretsiz yerel görsel model:** görsel model yoksa ya da yanıt vermezse, RAM'e sığdığı sürece küçük bir yerel Ollama görsel modeli kullanılır (ör. `ollama pull moondream`, 1,7 GB). OCR, renk adları (ör. "#8b4513 brown"), yüz ve netlik analizi her durumda çalışır.
- **Yerel modeller için daha güçlü koruma:**
  - Windows'ta boş RAM'e ek olarak bellek taahhüt sınırı (RAM + sayfa dosyası) da izlenir. 32 GB RAM ve 5 GB sayfa dosyası olan bir makine, "boş RAM" yeterli görünürken bu sınır yüzünden kapanmıştı.
  - Bekçi 2 sn'de bir kontrol eder: %12'nin altında boştaki modeli, %6'nın altında çalışan modeli boşaltır. Whisper modeli de serbest bırakılır.
  - Ollama, fiziksel çekirdek sayısının bir eksiğiyle çalışır (ör. 6 çekirdekte 5); böylece aşırı ısınma ve donma olmaz.
  - Boşta bekleyen model 10 dk sonra bellekten çıkar.
  - Durdurulan görev kayıt noktasından "devam et" ile sürdürülür; hiçbir şey unutulmaz.
- **Akış darboğazları giderildi:**
  - Uzun düşünce her parçada baştan birleştirilip 6 KB'lık olay olarak gönderiliyordu; artık saniyede en fazla 4 kez güncellenir.
  - Metin protokolünde yazılan dosya her parçada baştan taranıyordu; artık kalınan yerden aranır. 40 KB'lık dosya 1'er karakterle beslendiğinde 274 ms sürüyor, süre dosya boyuyla doğrusal artıyor.
- **Görsel üretimi (`generate_image`):**
  - Açıklamadan yeni bir resim üretir: gerçekçi fotoğraf, ürün çekimi, 3B görünüm ya da illüstrasyon. Ücretsiz FLUX modeli Pollinations üzerinden çalışır; anahtar gerekmez, bir görsel birkaç saniyede gelir.
  - "Buna benzer bir resim" isteğinde model önce `inspect_media` ile orijinali inceler, betimlemeyi istem olarak kullanır.
  - Kesin grafik ve diyagramlar için kod (matplotlib/skia) önerilir.
  - Ücretsiz katman köşeye küçük bir pollinations.ai logosu koyar; bu, hizmetin atıf şartıdır ve silinmez. Ayarlar > Web araştırması > Görsel üretimi bölümüne auth.pollinations.ai'den ücretsiz kayıtla alınan token girilirse görseller resmi olarak logosuz üretilir. Test düğmesi görselin logosuz gelip gelmediğini gösterir.
- **Model yeteneklerini ilk mesajda bilir:**
  - "kadın sesine çevir", "sesli oku", "benzer bir resim oluştur" gibi ifadeler doğru araç grubunu açar ve bilgi sorusu gibi yalnızca okuma moduna düşmez.
  - Model, açılmamış bir grubun aracını çağırırsa grup otomatik açılır ve çağrı çalışır. Önceden "böyle bir aracım yok" deyip vazgeçiyordu.
- **Ekler çalışma klasöründe:** sohbete eklenen resim ve dosyalar `attachments/` altına kopyalanır ve yolu modele bildirilir; sonraki mesajlarda da kullanılabilir. Önceden "resmi analiz ettim ama dosya yok" deniyordu.
- **Okunabilir canlı düşünme:** "Daha iyi:" gibi tek kısa satır yerine son tamamlanmış cümleler (~160 karakter) ve yazılmakta olan cümlenin başı gösterilir, en fazla 3 satır.
- **Mobilde izin düğmesi:** dar ekranda yalnızca ikon görünür, etiket iki satıra bölünmez.
- **Tek seferde yazım, parça parça istek yok:**
  - Kurtarılan dosyanın geri kalanı tek çağrıda istenir. Önceki "parçalara böl" yönergesi her parçayı ayrı bir model turuna çeviriyordu ve deepseek'te görev 17 dk sürdü.
  - `write_file` tanımı da tam dosyayı tek çağrıda yazmayı söylüyor; yalnızca 40K karakterin üstünde 2–3 parçaya izin var.
  - Ölçüm: landing page 145 sn (4 tur). Deepseek meşgulken görev alternatife geçerek 292 sn'de bitti; önceden 1200 sn'lik zaman aşımına düşüyordu.
- **Akış ortasında durma:**
  - Yazarken 75 sn veri gelmezse yazılan kısım kaydedilir. Native araç kullanan model bundan sonra kesintisiz akan metin protokolüne geçer (kalıcı).
  - Bu durum "Sağlayıcı meşgul" diye değil, "Akış durdu, kaldığı yerden sürüyor" diye gösterilir.
  - Aynı görevde ikinci duruşta model alternatife geçer.
- **Doğru sayaçlar:** devam yazımları (append) ve kurtarılan kısım da +N satır olarak sayılır; canlı kart "+0 −0" göstermez.
- **Görsel adları ve eksik dosya önerisi:**
  - İlk fotoğraf ek olmadan kaydedilir (`latte-art.jpg`, sonra `-2`, `-3`); modellerin tahmin ettiği ad tutar.
  - Eksik bir dosya için klasördeki en yakın dosya önerilir: "bunu mu demek istedin: images/latte-art-cup.jpg?".
- **Fark görünümü:**
  - Birden çok işlemi olan dosyada varsayılan görünüm "İşlem işlem": düzenlemelerin + ve − satırları hemen görünür, büyük ilk yazım katlı başlar.
  - Açılan her dosyada "Kod editöründe aç" düğmesi var; dosyayı tarayıcıda değil Monaco editörde açar.
  - Ses seçici gerçekten kullanılan sesi işaretler; seçim mesaja kaydedilir.
- **Hatalar:** `speech_to_text` artık resim dosyasında "IndexError" yerine `inspect_media` önerir. OpenCV 5.x, yüz modelleri olmadan geldiği için `<5` ile sabitlendi.
- **Çökmeye dayanıklı kayıt:** ayarlar ve gizli anahtarlar önce geçici dosyaya yazılıp diske işleniyor, sonra yerine konuyor. Mavi ekran anında VERSION dosyası 8 sıfır bayta dönmüştü; ayarlar ve anahtarlar artık böyle bozulamaz.
- **Kod taraması:** ölü kod ve kullanılmayan global kaldırıldı; tüm arka uç pyflakes'ten temiz geçiyor, ön uç derleniyor.

## v0.10.5 ile gelenler (2,4 kat hızlı yerel görevler, yarı boyutta istem, gerçek token verisiyle bağlam, hızlı görsel model)

- **Bağlam yönetimi sağlayıcının gerçek sayılarıyla:** her turda sağlayıcının bildirdiği gerçek istem boyutu okunur: Ollama `prompt_eval_count`, OpenAI uyumlularda `include_usage` ile `usage.prompt_tokens`, Anthropic `input_tokens`, artık Gemini `usageMetadata` da. Bu değerle yerel tahmin arasındaki oran model başına öğrenilir ve kaydedilir (`data/ctx_ratio.json`). Kırpma, özetleme ve görev başı sıkıştırma artık bu gerçek boyutlara göre karar verir. Önceden oran yalnızca sayacı değiştiriyor, kararlar ham tahminle veriliyordu.
- **Bağlam taşması doğru ele alınıyor:** Ollama'nın "request (9297 tokens) exceeds the available context size (8192 tokens)" hatası tanınmıyordu. Hata "model araç çağrısını desteklemiyor" sanılıyor ve görev sıkıştırma yerine metin protokolüne geçiyordu. Artık bağlam taşması sayılıyor; mesajdaki gerçek sayı modelin oranını düzeltiyor.
- **Talimatlara yetmeyen yerel pencere:** sabit istem (kurallar + araç tanımları) tek başına yerel pencereye sığmıyorsa (ör. 8K), pencere bir kez çalışan en küçük boyuta (en az 16K) çıkarılır. Bu, model seçicideki seçim gibi kaydedilir ve sohbette bildirilir.
- **Görsel model ekran görüntülerine gerçekten bakıyor:** sohbet modeli resim göremiyorsa `web_screenshot` ve `browser_screenshot` görüntüyü Ayarlar > Modeller'deki görsel modele (ör. deepseek-v4.1-flash) gönderir. Model yalnızca sayfa metni yerine gerçek bir betimleme alır. Bir modelin resim görüp göremediği artık yalnızca adından değil, sağlayıcının API verisinden (Ollama capabilities, OpenRouter modalities) anlaşılıyor.
- **Ayar denetimi (her ayarın gerçek kullanımı kontrol edildi):**
  - Ollama kartındaki "Akış" anahtarı artık uygulanıyor.
  - Anthropic ve Gemini kartlarında hiçbir şey değiştirmeyen anahtar yerine "Her zaman akışlı" yazıyor.
  - Sıkıştırma eşiği aralığı %40-95 oldu.
  - Bulut yedeği açıklaması gerçekte ne yaptığını anlatıyor (her sağlayıcı, yalnızca erişilemez/aşırı yük hatalarında).

- **Katmanlı sistem istemi (ihtiyaç anında ayrıntı, önbellek dostu):**
  - Her istekte tüm sistemlerin kısa bir **yetenek haritası** bulunur (araç grupları, programlar, adlarıyla beceriler); model uygulamanın yapabildiği her şeyi bilir.
  - Tam tanımlar yalnızca gerektiğinde gelir: bir grubun araçları `need_tools` ile, bir becerinin talimatları `use_skill` ile, kurulum / video-ses / Markdown kuralları ise istek o konudaysa.
  - Hiç değişmeyen kısım başta, klasör, tarih ve ortam sonda durur; böylece Ollama ve bulut istem önbellekleri her turda başı yeniden kullanır.
  - Tek bir URL ya da "ekran görüntüsü al" artık 14 tarayıcı aracını yüklemiyor; bu araçlar sayfada işlem yapma sözcükleriyle geliyor.
  - Aynı ekran görüntüsü isteği **9.1K'dan 4.5K istem token'ına** indi. Yalnızca işlemcide çalışan yerel modelde görevin tamamı **433 sn'den 180 sn'ye** düştü (ilk yanıt 147 sn → 57 sn).
- **Hızlı ve kendini onaran görsel model:**
  - Ekran görüntüleri **bilinen en hızlı görsel modele önce** gider (ayarlı modele küçük bir öncelik verilir); yavaş, meşgul ya da boş dönen model saniyeler içinde sıradakine devreder. Her seferinde tek istek gider, yarışan istek yoktur: bir sağlayıcı aynı anahtarın isteklerini sıraya koyar (iki istek birlikte gönderilince 4 sn'lik model yavaş olanın arkasında 55 sn bekledi).
  - Her modelin hızı öğrenilir (`data/vision_speed.json`); görsele özel modeller (qwen-vl, llava, pixtral...) önce denenir.
  - Betimleme kısa ve odaklıdır. Ölçüm: önce 60-90 sn ya da zaman aşımı, şimdi **3,5-4 sn**.
- **Yerel modelde yan iş yok:** sohbet başlığını ayarladığın bir bulut modeli (görsel/yedek/havuz) yazar ya da başlık isteğin ilk sözcüklerinden alınır. Önceden işlemcide 20-40 sn süren başlık çağrısı bir sonraki mesajını bekletiyor ve sohbeti Ollama'nın istem önbelleğinden çıkarıyordu.
- **Bağlantıyı açık tutan sinyalleri ayırt eden takılma algısı:** araç çağrısını yazarken ping gönderen bir sağlayıcı (evren) sessizlik sayacını her seferinde sıfırlıyordu; takılan bir istek 6 dakikadan fazla bekledi. Artık sayacı yalnızca gerçek veri sıfırlıyor ve 75 sn sonra akışlı metin protokolüne geçiş orada da çalışıyor.
- **Sessiz dosya yazımı bitti (kopmaların yaşandığı yer):**
  - Bazı bulut sağlayıcılar araç çağrısını (bütün bir dosyayı) ancak bitince gönderiyor: dakikalarca sessizlik oluyor ve kopmada her şey kayboluyor.
  - Bir model bunu büyük bir çağrıda ilk kez yaptığında sistem hemen öğrenir ve o modeli kalıcı olarak akışlı metin protokolüne geçirir: dosyalar canlı akar, kopmada kaldığı yerden devam edilir.
  - 75 sn koruması aynı turda önce kısa bir çağrı (todo) gelse de çalışır; önceden orada kapalı kalıyordu.
- **Claude Code gibi koordineli: plan, toplu iş, yarış yok:**
  - Her model cevabı bir çağrıdır. Bu yüzden modelden planı ilk adımlarla birlikte göndermesi ve bağımsız her işi aynı cevaba koyması istenir (birkaç okuma, arama, farklı dosyalara yazma); bunlar paralel çalışır.
  - Model isteklerinin kendisi asla yarışmaz: görev başına aynı anda tek istek gider.
  - Yan işler (sohbet başlığı) aynı sağlayıcıda görev akarken bekler.
- **Sayfa açık değilken browser_screenshot** artık boş sayfanın fotoğrafını çekmek yerine önce sayfanın açılmasını söylüyor.

## v0.10.4 ile gelenler (pro ayarlar, yerel GPU ayarları, GitHub'dan MCP, yeni beceriler, otomatik araç kurulumu)

- **Model yetenekleri her yerde:** Ayarlar'daki tüm model seçiciler (aktif, görsel, yedek, profiller, çoklu model havuzu ve ajanlar) sohbetteki seçici gibi araç / görsel / düşünme ikonlarını, bağlam boyutunu ve model boyutunu gösterir. Yedek model veya profil modeli seçilince tam yetenek kartı (sağlayıcı, bağlam, native araç, görsel, düşünme) listelenir.
- **Tüm sayısal ayarlarda kaydırıcı + sayı:** sıcaklık, çıktı sınırı, istek ve eşzamanlılık sınırları, kotalar, zaman aşımları, bağlam penceresi ve diğerleri tek bir kaydırıcı, elle yazılabilen sayı kutusu (`32k`, `1.5m` yazılabilir), otomatiğe dön düğmesi ve geniş aralıklarda logaritmik ölçekle ayarlanır.
- **Yerel ve bulut modellerinde anlık senkron:** uygulama açıldıktan sonra başlatılan veya kapatılan Ollama / LM Studio 5 saniye içinde, sayfa yenilemeden algılanır; başarılı Test eski hatayı hemen kaldırır; başka pencerede değişen ayarlar canlı uygulanır.
- **Ollama çalışma ayarları (Ayarlar > Sağlayıcılar > Ollama):** Vulkan GPU desteği (`OLLAMA_VULKAN`), RX 580 gibi eski kartlar için Vulkan FP16 kapatma (`GGML_VK_DISABLE_F16`), flash attention, KV önbellek türü Tam / Yarı / Az (`f16` / `q8_0` / `q4_0`), paralel istek ve en fazla yüklü model. Ollama'nın okuduğu yere kaydedilir (Windows kullanıcı ortam değişkenleri, `setx` ile aynı; "Otomatik" değişkeni `reg delete` gibi siler), yeniden başlat düğmesiyle uygulanır, yüklü modellerin GPU payı gösterilir ve komut karşılıkları listelenir. Hepsi Otomatik başlar.
- **LM Studio yükleme seçenekleri:** GPU'ya yükleme (tam / %75 / %50 / %25 / kapalı), flash attention, KV önbelleği GPU'da veya RAM'de, değerlendirme grubu ve boşta kalma süresi; her model yüklemesinde gönderilir (REST `/api/v1/models/load` veya `lms` komutu).
- **Ajan npm, PyPI veya GitHub'dan MCP ekler:** yeni `mcp_add` aracı bir MCP sunucusunu bağlar (npx paketi, uvx/pip paketi, GitHub'dan klonlanıp derlenen depo veya uzak URL), anahtarlarını gizli depoda saklar ve araçlarını döndürür; bozuk paket takılmadan yaklaşık bir saniyede hatasını bildirir. Resmi filesystem sunucusu (npm), GitHub'dan klonlanıp derlenen weather örneği ve mcp-server-time (PyPI) ile uçtan uca test edildi. Düzeltme: Windows'ta boşluklu klasördeki `npx` (`D:\Program Files\nodejs`) MCP sunucularını başlatamıyordu.
- **Çalışma klasörüne paket kurulumu:** Composer (PHP), npm, pip, Go, Cargo ve GitHub projeleri; sistem programları winget / brew / apt ile (yeni `packages` becerisi). PHP varsa Composer otomatik kurulur (sağlama toplamı doğrulanmış composer.phar); php.ini'siz PHP'de (winget sürümü) openssl, curl, mbstring, zip, intl, gd, pdo... açılır, böylece `composer require` doğrudan çalışır.
- **Otomatik araç kurulumu:** `install.bat` eksikse ffmpeg, Git, GitHub CLI ve PHP'yi winget ile kurar; `install.sh` ffmpeg, git, gh, php ve composer'ı brew / apt / dnf / pacman ile kurar. Uygulama kendisi de `static-ffmpeg` ile (Windows, macOS, Linux için ffmpeg + ffprobe) yedek kurar ve PATH'e ekler; algılanan araçlar modelin ortam satırında görünür.
- **Profesyonel grafik ve medya kütüphaneleri:** Python'da `skia-python` (Skia motoru), `drawsvg`, `vtracer` (bitmap'ten vektöre), `qrcode`, `static-ffmpeg`, `paramiko` (SSH/SFTP); Node'da ajanın betikleri için NODE_PATH üzerinde `sharp`, `@resvg/resvg-js`, `opentype.js`.
- **Yeni beceriler (Claude Code tarzı yetenekler):** `site-test` (hata raporlu uçtan uca site testi), `remote-server` (SSH / SFTP / FTP: yedekli dosya bulma, okuma, test, yükleme), `social-media` (X, Instagram, LinkedIn, TikTok; resmi API'ler veya oturum açık tarayıcı, yayın yalnızca onayla), `ads-manager` (Meta, Google Ads, Yandex Direct rapor ve kampanya; yeni kampanyalar duraklatılmış, bütçe yalnızca onayla), `graphics` (logo, ikon, banner, SVG/PNG paketleri), `mcp-servers`, `packages`, `code-review` (hatalar, OWASP güvenliği, testler ve lint).

## v0.10.3 ile gelenler (sahte dosya yok, döngü yok, profesyonel video oynatıcı)

- **Kod bloğu değil iş:** model işi yapmak yerine komutu kod bloğu olarak yazarsa (```bash ffmpeg ...```), o komut onun yerine gerçekten çalıştırılır ve sonucu modele döner. "Komutu çalıştır" hatırlatması en fazla iki kez yapılır; sonsuz döngü yok.
- **Sahte dosya yok (tüm türler):** metin, ikili biçimli bir dosyaya (mp4, png, pdf, docx, xlsx, zip, exe…) yazılamaz; model dosyayı gerçek programıyla üretmeye yönlendirilir. Komutların yazdığı her dosya türüne göre denetlenir (boş mu, gerçek PDF/ZIP/resim/video/JSON mı); bozuk çıktı "başarılı" sayılmaz.
- **Başarısız adım "bitti" diye sunulmaz:** son komut başarısızken model bitti derse önce düzeltmesi istenir; düzeltemezse cevabın başında açık bir uyarı görünür.
- **ffmpeg:** var olan dosyanın üzerine yazma sorusu (`-y`) otomatik; artık dosya silme ya da onay gerekmez. MP4 altyazısı için `mov_text`, yakma için `subtitles=` yönergesi.
- **Tam erişim gerçekten tam:** "Tam erişim" kipinde dosya silme ve riskli komutlar için onay istenmez (yalnızca disk biçimlendirme gibi sistemi bozan komutlar her kipte engelli). "Otomatik" kipte görevin kendi oluşturduğu dosyalar onaysız silinir.
- **Profesyonel video oynatıcı:** gizlenen özel kontroller, sürüklenebilir ilerleme çubuğu (ara bellek ve üzerine gelince zaman), ses (hatırlanır), hız menüsü, döngü, yan altyazılar (.vtt/.srt otomatik bulunur, SRT dönüştürülür), resim içinde resim, tam ekran, kareyi PNG kaydetme, çözünürlük rozeti, klavye kısayolları (boşluk/k, ←/→, j/l, ↑/↓, m, f, c, 0-9, < >) ve bozuk/desteklenmeyen dosyada açık hata mesajı.
- **Tam erişimde kendi sitende üyelik/giriş:** isteğinde adını verdiğin sitede (ör. "siteadi.com'a şu bilgilerle üye ol") model şifreyi yazar ve kayıt/giriş düğmelerine onaysız basar. Kart/banka bilgisi gerçek sitelerde yine yazılmaz.
- **CAPTCHA'da otomatik devir:** CAPTCHA çıkınca tarayıcı gizliyse görünür pencere açılır, sayfa öne gelir; sen çözdüğün anda algılanır ve görev kendiliğinden devam eder ("bitti" demen gerekmez). Model CAPTCHA'yı kendisi çözmez.
- **Düzeltme:** boşluk içeren klasördeki yerel dosyalar (`file:///…%20…`) tarayıcı aracında açılamıyordu.
- **Açılır pencereler kapanır (tüm siteler):** sayfanın önüne çıkan modallar (bülten, kampanya, cinsiyet seçimi, uygulama reklamı…) algılanıp kapatma düğmesiyle ya da Escape ile kapatılır; çerez bandında her zaman "Tümünü Reddet" seçilir; şifre/kart alanı olan pencerelere dokunulmaz. Ayarlardan kapatılabilir.
- **workspace/ kaldırıldı, her şey chat/ altında:** projesiz her sohbetin klasörü artık `chat/<sohbet kimliği>/` (dosyaları) ve içindeki gizli `.session/` (kaydı); klasör seçilmeden açılan projeler `chat/projects/`. Eski `workspace/` ve `chat/<id>-session` içeriği ilk açılışta otomatik taşınır, hiçbir şey silinmez. Sohbet silinince klasörünün tamamı silinir. Yeni sohbetin Dosyalar ekranı artık boş bir "workspace" ve dönen simge yerine "klasör ilk mesajla oluşur" der.
- **Görev sürerken gönderilen mesajlar:** model nihai cevabı yazarken gelen mesaj artık o cevabı silmez; cevap korunur, mesaj ardından işlenir ve ikisi tek mesajda gösterilir. Görev biterken gelen mesaj kaybolmaz, kendiliğinden yeni görev olur. Bu mesajlar sohbette "Görev sürerken eklendi" etiketi ve "sırada / işlendi" durumuyla, adımlarda "Yönlendirmen işlendi" satırıyla belirgin görünür.
- **Sessiz sağlayıcıda tıkanma yok:** araç çağrısını ancak bitince gönderen bulut sağlayıcılarda (ör. evren deepseek) dosya yazarken dakikalarca hiçbir şey gelmiyor, 300 sn sonunda kopup baştan yazılıyordu. Artık 75 sn sessizlikte tur akışlı metin protokolüyle yeniden yapılır (dosya canlı akar, kopmada kaldığı yerden sürer) ve bu tercih modele kalıcı kaydedilir (`data/stream_tools.json`): sonraki görevler baştan hızlı protokolle başlar.
- **Yenilemede süre sıfırlanmaz:** sayfa yenilenince çalışan görevin toplam süresi sunucudaki başlangıç zamanından devam eder.
- **Model ortamını bilir:** her istemde kısa bir ortam bölümü var: işletim sistemi (sürüm/derleme/mimari), çalışma klasörü ("çalışma alanı") ve tek satırlık yetenek özeti; ayrıntılı kabuk/araç sürümleri yalnızca komut çalıştırılacağında eklenir (sohbet isteminde toplam ~740 token).
- **Bulut sağlayıcılarda eşzamanlılık sınırı (meşgul/503 hataları):** uygulama aynı sağlayıcıya aynı anda birçok istek atabiliyordu (başlık, özet, görsel model, ekip üyeleri, ikinci sohbet ya da ikinci kurulum); evren gibi sağlayıcılar bunu "Model şu anda dolu" (HTTP 503) ile reddediyordu. Artık her bulut sağlayıcı için bir istek kuyruğu var: fazla istekler hata yerine sırada bekler, "meşgul" veya 429 yanıtından sonra o sağlayıcıya 5 dakika tek tek istek gider. Belgelenmiş sınırlar varsayılan olarak girildi (Ollama Cloud 1, DeepSeek 8, Mistral 60/dk ve 2, SambaNova 20/dk, OpenRouter `:free` 20/dk, Hugging Face 2, Cerebras 2, evren 3); sağlayıcı kartındaki "Eşzamanlı istek" alanından değiştirilebilir.
- **Küçük düzeltmeler:** dosya kartı 0 baytlık dosyayı "0 B" gösterir (eskiden "1 KB"); dosya önizlemesinde video küçük resmi ve oynat düğmesi.

## v0.10.2 ile gelenler (kopmada kaybolmayan dosyalar, tek kaynaklı sürüm, hızlı ve düzenli belgeler)

- **Kopmada yazılan kaybolmaz:** model bir dosya veya belge yazarken bağlantı koparsa, o ana kadar yazılan kısım (tam satırlar) dosyaya kaydedilir ve model yalnızca kalanını `append` ile ekler; baştan yazmaz. Yazılan kısım birkaç saniyede bir diske de kaydedilir: elektrik kesintisinden sonra "devam et" ile aynı noktadan sürer. Araç çağrısını ancak bitince gönderen sağlayıcılarda kopmadan sonra akışlı metin protokolüne geçilir.
- **Tekrar okuma yok:** görevde okunmuş ve değişmemiş dosya yeniden okunmaz; içine gömülü base64 resim verisi modele gönderilmez (megabaytlarca gereksiz token).
- **Yapılacaklar kendini günceller:** PDF/Word/sunum üretilince ilgili "rapor/PDF hazırla" maddesi ve ondan önce açık kalan adımlar otomatik tamamlanır.
- **Paralel yazma:** farklı dosyalara yazan çağrılar (ör. aynı turda PDF ve Word) aynı anda çalışır; sonuçlar sırayla bağlama girer.
- **HTML sayfaları:** her sayfaya `<meta charset="utf-8">` eklenir ve önizleme sunucusu UTF-8 bildirir (Türkçe harfler bozulmaz); betik içeren sayfalar yazılınca başsız Chromium'da açılıp JavaScript hataları modele bildirilir.
- **Belgeler:** Word'de dolgulu kapak bloğu (başlık, giriş, tarih), alt çizgili bölüm başlıkları, 2. sayfadan itibaren başlık satırı ve "sayfa x / y"; PowerPoint'te numaralı bölüm başlık bandı.
- **Ayarlar:** görsel model artık ana model resim göremediğinde ekli resimleri betimler; arayüz dili arka uca da kaydedilir; bulut yedek modeli meşgul/sunucu hatalarında da devreye girer.
- **Sürüm tek yerden:** kökteki `VERSION` dosyası; `python set_version.py 0.12.0` sürümü package.json ve README rozetlerine de yazar; Hakkında sayfası ve `/api/health` dosyadan okur.
- **Mesaj kutusu:** satır içi kod aç/kapa (iç içe olmaz, seçim korunur), her şey silinince biçim kalmaz, menüden kod bloğu/alıntı seçilince imleç alt satıra geçer.
- **Canlı testte bulunanlar:** ekran görüntüsü aracıyla alınan PDF artık tek uzun sayfa değil A4 sayfalar; `shell` belirtilmeden gönderilen Python kodu PowerShell yerine Python ile çalışır; model sonraki maddeyi işaretleyince açık kalan önceki madde de tamamlanır (dosya adı farklı yazılsa bile).
- **Tarayıcı performansı:** uzun görevlerde adım listesi son 60 adımı gösterir (öncekiler isteğe bağlı), adım satırları yalnız değişince yeniden çizilir, uzun düşünme metni kısaltılır. Joker yollu (`gorseller/01…05-*.png`) sahte dosya çipleri artık oluşmaz.

## v0.10.1 ile gelenler (söz değil iş, doğrulanmış belgeler, yönlendirme, hızlı ekipler)

- **Söz verip yapmama biter:** model "şimdi başlatacağım / oluşturuluyor…" yazıp araç çağırmazsa görev bitmez; gerçekten yapması istenir, yine yapmazsa "hiçbir şey çalıştırılmadı" diye açıkça yazılır.
- **Doğrulanmış belgeler:** var olmayan resim belgeye girmez ve modele bildirilir; grafik istenip belgede yoksa model üretip eklemeye zorlanır; belgedeki ondalıklı rakamlar görevde okunan kaynaklarla karşılaştırılır. Veri XML'leri (TCMB kurları gibi) alan adlarıyla ve eksiksiz okunur.
- **HTML rapor bileşenleri:** KPI kartları, çubuk grafik, bilgi kutusu, rozet, iki sütun — resim dosyası gerekmez; Word ve PowerPoint'te otomatik görsele dönüşür. Her belgenin kaynağı `.doc-sources/` altında saklanır; sonradan "grafik ekle" denince aynı belge düzenlenir.
- **Çalışırken yönlendirme:** görev sürerken yazdığınız mesaj görevi durdurmaz; çalışan göreve yönlendirme olarak iletilir.
- **Model değişse de devam:** yarıda kalan görevin araç sonuçları da saklanır; "devam et" başka modelde bile aynı şeyleri yeniden aramadan sürer.
- **Canlı ayrıntı ve süre:** "Hazırlanıyor" adımı modelin ne yaptığını söyler (istemi okuyor / yanıt yazıyor / araç çağrısı yazıyor, token ve model adıyla); adım başlığında toplam süre anlık akar (1 dk 30 sn).
- **Hızlı çoklu model:** uzun hız sınırı beklemesinde hemen havuzdaki müsait modele geçilir; ekip üyeleri sağlayıcılara dağıtılır, sağlayıcının dakikalık token hakkı seçimde hesaba katılır, araç çağrısı desteklemeyen modeller de üye olabilir, üyeler birbirinin işini baştan bilir, biten ekipte açık ortak görev kalmaz. Aynı görev 346 sn yerine 58 sn.
- **Sohbet başlığını model yazar** (kullanıcının verdiği başlığa dokunulmaz); başlıkta Markdown olmaz, uzun başlık üzerine gelince kayar.
- **Mesaj kutusu:** Başlık 1-3, alıntı ve kod bloğu gerçekten çalışır; blok altına otomatik boş satır, boş satırda Enter veya aşağı ok ile çıkış; biçim menüsü yukarı açılır ve dışarı tıklayınca kapanır.
- **Ayarlar:** anahtarı olmayan servis ve sağlayıcılar kapalı görünür; düşünme düğmesine basınca efor/düşünme düğmeleri kaybolmaz; akış kopma varsayılanı 300 sn.

## v0.10.0 ile gelenler (pro belgeler, kesintisiz görevler, paralel çalışma, zengin mesaj kutusu)

- **Profesyonel belge motoru:** PDF ve HTML Chromium ile tasarımlı şablondan üretilir (renkli kapak bandı, vurgu çubuklu bölümler, zebra tablolar, sayfa numarası). Türkçe dahil her dil ve yazı sistemi (Arapça, Çince, Kiril, Hintçe...) gerçek fontlarla, bağlantılar tıklanabilir, **LaTeX formüller dizilir**. Word: gerçek stiller, tablolar, numaralı/madde listeler, köprüler, formüller. PowerPoint: dekoratif başlık slaydı, bölüm slaytları, yerel tablolar, metin + görsel iki sütun. Excel: JSON veya Markdown tablolarından biçimli sayfalar, gerçek sayılar. Uzun içerik dosyaya parça parça yazılıp `source=` ile dönüştürülür.
- **Kopmayan model bağlantısı:** akış kopma (180 sn), ilk yanıt ve yerel model zaman aşımları ile yeniden deneme sayısı Ayarlar'da. Takılan istek yapılan adımlar korunarak yeniden denenir; dosya yazarken kopan/kesilen çağrıda model parça parça yazmaya yönlendirilir (`write_file append=true`). Akış ortası sağlayıcı hataları ve bozuk SSE satırları görevi bitirmez.
- **Elektrik kesintisinde bile devam:** görevin gerçek ilerlemesi (araç çağrıları, sonuçlar, yapılacaklar, dosyalar) her adımda diske yazılır. Uygulama kapanırsa görev "yarıda kaldı" olarak görünür; "Kaldığı yerden devam et" ile tamamlanan adımlar tekrarlanmadan sürer. Bağlam sıkıştırmada yapılacaklar durumu korunur.
- **Paralel çalışma:** bir adımdaki bağımsız araştırma, sayfa ve dosya okumaları aynı anda çalışır (tek model ve ekip). Ekip üyeleri geçici hatada aynı modeli bekleyerek yeniden dener, bağlamları taşmaz. Sınırsız adım / sınırsız hata ayıklama anahtarları.
- **Canlı yapılacaklar:** yazılan dosya veya başarılı komut ilgili maddeyi otomatik tamamlar; liste durumu her adımda modele hatırlatılır.
- **Çok dilli orkestratör:** niyet algılama 14+ dilde (`agents/intents.json`, dil dosyaları `ai_intents` ile genişletebilir); Almanca, Fransızca, İspanyolca... yanıt dili algılanır.
- **Zengin mesaj kutusu:** seçince biçim araç çubuğu (bağlantı, kalın, italik, üstü çizili, kod, başlık, listeler, alıntı), Ctrl+B/I/E/K kısayolları, satır başı Markdown kısayolları, satır sonları korunur. `/` ve `@` listesi mesaj kutusu genişliğinde, aramalı ve kaydırdıkça yüklenir.
- **Sohbet:** mesajlara kopyala/sil, seçili metni "Sohbete ekle" (yorumlu alıntı; tıklayınca kaynağı yanıp söner), uzun sohbetlerde sayfalı yükleme, LaTeX formüller sohbette de dizilir.
- **Kenar çubuğu menüleri:** projeye taşı, ayrı kopya oluştur, okunmadı işaretle, paylaş (Markdown), kopyala, yeni pencerede aç; projeyi sabitle, sohbetleri arşivle, Dosya Gezgininde aç.
- **Dosyalar:** değişiklik kartı türüne göre gruplu; görev sürerken yazılan dosyalar canlı görünür; video oynatıcı ve dalga formlu ses oynatıcı, resimler görüntüleyicide.
- **Ayarlar:** arama motorları ve harita servisleri sağlayıcı kartı tasarımında (aç/kapa, tek tek test), sağlayıcı başına dakikalık istek sınırı (NVIDIA ücretsiz 40), hesap bakiyesi/kredi (OpenRouter, DeepSeek, EVREN), model bazında kullanım tablosu, "Şimdi dene" gerçek deneme isteği atar. Düşünme anahtarı (API destekliyorsa).
- Nemotron 3 ailesinin 1M bağlamı, Gemini `retryDelay`, sızıntı kalıpları (`<tools ="...">`, `[tool="..."]`) ve aynı dosyayı baştan yazma koruması.

## v0.9.0 ile gelenler (cevaplar doğrudan sohbete, zayıf modellere araç, yakınlaştırılabilir resim düzenleyici)

- **Sohbet cevapları doğrudan sohbete yazılıyor:**
  - Selamlaşma veya düz bir soruya verilen cevap doğrudan cevap olarak akıyor. Önceden önce adımların altındaki not alanında görünüyor, sonra sohbete zıplıyordu.
  - Araç kullanan işler yine adımların altındaki sabit alanda yürüyor.
  - Asistanın kendisiyle ilgili sorular ("kaç yılında modellendin", "hangi modelsin", "seni kim yaptı") sohbet sayılıyor.
- **Zayıf modeller artık araç kullanabiliyor:** yerel araç çağrısı yapamayan modeller aracı çoğu zaman kendi etiketiyle yazıyor: `<research query="PHP 2026 açıkları"></research>`, `<web_search query="x"/>` veya `<run shell="powershell">php -v</run>`. Bu metin önceden sohbete düşüyor ve hiçbir şey çalışmıyordu. Bu şekilde yazılan her araç artık gerçek çağrı olarak çalışıyor:
  - nitelikler argüman oluyor;
  - içteki metin ya da ana nitelik ana argüman oluyor;
  - kendiliğinden kapanan veya kapanmamış ama nitelikli etiket de sayılıyor.

  Metin içindeki sıradan etiketlere (HTML, cümle içinde geçen `<places>`) dokunulmuyor. Aynısı ajan takımı üyeleri için de geçerli.
- **Kaydırma ve yakınlaştırmalı resim düzenleyici** (büyük ekran görüntüleri ve fotoğraflar):
  - el aracı, boşluk tuşu basılıyken ya da orta fare tuşuyla sürükleme;
  - fare tekerleği imlecin olduğu noktaya yakınlaştırıyor (%5–%800);
  - −, resmi sığdıran yüzde düğmesi, +, sığdır ve 1:1 düğmeleri;
  - + / − / 0 (sığdır) / 1 (%100) kısayolları.

  Çizimler her yakınlaştırmada resme bağlı kalıyor ve resmin kendi çözünürlüğünde kaydediliyor.

## v0.8.9 ile gelenler (ajanın başlattığı sunucular her zaman kapatılır)

- **Model açtığını kapatıyor:** ajana, başlattığı her sunucu veya izleyiciyi (php -S, npm run dev, python -m http.server...) kontrolü biter bitmez `stop` ile durdurması söyleniyor. `start` sonucu da süreç kimliğiyle bunu hatırlatıyor. Bir sunucuyu yalnızca kullanıcı kullanmak istediğinde açık bırakıyor ve bunu cevabında söylüyor.
- **Kapatmazsa güvenlik ağı devreye giriyor:** ajanın başlatıp açık bıraktığı sunucular, görev bittikten birkaç dakika sonra otomatik kapatılıyor.
  - Süre Ayarlar > Güvenlik > *Ajan sunucularını otomatik kapat* altında ayarlanıyor: varsayılan 10 dakika, 0 = kapatma.
  - Sohbete bir not düşülüyor ve Bağlam > Arka plan görevleri sunucunun yanında "N dk sonra kapanır" gösteriyor.
  - Aynı sohbette yeni bir görev çalışırken geri sayım duraklıyor.
- **`run` ile başlatılan sunucu artık görevi kilitlemiyor:** bir sunucu hiç "bitmez", bu yüzden `run` komut zaman aşımına (5 dakika) kadar bekliyordu. Sunucu komutları (http.server, php -S, npm/yarn/pnpm dev veya start, vite, next dev, uvicorn, flask run, runserver...) artık arka planda başlatılıyor ve hazır olduğu anda dönüyor. 240 sn süren bir test artık 14 sn sürüyor.
- **Durdurulan görevden geriye çalışan bir şey kalmıyor:** görev durdurulduğunda veya hata verdiğinde hâlâ çalışan komutu da onunla birlikte sonlandırılıyor. Önceden açık kalıyordu.
- **Sert kapatmanın kalıntıları açılışta temizleniyor:** önceki çalışmadan hâlâ çalışan süreçler durduruluyor; yalnızca o süreç kimliği hâlâ aynı programa aitse.

## v0.8.8 ile gelenler (sakin canlı görünüm, dürüst çalıştırma, tamamlanan yapılacaklar)

- **Görev sürerken sohbet artık yanıp sönmüyor:**
  - Modelin görev sırasında yazdığı her şey (araç çağrısından önceki notlar, akan cevap, yazılmakta olan düşünce) adımların altındaki tek ve sabit bir alanda gösteriliyor.
  - Bir not adım listesine geçtiğinde bu alan aynı metni göstermeye devam ediyor. Önceden metin cevap gibi görünüp kayboluyor ve başka yerde yeniden çıkıyordu; bu sızıntı gibi görünüyor, hızlı modellerde titriyordu.
  - "Düşünüyor" göstergesi yalnızca ilk adımdan önce görünüyor; artık adımlar arasında açılıp kapanmıyor.
  - Uygulamanın kendi eylem kaydı ("[Tool actions in this turn ...]") bir model kopyalasa bile gösterilmiyor.
  - Cevap görev bitince tam yerini alıyor.
- **"Yaz ve çalıştır" gerçekten çalıştırılıyor:** kullanıcı bir şeyin çalıştırılmasını veya ölçülmesini istediğinde (ya da dosya adı verdiğinde) model yalnızca kodu yazarsa, ondan bir kez daha dosyayı yazıp çalıştırması ve gerçek çıktıyla cevap vermesi isteniyor. Önceden yalnızca paket kurma ve ağ kodları yakalanıyordu.
- **Sahipsiz sunucu kalmıyor:** uygulama sert kapatıldıktan sonra çalışmaya devam eden ve ajanın başlattığı geliştirme sunucuları (ör. `php -S localhost:8000`) bir sonraki açılışta durduruluyor. Yalnızca o kimlikteki süreç hâlâ aynı programsa; başka hiçbir şeye dokunulmuyor.
- **Tamamlanan yapılacaklar listesi:** görev gerçek bir nihai cevapla bitince modelin işaretlemeyi unuttuğu maddeler tamamlandı sayılıyor. Önceden biten bir görev 1/3 gösterebiliyordu. Kullanıcıya soru soran cevaplarda maddeler açık kalıyor.

## v0.8.7 ile gelenler (anlık hatalar, iş teslim eden ajanlar, gerçek kurulum, görünür ilerleme)

- **Hatalar anında görünüyor:** uygulamanın beklediği hız sınırı, meşgul sağlayıcı veya sunucu hatası artık hemen sohbette görünüyor: neden, sağlayıcının mesajı ve bir sonraki denemeye canlı geri sayım. Önceden ancak adım listesi açılınca görünüyordu.
- **Dakikalık token sınırı (Groq ücretsiz 413 "TPM: Limit 8000, Requested 11733"):** uygulama sınırı hatadan okuyor, kısa araç tanımlarına geçiyor, konuşmayı sınırın altına kırpıyor ve bir kez daha gönderiyor; artık hata verip bırakmıyor.
- **Ajanlar ve skill'ler istendiği gibi çalışıyor:**
  - Ajan çağrısı (`@agent-maker ...`) artık modele o ajanın sonucunu aynı görevde teslim etmesini söylüyor. Zayıf modeller önceden soru listesiyle cevap veriyordu.
  - Ajan üretici, skill üretici ve prompt sihirbazı talimatları varsayılanları kendisi çıkarıyor; yalnızca soru sorarak cevap vermiyor.
  - **Tek mesajda birden çok ajan** (`@coder yaz, @debugger kontrol et`): ilki ana rol oluyor, diğerlerinin talimatları ve araçları verilen sırayla ekleniyor. Önceden yalnızca ilki kullanılıyordu.
  - Ajan/skill dosyasında YAML liste olarak yazılmış `tools:` artık okunuyor. Üretilen bir ajan önceden araç sınırlarını kaybediyordu.
- **Gerçek ve doğrulanmış kurulumlar:**
  - Komutlar güncel sistem PATH'ini görüyor; bir önceki komutun kurduğu program (winget, kurulum dosyası) hemen bulunuyor.
  - Modele eksik bir aracın gerçek kurulum yolu öğretildi: önce kesin kimliği bul (`winget search php --source winget` → `PHP.PHP` değil `PHP.PHP.8.4`), sonra `--source winget` ile kur. msstore kaynağı şart ve bölge isteyip başarısız oluyordu. Ardından `--version` ile doğrula.
  - Güncel paket adı veya sürüm belirsizse model önce kısa bir web araması yapıyor.
  - Bir komut hata verince web araçları açılıyor ve modelden düzeltmeyi tahmin etmeden önce o hatayı bir kez aratması isteniyor.
  - `Start-Process URL` yalnızca kullanıcının tarayıcısını açar. Uygulama bunu araç sonucunda açıkça yazıyor; model artık bir şeyi "indirip kurdum" diye iddia edemiyor.
  - `shell=python` ile gönderilen tek satırlık bir komut (ör. `python --version`) Python kodu gibi hata vermek yerine sistem kabuğunda çalışıyor.
- **Görünür ilerleme:**
  - Görev sürerken modelin son notu o anki adımın üstünde görünür kalıyor ve o anki düşüncenin son satırları gösteriliyor; hangi aşamada olduğu her zaman görülüyor.
  - Bir komut adımı açıldığında çıktının üstünde çalıştırılan tam komut görünüyor (kabuk, klasör, komutun tamamı).
- **Markdown düzenleyicide:** Markdown ya da .md dosyası istendiğinde içerik dosyaya yazılıyor ve hemen düzenleyicide (Monaco) açılıyor.
- **Sağlayıcı önekli model seçici:** her model sağlayıcısıyla görünüyor (`ollama:`, `ollama-cloud:`, `openrouter:`, `nvidia:`...). Arama öneki, sağlayıcı adını ve birden çok kelimeyi eşleştiriyor ("cloud qwen", "openrouter: free").

## v0.8.6 ile gelenler (yalın istem, sıkıştırma döngüsü yok, kararlı arka plan tarayıcısı)

- **Araçlar sohbeti takip ediyor:**
  - Model artık her mesajda bütün araçları almıyor. Çekirdek set hep var (okuma, listeleme, arama, yazma, düzenleme, silme, komut, başlatma, durdurma, yapılacaklar, yetenekler).
  - Diğer gruplar yalnızca istek veya son konuşma onlarla ilgiliyse ekleniyor: web, tarayıcı, mekan, belge, hafıza, proje, takım, MCP.
  - Model bir grubu küçük `need_tools` aracıyla kendisi açabiliyor ("web,docs"); hiçbir yetenek kaybolmuyor.
  - Küçük pencerelerde (≤32K, yerel modellerde tipik) araç tanımları kısa gönderiliyor.
  - Dosya/komut çalışma kuralları ve web kuralları yalnızca o araçlar sunulduğunda isteme ekleniyor.
  - Ölçüm (gerçek tokenizer, Ollama'nın kendi sayımıyla %5–9 içinde uyumlu):

    | İstek | Önce | Şimdi |
    |---|---|---|
    | Basit kod görevi | ~9,1K token istem + araç | ~3,7K |
    | Bilgi sorusu | 5,2K | 2,6K |
    | Selam / "kendinden bahset" | 1,6K | 0,6K |

  - Asistanın kendisiyle ilgili sorular sohbet sayılıyor: hiç araç gönderilmiyor.
- **Sıkıştırma döngüsü yok:**
  - Sabit kısım (sistem istemi + araç tanımları) bütçeyi tek başına doldurduğunda eski sıkıştırma yer açamıyor ve tekrar tekrar çalışıyordu (%80 → %69 → %80...). Artık yalnızca konuşma sıkıştırılıyor ve ona adil bir pay bırakılıyor.
  - Kırpma sınırın belirgin altına iniyor; böylece bir sonraki araç sonucu onu hemen yeniden tetiklemiyor.
  - "Bağlam sıkıştırıldı" adımı yalnızca gerçekten yer açıldığında (en az %8) gösteriliyor.
  - Görev içi özetten sonra araç tanımlarının iki kez sayılması düzeltildi.
  - 16K pencereyle 40 ağır araç turunda test edildi: istem pencereyi hiç aşmadı ve birkaç kırpmada bir gerçek özet çalıştı.
- **Ollama "No user query found in messages":** pencereden uzun istemde Ollama en eski mesajları, kullanıcının isteğiyle birlikte, kendisi kesiyordu; Qwen şablonu da kalanı reddediyordu. Sıkıştırma artık pencere dolmadan çalışıyor. Bu hata (ve llama.cpp'nin "truncating input" uyarısı) "bağlam çok uzun" olarak ele alınıyor: beş kez sunucu hatası denemesi yerine kırp, özetle, yeniden gönder.
- **Arka plan tarayıcısı (Playwright), tam profil, çökme döngüsü yok:**
  - Gizli pencere, GPU birleştirme kapalı olarak tam Chromium'un yeni headless modunu kullanıyor. Eski headless kabuk ağır sayfalarda çöküyordu ("Target crashed" döngüsü).
  - Arka plan profili: masaüstü görüntü alanı ve ekran, kullanıcının dili ve `Accept-Language`, sistem saat dilimi, "Headless" işareti çıkarılmış gerçek kullanıcı ajanı. Bot doğrulamaları yine çözülmüyor; bildiriliyor ve kullanıcıya bırakılıyor.
  - Çöken sekmenin yerine yenisi açılıyor. İki kez çöken site o oturumda tarayıcıda tekrar açılmıyor; model `fetch_url` / `web_screenshot`'a yönlendiriliyor.
  - Sekmeyi sıfırlamak için `about:blank` çalışıyor.
  - Araştırma okuyucusu tarayıcısı da aynı modu ve gerçek tarayıcı sürümünü kullanıyor.
  - **Görünür** tarayıcı penceresi, onu kullanan görev bitince kapanıyor. Girişler profilde kalıyor; gizli pencere 5 dakika boşta kalınca kapanıyor.
- **Yeni tarayıcı seçeneği: "Hızlı okuyucu (gizli, resimsiz)".** Sayfaları arka planda resim, video ve yazı tipi yüklemeden açar. Okuma, tıklama ve form doldurma daha hızlıdır; engellenen resimlerin hata gürültüsü modele gitmez.
- **Ayarlar > Tarayıcı ajanı > Kayıtlı oturumlar** yeniden tasarlandı: profil boyutu kendi kutusunda, "Pencereyi kapat" ve kırmızı "Tüm girişleri unut" (silinecek bir şey yokken pasif) yan yana.

## v0.8.5 ile gelenler (sızıntısız sohbet, kesin bağlam, hız, güçlü araştırma)

Gerçek bulut modelleriyle (NVIDIA NIM, Cloudflare Workers AI, Groq, Gemini, EVREN, OpenRouter, DeepSeek, Ollama Cloud)
tam bir test turu yapıldı: tek sohbet, aynı anda 8 sohbet, çok modelli ajan takımları, sıkıştırma ve web araştırması.
Bulunan her hata uygulamada düzeltildi.

- **Sohbete sızıntı yok:**
  - Modellerin metin olarak yazdığı düşünceler artık her zaman gizleniyor: `<thinking>`, `<reasoning>`, tek başına gelen `</think>` (DeepSeek-R1/QwQ tarzı: o ana kadar gösterilen metin geri alınıp düşünme adımına taşınır) ve gpt-oss "harmony" kanal belirteçleri (`<|channel|>analysis…`).
  - Yeni araç çağrısı biçimleri kaybolmak yerine tanınıyor: GLM (`<tool_call>ad<arg_key>…`), harmony (`to=functions.x`) ve `<tool>{json}</tool>`.
  - Düz metindeki `<tool>` kelimesi (HTML, belge) artık cevabın geri kalanını yutmuyor.
  - Düşüncenin içine yazılmış araç çağrısı (Cloudflare'de GLM) boş cevapla bitmek yerine çalıştırılıyor. Boş cevap asla yanıt sayılmıyor; modelden bir kez daha isteniyor.
  - Tek seferlik çağrılar (özet, dil düzeltme, `ask_model`) da aynı şekilde temizleniyor.
  - Politika, onay, süreç ve model hatası adımları ham JSON yerine okunur satırlar gösteriyor.
- **Anahtar ve dosya sızıntısı yok:**
  - Kayıtlı API anahtarları her araç çıktısında, ana ajan ve takım üyeleri için, modele ya da iz kaydına ulaşmadan maskeleniyor (`[secret hidden]`).
  - Dosya araçları tam yetki modunda bile `data/secrets.json` ve sohbet veritabanını açmıyor.
  - Projesiz her sohbetin artık kendi çalışma klasörü var (`workspace/chats/<sohbet kimliği>`). Bir sohbet başka sohbetin dosyalarını veya proje klasörlerini görmüyor ve üzerine yazmıyor. Sohbet silinince klasörü de siliniyor.
- **Kesin bağlam hesabı (gerçek tokenizer + sağlayıcının gerçek değerleri):**
  - Bağlam panelindeki her kategori (sistem, araç tanımları, yetenekler, mesajlar, araç trafiği) "karakter ÷ 3" yerine gömülü tokenizer ile sayılıyor. Yerel araç tanımları artık iki kez sayılmıyor.
  - Sağlayıcının kendi istem sayısı tahminin yerini alıyor. Önbellekli istem (Ollama yalnız yeni token'ları bildirir) artık sayacı küçültmüyor.
  - Cloudflare her parçada kullanım sayısı gönderiyor; artık yalnız son toplam kullanılıyor (sayaç ~2 token'a düşüyordu, model başına kullanım da yanlıştı).
  - Dairesel bağlam göstergesi ile bağlam kartı artık hep aynı sayıyı gösteriyor. Görev sürerken kart canlı değeri ve o an çalışan modeli gösteriyor (önceden kırmızı halkayı kayıtlı eski, düşük değere sıfırlıyordu). Geç gelen bir yanıt daha yeni canlı değeri ezmiyor.
  - İstemin sabit kısmı görev sonunda iki kez ölçeklenmiyor (cevaptan sonra sayaç sıçrıyordu). Sıkıştırmadan sonra sayaç sistem istemini ve araçları koruyor (küçük bir değere düşüp sonraki mesajda geri sıçrıyordu).
  - Canlı sayaç, model yazarken yalnız yeni metni sayıyor (önceden tüm cevabı saniyede iki kez yeniden token'lıyordu).
- **Çoklu model, senkron:**
  - Gemini araç çağrıları düşünce imzasını koruyor (sonraki istek HTTP 400 ile düşüyordu).
  - Her takım üyesinin kartı, sağlayıcının gerçek değerlerinden kendi bağlamını ve toplam token'ını gösteriyor.
  - Her modelin 5 saatlik/haftalık kullanımı ve hız sınırı başlıkları o modelin altında tutuluyor. Bir modele geri dönülünce kendi değerlerinden devam ediliyor.
  - Takım üyeleri ana ajanla aynı sızıntı temizliğini ve araç çağrısı kurtarmayı alıyor.
- **Halüsinasyonsuz sıkıştırma:**
  - Özet artık yalnız cevapları değil, uygulamanın kesin eylem kaydını da görüyor (yazılan dosyalar, komutlar, aramalar, takım üyeleri ve modelleri). Yalnız bu gerçekleri koruması ve yarım kalan işi belirtmesi isteniyor.
  - Özet sohbetin dilinde yazılıyor.
- **Daha hızlı:**
  - Görev artık model bilgisi için 0,3–0,5 sn beklemiyor: bilgiler açılışta yükleniyor ve arka planda yenileniyor.
  - Klasör taramaları ve sistem istemi oluşturma ayrı iş parçacığında çalışıyor; diğer sohbetler akmaya devam ediyor.
  - Ölçüm: karışık sağlayıcılarda aynı anda 8 sohbet, sunucu sağlık yanıtı p95 = 13 ms; ilk token öncesi uygulama hazırlığı ~50 ms.
- **Daha güçlü web araştırması** (bot doğrulaması çözülmez; engelli siteler önceki gibi bildirilir):
  - Kaynaklar farklı sitelere yayılıyor.
  - 300 karakterden kısa sayfalar atlanıp sıradaki sonuçla değiştiriliyor.
  - Okuma bir süre sınırında gelenlerle bitiyor; sonuçlar arama sırasına diziliyor.
  - Az sayfa okunabildiğinde arama özetleri ekleniyor.
  - Kısa statik sayfalar artık tarayıcıda yeniden açılmıyor (1,6 sn → 0,5 sn).
  - HTTP hataları açıkça bildiriliyor.
  - Arşiv kopyası olmayan sayfada okuyucu artık çökmüyor.
  - Tipik bir araştırma 9 sn'den 5 sn'ye indi.

## v0.8.4 ile gelenler (tarayıcı ajanı: siteye girip gerçek kullanıcı gibi test)

- **Gerçek, görünür bir tarayıcı penceresi:** Model artık sayfa açabilir, elemanları okuyabilir, tıklayabilir, form doldurabilir, tuşa basabilir, bekleyebilir ve ekran görüntüsü alabilir — tıpkı bir kullanıcı gibi.
  - **Kalıcı profil:** Pencere `data/browser-profile` adlı kendi profiliyle açılır. Bir siteye bir kez elle giriş yapın; çerezler orada kalır ve sonraki görevlerde model sizi zaten giriş yapmış bulur. Ayarlar > Web > Tarayıcı ajanı'ndan görünür/gizli yapılabilir, kapatılabilir veya tüm girişler tek tıkla unutturulabilir.
  - **Piksel değil yapı:** Sayfa ekran görüntüsünden tahmin edilmez; erişilebilirlik ağacı olarak okunur — her elemanın rolü, adı, değeri ve kısa bir referansı (`[e12]`) ile. Bu referansla tıklanır/yazılır; tasarım değişse de bozulmaz. Her eylemden sonra sayfa yeniden okunur ve gerçekten olan doğrulanır.
  - **Araçlar:** `browser_navigate`, `browser_snapshot`/`browser_find`, `browser_click`/`browser_type`/`browser_key`/`browser_form`, `browser_scroll`/`browser_wait`, `browser_inspect` (konsol hataları, başarısız istekler, çerezler), `browser_screenshot`, `browser_tabs`, `browser_batch` (birkaç adımı tek seferde).
- **Güvenlik kuralları gömülü:**
  - Şifre ve kart bilgisini model kendisi asla yazmaz; gerçek bir sitede giriş/ödeme gerekince **browser_handoff** çağırır, pencereyi size bırakır, siz tamamlayınca devam eder.
  - Test şifreleri yalnızca localhost/127.0.0.1 veya isteğinizde adını verdiğiniz bir test ortamında yazılabilir.
  - Gönder, sil, satın al, yayınla gibi geri dönüşü olmayan bir düğmeden önce onay ister.
  - CAPTCHA veya bot doğrulaması asla çözülmeye çalışılmaz; durur, browser_handoff ile size bırakır.
- **"Projeyi test et" artık gerçek kullanıcı gibi test eder:** Projeyi başlatır, gerçek tarayıcı penceresinde açar, formları doldurur, düğmelere tıklar, sonucu kontrol eder, konsol hatalarına ve başarısız isteklere bakar. @tester ajanı bu akışı izler; bir takımın test aşaması da aynı araçları kullanabilir.
- **Küçük modeller için akıllı araç kapısı:** 14 yeni araç tanımı her görevin isteminin boyutunu artırabileceğinden, tarayıcı araçları yalnızca görev metni bunu gerektirdiğinde (site, sayfa, tıkla, giriş yap, test et…) ya da görev zaten bir tarayıcı adımı kullandığında sunulur — zayıf/dar bağlamlı yerel bir model gereksiz araç kalabalığıyla karşılaşmaz.
- **Üç kök sorun giderildi:**
  - Model, konum/mekân gibi bir araçla doğrudan yapılabilecek bir işi bazen `pip install` + elle yazılmış bir komutla "çözüyormuş gibi" yapıp hiç çalıştırmadan bırakıyordu; artık böyle bir cevap algılanıp araç gerçekten çağrılana kadar görev yeniden denettiriliyor.
  - Bağlam sıkıştırma adımının "önce/sonra" token sayıları, üstteki bağlam göstergesiyle aynı ölçeklemeyi kullanmadığından farklı görünebiliyordu (ayrıca ham JSON olarak sızıyordu); artık okunabilir bir özet olarak gösteriliyor ve aynı sayılar her yerde tutarlı.
  - Bağlamın dairesel ilerleme halkası, görev sırasında model değişince (kota geçişi gibi) bayat bir üst sınırla kırmızı görünüp panel açılınca maviye dönebiliyordu; artık görev sürerken birkaç saniyede bir kendiliğinden tazeleniyor.
- **Test edildi:** 9 regresyon dosyası (208 kontrol) ve tarayıcı ajanına özel 15 uçtan uca kontrol (gerçek navigasyon, referansla tıklama/yazma, şifre maskeleme, ekran görüntüsü, durum/kapatma/unutma uç noktaları).

## v0.8.3 ile gelenler (komutlar, belgeler, inceleme, süre, konum)

- **Komutlar tam hızda ve sürüme uygun:**
  - Uygulama açılırken işletim sisteminin sürümünü ve derlemesini (ör. Windows 10 22H2 build 19045), her kabuğu sürümüyle (Windows PowerShell 5.1, PowerShell 7, cmd, Git Bash) ve kurulu araçları (git, Node, npm, Python, Java…) tespit edip modele verir; model bu bilgisayarda gerçekten var olan komutları yazar.
  - Yeni `argv=[...]` programı kabuksuz, doğrudan çalıştırır (git 0,05 sn'de başlar).
  - Yeni kabuklar: `powershell5`, `pwsh` ve `bash` (Windows'ta Git Bash; asla WSL değil).
  - Çok satırlı betikler betik dosyası olarak çalışır.
- **PowerShell katmanı yerel anlamı korur:**
  - `rm -rf`, `mkdir -p a b`, `ls -la`, `del /s /q` ve `touch` yalnızca bu biçimde yazıldığında yakalanır.
  - `ls -Filter *.txt`, `Remove-Item -Recurse` ve `dir | Where-Object` gerçek cmdlet'e olduğu gibi gider; düz `rm klasör` artık sessizce özyinelemeli silmez.
  - Hatalar gerçek çıkış koduyla döner.
- **Heredoc sorunu kalıcı olarak çözüldü:**
  - PowerShell'e giden bash heredoc'u Git Bash'te çalışır. Git Bash yoksa dosyaya yazmaya ya da girdi aktarmaya çevrilir.
  - İçeriden yazılmış PowerShell here-string kapanışları düzeltilir.
- **Arka plan süreçleri:**
  - `start`, sunucu hazır olduğunu yazdığı anda döner (sabit 6 sn yerine 0,3 sn).
  - Geliştirme sunucuları normal komutların sırasını kapatmaz; 9 sunucu açıkken bile komutlar hemen başlar.
- **Yeni `/host-commands` yeteneği:**
  - Emin olunmayan sözdizimini kullanmadan önce yerel yardıma, sonra o sürümün resmî belgesine bakar (Microsoft Learn, git-scm, docs.python.org, nodejs.org).
  - Bilinen sürüm tuzaklarını bilir ve her sonucu doğrular.
- **Süre nereye gidiyor:**
  - Her görev toplam süresini gösterir. Açınca dağılımı görünür: ilk yanıt, model (ilk token beklemesi), araç türüne göre süreler, takım, ek çağrılar, yeniden deneme beklemesi ve uygulamanın kendi işi.
  - `/api/perf` son görevlerin p50/p95/en yüksek değerlerini, `/api/health` özetini verir.
  - MCP sunucuları ilk yanıtı artık 25 sn'ye kadar bekletmiyor.
- **Değişiklik inceleme kartı:**
  - Görevin klasörde eklediği, değiştirdiği ya da sildiği her dosya cevabın altında listelenir. Yalnızca araçların değil; komutların, betiklerin, biçimlendiricilerin ve paket yöneticilerinin değişiklikleri de.
  - Her satırda kaynak, +/− satır sayısı ve renkli fark vardır; dosya editörde açılabilir.
  - Görüntü, model ilk cevabını yazarken arka planda alınır; zaman kaybettirmez.
- **Belge araştırması:**
  - `read_document` ve `fetch_url` PDF, Word, Excel, PowerPoint, OpenDocument (odt/ods/odp), CSV, metin ve resimleri okur. Her alıntıda sayfa, slayt, tablo satırı ya da paragraf etiketi bulunur.
  - Taranmış sayfalar Windows'un yerleşik OCR'ı ile okunur (çevrimdışı, sayfa başına ~0,1 sn, Türkçe karakterler korunur). Linux/macOS'ta Tesseract ya da RapidOCR kullanılır.
  - Uzun belgelerde soruya uyan en iyi pasajlar sayfa numaralarıyla gelir.
  - Web araştırması belgeleri de kaynak olarak paralel okur. Engellenen bir belgenin tarihli Wayback kopyası belge olarak okunur.
- **Konumla çalışan harita:**
  - "Yakınımda" aramaları gerçek konumunuzu kullanır: tarayıcının konum servisi (Wi-Fi/GPS, bir kez izin ister). Konum alınamazsa internet adresinden yaklaşık konum kullanılır ve bu açıkça belirtilir.
  - Harita sayfasında profesyonel detay kartları var: puan yıldızları, size uzaklık, adres, bugünkü saatler ve telefon.
  - Her kartta konumunuzdan Yol tarifi, Ara, Web ve Haritada düğmeleri bulunur.
  - Ayrıca filtre, sıralama, doğruluk çemberli "buradasınız" işareti, numaralı iğneler ve koyu tema.
- **Test edildi:** 21 komut katmanı kontrolü, 15 yeni uçtan uca kontrol ve önceki tüm sahte model paketleri.

## v0.8.2 ile gelenler (takımlar, web araması, harita, rehber)

- **Aşamalı ajan takımları (iş akışı):** takım artık sırayla da çalışabiliyor. Aynı aşamadaki üyeler aynı anda çalışır. Sonraki aşama, öncekiler bitince başlar ve onların raporlarını, modellerini ve dosya adlarını alır. Örnek: 1. takım HTML sayfası yazar, 2. takım onu analiz eder, 3. takım analizi Word'e yazar; her biri farklı bir bulut modelinde. Model aşama vermeyi unutsa bile bir parça açıkça diğerine dayanıyorsa ("1. takımın HTML'ini analiz et") parçalar yine sırayla çalışır. Görev panosunda her üyede *Aşama 1, 2, 3* etiketi görünür. Üyeler belge (Word/Excel/PDF) üretebilir, web araştırması ve harita araması da yapabilir.
- **Kim ne yaptı, dürüstçe:** sonraki turlar hangi ajanın hangi modelde çalıştığını tam olarak bilir. *Başka modele soruldu* adımının takım değil danışma olduğunu da bilir. Böylece model sonradan "aslında takım çalışması yapmadık" demez. Takım, grup ya da çoklu ajan istendiğinde model işi kendisi yapmak yerine takım aracını kullanır.
- **Uydurma bilgi yok:** güncel bilgi ya da kaynak isteyen bir soruyu (fiyat, haber, hava durumu, "kaynaklı") model ezberden cevaplarsa bir kez geri gönderilir ve önce araştırma yapması sağlanır; fiyat ve adresler uydurulmaz.
- **Dil kaymaları ucuz düzeltiliyor:** cevapta başka dilde bir sözcük çıkarsa (ör. Çince bir kelime) yalnızca cevap kısa bir istekle düzeltilir. Model ikinci kez düşünmez, cevap iki kez yazılmaz, bağlam büyümez.
- **Çok daha güçlü web araması:**
  - Önce sizin kurduğunuz API'ler kullanılır: Google Programmable Search, Yandex Search API, Bing Web Search API, Brave, Tavily, SearXNG.
  - API yoksa ücretsiz **ddgs** kütüphanesi Google, Yahoo, Bing, Yandex ve Brave'i Wikipedia ve Wikidata ile birlikte paralel arar.
  - En son çare olarak arka planda hazır bekleyen bir tarayıcı (Playwright) aynı aramayı yapar.
  - Birden çok motorun bulduğu sonuç öne geçer, konu dışı sonuçlar elenir. Alakasız sonuç ya da doğrulama sayfası veren motor bir süre dinlendirilir. Aramalar önbelleğe alınır.
  - Sayfalar yapısal verileriyle (fiyat, puan, adres, çalışma saatleri) okunur. Okunamayan sayfa Wayback Machine arşiv kopyasından alınır.
  - Ayarlar > Web'de aramayı test ettiğinizde her motorun durumu görünür.
- **Harita ve mekânlar:**
  - Yeni `places` aracı bir semt, adres ya da koordinat çevresindeki mekânları bulur: mesafe, adres, telefon, web sitesi ve çalışma saatleriyle.
  - Ücretsiz OpenStreetMap ile çalışır; anahtar girilirse Google Places / Yandex Places kullanılır (puan, yorum sayısı ve fiyat seviyesi eklenir).
  - Uygulama içinde açılan etkileşimli bir harita sayfası çizer.
- **Yeni yetenekler:**
  - `/place-research`: mekânları bulur, yorum ve fiyatlarını araştırır.
  - `/place-compare`: iki veya daha fazla mekânı karşılaştırır.
  - `/map-market`: bir konum için rakip yoğunluğu, boşluklar, SWOT ve pazarlama stratejisi çıkarır.
  - `/catalog`: Excel, Word/PDF ya da aranabilir web sayfası olarak ürün kataloğu hazırlar.
- **Rehber artık gerçek bir wiki:**
  - Konular ağaç yapısında; arama yapılabiliyor, eşleşmeler vurgulanıyor.
  - "Bu sayfada" listesi ve önceki/sonraki bağlantıları var.
  - Çoklu model, takımlar, iş akışları, kotalar, arama API'leri ve harita için tam sayfalar TR/EN olarak hazır.
- **Test edildi:**
  - Sahte model paketleri: 51 senaryo, 53 API kontrolü ve yeni 5. tur kontrolleri.
  - Gerçek bulut çalıştırmaları: NVIDIA NIM, Groq, Cloudflare Workers AI ve EVREN ile aşamalı takım, mekân ve araştırma.

## v0.8.1 ile gelenler (güvenilirlik ve test)

- **Gerçek token sayımı:** gömülü (çevrimdışı) tokenizer ve sağlayıcının kendi sayımı kullanılıyor; araç tanımları da sayılıyor. Bağlam sayacı model düşünürken veya uzun bir dosya yazarken canlı ilerliyor, gerçek sayı geldiğinde artık sıçramıyor.
- **Güvenilir bağlam sıkıştırma:** az sayıda çok uzun mesajlı sohbetler de sıkıştırılıyor. Görev içi özetler yapılmış adımların kesin listesini taşıyor; model ilerlemeyi tekrarlamıyor ve uydurmuyor. Özetler her turda değil, aralıklı yapılıyor.
- **Profesyonel hata yönetimi:**
  - Hız limitinde sağlayıcının istediği süre (`Retry-After`) kadar bekleniyor.
  - "Bağlam çok uzun" hatasında görev bitmiyor; kırpılıp yeniden deneniyor.
  - Takılan bulut isteği 3 dakikada kesilip yeniden deneniyor.
  - Kota hatasında havuzdaki sonraki modele geçilip aynı adımdan devam ediliyor.
  - Yeni TR/EN hata metinleri eklendi.
- **Sorunsuz Windows komutları:**
  - Windows PowerShell 5.1'de `&&` / `||` zincirleri çalışıyor.
  - Unix/cmd alışkanlıkları anlaşılıyor (`rm -rf`, `del a b`, `rmdir /s /q`, `mkdir -p`, `ls -la`, `touch`).
  - Tek başına `cd` sonraki komutlar için hatırlanıyor.
  - Çıkış kodları gerçek: önceden başarısız bir derleme başarılı görünüyordu.
- **Yeni sağlayıcılar:** NVIDIA NIM (build.nvidia.com) ve Cloudflare Workers AI (yalnız Hesap kimliği ve API token girilir; modeller bağlam boyutu, araç ve akıl yürütme bilgisiyle listelenir). Hata kodları tek tek eşlendi; örneğin Cloudflare'in günlük ücretsiz nöronu (3036) bitince UTC gece yarısına kadar beklenir, "ücretli plan gerekli" (5035) hatasında başka modele geçilir.
- **Daha temiz sohbet:** modelin araç çağrıları arasında yazdığı metin, kaybolan bir cevap gibi değil, küçük bir çalışma notu olarak görünüyor.
- **Ajan ekipleri:** ayrı çağrılarla gönderilen parçalar tek ekipte çalışıyor. Aynı şekilde sürekli başarısız olan çağrı durduruluyor, böylece sonsuz döngü olmuyor.
- **Sızıntılar giderildi:**
  - Biten süreç kayıtları artık sınırlı.
  - Örtülen pencerede canlı sohbet artık donmuyor (olay kuyruğu sınırsız büyüyebiliyordu).
- **Test edildi:** sahte model paketleri ve gerçek modellerle (EVREN, OpenRouter, NVIDIA NIM, Cloudflare Workers AI, Groq; hata yolları Gemini 503 ve 402 kredi hatalarıyla canlı). Kapsam: sızıntı, darboğaz, paralel sohbet, çoklu model ekibi, modeller arası mesajlaşma, sıkıştırma, istem enjeksiyonu, iptal ve güvenlik senaryoları.

## v0.8 ile gelenler

- Model gerektiğinde aldığı **web sayfası ekran görüntüleri**; sohbette küçük resim, tıklayınca görüntüleyici.
- Eklerde **resim düzenleyici** (ok, yazı, şekil, silgi) ve dosya/klasörler için **sohbet geneli bırakma alanı**.
- Kadın/erkek etiketli, dile göre seçilen **doğal sesler** (edge-tts); emoji ve semboller okunmaz.
- **13 profesyonel yetenek ve ajan** (araştırmacı, karşılaştırıcı, yazar, prompt sihirbazı, yetenek ve ajan üretici, web araştırma/özet/rapor, web'den belgeye, makale, prompt, belge) ve **token tasarruflu araç setleri**; doğrulamalı `save_catalog` aracı.
- İş sürerken **en son mesaja in** düğmesi; 360 px telefona sığan mesaj kutusu; sıfır bulgulu düzen denetimi.
- **Varsayılanda yalnız Ollama açık**; anahtar kaydedilince sağlayıcı açılır. Uygulama her portta çalışır (`run.bat 8400`).

## v0.7

- Onay kartında **onaydan önce fark (diff)**; değişiklik onay beklerken adım satırı şimdiki zamanla görünür.
- **Model profilleri** ve her modelin API verisine dayanan gerçekçi **çaba ayarı** (yerel modellerde talimatla).
- Ayarlar sayfası, salt okunur/onay kuralları ve gizli depoda tokenlarla **MCP istemcisi** (stdio + Streamable HTTP).
- **Tree-sitter söz dizimi ağacı:** kesin semboller, kod haritası ve `impact` etki analizi.
- Bulut havuzunda **paralel ajan takımları** ve canlı **görev panosu**.
- **Ses ile yönetim:** sesli yanıt ve sesli komutlar (gönder, durdur, onayla, reddet, yeni sohbet).
- Ajan takımları için **takım içi mesajlaşma ve ortak görev listesi**; **Anthropic'te araçlarla genişletilmiş düşünme**.
- **Her yerde etkin dil:** düşünme, planlar, notlar, takım raporları ve uygulamanın kendi notları etkin dili izler (metinler dil dosyalarından gelir; yeni diller de alır).
- Düzeltmeler: python kabuğuna gönderilen betik çağrıları betik olarak çalışır (hata ayıklama döngüsü yok); yapılmadan "yaptım" denen düzenlemeler yakalanıp gerçekten yapılır; klasörü yazılmamış dosya bağlantıları doğru dosyayı açar; takım adımı üye adlarını gösterir (ham JSON yok); araç çağrısından önceki kısa notlar artık görünüp kaybolmaz; hata mesajla birlikte saklanır; ulaşılamayan sağlayıcı dakikalar yerine saniyeler içinde sonuçlanır.
- Otomatik geçişli çoklu model havuzu, ajan başına model, `ask_model`, 5 saatlik/haftalık kotalar; kısmi dosya düzenleme ve kod arama; proje hafızası (`AIIQ.md`); resim görüntüleyici ve uygulama içi tarayıcı; meşgul sağlayıcılar için yeniden deneme.
- Dar pencereye uyan düzen; daha hızlı model listesi (400 model: 92 → 0,5 ms), önbellekli sembol haritası ve büyük projelerde ~10 kat hızlı etki analizi.

v0.6: kesintisiz orkestrasyon, canlı yapılacaklar listesi, hedef modu, otomatik yetenek algılama, belge kartları ve önizleme, çizim ekranı.
