# Büyük test, bulgular ve onarım planı — 8 Aralık 2026

English: [BUYUK_TEST_2026-12-08.md](BUYUK_TEST_2026-12-08.md)

Dört model aynı 20 görevi çalıştırdı; her seferinde tek model ve tek görev koştu. Her görev kendi yalıtılmış uygulama örneğinde çalıştı (geçici veri klasörü, 8251 numaralı port, gerçek anahtar kopyalanmadı). Görevler şunları kapsadı: App Factory, Workflow Studio otomasyonları, yapılacaklar listesi, dosya oluşturma/okuma ve hesaplama, web araştırması, belge üretimi, bir web projesi (e-ticaret) ve sistem testleri. Sistem testleri MCP çağrılarını, gerçek tarayıcıda gezinmeyi, Playwright MCP'yi, ajanları, team aracını, komutları ve skill'leri içerdi. Bu rapor bulunan hataları ve planı listeler. Plan henüz **uygulanmadı**.

## 1. Düzen

- Modeller: `evren:auto`, NVIDIA Nemotron 3 Ultra 550B (`nemotron-3-ultra-550b-a55b`), NVIDIA Nemotron 3.5 Super 120B (`nemotron-3.5-super-vl-120b-a12b`) ve yerel Cyber Coder (`ollama:cyber-coder-uncensored`, CPU).
- Görevler (eval/tasks.py, eval/tasks_big.py): research, documents, fix_python, multi_file, storefront, translation, skill_flowchart, file_calc, todo_project, eshop, browser_nav, cmd_skill, agent_tester, agent_team, mcp_tools, wf_news, wf_table, wf_video, factory ve mcp_playwright. Playwright MCP görevi ayrı bir koşuda çalışır. Playwright MCP açıkken koşudaki bütün yerleşik tarayıcı araçları MCP'ye gidiyor (B1).
- Süre sınırları: görev başına varsayılan 30 dk, App Factory için 45 dk, Playwright MCP görevi için 15 dk.
- Raporlar: [EVREN](../eval/reports/20261208-132629/report.md) · [550B](../eval/reports/20261208-143243/report.md) · [120B](../eval/reports/20261208-154431/report.md) · [Cyber Coder](../eval/reports/20261208-183744/report.md). Playwright MCP koşuları yanlarındaki klasörlerde (132650, 143313, 154829, 185248).

## 2. Sonuçlar

Puan = geçen kontrol / kontrol sayısıdır. Taslağı düşen veya erken biten görevde daha az kontrol çalışır. Bu yüzden toplamlar, tamamen geçen görev sayısıyla birlikte okunmalı. Üç bulut modelinin todo_project satırı izlerden yeniden puanlandı. Eski kontrol todo olaylarını değil adımları sayıyordu. Todo güncelleme sayıları: EVREN 5, 550B 7, 120B 3.

| Görev | EVREN auto | 550B | 120B | Cyber Coder |
|---|---|---|---|---|
| research | 10/10 | 9/10 ölü bağlantı | 10/10 | 9/10 ölü bağlantılar |
| documents | 2/4 bütçe | 7/7 | 7/7 | 7/7 |
| fix_python | 3/3 | 3/3 | 3/3 | 3/3 |
| multi_file | 2/4 bütçe | 4/4 | 4/4 | 4/4 |
| storefront | 0/3 8 sn | 7/7 | 7/7 | 7/7 |
| translation | 3/3 | 3/3 | 3/3 | 3/3 |
| skill_flowchart | 0/1 9 sn | 7/7 | 7/7 | 7/7 |
| file_calc | 4/6 yanlış toplamlar | 6/6 | 6/6 | 6/6 |
| todo_project | 5/7 | 8/8 | 8/8 | 8/8 |
| eshop | 8/12 | 12/12 | 11/12 | 3/9 zaman aşımı |
| browser_nav | 1/5 | 5/5 | 5/5 | 4/5 |
| cmd_skill | 5/5 | 5/5 | 5/5 | 5/5 |
| agent_tester | 5/6 | 6/6 | 6/6 | 6/6 |
| agent_team | 0/4 3 sn | 3/4 ekip yok | 3/4 ekip yok | 0/4 zaman aşımı |
| mcp_tools | 5/5 | 5/5 | 5/5 | 5/5 |
| wf_news | 0/4 taslak 422 | 9/9 | 8/9 URL yok | 9/9 |
| wf_table | 6/7 sürüm yok | 7/7 | 6/7 sürüm yok | 7/7 |
| wf_video | 10/10 | 10/10 | 10/10 | 0/2 taslak JSON değil |
| factory | 7/8 bütçe | 4/8 zaman aşımı | 6/8 bütçe | 4/8 zaman aşımı |
| mcp_playwright | 2/3 MCP yok | 2/3 MCP yok | 2/3 MCP yok | 0/3 zaman aşımı |
| **Toplam** | **78/110** | **122/129** | **122/129** | **97/118** |
| **Tamamen geçen görev** | **6/20** | **16/20** | **14/20** | **13/20** |

- **Hiçbir model hiçbir koşuda Playwright MCP'yi kullanamadı.** Sebep modellerde değil, uygulamada (B17).
- **Hiçbir model ekip kuramadı.** Çok modelli havuz yoksa araç reddediyor (B21).
- Bulut NVIDIA modelleri birbirine yakın. Kalan kayıpları App Factory süresi ve yukarıdaki iki uygulama hatası.
- Cyber Coder (yerel CPU, yaklaşık 16 token/sn) tek hedefli görevlerin çoğunu geçiyor. Uzun görevlerde (eshop, ekip, factory, MCP) süresi bitiyor; ana sebep eyleme geçmeden uzayan düşünme (B25).
- EVREN auto'nun puan kayıpları çoğunlukla üç sebepten geliyor: duyurudan sonra erken bitiş (B3), denetlenmeden kabul edilen cevaplar (B5, B6) ve bozuk iş akışı taslakları (B9).

## 3. Testten önce kapatılanlar

Sabahtan kalan açık maddeler önce kapatıldı. Her birinin kendi testleri var (69 test geçti):

- **CHANGE_CLAIM 16 dilde.** Yanıttaki "güncelledim / oluşturdum" ifadesi 16 dilde tanınıyor: Türkçe, İngilizce, Almanca, Fransızca, İspanyolca, İtalyanca, Portekizce, Felemenkçe, Rusça, Ukraynaca, Arapça, Farsça, Çince, Japonca, Korece ve Hintçe. Sıradan bir cevap değişiklik iddiası sayılmıyor (`tests/test_intents_third_language.py`).
- **Web belgesi okuma.** Sayfa veya belge bir kez indirilip 10 dakika tutuluyor. Sayfalama (`start_index`) ve belge soruları bu kopyadan okunuyor. Hatalı yanıtlar önbelleğe alınmıyor; yerel ve özel adresler her zaman canlı okunuyor (`tests/test_fetch_page_cache.py`).
- **Ekran görüntüsü yükü.** Dosya, galeri ve arama kartları tam dosya yerine görüntünün tamamını gösteren 400 px WebP küçük görsel istiyor. ETag/304 sayesinde aynı görsel yeniden indirilmiyor. Görüntüleyici yine orijinali açıyor (`tests/test_image_thumbnails.py`).
- **Çağrı sözdizimi sızıntıları (iş sırasında eklendi).** Araç gövdesine yazılan `query="..."`, `q=...`, `url=...` çiftleri ve JSON parçaları artık arama metnine veya adım başlığına geçmiyor. Ayrıştırıcı bunları argümana taşıyor, `clean_query` temizliyor, adım başlığı temiz kelimeleri gösteriyor (`tests/test_call_syntax_leaks.py`, 11 test).

Bildirim kanallarının (SMS, Discord, Telegram, push) ilk gerçek gönderimi kullanıcının kendi adımı olarak kalıyor. Kullanıcı bunu kendi anahtarlarıyla **Dene** düğmesinden yapacak. Bu testlerde gerçek anahtar kullanılmadı.

## 4. Bulgular

### 4.1 Uygulama hataları (onarılacak)

- **B17 (kritik) Playwright MCP her zaman reddediliyor.** `mcp server=playwright` çağrısı "Do not use the playwright MCP server: use the built-in google tool…" iletisini döndürüyor. `mcp_client.hidden_servers()` Playwright sunucusunu da içeriyor, ret metni ise Google sunucuları için yazılmış. Bütün modeller MCP'yi denedi ya da kullanmaları istendi. Sonuç 0 çağrı oldu (mcp_playwright: 2/3, 2/3, 2/3, 0/3). Kaynak: `backend/app/tools/agent_tools.py` içindeki `hidden_servers` denetimi.
- **B23 (kritik) Kontrolsüz disk büyümesine koruma yok.** App Factory sürüm aşamasında 120B modeli `os.walk('.')` kullanan bir `make_dist.py` yazdı. Betik `dist/` klasörünü kendi içine paketledi (66,7 GB + 4,6 GB) ve C: sürücüsünde boş alan 0 bayta indi. Uygulamada bir komutun disk büyümesine sınır ya da boş alan tabanı yok. Sürüm aşaması `dist/` ve arşivleri dışarıda bırakan hazır bir paketleyici sunmuyor. Kanıt: `eval/reports/zip_evidence.txt`.
- **B24 Modelin başlattığı süreçler görevden sonra da yaşıyor.** Modelin görev klasörüne indirip başlattığı MariaDB (`mysqld.exe`), görev ve uygulama kapandıktan sonra çalışmaya devam etti. Model ayrıca yapılandırılmış WSL MariaDB yerine Windows MariaDB indirdi.
- **B21 team aracı çok modelli havuz istiyor.** Kullanıcı ajan ekibi istese bile "No multi-model pool is set up; do the work yourself." dönüyor (`backend/app/agents/team.py`). Aynı modelle alt ajan ekibi kurulabilmeli. Cyber Coder'ın team çağrısı da yanlış biçimdeydi ("Give 1-6 parts as {"members": …}"); araç daha esnek biçimleri de kabul etmeli.
- **B3 Kod bloklu duyuru turu bitiriyor.** `is_announcement` kod çiti olmamasını şart koşuyor. Bu yüzden ```mermaid veya ```todo bloğu içeren "önce plan" cevabı son cevap sayılıyor (EVREN: agent_team 3 sn, storefront 8 sn, skill_flowchart 9 sn).
- **B4 Çitli ```todo JSON listesi todo aracı sayılmıyor** (EVREN storefront).
- **B5 Araçsız hesap kabul ediliyor.** EVREN bölge toplamlarını kafadan hesapladı; beş toplamın beşi de, genel toplam da yanlış çıktı. Görev yine de 4 sn'de "ok" bitti. Hesap isteğinde bir çalıştırma veya hesap aracı şart olmalı.
- **B6 Test dosyası olmadan "testler geçti" kabul ediliyor.** EVREN "10/10 test geçti" yazdı. Oysa `test_library.py` yoktu ve hiçbir test çalışmadı.
- **B7 Uygulamanın kendi notu dosyaya yazılıyor.** Model "[older step shortened …]" notunu bir belgeye kopyaladı. Yazım reddedildi, model toparlanamadı ve DOCX hiç üretilmedi (EVREN documents).
- **B8 Üçüncü taraf sayfanın uyarısı görevi engelliyor.** Kullanıcının yapmadığı bir sitedeki Mixed Content uyarısı, `browser_check` içinde "sayfayı düzelt" engeline dönüştü (browser_nav).
- **B9 İş akışı taslakları düşüyor.** EVREN 2 taslağın 2'sinde de hiçbir adıma karşılık gelmeyen `{{title}}` / `{{source}}` başvurularını kullandı. Üç onarım turu bunu düzeltmedi. Cyber Coder üç denemenin üçünde de geçersiz JSON verdi (wf_video). Taslaklar için JSON modu (Ollama `format`) ve geçerli adım adlarını listeleyen onarım ipuçları gerekiyor.
- **B10 Tüm adımları atlanmış koşu "ok" sayılıyor.** Hiç iş yapmayan bir iş akışı koşusu başarılı gösteriliyor.
- **B12 App Factory aşamaları koşunun bitiş kaydında yok.** Her factory izinde `open_todos` boş (None), bu yüzden açık aşama kontrolü yapılamıyor.
- **B19 App Factory'nin süresi belgelerden ve tarayıcı testinden önce bitiyor.** 550B ve Cyber Coder 45 dakikayı `SECURITY.md`, `README.md` ve tarayıcı testi olmadan doldurdu. 120B de bütçeye takılıp tarayıcı testi yapmadan durdu. Aşama sırası ve aşama bütçesi, erken aşamaların bütün süreyi harcamasına izin veriyor.
- **B20 Ölü kaynak bağlantıları teslim ediliyor.** 550B bir URL'nin sonuna "/" ekledi (`sqlite.org/copyright.html/` → 404), Cyber Coder ise iki URL uydurdu. Araştırma teslim kontrolü, son cevaptan önce gösterilen her bağlantıyı açmalı.
- **B22 Kısmi todo güncellemesi ilk maddeyi sürüyor bırakıyor.** Bu durumda "Sıradaki:" iletisi zaten bitmiş bir maddeyi gösteriyor.
- **B25 Yerel modelde eyleme geçmeden uzayan düşünme kesilmiyor.** Cyber Coder Playwright görevinde bir tur, 900 sn boyunca tek araç çağırmadan yaklaşık 10.400 token yazdı. agent_team'de bir tur 767 sn'de 7.070 token yazdı. Kesme (`LOCAL_THINK_CAP`, `backend/app/agents/streaming.py`) eshop'ta iki kez devreye girdi ama bu iki turda girmedi. Koşulları incelenmeli.
- **B26 Uygulamanın kendi depo ipucu ilgisiz görevlere sızıyor.** Cyber Coder agent_team görevinde `gh repo view AppsTRDesign/AI-IQ-300` ve `gh api repos/...` çalıştırdı; argümanlar da yanlıştı. `backend/app/agents/prompts.py` içindeki depo ipucu yalnız uygulamanın kendisiyle ilgili sorularda verilmeli.
- **B2 MCP hata metni yalnız "### Error".** Sunucunun gerçek iletisi kayboluyor, model çağrının neden düştüğünü göremiyor.
- **B1 Playwright MCP açıkken yerleşik tarayıcı araçları MCP'ye gidiyor.** MCP `file://` sayfalarını açamıyor ve yerleşik motora düşülmüyor.
- **B15 Çalışma hatası olan sayfa teslim ediliyor.** EVREN'in e-mağazası `products.find is not a function` hatası verdi. Sepet 0'da kaldı ve görev yine "ok" bitti. Kullanıcının kendi projesinde sayfa hatası varsa tarayıcı kontrolü teslimi engellemeli.
- **B11 İş akışının CSV'sinde sürüm numarası yoktu** (EVREN ve 120B, wf_table). 550B ve Cyber Coder aynı akışla geçti. İncelenecek: arama adımının sonucu veya ai adımının istemi.

### 4.2 Model davranışı (uygulama hatası değil)

- EVREN `multi_file`: `inventory.py`'de eski ad kaldı, gizli testler düştü.
- EVREN / 120B `eshop`: istenen seçiciler yerine başkalarını kullandılar (`.add-btn`) ya da sepet yenilemede kayboldu.
- Cyber Coder `eshop`: 30 dakikada yalnız `index.html` ve `style.css` yazdı; `app.js` ve `products.json` yok (sebeplerden biri B25).
- 550B / 120B `agent_team`: team aracı reddedince raporu kendileri yazdılar (B21).

### 4.3 Test düzeneği hataları (giderildi)

- İş akışındaki seslendirme adımı "tts" adıyla aranıyordu. Araç `text_to_speech`; eşleşme artık alt dize ile yapılıyor.
- Boş bir `wf_news` dosyası "doldurulmamış başvuru yok" kontrolünü geçiyordu. Artık içerik isteniyor.
- `todo_project`, pytest'i yanlış klasörden çalıştırıyordu (ModuleNotFoundError). Artık önce proje kökünden çalıştırıyor.
- Todo kullanımı adımlardan sayılıyordu. Artık `todo` olaylarından sayılıyor ve üç bulut modeli yeniden puanlandı.
- İlk EVREN koşusunda (130459) Playwright MCP her görevde açıktı (B1). O koşu yalnız kanıt olarak tutuluyor; adil koşu 132629.

## 5. Olay: disk doldu

- 120B'nin App Factory sürüm aşamasında modelin zip'i kendini paketledi (B23). C: sürücüsünde boş alan 0 bayta indi; Cyber Coder ve 120B Playwright koşuları başlayamadı.
- **Silinenler:** saklanan test klasöründeki iki kontrolsüz zip (66,7 GB ve 4,6 GB). Ayrıca düzgün kapanamayan bir test klasöründe kalan bir anahtar kopyası (`secrets.json`) silindi. Artakalan `mysqld.exe` (B24) PID'si ile durduruldu.
- Test koşucusuna disk koruması eklendi. Boş alan 15 GB'ın altına inerse koşuyu iptal ediyor ve test klasöründeki 2 GB'tan büyük dosyaları siliyor. İki koşu bundan sonra yeniden yapıldı.
- Testlerden sonra saklanan 25 test klasöründe (yaklaşık 0,6 GB) anahtar kopyası yok. Artakalan veritabanı veya sunucu süreci de yok.

## 6. Plan

Öncelik sırasıyla. Her madde için test yazılacak. Ardından düşen görevler dört modelle, her seferinde tek model olacak şekilde yeniden koşulacak.

- [x] **P1 (B17, B2, B1)** Yalnız Google sunucuları reddedilsin ve her biri kendi iletisini versin. Playwright MCP gerçek çağrı alsın. MCP'nin gerçek hata metni aktarılsın. `file://` sayfası açılamazsa ya da MCP düşerse yerleşik tarayıcı motoruna geçilsin.
- [x] **P2 (B23)** Komutlar için görev başına disk büyüme sınırı ve boş alan tabanı gelsin; sınır aşılırsa koşu durdurulsun ve kullanıcıya bildirilsin. App Factory sürüm aşaması `dist/`, arşivler, `node_modules` ve `.git` klasörlerini dışarıda bırakan bir paketleyici sunsun.
- [x] **P3 (B24)** Görevin başlattığı süreçler o göreve ait olsun ve görev bittiğinde de uygulama kapandığında da durdurulsun. Veritabanı gereken projelerde yapılandırılmış WSL MariaDB öncelikli olsun.
- [x] **P4 (B21)** Havuz yoksa team aracı geçerli modelle çalışsın ve esnek üye biçimlerini kabul etsin.
- [x] **P5 (B3, B4, B22)** Kod bloklu duyuru veya plan turu bitirmesin. Çitli ```todo listesi todo çağrısına dönsün. Kısmi todo güncellemesinden sonra "Sıradaki:" doğru maddeyi göstersin.
- [x] **P6 (B5, B6, B15, B20)** Teslim kanıtları:
  - hesap için bir çalıştırma şart olsun;
  - "testler geçti" için gerçek bir test koşusu şart olsun;
  - kullanıcının kendi projesindeki sayfa hataları teslimi engellesin;
  - gösterilen bağlantılar son cevaptan önce açılsın.
- [x] **P7 (B25, B26)** Yerel modelde eyleme geçmeden uzayan düşünme her görev türünde kesilsin. Depo ipucu yalnız uygulamayla ilgili sorularda verilsin.
- [x] **P8 (B9, B10, B11)** İş akışı taslakları:
  - yerel modeller için JSON modu açılsın;
  - onarım ipuçları geçerli adım adlarını listelesin;
  - hiçbir adımı yapılmamış koşu "ok" sayılmasın;
  - wf_table'daki sürüm kaybı incelensin.
- [x] **P9 (B12, B19, B7, B8)** App Factory aşamaları koşu kaydına yazılsın. Aşama bütçesi belgeler ve tarayıcı testi için süre ayırsın. Uygulamanın kendi notları asla dosyaya yazılmasın. Üçüncü taraf sitelerin uyarıları görevi engellemesin.
- [ ] **P10** Yeniden koşu: düşen görevler dört modelle, her seferinde tek model. Ardından tam test paketi, e2e, TR/EN belgeler ve temiz zip.

P1–P9 uygulandı. Yeniden test sonuçları ve açık işler: [INCELENECEKLER_2026-12-08.tr.md](INCELENECEKLER_2026-12-08.tr.md).
