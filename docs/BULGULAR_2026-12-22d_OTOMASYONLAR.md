# Otomasyonlar: hata taraması ve geliştirme listesi (22 Aralık 2026)

Kapsam: `backend/app/workflows/`, `backend/app/notifier.py`, `frontend/src/components/WorkflowsView.jsx` ve otomasyon dosyaları ile bildirimlerinin geçtiği yerler. Numaralar önceki listelerden sürüyor.

İşaretler: `[ ]` açık, `[x]` kanıtla kapandı, `[~]` kısmen doğrulandı. Kanıtı olmayan maddenin üzeri çizilmez.

## A. Hatalar

- [x] Bulgu 288: Bir çalıştırmanın dosyası "file" ve "file (1)" adıyla, uzantısız iniyor; dosya bu yüzden açılmıyor.
  - Sebep: `/api/workflows/{id}/file` adresi, `download=true` yoksa dosyanın adını göndermiyor. Sayfadaki bağlantı da bunu istemiyor.
  - Çözüm: Dosya adı her zaman gönderilir. Sayfada "Aç" uygulamanın kendi görüntüleyicisini, "İndir" gerçek adla indirmeyi kullanır.
  - Kabul: İnen Word dosyasının adı ve uzantısı doğrudur, dosya açılır.
  - Kanıt: indirme yanıtı `report-2026-12-22.docx` adını taşıyor, belge uygulamada açıldı.
- [~] Bulgu 289: Otomasyon bildirimine tıklayınca bir şey olmuyor.
  - Sebep: Adres yalnız "Otomasyonlar" sayfasını gösteriyor. Sayfa zaten açıksa hiçbir şey değişmiyor. Uygulama içi bildirimin tıklanacak yeri yok.
  - Çözüm: Bildirim ilgili çalıştırmayı açar (Windows, telefon, uygulama içi). Dosya varsa "Dosyayı aç" düğmesi olur.
  - Kabul: Tıklama ilgili çalıştırmayı ve ürettiği dosyayı ekrana getirir.
  - Kanıt: uygulama içi bildirimin "Dosyayı aç" düğmesi ve bildirim adresi doğru çalıştırmayı ve dosyayı açtı. Windows ve telefon bildirimine gerçek tıklama denenmedi.
- [x] Bulgu 290: Dosya listesinde SVG için konsolda 415 hatası çıkıyor.
  - Sebep: Küçük resim SVG, GIF gibi türlerden de isteniyor; sunucu bunları küçültemeyince hata veriyor.
  - Çözüm: Sunucu küçültemediği resmin kendisini gönderir.
  - Kabul: `icon.svg` için hata çıkmaz, resim görünür.
  - Kanıt: `icon.svg` için yanıt 200, `image/svg+xml`.
- [x] Bulgu 291: Çalıştırma geçmişi okunmuyor: ham arama metni, ham Markdown ve ham JSON, dar bir panelde iç içe kaydırma kutularında.
  - Çözüm: Geçmiş kendi sekmesinde. Üstte sonuç (dosyalar, bağlantılar, hata), altta adımlar; çıktılar biçimli gösterilir.
  - Kabul: Ne üretildiği, nereye gittiği ve neyin bozulduğu ilk bakışta görülür.
  - Kanıt: eski ve yeni çalıştırmalar ekranda dosya, bağlantı, hata ve adımlarla görüldü (1280, 1440 ve 390 px).
- [x] Bulgu 292: Alandaki son değişiklik 0,6 saniye geçmeden başka akışa geçilirse kayboluyor. Kayıt başarısız olursa yeniden denenmiyor.
  - Çözüm: Sayfadan çıkarken bekleyen değişiklik hemen kaydedilir; başarısız kayıt yeniden denenir.
  - Kabul: Yazıp hemen başka akışa geçince değişiklik kalır.
  - Kanıt: ad yazılıp hemen başka otomasyona geçildi, yeni ad kaldı.
- [x] Bulgu 293: Zamanı gelen akış başlatılamazsa kullanıcı bunu öğrenmiyor; o turda sıradaki öteki akışlar da atlanıyor.
  - Çözüm: Başlayamayan çalıştırma geçmişe hata olarak yazılır ve bildirilir; ötekiler etkilenmez.
  - Kabul: Bozuk ve sağlam iki akış aynı anda gelince sağlam olan çalışır, bozuk olan geçmişte hatasıyla görünür.
  - Kanıt: bozuk ve sağlam akış aynı dakikada geldi: sağlam olan tamamlandı, bozuk olan geçmişte "fetch_url için 'url' gerekli" hatasıyla göründü.
- [x] Bulgu 294: Uygulama kapanırsa süren çalıştırma geçmişten kayboluyor. Süren çalıştırma geçmişte hiç görünmüyor.
  - Çözüm: Kayıt başta açılır, her adımda güncellenir; yarım kalan "uygulama kapandı" diye işaretlenir.
  - Kabul: Çalışırken kapatılan uygulama açılınca yarım çalıştırma geçmişte görünür.
  - Kanıt: onay beklerken kapatılan sunucu açılınca çalıştırma "Durduruldu" ve nedeniyle göründü. Açılış sırasında başlayan çalıştırmanın yanlış "durduruldu" yazılması da düzeltildi.
- [x] Bulgu 295: Sayfa yenilenince süren çalıştırmanın durumu ve bekleyen onay kartı kayboluyor; akış 10 dakika boşuna bekliyor.
  - Çözüm: Sayfa açılırken süren çalıştırmalar ve bekleyen onaylar sunucudan okunur. Listede "onay bekliyor" yazar.
  - Kabul: Onay beklerken sayfa yenilenir, kart yerinde durur ve çalışır.
  - Kanıt: onay beklerken sayfa yenilendi, onay çubuğu ve listedeki "Onayınızı bekliyor" yerindeydi; onaylanınca akış bitti.
- [x] Bulgu 296: Kapalı bildirim kanalı ya da kapalı "bildirim adımı" ayarı sessiz geçiliyor; bildirim gitmediği hâlde adım "bitti" diyor. Kanal sonucu adım çıktısına "desktop: ok" diye karışıyor.
  - Çözüm: Kanal sonuçları ayrı tutulur ve adıyla gösterilir (gönderildi, kapalı, hata). Hiçbir yere gitmediyse adım bunu açıkça yazar.
  - Kabul: Çıktı yalnız başlık ve metindir; kanallar ayrı görünür.
  - Kanıt: "Bilgisayar bildirimi · kapalı" ayrı rozet olarak görünüyor.
- [x] Bulgu 297: Çalışma hataları ve bazı uyarılar İngilizce ("Timed out after…", "step(s) failed", "This workflow is already running", cron hataları).
  - Çözüm: Sekiz dilde metin.
  - Kabul: Türkçe ekranda İngilizce otomasyon hatası kalmaz.
  - Kanıt: olmayan dosya adımında çalıştırma sayfası "Dosya ya da klasör bulunamadı" yazıyor; aracın kendi İngilizce metni altında ayrıntı olarak duruyor. Eksik alan uyarısı da formdaki adla yazıyor: "Belge oku: “Dosya yolu” boş."
- [x] Bulgu 298: Günlük zamanlama yalnız pazartesiyi seçince de "Her gün 09:00" yazıyor; cron ham hâliyle görünüyor (`cron 0 9 * * 1`).
  - Çözüm: Zamanlama cümleyle yazılır: "Her pazartesi 09:00".
  - Kabul: Listede, adımda ve ayarda aynı doğru cümle görünür.
  - Kanıt: "Her Pazartesi 09:00" ve "Hafta içi her gün 08:30" listede, adımda ve formda aynı.
- [x] Bulgu 299: Çalıştırma sonrası seçili adım belli olmuyor (durum rengi seçim çerçevesini gizliyor); listede seçili satırın anahtarı kayboluyor.
  - Çözüm: Seçim her durumda görünür; kapalı anahtarın kenarı belirgin.
  - Kabul: Yeşil adım seçilince seçim görünür.
  - Kanıt: tamamlanmış adımın seçimi ve kapalı anahtar görünüyor.
- [x] Bulgu 300: Koşuldaki "büyüktür / küçüktür" Türkçe sayıyı (1.250,50) ve içinde birden çok sayı olan metni okuyamıyor; koşul sessizce "hayır" oluyor.
  - Çözüm: Metindeki ilk sayı iki yazım biçiminde de okunur. Sayı yoksa adım hata verir.
  - Kabul: "1 USD = 1.250,50 TL" büyüktür 1000 sonucu "evet" olur.
  - Kanıt: "1 USD = 1.250,50 TL" büyüktür 1000 "evet" oldu (önce ilk sayı 1 okunuyordu; eşittirden sonraki sayı okunacak biçimde düzeltildi). "Kur 41,5" küçüktür "1.000" da doğru.
- [x] Bulgu 301: "Drive'a haftalık rapor" şablonunun araması tarih ve dil belirtmiyor; ilk kaynak "İstanbul Üniversitesi Hukuk Fakültesi" çıktı.
  - Çözüm: Şablon birkaç açık soru sorar (304 ile birlikte) ve rapor adımına konuyla ilgisiz kaynağı atlaması söylenir.
  - Kabul: Gerçek aramada ilk kaynaklar yapay zekâ haberidir.
  - Kanıt: gerçek aramada ilk sırada yapay zekâ haber sayfaları var; 24 kaynaktan biri konu dışıydı (DaVinci Resolve), rapor adımına ilgisizi atlaması söyleniyor.

## B. Tasarım

- [x] Bulgu 302: Üç ayrı başlatma yolu (Yeni, Şablonlar, Cümleden), boş ekran, telefonda sıkışık araç çubuğu ve sürekli duran ipucu satırı kafa karıştırıyor.
  - Çözüm: Tek "Yeni" penceresi (cümleyle anlat, şablon seç, boş başla). Editörde üç sekme: Adımlar, Çalıştırmalar, Ayarlar. Listede okunur zamanlama ve son durum.
  - Kabul: 390, 768, 1280 ve 1600 px'te, açık ve koyu temada, Arapçada taşma yok.
  - Kanıt: 390, 768, 1280, 1440 ve 1600 px, açık ve koyu tema ile Arapçada görüldü, taşma yok.
- [x] Bulgu 303: Adım seçimi ve formu teknik adlarla dolu (`web_search`, `path`, `string`); bir adımda 40'a yakın alan birden açılıyor.
  - Çözüm: Araçların okunur adı var. Formda gerekli alanlar önde, kalanlar "Diğer ayarlar" altında.
  - Kabul: Belge adımı ilk açılışta en çok altı alan gösterir.
  - Kanıt: belge adımı beş alanla açılıyor (ad, araç, tür, dosya yolu, içerik); kalanı "Diğer ayarlar" altında.

## C. Geliştirilecek adımlar

- [x] Bulgu 304: Araştır: birden çok soru (her satır bir soru) birlikte araştırılır, aynı sayfa iki kez okunmaz, kaynaklar kart olarak kaydedilir.
  - Kabul: Üç soruluk adım tek çıktı ve tekrarsız kaynak listesi verir.
  - Kanıt: üç soru 18 saniyede araştırıldı: tek çıktı, 24 kaynak, yinelenen yok.
- [x] Bulgu 305: Yapay zekâ: model yanıt vermezse havuzdaki başka modelle sürer; hangi modelin yazdığı görünür. Hazır görevler (özetle, rapor yaz, çevir, sınıflandır, veri çıkar).
  - Kabul: İlk model hata verince adım ikinciyle biter.
  - Kanıt: olmayan modele verilen adım, havuzdaki qwen4-35b-a3b ile bitti ve ikisi de adımda görünüyor.
- [~] Bulgu 306: Google adımları: "Drive'a yükle", "E-posta gönder", "Tabloya satır ekle". Adres ve JSON yazmak gerekmez.
  - Kabul: Üçü de birkaç alanla çalışır ve belgenin bağlantısını sonuçta gösterir.
  - Kanıt: üç adım taklit Google sunucusuyla çalıştı ve bağlantı gösterdi; gerçek hesaba yazılmadı.
- [x] Bulgu 307: Bildirim: dosya eklenebilir (Telegram, Discord); bildirim çalıştırmaya götürür.
  - Kabul: Dosya seçilen kanala ek olarak gider.
  - Kanıt: taklit Telegram ve Discord'a iki dosya gitti; gerçek hesaba gönderilmedi. Sınırı aşan dosya artık bütün mesajı durdurmuyor, mesajda "gönderilemeyecek kadar büyük" yazıyor.
- [x] Bulgu 308: Koşul: birden çok kural (hepsi ya da biri) ve "yapay zekâya sor".
  - Kabul: İki kural ve bir soru doğru dalı seçer.
  - Kanıt: yapay zekâ sorusu ile sayı kuralı birlikte doğru dalı seçti.
- [x] Bulgu 309: Zamanlama: "bir kez" ve "her ay" türleri; sıradaki üç çalışma zamanı formda görünür.
  - Kabul: Görünen saatler gerçek çalışma saatleridir; "bir kez" yalnız bir kez çalışır.
  - Kanıt: "bir kez" 02:46'da çalışıp kendini kapattı; "her ay" çalıştı, sıradaki 23 Ocak 2027 02:46.
- [x] Bulgu 310: Bekle: belirli saate kadar bekleme.
  - Kabul: Saat gelince akış sürer.
  - Kanıt: 65 saniye sonraki saate kadar bekledi, akış o dakikada sürdü.
- [x] Bulgu 311: Tek adımı dene: bir adım, önceki çalıştırmanın çıktılarıyla tek başına çalışır.
  - Kabul: Yalnız o adım çalışır, sonucu formda görünür.
  - Kanıt: "Bilgisayar durumu" adımı tek başına çalıştı, sonucu formda göründü.
- [x] Bulgu 312: Kaldığı yerden sür: hata veren çalıştırma, biten adımları yinelemeden hatalı adımdan devam eder.
  - Kabul: Araştırma ve yazım yeniden yapılmaz.
  - Kanıt: kesilen çalıştırma 3 saniyede bitti; araştırma, yazım ve Word yinelenmedi.
- [x] Bulgu 313: "Hata olursa devam et": önemsiz bir adım bozulunca akış durmaz, çalıştırma "uyarıyla bitti" görünür.
  - Kabul: Sonraki adımlar çalışır, sonuçta uyarı yazar.
  - Kanıt: olmayan dosya adımı bozuldu, sonraki adımlar çalıştı, sonuç "Uyarıyla tamamlandı".

## D. Çalışırken bulunanlar

- [x] Bulgu 314: 600 saniyeden uzun bekleme adımı her zaman süre aşımına düşüyordu. Beklemenin süre sınırı kaldırıldı; 640 saniyelik bekleme tam 640 saniyede hatasız bitti.
- [x] Bulgu 315: Gmail onay kartı postayı kodlanmış metin olarak gösteriyordu. Artık okunur; taklit Google ile kartta alıcı, konu ve metin açık okunuyor. Gerçek posta gönderilmedi.
- [x] Bulgu 316: Yapay zekâ adımı uzun sürünce hangi modelin beklendiği belli değildi. Kanıt: adımda "çalışıyor · qwen4-35b-a3b" ve geçen süre görünüyor.
- [x] Bulgu 317: Adım aramasında Enter bir şey yapmıyordu. İlk sonucu ekleyecek biçimde düzeltildi, "belge" yazıp Enter'a basınca "Belge oku" adımı eklendi.

## Kalan işler

- 289: Windows ve telefon bildirimine gerçek tıklama. Bunu yalnız kullanıcı deneyebilir.
- 306: Google adımları gerçek hesapta denenmedi; kullanıcının Drive'ına, postasına ve tablosuna izinsiz yazılmaz.

v1.7.0 ile yayımlandı. 23 Aralık'ın öteki işleri: [BULGULAR_2026-12-23.md](BULGULAR_2026-12-23.md).
