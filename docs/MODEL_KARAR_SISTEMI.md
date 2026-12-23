# Kararı kim veriyor: model mi, uygulama mı?

Kural: **Kullanıcının mesajındaki hiçbir kelime araç açmaz, talimat eklemez, denetim kapatmaz.** Ne yapılacağına model
karar verir. Uygulama yalnız ölçülebilen gerçeğe bakar: hangi dosya yazıldı, hangi komut kaç koduyla bitti, hangi
düğmeye basıldı, hangi sunucu bağlı. Yeni bir özellik eklerken "istekte şu kelime geçiyorsa" diye bir satır yazılmaz.

## 1. Modele ne gider

| Sıra | Parça | Değişir mi? | Kaynak |
|---|---|---|---|
| 1 | Kimlik, çalışma kuralları | Sohbet boyunca aynı | `agents/prompts.py` |
| 2 | Yetenek haritası (araç grupları ve ne işe yaradıkları) | Aynı | `CAPABILITIES`, kısa biçimi `CAPABILITIES_LEAN` |
| 3 | Kim var: havuz modelleri, Codex / Claude Code / Antigravity | Ayar değişince | `prompting.roster` |
| 4 | Beceriler (ad ve amaç) | Beceri eklenince | `skills/` |
| 5 | Ortam: işletim sistemi, dil | Aynı | `hostinfo.py` |
| 6 | Konuşma geçmişi | Sona eklenir, ortası değişmez | `history.py` |
| 7 | Bu isteğin bağlamı: klasör, çalışma yeri, bellek, defter, plan, yanıt dili, tarih | Her istekte | `orchestrator.py`, `workmem.py` |
| 8 | Kullanıcının mesajı | Her istekte | |

Değişen her şey sona konur. Baştaki parça bayt bayt aynı kaldığı için yerel model onu bir kez okur, bulut da
önbelleğinden alır.

7. parçadan yalnız modelde olmayan gider (`agents/context_delta.py`): konuşmada kelimesi kelimesine duran bölüm adıyla
anılır, hafızanın yeni satırları eklenir, defter sohbette duran görevleri yinelemez. Geçmiş kısaltılınca silinen bölüm
kendiliğinden yeniden gider.

Yerel modele aynı bilgiler çok daha kısa gider (`LOCAL_CORE`). CLI modelleri (Codex, Claude Code, Antigravity) kendi
kurallarıyla çalışır; bizden yalnız ortam, bellek, defter ve `aiiq` MCP sunucusunun araçlarını alırlar.

Önceki görevlerin araç çağrıları ve sonuçları da her modele geri gider (`history.trail_room`): büyük pencerede hepsi,
küçük pencerede pencerenin bir payı kadar. Yalnız bitmiş yanıtları gören yerel model, işi yapmadan aynı biçimde "yaptım"
yazıyordu. Araçsız kalan denemeler bu geçmişe alınmaz.

Geçmiş penceresi her sohbette adım adım kayar, mesaj mesaj değil: isteğin başı görevler boyunca aynı kalır ve ön
bellekten gelir. Pencereden çıkan mesajlar özet yazılana kadar kısa bir listede durur; kullanıcının kendi sözleri orada
neredeyse bütün kalır, çünkü projenin kuralları oradadır.

Komut çıktısı modele sadeleşerek gider (`shell_tools.for_model`): art arda geçen testlerin ilk ikisi ve sayısı. Hata ve
uyarı satırlarına dokunulmaz; kullanıcı adımda çıktının tamamını görür.

## 2. Araçlar nasıl açılır

1. **Çekirdek araçlar her istekte vardır:** dosya okuma/yazma/düzeltme/silme, listeleme, arama, komut, sunucu başlatma ve
   durdurma, plan, beceri, sayfa denetimi, bellek ve `need_tools`. Yerel modelde belge aracı da çekirdektedir.
2. **Öteki grupları model kendisi açar:** `need_tools` ile (web, medya, tarayıcı, belgeler, harita, takım, MCP kurma...).
   Hangi grubun ne işe yaradığı yetenek haritasında yazar.
3. **Duruma göre açılanlar** (kelimeye değil, gerçek duruma bakar):

| Durum | Açılan |
|---|---|
| Bir sayfa dosyası değişti ya da planda tarayıcı denetimi var | tarayıcı (bulut) |
| Planda belge türünde madde var | belgeler |
| MCP sunucusu bağlı | onun araçları |
| Google hesabı bağlı | `google` (bulut) |
| Sohbet bir projeye bağlı | proje haritası |
| Arka planda çalışan işlem var | `process` |
| Kullanıcı bir beceri/ajan seçti ya da model `use_skill` çağırdı | becerinin saydığı araçlar |

4. Araç listesi sohbet boyunca yalnız büyür (yerel ve bulut): çıkarılan bir araç bütün istemi yeniden okuturdu.
5. Takım üyesi tarayıcının yalnız dört temel aracıyla başlar; ilk tarayıcı çağrısından sonra hepsini alır.
6. Havuzdaki "debugger" modeli, ana modelin kendi düzeltmesi işe yaramayınca (aynı hata yeniden gelince) devreye girer.

## 2b. Modelin nasıl konuşulacağını kim söylüyor

Her modelin kendi şablonu (`llm/template_facts.py`): araç çağrısının biçimi, düşünmeyi açıp kapatan anahtar, düşünme
düzeyleri, düşünmenin geri verilip verilmeyeceği, önerilen örnekleme.

- Yerel modelde kendi dosyasından okunur. Yerel modelin adı hiçbir yere gönderilmez.
- Açık bir bulut modelinde yayımcının Hugging Face'teki resmî şablonundan okunur. Yalnız modelin herkese açık adı gider;
  sonuç `data/model_facts.json` içinde saklanır ve 45 günde bir yenilenir.
- Kapalı modellerde (GPT, Claude, Gemini, Grok...) ve şablonu bulunamayanlarda `llm/families.py` tablosu geçerlidir.
- Modelin bilmediği bir düzey seçilirse en yakın düzeyi gider. Düşünmesi kapatılamayan modelde "kapalı" en düşük
  düzeydir.
- Sunucu bir ayarı adıyla reddederse istek o ayar olmadan yeniden gider ve o model için hatırlanır (uygulama kapanana
  kadar).

## 2c. Ekipte işi kim alıyor

1. **Bölmeyi lider model yapar:** her parçaya görev, iş türü (`kind`) ve beklediği parçalar (`after`) yazar. Hangi modelin o
   türde kaç not aldığını talimatında görür.
2. **Modeli uygulama seçer, ölçülen sonuca göre:** kullanılabilir modeller iş türündeki notuna göre sıralanır (5 puanlık
   basamaklarla), az denenmiş olana küçük bir deneme payı eklenir (`modelstats.choice`). Lider ya da kullanıcı bir üyeyi
   adıyla isterse o kullanılır.
3. **Not işin sonunda kesinleşir** (`experience.settle`): görevin denetimi geçti mi, lider üyenin dosyasını düzeltmek
   zorunda kaldı mı.
4. **Dersler türe göre verilir** (`experience.for_member`): seçim, parçanın metnine yakınlık ve dersin geçmişiyle yapılır.

## 3. Açık seçimler (kelime değil, düğme ya da komut)

`/beceri`, `@ajan`, `#araç`, + menüsündeki kipler (Çoklu ajan, Web Fabrikası, Uygulama Fabrikası), "Devam et" düğmesi,
çalışma yeri seçimi, model seçimi. Yazıyla "devam" denirse uygulama bir şey yapmaz; yarım kalan görevin kaydı zaten her
yeni istekle gider, devam edip etmemeye model karar verir.

## 4. Uygulamanın denetledikleri

| Denetim | Neye bakar |
|---|---|
| Kod denetimi | Yazılan dosyanın dil sunucusu / derleyici sonucu; biçim önerileri söylenmez |
| Çalıştırma sonucu | Komutun çıkış kodu, beklenen dosyaların diskte oluşu |
| Sayfa denetimi | Konsol hataları, 404/500 istekleri, görünen metin |
| Yanlış "bitti" | Yanıtta adı geçen ama diskte olmayan dosya; son komutun hata kodu |
| Tekrar | Aynı çağrının aynı hatayla yinelenmesi; aynı düşüncenin yinelenmesi |
| Uzun düşünme | Üretilen metnin uzunluğu (süre değil) |
| Bağlam sıkıştırma | Sağlayıcının verdiği son gerçek sayı + eklenenlerin tahmini |

Denetim sonucu modele tek cümlelik bir "app note" olarak gider: ne ölçüldüğünü ve tek bir sonraki işi söyler.

## 5. Metne bakan ve kalması gereken yerler

- **Mesajın dili:** yanıt hangi dilde yazılacak (`reply_language`). Ne yapılacağını etkilemez.
- **Modelin kendi metni:** araç çağırmadan "şimdi yapıyorum" deyip durması (`is_promise`; uygulama yalnız sorar:
  "yapılacak iş varsa aracı çağır, yoksa ok yaz". Model iş yok derse ilk yanıtı kalır), hata bildirip bildirmediği
  (`admits_failure`), yanıta karışan yabancı alfabe satırı (`stray_lines`). Kullanıcının mesajına bakmazlar.
- **Program çıktısı:** test koşucusunun "12 passed" satırı, derleyici hataları.
- **Belge şartnamesi** (`verification/`): kullanıcının koyduğu 15 maddelik belge şartı; istekte sayıyla verilen şartları
  (sayfa sayısı, biçim) belgeyle karşılaştırır.
- **Yol ve adres:** istekte geçen gerçek dosya yolu ya da URL; kelime değil, var olan bir nesnedir.
