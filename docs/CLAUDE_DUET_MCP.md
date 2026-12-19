# Claude Duet ile AI IQ 300

## Kalıcı bağlantı

Ayarlar > MCP > AI IQ 300 MCP > Claude Duet ekranı bağlantıyı beş adımda kurar. Uzaktan kontrolün açık olması gerekmez.

- **Adres:** Uygulama 127.0.0.1 üzerinde ayrı bir sunucu açar, ngrok bu sunucuya https adresi verir. Yalnızca /duet/<64 haneli anahtar>/mcp yanıt verir, diğer bütün adresler 404 döner.
- **Erişim:** Salt okuma, standart veya tam. Varsayılan tam erişimdir, bağlantı kapalı gelir ve açılırken onay ister. Anahtar tek düğmeyle yenilenir, eski adres o anda geçersiz olur.
- **Değişen adres:** ngrok her açılışta yeni bir adres verebilir. ngrok hesabındaki sabit adres ekrana yazılırsa adres değişmez.
- **Değişiklikleri fark etme:** Adres 10 dakikada bir Claude-User adıyla denetlenir. Claude'un bu sürümün yanıtlayamadığı bir isteği, ardından bir dakika içinde başarılı bir istek gelmezse ekranda ve bildirimle gösterilir.
- **Duyurular:** Bağlantıdan anlaşılamayan haberler docs/duet-notice.json dosyasından günde bir kez okunur. Dosya GitHub'daki main dalında yayımlanınca çalışır. Bir duyuru şöyle yazılır: {"id": "2027-01", "until": "1.7.0", "text": {"tr": "…", "en": "…"}, "url": "https://…"}. until, duyuruya artık ihtiyaç duymayan ilk sürümdür.

**Doğrulama:** 19 Aralık 2026, 19:58. Duet kalıcı bağlantıdan `system_info` aracını çağırdı ve işletim sistemini doğru yazdı.

**Duet'i model olarak seçmek ve kredisini okumak:** 19 Aralık 2026'da Anthropic'in yardım sayfalarında Duet'e dışarıdan mesaj göndermek veya krediyi okumak için bir API, webhook ya da komut bulunamadı. [Tüketici koşulları](https://www.anthropic.com/legal/consumer-terms) API anahtarı veya açık izin dışında otomatik erişimi yasaklıyor. Bu yüzden uygulamaya Duet modeli veya kredi göstergesi eklenmedi. Kredi claude.ai > Ayarlar > Kullanım sayfasında görünür.

## Neden ngrok

Ücretsiz Cloudflare hızlı tüneli (trycloudflare.com), `Claude-User` ve `ClaudeBot` adıyla gelen istekleri 403 "Your request was blocked." yanıtıyla kesiyor. İstek bilgisayara ulaşmıyor, aynı istek başka istemci adlarıyla 200 alıyor (19 Aralık 2026). Ücretsiz ngrok adresi bütün adımları geçti.

ngrok, bilgisayardaki kendi ayar dosyasında bir token varsa `NGROK_AUTHTOKEN` değişkenini kullanmıyor (3.39.11). Uygulama bu yüzden ekrana yapıştırılan token'ı, içinde token olmayan ayrı bir ayar dosyasıyla kullanır. Token reddedilirse ngrok'un bu bilgisayardaki kendi girişini dener.
