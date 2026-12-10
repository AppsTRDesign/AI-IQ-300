# Kontrol ve Test Araçları Denetimi — 9 Aralık 2026

**Amaç:** Modeli yoran, yavaşlatan ya da yanlış yönlendiren her kontrolü bulmak. Modeller birbirine benzemez; tek bir
modelin hatasına göre yazılmış sabit kontroller başka modelleri döngüye sokuyor. Bu belge yalnız plandır. Kodda bir
şey değiştirilmedi; uygulama için senin onayın bekleniyor.

**Ana kural (önerilen):** Uygulama modeli yalnız **kesin ve ölçülmüş** bir hata için geri gönderir: dosya yok, dosya
ayrıştırılamıyor, düzenleme uygulanmadı, komut başarısız oldu, bağlantı 404 döndü. Tahmine dayanan kontroller (istek
cümlesinden regex ile anlam çıkarma, yazı tipinden başlık sayma, "şu kelime geçtiyse araştırma istenmiştir") modele not
göndermez. Bunlar en fazla kullanıcının gördüğü adım ayrıntısında bilgi olarak kalır. Uygulamanın kendisi düzeltebildiği
bir şeyi (todo kapatma, dosya yolu bulma) sessizce kendi düzeltir.

## Canlı test sonuçları (nemotron-3-ultra-550b, Tam erişim)

| Görev | Süre | Sonuç |
|---|---|---|
| guidexy.com araştır → PDF | 280 sn | Tek make_doc, PASS; arama sitenin kendi sayfalarını okudu; todo canlı; bağlam başlığı = parçaların toplamı |
| Donanım raporu → PDF | 532 sn | Tek make_doc, PASS; hardware_info tekrar yok; "9 sayfa" doğru. 102 sn sağlayıcı kopması kendiliğinden toparlandı |
| PDF + Word, ardından "Her şey doğru, bu haliyle bitir." | ~25 dk, elle durduruldu | İki belge ve tam cevap hazırdı. Onaydan sonra model yeniden çağrıldı; sağlayıcı 3 kez 300'er sn hiç cevap vermedi, 4. deneme sürerken görev durduruldu |

Bulunan ve düzeltilen: model cevapta "16 sayfalık" yazdı, dosya 8 sayfa. Sayfa sayısı artık make_doc'un okuduğu
gerçek sayıyla karşılaştırılıyor; not "belgeyi yeniden üretme, yalnız cevabı düzelt" diyor.

## A. Belge üretimi (make_doc / doc_check) — en çok yük buradan

- [x] **Sorun 1: İstek cümlesinden çıkarılan şartlar FAILED üretiyor.** `parse_request` isteğin içindeki tırnaklı
  ifadeleri regex ile başlık, içerik, yasak kelime ve sayfa sayısı şartına çeviriyor. TITLE_MISSING, HEADING_MISSING,
  HEADING_NOT_STYLED, HEADING_ORDER, CONTENT_MISSING, FORBIDDEN_PRESENT, WORDS_TOO_FEW/MANY ve COUNT_PAGES "error"
  seviyesinde. Tahmin yanlışsa belge FAILED oluyor, model "NOT AS ASKED" notuyla yeniden üretiyor, görev
  "Tamamlanmadı" ile kapanıyor.
  **Çözüm 1:** Bu kodlar "error" olmayacak, modele not gitmeyecek. Yalnız kullanıcının adım ayrıntısında "isteğe göre
  kontrol" satırı olarak görünecek. Sayı şartları (en az N sayfa/kelime) yalnız sayı istekte açıkça yazıldıysa ve fark
  büyükse (%30 üstü) cevaba tek satır bilgi olarak eklenecek; yeniden üretim istenmeyecek.

- [x] **Sorun 2: Geri okunan dosyaya dayanan tahmini kontroller.** HEADING_LOST (PDF'te başlık yazı boyutundan
  tahmin ediliyor), CONTENT_LOST (4'lü kelime parçalarıyla karşılaştırma), TABLES_LOST, TEMPLATE_NOT_APPLIED
  dönüştürücünün kusurunu modelin kusuru gibi gösteriyor. Model metni doğru yazmış oluyor ama yine de
  uğraştırılıyor.
  **Çözüm 2:** Hepsi modele gitmeyecek. Dönüştürücü kaynaklı farklar uygulamanın hata günlüğüne yazılacak; bu bizim
  düzelteceğimiz bir hata, modelin değil. Modelin gördüğü tek belge hatası: dosya oluşmadı ya da açılamıyor.

- [x] **Sorun 3: make_doc sonucu çok uzun ve modele iş çıkarıyor.** Her sonuçta "Read back from the file: N sayfa,
  kelime, başlıklar listesi…; Verification: …; N image(s)…; Source text: … (to change the document: edit_file it,
  then make_doc source=…)" var. Model bunu "kontrol etmem gereken bir şey" diye okuyor.
  **Çözüm 3:** Sonuç tek satıra inecek: "guidexy-rapor.pdf oluşturuldu (8 sayfa, 166 KB)." Kaynak dosya yolu yalnız
  kullanıcı belgeyi değiştirmek isterse gerekir; bu durumda workmem zaten gösteriyor.

- [x] **Sorun 4: Uyarı notları modele geri dönüyor.** "WARNING: N figures appear in NO source…", "counts that
  differ from software_info…", "looks like a placeholder…", "Notes (no action needed)…" notları modeli kaynakları
  yeniden okumaya ya da belgeyi yeniden üretmeye itiyor. Sayı eşleştirmesi biçim farklarında (18.475 / 18475,
  yuvarlama) yanılabiliyor.
  **Çözüm 4:** Bu notlar kaldırılacak. Kaybolan resim notu kalacak; o ölçülmüş bir olgu (dosya yok). Uydurma sayı
  şüphesi yalnız cevapta, tek satır olarak kullanıcıya gösterilecek, modele gönderilmeyecek.

- [x] **Sorun 5: Ret eden ön kontroller.** Make_doc yazmadan önce belgeyi reddedebiliyor: şablon adı başlık olmuş,
  aynı paragraf 3 kez tekrarlanmış, yer tutucu var, 12 kelimeden az. Ret, modelin bütün içeriği yeniden yazması
  demek; uzun belgede dakikalar sürüyor.
  **Çözüm 5:** Yalnız "12 kelimeden az" (içerik gerçekten yok) ve açık yer tutucu (`{{title}}`, `[İçerik buraya]`,
  `lorem ipsum dolor`) reddedilecek. Şablon başlığı ve tekrar eden paragraf reddedilmeyecek; belge yazılacak.

- [x] **Sorun 6: "Kötü yeni sürüm eski iyi dosyanın yerine geçmez" kuralı döngü doğuruyor.** `keep_old`: önceki
  derleme PASS iken yeni derleme FAILED olursa dosya yazılmıyor ve "Not written" dönüyor. Model düzeltmeye
  uğraşıyor, Sorun 1–2 yüzünden de yine FAILED alıyor.
  **Çözüm 6:** Sorun 1–2 kalkınca FAILED yalnız dosya açılamadığında olacak. Bu kural da yalnız o durumda geçerli
  kalacak.

- [x] **Sorun 7: Döngü frenleri üst üste binmiş.** REPAIR_LIMIT (aynı bulgu 3 kez), aynı metin sayacı
  (doc_text_builds), aynı içerik özeti (digest) ve orkestratördeki "aynı açıklama" ile "aynı çağrı" frenleri aynı işi
  yapıyor. Hepsi kontrollerin yarattığı döngüye karşı eklenmişti.
  **Çözüm 7:** Sorun 1–6'dan sonra belge döngüsü kaynağı kalmıyor. REPAIR_LIMIT ve doc_text_builds kaldırılacak;
  genel "aynı çağrı 3 kez" freni yeterli.

- [x] **Sorun 8: Şablon aracı her belge işinde modele gidiyor.** `doc_template` (453 token) belge grubuyla her istekte
  gönderiliyor. make_doc'un `template` alanı da "doc_template action=list returns the registered IDs" diyor. Model
  şablon seçmeye ya da listelemeye yöneliyor; kullanıcının "yok şu şablonu seç" şikâyeti bu.
  **Çözüm 8:** doc_template yalnız kullanıcı şablon istediğinde (şablon çipi, "şablon" kelimesi, Template Creator)
  gönderilecek. make_doc açıklamasındaki şablon cümlesi kaldırılacak. Kullanıcı arayüzden şablon seçtiyse uygulama
  onu kendisi uygular (bu zaten var).

- [x] **Sorun 9: make_doc açıklaması kontrol sürecini anlatıyor.** 424 tokenlık açıklamanın üçte biri "her derleme
  doğrulanır, geri okunur, PASS/PARTIAL/FAILED/UNVERIFIED…". Model bu yüzden sonucu kontrol etmeye ya da ekran
  görüntüsü almaya çalışıyor.
  **Çözüm 9:** Açıklama yaklaşık 150 tokena inecek: ne verilecek (tam metin ya da source=), biçimler, hazır bileşenler.
  Doğrulamadan söz edilmeyecek.

- [x] **Sorun 10: docs skill'i 1.783 token.** Şablon, bileşen, PowerPoint, xlsx ve onarım kuralları tek dosyada; bir PDF
  isteğinde hepsi yükleniyor.
  **Çözüm 10:** Skill ~500 tokena inecek: biçim seçimi, gerçek veri, Markdown + hazır bileşenler. PowerPoint/xlsx
  ayrıntısı yalnız o biçim istendiğinde eklenecek. Onarım maddesi (8. madde) tamamen kalkacak.

## B. Orkestratörün modele gönderdiği notlar (30 dal)

- [x] **Sorun 11: Onay mesajından sonra model yeniden çağrılıyor (canlı testte bulundu).** İki belge ve tam cevap
  hazırken "Her şey doğru, bu haliyle bitir." geldi. Uygulama bunu yeni bir model turu olarak gönderdi; sağlayıcı üç
  kez 300'er sn cevap vermedi ve görev ~25 dakika sonra elle durduruldu. Yapılmış iş tamamdı; bu süre tamamen boşa.
  **Çözüm 11:** Onay ya da "bitir" mesajı geldiğinde tam bir cevap varsa (kept_answers ya da son cevap) görev o cevapla
  hemen kapanacak; modele yeni istek gitmeyecek.

- [x] **Sorun 12: İstek kelimelerine bakan tahmini notlar.** Aşağıdakiler isteğin ya da cevabın içindeki kelimelere
  (regex) bakıyor ve modeli işini yapmış olsa bile geri gönderebiliyor:
  `research` (cevap hafızadan), `source` (kaynaklı ajan), `unread` (dosya okunmadı), `visual` (grafik istendi ama
  belgede 0 resim), `calc` (hesap), `method` (yöntem farkı), `tests_not_run`, `verify` (tarayıcıda açılmadı),
  `interact` (tıklanmadı), `looked` (sayfa açılmadı), `data` (hesap verisi), `repeat` (önceki cevabın tekrarı).
  Her model farklı çalışıyor; aynı kelime kalıbı birinde işe yarıyor, ötekini döngüye sokuyor.
  **Çözüm 12:** Bu 12 not kaldırılacak. Kalacaklar ölçülmüş olgular: (a) yalnız duyuru yazıp araç çağırmadı, (b)
  kodu cevaba yazdı ama dosyaya yazmadı, (c) istenen dosya diskte yok, (d) yazılan dosya ayrıştırılamıyor, (e) son
  komut başarısız ve sonra düzeltilmedi, (f) düzenleme uygulanmadı, (g) atıf yapılan bağlantı 404/410/DNS, (h) cevap
  çıktı sınırında kesildi, (i) aynı çağrılar 3 kez, (j) araç sistem sayılarıyla çelişen sayı (disk, sayfa). Toplam
  bütçe görev başına 2 not.

- [x] **Sorun 13: Açık todo notu.** "Open items: …" notu modeli todo listesini güncellemeye çağırıyor. Model de bütün
  bir turu yalnız listeyi işaretlemeye harcıyor (bookkeeping_turns).
  **Çözüm 13:** Uygulama todo'yu araç sonuçlarından kendisi işaretliyor; cevap geldiğinde açık maddeleri kendisi
  kapatacak. Not tamamen kalkacak.

- [x] **Sorun 14: "Tamamlanmadı" bloğu.** status_block belge, tarayıcı ve todo kontrollerinden "⚠️ Tamamlanmadı"
  ekliyor. Sorun 1–2 kalkınca kaynakların çoğu da kalkıyor.
  **Çözüm 14:** Blok yalnız Sorun 12'de kalan kesin olgulardan biri açık kaldıysa eklenecek.

- [x] **Sorun 15: Aşama süresi notları (App Factory).** "Bu aşama N dakika sürdü, bitir ve geç" ve "uygulama sonraki
  aşamaya geçti" notları sabit dakika payına göre işliyor; yavaş yerel modelde her aşamayı yarıda kesiyor.
  **Çözüm 15:** Pay modelin ölçülmüş hızına göre ayarlanacak (token/sn kaydı zaten var); sabit dakika kalkacak.

## C. Diğer araçların sonuç notları

- [x] **Sorun 16: Doğrulama uyarıları her araç sonucuna ekleniyor.** `Result.line()`: PARTIAL (yalnız uyarı)
  sonuçlar da "Verification PARTIAL - …" satırı olarak modele gidiyor. Örnekler: çıkış kodu 0 olan bir çalıştırmada
  hata metni, tarayıcı konsol uyarıları, başarısız istekler (favicon 404 gibi). Model bunların peşine düşüyor.
  **Çözüm 16:** Modele yalnız FAILED satırı gidecek. Uyarılar adım ayrıntısında kullanıcıya görünecek.

- [x] **Sorun 17: Görevin kendi sitesi dışındaki tarayıcı sonuçları.** Bu turda open_checks'ten çıkarıldı (Bulgu 34).
  Ancak "Verification PARTIAL" satırı hâlâ başka sitelerde de araç sonucuna ekleniyor.
  **Çözüm 17:** Sorun 16 ile kalkacak: dış sitede uyarı da modele gitmeyecek.

- [x] **Sorun 18: Çok uzun araç açıklamaları.** Her istekte giden araç açıklamaları ~8.000 token. En büyükleri:
  edit_video 910, doc_template 453, make_doc 424, text_to_speech 369, mobile_env 319, todo 286, need_tools 284, wsl_env
  271, google 261. Yalnız ilgili gruplar gidiyor, ama bir grup açıldığında bu uzun metinler her turda yeniden
  gönderiliyor. Yavaş yerel modelde ön işleme süresi uzuyor.
  **Çözüm 18:** Her açıklama "ne yapar + zorunlu alanlar" düzeyine (≤150 token) inecek. Ayrıntılı kullanım, ilgili
  skill ya da aracın hata mesajı içinde (ihtiyaç anında) verilecek.

- [x] **Sorun 19: Üst üste başarısızlık notu.** "N tool calls in a row failed: you are stuck…" (tooling). Ret eden
  kontroller (Sorun 5) de başarısızlık sayılınca model "takıldın" notu alıyor.
  **Çözüm 19:** Uygulamanın kendi retleri ("Not run again", "Skipped", "Refused", şablon/yer tutucu retleri) sayaca
  girmeyecek.

## D. Hız ve kararlılık

- [x] **Sorun 20: İlk token için 300 sn bekleme, sınırsız tekrar.** Sağlayıcı cevap vermezse uygulama 300 sn
  bekliyor, sonra aynı isteği yeniden gönderip yine 300 sn bekliyor. Yönlendirme testinde 3 × 300 sn sonra 4. deneme
  başladı; görev kendiliğinden hiç bitmeyecekti.
  **Çözüm 20:** İkinci deneme kısa sürede (ör. 90 sn) kesilecek; ayarlıysa yedek modele geçilecek. Sağlayıcının
  ölçülmüş ilk token süresi (model_stats) zaten var; bekleme süresi buna göre ayarlanacak (ör. ölçülen p95 × 3).

## Uygulama sırası (önerilen)

1. Sorun 11, 20 — boşa bekleme (en çok zaman kaybı).
2. Sorun 1–7 — belge kontrollerinin sadeleşmesi.
3. Sorun 12–14, 16, 17, 19 — notların kesin olgulara inmesi.
4. Sorun 8–10, 18 — istem ve araç açıklamalarının kısalması.
5. Sorun 15 — App Factory aşama süresi: sabit 12/25 dakika yerine ölçülen hıza göre.

Not: `llm/families.py` de incelendi. Yalnız sağlayıcı belgelerinden gelen protokol bilgisi tutuyor (araç çağrısı
biçimi, düşünme anahtarı, sıcaklık önerisi); modelin davranışına dair tahmin yok. Değişiklik gerekmiyor.
6. Ardından aynı üç görev ve bir kod görevi, iki farklı modelle (550B + EVREN auto) yeniden denenecek.

## Uygulama durumu (2026-12-09)

Sorun 1–20 önerilen sırayla uygulandı ve [x] olarak işaretlendi. Kullanıcı isteğiyle **test yapılmadı**: canlı test
ve pytest çalıştırılmadı. Yalnızca söz dizimi, ruff (tanımsız/kullanılmayan ad) ve uygulama import kontrolü yapıldı;
hepsi temiz.

- Ölçülen araç açıklaması toplamı 7.198 → 5.335 token. Kalan en büyükler 150–175 token arası (edit_video, run, team).
- docs becerisi 470 token. Video ayrıntıları video-studio becerisine taşındı.
- ~~Kaldırılan notları ve kontrolleri bekleyen eski birim testleri artık başarısız olacak.~~ **Güncellendi (2026-12-09
  gece, test çalıştırılmadı):** eski davranışı bekleyen testler yeni sözleşmeye göre yeniden yazıldı. Hangi testlerin
  etkilendiği statik taramayla bulundu: test dosyalarının içe aktardığı her adın hâlâ var olduğu (eksik ad yok) ve
  testlerin kaynak kodda aradığı metinlerin hâlâ geçtiği kontrol edildi.

  | Test dosyası | Eski beklenti | Yeni beklenti (Sorun) |
  |---|---|---|
  | `tests/test_doc_engine.py` | HEADING_MISSING / CONTENT_LOST → FAILED, `error` | PARTIAL, `warning` (1, 2) |
  | `tests/test_doc_engine.py` | FORMULA_UNCACHED, PDF_NO_TEXT, CHECK_TIMEOUT → UNVERIFIED | PARTIAL: okunabilen dosyada uyarı (1, 2) |
  | `tests/test_doc_engine.py` | Eksik başlıklı yeni sürüm eski iyi dosyanın yerine geçmez | Yalnız açılamayan (bozuk) dosya eskisini korur; okunabilen her sürüm yazılır. Bozuk üretim artık sahte üreticiyle zorlanıyor (6) |
  | `tests/test_doc_engine.py` | Yeni dosya FAILED, "NOT AS ASKED", `problems` dolu | PARTIAL, "NOT AS ASKED" yok, `problems == []` (1, 3) |
  | `tests/test_doc_engine.py` | Aynı üretim 3. kezde REPAIR_LIMIT | Sınır yok; üç üretim de yazılıyor, genel "aynı çağrı 3 kez" freni yeterli (7) |
  | `tests/test_stabilization_make_doc.py` | Sonuçta "Read back from the file:" ve başlık listesi | Tek satır: `generated docs/report.docx (…)`; ayrıntılar adımın verisinde (3) |
  | `tests/test_stabilization_make_doc.py` | Eksik bölümlerde "NOT AS ASKED" | Bulgular `verification` verisinde uyarı; yalnız %30'dan fazla sapan sayı "note for the answer" satırı (1) |
  | `tests/test_verification_engine.py` | COUNT_PAGES → FAILED, PAGES_ESTIMATED → UNVERIFIED | İkisi de PARTIAL (1) |
  | `tests/test_evren_run_1206.py` | `tests_nudged` notu ve `ai_note_tests_not_run` anahtarı var | İkisi de kaldırıldı; test artık yokluğunu doğruluyor (12) |
  | `tests/test_round_1121.py` | docs skill'i ve make_doc `doc_template`'i getiriyor | Getirmiyor; doc_template yalnız şablon istendiğinde (8) |
  | `tests/e2e/mock_llm.py`, `run_e2e.py` | P0DOC "Verification: PASS" metnini bekliyor; HELDANS "test et" notuna dayanıyor; "Checked on disk" metni | `generated report.pdf/.docx` satırı; HELDANS ölçülmüş olguya (uygulanmayan düzenleme) dayanıyor; not metni "looked on disk and did not find" (3, 12) |

  Dokunulmayanlar: `tests/test_p0_docs_tools.py` (`_structure` ham bulguları üretiyor, yumuşatma `verify` içinde) ve
  `test_audit_lists.py` (`doc_template` yetenek haritasında duruyor). Bu testler değişiklikten etkilenmiyor.
  ~~**Doğrulanmadı:** pytest ve e2e çalıştırılmadı.~~ ✅ Nihai plan uygulandıktan sonra çalıştırıldı: pytest 1072/1072, e2e 58/58 geçti (bkz. `NIHAI_DUZELTME_PLANI_2026-12-09.md`).
- Sıradaki adım: 6. maddedeki yeniden deneme. Aynı üç görev ve bir kod görevi, 550B + EVREN auto ile çalıştırılacak.
- Nihai düzeltme planı: `docs/NIHAI_DUZELTME_PLANI_2026-12-09.md`.