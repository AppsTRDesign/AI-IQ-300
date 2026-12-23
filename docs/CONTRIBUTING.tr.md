# AI IQ 300'e katkı

[English](CONTRIBUTING.md) · **Türkçe** · [README](../README.tr.md)

Yardımınız için teşekkürler. Hata bildirimleri, düzeltmeler, çeviriler, beceriler, ajanlar ve yeni sağlayıcılar
memnuniyetle karşılanır. Önce [Davranış Kuralları](CODE_OF_CONDUCT.tr.md) sayfasını okuyun; güvenlik sorunları herkese
açık issue ile değil [güvenlik politikası](SECURITY.tr.md) üzerinden bildirilir.

## Nasıl yardım edebilirsiniz

- **Hata bildirin:** *Bug report / Hata bildirimi* formuyla issue açın. Sürümü (Hakkında sayfası ya da `VERSION`), model
  ve sağlayıcıyı, ne yaptığınızı, ne beklediğinizi ve ne olduğunu yazın. `data/logs/` içindeki kayıtlar çok yardımcı
  olur; önce API anahtarlarını ve kişisel bilgileri silin.
- **Özellik önerin:** *Feature request / Özellik isteği* formunu kullanın; çözümden önce sorunu anlatın.
- **Çeviri yapın:** arayüz metinlerinin hepsi `languages/en.json` ve `languages/tr.json` içindedir. Yeni bir dil, aynı
  anahtarlarla yeni bir `languages/<kod>.json` dosyasıdır.
- **Beceri ya da ajan ekleyin:** beceriler `skills/`, ajanlar `agents/` içindeki Markdown dosyalarıdır. Var olan birini
  kopyalayın; baştaki bilgiler (`name`, `description`, `triggers`) ne zaman yükleneceğini belirler.
- **Kodu düzeltin:** açık bir issue seçin ya da yeni bir issue'da neyi değiştirmek istediğinizi yazın; böylece aynı iş
  iki kez yapılmaz.

## Geliştirme ortamı

Gereksinimler: Python 3.12, Node.js 20+ ve Git. Windows, Linux ve macOS desteklenir.

```bash
git clone https://github.com/AppsTRDesign/AI-IQ-300.git
cd AI-IQ-300
install.bat        # Windows  (Linux / macOS: ./install.sh)
run.bat            # Windows  (Linux / macOS: ./run.sh)  → http://localhost:8300
```

Arka uç çalışırken anında yenilenen ön yüz:

```bash
cd frontend
npm install
npm run dev
```

## Pull request açmadan önce

1. **Testler geçmeli:** `python -m pytest tests -q -p no:cacheprovider`. Testler geçici bir veri klasörü kullanır
   (`tests/conftest.py`), gerçek `data/` klasörünüze ve gerçek modellere asla dokunmaz; yeni testlerde de böyle kalsın.
2. **Ön yüz derlenmeli:** `cd frontend && npm run build`.
3. **Sürüm tutarlı olmalı:** `python set_version.py --check`. Pull request'te `VERSION` dosyasını değiştirmeyin;
   sürümü yöneticiler yayın sırasında belirler.
4. **İki dil:** her yeni arayüz metni, rehber sayfası ve README değişikliği İngilizce ve Türkçe olmalı. Ön yüzde
   `t("anahtar")` kullanın ve anahtarı iki dil dosyasına da ekleyin; metni koda gömmeyin. Her `X.md` dosyasının
   aynı başlıklara, sürüm bölümlerine, tablolara, kod bloklarına, görsellere ve bağlantılara sahip Türkçe ikizi
   `X.tr.md` vardır: `python check_docs.py` (CI de çalıştırır).
5. **Sürüm notları:** `CHANGELOG.md` ve `CHANGELOG.tr.md` dosyalarının en yeni bölümüne bir satır, teknik ayrıntıyı
   `PROJECT_STATE.md` / `PROJECT_STATE.tr.md` dosyalarına ekleyin.
6. **Gizli bilgi yok:** `data/`, `chat/`, `workspace/`, `.env` dosyalarını, API anahtarlarını ya da jetonları asla
   commit etmeyin.

CI her push ve pull request için aynı kontrolleri Windows'ta çalıştırır ([`ci.yml`](../.github/workflows/ci.yml)).

## Kod stili

- Python: işe yaradığı yerde tür ipuçları, kısa fonksiyonlar, *neden*i anlatan yorumlar. Araç sonuçları her modelin
  anlaması için sade İngilizce kalır; kullanıcıya görünen metinler dil dosyalarından gelir.
- React: fonksiyon bileşenleri, Tailwind sınıfları ve tema değişkenleri (`bg-elev`, `text-muted`, ...), uygulamanın
  kendi `Select`, `Modal` ve `Button` bileşenleri. Her ekran telefonda, açık ve koyu temada çalışmalı.
- Değişikliği odaklı tutun: pull request başına bir düzeltme ya da özellik, onsuz başarısız olan bir testle birlikte.

## Commit mesajları

Emir kipinde kısa bir özet satırı ("Fix the MCP tool picker"), boş bir satır, ardından neyin neden değiştiği.

## Lisans

Katkıda bulunarak katkınızın projenin [MIT lisansı](../LICENSE) altında yayımlanmasını kabul etmiş olursunuz.
