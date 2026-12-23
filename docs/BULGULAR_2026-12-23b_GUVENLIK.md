# Bulgular 2026-12-23b: güvenlik taraması

Kapsam: GitHub'da ilk kez açılan CodeQL taraması (311 uyarı) ve Dependabot (23 uyarı). Uyarılar koda bakılarak ayrıldı; gerçek olanlar test sunucusunda denendi.

Tehdit modeli: Uygulama yalnız bu bilgisayarda (127.0.0.1) dinler ve kullanıcının kendi yetkisiyle çalışır. Kullanıcının kendisi zaten her dosyayı açabilir, her komutu çalıştırabilir. Gerçek açık, **başka birinin** (yabancı bir web sitesi, internetten inen bir dosya, dışarıdan gelen bir metin) bu yetkiyi kullanabilmesidir.

Durum: v1.7.2 ile düzeltildi, 1.113 test geçti.

İşaretler: `[x]` kanıtla kapandı, `[~]` kısmen doğrulandı, `[ ]` açık.

## A. Gerçek açıklar

- [x] Bulgu 340: Yabancı bir site, adını bu bilgisayara yönlendirerek (DNS rebinding) uygulamanın verisini okuyabiliyordu.
  - Sebep: `origin_guard` yalnız `Origin` başlığına bakıyordu. Tarayıcı aynı adresten yapılan GET isteğinde bu başlığı göndermez; `Host` hiç denetlenmiyordu. Ayrıca `mcp_server.allowed_request` kaynağı "ile başlıyor" diye karşılaştırıyordu (`http://localhost.evil.com` geçiyordu; anahtar yine de gerekiyordu).
  - Çözüm: `/api` yalnız bu bilgisayarın adlarına (127.0.0.1, localhost, [::1]) ya da Ayarlar'daki izinli adreslere yanıt verir. Başka bir sitenin arka planda yaptığı istek de reddedilir; oturum açma dönüşleri çalışmaya devam eder. MCP kaynağı tam ad olarak karşılaştırılır.
  - Kabul: `Host: evil.example` ile `/api/settings` 403 verir. Uygulama, telefon bağlantısı ve oturum açma dönüşleri değişmez.
  - Kanıt: `Host: evil.example` önce 200, şimdi 403. Başka sitenin arka plan isteği 403, oturum açma dönüşü 200. Uygulama 127.0.0.1, localhost ve [::1] ile açılıyor; telefon bağlantısının mevcut testleri geçti (gerçek telefonla denenmedi).
- [x] Bulgu 341: Sohbet klasöründeki bir HTML ya da SVG dosyası uygulamanın kendi adresinden açılınca uygulamaya komut verebiliyordu.
  - Sebep: `/fs/raw`, `/upload/raw` ve otomasyon dosyaları tarayıcıya korumasız gönderiliyordu. İnternetten inen bir SVG yeni sekmede açılırsa içindeki betik uygulamanın bütün yetkisini alıyordu (komut çalıştırma dahil).
  - Çözüm: Bu türler yalıtılmış (`Content-Security-Policy: sandbox`) gönderilir ve hiçbir dosyanın türü tahmin edilmez (`nosniff`). Önizleme zaten ayrı adreste çalışıyor, değişmez.
  - Kabul: İki dosyanın da betiği proje oluşturamaz. SVG resim olarak ve HTML önizlemede görünmeye devam eder.
  - Kanıt: Gerçek tarayıcıda önce iki dosya da proje oluşturdu, şimdi ikisi de engellendi. SVG sohbette resim olarak, HTML önizlemede görünüyor.
- [x] Bulgu 342: Kötü hazırlanmış bir metin uygulamayı dondurabiliyordu.
  - Sebep: Beş düzenli ifade bazı metinlerde katlanarak yavaşlıyor: App Factory'nin README'den başlatma komutu araması, beceri deposu adresi, model çıktısındaki araç alanları, bellek içe aktarmada başlıklar, otomasyon sayfasında gönderim sonucu.
  - Çözüm: İfadeler tek yoldan eşleşecek biçimde yazılır; bulduğu sonuç aynı kalır.
  - Kabul: Aynı metinler 100 ms altında biter; normal örneklerde sonuç değişmez.
  - Kanıt: İki metin 10 saniyede bitmiyor, biri 9,9 saniye sürüyordu; şimdi hepsi 10 ms altında. Eski ve yeni ifade normal komutlarda aynı sonucu verdi.
- [x] Bulgu 343: Arayüz paketlerinde bilinen açıklar var.
  - Sebep: `jspdf`, `exceljs`, `pptxgenjs`, `mathjs`, `echarts` ve `zod` listede duruyordu ama hiçbir yerde kullanılmıyordu; uyarıların çoğu bunlardan. `sharp` ve `dompurify` eskiydi.
  - Çözüm: Kullanılmayan altı paket kaldırılır, `sharp` ve `dompurify` güncellenir.
  - Kabul: `npm audit` yalnız gerekçesi yazılı olanı gösterir; arayüz derlenir, sohbet, formül ve diyagram görünür.
  - Kanıt: Dependabot'un 23 uyarısından yalnız düşük önemdeki `katex` kalıyor (gerekçesi B bölümünde). Arayüz derlendi; formül, diyagram, tablo ve resim konsol hatası olmadan göründü. `sharp` 0.35.6 ile resim üretildi.
- [x] Bulgu 344: GitHub test iş akışı gerekenden geniş yetkiyle çalışıyordu.
  - Çözüm: `ci.yml` yalnız okuma yetkisi alır.
  - Kanıt: v1.7.2 gönderildi, testler okuma yetkisiyle geçti ve CodeQL uyarıyı kapattı.
- [x] Bulgu 345: Çok uzun boşluk ya da satır dizisi olan metinler 13 yerde uygulamayı yavaşlatıyordu (v1.7.2'den sonra bulundu).
  - Sebep: 342'deki ölçümde komut çalıştırma ifadeleri hata verip ölçülmeden geçmişti. Yeniden ölçünce, 20 bin karakterlik böyle bir metnin konuşma ayırmada 9,8, komut denetiminde 4,2, diğerlerinde 0,1–1,5 saniye sürdüğü görüldü.
  - Çözüm: `shell_tools`, `voice/render`, `memory`, `memory_import`, `mcp_extras`, `duet` ve `history` içindeki ifadeler tek yoldan eşleşir. Ayrıca bellek listesinde açıklaması olmayan bir satır artık bir sonrakini yutmuyor.
  - Kabul: Aynı metinler 10 ms altında biter; normal metinlerde sonuç değişmez.
  - Kanıt: Hepsi 3 ms ve altında. Eski ve yeni sonuç normal örneklerde aynı (yalnız düzeltilen bellek satırı farklı), 1.113 test geçti. v1.7.3 ile yayımlandı. GitHub taraması 8 yeri yine uyarıyor; taramanın kendi örnek metinleri yeniden ölçüldü, en uzunu 4 ms. Yanlış alarm olarak kapatıldılar.
- [~] Bulgu 346: Model çıktısındaki araç alanları okunurken tek satırda binlerce `{` olursa yaklaşık 0,25 saniye sürüyor (`stream_parser.ATTR`).
  - Durum: Etkisi küçük; ayrıştırıcıyı değiştirmek riskli olduğundan olduğu gibi bırakıldı. GitHub'daki uyarısı açık.

## B. İncelendi, açık değil

- Dosya yolu (192), SQL (14), komut (2), adres isteği (4): Bu yerlere yalnız uygulamanın kendi sayfası ya da eşlenmiş telefon ulaşır. Kimlikler ve adlar kalıpla denetleniyor, tablo ve sütun adları tırnaklanıyor ve gerçek listeyle karşılaştırılıyor. 340 ve 341 kapanınca başkası da ulaşamaz.
- Adres içinde ad arama (28): Yalnız sağlayıcının özelliklerini seçer; anahtar göndermeye karar vermez.
- Hata metni gösterme (17): Kullanıcının kendi ekranındaki hata açıklamaları, bilerek gösteriliyor.
- Uygulama içi tarayıcı (6): Yazılan adres her zaman http(s) yapılır; `javascript:` çalışmaz.
- Şablon önizleme, çerçeve aktarıcı, ses günlüğü, betik etiketi arayan ifadeler, uzaktan erişim portu: Metin kaçırılıyor, ayrı adreste çalışıyor ya da eşleme gerektiriyor.
- Anahtar dosyası: `secrets.json` şifreli yazılıyor. `wsl_env.json` yalnız kullanıcının kendi WSL veritabanının parolasını tutar, zip'e ve GitHub'a girmez.
- `katex` (düşük): Yalnız sayfada önceden başka bir açık varsa işe yarar; `trust` seçeneği kapalı. Düzeltilmiş sürüm, kullandığımız `rehype-katex` ve `mermaid` ile uyumlu görünmüyordu. Sonradan denendi ve yükseltildi (bulgu 378).
