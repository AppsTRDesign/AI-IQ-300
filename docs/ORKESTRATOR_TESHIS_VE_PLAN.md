# Orkestratör teşhisi ve düzeltme planı · 6 Aralık 2026

## Kapsam ve mevcut durum

Çalışma ağacında sanal ortam, Git verisi, node_modules ve derleyici/test önbellekleri dışındaki 819 Markdown dosyası içerikten tarandı. 320 farklı içerik vardı. 696 dosya data altında, büyük bölümü TTS paketlerinde. Uygulama kararlarını izlemek için kök proje belgeleri, 30 beceri, 11 ajan, eval belgeleri, üretilmiş regex raporu ve Claude hafıza dizinindeki devir notu esas alındı. Arşivdeki geçmiş deneyler bugünkü sürümden ayrı değerlendirildi.

Akış frontend/src bileşenlerindeki ajan/beceri seçiminden backend/app/agents/prompting.py ve catalog.py üzerinden orchestrator.py döngüsüne, oradan tooling.py ve araç kayıt tablosuna gidiyor. Sonuçlar verification, çalışma belleği (workmem), oturum geçmişi (history), kalıcı kayıt (ledger), yapılacaklar ve son yanıt için farklı yollardan işleniyor. Aynı araç çağrısının yapıldığı, başarılı döndüğü, dosyayı değiştirdiği ve belirli bir gereksinimi karşıladığı bu yollarda farklı anlamlar taşıyor.

5 Aralık benchmark arşivinde 140 AI IQ koşusu var. EVREN'in 28 koşusunun tamamında çalıştırıcı durumu ok, yalnızca 9'unda tüm kabul kontrolleri geçmiş. Nemotron'un 112 koşusunda 101 tam başarı, 9 eksik teslim ve 2 zaman aşımı raporlanmış. Bunlar sürüm 0.26.0 ölçümleri. Eski rapordaki boş içerikle dosyayı sıfırlama için güncel file_tools.py boş gövdeyi reddeden bir yol içeriyor. Güncel sürüm ayrıca düzenleme ayrıştırıcısı, komut kanıtı, doğrulama, oturum defteri ve iki tarayıcı motoru içeriyor. Eski dokuz bulgunun her birini yeni kodda sürüyor saymak hatalı olur. [Benchmark bulguları](../eval/agent-benchmark/FINDINGS.tr.md) · [Sonuç arşivi](../eval/agent-benchmark.zip)

## Küçük örneklerde yeniden üretilen hatalar

Örnekler yerel Python ortamında, gerçek yardımcı fonksiyonlarla çalıştırıldı. Dosya deneyleri geçici proje klasörü kullandı. Tarayıcı adımlarında araç sonuçları taklit edildi.

| Öncelik | Deney | Gözlenen sonuç ve karar noktası |
|---|---|---|
| P0 | Checkout geliştirmesi açık, ardından tarayıcı testi var. Dosya yazmadan iki başarılı click sonucu ver. | İki madde de completed oldu. İkinci maddeye verified yazıldı. İlkini tooling._auto_todo önceki sırasına ve türüne bakarak kapatıyor. |
| P0 | Tek madde api/config.py ve ui/config.py istiyor. Yalnız ilk yolu yaz. | Madde kapandı. _auto_todo yolları son dosya adına indirgiyor. İki ayrı teslim aynı config.py olarak sayılıyor. |
| P0 | Mevcut index.html için write_file'a yalnız geçmiş kısaltma notunu gönder. | Araç ok döndü, files_changed boş kaldı. Aynı sonuç _auto_todo'ya gidince yazım maddesi kapandı. workmem.touched da başarılı adımın yolunu yazılmış olarak kabul ediyor. |
| P0 | Tek adım hata dönen browser_navigate olsun. | tooling._verified True döndü. orchestrator içindeki “sayfa yazıldı fakat açılmadı” denetimi bu işleve bağlı. Başarısız açma o denetimi bastırabiliyor. |
| P1 | index.html bulunmayan cart.js dosyasını kullansın. Belleği oku, ardından yalnız cart.js dosyasını oluştur ve yeniden oku. | workmem._facts iki okumada da cart.js yolunu eksik verdi. Önbellek ana dosyanın zaman ve boyut bilgisine bağlı. Bağımlılık değişikliği sonucu geçersiz kılmıyor. |
| P1 | Etiketli bir build maddesi ve etiketsiz “run the tests” maddesi kullan. Kullanıcı da testi açıkça istesin. | tooling.asks_test False döndü. Tek bir etiketin varlığı diğer maddelerin ve isteğin değerlendirilmesini atlatıyor. |
| P1 | Kapalı yerleşik tarayıcıya snapshot gönder, başlatma işlevini gözle. | browser_tools._act önce ensure çağırdı. Sayfa yokken gözlem işlemi tarayıcı başlatma yoluna giriyor. Deney görünür pencere açmadan çağrı sırasını ölçtü. |
| P1 | “Read /docs/README.md” gönder. | prompting._parse_mentions docs becerisini seçti ve isteği “Read /README.md” yaptı. “@coder read /coder notes” örneğinde de tanınmayan /coder metni silindi. Bu hata dosya yolu modele ulaşmadan oluşuyor. |

## Kodda görülen ek nedenler ve sınırlar

- **Açık iş varken bitirme.** orchestrator.py içindeki answer_open_todos dalı, önceki hatırlatma koşullarına girmeyen uzun yanıtı alıp döngüyü bitiriyor. Tek açık geliştirme maddesi sıradan çalışma modunda bu yola düşebilir. flag_unresolved kullanıcıya durum ekleyebilir. Kullanıcıya eksikliği göstermek, işi sürdürmek ve çalıştırıcıya başarı durumu kaydetmek ayrı kararlardır. Başarılı son durum checkpoint silinmesini de etkiliyor. Tam akış deneyi gerekli.
- **Yanlış dosyaya ekleme.** file_tools.write_file, append=true ve yol boşken değişen son metin dosyasını seçiyor. İki dosyanın sırayla yazıldığı bir projede modelin hangi dosyayı sürdürdüğü bu bilgiden çıkarılamaz.
- **Okuma belleği.** read_file mevcut dosyayı yeniden okuyabiliyor ve okunan sürümü read_seen içinde tutuyor. Olmayan dosya için yakın ad ve klasör içeriği verebiliyor. Buna karşılık _unread_files geçmişte eklenmiş dosya metninin özel başlığını arıyor. workmem.view son 80 dokunulan yolu inceliyor, bunların da yalnız bütçeye sığan kısmını gösteriyor. Son not ise listede görünmeyen dosyanın bu sohbette yazılmadığını söylüyor. Kırpılmış görünümde bu çıkarım geçersiz. project_index ayrıca dosyanın komutla değiştiğini yalnız mtime üzerinden tahmin ediyor.
- **Sözdizimi ve kapsam.** _auto_todo dosya adını written_names içine sözdizimi uyarısını incelemeden önce ekliyor. Sonraki dosya, önceki bozuk dosyayı da gerektiren maddeyi kapatabilir. Tarayıcı eylemlerinin sayısı da sayfa, kabul senaryosu ve son değişiklikle her karar yolunda eşleştirilmiyor. Başka sayfada alınan iki tıklama ödeme akışını kanıtlamaz.
- **Araç adı ve davranışı.** Varsayılan kayıt tablosunda 30 beceri ve 11 ajanın bildirdiği araç adlarında eksik kayıt çıkmadı. Çalışma anındaki motor değiştiğinde ana tarayıcı rehberi ve ekip üyelerinin araçları uyarlanıyor. Ancak agents/tester.md ve skills/site-test.md doğrudan browser_inspect ve browser_handoff istiyor. pw_bridge.alias incelemeyi MCP konsol hatalarına çeviriyor; becerinin vaat ettiği ağ ve performans incelemesi bu çağrıyla sağlanmıyor. Ters yönde hover → snapshot, select_option → click eşlemeleri de istenen etkileşimin gerçekleştiğini garanti etmiyor.
- **Kelime tabanlı kararların kapsamı.** eval/audit_keywords.py ölçütü güncel kaynakta 34 dosyada 146 aday buldu. Mevcut ORCHESTRATOR_AUDIT.md 33 dosyada 144 aday gösteriyor. Tarayıcı yalnız backend modül düzeyindeki adlandırılmış re.compile atamalarına bakıyor. Araç işaretlemesi, dosya uzantısı ve komut çıktısı ayrıştırıcıları da listede. Buna karşılık Markdown içindeki triggers ve satır içi kararlar kaçıyor. Dört beceride katalogdan yüklenen triggers var. catalog.matching_skills ilk iki eşleşmeyi öneriyor. checks içindeki araç grubu seçimi, tooling içindeki test türleri ve team.DEPENDS ayrıca incelenmeli. Regex sayısı tek başına bir kalite ölçüsü oluşturmuyor. [Üretilmiş envanter](ORCHESTRATOR_AUDIT.md)

## Uygulama sırası ve kabul ölçütleri

1. **Önce başarısız akışları sabitle.** Betikli sağlayıcıyla normal orkestratör girişini kullan. Gerçek geçici çalışma klasöründe plan → araç → eksik son yanıt → sonraki adım zincirini çalıştır. Model yanıtını, diski, TODO durumunu, son durum olayını ve devam kaydını birlikte denetle. Yukarıdaki sekiz örnek başlangıç regresyon kümesini oluşturur.
2. **Teslim kararını düzelt.** Mevcut araç sonuçlarına gerçek değişiklik, proje köküne göre yol, kontrol kapsamı ve doğrulanan sürümü taşı. Eski etiketlenmemiş listeleri okuyabil. Aynı adlı dosyalar, etkisiz yazma, bozuk JS ve ilgisiz tarayıcı eylemleri teslimi kapatamamalı. Bir madde açıkken ilerleme mümkünse araç döngüsü sürmeli. Bütçe, kullanıcı durdurması veya kalıcı engel varsa kalan madde ve devam bilgisi saklanmalı. Gerçekten tamamlanan iş tekrar yaptırılmamalı.
3. **Dosya bağlamını düzelt.** workmem, read_seen, files_changed ve ledger'ın mevcut verilerini uzlaştır. Planlanan, diskte gözlenen, okunan, değiştirilen ve silinen yolu ayır. İçerik ayrıştırmasını önbellekte tutarken referansların varlığını güncelle. Kısmi görünümde bilinmeyen dosyanın yokluğu iddia edilmemeli. Yolu belirsiz ekleme dosyaya yazmamalı. Kabul testleri sonradan eklenen/silinen bağımlılık, dışarıdan değişiklik, aynı adlı iki dosya ve kısaltılmış konuşmadan sonra doğru satırların tekrar okunmasını kapsamalı.
4. **Araç yönlendirmesini eşleştir.** Önce /skill ile dosya yolunun ayrımını ve @agent temizliğini düzelt. Ardından aynı kullanılabilir araç ve yetenek bilgisinden ana istem, beceri metni, ekip araçları ve hata sonrası yönergeyi üret. İki motor ve iki geçiş yönünde eylemin sonucunu sınamaya dahil et. Yerleşik motorda kapalı oturuma snapshot/inspect/batch gözlem çağrısı pencere açmamalı. İlk geçerli gezinme hedef sayfayı açmalı. MCP'de kontrollü bir 404 kaynak isteği ayrı ağ bulgusu olarak görünmeli.
5. **Dil bağımlılığını karar başına azalt.** Önce teslimi etkileyen TODO türü ve doğrulama hedefi, ardından beceri ve araç grubu önerileri. Açık kullanıcı gereksinimleri korunmalı. Aynı planı TR, EN, üçüncü dil ve kısmi etiketlerle çalıştır. Beklenen araç yetenekleri, açık maddeler ve son durum aynı olmalı. Dosya biçimi ve program çıktısı ayrıştırıcılarını kendi örnekleriyle test et.
6. **Canlı karşılaştırmayı en sona koy.** Aynı alışveriş görevi, temiz proje kökleri ve sabit kabul senaryolarıyla EVREN auto, 3.5 Super, ardından 550B. Ana sayfa → ürün → sepet → miktar/toplam → yenileme ve içerideki hata düzeltme adımlarını bağımsız doğrulayıcı ölçsün. Her model için yanlış tamamlandı sayısı, eksik yola tekrarlı erişim, değişmeyen dosya okumaları, yanlış hedefe yazma, geçen kabul kontrolleri, token ve süre kaydedilsin. Büyük depo ve takip görevlerini agent-benchmark üzerinden yeniden çalıştır. glm4.7 yerel deneyinin önkoşulu indirmenin tamamlandığı bilgisi.

## Bu oturumun doğrulaması

test_workmem.py, test_todo_loop.py ve test_browser_engine_parity.py birlikte **23 geçti**. Backend için Ruff F821/F823/E9 temiz. Bu testlerin yeşil olduğu sürümde yukarıdaki küçük deneyler hatalı sonuçları üretti. **833 geçti** bilgisi devir notundaki önceki tam koşuya ait. Güncel canlı model başarı oranı, bütün orkestratör döngüsünde her yolun sıklığı ve JS hatasının gerçek model tarafından nasıl yorumlandığı henüz ölçülmedi.

## Yerel üretim hızı

Kullanıcı ölçümü (6 Aralık 2026): Ollama CLI verbose çıktısında 22 token/sn olan yerel modeller uygulamada 4 token/sn'ye kadar düşüyor. Karşılaştırmada aynı model, bağlam, istem, çıktı sınırı, düşünme ayarı ve sıcak/soğuk yükleme durumu kaydedilmeli. Ollama eval_count / eval_duration üretim hızını verir. Model yükleme, istem işleme, ilk token bekleme ve araçlar dahil toplam süre ayrı izlenmeli.
Kullanıcının ek CLI örneği uzun bağlam, düşünme ve uzun çıktıda 11,92 token/sn. Kısa bağlamda 22 token/sn görülebiliyor. Bu değerler senaryoya göre karşılaştırma içindir.
## 7 Aralık 2026 — Kullanıcı raporları ve doğrulama sırası

1. **Yanlış devam ve hayalî plan.** PHP görevinde iz kaydı altı ayrı başarılı yazma, ardından 8080 portundan yanıt gösteriyor. Aynı sohbette sonraki çalışmanın `todo` çağrısına bozuk `arguments` alanıyla birlikte nihai raporun paragrafları gelmiş. Bunlar 33 satırlık plana dönüşmüş. Kabul ölçütü, aynı olayları tekrar oynatırken altı teslim yolunun ve sunucu başlangıcının doğrulanması, bozuk çağrının mevcut listeyi değiştirmemesi.
2. **Çeviri ve eklerin sınırı.** Kullanıcı günlüğünde metin incelemesi için ekler tek istekte 333 bin karakteri aşmış. Ardından bir çeviri isteği dosya üretimini tetiklemiş. Ek içeriği ile güncel kullanıcı talimatının ayrı işlenmesi, yinelenen eklerin tek kopyasının gönderilmesi, çevirinin disk değişikliği ve TODO olmadan bitmesi doğrulanacak.
3. **Araç sözleşmesi.** MCP günlüğünde üç dialog çağrısında gerekli boolean `accept` yok. Etkin sunucunun şemasındaki zorunlu alanların metin protokolünde de görünmesi, yerel modellerin kullandığı kısa şemada iç içe alanların korunması ve başarısız etkileşimle sayfadaki işlev hatasının ayrı raporlanması gerekiyor.
4. **Bağlam ve hız.** Akışta ve tur sonunda aynı ölçü gösterilmeli. Sonraki istek için tahmin ayrıca saklanmalı. Önce dosya tekrarları, yinelenen düşünme ve araç sonuçları azaltılacak. CLI için uzun bağlam örneği 11,92, kısa bağlam örneği 22 token/sn. Modelin üretim süresi ve ilk token beklemesi ayrı değerlendirilecek.
5. **Kaynak temizliği.** Geçici test sunucusunun portu tur bitince boş olmalı. Kullanıcının açık bırakılmasını istediği süreç ve başka sohbetin sunucusu çalışmaya devam etmeli. WSL dahil gerçek port kontrolü gerekli. PDF doğrulama yolunda PyMuPDF doğrudan kullanılmalı.
6. **Kapanış ölçütü.** Hedefli olay testleri → tam pytest ve statik denetim → aynı çeviri örneğiyle GLM ve bulut modelleri → alışveriş senaryosu. Her sonucun sürümü ve kapsamı ayrı kaydedilecek. Canlı sonucun yanında aracın çalışıp çalışmadığı, diskteki dosyalar ve bağımsız işlev kontrolü yer almalı.

### 7 Aralık 2026 — canlı test sonuçları
- Yerel model deposu `D:\OllamaModels`. GLM çeviri testinde 3/3, bir tur, sıfır araç çağrısı. Kısa örnekte sağlayıcı üretimi 20,85 token/sn. Rapor: `eval/reports/20261207-120741/report.md`.
- Mağaza testinde GLM ve EVREN 4/7. Gerçek tarayıcıda iki ekleme, yenileme ve bir çıkarma sonrasında tutarlar 50, 50 ve 25 oldu. İki model de yalnız sayı istenen #total alanına metin ekledi. EVREN 78 saniyede turu kapattı. GLM 901 saniyede zaman aşımına uğradı. Rapor: `eval/reports/20261207-122423/report.md`.
- Açık işler: GLM uzun görevde ilk token gecikmesi ve tamamlanma süresi, tarayıcı doğrulamasında istenen çıktı biçiminin denetlenmesi.

### 7 Aralık — dört modelin sıralı karşılaştırması ve revizyon

| Model | Çeviri | Mağaza (ilk koşu) | Revizyon sonrası mağaza |
|---|---|---|---|
| Cyber Coder | 3/3 | 7/7, 904 sn, zaman aşımı | 7/7, 904 sn, zaman aşımı |
| Nemotron 3.5 Super 120B | 3/3 | 7/7, 51 sn, tamamlandı | tekrar edilmedi |
| Nemotron Ultra 550B | 3/3 | 7/7, 159 sn, tamamlandı | tekrar edilmedi |
| EVREN Auto | 3/3 | 4/7, 57 sn, sayı alanına TL ekledi | 7/7, 21 sn, tamamlandı |

İlk koşular: eval/reports/20261207-124525 ve eval/reports/20261207-125009. Tekrar: eval/reports/20261207-131017. Yerel model CPU üzerinde, bağlam 16384. Tekrar koşusunda çalışan mağazaya rağmen son todo çağrısı 2/4 bildirdi. Arka arkaya tarayıcı görüntüsü okumaları ve 58,5 saniyelik bir özet çağrısı görüldü. Tek koşudaki EVREN başarısı kalıcı çözüm kanıtı sayılmıyor.

Uygulananlar: yerel ara özetlerde çıktı sınırı, düşünmeyi kapatma ve pencere dolmadan özetleme sıklığını azaltma; tarayıcı testinde istenen alanın tam değerini karşılaştırma yönergesi; sohbet bağlam olayında her model isteğiyle pencere, sayaç ve dağılımı birlikte yayınlama. Proje testleri 843 geçti (2 uyarı), Ruff F821/F823/E9 ve ön yüz derlemesi geçti.

Öncelik sırası:
1. Cyber Coder izindeki tarayıcı eylemleri, kalan iki todo ve bitiş kararını deterministik testte oynat. Aynı sayfa durumuna dönen okumalar ve kullanıcı isteğine ait doğrulanabilir kontrolleri eşleştir. Eksik kanıtın tamamlanmasına veya somut engelin raporlanmasına kadar izle.
2. Yerel istemin ilk token gecikmesini, özet ve asıl üretimi aynı donanım ve bağlamda ayır. Aynı mağazada normal görev kapanışı ve 7/7 birlikte gerçekleşmeli.
3. Sol panel ve sohbet yüzdesini akış, sıkıştırma ve model değişimi boyunca aynı olay dizisiyle görsel olarak doğrula. WSL süreç sahipliği, görev değiştirme ve yanlış devam düğmesi için önceki plandaki regresyonları koru.
