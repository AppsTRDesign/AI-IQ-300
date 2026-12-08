# Orkestratör için nihai onarım planı · 7 Aralık 2026

**İlk onarım hedefi:** Belge aracının son PDF ve DOCX sürümleri için verdiği sonuç, TODO kartı, sohbetin son mesajı ve devam düğmesi aynı teslim durumunu göstermeli. Bir HTML dosyasının belge kaynağı olarak kullanılması göreve web sitesi testi eklememeli.

Bu belge, [6–7 Aralık teşhis ve uygulama geçmişini](ORKESTRATOR_TESHIS_VE_PLAN.md) ve [kelime tabanlı karar envanterini](ORCHESTRATOR_AUDIT.md) günceller. Eski belgelerdeki tarihli sayılar ve deneyler korunur. Üzeri çizilen satırlar uygulanan dar kapsamlı değişikliklerdir. Açık satırların kapanması için aşağıdaki kabul koşulları gerekir.

## Yeni belgelerde gözlenenler

| Kayıt | Gözlenen olay | Onarım açısından anlamı |
|---|---|---|
| 17.41 · 59 adım, 30 dk 45 sn | PDF ve DOCX çağrılarında `template=report` iki kez reddedildi. İlk DOCX geri okumasında kaynaktaki bazı metinler bulunamadı. Kaynak düzenlendi, son PDF ve DOCX geri okuması PASS verdi. Son yanıt hâlâ “açık yapılacaklar (1/5): DOCX raporunu oluştur” dedi. | İlk DOCX içerik uyarısı anlamlıydı. Hatalı sonucun kanıtı, düzeltme sonrası PASS ile açık TODO arasındaki çelişki. İlk FAIL korunmalı, güncel dosyanın son durumu PASS olmalı. |
| Aynı olayın ekranları | Kartta 5/5 görünüyor. PDF “doğrulanmadı”, DOCX “eskidi”, genel rapor doğrulaması “doğrulandı”. İki belge ve kaynak HTML dosya listesinde. Model neden sunucu başlatmayacağını açıklıyor. | Dört karar yolunu karşılaştır: oluşturma, dosya sürümünün doğrulanması, görev kapanışı, ön yüzün gösterdiği son olay. HTML’nin kaynak/teslim rolünü denetle. Etiketlerin hangi olay sırasında ayrıştığı henüz belirlenmedi. |
| 17.42 · 17 adım, 10 dk 46 sn | Aynı geçersiz şablon iki formatta denendi. Katalog listelendikten sonra PDF ve DOCX üretildi. İki geri okuma başarılı. Katalog sorgusu ve başarısız çağrılar da “Belge üretildi” başlığıyla gösterildi. | `layout=report` ile geçerli şablon kimliklerinin ayrımını çağrı şemasında incele. Katalog okuma, üretim girişimi ve başarılı üretim için ayrı olay başlığı kullan. 17.41’in kapanış hatası bu kayıtta gözlenmedi. |
| 17.41 kaynak denetimi | Sayısal değerler için kaynak uyarısı ve aynı README’ye farklı araçlarla tekrar erişim görülüyor. Model bazı sayıların donanım aracı çıktısında yer aldığını söylüyor. | Uyarıda örnek verilen sayıları gerçek araç sonucuyla eşleştir. Model açıklaması tek başına uyarının yanlışlığını kanıtlamaz. Aynı içeriğin niçin tekrar istendiğini incele. |

Kaynaklar: 17.41 adım kaydı (`steps-2026-12-07-17-41.md`) · 17.42 adım kaydı (`steps-2026-12-07-17-42.md`) · kullanıcının altı ekran görüntüsü (4 ve 5 aynı durumu gösteriyor).

## Önceki işlerden uygulanmış olanlar

- ~~Başarısız tarayıcı açılışını başarı sayma, kapalı tarayıcıya gözlem çağrısıyla boş pencere açma, yanlış motora ait araç adlarını önerme yollarına düzeltme.~~ İki motor arası geçiş ve ağ/etkileşim yeteneklerinin tam eşdeğerliği ayrı açık kalemdir.
- ~~Dosya yazımında etkisiz işlem, aynı adlı farklı yollar, belirsiz append hedefi ve bağımlılık dosyasının eski yokluk kaydı için düzeltmeler.~~ Proje genelinde her üretim yolunun aynı kanıtı kullandığı doğrulanmadı.
- ~~Serbest yanıtı topluca TODO’ya çeviren yolun ve dosya yolunu /skill sanan ayrıştırmanın düzeltilmesi.~~ Geçmiş raporun çevirisi dört modelde 3/3 geçti. Yeni görev, devam ve kesintiden dönüş zinciri açık.
- ~~Tarayıcı toplu işlemlerinde tamamlanan eylemlerin iki motordan yapılandırılmış taşınması.~~ Tıklamanın doğru sayfada istenen sonucu kanıtlayıp kanıtlamadığı ayrı kontrol gerektirir.
- ~~Görev sahipliğine göre test süreçlerini kapatma ve eski fitz içe aktarımını değiştirme.~~ WSL sunucusunun durduğu önceki koşuda gözlendi. İptal, çökme ve kullanıcıya açık bırakılması istenen sunucu yollarını koru.
- ~~Her model isteğinde pencere, kullanım ve dağılımı arayüze birlikte gönderme; yerel ara özet uzunluğunu ve sıklığını sınırlama.~~ Uzun görevde kapanış ve hız hâlâ açık.
- ~~Ledger kaydedilince açık bellek sekmelerini yenileme, sohbet değişince eski isteğin cevabını eleme.~~ Ön yüz derlendi; panelin akış sırasında görsel tutarlılığı açık.
- ~~Mağaza, çeviri ve tarayıcı kanıtları için önceki değerlendirmeler.~~ Tarihsel tam paket 843 geçti; son bellek/tarayıcı değişikliklerinde ilgili 42 test geçti. Bunlar yeni belge vakalarının geçtiğine kanıt oluşturmaz.

## Modellerde eldeki başlangıç ölçümleri

| Model | Çeviri | Mağaza | Açık sonuç |
|---|---|---|---|
| Cyber Coder | 3/3 | İki koşuda 7/7; ikisi de 904 sn zaman aşımı | Son TODO çağrısı 2/4 bildirdi. Bağımsız tarayıcı puanı motorun kayıt sırasında gördüğü kanıtla karıştırılmamalı. |
| Nemotron 3.5 Super 120B | 3/3 | 7/7, 51 sn | Belge ve uzun proje akışlarına genellenemez. |
| Nemotron Ultra 550B | 3/3 | 7/7, 159 sn | Yeni belge ekranları aynı model ailesinde doğrulama uyuşmazlığı gösteriyor. |
| EVREN Auto | 3/3 | İlk tur 4/7, 57 sn; revizyon sonrası 7/7, 21 sn | İlk turda toplam doğru, istenen salt sayısal biçim yanlıştı. Bir başarılı tekrar var. |

[Cyber Coder](../eval/reports/20261207-124525/report.md) · [Bulut](../eval/reports/20261207-125009/report.md) · [Revizyon sonrası](../eval/reports/20261207-131017/report.md). Yerel karşılaştırma modeli `cyber-coder-uncensored:latest`, depo `D:\OllamaModels`. Önceki GLM ölçümü ve kullanıcı CLI referansları [teşhis geçmişinde](ORKESTRATOR_TESHIS_VE_PLAN.md).

## Sıralı onarım listesi

**Tüm dosya türleri için karar:** Üretici aracın bildirdiği gerçek çıktı yolu, sürüm ve sonuç esas alınacak. Aynı gereksinimi tekrar ölçen veya görev dışı işe yönlendiren denetimler kaldırılacak. Dosyanın oluşması ile kullanıcının ayrıca istediği içerik ya da davranış kontrolü ayrı kaydedilecek. Birindeki eksiklik diğerini “üretilmedi” durumuna çevirmemeli.

**P0.2 uygulama notu:** Otomatik web ve çalıştırma denetimleri artık belge aracının kaydettiği kaynak/çıktı ilişkisini kullanıyor. Yalnız kaynak rolündeki değişiklikler denetim kapsamından çıkarıldı. 17.41 olayının yeniden oynatılması bekliyor.

| Sıra | İncelenecek karar ve planlanan düzeltme | Kapanış ölçütü |
|---|---|---|
| P0.1 · Belge kanıtı | 17.41’deki iki şablon hatası → ilk üretim → DOCX içerik hatası → kaynak düzeltmesi → son iki PASS → TODO → son yanıt olaylarını sırala. `make_doc` sonucu, `tooling._auto_todo`, kalıcı kayıt ve kartın dosya yolu/sürüm anahtarını karşılaştır. | İki son dosya da doğru maddeye bağlanır. Başka dosyaya yazmak PDF kanıtını eskitmez. Gerçek eksik içerikte yalnız etkilenen dosya açık kalır. |
| P0.2 · Gereksiz geri gönderme | Orkestratörde HTML yazımı, web testi, eksik çıktı ve açık TODO nedeniyle modele dönen her uyarıyı son kullanıcı isteği ve güncel kanıtla eşleştir. Belge kaynağı HTML, önizleme ve teslim edilen web uygulaması ayrı roller taşımalı. | 17.41 benzeri belge işi son PASS’tan sonra ek sunucu, tarayıcı veya belge üretim turuna sapmaz. Açıkça istenen bir site testinin eksikliği görünür kalır. |
| P0.3 · Görev kapanışı | Cyber izinde modelin bildirdiği 2/4 durumundan sonraki araçları ve özet sınırlarını takip et. TODO, Application Factory aşamaları, `answer_open_todos`, checkpoint ve “devam et” kararında gerçekleşen ilk ayrışmayı bul. | Gerçek eksik adım somut kanıtla açık kalır. Tamamlanan iş tek son durumla kapanır. Yeniden bağlantı veya devam komutu özet cümlelerinden yeni liste üretmez. |
| P0.4 · Şablon ve kullanıcıya gösterilen işlem | Şema, araç açıklaması ve katalogdaki şablon kimlikleri ile düzen adlarını karşılaştır. Başlıkları işlem türü ve çağrının sonucuna bağla. Aynı geçersiz seçimin ikinci biçimde tekrarlanmasını ilk hatadan toparlanma kapsamında ele al. | Geçerli şablon ya da şablonsuz üretim tek anlamlıdır. Katalog listeleme dosya üretmiş görünmez. Başarısız üretim başarı olarak etiketlenmez. |
| P1.1 · Dosya ve kaynak belleği | Planlanan, gözlenen, yazılan, okunan ve silinen dosyalar için gerçek yol ve sürümü izle. Kırpılmış bellek görünümü, dışarıdan değişen dosya, aynı adlı ek ve komutla oluşturulan dosya vakalarını kapsa. Kodda aynı ad/boyuttaki eki eski kopya sayabilen yol ve başarısız tekrar yazımında önceki TODO kanıtının kalabildiği dönüş bulunuyor. | Aynı boyutlu farklı içerik doğru okunur. Eksik yol için eski okuma/başarı kaydı kullanılmaz. Büyük projede bellekten düşen dosya güvenle yeniden bulunur. |
| P1.2 · İstek ve devam sınırı | Ekleri ve alıntıları görev verisi olarak taşı. Çeviri ve rapor incelemesinin içindeki dosya adları, sayfa sayıları ve komutları yeni teslim gereksinimine dönüştüren tüm yolları izle. | Proje → rapor çevirisi → projeye dön zincirinde çeviri dosya üretmez, eski görev ancak ilgili istekle devam eder. |
| P1.3 · Bellek ve sayaç | Aynı sohbet kimliğiyle Notlar, Ledger, çalışma belleği, gerçekten gönderilmiş istem ve bağlam sayacını tur başı/sıkıştırma/tur sonunda karşılaştır. | Yeni veri açık panelde görünür. Sayaçtaki %40 → %20 değişimi gerçek sıkıştırma veya sağlayıcı ölçümüyle açıklanabilir. Sohbet değişiminde eski veri görünmez. |
| P1.4 · Araç, komut, skill, MCP, ajan | Katalog → modele açılan şema → gerçek çağrı → sonuç → kurtarma zincirini motor ve sağlayıcı bazında çıkar. Native ve metin çağrıları, slash komutları, ajan devri, WSL sahipliği ve Factory aşamalarını kapsa. Cline karşılaştırmasındaki düzenleme biçimi, dar düzenleme, boş yazma, tekrarlı çağrı ve çıktı taşmasını mevcut kodla tek tek eşleştir. | Her vaat edilen eylemin erişilebilir aracı ve gerçek sonucu kayda geçer. Hatalı argümanı düzelten çağrı çalışır. Sonuç üretmeyen aynı çağrı döngüye girmez. |
| P1.5 · Dil bağımlı kararlar | Envanterde 34 dosyada 145 aday var. Satır içi denetimler, Markdown triggers, araç grubu önerileri ve ajan bağımlılıkları da incelenecek. Önce teslim, durdurma, yönlendirme ve TODO kararlarını yapısal alanlara taşı. Dosya biçimi ve protokol ayrıştırıcılarının amaçlarını ayrı kaydet. | Aynı görev TR, EN ve üçüncü dilde aynı araç kapsamını, açık gereksinimi ve bitiş durumunu üretir. Kalan her dil kuralının kullanıldığı karar ve gerekçesi bellidir. |
| P1.6 · Yerel hız ve tekrar | Kullanıcının kısa CLI örneği 22, uzun bağlam örneği 11,92, uygulama gözlemi 4 token/sn. Aynı ayarlarla yükleme, ilk token, üretim, araç süresi ve ara özetleri ayır. Cyber izindeki 70/94 sn özetleri, sonraki 58,5 sn özeti ve tekrarlı görüntü okumalarını kullan. | Hız farkının hangi aşamada oluştuğu ölçülebilir. Bağlam kısaltıldığında dosya ve açık kanıt korunur. Mağaza kabulü 7/7 ile birlikte görev süresi içinde kapanır. |

## Doğrulamaların uygulanacağı sıra

Onarım oturumu önce P0.1 ve P0.2 için mevcut adım kayıtlarını kullanır. Her düzeltmede geçmiş olaylar yeniden oynatılarak ilk hatalı kararın değiştiği gösterilir. Ardından gerçek eksik dosya, bozuk belge, başka sayfadaki tıklama ve kesinti gibi karşı örnekler ele alınır. En son uçtan uca doğrulama yapılır. Dört modelin tamamını yeniden çalıştırmadan önce hangi açık kabul koşulunun canlı modele ihtiyaç duyduğu belirtilir. [Cline karşılaştırması ve ölçüm sınırları](../eval/agent-benchmark/FINDINGS.tr.md)

## Uygulama durumu

İşaretler bu belgede daha önce belirtilen kabul koşullarını değiştirmez. İşaretli maddeler kodda uygulanmış dar değişikliklerdir. Aşağıdaki kayıtların yeniden oynatılması ve uçtan uca doğrulaması bekliyor.

- [x] **P0.1** PDF ve DOCX üretim maddeleri için çıktı yolu ile yapılandırılmış belge kanıtını ilişkilendir. Başarısız bir değiştirme önceki dosyayı diskte koruduysa o dosyanın kanıtını sakla.
- [x] **P0.2** Belge kaynağı olarak kaydedilen ara HTML dosyasını örtük web ve çalıştırma denetimlerinden çıkar.
- [x] **P0.3** Gerçek ilerleme sonrası TODO güncellemesini tekrar aç. Yeniden yazılmış planda değişen kanıt koşuluna eski tamamlanma durumunu aktarma. Factory aşamalarını tamamlanan madde sayısından tahmin ederek kapatma.
- [x] **P0.4** Belge aracı açıklamasında düzen adını şablon kimliğinden ayır. Hata yanıtında o formata uygun kimlikleri ver. Şablon işlemi, başarısız üretim ve başarılı üretim kartlarını ayır.
- [x] **P1.1–P1.3** Aynı adlı farklı ekleri içerik üzerinden ayırt et. Ekli çevirilerde eski sohbet geçmişini isteme katma. Bağlam panelinde bekleyen eski istekleri ve yalnız çıktı tokenı döndüren sağlayıcı olayını ele al.
- [x] **P1.4–P1.6** Skill araç bağımlılıklarının tamamını çöz ve aynı yolu kullanan araçları sırala. Metinden “dosya yok” uyarısı ve örtük TODO genişletmesi yapan yolları kaldır. Yerelde yalnız yapılandırılmış araç kayıtları sıkıştırılırken ek özet çağrısını atla. Döngü karşılaştırmasında büyük dosyaları bütçe dışında okumadan önce boyutu kontrol et.
- [x] **P0.3 kapanış kararı** Son yanıt uyarısı ile görevin bitiş kararı aynı açık madde ölçütünü kullanır. Başarısız veya eskimiş kontrolü olan madde son kartta açık kalır. Açık işi olan görev devam kaydını silmez.
- [x] **Dosya kanıtı · silme** Silme aracı, yazma aracıyla aynı proje yolu biçiminde sonuç bildirir. Silinen dosyaya ait TODO kanıtı kaldırılır. İlgisiz dosya değişiklikleri aynı çıktı yollarına ait geçerli kanıtı yeniden yazmaz. Kod uygulandı, kayıtla doğrulama bekliyor.
- [x] **Komut kanıtı · sonuç ve kapsam** Argüman listesiyle çağrılan komutun adı ve hedefi doğrulama kaydına alınır. Arka planda çalışmaya devam eden komut erken PASS oluşturmaz ve mevcut hatayı temizlemez. Beklenen arama eşleşmesi yokluğu komut hatası olarak kaydedilmez. Kod uygulandı, kayıtla doğrulama bekliyor.
- [x] **Tarayıcı kanıtı · gezinme sınırı** Araçla yapılan gezinme veya sekme değişimi genel etkileşim sayacının kanıtını sıfırlar. Bir işlemler dizisindeki gezinmeden sonraki adımlar yeni sayfa için sayılır. Aynı genel etkileşim kanıtı birden fazla maddeye aktarılmaz. Kod uygulandı, kayıtla doğrulama bekliyor.
- [x] **Bilgi toplama kanıtı · sistem araçları** Görevdeki başarılı sistem, donanım, yazılım ve mobil bilgi çağrıları saklanır. Tamamlandı olarak işaretlenen araştırma maddesinin adlandırdığı tüm sistem araçları başarılıysa kanıt sonradan da eklenir. Başka bir okuma çağrısı, adlandırılan sistem araçlarının yerine kanıt sayılmaz. Kod uygulandı, kayıtla doğrulama bekliyor.
- [x] **Application Factory · aşama kimliği ve TODO özeti** TODO güncellemeleri sabit aşama kimliklerini korur. Kısa ve eşleşmeyen listeler sıraya göre aşama tamamlamaz ve ek işler yeni Factory aşaması oluşturmaz. Kanıt ilerlemeyi değiştirirse modele dönen özet, ekranda yayımlanan son listeye göre hesaplanır. Kod uygulandı, kayıtla doğrulama bekliyor.
- [x] **Yapısal doğrulama · TODO kontrol türü** `check` alanı tarayıcı, komut ve belge denetimlerini ayırır. Açıkça komut veya belge denetimi olan bir madde, metin eşleşmesiyle tarayıcı etkileşimi istemez. Dosya üretimi tek başına komut veya tarayıcı denetimi maddesini kapatmaz. Eski etiketsiz maddelerin metin uyumluluğu ve diğer TR/EN kararlarının göçü ayrı açık kalemdir.
- [ ] **Mevcut sıranın kalan işleri** Cyber Coder izinde kapanış ve devam düğmesini uçtan uca doğrula. Genel TODO/Factory ile dosya, komut, tarayıcı ve araştırma kanıtını ortaklaştır. TR/EN karar göçünü ve tüm araç/skill/MCP/ajan uyumunu tamamla. Panel ve yerel hız için kabul ölçütlerini doğrula.

## 17.41–23.34 kayıtlarından sonra uygulanacak işler

Bu liste mevcut P0/P1 sırası tamamlandıktan sonra ele alınacak. Her madde önce yukarıdaki uygulanmış değişikliklerle karşılaştırılacak. Aynı hatayı kapsayan mevcut düzeltme varsa yalnız kabul koşulu ilgili kayda bağlanacak.

1. [x] **Tek teslim durumu ve gereksiz rozetler.** *(8 Aralık: genel “doğrulanmadı” rozeti kaldırıldı; 8 Aralık gece: belge/medya değişikliği test ve tarayıcı kanıtını artık eskitmiyor.)* 17.41, 18.25, 18.57, 20.13, 20.22 ve 23.34. Başarılı sistem bilgisi çağrıları, hesaplama, dosya yazımı, belge üretimi ve tarayıcı işlemleri için TODO, Factory, son yanıt ve kartın hangi olayı kullandığını izle. “Dosya oluştu”, “istenen kontrol geçti” ve “henüz kontrol sonucu yok” durumlarını ayır. Gerçek bir eksikliği göstermeyen ve kullanıcıya eylem sunmayan rozetleri kaldır. Genel bir tıklama veya PDF varlığı tüm görevin başarısı sayılmamalı. 23.34 için kullanıcıya görünen akış ve durum kayıtları esas alınacak.
2. [x] **Komut sonucu ve araç etiketlerinin sızması.** *(8 Aralık: `tool_batch` sarmalayıcısı ve sızan kapanış etiketi temizleniyor. Bozuk karakterin kaynağı aşağıda açık.)* 18.40 kaydında görünen `</tool_batch>` ve bozuk karakteri akış, araç gövdesi ve ön yüz aşamalarında izle. Yapısal kapanış etiketi komuta veya kullanıcıya görünen yanıta geçmemeli. İlk başarısız Python komutunun durumu, aynı teslimatı sonraki gerçekten başarılı çalıştırma karşıladığında güncellenmeli. Gerçek font veya içerik hatası ayrı kalmalı.
3. [x] **Üretim döngüsü ve sahte sonuç.** *(8 Aralık: kanıtsız teslim bildirimi uygulandı. 18.33 yazma döngüsünün yeniden oynatılması aşağıda açık.)* 18.33’teki iptal edilen tekrar zincirini, 18.25’teki doğrudan belge üretimiyle karşılaştır. Bozuk ve değişmeyen yazım dizisini fark et, eldeki geçerli içeriği koru, uygun mevcut üretim aracına yönlendir. Araç çalışmadığı halde rapor üretildi diyen ekran örneğinde dosya kartları ve son durum gözlenen çıktıdan türemeli.
4. [x] **Uzaktaki belgeyi tek akışta okuma.** *(8 Aralık: URL dosya okuyucusuna verilince web okuma aracı gösteriliyor, okuma konumu taşınıyor, başlıklar ayrıldı.)* 17.41’de web’den getirilen README’nin URL ile dosya aracında tekrar denenmesini, ardından yerel kopyanın satır satır tekrar okunmasını incele. `fetch_url`, MCP Fetch ve `web_to_doc` yeteneklerini eşleştir. “Sayfa okundu” ve “diskte kaydedildi” durumları gerçek sonuçla ayrı gösterilmeli. Kesilen içerik için devam konumu aynı kaynakla taşınmalı.
5. [x] **Ağır önizlemeler.** *(8 Aralık: kartta küçük WebP önizleme, görüntüleyicide orijinal. Yük ölçümü açık.)* 20.13 ekranında üç tam sayfa ekran görüntüsü yaklaşık 16,3 MB tutuyor. Sohbet kartında küçük ve gecikmeli yüklenen önizleme, incelemede isteğe bağlı orijinal hedefle. Mobil ve masaüstünde art arda ekran görüntülerinin sohbeti yavaşlatmadığını ölç.
6. [x] **Yerel HTTP bağlantısı.** *(8 Aralık: istemci kopması hata günlüğüne düşmüyor. Eski kaydın süreci belirsiz.)* `WinError 10053`, yerel HTTP sunucusu dosyayı yazarken raporlandı. `preview_server.py` olası kaynaklardan biri. Süreci ve portu belirle. İstemci kapatılmasıyla oluşan beklenen kopmayı gerçek servis hatasından ayır. Tek traceback sunucunun çöktüğünü göstermiyor.

Kayıtlar `Downloads/steps-2026-12-07-{17-41,17-42,18-25,18-33,18-40,18-57,20-13,20-22,23-34}.md` ve kullanıcının ekran görüntüleridir. Bu güncellemede yeni vakalar için uygulama değişikliği ya da test yapılmadı.

### 8 Aralık uygulama durumu

- [x] **Teslim görünümü** Yapılmamış bağımsız kontrolün genel “doğrulanmadı” rozeti kaldırıldı. Gerçek başarısız ve eskimiş kontrol görünmeye devam eder.
- [x] **Akış protokolü** `tool_batch` sarmalayıcısı kullanıcıya gösterilen akıştan temizlenir. Metin protokolündeki komut gövdesinin sonuna tek satır olarak sızan kapanış etiketi ayrıştırmada atılır.
- [x] **Kanıtsız teslim bildirimi** İki toparlanma denemesinden sonra hiçbir araç çalışmadığı halde model işi bitirdiğini yazarsa kullanıcıya gözlenen durum gösterilir ve görev yeniden sürdürülebilir kalır.
- [x] **Web okuma** URL yanlışlıkla dosya okuyucularına verildiğinde doğrudan web okuma aracı gösterilir. Web metni için sonraki okuma konumu bildirilir. İndirilen dosya ve okunan kaynak farklı işlem başlıkları kullanır.
- [x] **Ekran görüntüsü kartları** Kart küçük WebP önizleme ister. Görüntüleyici açıldığında orijinal dosya kullanılır.
- [x] **Yerel önizleme HTTP sunucusu** İstemci bağlantısı koparken oluşan yazma hataları sunucu hatası olarak günlüğe düşmez. Diğer hatalar normal şekilde kaydedilir. Paylaşılan eski kaydın hangi sürece ait olduğu belirsizdir.
- [x] **Bağlam göstergesi** Yeni modelin ilk bağlam olayı yayımlanmadan önce aynı model canlı sorgu kaydına yazılır.
- [ ] **Hâlâ açık** Kayıtların uçtan uca yeniden oynatılması ve tazelik kararının dosya veya kontrol kapsamına genellenmesi. Hatalı UTF-8 karakterinin kaynak katmanını belirleme. Uzun üretimde tekrarların aynı kök sebeple sona erdiğini ölçme. Tüm TR/EN kararlarının ve araç entegrasyonlarının göçünü tamamlama. Önizleme yükünü ve yerel model süresini ölçme. Bu turda test çalıştırılmadı.

### Cyber Coder kapanış kaydı · 8 Aralık

- [x] **Kaydın izin verdiği çevrimdışı yeniden oynatma.** 13.10 raporunda son TODO yanıtı 2/4. Sonraki kayıtlar tıklama, sayfa görüntüsü okuma ve bir toplu tarayıcı çağrısı içeriyor. Bu hareketler güncel TODO işleyicisine modellere bağlanmadan verildi. Genel tarayıcı deneme maddesi doğrulandı ve liste 3/4 oldu. Sepetin yenilemeden sonra korunduğu maddesi açık kaldı. Arşiv, son TODO maddesinin tam metnini, araç çıktısını ve sayfa değerlerini taşımıyor. Yeniden oynatma görünen eylemleri modelledi.
- [x] **Zaman aşımı ayrımı.** Mevcut koşu kaydı normal bitiş olayı yerine süre sınırı sonrası iptal içeriyor. İlk token beklemeleri toplam yaklaşık 542 saniye. Bağımsız 7/7 puanı yenileme kontrolünü sonradan doğruladı. Açık TODO’nun tek başına zaman aşımına yol açtığı sonucu bu kayıttan çıkarılamıyor.
- [x] **Bir sonraki açık onarım.** *(8 Aralık: belge, tek dosyalı komut ve tarayıcı hedefi kapsamları ile kapanış/devam düğmesi aşağıda uygulandı; 8 Aralık gece: genel test ve tarayıcı kanıtı dosya türüne göre eskiyor. Cyber Coder mağaza koşusu 7/7, normal kapanış.)* Doğrulama kanıtının geçerliliğini tüm dosya değişikliği sayacı yerine ilgili dosya veya kontrol kapsamına bağla. Sonrasında tam kapanış ve devam düğmesi akışı için canlı olay sırasını, araç çıktısını ve eksiksiz TODO kaydını birlikte doğrula.

- [x] **Kapsamlı geçerlilik · belge kanıtı.** Belge TODO’su, istenen çıktı yollarının güncel araç kararlarını kullanır. Birden fazla açık belge yolu varsa bütün yolların geçmesi gerekir. İlgisiz dosya işlemi belge PASS durumunu eskitmez. Kaynak düzenleme veya silme yalnız ilgili belge kanıtını etkiler. Komut ve tarayıcı kontrollerinde aynı kapsam geçişi açık.
- [x] **Kapsamlı geçerlilik · tek dosyalı komut kontrolü.** Çalışma dizini bilinen doğrudan `php -l`, `node --check` ve `python -m py_compile` çağrıları kontrol ettikleri tek dosyanın sürümüne bağlanır. Açıkça aynı yolu isteyen TODO bu kanıtı kullanabilir. Genel test komutlarının önceki tazelik davranışı korunur. Tarayıcı kontrol kapsamı sıradaki açık adımdır.
- [x] **Kapsamlı geçerlilik · tarayıcı hedefi.** TODO’da `browser_url` ile `expected_text` birlikte belirtilirse, doğrulama aynı başarılı bekleme sonucunda hedef URL’nin gözlenmesini gerektirir. Yerleşik motor sayfanın URL’sini doğrudan taşır. MCP yolunda URL araç sonucunda varsa taşınır. Uygulama dosyaları ile dinamik sayfa bağımlılıklarını eşleştirme ve kayıtla doğrulama açık.
- [x] **Kapanış ve devam düğmesi.** Yeni oturum sonuçlarında arayüz ve sunucu son kullanıcı isteğiyle eşleşen gerçek devam kaydını esas alır. Kayıt yoksa düğmeden gelen çağrı yeni görev başlatmaz. Araç çağrısından önce kesinti olursa kayıttaki asıl istek sürdürülebilir. Eski mesajların görünümü ve canlı modelle uçtan uca davranış ayrıca doğrulanacak.

### P0 kapanışı · 8 Aralık

- [x] **P0.1 — Belge kanıtı.** PDF’nin önce üretildiği vakada DOCX maddesinin yanlışlıkla kapanmasına yol açan format eşleştirmesi düzeltildi. Gerçek PDF/DOCX üretiminde her iki çıktı ve ortak belge denetimi ayrı ayrı doğrulandı.
- [x] **P0.2 — Gereksiz geri gönderme.** Gerçek API akışında aynı HTML kaynaktan PDF ve DOCX üretildi. Tarayıcı veya sunucu çalıştırma adımı oluşmadı.
- [x] **P0.3 — Kapanış ve devam.** Tamamlanmış görevde devam kaydı yayımlanmadı ve API çağrıyı 409 ile reddetti. İlk cevap yazılırken durdurulan görevde kayıt korundu, asıl istek devam turuna ulaştı ve tamamlanınca kayıt kapandı. Geçersiz tarayıcı referansının önceki geçerli etkileşimleri silmesi de regresyon sırasında giderildi.
- [x] **P0.4 — Şablon.** Kayıtlı bir şablon bu adı kullanmıyorsa PDF/DOCX için `template=report` genel rapor düzenine geçer. Diğer geçersiz kimlikler biçime uygun geçerli seçeneklerle hata döndürür. Geçersiz deneme daha önce doğrulanmış çıktıyı değiştirmez.

İlgili 166 otomatik test, iki yerel API senaryosundaki 11 kontrol, ön yüz üretim derlemesi ve Ruff F821/F823/E9 geçti. API senaryoları betikli yerel sağlayıcı, gerçek dosya üreticileri ve geçici sohbet deposu kullandı. Canlı Cyber Coder başarısı ve performans ölçümleri P1 doğrulamasında açık.

### P1 uygulama durumu · 8 Aralık

- [x] **P1.1 dosya belleği.** Başarısız okuma ve listeleme önbelleğe başarı olarak eklenmiyor. Dışarıdan dosya veya klasör değişikliği gözlenen sürümle ele alınıyor. Aynı ad ve boyuttaki farklı eklerin ayrı tutulduğu test edildi.
- [x] **P1.2 istek sınırı.** Devam kaydından asıl istek geri yükleniyor. Yerel API senaryosunda aynı sohbet içinde proje oluşturma, araç çağırmadan çeviri ve mevcut proje dosyasına geri dönme geçti.
- [x] **P1.3 gösterge verisi.** Sohbet değişiminde eski sayaç temizleniyor. Canlı panel son gönderilen çalışma belleği metnini döndürüyor. Final bağlam verisinin model, pencere ve dağılım uyumu API’de ve bellek görünümü otomatik testte kontrol edildi.
- [x] **P1.4 araç sözleşmesinin bir bölümü.** `need_tools` ile orkestratör aynı kullanılabilir grupları okuyor. Birebir tekrarlanan aramalar yeni kaynak ve skill çağrılarının önünü kesmiyor. Statik inceleme 30 skill, 11 ajan ve 62 kayıtlı yerleşik aracı kapsadı. Site test becerisindeki yedi alternatif ad Playwright MCP motoruna ait.
- [x] **P1.5 yapısal geçişin bir bölümü.** Son yanıttaki kod blokları kelime eşleşmesine dayanarak komut çağrısına dönüştürülmüyor. Yapılandırılmış komut kontrolü Türkçe, İngilizce ve Almanca etiketlerle sınandı. [Karar envanteri](ORCHESTRATOR_AUDIT.md) yenilendi.
- [x] **P1.6 yerel darboğazlar.** Yerel özetler sınırlandı, çalışma belleğinin disk okuması ayrı iş parçacığına alındı. Yerelde araç çağırmadan uzayan düşünme metin protokolünde de sınırlanıyor. Toparlanma isteği Ollama’ya düşünmeyi kapatma seçeneğini iletiyor.
- [ ] **Açık doğrulamalar.** Dinamik tüm araç/MCP/ajan varyasyonlarının uyumu, kalan dil bağımlı kurallar ve panelin uçtan uca görsel doğrulaması açık. Yerel performans ve normal mağaza kapanışının son sonucu bekleniyor.

Ara sürümde 850 proje testi geçti. Sonraki değişiklikler için ilgili 117 ve ardından 33 test, yedi yerel API kontrolü ve Ruff geçti. Ön yüz derlemesi bellek paneline son gönderim kaydı bağlanmadan önce geçti. Cyber Coder çeviride 3/3 ve 16 token/sn üretim gösterdi. Yaklaşık 27 saniyenin 19,6 saniyesi yükleme, 5,1 saniyesi istem işleme olarak ölçüldü. Önceki mağaza koşusu 248 saniye sonunda elle durduruldu. [İlk ölçüm](../eval/reports/20261208-005409/report.md).

Son mağaza testi kullanıcı isteğiyle arka planda sürüyor. Yerel eval oturumu 8051, bu test için başlatılan Ollama oturumu 76582. Rapor oluştuğunda `eval/reports` altına yazılacak. Bu koşunun sonucuyla P1 tamamlandı kararı henüz verilmedi.

### Hatırlatma

P1 — Bellek, araçlar ve performans
4. Dosya ve kaynak belleği. Dışarıdan değişen dosya, komutla oluşturulan çıktı, taşınan veya silinen yol ve kırpılmış bağlamda dosyayı yeniden bulma senaryolarını tamamla. Belge, tek dosyalı komut ve hedef URL için yapılan kanıt eşleştirmelerini diğer kontrol türlerine genişlet.
5. Yeni istek ve devam sınırı. Aynı sohbette proje → ekli rapor çevirisi → projeye dönüş zincirini doğrula. Çeviri dosya üretmemeli, önceki iş ancak ilgili istekle devam etmeli.
6. Beyin paneli ve bağlam sayacı. Notlar, Ledger, Çalışma Belleği ve modele gerçekten gönderilen bağlamı karşılaştır. Sohbet veya model değişiminde eski verinin dönmediğini, %40 → %20 düşüşünün ölçüm farkı mı sıkıştırma mı olduğunu ekranda doğrula.
7. Araç, komut, skill, MCP ve ajan uyumu. Katalogdan sunulan şemaya, çalıştırılan araca, dönen sonuca ve TODO/Factory kanıtına kadar zinciri denetle. Yerleşik tarayıcı ile MCP arasındaki yetenek farkları ve Cline karşılaştırmasından kalan iyileştirmeler açık.
8. TR/EN kelime tabanlı kararlar. Teslim, durdurma, araç seçimi ve TODO için kalan metin kurallarını yapılandırılmış verilere taşı. Türkçe, İngilizce ve üçüncü dilde aynı görev kararlarının çıktığını doğrula.
9. Yerel model hızı. Aynı istem ve ayarla model yükleme, ilk token, üretim, ara özet, araç süresi ve tekrarları ayrı ölç. 22 / 11,92 token/sn CLI ile uygulamadaki 4 token/sn farkını açıkla. Cyber Coder’ın mağazayı 7/7 ile süre içinde kapatması hâlâ açık.
Yeni kayıtlardan kalanlar
10. Teslim durumu ve rozetler. Genel “doğrulanmadı” rozeti kaldırıldı. Araştırma, hesaplama, dosya, belge ve tarayıcı sonuçlarının TODO, Factory ve son yanıtta aynı durumu gösterdiğini doğrula.
11. </tool_batch>, bozuk karakter ve eski komut hatası. Etiket temizliği uygulandı. Türkçe karakter bozulmasının kaynağını bul. Aynı teslimatı başarıyla üreten sonraki komutun eski hatayı doğru kapattığını doğrula.
12. Yazma döngüsü ve kanıtsız teslim. 18.33’teki tekrarlı bozuk yazımı durdurma, geçerli içeriği koruma ve uygun üretim aracına dönme akışı açık. Kanıtsız teslim uyarısının dosya kartlarıyla uyumu da doğrulanacak.
13. Web belgesini yeniden okuma döngüsü. URL yönlendirmesi ve okuma konumu eklendi. fetch_url, MCP Fetch ve web_to_doc arasında doğru aracın seçildiğini ve aynı kaynağın gereksiz yere yeniden indirilmediğini doğrula.
14. Ağır ekran görüntüleri. Küçük WebP önizleme uygulandı. Mobil ve masaüstünde birden çok büyük ekran görüntüsüyle sohbet yükünü ölç.
15. Yerel HTTP bağlantı hatası. Önizleme sunucusunda beklenen istemci kopmaları ele alındı. Eski WinError 10053 kaydını hangi sürecin ve portun ürettiği hâlâ belirsiz.

### Kapatılmayan İşleri Yapılan İşler ile Karşılaştır (İşler Karışmasın)
1. (17.41–23.34 kayıtlarından sonra uygulanacak işler) Burda açık kalanlar kapatılmamış. Uygulananları kapat
2. (P1 uygulama durumu · 8 Aralık) Burda açık kalanlar kapatılmamış. Uygulananları kapat
3. (Cyber Coder kapanış kaydı · 8 Aralık) Burda açık kalanlar kapatılmamış. Uygulananları kapat
4. (8 Aralık uygulama durumu) Burda açık kalanlar kapatılmamış. Uygulananları kapat

### Kalan işler · devir sırası

1. [x] *(8 Aralık gece: 7/7, 525 sn, `end=answer`, TODO 2/2. Bekleme 304 sn, üretim 162 sn, araç 5 sn, 16,3 token/sn. 52–67 sn’lik üç tam prefill kırpma, özet ve ağaç yenilemesinden geliyordu; yerel bütçe %55 → %75 ve görev içi sabit ağaç ile giderildi. Eval süreci bitmiş; Ollama sunucusu gece yerel testi için açık. [Rapor](../eval/reports/20261208-010305/report.md))* Arka plandaki Cyber Coder raporunu al. Sepet 7/7 başarısı ile normal görev kapanışını ayrı kaydet. İlk token, istem işleme, üretim ve özet sürelerini ayır. Ollama oturumunu test bittikten sonra kapat.
2. [x] *(8 Aralık sabah: izole örnekte sohbet değişimi, sıkıştırma, Defter, Çalışma belleği ve bağlam sayacı ekranda doğrulandı; model değişimi mock'ta tek model olduğu için denetlenmedi. [Gece raporu](GECE_TESTI_2026-12-08.tr.md) A5.)* Son panel değişikliklerinden sonra ön yüzü derle. Sohbet değişimi, model değişimi ve sıkıştırma sırasında Ledger, Çalışma Belleği ve bağlam sayacını ekranda doğrula.
3. [x] *(8 Aralık gece: okuma önbelleği dosya sürümüyle, taşınan/silinen dosya çalışma belleğinde “diskte yok” olarak, komutla üretilen dosya proje dizininde ayrı görünüyor. README, rapor veya görsel yazımı artık geçen test/tarayıcı kanıtını “eskidi” yapmıyor; kod, stil, yapılandırma değişikliği yapıyor. Testler: `tests/test_evidence_scope_kinds.py`.)* Dosya belleğinde dışarıdan taşıma ve komutla üretilen çıktı senaryolarını tamamla. Birden fazla dosyaya bağlı testlerin ve dinamik sayfaların doğrulama kapsamını sınayarak yanlış “eskidi” ve açık TODO durumlarını gider.
4. [x] *(8 Aralık: gece H1–H11; sabah A3 teslim/TODO/test/hesap/nasıl/başarısızlık kararları 14 dile, A4 araç-skill-ajan-örnek adları için kalıcı uyum testi ve `google` grubu, A7 `wsl_env.json` sohbet yalıtımı. 8 Aralık akşam: `CHANGE_CLAIM` de 16 dile genişletildi (`tests/test_intents_third_language.py`); ayrıntı [gece raporunda](GECE_TESTI_2026-12-08.tr.md).)* Tüm araç, komut, skill, MCP, ajan, TODO ve Factory akışlarını gerçek kullanılabilirlik ve sonuçlarıyla eşleştir. Kalan TR/EN karar kurallarını envanterden yapısal alanlara taşı.
5. [x] *(8 Aralık: kırık UTF-8 dizisi OEM'e düşmüyor (`tests/test_process_decode.py`); yazma/düzenleme döngüsü H1 ile kapandı; `WinError 10053` kaynağı bulundu ve giderildi (çerçeve vekili + modelin `http.server` çıktısı, A2). 8 Aralık akşam: dosya, galeri ve arama kartları tam görüntü yerine 400 px WebP küçük görsel istiyor, ETag/304 ile yeniden indirilmiyor (`tests/test_image_thumbnails.py`); aynı web sayfası veya belge 10 dakikalık sayfa önbelleğiyle sayfalama ve belge sorgusunda bir kez indiriliyor, yerel sunucu her zaman canlı okunuyor (`tests/test_fetch_page_cache.py`). [Büyük test raporu](BUYUK_TEST_2026-12-08.tr.md).)* Yeni kayıtlardaki açık vakaları doğrula. Bozuk karakterin kaynağı, eski komut hatasının başarılı yeniden çalıştırmada kapanması, yazma döngüsü, web belgesi okuma seçenekleri, ekran görüntüsü yükü ve eski `WinError 10053` kaydının süreç kaynağı hâlâ açık.