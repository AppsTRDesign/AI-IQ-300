# Denetim kontrol listesi: araçlar, skill'ler, ajanlar, MCP · 9 Aralık 2026

English: [DENETIM_2026-12-09_KONTROL.md](DENETIM_2026-12-09_KONTROL.md)

Bu liste [DENETIM_2026-12-09.tr.md](DENETIM_2026-12-09.tr.md) belgesinin 3–6. bölümlerindeki bulguların tek tek karşılığıdır. "Sorun", "küçük" ve "uyumlu" diye işaretlenmiş satırların hepsi var; "uyumlu" satırların bulgu sütununda bir not varsa o da madde olarak alındı.

- `[x]` yapıldı (yanında nasıl yapıldığı yazıyor).
- `[ ]` açık (neden açık olduğu yazıyor).

Testler:
- `tests/test_audit_lists.py`
- `tests/test_p0_docs_tools.py`
- `tests/test_p1_orchestrator.py`
- `tests/test_p2_cleanup.py`

## 1. Araçlar (bölüm 3)

- [x] **browser_batch, browser_click, browser_find, browser_form, browser_handoff, browser_inspect, browser_key, browser_navigate, browser_screenshot, browser_scroll, browser_snapshot, browser_tabs, browser_type, browser_wait: ⚠️ simge.** Adım türü `browser` için küre simgesi ve "Tarayıcı işlemi" eklendi (`ActivityTrace.jsx`). Önizlemede Guidexy sohbetiyle görüldü.
- [x] **browser_form ↔ Playwright `browser_fill_form` eşlemesi.** Eşleme `pw_bridge.ALIASES` içinde zaten var; değişiklik gerekmedi.
- [x] **browser_inspect, browser_screenshot, browser_scroll, browser_tabs, browser_wait prompt haritasında yok.** Tam haritaya (`CAPABILITIES`) ve yalın haritaya (`CAPABILITIES_LEAN`) adlarıyla eklendi.
- [x] **browser_scroll: Playwright'ta yön ve miktar kayboluyor.**
  - `ref` verilirse `browser_hover` ile öğeye gidiyor.
  - `amount ≥ 8` için End ve Home tuşları kullanılıyor.
  - Sol ve sağ için ok tuşları kullanılıyor.
- [x] **delete_file: açıklama çok kısa ve yanlış.** "Her zaman sorar" yazıyordu, gerçek davranış farklı. Açıklama yeniden yazıldı: Undo ile geri alınabildiği, tam erişimde ve auto modda görevin kendi dosyasında sorulmadığı, .session klasörünün silinemediği.
- [x] **doc_template prompt haritasında yok.** Her iki haritaya eklendi: "make_doc için şablonlar: listele, örnek dosyanın görünüşünü al, oluştur".
- [x] **edit_video: açıklama 2 998 karakter.** Kompakt modda açıklamalar zaten 160 karakterde kesiliyor (`registry._short`); ek değişiklik gerekmedi.
- [x] **hardware_info docs skill listesinde yok.** Eklendi; `software_info` de eklendi.
- [x] **make_doc: K1–K7.** P0 maddeleri 1–6 ile yapıldı. Ayrıntısı denetim belgesinde.
- [x] **mcp: her turda sunuluyor, test sunucusu görünüyor.** P1-9 ile yapıldı:
  - MCP grubu yalnız istek bir sunucuyu adlandırınca ya da hesap verisi isteyince açılıyor.
  - `everything` modele gösterilmiyor.
- [x] **need_tools: `files` grubu.** P2-15 ile yapıldı.
- [x] **remember iki yerde tanımlı (çekirdek ve memory).** memory grubundan çıkarıldı. Prompt haritasında çekirdek satırına taşındı.
- [x] **render_diagram: ⚠️ simge ve ham ad.** `TOOL_TITLES` içine `diagram` türü, KIND tablosuna simge ve "Diyagram çizildi" anahtarı eklendi (TR/EN).
- [x] **run: K4 ve K12.** P0-2 ile belge betiği notu docs grubunu açıyor. P1-11 ile bütün sürücü taraması ilk seferde durduruluyor.
- [x] **software_info: madde 12 ve 14.**
  - Gerçek sayılar `counts` alanında veriliyor.
  - Paketler ve MCP araçları özet olarak geliyor; ayrıntı `query=` ile alınıyor.
- [x] **stop: açıklama 43 karakter.** Yeniden yazıldı:
  - Alt süreçleri de durduruyor.
  - Süreç port ya da komut sözcüğüyle de bulunabiliyor.
  - Zaten bitmiş süreç hata sayılmıyor.
- [x] **use_skill: K1.** P0-1 ile yapıldı: yüklenen skill'in araç grupları açılıyor.
- [x] **ask_model: hiçbir skill ya da ajan kullanmıyor.** Bilgi notu. `team` üzerinden kullanılıyor; işlem gerekmiyor.

## 2. Skill'ler (bölüm 4)

- [x] **ads-manager.** Metinde geçen `google` listeye eklendi.
- [x] **catalog.** Metinde geçen `browser_navigate` ve `browser_snapshot` listeye eklendi.
- [x] **docs.**
  - K1 düzeltildi.
  - `hardware_info` ve `software_info` eklendi.
  - Ölü `triggers:` satırı silindi.
  - Tam sayfa HTML kuralı metne yazıldı: "kendi `<style>` yoksa yalnız body kullanılır" (P0-5 ile uyumlu).
- [x] **flowchart.** Metinde geçen `generate_image` ve `run` listeye eklendi.
- [x] **git.** 180 karakterlik metin genişletildi:
  - Önce bakma, sonra commit adımları.
  - Dal açma.
  - Editör ya da parola bekleyen komutlar.
  - Yasak işlemler.
  - git MCP sunucusu varken bile `run git` kullanılacağı.
- [x] **github.** Metinde geçen `delete_file` listeye eklendi.
- [x] **graphics.** `generate_image`, `stock_photo` ve `inspect_media` eklendi; artık sonuç görsel olarak denetlenebiliyor.
- [x] **localhost-project.** `software_info` eklendi, ölü `triggers:` satırı silindi.
- [x] **mobile-app-test.** `stock_photo` eklendi, ölü `triggers:` satırı silindi.
- [x] **site-test: 7 Playwright adı.**
  - Kasıtlı olduğu için bırakıldı: `pw_bridge.PLAYWRIGHT_NAMES` köprü açıkken bu adları geçerli sayıyor. `browser_handle_dialog` gibi araçlar ancak bu sayede sunuluyor.
  - Metin, Playwright kapalıyken de çalışan yerleşik adlarla yazılı.
- [x] **video-studio.** Ölü `triggers:` satırı silindi.
- [x] **web-to-doc.** `read_document` listeye açıkça eklendi.
- [x] **webapp.** Kısa metne "bitti sayılma" ölçütü eklendi: README komutuyla açılma, geçen testler, konsol hatası olmaması, telefon genişliği ve todo kontrolleri.
- [x] **Ölü `triggers` mekanizması.** `catalog.matching_skills` uygulamada hiç çağrılmıyordu.
  - Fonksiyon ve `triggers` okuma kodu silindi.
  - Testi "hiçbir skill'de tetikleyici yok" testiyle değiştirildi.
- [x] **Diğer 17 skill** (article, code-review, compare, google, host-commands, map-market, mcp-servers, packages, place-compare, place-research, prompt, remote-server, social-media, web-design, web-report, web-research, web-summary). Uyumlu.
  - Otomatik tarama: metinde geçen her araç listede ya da eşlikçi araçlarda var.
  - Bunu `test_skill_and_agent_texts_match_their_tool_lists` sabitliyor.

## 3. Ajanlar (bölüm 5)

- [x] **agent-maker.** Metindeki `edit_file` / `run` örneklerinin yazılacak ajan için olduğu açıkça yazıldı; ajan kendisi yalnız okuyor ve `save_catalog` ile kaydediyor.
- [x] **debugger.** Metin, K8 hata imzası düzeltmesiyle birlikte yeniden yazıldı:
  - Hatayı adlandıran satır esas alınıyor; traceback'in ilk satırı ya da `exit_code` başlığı değil.
  - Aynı hata türü geri gelirse yol değiştiriliyor.
  - Testi yeniden çalıştırmak her zaman serbest.
  - Disk taraması yerine `software_info` ve `where` kullanılıyor.
- [x] **skill-maker.** Aynı açıklama eklendi.
- [x] **writer.** `read_document` listeye açıkça eklendi.
- [x] **assistant, coder, comparer, planner, prompt-wizard, researcher, tester.** Uyumlu; otomatik taramada sorun yok.

## 4. MCP sunucuları (bölüm 6)

Kullanıcı kararı (9 Aralık): Ayarlar'da açık olan her sunucu modele gider, kapalı olan gitmez. Kullanıcı istediği kadar sunucu ekleyebilir; bu yüzden pakete özel elle yazılmış metin yok. Model her sunucuyu yalnız MCP'nin kendi verdiği bilgiyle görür: sunucunun `instructions` metni ve her aracın kendi açıklaması. Hangisinin işine yaradığına model karar verir; uygulama yalnız nasıl çağrılacağını anlatır.

- [x] **13 kaydın hepsi canlı denendi (9 Aralık).** Her sunucu başlatıldı ve zararsız bir araç gerçekten çağrıldı:
  - deepwiki (`read_wiki_structure`), context7 (`resolve-library-id`), huggingface (3 araç), fetch (`fetch`).
  - everything (`echo`), memory (`read_graph`), sequential-thinking, time (`get_current_time`).
  - git (`git_status`), github (`get_me`, 46 araç), javascript-pluserb-mcp (20 araç).
  - playwright (Ayarlar'da kapalı; denemede açılınca `browser_navigate` çalıştı).
  - Hepsi uyumlu; ayar dosyasında değişiklik gerekmedi.
- [x] **everything gizlenmiyor.** Önceki turda eklenen "test sunucusunu gizle" kuralı kaldırıldı (kullanıcı kararı). Açık olduğu için modele gidiyor; ne yaptığı kendi açıklamasında yazıyor.
- [x] **MCP her turda sunuluyor.** "Yalnız istek sunucunun adını anarsa" kısıtı kaldırıldı. Çalışan bir sunucu varsa MCP bölümü her turda gidiyor.
- [x] **Her araç açıklamasıyla görünüyor.** İlk 40 araç argümanlarıyla, kalanlar yalnız adıyla gidiyordu. Şimdi kalanlar da aracın kendi açıklamasının ilk cümlesiyle gidiyor. Metin sunucudan geliyor, uygulama yazmıyor.
- [x] **Sunucunun kendi tanıtımı.** MCP `initialize` cevabındaki `instructions` saklanıyor ve ilk cümlesi modele gidiyor (deepwiki, context7, huggingface, everything bunu gönderiyor).
- [x] **Pakete özel metin yok.** Bir ara eklenen fetch / memory / git yönlendirme notları ve sunucu tablosu kaldırıldı. Yalnız Playwright köprüsünün notu kaldı: o, uygulamanın kendi tarayıcısıyla ilişkiyi anlatıyor.
- [x] **microsoft-learn.** Ayar dosyasındaki `null` hata değil: uygulamanın, kullanıcının sildiği kaydı işaretleme biçimi. `_clean` onu yüklemiyor. Denetimdeki "boş kayıt" bulgusu yanlıştı. Komutu ve adresi olmayan bir kayıt yine de gelirse başlatılmıyor ve Ayarlar'da uyarıyla görünüyor.
- [x] **sequential-thinking.** P1-9b ile iş adımı sayılmıyor ve döngü imzasına girmiyor.
- [x] **playwright kapalıyken.** `site-test` metni yerleşik adlarla yazılı; köprü kapalıyken Playwright adları sunulmuyor.
- [x] **github oturum ve izin.** Oturum açık, `get_me` hesabı döndürdü, 46 araç geliyor.

## 5. Canlı tekrar (9 Aralık)

Olaydaki cümle: "bu pcnin tüm donanım ve yeteneklerini word ve pdf ile raporla". Eval görevi: `hw_report`.

- [x] **nemotron-3-ultra-550b: 7/7, 169 sn.** Olayda aynı model 31 adım ve 6 dk 28 sn sürmüştü.
  - 6 adım: system_info, hardware_info, software_info, mobile_info, make_doc (PDF), make_doc (Word).
  - Belge betiği için `run` çağrısı yok.
  - PDF şablonla çıktı (Segoe UI); doğrulama PASS.
  - Rapor: `eval/reports/20261209-140602/report.md`.
- [x] **EVREN auto: 7/7, 107 sn.**
  - Aynı 6 adım, `run` yok, doğrulama PASS.
  - Model kendi `<style>` bloğuyla tam sayfa yazdı (Arial). Kendi tasarımı olan sayfaya dokunulmuyor (P0-5), bu yüzden PDF onun tasarımıyla çıktı.
  - Rapor: `eval/reports/20261209-140904/report.md`.

Açık madde kalmadı. Klasör git deposu olmadığı için hiçbir şey commit edilmedi.