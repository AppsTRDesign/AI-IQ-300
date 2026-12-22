# Bulgular 2026-12-22 (ikinci liste): model aileleri ve jeton verimi

Hedef: en az jetonla en yüksek performans; uzun projede bağlam kaybı ve halüsinasyon olmasın (yerel, bulut, CLI, havuz, takım).
Kural: her düzeltmede jeton, süre ve doğruluk önce/sonra ölçülür. Jeton azalırken sonuç bozuluyorsa düzeltme geri alınır.
Kaynak: modellerin Hugging Face depolarındaki resmî sohbet şablonları, `generation_config.json` ve model kartları (22.12.2026).

## A. Model aileleri (families.py)

- [x] Bulgu 49: MiMo'nun çağrı biçimi yanlış kayıtlı (Hermes JSON). Resmî V2.6 şablonu `<tool_call><function=…><parameter=…>` yazıyor; düşünme anahtarı ve örnekleme değerleri de yok.
  - Çözüm: Biçim qwen_xml, anahtar enable_thinking, sıcaklık 1.0 / top_p 0.95.
  - Kabul: Tablodaki kayıt resmî şablonla aynı.
  - Kanıt: Kayıt resmî şablonla aynı: qwen_xml, enable_thinking, 1.0 / 0.95. MiMo'nun kendi yazdığı örnek çağrı, bütün ve üçer karakterlik parçalar hâlinde, doğru araca ayrıştı.
- [x] Bulgu 50: GLM 5.2 ve 5.3, GLM 4.7 gibi işleniyor. 5.3'ün şablonunda enable_thinking yok: "düşünme kapalı" isteği etkisiz kalıyor, model en yüksek düzeyde (max) düşünüyor. 5.2 ve 5.3'ün düzeyleri (high/max, low/high/max) kullanılmıyor.
  - Çözüm: Sürüme özel kayıt; 5.3'te "kapalı" yerine en düşük düzey gönderilir.
  - Kabul: 5.3'e giden istekte enable_thinking yok, düzey var; menüde gerçek düzeyler görünür.
  - Kanıt: glm-5.3: düzeyler low/high/max, "kapalı" → reasoning_effort=low, enable_thinking gitmiyor. glm-5.2: off/high/max. Canlı yanıt alınamadı: EVREN'deki GLM-5.3 "model dolu" (503), NVIDIA'daki 100 saniyede yanıtsız; kayıt resmî şablona dayanıyor.
- [x] Bulgu 51: Nemotron'un resmî "verimli düşünme" düzeyi (medium_effort) hiç kullanılmıyor. Ham ölçümde aynı doğru cevap 516 yerine 109 jetonla, 9,6 yerine 2,4 saniyede geldi. Araç döngüsünde önceki düşünmesi geri verilmiyor; şablonu son kullanıcı mesajından sonrakini bekliyor.
  - Çözüm: Düzeyler kapalı/orta/yüksek; varsayılan gerçek koşuyla seçilir. Düşünme araç döngüsünde geri verilir (ölçülerek).
  - Kabul: Aynı görevlerde doğruluk aynı ya da iyi, çıktı jetonu daha az.
  - Kanıt: Varsayılan düzeyde "hata" 101 → 38 sn, 5.867 → 2.231 çıktı jetonu; ikisi de geçti. Orta düzey ayrıca denendi: "hata" 33 sn, 1.857 jeton (iyi); site 9/9 ama 154.736 yerine 206.933 girdi; "uzun" 7/8 ama 577.465 yerine 1.024.800 girdi, 388 yerine 517 sn. Çok turlu işte orta düzey daha pahalı olduğu için varsayılan değişmedi; menüde seçilebiliyor.
- [x] Bulgu 52: Qwen3.5, 3.6 ve 3.8 için sıcaklık 0.6 kayıtlı, resmî değer 1.0. Qwen3.8'in reasoning_effort düzeyi yok sayılıyor. Qwen3-Coder-Next'in değerleri de eski (0.7/0.8; resmî 1.0/0.95/40).
  - Çözüm: Resmî değerler ve düzeyler.
  - Kabul: Kayıt şablonla aynı; EVREN'de qwen3.8 gerçek görevi geçer.
  - Kanıt: Değerler ve düzeyler resmî şablonla aynı. EVREN'deki qwen3.8-flash-next ham ölçümde varsayılan ve düşükte doğru cevap verdi; kapalıyken 1,7 sn'de ama yanlış hesapladı, bu yüzden "kapalı" hiçbir yerde varsayılan yapılmadı.
- [x] Bulgu 53: DeepSeek V4.1 şablonu `thinking` değil `enable_thinking` / `thinking_mode` okuyor; düzeyleri low/medium/high/max. Biz yalnız `thinking` gönderiyoruz.
  - Çözüm: V4.1 için iki anahtar birden ve düzeyler.
  - Kabul: "Kapalı" isteği düşünme jetonunu sıfırlar.
  - Kanıt: EVREN'de ham ölçüm: kapalıyken düşünme 0 karakter, cevap doğru. low 114, varsayılan 163 jeton; ikisi de doğru.
- [x] Bulgu 54: MiniMax M3 "hep düşünür, kapatılamaz" diye kayıtlı; şablonunda enabled/disabled/adaptive var. M3.1'in düzeyi (low…max) kullanılmıyor. Metin biçimi `]<]minimax[>[<tool_call>…<param-1>` ve `<mm:think>` ayrıştırıcıda tanınmıyor: sızarsa sohbette ham işaret görünür, araç çalışmaz.
  - Çözüm: Anahtar ve düzeyler; ayrıştırıcıya bu biçim.
  - Kabul: Şablonun yazdığı örnek çağrı doğru araç ve parametrelere ayrışır.
  - Kanıt: Şablonun örnek çağrısı bütün ve parça parça doğru ayrıştı, işaretler metne sızmadı. M3 "disabled", M3.1 low…max kayıtlı. NVIDIA'daki M3.1 100 saniyede yanıt vermediği için canlı koşu yok.
- [x] Bulgu 55: Kimi K3 düzeyleri yanlış (low/medium/high; resmî low/high/max). K2.5/K2.6'nın kapatma anahtarı (`thinking`) ve preserve_thinking yok, sıcaklık 0.6 kayıtlı (resmî: düşünürken 1.0, kapalıyken 0.6).
  - Çözüm: Resmî değerler.
  - Kabul: "medium" K3'e gönderilmez.
  - Kanıt: K3: low/high/max; "orta" seçilince high gider. K2.5: thinking anahtarı, 1.0 / 0.95.
- [x] Bulgu 56: Kullanıcının listesindeki şu modellerin ailesi yok: Laguna, Step 3.5–5, LFM2.5/LFM3, Muse, Hy4, Beam, DaisyRose, LingSante, Ergo, INTELLECT-4, NemoChonk. Inkling, Mistral Large 4, Command A+ ve Granite'in düzeyleri de yok.
  - Çözüm: Resmî kaynaktan okunan aileler eklenir; kalanını Bulgu 57 kapsar.
  - Kabul: NVIDIA ve EVREN listesinde ailesiz model kalmaz.
  - Kanıt: Erişilebilen 128 modelde NVIDIA ve EVREN'in tamamı aile sahibi (tek istisna evren:auto; o bir model değil, yönlendirici).
- [x] Bulgu 57: Tablo elle tutuluyor; yeni model çıkınca yanlış ya da boş kalıyor. Oysa her modelin kendi şablonu çağrı biçimini, düşünme anahtarını, düzeylerini, düşünmeyi saklama ayarını ve örneklemesini söylüyor.
  - Çözüm: Şablon okuyucu. Yerel modelde kendi dosyasından; açık bulut modelinde Hugging Face'teki resmî şablondan (yalnız modelin herkese açık adı gider, bir kez okunup saklanır, yerel model adı hiç gönderilmez). Şablonun söylediği tablodan önce gelir; tablo yalnız ölçülmüş davranışı tutar.
  - Kabul: Okuyucu 40'tan fazla resmî şablonda elle doğrulanan değerleri bulur; adı bilinmeyen bir model doğru biçimle çalışır.
  - Kanıt: 128 modelin adıyla denendi. Tabloda hiç olmayan DaisyRose-27B (qwen_xml, low/medium/xhigh) ve LingSante 3.1 (glm biçimi) doğru değerleri kendi şablonundan aldı. 46 resmî şablonun kendi örnek çağrısından 42'si doğru ayrıştı; kalan dördü (Ergo, Command A+, LFM2.5, Beam) metin biçimleri için, bunların sunucuları çağrıyı hazır verir.
- [x] Bulgu 58: "Düşünme kapalı" isteği, kapatılamayan modelde sessizce hiçbir şey yapmıyor (başlık, özet, yardımcı çağrılar tam düşünmeyle çalışıyor).
  - Çözüm: Kapatılamıyorsa modelin en düşük düzeyi.
  - Kabul: Kapatılamayan modelde yan çağrının çıktı jetonu düşer.
  - Kanıt: GLM-5.3, Kimi K3 ve MiniMax M3.1'de "kapalı" artık low gönderiyor (önce hiçbir şey gitmiyordu). Ölçüm: DeepSeek V4.1'de low 163 → 87-114 jeton, Inkling 2'de 307 → 231-247 jeton, cevaplar doğru. GLM-5.3 ve MiniMax M3.1 sunucuları yanıt vermediği için orada canlı ölçülemedi.
- [x] Bulgu 59: Sunucunun reddettiği ayar öğrenilmiyor; aynı 400 hatası her görevde yinelenebilir.
  - Çözüm: Hata iletisi bir ayarın adını söylüyorsa istek o ayar olmadan bir kez daha gönderilir ve bu model için hatırlanır.
  - Kabul: Reddeden bir sunucuda görev kesilmeden sürer, ikinci istekte ayar gitmez.
  - Kanıt: Alanları tek tek reddeden gerçek bir yerel HTTP sunucusunda: ilk görev üç istekte yanıt aldı, ikinci görev tek istekte ve reddedilen iki alan olmadan gitti. Alan adı taşımayan başka bir 400 hatası eskisi gibi hemen bildirildi.

## B. Jeton bütçesi, uzun projede bağlam kaybı, halüsinasyon

Ölçüm düzeni: aynı işler eski ve yeni kodda, gerçek modellerle. "hata" = bozuk hesap dosyasını düzeltme, "uzun" = yedi mesajlık stok projesi (sonunda hiç konuşulmamış bir "indirim kodu kuralı" sorulur; uyduran model kalır), "site" = altı ürünlü sepetli sayfa. Sonucu modelin sözü değil, ayrı bir denetim betiği verir.

- [x] Bulgu 60: Komut çıktısı olduğu gibi modele gidiyor ve sohbetin sonraki her isteğinde yeniden gönderiliyor. 44 testlik bir koşu 4.101 karakter; satırların tamamı "... ok". Windows PowerShell'in hata sarmalı, betik yolu iki satıra bölününce hiç ayıklanmıyor.
  - Çözüm: Art arda geçen testlerin ilk ikisi ve sayısı kalır, "[stderr]" işareti her satırda değil blok başında durur, bölünen yol birleştirilip sarmal ayıklanır. Hata, uyarı ve sayılara dokunulmaz. Kullanıcı adımda bütün satırları görmeyi sürdürür.
  - Kabul: Aynı çıktılar en az beşte bire iner, sonuç satırı ("Ran 44 tests / OK") kalır.
  - Kanıt: Aynı beş çıktı: 4.273→579, 3.564→363, 3.389→320, 3.389→320, 4.101→348 karakter; "Ran 37 tests / OK" duruyor.
- [x] Bulgu 61: unittest sonucu stderr'e yazar. Uygulama "[stderr] Ran 37 tests" satırını sonuç saymıyor ve geçen testlere "NOT a passing test run" notu ekliyor. Model testleri yeniden yazıp üç kez daha koşturuyor.
  - Çözüm: Sonuç okunurken işaret çıkarılır.
  - Kabul: Geçen, kalan ve hiç test koşmayan çıktı doğru ayrılır; model aynı testi boşuna yinelemez.
  - Kanıt: Üç durum doğru ayrıldı (geçti, kaldı, test koşmadı). EVREN'de test yazma işi 7 turdan 3 tura indi.
- [x] Bulgu 62: Uzun sohbette ilk mesajdaki kurallar unutuluyor. Pencereden çıkan mesajlar, özet yazılana kadar 320 karaktere kırpılıyor; uzun bir ilk mesajın sonundaki kurallar yok oluyor.
  - Çözüm: Kullanıcının kendi sözleri 1.500 karaktere kadar kalır; yer yetmezse önce modelin yanıtları kısalır.
  - Kabul: 35 mesajlık sohbette ilk mesajın sonundaki dört kural sorulunca dördü de doğru gelir.
  - Kanıt: Aynı 35 mesajlık sohbet, EVREN: eski kod 0/4, yeni kod 4/4 kural. Yerel Qwen4 yeni kodla 4/4.
- [x] Bulgu 63: Bulut sohbetinde geçmiş penceresi 30 mesajdan sonra her mesajda bir kayıyor. İsteğin başı değiştiği için sağlayıcının ön belleği her mesajda boşa gidiyor.
  - Çözüm: Yerel modellerdeki gibi pencere adım adım kayar.
  - Kabul: 30 görevlik sohbette geçmişin çoğu ön bellekten gelir.
  - Kanıt: 30 görevlik sohbet: geçmişin ön bellekten gelen payı %33'ten %84'e çıktı, yeniden okunan 229.427'den 56.663 karaktere indi.
- [x] Bulgu 64: Hata olmayan biçim uyarıları (kullanılmayan değişken, "raise ... from") her yazmada ve yanıttan önce modele düzelttiriliyor; biten iş yeniden açılıyor.
  - Çözüm: Yalnız çalışırken bozulacak sorunlar söylenir.
  - Kabul: Bu uyarılar için tur harcanmaz.
  - Kanıt: "hata" ve "uzun" koşularında bu uyarılar için hiç tur harcanmadı. Nemotron takım koşusunda gerçek bir sorun (F811, yeniden tanımlanan sınıf) yine söylendi ve model düzeltti.
- [x] Bulgu 65: Düzenleme bloğu ">>>>>>> SEARCH" ya da yalın ">>>>>>>" ile kapanınca düzenleme geri çevriliyor.
  - Çözüm: İkisi de blok sonu sayılır.
  - Kabul: Aynı blok ilk denemede uygulanır; Python'un ">>>" satırları blok sonu sayılmaz.
  - Kanıt: Üç kapanış biçimi de doğru ayrıştı; ">>> x = 1" satırı metin olarak kaldı.
- [x] Bulgu 66: Uzun bir ekleme yapıldığında, modelin az önce yazdığı satırların hepsi sonuçta geri gönderiliyor (62 satır = 4.775 karakter). Test ön bellek klasörleri de dosya listesine giriyor.
  - Çözüm: Yirmi satırdan uzun değişikliğin başı ve sonu gösterilir; ön bellek klasörleri listelenmez.
  - Kabul: Uzun eklemenin sonucu dörtte bire iner.
  - Kanıt: Aynı 62 satırlık ekleme: sonuç 5.002 → 1.256 karakter (ilk 8, son 8 satır); .pytest_cache, .mypy_cache ve .ruff_cache listede yok.
- [x] Bulgu 67: Takım üyesi her istekte tarayıcının on dört aracını da taşıyor; üyelerin çoğu hiç sayfa açmıyor.
  - Çözüm: Başta sayfa açıp kullanan dört araç; ilk tarayıcı çağrısından sonra hepsi.
  - Kabul: Üye başına istek küçülür, takım işi doğru biter.
  - Kanıt: Üyenin ilk isteği 5.224 → 3.727 jeton araç tanımı. Takım işi 8/8; üyelerin toplam girdisi 194.041 → 138.349 jeton.
- [x] Bulgu 68: Yerel Qwen4'te "orta" düşünme düzeyi seçilince her istek HTTP 500 ile bitiyor ("Unexpected reasoning effort"); modelin düzeyleri low ve high.
  - Çözüm: Yerel modele de kendi sözcüğü gider, olmayan düzey en yakınına çevrilir.
  - Kabul: "orta" seçili Qwen4 yanıt verir.
  - Kanıt: Yerel Qwen4, "orta" düzey: eskiden HTTP 500, şimdi 104 saniyede doğru yanıt.
- [x] Bulgu 69: Kod denetim sunucusu okumayı bırakırsa dosya yazma sonsuza dek bekler (borunun boşalmasında süre sınırı yok).
  - Çözüm: O bekleyiş de aynı süre sınırına girer.
  - Kabul: Testler geçer. Not: bu, bir test koşusundaki tek seferlik takılmayı ararken bulundu; takılma yeniden üretilemediği için nedeninin bu olduğu kanıtlı değil.
  - Kanıt: Süre sınırı eklendi, 1.114 test geçti. Takılma yeniden üretilemedi (altı koşu aynı anda, hepsi geçti).
- [x] Bulgu 70: Havuzda "debugger" etiketli bir model varsa ilk başarısız komutta iş ona geçiyor, bir tur sonra ana modele dönüyor. Öteki model bütün sohbeti baştan okuyor.
  - Çözüm: Ana modelin kendi düzeltmesi işe yaramazsa (aynı hata yeniden gelirse) geçilir.
  - Kabul: "uzun" işinde ön belleksiz okunan jeton belirgin düşer, sonuç doğru kalır.
  - Kanıt: EVREN "uzun": ön belleksiz okunan 152.290 → 44.354 jeton, sonuç 8/8. Sınırı: küçük modelde (Laguna) yardım geç geldiği için 11 yerine 14 tur sürdü, iş yine geçti.
- [x] Bulgu 71: Araç tanımları isteğin başında durur. Bir araç grubu görevler arasında gelip gidince bulutta da bütün sohbet yeniden okunuyor.
  - Çözüm: Sohbet boyunca liste yalnız büyür (yerel modellerde zaten böyleydi).
  - Kabul: Aynı sohbette sonraki görev ön belleği korur.
  - Kanıt: EVREN "uzun": 719.426 girdinin 675.072'si ön bellekten (%94); eski kodda 968.717'nin 903.552'si (%93), ön belleksiz okunan 65.165 → 44.354.
- [x] Bulgu 72: Kısa istem bulut modellerine de verilsin mi?
  - Çözüm: Ölçüp karar vermek.
  - Kabul: Karar sayılarla yazılır.
  - Kanıt: Kısa istem EVREN "hata"da girdiyi %31 azalttı (55.872 → 38.465), ama Nemotron'da site işi 5 yerine 7 tur ve 86 yerine 152 sn sürdü. Karar: bulutta tam istem kalır.
- [x] Bulgu 73: Codex gibi CLI modellerine verilen 67 araç tanımı (11.800 jeton) her isteği şişiriyor mu?
  - Çözüm: Codex'in tek başına ve uygulama içindeki ilk isteği karşılaştırılır.
  - Kabul: Ek yük sayıyla yazılır.
  - Kanıt: Codex tek başına 17.548, uygulama içinde 18.247 jeton: ek yük 700 jeton (%4). Codex araç tanımlarını kendisi erteliyor. "uzun" işinde 8/8, girdinin %96'sı ön bellekten. Değişiklik gerekmedi.

## C. Gerçek koşularda sonradan bulunanlar

- [x] Bulgu 74: Modelin bu sohbette kendi yazdığı test dosyası, sonraki görevde "projeyle gelen test" sanılıyor. Model yanlış uyarılıyor, yanıtın altına da yanlış not ekleniyor.
  - Çözüm: Her dosyanın sohbette ilk görüldüğü hâli tutulur; sohbetin kendi oluşturduğu dosya "verilen" sayılmaz.
  - Kabul: Verilen test yedi görev sonra da yakalanır, modelin kendi testi yakalanmaz.
  - Kanıt: Verilen test yedi görev boyunca yakalandı, modelin kendi testi hiç yakalanmadı.
- [x] Bulgu 75: Sistem talimatı `team` aracını anlatıyor ama araç listede yok ve nasıl açılacağı yanında yazmıyor. 120B üç koşunun üçünde bunu tartıştı: birinde işi tek başına yaptı, birinde alan adlarını uydurdu.
  - Çözüm: Aracın anlatıldığı yerde nasıl açılacağı da yazar (`need_tools`).
  - Kabul: "Team aracıyla böl" isteğinde araç doğru alanlarla, ilk seferde çalışır.
  - Kanıt: Aynı istek yeni kodda: 120B ilk çağrıda doğru alanlarla üç üye kurdu, 8/8. Ana modelin çıktısı 17.254 → 7.980, girdisi 144.611 → 100.153 jeton.
- [x] Bulgu 76: Takım çağrısında liste başka bir adla ("items") gelince çağrı geri çevriliyor; model hepsini baştan yazıyor (168 saniye, 9.170 jeton).
  - Çözüm: Çağrıdaki tek liste, parçaların listesi sayılır.
  - Kabul: Kayıtlı gerçek çağrı ilk seferde kabul edilir.
  - Kanıt: Kayıttaki "items" çağrısı artık üç parça olarak okunuyor.
- [x] Bulgu 77: Model aynı üç parçayı bir ajansız, bir de ajan adıyla yazınca altı üye aynı dosyaları yan yana yazıyor; iş iki kez yapılıyor.
  - Çözüm: Yalnız "kim yapacak" bilgisi eklenmiş aynı parça tek parça sayılır. Aynı işi iki farklı ajana verme (karşılaştırma) olduğu gibi kalır.
  - Kabul: Kayıtlı gerçek çağrı altı yerine üç üyeyle çalışır.
  - Kanıt: Kayıttaki altı parçalık çağrı üç üyeye indi (codex, claude, agy). Aynı işin iki farklı ajana verilmesi iki parça kaldı.
- [x] Bulgu 78: EVREN'deki DeepSeek V4.1 varsayılan düzeyde basit bir site için 537 saniye yalnız düşünüyor ve hiç dosya yazmadan süre doluyor. Eski ve yeni kodda aynı (0/9); giden istek de aynı.
  - Çözüm: Düşünme düzeyleri aynı işlerde ölçülür; daha düşük düzey doğruluğu koruyorsa varsayılan o olur. Korumuyorsa yalnız aşırı uzayan düşünme daha erken kesilir (48.000 yerine 30.000 karakter); uygulama kesmeden sonra düşünmesiz devam eder.
  - Kabul: Site işi süre içinde biter, "uzun" ve "hata" işlerinde sonuç bozulmaz.
  - Kanıt: "Düşük" düzey: site 9/9, "uzun" 45.748 → 30.799 çıktı jetonu ama 7/8; aynı isteğin yinelenmesinde ince kuralı (sonu satır sonu olan ürün kodu) beş denemenin birinde, varsayılan altı denemenin üçünde yakaladı. Bu yüzden varsayılan düzey korundu, yalnız sınır indi. Yeni kodda varsayılan düzeyle site 9/9, 305 sn; "hata" 40 sn, geçti. Sınırın kendisi bu koşuda devreye girmedi; kesip devam etme yolu önceki koşuda (48.000 sınırıyla) çalıştı.

## D. LM Studio ve Colibri'nin canlı kurulumu (22.12)

İkisi de uygulamanın modül yöneticisinden kuruldu (LM Studio 0.4.32: 2 dk 29 sn, Colibri 2.4.0: 5 sn). Modeller indirilmedi; Ollama'nın diskteki GGUF dosyalarına bağ verilerek denendi.

- [x] Bulgu 79: Colibri uygulamadan hiç başlatılamıyordu. Sürüm 2.4.0 `coli serve` komutundan `--no-ui` ve `--max-tokens` seçeneklerini kaldırmış; tanınmayan seçenek programı kapatıyor.
  - Çözüm: Yalnız kurulu sürümün kendi yardımında (`serve --help`) yazan seçenekler gönderilir; çıktı sınırı yeni adıyla (`--ngen`) gider.
  - Kabul: Uygulamadan başlatılır, gerçek görev tamamlanır.
  - Kanıt: 7 saniyede hazır. "hata" görevi 6 turda, 257 sn'de geçti (girdi 21.071, çıktı 889 jeton). Aynı istem ikinci kez 39,2 sn yerine 0,8 sn'de okundu; yazma 7-9 jeton/sn.
- [x] Bulgu 80: Colibri açılır açılmaz kapansa da ekran "başlıyor" diyor, nedeni görünmüyordu.
  - Çözüm: İlk 3 saniyede kapanan sunucunun son satırları hata olarak gösterilir. Ekranın kendi yoklamaları da günlükten süzülür.
  - Kabul: Bozuk model klasöründe neden yazar.
  - Kanıt: "tokenizer.json is missing from D:\aiiq-modul-test" iletisi döndü.
- [x] Bulgu 81: Uygulama Colibri için yalnız dönüştürülmüş model klasörü kabul ediyor, modellerin yüzlerce GB olduğunu yazıyordu. Yeni sürüm diskteki GGUF dosyasını yerinden okuyor, 1-40 GB modelleri var.
  - Çözüm: Model olarak `.gguf` dosyası da verilebilir; küçük tanım klasörü kendiliğinden hazırlanır. Metinler 8 dilde düzeltildi.
  - Kabul: Bir GGUF dosyasıyla başlatma çalışır, dosya kopyalanmaz.
  - Kanıt: 22,7 GB'lık Cyber Coder dosyasıyla başladı (hazırlık dahil 6,8 sn).
- [x] Bulgu 82: LM Studio kurulduktan sonra uygulamadan kullanılamıyordu: sunucusunu elle açmak gerekiyordu ve `lms` komutu ilk açılıştan önce "kurulum bulunamadı" diyor.
  - Çözüm: Sağlayıcılar > LM Studio'da durum ve Başlat düğmesi var. İlk açılışta program penceresiz başlatılır ve motorlarını hazırlaması beklenir.
  - Kabul: Yeni kurulumda tek tıkla sunucu açılır.
  - Kanıt: İlk açılış 10 sn, sunucu kapalıyken 0,6 sn, zaten açıkken 0,6 sn; pencere açılmadı. Ekrandaki Başlat düğmesi de denendi: durum Hazır oldu, iki model listelendi. Motorların hazırlanmasını bekleyen ek adım sonradan eklendi, sıfırdan bir kurulumda ayrıca koşturulmadı.
- [x] Bulgu 83: LM Studio kaldırılınca modül "kurulu" görünmeye devam ediyor ve yeniden kurulamıyordu; geride kalan `~/.lmstudio/bin/lms.exe` programın kendisi sanılıyordu.
  - Çözüm: Yalnız programın kendisi sayılır; kaldırma, programın kaldırıcısı bitene kadar beklenir.
  - Kabul: Kaldır, yeniden kur sırası çalışır.
  - Kanıt: Kaldırıp yeniden kurma çalıştı (149 sn). Kaldırmanın bitmesini bekleyen yeni kod ayrıca koşturulmadı.
- [x] Bulgu 84: Bellek koruması LM Studio modellerini hiç görmüyordu; ayrıca Ollama'dan okunan boyutlar 20 saniye boyunca başka sunucu için de kullanılıyordu.
  - Çözüm: Boyut ve yüklü modeller LM Studio'nun kendi listesinden okunur, önbellek sunucu adresine bağlıdır.
  - Kabul: Koruma, LM Studio modelinin boyutunu ve sığan pencereyi söyler.
  - Kanıt: 19,8 GB model için "sığar, en çok 52.224 jeton". Koruma bu bilgisayarda kapalı; ayar değiştirilmedi.
- [x] Bulgu 85: LM Studio'da düşünme kapatılamıyordu; bu sunucu `chat_template_kwargs` alanını okumuyor. Görme, araç ve düşünme bilgisi de boş görünüyordu.
  - Çözüm: Bilgiler LM Studio'nun kendi listesinden okunur, düşünme `reasoning_effort: none` ile kapatılır.
  - Kabul: Düşünme kapalıyken düşünme jetonu 0 olur.
  - Kanıt: Aynı soruda düşünme açıkken 120 jeton düşünme ve yanıt yok; kapalıyken 0 düşünme, 15 jetonda doğru yanıt.
- [x] Bulgu 86: LM Studio'nun varsayılan Vulkan motoru bu bilgisayarın ekran kartında (RX 580) anlamsız metin üretiyor. İlk "hata" denemesi bu yüzden 374 saniyede hiçbir araç çağırmadan kaldı.
  - Çözüm: Bu bilgisayarda LM Studio'nun CPU motoru seçildi (`lms runtime select`). Uygulama rehberine TR ve EN not eklendi.
  - Kabul: Aynı model anlamlı yanıt verir ve gerçek görevi bitirir.
  - Kanıt: CPU motoruyla Cyber Coder aynı görevi 4 turda, 230 sn'de geçti (girdi 14.267, çıktı 701 jeton; yazma 12,6-16,4 jeton/sn). GLM 4.7 Flash aynı motorda anlamlı yazdı ve araçları doğru kullandı, ama koşulu ters kurduğu için görevi 562 saniyede bitiremedi.
- [x] Bulgu 87: LM Studio ve Colibri ön belleği kullanıyor ama ne kadarını kullandığını bildirmiyor; uygulama her turda "0 ön bellek" gösteriyordu.
  - Çözüm: Yeniden kullanılan bölüm, Ollama'da olduğu gibi önceki istemle ortak baştan hesaplanır.
  - Kabul: Sayaç, sunucunun kendi günlüğüyle uyuşur.
  - Kanıt: İkinci mesajda uygulama 134 yeni jeton gösterdi, LM Studio günlüğü 133 yazdı. Uygulama yeniden açıldıktan sonraki ilk mesajda ön bellek yine 0 görünür.
- Not: Colibri'nin Vulkan yolu da bu kartta denendi: 62 sn'de açıldı, 100 sn içinde ilk yanıtı vermedi. İşlemciyle çalışmaya devam ediyor.

## E. Yerel sunucuların aç/kapası ve ortak model havuzu (22.12, kullanıcı isteği)

- [x] Bulgu 88: Sağlayıcı anahtarı yalnız ayarı değiştiriyor. Ollama, LM Studio, Colibri ve llama.cpp açılınca başlamıyor, kapanınca çalışmaya ve RAM tutmaya devam ediyor.
  - Çözüm: Anahtar bu bilgisayardaki sunucuyu da yönetir. Açınca Ollama ve LM Studio başlar; Colibri ve llama.cpp modelsiz çalışamadığı için model seçilince başlar. Kapatınca modeller RAM'den çıkar, sunucu kapanır. Süren bir yanıt varsa bitmesi beklenir. Başka bilgisayardaki sunucuya dokunulmaz.
  - Kabul: Dört sağlayıcıda aç/kapa canlı denenir; kapatınca süreç ve modelin RAM'i gider.
  - Kanıt: Ayrı Ollama (11555) ve gerçek LM Studio ile: Ollama açınca 9,6 s'de, LM Studio 13,0 s'de model listeledi; kapatınca 3,4 s ve 2,3 s'de sunucu gitti, LM Studio süreci 5'ten 0'a indi. Kullanıcının 11434'teki Ollama'sı etkilenmedi. Model yüklüyken kapatma: llama.cpp 1,9 s (boş RAM 3,1 → 24,4 GB), Ollama 2,7 s (2,8 → 23,8 GB), LM Studio 4,2 s (0,1 → 25,0 GB), Colibri 1,5 s (21,4 → 24,0 GB; yeniden başlatmadan sonra modeli henüz tam okumamıştı). Dördünde de süreç kalmadı.
- [x] Bulgu 89: LM Studio'da yalnız "Başlat" var; çalışırken yeniden başlatılamıyor. Colibri ve llama.cpp'de de yeniden başlatma yok.
  - Çözüm: Dört panelde de çalışırken "Yeniden başlat" düğmesi.
  - Kabul: Düğme sunucuyu kapatıp açar, modeller yeniden listelenir.
  - Kanıt: LM Studio 7,6 s, Ollama 1,9 s'de yeniden başladı. Model yüklüyken llama.cpp 22,2 s'de aynı modelle, Colibri 4,1 s'de, LM Studio 10,1 s'de yeniden başladı (düğmenin çağırdığı istekle denendi).
- [x] Bulgu 90: Her yerel sağlayıcı yalnız kendi indirdiği modeli görüyor (llama.cpp ayrıca Ollama'nınkini).
  - Çözüm: Ortak model havuzu. Ollama, LM Studio, llama.cpp / Hugging Face klasörleri ve kullanıcının eklediği klasörler taranır; aynı dosya bir kez sayılır. Her programa kendi beklediği yerden bağ verilir, dosya kopyalanmaz.
  - Kabul: Birinin indirdiği model diğerlerinde listelenir ve yanıt verir; diskte ek yer kaplamaz; model silinince bağ da silinir.
  - Kanıt: Ollama deposundaki Cyber Coder LM Studio, llama.cpp ve Colibri'de; kendi klasöründeki GLM Ollama, LM Studio ve llama.cpp'de listelendi. Sabit bağ kullanıldı, dosya kopyalanmadı. Kullanıcının Ollama'dan kaldırdığı model kendiliğinden dönmedi, düğmeyle 0,5 s'de döndü. Başka sürücüdeki deneme dosyası kopyalanarak eklendi. Kaynağı silinen modelin bağları 18 s'de kalktı. Denemede çıkan iki hata düzeltildi: Ollama dosyanın saatini değiştirince model tanınmıyordu; yeni dosya ilk turda atlanınca bir daha denenmiyordu. Klasördeki GLM Ollama'da; Ollama'nın Cyber Coder'ı LM Studio, llama.cpp ve Colibri'de aynı soruya doğru yanıt verdi (391). Havuzdaki modelle gerçek "hata" görevi llama.cpp'de 6 turda, 378 s'de geçti.
- [x] Bulgu 91: Yerel model değiştirilirken LM Studio kapalı olsa bile `lms unload` çağrılıyor; bu komut kapalı programı uyandırıyor. Colibri'nin modeli ise RAM'de kalıyor.
  - Çözüm: Yalnız çalışan sunucuya boşaltma isteği gider; Colibri de diğerleri gibi RAM'i bırakır.
  - Kabul: Aynı anda tek yerel model yüklü kalır, kapalı program açılmaz.
  - Kanıt: Ollama → llama.cpp, LM Studio → Ollama, LM Studio → Colibri geçişlerinde önceki model RAM'den çıktı, her an tek model yüklüydü; Ollama → llama.cpp geçişinde kapalı LM Studio açılmadı.
- [x] Bulgu 92: Model seçilip hemen mesaj yazılınca LM Studio "Engine protocol startup was aborted" hatası veriyordu: süren model değişiminin "ötekileri boşalt" adımı, mesajın başlattığı yüklemeyi kesiyordu. Model seçilmeden yazılan mesajda ise LM Studio modeli 16K yerine kendi varsayılanı 8K pencereyle açıyordu; diğer programlardaki boş model de RAM'de kalıyordu.
  - Çözüm: Mesaj süren değişimi bekler. LM Studio modeli her yolda uygulamanın saydığı pencereyle yüklenir. Görev başlarken diğer yerel programların kullanılmayan modeli boşaltılır.
  - Kabul: Seçip hemen yazmak ve seçmeden yazmak yanıt verir; LM Studio günlüğündeki pencere uygulamanınkiyle aynıdır.
  - Kanıt: İki yol da yanıt verdi; günlükte `n_ctx_slot = 16384`.
- [x] Bulgu 93: Yanıttan hemen sonra sağlayıcı kapatılınca o konuşmanın hafıza notu kayboluyordu. LM Studio, llama.cpp ve Colibri'de de kapanmış model yalnız not almak için yeniden yüklenebiliyordu.
  - Çözüm: Yüklü model her programın kendisinden sorulur (`localservers.loaded`). Model kapalıysa not bir sonraki mesajla birlikte alınır.
  - Kabul: Kapatınca günlükte hata yok, model kendiliğinden geri gelmez.
  - Kanıt: Dört sağlayıcı kapatıldıktan sonra günlük temiz, model geri yüklenmedi. Notun sonraki mesajda alınması ayrıca koşturulmadı.
- [x] Bulgu 94: LM Studio kapatılınca arka planda dört süreci kalıyordu; bir alt süreç önce kapanınca ana süreç atlanıyordu.
  - Çözüm: Önce ana süreç kapatılır.
  - Kabul: Kapatınca LM Studio süreci kalmaz. Penceresi açık olan programa dokunulmaz.
  - Kanıt: 2,2 s'de süreç sayısı 0.
- [x] Bulgu 95: Colibri panelinde havuzdan model seçip "Başlat"a basınca "Model klasörü ya da .gguf dosyası bulunamadı" çıkıyordu: seçim yalnız forma yazılıyor, sunucu kaydedilmiş boş ayarla başlıyordu. Bu düğme başka programdaki modeli de RAM'de bırakıyordu.
  - Çözüm: Başlat ve Yeniden başlat önce ekrandaki ayarları kaydeder. Colibri başlamadan diğer yerel programların modeli boşaltılır.
  - Kabul: Seç, Başlat sırası "Kaydet"e basmadan çalışır; tek model yüklü kalır.
  - Kanıt: Ekranda aynı adımlarla denendi: 8,4 s'de açıldı, durum Hazır, üç yazımla sorulan 17 × 23 sorusuna 391 yanıtı. llama.cpp'de model yüklüyken başlatınca 21,2 GB'lık süreç kapandı, yalnız Colibri kaldı.
- [x] Bulgu 96: llama.cpp listesinde Gemma 4 göz (görüntü) simgesi taşıyordu; oysa llama-server görüntü dosyası (mmproj) olmadan başlatılıyor.
  - Çözüm: llama.cpp ve Colibri modelleri "görüntü yok" olarak bildirilir.
  - Kabul: Simge görünmez.
  - Kanıt: Sunucuya resim gönderilince "image input is not supported" döndü; liste artık dört modelde de görüntü yok diyor.
- [x] Bulgu 97: llama.cpp ve Colibri listelerinde düşünme (beyin) simgesi yoktu, Ollama aynı modellerde gösteriyordu. Düşünme özelliği model adından tahmin ediliyordu; aç/kapat seçimi de bu iki sunucuya modelin kendi anahtarıyla gitmiyordu.
  - Çözüm: Bilgi model dosyasının kendi sohbet şablonundan okunur; seçim `chat_template_kwargs` ile gönderilir.
  - Kabul: Aynı dosya dört programda aynı araç ve düşünme simgesini taşır; "kapalı" seçilince model düşünmez.
  - Kanıt: Cyber Coder ile üç programda aynı soru, doğru yanıt (54). Düşünme harfi kapalı / açık: llama.cpp 0 / 57, Colibri 0 / 58, LM Studio 0 / 57. Araç ve düşünme işareti üç programın listelediği bütün modellerde var. Gemma 4'te Ollama düşünmeyi bildirmiyor, dosyanın şablonunda açma anahtarı var. LM Studio, Cyber Coder için "araç yok" diyordu; şablonda çağrı biçimi olduğu için işaret düzeltildi. Colibri "otomatik"te düşünmüyor (kendi varsayılanı).
- [x] Bulgu 98: LM Studio modellerinin ailesi boştu (Cyber Coder için `family: ""`).
  - Çözüm: LM Studio'daki ad ortak havuzdaki dosyayla eşlenir, aile ve çağrı biçimi dosyadan okunur.
  - Kabul: Aile dört programda aynı çıkar.
  - Kanıt: LM Studio listesinde qwen4, glm, gemma4 ve Cyber Coder için qwen3.5; llama.cpp ve Colibri ile aynı.
- [x] Bulgu 99: Claude Code'un tanıdığı Sonnet 5.6 listede yoktu. Program dosyasında ad başka bir metne bitişik yazılı ("claude-sonnet-5-6tier_8_40"), arama bunu atlıyordu. Yeni aile adları ve ikinci sayısı olmayan adlar ("claude-opus-6") da hiç tanınmazdı.
  - Çözüm: `cli_agents/claude.py` bitişik adları, iki haneli ve tek sayılı sürümleri ve programın tanıdığı yeni aileleri de okur.
  - Kabul: Kurulu programın bildiği en yeni sürümler elle eklenmeden listelenir.
  - Kanıt: Kurulu 2.1.354 ile liste artık Opus 5.6 ve Sonnet 5.6'yı veriyor. Uydurma adlarla yapılan dosyada Opus 6, Sonnet 6.1 ve yeni bir aile bulundu. Codex (`models_cache.json`) ve Antigravity (`agy models`) listeleri zaten programdan geliyor; üçü 5 dakikada bir yeniden soruluyor, değişince açık pencere yenileniyor.
- [x] Bulgu 100: Yerel sağlayıcı kapatılınca ya da başka yerel programdan model seçilince eski model RAM'de kalabiliyordu. Altı yol bulundu: (1) bellek koruması açıkken başka programdaki model hesaba katılmıyor, yeni model "sığmıyor" diye reddediliyor, eskisi kalıyordu; (2) son yanıtını yazarken kapatılan sağlayıcı, model değişiminde atlanıyordu; (3) eski modele geç gelen bir arka plan isteği onu yeniden yükleyebiliyordu; (4) koruma, zaten yüklü ve çalışan modeli de reddedebiliyordu; (5) reddedilen seçim eski modeli RAM'de bırakıyordu; (6) Ollama, süren bir başlık ya da ısıtma isteği bitene kadar modeli bırakmıyordu.
  - Çözüm: Bellek hesabı öteki programlardaki modeli de sayar. Kapanmakta olan sağlayıcının modeli de boşaltılır. Yüklenirken kapatılan model yükleme bitince bırakılır. Arka plan isteği RAM'de olmayan modeli yüklemez; geçişte süren arka plan isteği durdurulur ve Ollama'nın modeli gerçekten bırakması beklenir. Ret mesajı artık gerçekten karşılaştırılan sayıyı yazar (önce "21,2 GB istiyor, 21,3 GB boş" gibi çelişik görünüyordu).
  - Kabul: Dört program arasında geçişte RAM'de tek model kalır; kapatılan sağlayıcının modeli iner.
  - Kanıt: Gerçek modellerle Colibri, llama.cpp, LM Studio ve Ollama arasında yapılan geçişlerin hepsinde aynı anda tek model süreci vardı, "17 çarpı 23" sorusuna hepsi 391 dedi. Ollama'dan llama.cpp'ye geçiş 28 saniyede bitti, eski model seçim anında indi. Koruma açıkken sığmayan model yüklenmedi, eskisi de RAM'de kalmadı (21,8 GB boş). Yanıt yazarken kapatılan sağlayıcı yanıtını bitirir, sonra modeli iner; o sırada kartta "durduruluyor" yazar.
- [x] Bulgu 101: Model listesindeki simgelerin üzerine gelince açıklama çıkmıyordu (tarayıcı SVG simgenin başlığını göstermez); öteki ipuçları da tarayıcının düz kutusuydu.
  - Çözüm: `frontend/src/lib/tips.js` uygulamadaki bütün `title` metinlerini temaya uyan tek ipucuyla gösterir. Araç, görsel, düşünme, yavaş başlama ve ulaşılamıyor simgelerine başlık ve açıklama yazıldı (8 dil).
  - Kabul: Her simgede ne işe yaradığı görünür; açık ve koyu temada okunur.
  - Kanıt: Ekranda denendi: kum saati, araç, menü ve üst düğmeler; kenardaki simgelerde ipucu yana açılıyor, ayrılınca kapanıyor ve başlık yerine konuyor. 8 dilde 4.363 anahtar aynı.

Ölçüm notu: LM Studio, Cyber Coder ile RAM'i neredeyse dolduruyor (24 GB; boş 0,1 GB) ve istemi yaklaşık 25 jeton/s okuyor. Paralel yuva sayısı ve MTP taslağı RAM'i değiştirmedi, bu ayarlara dokunulmadı. Aynı model llama.cpp'de 21,5 GB tutuyor.
