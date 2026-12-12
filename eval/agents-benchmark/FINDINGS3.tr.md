# Bulgular 3: NVIDIA'da 3. tur (2026-12-12), motor denetimi

[English](FINDINGS3.md)

Koşu: `runs/2026-12-12_0043_r3-nvidia` (`r3` paketi, 20 görev, 5 ajan sırayla, Nemotron 3.5 Super 120B ve Nemotron 3
Ultra 550B, 200 koşu). Kaynaklar: `results/*/*/en/*.json` (denetimler, adımlar, proxy istekleri), `traces/ai-iq-300`
(AI IQ turları ve adımları), çalışma alanı zip'leri, motor kaynak kodu. Bu denetim için uygulama kodu değiştirilmedi.
Anahtarlar buraya yazılmadı.

Sınıflar: **Motor**, **Model**, **Sağlayıcı**, **Ortam**, **Benchmark**, **Ölçüm**. Durum: **DOĞRULANDI** (ham veriden
ya da kaynaktan kanıtlandı), **İNCELE** (neden kanıtlanmadı).

Üzeri çizili maddeler (~~böyle~~) 2026-12-12'de canlı test yapılmadan kodda uygulandı; §15'teki ölçütleri hâlâ
ölçülecek. Açık: F05b ve F11 (istek yakalaması gerekiyor), G2 (değişiklik gerekmiyor).

## 1. Denetim özeti

- AI IQ 300 iki modelde de önde (ortalama puan, token, süre, istek). 550B'deki fark şişkin: AI IQ'nun kendi anahtarı
  vardı, dört rakip iki anahtarı paylaştı ve 1.888 hız sınırına takıldı. Cline'ın 20 koşusundan 11'i yalnızca 429
  hatasıyla bitti. 120B karşılaştırmasında hiç 429 yok ve temiz.
- Üç motor bulgusu kanıtlandı: adım sınırına gelen koşu hiç cevap vermeden bitiyor (F01); kasıtlı bir hata testi
  başarısız komut sayılıyor, modeli hata ayıklama moduna sokuyor, tek "yumuşak" notu harcıyor ve böylece ruff tutmasını
  engelliyor (G1, r_cron başarısızlığının nedeni); bulutta geçmiş, pencerenin %4'ündeyken bile her turda kısaltılıyor ve
  bu istem önbelleğini bozuyor (F05).
- Başarısız denetimlerin çoğu görevlerin kendi kurallarındaki model hataları (eşitlik sırası, düz karakter
  karşılaştırması, PyPI ilk yükleme yılı) ve bu makinenin ortam tuzakları (Java'da Türkçe yerel ayar, mbstring'siz PHP).
  Bunlar için motor değişikliği önerilmiyor.
- Bir benchmark ifade sorunu: İngilizce h_md_report istemi "the first one on ties", Türkçesi "eşitlikte ilk görülen"
  diyor. 550B'de AI IQ ve üç rakip bunu geçemedi.
- İstekteki maddelerin yeri: F01 ve F04 → F01; F02 → §6; F03 → §7'deki tablo; F05 → F05, F05b, §9; F06 → §5 ve G1;
  F07–F10 → §5; F11 → F11; F12–F13 → §6; F14–F15 → F14, F06a; F16 → G1; F17–F19 → §7; F20 → §11.

## 2. Ham veriden yeniden hesaplanan toplamlar

200 koşunun hepsi var (ajan ve model başına 20). İstekteki başlangıç tablosu doğru; yeniden hesaplandı:

| İki model | AI IQ 300 | Cline | OpenCode | Roo Code | Continue |
|---|---:|---:|---:|---:|---:|
| Ortalama puan | 92.25 | 73.60 | 74.95 | 82.55 | 81.60 |
| Tam başarılı | 34/40 | 27/40 | 23/40 | 34/40 | 28/40 |
| Bütün denetimler (kalite dahil) | 33/40 | 26/40 | 20/40 | 26/40 | 21/40 |
| Toplam token | 8,080,850 | 20,774,331 | 9,627,874 | 14,591,474 | 12,555,181 |
| Toplam süre | 62.5 dk | 102.9 dk | 86.8 dk | 104.5 dk | 97.7 dk |
| İstek | 529 | 851 | 887 | 1,034 | 1,819 |

Token ekonomisi dökümü (proxy kayıtları):

| Model · ajan | Girdi | Önbellekten | Taze | Hız sınırı (429) | İlk istek (medyan) | İstek başına girdi (medyan) |
|---|---:|---:|---:|---:|---:|---:|
| 120B AI IQ | 2,308,045 | 68% | 729,741 | 0 | 9.2K | 13.1K |
| 120B Cline | 15,174,406 | 91% | 1,364,246 | 0 | 6.8K | 26.7K |
| 120B OpenCode | 3,402,393 | 79% | 714,073 | 0 | 0.6K* | 11.5K |
| 120B Roo Code | 6,710,563 | 83% | 1,130,131 | 0 | 9.5K | 15.7K |
| 120B Continue | 2,179,466 | 65% | 752,922 | 0 | 2.7K | 5.5K |
| 550B AI IQ | 5,506,913 | 77% | 1,280,737 | 22 | 9.2K | 14.3K |
| 550B Cline | 5,129,269 | 80% | 1,008,309 | 115 | 6.8K | 13.5K |
| 550B OpenCode | 5,907,542 | 81% | 1,128,982 | 249 | 0.6K* | 11.5K |
| 550B Roo Code | 7,536,545 | 84% | 1,188,513 | 356 | 9.6K | 16.1K |
| 550B Continue | 10,116,709 | 87% | 1,304,869 | 1,168 | 2.7K | 8.9K |

\* OpenCode'un ilk isteği kısa bir başlık isteği; ilk iş isteği daha büyük.

## 3. Sayısal ve yöntemsel tutarsızlıklar

- [x] ~~**M3-1 — 550B sıralaması ajan kalitesiyle anahtar yükünü karıştırıyor.**~~ Çözüm: sonraki turda her ajana kendi
  anahtarı (ya da hepsi tek anahtarı paylaşır); rapor anahtar başına 429'ları gösterir.
  - **Yapıldı (henüz canlı test edilmedi):** `build_report.py` `env_line()`: Ortam satırı API anahtarı başına hız sınırlarını gösteriyor; çalıştırıcının `AGB_KEY_<AJAN>` ayarı zaten her ajana kendi anahtarını veriyor.
- [x] ~~**M3-2 — Ölçülemeyen tek adım bütün sütunu gizliyor.**~~ OpenCode 120B, 1 koşudaki 1 adımın durumu olmadığı için "—"
  gösteriyor; diğer 19 koşuda 61 ölçülmüş hata var. Çözüm: "—" yerine "≥61 (1 koşu ölçülmedi)" göster.
  - **Yapıldı (henüz canlı test edilmedi):** `build_report.py` `partial()`: yalnızca bazı koşular ölçülmediğinde "—" yerine "≥N (k ölçülmedi)".
- [x] ~~**M3-3 — "Başarısız komut" kasıtlı hata testlerini de sayıyor.**~~ Bütün ajanlar hata durumlarını dener (çıkış 1 / 2
  istenen davranıştır); bunlar başarısız sayılıyor. Çözüm: raporda sütunun adı "sıfır olmayan çıkış" olsun, §7'deki
  sınıf dökümü kalsın.
  - **Yapıldı (henüz canlı test edilmedi):** `build_report.py`: sütunun adı "Sıfır olmayan çıkışlı komut"; tanımı hata durumu testlerinin dahil olduğunu söylüyor.
- [x] ~~**M3-4 — Ortam satırı tek tarih gösteriyor (08:30, bitiş).**~~ Çözüm: başlangıç ve bitişi göster.
  - **Yapıldı (henüz canlı test edilmedi):** `build_report.py` `env_line()`: tarih ilk ve son koşuyu gösteriyor (başlangıç – bitiş).

## 4. Doğrulanmış motor bulguları

- [x] ~~**F01 — Adım sınırına gelen koşu cevapsız bitiyor (Kritik, Motor + Model, DOĞRULANDI).**~~
  - Kanıt: 550B h_long_booking, 21/21 denetim, puan 38.9 (yarıya indi: bitmedi), 1,641,456 token, 61 istek, 7.2 dk.
    Dört ürün modülü 4–7. adımlarda yazıldı ve bir daha değişmedi. 9. istekten sonra 61 isteğin 52'si ve 1,620,929
    girdi tokeninin 1,523,461'i (%94) modelin kendi test dosyasına (16 düzenleme), o test dosyasında ruff'a (4 hata,
    import sırası `--fix`'ten önce 4 kez elle düzeltildi) ve elle CLI denemelerine gitti. Koşu 60 adımda bitti; cevap
    uygulamanın "adım sınırı" metni, modelin yazdığı cevap yok.
  - Neden: `max_iterations` sert bir durdurma (orchestrator.py:1214–1218, 2829–2834). Görev bütçesi yolu araçları kapatıp
    son cevabı ister (orchestrator.py:1222–1232); adım sınırı yolu istemez.
  - Çözüm: `max_iterations`'tan iki adım önce görev bütçesi yolunu kullan: araçlar kapalı, "yapılanı ve kalanı söyle".
    Sınırın kendisi yükseltilmez.
  - Ölçüt: hiçbir koşu model cevabı olmadan "budget" ile bitmez; 550B h_long_booking 21/21 ile kendisi biter; başka
    hiçbir görev denetim kaybetmez.
  - **Yapıldı (henüz canlı test edilmedi):** `orchestrator.py` (tur döngüsü): `max_iterations`'tan iki adım önce araçlar kapanıyor ve modelden son cevap isteniyor (`closed_by: step_limit`, `languages/en.json`, `tr.json` içinde `ai_note_step_limit` notu); bitmemiş sonuç yine "budget" ile biter.

- [x] ~~**G1 — Kasıtlı hata testi başarısızlık sayılıyor ve ruff tutmasını engelliyor (Yüksek, Motor, DOĞRULANDI).**~~
  - Kanıt: 550B r_cron. Son komut `python cronexpr.py "invalid" …` idi; mesajla 2 koduyla çıktı, görevin istediği de
    buydu. Motor bunu çözülmemiş hata saydı: hata ayıklama turu #5, "son komut başarısız" notu gönderildi
    (`unresolved_asked`, orchestrator.py:2354–2359) ve cevaba "⚠️ Son komut hâlâ başarısız" eklendi
    (`open_warning: unresolved`). Bu not tek yumuşak not bütçesini harcadı (`nudge_ok`, orchestrator.py:815–821), bu yüzden
    B904 için R2b tutması (orchestrator.py:2435–2454, `nudge_ok("soft")`) çalışamadı. Üç B904 satırı teslim edildi ve
    "ruff clean" başarısız oldu; oysa her yazmadaki toparlama satırı onları 4 kez söylemişti.
  - Aynı desen: 550B h_java_roman 7 kasıtlı hata testi, r_units 3, h_js_wordfreq 1, r_cron 1 (57 başarısız çağrının 12'si).
  - Çözüm:
    - Çıktısı kısa ve denetimli bir mesaj olan (traceback yok, çıkış 1 ya da 2) ve cevabın bu çıkışı beklenen diye
      bildirdiği sıfır olmayan çıkış "çözülmemiş" değildir: hata ayıklama turu yok, uyarı yok.
    - R2b tutması "temel" not olur (derlenmeyen dosya gibi kesin ve uygulanabilir), başka bir not onu engelleyemez.
  - Ölçüt: 550B r_cron "ruff clean"i geçer; son komutu bildirilmiş bir hata testi olan hiçbir cevapta "hâlâ başarısız"
    uyarısı olmaz; böyle test olmayan görevlerde fazladan istek olmaz.
  - **Yapıldı (henüz canlı test edilmedi):** `orchestrator.py` `controlled_exit()`: çıkış 1/2, kısa mesaj, çökme yok, denetleyici ya da test çalıştırıcısı değil, son yazmadan beri temiz çalışmış bir program = hata durumu çalışıyor: hata ayıklama turu yok, "hâlâ başarısız" tutması ya da uyarısı yok. R2b tutması `nudge_ok("essential")` kullanıyor.

- [x] ~~**F05 — Bulutta geçmiş her turda kısaltılıyor ve bu istem önbelleğini bozuyor (Yüksek, Motor,
  DOĞRULANDI).**~~
  - Kanıt: `if (not t_info["local"] or pre_est > budget * …) and shrink_old_steps(…)` (orchestrator.py:1502): bulut
    modelinde kısaltma, doluluk ne olursa olsun her turda çalışıyor. Nemotron penceresi 1M token (router.py:24);
    en uzun görev olan 550B h_long_booking en çok 41K'ya çıktı (%4).
  - İstemi turlar arasında kısalan tek ajan AI IQ: 120B'de 27, 550B'de 34 kez (bütün rakipler 0–1). Her turun eklediğinin
    ötesinde okuduğu taze girdi 100,342 (120B) ve 225,373 (550B) token; rakiplerde 12–50K.
  - NVIDIA 4,384 tokenlik bloklarla önbellekliyor (h_long_booking: önbellekten 8,768, 13,152, 17,536 …); her kısaltma
    değişiklikten sonraki bütün blokları düşürüyor.
  - Çözüm: bulutta yalnızca bağlam baskısı altında kısalt (yereldeki kural: `pre_est` bütçenin bir payının üstünde), her
    turda değil. Tur içinde başka hiçbir şey değişmez.
  - Ölçüt (120B ve 550B, aynı 20 görev): taze girdi daha düşük; toplam girdi en çok %10 fazla; denetim kaybı yok; süre
    uzamaz.
  - **Yapıldı (henüz canlı test edilmedi):** `orchestrator.py`: bulutta eski adımlar yalnızca bir isteğin
    taşıyabileceğinin yarısı aşılınca kısaltılıyor (`min(budget, pencere / istek sınırı)`); yerel değişmedi.

- [x] ~~**F05b — Görev ortasında bütün istemin önbelleği kaçıyor (Orta, Motor, İNCELE).**~~
  - Kanıt: AI IQ'nun ilkinden sonraki 11 (120B) ve 16 (550B) isteğinde önbellekten 0 token geldi. h_long_booking 550B
    16, 20, 24, 31. turlar: önbellekten 0; üçü bir kısaltmanın hemen ardından. Rakipler de hiç kısaltma yapmadan böyle
    istekler alıyor (Cline 9 / 12, Continue 9 / 13, Roo Code 4 / 0); bunun bir kısmı sağlayıcının önbelleği.
  - Çözüm: böyle bir turun etrafındaki iki ardışık isteği yakala (`AGB_CAPTURE`) ve ilk 4,384 tokenin farklı olup
    olmadığına bak; farklıysa değişen kısmı istemin sonuna taşı.
  - Ölçüt: bir görevde ilkinden sonra, model değişimi dışında önbelleği 0 olan istek yok.
  - **Kapandı - istem değil, sağlayıcının önbelleği (iki denetimde ölçüldü, 760 istek):** görevin ilkinden sonraki 760
    başarılı isteğin 59'unda önbellekten 0 token geldi (120B 17, 550B 42); ıskalamanın iki yanında sistem isteminin
    imzası aynı. Önbellekli bir isteğin ardından gelen ıskalamalarda, ıskalamadan sonraki istek 29 durumun 23'ünde ESKİ
    öneki önbellekten yeniden okuyor (önek bozulmamıştı); 5'i arka arkaya ikinci ıskalama, 1'i bir kısaltma grubunun
    ardından. Iskalamalar beklemelerin ardından gelmiyor (medyan aralık 0.6 sn; hiçbiri 28 sn'yi geçmiyor). İstekte
    taşınacak bir şey yok; motorun tek payı kısaltma grupları (bkz. L4).

- [x] ~~**F11 — İlk istek 9–13K token, Continue'nunki 2.7K (Orta, Motor, İNCELE; eski X7).**~~
  - Kanıt: AI IQ'nun ilk isteği göreve göre 8.9–12.9K (r_rate_limiter 12.9K, h_js_wordfreq 11.7K, r_units 9.0K).
    Continue her görevde 2.6–2.7K. Küçük görevlerde Continue aynı denetimlerle AI IQ'nun tokenlerinin üçte biri ile
    yarısı arasında harcadı: r_ini_json 23K'ya 51K, r_rate_limiter 28K'ya 111K, h_js_wordfreq 11K'ya 146K (120B). X7'deki
    120B/550B farkı (9.1K'ya 5.3K) kalmadı: ikisi de artık 9.2K.
  - Çözüm: bir yakalamadan ilk isteğin neler taşıdığını (araçlar, beceriler, bellek, ortam) ve neden göreve göre
    büyüdüğünü listele; ölçülmüş bir görevin ihtiyaç duyduğu hiçbir şeyi çıkarma. Yeni modül yok: `need_tools`, `lean`,
    `use_skill` zaten var.
  - Ölçüt: L1–L2 görevlerinde daha küçük ilk istek, fazladan gidiş-dönüş yok, denetim kaybı yok.
  - **Yapıldı (çevrimdışı ölçüldü, henüz canlı koşuda değil):** bir bulut kodlama görevinin ilk isteği, uygulamanın
    kendi `_system_prompt`'u ile kuruldu (geçici veri klasörü): sistem istemi 5,331 token + yerel araç tanımları 2,796 =
    ~8.1K (koşular da 8.1K gösteriyor, yani gizli bir şey yok). En büyük parçalar: çalışma kuralları 1,631, beceri
    listesi 982, yetenek haritası 926, kimlik 529, bu bilgisayar 437. Beceri açıklamaları artık 160 değil 100 karakterde
    kesiliyor (`prompting.py`): 982 → ~720 token. İlk 4,684 token her görevde aynı (ilk fark çalışma klasörü); görevler
    arasında önbellek tutan bir sağlayıcı bunları önbellekten okuyor (2. denetimde 550B 20 ilk isteğin 6'sında okudu).
    Gerisi bilerek kalıyor: Continue'nun 2.7K'sında AI IQ görevlerinin kullandığı beceriler, yetenek haritası ve işletim
    sistemi satırı yok.

- [x] ~~**G2 — Motorun kendi kısaltma işareti bir dosyaya kopyalandı (Düşük, Motor, DOĞRULANDI).**~~
  - Kanıt: 120B h_php_register: metni "[older step shortened: file body (1720 characters) is on disk …]" içerdiği için
    `write_file` reddedildi; bir çağrı boşa gitti. Koruma (registry.py:350) çalıştı.
  - Çözüm: şimdilik gerek yok; F05 işareti seyrekleştirir. Sonraki koşuda izle.
  - **Kapandı (80 koşuda izlendi):** iki canlı denetimde de hiçbir yazma işareti içermedi ve bu yüzden reddedilmedi.

- [x] ~~**G3 — Güvenli düzeltmesi olan ruff hataları elle düzeltiliyor (Düşük, Motor, DOĞRULANDI).**~~
  - Kanıt: 550B h_long_booking: import sırası (I001) 4 kez elle düzenlendi, sonra `ruff check --fix` tek çağrıda çözdü.
  - Çözüm: bir `ruff check` sonucu `[*]` ile düzeltilebilir satırlar listelediğinde sonuca bir satır eklenir: "`ruff check
    --fix` [*] işaretli satırları düzeltir".
  - Ölçüt: sonraki koşuda `[*]` satırı elle tekrar tekrar düzenlenmez.
  - **Yapıldı (henüz canlı test edilmedi):** `orchestrator.py` `note_result()`: `[*]` bulgulu ikinci `ruff` sonucu (`--fix` olmadan) `--fix` ile çalıştırması için tek bir not ekliyor.

## 5. Model hataları (motor değişikliği yok)

- [x] ~~**F06a — h_md_report eşitliği (120B ve 550B).**~~ Kod ölçümleri şehre göre gruplanmış ya da sıralanmış dolaşıyor;
  eşitlikte (İzmir ve Antalya, 36.8) ilk ölçüm değil ilk şehir kazanıyor. 550B: "başka dosyalar" denetimi aynı kuralda
  kalıyor (Alfa 3.0'dan önce Zeta 3.0). İki cevap da "first one on ties" diyor. Çözüm: yok (ifade için F14).
  **Kapandı:** F14'ün ifadesiyle iki model de iki canlı denetimde 7/7 geçti.
- [x] ~~**F08 — h_js_wordfreq 550B.**~~ Kodun kendi yorumu "plain character comparison" diyor, kod `localeCompare`
  kullanıyor; `ıstanbul`, `istanbul`'dan önce geliyor. Continue ve OpenCode da aynı hatayı yaptı. Çözüm: yok.
  **Kapandı (model):** yeni yerel ayar notu (§18, F02) başarısız bir test `ı` / `İ` yazdırdığında da devreye giriyor.
- [x] ~~**F09 — h_php_register 120B.**~~ Bu PHP'de mbstring yok; kod `strlen`'e (bayt) düşüyor, bu yüzden 50 harflik çok
  baytlı ad reddediliyor. Modelin kendi testlerinde çok baytlı ad yoktu. Cline geçti. Sınıf: Model + Ortam.
  **Ortam düzeltildi (§18):** bu PHP artık mbstring'i ve 13 paketle gelen eklentiyi daha, her ajan için yüklüyor.
- [x] ~~**F07 — r_web_pdf_report 550B, Django 2010 yerine 2005.**~~ **Kapandı (model, 2. denetimde tekrarladı).** İstem yılı tanımlıyor: "ilk sürümün PyPI'ye yüklendiği
  yıl". Model PyPI proje sayfalarını okudu (yalnızca FastAPI geçmişi) ve tarihsel 2005'i yazdı. 120B PyPI JSON'unu
  okudu ve 2010 yazdı. Doğrulayıcı PyPI JSON'undaki en eski yüklemeyi kullanıyor: doğru.
- [x] ~~**F10 — 550B daha çok ve daha küçük tur yapıyor.**~~ İki model için aynı aile profili (`nemotron`,
  families.py:188). 550B: cevap başına 0.88 araç çağrısı ve istek başına medyan 85 çıktı tokeni; 120B: 1.17 ve 284.
  Çıktı hızı 70'e karşı 143 token/sn (sağlayıcı). Çözüm: yok; aynı profil doğru. **Kapandı (model / sağlayıcı).**

## 6. Sağlayıcı ve ortam

- [x] ~~**F02 — h_java_roman 550B: 23 başarısız komut.**~~ 16'sı tek bir hata: bu Türkçe Windows'ta yerel ayar verilmeden
  `toUpperCase()`, `i`'yi `İ`'ye (kod 304) çeviriyor; model bunu karakter kodlarından buldu ve `Locale.ROOT` kullandı.
  7'si kasıtlı hata testi (IIII, VV, IC, 0, 4000, -5, argümansız). 550B'de her ajan bedel ödedi: AI IQ 802K token, Cline
  861K, Continue 610K, OpenCode 1.04M, Roo Code 2.19M; Continue ve OpenCode bir denetimi geçemedi. Sınıf: Ortam + Model.
  - Çözüm (genel, motor): ortam bloğu işletim sisteminin yanında sistem yerel ayarını ve kod sayfasını (tr-TR,
    1254/65001) söyler; yerel ayara duyarlı kod (Java, .NET, `toUpper`) açık bir yerel ayarla yazılır. Önce modelin bunu
    okuyup okumadığını İNCELE.
  - **Yapıldı (henüz canlı test edilmedi):** `hostinfo.py` `locale_line()`: ortam satırı yerel ayarı ve kod sayfasını, açık yerel ayar verilmeyen büyük/küçük harf çevirme ve sıralamanın ona uyduğunu söylüyor. Modelin bunu kullanıp kullanmadığı hâlâ açık (§13).
- [x] ~~**F12 — N1 çalışıyor.**~~ **Doğrulandı.** AI IQ 550B: 22 hız sınırı, 429'dan sonra medyan bekleme 3.6 sn (en çok 10.8 sn), 50–60
  sn'lik boşluk yok (2. tur: 69). 20 sn'yi geçen üç boşluk (44, 35, 28 sn) cevaplanmış isteklerin ardından geliyor
  (sağlayıcı gecikmesi). Kazancın bir kısmı ayrı anahtardan (F13).
- [ ] **F13 — Anahtar koşulları.** AI IQ kendi anahtarını kullandı (bu koşu için kullanıcı kararı); Cline, OpenCode, Roo
  Code ve Continue iki ortak anahtarı dönüşümlü kullandı. Cline: başarısız 11 550B koşusunun hepsi "Too Many Requests"
  ile bitti. Continue 1,168 429'un 1,030'unu 2 sn içinde yeniden denedi. Anahtarların aynı hesap kotasını paylaşıp
  paylaşmadığı bilinmiyor. 120B: kimsede 429 yok.
  **Yalnızca senin tarafında açık:** ortak kota yalnızca NVIDIA hesabında görünüyor; rapor zaten anahtar başına hız
  sınırlarını listeliyor (M3-4). Koddaki hiçbir şey buna bağlı değil.

## 7. Benchmark ve ölçüm

- [x] ~~**F14 — h_md_report İngilizce ifadesi.**~~ "the first one on ties" (EN) ile "eşitlikte ilk görülen" (TR). Çözüm:
  sonraki turda "the first one in the file on ties"; bu turun puanları kalır.
  - **Yapıldı (henüz canlı test edilmedi):** `bench_tasks.py` h_md_report: EN "on ties, the reading that comes first in the file", TR "eşitlikte dosyada ilk gelen ölçüm". Bu turun puanları kalır.
- [x] ~~**F18 — Sınıflar.**~~ **Doğrulandı.** Denetimlerden yeniden hesaplandı: doğru ("Bitmedi, iş tamam" adım sınırını da içeriyor).
  Görev galibiyetlerinde beraberlikler sayılıyor (550B: 2). Bkz. M3-2 ve M3-3.
- [x] ~~**F17 — Rakiplerin araç hata oranları.**~~ Başarısız çağrı / bütün çağrılar: 120B AI IQ 21/204 (%10), Cline 135/455
  (%30), Continue 52/211 (%25), OpenCode 61/284 (%21, sütun gizli, M3-2); 550B AI IQ 57/292 (%20), Cline 85/289 (%29),
  OpenCode 69/382 (%18), Continue 79/384 (%21). Roo Code çıkış kodu vermiyor (166 ve 197 adım bilinmiyor): ölçülmedi.
  Her sayı kasıtlı hata testlerini de içeriyor (M3-3).
  **Yapıldı (X3, §18):** Roo Code'un çıkış kodları artık modele gönderdiği sonuçlardan okunuyor; sütunu sonraki turda
  ölçülüyor.
- [x] ~~**F19 — Görevlerin bağımsızlığı.**~~ **4. tur kuralı olarak kaldı (görevler senden ya da başka bir kaynaktan).** 12 `r_` görevi 2026-12-12'de, 8 `h_` görevi (H7) 2026-12-11/12'de yazıldı;
  hiçbiri bu koşudan önce hiçbir ajanla çalışmadı (yalnızca `selftest.py`'deki referans çözümler). H7 yazıldıktan
  sonraki tek motor değişikliği M1 (genel bir sqlite3 bool notu, görev kuralı yok). Sınır: görevleri motor üzerinde
  çalışan aynı asistan yazdı; motor için yeniler ama yazarı için değil. Çözüm: 4. turda görevlerin bir kısmı
  kullanıcıdan ya da başka bir kaynaktan gelsin.
- AI IQ'nun başarısız araç çağrıları sınıfa göre (`steps` üzerinde betik):

| Sınıf | 120B | 550B |
|---|---:|---:|
| Gerçek test hataları | 9 | 15 |
| Yerel ayar hatası zinciri (Java) | 0 | 16 |
| Kasıtlı hata testleri | 0 | 12 |
| Ruff bulguları | 2 | 5 |
| Program çöktü (hata) | 3 | 1 |
| Kabuk tırnaklama | 1 | 1 |
| Araç retleri (ikili yazma, okunmamış dosya, bozan düzenleme, aynı metin, kısaltma işareti, klasör, belirsiz düzenleme) | 3 | 4 |
| Diğer (ortam yoklamaları, bir deneme zinciri, bir yönlendirme) | 3 | 3 |
| **Toplam** | **21** | **57** |

  2. turda 17 başka görevde 6 ve 8 vardı. Java zinciri ve hata testleri olmadan 550B'de 29.

## 8. Başarılı ama verimsiz koşular

- 550B h_long_booking: girdinin %94'ü iş bittikten sonra (F01).
- 550B h_java_roman: 7/7'lik görev için 802K, 120B 54K (F02).
- 550B r_cron: 484K, 41 istek, 6 hata; 120B 265K.
- 550B r_office_docs: 438K, 29 istek (120B 92K, 8 istek).

## 9. Token ve önbellek ekonomisi

- Taze girdi: 120B AI IQ 730K (OpenCode 714K, Continue 753K); 550B AI IQ 1.28M, Continue ile birlikte en yüksek
  (Cline 1.01M). AI IQ'nun toplamdaki önü daha ucuz isteklerden değil, daha az istekten geliyor.
- Önbellek payı: %68 / %77 (2. tur: %60–62), hâlâ en düşük. Nedenler: F05 (her turda kısaltma) ve F05b.
- Akıl yürütme tokenleri: NVIDIA kullanım bilgisinde vermiyor; ölçülmedi.

## 10. Rakiplerin gerçek avantajları

- **Cline 120B:** 20'de 19 tam başarı (AI IQ 18), AI IQ'nun 6.3 katı tokenle; geçmişini hiç yeniden yazmadığı için %91
  önbellek payı.
- **Roo Code 550B:** 20'de 18 tam başarı (AI IQ 16), 356 hız sınırına rağmen; geçmişini hiç kısaltmıyor (550B'de
  önbelleği 0 olan istek yok).
- **Continue:** 2.7K ilk istek; çoğu L1–L3 görevinde en az token; 550B'de 2 saniyelik yeniden denemeleri 1,168 hız sınırı
  ve 77 dk getirdi.
- **OpenCode:** bazı görevlerde AI IQ'dan hızlı (120B r_rate_limiter 46 sn'ye 81 sn, r_units 49 sn'ye 60 sn) ve 120B'de
  en düşük taze girdi (714K), ama 6 ve 11 başarısız koşu.

## 11. Önceki bulguların regresyon tablosu

| Madde | Durum | Bu koşudaki kanıt |
|---|---|---|
| E1 test kanıtı | KISMEN DOĞRULANDI | Durum bloğu iki kez çalıştı (120B r_cron, 550B r_race_fix); geçmişe eklenen notlar izde yok |
| E2 okunmamış girdi | KAPANDI (§18) | Durum görülmedi; kullanılmayan `_unread_files` kaldırıldı |
| R3 okunmamış dosyanın üstüne yazma | CANLI DOĞRULANDI | 550B h_js_wordfreq: `sample.txt` reddedildi |
| E3a toplu döngü koruması | DOĞRULANMADI | Aynı kodda aynı toplu çağrı yok; Java tekrarlarının arasında düzenleme vardı |
| E3b kabuk tırnaklama | DÜZELDİ (§18) | 2 tırnaklama hatası (`\$` ile PHP `-r`, bir PowerShell here-string) |
| E4d / R2 / R2b ruff | REGRESYON (engellendi) | 550B r_cron 3 B904 teslim etti: R2b tutmasını not bütçesi engelledi (G1) |
| N1 hız sınırı | CANLI DOĞRULANDI | §6 F12 |
| R1 yeniden denemeler adım sayılmaz | UYGULANAMAZ | Adım sınırına gelen koşuda yeniden deneme yoktu |
| X2 istem önbelleği | KISMEN DÜZELDİ | %60–62 → %68/77, hâlâ en düşük; neden F05 |
| X3 adaptörler | DÜZELDİ (§18) | Roo Code "—"; OpenCode sütununu tek adım gizliyor (M3-2) |
| X4 başarı sınıfları | DOĞRULANDI | Rapor her sınıfı gösteriyor |
| X5 izler | KISMEN DÜZELDİ | 40 iz saklandı; geçmişe gönderilen uygulama notları kaydedilmiyor |
| X7 ilk istem | KAPANDI (§4 F11) | İki modelde de 9.2K (§4 F11) |
| Akıl yürütme döngüsü kesme | CANLI DOĞRULANDI | 120B: 4 kesme, her görev geçti |
| İkili yazma koruması, bozan düzenleme koruması | CANLI DOĞRULANDI | 550B r_web_pdf_report, r_cron |

## 12. Etkin yola bağlanmamış mekanizmalar

- [x] ~~**G4 — Uygulama notları izde yok (Ölçüm).**~~ İz koşuları, turları ve adımları tutuyor ama motorun modelin geçmişine
  eklediği notları (döngü notu, çözülmemiş notu, R2b tutması) tutmuyor. E1, E3a ya da R2b'nin çalışıp çalışmadığı ancak
  çıkarımla bilinebiliyor. Çözüm: modele gönderilen her not aynı zamanda bir iz adımı olur (tür `note`, ilk 300 karakter).
  - **Yapıldı (henüz canlı test edilmedi):** `orchestrator.py` (`note_log`) ve `trace.py`: modelin okuduğu her `[App note]` ize `app_note` türünde bir adım olarak yazılıyor (tur, ilk 300 karakter).
- ~~FINDINGS2'de zaten yazılı ve hâlâ hiçbir yerden çağrılmıyor: `_unread_files` (E2). Bu koşuda yeniden denetlenmedi.~~
  **Yapıldı:** kaldırıldı (`checks.py` ve yeniden dışa aktarımları); işini okumadan-yazma koruması görüyor (R3, canlı doğrulandı).

## 13. Açık araştırmalar

| ID | Soru | Gereken |
|---|---|---|
| ~~F05b~~ | ~~Görev ortasında ilk 4,384 tokende ne değişiyor~~ | Cevaplandı: hiçbir şey; sağlayıcı (§4) |
| ~~F11~~ | ~~İlk istek neden 8.9–12.9K ve göreve göre büyüyor~~ | Cevaplandı: parçalar ölçüldü, beceriler kısaltıldı (§4) |
| ~~F02~~ | ~~Ortam bloğundaki yerel ayar satırı yerel ayara duyarlı kodu değiştirir mi~~ | Kısmen; bir hata notu eklendi (§18) |
| F13 | Anahtarlar aynı hesap kotasını paylaşıyor mu | Sağlayıcı hesap bilgisi (yalnızca sen görebilirsin) |

## 14. Düzeltme planı (sırayla)

1. ~~**G4** izler uygulama notlarını kaydeder (önce ölçüm, ki gerisi doğrulanabilsin).~~
2. ~~**F01** adım sınırı görev bütçesi yolundan biter.~~
3. ~~**G1** kasıtlı hata testleri başarısızlık değildir; R2b temel not olur.~~
4. ~~**F05** bulutta kısaltma yalnızca baskı altında.~~
5. ~~**G3** ruff `--fix` ipucu.~~
6. ~~**F05b, F11** bir yakalamadan sonra.~~
7. ~~**M3-1…M3-4** 4. tur için benchmark raporu ve anahtar düzeni.~~

## 15. Canlı başarı ölçütleri

| Düzeltme | Koşu | Geçer, eğer |
|---|---|---|
| G4 | herhangi bir r3 görevi | Her uygulama notu bir iz adımı olarak görünür |
| F01 | 550B h_long_booking | 21/21 ile kendisi biter; cevapsız "budget" koşusu yok |
| G1 | 550B r_cron, r_units, h_java_roman | r_cron'da "ruff clean" geçer; bildirilmiş hata testinden sonra "hâlâ başarısız" uyarısı yok |
| F05 | 120B + 550B, 20 görev | Taze girdi düşer, toplam girdi ≤ +%10, denetim kaybı yok, süre uzamaz |
| G3 | 550B h_long_booking | Düzeltilebilir ruff satırı elle tekrar tekrar düzenlenmez |
| F05b | 120B + 550B | İlkinden sonra, model değişimi dışında önbelleği 0 olan istek yok |
| F11 | L1–L2 görevleri | Daha küçük ilk istek, fazladan gidiş-dönüş yok, denetim kaybı yok |

## 16. Düzeltmelerin canlı denetimi (2026-12-12, yalnızca AI IQ)

Koşu: `runs/2026-12-12_1457_f3-check-aiiq` (`r3` paketi, 20 görev, önce 120B sonra 550B, yalnızca AI IQ, tek anahtar,
görev başına tek deneme). `runs/2026-12-12_0043_r3-nvidia` içindeki AI IQ ile karşılaştırıldı. Görev başına tek deneme:
tek bir görev şansla iki yöne de oynayabilir, bu yüzden yalnızca açık sinyaller sonuç olarak okundu.

| | 120B önce | 120B sonra | 550B önce | 550B sonra |
|---|---:|---:|---:|---:|
| Bütün denetimleri geçen görev | 18/20 | 18/20 | 16/20 | 15/20 |
| Girdi token | 2,308,045 | 4,005,099 | 5,506,913 | 4,862,959 |
| Önbellek payı | %68 | %77 | %77 | %77 |
| Taze girdi | 729,741 | 913,531 | 1,280,737 | 1,114,639 |
| İstek (cevaplanan) | 174 | 219 | 332 | 262 |
| İstek başına medyan istem | 13.1K | 14.4K | 14.3K | 14.1K |
| Hız sınırı (429) | 0 | 0 | 22 | 298 |
| Duvar süresi | 23.3 dk | 34.8 dk | 39.2 dk | 68.6 dk |
| Başarısız araç çağrısı / tümü | 21/204 | 23/238 | 57/292 | 35/264 |

| Düzeltme | Canlı sonuç | Durum |
|---|---|---|
| G4 | 8 izde 18 uygulama notu (12 "kopmadan önceki akıl yürütme", 2 ruff tutması, 2 "diskte yok", 1 çözülmemiş). Metin protokolündeki bir araç sonucu mesajı da not olarak kaydedildi (L2) | CANLI DOĞRULANDI (küçük sızıntı) |
| F01 | 550B h_long_booking kendisi bitti: 21/21, 786K girdi (önce: adım sınırı, cevap yok, 1.62M). Yeni adım sınırı yolu 40 koşuda hiç tetiklenmedi | ÖLÇÜT KARŞILANDI, YOL DENENMEDİ |
| G1 | 550B r_cron: ruff tutması çalıştı, "ruff clean" geçti, "hâlâ başarısız" uyarısı yok, çıkış 2'lik hata testi hata ayıklama turu olmadı. Hata ayıklama turları: 550B r_units 3 → 0, h_java_roman 23 → 5 | CANLI DOĞRULANDI |
| F05 | Görev içinde gerçek kısaltma: model başına yaklaşık bir (550B r_cron 50K'da, kuralın eşiği). 550B: girdi −%12, taze −%13. 120B: girdi +%74, taze +%25; çoğu daha fazla istekten (h_php_register 16 → 37, r_cron 16 → 26, h_ts_money 6 → 16) | KARIŞIK, DOĞRULANMADI |
| G3 | İki koşuda da `[*]` bulgulu ruff sonucu yok | DENENMEDİ |
| F02 | 550B h_java_roman yine yerel ayarsız `toUpperCase()` yazdı; 20 adımda buldu (önce: 23 başarısız çağrı) ve `Locale.ROOT` kullandı | KISMEN |
| F14 | h_md_report iki modelde de 7/7 (önce ikisinde de 6/7) | CANLI DOĞRULANDI |
| M3-1, M3-3, M3-4 | Bu koşunun raporu "Tarih: 2026-12-12 14:58 – 16:44", anahtar başına hız sınırlarını ve "Sıfır olmayan çıkışlı komut" sütununu gösteriyor (EN ve TR) | DOĞRULANDI |
| M3-2 | AI IQ'nun her koşusu ölçüldü, bu yüzden "≥N (k ölçülmedi)" hiç görünmedi | DENENMEDİ |

Bu koşudan yeni bulgular:

- [x] ~~**L1 — r_cron "own tests written" yalnızca `test_*.py` kabul ediyor (Benchmark).**~~ 120B `cronexpr_test.py`
  yazdı; pytest bunu varsayılan olarak topluyor (`*_test.py`); denetim başarısız oldu. 550B testlerini `cronexpr.py`
  içine koydu (Model). Çözüm: doğrulayıcının `_own_tests`'i her ajan için `*_test.py`'yi de kabul etsin; onayın
  gerekiyor (bir denetimi değiştiriyor).
  - **Yapıldı (onayınla):** `validators/round3.py` `_own_tests()` ve `validators/hidden.py` (h_long_booking) her ajan
    için `test_*.py` ve `*_test.py` kabul ediyor. Program dosyasının içindeki testler yine sayılmıyor.
- [x] ~~**L2 — G4 bir araç sonucu mesajını uygulama notu olarak kaydediyor (Motor, Düşük).**~~ Metin araç protokolünde araç
  sonuçları `[App note` satırı içerebilen bir kullanıcı mesajı olarak geri geliyor; 550B h_long_booking bunu kaydetti.
  Çözüm: "Tool results:" ile başlayan kullanıcı mesajlarını atla.
  - **Yapıldı:** `orchestrator.py` (not kaydı): "Tool results:" ile başlayan kullanıcı mesajları atlanıyor.
- [x] ~~**L3 — Bu anahtarda 550B hız sınırları (Sağlayıcı).**~~ Yalnızca AI IQ koşarken 298 429 (önce kendi anahtarında 22);
  550B süresi karşılaştırılamaz. Çözüm: motorda yok; süreyi yalnızca 120B'de ya da aynı anahtarda karşılaştır.
  - **Kapandı (sağlayıcı, kod değişikliği mümkün değil):** N1 zaten bir 429'dan sonra 3–11 sn bekliyor (F12); rapor
    artık anahtar başına hız sınırlarını gösteriyor (M3-4), bu yüzden süre yalnızca anahtarların aynı olduğu yerde
    karşılaştırılıyor.
- [x] ~~**L4 — F05'in 120B maliyeti açık (Motor + Model, İNCELE).**~~ İstemler artık kısalmadığı için her istek daha büyük
  (medyan +1.2K); daha çok istekle 120B %74 daha fazla girdi harcadı. Çözüm: F05 kuralını tutmadan önce en pahalı 5
  120B görevini kuralla ve kuralsız üçer kez koştur.
  - **Yapıldı (henüz canlı test edilmedi):** neden kural değil, eşik. Bir isteğin alanının %50'sinde (96K sınırla ~48K)
    uzun bir görev bütün süresince 30–45K'lık istemler taşıdı: 120B r_cron iki denetimde de 16 → 26 istek ve 265K →
    726K / 712K girdi (iz, istemin 8K → 46K büyüdüğünü ve 4,384 tokenlik adımlarla önbelleğe alındığını gösteriyor).
    Bulut artık %30'da (~29K) kısaltıyor, yine 8 mesajlık gruplarla; istem bir kez düşüyor ve yeniden önbelleğe giriyor
    (`orchestrator.py`, `pressed`). Ölçüt aynı: 120B girdisi r3 düzeyine dönsün (±%10), denetim kaybı olmasın.
- Bu koşudaki model hataları (motor değişikliği yok): 120B h_long_booking iptal edilen rezervasyon numarasını yeniden
  kullandı; 550B h_js_wordfreq yine `localeCompare` ve 10 yerine 3 satırlık CLI varsayılanı; 550B r_static_site kalın
  / italik / kod biçimini atladı; 550B h_java_roman iki deneme `.java` dosyası bıraktı (tek kaynak dosya isteniyordu).
  (550B r_office_docs önce burada "boş bir report.docx" diye yazılmıştı; bu yanlıştı - bkz. L5, bir motor bulgusu.)

## 17. İkinci canlı denetim (2026-12-12, yalnızca AI IQ, L1 ve L2'den sonra)

Koşu: `runs/2026-12-12_1707_f3-check2-aiiq`, §16 ile aynı düzen, yeni anahtar. Üç AI IQ koşusu yan yana (r3-nvidia'da
düzeltme yoktu; denetim 1 ve denetim 2'de hepsi var):

| | 120B r3 | 120B denetim 1 | 120B denetim 2 | 550B r3 | 550B denetim 1 | 550B denetim 2 |
|---|---:|---:|---:|---:|---:|---:|
| Bütün denetimleri geçen görev | 18/20 | 18/20 | 20/20 | 16/20 | 15/20 | 15/20 |
| Girdi token | 2.31M | 4.01M | 3.09M | 5.51M | 4.86M | 3.29M |
| Taze girdi | 730K | 914K | 754K | 1.28M | 1.11M | 0.98M |
| Önbellek payı | %68 | %77 | %76 | %77 | %77 | %70 |
| İstek başına medyan istem | 13.1K | 14.4K | 13.4K | 14.3K | 14.1K | 11.5K |
| Hata ayıklama turu (iki model) | 71 | 46 | 49 | | | |
| Hız sınırı (429) | 0 | 0 | 0 | 22 | 298 | 169 |
| Duvar süresi | 23.3 dk | 34.8 dk | 36.2 dk | 39.2 dk | 68.6 dk | 58.8 dk |

- **L1:** 120B r_cron 31/31 ("own tests written" denetimi `test_cronexpr.py` ile geçiyor). CANLI DOĞRULANDI.
- **L2:** izlerdeki 16 uygulama notunun arasında "Tool results" mesajı yok. CANLI DOĞRULANDI.
- **G1:** 80 koşuda hiç "unresolved" uyarısı yok (önce: 1); hata ayıklama turları 71 → 46 / 49. Tutuyor.
- **F05:** 120B'de girdi iki denetimde de yukarıda (+%74, +%34), taze girdi aşağı yukarı aynı (+%25, +%3); maliyet
  uzun görevlerde: 120B r_cron 265K → 726K ve 712K, iki seferde de 16 → 26 istek, istemler 20K civarında kesilmek
  yerine 40K'ya kadar büyüyor. 550B'de girdi iki seferde de aşağıda (−%12, −%40). Görev başına tek deneme bir görevin
  tokenlerini 3 kat ve daha fazla oynatıyor (aynı kodla 120B h_java_roman 42K ve 346K), bu yüzden toplamlar F05'e henüz
  karar veremez; L4 açık kalıyor.
- **F01 / G3:** adım sınırı yolu ve ruff `--fix` notu 80 koşuda hiç çalışmadı. DENENMEDİ.
- Bu koşudaki model hataları (motor değişikliği yok): 550B r_rate_limiter hiç test dosyası yazmadı; 550B h_java_roman
  `MMMM`'i kabul etti ve `TestRoman.java` bıraktı; 550B r_web_pdf_report yine Django 2005 (F07) ve "First release"
  yerine "First Release" başlığı; 550B r_cron bir gizli durum.

- [x] ~~**L5 — make_doc raporun başlığını ve ilk paragrafını bir kapak tablosuna koyuyor (Motor, Orta, DOĞRULANDI).**~~
  - Kanıt: 550B r_office_docs iki denetimde de aynı 3 denetimi geçemedi ("Heading 1 Expense Report", "paragrafta genel
    toplam"). Modelin kaynağı `.doc-sources/report.docx.md` doğru (`# Expense Report`, toplam ilk paragrafta).
    `docs_gen.generate("docx", …)` ile yeniden üretilince teslim edilen dosyayla aynı boyutta çıkıyor: `report` düzeni
    ilk `# `'yi "Title" stilli tek hücreli koyu bir tablo olarak yazıyor ve ardından gelen paragrafı o hücreye çekiyor
    (docs_gen.py:1024–1064). Gövdede ne Heading 1 ne de toplamı içeren bir paragraf kalıyor. 120B geçti, çünkü .docx'i
    kendi python-docx betiğiyle yazdı.
  - Çözüm: kapak görünümü kalsın, ama başlık "Heading 1" stilli bir gövde paragrafı (gölgeli, aynı renkler), giriş
    paragrafı da onun ardından normal bir gövde paragrafı olarak yazılsın; Word'ün gezinti bölmesi ve her okuyucu gerçek
    bir başlık görür. Kendi düzeni olan şablonlarda (`plain_cover`) değişiklik yok.
  - Ölçüt: model make_doc kullandığında 550B r_office_docs 3 denetimi geçer; diğer make_doc görevleri denetim
    kaybetmez.
  - **Yapıldı (çevrimdışı doğrulandı):** `docs_gen.py` rapor kapağı: tek hücreli tablo yerine gölgeli gövde paragrafları
    (başlık gerçek bir "Heading 1", ardından giriş paragrafı ve tarih). 550B kaynağı yeniden üretildi ve benchmark'ın
    kendi doğrulayıcısıyla denetlendi: teslim edilen dosya 5/8, yeni dosya 9/9 (Heading 1 "Expense Report", toplam bir
    paragrafta); uygulamanın kendi belge denetimi ikisini de geçiriyor, yenisinde tek tablo veri tablosu.

## 18. Kapanış turu (2026-12-12, ikinci denetimden sonra)

§4–§17'de açık kalan her şey düzeltildi ya da kapatıldı. "Çevrimdışı", değişikliğin tek başına çalıştırıldığı anlamına
geliyor (uygulamanın kodu, geçici veri klasörü, gerçek PowerShell / PHP / benchmark doğrulayıcısı); henüz canlı bir
benchmark koşusunda değil.

| ID | Değişiklik | Denetim | Durum |
|---|---|---|---|
| L5 | Rapor kapağı gerçek bir Heading 1 ile gövde paragrafları (`docs_gen.py`) | 550B kaynağında doğrulayıcı 5/8 → 9/9 | YAPILDI, çevrimdışı |
| L4 / F05 | Bulut kısaltması bir isteğin alanının %50'sinde değil %30'unda (`orchestrator.py`) | Neden izlerden okundu | YAPILDI, canlı değil |
| F05b | Değişiklik yok: ıskalamalar sağlayıcının (§4) | 760 istek, 29'un 23'ü eski öneki yeniden buldu | KAPANDI |
| F11 | Beceri açıklamaları 160 → 100 karakter (`prompting.py`); ilk isteğin parçaları ölçüldü | 982 → ~720 token | YAPILDI, çevrimdışı |
| E2 | Kullanılmayan `_unread_files` kaldırıldı (`checks.py` + yeniden dışa aktarımlar) | ruff F, motorun içe aktarılması | YAPILDI |
| F02 | Türkçe yerel ayarda `İ` / `ı` içeren başarısız bir çıktıya tek bir not: büyük/küçük harf çevirme yerel ayara uyuyor, `Locale.ROOT` / değişmez kültür kullan (`orchestrator.py`, görev başına bir kez) | Yerel ayar okundu: tr-TR, 1254 | YAPILDI, canlı değil |
| E3b | `$`, kaçışlı tırnak ya da birden çok satır içeren `php -r "…"` ve `node -e "…"`, PowerShell'de `python -c` gibi düz bir here-string üzerinden gidiyor (`shell_tools.py`) | Gerçek PowerShell: `php -r` 42, `node -e` sum 6, `python -c` 10 | YAPILDI, çevrimdışı |
| X3 | Proxy, Roo Code'un modele gönderdiği sonuçlardaki "Exit code: N"yi okuyor; adaptör bunları sırayla komutlarına koyuyor, ya hepsini ya hiçbirini (`bench_proxy.py`, `more_agents.py`, `rescore.py`) | Çıkış 1 → başarısız, 0 → başarılı; yeniden denenen istek iki kez sayılmıyor; AI IQ'nun kendi sonuç biçimi Roo'nunki gibi okunmuyor | YAPILDI, çevrimdışı |
| F09 / PHP | Windows PHP'sinin paketle gelen eklentileri, php.ini'sine dokunmadan açıldı: `PHP_INI_SCAN_DIR` ile okunan ek bir .ini, her eklenti önce tek başına deneniyor (`php_setup.py`; `toolchain.py` her açılışta, `installer.py` PHP kurulumundan sonra kullanıyor ve değişkeni kullanıcı için kalıcı yazıyor) | Bu bilgisayar: 14 eklenti eklendi (curl, openssl, zip, intl, gd, sodium, fileinfo, exif, mysqli, pdo_pgsql, sockets, bz2, gettext, xsl), `php -m` 47 modül, `mb_strtoupper` çalışıyor | YAPILDI, kuruldu |
| G2 | Değişiklik yok | 80 koşuda 0 | KAPANDI |
| L3, F13 | Sağlayıcı: hız sınırları anahtar başına gösteriliyor (M3-4) | Hesap bilgisi sende | Kod için KAPANDI |

Sonraki canlı koşuda görülecekler (kod yerinde, bu yollar 80 koşuda hiç çalışmadı): F01 adım sınırı, G3 ruff `--fix`
notu, M3-2 "ölçülmedi" gösterimi ve L4 / F05, F02 ile F11'in tokenlere canlı etkisi. Sonraki koşu yalnızca AI IQ ile
120B ve 550B üzerinde r3 takımı olmalı; L4 ölçütü 120B girdisinin r3 düzeyine dönmesi (±%10).

## 19. Son canlı denetim (2026-12-12, yalnızca AI IQ, 10 sorunlu görev)

Koşular: `runs/2026-12-12_1916_f3-final-120b` (anahtar 2) ve `runs/2026-12-12_1917_f3-final-550b` (anahtar 3), aynı
anda başlatıldı. Görevler: r_cron, h_long_booking, h_java_roman, h_js_wordfreq, h_php_register, r_office_docs,
r_web_pdf_report, r_rate_limiter, r_static_site, r_race_fix. Önceki AI IQ koşularındaki aynı 10 görev yan yana:

| 10 görev | r3 (düzeltmesiz) | denetim 1 | denetim 2 | **son** |
|---|---:|---:|---:|---:|
| 120B bütün denetimleri geçen | 9/10 | 8/10 | 10/10 | **10/10** |
| 120B girdi | 1.63M | 3.30M | 2.44M | **1.65M** |
| 120B taze girdi | 499K | 678K | 527K | **402K** |
| 550B bütün denetimleri geçen | 7/10 | 5/10 | 5/10 | **6/10** |
| 550B girdi | 4.59M | 4.02M | 2.49M | **2.89M** |
| 550B başarılı istek | 243 | 181 | 139 | **175** |

- **L4 / F05 - KAPANDI (canlı doğrulandı):** 120B girdisi r3 düzeyine döndü (+%1, ölçüt ±%10), 10/10 görev geçiyor;
  taze girdi r3'ün %19 altında. r_cron 711K → 245K, h_php_register 1.17M → 186K, h_java_roman 345K → 30K.
- **L5 - KAPANDI (canlı doğrulandı):** 550B r_office_docs make_doc ile 9/9 (iki denetimde de 5/8).
- **F09 / PHP - KAPANDI (canlı doğrulandı):** h_php_register iki modelde de 13/13 (120B r3'te 12/13).
- **F02 - KAPANDI:** 550B h_java_roman 7/7 (denetimlerde 5/7 ve 6/7), r3'teki 801K'ya karşı 503K girdi; yerel ayar
  notunun devreye girmesine gerek olmadı (model açık bir yerel ayar kullandı).
- **F11 - KAPANDI:** ilk istek medyanı 9.5K (120B) ve 8.8K (550B); parçalar ölçüldü (§4), gerisi bilerek kalıyor.
- **550B süresi:** 120B'nin anahtar 2'sinde hiç 429 yokken anahtar 3, 550B isteklerinin büyük bir kısmına 429 döndü
  (h_java_roman: 76 isteğin 42'si, 490 sn'nin 226'sı bekleme; h_long_booking 80'in 37'si). Tek başına koşarken bu
  olmadı (r3: 20 görevde 22). Anahtarlar ya model başına sınırlı ya da tek bir kotayı paylaşıyor (F13); bu koşudaki
  550B süresi karşılaştırılamaz.
- **Yeni motor bulgusu, düzeltildi - L6: "word" Microsoft Word sanılıyordu.** h_js_wordfreq ("word frequency"),
  uygulamanın iki modele de "diskte *.docx bulunamadı - şimdi üret" demesine yol açtı; 120B bunun üzerine istenmemiş
  bir `wordfreq-report.docx` üretti. Aynı kelime testi "keyword", "password" ve `report.py` gibi dosya adları için
  belge araç grubunu açıyordu (daha çok token). Düzeltme (`checks.py` `WORD_DOC`): Word yalnızca dosya ya da biçim
  olarak anıldığında sayılıyor (docx / doc, MS Word, "Word document / file / format", "as / in / into Word", "Word
  olarak / dosyası / belgesi", "Word'e"); dosya adının parçası olan `report` / `rapor` artık grubu açmıyor. Bütün
  benchmark istemlerinde (EN ve TR) denetlendi: yalnızca r_web_pdf_report (pdf) ve r_office_docs (docx, xlsx) belge
  istiyor.
- **Bu koşudan önceki doğrulayıcı düzeltmeleri (döngü bildirimin üzerine):** UNVERIFIED bir denetim (uygulamanın kendi
  denetleyicisi bakamadı: Pillow / ffprobe yok, dosya çok büyük) artık "bitmedi" sayılmıyor; sırayla uygulanan
  edit_file blokları birlikte değerlendiriliyor (önceki bloğun metnini yeniden yazan sonraki blok FAILED bir düzenleme
  sayılıyordu). Belge denetimi zaten yalnızca ölçülmüş hatalara bakıyordu (`_soften`); 3. turun 100 AI IQ koşusunda
  hiçbir belge denetimi notu döngü yaratmadı.
- **550B'de kalan hatalar (model, motor değişikliği yok):** r_cron öz testleri ayrı bir test dosyası yerine
  `cronexpr.py` içinde assert olarak ve bir gizli durum; h_long_booking bir gizli durum (bekleme listesinden yükseltme);
  r_web_pdf_report Django 2005 ve "First Release" (önceki gibi); r_static_site kalın / italik / satır içi kod yok. Aynı
  motorla 120B 10 görevin hepsini geçiyor.
- **N2 - 429 beklemeleri sunucuya uyuyor, bu koşudan sonra düzeltildi (henüz canlı koşulmadı).** NVIDIA'nın 429'u
  ne zaman tekrar deneneceğini söylemiyor (Retry-After yok); uygulama 2, 4, 8, 10 sn sonra yeniden deniyordu ve bu
  denemelerin çoğu yine 429 alıyordu. Şimdi: önce hatanın kendi başlıkları karar veriyor (saniye ya da tarih olarak
  Retry-After, retry-after-ms, tükenmiş bir bütçenin x-ratelimit-reset-* değeri, RateLimit-Reset); bunlar yoksa
  uygulama dakikalık pencerede yer açılana kadar (son 60 sn'nin en eski isteği pencereden çıkana kadar) bir kez
  bekliyor, bunu geri sayım olarak gösteriyor ve aynı istek kaldığı yerden sürüyor. Sunucunun verdiği süre artık
  geri çekilme süresiyle uzatılmıyor ve uygulamanın kendi tahmini hiçbir zaman model değiştirmiyor.
- **Hiçbir koşuda ulaşılmadı (kod yerinde):** F01 adım sınırı (hiçbir koşu yaklaşmadı), G3 ruff `--fix` notu
  (düzeltilebilir ruff bulgusu yok), M3-2 (her AI IQ koşusu ölçüldü), X3 (bu denetimlerde Roo Code koşmadı).

## 20. v1.3.0'dan sonra: yanlış "son komut başarısız" ve kesilen git clone (2026-12-12, kullanıcının adım dökümü)

Görev: AI IQ 300'ü web'de ve GitHub'da araştır, rakip analiziyle bir PDF rapor yaz (120B). Model daha fazla bağlam
için `git clone --depth 1` denedi; komut 60 sn'de kesildi, model web_search / fetch_url'in verdikleriyle devam etti ve
make_doc doğrulanmış 6 sayfalık bir PDF yazdı. Uygulama ardından "son komut BAŞARISIZ ... çıktı dosyası yok ya da
bozuk, düzelt" notunu gönderdi ve doğru yanıtın üstüne "son komut hâlâ başarısız" koydu.

- [x] ~~**U1 - Sonucun ihtiyaç duymadığı başarısız bir indirme görevi "başarısız" tutuyordu (Motor, DOĞRULANDI).**~~
  Başarısız bir komut yalnızca sonraki başarılı bir komutla temizleniyordu ve not, bakmadan bozuk bir çıktı dosyası
  iddia ediyordu. Düzeltme: indirmenin kendisini istemeyen bir görevde yalnızca okunacak malzeme getiren başarısız bir
  komut (git clone / fetch / pull, gh repo clone / api, curl, wget, Invoke-WebRequest, pip download, npm view,
  svn / hg; `guards.side_fetch`), iş ardından başka yoldan teslim edilince (write_file / edit_file ya da denetimini
  geçen bir make_doc) temizleniyor. Not artık bozuk çıktı dosyası iddia etmiyor: komutu yalnızca sonuç ona bağlıysa
  düzeltmesini, değilse neden gerekmediğini tek satırda söylemesini istiyor.
- [x] ~~**U2 - Modelin kendi kısa süre sınırı hâlâ çalışan bir komutu kesti (Motor, DOĞRULANDI).**~~ Model timeout=60
  verdi; deponun sığ klonu (41 MB, burada ~100 sn) kesildi. git bir boruya ilerleme yazmıyor ve Windows'ta git paketini
  yazarken sürücünün boş alanı düşmüyor. Düzeltme (`process_manager._supervise`, `tree_bytes`): modelin seçtiği sınır
  yumuşak; klasörüne hâlâ yazan ya da çıktı veren bir komut her seferinde 15 sn daha alıyor, uygulamanın komut
  sınırına (300 sn) kadar. Sessizce bekleyen bir komut yine modelin sınırında bitiyor. Ölçüldü: aynı klon timeout 60
  ile artık 108 sn sonra çıkış 0 ile bitiyor; timeout 8 verilen boşta bekleyen bir süreç 8 sn'de bitiyor.
