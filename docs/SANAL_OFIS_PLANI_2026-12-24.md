# Sanal Ofis planı (2026-12-24, v1.7.5 üstüne)

Durum: **uygulandı, v1.7.6 ile geliyor** (2026-12-25). Ofis, sol menüde Otomasyonlar'ın altında. Açık kalanlar 15. bölümde.
Kaynaklar: Codex'in `AI-IQ-300-Ofis.html` gösterisi (demo, canlı değil), Codex'in 18 maddelik önerisi, bizim kodumuz.

İşaretler: `[x]` kanıtla kapandı, `[~]` kısmen doğrulandı, `[ ]` açık.

## 1. Ne yapıyoruz

Çalışan ekibi 3B bir ofiste canlı gösteren ve oradan yöneten ayrı bir sekme. Masadaki her karakter gerçek bir ajandır (havuz modeli, Codex, Claude Code, Antigravity). Bilgisayarda, telefonda ve küçük pencerede aynı ofis görünür. Görünüm kapalıyken iş sürer; açınca ofis o anki durumdan devam eder.

**Üç değişmez kural**
1. **Ofis uydurmaz.** Her hareketin arkasında gerçek bir olay vardır. Olmayan bilgi boş kalır, tahmin edilmez.
2. **İş animasyonu beklemez.** Ajan görevi aldığı anda başlar, yürüyüş arkadan gelir.
3. **Ofis jeton harcamaz.** Hiçbir hareket için modele ek çağrı ya da ek araç yoktur.

## 2. Codex gösterisinin incelemesi

Dosya çalıştırıldı, kodu okundu. Gösteri olarak iyi; görünümü ve yürüyerek teslim fikri alınacak.

| Konu | Gösteride | Bizde olacak |
|---|---|---|
| Görünüm | Sıcak, temiz izometrik ofis, yumuşak gölge | Aynı dil, daha zengin sahne, koyu tema |
| Karakterler | Kodla çizilmiş; yürüme, yazma, teslim var | Aynı yöntem, daha çok duruş ve ifade |
| İş | Anahtar kelimeyle ajan seçer, hazır metin verir | Gerçek görev ve gerçek sonuç |
| Eş zamanlılık | Tek iş yürür | Aynı anda 6 üye ve birden çok görev |
| Yol | Sabit noktalar | Engelleri tanıyan yol bulma |
| Dil | Yalnız Türkçe | 8 dil, Arapça sağdan sola |
| Yük | Karede yaklaşık 130 çizim çağrısı, boşken de sürekli çizim | Boşta neredeyse sıfır |
| Boyut | Betik 522 KB, sıkışınca 136 KB | Yalnız ofis açılınca yüklenir |

Küçültülmüş kodu kopyalanmaz; sahne okunur kaynak olarak yeniden yazılır.

## 3. Bizde hazır olan

- **Olay akışı:** `/ws/events` kopunca kaçanı tamamlar, uzun kopuşta tam durumu gönderir. İkinci bağlantı açılmaz.
- **Ekip bilgisi** (`agents/team.py`): durum, model, iş türü, adım, dosyalar, kimi beklediği, jeton, rapor, ekip mesajları, ortak görevler.
- **Dışarıdan gelen işler** (`mcp_live.py`): Claude, ChatGPT, VS Code gibi programların çağrıları.
- **Sayfa kapalıyken çalışma:** görev sunucuda yürür. `launcher.py --keep` uygulamayı penceresiz tutar, kapanırsa yeniden açar.
- **Uzaktan erişim:** eşleşmiş telefon, internet adresi, bildirim, telefondan onay.

## 4. Önce kapanması gereken eksikler

Kod okunurken bulundu.

- [~] Bulgu 460: Sohbetten başlayan görev sürerken bilgisayar uykuya geçebilir.
  - Sebep: Uyku engelini yalnız otomasyon ve uzaktan kontrol çağırıyor.
  - Çözüm: Her çalışan görev engeli tutar, bitince bırakır. Var olan ayar geçerli kalır.
  - Kabul: Uyku süresi 5 dakika iken 20 dakikalık görev biter.
  - Yapılan: Çalışan her görev uyku engelini tutuyor. 20 dakikalık deneme yapılmadı.
- [~] Bulgu 461: 10 dakika yanıtlanmayan onay "hayır" sayılıyor.
  - Sebep: `approvals.py` içinde sabit 600 saniye.
  - Çözüm: Süre ayar olur, bildirim yinelenir. Süre dolarsa "reddedildi" değil "yanıtlanmadı" yazılır.
  - Kabul: 40 dakika sonra telefondan verilen onayla iş kaldığı yerden sürer.
  - Yapılan: Ayarlar > Güvenlik > onay süresi (varsayılan 120 dakika, 0 = süresiz). Telefon boyutundaki ikinci pencereden verilen yanıt işi sürdürdü, kart bilgisayarda da kalktı. 40 dakikalık bekleme denenmedi.
- [x] Bulgu 462: Uygulama yeniden başlayınca yarım kalan görev "devam et" yazılmasını bekliyor.
  - Çözüm: İsteğe bağlı "Kesilen işe kendiliğinden devam et". Biten parçalar yinelenmez, en çok 2 deneme. Gönderildiği doğrulanamayan ileti ya da yayın varsa durur ve sorar.
  - Kabul: 4 üyeli işin ortasında uygulama kapatılır; açılınca yalnız bitmemiş parçalar çalışır.
  - Kanıt: 5 üyeli iş, 2 parça bitince uygulama öldürüldü. Açılıştan 12 sn sonra iş kendiliğinden sürdü, yalnız kalan 3 parça çalıştı, iş tamam bitti; senaryolu sahte modelle (simülasyon). Ayar kapalı gelir: Ayarlar > Güvenlik.
- [x] Bulgu 463: Üyenin onay beklediği yalnız metinden anlaşılıyor, ayrı bir durumu yok.
  - Çözüm: Kartta `waiting: approval | member | limit` alanı.
  - Kabul: Üç bekleyiş ofiste ve görev panosunda ayrı görünür.
  - Kanıt: Onay ve arkadaş bekleyişi ekranda görüldü (senaryolu sahte modelle (simülasyon)). Kota bekleyişi aynı alandan okunur, canlı görülmedi.
- [x] Bulgu 464: Kullanıcı tek üyeyi durduramıyor, tek üyeye yazamıyor.
  - Çözüm: Üye başına durdurma ve kullanıcıdan üyeye mesaj. Mesaj üyenin sonraki adımında okunur; ofis "bekliyor" ya da "okundu" gösterir.
  - Kabul: Bir üye durdurulur, ona bağlı parça "başlamadı" der, ötekiler sürer.
  - Kanıt: Deniz ofisten durduruldu; Mert "Başlamadı: Deniz işini bitirmedi" dedi, ötekiler sürdü. Üyeye yazılan mesaj ulaştı ve okundu (senaryolu sahte modelle (simülasyon)).
- [x] Bulgu 465: Üyelerin değişmez kimliği yok; her küçük değişiklikte bütün pano raporlarla birlikte gönderiliyor.
  - Çözüm: Üyeye `id`. Ofise yalnız değişen kişinin kısa durumu gider, rapor istenince okunur.
  - Kabul: 6 üyeli görevde ofis akışı saniyede 10 KB'ı geçmez.
  - Kanıt: 6 kişilik işte 54 saniyede 37,9 KB: saniyede 0,71 KB.
- [x] Bulgu 466: MCP ile gelen işler olay akışına hiç yazılmıyor, kart onları kendisi soruyor.
  - Çözüm: `mcp_live.py` adımın başını ve sonunu akışa bildirir. Yeni MCP aracı yok.
  - Kabul: VS Code'dan başlatılan `ask_models` işi 1 saniye içinde ofiste görünür.
  - Kanıt: VS Code adıyla `/mcp` üzerinden gelen `ask_models` 0,4 saniyede iki modeliyle göründü. VS Code'un kendisiyle denenmedi.
- [x] Bulgu 467: Görev verme ve devir ayrı bir olay değil; yalnız panodaki farktan anlaşılıyor.
  - Çözüm: Kimlikli devir olayı (5. bölüm). Aynı kimlik ikinci kez oynatılmaz.
  - Kabul: Bağlantı kopup gelince hiçbir teslim yinelenmez.
  - Kanıt: 8 devrin her biri bir kez geldi. Bağlantı kesilince ofis donup uyarı gösterdi, gelince uyarı kalktı ve tam durumla yenilendi.
- [x] Bulgu 468: Ekip çalışırken uygulama kapanırsa biten parçalar da baştan yapılıyordu (deneme sırasında bulundu).
  - Sebep: Görevin kaydı yalnız bütün ekip bitince diske yazılıyordu.
  - Çözüm: `team.py`, bir parça durum değiştirince ya da dosya yazınca kaydı da yazar.
  - Kabul: Bulgu 462'nin denemesinde biten parçalar yeniden çalışmaz.
  - Kanıt: Düzeltmeden önce 5 parçanın 5'i, sonra yalnız bitmemiş 3'ü çalıştı.

### Gerçek modelle denerken bulunanlar

- [x] Bulgu 469: Onay kartında yalnız klasör yazıyordu, işin kendisi görünmüyordu.
  - Çözüm: `agent_tools.py` ve `office.py`, onaya görevin metnini de koyar.
  - Kanıt: Gerçek Codex + Claude Code denemesinde kartta görev metni göründü.
- [x] Bulgu 470: Codex'in yeni sürümü her komutu bir de sarmalayıcı adım olarak yazıyor, adımlar iki kez sayılıyordu.
  - Çözüm: `cli_agents/codex.py` sarmalayıcıyı atlar.
- [x] Bulgu 471: Komut satırını PowerShell'in uzun yolu dolduruyordu.
  - Çözüm: `plain_command()` yalnız komutu gösterir. Müdürün satırında da kullanılır.
- [x] Bulgu 472: Kişilerin satırında tam dosya yolları, `js`, `*` ve `file:///…` gibi anlamsız yazılar çıkıyordu.
  - Çözüm: `office.py` `_where`, `_line`: yalnız dosya adı ya da hiçbir şey.
- [x] Bulgu 473: Boştaki üyeler ofiste görünmüyordu.
  - Çözüm: Ekipteki herkes adı ve rolüyle dinlenme köşesinde durur.

### İkinci tur: ekip, pano, toplantı

- [x] Bulgu 474: Ekip kalıcı değildi; her işte model seçiliyordu, adlar değiştirilemiyordu.
  - Çözüm: `office_team.py`, `data/office.json`: ad, yüz, rol, model, not.
- [x] Bulgu 475: Müdür kimin ne yaptığını bilmeden dağıtıyordu.
  - Çözüm: 12 hazır rol ve düzenlenebilir görev tanımları, 8 iş türü. İş türü seçilince ekip kurulur, tanımlar müdüre ve üyeye verilir.
- [x] Bulgu 476: Görev panosu yoktu.
  - Çözüm: Planlı, yapılacak, çalışıyor, sizi bekliyor, bitti. Aynı anda bir iş; "Hemen başlat" ile yan yana.
- [x] Bulgu 477: Bir üye ötekine sorunca yanıtı beklemeden tahminle ilerliyordu.
  - Çözüm: `team_message` `ask`: en çok 60 sn yanıt bekler. Claude Code üyeleri arkadaşlarının yazdıklarını adım aralarında da duyar (kanca).
  - Kanıt: Gerçek denemede Ece ile Can birbirine sordu, adları teyit etti, iki dosya ilk seferde uyuştu. Kancanın tek başına mesaj taşıdığı ayrıca ölçülmedi.
- [x] Bulgu 478: Ekibin ortak hafızası yoktu.
  - Çözüm: Ekip projesi; kararlar ve notlar her işe verilir.
  - Kanıt: İkinci gerçek işte ekip, ilk işin düzenini kendiliğinden örnek aldı.
- [x] Bulgu 479: Ofis ile otomasyonlar ayrıydı.
  - Çözüm: Süreli işler otomasyonların zamanlayıcısını kullanır; akışlarda "Ekibe görev ver" adımı var. Mesai, sabah toplantısı, akşam özeti, haftalık rapor hazır ve kapalı gelir.
  - Kanıt: Bir dakika sonraya kurulan iş saatinde kendiliğinden başladı ve bitti (simülasyon).
- [x] Bulgu 480: Uygulama kapanınca çalışan görev panoda sonsuza dek "çalışıyor" kalıyordu.
  - Kanıt: Yeniden açılışta "durdu" oldu, sürdürülebildi (simülasyon).
- [x] Bulgu 481: Müdür ekibi toplayıp tartıştıramıyordu.
  - Çözüm: `office` aracı `meeting`: 1–3 tur, herkes aynı anda konuşur, sonraki turda birbirine yanıt verir.
  - Kanıt: Gerçek işte 3 kişi, 2 tur, 29 saniye.
- [x] Bulgu 482: Verilen karar kaybolabiliyordu.
  - Çözüm: `decide`: karar ekip hafızasına ve sohbete yazılır.
- [x] Bulgu 483: Müdür panoyu ve takvimi yönetemiyordu.
  - Çözüm: `add`, `start`, `done`, `remove`, `schedule`, `unschedule`. Takvime yazmak onay ister.
- [x] Bulgu 484: Araçları metin içinde yazan modellerin arkadaşına yazdığı her mesaj "boş mesaj" diye kayboluyordu.
  - Sebep: Etiket arasındaki metin yanlış alana konuyordu.
  - Çözüm: `team.py` `_visible_and_calls`.
- [x] Bulgu 485: `.tmp/` içindeki deneme dosyaları teslim edilen dosyalar arasında görünüyordu; müdürün yazdığı stil ve betik dosyaları ise görünmüyordu.
  - Çözüm: `office.py` `paths`, `office_team.py`.
  - Kanıt: İngilizce gerçek işte liste tam üç dosya: tip.html, tip.css, tip.js.
- [x] Bulgu 486: Ekip toplantı odasına geç varıyor, kapıda birbirini fazla bekliyordu.
  - Çözüm: `stage.js`: uzun yol 1,6 kat hızlı yürünür.
  - Kanıt: Aynı simülasyonun 17. saniyesinde önce 6 kişiden 1'i, düzeltmeden sonra 6'sı da yerindeydi.

### Üçüncü tur: bulut ekibi ve anlık konuşma
- [x] Bulgu 487: Hiçbir müdür toplantıya kişi seçemiyor, süreli işe zaman veremiyordu.
  - Sebep: Liste ve nesne değerleri araca JSON metni olarak geliyor, `office` aracı onları açmıyordu.
  - Çözüm: `office_tools.py` `_opened`.
  - Kanıt: Bulut müdürü Ece ve Can'ı toplantıya çağırdı, ikisi konuştu, karar yazıldı.
- [x] Bulgu 488: İşini bitirmiş üyeye yazılan mesaj sessizce kayboluyordu.
  - Çözüm: Gönderene söylenir, müdürün raporuna eklenir.
- [x] Bulgu 489: Üyenin kullanıcıya verdiği yanıt hiç görünmüyordu.
  - Çözüm: `team_message to="user"`.
- [x] Bulgu 490: Sayfaya yazılan metin "neyle uğraşıyor" satırında görünüyordu.
- [x] Bulgu 491: Müdüre yazılan soru ekip bitene kadar sırada, üyeye yazılan sonraki adıma kadar bekliyordu.
  - Çözüm: `office_talk.py`: kişi işinin yanında, kayıtlı gerçeklerden yanıtlar. Kendi modeli 6 saniye susarsa havuzdan bir başkası da sorulur. İş isteği işe eklenir, soru eklenmez.
  - Kanıt: Bulut işinde müdür 2,2 saniyede, üyeler 14–15 saniyede yanıtladı (bekleme o zaman 12 saniyeydi). İş durmadı.
- [x] Bulgu 492: "30 adım" yazıyor, adımların içi görünmüyordu.
  - Çözüm: `member_log.py`: her adımın düşüncesi, girdisi, sonucu ve süresi; iş bitince sohbetin klasöründe kalır.
- [x] Bulgu 493: Rapor tek bir dev başlık gibi görünüyordu.
  - Sebep: Satır başları siliniyordu.
  - Çözüm: Satırlar korunur; rapor kartı ilk bölümü gösterir, tamamı pencerede açılır.
- [x] Bulgu 494: Reddedilen ekip çağrısı odada "team" adlı bir kişi gibi duruyordu.
- [x] Bulgu 495: Görev panosu kartında takım mesajları düz metindi, tek üye ve kısa liste büyük boşluk bırakıyordu.
  - Çözüm: `TaskBoard.jsx` yeniden yazıldı: sohbet görünümü, tıklanan üye, boşluksuz yerleşim.
- [x] Bulgu 496: Ofisin yeni işi, önceki işin dosyalarının üzerine yazdı (yeni index.html, eski index.html'in yerine).
  - Çözüm: `office_team.others_here`: müdüre önceki işlerin dosyaları söylenir, yeni iş kendi klasörünü alır.
- [x] Bulgu 497: Müdürün modeli ofisten seçilemiyordu.
  - Çözüm: Ekip sayfasında seçilir; ana sohbetin modeliyle tek seçimdir.
- [x] Bulgu 498: Ekip hafızası tek uzun listeydi.
  - Çözüm: İşe göre ya da türe göre gruplanır; her öğrenilen, öğrenildiği işi bilir.
- [x] Bulgu 499: Bir üyenin modeli ilk adımından önce 400 saniye yalnız düşündü, iki kişi onu bekledi.
  - Çözüm: `team.py` `MEMBER_THINK_S`: bulut üyesi 75 saniye yalnız düşünürse (önce 150 idi) düşündüğüyle işe geçirilir.
- [x] Bulgu 500: Test eden kişi hatayı kendisi düzeltiyor ya da işini bitirmiş birine yazıyordu; bu yazıyı kimse okumuyordu.
  - Çözüm: `team_return`: parça raporla yapan kişiye döner, o düzeltirken test eden bekler, sonra yeniden bakar. Test ve inceleme rolleri başkasının dosyasını yazamaz. Üç turdan sonra karar müdürün.
- [x] Bulgu 501: Müdür ekip çalışırken kimseye soru soramıyor, üyeler müdüre ulaşamıyor, uzun adımdaki kişi bir dakika yanıt vermiyordu.
  - Çözüm: `office_talk.between` ve `look`: soru işin yanında yanıtlanır; müdür kullanıcı isteyince ya da bir parça bitince ekibe sorar, söyler.
  - Kanıt: Gerçek bulut işinde "ekibe sorar mısın" 20,8 saniyede yanıtlandı: müdür üç kişiye sordu, üçü yanıtladı, müdür özetledi. İş durmadı.
- [x] Bulgu 502: Düşünen modelin ne düşündüğü ancak adım bitince görülüyordu.
  - Çözüm: `member_log.think`, `office.minds`, `Mind.jsx`: düşünce yazıldıkça akar. Yalnız sayfa bakarken istenir.
- [x] Bulgu 503: Adımın içinde aracın alan adları ve modele yazılan iç not görünüyordu ("text:", "to: user"); bazı adımlarda ne yapıldığı hiç yazmıyordu.
  - Çözüm: `member_log._given`: komutun, mesajın ve metnin kendisi görünür; ayarlar ayrı, küçük bir satırdadır.
- [x] Bulgu 504: Bir üye boş notu beş kez kaydetti ve her seferinde "kaydedildi" yanıtını aldı.
  - Çözüm: `remember` boş notu reddeder ve neyin eksik olduğunu söyler; kendi önerisini silebilir.
- [x] Bulgu 505: Müdür işi dağıtıp son kişi bitene kadar bekliyordu; yapılacaklar listesi 0/4'te kalıyordu.
  - Çözüm: `office_talk.look` ve `team.check`: her parça raporu, dosyaları ve gerçek adımlarıyla denetlenir. Listeyi `team._tick` işaretler.
- [x] Bulgu 506: İşini bitirmiş birine söylenen değişiklik yapılmıyordu.
  - Çözüm: `team.hand_back`: müdürün ya da kullanıcının isteği parçayı yeniden açar; ekip bu bitmeden dağılmaz.
- [x] Bulgu 507: Takılan ya da aynı adımı yineleyen üyeyi kimse fark etmiyordu.
  - Çözüm: `team.watch`: 260 saniye adım yoksa ya da aynı adım dört kez geldiyse müdür sorar. Bir üyeye en çok üç kez. Gerçek işte bu durum bir daha oluşmadı.
- [x] Bulgu 508: Test eden kişi, denetlenecek dosyalar yokken başlıyordu.
  - Çözüm: "after" kişi adını da tanır; test ve inceleme parçası yapanları bekler.
- [x] Bulgu 509: Müdür "eksik yok" derken de parçayı geri veriyordu.
  - Çözüm: Denetim "CHECK OK" ya da "CHECK WRONG" ile başlar; yalnız ikincisi geri verir.
- [x] Bulgu 510: Bir üyenin modeli kullanılamayınca başka model sessizce çalışıyordu (NVIDIA 550B bu hesapta kapalı, HTTP 404).
  - Çözüm: Kişinin alanında hangi modelin yerine hangisinin çalıştığı yazar.
- [x] Bulgu 511: Müdür iş dağıtmadan önce 250 saniyeden uzun düşünüyordu; üyelerin tarayıcı kullanıp kullanamadığını bilmiyordu.
  - Çözüm: Ekip aracının ve ekip notunun metni bunu söyler; işin kodunu yapan kişi düşünür. Aynı iş 73, 50 ve 50 saniyede dağıtıldı.
- [x] Bulgu 512: Müdür raporda bir üyenin modelini yanlış yazıyordu.
  - Çözüm: Sonuç satırı, parçayı gerçekten yapan modeli söyler.
- [x] Bulgu 513: Üyenin sonradan sildiği deneme dosyası teslim listesinde görünüyordu.
  - Çözüm: Olmayan dosya listelenmez.
- [x] Bulgu 514: Üyenin modeli kapalıysa parçayı kimse yapamıyordu.
  - Çözüm: Yerine müdürün bulut modeli çalışır ve bu yazılır.
- [x] Bulgu 527: İş biten üye müdüre, müdür de ona doğru yürüyordu.
  - Çözüm: Teslimler artık yürüyerek yapılmaz; kâğıt uçak katlanır, atılır, yakalanır. Yürüyüş yalnız toplantıya gidiş dönüşte kaldı.
- [x] Bulgu 528: Müdürün cevabında uygulamanın iç satırı görünüyordu ("WORK: yes").
  - Çözüm: Satır, yanıtın neresinde olursa olsun ayıklanır.
- [x] Bulgu 529: Kullanıcının yazdığı mesajda yazan belli değildi; komutlar ön yüzde uzun uzun yazıyordu.
  - Çözüm: Mesajın üstünde "Siz → Deniz" yazar. Ön yüzde yalnız kısa adım adı durur, ayrıntı kişinin sayfasındadır.
- [x] Bulgu 530: "Herkese" yazınca yalnız işi süren üyeler yanıtlıyordu.
  - Çözüm: Müdür ve işini bitirenler de birer kez yanıtlar. Biten parçayı bu mesaj yeniden açmaz; gerekirse müdür açar.
- [x] Bulgu 531: Tarayıcı durgun sayfada bir yazıyı 15 saniye bekliyordu; Deniz bunu beş kez yaşadı (81 saniye).
  - Çözüm: Hiçbir şey yüklenmiyor, oynamıyor ve değişmiyorsa bekleme 4 saniye sonra biter. Süre verilmişse o süre geçerlidir.
- [x] Bulgu 532: Ortak bir sayfada hangi dosyanın neyi tanımlayacağı yazılmıyordu; üye bunu 70 saniye düşündü.
  - Çözüm: Müdür iki parçaya da aynı listeyi yazar: öğe kimlikleri, işlevler ve her birini tanımlayan dosya. Bütünün denetimi test edenindir.
- [x] Bulgu 533: İş bittikten sonra istenen değişikliğe müdür "yapıyorum" diyordu, oysa kimse çalışmıyordu.
  - Çözüm: İşin kapandığını bilir; ne değişeceğini söyler. İş "İşe devam et" ile açılır.
- [x] Bulgu 534: Bekleme adımının ikinci seçeneği hata sayılıyordu; 13 başarısız tarayıcı adımının 12'si buydu.
  - Çözüm: Seçeneklerden biri gerçekleşince adım başarılıdır.
- [x] Bulgu 535: Sayfadaki `let` değişkenleri boş okunuyor, `C:\` yolu geri çevriliyor, henüz olmayan klasör kırmızı görünüyordu.
  - Çözüm: Üçü de düzeltildi; olmayan klasör artık bir bilgi satırıdır.
- [x] Bulgu 536: Yeniden açılan parça önceki raporunu yitiriyordu; üye "henüz yazmadım" diyordu.
  - Çözüm: Rapor yeni tur bitene kadar durur.
- [x] Bulgu 537: Müdür denetlerken parçayı gereksiz açıyor, aynı kişiye hem emir hem soru yazıyordu.
  - Çözüm: Kişi başına tek satır. Emir varsa soru gitmez; üyelere yazılan söz kullanıcıya gösterilmez.
- [x] Bulgu 538: Yanıtsız kalan NVIDIA isteği iki kez 60 saniye bekliyordu.
  - Çözüm: İlk parça 30 saniyede gelmezse istek yenilenir.
- [x] Bulgu 539: Kâğıt uçaklar kayboluyor, havada donuyor, sıçrıyor ya da iki kez iniyordu.
  - Çözüm: Her uçuşun tek sahibi ve kendi saati var. Bağlantı kopunca en çok son 10 teslim oynatılır.
- [x] Bulgu 540: Ekran görüntüleri ekran kartına topluca gidiyordu (63 ms) ve açılış donuyordu.
  - Çözüm: Yalnız değişen parçalar, kare başına bir tane gider. 50 ms üstü duraklama 4'ten 0'a indi.
- [x] Bulgu 541: İş sırasında üyeden istenen araştırma yapılmıyordu; üye "aracım yok" diyordu.
  - Çözüm: Yanıtlayan, üyenin araçlarını bilir ve işi üstlenir. Can isteği 1–2 saniyede aldı, web'de araştırıp kaynaklarıyla yazdı.
- [x] Bulgu 542: Yan iş sıradaki kişiyi 49 saniye bekletiyordu.
  - Çözüm: Yan iş üyenin parçasının yanında yürür, kimse onu beklemez.
- [x] Bulgu 543: Kodlama ajanı, çalışırken yazılan isteği hiç görmüyordu.
  - Çözüm: İstek kaydedilir; parça biter bitmez kendisine iletilir.
- [x] Bulgu 544: İki dosya birbirine uymuyordu (parametresiz çağrılan işlevler); hatayı iki tur sonra test eden buldu.
  - Çözüm: Ortak listede her işlevin çağrılışı yazar; müdür dosyaları yan yana denetler.
- [x] Bulgu 545: İş bittikten sonraki istek ekibi yitiriyor ve aynı adla boş bir sayfa açıyordu.
  - Çözüm: Aynı sohbet ve ekiple sürer, önceki konuşma üstte durur.
- [x] Bulgu 546: Pano kalabalıktı: tekrarlanan metinler, yanıtlarda HTML ve Markdown kalıntıları.
  - Çözüm: Pano ay ve hafta görünümlü bir takvim oldu. Güne basınca o günün işleri isteği, yapanları, süresi, dosyaları ve sonucuyla açılır.
- [x] Bulgu 547: Yeni görevde tarih yoktu; işlerin günü kaydedilmiyordu.
  - Çözüm: Tarih ve saat seçilir, iş zamanı gelince kendisi başlar. Seçilmezse o an yazılır. Uygulama kapalıyken geçen işin zamanı söylenir.
- [x] Bulgu 548: Mesai, sabah toplantısı, akşam özeti ve haftalık raporun hangi iş için olduğu belli değildi.
  - Çözüm: Dördü de seçilen işe bağlanır; o işin isteğini, dosyalarını ve son sonucunu bilerek çalışır.
- [x] Bulgu 549: Ekip hafızasında tek grup ekranın yarısını boş bırakıyordu.
  - Çözüm: Solda işler, sağda seçilen işin kararları ve öğrendikleri; tek iş bütün genişliği kullanır. Arama eklendi.
- [x] Bulgu 550: Ekibin projesi seçiminde arama yoktu, aynı adlı projeler ayırt edilmiyordu.
  - Çözüm: Arama, kuruluş tarihi, son iş ve iş sayısı eklendi. Aynı adlı ikinci proje numara alır.
- [x] Bulgu 551: Adsız verilen işler aynı sözcüklerle başlayan uzun adlar taşıyordu.
  - Çözüm: İşe kısa ve anlaşılır bir ad konur; elle verilen ada dokunulmaz.
- [x] Bulgu 552: Uygulama yeniden açılınca, süren işin önceki turları görünmüyordu.
  - Çözüm: Önceki turlar sohbet kaydından okunur (en çok 6).
- [x] Bulgu 553: Zamanlı bir iş ofiste iki sekme açıyordu.
  - Çözüm: Yalnız ekibe iş veren otomasyon ayrı sayfa açmaz.
- [x] Bulgu 554: Yeniden süren işin süresi yalnız son turu gösteriyordu.
  - Çözüm: İlk başlangıç saati ve bütün turların toplam süresi yazar.
- [x] Bulgu 555: Telefondan planlanan iş, zamanı gelince onay sormadan çalışabilirdi.
  - Çözüm: Telefon için onay açıksa planlanan iş de her riskli adımda sorar.
- [x] Bulgu 556: Zamanlı işin isteği "Siz" adıyla, iç açıklamasıyla görünüyordu.
  - Çözüm: "Zamanlı iş" yazar; açıklama yalnız modele gider.
- [x] Bulgu 557: Üyeler işin ne kadar süreceğini uyduruyordu ("bir saatten az").
  - Çözüm: Süre tahmini vermez, sormaz; kalan adımları ve ekibin son işlerinin gerçek süresini söyler.
- [x] Bulgu 558: Takvimde geçmiş bir gün seçilip iş eklenebiliyordu.
  - Çözüm: İş yapılmamış geçmiş günler kapalıdır, yapılmış olanlar yalnız okunur. Geçmiş tarih ya da saat sunucuda da reddedilir.
- [x] Bulgu 559: Denetçinin bulduğu hata, dosyayı yapana değil denetçiye geri gidiyordu; aynı iş ikinci kez dağıtıldı.
  - Çözüm: Hata doğrudan dosyayı yapana gider; düzelince denetçi yalnız onu yeniden denetler.
- [x] Bulgu 560: Üye raporu 1.500 karakterde kesiliyordu; müdür denetlerken ilk 700'ünü görüyordu. Denetçinin bulduğu üç sorun ne müdüre ne kullanıcıya ulaştı.
  - Çözüm: Bulut müdürde 8.000 karakter taşınır, müdür denetlerken tamamını okur. Daha uzunu ortasından kısalır, sonu kalır. Dosya yolları proje klasöründen başlar.
- [x] Bulgu 561: Aynı işte ikinci ekip kurulunca ilk yazanlar "Ekip üyesi" adıyla, müdürün yüzüyle görünüyordu.
  - Çözüm: Ayrılanların adı ve yüzü işin kaydında kalır.
- [x] Bulgu 562: Müdür ile üye, iş başlarken birbirine art arda uçak atıyordu.
  - Çözüm: Uçak yalnız iş dağıtılınca, parça bitince, hata geri verilince ve düzeltilince uçar. Soru ve kısa söz konuşma balonudur.
- [x] Bulgu 563: Rapor penceresinde tablo sütunları sözcük ortasından bölünüyor, başlık ve metin bitişik duruyordu.
  - Çözüm: Bütün pencerelerin başlığı, boşlukları ve çizgileri eşitlendi; rapor kılavuzun okuma düzenini kullanır. Açık, koyu ve telefon görünümünde bakıldı.

Düşünme seviyesi bulguları (515–526) ayrı belgede: [DENETIM_DUSUNME_2026-12-24.md](DENETIM_DUSUNME_2026-12-24.md).

## 5. Mimari

| Yol | Artısı | Eksisi |
|---|---|---|
| A. HTML gösterisini çerçeve içinde açmak | Hızlı | Dil, tema, onay ve bakım ayrı kalır |
| **B. Uygulamanın içinde ayrı sekme + tek durum kaynağı (öneri)** | Tek akış; telefon ve küçük pencere aynı parçayı kullanır | Baştan yazılır |
| C. 2B çizim | En hafif | İstenen etkiyi vermez |

```
sohbet + ekip ─┐
otomasyon      ├─► backend/app/office.py ─► /ws/events "office" ─► 3B ofis
MCP işleri ────┘      tek ve kısa durum                       └─► liste görünümü
```

Codex olay çevirisini ön yüzde öneriyor. Biz sunucuda yapacağız: MCP işleri ve otomasyonlar ön yüzde zaten yok, telefona da gereksiz veri gitmez. Ön yüzde yalnız durumdan harekete çeviri kalır.

**İki tür olay**
- **Kişi durumu:** kişinin son halinin tamamı. Biri kaybolsa sonraki düzeltir. Kişi başına saniyede en çok 4; onay, hata ve bitiş hemen gider.
  `id, task, title, role, kind, model, state, doing, what, files, waiting, after, steps, tokens, since`
- **Devir:** bir kez olan şey, kimliğiyle.
  `id, kind: assign | handoff | message | report, from, to, files, summary`

`GET /api/office` açılışta tam durumu verir. Metinler ve yollar canlı karttaki gizleme kurallarından geçer. Maliyet yalnız gerçekten bildiren ajanda (Claude Code) görünür.

**Ön yüz:** `frontend/src/office/`: `OfficeView`, `scene`, `character`, `motion`, `path`, `camera`, `OfficePanel`, `Inspector`, `ListView`. Sahne React'ten ayrı durur. Yalnız `three` (MIT) eklenir, uygulamanın içinde paketlenir, CDN yok.

## 6. Ofis nerede duracak

**Ayrı bir sekme** (kullanıcı kararı, 2026-12-24): sol menüde Otomasyonlar'ın hemen altında **Ofis**. `+` menüsüne eklenmez.

- Sekme kendi başına tam bir sayfadır: katlar, sahne, ekip akışı ve görev kutusu. Çalışan bütün işler burada görünür.
- Yeni iş doğrudan buradan verilir; ekip üyeleri de görev kutusunun yanında seçilir. İş yine normal bir sohbet olarak kaydedilir ve istenince sohbette açılır.
- Sekme simgesinde küçük işaret: çalışan iş varsa nokta, onay bekleyen varsa sayı.
- Sohbetteki görev panosunda "Ofiste izle" düğmesi o işin katını açar.
- Sekmeler arasında geçince iş, geçmiş ve oturum etkilenmez. Sekme kapalıyken sahne çizilmez.
- Telefonda aynı sekme menüden açılır.

## 7. Ofis nasıl görünecek

```
┌ AI IQ 300 · Ofis ───────────────────── 5 çalışıyor · 1 onay bekliyor ┐
│ Katlar        ┌───────────────────────────────┐ │ Ekip akışı         │
│ ● Mağaza sit. │  Müdür   Toplantı  Araştırma  │ │ Kodcu → Testçi     │
│ ○ Rapor       │  ── koridor ───────────────── │ │ "sepet.js hazır"   │
│ ◐ VS Code işi │  Yazılım  Test     Tasarım    │ │ ✋ Onay: npm install│
│               │  Yazı     Kahve köşesi        │ │   [İzin ver][Reddet]│
│               └───────────────────────────────┘ │ Ekibe görev yaz… ↑ │
└ 3B | Liste    − ⌂ +   ↺ ↻   Takip   Tam ekran   Küçük pencere ──────┘
```

- **Kat:** Her çalışan görev bir kattır: müdür (ana model) ve en çok 6 üye. Dışarıdan gelen işte müdürün yerinde bağlanan programın adı yazar.
- **Bölümler:** Gerçek iş türüne göre kurulur (kod, test, denetim, araştırma, yazı, belge, medya). Yalnız gereken masalar çıkar. "Frontend" ya da "Backend" ayrımı metinden tahmin edilmez; müdürün verdiği başlık etikette yazar.
- **Aynı model iki parçada** ise iki ayrı karakterdir.
- **Mekân:** cam bölmeler, müdür odası, toplantı odası, kahve köşesi, bitkiler, kitaplık, logolu duvar, gündüz ve gece ışığı.
- **Karaktere dokununca:** rol, gerçek model, görev, o anki işlem, süre, giriş/çıkış jetonu, dosyalar, mesajlar, son adımlar, o işteki notu; mesaj yaz, durdur, sohbeti aç.
- **Boş ofis:** havuzdaki hazır modeller. Limiti dolan kahve köşesindedir, dönüş saati yazar.

### Durumdan harekete

| Gerçek durum | Ofiste |
|---|---|
| Sırada, birini bekliyor | Masasında bekler, kimi beklediği yazar |
| Düşünüyor | Ekrana bakar, düşünce işareti |
| Dosya okuyor | Belge inceler |
| Dosya yazıyor | Klavyede yazar, ekranda dosya adı |
| Komut ya da test | Ekran terminal olur, sonuç yeşil ya da kırmızı |
| Arama, tarayıcı | Araştırma ekranı, site adı |
| Belge, görsel, video | Yazıcı ya da çizim masası |
| Onay bekliyor | El kaldırır; kat ve sekme işaretlenir |
| Model değişti | Etiketteki ad değişir, neden yazar |
| Hata | Kırmızı işaret ve gerçek neden |
| Bitti | Sonuç dosyası masada; doğrulandıysa yeşil damga |

### Yürüyerek devir

| Gerçek olay | Hareket |
|---|---|
| Müdür tek parça verdi | Kalkar, sarı dosyayı alır, kapıdan çıkar, koridordan masaya gider, verir, "Görev alındı", döner |
| Müdür birden çok parça verdi | Kısa ayakta toplantı; herkes dosyasını alıp masasına gider |
| Bir parça bitti, ona bağlı parça başladı | Bitiren, dosyayı sonrakine götürür |
| `team_message` tek kişiye | Yanına gidip söyler; yoğunsa uçan kâğıt |
| `team_message` herkese | Balon |
| Üye raporunu verdi | Dosyayı müdürün masasına bırakır |
| `ask_models` ve denetim, birbirine bağlı inceleme | Toplantı odası; balonlarda gerçek mesajlar |

Testçinin hatayı kodcuya götürmesi yalnız gerçekten mesaj gönderdiyse ya da müdür yeni parça verdiyse oynar.

**Yol bulma:** Kat küçük bir ızgaradır, yol A* ile bulunur. Duvar, masa ve cam geçilmez; kapı ve koridor kullanılır. Karşılaşan iki kişiden biri yol verir. Oturma, kalkma, dönme ve teslimde yüz yüze gelme vardır.

**Yetişme kuralı:** Etiketler ve panel hemen değişir. Hareket 3 saniyeden fazla geride kalırsa hızlanır, birleşir ya da atlanır ve herkes gerçek yerine geçer.

**Kamera:** serbest, takip, genel görünüm, onay bekleyene odaklanma, tam ekran, hareketi kapatma. Kullanıcı dokununca takip durur.

## 8. Uzaktan ve arka planda

- Eşleşmiş telefonda aynı ofis: dikey ekranda üstte sahne, altta akış; onay düğmeleri başparmak hizasında.
- Bağlantı kopunca sahne donar ve "bağlantı yok, son durum 14:32" yazar; çalışıyormuş gibi sürmez.
- Bildirimler: onay gerekti, iş bitti, iş durdu. Dokununca o kat açılır.
- Uzaktan verilen işte bugünkü onay kuralı geçerlidir.
- Bilgisayar kapalıysa iş yürümez; ofis bunu açıkça söyler.

## 9. Demo ve canlı

- **Canlı:** yalnız gerçek görevler.
- **Kayıt izleme:** iki gerçek işin (Codex müdür, üç Claude Code üye) kaydı uygulamayla gelir: Türkçe çiçekçi sayfası, İngilizce bahşiş hesaplayıcı. Üstte sürekli "Gerçek bir işin kaydı, beklemeler kısaltıldı" yazar. API anahtarı istemez, model çağırmaz. Öteki dillerde İngilizce kayıt oynar. Bilgisayar yolları kayıttan çıkarıldı.
- İkisi aynı ekranda karışmaz. Canlı iş başlayınca demo kapanır.

Aynı kayıt ve oynatma düzeneği testlerde de kullanılır.

## 10. Codex'in önerileri: ne aldık

| Madde | Karar |
|---|---|
| 1 Mimari, 3 ofis, 8 iş beklemez, 11 panel, 12 bilgi paneli, 17 senaryolar | Alındı |
| 2 Sohbet ile ofis arasında geçiş | Alındı; sohbetin içinde değil, ayrı sekme olarak |
| 4 Dinamik ajanlar | Alındı; bölümler gerçek iş türünden gelir |
| 5 Durumlar | Alındı; bizdeki karşılıklarına bağlandı |
| 6 Yürüyerek devir, 13 toplantı odası | Alındı; yalnız gerçek olayla |
| 7 Yol bulma | A* alındı; ayrı gezinme ağı gerekmez, kat küçük |
| 9 Olay çevirici | Alındı; ön yüzde değil sunucuda. 16 olay türü yerine 2 tür |
| 10 MCP | Alındı (Bulgu 466) |
| 14 Kamera | Alındı; sinematik kamera sonraya |
| 15 Performans | Alındı; uzaklığa göre ayrıntı düşürme ancak ölçüm gerektirirse, kat başına 7 kişi var |
| 16 Demo | Alındı; sahte veri yerine kaydedilmiş gerçek görev |
| 12 "Düşünceleri gösterme" | **Alınmadı:** canlı kartta düşünce özeti senin isteğinle açık (Bulgu 447). Ofiste de aynısı, kaydedilmeden |
| "Plan üretip bırakma, hemen yap" | Konuşuldu, uygulandı |

## 11. Kalite sınırları

Ölçüm: RX 580, Chrome, 1440×860, yüksek grafik, 6 kişilik ekip.

| Konu | Hedef | Ölçülen |
|---|---|---|
| Olayın etikete yansıması | Bilgisayarda 0,5 sn, telefonda 1,5 sn altında | Ölçülmedi |
| Akıcılık | Hareket varken RX 580'de 50+ kare/sn, orta telefonda 30+ | Yürürken 71 (ekran hızı), masada 21–22; ana iş parçacığı %15 altında. Gerçek telefon ölçülmedi |
| Boşta | Saniyede en çok 2 çizim; ofis kapalı ya da sekme gizliyken 0 | Boşta 1,0; ofisten çıkınca 0 |
| Çizim çağrısı | 7 kişide en çok 100 | 33 |
| İndirme | Sıkışmış en çok 220 KB, yalnız ofis açılınca | 166 KB |
| Yerel model hızı | Ofis açıkken en çok %3 düşer | Ölçülmedi; yerel modelde grafik düşüğe iner |
| Ekran belleği | Orta ayarda en çok 150 MB; kapanınca geri verilir | Boyut ölçülmedi; çıkınca dokular ve şekiller silindi |
| 8 saat açık kalma | Bellek artışı 50 MB altında | Ölçülmedi |

Grafik ayarı: düşük, orta, yüksek. Yerel model çalışırken kendiliğinden düşüğe iner. 3B açılmazsa liste görünümü gelir, bütün düğmeler çalışır. Hareket azaltma ayarında yürüyüş yok. Klavye ve ekran okuyucu liste görünümünü kullanır.

**Doğrulama:** Gerçek görevlerin olayları kaydedilir, ofise yeniden oynatılır; her anda ofisteki durum gerçek durumla karşılaştırılır, fark sıfır olmalı. Sonra canlı denemeler: tek ajan, paralel ekip, bağlı parçalar, test hatası ve düzeltme, MCP'den gelen iş, Codex ve Claude Code üyeleri, onay, iptal, sohbet değiştirme, sayfa yenileme, internet kesintisi, uygulamanın yeniden başlaması, gerçek telefon, grafik ve bellek ölçümü. Var olan testler ve ön yüz derlemesi çalıştırılır. Gerçek model olmadan yapılan her deneme "simülasyon" diye ayrı yazılır.

## 12. Aşamalar

Kanıt yazılmadan sonrakine geçilmez.

1. **Zemin:** Bulgu 460–467, `office.py`, olay kaydı ve oynatma.
   - Bitti sayılır: 3 gerçek görevin kaydında ofis durumu ile gerçek durum aynı.
2. **Canlı ofis:** sahne, karakterler, yol bulma, devir, katlar, ayrı Ofis sekmesi, demo, liste görünümü, koyu tema, 8 dil.
   - Bitti sayılır: 6 üyeli gerçek görev baştan sona izlenir, 11. bölümdeki ölçüler tutar.
3. **Yönetim:** ofisten görev, müdüre ve üyeye mesaj, onay, durdurma, dosya açma.
   - Bitti sayılır: Bir iş sohbete dönmeden başlatılır, yönlendirilir ve teslim alınır.
4. **Uzaktan:** telefon düzeni, bildirimden kata gitme, küçük pencere, kendiliğinden devam.
   - Bitti sayılır: Ev dışından verilen iş, bir onay ve bir yeniden başlatmayla tamamlanır.
5. **Sonra, ayrı kararla:** biten işi hızlı izleme, sinematik kamera, paylaşılan bağlantıda ofis, sesler, oda düzenini değiştirme.

Yayın: Aşama 4 bitince tek sürüm; rehber, README, ekran görüntüleri ve değişiklik günlüğü Türkçe ve İngilizce yenilenir.

## 13. Riskler

| Risk | Önlem |
|---|---|
| Ofis gerçek durumdan sapar | Tek durum kaynağı, kayıtla karşılaştırma |
| Grafik yükü yerel modeli yavaşlatır | Yalnız değişince çizim, düşük ayara kendiliğinden inme |
| Çok görev karmaşa yaratır | Görev başına kat; onay bekleyen öne çıkar |
| Kendiliğinden devam bir işi iki kez yapar | Var olan teslim kayıtları; belirsizse dur ve sor |
| Geliştirme çalışan uygulamayı bozar | Ayrı kapı ve ayrı veri klasörü |

## 14. Kararlar

1. **İlk sürümün kapsamı.** Öneri: Aşama 1–4 tek sürümde. Diğer yol: önce 1–2 (izleme ve demo), yönetim sonraki sürümde.
2. **Karakterler.** Öneri: her uzman rolüne bir karakter; Rıfkı, Ece, Can, Deniz, Ada kalır, adlar değiştirilebilir, yanında hep gerçek model yazar. Diğer yol: yalnız rol adı.
3. **Kendiliğinden devam.** Öneri: ayar kapalı gelir, ilk kesintide açmayı önerir. Diğer yol: açık gelir.

**Verilen kararlar (2026-12-24)**
- Ofis ayrı bir sekmedir; `+` menüsünde yer almaz.
- Kendiliğinden devam kapalı gelir. Karakter adları kalır, değiştirilebilir; yanında gerçek model yazar.
- **Yerel model yalnız genel müdür olur, üye olmaz.** Etkin bütün bulut modelleri ile Codex, Claude Code ve Antigravity üye seçilebilir. Bu kural sohbetteki Çoklu ajan için de geçerlidir.

## 15. Gerçek denemeler

Ayrı kapı ve ayrı veri klasöründe, gerçek Codex (gpt-6.2-sol) müdür ve gerçek Claude Code (claude-opus-5-5) üyelerle. Onayları deneme betiği verdi.

| İş | Üye | Süre | Sonuç |
|---|---|---|---|
| Küçük sayfa (ilk tur) | 3 | 75 sn | Tamam, 3 onay |
| Kahve siparişi, Türkçe | 3 | 193 sn | Toplantı ve karar tamam. Deneme betiği üyelerin başlama onayını yanlışlıkla reddetti; müdür işi kendisi bitirdi ve bunu açıkça yazdı |
| Buket hazırlama, Türkçe | 3 | 366 sn | Toplantı, karar, karşılıklı teyit, teslim. Deniz'in 34 denetimi 0 hata |
| Bahşiş hesabı, İngilizce | 3 | 353 sn | Mia 20 denetim yaptı, bir erişilebilirlik kusuru buldu; müdür düzeltti |

Bulut ekibi: müdür Nemotron 3.5 Super 120B (NVIDIA); üyeler DeepSeek v4.1 Flash ve GLM 5.3 (EVREN), Qwen4 35B (NVIDIA). Ayrı deneme kopyasında, yalnız bu iki sağlayıcının anahtarıyla.

| İş | Üye | Süre | Sonuç |
|---|---|---|---|
| Su Takibi sayfası | 3 | 1691 sn | Tamam. Ayrı denetim iki kez 9/9 |
| Kelime Sayacı sayfası | 3 | 1298 sn | Toplantı ve karar tamam. İş sürerken istenen kırmızı düğme yapıldı, hafta içi 09:00 denetimi kuruldu. Deniz'in 5 denetimi geçti. Önceki işin sayfasının üzerine yazdı (bulgu 496) |
| Zar At sayfası | 3 | 1525 sn'de bitmedi, durduruldu | Ece, Can'ın hatasını buldu ve geri verdi; Can düzeltti. Sorular 9–21 saniyede yanıtlandı. Bulgu 504–507 burada çıktı |

Hızlı ekip: müdür, Can ve Deniz Nemotron 3.5 Super 120B (NVIDIA), Ece Claude Haiku 5.5 (Claude Code).

| İş | Üye | Süre | Sonuç |
|---|---|---|---|
| Yazı Tura sayfası | 3 | 542 sn | Tamam. Deniz eksik düğmeyi Ece'ye, Ece mantığını Can'a geri verdi; ikisi düzeltti, Deniz yeniden denetledi |
| Tarif defteri, 5 sayfa | 3 | 840 sn | Tamam. Deniz bozuk yolları buldu, Ece 19 sn'de düzeltti; ikinci denetim 241 sn sürdü (bulgu 609–612) |
| Aynı iş, düzeltmelerden sonra | 3 | 516 sn + müdür | Yol hatası yok, Deniz bütün dosyaları bir kez okudu. Müdür görev dışı önerileri kendisi yapınca 1031 sn'de kapandı (bulgu 620) |
| Tarif defteri, 5 sayfa; iş sırasında ad ve model değişti | 3 | 1102 sn | Tamam. Site hatasız; bulgu 721–730 |
| Kahveci sitesi, 3 sayfa | 2 | ~690 sn | Tamam. Görüntü denetiminin listesi Ece'ye bütün gitti, ikinci bakıştan kalanı müdür düzeltti |
| Aynı iş, resimlerle | 2 | 1361 sn | Siteye resimler girdi; süreyi ücretsiz resim servisinin sırası uzattı (bulgu 731–733) |
| Aynı iş, son hâliyle | 2 | 710 sn | Tamam, 0 araç hatası; fotoğraflar doğru boyda (bulgu 734) |

## 16. Açık kalanlar

- [ ] Gerçek telefon ve internet adresi. Yalnız telefon boyutundaki pencerede denendi.
- [ ] 11. bölümde "ölçülmedi" yazan satırlar (8 saat açık kalma, yerel model hızı, orta telefon).
- [x] Bulut modelleriyle (NVIDIA, EVREN) gerçek ekip işi: 15. bölümdeki ikinci tablo.
- [ ] Gün boyu açık mesai düzeni. Yalnız tek bir zamanlı iş denendi.
- [ ] Yayın: sürüm numarası, README, ekran görüntüleri.
