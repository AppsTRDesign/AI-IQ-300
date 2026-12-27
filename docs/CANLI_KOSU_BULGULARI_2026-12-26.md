# Canlı koşu bulguları (26 Aralık 2026 gecesi)

Kod taraması ve onarımdan sonra (bulgular 1298-1334, `BULGULAR_2026-12-24.md` bölüm 18) yapılan gerçek koşular. Test kopyası: port 8365, veri `%TEMP%\aq3`, yalnız NVIDIA ve EVREN anahtarları (iş bitince silinir). Kullanıcının uygulamasına (8300, 8301) dokunulmadı.

Başlangıç: 1.093 test, 0 hata; ruff temiz; arayüz derleniyor.

## Koşu 1: altı sayfalık belge, tek model (1292)

- Proje Tek-Belge6, model Nemotron 3.5 super 120B. İstek: "6 sayfalık bir Word belgesi … sosyal-medya-rehberi.docx; kapak, içindekiler, bölümler, bir tablo ve sonuç".
- Sonuç: 88 sn, 4 tur, 3 `make_doc` çağrısı, 0 başarısız adım. Önce 186 sn / 16 tur idi. ≤ 2 dk hedefi tuttu.
  - 1. çağrı: 3 sayfa / 671 sözcük, araç 810 sözcük daha istedi.
  - 2. çağrı (`add=true`): 4 sayfa / 1.146 sözcük, 470 daha istedi.
  - 3. çağrı (`add=true`): 6 sayfa / 1.509 sözcük, bitti.
  - Ekler doğru yere girdi (yeni bölümler Sonuç'tan önce), görünüm (tema, sayfa) korundu: 1305-1310, 1312 bu koşuda çalıştı.
- 1-2 çağrı hedefi tutmadı: model düşüncesinde "~1800 sözcük" dedi, ilk çağrıda 671 yazdı. Bu modelin yazma payı; araç eksik sözcüğü doğru söyleyip ekleri doğru yerleştirdi. Uygulama hatası değil.
- 1284 (canlı önizleme): Nemotron araç çağrısını tek parça gönderiyor, akış olmadığı için önizleme çıkmaz; durum satırı bunu söylüyor. Akışlı bir sağlayıcıda ayrıca görülmeli.

### L1 [x] Yanıttaki tek harf kayması "oluşturulmadı" uyarısı doğurdu (uygulama hatası)

- Görülen: model yanıtta dosyayı "sosyal-medya-rehderi.docx" diye yazdı. Uygulama, dosya diskte dururken yanıtın başına "⚠️ Tamamlanmadı … oluşturulmadı: sosyal-medya-rehderi.docx" ekledi.
- Kök neden: uyarının kendisi. `missing_deliverables` modelin cevabındaki sözcüklerden dosya adı tahmin ediyor, diskte bulamayınca "oluşturulmadı" diyordu. Dosyanın yazıldığını araç sonucu zaten ölçüyor; tahmin modeli ve kullanıcıyı yanıltıyordu.
- İlk onarım (`checks._near_name`, iki harfe kadar ad kaymasını düzeltme) yetmedi: tahmin eden uyarı başka bir ad kaymasında yine çıkardı. Kalıcı onarım bulgu 1335: uyarı, sözcük listesi, durum satırı ve dil anahtarları kökünden kaldırıldı. `_near_name` yalnız yanıttaki adı diskteki gerçek adla düzeltmek için kaldı.
- Kanıt: koşu 2, 3 ve 4'te yanıtlarda "Tamamlanmadı/oluşturulmadı" yok.

## Kod temizliğinden sonra (bulgular 1335-1338)

Modeli yanıltan notlar ve kod içindeki dil metinleri kaldırıldı (bölüm 19). Sonra: 1.060 test, 0 hata; ruff temiz; bütün modüller içe aktarılıyor. Test kopyası yeni kodla yeniden açıldı (sürüm 1.7.6, sağlık OK).

## Koşu 2: beş sayfalık Word belgesi, tek model

- Proje Tek-Belge6, Nemotron 3.5 super 120B. İstek: "mahalle kafesinin açılışı için 5 sayfalık Word belgesi: kafe-acilis-plani.docx; kapak, içindekiler, bölümler, bütçe tablosu, sonuç".
- Sonuç: 1 dk 46 sn, 5 tur, 4 `make_doc` (0 başarısız), 54 token/sn, 1 dosya (43 KB).
  - 3 sayfa / 638 sözcük → 4 sayfa / 854 → 4 sayfa / 1.049 → 5 sayfa / 1.102 sözcük. Her seferinde araç eksik sözcüğü ölçüp söyledi, model `add=true` ile ekledi.
- Modele giden uygulama notu: yok. Yanıtta "Tamamlanmadı/oluşturulmadı" yok.

## Koşu 3: üç dosyalı web uygulaması, tarayıcıda deneme

- Projesiz sohbet, aynı model. İstek: "yapılacaklar listesi: index.html, style.css, app.js; ekle, tamamla, sil; localStorage; sunucuyu başlatıp tarayıcıda dene".
- Sonuç: 1 dk 56 sn, 10 tur, 10 araç çağrısı, 0 başarısız.
  - 3 `write_file`, `start` (python http.server 8000, port yanıt verdi), `browser_check` (konsol/ağ hatası yok, 3 boyut).
  - `need_tools` ile tarayıcı araçları açıldı. `browser_navigate` ve 2 `browser_batch` ile ekle (Toplam 1), tamamla (Tamamlanan 1), sil (Toplam 0) gerçekten denendi.
  - Görünüm incelemesi bir nokta buldu (soluk gri metin); model `edit_file` ile düzeltti.
  - İş sonunda uygulama başlattığı sunucuyu kapattı.
- Modele giden uygulama notları yalnız ölçülen olgular: sunucu yanıt verdi, konsol temiz, görünüm incelemesindeki tek nokta. Sözcükten çıkan "devam et / söz verdin / başarısız oldun" notu yok.
- Model yapılacaklar listesi açmadı. Liste işaretleme (bulgu 1337'nin `kind`/`check` alanları) bu koşuda sınanmadı.

## Koşu 4: Ofis, ekip işi (takım, mesajlaşma, denetim)

- Ofis sekmesi, lider Nemotron 120B, 6 üye. İstek: "Ilgaz Kayak Evi açılış seti: duyuru.docx, fiyatlar.xlsx, 3 slaytlık tanitim.pptx; hepsi ilgaz-kayak klasöründe".
- Sonuç: 7 dk 14 sn, 4 dosya (duyuru.docx, fiyatlar.xlsx, tanitim.pptx, tasarim.md), 18 konuşma.
  - Lider iki iş dağıttı: araştırma (Ada) ve tasarım (Ece). Dosya planı 4 kişiye 4 dosya verdi.
  - Ece Ada'ya marka rengini sordu, yanıt aldı. Tasarım hazır olunca lider Can ile Deniz'e "Başlayabilirsin" dedi.
  - Her rapor denetlendi. Selin üç dosyayı açıp doğruladı, geri dönüş gerekmedi.
  - Bir üyenin modeli (EVREN) durunca iş otomatik olarak başka modele geçti ve sonuçta yazıldı.
- Araştırma "Ilgaz Kayak Evi" adında bir işletme bulamadı. Ekip bilgi uydurmadı; alanları "onay bekleniyor" diye işaretledi.
- Görülen model kaymaları (uygulama hatası değil, kayda geçti):
  - Lider Can'a "alanları boş bırakmam gerekir, doğru mu?" diye karışık bir soru yazdı; Can'ın yanıtı da karışıktı. İkisi de modelin kendi sözü.
  - Sonuç metninde denetçi "Deniz" diye yazıldı; doğrusu Selin.
  - Claude Code üyesinin raporu yarı İngilizceydi.
- Modele giden uygulama notu: yalnız dosya planı, "X hazırladı: başlayabilirsin" ve ekip kuralları. Yanıltıcı uyarı yok.


## Koşu 5: yapılacaklar listesi, modelin verdiği tür alanlarıyla

- Projesiz sohbet, Nemotron 120B. İstek: "önce yapılacaklar listesini çıkar; kdv.py yaz, test_kdv.py ile pytest testleri yaz ve çalıştır, en son README.md yaz".
- Sonuç: 40 sn, 6 tur, 7 araç çağrısı (3 `todo`, 3 `write_file`, 1 `run`), 0 başarısız. pytest: 5 geçti.
- Model listeyi kendi alanlarıyla açtı: `kind` = build / test / doc / other, her maddede `paths`. Sözcükten tür tahmini yok.
- Uygulama maddeleri ölçülen olguyla doğruladı:
  - kdv.py ve README.md: yazılan dosya (`proof_paths`).
  - test maddesi: çıkış kodu 0 olan pytest komutu (`proof`).
  - Dört madde "verified" oldu. "Devam et" ya da "açık madde" notu gerekmedi.
- Bulgu 1337 bu koşuyla kanıtlandı.

## Koşu 6: telefon boyutunda belge pencereleri (1340)

- Test kopyası, 375 × 812, yeni arayüz derlemesi. Koşu 2 ve 4'ün dosyaları açıldı.
- Önce:
  - Word sayfası sola taşıyordu; başlık "gaz Kayak Evi" diye kesikti.
  - Excel'de 10 ve üstü satır numaraları iki satıra kırılıyordu.
  - PDF iframe'deydi; gerçek telefonda boş kalır.
- Sonra:
  - Word sayfası bütün sığıyor (yakınlaştırma 0,4 civarı).
  - Satır numaraları tek satırda.
  - PDF pdf.js ile sayfa olarak çiziliyor.
  - Masaüstü değişmedi: PDF iframe'de, Word yakınlaştırması 1.
- PowerPoint ve tarayıcı penceresi telefonda zaten düzgündü.

## Kod temizliğinin ikinci adımı (1342, 1343)

- Kodda kalan tr/en arayüz metinleri dil dosyalarına taşındı: şablon kataloğu, küçük resimler, iş akışı şablonları, harita, "Neden:".
- Tam testte dosya parmak izi testi kararsız çıktı; kökü uygulamadaydı (1342) ve onarıldı.
- Son durum: 1.060 test geçti, 0 hata; ruff temiz; bütün modüller içe aktarılıyor; vite build temiz.

## Koşu 7: Düzenleyici/tarayıcı + sohbet yerleşimi (1341) ve şablon çevirisi

Test kopyası 8365, model nvidia/nemotron-3.5-super-vl-120b-a12b, 1440×900 ve 375×812.

1. Geniş ekran: "Klasör ve Dosya Oluşturma" sohbeti açıldı. Üst çubukta başlık ve `+145 −8` sayacı göründü. Değişiklik kartı da aynı toplamı veriyor.
2. `tasarim.md` düzenleyicide, `https://example.com` tarayıcı sekmesinde açıldı. Sol panelde iki sekme, sağda sohbet. Pencere açılmadı (`dialog: null`).
3. Düzenleyici sekmesine geçip tarayıcıya dönüldü: sayfa yeniden yüklenmedi, example.com yerinde.
4. Mesaj kutusunda `tasarim.md` çipi göründü. Gerçek koşu: "Açık dosyadaki 'Marka renkleri' tablosunda kaç renk satırı var? Bir python komutuyla say." Model dosya adını sormadı; `ilgaz-kayak/tasarim.md` yolunu doğrudan komuta yazdı. İki komut, doğru yanıt: 3 satır (Orman yeşili, Gece çamı, Kartopu sarısı). Gönderilen mesajda ek `{kind: "ref", path: "ilgaz-kayak/tasarim.md"}`.
5. Uzun çıktılı eski bir koşu (pytest, 17 satır): "9 satır daha" düğmesi ve son 8 satır göründü. "Düzenleyicide aç" çıktının tamamını `python.log` sekmesinde açtı.
   - Pürüz: sekmedeki "Salt okunur" etiketinin ipucu "çözülemeyen karakterler var" diyordu; bu sekmede dosya yok. Düzeltildi: ipucu yalnız gerçek dosyada.
6. Yanıt yer imine alındı. Yeni sohbette "Son sohbetler" (5) ve "Kaydedilen yanıtlar" göründü; kayda tıklamak sohbeti açtı.
   - Pürüz: önizleme metninde `kdv_li_fiyat` adı `kdvlifiyat` olarak görünüyordu (Markdown temizliği `_` işaretini siliyordu). Düzeltildi.
7. Telefon (375×812): `browse()` eski tam ekran pencereyi açtı, sekme açmadı. Başlık ve sayaç üst çubuğa sığıyor.
8. Şablon kataloğu: `meeting_notes` de/ja/ar/tr dillerinde kendi adını ve bölümlerini verdi.

Sonuç: 1.060 test geçti, 0 hata; ruff temiz; vite build temiz (iki düzeltmeden sonra yeniden derlendi). Test kopyası kapatıldı, anahtar dosyası silindi; 8300 ve 8301'e dokunulmadı.

## Koşu 8: altı sayfalık belge, tek model (1292)

Test kopyası 8365, Nemotron 3.5 Super 120B, proje Tek-Belge6.

1. A1 (eski kod, kitap kulübü): 49 sn, bir `make_doc`. Not: "9 sayfa … 683 kelime; 6 istendi: yaklaşık 340 kelime az". Model her bölümün önüne `\pagebreak` koymuştu (8 kesme), not üzerine bir şey yapmadan bitirdi.
   - Pürüz (1344): not nedeni yanlış söylüyordu.
2. A2 (ilk onarım, yürüyüş kulübü): 245 sn, 6 kez baştan `make_doc`, 9 sayfa ve 1.200 kelimede bitti. Notta kalan "metin N kelime kısa" cümlesi modeli yazmaya itti; kaldırıldı.
3. A3 (bisiklet kulübü): 189 sn. Model python-docx betiği seçti; ilk satır içi betik sözdizimi hatası verdi, sonra `gen_doc.py` yazdı, çıkış 0, belge kaydedildi.
   - Pürüz (1345): sonda iki yanlış not: "Son komut başarısız oldu" ve "⚠️ Tamamlanmadı: dosya ayrıştırılamıyor", ikisi de uygulamanın geçici betiği için.
4. A4 (koşu kulübü, onarımlarla): 92 sn, `write_file` + `run` (çıkış 0) + dizin listesi. Yanlış not yok. Ölçüm: 8 sayfa (tahmin 7,2), 517 kelime.
   - Pürüz (1346): proje geçmişi "1 dosya: gen_kosu_rehberi.py" yazdı, Word dosyasını yazmadı; bir önceki satırda yalnız geçici betik vardı.
5. A5 (yüzme kulübü, 1346 onarımıyla): 60 sn. Geçmiş: "2 dosya: gen_yuzme_rehberi.py, yuzme-kulubu-rehberi.docx". Ölçüm: 4 sayfa, 370 kelime; model `read_document` ile okuyup "doğrulandı" dedi.
   - Pürüz (1347): okuma başlığında sayfa sayısı yoktu ("5 parts").
6. A6 (tenis kulübü, 1347 onarımıyla): 54 sn. Model bu kez kendi betiğiyle denetledi, `read_document` çağırmadı. Ölçüm: 4 sayfa, 363 kelime. Sayfa sayısı modelin elinde (model kaynaklı).
7. Bellek penceresi > Çalışma belleği ve proje geçmişi her koşudan sonra doğru satırı gösterdi.

## Koşu 9: Ofis, küçük belge seti (1293)

İş: "Lale Pastanesi açılışı için lale.svg, bir sayfalık davetiye.docx (çizim içinde) ve 3 slaytlık tanitim.pptx".

1. Müdür (Rıfkı) toplantıda dosya planını duyurdu: Mert 1 dosya, Ece 2 dosya.
2. Mert (Claude Code haiku) çizimi 1 dk'da bitirdi, ekran görüntüsüyle denetledi; müdür anında denetledi ve Ece'ye "başlayabilirsin" gitti.
3. Ece (EVREN deepseek-v4.1-flash) davetiye ve sunumu yaptı; müdür ikisini de denetledi, geri gönderme gerekmedi.
4. Son toplama kimin neyi yaptığını doğru söyledi. Toplam 6 dk 47 sn (tek model 85 sn).
5. Dosyalar ölçüldü: davetiye 1 sayfa ve içinde resim, sunum 3 slayt, SVG geçerli.
   - Pürüz (1348): Ece rapor yazmadığı için kartta İngilizce "Finished; files: …" durdu. Onarıldı (8 dil).

## Koşu 10: Web Factory, tek model (1295)

İş: "Papatya Çiçekçilik", 3 sayfa (ana sayfa, 6 fiyatlı çiçek kartı, boş gönderimde uyarı veren iletişim formu).

1. 503 sn, 135 adım: WSL'de Apache + PHP 8.3 + MySQL 8.0, port 8091.
2. Model kendi hatalarını kendisi düzeltti: 500 hatası (`getenv()` false), boş veritabanı şifresi. "`.env` gizli dosya kopyalanmıyor" dedi; kopya klasöründe `.env` vardı (`rsync -a`), yani bu modelin yanlış tahminiydi, uygulama hatası değil.
3. Form boş ve dolu gönderimle denetlendi; kayıt veritabanında.
4. Uygulamanın sayfa/ekran turu tablette `div.card` taşmasını buldu (826 px / 800 px), model düzeltti.

## Koşu 12: C# konsol uygulaması (826)

27 Aralık, Nemotron 3.5 120B, test kopyası 8365. İstek: `StokCs` klasöründe Stok sınıfı ve Program.cs, dotnet ile derle ve çalıştır.

1. Model üç dosyayı tek yanıtta yazdı, Program.cs'te `stok.Ekre(...)`. Aynı sonuçta: `Program.cs line 7: Stok has no "Ekre"`. Sonraki adımda düzeltti. C# denetimi canlı çalıştı (826).
2. `dotnet build`: CS0234 `System.KeyNotFoundException`. Denetim bunu söylememişti: **1349**.
3. Aynı çıktının başında .NET'in Türkçe karşılama ve telemetri metni: **1350**.
4. `net8.0` hedefi: bizde yalnız .NET 10 çalışma zamanı var, `dotnet run` "install .NET 8" dedi; model `net10.0` yapıp çalıştırdı. Doğru çıktı: toplam 50, 40, 25. Model kaynaklı.
5. Bitiş kartı yine de "⚠️ Tamamlanmadı: başarısız kontrol: dotnet build -c Release" (iki kez): uygulamanın kendi yeniden denemesi 0 ms'de `AttributeError` ile düştü: **1351**.
6. Süre 48 sn, 8 tur, 78,6 token/sn.

## Koşu 13: aynı C# projesine fiyat (1349-1351 sonrası)

Aynı sohbet, istek: `Ekle(string ad, int adet, decimal fiyat)` ve `ToplamDeger`, Program.cs güncellensin.

1. Model iki dosyayı okumadan baştan yazmak istedi; uygulama dosyaların şimdiki hâlini verdi, model yeniden yazdı. Doğru davranış.
2. Uygulama "2 kod dosyası birbirine uyuyor" dedi, `dotnet run` CS0053 ile düştü: **1352**.
3. Model `private` sınıfı `public` yaptı, çıktı doğru (₺507,50 → ₺452,50 → ₺332,50). 56 sn, 87,4 token/sn.
4. Yanlış "başarısız kontrol" satırı yok; .NET karşılama metni yok (ilk kullanım daha önce olmuştu, 1350 bu koşuyla kanıtlanmaz).
5. Değişiklik kartında `obj/Release/net10.0/StokCs.AssemblyInfo.cs` "Kod" altında, "Diğer 9": **1353**.

## Koşu 14: iki projeli .NET çözümü (1352, 1353 sonrası)

Yeni sohbet: `Kutuphane.Core` sınıf kütüphanesi ve `Kutuphane.App` konsol uygulaması, proje başvurusuyla. 55 sn, 94,7 token/sn.

1. Model altı dosyayı tek yanıtta yazdı; denetim "3 kod dosyası birbirine uyuyor" dedi (doğru: derleme 0 hata).
2. Modelin elle yazdığı `.sln` geçersizdi, `dotnet build` hiçbir şey derlemedi ("geri yüklenecek proje bulunamadı"). Model kaynaklı; `dotnet run --project` yine de derledi.
3. `dotnet run` doğru çıktı verdi ama adım "Tool failed": dosya denetimi `obj/…Up2Date` (0 bayt) dosyasını geçersiz saydı: **1354**.
4. Çalışma belleği `bin/` ve `obj/` dosyalarını "48 yeni dosya" diye modele gönderdi: **1355**.
5. Değişiklik kartı 6 kaynak dosya, `obj`/`bin` yok: **1353 kanıtlandı**.
6. Program beş kitaptan yalnız birini yazdırdı, yanıt "beş kitap ekleyip yazdırır" dedi. Model kaynaklı (çıktıyı okumadan özetledi).

## Koşu 15: aynı çözümde değişiklik (1354, 1355 sonrası)

İstek: beş kitabın hepsi yazdırılsın, `YilAraligi(int bas, int son)` eklensin.

1. Model iki dosyayı `edit_file` ile düzenledi, `dotnet build && dotnet run` tek komutta çalıştı.
2. Adım başarılı; `obj/…Up2Date` notu yok: **1354 kanıtlandı**. Çalışma belleğinde `bin`/`obj` yok: **1355 kanıtlandı**.
3. Çıktı doğru: beş kitap, 1900-1950 arası iki kitap.
4. Modelin elle yazdığı `.sln` hâlâ boş ("geri yüklenecek proje bulunamadı" uyarısı); `--project` ile çalıştığı için model düzeltmedi. Model kaynaklı.

## Koşu 25: ekip, su takip sayfası (27 Aralık, yeni kod: more_tools, beceri adları)

1. Önce Çoklu ajan kipi kapalıyken "bir ekip kur" dendi: Nemotron ekip aracını açmadı, işi kendisi yapıp "yazım üyesi, test üyesi" diye anlattı (84 sn, sayfa çalışıyor). Ekip aracı sunuluyordu (abonelik ajanları açık); bu modelin seçimi.
2. Çoklu ajan kipi (qwen4-35b NVIDIA + deepseek-v4.1-flash EVREN): lider üç parçaya böldü (Kaan index.html, Derya style.css, Umut script.js) ve id sözleşmesini herkese yolladı; üyeler birbirine kancalarını mesajla bildirdi.
3. NVIDIA qwen iki üyede zaman aşımına uğradı; uygulama üyeyi deepseek'e geçirdi, iş kaybolmadı. deepseek sağlayıcıda ~19 token/sn yazdı: CSS üyesi tek dosya için 5 dk. Ekip 7,1 dk, bütün görev 10 dk (tek model 84 sn). Yavaşlık sağlayıcının.
4. Lider dosyaların uyumunu okudu, geçici klasörde Playwright betiğiyle 13 denetim yaptı, bir kusur buldu (%100'de çubuk yeşile dönmüyordu), düzeltti, hepsi geçti. Liderin 7 komutunun 5'i kendi betik denemeleriydi (`playwright.__version__` yok, `| tail`); uygulama hatası değil.
5. Kullanıcı ayrı bir testçi üye istemişti; lider testçi atamadı, denemeyi kendisi yaptı (modelin seçimi).

## Koşu 24: tek model, Lavanta Kahve tek sayfalık site (27 Aralık)

1. Temiz proje (Site-Kafe), Nemotron 3.5 120B. 9 tur, 104 sn: `index.html` yazıldı, iki `web_screenshot` (masaüstü, telefon), üç düzeltme, teslim denetimi "1 sayfa açıldı · hata yok · 4 görüntü · görünüm iyi".
2. Model kendi ekran görüntüsünde bir Korece sözcüğü ve bozuk bir özniteliği gördü ve düzeltti. Görsel denetim modelin elinde çalışıyor.
3. Bir `edit_file` çağrısında eski ve yeni metin aynıydı; araç bunu açıkça söyledi, model sonraki adımda doğrusunu yaptı. Uygulama hatası yok.
4. web-design becerisi açılmadı, kit araçları kullanılmadı (modelin seçimi). Becerinin kendisi 1378'de baştan yazılacak.

## Koşu 23: tek model, Papatya davetiyesi, Word ve PDF (27 Aralık)

Test kopyası (8365), yeni kod (kitler, `look_over`, denetleyiciler kaldırılmış), Nemotron 3.5 Super 120B.

1. Modelin araç listesinde `make_doc` yoktu. Belge araçları "docs" grubunda; grup ya modelin `doc` türünde yapılacak iş yazmasıyla ya da `need_tools` ile açılıyor. Kısa istekte model ikisini de yapmadı.
2. Model LibreOffice aradı (yok), sonra python-docx + reportlab ile kendi üretici betiğini yazmaya başladı (`gen_papatya_acilis_davetiyesi.py`). Docs becerisinin kiti ve tasarımları hiç görülmedi. 57. saniyede durduruldu.
3. Aynı hata 22 Aralık'ta yerel modelde görülmüş, yalnız yerel modeller için onarılmıştı (`LOCAL_CORE_TOOLS`). Onarım (1380): `make_doc` bütün modellerin çekirdek araçlarında.
4. Koşu 23b (`make_doc` çekirdekte): model yine python-docx + reportlab betiği yazdı, 42 adım boyunca kendi betiğinin hatalarıyla uğraştı. Sebep istemdeki yetenek haritası: `make_doc`'u "need_tools ile açılacak" araçlar arasında gösteriyordu (1384). Harita onarıldı.
5. Koşu 23c: aynı projede (Tek-Belge6) önceki koşuların gen_*.py betikleri ve "belge betikle yapıldı" geçmişi modeli yine betiğe yöneltti; bu projenin kendi geçmişi, uygulama hatası değil. Temiz projede (Davetiye-Temiz) model HTML kaynak yazıp `make_doc` `plain=true` ile Word ve PDF'i üretti: 4 adım, ~70 sn (koşu 22'de 24 dk).
6. Çıktıda modelin kendi çizdiği papatyalar zayıf, iki dosya da ikinci sayfaya taşıyor; model sayfaya bakmadan bitirdi. Bu modelin seçimi. Docs becerisinin hazır tasarımları açılmadı: becerinin tek satırlık açıklaması tasarımları anmıyordu. Açıklama 9 dilde güncellendi (davetiye, sertifika, afiş, menü, mektup tasarımları, grafikler, var olan Word/Excel'i yerinde değiştirme).
7. Koşu 23d (yeni kod, temiz proje Davetiye-Temiz2): HTML kaynak + iki `make_doc`, 6 adım, 33 sn; PDF tek sayfa, Word ve PDF aynı içerik. Beceri açılmadı (modelin seçimi). 1380 ve 1384 bu koşuyla kanıtlandı.

## Koşu 22: Ofis ekibi, Papatya Çiçekçilik davetiyesi (24 dakika)

1. Mert (Claude Code haiku) logo ve sunumu 1 dk 40 sn'de bitirdi; üyeler aynı anda çalıştı, kimse sırayla beklemedi.
2. Ece (deepseek-flash) davetiyeyi 01:56'da 1 sayfa olarak üretti. Uygulamanın Word çeviricisi iç içe tabloyu 2×6 ızgaraya çevirdi (1369), `inspect_media` "0.5 sayfa" dedi (1370). Ece 36 adım boyunca HTML'i yeniden yazdı, sonunda kendi python-docx betiğini yazdı; adımlar arası 37-234 sn model düşünme süresi.
3. Deniz (nemotron) SVG'ye `inspect_media` ile bakamadı (1371), Ece'ye geri verdi ve Ece'nin değişikliğini bekledi.
4. Lider Mert'e değişiklik gerektirmeyen bir iş geri verdi ("yer tutucular kalsın"); bu modelin kararı.
5. Asıl sebep uygulamanın çeviricisiydi; onarıldıktan sonra Ece'nin kaynağı tek seferde doğru çıkıyor. Ekip koşusu yeniden yapılacak.

## Koşu 17-21: [k] kanıt koşuları (.NET, belge, web)

Test kopyası (8365), Nemotron 3.5 Super 120B.

1. Koşu 17, iki projeli .NET çözümü (Notlar.Core + Notlar.App): model 6 dosya yazdı; C# denetimi `System.KeyNotFoundException` için derleme hatası söyledi; model düzeltti; `dotnet build` 0 hata, `dotnet run` dört öğrencinin ortalamalarını yazdı. Yanıt "Tamamlanmadı" satırı olmadan bitti: **1351, 1352** kanıtlandı. Karşılama metni yoktu ama .NET bu bilgisayarda önceden kullanıldı; **1350** ilk kullanımda bakılacak.
2. Koşu 18, Word davetiyesi ve 5 slaytlık sunum: renkler Word'de kaldı (**1253**), `read_document` iki dosyanın metnini parça parça verdi (**1347**).
   - Çerçeveli kutudaki başlığın 42 px pembe kalın ortalı görünümü Word'de düz yazıya döndü: **1362**. Onarımdan sonra aynı kaynakla yeniden üretildi, görünüm yerinde.
   - Model ilk sunumu `#` ve `##` ile 10 slayt yaptı, sonra kendisi 5'e indirdi. Fiyat tablosunu ayraç satırı (`|---|`) olmadan yazdı, slaytta düz çizgili metin kaldı: model yazımı, uygulama hatası değil.
3. Koşu 19, ikinci davetiye ("Papatya Çiçekçilik", sonradan bölüm ekleme ve resim olarak bakma): model `make_doc` yerine kendi python-docx betiğini yazdı ve davetiye yerine elle yaptığı bir HTML önizlemesine baktı. `make_doc`, `read_document` ve `inspect_media` sunuluyordu; seçim modelin. `add=true` maddeleri (1305-1313) bu koşuyla kanıtlanamadı.
4. Koşu 20, FastAPI mahalle kütüphanesi (kur, başlat, üç sayfaya bak, bitince durdur): paket kurulumu ön planda bitti (**1302**). Model sunucuyu durdurduktan sonra uygulamanın son denetimi `templates/` klasörünü düz dosya olarak açtı ve "şablon etiketleri sayfada yazıyor, Türkçe harfler bozuk, stil yok" dedi: **1363**. Aynı not üç kez gitti: **1364**. Model doğru olarak "zaten doğru" dedi.
5. Koşu 21, Flask semt pazarı (aynı kalıp, onarımdan sonra): son denetim notu gelmedi (**1363** kanıtlandı). Model `/urun/1` 404'ünü eski sunucu sandı ve on beş tur sürecini kovaladı; asıl sebep kendi verisiydi (ürün kimlikleri 71-80). Bu arada `taskkill /PID` komutunu `/T` olmadan çalıştırdı; Werkzeug'un soketi devrettiği çocuk süreç öksüz kaldı ve 5000'i tuttu. Uygulama dışında aynı başlatma biçimiyle (PowerShell, yeni süreç grubu) denendi: uygulamanın `stop` komutu bütün ağacı kapatıyor, port boşalıyor. Uygulama hatası değil.

## Koşu 16: MCP ekleme, silme, ElevenLabs ve kayıt defteri (1356-1361)

Test kopyası (8365), gerçek anahtar kullanılmadı: ElevenLabs'a geçersiz bir deneme anahtarı verildi; sunucunun başlaması için yeter.

1. Galeriden ElevenLabs: önce "pywin32 ... os error 32" ile hiç başlamadı. Aynı komut uygulama dışında da düştü; boş bir `uv` önbelleğiyle kuruldu: **1356**. Onarımdan sonra 27 araçla çalıştı.
2. Sil: liste boş, ama ayar dosyasında `"elevenlabs": null` kaldı: **1357**. Onarımdan sonra ekle ve sil, sonra yeniden ekle ve sil: dosyada iz yok.
3. Uzak ElevenLabs adresi: sunucu yalnız CIMD kabul ediyor, uygulama anahtar istiyordu: **1360**. Onarımdan sonra oturum açma adresi belge kimliğiyle üretildi; Notion için kendi kaydıyla. Gerçek oturum açma, belge yayımlanınca.
4. Yeni ekleme penceresi (**1359**):
   - ElevenLabs adresi: ad "elevenlabs" oldu, "OAuth ile oturum açma algılandı (api.us.elevenlabs.io)", CIMD algılandı, DCR kapalı.
   - DeepWiki: "Oturum açma gerekmiyor · DeepWiki 4.0.2"; `x-api-key` biçimiyle eklendi, anahtar o başlıkla saklandı, 3 araç.
   - Var olmayan alan adı: "Ulaşılamadı", uyarı ve "Yine de ekle".
   - `uvx elevenlabs-mcp --flag "a b"` yapıştırıldı: komut ve argümanlar ayrıldı. `mcpServers` JSON'u yapıştırıldı: ad, komut, argümanlar ve ortam dolduruldu.
   - Ad "deepwiki" yazılınca "Var olanı düzenle" o sunucunun penceresini açtı (**1358**); kayıtlı `x-api-key` biçimi seçili geldi.
5. Kayıt defteri, "postgres" (**1361**): 40 sonuç. İlk sürümde ilgisiz `agent-install` (5,6 milyon/hafta) üçüncü sıradaydı; npm süzgecinden sonra çıktı. "En çok yıldız" GitHub depolarını üste aldı, "Resmi kayıt" süzgeci 4 satır bıraktı.

## Koşu 11: MCP istemcisi (1295)

Betik: `initialize` (sürüm 1.7.6), `tools/list` (30 araç), `list_models`, `show_progress`, `ask_models`.

1. `ask_models` canlı kart açılmadan önce "önce show_progress" dedi; kart açılınca çalıştı.
2. İki parça aynı anda: Nemotron "56" (1,6 sn), EVREN "Ankara" (10,5 sn).

Sonuç: 1.060 test geçti, 0 hata; ruff temiz. Test kopyası kapatıldı, anahtar dosyası silindi; 8300 ve 8301'e dokunulmadı.

## Koşu 26: video programları ve canlı sesli konuşma (27 Aralık gece)

1. Video programları (1377), geçici veri klasöründe: `python -m app.skillpacks install hyperframes` HyperFrames 0.10.75'i `data/video/hyperframes` altına kurdu, `remove` kaldırdı. Remotion 4.0.551 de kuruldu; ilk denemede zod 3 sürümü Remotion'un istediğiyle uyuşmadı, `^4` yapıldı.
2. `hf.py new` iskeleti yapımcının AGENTS.md/CLAUDE.md notlarıyla geliyordu (bizde olmayan becerilere yönlendiriyor): `new` artık bunları siliyor. new → check (geçti) → snapshot (2 kare + tabaka) → render: 4 sn MP4, 13,7 sn.
3. `rm.py` new → list (Main 1920x1080 180 kare) → still (kare 40, göz ile bakıldı: başlık ve alt satır yerinde) → render props ile: 6 sn MP4.
4. `om.py` ilk sürümü boru hattı açıklamasını ">" diye okuyordu (YAML katlanmış metin): YAML okuyucuyla yeniden yazıldı; 13 boru hattı, aşamalar onay noktaları ve yönetmen dosyalarıyla, kendi Python'u 3.12.10.
5. Deneme kurulumu rehberi bir kez gerçek `skills/` klasörüne geçici yolla yazdı (deneme bayrağıyla); silindi. Bayraksız çalışmada rehber yalnız uygulamanın kendi verisiyle yazılıyor.
6. Canlı sesli konuşma (1379), test kopyası 8365, Nemotron 3.5 Super: kulaklık düğmesi → "Dinliyorum…"; söylenen cümle sustuktan sonra kendiliğinden gönderildi (`voice: true`); cevap 4 sn'de, konuşur gibi tek cümle ("Merhaba. Evet, Ankara Türkiye'nin başkenti."); cevap sesli okundu (/api/tts), okurken dinleme durdu, bitince yeniden başladı. İkinci turda okurken çipe dokunmak okumayı kesti ve dinleme sürdü. Tarayıcı tanıması olmayan yol: sahte mikrofonla 1,5 sn ses → kayıt → /api/stt 200 → boş metin gönderilmedi, dinlemeye dönüldü. Kapatma düğmesi her şeyi durdurdu. Bu koşuda mikrofon sahteydi; gerçek sesle deneme kullanıcıda.

## Koşu 27: ekip, iki istek (B), Makas kuaför sitesi (27 Aralık sabahı)

Test kopyası (8365), Çoklu ajan kipi; lider Nemotron 3.5 Super, havuzda Qwen4 35B (NVIDIA) ve DeepSeek V4.1 Flash (EVREN). İstek A'daki 10 sayfalık PHP + SQLite sitesiyle aynı.

1. İlk istek: 1 sa 25 dk, liderde 48 adım, 2 hatalı adım; beş üye (Kaan, Derya, Umut, Melis, Zeynep) 90-118 adım. Qwen ilk dakikalarda NVIDIA'da üst üste zaman aşımına düştü; uygulama dört parçayı hemen DeepSeek'e geçirdi, beşincisini (Zeynep) bir denemeden sonra. Kimse adım sınırına takılmadı.
2. 80 ekip mesajı. Sorular anında yanıtlandı (23 anında yanıt; soru ile ilk yanıt arası ortanca 11,5 sn). 60 sn'yi geçen 12 aralığın hepsi geri verilen ya da yeni verilen işti: üye işi yapıp raporla döndü.
3. Geri verilen işler doğru kişiye gitti: lider → Umut (giriş sayfası), lider → Zeynep (tasarım), Melis → Umut (yönetici girişi), Derya → Kaan (çıktı tamponu). Üyeler "headers already sent" hatasını birlikte buldu ve onardı. Bitmiş üye (Kaan) kendisine gelen değişikliği yaptı (800).
4. Teslimde deneme dosyası yok (28 dosya; Derya kendi deneme kopyasını TEMP'ten sildi). Son yanıtta "Tamamlanmadı" kutusu ya da eski ara not yok.
5. Pürüz (1386): Qwen'in yeniden denemesi başarılı olunca kartta "timeout, retry 1 in 1 s" yazısı kaldı; çalışan üye takılmış görünüyordu. Onarıldı: sağlayıcı yeniden yanıt verince not silinir.
6. Pürüz (1387): model değişen üyenin kartında iş bitene dek "failed (timeout); switching" kaldı. Onarıldı: yeni model ilk yanıtını verince "…; went on with <model>" olur.
7. Pürüz (1388): Umut kendi `pages/register.php` dosyasını yazdı. Aynı saniyede Kaan'ın klasör listeleme komutu bitti ve uygulama yeni dosyayı komutun sahibine, Kaan'a yazdı. Umut'un sonraki beş yazımı "Kaan'ın dosyası" diye reddedildi, düzeltmeleri Kaan'a mesaj olarak gitti. Onarıldı: dosya aracı yazarken yolu işaretler, o anda biten başka bir komut onu sahiplenmez. Benzetimde eski kod dosyayı Kaan'a verdi, yeni kod vermedi.
8. İkinci istek (randevu iptali): 3 dk 5 sn, 15 adım, 0 hata. Lider dosyaları okudu, iptalin üye tarafında zaten olduğunu gördü, yalnız özet sayısını yönetim panelinin sahibine (Melis) verdi. Sonra uçtan uca denedi: yeni üye, alınan saatin dolması, iptal, boşalan saatin yeniden alınması, başkasının randevusunu iptal edememe, özette iptal sayısı. Hepsi geçti.
9. Site elle denendi (kopyada `php -S`): 8 sayfa 200, `/admin` girişsiz 302. Yönetici `yonetici@makas.local` ile giriyor; istekteki "kullanıcı: yonetici" adıyla giriş "geçerli bir e-posta yazın" diyor. Bu modelin tasarımı, uygulama hatası değil.
10. Model kaynaklı küçük kusurlar: Melis'in raporu İngilizce bir ara cümleyle başladı; ikinci yanıtta lider Kaan'ı "qwen" diye andı. Lidere giden geçmişte Kaan'ın modeli doğru (DeepSeek) yazıyordu.
11. A ile kıyas: tek model aynı siteyi dört mesajda 975 sn'de, 0 hatalı adımla bitirmişti. Ekip ilk istekte 5 kat yavaş ve çok daha fazla token harcadı (yalnız üyeler ~6,6 M). Ekip bu işte kaybetti. Nedenler: Qwen zaman aşımları (~10 dk), parçalar arası 80 mesaj ve ortak dosya sözleşmesinin sonradan uzlaşılması, üyelerin kendi uzun deneme döngüleri. Çalışma biçiminin nasıl değişeceği kullanıcıya soruldu (J).

## Koşu 28: kısa ekip işi, yeni kodla (1386-1388 sonrası)

Test kopyası yeni kodla yeniden açıldı. Çoklu ajan (Qwen4 + DeepSeek), istek: notes.html ve notes.js, iki parça iki kişiye.

1. 3 dk 51 sn, liderde 24 adım, 1 hatalı adım. Lider dosya planını alanlarıyla verdi (Kaan: notes.html, Derya: notes.js) ve DOM sözleşmesini yazdı; iki üye 2'şer adımda bitirdi, birbirine sınıf adlarını bildirdi.
2. Dosya sahiplikleri doğru, kimse reddedilmedi; `Shared.writing` işareti bir şeyi bozmadı.
3. Hatalı adım: liderin deneme betiği Node'un `playwright` modülünü istedi, bu bilgisayarda yok (modelin seçimi; uygulamanın tarayıcı araçları sunuluyordu). Betik teslimde kalmadı.
4. Bu koşuda Qwen zaman aşımına düşmedi: 1386 ve 1387'nin kart notları canlı görülemedi.

## Koşu 29: arayüzün `[k]` maddeleri, tarayıcıda (27 Aralık sabahı)

Test kopyası (8365), yeni derleme. Her madde elle ya da sayfanın içinden ölçülerek denendi.

1. 1130, 1331: 412 px telefon genişliğinde yazma kutusunun ana düğmeleri (Ekle, Sesli konuşma, Sesle yaz, Gönder) 40×40 px; küçük çipler (erişim, model, çaba, düşünme, bağlam) 26-32 px, 24 px'lik en küçük dokunma sınırının üstünde.
2. 1126: Çoklu ajan kipi açılan sohbette kaldı; başka sohbete ve yeni sohbete geçince yoktu, sohbete dönünce geri geldi.
3. 1327: yeni sohbette Çoklu ajan seçilip mesaj gönderildi; sonraki "Yeni sohbet"te kip yoktu.
4. 1125: mesaj gönderildikten 3 sn sonra yeni sohbete geçildi; mesaj yeni sohbette görünmedi, kendi sohbetinde yanıtıyla duruyordu.
5. 1127, 1334: çalışan görevin adım listesi açıldı; görev bitince bitmiş mesajda liste açık kaldı.
6. 1123: süreç panelinde komut yazılıp Enter'a iki kez hızlıca basıldı: tek süreç başladı. 1330: "Yeniden çalıştır"a çift tıklandı: bir kez yeniden başladı (2 → 3 süreç).
7. 1128: 16 sn süren bir komut çalışırken sayfa yenilendi; panel açılınca çıktı akmaya devam ediyordu. 1332: yenilemeden sonra tek satırlık bitmiş sürecin çıktısı yerindeydi.
8. 1131: sahte konuşma tanıyıcısıyla mikrofona bir kez basınca dinleme başladı, ikinci basışta durdu (start 1, stop 1).
9. 1132: "Ankara başkenti" açıkken başka bir (boş, deneme) proje sağ tık menüsünden kaldırıldı; açık sohbet kapanmadı.
10. 1122: düşünce metnindeki bağlantı üreten işlev (`ThinkText.jsx` `esc` + bağlantı kalıbı) üç kötü niyetli bağlantıyla çalıştırıldı (`"onmouseover=`, `"><img onerror>`, ad içinde etiket): hiçbiri özniteliği kırmadı, etiket yazı olarak kaldı.

## Koşu 30: araçların yanıtları (16.4), gerçek araçlarla (27 Aralık sabahı)

Model yok: uygulamanın kendi araçları (`run`, `start`, `stop`, `write_file`, `read_file`, `list_dir`, `search_code`, `delete_file`, `fetch_url`, `mcp`) geçici bir projede ve yerel bir sunucuya karşı doğrudan çağrıldı; `AIIQ_DATA` geçici klasördeydi.

1. 1135: `pip install fastapi uvicorn`, `npm i -D vite`, `npx vite build` sunucu sayılmadı; `uvicorn main:app`, `npx vite` sayıldı.
2. 1136: ortamı açan komut (`.venv\Scripts\activate; pip install flask`), projenin kendi pip'i ve Dockerfile'a yazılan `RUN pip install` satırı değişmedi; çıplak `pip` uygulamanın ortamına gitti.
3. 1137: 500 dönen yerel sayfanın hata metni (Traceback, `NameError`) yanıtta. 1138: sayfa değişince yeniden okuma yeni sürümü verdi.
4. 1139: `mariadb`, `nginx` geçen zararsız komut çalıştı. 1160: `run`'a fazladan `description` alanı reddedilmedi.
5. 1140: 400 dosyalı klasörde liste "100 more entries are not shown, in: big/" dedi; kökteki `package.json` listedeydi.
6. 1141: aramada `base64 sha256 oauth2` kaldı. 1143: tırnak içindeki `/tmp/x.log` ve `/dev/null` değişmedi. 1148: `DATABASE_URL=...:5432` ve `DB_PORT=5432` sunucu portu sayılmadı.
7. 1142: `EOF` satırı ve `.md` kod çerçevesi yazılan dosyada duruyor. 1155: tek satırlık dosyadaki `\n` gerçek satıra çevrilmedi.
8. 1144: görevin geçici klasöründe silme çalıştı. 1145: projedeki `client_secrets.json` yazıldı ve okundu.
9. 1146: 3000 satırlık çıktı "2,600 lines before these are not shown; everything: <log>" dedi. 1147: yanlış kimlikle `stop` çalışan sunucuyu öldürmedi, çalışanları saydı.
10. 1150: klasördeki `gradlew.bat` hem PowerShell hem cmd ile çalıştı. 1151: başarılı GitHub yanıtında 404 geçince not eklenmedi; başarısız 404'te eklendi.
11. 1154: `.github/workflows/ci.yml` içindeki sözcük bulundu. 1157: `package.json`'da socket.io varken `fs`, `node:path`, `socket.io/client-dist/...` için "eksik" denmedi.
12. **1389 (yeni, onarıldı):** `is_blocked`, 200 dönen kısa ve sağlam bir sayfayı yalnız görünen metninde "captcha" geçtiği için hâlâ engellendi sayıyordu. Yerel adreste bu görünmüyordu, dış sitede tarayıcıyla yeniden açma ve "engellendi" sonucu getiriyordu (1152 ve 1300 yalnız giriş formu için onarılmıştı). Artık tek başına "captcha" ya da "access denied" sözcüğü 200 dönen sayfada kanıt sayılmıyor. Altı örnekle denendi: makale ve reCAPTCHA'lı giriş sayfası engel sayılmadı; Cloudflare "Just a moment", Google "unusual traffic", 403 "Access Denied" ve "Are you a robot" engel sayıldı.
13. **1390 (yeni, onarıldı):** türünü bilmeyen sunucunun `application/octet-stream` diye verdiği YAML dosyası "Binary content" deniyordu (1153'ün kalanı). NUL içermeyen geçerli UTF-8 artık metin olarak okunuyor. Yeniden denendi: YAML, JS ve boş dosya okundu.
14. **1391 (yeni, onarıldı):** `mcp tool=list` 120 araçtan sonrasını sessizce atıyordu; Gmail ileti metni 12.000 karakterde işaretsiz kesiliyordu (1158 ile aynı tür). İkisi de artık kalanı söylüyor. 130 araçlı sahte sunucuyla denendi ("10 more tools, by name only: t120 … t129"); 18.000 karakterlik iletiyle de denendi ("5,999 more characters … not shown").

Denenemeyen: 1149 (emülatör), 1156 (JDK kurulumu), 1159 (Android SDK listesi): bu bilgisayarda o kurulumlar gerekiyor.

## Koşu 31: yanlış alarm veren denetimler (16.6) ve araçlar (18.1), gerçek tarayıcı ve gerçek git ile

Denetimlerin kendi betikleri (`pagewalk.SEARCH_JS`, `STYLE_JS`, `_menu`, `_again`), `git_check`, `error_playbook` ve doğrulama motoru (`verification.engine.apply`) doğrudan çalıştırıldı: Playwright Chromium'da gerçek sayfalar, geçici klasörde gerçek git deposu. Her maddeye bir de denetimin hâlâ çalıştığını gösteren karşı örnek kondu.

1. 1170: `git checkout -b dev && git checkout -b feature && git checkout main` geçti (yanlış dal denmedi). 1171: başka klasörde (`cd` ve `git -C`) yapılan commit "commit yok" sayılmadı. Karşı örnek: bu klasörde boş commit `GIT_NO_NEW_COMMIT` verdi.
2. **1172 (onarıldı, yeni 1392):** `SEARCH_JS` kutuya değeri yazıp `input`/`keyup`/`change` olayı çıkarmıyordu: yazdıkça süzen, çalışan bir arama kutusu "hiçbir şey yapmıyor" deniyordu (tarayıcıda yeniden üretildi). Artık yazmanın olaylarını çıkarıyor. Sonra: süzen kutu ölü sayılmadı; hiçbir yere bağlı olmayan kutu sayıldı.
3. 1173: ziyaret kaydı tabloları (`visits`, `ziyaret_kayitlari`) sayfa açtıkça büyüyünce not yok; `products` büyüyünce "sample data is added with every request" var.
4. 1174: ortalanmış yazılı, iç boşluğu 0 olan düğme "kenara değiyor" sayılmadı; yazısı kenara değen düğme sayıldı. 1175: biçimli 24 px düğme "tarayıcının çıplak düğmesi" sayılmadı; tarayıcının kendi düğmesi sayıldı.
5. 1176: istekten giriş adı çıkaran kod artık yok (`ctx.goal` hiçbir denetimde kullanılmıyor; hesaplar yalnız uygulamanın kendisinin girdiği formlardan, `pagewalk.door`): konusu kalmadı.
6. 1177: yerel sayfada yanlış tıklama adımda başarısız kaldı, ama işin açık denetimlerine (`open_checks`) girmedi.
7. 1178: "Microsoft Corp." geçen hata çıktısı hiçbir öğüt almadı (yıkıcı "klasörü sil" yalnız `tsgo` hatasına bağlı). 1179: SSH `Permission denied (publickey)` hatası "SSH anahtarı ya da adres yanlış, klasör izni değil" dedi.
8. 1180: biçimli parçalara JavaScript için konmuş altı sınıf adı not almadı; kuralı olmayan sekiz parça "no style rule knows …" aldı. 1181: telefonda aşağı açılan menü "açılmıyor" sayılmadı; tıklanınca bir şey yapmayan düğme sayıldı.
9. 1298: olmayan yol için tek ve tutarlı yanıt ("does not exist; this is src/lib/util.js, the only file of that name"); istenen klasörün altındaki tek dosya da bulundu; hiçbir yerde yoksa yalnız "write it first". 1299: tırnak içindeki, `wsl bash -c "…"` ve `ssh` içindeki `/dev/null` değişmedi.
10. 1301: `stop id="1"`, 127.0.0.1'e bağlı sunucuyu durdurmadı. **Yeni 1393 (onarıldı):** aynı yanıttaki "Running in this chat" listesi sunucuyu geçici betiğin adıyla (`…tmpcxmic8y4.ps1`) gösteriyordu: model hangisinin hangisi olduğunu bilemiyordu. Artık verilen komutu ve portu gösteriyor: `5e7d5832a23c (python -m http.server 51827 --bind 127.0.0.1, port 51827)`.
11. 1303: `DB_PORT=5432 npm run dev` sunucu portu çıkarmadı. 1304: `run` ile alt klasöre açılan dosya ve `write_file` ile derindeki dosya sonraki `list_dir`'de göründü.

## Koşu 32: belge aracı ve komutlar (16.7, 18.2), gerçek `make_doc` ve `run` ile

`make_doc` geçici projede çağrıldı; çıkan Word, PDF ve PowerPoint dosyaları python-docx, PyMuPDF ve python-pptx ile açılıp ölçüldü. Görevin isteği "Tek sayfa Word davetiyesi yap" olarak verildi.

1. **1394 (yeni, onarıldı):** 9 kelimelik, kendi tasarımı olan (`plain=true`) davetiye "only 9 words, not a document" diye reddediliyordu: kısa bir afiş, tabela ya da davetiye de gerçek belgedir, model boş yere metin şişirmeye itiliyordu. 12 kelimelik alt sınır artık yalnız uygulamanın biçimlediği belgelere uygulanıyor. Sonra: davetiye yapıldı.
2. 1252: davetiyenin Word ve PDF'ine tarih basılmadı; slaytların altında dosya adı yok. 1269: istekteki "tek sayfa" sözünden kelime kuralı çıkmadı ("1 page, 9 words").
3. 1259: `text-align:center` ve `align="center"` paragrafları Word'de ortalı (üçü de CENTER).
4. 1263: `> **Not:** kısa uyarı` tek paragraf, "Not:" kalın. 1275: `D:\Claude\AI IQ 300\.venv\Scripts\python.exe` ve `D:\Veri\rapor.txt` Word'de ve PDF'te ters bölüleriyle duruyor.
5. 1279, 1288: `pages=3` ile 121 kelimelik belgenin sonucu "121 words; 3 pages were asked, it has 1; to lengthen it send only the new text with add=true". Tahmini kelime farkı bilerek yok (1308). 1314: aracın açıklaması "pages=N, write the full length in this one call, about N x 300 words" diyor; sonuç da açıklamayla tutarlı ("generated" ve daha metin istemiyorsa hazır).
6. 1287, 1311: `<div align="center">` içindeki `![](logo.png)`, Türkçe adlı `görsel.png` ve `ciz.svg` Word'de üç gerçek resim oldu, `![](` yazı olarak kalmadı; slaytta da resim. 1260: sonuç "ciz.svg is in it, as a sharp PNG picture" diyor.
7. 1289: `add=true` ek metni belgeye koydu. 1306: kullanıcının kaynak dosyası (`uzun.md`) eklemeyle değişmedi; ikinci ek ilkini yinelemedi. 1307: kaynak değiştirilip `source=` ile yeniden yapıldıktan sonra gelen `add=true` yeni kaynağı korudu, eski metne dönmedi.
8. 1261: PowerShell `python -c @'…'@` içindeki çift tırnaklı kod çalıştı. 1262: bash'te `python - <<'EOF'` ve `python3 -c` çalıştı.
9. 1276: `read_file` yalnız kökteki ya da adı tek olan dosyayı veriyor (Koşu 31'deki 1298 denemesiyle aynı yol).

Denenmeyen: 1312 (uygulama yeniden açılınca şablon), 1313 (yarıda kesilen `add=true` parçası), 1254 (yalnız `##` ile yazılan sunumun kapağı).

## Koşu 33: becerilerin modele giden metni ve kitleri (16.2)

Bu maddeler becerilerin modele söylediği sözlerle ilgili; kanıt, bugün modele giden dosyanın kendisi ve anılan kitin çalışması.

1. 1108: `localhost-project` tarayıcıyla gezmeyi yalnız "var olan bir proje ya da kullanıcı test isterse" bölümünde istiyor (bölüm 7); yeni yapımda sayfaları uygulama açıyor, çelişki yok. 1120: eski sürüm (.NET 8, Python 3.12) dayatması yok.
2. 1109, 1113, 1114: `mobile-app-test` web hedefinde hızlı denetimden sonra emülatöre App Factory'nin cihaz aşamasında ya da istenince geçiyor (zorunlu cihaz testi atlanmıyor); sabit Gradle/Kotlin sürümü yok.
3. 1110: `compare` sayfa açtırıp fotoğraflatmıyor (araç listesinde yalnız `browser_navigate`, iş adımlarında fotoğraf yok).
4. 1112: `coder` "kesin hatalar için `check_all.py`, testler için `run_tests.py`" diyor; "denetlenmeyeni yaz" sözü yok.
5. 1116: `remote-server`'da `run` için `env=` alanı yok. 1119: `host-commands` modele gitmeyen bir dökümü okutmuyor. 1121: `openmontage`'da iç deneme parçası önerisi yok.
6. 1117: `ads-manager` ve `social-media`'nın andığı yollar var ve çalıştı: `ads.py utm https://ornek.com --source google --medium cpc --campaign kis` bağlantıyı üretti; `post_kit.py text` metni platform sınırlarıyla saydı (x 26/280, ig 26/2200, li 26/3000); docs kitinde `chart.py` var.
7. 1118: `teamwork` ortak kararları bir kez, çağrının `shared` alanına yazdırıyor; her göreve kopyalatmıyor.

Açık kalan: 1111 ("uygulama sürdürdü" notunun dört dilde işareti) ve 1115 (ekran görüntüsü için dört ek çağrı): ilgili yol bu turda bulunup denenemedi.
8. 1082 (döngü koruması, `tooling.near_duplicate_search` çalıştırıldı): "iphone 17 fiyat hepsiburada / trendyol / amazon / n11" dördü de gönderildi; aynı sözcüklerin dördüncü karışık sırası ("github 300 IQ AI") geri çevrildi. 1086 (`checks.error_playbook`): çıktısında `--yes` geçen npm hatasına "komut klavye bekliyor" açıklaması eklenmedi.

## Koşu 34: düzenleme, komut ve belge araçları (Bulgular adım 1)

Araçlar model olmadan, geçici bir veri klasöründe doğrudan çağrıldı (`ToolContext` + `reaching(ad)`); her biri bulgudaki durumu yeniden kurdu.

1. 976: 12 düzenlemenin biri zaten yerindeyken adım "hata" olmadı; zaten uygulanmış düzenleme hata sayılmıyor.
2. 1011: değişmeyen satırı biraz farklı yazılmış doğru düzenleme "Verification FAILED" almadı.
3. 989: PowerShell'de `python -c "…$ad…"` içindeki değişken açıldı; dosya doğru yola yazıldı.
4. 1026: boşluklu iş klasöründe (`C:\Users\Ada PC\…`) komut tam yolu açtı. 1027: kabuk `node` ile `node -e …` ve `node m.js` ikisi de çalıştı; satır JavaScript sanılmadı.
5. 1031: `<div>` ile başlayan Markdown'dan yapılan Word belgesinde başlık gerçek başlık, tablo gerçek tablo oldu.
6. 1045: aynı adla yenilenen belge kendi adını korudu; "-2" ekli ikinci dosya çıkmadı.
7. 1013: yanıttaki ".png.png" sözü dosya adı sanılmadı; ek tur istenmedi.
8. 999: `-- 'YYYY-MM-DD'` notlu şemada `id`, `bitis`, `durum` sütunları bulundu; `tables()` → `{'randevu': ['id', 'bitis', 'durum']}`.

## Koşu 35: ekip neden yavaş? Bütün üyeler Haiku 5.5 (kullanıcı: "modelden mi sistemden mi anlarız")

Aynı istek (dört sayfalık kafe sitesi, ortak `style.css` ve `script.js`) üç kez verildi. Lider her seferinde Claude Code · claude-haiku-5-5; test kopyası 8365.

| Koşu | Üyeler | Süre | Liderin işten önceki planı | Üyelerin paralel işi | Lider gözden geçirme + son denetim |
|---|---|---|---|---|---|
| A, tek model | — | 110 s (iş 99 s) | 28 s | — (dosyaları kendisi yazdı: 58 s) | 12 s |
| B, ekip | 6 Haiku (seçim isteğe elle yazıldı) | 154 s (iş 139 s) | 44 s | 49–74 s; üç parça geri gönderildi, ikinci tur 87–115 s | 22 s |
| C, ekip | 4 Haiku (pencereden seçildi) | 170 s (iş 152 s) | 42 s | 46–108 s; en uzun parça `style.css` 62 s | 42 s |

1. Üyeler birlikte başladı: B'de altısı 49,7–50,0 s, C'de dördü 45,9–46,7 s arasında. Uygulamada sıra ya da bekleme yok. Ekibi kurmak 4–5 s, teslim 3–4 s sürdü; tek modelde de teslim 3 s.
2. Fark modelin işinden geliyor:
   - Lider, üyelere ortak bir sözleşme (sınıflar, menü, saatler) yazarken tek başına çalıştığından 14–16 s fazla düşündü.
   - Her üye ayrı bir Claude Code süreci: her biri en az 50 bin giriş jetonuyla açılıyor.
   - Ekibin süresini en uzun parça belirliyor. C'de `style.css`'i yazan üye 62 s çalıştı (14,7 bin çıkış jetonu); tek model bütün dosyaları 58 s'de yazmıştı.
   - Lider sonda yeniden denetliyor: B'de üç parçayı gerçek kusurlar için geri gönderdi (boşluk, sayfalar arası uyumsuz fiyat), C'de kendisi grep, okuma ve form denemesi yaptı.
3. Sonuç: Haiku ile ekip tek modelden 1,4–1,5 kat uzun sürdü. Koşu 27'deki 5 kat, yavaş ve sınırlı ücretsiz NVIDIA/EVREN modellerinden geldi; o anahtarlar meşgul yanıtı verince istekler 300 s boyunca tek tek gidiyor. Bu küçük iş tek modelde 100 s'de bitiyor. Ekibin bölüşebildiği tek şey yazım süresi (58 s); planlama ve gözden geçirme bundan fazla tutuyor.
4. Bulunan uygulama hatası (1395): lider Claude Code iken kullanıcının üye olarak seçtiği Claude Code düşürülüyordu. Ekip "No team: … no cloud model or coding agent is active" diye reddediliyor, lider bütün işi tek başına yapıyordu. Bunu ilk ekip denemesi gösterdi: 125 s, ekip kurulmadı. Çoklu ajan penceresi de liderin programını üye listesinden siliyordu, bu yüzden "bütün üyeler Haiku" seçilemiyordu. Onarım: seçilen program lideri de olsa üye oluyor (`team.py`). Pencere onu listeler ama kendiliğinden işaretlemez (`Composer.jsx`). Kanıt: B ve C koşularında ekip kuruldu. C'de seçim pencereden yapıldı ve istek `team_members: ["claude"]` ile gitti.

## Koşu 36: araç yanıtları (model olmadan, doğrudan çağrı)

1. 927: `mcp server=aiiq tool=list_models` → "list_models is a tool of this app itself, not of a server: call it directly, by its own name".
2. 1023: `.session/deneme.svg` yazımı reddedilmedi; işin kendi deneme klasörüne gitti (`.session/scripts/task-…/deneme.svg`) ve yanıt gerçek yolu söyledi. `.tmp/` de yazımı aldı.
3. 1197: kota koşulu (`external_main.py`) "You've hit your 5-hour limit · resets 6:50pm" yanıtını kota saydı. Tırnak içinde "You've reached your daily limit" geçen iki doğru yanıtı kota saymadı.
4. 1209: "Şifre: en az 8 karakter", "Parola en az 8 karakter, bir rakam içermeli", "password: at least 8 characters" gizli bilgi sayılmadı; gerçek bir `sk-…` anahtarı sayıldı.
5. 1249: `remember` aracında `name` ve `note` zorunlu. Yalnız adla gelen not "Nothing was kept: 'note' is empty…" diye geri döndü.

## Koşu 37: beceri ve rol araçları modele ulaşıyor mu (1381, 1382)

Uygulamanın kendi işlevleri çağrıldı (`catalog.uses`, `SKILL_BASE`, `team.member_tools`, `team._run_tool`, `use_skill`); model yok.

1. 1381: `site-test` becerisinin ve `reviewer` rolünün araç listesinde `look_over` var.
2. 1382: `stop`, `make_doc`, `remember`, `browser_check` her listenin yanındaki temel sette. 33 becerinin ve 10 rolün metninde adı geçen her araç tek modele sunuluyor; eksik çıkmadı.
3. 1382: ekip üyeleri `stop` ve `software_info` alıyor.
4. 1382: üye `mobile_env` çağırınca "not available to team members" yanıtı aldı. `mobile-app-test`'i yükledikten sonra aynı çağrı çalıştı (JDK 21 ve SDK durumu döndü). `wsl_env` de `localhost-project` yüklenince çalıştı.

MCP bağlantısındaki fark (`mcp_add` yok) bilerek bırakıldı; bu koşuda denenmedi.

## Koşu 38: arayüz durumları ve belgeler (test kopyası 8365, Nemotron 3.5 Super)

Arayüz (model yok):
1. 1365: `templates/urunler.html` (Jinja) için `fs/preview` `template: true` döndü, düz `index.html` için `false`. Arayüz bu durumda `pv_template_note` notunu gösteriyor; not 8 dilde var.
2. 1366: tarayıcı bölmesi dar yan bölmede açıkken tablet çerçevesi bölmeye sığacak kadar küçüldü, tamamı göründü; telefon çerçevesi de öyle. Sola ya da alta kayma yok.
3. 1367: galeride "Bağlan" iki sunucuda da pencereyi doğrudan 2. adımda açtı:
   - Render: `https://mcp.render.com/mcp`, yöntem "API anahtarı", ipucu `<Render API key>`, "Authorization: Bearer".
   - ElevenLabs: `uvx elevenlabs-mcp`, `ELEVENLABS_API_KEY` satırı adıyla geldi.
   - İkisinde de anahtar girilmeden "Ekle" kapalı. Sunucu eklenmedi.
4. 1133: test kopyasının sunucusu durdurulunca "Sunucu bağlantısı yok — yeniden bağlanılıyor…" ve "Uygulamaya ulaşılamadı: AI IQ 300 kapalı ya da yeniden başlıyor…" çıktı; İngilizce yazı yok.

Belge koşusu: "Papatya Çiçekçilik" için tek sayfalık Word davetiye ve dört slaytlık sunum istendi. 51 sn, 9 adım, iki SVG ve iki belge.

5. 1284: belge yazılırken canlı satır "Model araç çağrısını yazıyor: Belge üretiliyor · davetiye.docx · 356 karakter yazıldı" dedi, metin altında aktı.
6. 1124: iş sürerken başka sohbete geçildi, iş bitince geri dönüldü. Son yanıt yerindeydi, "çalışıyor" görünümü kalmamıştı.
7. 1255: `inspect_media` sunumu dört slaytın resmi olarak verdi. 1271: yatay dükkan çiziminin kartı resmin boyunda, kare değil. 1254: yalnız `##` ile yazılan üç bölümlük sunumda ilk bölüm kapak oldu (başlık ve alt yazı, numarasız). Az yazılı slaytlarda yazı büyük.
8. 1256: `read_document` metnin yerini ("[paragraf 1-6]", "[slayt 2]") ve kaynağını (`.doc-sources/…md`, nasıl yeniden yapılacağı) söyledi. 1370: `inspect_media` Word belgesine "pages: 1" dedi; "yarım sayfa dolu" sözü yok.
9. Doğrudan çağrı: 1371 `inspect_media` `cicek.svg`'yi resim olarak inceledi. 1369 iç içe tablo Word'de iç içe kaldı (dış tablonun hücresinde iki satırlı iç tablo). 1375 hücre `padding`'i `w:tcMar` oldu.

Yeni bulgu 1396 (uygulama hatası, onarıldı): model Markdown'da satır sonunu iki boşlukla kırmıştı ("**Tarih:** …  " alt satırda "**Adres:** …").
- Word'de alt satır boşlukla başlıyordu (" Adres").
- Sunumda üç satır tek satıra birleşiyordu ("Kadıköy Açılış: … 14:00 Sizi bekliyoruz!").
- Neden: Markdown bunu `<br>` yapıyor. Word çevirici `<br>`'den sonraki satır sonunu boşluğa çeviriyordu; sunu çevirici `<br>`'yi doğrudan boşluk yazıyordu. Uygulamanın slayt önizlemesi de satır kırmasını hiç okumuyordu.
- Onarım (`docs_gen.py`, `slides_view.py`, `DocPreview.jsx`):
  - `<br>`'den sonraki satırın baştaki boşluğu atılıyor.
  - Sunuda `<br>` gerçek satır kırması oluyor.
  - Kutunun yüksekliği satır kırmalarını sayıyor (önce üçüncü satır kutunun altında kesildi).
  - Önizleme kırmayı yerinde gösteriyor.
- Kanıt: aynı kaynaklardan yeniden yapılan belgelerde Word paragrafı `'Tarih: …\nAdres: …'`. Uygulamanın önizlemesinde 4. slayt üç ayrı satır ve kesik yok.

## Koşu 39: ofis, eski kural (test kopyası 8365)

İş: "Lavanta Kahve" için tek sayfalık site, test uzmanıyla. Toplam 673 sn, ekip 576 sn; Ece'nin sitesi 424 sn (deepseek), test site bittikten 11 sn sonra başladı, geri gönderilen iş yok.
1. 1238: kişinin "Görev" sekmesi açıldı; iş, beceriler ve dosyalar yerinde.
2. 1242: iş akışı satırları gruplu ("Okudu 3: tasarim.md, logo.svg, kahve-fincan.svg"), sayılarıyla.
3. 1257: sırasını bekleyen kişide "Beklediği iş bitince başlayacak" yazdı; süre boş değil.
4. 1240: baş üstü kartlarda yüz, ad ve tek sözcüklük durum var.
5. 1237: "Dosya planı" kartı "Ortak kararlar" bölümüyle düzgün çizildi.
6. 1241: "Hepsi / Konuşmalar / Dosyalar" tek şerit, sayılarıyla.

## Koşu 40: ofis, yeni ekip kuralı (kullanıcı, 27 Aralık)

Kural: her üye işini bitirince lidere teslim eder, lider geldiği gibi okur, bekleyen o zaman başlar. Lider hiçbir işi geri göndermez; proje toplanınca hepsini kendisi düzeltir. Test uzmanı yok: lider testi kendisi, ayrıntılı yapar. Lider güçlü model: Claude Haiku 5.5.

| Koşu | Lider | Süre | Not |
|---|---|---|---|
| Defne Kahve | Nemotron | 475 sn | test site bittikten 0 sn sonra başladı; "3 iş dağıttı" dört parçadan üçünü saydı (1398) |
| Ardıç Kitabevi | Nemotron | 462 sn | 1398 düzeldi; test uzmanı yalnız app.js'i bekleyip HTML olmadan başladı (1401) |
| Çınar Kitabevi | Nemotron | 1172 sn | 1401 düzeldi, sıra doğru; ama lider testten sonra 300 sn yeniden test etti (1405) ve üye "browse_check" adını bulamadı (1402) |
| Ihlamur Kitabevi | Haiku 5.5 | 946 sn | sıra doğru; mesajdaki `index.html` eski bir siteyi açtı (1406); test uzmanı + liderin testi süreyi uzattı (1407) |
| Çitlembik Kitabevi | Haiku 5.5 | 238 sn | test parçası yok, lider bir kez test etti; ama yalnız resme baktı (1408) |
| Kestane Kitabevi | Haiku 5.5 | 792 sn | liderin ayrıntılı testi: telefon boyu, menü tıklaması, boş/yanlış/doğru form, masaüstü ve telefon görünümü, üç SVG düzeltildi; sürenin 648 sn'si deepseek'in sayfa kodu |

Bulgular (hepsi uygulama hatası, onarıldı):
1. 1397: lider bulduğu hatayı üyeye geri gönderiyordu, iş uzuyordu. Artık geri gönderme yok (`LEAD_RETURNS = 0`), bulgular liderin notuna düşüyor, lider ekip bitince düzeltiyor. İlk denemede liderin okuması atlanınca test uzmanı site yokken başladı; okuma beklemesi (`CHECK_WAIT`) geri kondu.
2. 1398: sohbet listesinde "3 iş dağıttı" bekleyen test parçasını saymıyordu; artık dağıtılan her parça listede.
3. 1399: tarayıcıda telefon ve tablet boyu yoktu; `browser_navigate` `device` aldı (telefonda iç genişlik 390, menü düğmesi göründü).
4. 1400: üyeler bazı araçları kullanamıyordu (sistem bilgisi, belge şablonu, mobil…); hepsi açıldı, yalnız ekip kurma gibi liderin araçları kapalı.
5. 1401: test parçası yalnız liderin adını verdiği parçayı bekliyordu; artık bütün yapım parçalarını bekliyor.
6. 1402: yanlış yazılmış araç adı ("browse_check") "ekip üyelerine kapalı" diye yanıtlanıyordu; artık en yakın araca çevriliyor.
7. 1403: `browser_check` çalışma klasöründeki dosyayı adıyla açamıyordu; artık açıyor.
8. 1404: Claude Code gibi CLI üyeler yalnız on medya aracı alıyordu; artık üyelerin bütün araçlarını alıyor.
9. 1406: ofis mesajındaki çıplak `index.html` bağlantısı klasörün en üstündeki eski sayfayı açıyordu; artık görevin kendi dosyasını açıyor (`ihlamur-kitabevi/index.html`).
10. 1407: lider test uzmanı alıyor, sonra kendisi de test ediyordu. Artık ekip aracı yalnız test eden parçayı kurmuyor; test liderin.
11. 1408: lider yalnız sayfanın resmine bakıp bitiriyordu ("hata yok, görünüm iyi"). Artık ekibin sonunda ayrıntılı test liderin işi: telefon ve bilgisayar boyu, her düğme, menü, doğru ve yanlış değerlerle form, istenen her akış sonuna kadar.

## Koşu 41: Web Fabrikası, durdur ve "devam et" (test kopyası 8365)

Koşu A (CLI lider, ekip): "Fabrika-K" projesinde Flask + SQLite not defteri, lider Claude Code Haiku 5.5, üyeler Nemotron, Qwen, deepseek. 3/8'de durduruldu, sonra "devam et" yazıldı.
1. 1210: durdurulan işin kaydında durum "cancelled", 13 dosya ve 5 açık aşama var; proje hafızasında "Yarıda kaldı (3/8); kalan: …" satırı.
2. 1228: durdurulan işte "Hatalar" boş; yarım kalan adım hata sayılmadı.
3. 1203: bir üyenin (Qwen) hafıza notu durdurmadan sonra yerinde.
4. 1071: "devam et" ile modele giden metinde tek durum var: geçmiş satırı "Yarıda kaldı (3/8)", tutulan liste 3 aşama [x] ve Backend [>]. "0/8" ya da çelişen satır yok.
5. 1076: ilk istek işle birlikte gitti ("Its request: Küçük bir \"Not Defteri\" …"); projenin kaydında da (`.aiiq/progress.json`) ilk istek duruyor.

Koşu A'da bulunan uygulama hataları (onarıldı):
- 1409: elle yazılan "devam et"te durdurulan fabrikanın aşama listesi modele veriliyor, ama model listeyi devralsa bile iş yeniden fabrika sayılmıyordu; 8 aşamalı kart geri gelmiyordu. Artık aşamalı liste devralınınca iş o fabrika oluyor ve kart dönüyor. Doğrudan denendi: liste devralınca `factory = "web"`, pano olayı fabrika diyor, 4 aşama bitmiş kalıyor; düz liste düz kalıyor. (Bu koşularda modeller listeyi devralmadı, kendi listelerini yazdı; bu modelin seçimi.)
- 1410: görev kaydında istek "devam et [Open in the user's editor: docs/ARCHITECTURE.md]" olarak duruyordu; uygulamanın modele notu kayda giriyordu. Artık kayıtta yalnız "devam et" var (doğrudan denendi).
- 1411: sayfa denetimi Flask sitesinde "/ sayfasında stil dosyası, doctype ve başlık yok" dedi; model boşuna bir düzeltme turu yaptı ve iş "doğrulanmadı" bitti. Neden: canlı önizleme `templates/` klasörünü düz dosya sunucusuyla (`http.server`) açmıştı; sayfa denetimi de bu çalışan sunucuyu site sandı ve ham Jinja şablonunu okudu. Artık önizleme şablon klasörünü düz site saymıyor (`python run.py` / `python app.py` seçiliyor), sayfa denetimi de şablon klasöründeki dosya sunucusunu atlıyor.

Koşu B (Nemotron, düz "devam et", aynı proje, yeni sohbet): iş 8/8 bitti, ZIP paketi yapıldı, 9/9 test geçti. 1411 doğrulandı: sayfa denetimi Flask sitesini kendi sunucusundan açtı, "1 sayfa açıldı · hata yok · görünüm iyi"; yanlış "stil yok" bulgusu çıkmadı.

Koşu C (Haiku 5.5, tek model, aynı projede başka bir fabrika isteği: "Ziyaretçi Defteri"):
6. 1066 (ilk yarısı): yeni istek eski 3/8 panoyu devralmadı, Mimari'den başladı; 226 sn'de 8/8 bitti, kayıtta hata yok, 33 dosya. İş bitince projenin yarım iş kaydı silindi.
7. 1056: aynı sohbette yeni bir istek gönderilip hemen durduruldu. Görev kaydında önceki işin 33 dosyası duruyor; boş deneme kaydın yerine geçmedi.

Bu koşularda görülmeyenler: 1066'nın ikinci yarısı (bütün aşamaları bitmişken duran iş), 1183, 1186 (CLI lider fabrikada son düzeltme turu; Koşu C'de düzeltme turu olmadı), 1195.

## Koşu 42: MCP maddeleri (uygulamanın gerçek kodu, gerçek bağlantılar)

Düzenek: `k164/runM.py` (bu bilgisayarda açılan gerçek bir HTTP MCP sunucusu, uygulamanın kendi MCP istemcisi ve sunucusu), `k164/runN.py` (MCP'den çağrılan gerçek Claude Code, Haiku 5.5). Uygulama verisi geçici klasörde.
1. 1204: MCP sunucusu üç çağrının ortasında yeniden başladı ve oturumu unuttu. Uygulama 404'ü görünce bir kez yeniden el sıkıştı; üç çağrı da yanıt aldı (404: 1, el sıkışma: 2).
2. 1205 (istemci): süreyi aşan bir MCP aracı boş bir "failed:" yerine "… içinde yanıt gelmedi; sunucu hâlâ çalışıyor olabilir, aynı işi yeniden başlatmadan önce sonucuna bak" dedi.
3. 1205 (uygulamanın MCP sunucusu): uzun iş kesilmedi; "çalışmayı sürdürüyor, task_result id=… ile yanıtını al, aynı işi yeniden başlatma" yanıtı geldi, iş arkada sürdü.
4. 1213: 3 saat önce başlayıp şimdi biten işin sonucu temizlikte silinmedi, task_result ile alındı ("built"). Bitişinden 2 saat sonra silindi.
5. 1202: MCP'ye bağlı bir programın onay isteyen adımı "kullanıcı reddetti" olarak değil, "onay gerekiyor, MCP'den kimseye sorulamıyor, kullanıcı reddetmedi; Ayarlar > MCP > tam erişim ile açılır" olarak döndü. Aynı yanıt gerçek Claude Code çağrısında da geldi (yazma kipinde "auto" erişim).
6. 1206: okuyan bir çağrıda yanlış yazılan klasör adı ("telgram-bot") klasör açmadı, sohbet kendi klasöründe ("telegram-bot") kaldı. Yazan bir çağrı adını verdiği yeni klasörü yine açıyor.
7. 1207: MCP'den çağrılan Claude Code'a "hafızanı MEMORY: satırıyla bildir" denmedi. Ajan uygulamanın remember aracını köprüden çağırdı, not hafızaya yazıldı (`memory/mcp/proje-rengi.md`). Çağrı 2,8 sn sürdü.
8. 1208: "stdio/http MCP" ve "input/output" sözleri MCP aracı sayılmadı; `#github/create_issue` çipi yine okunuyor.

Yeni hata bulunmadı.

## Koşu 43: Fabrika artıkları

Düzenek: `k164/runO.py` (uygulamanın gerçek pano, kayıt ve todo kodu, geçici veri), sonra test kopyasında (8365) gerçek bir Web Fabrikası koşusu.
1. 1183: aynı komut önce düşüp sonra geçince görev kaydının "Hatalar" listesine girmedi; hiçbir şeyin düzeltmediği hata (ModuleNotFoundError) listede kaldı.
2. 1066 (ikinci yarı): bütün aşamaları bitmişken duran iş yeniden açılınca pano 8/8 kaldı, 0/8'e dönmedi. (Aşamanın kendi dosyası silindiyse o aşama yeniden açılıyor; bu bilerek böyle.)
3. 1066 (ilk yarı): henüz dosya yazılmadan model listeyi start=1 ile baştan başlatabiliyor (başka bir iş).
4. 1195: dosya yazılmış, süren bir fabrikada todo start=1 bitmiş aşamaları silmedi; pano 3/8'de kaldı.
5. Gerçek koşu: "Ayva Pastanesi" statik sitesi, Web Fabrikası, tek model Claude Code Haiku 5.5. 146 sn'de 8/8 bitti, 5 sayfa açıldı, hata yok, paket yapıldı.

1186 (CLI liderli fabrikada son düzeltme turu) bu koşuda denk gelmedi: sayfa denetimi bir şey bulmadığı için düzeltme turu olmadı. Madde `[k]` kaldı. Claude planının haftalık kotası %91'e geldiği için yeni bir Claude koşusu açılmadı.

Yeni hata bulunmadı.

## Koşu 44: MCP girişi, "The Client ID Metadata Document could not be resolved"

Kullanıcı: kayıt ucu olmayan MCP sunucularının çoğunda (örnek: Spritefy, Clerk ile giriş) giriş sayfası `invalid_client` / "The Client ID Metadata Document could not be resolved" diyor.
1. Uygulamanın seçimi doğru: sunucuda kayıt ucu (DCR) yok, yalnız `client_id_metadata_document_supported: true` var; uygulama bu yüzden kendi metadata dokümanını kullanıyor.
2. Clerk'in yetki adımı (`/oauth/authorize/continue`) elle denendi. VS Code'un dokümanı (`application/json`, `native`) kabul edilip giriş sayfasına gidildi; bizimki 401 ile reddedildi.
3. Neden ayrıldı. raw.githubusercontent.com'dan `text/plain` sunulan ve `application_type: native` taşıyan iki başka proje dokümanı da 401 aldı. jsDelivr'dan `application/json` sunulan bir doküman (snow-app) kabul edildi. Sorun, dokümanın raw.githubusercontent.com'dan düz metin olarak sunulması.
4. Onarım (1412): dokümanın adresi jsDelivr oldu (`https://cdn.jsdelivr.net/gh/AppsTRDesign/AI-IQ-300@main/docs/oauth/client-metadata.json`, `application/json`), dokümana `application_type: native` eklendi. Uygulama artık yayımdaki dokümanın kendi adresini doğru söyleyip söylemediğine de bakıyor; eski bir kopya sunuluyorsa bunu açıkça söylüyor.
5. Doküman GitHub main dalına gönderildi (cfc2fae), jsDelivr önbelleği yenilendi (`application/json`). Clerk'in aynı adımı artık 401 değil, 302 ile Spritefy'nin giriş sayfasına yönlendiriyor (iki dönüş adresiyle de). Girişin kendisi kullanıcının hesabıyla yapılır.

## Koşu 45: Ekip dosya planı ve geri gönderme kuralları (uygulamanın gerçek kodu)

Düzenek: `k164/runP.py`, `k164/runQ.py` (geçici veri; ekip panosu, dosya planı, mesaj kutusu ve geri verme kodu doğrudan çağrıldı).
1. 1105, 1198, 1323: "Chart.js", "Vue.js" gibi kitaplık adları üyenin dosyası sayılmadı, müdüre "eksik" denmedi; gerçekten eksik `style.css` yine ilk kullanana verildi.
2. Yeni hata 1413 (onarıldı): tek başına çalışan modelin dosya planında (`todo files=`) kitaplık kuralı yoktu; model "index.html uses Chart.js, which is not in the plan and not in the folder" uyarısı alıyordu. Kural `fileplan._nobody` içine taşındı, takım ve tek model aynı kuralı kullanıyor. Yeniden denendi: Chart.js uyarısı yok, eksik `js/menu.js` yine söyleniyor.
3. 1099, 1322: sahibi çalışırken dosya için "oluşunca haber alırsın" deniyor; sahibi dosyayı yazmadan bitince "gelmeyecek, onsuz kur ya da müdüre sor" deniyor, bekleme yok.
4. 1106, 1324: becerisi verilen üyeye "önce use_skill çağır" denmiyor, "öteki beceriler" başlığı geliyor; becerisi verilmeyene seçim yine sunuluyor.
5. 1094, 1321: türü boş ama planında kod dosyası olan parçalar denetçi sayılmadı, birlikte başladı; `after` ile yazılan metin parçası onları bekledi.
6. 1316: geri gönderilen kusur (`want`/`kind` "return") üyenin okunmamış iş listesinde kaldı ve "kusur, bitirmeden düzelt" diye okundu; düz mesaj bu listeye girmedi.
7. 1397 kuralı: müdürün geri gönderme isteği reddedildi (LEAD_RETURNS=0), sayaç artmadı. 1318: "yeniden bak" (`again`) geçti ve geri gönderme sayılmadı. Kullanıcının bitmiş üyeye sözü yine ulaştı.
8. Düzeneği kaldırılan maddeler: 1091, 1278, 1317, 1326 müdürün geri göndermesine bağlıydı; 1001 test üyesine; 1103 müdüre giden "yeniden üstünden geçme" sözüne. Kullanıcının kuralıyla (1397, 1407, 1408) müdür hiç geri göndermiyor, test üyesi yok, söz metinden kalktı. Bu davranış Koşu 40'ta gerçek ekip koşusunda görüldü (müdür ayrıntılı test etti, 3 SVG'yi kendisi düzeltti).

## Koşu 46: Araç koruma kuralları, görev sonu notları, paket ve ekran metinleri (uygulamanın gerçek kodu)

Düzenek: `k164/runR.py`, `runS.py`, `runT.py`, `runU.py` (geçici veri; çağrılar `tooling._exec` üzerinden, modelin çağırdığı yoldan), `label1286.mjs` (arayüzün `prepareLabel` işlevi Türkçe metinlerle).
1. 1077: `sayfa1.txt` … `sayfa8.txt` gibi numaralı sekiz okuma reddedilmedi. 1083: değişmemiş dosyayı yeniden okumak hata sayılmadı.
2. 1078: tek yanıttaki 35 dosya yazımının hepsi çalıştı (30 sınırı yok). 1079: sınır yalnız resim ve video üretiminde, kaçak döngüye karşı (80 / 30); ekran görüntüsü ve sayfa denetiminde sınır yok.
3. 1080: yanıtı değişen bekleme (derleme sürüyor) dört kez geçti; aynı yanıtın üçüncü gelişinde de "tekrar etme" denmedi, araçlar kapanmadı.
4. 1081: iki kez düşen komut hemen ardından çalıştırılmadı; bir dakika sonra yeniden çalıştı.
5. 1084, 1085: ilk ve ikinci başarısız komutun sonucunda "yalnız bunu düzelt", "yol yanlış", "son düzeltmen nedeni gidermedi" sözleri yok. 1087: "bu sayı başka başlığın altında" denetimi kodda yok.
6. 1182: denenmemiş denetimler (birim testi, kurulum) açık iş sayılmadı; başarısız derleme sayıldı. 1196: yapılacak maddesinin türü yalnız modelin etiketinden geliyor, sözcük okunmuyor.
7. 1184: model değişince devir notunda 647 karakterlik Almanca istek kesilmeden ve sözcük süzgeci olmadan gidiyor.
8. 1215: silinen dosyanın "doğrulanmadı" kaydı sonraki istekte düştü. 1216: sınırı aşan önizleme `truncated` ile geliyor, onay kartı "ilk kısmı gösteriliyor" diyor (8 dilde anahtar var).
9. 1244: açık veritabanının `-wal`, `-shm`, `-journal` dosyaları üretilen dosya sayılmadı. 1270: sunum henüz yapılmamışken metni yazılınca "eskidi" denmedi; sunum varken dendi.
10. 1283: sağlam jar paketinin dosya listesi modele gitmedi, bozuk olanınki gitti; `.tmp` ve `.doc-sources` dosya ağacında yok.
11. 1286: bağlantı denetimi 0,6 sn'de yanıt alınca satır "Sağlayıcı ayakta (0.6 sn'de yanıt verdi) · yanıtın devamı bekleniyor" oluyor, geri sayım yok.
12. 1376: temiz pakette kendi becerilerimizin 9 kit klasörünün hepsi var, paket becerileri yok.
13. Yeni hata 1414 (onarıldı): 1350'nin `DOTNET_NOLOGO` ve `DOTNET_CLI_TELEMETRY_OPTOUT` değerleri yalnız uygulamanın kendi .NET'i kuruluyken atanıyordu. Bilgisayarda kurulu bir `dotnet` ile karşılama ve telemetri metni yine modele gidiyordu: uygulamanın çalıştırdığı komutta ikisi de `None` çıktı. `toolchain.setup_paths` artık ikisini her zaman atıyor. Yeniden denendi: komut ikisini de `1` görüyor, 1350 kapandı.

## Koşu 47: Kesik yazımlar, belge şablonu, uygulama notları, dosya listesi (uygulamanın gerçek kodu)

Düzenek: `k164/runV.py` (iki ayrı süreç: ikincisi uygulamanın yeniden açılması), `runW.py`; çağrılar `tooling._exec` üzerinden.
1. 1069, 1185: var olan dosyayı baştan yazan çağrı yarıda kesildi, kalanı `append=true` ile geldi: dosya yalnız yeni metin oldu, eski içerik arkada kalmadı.
2. 1313: kesilen `make_doc add=true` parçası belgenin önceki metniyle birlikte saklandı, yalnız yeni parça "belgenin kaynağı" olmadı.
3. Yeni hata 1415 (onarıldı): tek bölümlü belgeye `add=` ile gelen yeni bölüm girişin önüne konuyordu (`_put_in` yeni bölümü "sondaki bölümün önüne" koyuyor; tek bölümde sondaki ilk bölüm). Artık önünde başka bölüm varsa sondakinin önüne, yoksa sona. Denendi: tek bölümde Giriş → Ek; Giriş ve Sonuç varken Giriş → Ek → Sonuç; var olan başlığa gelen metin o bölümün sonuna.
4. 1312: `price_quote` şablonuyla yapılan teklif, uygulama yeniden açıldıktan sonra şablon verilmeden yeniden yapıldı: şablon `price_quote` kaldı, kurumsala dönmedi.
5. 1111: uygulamanın kendi notları (kendiliğinden sürdürme, kota sonrası sürdürme, arka plan işi bitti/durdu) 8 dilin hepsinde "uygulama notu, kullanıcının sözü değil" etiketiyle modele gidiyor.
6. 1074: Flutter projesinin dosya listesinde `.dart_tool`, `build`, `.idea`, `.gradle` yok; `lib/` altındaki 40 dosyanın hepsi listede.

## Koşu 48: Codex müdürlü ofis ekibi (Haiku 5.5, Sonnet 5.5, Nemotron 3.5 Super 120B) ve kalan doğrudan denemeler

Düzenek: test kopyası `D:/Claude/_aiiq_test_run` (port 8365, kendi veri klasörü), müdür `codex-cli:gpt-6.3-astra`; görev "Ayva Kafe için PHP ve SQLite ile küçük bir site". Ayrıca `k164/runX.py` ve uygulamanın gerçek işlevleriyle doğrudan denemeler.
1. Ofis görevi 261 sn'de bitti: üç üye parçasını müdüre verdi, müdür birleştirdi, hataları düzeltti, fiyatları, hatalı girişin reddini, mesaj kaydını ve tekrar kaydın engellenmesini kendisi denedi. Parça geri gönderilmedi.
2. Yeni hata 1417 (onarıldı): müdür `app.php`'deki `mb_textLen()` hatasını iş sürerken düzeltti; iş bitince uygulamanın son bakış notu aynı noktayı "hâlâ bitmemiş görünen" diye yeniden verdi ve ayrı bir tur açtı (11 sn, model "zaten düzeltilmiş" dedi). Notun başlığı da yanlıştı: üyelerin parçasından kalan nokta, sayfaların fotoğrafından çıkmış gibi yazılıyordu (başlığı seçen işaret yeni bir sözlüğe yazılıyor, not eski sözlükten kuruluyordu). Artık her nokta bulunduğu andaki dosya damgalarıyla saklanıyor; müdür o dosyaları sonradan değiştirdiyse nokta yeniden verilmiyor, hepsi değiştiyse son tur hiç açılmıyor; işaret notun kurulduğu sözlüğe yazılıyor. Doğrudan denendi: değişmiş `app.php` noktası düştü, değişmemiş `style.css` noktası doğru başlıkla kaldı; hepsi değişince tur yok.
3. Yeni hata 1418 (onarıldı, kullanıcı bildirdi): iş bitince uygulamanın son düzeltme turu ekibi yeniden toplantı odasına oturtuyordu (açılış toplantısı her yeni turda kuruluyordu). Son düzeltme turu (`_held`/`_looked`) artık toplantı açmıyor.
4. Yeni hata 1419 (onarıldı, kullanıcı bildirdi): Nemotron'un yazdığı logo SVG'sindeki `<stop offset="0%" stop-color="#a67c52"/>` öğeleri metin içi araç ayrıştırıcısında `stop` aracı sanıldı, iki kez "no process ''" ile düştü. Artık öznitelikleri o aracın bağımsız değişkenlerinden hiçbiri olmayan etiket biçimleme sayılıyor (aracın şemasına bakılıyor). Doğrudan denendi: parça parça akan SVG metin kaldı, `<stop id="a1b2"/>`, `<web_search query="x"/>`, `<run>dir</run>` yine çağrı. Araç adlarından HTML/SVG öğe adıyla çakışan yalnız `stop`.
5. Yeni hata 1416 (onarıldı, 1164'ün asıl nedeni): `symbols._entry` önbelleksiz `definitions_of` çağırıyordu; her mesajda projenin bütün dosyaları (300) yeniden ayrıştırılıyordu. Artık dosya sürümüne bağlı önbellekli `syntax.definitions` kullanılıyor: sonraki turlarda 0 ayrıştırma, 175 ms → 82 ms; tek dosya değişince yalnız o dosya.
6. 1159: sahte `sdkmanager` çıktısıyla Android SDK listesinin kesildiği yer işaretli.
7. 1017: yalnız okuma yapılan yanıtta sohbete "0 dosya birlikte denetlendi" satırı gelmiyor.
8. 1072: eski komut çıktısı geri verilmiyor; yalnız web, belge ve MCP sonuçları saklanıyor.
9. 1073: bu sohbette doğan (`flutter create` şablonu) test için "projeyle geldi" uyarısı yok.
10. 1163: ad listesi ısındıktan sonra ad araması 0,003 ms (her yürüyüş 21,5 ms idi); liste ayrı iş parçacığında.
11. 1201: `_context`'in tek çağıranı proje haritasını `asyncio.to_thread` içinde çıkarıyor.
12. İkinci ofis görevi ("Mahalle kütüphanesi", aynı ekip): 379 sn, tek yanıt, ek düzeltme turu yok. Açılış toplantısı kuruldu (üç üye), parçalar dağılınca ekip masalara geçti, iş bitince toplantı odasına dönülmedi (1418). Müdür 19 komutla parçaları okudu, PHP eklentilerini denedi, `deneme.php` ile test etti, beş dosyayı düzeltti ve deneme dosyasını silip projeyi temiz bıraktı.
13. Yeni hata 1420 (onarıldı, kullanıcı bildirdi): yanıttaki klasör bağlantısı (`[kutuphane](kutuphane/)`) dosya gibi açılıyordu; sunucu çıplak 404 verdi, arayüz İngilizce "Not Found"u olduğu gibi gösterdi. Artık sonu `/` olan bağlantı (sohbette ve ofiste) o sohbetin Dosyalar sayfasını o klasörde açıyor; `/`'sız ad 404 alırsa klasör mü diye bakılıyor. Uygulamanın kendi sözü olmayan çıplak HTTP hataları 8 dilde söyleniyor (`err_http_404`, `err_http_403`, `err_http_500`, `err_http_status`).
14. Yeni hata 1421 (onarıldı, kullanıcı bildirdi): müdürün parça kontrolü "ASK Ece: …", "TELL Ada: …" satırlarıyla hâlâ çalışan ya da sırada bekleyen üyelere iş gönderebiliyordu (`LEAD_RETURNS = 0` yalnız bitmiş üyeyi kapsıyordu); istem de "ASK/TELL another member" seçeneğini sunuyordu. Model satırları CHECK cümlesinin içine yazınca ekip sohbetinde müdürün sözü gibi göründüler. Artık kontrolde bulunan her nokta müdürün kendi notu (`_leave`), hiçbir üyeye gitmiyor; müdür ekip bitince bütünü test edip düzeltiyor. Aynı satırdaki ASK/TELL ayrılıyor, sohbette yalnız kontrol cümlesi görünüyor. Gerçek metinle denendi.
15. Üçüncü ofis görevi ("Diş kliniği randevu sitesi", aynı ekip, 1417–1421'li kod): 287 sn, tek yanıt. Müdür üç parçayı kontrol etti (üçü de CHECK OK), hiçbir üyeye ASK/TELL gitmedi; ekipteki mesajlar yalnız üyelerin kendi eşgüdümü (Ece → Ada stil isteği, Ada'nın yanıtı). Yanıttaki `[klinik/](klinik/)` bağlantısına arayüzde tıklandı: Dosyalar sayfası `Ofis-5237 › klinik` klasöründe açıldı, "Not Found" yok (1420).
16. Yeni hata 1422 (onarıldı, kullanıcı bildirdi): CLI müdürün kartında token ve dosya görünmüyordu. İki ayrı neden: (a) iş sürerken CLI turu bütün iş boyunca tek tur ve sayıları yalnız sonunda `run.perf`'e yazılıyor, kart 0 gösterdi; (b) uygulama yeniden açılınca kayıttan kurulan kartta `perf={}`, `live_ctx=None` veriliyordu: "–" token, 0 dosya (Kütüphane görevi; müdür 1,36 M token okumuş, 8 dosya değiştirmişti). Artık çalışan turun istekleri karta canlı sayılıyor (`office._live_turn`, tur bitince bir kez `run.perf`'e geçiyor, çift sayım yok); kayıttan kurulan kart görevin bütün yanıtlarının `timing` ve `changes` kaydından dolduruluyor (son düzeltme turu da). Test kopyasının veritabanıyla denendi: Kütüphane 1.362.426 / 5.561 / 8 dosya, Ayva Kafe iki yanıtın toplamı 998.337 / 4.345 / 8 dosya, Klinik 866.502 / 4.894 / 9 dosya. Bulut ve yerel müdürler her model turunu `run.perf`'e o anda yazıyor; onlarda yalnız (b) vardı, aynı onarımla kapandı.
17. Yeni hata 1423 (onarıldı, kullanıcı bildirdi): üye raporlarında ve yanıtlarda kod dosyası yolları (`klinik/public/style.css`, `app.php`) düz yazı kalıyordu; yalnız resim, sayfa ve belge yolları çipe dönüyordu. Artık var olan her dosya yolu çip ve kod dosyası düzenleyicide açılıyor.
18. Yeni hata 1424 (onarıldı, kullanıcı istedi): müdürün son sınamasında görsel bakış yoktu. Ekip sonucu artık her seferinde "sınamak senin işin: çalıştır, düğmeleri ve formları dene, site ya da uygulamaysa look_over see=true ile bilgisayar ve telefon resimlerine bak" cümlesiyle başlıyor (önceden raporların sonundaydı). Codex oturum kaydında cümlenin müdüre ulaştığı görüldü. Dördüncü ve beşinci görevde (yoga, çiçekçi, bisiklet) uygulamanın teslim bakışı her seferinde çalıştı ("7 sayfa açıldı · 1 form gönderildi · hata yok · 9 görüntü · görünüm iyi"); müdür bu sonucu okuyup ayrıca form ve çift kayıt denemelerini kendi yaptı. look_over'ı kendisi çağırmadı; teslim bakışı aynı resimleri gören modele zaten baktırıyor.
19. Yeni hata 1425 (onarıldı, kullanıcı bildirdi): Claude Code üyelerinin "Mesajlaştı" adımında "Mesaj" kutusunda yalnız alıcının adı ("Can") vardı. CLI çağrısını tek satıra indiren özet mesajın metnini atıyordu. Artık satır alıcıyı, adım mesajın kendisini taşıyor. Doğrudan denendi: adım satırı "Can", kutu "Kayıt formunda telefon kuralı nedir? Boşluklu mu?".
20. Yeni hata 1426 (onarıldı, kullanıcı istedi): kartlardaki "Token" sayısı okunanı, önbellekten geleni ve yazılanı ayırmıyordu; müdürün 814K'sının 775K'sı önbellekten gelen aynı metindi. Üyelerin sayacı önbellek payını hiç tutmuyordu. Artık müdür ve her üye için önbellek, yeni ve çıktı ayrı tutuluyor; kartta Token kutusunun altında üç renkli ince bir çubuk ve değerleri, üzerine gelince önbellek yüzdesi ve istek sayısı var (8 dilde). Bisiklet görevinde canlı görüldü: müdür 1.2M önbellek · 36K yeni · 6K çıktı (36 istek); üyeler 51K/12K, 179K/44K, 295K/117K önbellek/yeni.
21. Yeni hata 1427 (onarıldı): MCP araç listesinde `look_over` iki kez vardı (uygulama aracı ve MCP'nin kendi tanımı); MCP'nin kendi tanımında `see` seçeneği yoktu, her çağrı resimleri gören modele baktırıyordu. Artık tek kez ve `see` seçeneğiyle. Doğrudan denendi: 69 araç, çift ad yok.
22. Yeni hata 1428 (onarıldı, kullanıcı bildirdi): ofis işinde müdürün yanıtı sohbette iki kez görünüyordu, sayfa yenilenince düzeliyordu. Yanıt canlı olarak `run-…` kimliğiyle ekleniyor, 400 ms sonra kayıtlı kimliğini alıyordu; uygulamanın başlattığı düzeltme turu 300 ms'de yeni mesajları çekince kimliksiz kopyayı tanımıyor, kayıtlı olanı ikinci kez ekliyordu. Artık kayıtlı mesaj aynı metinli canlı kopyanın yerine geçiyor. Canlı sınanmadı: sonraki koşuda düzeltme turu çıkmadı, madde `[k]`.
23. Yeni hata 1429 (onarıldı, kullanıcı bildirdi): sohbetteki görev panosunun "Takım mesajları" bölümünde `bisiklet/app.php` çipi açılmıyordu. Ofisin metin bileşeni tıklamayı yakalayıp iptal ediyor, sohbet kimliği verilmediği için hiçbir şey açmıyordu. Artık kimlik verilmezse açık sohbetinkini kullanıyor. Canlı denendi: çip dosyayı düzenleyicide açtı; raporundaki `bisiklet/` bağlantısı Dosyalar'da klasörü açtı.
24. Yeni hata 1430 (onarıldı, kullanıcı bildirdi): sohbetteki görev panosunda üyelerin yüzü ve adı ayrıntıyı açıyor, müdürünkü kapalı düğmeydi (müdür panoda kart değil). Artık müdürün yüzü ve adı Ofis'i o sohbetin katında müdürün ayrıntısıyla açıyor. Canlı denendi: Rıfkı'ya tıklayınca Ofis, Rıfkı'nın kartı ve iş akışıyla açıldı. Ofiste müdür 3B etiketten, listeden ve sohbet balonundan iş sürerken de açılıyor (denendi); sohbet başlığındaki yüzler kimse için tıklanmıyor, bu bilinçli.

## Koşu 49: 1428 için otel sitesi görevi, iş ortasında iki kez kapanan uygulama

Düzenek: Koşu 48'deki ekip ve test kopyası; görev "Taş Konak" otel sitesi. Görevin sohbeti tarayıcıda açık, mesaj listesindeki her değişiklik kaydediliyor.
1. Test sunucusu müdür son düzeltmedeyken, üç üyenin parçası bittikten sonra kapandı (22:39). Yeniden açılınca görev ofiste "durduruldu, sürdürülebilir" göründü, ama sohbette yalnız kullanıcının mesajı vardı ve Codex oturumunun kimliği kayıtlı değildi: yeni hata 1431.
2. 1431 onarıldıktan sonra görev sürdürüldü ve sunucu iş ortasında bilerek zorla kapatıldı. Kimlik başladıktan 4 sn sonra diskteydi. Yeniden açılışta sohbette "Görev yarıda kaldı" iletisi, 8 adım ve "Kaldığı yerden devam et" düğmesi çıktı; ofisten "devam et" aynı Codex oturumunu sürdürdü (`exec resume 01a2b90f-…`). 1060 test geçti.
3. Sürdürülen görev 268 sn'de bitti. Müdür işi baştan başlatmadı, yalnız kalan iki eksiği (müsaitlik, mobil görünüm) iki üyeye dağıttı (1192). Düzeltme turu çıkmadı.
4. Yeni hata 1432 (onarıldı): ofisten verilen "Devam et" açık sohbette görünmüyordu. Onarımdan sonra ofisten gönderilen ek istek açık sohbette 0,3 sn'de göründü.
5. Yeni hata 1433 (onarıldı): ana sayfaya bilerek olmayan bir resim (`img/harita.png`) kondu, teslim bakışı yine "3 sayfa · hata yok · görünüm iyi" dedi. Değişen dosya `konak/` içindeydi, açılan site ise aynı projedeki `public/` (Ayva Kafe). Onarımdan sonra aynı sitede 10 sayfa açıldı, 5 form gönderildi, eksik resim bulundu. Seçim yedi değişiklik kümesiyle doğrudan denendi (konak, bisiklet, klinik, yoga, kök). Koşu 48'deki 15 ve 18. maddelerin "görünüm iyi" satırları bu yüzden başka siteye ait olabilir; 1424'ün "teslim bakışı her seferinde çalıştı" kanıtı o koşular için geçersiz sayılmalı.
6. 1428 canlı kanıtlandı: 1433 onarılınca Codex'in tek satırlık işinden sonra düzeltme turu açıldı. Yanıt `run-…` kimliğiyle geldi, 312 ms sonra kayıtlı kimliği onun yerine geçti; mesaj listesinin hiçbir ara hâlinde çift yok, düzeltme turunun yanıtı da bir kez göründü. Aynı durumda eski kod iki kopya, yeni kod bir kopya verdi (sayfada doğrudan denendi).
7. Testler: 1060 geçti, ruff temiz, arayüz derlemesi temiz.

## Koşu 50: modelsiz sınama, gerçek işlevler ve gerçek ekran

Düzenek: Claude ve Codex kotası dolu olduğu için hiçbir modele istek gitmedi. Sunucu maddeleri uygulamanın kendi işlevleriyle, geçici veri klasöründe; yalnız modeli başlatan çağrı taklit edildi. Ekran maddeleri test kopyasında (anahtarsız), Koşu 48 ve 49'un ofis verisiyle.
1. Ofis sırası: düzeltme turu sürerken iş "sürüyor" kaldı, sıradaki ancak sonra başladı (1191). Kota bekleyen işin yanında ne sıradaki ne takvim işi başladı; süre dolunca aynı sohbette ekip seçimiyle sürdü (1188, 1325). Yeniden açılışta tek iş koştu, ayar kapalıyken hiçbiri başlamadı (1193). Ofis başka projeye alındıktan sonra bile alışkanlığın dosyası işin kendi klasöründen kopyalandı (1199). Düzeltme turunda yazılan mesaj eski yanıtı taşımadı (1194).
2. Ekip: başlamamış üye "başlamadı", biten "bitirdi" diye bildirildi (1107); uygulama yanıtlayamayınca soru üyeye geri verildi (1090); yinelenen soru, iade ve düzeltme sonrası aynı söz gitti, boş yineleme gitmedi (1100); yazılmakta olan dosya komutu biten üyeye geçmedi (1388).
3. Akış ve hafıza: 4000 parçalık düşünmeden 50.890 karakter saklandı, yani yalnız son hâli (1168). Hafıza çağrısı düşünce ekip notu kaydedildi (1211); projenin yeni satırı 40 eski sohbet satırının üstünde kaldı (1212); soru cümlesiyle verilen kalıcı istek hafızaya bakılanlar arasına girdi (1214).
4. Codex istek sayısı Koşu 49'un kaydında tur başına: aynı oturumu sürdüren 22, 26 ve 27. iletilerde 3, 3 ve 1; toplam olsa büyüyerek giderdi (1200).
5. Ekran: başka işe geçince süzgeç "Hepsi"ye döndü (1328); "Ortak kararlar" madde madde (1258); aynı kişi iki ayrı istekte tek kart (1268, ikinci isteğin anahtarı yanıta eklendi); sohbet açılırken başka sohbete geçilince giden mesaj kendi ekini taşıdı, öbür sohbetin eki yerinde kaldı (1333; alıntılar aynı satırda alınıyor, ayrıca denenmedi).
6. Adım listesi 180 ms'de bir büyürken güncellendi (1129). Açık adım 46. adımda kayboldu: 1329 yarımdı. Onarımdan sonra 140 adımda da açık kaldı, kapatılınca liste yine son 40 adıma indi.
7. Yeni hata 1434 (onarıldı): "Dosyalar" sekmesi ilk sonucu gösteriyordu, eski sonuçların hepsinde "36 sn · 1 dosya" yazıyordu. Onarımdan sonra beş sonuç kendi süresini ve dosya sayısını gösterdi (2 dk 8 sn; 4 dk 25 sn, 8 dosya; 52 sn; 21 sn; 36 sn), sekmede son sonuç var.
8. Testler: 1060 geçti, ruff temiz, arayüz derlemesi temiz.

## Koşu 51: modelsiz sınama 2, gerçek ekip döngüsü, sayfa bakışı ve ekran

Düzenek: hiçbir modele istek gitmedi. Ekip maddelerinde gerçek `run_team` koştu, yalnız modelin sözleri yazılıydı; bekleme sınırları (REPORT_WAIT, LAST_WAIT, CLI süresi) deneme için saniyelere indirildi. Emülatör kullanılmadı: mobil maddelerde yalnız uygulamanın kararını veren işlev denendi.
1. Ekip: susan sağlayıcıda dosyası duran üye kapandı (1281), o turdaki emir kaybolmadı (1320), eski dosyada 15 düzeltme uyarısız geçti (1088), son rapor istendi (1235), yeniden deneme notu sonra silindi (1386), düşen modelden ötekine geçiş söylendi (1387), biri düşünce denetçi başladı (1101), uzun mesaj bütün gitti (1096), bitiş satırı dosyaları söyledi (1348), yazılmamış dosyanın planı okundu (1236), eski kopya işaretlendi (1290), sessizlikte iki kez yeniden denendi (1319), davetiye yazan üyenin talimatı 20.500 yerine 12.118 karakter (1274).
2. Bekleyen parça, kullandığı dosya yazılınca 0,5 sn'de başladı, müdür duyurdu (1277, 1315). Aynı adlı eski üyeye yeni iş bağlanmadı (1104). Okuyacak kimse yokken "iletildi" denmedi (1097). Sığmayan dokuz dosya müdüre adıyla söylendi (1095).
3. CLI üyesi: biten parça sürdürmede yeniden koşmadı (1092), bitirirken gelen kullanıcı sözü ikinci turda işlendi (1089), giden 58 araçta eksik yok (1404), kendine ait olmayan denetim söylenmiyor (1098).
4. 1102 yarımdı: yalnız düşünen ya da yazan üye yine kesiliyordu (1436, onarıldı). Onarımdan sonra 3 sn sınırla 8 sn çalışan üye bitti, susan kesildi.
5. Sayfa bakışı, kusurlu küçük sitede: alanın üstündeki simge, yapışık düğmeler, yapışık başlık ve kenara yapışan sıra ölçüldü (1246); süzgeçli sekiz adres bir kez çekildi (1248); levhalar en çok 1270 px (1245). 1247 yarımdı: başlık çubuğunun altındaki yan menü yarıda bitiyordu, onarıldı. Yanlış uyarı 1435 onarıldı.
6. `look_over` otel sitesinde 9,4 sn'de 9 sayfa açtı, bilerek eksik bırakılan resmi buldu; görsel model bakışı (`see=true`) denenmedi (1373). Küçük PHP değişikliği siteyi yeniden gezdirmedi (2,1 sn, sonra 0; 1161). 20 sayfalık yazımda en çok 3 tarayıcı (1162). Saydam PNG kesilmeden ve kararmadan geldi (1251). Görünmeyen çizgi satırıyla söylendi (1043). Yalnız okuyan iş sayfa açmadı (1002).
7. Komutlar ve sınırlar: 1156 (sahte `gradlew`: "Java 17 gerekir" iki kez, JDK gelince aynı komut geçti), 1217 (155 bin tokende ilk söz sınırı 30 yerine 120 sn), 1285, 1282, 1266, 1264.
8. Mobil işlevler: 995, 1010, 1015, 1075. 1226'nın harf bulan yarısı doğru; akışı kendisinin yeniden koşması emülatör istediği için madde açık kaldı.
9. Ekran: yeni ve eski görev kayıtları kart olarak açılıyor, kalan işler, nedeniyle hatalar, klasöre göre dosyalar (1134). Ofis sahnesinde oturanın üstünden geçenin kartı saklandı, oturanınki yerinden oynamadı (1239; konumlar sahneye elle verildi).
10. Testler: 1060 geçti, ruff temiz, arayüz derlemesi temiz.

## Koşu 52: Opus 5.5 müdürlü fabrika, sonra modelsiz sınama

1. Canlı fabrika (müdür Claude Opus 5.5 medium; Sonnet 5.5, Haiku 5.5, Nemotron 3.5 Super, EVREN DeepSeek V4.1 Flash): ilk koşuda müdür üç dakika ortak dosya yazdı, ekip bekledi (1439). Kural değişince plan 17. saniyede bitti, ekip 57. saniyede başladı, site 19 dakikada paketlendi. EVREN üyesi 870 sn sürdü, öbürleri 107–181 sn.
2. Aynı koşuda kullanıcı mesaj yazdı: 1440 ve 1441 böyle bulundu. Kullanıcının isteğiyle canlı koşu bırakıldı.
3. Uçtan uca, modelsiz: gerçek `start_run`, gerçek köprü ve kanca, Claude yerine sahte program. Mesaj tur sürerken okundu, tek koşu kaldı; ekip çalışırken "Hemen oku" ekibi kesmedi, yanıt geldi, iş ekibin sonucuyla müdüre gitti (1440). Durdurunca panoda ve kayıtta çalışan üye kalmadı (1441).
4. Aynı düzenekte 1186 (düzeltme turu fabrika notunu yeniden almıyor, aşamalar taşınıyor), 920 (gerçek hata için bir tur daha, sonra duruyor), 1190.
5. Tek tek işlevler: 1189, 1058, 1231, 1062, 1036, 1063, 993, 1032, 1035, 1070, 1219, 1230, 1234, 1273, 1291, 1374 (38 kit dosyası), 1383. Sahte Maestro çıktısıyla 1226 ve 1227. 1169: 400 KB yazım 0,33 sn.
6. Yalnız kodu okunarak denetlenenler: 893, 1050, 1060, 1115, 1149, 1250, 1265, 1272, 1364, 1372.
7. Açık kalan: 1233 (emülatör ister), 1360 ve 1368 (kullanıcının ElevenLabs hesabı ister; belge adresi 200 dönüyor). 1442 gerçek ekip döngüsünde, yazılı üye sözleriyle geçti.
8. Testler: 1060 geçti, ruff temiz, arayüz derlemesi temiz.
