# Güvenlik Politikası

[English](SECURITY.md) · **Türkçe** · [README](../README.tr.md)

AI IQ 300 bilgisayarınızda komut çalıştırır, dosya düzenler ve tarayıcı kullanır; bu yüzden güvenlik bildirimleri
ciddiye alınır.

## Desteklenen sürümler

Güvenlik düzeltmeleri yalnızca en yeni sürüme gelir. Bildirmeden önce lütfen güncelleyin.

| Sürüm | Destek |
|---|---|
| [En yeni sürüm](https://github.com/AppsTRDesign/AI-IQ-300/releases/latest) | ✅ |
| Eski sürümler | ❌ |

## Güvenlik açığı bildirme

**Güvenlik sorunları için lütfen herkese açık issue açmayın.**

1. GitHub'da özel olarak bildirin: [Security → Report a vulnerability](https://github.com/AppsTRDesign/AI-IQ-300/security/advisories/new).
2. Sorunu, etkilenen sürümü, yeniden oluşturma adımlarını ve bir saldırganın bununla ne yapabileceğini anlatın. Bir
   kavram kanıtı yardımcı olur; gerçek API anahtarları ya da başkalarının verilerini asla eklemeyin.
3. **7 gün** içinde yanıt alırsınız. Doğrulanan sorun en kısa sürede yeni bir sürümle düzeltilir; aksini istemezseniz
   adınız sürüm notlarında anılır.

## Kapsama girenler

- İzin modunu (Onay iste / Benim için onayla / Tam erişim) ya da yıkıcı komut çitini atlayan komutlar, dosya yazımları veya
  ağ çağrıları.
- Bir web sayfasının, belgenin, MCP sunucusunun ya da model çıktısının kullanıcının onaylamadığı bir şeyi
  çalıştırtabilmesi (onayı aşan prompt injection).
- API anahtarlarının, jetonların ya da uzaktan kontrol eşleşmesinin `data/` dışına sızması (kayıtlara, sohbete,
  dışa aktarımlara, sürüm zip'lerine ya da ağa).
- Uzaktan kontrol sunucusunun (telefon eşleştirme) hiç eşleşmemiş bir cihazı kabul etmesi.
- Dosya araçlarıyla görev klasörünün dışına çıkılabilmesi (path traversal).

## Kapsam dışı

- Tam erişim modunda kendinizin onayladığı her şey: bu mod sormadan çalışmak için vardır.
- Bir modelin yazdıkları ya da söyledikleri (yanlış cevaplar, retler); bunları normal hata olarak bildirin.
- Üçüncü taraf servislerdeki, modellerdeki ya da MCP sunucularındaki sorunlar; bunları sahiplerine bildirin.

## Uygulama sizi nasıl korur

- Her şey yerelde çalışır; API anahtarları bilgisayarınızda `data/secrets.json` içinde kalır ve ait oldukları
  sağlayıcı dışında hiçbir yere gönderilmez.
- Üç izin modu, yıkıcı komutlar için bir çit ve kısıtlı ortamda çalışan alt süreçler.
- Uygulama yalnızca bu bilgisayarın kendi adlarına ve izin verdiğiniz adreslere yanıt verir; sohbetteki bir HTML ya da
  SVG dosyası uygulamadan yalıtılmış gösterilir.
- Uzaktan kontrol yalnızca QR kodla eşleştirilmiş cihazlarla çalışır; her eşleşme geri alınabilir.
- `data/`, `chat/` ve `workspace/` hiçbir sürüme dahil edilmez.
