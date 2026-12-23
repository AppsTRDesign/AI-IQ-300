# İnternet adresi: Claude Duet ve diğer MCP programlarıyla AI IQ 300

## Kalıcı bağlantı

Ayarlar > MCP > Başka programlar > İnternet adresi ekranı bağlantıyı dört adımda kurar. Adresi Claude, Claude Desktop, Codex ve MCP destekleyen her program kullanabilir. Adresin yolu 20 Aralık 2026'da /duet/ yerine /connect/ oldu, eski yol yanıt vermez. Uzaktan kontrolün açık olması gerekmez.

- **Adres:** Uygulama 127.0.0.1 üzerinde ayrı bir sunucu açar, ngrok bu sunucuya https adresi verir. Yalnızca /connect/<64 haneli anahtar>/mcp ve tek tek dosyalar için /connect/file/<64 haneli bağlantı> ve bir işin canlı görünümü için /connect/live/<64 haneli bağlantı> yanıt verir, diğer bütün adresler 404 döner.
- **Erişim:** Salt okuma, standart veya tam. Varsayılan tam erişimdir, bağlantı kapalı gelir ve açılırken onay ister. Anahtar tek düğmeyle yenilenir, eski adres o anda geçersiz olur.
- **Dosyalar:** Araçların oluşturduğu her dosya cevabın sonunda tam yolu ve kendi indirme bağlantısıyla gelir, resimler görüntü olarak da gider. Bağlantı tek dosya içindir, 24 saat çalışır; bağlantı kapatılınca veya adres yenilenince geçersiz olur. Uygulama yeniden başlasa da çalışır. Ücretsiz ngrok adresi tarayıcıda ilk açılışta bir uyarı sayfası gösterir, "Visit Site" ile geçilir. Gömülü dosya (blob) gönderilmez, çünkü bunu reddeden istemciler bildirilmiştir. Duet'in bağlantıdan dosyayı kendisinin indirip indiremediği henüz gerçek hesapta denenmedi.
- **Değişen adres:** ngrok, adres verilmeden her açılışta rastgele bir ad veriyor (19 Aralık 2026, iki denemede iki ayrı ad). ngrok hesabındaki sabit adres ekrana bir kez yapıştırılırsa adres değişmez. Adresi hesaptan kendiliğinden okumak ayrı bir ngrok API anahtarı ister, bu yüzden yapılmadı.
- **Kartlar:** `send_file` ve belge araçları dosya kartı, `show_progress` canlı kart gösterir (MCP Apps). Kartın adresi içeriğinin özetini taşır, çünkü Claude bildiği adresin eski kopyasını gösteriyordu. Araç listesini de sakladığı için bu tek başına yetmez: kart, 1.5.5'ten beri sürümünü her cevapta karşılaştırır ve eskiyse yenisini kendisi alır. Cevap küçük tutulur; 110 KB önizlemeli cevapta kart hiç çıkmamıştı. Net sayfaları kart kendisi ister (`file_view`, `live_view`).
- **Kart sohbetin içinde:** Canlı kart sohbette açılır (`preferredDisplayMode: "inline"`). Karttaki düğmeler onu sohbetin yanına ya da küçük pencereye alır; yerini program belirler. ChatGPT'nin "Work" sohbetleri araç kartlarını çizmez, Codex sohbetleri çizer.
- **Canlı düşünceler:** Çalışan her modelin düşüncesinin sonu kartta akar. Claude, ChatGPT gibi bağlanan programın kendi düşüncesi bize gelmez; o, kendi sohbetinde görünür.
- **Ayarlar:** `app_settings` kullanıcının dilini, kurallarını, modellerini, hizmetlerini ve sınırlarını verir (`backend/app/mcp_prefs.py`). Her değer tek tek seçilmiştir; anahtar, parola ve özel adres gösterilmez.
- **Yerel bağlantı:** VS Code, Cursor ve Claude Desktop bu bilgisayarda aynı kartları, bağlantıları ve belge görünümünü kullanır.
- **Görev verilen modeller:** `ask_model`, `ask_models` ve `team` ile çağrılan havuz modelleri, yerel modeller ve CLI ajanları bağlantının araçlarını onun erişim düzeyiyle kullanır. Başka modele iş devretme araçları onlara verilmez. CLI ajanları kendi araçlarını da kullanmaya devam eder. Salt okuma düzeyinde hepsi okuma araçlarını alır; CLI ajanları orada kendi okuma modunda çalışır, dosya yazmaz.
- **Uzun işler:** Claude bir çağrıyı 240 saniyede keser. 200 saniyeyi geçen iş sürer, cevabı `task_result` ile alınır.
- **Klasörler:** Her program MCP klasöründe kendi adıyla bir klasör, her konuşma onun içinde ayrı bir klasör kullanır (`backend/app/mcp_spaces.py`, araç `open_folder`). Claude hesabının bütün parçaları "Claude" adıyla görünür.
- **Değişiklikleri fark etme:** Adres 10 dakikada bir Claude-User adıyla denetlenir. Claude'un bu sürümün yanıtlayamadığı bir isteği, ardından bir dakika içinde başarılı bir istek gelmezse ekranda ve bildirimle gösterilir.
- **Duyurular:** Bağlantıdan anlaşılamayan haberler docs/duet-notice.json dosyasından günde bir kez okunur. Dosya GitHub'daki main dalında yayımlanınca çalışır. Bir duyuru şöyle yazılır: {"id": "2027-01", "until": "1.7.0", "text": {"tr": "…", "en": "…"}, "url": "https://…"}. until, duyuruya artık ihtiyaç duymayan ilk sürümdür.

**Doğrulama:** 19 Aralık 2026, 19:58. Duet kalıcı bağlantıdan `system_info` aracını çağırdı ve işletim sistemini doğru yazdı.

**Duet'i model olarak seçmek ve kredisini okumak:** 19 Aralık 2026'da Anthropic'in yardım sayfalarında Duet'e dışarıdan mesaj göndermek veya krediyi okumak için bir API, webhook ya da komut bulunamadı. [Tüketici koşulları](https://www.anthropic.com/legal/consumer-terms) API anahtarı veya açık izin dışında otomatik erişimi yasaklıyor. Bu yüzden uygulamaya Duet modeli veya kredi göstergesi eklenmedi. Kredi claude.ai > Ayarlar > Kullanım sayfasında görünür.

## Neden ngrok

Ücretsiz Cloudflare hızlı tüneli (trycloudflare.com), `Claude-User` ve `ClaudeBot` adıyla gelen istekleri 403 "Your request was blocked." yanıtıyla kesiyor. İstek bilgisayara ulaşmıyor, aynı istek başka istemci adlarıyla 200 alıyor (19 Aralık 2026). Ücretsiz ngrok adresi bütün adımları geçti.

ngrok, bilgisayardaki kendi ayar dosyasında bir token varsa `NGROK_AUTHTOKEN` değişkenini kullanmıyor (3.39.11). Uygulama bu yüzden ekrana yapıştırılan token'ı, içinde token olmayan ayrı bir ayar dosyasıyla kullanır. Token reddedilirse ngrok'un bu bilgisayardaki kendi girişini dener.
