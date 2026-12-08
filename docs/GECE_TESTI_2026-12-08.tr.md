# Gece onarımı ve canlı testler · 8 Aralık 2026

[English](GECE_TESTI_2026-12-08.md)

Bu belge 8 Aralık gecesi yapılan planlı oturumun kaydıdır. Önce [nihai onarım planındaki](NIHAI_ONARIM_PLANI.md) açık işler ele alındı, sonra dört modelle canlı test yapıldı. Testlerde çıkan hatalar aşağıdaki listede sırayla giderildi. Commit, push veya sürüm yayımı yapılmadı.

## Plandan kapatılan işler

| İş | Sonuç |
|---|---|
| Cyber Coder mağaza raporu | 7/7, 525 sn, normal kapanış (TODO 2/2). Sürenin yaklaşık 160 sn’si yerel önbelleğin kaçmasından geliyordu. |
| Yerel bağlam bütçesi | Yerel kırpma eşiği pencerenin %55’inden %75’ine çıktı. Kırpma ve özet artık daha seyrek. |
| Görev içi proje ağacı | Yerel modelde sistem istemindeki ağaç görev boyunca sabit. Yeni dosyalar çalışma belleği bloğunda listeleniyor. |
| Kanıtın eskimesi | README, rapor, görsel gibi belge ve medya değişiklikleri geçen test ve tarayıcı kanıtını artık “eskidi” yapmıyor. |
| Türkçe karakter bozulması | Tek bir kırık UTF-8 dizisi olan komut çıktısı satırı artık OEM kod sayfasına düşmüyor. |
| Ön yüz derlemesi | `npm run build` geçti. |

## Canlı test sonuçları (ilk tur)

| Model | Görevler | Kontroller | Süre | Not |
|---|---|---|---|---|
| EVREN auto | 6 | 29/32 | 32 dk | Çok dosyalı değişiklik 1/4 ve yanlış “bitti”. İki görev bütçe durumuyla kapandı. |
| Nemotron 3 Ultra 550B | 6 | 32/32 | 5,5 dk | 3 eskimiş referans hatası; model kendini toparladı. |
| Nemotron 3.5 Super 120B | 6 | 32/32 | 5,1 dk | Belge başlığı iki kez yanlış reddedildi (motor hatası). |
| Cyber Coder (yerel) | 4 | 17/17 | 19 dk | Mağaza 697 sn; önbellek kaçırmaları sürüyor. |

Görevler: mağaza (sepet ve kalıcılık), Word ve PDF belgesi, bozuk Python onarımı, beş dosyalı yeniden adlandırma, sohbette çeviri, yapılacaklar web uygulaması. Yerel modelde belge ve web uygulaması süre nedeniyle çalıştırılmadı. Raporlar: [EVREN](../eval/reports/20261208-063649/report.md) · [550B](../eval/reports/20261208-065014/report.md) · [120B](../eval/reports/20261208-065532/report.md) · [Cyber Coder](../eval/reports/20261208-071455/report.md).

## Testlerde bulunan hatalar ve onarımlar

- [x] **H1 · Düzenleme döngüsü (EVREN).** Bir yeniden adlandırmada model, zaten değişmiş satırı beş kez gönderdi. Eski adın kaldığı satırı görmedi. “Değişiklik yok” yanıtı artık eski adın hâlâ geçtiği satırları numarasıyla gösteriyor.
- [x] **H2 · Yanlış “bitti” (EVREN).** `pricing.py` ve `README.md` düzenlemeleri başarısız kaldığı halde görev başarıyla kapandı. Son düzenlemesi başarısız olan ve sonra değişmeyen dosyalar artık izleniyor. Model bir kez geri gönderiliyor. Hâlâ açıksa son yanıtta “düzenleme UYGULANMADI” satırı çıkıyor (TR/EN dil anahtarı).
- [x] **H3 · Kopya dosya TODO’yu açıyor (EVREN).** `todo/index.html` ile kapanan madde, aynı adın kökte de yazılmasıyla yeniden açıldı. Görev “açık 4/7” ile bitti. İlk kanıt dosyaları hâlâ varsa madde kapalı kalıyor.
- [x] **H4 · `browser_find` argümanı (EVREN).** Model `query=""` ve `text="25"` gönderdi. Aynı boş arama altı kez yapıldı ve araçlar kapandı. `text`, `name`, `label`, `search` artık sorgu olarak okunuyor; toplu tarayıcı adımlarında da.
- [x] **H5 · Belge başlığı (120B).** Rapor düzenindeki `<h1>` başlığı DOCX kapak hücresinde okunmadı. PDF’de çizim sırası yüzünden en sona düştü. Model başlığı `<h2>` yapmak zorunda kaldı. DOCX başlıkları artık belge sırasıyla, tablo hücreleri dahil okunuyor. PDF metni sayfa konumuna göre sıralanıyor. Özet satırı başlığı da gösteriyor.
- [x] **H6 · Yerel önbellek kaçırması (Cyber Coder).** Araç grubu turlar arasında değişince istemin tamamı yeniden işleniyordu. Yerelde sunulan araç kümesi görev içinde yalnız büyüyor. Her tura istem ve araç imzası eklendi; izde değişiklik görülebiliyor.
- [x] **H7 · Yeniden ölçüm.** Düzeltmelerden sonra EVREN (mağaza, beş dosya, web uygulaması), 120B (belge) ve Cyber Coder (mağaza) yeniden çalıştırıldı. Sonuçlar aşağıdaki tabloda.
- [x] **H8 · Yanlış klasördeki dosyalar (EVREN).** Web uygulaması görevinde model dosyaları `todo/` yerine proje köküne yazdı ve kontrol hiçbirini bulamadı. Teslim hatırlatması artık aynı adlı dosyaların nerede olduğunu söylüyor. Modelden dosyaları istenen yola yazmasını ve yanlış yerdeki kopyayı silmesini istiyor. Web uygulaması 5/8’den 8/8’e çıktı.
- [x] **H9 · Tanımsız ad (EVREN).** `models.py` dosyası import satırı olmadan `@dataclass` kullandı ve görev kapandı. Ruff’ın F821/F822/F823 satırları artık sözdizimi hatası gibi izleniyor. Sorun, dosyayı gerçekten değiştiren bir yazmaya kadar açık kalıyor. Hâlâ açıksa son yanıtta “tanımsız ad” satırı çıkıyor (TR/EN dil anahtarı).
- [x] **H10 · Yerel kırpmanın önbelleği kaçırması (Cyber Coder).** Eski adımlar her turda kısaltılıyor, bu da istemi yeniden yazıyordu. Yerel modelde artık yalnız tahmin bütçenin %85’ini geçince kırpılıyor. Mağaza 697 sn’den 468–476 sn’ye indi (üç çalıştırma). Yalnız iki tam istem işleme kaldı: araç grubunun eklendiği tur ve bütçeye yaklaşılan tur.
- [x] **H11 · Değerlendirmenin bıraktığı anahtar kopyası (`--keep`).** `--keep` ile geçici klasörde `secrets.json` kopyası kalıyordu. Kopya artık her durumda sonda siliniyor; `--rescore` için tutulan klasörler anahtar istemiyor. Bu gecenin klasörleri silindi, eski çalıştırmalardaki anahtar kopyaları kaldırıldı. Değerlendirme README’si (EN/TR) güncellendi.

### Yeniden ölçüm sonuçları

| Model | Görev | Önce | Sonra | Rapor |
|---|---|---|---|---|
| 120B | Word ve PDF belgesi | 7/7, 110 sn, 12 araç hatası | 7/7, 35 sn, 0 araç hatası | [20261208-073248](../eval/reports/20261208-073248/report.md) |
| Cyber Coder | Mağaza | 7/7, 697 sn | 7/7, 468 sn | [20261208-075106](../eval/reports/20261208-075106/report.md) |
| EVREN | Mağaza | 4/7 | 7/7 | [20261208-075339](../eval/reports/20261208-075339/report.md) |
| EVREN | Web uygulaması | 5/8 | 8/8 | [20261208-080121](../eval/reports/20261208-080121/report.md) |
| EVREN | Beş dosyalı değişiklik | 1/4 | 2/4 | [20261208-080121](../eval/reports/20261208-080121/report.md) |

Beş dosyalı değişiklik hâlâ modelin sınırında. Son çalıştırmada mantık 2,0 yerine 1,5 verdi ve model `price` adını parametre olarak bıraktı. Motor artık iki açık sorunu da bildiriyor; görevi yanlış “bitti” ile kapatmıyor.

## Gözlemler (motor değişikliği gerekmedi)

- 550B mağaza görevinde üç tıklama sayfa yeniden çizildiği için eski referansa gitti. Motor anlık görüntü istedi, model toparlandı.
- 120B beş dosyalı görevde dört dosyaya yalnız `path` ile `write_file` gönderdi. Motor açık hatayla reddetti, model sonraki turda doğru yazdı.
- EVREN çeviriyi 0,5 sn’de tek turda yaptı; kaynak kısa.

## Açık kalanlar (8 Aralık sabahı kapatıldı)

- [x] **A1 · Uyarılı yanıtın durumu.** Uygulamanın kendi “bitmedi” uyarısıyla giden yanıt “ok” olarak kaydediliyordu. Üç uyarı (“teslim edilmedi”, durum bloğu, “çözülmedi”) artık bir `open_warning` işareti koyuyor. Görev bu durumda `budget` olarak kaydediliyor: bitmedi sayılıyor ve devam düğmesi çıkıyor. Yeni bir uçtan uca kontrol bunu sınıyor: `budget resumable=True`.
- [x] **A2 · `WinError 10053` kaynağı.** Çerçeve vekilinin yerel sunucusu (`frame_proxy.py`), tarayıcı bağlantıyı yanıt ortasında kapatınca hata akışına traceback basıyordu. Artık önizleme sunucusuyla aynı sessiz sunucu sınıfını (`QuietHTTPServer`) kullanıyor. Modelin başlattığı `python -m http.server` de aynı bloğu kendi çıktısına yazar. Çalıştırma denetimi (`execution_check`) bunu “çıktıda hata” sayıyordu. Artık yalnız istemci kopmasıyla biten bloğu dışarıda bırakıyor; aynı çıktıdaki gerçek hata yine bulunuyor. Testler: `tests/test_client_abort_not_error.py`.
- [x] **A3 · TR/EN kelime kuralları (P1.5, ilk bölüm).** Teslim, TODO, test, hesap, nasıl yapılır, dosya düzenleme ve başarısızlık kararları artık 14 dilde daha aynı sonucu veriyor. `intents.json` dosyasına dokuz yeni niyet eklendi. Türkçe/İngilizce desenler değişmedi; diğer dillerin kelimeleri yalnız Türkçe veya İngilizce olmayan metinde deneniyor. Yanlış eşleşme verebilecek kökler bilerek dışarıda bırakıldı (örneğin Rusça “ошибк”, çünkü “ошибок нет” yani “hata yok” da eşleşir). Test: `tests/test_intents_third_language.py` (43 durum: TR, EN, DE, ES, FR).
- [x] **A4 · Araç, skill, MCP ve ajan uyumu.** Yeni bir test, motor kümelerinde, skill/ajan `tools:` listelerinde ve `<tool name>` örneklerinde geçen her araç adının gerçek bir araç olduğunu denetliyor. Kayıtlı 62 aracın hepsi bir grupta. Bu denetimden iki düzeltme çıktı. `google` grubu `need_tools` listesinde yoktu, bu yüzden model onu hiç isteyemiyordu. Playwright MCP araç adlarını listeleyen bir skill, o sunucu kapalıyken reddediliyordu. Test: `tests/test_tool_catalog_consistency.py`.
- [x] **A5 · Panel ekranda.** Geçici veri ve mock modelle çalışan izole bir örnek tarayıcıda denetlendi. Şunlar doğru çalıştı: bağlam sayacı (7K / 64K, bileşenlerin toplamı tutuyor), sıkıştırma (4 mesaj özete katlandı, “Özet aktif”), yeni sohbete geçiş (0) ve geri dönüş (1K), Notlar, Defter ve Çalışma belleği sekmeleri. Konsoldaki tek hatalar denetimin kendi elle yaptığı üç çağrıydı. Denetlenmeyen: model değişimi (mock'ta tek model var).
- [x] **A6 · Önceden başarısız olan dört uçtan uca kontrol.** NOFILE ve HELDANS eski bir metni ya da yalnız Markdown içeren bir senaryoyu bekliyordu. Sohbet istemi ise geçici klasör yolunun uzunluğu kadar sınırı aşıyordu. Testler güncel davranışa uyarlandı. Sohbet istemi kısaltıldı (3576 → 3449) ve kontrol yolu hesaba katmıyor. Sonuç: 58/58. Bir çalıştırmada tek seferlik bir zamanlama hatası görüldü; kontrol artık ayrıntıyı yazdırıyor.
- [x] **A7 · `wsl_env.json` sohbet yalıtımı (kullanıcı bildirimi).** Sunulan siteler tek bir ortak dosyada, sahip bilgisi olmadan tutuluyordu. `wsl_env status` her sohbetin proje yollarını listeliyordu ve başka bir sohbet o yollarda işlem yapıyordu. Aynı adlı klasörler (`shop`) de birbirinin kaydının üstüne yazıyordu. Her site artık sahibini kaydediyor: bir proje ya da sohbetin kendisi. `status`, `test`, `logs` ve `unsite` yalnız o sahibin sitelerini görüyor. Sahip bilgisi tutulmadan önceki bir kayıt, klasörünü barındıran sohbete ait sayılıyor. Başka sohbetin aynı adlı sitesi varsa yeni site yeni bir ad alıyor (`shop-2`). Başka sohbetin sitesine ait `/var/www/aiiq/<site>` yoluna yazılmıyor. Makinenin kurulumu (WSL, paketler, veritabanı kullanıcısı) ortak kalıyor. Test: `tests/test_wsl_chat_isolation.py`.
- EVREN beş dosyalı değişiklik (2/4): mantık hatası ve kalan parametre adı modelin sınırı; motor bunları gösteriyor.
- P1.5'in geri kalanı: envanterde model yanıtını okuyan kurallar hâlâ var (ör. `CHANGE_CLAIM`, geçmiş zaman iddiaları). Bunlar şimdilik Türkçe/İngilizce kalıyor.

## Son durum

Sabah onarımlarından sonra: 925 test ve 58/58 uçtan uca kontrol geçiyor. Ruff F821/F823/E9 temiz (iki bulgu, değerlendirme görevlerinin bilerek bozuk bırakılmış tohum dosyaları). `check_docs.py` geçiyor. Temiz zip `data/`, `chat/`, `workspace/` ve `docs/` olmadan yeniden oluşturuldu. Önceki zip yedeklendi. `data/` silinmedi, çünkü sağlayıcı anahtarlarını tutuyor; bu karar kullanıcının.
