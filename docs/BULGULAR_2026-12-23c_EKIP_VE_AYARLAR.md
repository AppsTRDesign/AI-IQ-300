# Bulgular 2026-12-23c: takım akışı, kotalar, performans, MCP kartları, yardımcı modeller

Kaynak: kullanıcının kendi takım koşusu (23 Aralık 14:54, dört üye: 120B, qwen 35B, Codex, Antigravity) ve ekran görüntüleri.

İşaretler: `[x]` kanıtla kapandı, `[~]` kısmen doğrulandı, `[ ]` açık.

## A. Takım

- [x] Bulgu 364: İşini bitirip görevini işaretleyen üye, raporunu yazana kadar kendisini bekleyenleri durduruyor.
  - Sebep: Bekleyen parçalar `_member` tamamen dönünce açılıyordu. 2. üye dosyasını yazdıktan sonra mesaj, görev işareti ve rapor için ayrı ayrı model turu harcadı (qwen'de tur başına 60–80 saniye). Codex 3–4 dakika boşuna bekledi.
  - Çözüm: Kendi görevini bitmiş işaretleyen üyeyi bekleyenler o anda başlar. Rapor aynı çağrıda verilebilir ve üye ek tur harcamadan biter. Üyeye, raporunun takıma kendiliğinden ulaştığı söylenir. İşaretten sonra sağlayıcı hata verirse parça bitmiş sayılır.
  - Kabul: Gerçek koşuda bekleyen parça, görev işaretlendikten sonra 2 saniye içinde başlar.
  - Kanıt: Gerçek koşu, 23.12: MCP takımında 120B görevini raporuyla birlikte işaretledi (18 sn, ek tur yok), bekleyen Claude üyesi aynı anda başladı (bitiş ve başlangıç damgası 1798029770,998). Sohbet takımında ve üç CLI'lı MCP takımında da bekleyen parça aynı saniyede başladı. Raporu sonradan yazan üye durumu gerçek koşuda çıkmadı; kart görünümü örnek veriyle denendi.
- [x] Bulgu 365: Codex, Claude Code ve Antigravity üyeleri takıma mesaj gönderemiyor, ortak görev listesini kullanamıyor.
  - Sebep: `team_message` ve `team_tasks` yalnız havuz modellerine veriliyordu. 3. üyenin (Codex) mesaj göndermemesi bundan.
  - Çözüm: İki araç köprü üzerinden bu programlara da verilir. Mesaj göndermeden biten üyenin kısa sonucu takım mesajlarına uygulama tarafından eklenir.
  - Kabul: Gerçek koşuda bir CLI üyesinin mesajı panoda görünür.
  - Kanıt: Gerçek koşu, 23.12: Claude Code üyesi `team_message` ile Fatura üyesine imzaları yazdı, mesaj canlı kartta göründü. Mesaj göndermeyen üyelerin sonucu kendiliğinden eklendi.
- [x] Bulgu 366: Sırada bekleyen üyenin ortak görevi "çalışıyor" simgesiyle dönüyor.
  - Sebep: Bütün görevler baştan `in_progress` açılıyordu.
  - Çözüm: Görev, üyenin gerçek durumunu gösterir: bekliyor, çalışıyor, bitti, yapılamadı.
  - Kabul: Bekleyen üyenin görevinde dönen simge yoktur.
  - Kanıt: Gerçek koşu, 23.12: bekleyen parça `waiting`, başlayınca `in_progress`, bitince `done` oldu.

## B. Ayarlar

- [x] Bulgu 367: Kotalarda bütün sağlayıcılar tek kartta bitişik.
  - Çözüm: Her sağlayıcı kendi kutusunda; "Sınır koy ve modellere göre gör" o kutunun altında.
  - Kabul: 1366 ve 390 genişlikte kutular ayrı, taşma yok.
  - Kanıt: 1366 ve 390 genişlikte ekran görüntüsü: Ollama, NVIDIA, Evren ve abonelikler ayrı kutularda, sınır satırı kutunun altında, yatay taşma 0.
- [x] Bulgu 368: Model performansı Modeller sayfasının dibinde kapalı bir satırda, 12 sütunlu sıkışık bir tabloda.
  - Çözüm: Ayarlar'da kendi sayfası. Üstte işe göre en iyi modeller, altında her model için kısa bir satır; açılınca iş türüne göre notlar, hız, güvenilirlik, token ve son işler (nerede, hangi rolde, sonucu).
  - Kabul: Sohbet, takım ve danışma işleri ayrı görünür; telefonda okunur.
  - Kanıt: Ayarlar > Model performansı, gerçek takım verisiyle 1366 ve 390 genişlikte denendi: Takım süzgeci, son işler, rol ve sonuç görünüyor; konsol hatası yok.

## C. Notların kullanılması

- [x] Bulgu 369: Ölçülen notları yalnız çoklu ajan kipindeki lider görüyor.
  - Sebep: Model listesi (`roster`) ve MCP'deki havuz listesi yalnız etiketleri yazıyordu.
  - Çözüm: Notlar yerel, bulut ve CLI ana modellerin listesine ve MCP araç açıklamalarına girer. Önbellek bozulmasın diye beşe yuvarlanır.
  - Kabul: Üç tür ana modelin isteminde ve yerel ile internet MCP bağlantısının araç listesinde notlar vardır.
  - Kanıt: Gemma (yerel), 550B (bulut) ve Codex için üretilen istemlerin üçünde de notlar var. MCP `team` açıklaması notları taşıyor.
- [x] Bulgu 370: MCP'de takım ve performans eksik.
  - Sebep: `team` açıklaması hâlâ yalnız aşamalardan söz ediyordu; `after` ve `kind` anlatılmıyordu. Performans yalnız uzun `list_models` metninin içindeydi, takım sonuçları hiç yoktu.
  - Çözüm: Açıklama yenilenir. `model_performance` aracı eklenir: işe göre sıralama, tek modelin ayrıntısı, son takım işleri.
  - Kabul: Araç yerel ve internet bağlantısında listelenir ve gerçek veriyi verir.
  - Kanıt: MCP istemcisiyle 66 araç listelendi, `model_performance` gerçek notları verdi. İnternet bağlantısı aynı listeyi (`tool_names`) kullanır; kullanıcının tüneli üzerinden ayrıca denenmedi.

## D. MCP kartları

- [x] Bulgu 371: Canlı kart takımı eksik ve yer yer yanlış gösteriyor.
  - Sebep: Atlanan üye hata gibi görünüyordu; işin türü, kimi beklediği, token, takım mesajları ve görevler karta hiç gitmiyordu. Yeniden başlatmada bu alanlar kaydedilmiyordu.
  - Çözüm: Bu alanlar karta eklenir, kaydedilir; atlanan ve bekleyen üyenin kendi işareti olur.
  - Kabul: Gerçek bir MCP takım çağrısında kart sırayı, bekleneni, mesajları ve tokeni gösterir; dar pencerede taşmaz.
  - Kanıt: Gerçek MCP takımı (Claude, Antigravity, Codex; 1 dk 23 sn) canlı izlendi: tür, token, beklenen, mesajlar göründü. Yeniden başlatmadan sonra aynı veri geldi. Hata, atlanan ve bekleyen durumlar örnek veriyle 900, 390 ve 320 genişlikte çizildi; taşma 0, hata 0.

## E. Yardımcı modeller

- [x] Bulgu 372: "Yedek model" ve "görsel modeli" ayarları çoklu modelle çakışıyor ve boşken işe yaramıyor.
  - Sebep: Kullanıcıda yedek açık ama seçili model yok: hiçbir şey yapmıyor. Görsel modeli boşken havuzda resim gören model olsa bile kullanılmıyor.
  - Çözüm: İkisi de kendiliğinden çalışır. Resim görmeyen modele, seçili görsel modeli yoksa havuzdaki resim gören model yardım eder. Yedek sırası tektir: seçili yedek, sonra havuz. Ayarda "Otomatik" yazar.
  - Kabul: Görsel modeli boşken resim görmeyen bir model, ekteki resmi havuzdaki model sayesinde doğru anlatır.
  - Kanıt: Seçili görsel modeli yokken qwen 35B için havuzdaki `qwen3-vl-30b` üç şekli, renklerini ve sırasını 3,7 sn'de doğru anlattı. Aynı gün NVIDIA'nın görsel girişi 503 ("content safety screening") verdiği için 120B VL ile denenemedi. Yerel model için yardımcı boş döner.

## F. Koşular sırasında bulunanlar

- [x] Bulgu 373: Telefonda görev çalışırken durdurma düğmesi ekranın dışına taşıyor.
  - Sebep: Sohbetin yeri düğmesi eklenince mesaj kutusunun altındaki satır 390 pikselden genişledi.
  - Çözüm: Dar satırda izin ve yer düğmelerinin okları gizlenir, model adı daha çok daralır.
  - Kabul: 430, 390 ve 360 genişlikte son düğme ekranın içinde.
  - Kanıt: Son düğmenin sağ kenarı 411, 371 ve 341.
- [x] Bulgu 374: Kodlama ajanlarının adımları kartta ham adla ("Run command", "Tool call") çıkıyor; Antigravity'nin yazdığı dosya üyenin dosyalarına girmiyor.
  - Sebep: Programların kendi araç adları çevrilmiyordu; `write_file` adı düzenleme çağrısı sayılmıyordu.
  - Çözüm: `mcp_live.CLI_TOOLS` adları uygulamanınkilere çevirir; `_EDIT_CALL` bu adları da tanır. Kendiliğinden eklenen mesajdan maliyet satırı ve dosya adresi çıkarılır.
  - Kabul: Adımlar kullanıcının dilinde, dosya üyenin kartında.
  - Kanıt: Gerçek MCP takımı: Antigravity'nin adımları "Dosya yazıldı selam.py" ve "Komut" diye göründü, `selam.py` dosyalarında, mesajda maliyet satırı yok.
- [x] Bulgu 375: Liderin cevabına giden takım mesajları, raporların başını yineliyor.
  - Çözüm: Kendiliğinden eklenen mesajlar yalnız kartta ve panoda durur, lidere giden metne girmez.
  - Kanıt: İkinci MCP takımının cevabında mesaj bölümü yok, raporlar tam.
- [x] Bulgu 376: Resimli istek "İstek reddedildi (400): multimodal processing is not enabled" ile bitiyor.
  - Sebep: Uygulama açıkken kaynak dosyalar değiştirildi, bellekteki eski `router` ile yeni `visual.py` karıştı (`vision_helper` hatası). Asıl eksik: resme bakılamayınca resim, görmediği bilinen modele yine de gönderiliyordu. Görev sırasında resim görmeyen bir modele geçilince de aynısı oluyordu.
  - Çözüm: Görmeyen modele resim hiçbir durumda gitmez. Yardımcı model hata verirse sıradaki, sonra uygulamanın kendi okuması devreye girer. Sunucu resmi reddederse aynı görev açıklamayla sürer.
  - Kabul: Görsel servis kapalıyken 550B ve 120B resimli soruyu yanıtlar.
  - Kanıt: 23.12, NVIDIA görsel girişi 503 verirken: 120B 11 sn'de, 550B 27 sn'de doğru yanıt (856).
- [x] Bulgu 377: Uygulamanın kendi resim okuması küçük ekran görüntülerinde sayıları atlıyor.
  - Sebep: Resim küçük haliyle okunuyordu ve satırlar sütun sütun geliyordu; 856 yerine "8" yanıtı çıktı.
  - Çözüm: Küçük resim 2–3 kat büyütülür (`docread.enlarge`), aynı yükseklikteki yazılar tek satır olur (`_rows`).
  - Kanıt: Aynı görüntüde "İstek | 856" okundu, 0,1 sn.

## G. v1.7.4'ten sonra

- [x] Bulgu 378: KaTeX 0.16.47 güvenlik uyarısı veriyor (Dependabot 19, düşük).
  - Sebep: Sayfada başka bir açık `Object.prototype`ı değiştirirse formüldeki tehlikeli bağlantı çizilebiliyor. Belge üreticisinin kendi KaTeX kopyası da aynı sürümdü, GitHub onu görmüyordu.
  - Çözüm: İkisi de 0.19.1. `overrides`, `rehype-katex` ve `mermaid`e aynı sürümü verir. 0.18'de CSS sınıf adları değiştiği için HTML belgelerinin stil bağlantısı artık paketteki sürümü kendisi okur (`docs_gen._katex_version`).
  - Kabul: Zayıflık denemesi yeni sürümde bağlantı üretmez; formüller sohbette ve belgelerde eskisi gibi görünür.
  - Kanıt: Deneme eskide `javascript:` bağlantısı üretti, yeni iki kopyada üretmedi. `npm audit` 0 uyarı. PDF ve Word çıktısı eskisiyle aynı boyutta, HTML belgesi, sohbet, düşünme kutusu, mesaj kutusu ve Mermaid tarayıcıda doğru. Belge testleri 239 geçti.
- [x] Bulgu 379: `$$` içindeki matris ve denklem takımları sohbette ham yazı olarak çıkıyor.
  - Sebep: `mathText.js`, zaten `$$` içinde duran `\begin{…}` bloğunu ikinci kez `$$` ile sarıyordu. Çok satırlı `$$\begin{…}` da açılış satırı sanılıyordu.
  - Çözüm: Dolarları olan formüle dokunulmaz; metni dolarla aynı satırda başlayan çok satırlı formül kendi satırlarına alınır.
  - Kabul: Matris, `cases`, `aligned`; tek satır, çok satır, liste içi ve yarım kalmış yazımlar doğru çizilir; para tutarları yazı kalır.
  - Kanıt: 20 yazım biçiminde eski kod 9 hatalı, yeni kod 0 hatalı. Tarayıcıda dört blok formül doğru.
