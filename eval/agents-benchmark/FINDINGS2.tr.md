# Bulgular 2 (2026-12-10 / 2026-12-11), denetlenmiş

[English](FINDINGS2.md)

Beş ajan: AI IQ 300, Cline, OpenCode, Roo Code ve Continue.

Bu dosyanın ilk sürümü 2026-12-11'de denetlendi. Denetimde okunanlar:
- her koşunun vekil sunucu kayıtları ve sonuç dosyaları;
- üretilen raporlar;
- motorun ve benchmark'ın kaynak kodu.

Bu dosyanın uyduğu kurallar:
- Uygulama kodu değiştirilmedi, birim testi kullanılmadı.
- Bir kök neden, ancak bir iz, bir vekil kaydı ya da bir kaynak satırı gösteriyorsa doğrulanmış yazıldı. Gösteremiyorsa
  ARAŞTIRILACAK olarak işaretlendi.
- Her düzeltme kullanıcının onayını bekliyor.
- Bir düzeltme ancak canlı yeniden koşunun sayılarıyla bitmiş sayılır.

## A. Sorun ve çözüm listesi (2026-12-11, 9. adımdan sonra)

Bu liste §9'un açık kısımlarının yerine geçer. Her madde bir izde, bir vekil kaydında ya da bir kaynak satırında
görülmüş bir sorundur ve tek bir kalıcı çözümü vardır. Bir madde ancak canlı tekrar koşusu ölçütünü karşıladıktan sonra
işaretlenir ve üstü çizilir; o zamana kadar açık kalır. Her çözüm bugün çalışanı her modelde korumalıdır: kaybedilen
kontrol yok, biten görev sayısı düşmez, yeni hata sınıfı yok (§0a). Hiçbir çözüm bir göreve, dosya adına ya da beklenen
çıktıya bağlı olamaz.

Kullanıcının hepsi için koyduğu kural: **hiçbir yetenek kartına güvenilmez.** Bir sağlayıcının listesinin ya da
`/models/{id}` kaydının bildirdiği değer yalnızca başlangıç değeridir. Davranışı yalnızca sağlayıcının gerçek cevabı
(bir ret, bir hata, bir başlık) değiştirir ve o cevap öğrenilir.

### A1. Çalışma sırası

| Sıra | Maddeler | Neden bu sırada |
|---|---|---|
| 1 | P1, P2, R1, R2; sonra P1b, P2b, P3, T1, R2b (p1r2 kontrolünde bulundu, §A4) | Kesin; şu an sabit modellerde biten görev kaybettiriyor (yerel, 550B) |
| 2 | D1, R3, R4 | Yanlış işe karşı motor korumaları, her model için (önce D1: 550B'yi 7 koşunun 3'ünde düşürüyor) |
| 3 | X1, X6 | Yönlendirici modeller (`auto`): yerel araçlar ve cevap veren modelin ailesi |
| 4 | R5, R6, R7 | Hız ve yerel çalışma ortamı |
| 5 | Tekrar koşu | 9. adım görevleri EVREN, 120B, 550B ve yerelde; sonra EVREN, 2. tur Cline ve Roo Code ile |
| 6 | H7 | Gizli görev seti, bir kez, ayarsız koşulur |

### A2. Liste

- [x] ~~**P1 — Karışık biçimde yazılmış bir araç çağrısı düşürülüyor.**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** kod p1r2'den beri yerinde (tırnaklı / öznitelikli açılışlar okunuyor); fix2'de yerel model `library/storage.py`'yi yazdı; karışık biçim sonraki koşularda bir daha görülmedi.
  - Sorun: yerel Cyber Coder, l3_migrate_storage (9. adım, 10/17). Model `<tool>` + `<function="write_file"
    path="library/storage.py">…` ve sonra `<function="run" shell="python">migrate.py` yazdı: Qwen3-Coder açıcısı,
    tırnaklı ad ve bizim etiket biçimimizde özniteliklerle. `_xml_function` (stream_parser.py:189) yalnızca
    `<parameter=…>` çocuklu `<function=AD>` biçimini tanıyor, bu yüzden hiçbir şey döndürmedi. Yeni `storage.py` hiç
    yazılmadı, görevin asıl değişikliği kayboldu.
  - Çözüm: ayrıştırıcı bilinen her çağrı biçiminin açıcısını, ad tırnaklı ya da çıplak, özniteliklerle birlikte alır
    (`<function="run" shell="python">`, `<function=run shell=python>`; `<tool>` ya da `<tool_call>` içinde ya da tek
    başına). Öznitelikler argümandır, gövde ana argümandır; tıpkı bizim etiket protokolümüzde olduğu gibi. `</function>`,
    `</tool>`, `</tool_call>` kapanışları hangi sırayla gelirse gelsin çağrıyı bitirir. Bu, kendi lehçesini metin
    protokolüne sızdıran her aile için geneldir (families.py onları zaten listeliyor).
  - Ölçüt: yerel l3_migrate_storage `library/storage.py` dosyasını yazar; tekrar koşuda hiçbir modelin hiçbir çağrısı
    ayrıştırılamadı diye gizlenmez.
  - p1r2 (§A4): KARŞILANMADI. `<function="x">` biçimi artık okunuyor, ama model bu kez başka bir sarmalayıcı kullandı: P1b.

- [x] ~~**P1b — `<tool name=…>` çağrısının etrafındaki çıplak `<tool>` sarmalayıcısı çağrıyı gizliyor.**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** kod yerinde; fix2 ölçütü karşılandı (storage.py yazıldı, hiçbir cevapta `<tool` metni yok); sarmalayıcı biçimin kendisi iş başında görülmedi.
  - **fix2 (§A5): ölçüt karşılandı, biçim görülmedi.** Yerel `library/storage.py` dosyasını yazdı ("storage.py uses SQLite" geçti, 16/17) ve hiçbir cevapta `<tool` metni yoktu; ama model bu kez sarmalayıcıyı kullanmadı, onarımın çalıştığı görülmedi. Bir koşu gösterene kadar açık.
  - Sorun: p1r2 yerel l3_migrate_storage (12/17, zaman aşımı). Model önce `<tool>`, sonra tüm SEARCH/REPLACE gövdesiyle
    `<tool name="edit_file" path="library/storage.py">` yazdı. Ayırıcı çıplak `<tool>`'u açılış saydı; ilk `</tool>`
    çağrı olmayan bir bloğu kapattı ve blok sohbete metin olarak gitti. storage.py yeniden yazımı hiç çalışmadı;
    `storage.py` 9 Aralık tarihini korudu, verilen testler eski JSON koduyla geçti ve model işi bitti diye bildirdi. İki
    tur sonra `write_file verify_db.py` için de aynısı oldu (ardından gelen `run` "no such file" ile başarısız oldu).
  - Çözüm: ardından `<tool name=` ya da `<tools ` gelen çıplak bir `<tool>`, akışta da bütün blokta da sarmalayıcı
    olarak atılır; içindeki her çağrı geldikçe kendi başına okunur, sondaki fazla `</tool>` eskisi gibi temizlenir. Kendi
    etiketimizi sarmalayan her model için geneldir.
  - Ölçüt: yerel l3_migrate_storage `library/storage.py` dosyasını yazar ("storage.py uses SQLite" kontrolü geçer);
    tekrar koşunun hiçbir görünür cevabında `<tool` metni yok.

- [x] ~~**P2b — Çalışan çağrıları da olan bir cevaptaki düşen çağrı sonuç almıyor.**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** kod yerinde; belirti fix2, fix3, notes ve r56 koşularında görülmedi.
  - **fix2 (§A5): BELİRTİ YOK.** Hiçbir fix2 koşusunda çağrı sözdizimi tutan cevap olmadı; sonuca gerek kalmadı. Görülene kadar açık.
  - Sorun: P2 yalnızca ayrıştırıcının çağrı olarak açtığı bloklara sonuç veriyor, "sızıntı" yeniden denemesi de yalnızca
    hiç çağrısı olmayan cevaba. Yukarıdaki kayıp `edit_file`, `write_file migrate.py` ve iki `run` çağrısı çalışan bir
    cevabın görünür metnindeydi: onu adlandıran bir sonuç olmadı ve model yapıldığını sandı.
  - Çözüm: bir cevabın sonuçlarından sonra görünür metni hâlâ çağrı sözdizimi içeriyorsa (`LEAK` deseni), aracı
    adlandıran ve çalışan biçimi gösteren (`leak_hint`) başarısız bir sonuç eklenir; metin ve yerel çağrılarda aynı.
  - Ölçüt: tekrar koşuda görünür metni çağrı sözdizimi içeren her cevabın izde böyle bir sonucu var.

- [x] ~~**P3 — Birkaç satırlık bir komut satırı `shell="python"` ile Python kaynağı olarak çalışıyor.**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** kod yerinde; sonraki hiçbir koşuda `python …` komut satırından "unterminated string literal" çıkmadı.
  - **fix2 (§A5): BELİRTİ YOK.** `shell="python"`'a çok satırlı `python …` komut satırı gönderilmedi; denetimler Python kaynağı olarak çalıştı ve geçti. Görülene kadar açık.
  - Sorun: aynı koşu. `shell="python"` ile `python migrate.py books.json library.db && python -c "<4 satır>"` bir `.py`
    dosyasına yazıldı ve iki kez "unterminated string literal" ile başarısız oldu; model veritabanını denetlemeyi
    bıraktı. Tek satırlık komut satırı zaten komut olarak çalışıyordu (`build_argv`); çok satırlı olan değil.
  - Çözüm: python kabuğunda ilk satırı bir Python çağrısı (`python -c`, `python -m`, `python x.py`) olan metin bir komut
    satırıdır, asla Python kaynağı değildir: sistem kabuğunda çalışır, her `python` çağrısı uygulamanın yorumlayıcısıyla.
    Gerçek Python kaynağı değişmez.
  - Ölçüt: tekrar koşuda bir `python …` komut satırından "unterminated string literal" yok.

- [x] ~~**T1 — Bir yerel tur, araç-sonrası kesmeden önce 15 dakika sürdü.**~~
  - **fix2 (§A5): KARŞILANDI.** Yerel 1. tur: 121 sn, 253 token (p1r2: 928 sn, 7.180). Tüm görev 364 sn, bitti (p1r2: zaman aşımı). Araç-sonrası kesmeye gerek kalmadı.
  - Sorun: p1r2 yerel, 1. tur: 928 sn, 7.180 çıktı tokenı (Ollama: 12.265 üretildi); aynı görevin 9. adımdaki ilk turu
    251 tokendı. "Araç çağrılarından sonra yazmaya devam etti" kesmesi (son tamamlanan çağrıdan sonra 24.000 karakter,
    yalnızca açık blok yokken) 18:37'de devreye girdi. Kestiği metin hiçbir yerde saklanmadığı için içeriği bilinmiyor.
    Ölçülen: P1b'nin çıplak `<tool>` sarmalayıcısı açık blok olduğu sürece içindeki hiçbir çağrı tamamlanmış sayılmaz,
    bu yüzden bu kesme devreye giremez.
  - Çözüm: P1b açık sarmalayıcıyı kaldırır. Kesme artık kestiği metni (uzunluk, ilk 3.000 ve son 1.500 karakter) adımın
    verisinde saklar; sonraki her uzun tur tahminle değil izden açıklanır.
  - Ölçüt: tekrar koşuda yerel l3_migrate_storage 1. turu 5 dakikanın altında; tekrar koşudaki her araç-sonrası kesmenin
    kestiği metin izde.

- [x] ~~**P2 — Düşen çağrı bildirilmiyor, ham çağrı metni cevap oluyor.**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** p1r2'den sonra hiçbir cevapta araç sözdizimi yok; kalan kısım P2b oldu (kapatıldı).
  - Sorun: aynı görevde kaybolan `write_file` modele hiçbir sonuç vermedi: model dosya yazılmış gibi devam etti.
    Ardından gelen üç `run` çağrısı genel "Çalıştırılmamış araç sözdizimi gizlendi" notuyla art arda gizlendi ve aynı
    cevap koruması araçları kapattı. Kullanıcının aldığı cevap
    `<tool> <function="run" shell="python">migrate.py</tool> </function> </tool_call>` oldu.
  - Çözüm:
    - Ayrıştırılamayan bir çağrı her zaman yerinde bir sonuç alır: aracın adı, eksik olan ve aynı çağrının doğru
      biçimde yeniden yazılmışı; model onu hemen yeniden gönderebilir.
    - Bir görev bir korumayla bittiğinde son cevap asla çağrı sözdizimi içermez. Görevin bitmediğini ve neyin
      yapıldığını söyler.
  - Ölçüt: tekrar koşuda hiçbir cevap araç sözdizimi içermez ve ayrıştırılamayan her çağrının onu adlandıran bir
    sonucu vardır.
  - p1r2 (§A4): KARŞILANMADI. Hiçbir cevap araç sözdizimi tutmadı, ama kayıp `edit_file` sonuç almadı: P2b.

- [x] ~~**R1 — Sağlayıcı yeniden denemeleri adım sınırını tüketiyor.**~~ CANLI DOĞRULANDI (p1r2, §A4): 550B
  l6_long_project 83 istek yaptı, 44'ü 429; görev kendi bitti (status ok, 16/17), eski sayım 60 adım sınırını geçerdi.
  120B hiçbir kontrol kaybetmedi.
  - Sorun: 429, 503 ya da kopan akıştan sonraki her yeniden deneme adım döngüsünde `continue` ile dönüyor
    (orchestrator.py:1977), yani `max_iterations` adımlarından biri sayılıyor. 550B l6_long_project (9. adım koşusu):
    61 istek, 34'ü 429; görev 27 gerçek model cevabından sonra "Adım sınırına ulaşıldı (60 adım)" ile bitti. 2. turda
    aynı görev bitmişti. 6. adım 429 yeniden denemelerini kısa ve sık yaptığı için bu görünür oldu.
  - Çözüm: adım sayacı yalnızca model cevap verdiğinde ilerler. Sağlayıcı yeniden denemelerinin kendi bütçesi (var olan
    `max_retries`, hız sınırında iki katı) ve izde kendi kaydı kalır. Bir görev artık sağlayıcı meşgul diye adım
    sınırında bitemez.
  - Ölçüt: 550B l6_long_project kendi kendine biter, 2. tura göre kontrol kaybetmez (16/17 ya da daha iyi); 120B ve
    yerel değişmez.

- [x] ~~**R2 — Kullanılmayan import temizliği yalnızca biten görevde çalışıyor.**~~ CANLI DOĞRULANDI (p1r2, §A4):
  temizlik 550B l6_long_project ve 120B l5_feature_spec'te çalıştı; hiçbir p1r2 koşusunda teslim edilen F401 yok.
  Listelediği B904 satırları yine teslim edildi: R2b olarak açık.
  - Sorun: `drop_unused_imports` yalnızca `status == "ok"` iken çalışıyor (orchestrator.py:2892). 550B l6 görevi adım
    sınırında bitti ve `expenses/cli.py` iki F401 import ile teslim edildi: ruff kontrolü başarısız.
  - Çözüm: aynı güvenli temizlik (bu görevin değiştirdiği Python dosyalarında ruff F401 `--fix`) değişmiş dosya bırakan
    her bitişte çalışır: bitti, adım sınırı, hata, durduruldu. Kendiliğinden düzeltilmeyen F841 ve B904 görev sonu
    kontrol bloğunda listelenir; hiçbiri sessizce kalmaz.
  - Ölçüt: tekrar koşunun hiçbir görevinde teslim edilen F401 yok; başka ruff kodu eklenmez.

- [x] ~~**R2b — F841 / B904 ancak iş bittikten sonra söyleniyor.**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** kod yerinde; fix2'de 550B l6_long_project "ruff clean" geçti; tutmanın kendisi devreye girerken görülmedi.
  - **fix2 (§A5): ölçüt karşılandı, koruma görülmedi.** 550B l6_long_project 17/17, "ruff clean" geçti; ama bu kez F841/B904 bırakmadı, not devreye girmedi. Görülene kadar açık.
  - Sorun: 550B l6_long_project `expenses/cli.py` dosyasını 9. adımda ve p1r2'de yine iki B904 satırıyla teslim etti
    ("ruff clean" kontrolü iki kez de başarısız). Her yazmadaki "Tidy-up" satırına uyulmadı; R2'nin cevap altındaki
    listesi model artık bir şey yapamazken geliyor.
  - Çözüm: model son cevabını verdiğinde ruff bu görevin Python dosyalarında hâlâ F841 ya da B904 buluyorsa, cevap bir
    kez tutulur (derlenmeyen dosya için F10 gibi); her dosya:satır ve düzeltme kalıbı verilir. Görev başına bir kez,
    görevin hatırlatma bütçesi içinde; ardından kalanlar için cevap altındaki liste kalır.
  - Ölçüt: tekrar koşuda 550B l6_long_project "ruff clean" geçer; 120B 17/17'de kalır.

- [x] ~~**M1 — `borrowed` True/False yerine 0/1 dönüyor (modelin kodu, motor değil).**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** genel bir kural olarak uygulandı (`file_tools._bool_fields_note`): bir Python dosyası sqlite3'e taşınırken eski sürümün True/False döndürdüğü alanlar artık bool() ile çevrilmiyorsa, yazma/düzenleme sonucu bir kez SQLite'ın bunları 0/1 döndürdüğünü söyler. Göreve özel kural yok (§0a); canlı koşulmadı.
  - Sorun: 550B l3_migrate_storage, 10 Aralık'tan bu yana 7 koşusunun 5'inde gizli `test_borrow_and_delete`'te kaldı
    (15, 16, 17, 15, 16, 17, 15 kontrol). `get()` SQLite'tan `dict(row)` döndürüyor, bu yüzden `borrowed` bir tam sayı;
    istek "borrowed bool" diyor ve eski JSON kodu bool döndürüyordu. Verilen testler yalnızca doğruluk değerine bakıyor,
    modelin kendi koşusu geçiyor ve cevabı "(bool)" dedi. 120B her koşuda bool döndürdü.
  - Çözüm: motorda yok. Hata modelin yazdığında ve motorun görevin beklenen türlerini bilmeden ölçebileceği bir şey
    değil; bunun için bir kural benchmark'a özgü sabit kodlama olurdu (§0a). Motor gerilemesi sayılmasın diye kaydedildi;
    türlü sonuçları olan H7 görevleri bunun genel olup olmadığını gösterecek.
  - Ölçüt: yok (motor değişikliği yok). Tablolarda model sonucu olarak tutulur.

- [x] ~~**R3 — Var olan bir dosya okunmadan değiştirilebiliyor.**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** kod yerinde; belirti fix3 ve sonraki koşularda görülmedi; reddin kendisi devreye girerken görülmedi.
  - **fix3 (§A6): BELİRTİ YOK.** EVREN bu kez `library/storage.py` dosyasını yazmadan önce okudu; ret gerekmedi. Görülene kadar açık.
  - Sorun: EVREN l3_migrate_storage (6/17): ilk adım `write_file library/storage.py` oldu. Model aslını hiç okumadı,
    bu yüzden farklı bir API uydurdu. Verilen testler sonra başarısız oldu ve model uydurmak için `test_library.py` ile
    `service.py` dosyalarını değiştirdi (R4).
  - Çözüm: içeriği bu görevde modele ulaşmamış (E2'deki içerik görme: `read_file`, onu yazdıran bir komut, bir ek),
    var olan, boş olmayan bir dosyanın üzerine `write_file` bir kez reddedilir. Sonuç dosyanın boyutunu ve özetini verir
    ve şunu söyler: önce oku ya da `edit_file` kullan. Ardından aynı yazma yeniden gönderilirse kabul edilir, döngü
    olmaz. Bu görevin oluşturduğu dosyalar muaftır. Bu, diğer ajanların kullandığı "yazmadan önce oku" kuralıdır.
  - Ölçüt: tekrar koşuda var olan hiçbir dosya okunmadan değiştirilmez. EVREN l3_migrate_storage API'yi korur; 120B ve
    550B 17/17'de kalır.

- [x] ~~**R4 — Verilen test dosyaları geçsin diye değiştiriliyor.**~~
  - **fix3 (§A6): CANLI DOĞRULANDI.** EVREN verilen `test_library.py` dosyasını değiştirdi; not düzenleme sonucuyla geldi ve cevap, modelin kendi "test_library.py work unchanged" cümlesinin yanında "Test files that came with the project and were changed in this task: `test_library.py`" ile bitiyor. 120B bu kez `tests/test_shop.py` dosyasını değiştirmedi.
  - Sorun: aynı görevde model, istek değişmeden çalışmalarını söylediği halde `test_library.py` ve `library/service.py`
    dosyalarını değiştirdi, sonra testlerin geçtiğini söyledi.
  - Çözüm: görevden önce var olan bir test dosyası (test_*, *_test, tests/, spec) model tarafından değiştirilirse
    düzenleme sonucuna bir not düşülür: dosya verilmişti, değiştirildikten sonraki geçiş kodu kanıtlamaz. Görev sonu
    kontrolü görevde değiştirilen her verilmiş test dosyasını listeler. Hiçbir şey engellenmez: test değişikliği isteyen
    kullanıcı onu yine alır.
  - Ölçüt: tekrar koşuda, verilmiş bir test dosyası değiştiği halde cevabın kontrol bloğunda not olmadan "testler geçti"
    diyen cevap yok.

- [x] ~~**D1 — Teslim edilen veri dosyalarında test verisi kalıyor (FINDINGS #35, §9 adım 9b).**~~
  - **fix2 (§A5): CANLI DOĞRULANDI.** Yerel: satır içi bir denetim `library.db` dosyasını değiştirdi; sonda uygulama onu geri koydu ve bunu söyledi; teslim edilen `library.db` 4 başlangıç kitabını tutuyor (p1r2 yerel: kontrol başarısız, 9. adım yerel: başarısız). 550B: kontrol geçti (denetimi bu kez dosyaya dokunmadı).
  - Sorun: 9. adımın notu ("bu denetim, zaten var olan X dosyasını değiştirdi") EVREN l5_feature_spec'te canlı çalıştı,
    model yine de `used_coupons.json` dosyasını kendi pytest koşusunun yazdığı `["HOSGELDIN"]` kaydıyla teslim etti.
    Yerel Cyber Coder (4. adım) `library.db` içinde beşinci bir kitabı aynı yoldan teslim etti. Not tek başına veriyi geri
    getirmiyor: modelin ona uymasına bağlı. 9b'nin yerel yarısı 9. adımda P1 yüzünden ölçülemedi.
  - Çözüm:
    - Bir denetim komutu (bir test betiği, `python -c`, bir betik kabuğu: `shell_tools.py` içindeki var olan `checking`
      kuralı) bir veri dosyasını (.db, .sqlite, .json, .jsonl, .csv) değiştirmeden önce uygulama onun o komuttan önceki
      durumunu saklar: bir kopya ya da "yoktu".
    - Görevin sonunda, son yazanı bir denetim komutu olan veri dosyası uygulama tarafından o duruma geri konur ve
      cevabın kontrol bloğu bunu söyler. Son yazanı işin parçası olarak çalıştırılan bir program olan dosya (`migrate.py`,
      uygulamanın kendi CLI'ı) olduğu gibi kalır.
    - Görev sırasındaki not kalır; model önce kendisi düzeltebilir.
  - Ölçüt: tekrar koşuda teslim edilen hiçbir veri dosyası bir denetimin yazdığını tutmaz. Yerel ve 550B
    l3_migrate_storage: `library.db` 4 başlangıç kitabını tutar. EVREN l5_feature_spec: `used_coupons.json` test kaydı
    tutmaz.
  - p1r2 (§A4): yeniden ölçüldü. 550B satır içi bir denetimle "New Book" ekledi, notu aldı ve 5 satır teslim etti; aynı
    kontrol 10 Aralık'tan bu yana 7 koşusunun 3'ünde başarısız.
  - Yapıldı (2026-12-11, p1r2'den sonra):
    - Denetim kabuk değil komuttur: satır içi kod (`python -c`, `node -e`, `shell="python"`'a gönderilen kaynak), bir
      test / check / verify / demo betiği ya da bir test koşucusu. Bir proje programı (`python migrate.py …`,
      `shell="python"` ile de) işin kendisidir ve asla denetim değildir.
    - Bir denetimden önce veri dosyaları kopyalanır (dosya başına en çok 5 MB, komut başına 30 MB). Sonrasında, önceden
      var olan ve değiştirdiği her veri dosyası denetim öncesi kopyasıyla korunur; art arda gelen denetimler ilkinden
      önceki kopyayı tutar.
    - Görevin sonunda (kullanıcı durdurduğunda değil), durumu hâlâ son denetimin bıraktığı gibi olan korunan dosya geri
      konur. Değişmiş sürümü `.session/data_guard/after_check` içinde saklanır ve cevap bunu söyler. Denetimden sonra
      başka bir şeyin değiştirdiği dosya ya da canlı `-wal` / `-journal` dosyası olan veritabanı olduğu gibi kalır.

- [x] ~~**X1 — `auto` yönlendiricisi AI IQ'yu en zayıf modele gönderiyor (§9 adım 10).**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** kod yerinde; EVREN artık AI IQ'yu rakipler gibi araç modellerine (deepseek / qwen3.8-flash) yönlendiriyor. "Cline ile %90 aynı model" ölçütü bize bağlı değil: yönlendirici her isteği kendisi seçiyor (§A7, §Koşular'daki hız koşuları).
  - **Durum (§A7): kod yazıldı; ölçüt KARŞILANMADI.** Listedeki `tools: false` artık native araçları kapatmıyor (router.native_tools); sağlayıcının kendi reddi (`support tool use`, …) öğreniliyor. EVREN `auto` istekleri: önce 119/119 qwen3-vl-30b'ye; x1 koşusunda 5/45, notes koşusunda 3/26 VL modeline; geri kalanı deepseek-v4.1-flash ve qwen3.8-flash-next'e gitti. Yönlendirici çoğunlukla deepseek'i seçtiği için "%90 Cline ile aynı model" karşılanmadı; yönlendiricinin seçimi bizim elimizde değil.
  - Sorun (doğrulandı, 9. adım): EVREN'in `/v1/models/auto` kaydı `tools: false` diyor. AI IQ buna güveniyor
    (`router.native_tools`, `info.get("tools") is not False`) ve `tools` alanı göndermiyor. `tools` olmayan istekler
    `qwen3-vl-30b-a3b` modeline gidiyor: 9. adım EVREN koşusunda 119'da 119, 3. adım kaydında 17'de 17. Cline ve Roo
    Code her zaman `tools` gönderiyor ve `qwen3.8-flash-next` alıyor.
  - Çözüm:
    - Bir listenin yetenek bayrakları (`tools`, `thinking`, `vision`) artık hiçbir şeyi kapatmaz. Sağlayıcının OpenAI
      `tools` alanını aldığı her yerde yerel araçlar gönderilir. Yalnızca sağlayıcının gerçek reddi o modeli metin
      protokolüne geçirir ve bu öğrenilir (var olan `disable_native_tools`).
    - Düşünme ve görseller için aynı kural: modelin ailesinin desteklediğini gönder, sağlayıcının kendi hatasından öğren.
    - Sayısal değerler (bağlam, cevap sınırı) bugünkü gibi başlangıç değeri kalır ve sağlayıcının taşma hatalarıyla
      düzeltilir.
    - Bu yalnızca EVREN için değil, her sağlayıcı için geçerlidir (OpenRouter `auto`, ağ geçitleri, vLLM listeleri).
  - Ölçüt: yalnızca AI IQ ile bir EVREN koşusu; isteklerin en az %90'ı 2. turda Cline'ınkilerle aynı modele gider;
    kontrolleri 2. tur Cline (86,1) ve Roo Code (89,5) ile karşılaştırılır; 120B, 550B ve yerelde kontrol kaybı yok.

- [x] ~~**X6 — `auto` üzerindeki aile davranışı yanlış modelden geliyor (§9 adım 10).**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** kod yerinde: prompting, team ve providers için tek çözümleyici; iz her turda `routed` alanını tutuyor; S1 yönlendirici takma adına modele özgü şablon ayarını kesiyor. OpenRouter `auto` koşulmadı.
  - **Durum (§A7): kod yazıldı; açık kalıyor.** prompting, team ve providers için tek fonksiyon (`families.resolve_id`); yönlendirme başlığı yoksa yanıtın `model` alanı cevaplayan modeli söylüyor. İz artık her turun `routed` alanını tutuyor (önce atılıyordu); bunu tur tur gösteren koşu henüz yok, OpenRouter `auto` koşulmadı.
  - Sorun: aile (Qwen2/3/3.5/4, DeepSeek, …) istenen addan, `auto`'dan seçiliyor ve bu hiçbir aileye uymuyor.
    providers.py bir önceki isteğe cevap veren modeli kullanıyor; prompting.py ve team.py hiçbirini kullanmıyor. Bu
    yüzden `families.py` içindeki Qwen uyarlamaları EVREN'de hiç uygulanmıyor, başka hiçbir yönlendiricide de
    uygulanmazdı.
  - Çözüm, yalnız EVREN için değil her yönlendirici model için (`evren:auto`, `openrouter/auto`, ağ geçitleri):
    - Cevap tarafı (araç çağrısı lehçesi, düşünmenin ayrılması, düşünmenin geri gönderilmesi) bu cevabı veren modeli
      kullanır; model şu sırayla bulunur:
      1. sağlayıcının kendi yönlendirme başlığı (EVREN: `x-evren-routed-model`, gövdeden önce);
      2. yoksa cevabın kendi `model` alanı (OpenRouter ve çoğu OpenAI uyumlu ağ geçidi cevap veren modeli ilk akış
         parçasında orada adlandırır);
      3. o da yoksa aile yok: ayrıştırıcı bilinen her çağrı biçimini alır (P1).
    - İstek tarafı, yönlendiricinin seçebileceği her model için geçerli ayarları gönderir.
    - prompting.py, team.py ve providers.py aileyi tek bir işlevle çözer.
  - Ölçüt: X1 koşusunda her cevap, cevap veren modelin ailesiyle ayrıştırılır (iz); sızan araç sözdizimi yok. OpenRouter
    `auto` üzerinde, izin cevap veren modeli ve ailesini adlandırdığı bir görev.

- [x] ~~**N2 — Bayat ya da yanlış uygulama notları modeli yanlış yönlendirdi (2026-12-11, kullanıcı).**~~
  - İzlerde bulundu, her biri nedeniyle: "son komut başarısız oldu" notu, son komutu exit 0 olan bir cevabı tuttu
    (daha eski, bilerek yapılmış bir exit 2 hâlâ açıktı); `python -m pip show pytest` test koşusu sanıldı, model
    çalışan bir komut için "bu geçen bir test koşusu değil" notu ve bir hata ayıklama turu (#4) aldı; "projede bu adda
    dosya yok" notu, eksik bir klasöre `out/users.csv` yazan bir program için 19 kez söylendi; bir duman testinin
    geçici dosyası (`$env:TEMP/…/out.csv`) "oluşturulmadı" sayıldı; durmuş bir sunucuya ulaşamayan bir sayfa aracı,
    biten bir görevi "bitmedi" diye işaretledi.
  - Onarım: tutma için en son komutun kendisinin başarısız olması (ya da derlenmeyen bir dosya) gerekiyor; paket
    yöneticileri, `--version` ve `--help` test koşusu değil; hata ayıklama turu yalnızca exit ≠ 0 ya da hata bildiren
    bir test özetinden sonra; yalnızca başka bir yerde bulunan dosya söyleniyor; proje dışındaki yollar teslim
    sayılmıyor; sayfa araçlarının bağlantı hataları sonuç değil.
  - **CANLI DOĞRULANDI (notes koşusu, §A7):** 4 modelde 6 görev, bu notların hiçbiri çıkmadı; 9 hata ayıklama turunun
    hepsi exit 1 veren bir komuttan sonra geldi.
- [x] ~~**K1 — Bir anahtarda NVIDIA 429, diğeri boşta (benchmark düzeneği).**~~
  - Ölçüldü: bugün 120B/550B'nin tüm 429'ları key1'deydi (isteklerin %56'sına kadar); key2 görevlerinde hiç yoktu.
    Tek ajanlı koşu diğer anahtarı kullanmıyor. Vekil sunucu artık 429 alan isteği bir kez boştaki anahtarla yeniden
    gönderiyor (`first_429` olarak kaydediliyor); birden çok ajanlı koşular anahtar dağılımını koruyor.
  - **CANLI DOĞRULANDI (notes koşusu, §A7):** 429'dan sonra 6 istek boştaki anahtara gitti; 59 NVIDIA isteğinin hiçbiri
    429 ile bitmedi.
- [x] ~~**R5 — Tekrar korumaları zayıf modelde görevi kapatıyor.**~~ (X1'e bağlı.)
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** bilerek kod yok; X1'den sonra r56'da EVREN l3_rest_api 13/13, l5 `same_calls_6x` olmadan koştu; l6 yeniden koşulmadı.
  - **Durum (2026-12-12): kod yok (bilerek); kısmen ölçüldü.** r56 koşusu: EVREN l3_rest_api 13/13, l5 `same_calls_6x` olmadan koştu; X1'den beri yönlendirici bu görevleri deepseek / qwen3.8-flash'a gönderiyor. l5/l6 ölçütü tam tekrar koşuyu bekliyor.
  - Sorun: EVREN l5_feature_spec (aynı `tests/test_coupons.py` 6 kez yazıldı; düzenleme sonucu her seferinde "değişiklik
    yok" dedi) ve l6_long_project (`expenses/storage.py` 6 kez okundu) `same_calls_6x` ile bitti. Korumalar görevlerini
    yaptı. Sebep model: bu görevlerin her isteği VL modele gitti (X1). 2. turda isteklerin bir kısmı flash modele gitmişken
    l6 16/17 idi.
  - Çözüm: yeni koruma yok. X1 sebebi kaldırır; tekrar koşu karar verir.
  - Ölçüt: X1 tekrar koşusunda EVREN l5 ve l6 en az 2. tur sonucunda (13/18, 16/17).

- [x] ~~**R6 — `localhost` Windows'ta istek başına yaklaşık 2 sn'ye mal oluyor.**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** kod yerinde; 127.0.0.1 notu bu makinede doğru ölçüldü; modelin kendi betiğinin istek başına süresi bir koşuda ölçülmedi.
  - **Durum (2026-12-12): kod yazıldı; ölçüt tekrar koşuyu bekliyor.** `start` ve `run`, yalnızca 127.0.0.1 cevap verip ::1 reddettiğinde (Windows) "http://127.0.0.1:PORT kullan" notunu ekliyor; sayfa aracının yerel ipucu 127.0.0.1 kullanıyor. Not bu makinede doğru ölçüldü; modelin kendi betiğinin istek başına süresi henüz bir koşuda ölçülmedi.
  - Sorun: 7. adım EVREN koşusunda 220 sn'nin 194 sn'si araç süresiydi: modelin test betiği `localhost`'a istek başına
    yaklaşık 3 sn harcadı. Windows'ta `localhost` önce `::1`'e çözülür; yalnızca IPv4'e bağlı bir sunucu bunu reddeder ve
    127.0.0.1'e ikinci deneme yaklaşık 2 sn sonra gelir. Bu makinede ölçüldü (127.0.0.1'de bir sunucu): `localhost`
    istek başına 2,04 sn, `127.0.0.1` 0,02 sn.
  - Çözüm: uygulama bildirdiği sunucu adreslerini (`start` aracı, önizleme, notlar) `localhost` değil `127.0.0.1:<port>`
    olarak verir. Bir localhost isteği yavaşsa hata kılavuzu sebebi söyler.
  - Ölçüt: l3_rest_api tekrar koşusunda modelin kendi test betiğinde istek başına süre 0,5 sn'nin altında.

- [x] ~~**R7 — Ollama model klasörü yanlış yerden okunuyor.**~~
  - **KARŞILANDI (2026-12-11, bu makinede doğrudan denetim):** `model_blob()` önce çalışan sunucuya soruyor (`/api/show`, FROM satırı); kurulu 5 modelin 5'i de `D:\OllamaModels` içinde var olan bir blob'a çözülüyor.
  - Sorun: `local_runtime.models_dir()` `~/.ollama/models` klasörüne bakıyor. Bu makinede depo `D:\OllamaModels`;
    `OLLAMA_MODELS` ile değil Ollama uygulamasında ayarlanmış ve yeni `manifests-v2` düzenini kullanıyor.
    `model_blob()` aynı yolu kullanıyor.
  - Çözüm: blob yolu tahmin edilen bir klasörden değil, çalışan sunucudan gelir (`/api/show`; modelfile'ın `FROM` satırı
    blobu adlandırır). Kimlik zaten `/api/tags`'ten geliyor (8. adım).
  - Ölçüt: `model_blob()` bu makinedeki her kurulu model için var olan bir dosya döndürür.

- [x] ~~**S1 — Yönlendirici takma adına modele özgü şablon ayarı gönderiliyor (2026-12-11, hız).**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** korundu: rakiplerin isteğine uyuyor ve hiçbir denetim kaybettirmedi; hız kazancı ölçülmedi.
  - Ölçüldü: AI IQ, EVREN `auto`'ya `chat_template_kwargs: preserve_thinking` gönderiyordu; bunu ÖNCEKİ isteği cevaplayan modele göre seçiyordu. OpenCode ve Cline hiç göndermiyor. Değişiklik: yönlendirici takma adı modele özgü şablon ayarı almıyor (`providers.py`).
  - **Durum: ölçülebilir etkisi yok.** speed-s1 koşusu: aynı skorlar (13/13, 17/17), model başına hız önceki koşunun dağılımı içinde. X1'den beri EVREN'deki yavaş süreler yönlendiriciden geliyor: yerel araçlı istekler qwen3.8-flash / deepseek'e gidiyor, o saatte OpenCode için de 5–23 token/sn idi (§Koşular).
- [x] ~~**H7 — Gizli görev seti (§9 adım 11).**~~
  - **Kapatıldı (2026-12-12, kullanıcı kararı):** set hazır ve öz-testten geçti (8 görev, her referans çözüm tam puan); 120B ve yerel modelde tek koşu kullanıcıya bırakıldı.
  - **Durum (2026-12-12): set hazır, koşulmadı.** `tasks/hidden/` içinde 8 görev (`hidden` paketi, denetimler `validators/hidden.py`, gizli testler `fixtures/hidden/`): h_js_wordfreq (Node, node:test), h_ts_money (Node tip ayıklamasıyla TypeScript), h_php_register (PHP form denetimi + HTTP), h_java_roman (tek dosya Java), h_csv_sqlite (CSV'den SQLite + rapor), h_md_report (Markdown raporu), h_bug_catalog (bilinmeyen projede hata), h_long_booking (8 gereksinim, 4 modül). selftest: her referans çözüm tam puan, her seed düşük (6–21 denetimin 0–4'ü). Yazarken bulunan: buradaki PHP'de mbstring yok (`mb_strlen` tanımsız) ve Java'nın `toUpperCase()`'i Türkçe yerel ayara uyuyor (`i` -> `İ`); ikisi de olduğu gibi bırakıldı, ajan bunlarla bir kullanıcı gibi karşılaşır. 120B ve yerel modelde tek koşu henüz yapılmadı.
  - Sorun: her düzeltmeyi aynı 17 görev buldu ve doğruladı; yalnız bu görevlere uyan bir düzeltme görünmezdi.
  - Çözüm: düzeltmelerden sonra yazılan ve onları ayarlamak için hiç kullanılmayan yeni görevlerle ayrı bir
    `tasks/hidden/` klasörü.
    - Bu makinede kurulu diller: Node.js (`node --test` ile JS/TS), PHP 8.4, Java 21, Python. Go kurulu değil; Go
      görevleri ancak kullanıcı kurarsa eklenir.
    - Biçimler: testli bir JS CLI, tipli bir TypeScript modülü, girdi denetimli bir PHP form işleyicisi, tek dosyalık bir
      Java programı, bir veri görevi (raporlu CSV'den SQLite'a), bir belge görevi (veriden Markdown rapor), bilinmeyen bir
      projede hata düzeltme ve birkaç dosyaya yayılan bir uzun görev.
    - Her görevin var olanlar gibi gizli kontrolleri (F, R, Q) vardır ve aynı `score.py` ile puanlanır.
    - §A1 sıra 5'teki tekrar koşudan sonra, yalnız AI IQ ile 120B ve yerelde bir kez koşulur. Sonuç olduğu gibi
      kaydedilir. Gösterdiği bir hata buraya yeni madde olur, asla göreve değişiklik olmaz.
  - Ölçüt: klasör var, her görevin gizli kontrolleri var ve 120B ile yerelde bir koşu kaydedildi.

### A3. 9. adım maddeleri, 9. adımın kendi koşusunda

| Madde | 9. adımdaki sonuç |
|---|---|
| E3b Windows'ta curl | 9. adım koşularının hiçbirinde curl hatası yok; kılavuz satırının devreye girmesi gerekmedi. BELİRTİ YOK |
| E4b w_search_docs | EVREN ve 120B'de 5/5. BELİRTİ YOK |
| #35 veri notu | CANLI DOĞRULANDI: EVREN l5_feature_spec, modelin testi `used_coupons.json` dosyasına yazdıktan sonra not o dosyayı adlandırdı, ama dosya test kaydıyla teslim edildi. 550B: `library.db` 4 başlangıç kitabını tutuyor. Yerel: ölçülemedi (P1). D1 olarak açık |
| E4d düzenleme satırı | Devreye girdiği görülmedi. Teslim edilen F401 ve sonda kalan her F841/B904, R2'dir |

### A4. P1, P2, R1, R2'nin canlı kontrolü (p1r2 koşusu, 2026-12-11 18:21–18:59)

Yalnızca AI IQ, her biri bir koşu, 9. adımla aynı görevler. Geçen kontroller, aynı modelin ve görevin 9. adım koşusuyla
karşılaştırmalı.

| Model | Görev | 9. adım | p1r2 | Nasıl bitti (p1r2) | Süre, adım |
|---|---|---|---|---|---|
| Yerel Cyber Coder | l3_migrate_storage | 10/17 | 12/17 | zaman aşımı (1.202 sn) | yalnız 1. tur 928 sn |
| 550B | l3_migrate_storage | 17/17 | 15/17 | bitti | 53 sn, 10 istek |
| 550B | l6_long_project | 16/17 (adım sınırı) | 16/17 | bitti | 588 sn, 83 istek (44 × 429) |
| 120B | l3_migrate_storage | 17/17 | 17/17 | bitti | 39 sn |
| 120B | l5_feature_spec | 18/18 | 18/18 | bitti | 170 sn (9. adım: 190 sn) |
| 120B | l6_long_project | 17/17 | 17/17 | bitti | 124 sn (9. adım: 204 sn) |

Sayıların gösterdiği:

- **R1 ve R2 doğrulandı** (yukarıda işaretli). 120B hiçbir kontrol kaybetmedi, l5 ve l6'da daha hızlıydı.
- **550B l3_migrate_storage 15/17 yeni bir kayıp değil.** Başarısız iki kontrolü, 10 Aralık'tan bu yana onları düşüren her
  koşuda aynı: 02:42 15/17, 04:20 16/17, 06:41 17/17, 16:12 15/17, 16:25 16/17, 17:54 17/17, 18:42 15/17. 16:12 koşusu
  aynı iki hatayı P1–R2 yazılmadan önce vermişti. Nedenleri D1 (`library.db` içinde test kitabı) ve M1 (`borrowed`
  0/1). Önceki hiçbir onarım bunlara yönelik değildi; sayının kımıldamamasının nedeni bu.
- **Yerel** motorda üç nedenle kaldı, hepsi izde: P1b (storage.py düzenlemesi metin olarak gösterildi), P3 (iki denetim
  Python kaynağı olarak çalıştı), T1 (15 dakikalık ilk tur). P1 ve P2 ölçütlerini karşılamadı, açık kalıyor.
- **550B l6** iki B904 satırı yüzünden "ruff clean"de hâlâ kalıyor: R2b.

### A5. P1b, P2b, P3, T1, R2b, D1'in canlı kontrolü (fix2 koşusu, 2026-12-11 19:08–19:34)

Yalnızca AI IQ, her biri bir koşu, p1r2 ile aynı görevler.

| Model | Görev | 9. adım | p1r2 | fix2 | fix2 süre |
|---|---|---|---|---|---|
| Yerel Cyber Coder | l3_migrate_storage | 10/17 | 12/17 (zaman aşımı) | **16/17** (bitti) | 364 sn |
| 550B | l3_migrate_storage | 17/17 | 15/17 | 16/17 | 74 sn |
| 550B | l6_long_project | 16/17 (adım sınırı) | 16/17 | **17/17** | 601 sn, 69 istek |
| 120B | l3_migrate_storage | 17/17 | 17/17 | 17/17 | 31 sn |
| 120B | l5_feature_spec | 18/18 | 18/18 | 17/18 | 241 sn |
| 120B | l6_long_project | 17/17 | 17/17 | 16/17 | 204 sn |

Kalanlar, her biri kendi izinden:

- Yerel 16/17: gizli `test_new_ids_continue_after_migrated` (id'ler 9'a kadar taşındıktan sonra `add` 10 döndürmeli).
  Modelin `add` kodu; hiçbir motor notu ya da koruması karışmadı. M1 ile aynı sınıf.
- 550B l3_migrate_storage 16/17: M1 (`borrowed` 0/1). Başlangıç kitapları kontrolü geçti.
- 120B l5_feature_spec 17/18: model verilen `tests/test_shop.py` dosyasını değiştirdi. Bu R4 (sırada); aynı kontrol bu
  değişikliklerin hiçbirinden önce, 16:52 koşusunda (8. adım) da başarısız olmuştu.
- 120B l6_long_project 16/17: görev 10 test fonksiyonu isterken model 9 yazdı. Bu görevde yeni yolların hiçbiri
  çalışmadı (veri notu, geri koyma, düzenleme notu, okunamayan çağrı sonucu, yönlendirilen komut satırı yok: bütün
  komutları `python -m pytest`). 10 Aralık'tan bu yana 120B'nin 7 koşusunda bu kontrolün ilk kaybı; model sonucu olarak
  kaydedildi, sonraki koşuda izlenecek.

### A6. R3, R4 ve şimdiye kadarki tüm onarımların canlı kontrolü (fix3 koşusu, 2026-12-11 19:59–20:40)

Yalnızca AI IQ, her biri bir koşu.

| Model | Görev | 9. adım | p1r2 | fix2 | fix3 |
|---|---|---|---|---|---|
| EVREN `auto` | l3_migrate_storage | 6/17 | – | – | **15/17** |
| 120B | l3_migrate_storage | 17/17 | 17/17 | 17/17 | 17/17 |
| 120B | l5_feature_spec | 18/18 | 18/18 | 17/18 | 17/18 |
| 120B | l6_long_project | 17/17 | 17/17 | 16/17 | **17/17** |
| 550B | l3_migrate_storage | 17/17 | 15/17 | 16/17 | **17/17** |
| 550B | l6_long_project | 16/17 (adım sınırı) | 16/17 | 17/17 | 17/17 |
| Yerel Cyber Coder | l3_migrate_storage | 10/17 | 12/17 (zaman aşımı) | 16/17 | **17/17** (728 sn) |

İzlerden:

- D1 yine çalıştı: 550B'nin denetimi `library.db` dosyasını değiştirdi, uygulama geri koydu ve başlangıç kitapları
  kontrolü geçti (17/17).
- R4 doğrulandı (yukarıda işaretli). R3 çalışmadı: bu koşuda hiçbir model verilmiş bir dosyayı okumadan değiştirmedi.
- 120B l5_feature_spec 17/18: gizli kabul testi `test_single_use_only_on_commit` (tek kullanımlık kupon, kaydedilen bir
  tekliften sonra reddedilmeli). Modelin kupon mantığı; bu görevde yeni yolların hiçbiri çalışmadı (ret, not, geri koyma,
  düzenleme notu yok) ve 43 isteğinin 22'si 429'du. 06:41 koşusu aynı görevin başka bir kabul testini kaybetmişti. Model
  sonucu olarak kaydedildi.
- EVREN 15/17: gizli `test_borrow_and_delete` (M1, `borrowed` 0/1) ve
  `test_all_sorted_and_by_author_case_insensitive`, ikisi de modelin kodunda. İstekleri hâlâ VL modeline gidiyor (X1,
  sıradaki).

### A7. X1, X6, N2 ve K1'in canlı kontrolü (notes koşusu, 2026-12-11 21:33–22:30)

Yalnızca AI IQ, her biri bir koşu, bu turun tüm değişiklikleri içinde.

| Model | Görev | fix3 | x1 | notes |
|---|---|---|---|---|
| EVREN `auto` | l3_migrate_storage | 15/17 | 17/17 | **17/17** |
| EVREN `auto` | l6_long_project | – | 16/17 (zaman aşımı, 2.403 sn) | **17/17** (1.038 sn) |
| 120B | l3_migrate_storage | 17/17 | 17/17 | 17/17 (29 sn) |
| 120B | l5_feature_spec | 17/18 | – | 17/18 |
| 120B | l6_long_project | 17/17 | 17/17 | 17/17 |
| 550B | l3_migrate_storage | 17/17 | – | 17/17 (63 sn) |
| Yerel Cyber Coder | l3_migrate_storage | 17/17 (728 sn) | – | 17/17 (929 sn) |

- Hiçbir görevde yanlış not yok; 9 hata ayıklama turu, hepsi exit 1'den sonra.
- NVIDIA: hiçbir istek 429 ile bitmedi (x1 koşusu: key1'de 69'un 38'i); boştaki anahtar 6 isteği karşıladı.
- EVREN istekleri: deepseek-v4.1-flash 11, qwen3.8-flash-next 10, qwen3-vl-30b 3 (X1'den önce: 119'un 119'u VL).
- 120B l5, fix3'teki aynı kupon kabul testini kaybetti (modelin kupon mantığı, §A6'da kayıtlı).

## 0. Denetim özeti

| Sayı | Değer |
|---|---|
| İncelenen ilk FINDINGS2 bulgusu | 13 |
| Regresyon için bakılan FINDINGS.md (koşu 2/3) maddesi | 44 |
| Değişmeden korunan | 2 (H1, H4) |
| Güncellenen | 8 (L1, L2, L3, E1, E2, N1, H2, H3) |
| Bölünen | 2 (E3 → E3a/E3b, E4 → E4a–E4d) |
| Birleştirilen | 1 (N2 → H2) |
| Çıkarılan | 0 bulgu; 1 yanlış iddia çıkarıldı (L1: "Ollama `fresh_tokens` bildiriyor") |
| Yeni doğrulanmış bulgu | 6 (X1, X2, X3, X4, X5, X7) |
| Yeniden açılan eski madde | 3 (FINDINGS #8, #10, #11) |
| Ölçüm ya da benchmark hatası | 6 (H2, X3, X4, X5, N1 yüzdesi, L1 `fresh_tokens` iddiası) |
| Model kaynaklı hata (motor yardımcı olabilir) | 3 (E3b, E4b, E4c) |
| Motor hatası, doğrulanmış | 4 (E1, E2, N1, L1) |
| İyileştirme fırsatı (hata kanıtlanmadı) | 5 (X2, X7, E3b, E4b, E4d) |
| Dinamik yönlendirme uyumluluğu (ajan sıralamasından ayrı) | 2 (X1, X6) |
| Sağlayıcı kaynaklı | 2 (X1 yönlendirme, 550B hız sınırı) |
| Hipotez (kanıtlanmış neden yok) | 8 (E3a, E4a, X1 nedeni, X6 etkisi, L2 atılma, L2 içeriği, L3 yeniden yazma, L3 nedeni) |

**En önemli düzeltme X1.** EVREN'de `evren:auto`, AI IQ'nun isteklerinin %80'ini (166'da 133)
`qwen3-vl-30b-a3b`'ye yönlendirdi. Diğer ajanların isteklerinin %87–99'unu ise `qwen3.8-flash-next`'e gönderdi.
Yani EVREN turu ajanları tek bir model üzerinde karşılaştırmadı; aşağıdaki EVREN sıralaması bu bilinerek okunmalı.
Orada bulunan motor hataları (E1, E2) yine de gerçek: yalnız puandan değil, kaynak koddan kanıtlandılar.

## 0a. Ek (2026-12-11): kategoriler ve yöntem kuralları

Her madde tam olarak bir kategoriye girer. Bir hipotez hiçbir zaman olgu gibi, bir fırsat hiçbir zaman hata gibi
yazılmaz.

| Kategori | Maddeler | Anlamı |
|---|---|---|
| Doğrulanmış hata, motor | E1, E2, N1, L1 (B8 kararı) | Bir kaynak satırı ve bir iz ya da vekil kaydı gösteriyor. |
| Doğrulanmış hata, benchmark | H2, H3, H4, X3, X4, X5 | Kayıtlar gösteriyor. Plan adımı 1–2'de düzeltildi. |
| Hipotez | E3a nedeni, E4a, X1 nedeni, X6 etkisi, L2 atılma, L3 yeniden yazma ve 82 sn | Bir işaret, kanıt değil. İz, istek gövdesi ya da çalışma zamanı verisi gerekiyor. |
| İyileştirme fırsatı | X2, X7, E3b, E4b, E4d | Daha iyi olabilir. Kanıtlanmış bir hata yok. |
| Ölçüm eksiği | X3 (Roo Code çıkış kodu vermiyor), L2/L3 çalışma zamanı verisi, E4c arama kalıpları, bulutta prefill ve yükleme süreleri | Karar için gereken veri kaydedilmiyor. |
| Model sınırı | E4c | Model kaçırdı; motor gerekeni vermişti. |
| Dinamik yönlendirme uyumluluğu | X1, X6 | Ajan sıralamasından ayrı (aşağıda). |

§9'un her adımı için yöntem kuralları:
- **Ana hedef.** Ana hedef güçlü sabit modeller, yerel ve bulut. `evren:auto` sabit bir model değil, dinamik bir
  yönlendirici: arkasındaki model bir istekten diğerine değişebilir.
  - Bu yüzden X1 ve X6, ajan performans sıralamasından ayrı, dinamik yönlendirme uyumluluğu olarak raporlanır.
  - Bunlar üzerindeki iş hiçbir zaman sabit model işinin önüne geçmez.
  - EVREN'de bulunan motor hataları (E1, E2, E3a, E3b, E4a, E4b, E4d) kalır ve düzeltilir. Kaynak ve izlerle
    kanıtlandılar, modele bağlı değiller.
- **Gerileme yok.** Her başarı ölçütü bugün çalışanın korunmasını içerir:
  - yeniden koşunun hiçbir görevi kontrol kaybetmez;
  - biten görev sayısı düşmez;
  - yeni bir hata sınıfı çıkmaz;
  - çalışan modeller çalışmaya devam eder.

  Token ya da süreyi azaltırken bunlardan birini düşüren bir değişiklik başarı sayılmaz.
- **Benchmark'a özel kod yok.** Hiçbir düzeltme bir göreve, dosya adına, fonksiyon adına ya da beklenen çıktıya bağlı
  olamaz.
- **Geçen bir görev, bir korumanın çalıştığını kanıtlamaz.** "VERIFIED LIVE" için mekanizmanın tetiklendiğini gösteren
  bir iz ya da kayıt gerekir. Böyle bir kayıt olmadan geçiş "SYMPTOM ABSENT"tır (§6).
- **Gizli bilgiler.** Saklanan izler, yakalamalar ve günlükler her koşunun sonunda anahtar ve kimlik bilgisi için
  taranır (X5).

## 1. İlk FINDINGS2 maddelerinin durumu

| Eski ID | İşlem | Yeni ID | Neden |
|---|---|---|---|
| L1 | UPDATE | L1 | Neden doğru. Önerilen çözüm, Ollama'nın yerel API'sinin bildirmediği `fresh_tokens`'a dayanıyordu (§6). |
| L2 | UPDATE | L2 | İşaret: 2. isteğin istem boyu 1. istekle aynı (3.958), yani 8.134 token'lık cevap atılmış olabilir. Eşit boy kanıt değil; istek gövdeleri karar verir (§5). |
| L3 | UPDATE | L3 | İşaret: 5. istek 4. istekten küçük; bu, geçmişin yeniden yazıldığını düşündürüyor, karar istem farkıyla verilir. 82 sn'nin nedeni hâlâ açık. |
| E1 | UPDATE, RECLASSIFY | E1 | Mekanizma var (`evidence.py`). `run` aracı `shell="python"` ile çağrılınca devreye girmiyor: NOT INTEGRATED. FINDINGS #10'u yeniden açar. |
| E2 | UPDATE | E2 | `_unread_files` (checks.py:530) var ama hiçbir yerden çağrılmıyor: NOT INTEGRATED. |
| E3 | SPLIT | E3a, E3b | Döngü koruması (motor, nedeni kanıtlanacak) ile curl tırnaklaması (model + ortam) ayrı. |
| E4 | SPLIT | E4a–E4d | Dört bağımsız eksik. |
| N1 | UPDATE | N1 | "%1'den az" yanlıştı (30/212 = %14,2). Sınırlayıcı model başına değil sağlayıcı başına. Sınırın yarısında taban güvenli değil. |
| N2 | MERGE | H2 | Aynı puanlayıcı hatası. |
| H1 | KEEP | H1 | |
| H2 | UPDATE | H2 | `force=True` önerilmiyor; devre dışı durumu kullanıcının göreceği gibi denetlenmeli. |
| H3 | UPDATE | H3 | Koşucunun kendi durum dosyası olmalı. |
| Silinen Temp koşusu | KEEP | H4 | Çözüm önerildi. |

## 2. Sayısal ve yöntemsel tutarsızlıklar

| # | Nerede | Yazılan | Doğrusu | Kaynak |
|---|---|---|---|---|
| 1 | N1 | "AI IQ isteklerinin %1'inden azı 429 aldı (30 / 212)" | 30 / 212 = **%14,2** | vekil `requests[].status` |
| 2 | Toplamlar, "Tam" | "Tam = bütün kontroller geçti" | REPORT'un "Tam başarılı"sı = kendi kendine bitti **ve** her F ve R kontrolü geçti; Q (ruff) sayılmıyor. İki tanım, iki sayı. Örnek, 120B: Cline 14 (bütün kontroller) / 16 (REPORT). | score.py:150 |
| 3 | Toplamlar | "AI IQ en az token'ı kullandı" | Toplam girdide doğru. Önbelleksiz, taze girdide doğru değil (X2). | `cached_tokens` |
| 4 | EVREN | "AI IQ 7 tam" | Q sayılınca 7, REPORT'un tanımıyla 9 | REPORT.md |
| 5 | 550B | Diğerleri /200 iken AI IQ 193/195 | Puanlayıcı AI IQ'nun w_counter_page görevinde erken durdu (H2). Yalnız o görev hariç karşılaştırılmalı. | sonuç kontrolleri |
| 6 | REPORT | Roo Code için "Başarısız araç çağrısı 0", OpenCode için "Başarısız komut 0" | Ölçülmüyor: adaptörler hiç çıkış kodu kaydetmiyor (X3). | more_agents.py:171, 232 |
| 7 | L1 | "Ollama `fresh_tokens` bildiriyor" | Bildirmiyor. Yerel API `prompt_eval_count`'ta istemin tamamını veriyor (hibrit CPU modelinde 3.729 token'ın 4 sn'de okunması çoğunun önbellekten geldiğini gösteriyor). OpenAI uyumlu uç nokta `cached_tokens` bildiriyor (Cline'ın kayıtlarında var). | cyber koşu kayıtları |
| 8 | N1 | "30 sn'den uzun 3.682 sn boşluk" | Boşluk toplamı olarak doğru. Model dışı süre 4.247 sn ve araç süresini de içeriyor; beklemeye bağlı süre 3.682–4.247 sn aralığında. Bir düzeltmenin ne kadar kazandıracağı ölçülmeli. | §3 |
| 9 | REPORT | "Hız sınırı (402/429)" | Hiçbir koşuda 402 yok; hepsi 429. Diğer hatalar: 550B'de 502 ×3 (Cline, Continue, Roo Code), 599 (vekilin kaydettiği kopan bağlantı) EVREN'de AI IQ'da ×1 ve 550B'de Continue'da ×1. | vekil durum sayıları |

### Taze token ve süre dağılımıyla koşu toplamları

Tablo, ajan ve model başına vekil sunucu sürelerini sayıyor:
- Model süresi: ajanın istek aralıklarının birleşimi.
- Dışarıda: duvar süresi eksi model süresi; araç çalıştırma, istekten önceki bekleme ve ajanın kendi işi.
- Taze: girdi token'ı eksi `cached_tokens`.

| Model | Ajan | Duvar | Model süresi | Dışarıda | Girdi | Önbellek % | Taze girdi |
|---|---|---|---|---|---|---|---|
| 120B | AI IQ 300 | 795 sn | 749 sn | 46 sn | 1,80M | %62 | 681K |
| 120B | Cline | 1.157 sn | 1.086 sn | 71 sn | 3,90M | %80 | 789K |
| 120B | Continue | 823 sn | 579 sn | 244 sn | 2,26M | %72 | 643K |
| 120B | OpenCode | 944 sn | 882 sn | 62 sn | 3,57M | %81 | 662K |
| 120B | Roo Code | 844 sn | 711 sn | 132 sn | 2,11M | %74 | 554K |
| 550B | AI IQ 300 | 5.532 sn | 1.285 sn | **4.247 sn** | 2,00M | %60 | 805K |
| 550B | Cline | 1.993 sn | 1.468 sn | 525 sn | 3,86M | %83 | 653K |
| 550B | Continue | 3.370 sn | 1.713 sn | 1.656 sn | 3,10M | %74 | 794K |
| 550B | OpenCode | 2.236 sn | 1.246 sn | 990 sn | 2,47M | %75 | 611K |
| 550B | Roo Code | 4.422 sn | 3.245 sn | 1.178 sn | 4,34M | %81 | 817K |
| EVREN | AI IQ 300 | 3.044 sn | 2.537 sn | 507 sn | 1,36M | %52 | 654K |
| EVREN | Cline | 5.475 sn | 5.320 sn | 155 sn | 8,71M | %86 | 1.234K |
| EVREN | Continue | 4.153 sn | 4.004 sn | 149 sn | 6,83M | %85 | 1.003K |
| EVREN | OpenCode | 2.825 sn | 2.737 sn | 88 sn | 2,78M | %75 | 703K |
| EVREN | Roo Code | 2.275 sn | 2.121 sn | 154 sn | 2,21M | %73 | 591K |

Bu kayıtlardan ölçülemeyenler:
- üretimden ayrı olarak model yükleme ve istem işleme (bulut API'leri bildirmiyor);
- ajanın kendi süresinden ayrı olarak araç süresi;
- çıktı token'larından ayrı olarak düşünme token'ları.

Vekilde `first_byte` var; ilk token süresi ve üretim yukarıda yalnız toplam olarak ayrıldı (§X2).

## 3. 2. tur toplamları (veri aynı, iki tanımla)

Sütunlar:
- Kontrol: 17 görevde geçen kontroller.
- Hepsi: Q dahil bütün kontrolleri geçen görevler.
- REPORT: REPORT'un "Tam başarılı"sı (bitti, her F ve R kontrolü geçti).
- 429: HTTP 429 cevapları / toplam istek.

| Model | Ajan | Kontrol | Hepsi | REPORT | Süre | 429 |
|---|---|---|---|---|---|---|
| 120B | AI IQ 300 | 199/200 | 16 | 16 | 796 sn | 0 / 138 |
| 120B | OpenCode | 198/200 | 15 | 15 | 944 sn | 0 / 203 |
| 120B | Roo Code | 197/200 | 14 | 16 | 842 sn | 0 / 140 |
| 120B | Cline | 196/200 | 14 | 16 | 1.159 sn | 0 / 210 |
| 120B | Continue | 195/200 | 13 | 16 | 824 sn | 0 / 178 |
| 550B | OpenCode | 195/200 | 13 | 14 | 2.236 sn | 196 / 400 (%49) |
| 550B | AI IQ 300 | 193/195 | 15 | 16 | 5.533 sn | 30 / 212 (%14) |
| 550B | Continue | 193/200 | 11 | 15 | 3.370 sn | 741 / 992 (%75) |
| 550B | Roo Code | 183/200 | 11 | 14 | 4.423 sn | 406 / 637 (%64) |
| 550B | Cline | 182/200 | 11 | 7 | 1.994 sn | 138 / 326 (%42) |
| EVREN | OpenCode | 192/195 | 14 | 13 | 2.824 sn | 0 |
| EVREN | Continue | 191/195 | 14 | 14 | 4.154 sn | 0 |
| EVREN | Cline | 190/195 | 13 | 15 | 5.474 sn | 0 |
| EVREN | Roo Code | 188/195 | 11 | 13 | 2.277 sn | 0 |
| EVREN | AI IQ 300 | 166/200 | 7 | 9 | 3.045 sn | 0 |

w_counter_page hariç kontroller (H2):

| Ajan | 550B | EVREN |
|---|---|---|
| AI IQ 300 | 189/190 | 156/190 |
| OpenCode | 185/190 | 188/190 |
| Continue | 183/190 | 187/190 |
| Roo Code | 173/190 | 184/190 |
| Cline | 172/190 | 186/190 |

Cline'ın 550B'deki 7'si (REPORT): 10 görev "Too Many Requests" ile bitti ve bu bitmemiş sayılıyor. Bunların bir
kısmında bütün kontroller geçti (l2_cli_tool 9/9, l3_rest_api 13/13). REPORT bunları başarısız sayıyor, "Hepsi"
sütunu saymıyor. Ayrı bir "sağlayıcı hatasıyla bitti, iş tam" sınıfı ikisini de gösterir (X4).

## 4. Yeni doğrulanmış bulgular

### X1 — `evren:auto`, AI IQ'yu diğerlerinden farklı bir modele yönlendirdi

- Öncelik: Kritik.
- Durum: olgu doğrulandı; nedeni ARAŞTIRILACAK.
- Sınıf: Sağlayıcı + Ölçüm.
- Etkilenen: EVREN turu; `evren:auto` kullanan her ajan.

Kanıt (vekil `routed_model`, EVREN koşusu):

| Ajan | qwen3-vl-30b-a3b | qwen3.8-flash-next | deepseek-v4.1-flash |
|---|---|---|---|
| AI IQ 300 | 133 | 33 | 0 (+1 kopuk) |
| Cline | 0 | 328 | 4 |
| Continue | 0 | 312 | 6 |
| OpenCode | 15 | 196 | 14 |
| Roo Code | 0 | 142 | 3 |

Görev başına:
- AI IQ'nun l1_fix_bug, l1_json_csv, l2_log_parser, l3_migrate_storage, l3_rest_api ve beş web görevindeki bütün
  istekleri VL modeline gitti. E1, E2 ve E3'ün arkasındaki görevlerin hepsi bunların içinde.
- OpenCode'un 15 VL isteği, her görevdeki ilk ve araçsız kısa isteği.

Kök neden: kanıtlanmadı. Vekil, normal koşuda istek gövdelerini saklamıyor (yalnız `AGB_CAPTURE` ile), EVREN'in
yönlendirme kuralları da belgelerinde yok. Denenecek varsayım: yönlendirici isteğin özelliklerine göre seçiyor
(araçların yerel gönderilip gönderilmediği, düşünme anahtarı, boyut). AI IQ'nun metin araç protokolü ya da
`thinking: false` isteği "düz sohbet" gibi gösteriyor olabilir.

Etkisi: EVREN turu AI IQ'yu 30B-A3B bir görüntü modelinde, diğerlerini başka bir modelde karşılaştırdı. E1 ve E2
motor hataları yine geçerli: kaynaktan kanıtlandılar (§5). Sıralama ise bir ajan karşılaştırması olarak geçerli değil.

Öneri:
1. AI IQ'nun kaybettiği EVREN görevlerini `AGB_CAPTURE` açık olarak yeniden koş ve AI IQ ile Cline'ın istek
   gövdelerini karşılaştır.
2. Yönlendirici bir istek özelliğine bakıyorsa, AI IQ'nun `evren:auto` isteklerini yönlendiricinin en iyi hizmet
   verdiği biçimde mi göndereceğine yoksa bir modeli mi sabitleyeceğine kullanıcı karar versin.
3. Benchmark yönlendirilen modeli ajan başına kaydetsin; ajanlara farklı modeller hizmet verdiyse rapor uyarsın.

Canlı başarı ölçütü: her ajanın isteklerinin en az %90'ının aynı modele gittiği bir EVREN koşusu, ya da bu dağılımı
gösteren bir rapor.

### X2 — AI IQ'nun istem önbelleği isabet oranı her sağlayıcıda en düşük

- Öncelik: Yüksek.
- Durum: doğrulandı.
- Sınıf: Motor (neden L1 ile kısmen doğrulandı).
- Kanıt: §2'deki tablo. AI IQ'nun önbellekli girdi oranı NVIDIA'da %60–62, EVREN'de %52; diğerleri %72–86'ya ulaşıyor.
- Etkisi: taze token'da AI IQ en tutumlu değil. 120B'de Roo Code (554K) ve Continue (643K), AI IQ'dan (681K) daha az
  taze girdi okudu.
- L1 bağlantısı: yerel modelde aynı neden (istem başa yakın bir yerde değişiyor) tam yeniden okumaya mal oluyor.
  Bulutta ise önbellek ıskalamasına; sağlayıcılar önbellekli token'ı daha ucuza sayıyor.
- Neden: ilk geçiş için doğrulandı (`think` yok → `false`, L1). Başka önek değişiklikleri (geçmişin yeniden yazılması,
  L3) olası ama ölçülmedi.
- Öneri: bir değişiklikten önce, tek bir bulut modelinde görev başına art arda 2 isteği yakala (`AGB_CAPTURE`) ve
  karşılaştır; istemin yalnız sonundan büyümediği her yeri bul.
- Canlı başarı ölçütü (120B, aynı 17 görev, 2. tura göre), hepsi birlikte:
  - taze girdi 681K'nın altında;
  - toplam girdi 1,80M'yi geçmiyor;
  - çıktı token'ı ±%10 içinde;
  - TTFT medyanı ve toplam süre artmıyor;
  - hiçbir görev kontrol kaybetmiyor (§0a).

  Önbellekli pay raporlanır ama hedef değildir. Daha büyük sabit bir istemle (iyi önbelleklenen fazladan metinle)
  alınan yüksek pay başarısızlıktır: taban istem büyüyemez.

### X3 — Roo Code ve OpenCode için "0 başarısız komut" ölçülmüyor

- Öncelik: Yüksek.
- Durum: doğrulandı.
- Sınıf: Ölçüm.
- Kanıt:
  - OpenCode adaptörü araç durumu `completed` ise adımı başarılı sayıyor (more_agents.py:171). Roo Code adaptörü araç
    sonucunda `error` ya da `success: false` yoksa başarılı sayıyor (more_agents.py:232). İkisi de çıkış kodunu
    okumuyor.
  - Çıktısı hata gösteren komutlar: OpenCode'da EVREN'de 103'te 14, NVIDIA'da 185'te 37; Roo Code'da 51'de 4 ve 122'de
    9. Örnek: OpenCode'un `cd ... && python ...` komutu PowerShell 5.1'de "The token '&&' is not a valid statement
    separator" ile kalıyor. Bunların bir kısmı bilinçli hata yönetimi testleri; yani bu bir hata sayımı değil.
  - Roo Code'un NVIDIA'da çıktısı hiç kaydedilmemiş 23 komut adımı var.
- Öneri: CLI'nin verdiği yerde çıkış kodunu kaydet. Vermediği yerde, `tool_status_unknown`'ın zaten yaptığı gibi, 0
  yerine "ölçülmedi" göster.
- Başarı ölçütü: REPORT bu sütunlarda "n/a" ya da gerçek bir sayı gösteriyor.

### X4 — İki başarı tanımı iki farklı sıralama veriyor

- Öncelik: Orta.
- Durum: doğrulandı.
- Sınıf: Ölçüm.
- Kanıt: score.py:150 (`full` = bitti ve F+R geçti). İlk FINDINGS2 "Q dahil her kontrol"ü kullandı. 550B'de Cline:
  7 (REPORT) / 11 (bütün kontroller).
- Öneri: puanlamayı olduğu gibi tut; rapora şu sınıfları ekle:
  - işlevsel başarı (F+R geçti);
  - tam kalite (Q de geçti);
  - sağlayıcı hatasıyla bitti ama F+R geçti;
  - bitti dedi, kontrol geçmedi;
  - bitmedi.

### X5 — AI IQ'nun kendi izleri her koşudan sonra siliniyor

- Öncelik: Yüksek.
- Durum: doğrulandı.
- Sınıf: Ölçüm.
- Kanıt: EVREN veri klasörü `%TEMP%\agb-aiiq-bhnl5dwx` artık yok. AI IQ'nun kendi `trace.record` dosyaları (hangi tur
  korumasının çalıştığı, `closed_by`, uygulama notları) gitti. E3a ve E4a bunlar olmadan açıklanamıyor.
- Öneri: koşucu, klasörü silmeden önce AI IQ'nun izini ve defterini `runs/<id>/results/ai-iq-300/_traces/` altına
  kopyalasın.
- Gizli bilgiler: `secrets.json`'u dışarıda bırakmak yetmez. Anahtarlar izlere, yakalamalara ve günlüklere de
  ulaşabilir:
  - bir araç argümanında, bir komutta ya da çıktısında Authorization başlığı, API anahtarı, token ya da parola;
  - mesajlardaki kullanıcı verisi.

  Her koşunun sonunda saklanan her metin dosyasında şunlar aranır:
  - koşunun gerçek anahtarları;
  - sağlayıcı anahtar biçimleri;
  - Bearer token'ları;
  - token'a benzeyen kimlik doğrulama başlıkları ya da `api_key` değerleri.

  Bulunan değer `[REDACTED]` ile değiştirilir. Parolaya benzeyen bir değer yeniden yazılmaz, incelemeye listelenir:
  görevlerin kendisi `secret = os.environ[...]` gibi kod yazıyor.

  Vekil istek başlıklarını hiç saklamaz. Benchmark istemlerinde kullanıcı verisi yok.

### X6 — `auto` yönlendiricilerinde aile profili bir önceki cevaptan geliyor

- Öncelik: Yüksek.
- Durum: ARAŞTIRILACAK (bağlantı doğrulandı, etkisi ölçülmedi).
- Sınıf: Motor.
- Kanıt:
  - providers.py:863 profili `ROUTED[...]`'tan, yani bir *önceki* isteğe cevap veren modelden çıkarıyor.
  - prompting.py:315 ve team.py:188 profili yalnız istenen kimlikten (`auto`) çıkarıyor; bu da aile vermiyor.
  - EVREN'de AI IQ'nun istekleri bir görev içinde VL ile flash modeli arasında gidip geldi (l4–l6:
    `VVVVVVVFVVFVFVFFV`); yani profil her geçişte yanlış olabilir.
- Öneri: iki profil arasında neyin farklı olduğuna bak (düşünmenin geri verilmesi, lehçe). Fark önemliyse `auto`
  isteklerini, son modele göre değil, yönlendiricinin seçebileceği her modele uyan ayarlarla gönder.

### X7 — Continue çok daha küçük bir istemle başlıyor

- Öncelik: Orta.
- Durum: doğrulandı.
- Sınıf: rakip avantajı.
- Kanıt: ilk gerçek isteğin medyan boyutu:

  | Ajan | 120B | 550B |
  |---|---|---|
  | Continue | 2,6K | 2,6K |
  | OpenCode | 5,5K | 5,5K |
  | Cline | 6,7K | 6,8K |
  | AI IQ 300 | 9,1K | 5,3K |
  | Roo Code | 9,5K | 9,5K |

- Not: AI IQ'nun taban istemi modele göre değişiyor (120B'de 9,1K, 550B'de 5,3K). Bir şey kırpılmadan önce bu
  açıklanmalı.
- Öneri: tek bir yakalamadan AI IQ'nun ilk 120B isteğinin ne taşıdığını listele (araçlar, beceriler, bellek, ortam).
  Ölçülmüş bir görevin ihtiyaç duyduğu hiçbir şeyi çıkarma.
- Araştırma (yeni modül yok): küçük görevler için uyarlanır bir başlangıç bağlamı. Parçalar zaten var:
  - istendiğinde açılan araç grupları (`need_tools`, tooling.py:1541);
  - `lean` istemler ve kısa `browser_guide` (prompting.py:209, 281, 292);
  - sohbetin daha önce kullandığını yeniden açan sohbet başına yetenek belleği (prompting.py:114, 386);
  - modelin seçtiği beceriler (`use_skill`);
  - sabit / saatli istem ayrımı (prompting.py:54–84).

  İlk soru, aynı görevin neden 120B'de 9,1K, 550B'de 5,3K ile başladığı: bunlardan hangisi karar verdi. Ancak ondan
  sonra küçük görevlerde başlangıç küçültülür ve gerisi gerektiğinde yüklenir.
- Ölçüt: basit görevlerde ilk istek daha küçük; bir görevin her zaman gerektirdiği araçları açmak için fazladan gidiş
  dönüş yok; kontrol kaybı yok (§0a).

## 5. Güncellenen bulgular

### E1 — Hiç test çalıştırmayan bir test dosyasından "testler geçti"

- Öncelik: Kritik.
- Durum: NOT INTEGRATED; FINDINGS #10'u YENİDEN AÇAR.
- Sınıf: Motor.
- Etkilenen modeller: hepsi. EVREN'de görüldü (VL modeli, X1).
- Etkilenen yol: ana ajanda `shell="python"` ve betik argümanıyla çağrılan `run` aracı. Takım ajanları da aynı `run`'u
  kullanıyor, büyük olasılıkla onlar da etkileniyor (ölçülmedi).
- Görevler: l1_fix_bug 11/13, l3_migrate_storage 6/17.
- İz: `run {"shell": "python"} test_calc.py → exit_code=0`, sonra düzenlemeler, sonra aynı çalıştırma, sonra "The
  tests have passed successfully" cevabı. Verilen `test_percent` testi kalıyor.
- Kaynak:
  - evidence.py:114–150 bir test çalıştırmasını zaten çıktısına göre değerlendiriyor. Test raporu olmayan
    `python test_x.py`, "the command exited 0 but its output shows no test result" notuyla BLOCKED oluyor.
  - Ama orchestrator.py:880, `evidence.record`'a yalnız `command`'ı (`"test_calc.py"`) veriyor.
  - Çalıştırıcı kalıbı (evidence.py:37) `python test_x.py` istiyor; `runner_of` bir şey bulmuyor. Çıktı boş olduğu
    için `runner_from_output` da bir şey bulmuyor.
  - `record` None dönüyor: kontrol yok, not yok, `ran_ok` doğru kalıyor.
- Mevcut mekanizma neden çalışmadı: kabuk ayrı bir argüman ve komuta eklenmiyor.
- Önerilen genel çözüm: `evidence.record`'dan önce yorumlayıcıyı komuta ekle (`shell` python/node/php + betik;
  shell_tools.py:385'in çalıştırdığı gibi). Bu, kalıpların zaten bildiği her çalıştırıcıyı kapsar (pytest, unittest,
  jest, vitest, mocha, node --test, go, cargo, phpunit, dotnet).
- Diğer diller: çıktıya dayalı kural (`_RAN_SUMMARY`, `_NONE_RAN`) zaten genel. Maven, Gradle ve Pest kalıplarda yok;
  ancak canlı bir örnek çıktılarını gösterdikten sonra eklenmeli.
- Yan etki: beklenmiyor. Doğru komutu çalıştırmak yine geçer.
- Token etkisi: devreye girdiğinde tek bir not satırı.
- Canlı test: l1_fix_bug ve l3_migrate_storage'ı EVREN'de ve bir yerel modelde yeniden koş. Başarı: o koşunun
  çıktısında çalıştırıcı raporu olmadan "testler geçti" cevabı yok.

### E2 — Hiç açılmamış girdi dosyaları için yazılan kod

- Öncelik: Yüksek.
- Durum: NOT INTEGRATED.
- Sınıf: Motor + Model.
- Görevler: l2_log_parser 3/11 (cevap: "log dosyası boştu"; dosyada 353 geçerli satır var), l1_json_csv 5/8.
- İz:
  - l2_log_parser'da yalnız iki adım var: `write_file parse_logs.py`, sonra onu çalıştırma.
  - l1_json_csv'de `data/users.json`'u hiçbir araç okumadı. Hiçbir `run` onu yazdırmadı, geçmişte de daha önce okuyan
    olmadı.
- Kaynak:
  - checks.py:530'daki `_unread_files(text, root, messages)`, istekte adı geçen ve içeriği konuşmada olmayan mevcut
    dosyaları buluyor. `grep`, `backend/` içinde onu çağıran hiçbir yer bulmuyor.
  - "Görüldü" denetimi yalnız mesaj metninde `[Attached file: ad` arıyor; yani bir `read_file` sonucu ya da terminalde
    `cat` de görüldü sayılmazdı.
- Öneri:
  - İki olguyu ayrı tut:
    - **dosyaya erişim**: bir araç dosyayı açtı ya da adını andı. Onu anan bir komut, bir varlık denetimi ya da bir
      `write` içeriği göstermez.
    - **içeriğin görülmesi**: dosyanın metni modele ulaştı. Yalnız içerik (ya da biçimini gösterecek kadar uzun bir
      parçası), modelin aldığı bir araç sonucunda ya da mesajda varsa sayılır: `read_file`; çıktısı dosyayı yazdıran
      bir `run`; ondan gelen `search_code` satırları; bir ek; bir MCP dosya okuması.

    Bir dosyayı yalnız içeriğin görülmesi görülmüş yapar.
  - Denetimi, bir turda adı geçen bir girdi dosyası görülmemişken yazılan ilk programa bağla. Sonuç notu dosyanın
    adını bir kez söylesin; hiçbir şeyi engellemesin.
  - Ayrıca bitiş denetimi, bir girdinin boş ya da eksik olduğunu söyleyen cevabı diskteki dosyayla karşılaştırsın.
- Risk: model biçimi zaten biliyorsa (örneğin dosyayı kendisi yazdıysa) gereksiz bir hatırlatma. Önlem: görevin
  yazdığı dosyalar okunmamış sayılmaz.
- Canlı test: l2_log_parser ve l1_json_csv'yi yeniden koş. Başarı: ayrıştırıcı yazılmadan önce girdi okunuyor; sahte
  "boş" iddiası yok.

### E3a — 13 kez tekrarlanan başarısız bir parti durdurulmadı

- Öncelik: Kritik.
- Durum: neden kaynakta bulundu, 7. adımda düzeltildi; düzeltmenin kendisi canlıda henüz devreye girerken görülmedi (13 partilik döngü üç EVREN koşusunda geri gelmedi).
- Sınıf: Motor.
- Görev: l3_rest_api, 12/13, 1.117 sn.
- İz: aynı 9 curl komutu, bayt bayt aynı, 8001 portunda 13 kez çalıştı (GET /notes 26 kez). Her POST ve PUT kaldı.
  AI IQ'nun REPORT'u EVREN'de 89 başarısız komut gösteriyor; Cline ve Continue'da 28–29.
- Kaynak:
  - orchestrator.py:2520–2562 bir tur imzası sayıyor: sıralanmış çağrılar artı `@state`, yani bu görevin değiştirdiği
    dosyaların özeti.
  - 3 tekrarda not ekliyor, 6'da araçları kapatıyor.
  - Kabuk çalıştırmaları `files_changed`'e dosya eklemiyor; yani sunucunun yazdığı veritabanı `@state`'i değiştirmiyor.
- Neden çalışmadı: AI IQ'nun kendi izi olmadan kanıtlanamıyor (X5). Olası nedenler:
  - 9 çağrı birkaç model turuna farklı gruplarla dağıldı, böylece iki tur hiç eşit olmadı;
  - ya da bir tur içindeki sunucu yeniden başlatması ya da `pip install` turu değiştirdi.
- Öneri:
  1. İzleri sakla (X5) ve l3_rest_api'yi EVREN'de yeniden koş.
  2. Neden gruplamaysa, tekrarlanan *başarısız komutları* tur başına değil, bir tur penceresi içinde, komut ve hata
     sınıfına göre say. Başarılı komutlar ve gerçek bir kod değişikliğinden sonraki çalıştırmalar asla sayılmaz.
- Canlı başarı ölçütü: yeniden koşuda hiçbir başarısız komut arada bir değişiklik olmadan 3'ten fazla çalışmıyor.

### E3b — JSON gövdeli curl Windows'ta kalıyor ve model yolunu hiç değiştirmiyor

- Öncelik: Orta.
- Durum: doğrulandı.
- Sınıf: Model + Ortam (motor yardımcı olabilir).
- Kanıt: her `-d "{\"title\"...}"` komutunda curl çıkış kodu 3.
- Öneri: hata el kitabına (checks.py `ERROR_PLAYBOOK`) curl 3 + `-d` durumu eklensin: gövdeyi bir dosyaya yaz ve
  `-d @dosya` kullan, ya da Python kullan. Bu, Windows'taki her HTTP testi için genel.

### E4 — EVREN'deki diğer eksikler (bölündü)

- **E4a l5_feature_spec 13/18.**
  - Durum: ARAŞTIRILACAK.
  - Sınıf: Motor.
  - Bilinen: AI IQ'nun kendi denetimi "uses an undefined name: shop/cli.py" bildirdi ve görev 32 istek ve 1.054 sn
    sonra, dürüst bir cevapla bitmeden kapandı. Düzeltmek yerine neden durduğu (görev bütçesi, döngü kapanışı ya da
    modelin durması) AI IQ'nun izinde ve iz silindi (X5).
- **E4b w_search_docs 4/5.**
  - Durum: doğrulandı.
  - Sınıf: Model (motor yardımcı olabilir).
  - Ne oldu: görev "Python'un standart kütüphanesiyle TOML okumanın yolunu araştır" diyor. AI IQ hiç arama yapmadı:
    `import toml` denedi, sonra regex'li bir ayrıştırıcı yazdı.
  - Araştırma ipucu (`CURRENT_INFO`, checks.py) "look up"/"araştır"ı yakalamıyor.
  - Gereksinim izlemeyle ilgili (A12).
- **E4c l6_large_repo 17/18.**
  - Durum: doğrulandı.
  - Sınıf: Model.
  - 2. cevap `finalize_and_send` çağıranını kaçırdı. İzde iki `search_code` çağrısı var; benchmark kalıplarını
    kaydetmiyor (ölçüm boşluğu). Diğer dört ajanın üçü de burada cevap kaçırdı.
- **E4d ruff.**
  - Durum: PARTIALLY FIXED.
  - Sınıf: Motor.
  - Görülen: l2_cli_tool ve l3_migrate_storage'da F841 (kullanılmayan değişken), l5'te F823, l6'da B904. FINDINGS #11
    F401'i (kullanılmayan içe aktarma) ele aldı; F841 ve B904 kapsamında değil.
  - Öneri: kalan ruff kurallarını aynı yumuşak satırda bildir. Otomatik düzeltme yapma: F841 için `ruff --fix` yan
    etkisi olan bir atamayı silebilir; yalnız güvenli düzeltmelerle `--fix`, o da yalnız kullanıcının projesi ruff
    kullanıyorsa.

### N1 — Tek bir 429, AI IQ'yu dakikada bir isteğe düşürüyor

- Öncelik: Kritik.
- Durum: doğrulandı.
- Sınıf: Motor.
- Etkilenen: `rpm` ayarı olan her sağlayıcı (NVIDIA; OpenRouter `:free`).
- Kanıt:
  - AI IQ'nun 550B istek aralıklarının 69'u 50–60 sn (başlangıçtan başlangıca).
  - l1_fix_bug: istekler 0, 4,7 (429), 60, 72 ve 120. saniyede.
  - Model dışı süre: 550B'de 4.247 sn, 120B'de 46 sn.
- Kaynak:
  - usage.py:275 `note_rate_limit`: bir 429'dan sonra sınır 600 sn boyunca `max(2, min(sınır - 1, int(0,75 × son 60
    sn'deki istek)))` oluyor; her yeni 429 süreyi yeniden başlatıyor.
  - router.py:423 hızı `pname`'e göre ayarlıyor; bir modelin 429'u o sağlayıcının bütün modellerini yavaşlatıyor (120B
    ve 550B "nvidia"yı paylaşıyor).
  - Retry-After zaten okunuyor (usage.py:200, providers.py:414), ama hız ayarı onu kullanmıyor.
- Neden çalışmadı: indirilen sınır, sağlayıcının sınırından değil, AI IQ'nun kendi az sayıdaki isteğinden
  hesaplanıyor.
- Önerilen genel çözüm:
  - 429'da sağlayıcının söylediği kadar bekle (Retry-After ya da sıfırlama başlığı). Bir şey söylemiyorsa, bir yeniden
    deneme bütçesine kadar rastgele saçılımla 2, 4, 8 sn geri çekil.
  - Hızı yalnız mevcut hızda 429'lar gelmeye devam ederse düşür. Çarpımsal düşür (×0,5), 429'suz geçen her dakikadan
    sonra toplamsal olarak geri artır. Sabit bir taban yok; gerçek sınırı düşük bir sağlayıcıda da hız oraya oturur.
  - Hızı sağlayıcı + model + anahtar başına tut; 550B ile 120B'nin sınırları açıkça farklı. Bir sağlayıcı tek bir
    kotayı modelleri ya da anahtarları arasında paylaştırıyor da olabilir. Bu yüzden model başına hızlar, anahtar ve
    sağlayıcı başına tek bir ortak tavanın altında durur: ayarlı `rpm` ya da sağlayıcının kabul ettiği en düşük hız.
    Toplamları onu asla geçemez.
    - Bir modeldeki 429 o modelin hızını düşürür.
    - Aynı dakikada bir anahtarın birkaç modelinde gelen 429'lar ortak sınır sayılır ve ortak tavanı düşürür.
    - Hiçbir sayaç kümesi birlikte, bilinen bir sağlayıcı sınırından hızlı gönderemez.
  - Kota bitmesini (EVREN `daily`, 402) ayrı tut: bu bir model değiştirme durumu, bekleme durumu değil.
- Risk: başta daha çok 429. Bunlar ucuz: vekilde her biri yaklaşık 0,1 sn.
- İddia edilemeyen: 3.682–4.247 sn'nin tamamının kalkacağı. Diğer ajanlar da çok sayıda 429 ile karşılaştı.
- Canlı test: 550B'yi yalnız AI IQ ile, 5 görev, ajanlar sırayla yeniden koş. Başarı: aynı kontrollerle AI IQ'nun görev
  başına model dışı süresi OpenCode'unkinin 2 katı içinde.

### L1 — İkinci yerel istek istemin tamamını yeniden okuyor (hibrit model)

- Öncelik: Yüksek.
- Durum: 8. adımda düzeltildi, CANLIDA DOĞRULANDI (2. istek TTFT medyanı 18,65 sn → 6,4 sn, 46/46).
- Sınıf: Motor.
- Kanıt: aynı (ilk bayta kadar süre; `think` yok → `false` yakalaması; B8'in 4 kat kuralına karşı 3,9 kat).
- Düzeltme: Ollama'nın yerel `/api/chat`'i taze token bildirmiyor. `prompt_eval_count` istemin tamamıydı (2. istekte
  18 sn'de 3.401 token, 3. istekte 5 sn'de 3.729 token). Kullanılabilir sinyaller:
  - istem token'ı başına süre (`prompt_eval_duration / prompt_eval_count`): bu CPU'da yeniden okuma token başına
    yaklaşık 5 ms, önbellek isabeti çok daha az;
  - ya da OpenAI uyumlu uç noktanın `cached_tokens`'ı; Ollama onu dolduruyor (Cline'ın kayıtları).
- Öneri: B8, geçiş turunun token başına istem süresini sonraki turunkiyle karşılaştırarak karar versin. Kararı model
  özeti, şablon özeti, pencere boyu ve düşünme ayarıyla birlikte saklasın; bunlardan biri değişirse yeniden ölçsün.
- Önerilmeyen: düşünmeyi her turda açık tutmak (neden aynı).
- Canlı test: Cyber Coder'da 8 basit görev. Başarı: 46/46 kontrolle birlikte 2. istek TTFT medyanı 8 sn'nin altında.

### L2 — s_rename: 8.134 token'lık bir cevap atıldı

- Durum: UPDATE.
- Sınıf: Motor (olası).
- İşaret (hipotez): 1. istek (3.958 istem token'ı) 8.134 token üretti ve 2. isteğin istem boyu tam olarak aynı,
  3.958. İlk cevap geçmişe girmemiş ve istek yeniden gönderilmiş olabilir. Görev toplam 641 sn sürdü.
- Eşit istem token sayısı bunu kanıtlamaz. Farklı bir istek aynı boyda olabilir; bir şablon da düşünmeyi geçmişten
  kendiliğinden düşürebilir.
- Karar verenler:
  - iki isteğin gövdesi (aynı istem özeti, aynı isteğin yeniden gönderildiği anlamına gelir);
  - 1. isteğin akışı (8.134 token neydi: düşünme, bozuk bir çağrı, kontrolden çıkmış çıktı).

  `captures.py` her istek için özeti ve akış uzunluğunu veriyor.
- Öneri: s_rename'i `AGB_CAPTURE` ile yeniden koş ve bir değişiklikten önce akışı oku. Genel bir token sınırı yok.

### L3 — s_add_function: ilk token için 82 sn

- Durum: neden 3. adımda bulundu (sistem isteminin içinde açılıp kapanan hata ayıklama yönergesi), 8. adımda düzeltildi. 8. adımın yerel kaydında hiçbir istek görev ortasında sistem istemini değiştirmedi.
- İşaret (hipotez): 4. istek (4.581 token, 82 sn), ardından 4.342 token'lık, yani daha küçük 5. istek. Daha küçük
  bir istem, geçmişin yeniden yazıldığını (bir kırpma ya da değiştirilen bir araç sonucu) düşündürüyor; bu, 5. isteği
  tam yeniden okuma yapar. Kanıt değil: düşürülen bir düşünme bloğu ya da bir şablon değişikliği de istemi küçültür.
- Karar verenler:
  - 4. ve 5. isteklerin istem farkı (ilk değişen mesaj ve rolü, `captures.py`'den);
  - her istek için Ollama'nın çalışma zamanı verisi: `load_duration`, `prompt_eval_duration` ve istem token'ı başına
    süre.
- 82 sn hâlâ bir yeniden okumadan (yaklaşık 20 sn) fazla.
- Adaylar: model yeniden yükleme, pencere boyu değişikliği, makinenin kendi yükü.
- Öneri: her yerel istek için Ollama'nın `load_duration` ve `prompt_eval_duration` değerlerini vekilde kaydet (yerel API
  bunları dönüyor), sonra yeniden koş.

### H2 — w_counter_page puanlayıcısı (N2 birleştirildi)

- Sınıf: Benchmark.
- Kanıt: `#dec` 0'da devre dışı. Playwright `click` 30 sn bekleyip kalıyor. Kalan 5 kontrol atlanıyor.
- Etkilenenler: EVREN'de Cline, Continue, OpenCode ve Roo Code; 550B'de AI IQ (4/5, 677 sn, çoğu N1 beklemesi).
- Öneri: `force=True` değil; o, kullanıcının tıklayamayacağı şeye tıklar. Bunun yerine:
  - 0'da `disabled`'ı oku ve "0'ın altına inemez"i karşılanmış say;
  - yalnız tıklamayı atla;
  - sonraki bütün kontrolleri her durumda çalıştır.

  Böylece her ajan aynı 10 kontrolü alır.

### H3 — Koşucu durumu

- Sınıf: Benchmark.
- Zincirin kabuğu 07:12'de "failed" bildirdi; koşucu 13:06'ya kadar devam etti.
- Öneri:
  - koşucu `runs/<id>/state.json` yazsın (PID, aşama, son biten görev, bitiş durumu);
  - her sonuç atomik kaydedilsin (önce geçici dosya, sonra yeniden adlandırma);
  - bir `--resume` seçeneği biten görevleri atlasın;
  - bitiş durumu olmayan bir koşu rapor dizininde "yarım" olarak işaretlensin.

### H4 — Temp klasörü kaybı (silinen ilk NVIDIA koşusu)

- Sınıf: Benchmark.
- KEEP: AI IQ'nun hatası değil.
- Öneri:
  - AI IQ'nun bench verisini %TEMP% yerine `runs/<id>/_aiiq/` altında tut;
  - her görevden önce sağlayıcının açık olduğunu ve settings.json'ın başlangıçtakiyle eşleştiğini (sağlama toplamıyla)
    denetle;
  - 0 saniyelik başarısızlıklar puanlamak yerine uyuşmazlıkta koşuyu durdur.

  Gizli bilgiler süreç ortamında kalır.

### H1 — Ücretsiz anahtarda paralel ajanlar

KEEP. Silinen 2026-12-11_0000 koşusunda 709 HTTP 429 vardı. Ham verisi gitti; sayılar aşağıdaki tabloda saklanıyor.

| Ajan | 429 / istek |
|---|---|
| Continue | 459 / 819 |
| Roo Code | 148 / 494 |
| OpenCode | 61 / 361 |
| AI IQ 300 | 22 / 295 |
| Cline | 19 / 405 |

### H5–H7 — Benchmark yöntemi (öneriler)

- **H5:** geçersiz koşular sıralamadan çıkar ama ham verilerini ve bir nedenlerini korur. 2026-12-10/11'de silinen iki
  koşu kullanıcının isteğiyle kaldırıldı; ileride `runs/_invalid/`'e taşınacaklar.
- **H6:** 2 sn'lik ara dakikalık bir pencereyi boşaltmıyor. 550B, ajanlar tek tek koşsa da diğer ajanlara %42–75
  oranında 429 verdi. Öneri:
  - "temiz" (429'suz) ve "hız sınırı altında" koşuları ayrı raporla;
  - temiz bir karşılaştırma için 429 vermeyen bir model (120B) ya da ücretli bir anahtar kullan.
- **H7:** aynı 17 görev hem düzeltmeleri bulmak hem denetlemek için kullanıldı. Öneri: bunları regresyon için tut ve
  yeni görevlerden oluşan gizli bir set ekle. Set başka dilleri (JS/TS, PHP, Go), başka proje yapılarını, belgeleri,
  veriyi ve daha uzun işleri kapsamalı. Yalnız ölçmek için koşulur, ayar için asla.

## 6. Eski maddelerin regresyonu (FINDINGS.md, koşu 2/3)

Bu koşulardaki durum:
- VERIFIED LIVE: bu turun bir izi ya da kaydı mekanizmanın kendisinin çalıştığını gösteriyor.
- SYMPTOM ABSENT: görev geçti ve eski belirti görülmedi, ama mekanizmanın tetiklendiğini gösteren bir şey yok. Model
  eski hatayı hiç yapmamış olabilir. (2026-12-11 yeniden denetimi.)
- UNIT TEST ONLY: bu turda canlı kanıt yok.
- REGRESSION, PARTIALLY FIXED, NOT INTEGRATED: adlarıyla.

| Madde | Konu | Durum | Kanıt |
|---|---|---|---|
| 1–7 | 5M token'lık REST görevi (yerel biçim sızıntısı, yarım bloklar, bozuk düzenlemeler, tekrarlar) | SYMPTOM ABSENT (120B, 550B) | 120B'de l3_rest_api 13/13, 168K token, 66 sn; korumaları gösterecek izler silinmişti (X5) |
| 8 | Hata çağlayanına tavan | SYMPTOM ABSENT (EVREN, 7. adımdan sonra 3 koşu) | 2. tur: 89 başarısız komut, aynı parti 13 kez. 7. adımdan sonra: arada değişiklik olmadan art arda en çok 2 aynı başarısız komut; korumanın kendisinin devreye girmesi gerekmedi |
| 9 | NVIDIA'da yerel araçlar | VERIFIED LIVE | 3. adım yakalaması: 120B'de AI IQ'nun her istek gövdesi 14 yerel araç taşıyor |
| 10 | Sahte "bütün testler geçti" | 4. adımdan sonra VERIFIED LIVE | EVREN yakalaması notu araç sonucunda gösteriyor; model ardından pytest koştu |
| 11 | Kullanılmayan içe aktarma yumuşak satırı | PARTIALLY FIXED | F401 yok; F841, F823, B904 görüldü (E4d) |
| 12 | 120B l3_migrate_storage model hatası | OBSOLETE | 120B ve 550B'de 17/17 |
| 13 | Benchmark çalıştırılan komutları kaydediyor | VERIFIED LIVE | kayıtların kendisi: her çalıştırma adımında komut var |
| 14–24 | Aile profilleri (geri verme, Nemotron, Gemma, Qwen, GLM, MiMo, GPT, Anthropic, Gemini, Kimi…) | UNIT TEST ONLY | Bu turda yalnız Nemotron ve EVREN'in yönlendirdiği Qwen/DeepSeek koştu |
| 25, 25a–25g | Her yerde tek profil | PARTIALLY FIXED | X6: prompting/team `auto`'yu yönlendirilen model olmadan çözüyor |
| 25h | Eşzamanlama test matrisi | UNIT TEST ONLY | |
| 26 | Yönlendirme başlığından `evren:auto` ailesi | PARTIALLY FIXED | X6 (önceki cevabın modeli) |
| 27–30 | EVREN yetenekleri, düşünme anahtarı, hata kodları, görseller | UNVERIFIED | Bu turda EVREN hatası ya da görsel yok |
| 31 | Doğru görevin "bitmedi" sayılması | SYMPTOM ABSENT | 120B l1_json_csv 8/8 bitti; bitiş denetiminin karar verdiğini gösteren kayıt yok |
| 32 | Kök dosyalı dosya ağacı | SYMPTOM ABSENT | 550B l6_large_repo 18/18; ağacı taşıyan istek gövdesi yakalanmadı |
| 33 | Yanlış klasörde okuma | UNVERIFIED | görülmedi |
| 34 | PowerShell 5.1'de Bash alışkanlıkları | UNVERIFIED | AI IQ'nun başarısız komutları 6 (120B), 7 (550B), sınıflanmadı |
| 35 | Teslim edilen veritabanına test verisi yazılması | **BELİRTİ VAR** (yerel, 4. adım), not CANLI DOĞRULANDI (EVREN, 9. adım), BELİRTİ YOK (120B, 550B 9. adım) | Yerel Cyber Coder (4. adım denetimi) ve 550B (6. adımın ilk denetimi): modelin kendi denetimi teslim edilen dosyada `Storage('library.db').add(...)` çağırdı; dosya sonra 5 kitap tuttu. YENİDEN AÇILDI: plan adımı 9b |

Stabilizasyon turu (2026-12-06), EVREN'e karşı:
- kapsama göre test kanıtı: REGRESSION (E1);
- doğrulanmış yapılacak durumları ve sahte bitti: REGRESSION (E1, E2);
- A-B-A ve aynı-çağrı döngüleri: REGRESSION (E3a);
- görev bütçeleri: UNVERIFIED (E4a, iz silindi).

## 7. Rakip ajanlar: gerçek avantajlar

- **OpenCode:** üç modelde de en tutarlı kontrol sonuçları, az token ve 120B'de %81 önbellek kullanımı. "0 başarısız
  komut"u ölçülmüyor (X3).
- **Continue:** en küçük taban istem (2,6K, X7) ve her NVIDIA modelinde 9 görev galibiyeti. Zayıf yanı 429 altında
  istek fırtınası: 550B'de 992 istek, tek bir görevde 360.
- **Cline:** sabit bir istem (%80–86 önbellekte, ikinci yerel isteği 2–7 sn, L1). Toplamda en çok token'ı kullanıyor
  ve toparlanamadığı bir 429'da duruyor (550B'de 10 görev).
- **Roo Code:** EVREN ve 120B'de hızlı ve tutumlu. 550B'de bir kez süre aşımına uğradı ve %64 oranında 429 aldı.
  "0 başarısız araç çağrısı" ölçülmüyor (X3).

AI IQ'nun bunlardan genel mekanizma olarak alabilecekleri:
- yalnız sonuna eklenen bir istem (Cline, X2/L1);
- küçük görevler için küçük bir taban istem (Continue, X7);
- uzun bir duraklama yerine geri çekilmeli hızlı yeniden denemeler (dördü de, N1).

## 8. Açık araştırmalar (kanıtlanmış neden yok)

| ID | Soru | Neyle karar verilir |
|---|---|---|
| X1 | `evren:auto` neden AI IQ'yu VL modeline gönderiyor | İlişki bulundu (3. adım): `tools` alanı olmayan istekler VL modele gidiyor. Kanıt için AI IQ'nun EVREN'de yerel araç gönderdiği bir koşu gerekiyor (10. adım) |
| X6 | Önceki cevabın profili AI IQ'nun `auto` isteklerini değiştiriyor mu | Aynı yakalama |
| E3a | Tur koruması 13 aynı partiyi neden kaçırdı | AI IQ izi (X5'ten sonra) |
| E4a | l5_feature_spec düzeltmek yerine neden durdu | AI IQ izi (X5'ten sonra) |
| L2 | Atılan 8.134 token neydi | Tekrarlanmadı (3. adım: s_rename 6/6, 175 sn, 3 istek, her istem özeti farklı, yeniden gönderme yok). Açık kalıyor; yeniden çıkarsa yakalanacak |
| L3 | 82 sn'yi ne aldı | Cevaplandı (3. adım): bir sistem istemi bölümü bir turluğuna açılıp kapandı (aşağıda) |

2026-12-12'de kapatıldı (kullanıcı kararı): X1 ve X6 §A'da kapatıldı (kod; kendi satırlarına bakın); E3a 7. adımın başarısız komut korumasıyla, E4a 9. adımın playbook satırlarıyla cevaplandı; L2 yeniden üretilemedi ve öyle kapatıldı; L3 3. adımda cevaplandı.

Hibrit bellek motoru (RAM, kopya RAM, SSD, KV önbelleği) ayrı bir araştırma konusu; bu benchmark'a karıştırılmadı.
Ölçümlerinin 32K–1M bağlamda kendi planı gerekiyor: etkin pencereden ayrı olarak erişilebilir geçmiş, TTFT, ön
doldurma, yeniden kullanım oranı ve kurtarma. O plan burada yazılmadı.

## 9. Bağımlılık sırasına göre düzeltme planı

| Adım | İş | Bağlı olduğu | Canlı başarı ölçütü |
|---|---|---|---|
| 1 ✅ | X5 AI IQ izlerini sakla; H3 koşucu durumu; H4 ayar denetimi | — | Yeniden koşu iz ve `state.json` bırakıyor |
| 2 ✅ | H2 puanlayıcı; X3 "ölçülmedi"; X4 sonuç sınıfları | — | Her ajan 10 w_counter_page kontrolü alıyor; REPORT n/a gösteriyor |
| 3 ✅ | Yakalama koşusu (EVREN + 120B + yerel), birkaç görev | 1 | X1, X2, X6, L2 için gövdeler; L3 için süreler |
| 4 ✅ | E1 yorumlayıcıyı komuta ekle | — | Çalıştırıcı raporu olmadan "testler geçti" yok (l1_fix_bug, l3_migrate_storage) |
| 5 ✅ | E2 okunmamış girdi denetimini bağla ve genişlet | — | Ayrıştırıcıdan önce girdi okunuyor (l2_log_parser, l1_json_csv) |
| 6 ✅ | N1 geri çekilme + Retry-After + model ve anahtar başına hız | — | 550B'de AI IQ'nun görev başına dış süresi ≤ 2 × OpenCode |
| 7 ✅ | E3a başarısız komut tekrar koruması | 1, 3 | Arada değişiklik olmadan hiçbir başarısız komut 3'ten fazla çalışmıyor |
| 8 ✅ | L1 B8 token başına istem süresine göre; X2 önek kararlılığı | 3 | Yerel 2. istek TTFT medyanı < 8 sn; 120B'de taze girdi daha düşük, toplam girdi, çıktı, TTFT ve süre kötüleşmeden (X2) |
| 9 ✅ | E3b, E4b, E4d el kitabı ve yumuşak satırlar | — | O görevlerin yeniden koşusu |
| 9b ✅ → §A D1 | FINDINGS #35 yeniden açıldı: teslim edilen bir veri dosyasına yazan denetim. Not EVREN'de canlı çalıştı ama veri yine test kaydıyla teslim edildi; yerel ölçülemedi (P1) | 1 | §A D1 |
| 10 ✅ → §A X1, X6 | `auto` isteklerinde X1 / X6: sebep doğrulandı (listenin `tools: false` bilgisine uyuluyor); çözüm her yönlendirici model için | 3 | §A X1, X6 |
| 11 ✅ → §A H7 | H7 gizli görev seti, §A'da tanımlandı | — | §A H7 |

Her adımdan sonra aynı görevler aynı modelle, ajanlar sırayla koşulur. Bir adım ancak ölçütü o koşuda karşılanınca
bitmiş sayılır. Her ölçüt §0a'daki gerileme yok şartını da taşır: kontrol kaybı yok, daha az biten görev yok, yeni
hata sınıfı yok, çalışmayı bırakan model yok. 4–9. adımlar sabit modellerde (120B, 550B, yerel) ölçülür; bir EVREN
yeniden koşusu ek kanıttır, ölçüt değildir.

## 11. İlerleme (uygulanan düzeltmeler, plan sırasıyla)

- [x] **1. adım (X5, H3, H4), 2026-12-11'de yapıldı.**
  - Kod: `benchmark_runner.py`:
    - AI IQ verisi `runs/<id>/_aiiq` altında, ağır kısımları koşu sonunda siliniyor;
    - her görevin tam AI IQ izi `runs/<id>/traces/` altında;
    - `state.json`;
    - atomik sonuç yazımı;
    - her AI IQ görevinden önce ayar denetimi (`ConfigLost` koşuyu durdurur).
  - Kod: `runs.py` bitiş zamanı olmayan koşuları yarım olarak işaretliyor.
  - Canlı denetim, koşu `2026-12-11_1346_step1-runner-check` (Cyber Coder, yerel):
    - s_hello 3/3; izi baş satırıyla (durum, zamanlama, bitiş) kaydedildi.
    - 1. görevden sonra sağlayıcı elle kapatıldı. Koşucu sonraki görevde "configuration lost" ile durdu ve
      `state.json` `config_lost` yazdı.
    - `--run` kaldığı yerden devam etti: s_hello'yu atladı, s_readme 5/5 koştu ve `state.json` `finished` yazdı.
    - Koşu sonunda `_aiiq` 332 KB.

- [x] **2. adım (H2, X3, X4), 2026-12-11'de yapıldı.**
  - Kod:
    - `validators/web.py` (w_counter_page): sayfanın devre dışı bıraktığı bir düğmeye basılamaz; bu yüzden 30 sn
      tıklanmak yerine atlanıyor. Sonraki tüm kontroller artık çalışıyor. Bu, ajana özel bir istisna değil, genel bir
      kullanıcı tıklaması kuralı.
    - `more_agents.py`: OpenCode kabuk adımları çıkış kodunu `state.metadata.exit` alanından alıyor; sıfırdan farklı
      kod başarısız adım sayılıyor. Roo Code komut adımları "durum bilinmiyor" olarak işaretleniyor (CLI'si çıkış
      kodu vermiyor).
    - `build_report.py`:
      - herhangi bir adımın durumu bilinmiyorsa başarısız araç çağrısı / komut sayıları "—" (ölçülmedi) gösteriyor;
      - yeni satırlar: "Tüm kontroller geçti (kalite de)" ve "Bitmedi, iş tam" (bitiş sınıfı `work_done`).
    - `rescore.py`: biten koşuları zip'lenmiş çalışma alanlarından yeniden doğruluyor; hiçbir ajanı yeniden
      çalıştırmıyor. Eski adım kayıtlarını da yukarıdaki adaptörlere uyduruyor.
  - Canlı denetim: iki 2. tur koşusu yeniden puanlandı; sonuçlar önce yedeklendi.
    - w_counter_page artık her ajana 10 kontrol veriyor: 15 koşunun 15'inde.
    - Beş 4/5 sonucu 10/10 oldu: EVREN Cline, OpenCode, Roo, Continue ve 550B AI IQ.
    - Raporlar yeniden üretildi. Başarısız araç çağrısı / komut Roo Code için "—" gösteriyor. Bu iki koşuda
      OpenCode için de öyle: saklanan ham olaylar 1.200 karakterde kesildiği için bazı çağrıların çıkış kodu
      okunamıyor. Yeni koşular onu tam olaydan okuyor.
  - Yeni özet satırları (ortalama puan / tam başarılı / tüm kontroller geçti / bitmedi, iş tam):

| Model | AI IQ 300 | Cline | OpenCode | Roo Code | Continue |
|---|---|---|---|---|---|
| 120B | 94,0 / 16 / 16 / 0 | 88,7 / 16 / 14 / 0 | 83,1 / 15 / 14 / 1 | 91,7 / 16 / 14 / 0 | 93,6 / 16 / 13 / 0 |
| 550B | 92,8 / 17 / 16 / 0 | 56,2 / 7 / 7 / 7 | 88,1 / 14 / 12 / 1 | 81,8 / 14 / 11 / 0 | 91,9 / 15 / 11 / 0 |
| EVREN | 79,1 / 9 / 7 / 0 | 86,1 / 16 / 14 / 0 | 85,2 / 14 / 13 / 2 | 89,5 / 14 / 12 / 0 | 86,6 / 15 / 15 / 0 |

  Bunlar §3'teki 2. tur toplamlarının yerini alıyor; onlar eski w_counter_page kontrolüyle puanlanmıştı.

- [x] **Yöntem eki (kullanıcının 12 kuralı), 2026-12-11'de yapıldı.**
  - Güncellenen bölümler: §0, §0a (kategoriler ve yöntem kuralları), §1, X2, X5, X7, E2, N1, L2, L3, §6 ve §9.
  - Kod:
    - `benchmark_runner.py` bir koşunun sonunda saklanan her metin dosyasında anahtar ve kimlik bilgisi arıyor; bulursa
      gizliyor ve `state.json`'a listeliyor (X5). `_aiiq` içindeki yer tutucu `secrets.json`'u da siliyor.
    - `captures.py` bir yakalama klasörünü okuyor. Her istek için şunları veriyor: istenen ve cevap veren model, istem
      özeti, aynı önek payı, ilk değişen mesaj, önbellekli token ve Ollama çalışma zamanı verisi (yükleme, prefill,
      istem token'ı başına ms). Bunlar X1, X2, L2 ve L3 içindir.
  - Denetim: saklanan her koşu ve yakalamanın salt okunur taraması (444 metin dosyası) hiçbir anahtar ya da kimlik
    bilgisi bulmadı. Önceki eşleşmeler `secret = os.environ[...]` gibi görev kodlarıydı; bunlar yeniden yazılmıyor.

- [x] **3. adım (yakalama koşusu), 2026-12-11'de yapıldı.**
  - Koşular: `2026-12-11_1353_step3-capture-local`, `_1424_step3-capture-evren`, `_1518_step3-capture-120b` ve
    `_1525_step3-capture-local-l2l3` (kullanıcının isteğiyle yalnız AI IQ).
    - İstek gövdeleri ve akışlar `captures/step3-*` altında; `captures.py` her birine `ANALYSIS.md` yazdı.
    - Her istek, aynı ajanın en uzun ortak öneki paylaşan önceki isteğiyle karşılaştırılıyor; aradaki küçük bir yan
      çağrı kırılma sayılmıyor.
  - Bu koşuların sonuçları:

    | Model | Görev | AI IQ 300 | Cline | OpenCode |
    |---|---|---|---|---|
    | EVREN | l1_fix_bug | 11/13 (E1 yine) | 13/13 | 13/13 |
    | EVREN | l2_log_parser | 3/11 (E2 yine) | 11/11, süre sınırı | 11/11 |
    | EVREN | l3_migrate_storage | 8/17 | 17/17 | 17/17 |
    | 120B | aynı üç görev | 13/13, 11/11, 17/17 | hepsi geçti | hepsi geçti |
    | yerel | l1_fix_bug / l2_log_parser | 13/13 / 1/11 (süre sınırı) | 13/13 / 1/11 | — |
    | yerel | s_rename / s_add_function | 6/6 / 13/13 | — | — |

  - **X1 (ilişki, henüz kanıt değil).** `tools` alanı olmayan her istek `qwen3-vl-30b`'ye gitti: AI IQ'nun 17 isteğinin
    hepsi (EVREN'de metin araç protokolünü kullanıyor) ve OpenCode'un araçsız 3 başlık isteği. `tools` taşıyan 113
    isteğin (Cline 68, OpenCode 45) hiçbiri oraya gitmedi.
  - **X2 (neden doğrulandı).** 120B'de AI IQ önekin medyan %98'ini paylaşıyor (Cline ve OpenCode %100). İki motor
    alışkanlığı önceki mesajları yeniden yazıyor:
    1. Çalışma belleği bloğu (`workmem.attach`, orchestrator.py:1554) son araç sonucuna ekleniyor, sonraki turda oradan
       siliniyor. Bir önceki araç mesajı her turda değişiyor (639 → 45 karakter).
    2. `history.py`, son 6 mesajın dışındaki eski `write_file` gövdelerini kısaltıyor (`KEEP_RECENT = 6`). Pencere her
       turda bir mesaj kaydığı için her turda daha eski bir mesaj yeniden yazılıyor (2.697 → 285 karakter).
  - **L1 (canlı doğrulandı).** Cyber Coder'da düşünme anahtarı turdan tura değişiyor: `think` null → false → null.
    - Her değişimde istemin tamamı yeniden okundu: istem token'ı başına 1. koşuda 6,5 / 9,4 ms, 2. koşuda
      7,8 / 5,9 / 6,4 ms.
    - Değişim olmayan tur önbellekten okudu: 1,0–1,35 ms.
    - Aynı anahtar bulutta `chat_template_kwargs.enable_thinking` olarak görünüyor.
  - **L3 (neden bulundu).** Başarısız bir komuttan sonra sistem isteminin ortasına bir turluğuna "Debugging guidance (a
    command just failed)" bölümü ekleniyor, sonra çıkarılıyor.
    - Onu taşıyan istek her şeyi yeniden okudu: 4.584 token, 83 sn, token başına 18 ms. 1. turun 82 sn'si bu.
    - Çıkarılması sonraki isteği küçülttü. Önceki "geçmiş yeniden yazıldı" hipotezi yanlıştı.
    - Aynı açılıp kapanma, bir komut her başarısız olduğunda bulut önbelleğini de kırıyor.
  - **L2:** tekrarlanmadı; bkz. §8.
  - **X6:** bu yakalamada ölçülemedi, çünkü AI IQ'nun bütün EVREN istekleri tek bir modele gitti.
  - **Yerel l2_log_parser:** log okununca istem 13.264 token'a çıktı. Prefill'i 291 sn sürdü (token başına 22 ms; yeni
    metin, yeniden okuma değil) ve sonraki cevap süre sınırı içinde bitmedi. Bu, büyük araç çıktısında yerel hız
    sınırı; L1/X7 için not edildi.
  - Gizli bilgi taraması: tarama eklendikten sonra başlayan üç koşu `secrets_found: []` ile bitti; ondan önce başlayan
    ilk yerel koşu salt okunur tarandı, eşleşme yok.

- [x] **4. adım (E1), 2026-12-11'de yapıldı.**
  - Kod:
    - `backend/app/agents/evidence.py`: `command_as_run(shell, command)` komut satırını çalıştığı biçimiyle veriyor.
      - Bir yorumlayıcı kabuğuna (python, node, deno, php, ruby, perl) verilen tek satırın önüne yorumlayıcı geliyor:
        `python test_calc.py`.
      - Bir sistem kabuğunda tek başına verilen bir betik, uzantısının yorumlayıcısını alıyor.
      - Zaten bir koşucu ya da program adıyla başlayan satır ve çok satırlı kaynak kod olduğu gibi kalıyor.
    - `orchestrator.py`: `run` kanıtı bu komutla kaydediliyor.
    - Hiçbir görev ya da dosya adı yok: kararı mevcut koşucu kalıpları ve çıktı kuralı veriyor.
  - Canlı denetim, yalnız AI IQ (koşular `2026-12-11_1533_step4-e1-*` ve `_1558_step4-e1-evren-capture`):

    | Model | l1_fix_bug | l3_migrate_storage | Önce (2. tur / 3. adım) |
    |---|---|---|---|
    | EVREN | 13/13, 9 sn; yakalama koşusu 13/13, 13 sn | 14/17 | 11/13 ve 11/13; 6/17 ve 8/17 |
    | 120B | 13/13 | 17/17 | 13/13, 17/17 (gerileme yok) |
    | yerel | 13/13 | 6/9, süre sınırı | 13/13; l3 daha önce yerelde koşulmamıştı |

  - Mekanizma tetiklendi.
    - EVREN yakalamasında AI IQ `run {"shell": "python"} test_calc.py` koştu; çıkış 0, çıktı boş.
    - Sonraki istek, o araç sonucunda "[App note: this is NOT a passing test run - the command exited 0 but its
      output shows no test result ...]" notunu taşıyor.
    - Model ardından `python -m pytest test_calc.py` koştu: önce çıkış 1, sonra bir düzeltme, sonra çıkış 0. Cevabı
      ancak o rapordan sonra verdi.
    - Hiçbir koşuda bir cevap koşucu raporu olmadan "testler geçti" demedi. Ölçüt karşılandı.
  - 4. adımın düzeltmediği:
    - EVREN l3_migrate_storage hâlâ 3 gizli testi geçemiyor: VL modelinde model kalitesi sınırı (X1). Verilen testler
      pytest ile geçiyor.
    - Yerel l3 süre aşımında, kendi denetimi sırasında teslim edilen `library.db`'ye beşinci bir kitap yazdı;
      FINDINGS #35 yerel modeller için yeniden açıldı (§6).

- [x] **5. adım (E2), 2026-12-11'de yapıldı; ölçüt amacıyla karşılandı, katı bir parçası karşılanmadı (aşağıda).**
  - Kod:
    - `checks.py`: `input_files`, isteğin adını andığı ve görev başlamadan diskte olan, boş olmayan dosyaları
      listeliyor. `content_lines` ve `shows_content` bir dosyanın metninin modele ulaşıp ulaşmadığına karar veriyor.
    - `orchestrator.py` `input_note`: içeriğin görülmesi, dosyaya erişimden ayrı izleniyor.
      - Bir dosya, `read_file` onu okuduysa ya da ayırt edici satırlarından biri bir araç sonucunda veya önceki bir
        mesajda varsa görülmüş sayılıyor.
      - Dosyayı yalnız adıyla anan bir komut sayılmıyor.
      - Adı geçen bir girdi görülmemişken yazılan ilk programda (`write_file` / `edit_file` ile bir kod dosyası) tek
        bir not onu adıyla anıyor. Hiçbir şey engellenmiyor ve her dosya yalnız bir kez anılıyor.
    - Eski `_unread_files` kullanılmadan duruyor.
  - Canlı denetim, yalnız AI IQ, yakalamayla (koşular `2026-12-11_1601_step5-e2-evren`, `_1605_step5-e2-120b`,
    `_1606_step5-e2-local`):

    | Model | l1_json_csv | l2_log_parser | Önce |
    |---|---|---|---|
    | EVREN | **8/8**, 13 sn | 3/11, 214 sn, 63 istek | 5/8; "log dosyası boştu" diyen 3/11 |
    | 120B | 8/8 | 11/11 | 8/8, 11/11 (gerileme yok) |
    | yerel | 8/8 | koşulmadı (yerelde prefill yüzünden süre sınırına takılıyor, 3. adım) | — |

  - Not yalnız EVREN'de, modelin programı önce yazdığı yerde çıktı. İki görevde de istek gövdeleri onu `write_file`
    sonucunda gösteriyor.
    - 120B'de ve yerelde model girdileri önce okudu; not gönderilmedi, yani gereksiz hatırlatma yok.
    - Nottan sonra EVREN modeli iki görevde de girdiyi okudu (`read_file logs/app.log` satır 1–50, sonra 1–100).
    - l1_json_csv 5/8'den 8/8'e çıktı.
  - EVREN'de l2_log_parser başka bir nedenle hâlâ geçmiyor.
    - Cevap artık logun boş olduğunu söylemiyor. 420 satırın 0'ının eşleştiğini ve nedenin büyük olasılıkla regex
      olduğunu dürüstçe söylüyor.
    - VL modeli (X1) 16 denemede eşleşen bir kalıp yazamadı. AI IQ'nun tur koruması görevi kapattı (`same_calls_6x`).
    - Bu model kalitesi artı 7. adımın tekrar davranışı; E2 değil.
  - Karşılanmayan katı parça: "ayrıştırıcı yazılmadan önce okuma". Not ancak ilk program yazıldıktan sonra
    gelebiliyor, çünkü modelin girdiye dayanmak üzere olduğunu gösteren o yazma. EVREN'de girdi ilk yazmadan bir tur
    sonra ve ayrıştırıcının sonraki her sürümünden önce okundu. Yazmayı bekletmek bir engelleme olurdu; düzeltme
    kuralları bunu dışarıda bırakıyor.

- [x] **6. adım (N1), 2026-12-11'de yapıldı.**
  - Kod:
    - `backend/app/llm/usage.py`: iki düzeyde hız sınırı.
      - Anahtar (`pid`): ayarlı `rpm`, bütün modelleri için birlikte ortak tavan.
      - Üzerindeki her model (`pid|model`).
      - Bir sınır yalnız onun en az %50'si hızında gönderirken 429 gelirse yarıya iniyor, 10 sn'lik bir dalgada en
        fazla bir kez. 429'suz geçen her dakika tavanın onda biri kadar geri artıyor.
      - Bir dakika içinde bir anahtarın iki modelinde gelen 429'lar ortak tavanı da düşürüyor.
      - Hiçbir sayaç kümesi anahtarın tavanından hızlı gönderemiyor: her istek ortak pencerede sayılıyor.
      - Eski kuralın yerini alıyor (AI IQ'nun kendi son dakika sayısının 0,75 katı, 10 dakika).
    - `router.py` modeli `pace` ve `note_rate_limit`'e geçiriyor.
    - `orchestrator.py`: Retry-After'sız bir 429, rastgele saçılımla 2, 4, 8, sonra 10 sn sonra yeniden deneniyor ve
      iki kat yeniden deneme bütçesi alıyor (her 429 yaklaşık 0,1 sn). Retry-After / sıfırlama başlığı verilirse o
      geçerli.
  - Canlı denetim, 550B, yalnız AI IQ, beş görev. Model dışı süre, saniye:

    | Görev | 2. tur | 1. denetim (bekleme 32 sn'ye kadar) | 2. denetim (bekleme en fazla 10 sn) | Sınır (2 × OpenCode) |
    |---|---|---|---|---|
    | l1_fix_bug | 103 | 8 | **4** | 28 |
    | l1_json_csv | 114 | 71 | **27** | 120 |
    | l2_cli_tool | 472 | 88 | **43** | 238 |
    | l2_log_parser | 156 | 106 | **14** | 26 |
    | l3_migrate_storage | 219 | 146 | **24** | 56 |
    | Toplam | 1.064 | 419 | **112** | 468 (OpenCode tek başına: 234) |

    - Koşular: `2026-12-11_1612_step6-n1-550b`, sonra `_1625_step6-n1b-550b`.
    - İkinci denetimde her görev sınırı içinde. Toplam süre 356 sn; 2. turda 1.254 sn'ydi.
    - 429'lar 68 isteğin 29'u (%43). 2. turda %14'tü, çünkü eski kural AI IQ'yu dakikada yaklaşık bir isteğe
      indiriyordu. Diğer ajanlar 2. turda %42–75 almıştı.
  - Kontroller: 13/13, 8/8, 9/9, 11/11 ve 16/17 (2. tur: 17/17).
    - Kaybedilen kontrol gizli `test_borrow_and_delete`: modelin `get()`'i `borrowed`'u `True` değil `1` döndürüyor
      (saklanan çalışma alanında koşuldu).
    - Bu, modelin yazdığı kodun içeriği; hız düzeni yalnız isteklerin ne zaman gönderildiğini değiştiriyor. Burada
      kaydediliyor, gizlenmiyor.
    - İlk denetim "library.db holds the 4 seed books" kontrolünü de kaybetti: modelin kendi denetimi teslim edilen
      veritabanına bir kitap ekledi. Bu yine FINDINGS #35; artık plan adımı 9b.

- [x] **7. adım (E3a), 2026-12-11'de yapıldı.**
  - Kaynaktan bulunan neden:
    - `tooling.py`'de düz okuma olmayan her `run` durum değişikliği sayılıyor, durum değişikliği de diğer bütün
      komutların tekrar sayısını 0'a indiriyordu.
    - Bu yüzden bir curl partisi her geçişte birbirini sıfırlıyor, "Not run again" (üçüncü aynı hata) hiç devreye
      giremiyordu.
  - Düzeltme: bir komut diğerlerini yalnız çalıştıysa ve yeni bir sonuç verdiyse sıfırlıyor. Başarısız olan ya da
    önceki sonucunu yine veren çağrı sıfırlamıyor.
  - Canlı denetimler döngü korumalarında iki motor hatası daha buldu; ikisi de düzeltildi:
    1. **"Aynı cevap 3 kez" koruması protokole bağlıydı.**
       - Üç aynı cevapta araçları kapatıyordu. Metin protokolünde (EVREN) araç çağrısı cevabın parçası, bu yüzden üç
         aynı `read_file` çağrısı araçları hemen kapattı (ilk denetim, 9/13, 161. sn'de kapandı; iz bunu hangi
         korumanın yaptığını söylemiyordu).
       - Native çağrılar cevabı boş bırakıyor ve hiç sayılmıyordu.
       - Artık araç çağrılı bir cevap tur korumasına bırakılıyor (duruma bakıyor: 3'te not, 6'da araçlar
         kapanıyor). Bu koruma araçları kapatırsa iz `closed_by: same_reply_3x` kaydediyor.
    2. **Bir okuma döngüsü tur korumasına görünmüyordu (canlıda doğrulandı).**
       - İkinci denetim: EVREN 60 turluk bütçe görevi bitirene kadar `api/server.py`'yi 44 tur üst üste okudu.
       - Sonucunu bir kırpma götürdüyse okumalar muaf (`ctx_epoch`). `shrink_old_steps`, yeniden okunan bir
         dosyanın eski kopyasını, yeni kopyası tam dururken kayıp sayıyordu. Böylece her tekrar epoch'u ilerletti ve
         tur koruması iki eşit tur hiç görmedi.
       - Artık `history.py`, en yeni okuması tam duran eski kopyaları kayıp değil geçersiz sayıyor. Benzetilmiş bir
         geçmişte bir dosyanın 12 okuması 0 kayıp sayıyor; okuma bütçesini aşan 12 farklı dosya yine 9 sayıyor.
  - Canlı denetimler, l3_rest_api, yalnız AI IQ:

    | Koşu | EVREN kontrolleri | EVREN bitişi | Arada değişiklik olmadan art arda en çok aynı başarısız komut | 120B kontrolleri |
    |---|---|---|---|---|
    | 2. tur | 12/13 | 1.117 sn | aynı parti 13 kez | 13/13 |
    | `_1633_step7-e3a` | 9/13 | araçları aynı-cevap koruması kapattı (hata 1) | 2 | 13/13 |
    | `_1639_step7-e3a-b` | 12/13 | 60 tur bütçesi, 44 aynı okuma (hata 2) | 0 | 13/13 |
    | `_1643_step7-e3a-c` | 11/13 | cevap, 220 sn | 1 | 13/13 |

  - Ölçüt üç koşuda da karşılandı: hiçbir başarısız komut arada değişiklik olmadan 3'ten fazla çalışmadı. 120B her
    seferinde 13/13 (gerileme yok).
  - Canlıda doğrulanmayanlar (kural 10):
    - 13 partilik curl döngüsü geri gelmedi, bu yüzden "Not run again"ın devreye girmesi gerekmedi.
    - Üçüncü koşuda EVREN okumada döngüye girmedi, hata 2'nin düzeltmesi de devreye girerken görülmedi.
    - İkisi de kaynakta düzeltildi; arkalarındaki hatalar canlıda görüldü.
  - EVREN'in kaybettiği kontroller gizli API testleri (`test_list_returns_all`, `test_delete`,
    `test_persisted_in_sqlite`): modelin kodunun içeriği.
  - Üçüncü koşu:
    - 220 sn'nin 194'ü model dışındaydı. Bu araç süresiydi: modelin kendi test betiği koşu başına 31–42 sn sürdü,
      `localhost`'a istek başına yaklaşık 3 sn.
    - Hipotez: Windows önce `::1`'i deniyor, uvicorn ise yalnız IPv4'te dinliyor. Henüz ölçülmedi.

- [x] **8. adım (L1, X2, L3), 2026-12-11'de yapıldı.**
  - Kod:
    1. **L1, `learning.py`:** B8 kararını istem token'ı başına süreye göre veriyor: geçiş turu sonraki tura karşı,
       2,5 kat ve en az 8 sn.
       - Karar model, Ollama manifest özeti (ağırlıklar + şablon + parametreler, `/api/tags`'ten) ve pencere boyutu
         altında saklanıyor; yeniden çekilen bir model ya da başka bir `num_ctx` yeniden ölçülüyor.
       - Görev ortasında öğrenilirse o görevde düşünmeyi artık geri açmıyor. O geçiş ikinci bir tam yeniden okumaydı
         (3. adım kaydının 4. isteği, 43 sn).
    2. **X2, çalışma belleği (`orchestrator.py`):** blok her sağlayıcı için, yalnız yeni satırlarıyla geçmişe
       yazılıyor; yerel yol bunu zaten yapıyordu. Artık son mesajın bir kopyasına eklenmiyor.
    3. **X2, kısaltma (`history.py`):** bulutta eski adımlar 8 mesajlık partilerle kısaltılıyor (`SHRINK_BATCH`); iki
       kayma arasında öncesindeki hiçbir şey yeniden yazılmıyor. Yerelde değişmedi (yalnız bütçeye yaklaşınca).
    4. **L3:** hata ayıklama yönergesi başarısız bir komuttan sonra artık sistem istemine konmuyor. Görev başına bir
       kez başarısız sonuçla birlikte geçmişe gidiyor. Kullanıcının seçtiği rol (`@debugger`) sistem rolü olarak
       kalıyor.
  - Yolda bulunan:
    - `local_runtime.models_dir()` bu makinede `~/.ollama/models`'a bakıyor: Ollama'nın deposu `OLLAMA_MODELS`'ta
      değil Ollama uygulamasında ayarlı, yeni `manifests-v2` düzenini de tanımıyor. Model kimliği bu yüzden
      `/api/tags`'ten geliyor.
    - `model_blob()` aynı yolu kullanıyor, büyük olasılıkla burada da yanlış. Ölçülmedi; sonraki bir adıma bırakıldı.
  - Canlı denetim 1, 120B, 2. turun 17 görevi, yalnız AI IQ (`2026-12-11_1652_step8-x2-120b`, kayıtlar
    `captures/step8-120b`'de):

    | Ölçü | 2. tur | 8. adım | Ölçüt |
    |---|---|---|---|
    | Taze girdi | 680.652 | **584.057** (−%14,2) | daha düşük ✓ |
    | Toplam girdi | 1.795.004 | **1.737.433** (−%3,2) | ≤ 1,80M ✓ |
    | Çıktı token'ı | 81.970 | 84.541 (+%3,1) | ±%10 ✓ |
    | Medyan TTFT | 0,88 sn | 0,86 sn | artmamalı ✓ |
    | Toplam süre | 795 sn | 704 sn (−%11,5) | artmamalı ✓ |
    | Kontroller | 199/200 | 199/200, hiçbir görev kayıp vermedi | ✓ |

    - Önbellek payı %62,1'den %66,4'e çıktı. Taban istem büyümedi.
    - Mekanizma kayıtlarda denetlendi: yalnız önceki bir öneke ekleyen istekler 20'de 7'den (3. adım) 131'de 85'e
      çıktı.
    - Görev ortasında hâlâ değişenler (iyileştirme fırsatı, bu ölçüt değil): 4–7 mesajda birkaç sistem mesajı
      değişikliği ve parti sınırlarında asistan mesajları.
  - Canlı denetim 2, yerel Cyber Coder, 8 basit görev (`_1706_step8-l1-local`, kayıtlar `captures/step8-local`'de):

    | Ölçü | 1. tur | 8. adım | Ölçüt |
    |---|---|---|---|
    | 2. istek TTFT, medyan | 18,65 sn | **6,4 sn** | < 8 sn ✓ |
    | Kontroller | 46/46 | 46/46 | ✓ |
    | s_add_function | 162 sn (bir istek 82 sn) | 61 sn | — |
    | s_rename | 641 sn | 217 sn | — |

    - B8 geçişi ikinci görevde öğrendi: geçiş turunda istem token'ı başına 6,66 ms, sonrakinde 1,34 (5 kat). O
      andan sonra düşünme bir daha değişmedi. 34 isteğin hiçbirinde görev ortasında geri dönüş ya da sistem istemi
      değişikliği yok.
  - Kimlik düzeltmesinden sonra yeniden denetim (uygulamanın model adları `ollama:` taşıdığı için anahtarda özet boş
    kalıyordu): `_1718_step8-l1b-local` kararı `…|3cb2ce321fc9|32768` altında sakladı; 3 görev 13/13, 2. istek TTFT
    medyanı 7,1 sn (ilk görev öğreniyor, 23,4 sn).
  - Kapsanmayan (iyileştirme fırsatı): her yeni görevin ilk isteği yaklaşık 3.300 token'ı yeniden okuyor (yaklaşık
    21 sn), çünkü sistem mesajı görevden göreve değişiyor (%86 ortak önek). Bu X7/B12 alanı, bu adımın ölçütü değil.

- [x] **Adım 9 (E3b, E4b, E4d, #35), 2026-12-11'de yapıldı; iki gerileme bulundu, artık §A'nın R1 ve R2 maddeleri.**
  - Kod:
    - `checks.py`: curl çıkış kodu 3/6 ve hatalı URL hataları için bir `ERROR_PLAYBOOK` girdisi: gövdeyi bir dosyadan
      gönder (`-d @body.json`) ya da Python `urllib` kullan.
    - `registry.py`: F841 ve B904 bir yazmadan sonra tek bir "Tidy-up" satırında döner; hata sayılmaz ve uygulama
      tarafından asla düzeltilmez.
    - `verify.py` + `shell_tools.py` (#35): kendinden önce var olan bir veri dosyasını (.db, .sqlite, .json, .jsonl,
      .csv) değiştiren bir denetim komutu (bir test betiği, `python -c`, bir betik kabuğu) bir not alır: gerçek veriye
      yazdı; onu geri koy ve bir kopya üzerinde test et. Görev başına dosya başına bir kez; komutun sonucu değişmez.
  - Canlı kontrol, yalnızca AI IQ (koşular `2026-12-11_1728_step9-evren`, `_1745_step9-120b`, `_1754_step9-550b`,
    `_1802_step9-local`):

    | Görev | EVREN | 120B | 550B | Yerel | 2. tur (EVREN / 120B / 550B) |
    |---|---|---|---|---|---|
    | l2_cli_tool | 9/9 | 9/9 | — | — | 8/9 / 9/9 / 9/9 |
    | l3_migrate_storage | 6/17 | 17/17 | 17/17 | 10/17, kapatıldı (`same_reply_3x`) | 6/17 / 17/17 / 17/17 |
    | l3_rest_api | 10/13 | 13/13 | — | — | 12/13 / 13/13 / 13/13 |
    | l5_feature_spec | 14/18, kapatıldı (`same_calls_6x`) | 18/18 | — | — | 13/18 / 17/18 / 18/18 |
    | l6_long_project | 11/17, kapatıldı (`same_calls_6x`) | 17/17 | 16/17, adım sınırı | — | 16/17 / 17/17 / 16/17 |
    | w_search_docs | 5/5 | 5/5 | — | — | 4/5 / 5/5 / 5/5 |

  - 120B: 79/79, 2. turdan bir kontrol fazla (78/79), gerileme yok.
  - EVREN l3_rest_api 10/13: 7. adımdaki aynı üç gizli API testi. Aynı VL model üzerinde 2. tur ve 7. adımın üç tekrar
    koşusu 12, 9, 12 ve 11 verdi. Bu, modelin bu görevdeki saçılımı, yeni bir hata sınıfı değil; X1 tekrar koşusunda
    yeniden ölçülecek.
  - Devreye girenler:
    - #35 veri notu: EVREN l5_feature_spec'te CANLI DOĞRULANDI (`used_coupons.json`, modelin pytest koşusundan sonra).
    - curl kılavuzu: hiçbir koşuda curl hatası olmadı, devreye girmesi gerekmedi (E3b BELİRTİ YOK).
    - E4b: EVREN ve 120B'de w_search_docs 5/5 (BELİRTİ YOK).
    - Düzenleme satırı: devreye girdiği görülmedi.
  - Gerilemeler ve sebepleri (hipotez yok):
    1. **550B l6_long_project** 2. turda bitmişti, burada adım sınırında bitti. 61 istek, 34'ü 429, 27 model cevabı:
       sağlayıcı yeniden denemeleri adım sayılıyor (R1). 6. adım yeniden denemeleri kısa ve sık yaptığı için bu ortaya
       çıktı.
    2. **Aynı görev iki F401 import teslim etti**, çünkü kullanılmayan import temizliği yalnızca biten görevde çalışıyor
       (R2).
    3. **EVREN l6_long_project 16/17 → 11/17.** 44 isteğin hepsi `qwen3-vl-30b-a3b` modeline gitti (bütün EVREN
       koşusunda 119'da 119) ve tur koruması 6 aynı okumadan sonra görevi kapattı. 2. turda bu görevin isteklerinin bir
       kısmı flash modele gitmişti. Sebep: X1; R5 maddesi X1 tekrar koşusunu bekliyor.
  - Yerel l3_migrate_storage 10/17 (4. adım: süre sınırında 6/9): model önce bütün girdileri okudu, sonra yeni
    `storage.py` dosyasını ayrıştırıcının tek söz söylemeden düşürdüğü karışık bir çağrı biçiminde yazdı. Aynı biçimdeki
    `run` çağrıları üç kez gizlendi, aynı cevap koruması araçları kapattı ve cevap ham çağrı sözdizimi oldu: P1 ve P2
    maddeleri. `library.db` oluşmadığı için #35 yerelde ölçülemedi.
  - EVREN l3_migrate_storage: model `library/storage.py` dosyasını okumadan değiştirdi, sonra uydurmak için verilen
    testleri ve `service.py` dosyasını değiştirdi: R3 ve R4 maddeleri.

## 10. 1. tur: yerel Cyber Coder, basit görevler (değişmedi)

| Görev | AI IQ 300 | Cline |
|---|---|---|
| s_hello | 3/3, 86 sn | 3/3, 177 sn |
| s_add_function | 13/13, 162 sn | 13/13, 124 sn |
| s_fix_syntax | 4/4, 69 sn | 4/4, 100 sn |
| s_word_count | 4/4, 48 sn | 1/4, 224 sn |
| s_json_config | 6/6, 47 sn | 6/6, 110 sn |
| s_rename | 6/6, 641 sn | 6/6, 394 sn |
| s_csv_sum | 5/5, 67 sn | 5/5, 173 sn |
| s_readme | 5/5, 48 sn | 5/5, 100 sn |

## Koşular

| Koşu | Model | Ajanlar | Görev | Durum |
|---|---|---|---|---|
| 2026-12-10_2054_simple-cyber | Cyber Coder (yerel, CPU, 32K) | AI IQ 300, Cline | 8 basit | bitti |
| 2026-12-10_2254_full5-nvidia | Nemotron 120B + 550B | beşi | 17 | silindi (H4) |
| 2026-12-11_0000_full5-nvidia | Nemotron 120B + 550B | beşi | 17 | silindi (H1) |
| 2026-12-11_0135_full5-evren | evren:auto | beşi | 17 | bitti; modeller ajana göre farklı (X1) |
| 2026-12-11_0641_full5-nvidia | önce Nemotron 120B, sonra 550B | beşi | 17 + 17 | bitti |
| 2026-12-11_2317_speed-same-time | evren:auto | AI IQ 300, OpenCode | 2 | bitti; aynı saat: ikisi de 13/13 + 17/17; model başına hız iki yöne de oynuyor (l3 deepseek AI IQ 58, OpenCode 17 token/sn) |
| 2026-12-11_2336_speed-s1 | evren:auto | AI IQ 300, OpenCode | 2 | bitti; S1 (OpenCode gibi, yönlendirici takma adına preserve_thinking yok): ölçülebilir hız değişimi yok; l3 farkı = qwen3.8'e giden 2.482 token'lık yazım (189 sn) ile OpenCode'un deepseek'e giden 1.923 token'lık yazımı (61 sn) |

Raporlar: `runs/<id>/report/REPORT.tr.md` ve `REPORT.md`. Koşu log'larında anahtar arandı: bulunmadı.
