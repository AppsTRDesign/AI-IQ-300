# Bulgular 2026-12-29: GitHub kod taraması (CodeQL)

111 açık uyarı tek tek koda bakılarak ayrıldı: **14 düzeltildi, 97 yanlış alarm.** Düzeltmeler v1.8.3'te. Kalan 110 uyarı kullanıcının onayıyla GitHub'da gerekçesiyle kapatıldı; açık uyarı yok.

Tehdit modeli `BULGULAR_2026-12-23b_GUVENLIK.md` ile aynı: gerçek açık, kullanıcının değil **başka birinin** (yabancı MCP sunucusu, indirilen dosya, dışarıdan gelen metin) uygulamanın yetkisini kullanabilmesidir.

Uyarı ve satır numaraları GitHub'daki v1.8.2 koduna (41085ca) göredir. Yeni bulgular 1503–1509; sıradaki numara 1510.

## A. Düzeltilenler

- [x] **1503 (kritik): Kötü niyetli bir MCP sunucusu "Oturum aç" düğmesiyle uygulamayı ele geçirebiliyordu.** 373 ve 374 incelenirken bulundu; taramanın kendisi görmedi.
  - Sebep: Sunucunun bildirdiği giriş adresi denetlenmeden sekmeye veriliyordu. Adres `javascript:` ile başlarsa kod uygulamanın kendi yetkisiyle çalışıyordu; bu yetki komut çalıştırmayı da kapsar.
  - Çözüm: Giriş, belirteç ve kayıt adresleri http(s) olmak zorunda (`mcp_client.oauth_start`). Sekmeyi açan kod da aynısını ister (`authTab.js`). Sunucunun "web sitesi" bağlantısı da aynı süzgeçten geçer.
  - Kanıt: Gerçek Chrome'da, Ayarlar > MCP > Oturum aç. Önce sahte sunucu uygulamada "TAKEN-OVER" adlı bir proje açtı; şimdi açamıyor ve "Oturum açma başlatılamadı" görünüyor.
- [x] **1504 (373, 374): Bir MCP sunucusu uygulamaya kendi denetim adresini çağırtabiliyordu.**
  - Sebep: Yönlendirmeler ve giriş adresleri 127.0.0.1'i gösterebiliyordu. Uygulamanın kendi isteğinde `Origin` olmadığından koruma da durdurmuyordu.
  - Çözüm: Uzaktaki bir sunucu bu bilgisayarın adresine yönlendiremez; her yönlendirme ayrı denetlenir. Sunucu zaten bu bilgisayarda çalışıyorsa hiçbir şey değişmez.
  - Kanıt: Sahte sunucuyla dört yol denendi; üçünde istek 127.0.0.1:8300'e gidiyordu, şimdi hiçbirinde gitmiyor. Dürüst sunucu, ayrı giriş sitesi ve yerel sunucu önceki gibi çalışıyor.
  - Sınır: Kendi ağ adresiyle (192.168…) eklenen ve girişini `localhost` diye bildiren bir sunucu artık reddedilir; `localhost` adresiyle eklenmesi gerekir.
- [x] **1505 (345, 351, 353): Çalışma klasörü dışındaki bir ağ yolu, reddedilmeden önce açılıyordu.**
  - Sebep: `\\sunucu\paylaşım` yolu önce diske soruluyor, sonra reddediliyordu. Windows bu sırada yabancı sunucuya kullanıcı adını ve parola özetini gönderebilir. Modelin dosya aracına verilen bir yol yeter; örneğin modelin okuduğu bir web sayfası bunu isteyebilir.
  - Çözüm: Başka paylaşımdaki yol adına bakılarak reddedilir (`policy.other_share`). Klasörü ağda olan projeler ve eklenen klasörler çalışmaya devam eder. Dışarıdan ajana verilen resimler de yalnız çalışma klasöründen alınır.
  - Kanıt: Aynı 403 cevabı 26,9 sn yerine 0,00 sn'de geliyor; ağa çıkılmıyor. Parola özetinin gerçekten gittiği denenmedi.
- [x] **1506 (448): İndirilen bir video projesi klasör dışına dosya yazabiliyordu.**
  - Sebep: Sahne yazısının rengi ffmpeg süzgecine olduğu gibi giriyordu; içindeki virgül yeni bir süzgeç başlatıyordu.
  - Çözüm: Renk, öteki renk alanlarıyla aynı kalıptan geçer (`video_edit.plan`).
  - Kanıt: Önce çalışma klasörünün dışında, içeriği seçilmiş bir dosya oluştu; şimdi "color … is not valid". Normal renkle video çıkıyor.
- [x] **1507 (396, 403, 406, 410, 414, 451, 453): Yedi düzenli ifade özel hazırlanmış metinde uygulamayı donduruyordu.**
  - Kanıt: 20 bin karakterlik en kötü metinde 0,4–7,1 sn sürenler 6 ms ve altında. Eski ve yeni ifade, her biri en az bir milyon rastgele metinde ve 80 gerçek dosyada aynı sonucu verdi. (453'te yalnız kullanılan evet/hayır cevabı karşılaştırıldı.)
- [x] **1508: Yazı tipinin yolunda kesme işareti (`'`) varsa video üretilemiyordu.** 1506 incelenirken bulundu.
  - Kanıt: `it's.ttf` ile önce "No such filter", şimdi video çıkıyor.
- [x] **1509 (445): Güvenlik becerisi büyük harfli `<SCRIPT>` etiketini görmüyordu.** İfade artık harf büyüklüğüne bakmıyor; büyük ve küçük harfli beş örnekte doğru cevap verdi.

| Uyarı | Yer | Sonuç |
|---|---|---|
| 345 | `agents/external_main.py` 988 | 1505: metindeki resim yolu klasör dışını ve ağ yolunu gösterebiliyordu |
| 351, 353 | `policy.py` 167, 220 | 1505: ağ yolu reddedilmeden önce açılıyordu |
| 373, 374 | `mcp_client.py` 1223, 1225 | 1504: sunucunun verdiği adres bu bilgisayara geri dönemez. Adresin kendisini kullanıcı yazar; o kısım bilerek serbest |
| 396 | `agents/checks.py` 123 | 1507: 0,38 sn → 0,7 ms |
| 403 | `agents/ledger.py` 208 | 1507: 0,43 sn → 0,5 ms |
| 406 | `agents/runstate.py` 398 | 1507: 0,47 sn → 0,5 ms |
| 410 | `tools/shell_tools.py` 311 | 1507: 7,1 sn → 6 ms |
| 414 | `agents/team.py` 907 | 1507: 1,7 sn → 0,3 ms |
| 445 | `skills/security/kit/headers.py` 34 | 1509: büyük harfli `<SCRIPT>` ve `ONCLICK=` görülmüyordu |
| 448 | `tools/video_edit.py` 1054 | 1506: sahne rengi denetlenmeden ffmpeg süzgecine giriyordu |
| 451 | `image_models.py` 76 | 1507: 2,2 sn → 0,9 ms |
| 453 | `skills/flowchart/kit/check.py` 22 | 1507: 126 karakterde 20 sn'de bitmiyordu → 1,2 ms |

## B. Yanlış alarmlar

Süreler, taramanın kendi örnek metniyle 20 bin karakterde ölçüldü.

| Uyarı | Yer | Neden açık değil |
|---|---|---|
| 303 | `agents/stream_parser.py` 61 | Bulgu 346: en kötü 0,16 sn, yalnız modelin bozuk çıktısında. Bilinen ve bırakılan |
| 342, 343, 344 | `frontend/src/components/MediaViewer.jsx` 223 | `javascript:` adresi bu bağlantıdan çalışmıyor (`noreferrer`'lı yeni sekme; Chrome'da denendi). Yine de bağlantı artık yalnız http(s) alır |
| 346 | `agents/history.py` 396 | Sohbet kimliği `[0-9a-f]{6,32}` kalıbından, mesaj numarası `int()` içinden geçiyor |
| 347, 348, 349, 427, 444 | `main.py` 2606, 3140, 3142, 3145; `tools/video_edit.py` 1362 | Hedef önce `_resolve` ile çalışma klasörüne sınırlanıyor |
| 350 | `agents/member_log.py` 170 | Kart ve sohbet kimliği yalnız onaltılık rakam olabiliyor |
| 352 | `policy.py` 218 | Yalnız klasörün içindeki ilk parçanın varlığına bakıyor; sonuç alttaki sınır denetiminden geçiyor |
| 354 | `tools/registry.py` 448 | Yol bir satır önce `resolve_in` ile sınırlandı |
| 357, 358, 359, 360, 361, 362, 363, 364 | `sqlite_structure.py` 210, 214, 219, 306, 309 | Veritabanı yolu `_sqlite_path` ile çalışma klasörüne sınırlanıyor |
| 365 | `tools/task_scratch.py` 55 | Yol yalnız sohbetin kendi `scripts/` klasörünün içindeyse buraya geliyor |
| 366, 367, 368, 369, 370, 371, 372 | `llm/families.py` 429, 440, 451, 455, 467, 484; `llm/providers.py` 716 | Yalnız sağlayıcının düşünme seçeneklerini ya da istek biçimini seçiyor; güven kararı vermiyor, anahtar göndermiyor |
| 375, 376, 377, 378, 379, 380, 381, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 392, 393, 394, 395 | `main.py` 6191; `sqlite_export.py` 49, 57, 74, 76; `sqlite_structure.py` 159, 177, 181, 184, 186, 254, 257, 259, 264, 267, 270, 274, 279, 286, 292, 294 | Tablo ve sütun adları tırnaklanıyor (`"` ikileniyor) ve gerçek listeyle karşılaştırılıyor; tür ve varsayılan değer kalıptan geçiyor. Kullanıcının kendi veritabanı, tek komut |
| 397 | `agents/external_main.py` 986 | En kötü 18 ms |
| 398, 401, 402 | `agents/history.py` 150, 815, 819 | Yalnız modelin kendi cevabında; en kötü 0,2 sn, 200 bin karakterlik gerçek cevapta 22 ms |
| 399, 400 | `agents/history.py` 805, 807 | En kötü 62 ms; uygulama bloğu hep kapattığı için gerçek sonuçta 1,6 ms |
| 404 | `main.py` 4946 | En kötü 16 ms, adresi kullanıcı yazıyor |
| 405, 407, 408, 409, 412, 415, 449, 450, 452 | `tools/registry.py` 284; `sqlite_structure.py` 46, 48; `tools/shell_tools.py` 296, 390; `agents/tooling.py` 1353; `aiiq_connect.py` 572, 576; `image_models.py` 197 | En kötü 1 ms |
| 411 | `tools/shell_tools.py` 369 | Yalnız kapanmayan 10 bin tırnakta 1 sn; komutu model yazıyor. 200 bin karakterlik gerçek komutta 5 ms |
| 413 | `tools/shell_tools.py` 470 | Yalnız kapanmayan binlerce metin başlangıcında 0,4 sn; 200 bin karakterlik gerçek komutta 1,6 ms |
| 416, 417, 418, 419 | `policy.py` 97, 99 | Değişken adı `\w+` ile bulundu; özel karakter içeremez |
| 420 | `agents/relaunch.py` 17 | Taramanın gördüğü tekrar `(?!-)` yüzünden oluşmuyor; kendi örneğiyle 0,3 ms |
| 421, 422 | `skills/security/kit/headers.py` 92; `skills/remote-server/kit/web_check.py` 54 | Python 3.12'nin varsayılanı en az TLS 1.2 (ölçüldü). Araç yalnız sertifikayı okuyor |
| 423 | `agents/external_main.py` 306 | SHA-1 yalnız "metin değişti mi" diye bakmak için; parola ya da imza değil |
| 424, 425, 426 | `main.py` 6440, 6451, 6472 | Yalnız bu bilgisayardaki sayfaya açık (`_local_only`); ngrok'un hata kodu kullanıcıya bilerek gösteriliyor |
| 428, 431, 432, 433, 434, 435 | `main.py` 2902; `tools/sound.py` 48, 49, 97, 98, 99 | Dosya adı `[a-z0-9-]`, en çok 40 karakter (`sound._name`) |
| 429, 430 | `main.py` 3553, 3555 | Ad tam olarak `rakamlar.png` olmak zorunda |
| 436, 438, 439 | `video_studio.py` 63, 111 | Ad `[A-Za-z0-9_-]` dışındaki her şeyden temizleniyor ya da API'de bu kalıpla denetleniyor |
| 437 | `video_studio.py` 94 | Satırın kendisi sınır denetimi: klasör dışını reddediyor. Alanı yalnız kullanıcının formu doldurur |
| 440 | `video_studio.py` 135 | Yalnız dosya adının gövdesi ve uzantısı alınıyor; klasör adı taşınamıyor |
| 441, 442 | `video_studio.py` 145, 146 | Programın kendi çıktısı; yalnız çalışma klasöründeyse listeleniyor |
| 443 | `tools/video_edit.py` 1054 | Çalışan program `shutil.which` ile bulunan ffmpeg; yol dışarıdan gelmiyor. Aynı satırın gerçek sorunu 448'de |
| 446 | `skills/web-design/kit/check.py` 88 | Yalnız "yazı tipi Google'dan geliyor" önerisini yazdırıyor |
| 447 | `skills/security/kit/probe.py` 112 | Tarama aracının kendi deneme adresi; sitenin ona yönlendirip yönlendirmediğine bakıyor |

## B2. v1.8.3 kodundaki ikinci tarama

GitHub düzeltilmiş kodu yeniden taradı. Düzeltilen satırlardan sekizi (345, 396, 403, 410, 414, 445, 451, 453) ile 342–344 kapandı; değişen satırlar yeni numarayla yeniden göründü. Süreler 80 bin karakterde ölçüldü.

| Uyarı | Yer | Karar |
|---|---|---|
| 462 | `agents/ledger.py` 208 | **Haklı, düzeltildi:** 403'ün düzeltmesinden sonra kalan ikinci yavaşlık (kapanmayan yüzlerce "[Open in the user's editor:"). Süre 80 bin karakterde 0,36 sn idi ve dört kat artıyordu; dosya adı artık en çok 1000 karakter, süre metinle doğru orantılı |
| 460, 461, 463, 464 | `agents/checks.py` 123, `image_models.py` 76, `policy.py` 175, `agents/ledger.py` 208 | Yanlış alarm: süre metinle doğru orantılı, en çok 11 ms. 464, 462'nin düzeltmesinden sonraki yeni numarası |
| 406 | `agents/runstate.py` 398 | Düzeltildi ama açık görünüyor: 1 ms |
| 454, 455, 456 | `MediaViewer.jsx` 224 | Yanlış alarm: 342–344'ün yeni numaraları; bağlantı yalnız http(s) alıyor |
| 457, 458 | `agents/external_main.py` 989 | Yanlış alarm: satırın kendisi 1505'in sınır denetimi |
| 459 | `policy.py` 180 | Yanlış alarm: yolun yalnız yazısına bakıyor, diske dokunmuyor |
| 351, 353, 373, 374, 448 | `policy.py`, `mcp_client.py`, `tools/video_edit.py` | Düzeltildi ama açık görünüyor: tarama eklenen denetimi tanımıyor |

## C. Denemeler

- Eski ve yeni sürüm, geçici `AIIQ_DATA` ve boş portlarla yan yana çalıştırıldı. `data/` klasörüne ve 8300 / 8301'e dokunulmadı.
- Mevcut 1.271 testin hepsi yeni kodda geçti. Yeni test yazılmadı.
- Arayüz yeniden derlendi; MCP sayfası, dosyalar ve uygulama içi tarayıcı sayfa hatası olmadan açıldı.
- Ağ paylaşımındaki bir proje ve eklenen klasör bu bilgisayarın kendi paylaşımıyla (`\\localhost\C$`) denendi; önceki gibi açılıyor.
- Gerçek bir MCP servisinde oturum açma denenmedi.

## D. Kullanıcının kararı

- 2026-12-29: "Uyarıları kapat". 100'ü "false positive", yavaşlığı ölçülüp kabul edilen 10'u (303, 397–402, 404, 411, 413) "won't fix" olarak kapatıldı.
