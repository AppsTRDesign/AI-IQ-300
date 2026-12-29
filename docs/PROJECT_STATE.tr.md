# AI IQ 300 - PROJECT_STATE.md

**Türkçe** · [English](PROJECT_STATE.md)

## Proje Vizyonu
Otonom, çoklu ajan destekli, yerel ve bulut LLM'leri ile çalışan tam kapsamlı yazılım geliştirme ve komuta merkezi.

## Mevcut Durum
- **Tarih:** 2026-12-29
- **Güncel sürüm:** v1.8.4 (2026-12-29, `VERSION` ve frontend paket dosyaları).
- **Aktif görev:** v1.7.7'nin açık kalanları: bulgu 1233, 1360 ve 1368, gerçek telefon, ngrok adresinin kendisi, Kimi ve MiniMax (NVIDIA yanıt vermedi). F13 (iki NVIDIA anahtarının tek kotayı paylaşıp paylaşmadığı) yalnızca hesapta denetlenebilir; sunucunun bildirdiği 429 beklemesi (N2) yerinde ama henüz canlı koşulmadı.
- **Son sürüm:** v1.8.4 (2026-12-29): daha açık MCP araç metinleri; öncesi v1.8.3.
- **Son sürümler:**
  - v1.8.4 (2026-12-29): daha açık MCP araç metinleri
  - v1.8.3 (2026-12-29): güvenlik düzeltmeleri
  - v1.8.2 (2026-12-29): video stüdyosu önizlemesi
  - v1.8.1 (2026-12-29): baştan sona sosyal medya
  - v1.8.0 (2026-12-29): çalışan kodlama ajanına mesaj
  - v1.7.9 (2026-12-28): sosyal hesaplar gerçek tarayıcı penceresinde
  - v1.7.8 (2026-12-28): güçlü araçlı beceriler, video şablonları ve sesler, Android Studio ve Xcode, kurulum düzeltmeleri
  - v1.7.7 (2026-12-28): iş sürerken ulaşan mesajlar, kendi tasarımı olan belgeler, sesli konuşma
  - v1.7.6 (2026-12-25, ayrıca yayımlanmadı): sanal ofis, görüntüyle denetlenen sayfalar, unutmayan modeller
  - v1.7.5 (2026-12-24): gerçekten çalışan anahtarlar, geniş ayarlar, düşünceleri gösteren canlı kart
  - v1.7.4 (2026-12-23): takım daha az bekler, resim görevi durdurmaz
  - v1.7.3 (2026-12-23): öğrenen ve ölçülen ajan takımları
  - v1.7.2 (2026-12-23): güvenlik düzeltmeleri
  - v1.7.1 (2026-12-23): silinen sohbet hemen gider, indirme adları artık değişmez
  - v1.7.0 (2026-12-23): görev sürerken mesaj, yeni otomasyonlar, çok daha az RAM
  - v1.6.0 (2026-12-22): kalıcı bellek, istediğiniz makinede komutlar, daha hızlı modeller
  - v1.5.6 (2026-12-21): modeller kendi yazdığı kodu unutmuyor
  - v1.5.5 (2026-12-20): canlı kart her görünümde aynı
  - v1.5.4 (2026-12-20): canlı kart, sohbette dosyalar, konuşma başına klasör, arka plan
  - v1.5.3 (2026-12-19): Claude Duet bağlantısı, denetlenen sonuçlar, daha güvenli uzun görevler
  - v1.5.2 (2026-12-18): sistem araçlarında alan seçimi
  - v1.5.1 (2026-12-18): MCP üzerinden model havuzu, iş türüne göre performans, yeni README
  - v1.5.0 (2026-12-17): MCP sunucusu olarak AI IQ 300, canlı ölçülen abonelik ajanları, çalışmasını gösteren Çoklu ajan ekibi
  - v1.4.9 (2026-12-17): her model ekibi biliyor, daha anlaşılır Çoklu ajan penceresi
  - v1.4.8 (2026-12-17): tek tıkla bağlayıcılar, dosyadan MCP, tek düğmeyle Google
  - Daha eskiler: aşağıdaki sürüm bölümleri ve [CHANGELOG.tr.md](../CHANGELOG.tr.md)
- **Sürüm notları:** [CHANGELOG.tr.md](../CHANGELOG.tr.md) (kullanıcıya dönük, en yeni üstte). Aşağıdaki bölümler sürüm başına teknik kayıttır, en yeni üstte.
- **Eski kilometre taşları:** v0.10.x–v0.16.0 (belge motoru, kesinti sonrası devam, paralel araçlar, zayıf model araç ayrıştırma, RAM / VRAM koruması, internet kesintisinden dönüş, AI video, MCP); v0.6 (kesintisiz orkestrasyon, todo aracı, otomatik beceriler). Geçmiş için eski özetleri:
- **v0.16.0 ve öncesi:** v0.16.0 tamamlandı (susan akışlarda bağlantı denetimi, ücretli + ücretsiz AI video, medya model seçiciler, gömme / kapatılmış modelsiz canlı listeler, MCP sekmeleri, kurulum ilerlemesi). v0.15.1 tamamlandı (internet kesintisi: algılanır, gösterilir, görev bekleyip aynı modelle kaldığı yerden sürer; kurulumda çevrimdışı / proxy desteği). v0.15.0 tamamlandı (adım kaydı düzeltmeleri, modüler orkestratör / registry, profesyonel kurulum). v0.12.0 tamamlandı (zayıf modeller: düz metin araç çağrıları çalıştırılır, istenen dosya diskte denetlenir, system_info, sohbet araması, model kaydı, LM Studio bellek koruması, test paketi, orkestratör bölündü); v0.11.0 tamamlandı (kapsamlı tarama: yalın istem, kopma ve model değişiminde süreklilik, modeli kapatmayan RAM / VRAM koruması, eksiksiz WebSocket yeniden bağlanma, yarış düzeltmeleri); v0.10.7 tamamlandı (toplu seçme/silme, ilk mesajda yetenekler, 14 dilde araç algılama, bölmeden yazım); v0.10.6 tamamlandı (web tasarımı + stock_photo, sayfa JS/kırık görsel testi, gerçek sayıya çapalı bağlam, yerel pencere büyütme, Markdown canlı yanıt); v0.10.5 tamamlandı (gerçek token verisi, görsel model, ayar denetimi); v0.10.4 tamamlandı (ayarlar, yerel GPU, MCP, araç zinciri, beceriler); v0.10.3 tamamlandı (canlı test: Evren auto, NVIDIA Nemotron 3 Ultra 550B, Groq)
- **v0.10.0** ile gelenler: profesyonel belge motoru (Chromium PDF/HTML + KaTeX, tasarımlı DOCX/PPTX/XLSX), ayarlanabilir akış zaman aşımları ve parçalı yazma, run_state.json ile kesinti sonrası devam, paralel araç yürütme, canlı todos, çok dilli niyet tablosu, zengin mesaj kutusu, mesaj sayfalama/kopyala/sil/alıntı, sağ tık menüleri, gruplu değişiklik kartı, medya oynatıcılar, servis kartları, kota/bakiye ekranı.
- **v0.6** ile gelenler: kesintisiz orkestrasyon (devam ettirme, sessiz araç yazımında heartbeat, görev içi bağlam kırpma/özetleme, canlı bağlam sayımı, takılı adım temizliği, tekrar eden çağrı koruması, asılsız dosya iddiası koruması), todo aracı + canlı yapılacaklar listesi, otomatik yetenek algılama (use_skill), bilgi sorularında salt-okuma araçlar, arama alaka filtresi + Bing URL çözümü, canlı gruplu adımlar, model seçiciden bağlam düzenleme (ayarlarla senkron), aç/kapat popover'lar, çizim ekranı, klasör yükleme, hedef modu, belge kartları ve önizleme (xlsx/docx/pdf/pptx), kökteki gereksiz docs/ kaldırıldı.

## v1.8.4 (2026-12-29): daha açık MCP araç metinleri

- **MCP araç metinleri:** 11 araç daha (arama, bilgisayar bilgisi, model araçları) ne zaman kullanılacağını ve komşusunu söyler; `mcp_texts.py` ve `mcp_server.py`. 71 aracın adları, parametreleri ve işaretleri v1.8.3 ile aynıdır. Bulgu 1510, Glama puanından.

## v1.8.3 (2026-12-29): güvenlik düzeltmeleri

- **MCP istemcisi:** `mcp_client.py` yalnız http(s) oturum açma, token ve kayıt adreslerini kabul eder; `_keep_out` / `_guard` uzaktaki bir sunucunun uygulamayı bu bilgisayara yönlendirmesini, yönlendirmeler dahil, durdurur. `authTab.js` ve `MediaViewer.jsx` yalnız http(s) açar.
- **Yollar:** `policy.py` `other_share` yabancı ağ paylaşımını diske dokunmadan reddeder; `registry.py` ve `external_main.py` buna uyar.
- **Video:** `video_edit.py` sahne yazısının rengini denetler, yazı tipi yolundaki kesme işaretini korur.
- **Kalıplar:** yedi düzenli ifade doğrusal hâle geldi; eskileriyle rastgele metinlerde ve 80 gerçek dosyada karşılaştırıldı.
- **MCP araç metinleri:** `mcp_texts.py` ve `mcp_server.py` içindeki silme / salt okuma işaretleri. Bulgular 1502–1509, Glama notundan ve 111 açık CodeQL uyarısından (14 düzeltildi, 97 yanlış alarm).

## v1.8.2 (2026-12-29): video stüdyosu önizlemesi

- **Katman videoları:** `VideoStudio.jsx` `LayerVideo` katmandaki videoyu saatle birlikte yürütür (oynat, durdur, atla) ve render'daki `eof_action=pass` gibi kendi sonunda gizler. Tarayıcıda `menu` şablonunun projesiyle denendi.
- **Küçükler:** `WorkflowsView.jsx` dar ekranda Çalıştır düğmesine ad verir; `content/pages.js` 71 MCP aracı yazar. Bulgular 1499–1501, sitenin demosu denenirken bulundu.

## v1.8.1 (2026-12-29): baştan sona sosyal medya

- **Canlı durum:** `social.note()` her modele gider (`prompting.py`, `external_main.py`, `member_guard.py`); `social.ON_CHANGE` → `runstate.tell_tasks` ve olay hattı; `tools/browser.py` bu sitelerin sayfasından sonra yeniden bakar; `social.name_of` hesabın adını okur.
- **`social` aracı** (`tools/social_tools.py`): accounts, connect, profile, posts, compare, search, read, analytics, publish. Uygulamanın tarayıcısında kullanıcının oturumuyla çalışır; onay türleri `social_publish`, `social_signin`, `social_out`. YouTube rakamları her videonun kendi sayfasından gelir.
- **Denenen:** gerçek açık sayfalarda okuma, giriş penceresi, Claude Code, Codex, ofis ekibi; paylaşma yalnız örnek sayfalarda, gerçek hesapta değil. TikTok ve Instagram gönderileri giriş ister.
- **Ofis ve otomasyon:** `Give.jsx` `READY`, iş türü `social`, `competitor_watch` ve `daily_post` şablonları. Bulgular 1494–1498.

## v1.8.0 (2026-12-29): çalışan kodlama ajanına mesaj

- **Mesajlar:** `CliAgent.hears_steps` (Claude Code, Codex): `steering.news` resimleri dosya olarak verir, `steering.reach` hiç kesmez. Codex mesajı `turn/steer` ile alır (`codex_live.heard`), Claude Code başarısız araçtan sonra da (`PostToolUseFailure`). Antigravity eskisi gibi.
- **Cevap:** `runstate._reply` mesajdan sonra modelin yazdığını, ardından iş gelince o adımın `data.said` alanında tutar; `ChatView.jsx` `unsaid` metinde ikinci kez göstermez.
- **Canlı düşünceler:** `store.js` `saidLast` en son düşünce mi söz mü geldiğini bilir.
- **Sayılar ve dosyalar:** `_Turn.sent` / `answered` (hız), `team.run_alone` (token), `steering.not_given` (kullanıcının kendi dosyaları). Bulgular 1488–1493.

## v1.7.9 (2026-12-28): sosyal hesaplar gerçek tarayıcı penceresinde

- **Giriş penceresi:** `social.signin()` ayarlardaki tarayıcıyı uygulamanın profiliyle ve sürücüsüz açar; `_helper()` küçük bir eklenti yazar (`data/signin-helper`), sitenin giriş çerezi gelince pencereyi kapatır (yalnız kendi Chromium'umuzda). `finish()` kapatır, `_after()` sonuca bakar; bu sırada `BrowserAgent.ensure` geri çevirir.
- **`--disable-field-trial-config`:** onsuz, profilin ilk penceresi boş kalıyordu.

## v1.7.8 (2026-12-28): güçlü araçlı beceriler, video şablonları ve sesler, Android Studio ve Xcode, kurulum düzeltmeleri

- **Araç setleri:** `skills/<ad>/kit/`, `agents/<ad>/kit/`, `skills/_lib/`; `.link` dosyaları aracı paylaştırır; `skills/kit.py` bulur ve çalıştırır; `catalog.skill_list / skill_text` hafif listeyi ve araçlarıyla tam metni verir.
- **Video:** `video_studio.py` (HyperFrames, Remotion, OpenMontage), `skills/video-studio/kit/templates.py` + `_parts.py` + `_stick.js`, `VideoPrograms.jsx`, `VideoSounds.jsx`.
- **Ses:** `tools/sfx.py` (numpy), `tools/sound.py` (ElevenLabs, CREDITS.txt ile Openverse), `voice/voicefx.py`, `voice/emotion.py` `act()`; `sound_effect` aracı, `text_to_speech`te `effect`.
- **Resim:** `image_models.py` + `LocalImageCard.jsx`, `/api/image/local*`.
- **Telefon:** `find_tools.py` (`studio_info`, `xcodes`), `tools/ios.py`; testler xcrun yerine geçen programla (`tests/test_ios.py`), gerçek bir Mac yoktu.
- **README logoları:** `docs/make_logos.py`, `screenshots/logos/` klasörünü Simple Icons (CC0) ve Lobe Icons (MIT) ile çizer.
- **Kurulum:** `step_tools` (PHP + PHPStan) artık `build`den sonra; `php_ready()` ve `dotnet_sdk()` hem adımın atlanmasını hem "kurulu" bilgisini belirler; notlar `ui.cur`a yazılır.
- **Modül metinleri:** `setup_kit/wizard/i18n.json` ve `languages/*.json`; metni olmayan modül katalogdaki adını gösterir, `check_docs.py` (`module_texts`) eksikleri bulur.
- **Güncellemeler:** `updates.py` PHPStan (aynı ana sürüm), .NET SDK (10.0) ve stable-diffusion.cpp (elle) satırlarını taşır; sağlama toplamı yayımcıdan okunur.
- **SearXNG:** `repair_settings()` kapsayıcının yazdığı şablonda JSON'u açar; kapsayıcı başka klasöre bağlıysa yeniden kurulur.
- **MCP:** kurulum sihirbazı Gezgin üzerinden açılır (`aiiq300.iss`), `redirection_guard()` açıkken `uvx` uygulamanın Python'unu kullanır (os error 448).
- **Seda TTS:** `tokenizers<1`.
- **İlerleme:** `setup_kit/eta.py` `account()`: yapılan iş, ortalama hızda (60 sn) saniye olarak sayılır; adım çubuğu, yüzde ve kalan süre aynı payla ilerler. `checkers_setup.py` bir türün bütün dosyalarını MB'ye göre tartar.
- **Android satırları:** `catalog.MOBILE_BASE`; yabancı parçalar `installer.not_ours()`; `find_tools.cmdline()`, `avd_home()`.
- **Kaldırıcı:** `aiiq300.iss` `SweepFolder`, `RemoveSkillPacks`.
- **Video Stüdyosu sohbeti:** stüdyoda ana yazı kutusu; `/video/live` modelin değiştirdiği projeyi gösterir. `edit_video` `render: "no"` ile video dosyası üretmeden projeyi kaydeder. `video_edit._run_ffmpeg` ilerlemeyi izler, takılanı bir kez yeniden başlatır.
- **Ofis ekipleri:** adlı ekipler ve silme `office_team.py` / `office_api.py`; seçim `Give.jsx` ve `ComposerModes.jsx`.
- **Sosyal hesaplar:** `social.py` (yalnız durum, çerez değeri yok), `SocialAccounts.jsx`; oturum `data/browser-profile` içinde; v1.7.9'dan beri giriş gerçek bir penceredir.
- **Canlı çıktı:** `cli_agents/codex_live.py`, `claude.py` parça iletileri; boruda alt süreç bırakan programlar için `procs.py` (`ended`, `said`).
- **Kanıt:** `docs/BULGULAR_2026-12-24.md` 1446–1486.

## v1.7.7 (2026-12-28): iş sürerken ulaşan mesajlar, kendi tasarımı olan belgeler, sesli konuşma

- **Mesajlar:** `agents/steering.py` (`news`, `reach`, `beside_team`) mesajı süren CLI müdüre Claude Code kancasıyla (`agent_bridge.py`) ya da araç sonucuyla (`external_main.py`) verir; "Hemen oku" turu yalnız ekip yokken ve 20 sn adım gelmezse keser.
- **Durdurma:** `runstate.cut_step` adımı ve üyeleri kapatır; eski kayıtlar için `office._member` ve `TaskBoard.jsx`.
- **Müdür kuralı:** `agents/lead_rule.py`, `fileplan.py`, `factory.py`: 1. aşama kısa plan, ortak dosyalar üyelerin, geri verme yok (`team.LEAD_RETURNS = 0`), sonda müdür dener ve onarır.
- **CLI oturumları** iş sürerken saklanır (`external_main.keep_place`), sessizlik programın son satırından sayılır.
- **Belgeler:** `docs_gen.py`, `tools/word_look.py`: kendi tasarımı (`plain`), `pages`, `add`; Word'de iç içe tablo, kutu ve SVG.
- **look_over** (`tools/look_tools.py`): model kendisi çağırır; resim ve sayfalar hakkında kendiliğinden çalışan görüşler kaldırıldı.
- **Kitler:** `skills/<ad>/kit`, `agents/<ad>/kit`; bütün model yolları `catalog._parse` üzerinden okur. Video programları: `video_packs.py`.
- **Denetimler:** C# (`langserver._Csc`) ve Dart; `code_links.py`, `code_place.py`.
- **Kanıt:** `docs/BULGULAR_2026-12-24.md` (809–1442), `docs/CANLI_KOSU_BULGULARI_2026-12-26.md` (koşu 1–52). Açık: 1233, 1360, 1368. Denenmedi: gerçek telefon, macOS, yeni mesaj yolu gerçek Claude Code programıyla.

## v1.7.6 (2026-12-25): sanal ofis, görüntüyle denetlenen sayfalar, unutmayan modeller

- **Ofis:** `backend/app/office*.py` işi, takvimi, toplantıyı ve konuşmaları yürütür (`office_talk.py`), `frontend/src/office/` 3B sahneyi yalnız bir şey değişince çizer. Plan ve ölçümler: `SANAL_OFIS_PLANI_2026-12-24.md`.
- **Görüntüyle denetim:** `tools/pagewalk.py` (siteler) ve `tools/appwalk.py` (Android ekranları) görüntüleri alır, `design()` gören modele sorar. Yolu: yapan kişi, ikinci bakış, müdür. MCP'de `look_over`.
- **Araç ve düşünme kararı tek yerde:** `families.py`; çağrı biçimi modelin kendi şablonundan okunur. gpt-oss kendi biçiminde yazılır ve okunur.
- **Bağlam:** modelin yazdığı dosyalar, pencere gerçekten dolana kadar bütün kalır; model değişince de, ekipte de.
- **Kod denetimi:** PHP, Java, Kotlin, JavaScript, TypeScript, Python; yerleştirilen 31 hatanın 31'i bulundu, üç büyük açık projede yanlış alarm yok.
- **Kabuk:** kendi başlattığı süreci durdurmak onay istemez, PHP adıyla toplu kapatma nedeni söylenerek reddedilir; arka plan sunucuları PowerShell'de de ayrı başlar.
- **Hakkında:** `content/pages.js` sekiz dilde; `docs/BULGULAR_2026-12-24.md` 460–808 arası bulguları tutar.
- **Gerçekten denenenler:** bulut ekipleri (NVIDIA, EVREN), Claude Code, bu bilgisayarda gpt-oss 20B, MCP, Android emülatörü. Son koşu: üç sayfalık site, iki kişi, 710 saniye, hatalı araç çağrısı yok. Denenmeyenler: gerçek telefon, ngrok adresi, macOS.

## v1.7.5 (2026-12-24): gerçekten çalışan anahtarlar, geniş ayarlar, düşünceleri gösteren canlı kart

- **Modüller:** gerçek durum ve gerçek aç / kapat (`programs.py`). `winget_fetch.py` ilerleme, iptal ve kaldığı yerden devamla indirir, SHA256'yı denetler, Windows izni reddedilirse dosyayı saklar; kurulumu yine `winget` yapar.
- **Yerel sunucular** (Ollama, LM Studio) uygulamayla değil ilk istekle açılır (`localservers.wake`). Docker, uygulamanın süreç ağacından ayrı başlatılır (`searx_local.start_docker_desktop`).
- **Ayarlar** iki sütunla 1.720 piksele kadar genişler; ortak kart ve satır `parts.jsx` içinde.
- **Canlı kart:** yine sohbette açılır, modellerin düşüncesini gösterir, programların içindeki tarayıcılardan da küçük pencerede izlenir (`mcp_view.display` / `link`, `mcp_live.note(mind=)`, `aiiq_connect._window`).
- **Arka uç, motor ve ön yüz taraması (384–443):** kaybolabilen veriler, Durdur, kodlama ajanlarının turları, sağlayıcı hataları, dokunmatik ekran, klavye ve sağdan sola yazı.
- **Araçlar (449–454):** PDFium için tek kilit (`docread.pdfium`), tarayıcı özetinde tek karakterler, hiç hesaplanmamış Excel dosyalarının formülleri.
- **Masaüstü olmayan Linux (458):** `browser.start_problem` eksik kitaplığı söyler, `installer._chromium_lacks` onu `ldd` ile bulur.
- **Formüller (378, 379):** `overrides` ile KaTeX 0.19.1, `$$` içinde matrisler (`mathText.js`).
- **Gerçekten denenenler:** Claude ve Codex'te kart, Android 16 emülatörü, Safari motoru, Ubuntu 24.04, uygulama içinden Docker güncellemesi. Denenmeyenler: VS Code, macOS, gerçek telefon.

## v1.7.4 (2026-12-23): takım daha az bekler, resim görevi durdurmaz

- **Takım** (`agents/team.py`): `Shared.sync` ortak görevleri üyelerin gerçek durumunda tutar (waiting, in_progress, done, failed). Üye kendi parçasına `team_tasks` ile "done" deyince `handed` yazılır, `release` çağrılır ve bekleyen parçalar rapor yazılmadan başlar. `Shared.finished` hiç yazmayan üyenin sonucunu mesaj olarak ekler (`auto`, liderin cevabında yinelenmez).
- **Takımda kodlama ajanları:** `external_agent(_lend=(şemalar, fn))` ve `agent_bridge.Bridge(extra=)` onlara `team_message` ve `team_tasks` araçlarını verir.
- **Kayıt** (`llm/modelstats.py`): `by` (chat / team / asked) ve son 30 `recent` satırı; `brief()` notları beşe yuvarlar ve altı saat saklar (istem önbelleği), `performance()` MCP aracı `model_performance`'ın metnidir.
- **Notlar herkese:** `prompting.roster` ve MCP araç açıklamaları notları taşır.
- **Canlı kart** (`mcp_live._sub`, `_talk`, `_jobs`, `mcp_card.js`): iş türü, token, `after`, neden, mesajlar, ortak görevler; `skipped` ayrı bir durumdur. `CLI_TOOLS` kodlama ajanlarının araç adlarını uygulamanınkilere çevirir.
- **Yardımcılar** (`llm/router.py`): `vision_helper` / `pool_eyes` (yalnız bulut modelleri; yerel modelin resimleri seçilen görsel modelde kalır), `fallback()`.
- **Resimler (376, 377):** `orchestrator._see_images` resim kabul etmeyen modele resim göndermez: yardımcılar sırayla, sonra uygulamanın kendi okuması; `run.blind` resmi reddeden sunucuyu unutmaz. `docread.enlarge` ve `_rows` küçük ekran görüntüsünü satır satır okur.
- **Arayüz:** `settings/PerformancePane.jsx`, `MultiModelPane.jsx`'te sağlayıcı başına kutu, `ModelsPane.jsx`'te sadeleşen yardımcı modeller.

## v1.7.3 (2026-12-23): öğrenen ve ölçülen ajan takımları

- **Notlar** (`llm/modelstats.py`): `WORTH` sonucu 0–1 arasına çevirir; model ve iş türü başına son 30 `marks`, `grade()` değerini verir (başlangıç 75, ağırlık 4); `choice()` deneme payı ekler. `router.pick(kind=)` nota göre 5'erli basamaklarla sıralar; `agent_model` rolün iş türünü kullanır.
- **Geriye bakış** (`agents/experience.py` `settle`): ekipli görevin sonunda, bir hatadan sonra liderin dosyasını düzelttiği üye `fixed`, denetimi geçen işteki üye `verified` olur (`modelstats.remark`).
- **Deneyim** (`agents/experience.py`): `memory/<alan>/agents/<tür>.md`, en çok 30 ders; üyeye en çok 6 ders ya da 1.200 karakter verilir. Kaynak: rapordaki `LESSON:` satırları ve çalışmayan komutun ardından gelen çalışan komut. `OUTDATED: <numara>` dersi siler. Otomatik bellek kapalıyken ve MCP üzerinden kapalıdır.
- **Takım** (`agents/team.py`): `after` bağımlılık sırası kurar (`_graph`), aşamalar da çalışır. `Shared.wrote` yeni tanımları ötekilere verir. `_collect(cap=)` ana görevin `THINK_CAP` sınırını üyelere koyar; ne çağrı ne söz içeren tur iki kez yönlendirilir, sonra parça başka modele geçer.
- **Üye olarak kodlama ajanları:** plan, dosya haberleri, proje kuralları, rol ve dersler istemlerine girer; `sub_shell = False` (Claude Code), uygulamanın `run`, `start`, `process` ve `stop` araçlarını MCP köprüsünden verir.
- **Arayüz:** `KindGrades.jsx`, Çoklu ajan penceresinde notlar ve "Önerilen ekip", daha dolu `TaskBoard.jsx`, Ajan deneyimi sekmesi (`GET /api/memory` `lessons`, `DELETE /api/memory/lessons/{role}/{id}`).
- **Ajanlar ve beceriler:** ajan dosyalarında `kind:`, yeni `reviewer` ve `teamwork`; 12 ajan, 31 beceri. İnceleme ve bulgular: [COKLU_AJAN_PLANI_2026-12-23.md](COKLU_AJAN_PLANI_2026-12-23.md).
- **İfadeler (345):** 13 ifade daha doğrusal sürede çalışıyor.

## v1.7.2 (2026-12-23): güvenlik düzeltmeleri

- **İstekler (340):** `/api`'yi `main._foreign` korur: `Host` bu bilgisayarın adı ya da izinli bir adres olmalı (DNS rebinding GET isteğinde `Origin` göndermez), gezinme olmayan başka site isteği reddedilir. `mcp_server.allowed_request` kaynağı bütün olarak karşılaştırır.
- **Dosyalar (341):** `/fs/raw`, `/upload/raw` ve otomasyon dosyalarını `policy.shown` gönderir: `nosniff`; HTML, XML ve SVG için `allow-same-origin` olmadan `Content-Security-Policy: sandbox`. Dosya döndüren her yeni adres bunu kullanır.
- **İfadeler (342):** `factory.RUN_LINE`, `catalog.REPO_SPEC`, `stream_parser.ATTR`, `memory_import._sections` başlıkları ve `Runs.jsx`'teki gönderim satırı yalnızca tek yoldan eşleşir.
- **Paketler (343):** `jspdf`, `exceljs`, `pptxgenjs`, `mathjs`, `echarts` ve `zod` kaldırıldı (hiçbir yer kullanmıyordu), `sharp` 0.35, `dompurify` 3.5. `katex` bulgu 378'den beri her yerde 0.19.1: `overrides` kaydı `rehype-katex` ve `mermaid`e aynı sürümü verir, belgelerin kullandığı `doc_assets/katex` de aynı dosyaları taşır.
- **GitHub (344):** CodeQL ve Dependabot uyarıları açık, `ci.yml` yalnızca `contents: read` yetkili. 311 uyarının ayrımı: [BULGULAR_2026-12-23b_GUVENLIK.md](BULGULAR_2026-12-23b_GUVENLIK.md).

## v1.7.1 (2026-12-23): silinen sohbet hemen gider, indirme adları artık değişmez

- **Silme** (`leftovers.py`, `tools/langserver.py`): `purge()` önce `langserver.release(klasör)` çağırır; bu, o klasörde ya da altında çalışan dil sunucularını kapatır. Çalışma klasörleri olduğu için Windows'ta onu kilitliyorlardı. `leftover` olayı yalnızca dosya kaldıysa, `leftover_gone` yalnızca kullanıcı bunları duyduysa gönderilir (bulgu 339).
- **Sürüm dosyaları:** tam dört tane, adlarında sürüm yok: `AI-IQ-300-Setup.exe`, `ai-iq-300_all.deb`, `AI-IQ-300-linux.run`, `AI_IQ_300.zip`. `packages.yml` ürettiğini yeniden adlandırır; kural `docs/TEMIZ_ZIP_KURALLARI.md` içinde.
- **Glama:** `glama.json` (bakımcı) ve `backend/mcp_start.py`: uvicorn'u boş bir yerel portta başlatır, MCP sunucusunu açar (düzey `auto`, `AIIQ_MCP_ACCESS`) ve `mcp_stdio_proxy`'yi ona bağlar. Glama'daki derleme adımları: `uv venv --python 3.12 .venv`, `uv pip install --python .venv/bin/python -r requirements.txt`. Dış programların araçlar için okuduğu metinler `backend/app/mcp_texts.py` içindedir; uygulamanın kendi modelleri kısa metinleri görür.
- **Belgeler:** on belge çifti kökten `docs/` klasörüne taşındı; `set_version.py` `docs/PROJECT_STATE*.md` dosyalarına bakar. README örnekleri `screenshots/media/demo-en.gif` ve `demo-tr.gif` (v1.7.8'den beri zipte de var).

## v1.7.0 (2026-12-23): görev sürerken mesaj, yeni otomasyonlar, çok daha az RAM

- **Yönlendirme** (`agents/steering.py`): kuyruk `run.steer` içinde, "hemen oku" ve silme uçları var, `steer_back` okunmamış mesajları yazı kutusuna döndürür. Mesaj bekliyorsa `_stream_turn` bir yanıtın iki yazma çağrısı arasında durur.
- **Kesilen yanıtlar** (`agents/continuity.py` `finished_calls`): argümanları tam olan çağrılar çalışır; `_partial_call` en sonuncuyu alır; `run.truncated["by"]` (user / connection) `_salvage`'a nedeni söyler. Geçici sağlayıcı hatalarında da geçerli.
- **Uyuyan MCP sunucuları** (`mcp_client.py`): araç listeleri `data/cache/mcp/` içinde, `wake()` / `sleep()` / `sleeper()` (hiç kullanılmadıysa 60 sn, çağrıdan sonra 600 sn ve yalnızca görev yokken); ayar `performance.lazy`. `searx_local.py` Docker'ı bir kez, ilk aramada açar. `app/__init__.py` numpy'yi tek OpenBLAS iş parçacığıyla yükler (363'ten 41 MB'a).
- **Tarayıcı sürücüleri:** `tools/browser.py` ve `tools/web.py` Playwright sürücüsünü penceresiyle birlikte kapatır.
- **Otomasyonlar:** `workflows/steps.py` (Google adımları, birkaç soru, kurallar), `once` ve `monthly` zamanlamaları, `resume`, tek adım denemesi, `on_error`; ön yüz `components/workflows/` altına bölündü.
- **Bağlam:** pencere ve sıkıştırma noktası birlikte yayımlanır; yerel modellerin eski adımları toplu kısaltılır; defter süren görevi bilir.
- **Bulgular:** [docs/BULGULAR_2026-12-22d_OTOMASYONLAR.md](BULGULAR_2026-12-22d_OTOMASYONLAR.md) (açık: 289 ve 306, kullanıcının cihazlarını ve Google hesabını gerektirir) ve [docs/BULGULAR_2026-12-23.md](BULGULAR_2026-12-23.md) (kısmen: 330, 334, 337).

## v1.6.0 (2026-12-22): kalıcı bellek, istediğiniz makinede komutlar, daha hızlı modeller

- **Bellek:** her sohbet ve proje için listeli (`MEMORY.md`) bir `.md` not klasörü; görev bitince küçük bir çağrıyla yazılır (`agents/memory_keeper.py`). Hiçbir modele sorulamayan konuşma 90 sn, 7 dk ve 25 dk sonra yeniden denenir. Diğer ajanların dosyaları önizlemeyle ve gizlenen anahtarlarla içe aktarılır. Beş sıkıştırma, iki model değişimi ve bir yeniden başlatma içeren sekiz mesajlık projede denendi: beş kararın hepsi dosya açılmadan sayıldı.
- **Komutların çalıştığı yer** (`backend/app/places.py`): bu bilgisayar, WSL, SSH, Codespaces, Dev Tunnel, uzak Windows (PowerShell). Dosyalar iki yönde eşitlenir, portlar `localhost`'a taşınır, tek bağlantı açık tutulur (komut başına 4,9'dan 1,1 sn'ye), şifre hiç saklanmaz.
- **Kararı model veriyor:** kullanıcının metnine bakan kelime kalıpları kalktı; neyin neden kaldığı [docs/MODEL_KARAR_SISTEMI.md](MODEL_KARAR_SISTEMI.md) dosyasında.
- **Model bilgileri** (`llm/template_facts.py`): sohbet şablonu jinja2'nin korumalı alanında deneme konuşmalarıyla işlenir; çağrı biçimi, düşünme anahtarı, düzeyler ve örnekleme sonuçtan okunur. Yerelde modelin kendi dosyası; açık bulut modelinde yayımcının Hugging Face deposu, `data/model_facts.json` içinde 45 gün saklanır. `llm/families.py` kapalı modelleri ve ölçülmüş davranışı tutar. Adıyla reddedilen parametre o modele gönderilmez.
- **Jeton:** `agents/context_delta.py` bağlam bloklarının yalnızca değişenini gönderir; test çıktısı özetlenir; araç listesi sohbet içinde yalnızca büyür; geçmiş adım adım kayar, 30 görevlik sohbette ön bellekten gelen pay %33'ten %84'e çıktı.
- **Yerel hız:** `llm/warm.py` model seçilince ya da yazmaya başlanınca istemi önceden okutur; yerel sistem istemi yaklaşık 1.640 jeton; düşünme adım başına sınırlıdır.
- **Yerel programlar:** `llm/localservers.py` Ollama, LM Studio, llama.cpp ve Colibri'yi başlatır, durdurur, yeniden başlatır; `llm/localpool.py` tek model dosyasını her programın klasörüne bağlar (sabit bağ, kopya yok); `llm/local_runtime.py` geçişte RAM'i boşaltır. RX 580'de LM Studio'nun Vulkan motoru anlamsız metin yazdığı için orada CPU motoru kullanılır.
- **Fabrikalar:** `agents/factory.py` iki tür tutar. Mobil: plan, tasarım, özellikler, veri, derleme, cihaz testi, inceleme, yayın. Web: önceki sekiz aşama.
- **Güncellemeler** (`backend/app/updates.py`): güncellenebilen her parça modülüne bağlı bir satırdır; ilgili parçalar birlikte ilerler (JDK, Gradle, Android düzeyi); kendiliğinden denetim günde bir kez çalışır.
- **Anlık anahtarlar ve bildirimler:** her değişiklik WebSocket ile duyurulur, bütün pencereler izler; sayfa kendi bildirimini göndermez, yalnızca Ayarlar > Bildirimler'de açık kanallar gönderir.
- **Bulgular, hepsi ölçülerek:** [docs/BULGULAR_2026-12-21.md](BULGULAR_2026-12-21.md), [docs/BULGULAR_2026-12-22.md](BULGULAR_2026-12-22.md), [docs/BULGULAR_2026-12-22b.md](BULGULAR_2026-12-22b.md), [docs/BULGULAR_2026-12-22c_AYARLAR.md](BULGULAR_2026-12-22c_AYARLAR.md). Kısmen doğrulananlar: ayrı bir bilgisayarda Dev Tunnel satırı ve gerçek bir Windows SSH sunucusuna ilk şifreli giriş.

## v1.5.6 (2026-12-21): modeller kendi yazdığı kodu unutmuyor

- **Her yazmadan sonra kod denetimi** (`tools/langserver.py`): `watch`, yazılan dosyanın ve onun adlarını kullanan proje dosyalarının tanılarını yazmadan önce ve sonra alır; `_judge` yalnız projenin kendi koduyla ilgili kesin hataları tutar (sınıf projede bir kez tanımlıysa ve her atası proje sınıfıysa "kapalı" sayılır), `_new` yalnız yazmanın eklediklerini. Sunucular: pyright ve `tsc --lsp` (npm, frontend/package.json); toplu denetleyiciler `_Stan` (PHPStan 2.4.0 phar, seviye 2), `_Javac` (JDK'nın javac'ı, `-XDrawDiagnostics`) ve `_Kotlinc` (kotlinc 2.5.0, preloader, @argfile). Java/Kotlin tip hataları yalnız her adı çözülen dosyalarda. Codex / Claude Code: `external_main._program_breaks` değiştirdikleri dosyaları denetler (`check_changed`).
- **Unutmayan bağlam:** `symbols.project_map` (imzalar, metotlarıyla sınıflar, sayfa id'leri, kullanımlar; bulutta 9000, yalın kipte 1800 karakter), ≥400K pencerelerde `request_cap` %30–45, KISALTILAN notlar özet taşır, son görevin izleri bütün gider. Takım üyeleri haritayı sistem isteminde, CLI programları `_context` ile alır.
- **Kurulum:** `step_tools` PHP'yi winget / brew / apt / dnf / pacman / zypper ile kurar, sonra `toolchain.install_checkers(["php"])`; mobil kurulum `toolchain._kotlinc` ile biter; `detect()` php, mobile.sdk ve core'u ancak denetleyicileriyle kurulu sayar. Yeni modül `mobile.flutter` (`mobile.install_flutter`, `data/mobile/flutter`). `java_shadow` makine + kullanıcı PATH'inde JDK'dan önce gelen java.exe'yi bulur; `step_java` JDK'yı yönetici izniyle makine PATH'inin başına ekler. Uygulamanın Modüller yazıları sihirbazınkiler (`m.*` → `mod_*`).
- **Görev sonları:** `untouched_todos` (dosyaları hiç yazılmamış işler bir kez geri gider, `settle_open_todos(run, changed)` onları açık bırakır); `task_proof.finish`, komutun üretmediği beklenen çıktıları `unchanged_only` işaretler (modele söylenir, "tamamlanmadı" satırı olmaz).
- **21 Aralık'ta yenilenen dosyalar** (sihirbaz baytları): kurulum betiklerimizin PROGRESS ayrıntıları `x MB / y MB` taşır, `UI.script_bytes` bunları `ui.dl`'e okur; Playwright'ın `N% of X MiB` satırı da; PHPStan / kotlinc `backend/checkers_setup.py` ve `toolchain._download` (`ON_BYTES`) ile iner; sihirbazda betikli bir adımın toplamı = bilinen dosyalar + boyut × (1 − oran), ilk sayıdan önce sayılan baytlar kalır (`run.pre`), kendi sayısı olmayan adımın hızı bilgisayarınki (`shown_speed`), tahminini aşan son adım `finishing` gönderir. Yeni ilerleme kartında tek kalan süre. `mcp_clients._vscode` yalnızca programın kendi izlerini sayar (`globalStorage`, `CachedData`, komut, kurulum klasörü), `add` kurulu olmayan bir program için hiçbir şey yazmaz. `/ws/events` kuyruğu ve `ws.receive()`'i birlikte bekler (sayfa bir şey göndermez, gelen her alım kapanıştır): uygulama `CancelledError` hatasıyla 4,3 s yerine 1,3 s'de kapanır.
- **Gruplu adımlar (21 Aralık):** `ActivityTrace.jsx` `groupsOf`, araç işinden sonra gelen her düşünme adımında adımları böler: bir tur = bir `Group` kartı (başlık = modelin notunun ilk satırı, yoksa araçların etiketleri; `stepKey` başına sayılı simgeler, hata sayısı, süre; çalışırken açık, sonra kullanıcının seçimi). Canlı kart (`mcp_card.js` `paint`) arka arkaya gelen aynı `kind`'ları tek satıra toplar (`.grp`, `.gt` düğmesi, içte `.steps.inner`); modeller ya da sayfalar çalışan adım tek kalır. `mod_g_core` 8 dile eklendi. `TimingRow` döşemeler (auto-fit 118px), bir `SPLIT` çubuğu (model/araçlar/takım/ek/yeniden deneme/uygulama) ve bir `dl`; yeni anahtar `timing_where` 8 dilde.
- **Ölçüldü** (docs/BULGULAR_2026-12-20.md madde 65): Nemotron 30B / 120B beş dilde 0–3/9 → 9/9, 120B + Qwen4 takımı 5/9 → 9/9 (Java), 0/9 → 9/9 (Kotlin), Codex / Claude Code / Qwen4 iki durumda da 9/9; Qwen4 çiçekçi 1361 sn yerine 624 sn'de 10/10.

## v1.5.5 (2026-12-20): canlı kart her görünümde aynı

- **Bütün görünümler için tek durum:** `mcp_live.state` aynı adımları birleştirir (`_joined`: `n`, `count`, `hidden`), bir adımı yalnız kendi oturumunun kartına verir (`_steps`) ve süreyi araları katmadan sayar (`_spent`). `mcp_card.js` cevaptan beri geçen süreyi ekler (`since`), adımları ve dosyaları açıp kapatır (`fold`).
- **Görevin sonu:** `task_result`, `id="done"` ile (`mcp_live.finish`); gelmezse kartı sessizlik kapatır (`IDLE`, `LAST` adımlarından sonra `IDLE_LAST`, her programda aynı), bir çağrıyla gelen kart (`own`) o çağrıyla kapanır. `done` almış kart kapalıdır: sonraki adımlar yeni kart ister. `mcp_live.forget` ve `mcp_files.forget_links` yalnız internet adresinden verilenleri siler (`net`). Küçük pencere yalnız yapımcısını bildiren tarayıcılara sunulur (`mcp_card.js` içinde `pip`).
- **Kart isteğe bağlı değil:** `mcp_server.py` içindeki `gate()`, kart yokken `CARD_TOOLS` araçlarına, `LOOKS` dışındaki her araca ve ikinci adıma her programda "NOT RUN YET" der; iki geri çevirmeden sonra kartı sunucu açar (`_self_card`). `SELF_CARDS` programlarında (aracın kartını araç çalışırken çizerler) kart `CARD_TOOLS` araçlarına bağlıdır ve yerini `live_view` ile, sorulan işten bulur.
- **Bu bilgisayara giden bağlantılar:** `mcp_card.js` içindeki `go`, bağlantıyı programa açtırır (`ui/open-link`). Codex yalnız https alır ve hata bildirmez; orada, ret gelince ve ikinci basışta kart `part=open|save` ile sorar, `mcp_server.py` içindeki `_open_own` o anahtarın sayfasını açar (`environment.browse`); internetten gelen programa asla.
- **Kart kendini yeniler:** `mcp_view.version(kind)` her canlı cevapla ve kart sonucuyla gider (`aiiq/card`). Sürümü farklı olan kart yenisini kendi aracının `part=card0..n` bölümleriyle alır ve aynı çerçevede yerine geçer (`renew`); çerçeve betiğe izin vermezse eski kart kalır.

## v1.5.4 (2026-12-20): canlı kart, sohbette dosyalar, konuşma başına klasör, arka plan

- **MCP klasörleri:** `backend/app/mcp_spaces.py`, `<MCP klasörü>/<program>/<konuşma>` düzenini kurar (12 saat boş kalınca yenisi açılır), konuşmanın çağrılar arasında okuduklarını tutar ve eski dosyaları bulur; `GET /api/mcp-files`, `/api/sessions/.../fs/*` yollarında oturum kimliği `mcp`. `mcp_view.py` MCP Apps dosya kartını ve indirme sayfasını çizer.
- **İnternet adresi:** `aiiq_connect.py` (v1.7.7'ye kadar `duet.py`; ayar adı `duet`, `/api/duet` ve `duet_*` metinleri aynı kalır, kayıtlı bağlantılar sürer); yol `/connect/<anahtar>/mcp` oldu (eskisi `/duet/` artık yanıt vermez); `mcp_server.INTERNET` oradan gelen çağrıları işaretler.
- **Arka plan:** `background.py` (anahtar, oturum açma kaydı) ve `launcher.py --keep` (çökünce yeniden başlatır; `--after PID` ile terminaldeki uygulamanın penceresi kapanana kadar bekler, `app_keep.lock` ile veri klasörü başına bir tane). Sayfa `lib/appMove.js` içinde bekler. Ekran: `BackgroundCard.jsx`.
- **Canlı iş ve görev verilen modeller:** `mcp_live.py` her MCP çağrısını başından itibaren tutar (canlı kart, `/connect/live/<bağlantı>`, Etkinlik); iki kartın betiği `mcp_card.js`, `ui://` adresi bir özet değeri taşır. `ToolContext.grant` (bağlantının araçları) `team.py` dosyasına (`run_alone`, `named`) ve `agent_bridge` üzerinden CLI ajanlarına ulaşır. 200 saniyeyi geçen çağrı `task_result` aracına devredilir.
- **Yeniden başlatmadan sonra canlı kart:** `mcp_live.py` kartları ve adımlarını en çok 2 saniyede bir, ayrı bir iş parçacığında `data/mcp-live.json` dosyasına yazar, açılışta okur (24 saat; bağlantı anahtarları yalnız SHA-256 özetiyle, araç cevapları hiç yazılmaz). `aiiq_connect._forget` dosyayı bağlantılarla birlikte siler.
- **MCP kartlarında belgeler:** `mcp_office.py`. Word ve PowerPoint'i uygulamanın kendi görüntüleyicileri (`frontend/render.html`, `src/render.jsx`) gizli tarayıcıda çizer, sonuç bellekte PDF olarak tutulur; her sayfa karta gerçek yazı katmanlı SVG olarak (`file_view` bölümü `leaf`, 61,5 KB'lik parçalar), dosyanın sayfasına `?page=` ile gider. Excel ve CSV, HTML tablo olur. `render.html` için arayüz derlemesi gerekir.
- **Yerel = internet:** `mcp_server.card_base(via)`, `WITH_CARDS` programlarına kart araçlarını `/mcp` üzerinden de verir; `/connect/*` uygulamanın kendisinden sunulur (uzaktan kontrole 404). `mcp_icons.LOGO` sunucunun ikonudur. İki sekmenin bağlantı ayarları `McpConfig.jsx` içindedir.
- **Silme:** `chat_data.py` bir sohbetin veri bıraktığı her yeri bilir (notlar, komutlar, değişkenler, CLI oturumları, arama dizini) ve eski sürümlerden kalanları listeler (`GET /api/leftovers`, `POST /api/leftovers/clear`). Fotoğraf ve müzik kopyaları sohbetin kayıt klasöründedir.
- **Pencereler eşit:** `main._tell_windows` her değişiklikten sonra `lists` / `files` olayı yayar; `GET .../fs/stamp` uygulama dışındaki değişiklikleri fark eder.
- **Modeller:** `model_down` ve `model_closed` hataları modeli dinlendirir ve başka modele geçirir; `router.fast_alternative`, `POST /api/sessions/{sid}/switch_model`. `catalog.uses`, yeteneğin ya da ajanın adını andığı araçları açar.
- **Açık denetimler:** Linux ve macOS'ta bildirime tıklama.

## v1.5.3 (2026-12-19): Claude Duet bağlantısı, denetlenen sonuçlar, daha güvenli uzun görevler

- **Duet:** `backend/app/aiiq_connect.py` yalnızca `/duet/<anahtar>/mcp` adresine ve araçların oluşturduğu tek tek dosyalara (`/duet/file/<bağlantı>`, `mcp_files.py`) yanıt veren yerel bir sunucu (kendi erişim düzeyiyle `mcp_server.handle`) ve önünde ngrok çalıştırır. `_watch` adresi 10 dakikada bir denetler, `S.refused` bu sürümün yanıtlayamadığı Claude isteğini tutar, main dalındaki `docs/aiiq-notice.json` duyuru getirir. Ekran: `AiiqConnectPanel.jsx`. ngrok, `installer.py` ve `setup_kit` içinde bir modüldür. 19 Aralık 2026'da gerçek bir Claude Duet hesabıyla doğrulandı. `backend/aiiq_probe.py` önceki tek araçlı denemedir.
- **MCP girişi:** Dinamik kaydı olmayan hizmetler için `mcp_client.py` (`set_credentials`, `own_client`) ve `GET/PUT /api/mcp/{sid}/credentials`.
- **18 Aralık planı:** `docs/AI_IQ_300_MODEL_BAGIMSIZ_SORUNLAR_VE_COZUMLER_2026-12-18.md` içindeki 01–62 maddeleri kodda. Ölçülmeyenler: gerçek modelle tam koşu (Nemotron 3.5 120B) ve Android maddelerinin cihazda denenmesi.

## v1.5.2 (2026-12-18) — Sistem araçlarında alan seçimi

- `tools/info_fields.py` alan adlarını, takma adları, şemayı ve kısa yanıt biçimini ortak yönetir. `health_check` uygulamanın sistem araçlarına katıldı. MCP'de beş araç da aynı kayıttan sunulur.
- Donanım ve yazılım sorguları varsa önbelleği kullanır. Önbellek boşsa yalnız istenen bölümlerin kaynakları çalışır. Mobil SDK dizinleri ve sağlık kontrolleri de ayrı ayrı seçilebilir. `compact=true` her satıra bir `anahtar: değer` yazar.

## v1.5.1 (2026-12-18): MCP üzerinden model havuzu, iş türüne göre performans, yeni README

- **Havuz araçları:** `list_models` kayıtlı bir araç (`agent_tools`, metni `mcp_server.list_models`'tan: `_use_line` kotası ve `_perf` kaydıyla havuz, kodlama ajanları, diğer modeller, kurulu yerel modeller); `mcp_server.OWN_TOOLS` `ask_models`'ı (parçalar önce farklı modellere ayrılıyor, sonra `asyncio.gather`; isteğe bağlı `kind="review"` denetimi) ve `health_check`'i tutuyor. `agent_tools.ask_one` ortak soru (`router.find_pool` ile adlandırılan model, `router.complete`'ten token `meter`'ı ve `first_ms`, `_stats` ile `modelstats`'a).
- **Türe göre:** `modelstats.record(kind=)` `kinds[kind]` tutuyor (tasks, ok, failed, partial, turn_ms, tps); `task_kind(steps)` ana görevin türünü araç adımlarından seçiyor (orchestrator ve external_main geçiriyor).
- **Belgeler:** README.md / README.tr.md yeniden yazıldı (kimlik satırı, videolar, indirme düğmeleri, altı özellik, mermaid diyagramı, gerçek bir çalışma, üç adımda kurulum); SCREENSHOTS, FEATURES ve INSTALL (EN + TR) taşınan bölümleri tutuyor.

## v1.5.0 (2026-12-17): MCP sunucusu olarak AI IQ 300, abonelik ajanları canlı ölçülüyor, çalışmasını gösteren Çoklu ajan ekibi

- **MCP sunucusu:** `mcp_server.py` (ayarlarda `cfg`/`set_config`: enabled, access read/auto/full, root; token gizli bilgilerde `mcp_server_token`; `allowed_request` yalnız loopback; `list_models` (agent_tools'ta kayıtlı araç, metni `mcp_server.list_models`'tan, team/external gruplarında), `OWN_TOOLS` ask_models / health_check (sunucunun kendi araçları, `OWN_WRITE` okuma düzeyinde ask_models'ı gizliyor; `agent_tools.ask_one` `router.complete` token `meter`'ıyla ortak soru), `_pool_note` havuzu ask_model/team açıklamalarına ekliyor, `router.find_pool` adları çözüyor; `handle` initialize/ping/tools/list/tools/call, boş resources/templates/prompts listeleri, logging/completion; tam açıklamalar ve `annotations` ile `schemas`; `GROUPS`, `DESTRUCTIVE`, `OPEN_WORLD`; `NEEDS_TASK` göreve bağlı araçları ve `my_location`'ı dışarıda tutuyor; `call` run id'si `mcp:…` olan bir `ToolContext` çalıştırıyor, `path_alias`, `split_args`, `redact`, 60.000 karakter sınırı; `LOG`, `CLIENT_NAMES` ile program başına bir satır veren `clients_seen` ile `_sessions`). `main.py`: `POST/GET/DELETE /mcp`, `GET/PATCH /api/mcp-server`, `POST /api/mcp-server/token` (ardından `mcp_clients.refresh_added`), `POST/DELETE /api/mcp-server/clients/{id}`. `approvals.request`, `mcp:` çalıştırmalarında hemen False döndürüyor.
- **İstemciler:** `mcp_clients.py` (Claude Desktop stdio kaydı, `claude mcp add/remove --scope user` ile Claude Code, `config.toml` içinde Codex `[mcp_servers.aiiq_300]`, Cursor, `servers` type http ile VS Code ve VS Code Insiders (`_vscode` onları ayar klasörü, komut ya da kurulum klasöründen buluyor), `serverUrl` ile Windsurf, `httpUrl` ile Gemini; `.aiiq-backup`, atomik yazım, okunamayan JSON reddi, `status`, `refresh_added`; `_package` Store kurulumlarını buluyor, `_claude_desktop` `Claude-Data/claude_<kimlik>` (`_claude_data`), yoksa MSIX `LocalCache/Roaming/Claude`, o da yoksa `%APPDATA%/Claude` dosyasına yazıyor ve kaydı eski kopyalardan çıkarıyor; Antigravity `~/.gemini/config/mcp_config.json`). `AIIQ_BRIDGE_PORT` varken (uygulamanın başlattığı agy görevi) köprü hiç araç sunmuyor. `mcp_stdio_proxy.py` (standart kütüphane, UTF-8 bayt akışları, `Mcp-Session-Id`, isteğin kimliğiyle JSON-RPC hataları). Kullanıcının Codex'inde kayıt varsa `cli_agents/codex.py` `_not_ourselves` `-c mcp_servers.aiiq_300.enabled=false` ekliyor; `cli_agents/agy.py` `_OWN_MCP` `~/.gemini/antigravity-cli/mcp/` altındaki okumaları gizliyor.
- **Panel:** `McpPane` içinde `server` görünümünde `McpServerPanel.jsx` (istatistikli durum başlığı, Genel bakış / Programlar / Araçlar / Etkinlik alt sekmeleri, `/mcp` üzerinden bağlantı testi, gerçek tokenla kopyalanan gizli yapılandırmalar); sekiz `languages/*.json` dosyasında `mcps_*` anahtarları.
- **İstek başına ölçüm:** `external_main._Turn` her model isteği için bir satır tutuyor (`request`, `answered`, `fit`, `req_tps`); Codex satırları `CodexAgent.requests()` ile geliyor (rollout `token_usage_record` kayıtları, `watch_meter` tarafından yoklanıyor), Claude Code'unkiler `message_start`/`message_delta` olaylarından, Antigravity'ninkiler `agent_response` kullanımından (`split=False`, ilk olay beklemesi `read_hint` olarak). Hız olayları `SpeedMeter` için `hold` (45 sn) taşıyor; Okuma / 1K için yedek, ilk olay beklemesinin ilk isteğin yeni tokenlarına oranı. `modelstats`, abonelik ajanlarının `CLI_TPS_MAX` (400) üstündeki hızlarını atıyor.
- **Ekip:** `_external_member`, `external_agent` aracına `_progress` ve `_team` veriyor; Claude Code ve Antigravity alt ajanları `stream-json` kullanıyor ve `sub_line` her çağrı için bir `tool:` satırı döndürüyor (`base._brief`); Codex bilinmeyen öğe türlerini de sayıyor. `_close_tasks`, `MAX_TURNS` (artık 24) sonunda araçsız son rapor (kartta `limit`), daha dar `DEPENDS`. Dış tur `done` öncesinde açık adımları kapatıyor. Claude alt ajanları `WebSearch,WebFetch` alıyor.
- **Composer:** `flagChips`, gönderilen mesaja Çoklu ajan / Web Fabrikası / Uygulama Fabrikası / Hedef / Plan modu etiketleri ekliyor (`SentChips`, tür `flag`); mesajlar en fazla on etiket tutuyor.

## v1.4.9 (2026-12-17): her model ekibi biliyor, daha anlaşılır Çoklu ajan penceresi

- **Kadro:** `agents/prompting.py` `roster(model_id, via)`, "Birlikte çalışabileceğin modeller ve ajanlar" bölümünü `router.pool()` (etiketler ve roller) ve `external_agents.enabled()` ile kuruyor, lideri dışarıda bırakıyor; `_system_prompt` bunu açık araç grubundan bağımsız olarak her modele ekliyor (orkestratörden yeni `model_id` argümanı), havuz varsa `TEAM_GUIDE`, bir ajan açıksa `external_agents.prompt_section()` ile birlikte. `external_main._context` bunu CLI ana modele yeni oturumda ve yalnız değiştiğinde yeniden gönderiyor (`team_sig`).
- **Çoklu ajan notu:** `prompting.team_mode_note(members, lead, via)` orkestratör ve `external_main.execute` tarafından ortak kullanılıyor (`opts.team_mode` varken her turda); lider (model kimliği ya da CLI ajanı) üyelerden çıkarılıyor.
- **Team aracı:** bir dış ajan açıkken orkestratör `team` grubunu havuz olmadan da sunuyor.
- **Composer:** `TeamPicker` lider kartını, gruplu üyeleri (havuz / abonelik ajanları) tümünü seç, sayılar ve etiket çipleriyle, bir "Nasıl çalışır" bloğunu gösteriyor; Çoklu model kapalıyken + menüsündeki öğe Ayarlar > Çoklu model'i açıyor ve kapandığında seçili ekip temizleniyor. Sekiz `languages/*.json` dosyasında yeni `team_mode_*` anahtarları.
- **Kurulum:** `build_plan` `docker` (`_docker`), `java` (yeni `java_env_ok`: JAVA_HOME ve kullanıcı PATH'i), `ffmpeg` ve `tools` adımlarını baştan yokluyor ve `skip`/`verified` işaretliyor; `detect()` `java_env_ok` kullanıyor. `UI.line` ANSI kodlarını siliyor (`plain`), alt süreçler `NO_COLOR`/`FORCE_COLOR=0` alıyor, günlük atlananların listesini, her adım için `[ok]` satırını ve bir kapanış özetini yazıyor.

## v1.4.8 (2026-12-17): tek tıkla bağlayıcılar, dosyadan MCP, tek düğmeyle Google

- **Bağlayıcı dizini:** `mcp_catalog.py` (yedi kategoride, her biri canlı denenmiş 73 servis; türler `mcp`, `google`, `microsoft`, `github`), `mcp_extras.py` (`/api/mcp-icon` ile `data/icons` içinde saklanan logolar, `user_config` ve `${__dirname}` ile `.zip`/`.mcpb`/`.dxt` paketleri, `mcp_bundles/_addons` içine kopyalanan Blender eklenti zip'leri, yerel port taraması). `McpPane.jsx`: öne çıkan kartlar, kategori blokları, bağlanma yolunu ve sunucunun kendi açıklamasını gösteren ayrıntı penceresi (`serverInfo`, talimatları ya da paket manifest'inden gelen `info.description`).
- **Giriş:** `lib/authTab.js` sekmeyi tıklamada açıp izliyor; kapanan sayfa artık düğmeyi kilitli bırakmıyor.
- **Modele giden hatalar:** `mcp_client.friendly_error` / `configured_down` (etiketler uygulama dilinde `checks.ui_text` ile), `prompt_section` içinde NOT READY notu, oturumu kapalı çağrı sunucuyu kapalı işaretliyor; stderr okuyucusu bekleniyor ve çıkış kodu bildiriliyor. Medya sonuçları `DATA_DIR/mcp_media` içine yazılıp tam yoluyla `<çalışma>/mcp_media/` içine kopyalanıyor.
- **Google:** yerleşik Masaüstü istemcisi `backend/app/google_client.json` (`connections.google_builtin`, `_gcred`; kullanıcının kendi istemcisi hâlâ önce gelir); yönlendirme her zaman loopback adresi (`main._loopback_base`), Google tünel geri dönüşlerinden çıkarıldı. `GOOGLE_DEFAULT` = calendar + people; `GOOGLE_RESTRICTED` (gmail.*, drive.readonly, chat.messages.readonly) Bağlantılar kartında servisleri kilitle işaretliyor.
- **Diskte anahtar deposu:** `secret_box.py`, `data/secrets.json` dosyasını mühürlüyor (Windows'ta sabit entropili DPAPI; diğerlerinde veri klasörü başına `keyring` içinde tutulan anahtarla Fernet; anahtar deposu yoksa düz JSON, 0600). `config._read_secrets` / `_write_secrets` açılmış sözlüğü dosya imzasına göre önbellekliyor, eski düz dosyayı ilk okumada mühürlüyor, açılamayan mühürlü dosyayı kenara alıyor (`secrets.unreadable-<zaman>.json`); `config._lock` bir `RLock`. `keyring` Windows dışı bir gereksinim.
- **Google iptali:** `connections.google_revoke`, `google_disconnect` silmeden önce yenileme jetonunu `oauth2.googleapis.com/revoke` adresine gönderiyor (`invalid_token` iptal edilmiş sayılıyor); `DELETE /api/connections/google` `google_revoked` döndürüyor, Google'a ulaşılamadıysa Bağlantılar kartı uyarıyor (`conn_google_revoke_failed`).
- **Onarım:** `checks.fix_claimed_names` içinde boşluk olan tam yolun kuyruğunu artık yeniden yazmıyor.

## v1.4.7 (2026-12-17): uzun görevlerde istikrar, kodlama ajanlarıyla App Factory, kapanan sunucular

- **Uzun görevlerde ajan kalitesi:** `agents/workmem.py` Flask/Jinja/Express bağlantılarını okur (`render_template`, `{% extends/include %}`, `url_for('static')`, göreli Python içe aktarmaları, `res.render`), route'u olmayan `url_for()` adlarını, başka dosyanın anmadığı view/şablonları ve her `.sql` dosyasının eklediği satırları listeler. `guards._loop_cut` kapalı kod bloklarını saymaz (aynı blok ancak 3 kez görülürse döngü); `streaming.py` önceki turu tekrarlayan düşünceyi durdurur; `continuity.py` kesilen düşünceyi yeniden okunacak dosyalarla "doğrulanmış plan değil" diye taşır, kayıt yalnız bir şey yapıldıysa yapılanı söyler.
- **Aşama kontrolleri:** `start` sunucunun ilk sayfasını ister (`_first_page`); çalıştırma aşaması yalnız 500'ün altında, boş olmayan yanıtla doğrulanır.
- **CLI ajanları:** fabrika modu, kotadan sonra kendiliğinden devam (`quota_resume.py`), görev klasöründe bırakılan sunucuların süreç yöneticisine alınması (`stray_servers`, `manager.adopt`).
- **Sunucular ve süreçler:** sohbet/proje silme sunucuları, WSL sitelerini ve sahipsizleri bırakır; `childguard.py` tüneli uygulamaya bağlar (job object) ve sahipsizleri kapatır; `launcher.py` temiz çıkar ve eski örnekleri kapatır; Antigravity otomatik güncellemesi kapalı, gizli günlük güncelleme.
- **Ortam:** `venvlock.py` uygulamanın `.venv`'i için pip kısıtı yazar; `config.hf_env()` Hugging Face'i susturur; SQLite düzenleyici, kendiliğinden phpMyAdmin girişi, `.md` önizleme.

## v1.4.6 (2026-12-16): mesajlara yanıt veren otomasyonlar, her dilde
- **Gelen mesajlar:** `workflows/inbox.py` (`/api/hooks` yönlendiricisi, `main.py` zamanlayıcının yanında başlatıyor): `channel` telegram | discord | whatsapp | sms | webhook, `allow`, `match`, `sample` alanlı `message` tetikleyicisi; `deliver()` dinleyen akışları başlatıyor (10 dakikada 30); `watch()` Telegram getUpdates ve Discord gateway döngülerini yalnızca açık bir akış dinlerken çalıştırıyor; `hook_receive` WhatsApp Cloud API ve genel / Twilio formlarını çözüyor, yanıtı 25 sn'ye kadar bekliyor (Twilio için 12 sn, TwiML). `reply` adım türü -> kanal başına `inbox.reply()`; elle çalıştırma yanıtı yalnızca gösterilen `test` kanalını kullanıyor. `store.save` akış başına `hook_key` tutuyor; `remote.py` `/api/hooks/` yolunu tünelden geçiriyor. Gizli değerler `notify_discord_bot_token`, `notify_whatsapp_token`, ayar `whatsapp.phone_id`.
- **Diller:** `nodes.Say` `wf_e_*` anahtarlarını `ui_text` ile okuyor; `check` / `ref_problems` / motor hataları uygulama dilini alıyor (modeller için sıkı denetim İngilizce kalıyor); düzenleyici `wft_<araç>` / `wfp_<araç>__<argüman>` gösteriyor, yoksa kayıt metnine düşüyor; şablonlar Türkçe ve İngilizce dışındaki dillerde `wf_tpl_*` alıyor (`templates.tpl_key`).
- **Düzenleyici:** araç değişince ortak argümanlar korunuyor; sorunlar adımın başlığını kullanıyor; tekrarlar kaldırıldı.

## v1.4.5 (2026-12-16): WSL adımı yeniden kuruyor
- **WSL adımı:** `build_plan` engellenmiş bir `wsl_check` sonucunu, engel çekirdekse (`KERNEL_GONE`) artık uyarıya çevirmiyor: `WSL_KERNEL[0]` ayarlanıyor ve adım kalıyor; `step_wsl` `ensure_wsl_kernel(ui, force=True)` çağırıyor, bu da `wsl --status` bir şey söylemese bile `wsl --update` çalıştırıyor ve dağıtım yanıt verene kadar sürüyor. Diğer engeller uyarı olarak kalıyor. v1.4.4 ayrı yayımlanmadı ve bu sürümle geliyor.

## v1.4.4 (2026-12-16): her yerde abonelik ajanları, uygulamaya dönen giriş, sabırlı tünel
- **CLI yan çağrıları:** `external_agents.ask(agent, model, messages, cancel, timeout)` mesajları düzleştirir (`flatten`), `MAX_PROMPT` ile kırpar, adaptörün yapılandırılmış tek seferlik komutunu geçici bir klasörde salt okunur çalıştırır ve yanıtı adaptörün kendi `sub_line` / `sub_result` işlevleriyle okur; `_ASK_SLOTS` program başına aynı anda iki çağrıya izin verir. `router.stream_chat` `main_agent(model_id)` kimliklerini önce oraya gönderir ve metin, kullanım ve bitiş olaylarını verir. `workflows/api.py` taslağı `ProviderError`'ı mesajıyla 502'ye çevirir.
- **Takımlar:** `team.external_of(field)` `codex` / `claude` / `agy` ve programların model kimliklerini (program, model) olarak eşler; `_member` CLI olan solo / ayrılmış modeli `_external_member`'a (modeliyle) gönderir.
- **Giriş:** `login_start(agent, remote, manual)`; manual bu bilgisayarda uzak kod akışını kullanır (`/api/external-agents/login` `manual` alır). `AgentLogin` kodla girişte sekmeyi tıklamanın içinde açar, programın kendi sekmesi taşınamadığında `/api/auth/result` sayfasını bir pencerede gösterir.
- **Tünel:** `TUNNEL_VERIFY_SECONDS` 150 (sonra `tunnel_unverified` olarak gösterilir), `TUNNEL_CHECK_SECONDS` 20 dk, `TUNNEL_RENEW_SECONDS` 10 dk (bir yenileme, `S.tunnel_renewed`); sırayla Cloudflare ve Google DoH, sonra dönen IP'ye `sni_hostname` ile HTTPS. `status()` `tunnel_since` ve `tunnel_renewed` ekler; `RemotePane` doğrulanmamışken 5 sn'de bir sorar, bekleme süresini gösterir ve açıldığında bildirim verir.
- **Sihirbaz ilerlemesi:** `Run.scale` (biten adımların gerçek / tahmini süresi), `Run.shown` (geri gitmeyen yüzde), yüzde = geçen / (geçen + kalan), kalan sürede asimetrik yumuşatma (aşağı 0,35, yukarı 0,12).

## v1.4.3 (2026-12-16): tek tek kodlama ajanları, doğru ilerleme, sekiz dil
- **Modül olarak ajanlar:** `installer.AGENTS` (codex, claude, agy), `AGENT_MOD` (`agent.<komut>`), `AGENT_DEFAULT` (`catalog.expand` içinde `agents` buna açılır); her ajan için bir `step_agent(ui, cmd)` (önce npm, sonra winget). DeepSeek Harness (`dsh`) denendi ve çıkarıldı: uygulamada ajan olarak çalışmıyor, DeepSeek zaten bulut sağlayıcısı olarak var. `catalog` içinde `agent_item` ile `agents` grubu.
- **Masaüstü uygulaması kopyaları:** `cli_origin` / `cli_copies` / `agents_here` her kopyayı ve türünü bulur (app, winget, npm, native); masaüstü uygulaması CLI'yi taşıdıkça `agent_removable` false (`DESKTOP` desenleri, `%LOCALAPPDATA%\OpenAI\Codex\bin`, Claude MSIX). Sihirbaz `bundled` (ajan -> uygulama) alır ve `bundled_badge` / `bundled_why` gösterir; Ayarlar > Modüller `mod_bundled` / `mod_bundled_why` gösterir.
- **Kaldırma:** `remove_agent` kaynağa göre: `npm uninstall --global`, `winget uninstall --force` ardından `_rm_under` ile `Packages/<id>_*` klasörü, kullanıcı PATH girdisi (`_user_env(drop_path=)`) ve `WinGet/Links`; Claude Code'un kendi kurulum dosyaları; masaüstü kopyalarına dokunulmaz.
- **Sihirbaz:** `fixedItem` (kurulumda kilitli, yöneticide kaldırılabilir), `toggle` ihtiyaçları ekler ve bağımlıları işaretler (`auto_added`, `auto_removed`, `auto_dropped`); Almanca eklendi (`i18n.json`, 8 dil); `t()` her yer tutucuyu değiştirir.
- **İlerleme:** araç çıktısından `UI.dl` / `UI.count` (pip `--progress-bar raw` "Progress N of M", "Downloading x (15.3 MB)", winget "a MB / b MB", docker katmanları); `server.account()` adım başına gerçek MB tutar, adımın %98'iyle sınırlı ağ sayacına döner ve kalan süreyi her adımın kurulum süresi artı MB / hızdan yumuşatarak hesaplar.
- **SearXNG / WSL:** `wsl_kernel_missing` + `ensure_wsl_kernel` (yönetici izniyle `wsl --update`, sonra `--web-download`), `docker_engine` motoru bekler; Docker varsa arka uç Docker kalır; `searxng`, `docker`'dan önce kaldırılır.
- **Uygulama dilleri:** `languages/de|fr|pt|ar|ja|zh.json`, `en.json`'un bütün anahtarlarıyla (uygulama dışında çevrildi; anahtar kümesi ve `{yer tutucular}` denetlendi, anahtar sırası `en.json` ile aynı), 41 `agents/` ve `skills/` dosyasında `title_<dil>` / `description_<dil>`. Üç iş parçacıklı `i18n.translate_parts` makine çevirisi Google'ın 429 sınırına takıldı; sonraki koşularda tek iş parçacığı ve bekleme kullanılmalı.
- **Sağdan sola:** `store.js`, `<html dir>` değerini `RTL_LANGS`'e göre ayarlar (kayıtlı tercihlerden ilk çizimden önce de); bütün bileşenler mantıksal Tailwind sınıfları kullanır (`ms/me`, `ps/pe`, `start/end`, `text-start/end`, `border-s/e`, `rounded-ss/ee`; `left-1/2 -translate-x-1/2` ortalaması fiziksel kalır), `index.css` mantıksal özellikler; `[dir=rtl]` kuralları kodu / terminalleri / düzenleyicileri soldan sağa tutar, karışık metne `unicode-bidi: plaintext` verir ve yön simgelerini aynalar; video sahnesi ve zaman çizelgesi, iş akışı tuvali, çizim alanı ve oynatıcılar `dir="ltr"` taşır.
- **Temiz zip:** `make_clean_zip.py` kökteki `unins*.exe/.dat/.msg` dosyalarını almaz.

## v1.4.2 (2026-12-15): kurulum paketleri, kurulum sihirbazı, modül yöneticisi
- **Kurulum paketleri:** `packaging/build.py` (standart kitaplık) temiz zipi `data/` olmadan hazırlayıp Windows `AI-IQ-300-Setup-<s>.exe` (`packaging/windows/aiiq300.iss`, Inno Setup 6, kullanıcıya özel, kısayollar, `data/` `chat/` `workspace/` silmeden önce soran kaldırıcı), Linux `.deb` (`/opt/ai-iq-300`, `~/.local/share/ai-iq-300` klasörüne kopyalayan `packaging/linux/ai-iq-300` başlatıcısı) ve `.run`, macOS `.pkg` / `.dmg` (`packaging/macos/launch.sh`) derliyor. Çıktı `packages/` (zipe girmez). `.github/workflows/packages.yml` etikette Windows ve Linux'u derliyor; macOS yalnızca bir Mac'te (2026-12-16'dan beri GitHub Actions'ta macOS yok, CI testleri de dahil).
- **Kurulum sihirbazı:** `setup_kit/wizard/` (server.py, app.js, 7 dilli i18n.json) `installer.build_plan()` çalıştırıyor; ilerleme alınan baytlardan (32 bit sayaç başa sarması işleniyor).
- **Modül yöneticisi:** `GET /api/modules`, `POST /api/modules/manager`; kurulu modüller yeniden çalışmıyor; kaldırma `installer.removal_steps` / `remove_module` ile (`REMOVABLE`; çekirdek, deps, wsl asla), `searxng_setup.py --remove`.
- **Başlatıcı:** `data/app_control.json` (PID, port, anahtar); yeni başlatma eski uygulamayı `POST /api/app/quit` ile kapatıyor.
- **Kodlama ajanları:** `external_main._big_result` (`.aiiq/tool-results/`), `doc_tools._keep_earlier`, `workmem.task_note`, `agent_bridge._lean`.
- **Temiz zip:** `docs/make_clean_zip.py` `data/` klasöründen hiçbir şey almıyor (`data/wsl_env.json` da) ve sızarsa duruyor.

## v1.4.1 (2026-12-14): abonelik ajanları tam senkron
- `external_agents.listed()` (açık ve hazır) `picker_providers`, `picker_models`, `sync_quota`, `/api/usage` ve `agents_rev`'i belirliyor. `picker_models` satırları `vision`, `thinking`, bütün çaba seviyeleri (`EFFORT_LEVELS`) ve pencere taşıyor (programın değeri, `plan_note`'tan `data/external_usage.json` içinde model başına `windows`, ölçülen 5.5 takma adları için Claude 1M); `router.context_info` aynı satırı okuyor.
- `external_main`: eklenen resimler (Codex `-i`, diğerleri yol ile); `compress()` (Claude `-p /compact --resume`, Codex / Antigravity oturumunda özet -> `sessions.summary`, durum sıfırlanıyor); `_earlier` sohbetin özetinden başlıyor. `POST /api/sessions/{sid}/compress` ajan modellerini oraya yönlendiriyor. Antigravity çıkışı konsolunu açıyor.

## v1.4.0 (2026-12-14): Antigravity CLI, kurulumda ajanlar, MCP ile uygulamanın tamamı
- **Antigravity CLI:** `external_agents`'a `agy` eklendi (`AGENTS`, `NAMES`, `MAIN_PIDS["antigravity-cli"]`; `~/.local/bin`'de ya da winget paket klasöründe bulunuyor; `info()` `agy models` / `agy usage` okuyor; alt ajan için `build()`, ana model için istemi `-p`'nin hemen arkasına koyan `main_argv()`; haftalık pencere için `agy_quota()`; giriş kendi konsol penceresini açıyor). `agents/external_main.py` `_Turn.agy` `init` / `step_update` / `result` okuyor. MCP: `agent_bridge.agy_register` `aiiq`'yu bir kez `~/.gemini/config/mcp_config.json`'a ekliyor, `agy_env` `AIIQ_BRIDGE_PORT` / `AIIQ_BRIDGE_TOKEN` veriyor; `agent_mcp.py` argüman almayınca bunları okuyor.
- **Kurulum:** `installer.py`'de `agents` adımı (`CORE` içinde): `AGENTS` listesi, `_agent_found`, eksik her ajan için winget.
- **Köprü:** `agent_bridge.SKIP = {"need_tools"}`; `external_main._context` kuralları, hafızayı, yetenek listesini ve `/yetenek` / `@ajan` yönergelerini ekliyor; Codex `tool_timeout_sec=3600`, Claude Code `MCP_TOOL_TIMEOUT=3600000`.
- **Kota:** Claude Code `rate_limit_event.unifiedWindows`; yalnız haftalık not (`ai_ext_main_quota_week`); sıfırlanma zamanları `data/external_usage.json`'da; `external_agents.codex_quota / claude_quota / sync_quota`, `POST /api/external-agents/quota/sync`, `/api/usage` senkronluyor (60 sn) ve `subscription` işaretliyor; Kotalar'da `PlanBars`; sağlık bildirimindeki `agents_rev` seçiciyi yeniliyor; `_agents_watch` ajanları 5 dakikada bir yeniden denetliyor.

## v1.3.7 (2026-12-14): ana model olarak Codex CLI / Claude Code, MCP köprüsü, giriş
- **Ana model:** `agents/external_main.py` (`orchestrator.execute`'un ilk satırından yalnızca `codex-cli:` / `claude-code:` kimlikleri için giriliyor, `external_agents.main_agent`): istem stdin'den verilerek `codex exec [resume ID] --json -c sandbox_mode=... -` ya da `claude -p --output-format stream-json --verbose --include-partial-messages --mcp-config ... --strict-mcp-config --permission-prompt-tool mcp__aiiq__approve [--resume ID]` çalışıyor; olaylar delta / adım / yapılacaklar oluyor; oturum kimliği `.session/main_agent.json`'da tutuluyor. Kullanım: Codex kendi rollout günlüğünden (`last_token_usage`, `model_context_window`, `rate_limits`), Claude Code `result` / assistant `usage` / `modelUsage`'dan. `usage.record`, `modelstats.record` ve `external_agents.plan_note`'a kaydediliyor (`data/external_usage.json`, `/api/usage`'da `plan` olarak).
- **MCP köprüsü:** `agent_bridge.py` (127.0.0.1'de asyncio soketi, anahtar, programın kendi araçları dışındaki `tool_schemas`, `tooling._run_tool_once` ile çağrı, Claude Code'un izin soruları için `decide`) + `agent_mcp.py` (yalnız standart kütüphaneyle stdio MCP sunucusu).
- **Seçici ve pencereler:** `/api/models/providers` ve `/api/models/of/{pid}` oturum açmış programları önbellekteki `info()`'dan ekliyor (açılışta ısıtılıyor); `router.context_info` bu kimlikler için sağlayıcısız cevap veriyor.
- **Giriş:** `external_agents.login_start / login_view / login_code / login_cancel / logout`; API `POST /api/external-agents/login`, `GET|DELETE /api/external-agents/login/{id}`, `POST .../login/{id}/code`, `POST /api/external-agents/{agent}/logout`. Uzak sayfalar (ya da `aiiq_remote`) `codex login --device-auth` ve `BROWSER=none` alıyor.
- **Arayüz:** Sağlayıcılar kartında `AgentLogin`, Kotalar'da plan satırı, rehber yazısı `subscription-agents`.

## v1.3.6 (2026-12-14): harici ajanlar, Çoklu ajan modu, havuz rolleri, anahtar bağlantıları
- **Harici ajanlar:** `external_agents.py`: `find` (ayardaki yol, Codex `%LOCALAPPDATA%\OpenAI\Codex\bin\*\codex.exe`, Claude Code `~/.local/bin`, masaüstü uygulamasının paketli kopyası, npm kısayolu; `.bat` sarmalayıcı atlanıyor), `info` (sürüm, `codex login status` / `claude auth status`, modeller `~/.codex/models_cache.json` + `config.toml`'dan; kimlik dosyaları asla), `build` (`codex exec --skip-git-repo-check --ephemeral -s read-only|workspace-write -C KLASÖR -o DOSYA`, `claude -p --tools Read,Grep,Glob[,Edit,Write] [--permission-mode acceptEdits]`), `child_env` (`CLAUDE*` / `ANTHROPIC_*` / `AIIQ_*` atılıyor; Claude Code için isteğe bağlı gizli anahtarlardan `ANTHROPIC_API_KEY`), `test`. `external_agent` aracı (`external` grubu, biri etkinken sunuluyor): sohbetin bir arka plan süreci (`process_manager`), beklenerek ya da `notify` ile `wait=false`; `jobs.message` ajanın son cevabını kullanıyor (`result_fn`). API: `GET /api/external-agents`, `POST /api/external-agents/test`; ayar `external_agents`.
- **Çoklu ajan modu:** `ChatIn.team_mode` / `team_members`; orkestratör böl-ve-denetle notunu ekliyor, `team` + `external` gruplarını açıyor; `team` üyeleri `agent` alıyor (parça için ayrılan havuz modeli ya da yazma modunda `external_agent` ile çalışan `codex` / `claude`).
- **Havuz rolleri:** `router.agent_model` rol etiketli bir havuz modeli seçiyor (`ROLES`), `modelstats.rank_key` sırasıyla; `config._clean` eski `multi_model.agents` atamasını etikete çeviriyor, havuz kaydedilince eski atama siliniyor. `router.suggest_tags` + `GET /api/models/suggest-tags` (bildirilen görsel / araç / düşünme / pencere, aile ve ad).
- **Sağlayıcılar:** her bulut sağlayıcısında `key_url`; `anthropic_gateway` kaldırıldı (kayıtlı, kapalı kopya atılıyor); LiteLLM tabanlılarda notlu `gateway: true`.
- **Ölçüldü:** CHANGELOG girdisine bakın (geçici veride altı canlı görev, hepsi geçti). 1149 test geçiyor.

## v1.3.5 (2026-12-13): uygulama içi tarayıcı köprüsü, uzaktan önizleme, buton / yerleşim denetimi, açılışta dil
- **Tarayıcı:** `browser_bridge.py` (`preview_server`, `frame_proxy` (sıkıştırmasız yanıt istiyor) ve `gateway` tarafından HTML'e ekleniyor) üst pencereye `nav` (adres, başlık, load, start) ve `log` (hatalar, uyarılar, yüklenemeyen kaynaklar, yakalanmamış promise'ler) gönderiyor; `back` / `forward` / `reload` alıyor. `MediaViewer.BrowserDialog`: canlı adres (frame-proxy kökeni asıl adrese çevriliyor), geri / ileri / ilk sayfa / yenile, yakınlaştırma, döndürme, konsol paneli (`start`'ta sıfırlanıyor).
- **Uzaktan:** `gateway.py`: uzaktan sunucuda (`RemoteApp`) `/pv/<anahtar>/…`; anahtar = önizleme sunucusunun klasör anahtarı ya da rastgele bir port anahtarı; `allow-same-origin` olmadan CSP `sandbox`, kök bağlantılar / CSS `url(/…)` / `Location` yeniden yazılıyor, X-Frame-Options ve frame-ancestors kaldırılıyor, uygulamanın kendi dinlediği portlar reddediliyor (`_own_ports`). `fs/preview` ve `servers/wake` bunu yalnızca uzaktan gelen isteklere veriyor.
- **Yerleşim:** `FilesView`: önizleme alt çubuğu `flex-wrap` + `whitespace-nowrap`; liste bir `@container` (araç çubuğu yazıları `@2xl`, tür `@lg`, boyut `@md`, tarih `@2xl`), bir dosya açıkken ağaç `2xl` altında gizli.
- **Dil:** `store.js` son paketi `localStorage`'da (`aiiq.dict`) saklıyor ve oradan başlıyor; `bootstrap` dili sohbet listesinden önce yüklüyor; `App` metinler gelene kadar `Splash` çiziyor ve bu sırada her 2 sn'de bir soruyor.
- **Ölçüldü:** geçit denetimi 17/17 (eşleşmemiş 401, sandbox, ham isteklerle dizin dışına çıkma 404, kendi portlar reddedildi, yönlendirme / bağlantılar içeride); tarayıcı: bağlantı → adres izliyor, geri, konsol 3 hata + 1 uyarı, sonraki sayfada 0; saklanmış paket olmadan yenileme: açılış ekranı → 248 ms'de metin, ham anahtar yok; tüm görünümlerin 1024 px ve 375 px denetimi: 0 sorun. 1149 test geçiyor.

## v1.3.4 (2026-12-13): modelin süre sınırı çalışan işi öldürmüyor, büyük dosyalar okunmadan önce
- **İşler:** `process_manager._expire`: `keep_for`'da (modelin uygulama sınırını aşan `timeout`'u) hâlâ çalışan bir iş (`_still_working`: 15 sn içinde çıktı ya da 5 sn'de 256 KB klasör büyümesi) `JOB_MAX_HOURS` altında sürüyor; boşta olan eskisi gibi durduruluyor. `/api/servers` `job` gönderiyor; `EnvironmentPanel` bir işin bir saati aşan üst sınırını göstermiyor.
- **İndirmeler:** `web_tools._download` okumadan önce `Content-Length`'i `SAVE_MAX` (500 MB) ile karşılaştırıyor, `_too_large` boyutu ve arka plan `curl` komutunu söylüyor; durdurma "download stopped" veriyor. `web.fetch` `MAX_DOC_BYTES` sınırıyla akış olarak okuyor (`_too_large_to_read`). `errors.js`: `te_too_large`, `te_not_file`, durdurulan → `te_blocked`.
- **Ölçüldü:** yerel sunucu: 5,5 GB kaydetme 0,36 sn (önce yaklaşık 60 sn ve 500 MB), boyutsuz 700 MB 500 MB'ta durdu, 5,5 GB okuma 0,19 sn ve bellekte 0 MB, sayfa ve küçük dosya değişmedi; uygulama sınırı 8 sn ve model sınırı 20 sn ile süreç yöneticisi: 40 sn'lik indirme tamamen bitti, boşta bekleyen komut 20 sn'de durdu. 1149 test geçiyor.

## v1.3.3 (2026-12-13): GitHub içe aktarma ilerlemesi, uzaktan kontrol anahtarları, tünel geri dönüşleri
- **GitHub içe aktarma:** `connections.github_import` `git clone --progress`'i arka planda başlatıyor (`_IMPORTS`, `_clone`, tek yüzdeye ağırlıklandırılan `_GIT_PROG` aşamaları); `GET /api/connections/github/imports`, `POST .../import/cancel` (`_kill_tree`: Windows'ta `taskkill /T`, Git'in `git.exe`'si bir sarmalayıcı), `_remove_dir` yeniden deniyor; `POST /api/connections/github/remove` (`github_remove`: dosyalar yalnızca `PROJECTS_DIR` içindeyse siliniyor). `ConnectionsPane` `GitHubRepos`: satır çubuğu, iptal, aç, kaldır paneli, yerinde liste güncellemesi; `GitHubProjects` bir olaydan sonra yalnızca yeni projeleri denetliyor.
- **Uzaktan kontrol:** `remote.save_conf` uzaktan kontrolle birlikte tüneli kapatıyor; `status()` `tunnel`'ı yalnızca açıkken bildiriyor; tünel okuyucusu ölü bir adresi temizliyor. `RemotePane`: kapalıyken Güvenlik ve tünel soluk ve devre dışı, "açılıyor" durumu, adres gelene kadar 2 sn'de bir yoklama.
- **Geri dönüşler:** `main.CALLBACKS`, `_callback_base` (tünel açıkken ve seçim `auto` ise https tünel adresi), `GET/PUT /api/connections/callbacks` (`callback_base` ayarı); Google ve MCP OAuth başlangıçları bunu kullanıyor; `remote.OPEN_PATHS` iki geri dönüşü eşleştirmesiz geçiriyor (bilinmeyen state reddediliyor). Bağlantılar'da `CallbackBox`, Google rehberi adımı önerilen adresi kullanıyor.
- **Canlı ölçüldü**, ayrı bir test kopyasında (kendi verisiyle): içe aktarma ilerlemesi, iptal (klasör ya da git süreci kalmıyor), aç, dosyalarıyla kaldır; uzaktan kontrol kapat / aç / tünel; gerçek tünelden geri dönüşler (bilinmeyen state için 400, diğer `/api` 401); sahte modelle tünel üzerinden telefon eşleştirmesi: Tam erişim komutu sormadan çalıştırdı, varsayılan mod onay bekledi. 1149 test geçiyor.

## v1.3.2 (2026-12-13): araştırma kanıtı, istem önbelleği, arka plan işleri
- **Araştırma (madde 1-10):** `fetch_url` / `read_document` sorgu parçaları tabloyu başlığıyla bütün tutar ve gruplu satırları etiketler; uzun MCP / JSON sonuçları girdi başına sıkıştırılır ve `.tool-results/` altına bütün kaydedilir; kırpılan okumalarda `PARTIAL READ` satırı; `web.py` `_by_weight` sayfaları sorgunun nadir kelimelerine göre sıralar, bir görevde aynı adres iki kez çekilmez; MCP adları kanıt aracı sayılır; asistanın sayıları kanıt değildir, okunan sayılar `.session/figures.json`'a gider; `make_doc` ve cevapta yanlış yerdeki sayı notu; `tools_ms` duvar saati birleşimi; araç sonuçlarındaki talimatlar için sabit kural; adresler teslim edilecek dosya değildir (`checks.missing_deliverables`).
- **Önbellek (madde 11):** `context.task_context` varsayılanı `all`; görev bağlamı her sağlayıcıda sabit önekten sonra, en az değişenden en çok değişene; araç sırası sohbet boyunca korunur (`cachediag.py`); `llm/providers.py` içinde sağlayıcı önbellek ipuçları.
- **Arka plan işleri (madde 12-15):** `process_manager` (job / notify / keep_for, `detach()`, `JOB_MAX_HOURS = 6`, çıkış kancaları, ilerleme kareleri, `read_pct` / `read_meter`, `stop_owner(keep_jobs=)`); `shell_tools` (yönlendirmeyi gözeten beklemeli `process` aracı, `start notify`, `_port_of` adres portlarını yok sayar, run yönlendirmede arka plana geçer); `agents/jobs.py` (çalışan görevde iş notları, sohbet başına `open_jobs` / `wait_jobs`, sonraki görev için `running_note`, görev sonrası hız sınırlı `wake`); orkestratör bitirmeden önce sohbetin işlerini bekler, araç turunda yazılan yönlendirme cevabını saklar; ön yüzde `ProcProgress` (sayılar, işin en son canlı adımında tek çubuk), sohbet listesinde yüzde, uygulama olayı notu.
- **Ölçüldü:** uygulamada canlı: indirme sürerken ara iş, Durdur / Devam et / yeni mesaj, hatayla bitişten sonra uyandırma; 1149 test geçiyor.

## v1.3.1 (2026-12-12): yan indirmeler, yumuşak model süre sınırları
- **U1:** `guards.FETCH_CMD` / `ASKS_FETCH` / `side_fetch()`; orkestratördeki `fetch_failed`, başarısız bir indirmeden sonra write_file / edit_file ya da yazılmış bir make_doc başarılı olunca `unresolved` / `last_cmd_failed` değerlerini temizler; "son komut BAŞARISIZ" notu düzeltmeyi yalnızca sonuç ona bağlıysa ister.
- **U2:** `process_manager._supervise(hard_timeout=)` ve `tree_bytes()` (os.stat boyutları, en çok 30.000 girdi / 0,6 sn); `shell_tools` uygulamanın `command_timeout` değerini sert sınır olarak geçirir; komut çıktı verirken ya da klasörü 256 KB'den fazla büyürken modelin süresi 15 sn uzatılır.
- **Ölçüldü:** deponun timeout 60 ile `git clone --depth 1`'i: 108 sn sonra çıkış 0 (60 sn'de kesiliyordu); timeout 8 verilen boşta bekleyen süreç 8 sn'de biter; 1149 test geçiyor.

## v1.3.0 (2026-12-12): güvenilirlik düzeltmeleri
- **Düzeltmeler, 1. bölüm:** karışık / sarılı araç çağrıları ayrıştırılır ve atılan çağrılar bildirilir (`P2b`), sağlayıcı tekrarları adım sayısından düşülür (`run.free_steps`), ruff bulguları iş sürerken söylenir, değiştirmeden önce okuma ve verilen test korumaları, teslim edilen dosyalarda test verisi, EVREN `auto` ailesi yanıt veren modelden, 429 hızlandırması (`usage.pace`, anahtar ve model başına AIMD sınırları), `localhost` yerine `127.0.0.1`, Ollama model klasörü.
- **Düzeltmeler, 2. bölüm:** F01 adım sınırı yanıtla biter; G1 `controlled_exit` (bilerek yapılan hata çıkışları başarısızlık değil); F05 / L4 bulutta `pressed` pencerenin 0,3'ünde; F11 yetenekler `_short_desc(v, 100)`; G2 kısaltma işareti dosyalara girmez; G3 `ruff --fix` notu; G4 uygulama notları izlerde; F02 Türkçe yerel ayar notu (`hostinfo.locale_line`); L5 rapor kapağı gerçek Heading 1 ile gölgeli paragraflar (`docs_gen.band`); E2 `_unread_files` kaldırıldı; E3b `php -r` / `node -e` stdin üzerinden (`shell_tools.PY_C`, `INLINE_FLAG`); `verification.engine.open_checks` yalnızca FAILED listeler; `patch_check` sıralı blokları birlikte değerlendirir; L6 `checks.WORD_DOC` (Word yalnızca dosya ya da biçim olarak; dosya adındaki `report` belge grubunu açmaz); N2 429 beklemeleri: `usage.told_wait` (Retry-After, retry-after-ms, x-ratelimit-reset-*, RateLimit-Reset), `usage.window_free_at` / `mark_sent` (dakikalık pencerede yer açılana kadar tek bekleme), `ProviderError.guessed` (kendi tahminimizle model değişmez).
- **PHP:** `backend/app/php_setup.py` (`ensure_extensions`: paketli eklentiler `PHP_INI_SCAN_DIR` ile `data/bin/php.d/aiiq-extensions.ini` içinde, php.ini yoksa `PHPRC`), `toolchain._php_ini` ve `installer._php_extensions` kullanır (kullanıcı ortam değişkeni).

## v1.2.0 (2026-12-10): KV önbellek planı (docs/KV_ONBELLEK_PLANI_2026-12-10.md)
- **Katman 1 (yerel modeller):** `prompting.TASK_SPLIT_MARK`, `split_prompt()`, `split_mode()` (`context.task_context` = local / all / off), `with_task_context()` görev kısmını isteğin önüne koyar; `history._history(stepped=)` / `history_step()` yerel pencereyi adımlarla kaydırır; `orchestrator.LOCAL_OFFER` görevler arasında yerel araç sırasını korur; `providers.keep_alive()` 30 dk (boş RAM %8'in altındaysa 10 dk); `agents/cachediag.py` ilk turun `cache` nedenini yazar, `cached_tokens` / `fresh_tokens` izlere ve `_timing.first_turn_cache` alanına gider.
- **1.4:** `history.summary_model()` yerel sohbetin özetini `router.side_model()`'e verir (`context.local_summary` = side / local); olmazsa yerel model yazar.
- **Katman 3:** `llm/llamacpp.py` (GGUF yolları Ollama `/api/show`'dan, olmazsa manifestlerden; `llama-server -fa on -ctk/-ctv q8_0 -t <fiziksel> -tb <mantıksal> -lm none --jinja --slot-save-path`; `start_run` içinde kurulan `CURRENT_CHAT` context değişkeni; sohbet değişiminde, model değişiminde, `release()` ve uygulama kapanışında `/slots/0?action=save|restore`; `<sohbet>-<özet>.bin` dosyaları 20 GB sınırlı; silmede `forget_chat()`; `data/llamacpp.pid` + `stop_orphan()`); `providers.LlamaCppProvider` (`llamacpp` türü) ve llama-server `timings` → `cached` / prefill süreleri; `router.activate` / `context_info` / `stream_chat` bu türü tanır; `/api/llamacpp`, `/api/llamacpp/install`; sağlık = kurulu, kendiliğinden açılmaz; `SettingsView.jsx` içinde `LlamaCppRuntime` paneli, `languages/*.json` içinde `llamacpp_*` anahtarları.
- **Kurulum:** `backend/llamacpp_setup.py` (ggml-org/llama.cpp'nin en yeni `bNNNNN` sürümü, platforma uygun dosya, `--version` denetimi, `data/bin/llama.cpp` içine değiştirme), `installer.py` içinde CORE kümesinde `llamacpp` adımı, `requirements.txt` içinde not.
- **Denetimler:** `checks.ANNOUNCE` / `PROMISE` okuma / kontrol / çalıştırma fiillerini tanır ("okuyorum", "I'm reading").
- **Bulgular B3/B8/B9/B12 (canlı):** `prompting.stable()` / `clocked()` bölme açıkken makine bilgisini, kullanıcı kurallarını ve ortamı (saati hariç) sistem mesajına taşır (görev bağlamı 758 → 304 token; bellek görev bağlamında kalır); `learning.learn_think_switch()` / `think_switch_breaks_cache()` (`data/think_switch.json`, izlerde tur başına `think_off`) şablonu düşünme kapanınca istemi değiştiren modellerde düşünmeyi açık tutar; `history.save_sent_request()` 1. turun isteğini `meta.sent` içine yazar, yerel geçmiş onu aynen kullanır (`/messages` cevabından çıkarılır); orkestratörde `same_raw`: art arda 3 aynı cevap araçları kapatır, 6'ncısı görevi bitirir (`same_output_loop`, `ai_note_same_output`).
- **Testler:** `tests/test_kv_cache_plan.py`, `tests/test_llamacpp_layer3.py`; 1149 geçti.

## v1.1.0 (2026-12-10): güvenilirlik düzeltmeleri, plan 2026-12-09
- **Plan 2026-12-09 (docs/NIHAI_DUZELTME_PLANI_2026-12-09.md):** yanlış bir açık kayıt artık `budget` durumuna düşürmüyor (`meta.warn`, `settle_ok`); onay / dolgu kelimeleri `agents/intents.json` içinde; uzun beceriler bölüm bölüm yükleniyor (`part=`); ilk hatada web araması notu yok; bulutta ilk token beklemesi son 30 beklemenin p95 değerinden (en az 60 sn).
- **Düzeltmeler, 1. bölüm:** yerel biçim sızıntısı ve `missing_divider_pair` onarımları, bölünmüş SEARCH/REPLACE birleştirme, `breaks_syntax` Python / JSON dosyasını bozan düzenlemeyi reddediyor, `history.shrink_old_steps`, tırnaklı öznitelik ayrıştırma, NVIDIA için yerel araçlar (`router.native_tools`), her çağıranın kullandığı aile profilleri (`llm/families.py`), `OpenAICompatProvider` Responses API geçişi (`RESPONSES_API`, `_wants_responses`), `/models/{id}` adresinden `MODEL_CAPS`, `mcp_client.native_specs` (en çok 24), EVREN yönlendirilen model başlığı, `thinking: false`, 429 türleri.
- **Düzeltmeler, 2. bölüm:** `checks.INLINE_CODE` (ters tırnaktaki komutlar eksik dosya sayılmıyor), `workspace.summarize_tree` her klasörün dosyalarını önce listeliyor, `read_file` aynı addaki tek dosyayı çözüyor, olmayan dosyayı `delete_file` ile silmek hata değil, `shell_tools.ps_script` (`DEV_NULL`, `python -c` için `_py_inline` here-string, mantıksal satır başına zincirleme), test verisi için WORK_RULES satırı.
- **Hakkında sayfası:** `content/pages.js` içinde `roadmap` yok; `InfoPages.jsx` avantajları tam genişlikte gösteriyor.
- **Testler:** `tests/test_plan_20261209.py`, `tests/test_findings_20261210.py`, `tests/test_findings_run3_20261210.py`, `tests/test_catalog_consistency.py`.

## v1.0.1 (2026-12-09): v1.0.0 test edildi ve düzeltildi
- `requirements.txt` dosyasına `pymupdf>=1.24` eklendi (doc_check PDF'leri onunla okur; yeni kurulum her PDF'i FILE_UNREADABLE diye reddediyordu).
- `tooling._auto_todo`: make_doc PASS, o belgeyi okumayı / doğrulamayı / denetlemeyi isteyen `other` maddesini de kapatır (Y6 bu maddeleri "other" yapmıştı, açık kalıyorlardı).
- Colibri: hazır girdi adı "Colibri"; `colibri.status()` bağlantı zaman aşımı 0,8 sn; panel boş sayı alanlarını Otomatik gösterir.
- Testler v1.0.0 kurallarına göre güncellendi; `test_media_check` ffprobe yoksa UNVERIFIED bekler.
- Denetlenen: 1018 test geçti, uygulamada sahte `coli` ile Colibri kaydet / başlat / hazır / modeller / durdur, CI yeşil.

## v1.0.0 (2026-12-09): ilk kararlı sürüm, plan 2026-12-08b
- **Pencereler (M1/M2):** `ui.jsx` `Modal` gövdesi uzun sözcükleri kırar, `max-h-[90vh]`, alt bilgi satır kırar; `Feedback.jsx` onay penceresi `max-h-[80vh]`, kayan gövde, `items` listesi (UndoCard dosyalarını verir); `index.css` her `[role=dialog]` / `[role=alertdialog]` içinde metni kırar.
- **Yapılacaklar (T1-T4):** `agents/tooling.py` `TODO_STATES = pending / in_progress / completed`, doğrulandı / doğrulanmadı / eskidi olmadan `todo_states()` (yalnız kendi kontrolü başarısız olan madde yeniden açılır); `deliverables_ready()` + `settle_open_todos()` iş diskteyken unutulan işaretleri kapatır; `superseded_failure()`, `rebuilt_sources()`, `side_document()`, `explained_in_answer()` durum bloğunu gerçek eksiklerle sınırlar; aramalar, doğrulanmış belgeler ve yazılan betikler maddelerini aynı adımda kapatır. `progress.state_block` ve `workmem` artık durum ya da STALE satırı yazmaz; `TodoList.jsx` rozetsiz.
- **Belgeler (Y1/Y2):** `docs_gen.py` `.callout`'u gölgeli Word paragrafı olarak yazar (`DOCX_VISUAL_SELECTOR` yalnız KPI kartlarını, çubukları ve SVG'yi resme çevirir), `repair_html()` dengesiz parçaları kapatır, `rasterized_text()` `doc_check`'e hangi metnin resme döndüğünü söyler; `CONTENT_LOST` onarılamaz dönüştürücü hatasıdır; `original_headings()` kaynağın büyük harflerini korur; `doc_tools.make_doc` aynı içerik reddini bıraktı (3 özdeş bulgudan sonra REPAIR_LIMIT) ve yalnız dönüştürücü bulguları kalınca CONVERTER ERROR der.
- **Tekrar cezası (Y3):** düşünce döngüsü ya da bozuk yanıtla kurulan `Run.penalty_next`, tek tur kullanılır; dosya döngüleri artık ceza eklemez.
- **Yanlış alarmlar (Y4-Y8):** `EVIDENCE_TOOLS` bilgi araçlarını içerir; `registry._not_a_figure()` / `_derived()`; `shell_tools.command_line()` `SERVER_CMD`'den önce heredoc'ları ve uzun tırnaklı kodu çıkarır; `ToolContext.doc_sources` ve `delivery_files()` belgeleri uygulama denetimlerinin dışında tutar; doğrula sözcükleri olmadan `VERIFY_ASK` / `TEST_ASK`, `TODO_TEST_WORDS`; `doc_tools.placeholder_verdict()`; `web_tools.clean_query()` JSON argümanlarını okur.
- **Ayrıştırıcı ve düzenlemeler (Y9-Y11):** `stream_parser.parse_tool` her araçta sondaki batch etiketlerini temizler; `file_tools.missing_divider_pair()`; `DOC_SCRIPT` / `FONT_ERROR` ile `tooling.hand_doc_script()`.
- **Uygulama notları (Y12):** orkestratörde `nudges_sent` / `nudge_ok()`: görev başına en çok 2 not, öneriler yalnız ilk not olarak; kısaltılmış açık madde notu; `recurring_error` aynı dosyada aynı hata iki kez gelince tek ve net yönerge verir.
- **Yerel hız (H1-H5):** görev boyunca sabit sistem istemi (`tree_v`), `prompting._task_clock()`, ilk sunuluş sırasında araç şemaları; her sağlayıcının kullanım olayında `cached`, tur başına ve `_timing` içinde `cached_tokens` / `fresh_tokens`; `local_runtime.RECOMMENDED`, `apply_profile()`, `models_dir()`, `disk_kind()`, `model_blob()`, `prefetch()`; `/api/local/{pid}/profile` ve `/prefetch`; `OLLAMA_KEEP_ALIVE`; `local_profile` ayarı (bekletme, `router.context_info` içinde model başına sabit pencere); `colibri` sağlayıcı girdisi (deneysel, kapalı, `colibri: true`, port 8000); `llm/colibri.py` `coli serve` sunucusunu başlatır / durdurur (`colibri` ayarı, `data/colibri.log` günlüğü, uygulamayla birlikte PID ile kapanır), `/health` ve `/v1/models` okur; `/api/colibri` (GET / PUT), `/api/colibri/start`, `/api/colibri/stop`; RAM koruması ve LM Studio boşaltma / küçültme ona dokunmaz.
- **Bu turda yapılmayan:** hiçbir test çalıştırılmadı (kullanıcı yalnız onarım istedi); bazı mevcut testler kaldırılan davranışı (yapılacaklar durumları, aynı içerik reddi) hâlâ bekliyor.

## v0.26.0 (2026-12-05): İş akışı stüdyosu, topluluk dosyaları
- **`backend/app/workflows/` (yeni paket):** `store.py` (`data/workflows.json`, çalıştırmalar `data/workflow_runs/<wid>/` içinde, son 40'ı tutulur, dosyalar `chat/workflows/<wid>/` içinde; `normalize()` düğümleri, kimlikleri, 0-5 yeniden denemeyi, 5-7200 sn süre sınırını, kenarları ve `cond` true/false'u temizler), `nodes.py` (`catalogue()` yerleşikler + `AGENT_ONLY` dışındaki her registry aracı şemasıyla; `check()`; `order()` Kahn topolojik sıralama; `render()` `{{id.output|files|file|ok|json.a.0}}`, `{{trigger.X}}`, `{{now}}`, `{{workflow.name}}`, JSON metinlerde kaçışlı; `compare()`), `schedule.py` (adlar / aralıklar / adımlarla 5 alanlı `parse_cron`, günlük / aralık / cron `next_due`, `catch_up`'lı `plan()`, `lifespan`'de başlayan 20 sn'lik `watch()`, `SetThreadExecutionState` ile Windows'u uyanık tutma), `engine.py` (`start` / `stop` / `running`; canlı gelen kenarı olan düğümler sırayla çalışır, yoksa atlanır; artan beklemeli yeniden deneme; `asyncio.wait_for` süre sınırı; yapay zekâ `router.pick("writing")` / `complete` ile; araçlar `ToolContext(run_id="wf-<rid>", mode=permission_mode)` ile registry'den, politika ve onaylar geçerli; bus konusu `workflow`, olaylar `run` / `node` / `notify`), `templates.py` (günlük haber videosu, site kontrolü, haftalık rapor; TR / EN), `api.py` (`/api/workflows`: liste, node-types, templates, oluşturma, get / put / delete, run, stop, runs, file, folder, bir düzeltme turlu `draft`).
- **Arayüz:** `components/WorkflowsView.jsx` (liste, kaydırma / yakınlaştırma / port / kenarlı tuval, telefonda `StepList`, palet, türe göre `NodeForm`, şemadan araç formları, değer çipleri, çalıştırma geçmişi, şablon ve taslak pencereleri, onay bandı); `IconRail` / `App.jsx` `workflows` görünümü; store'da bus konusu `workflow` ve `wf-` onaylarından `wfLive`, `wfApprovals`, `wfTick`; `languages/en.json` ve `tr.json` içinde 126 `wf_*` anahtarı; rehberde `flows` kategorisi (`flow` simgesi → `Workflow`); Hakkında öne çıkanlar ve yol haritası.
- **Topluluk:** `CONTRIBUTING`, `CODE_OF_CONDUCT`, `SECURITY`, `ACCESSIBILITY` (`.md` İngilizce, `.tr.md` Türkçe), `.github/ISSUE_TEMPLATE/` (bug_report.yml, feature_request.yml, config.yml) ve `.github/pull_request_template.md`; README'de Topluluk bölümü.
- **Testler:** `tests/test_workflows.py` (grafik sırası ve denetimler, normalize, katalog, render ve compare, sahte modelle motor: sıra, dallar, yeniden deneme, durdurma, süre sınırı, klasör sınırı; cron / günlük / aralık / kaçanı yapma; iki dilde şablonlar; API CRUD, çalıştırma, geçmiş, taslak düzeltme).

## v0.25.2 (2026-12-05): MCP Dene araç seçici, Hakkında yol haritası
- **`components/Select.jsx`:** seçenekler `{ value, label }` biçimindedir; `SettingsView.McpTry` ve `McpArgs` (enum alanları) `{ id, label }` veriyordu, seçim değeri `undefined` yapıyordu (her satır işaretli, şema bulunamıyor, "argüman almıyor"). İkisi de artık `value` verir (araç seçici her aracın açıklamasını `hint` olarak gösterir); `Select` yalnızca `id` taşıyan seçeneği kendisi `value`'ya çevirir.
- **`content/pages.js`:** yol haritasındaki dört madde (video stüdyosu, resim üretimi, stok medya, WSL2 sunucusu) Uzaktan kontrol ile birlikte `features` listesine taşındı; yol haritası v0.26 otomasyon stüdyosu planını gösterir.

## v0.25.1 (2026-12-04): birinci taraf sağlayıcılara yerel araçlar, WSL canlı tutma, güvenli düzenleme, bellek notları
- **`llm/router.py`:** `_STREAMS_ARGS` artık `anthropic`, `openai`, `gemini`, `xai`, `deepseek`, `mistral` içerir; `native_tools()` bunlara yerel işlev çağrısı verir (yalnızca EVREN'deydi; diğerleri metin etiketi protokolünü alıyordu). Bu sağlayıcıların kayıtlı `_NO_NATIVE_TOOLS` girdileri yüklemede silinir.
- **`llm/families.py`:** `FRONTIER` ve `frontier(model)`; orkestratörün "bilgiden yanıtla" yumuşak kapısı öncü modelleri atlar.
- **`llm/providers.py`:** `claude_safe()` düşünme dili hatırlatmalarını (tüm `languages/*.json` `ai_think_reply`) siler, "X dilinde düşün" kurallarını Anthropic sistem istemi ve kullanıcı metinleri için yalnızca yanıta dönük hale getirir.
- **`agents/orchestrator.py`:** bulut modelden gelen `refused` kodlu `ProviderError` görevi devir notuyla ilk modele (ya da `_busy_alternative`) geçirir, en çok 3 geçiş. `continuity.HANDOVER` "başka bir model" demeden yazıldı.
- **`tools/wsl.py`:** `keep_alive(distro)` (stdin açık gizli `wsl.exe ... sh -c "exec cat >/dev/null"`), `release()`, `site_ports()`, `wake_for(url)`; `ensure()` ve `status()` canlı tutmayı başlatır, `services(stop)` bırakır. `browser.goto` ve `web_screenshot` `ERR_CONNECTION_REFUSED`'da `wake_for` çağırıp bir kez yeniden dener. `_ident` tırnakları atar, boş adı açıklar; lint hata bildirince `test()` ok değildir. `wsl_tools` `/mnt/` yollarını çözer, veritabanı adını JSON gövdesinden okur.
- **`policy.resolve_in`:** Windows'ta `/mnt/<sürücü>/...` -> `<SÜRÜCÜ>:/...`.
- **`tools/editing.py`:** `line_blocks()` (satır tabanlı SEARCH / REPLACE okuyucu, yeni SEARCH açık bloğu kapatır) `parse_blocks`'ta önce kullanılır; `_near_unique` eşit `_defs()` ve aynı ilk / son satırları da ister (`_same_line`). `file_tools._edit_file` bir adı beklenenden fazla tanımlayan sonucu reddeder.
- **`agents/tooling.py`:** `JSON_BODY_TOOLS` + `_json_body_args()` JSON nesnesi gövdeyi argümanlara taşır; Uygulama fabrikası görevinde yeniden yazılan yapılacaklar listesi sekiz aşamaya eşlenir (baştaki bitmiş öğeler o kadar aşamayı işaretler).
- **`shell_tools.run`:** Windows'ta WSL kuruluyken `php` / `mysql` / `composer` "bulunamadı" hatasına `wsl_env action=run|sql|db` notu eklenir.
- **`backend/app/memory.py` (yeni):** `data/memory/<slug>.md` içinde ön bilgili notlar (`name`, `description`, `type` user|feedback|project|reference, `scope` global|project:<id>, `created`, `updated`); `all_notes`, `notes_for`, `get`, `save` (aynı ad + kapsam günceller), `delete`, `prompt_block` (6000 karakter bütçe). `remember` aracı not kaydeder (ana argüman `note`; `name`, `description`, `type`, `scope`; gizli anahtarlar reddedilir; `rule` hâlâ kabul edilir). `prompting` bloğu ve projesiz sohbetlerde klasörün `AIIQ.md` dosyasını ekler (`workspace.read_folder_rules` / `write_folder_rules`).
- **API:** `GET/POST /api/memory`, `PUT/DELETE /api/memory/{id}`, `PUT /api/environment/folder_rules`; `GET /api/environment` `folder_name`, `rules {text, path, exists}`, `notes`, `git` döndürür; AIIQ.md taslağı projesiz de çalışır.
- **Arayüz:** `EnvironmentPanel.jsx` yeniden yazıldı (Çalışma alanı / Klasör / Talimatlar / Bellek / Uzaktan kontrol satırları, Bağlam / Çıktılar bölümleri; `EditEnvDialog`, `FolderMenu`, `InstructionsDialog`, `NoteEditor`'lı `MemoryDialog`; telefonda güvenli alanlı tam yükseklik pencereler).
- **Klasörler ve projeler:** `environment.extra_folders` / `set_extra_folders` / `folder_info` (`data/env_folders.json`, `owner_key` başına, en çok 10); `PUT /api/environment/folders`; `GET /api/environment` `folders` döndürür; `POST /api/environment/open` `path` alır (eklenen klasör); `registry._path` eklenen klasörlerin içindeki yollara izin verir; `prompting` onları listeler. `POST /api/fs/pick_folder` (yalnızca yerel) sistemin klasör penceresini açar (alt süreçte tkinter `askdirectory`); sayfa gerekirse `FolderBrowser`'a döner. `ProjectIn.goal` ilk `AIIQ.md`'yi yazar, `ProjectIn.folders` klasör ekler; `store.createProject(name, path, {goal, folders, files})` dosyaları projeye yükler. `ProjectDialog.jsx` yeniden yazıldı (Ad, hedef, Bağlam + menüsü, bırakma alanı), `lib/folders.js` (`pickFolder`, `baseName`).
- **Bellek olayları:** `memory.log_event(project_id, line, lang)` bir "Proje geçmişi" notu tutar (son 25 kayıt); orkestratör dosya değiştiren her bitmiş görevden sonra çağırır; istem modelden önemli olayları kendisi kaydetmesini ister.
- **Sunucular:** `wsl.watch()` (`lifespan` içinde başlar) site portlarını 30 sn'de bir `wsl.answers()` ile yoklar; biri kapalıysa ya da canlı tutma istemcisi yoksa `ensure()` çağırır; `services(False)` `stopped` kaydeder (izleyici dokunmaz), `ensure()` siler. `GET /api/servers` (çıktısından / `_port_of` ile portu bulunan arka plan süreçleri, `up` bilgili WSL siteleri), `POST /api/servers/wake` (uygulama içi tarayıcı, `localhost` sayfasından önce), `POST /api/servers/sites/{name}/stop` (`site_down`, ad denetlenir). `ProcInfo.public()` ve `started` olayı `background` taşır. `EnvironmentPanel` içinde `ServersSection` (`useServers`) ve `TasksSection`. `server_ttl_minutes` varsayılanı 0 (sunucular açık kalır).
- **Fabrika ve WSL korumaları:** fabrika görevi yapılacaklar listesini hiç kapatmaz, açık aşamalarla gelen özet işe geri gönderilir ve sonda kendiliğinden işaretlenmez; `_unwrap_args` yerel `body` argümanını gövdeye taşır; `wsl.sql` eksik veritabanını oluşturup yeniden dener; `shell_tools.LINUX_SERVER_CMD` WSL kuruluyken Git Bash'te Linux sunucu komutlarını reddeder; `browser_tools._wsl_site_errors` hatalı / boş WSL sayfasına sitenin hata günlüğünü ekler; `policy.resolve_in` `/C:/...`, `/c/...` ve `/tmp/...` yollarını eşler.
- **Testler:** `tests/test_round_1204.py`, `tests/test_environment.py` (notlar, bellek API'si, klasör talimatları).
- **Çalışma belleği (`agents/workmem.py`, yeni):** `view(run, root, session_id, lean)` her turun bloğunu diskten kurar (sohbet defterindeki dosyalar + bu görevin yazdıkları): dosya başına satır sayısı, semboller (`symbols.file_symbols`), kullandığı yerel dosyalar (PHP include / require / `Location:`, HTML src / href / action, JS import), tablolar (`CREATE TABLE` / `FROM|INTO|UPDATE|JOIN`), çeviri anahtarları (lang/locale klasörleri ile `__()` / `t()` / `$lang[...]` / `data-i18n` karşılaştırması), eksik dosya / tablo / anahtarlar ve `docs/ARCHITECTURE.md` başı; (mtime, boyut) ile önbellekli. `attach()` yalnızca giden isteğin son kullanıcı / araç mesajına ekler (saklanmaz). `note_events()` görev sürerken site / veritabanı / sunucu / plan / biten adım satırlarını belleğe yazar.
- **Bellek kapsamları:** `scope` `chat:<id>` olabilir; `notes_for(project_id, session_id)`, `prompt_block(..., session_id)`, `log_event(project_id | None, line, lang, session_id=)` (projesiz sohbette "Sohbet geçmişi", aynı satır tekrarlanmaz); `save` / `delete` `memory` olayı yayınlar (store `memoryTick` paneli yeniler). `remember` proje / kaynak bilgilerinde varsayılan olarak sohbete (ya da projesine), kullanıcı / geri bildirimde genele kaydeder. `MemoryDialog` notları kapsama göre gruplar; `NoteEditor` varsayılanı bu sohbet / proje.
- **Sunucular, canlı panel:** `wsl.site_stop` / `site_start` siteyi duraklatır ve sürdürür (`stopped`, `a2dissite`; kayıt, port, dosyalar, veritabanı kalır), `POST /api/servers/sites/{name}/{stop|start}`; `wsl._changed` `servers` olayı yayınlar (store `serversTick`); açık sohbetin dosya adımları `context.outputs`'a canlı eklenir, bağlam uç noktası çalışan görevin adımlarını da verir. `wsl._apache_ports()` + `answers()` yeni siteyi başka yapılandırmaların ya da programların portlarından uzak tutar.
- **Çerçeve vekili (`frame_proxy.py`, yeni):** port başına yerel vekil; `X-Frame-Options` / CSP `frame-ancestors` başlıklarını atar, `Location`'ı yeniden yazar; `POST /api/servers/wake` `frame_url` döndürür, `BrowserDialog` onu yükler.
- **JavaScript denetimi (`tools/jscheck.py`, yeni):** Node kodu `vm.Script` ile derler (modüllerde import / export async fonksiyon içinde etkisizleştirilir); `file_errors()` `.js` / `.mjs` / `.cjs` dosyaları ve HTML / PHP / şablonlardaki satır içi `<script>` blokları için (PHP echo kısımları `null` olur), düzeltme ipuçlarıyla; `syntax.syntax_errors` tree-sitter'dan önce bunu kullanır. `BrowserAgent._on_page_error` yeri belirtilmemiş "Uncaught SyntaxError"ı sayfanın scriptlerini derleyerek bulur (`_locate_syntax`; anlık görüntüler ve `browser_inspect what=console` bekler).
- **Ayrıştırıcı ve araçlar:** `stream_parser` `<|tool_call>call:NAME[...]<|tool_call|>` biçimini okur (kapanış `<tool_call|>`, `<|/tool_call|>` ya da sonraki açılış) ve `loose_args()` kullanır; `file_tools.line_range()` `count` / `offset` / `limit` / `start_line` / `end_line` eşler; `registry.file_outline()`; `write_file`'ın kısaltma notu reddi dosyanın içeriğini verir, `registry.PLACEHOLDER_BODY` uydurma tek satırlık yer tutucu gövdeleri reddeder; `edit_file`'ın "No edit found" mesajı eksik işareti söyler; `browser_inspect what=js` `script` / `expression` / ... alır; `wsl_env` komut sonundaki kapanış etiketlerini atar.
- **Canlı test düzeltmeleri:** `StreamSplitter.feed` kendini kapatan `<tool .../>` çağrısını bir sonraki çağrı başlar başlamaz verir (`split_unclosed`); `wsl_env action=sql` `file` / `source` / `sql_file` / yalın bir `.sql` adı / `SOURCE` satırını içe aktarma yolu olarak okur, tahmin edilen yol hangi görev dosyasıyla bitiyorsa onu kullanır; `shell_tools` olmayan `cwd`'yi reddeder ve `MSYS2_ARG_CONV_EXCL=/mnt/` ayarlar; `tooling._run_tool` `run.todo_log` tutar, `trace.record(todo_log=)` bunları `{"type": "todo"}` satırları olarak yazar; `_lift_args` `<arg_key>` / `<arg_value>` çiftlerini okur; `wsl_env` `<sql>` / `<command>` ... sarmalayıcısını açar; `shell_tools.wsl_distro()` `run` / `start` içindeki yalın `wsl` satırlarına `-d <dağıtım>` ekler; `registry.PLACEHOLDER_BODY` köşeli parantezli düzyazı ister, düzenlemeler için `app_placeholder(whole=False)` (yalnızca APP_MARKS), ret eşleşen satırı gösterir; var olan dosyaya yalnızca not yazan `write_file` hiçbir şey yapmaz; `start` tek satırlık komutun sonundaki `&` ve başındaki `nohup` kısmını atar.
- **Testler:** `tests/test_workmem.py`, `tests/test_round_1205.py`.

## v0.25.0 (2026-12-04): uzaktan kontrol, kurulum profilleri, Uygulama fabrikası
- **`backend/app/remote.py`:** aynı süreçte `0.0.0.0:<port>` (varsayılan 8301) üzerinde ikinci bir `uvicorn.Server`; onu saran `RemoteApp` `scope["aiiq_remote"]` işaretler, eşleşmemiş `/api` çağrılarını (401 `remote_unpaired`) ve websocket'leri (4401) reddeder. Eşleştirme: `new_code()` (8 karakter, `CODE_TTL` 600 sn, 10 yanlış deneme geçersiz kılar), `pair()` -> HttpOnly `aiiq_remote` çerezinde anahtar (SameSite=Strict, https'te Secure), `data/remote.json`'da yalnızca sha256; `check()`, `devices()`, `forget()`. `lan_ips()`, `qr_svg()`, `keep_awake()` (`SetThreadExecutionState`), Cloudflare hızlı tüneli (`tunnel_start` / `tunnel_stop`, winget ile `install_cloudflared()`).
- **`main.py`:** `GET/PUT /api/remote`, `POST /api/remote/code`, `DELETE /api/remote/devices/{id}`, `POST /api/remote/cloudflared` (hepsi `_local_only`), `POST /api/remote/pair`, `GET /api/remote/whoami`; `_origin_ok(remote=True)` origin'i isteğin host'uyla karşılaştırır; `remote.ask_mode` açıkken uzaktan sohbetler `permission_mode="ask"` alır; lifespan uzaktan sunucuyu başlatıp durdurur. `/api/health` `install_profile` bildirir.
- **`backend/app/agents/factory.py`:** `STAGES`, `todos()` (`stage` anahtarlı yapılacaklar, `ai_factory_*` ile etkin dilde), `NOTE` (görevin beceri notuna eklenen aşama çıktıları), `info()` (WSL sitesinden ya da `ledger.live_servers`'tan önizleme, phpMyAdmin, `dist/` / `release/` içindeki en yeni zip, `database/schema.sql`); `ChatIn.factory_mode`, `run.factory`, `GET /api/sessions/{sid}/factory`.
- **`installer.py`:** `PROFILES` (adımlar + araçlar), `PROFILE_ORDER`, `ask_profile()` (`AIIQ_PROFILE`), `data/install_profile.json` içinde `save_profile()` / `last_profile()`; `step_tools` profili izler. Profil modüllerin hazır seçimidir: `setup_kit/catalog.py` (gruplar, boyutlar, bağımlılıklar, hazır seçimler, `steps_for`, `AIIQ_MODULES` için `from_env`) ve `setup_kit/picker.py` (onay kutulu ağaç, tuşlar, TTY yoksa numaralı seçim), ikisi de yalnız standart kitaplık; `java` (JDK kullanıcı PATH'ine + JAVA_HOME) ve `docker` adımları; SearXNG `backend/searxng_setup.py` ile (Docker ya da WSL); mobil parçalar `mobile_setup.py --parts` ile.
- **`launcher.py`:** `open_when_ready()` `/api/health`'i yoklar, ilk yanıtta tarayıcıyı açar (180 sn sınır).
- **`process_manager.py`:** `ProcInfo.label` (yazıldığı haliyle komut) `public()` ve `started` olayında; `POST /api/processes` ile `run` / `start` doldurur.
- **Arayüz:** `RemotePane.jsx` (ayar sekmesi), `RemotePair.jsx` (eşleştirme ekranı, `?pair=` otomatik gönderim), `/api/remote/whoami` ile `App.jsx` kapısı, `lib/notify.js` + `public/sw.js`, `FactoryBoard.jsx` (fabrika görevlerinde `ChatView` `TodoList` yerine gösterir), `Composer.jsx`'te fabrika öğesi ve çipi, Hakkında sayfasında profil çipi, container query ile `ProcessPanel.jsx` (`@xl` altında çip satırı, sarılan satırlar, 16 px giriş, Büyüt).
- **Testler:** `tests/test_remote.py`, `tests/test_factory_profiles.py`, `tests/test_launcher_ready.py`, `tests/test_process_label.py`.

## v0.24.0 (2026-12-04): Ortam paneli
- **`backend/app/environment.py`:** `get_env` / `set_env` / `masked` / `wsl_exports` (`owner_key` başına değişkenler: `p:<proje>` ya da `s:<sohbet>`, `data/project_env.json` içinde; `RESERVED` adlar reddedilir; `SECRET_RX` ile gizliler asla geri gönderilmez), `memory_items` / `edit_memory` (AIIQ.md ve genel kuralların maddeleri; `data/memory_log.json` `remember` aracının her kuralı kaydettiği tarihi tutar), `auto_memory()`, `folder` / `reveal` / `open_terminal`, AIIQ.md taslağı için `overview` + `draft_messages` + `clean_draft`.
- **API:** `GET /api/environment`, `PUT /api/environment/env`, `POST /api/environment/memory`, `PUT /api/environment/auto_memory`, `PUT /api/environment/global_rules`, `POST /api/environment/open`, `POST /api/environment/draft`; `DELETE /api/projects/{id}` projenin değişkenlerini de siler.
- **Araçlar:** `run` / `start` (`shell_tools`) değişkenleri alt sürecin ortamına ekler; `wsl_env run` bunları export satırları olarak başa koyar; `remember` `agent.auto_memory` kapalıyken reddeder ve tarihi kaydeder.
- **Arayüz:** `EnvironmentPanel.jsx` (dock / drawer / sheet modunu `App.jsx` genişliğe göre seçer: 1280 px ve 768 px), `CATS` `ContextPanel.jsx`'ten dışa aktarılır; `Composer.jsx` araç çubuğu kırılımları container query'ye taşındı (`@container`, `@lg` / `@xl` / `@2xl`, `@min-[400px]`).
- **Testler:** `tests/test_environment.py`.

## v0.23.0 (2026-12-04): WSL2'de PHP / MySQL test sunucusu
- **`backend/app/tools/wsl.py`:** `status()`, `setup(meter, progress)` (WSL özelliği yönetici olarak `wsl --install --no-distribution` ile -> `NeedsRestart`; `--no-launch --web-download` ile `Ubuntu-24.04`; apt planı `apt-get install -s` ile sayılır, ilerleme Unpacking / Setting up satırlarından; `HAS_DB` ile MariaDB korunur; phpMyAdmin dbconfig kapalı olarak önceden yanıtlanır; `configure_script()`: Apache `PORT` 8088'de, mod_rewrite, şifresi `data/wsl_env.json`'da olan MySQL kullanıcısı `aiiq`), `site()` / `site_up()` (her projeye 8090+ portunda bir vhost, `public/` algılama, rsync ile `/var/www/aiiq/<name>`'e `copy`), `run()`, `db()`, `sql()`, `test()`, `logs()`, `services()`. Her betik stdin üzerinden root olarak girer (`wsl -d <distro> -u root -- bash -s`); dağıtımı `pick()` seçer (kayıtlı olan, yoksa WSL 2'deki en yeni Ubuntu), varsayılan dağıtım asla.
- **`backend/app/tools/wsl_tools.py`:** `wsl_env` aracı (status, setup, start, stop, site, unsite, run, db, sql, test, logs); setup, run ve DROP DATABASE / USER için politika onayı; kurulum ilerlemesi tek canlı adım.
- **Bağlantılar:** `registry` içe aktarma ve sıra, `agents/checks.py` içinde `GROUP_TOOLS["wsl"]` + `GROUP_WORDS["wsl"]`, `NEED_GROUPS`, `prompts.py` (4. kural ve araç grupları), `runstate.TOOL_TITLES`, `tooling.VERIFY_TOOLS`, `skills/localhost-project.md`.
- **Kurulum:** `backend/wsl_setup.py` (`--check`, PROGRESS satırları, çıkış 3 = yeniden başlatma), `installer.py` `wsl_check()` (standart kütüphane), `ask_wsl()`, `step_wsl()`; eksiğe göre adım ağırlığı 60 / 420 / 900 sn; `step_mobile` anahtarla bulunur.
- **Testler:** `tests/test_wsl_env.py` (wsl.exe taklit edilir).

## v0.22.0 (2026-12-04): tam ElevenLabs, bulut bakiyesi, tek duygu sistemi
- **`backend/app/voice/cloud.py`:** canlı model listeleri (`live_models`, `MODEL_INFO`, `EXPRESSIVE`), ElevenLabs kütüphane / ekleme / IVC klon / silme (`eleven_library`, `eleven_add`, `eleven_clone`, `eleven_delete`, `ElevenError.code`), bakiye (`balance()`, `_eleven_balance()`, `record()` / `usage()` ile `data/voice_cloud_usage.json` harcama defteri, `FREE` ücretsiz kotalar), servise göre duygu (`MOODS`, `tags_supported`, `strip_tags`, `direction`, `eleven_text`, `_AZURE_STYLE`, `_NUDGE`), `eleven_overrides()` ile uygulanan `voice_cloud.eleven` kullanıcı ses ayarları (stability, similarity, style, boost, lang, format; 400/403/422'de sade yeniden deneme), diskte saklanan liste önbelleği `data/voice_cloud_lists.json` (`_SEEDED`, arka planda `_fetch`).
- **`backend/app/voice/emotion.py`:** yerel motorlar: `local_opts` (`pack_mood` ile paket duyguları, cümle başındaki etiket o cümlenin duygusu, Chatterbox abartısı, prozodi ayarı), `support(vid)`, `table()`; `/api/voices/emotion`.
- **Duygu her yoldan geçer:** `render(..., mood)`, `tts.py`, `media_tools.text_to_speech(mood)`, `video_edit._voice`, `VoicePreviewIn` / `TTSFileIn` / `VoiceClipIn`; etiketler cümlesine yapışır, altyazıdan çıkarılır.
- **Frontend:** `CloudVoiceExtras.jsx` (`CloudBalance`, `ElevenStudio`, `EmotionGuide`, `VoiceModelSelect`, `ElevenSettings`, `BalanceLine`, `CloudEnginePanel`), `VoicesPane.jsx` sekmeleri (`aiiq_voices_tab`), `VoicePicker.onEngine`, `VoiceLibrary.jsx` içinde `MoodSelect` / `CueBar` / `EmotionBadge`, `CloneStudio.jsx` içinde ElevenLabs IVC, `VideoStudio.jsx` içinde callback ref'li `useStageSize`.
- **Testler:** `tests/test_eleven_full.py`, `tests/test_voice_emotion.py`.

## v0.21.0 (2026-11-26): yerel Türkçe ses paketleri
- **`backend/app/voice/packs.py`:** 18 paketlik kayıt (katman, ortam, boyut, gereksinim, lisans, klon, duygu), `hardware()` / `fit()`, uv ile `install()` / `remove()`, `Worker` (JSON satırları, 600 sn boşta kapanma) ve `voices(lang)`.
- **`backend/app/voice/pack_worker.py`:** paketin venv'inde çalışır, her motor için bir adaptör. Stdout'unda yalnızca JSON var.
- **`backend/voice_packs.py`:** kurulumların kullandığı komut satırı (`light|medium|gpu|all|<adlar>`, `--force`, `--remove`, `--list`).
- **Bağlantılar:** `engines.synth`, `catalog` (sesler, kurma, kaldırma, `voice_id_ok`), `render` (duygular), `/api/voices` (donanım), Sesler panelinde `VoicePacks` kartı, `installer.py` `step_tts` + `install.sh`.
- **Bellek koruması (`packs.py`):** `RAM_SEEN` (motor başına ölçülen RSS), `make_room()` (boştaki işçileri en eskiden kapatma, `MAX_LOADED=3`, `HEADROOM_GB=1.5`, yine sığmazsa açık hata), `_reaper` iş parçacığı (60 sn'de bir boşta kapatma), sonradan `_learn_gender`, `ref_text()` (F5 tarzı motorlar için faster-whisper metni `refs/<ad>.txt` olarak saklanır).
- **`backend/app/voice/clone.py`:** klon stüdyosu (analiz + puan, uğultu filtresi, tık giderme, spektral gürültü azaltma, sert s giderme, kırpma, seviye; `_studio-*` çalışma dosyaları ses olarak listelenmez). Uçlar `main.py` içinde `/api/voices/studio[...]`, arayüz `CloneStudio.jsx`. `voice/studio.py` video stüdyosunun bitirme modülü olarak kalıyor.
- **Çeviri işleri:** `i18n.plan_parts` / `translate_parts` (1.800 karakterlik parçalar, aynı anda 3), `POST /api/languages` bir iş döndürür, Diller sekmesi `GET /api/languages/jobs/{code}` ile izler.
- **Paket ses kimlikleri:** `catalog.voice_id_ok` paket seslerinde boşluk ve kesme işaretine izin veriyor; `tts.synthesize` geçerli her `<motor>:<ses>`'i kabul ediyor.
- **`backend/app/voice/cloud.py`:** `CLOUD` (elevenlabs, openai, google, gemini, azure), `voices(lang)` (anahtarlı ve açık servisler, listeler 1 saat önbellekte, hatalar `ERRORS`'ta), `synth`, `test` (anahtar denetimi, hiçbir şey okutulmaz), `status`. Ayar bölümü `voice_cloud` (`disabled`, `models`, `azure_region`). Uçlar `/api/voices/cloud`, `/cloud/models/{sid}`, `/cloud/test/{sid}`. Çok dilli seslerde `langs` var; arayüzdeki `speaks(v, lang)` onu kullanıyor. Bulut sesleri `defaultVoiceOf` ya da `render.candidates` tarafından asla kendiliğinden seçilmiyor.
- **Motor filtresi:** `VoicePicker` motor seçeneklerini seslerden kuruyor (gruplar, `pack_name` ile paketler, bulut servisleri, sayılar).
- **Testler:** `tests/test_voice_packs.py`, `tests/test_clone_studio.py`, `tests/test_cloud_voices.py`.

## v0.20.1 (2026-11-23): akış ve bellek düzeltmeleri
- **`streaming.py`:**
  - Boş akış denetimi araç çağrısı parçalarını da kapsar.
  - `AFTER_CALL_CHARS=24000`: son tam çağrıdan bu kadar sonra akış kesilir (`ai_note_after_calls` notu).
- **`continuity._file_loop_check`:** yalnızca `content`'e değil, en uzun metin argümanına bakar.
- **`orchestrator`:** metin protokolü ham çıktısı geçmişe dönmeden önce boşluk dizileri daraltılır.
- **Bellek:**
  - `prompting`: düz sohbetler çalışma klasörünün dosya ağacını alır.
  - `prompts`: yollar yalnızca listeden ya da araç sonucundan, sonra sonuçları bekle; içeriği sohbetten çıkmış dosya yeniden okunur.
  - Kopma kaydı artık "yeniden okuma" demiyor; kayıt defteri görünümü dosyaların kendisi değil, bir kayıt olduğunu söylüyor.
- **`stream_parser.nemotron_args`:** `argument key=… type=…` çağrı biçimi; çağrı kurulamazsa LEAK.
- **`web_search`:** ilk 2 kaynağı okur (`web.research(sources=2, deadline=8)`) ve kartları okundu işaretler.
- **`usage.note_rate_limit` / `effective_rpm`:** 429'dan sonra hız 10 dk düşürülür.
- **`shell_tools.git_unborn_note`:** çalıştırma sonucu henüz commit'i olmayan depoyu açıklar.
- **`trace.time_split`:** araç süresi duvar saatidir.
- **`set_version`:** kök README rozetlerini de günceller ve denetler.
- **Testler:** `test_nemotron_args`, `test_blank_stream` (+2), `test_trace_tools_wall`, `test_pace_adaptive`, `test_git_unborn_note`.

## v0.20.0 (2026-11-23): iz kayıtları, belge başlıkları
- **`agents/trace.py`:**
  - Her görevin sonunda `record`, `.session/traces/<run>.jsonl` yazar: bir run satırı, model turu başına bir satır (`run.perf`'ten) ve adım başına bir satır, zaman sırasıyla. Uzun değerler kısaltılır, ilk hata satırı tutulur.
  - Asla hata fırlatmaz; son 30 iz kaydı tutulur. `summary()` turları, araç çağrılarını ve hataları, yeniden denemeleri, model değişimlerini ve hata ayıklama turlarını sayar.
  - `GET /api/sessions/{sid}/traces/{run}` bir iz kaydını döndürür.
- **`docs_gen`:**
  - `_space_headings`: boşluksuz `###Başlık` başlık olur. Maskelenmiş Markdown üzerinde çalışır, bu yüzden koda dokunulmaz; tek başına `#etiket` ve `#1` olduğu gibi kalır.
  - `_html_md_headings`: pre/code dışında `<p>### X</p>` `<h3>` olur.
- **`browser_tools.key_text`:** tuşlar `keys` / `text` / `key` / `press` alanından ya da eleman kimliği olmayan bir `ref`'ten alınır.
- **`checks.in_named_folder` / `_in_folder`:** istekte adı geçen tek bir klasör ("X/ klasöründe", "in the X/ folder") ve yalın dosya adları `X/ad` olur. `missing_deliverables` bunları o adlı bir klasörün içinde ister; başka bir yerde yalnızca adıyla bulunan dosya sayılmaz.
- **Testler:** `test_doc_headings`, `test_trace`, `test_browser_key_args`. `test_round_1122` PDF'ini artık Pillow ile üretiyor, çünkü pymupdf bir bağımlılık değil (CI bunda düşmüştü).

## v0.19.0 (2026-11-23): güvenli paralel yazım, geri alma, uç durumlar, CI
- **`tools/safe_io.py`:**
  - Dosya başına asyncio kilidi: write_file ve edit_file bunun altında çalışır.
  - `atomic_write_text`: geçici dosya, fsync, Windows yeniden denemeli os.replace, sha ile geri okuma, uyuşmazlıkta geri yükleme.
  - `VERSIONS` ve `seen_sha`, aynı görevin başka bir ajanının tam üzerine yazmasını reddeder. read_file gördüğü sürümü not eder; yazım 3. denemede geçer.
  - ToolContext'e `agent` ve `seen_sha` eklendi; ekip üyeleri kendi kopyalarını alır.
- **`continuity.save_partial`:** `clean_tail` bozuk son karakteri atar; ekleme atomiktir; yabancı bayt içeren dosyalara yerinde eklenir.
- **`tools/undo.py`:**
  - Görevin her dosyadaki ilk değişikliğinden önceki hâl `.session/undo/<run>/` içinde saklanır; son 5 görev, 5 MB'a kadar dosyalar.
  - `restore` yalnızca sha'sı hâlâ görevinki olan dosyalara dokunur. Yeni uç: `POST /api/sessions/{sid}/undo/{run}`.
  - Mesaj meta'sına `undo` eklenir, düğmeyi `UndoCard.jsx` gösterir. İptal, görevin sunucularını hemen kapatır.
- **`tooling.recurring_error`:** aynı `ledger.error_sig` 3., 6.… kez gelince denenenleri ve kök neden rehberini ekler; önceki görevlerin hataları `run.prior_errs`'ten gelir. Hiçbir şey engellenmez.
- **Defter:** `data()` / `path_data()` güvenilmeyen alanları tırnaklar (satır sonu, başlık, kod çiti, şablon ya da araç etiketi kalmaz).
- **Testler:**
  - Yeni: `test_safe_io`, `test_undo`, `test_recurring_error`, `test_stream_fixtures` (+ `fixtures/streams.json`), ayrıca defter enjeksiyon testi.
  - CI: `.github/workflows/ci.yml` (windows, Python 3.12, Node 22) ve `set_version.py --check [etiket]`.
- **WORKFLOW TR/EN:** bölüm 4, uç durumlar (4 şema).

## v0.18.8 (2026-11-23): sohbet defteri
pytest 322.
- **`backend/app/agents/ledger.py`:** görev sonunda orkestratör adımları `.session/ledger.json` dosyasına kaydeder:
  - sistem araçlarının ortam bilgileri (tarih hariç)
  - boyutlu dosyalar (silinenler düşer; en yeni sonda; en çok 80)
  - komutlar (40), hatalar (12), araç sayıları, görev kaydı (20), açık maddeler
- **İstem özeti:** `prompting.py`, eski PROJECT_STATE.md başı yerine `ledger.view()` koyar. Eski sohbetler için eski dosya hâlâ okunur.
  - Boyut: yalın istemde 900, tam istemde 1800 karakter.
  - Çalışan sunucular süreç yöneticisinden canlı okunur.
- **`recall` aracı:** memory grubunda, salt okunur. `part` ve `query` alır. GROUP_WORDS["memory"] önceki işe dair soruları da yakalar.

## v0.18.7 (2026-11-23): Mermaid şemaları, akış şeması yeteneği, bölünmüş sistem araçları, kayıt düzeltmeleri
pytest 318. Sohbet şeması tarayıcıda denetlendi (satır içi, genişletme, kod düzenleme, koyu tema, konsol hatası yok).
- **Şemalar:** `frontend/src/components/Diagram.jsx` (satır içi şema, üzerine gelince menü, yakınlaştırma / kaydırma /
  sığdırmalı tam ekran görüntüleyici, canlı önizlemeli Monaco düzenleme, PNG / SVG dışa aktarma);
  `lib/mermaidText.js` yapıştırılan Mermaid'i tanır; `lib/diagramTheme.js` tek tema kaynağıdır, arka uç da kullanır.
- **`render_diagram`** (`backend/app/tools/diagram.py`): başsız Chromium + uygulamanın Mermaid'i ve teması, PNG ya da
  SVG, dosya yazma onayından geçer. `generate_image` şema isteklerini reddeder.
- **Akış şeması yeteneği** (`skills/flowchart.md`): tür seçimi, şekiller, tırnaklar, alt gruplar, anlamlı renkler, denetim.
- **WORKFLOW.md / WORKFLOW.tr.md** şemalarla; `screenshots/workflow-*.png` README'lerde.
- **Sistem araçları:** `system_info` (özet / now / all), `hardware_info`, `software_info`, `mobile_info`; önce tarih;
  önbellekli (donanım 30 dk, yazılım 10 dk), açılışta ısıtılır; sürücü harfi -> fiziksel disk türü.
- **Kayıt düzeltmeleri:** yalnızca todo içeren son tur görevi bitirir (üçlü cevap yok); todo birleştirme yalnızca biten
  eski maddeleri tutar; yapıya duyarlı saçmalama kesimi ("Ak" kesilmesi); `<|close|>message` şablon belirteçleri
  gizlenir; benzer arama freni; kendi adıyla MCP araçları; `file_path` / `filename` takma adları; yapışık arama
  sonuçları ayrılır; kimlik depoyu ve sürümü bilir.

## v0.18.6 (2026-11-22): Google / GitHub entegrasyonu, başka araçların komutlarıyla beceri
Gerçek modelle test edildi (NVIDIA Nemotron, geçici AIIQ_DATA kopyası). pytest 284.
- **Google:** yerleşik `google` aracı (bağlı hesapla Google REST API'leri: Gmail ve taslaklar, Drive, Sheets, Docs,
  Takvim, Kişiler); google-* MCP sunucuları cevap verdiğinde kullanılır, Developer Preview reddinde bu araca
  geçilir; "API'leri etkinleştir" uyarısı gerçek denetimden gelir.
- **GitHub MCP:** issue / PR / commit / depo kelimeleri bağlı github sunucusuna yönlendirir; yanlış sahip -> get_me
  ipucu; olmayan araç adına "Bunu mu demek istediniz"; yanlış alana yazılan seçenek değeri doğru alana taşınır.
- **Zayıf model korumaları:** `<arguments>{...}</arguments>` / `<argument name="body">` sarmalayıcıları her araçta
  açılır; tırnaksız `argv=[...]` / `arguments={...}` okunur; mcp gövdesindeki iç içe araç etiketi bildirilir; 24 bin
  karakteri aşan google / mcp çağrısı üretim döngüsü olarak kesilir; hesap aracı çağrılmadan verilen hesap cevabı bir
  kez uyarılır; yapılacaklar listesi boşa dönme döngüsü kapatıldı.
- **Komutlarla beceri** (`catalog.skill_source`): `npx skills add sahip/depo`, sahip/depo, GitHub adresi,
  `hf skills add [ad]` (Hugging Face pazaryeri), `gradio skills add [kullanici/space]` (gradio becerisi ya da bir
  Space'in API'sinden üretilen beceri) MCP sunucusu olarak hata vermek yerine Beceriler sayfasında ya da MCP formunda
  seçim penceresini (RepoSkillsModal) açar. `source:` alanı sayesinde tekrar içe aktarma günceller; yerleşikler
  ezilmez; becerinin yanındaki dosyalar fetch_url bağlantısı olur; tek seferde en fazla 60 (her biri istemde ~40
  token). YAML blok açıklamalar (`description: >-`) okunur.
- **Donanım raporu -> Drive görevi (tüm modeller için düzeltildi):** `google file=` yerel dosyayı gerçekten yükler
  (5 MB'a kadar multipart, üstünde 8 MB'lık parçalarla resumable; düz Drive adresi yükleme adresine çevrilir;
  /files/<id> = PATCH; Drive'ın bildirdiği boyut denetlenir). `save=` yalnızca indirme içindir, JSON cevap asla .pdf'in
  üstüne yazılmaz (önceki görev sağlam PDF'i 128 baytlık JSON ile ezmişti). fetch_url save= bir web sayfasını .pdf /
  .zip / resim adıyla kaydetmez. Beceri `tools:` listeleri temel araçları (run, list_dir, read/write/edit_file,
  system_info...) artık engellemez. Ayrıştırıcı: kapanmamış açılış etiketi ilk `<`'de biter; `<parameter name=…>` /
  `<parameter=…>` / `<path>` / `<arguments>` blokları argüman olur (adım etiketine "…Raporu</h1>" sızıyordu). Sonuna
  eklenen işaretlemede eklem yerindeki yetim kapanış parçası atılır, açık tablo / liste kapatılır. Yolu verilmeyen
  make_doc dosya adını başlıktan çıkarır. use_skill adı her argümandan alır. Canlı: NVIDIA Nemotron 4 tur / 24 sn'de
  yaptı, geçerli 3 sayfalık PDF boyutu eşleşerek yüklendi; evren:auto da yaptı (446 sn, sağlayıcı bir kez durdu,
  kaydedilen kısımdan devam edilerek kurtarıldı). pytest 291.
- **Geçmiş işle ilgili sorularda yanıt artık silinmiyor:** "…test ettin?" / "çalıştırdın mı" / "did you run it"
  çalıştırma isteği sayılıyordu; önceki komutları kod bloklarında anlatan bitmiş yanıt "bir komut yazılmış ama
  çalıştırılmamıştı" notuyla siliniyordu. `checks.asks_for` geçmiş / bitmiş zaman kiplerini (Türkçe "test et-"
  çekimleri dahil) yanıtı yeniden yazdıran tüm korumalarda yok sayar (yazdırılmış kod, çalıştırılmamış komut,
  değişiklik iddiası, eksik teslim, yazılmamış kod); "sadece yazdırdı" koruması yapıştırılmış çıktı değil gerçek kod
  (kaynak bloğu ya da komut satırı) ister. pytest 294.
- **Durum sorgusu nihai yanıtı artık durdurmuyor:** döngü koruması aynı sonucun 3. tekrarını, model yön değiştirsin
  diye hataya çeviriyor; exit 0 dönen bir sorgu (`ruflo task status`, 6 kez) böylece "son komut başarısız" sayıldı,
  bitmiş yanıt silindi ("…model bitti diyordu; önce düzeltmesi isteniyor") ve hata ayıklama rolü başladı. Bu
  sonuçlar artık `repeat_ok` taşır: model için yine döngü notu, ama asla çözülmemiş hata ya da hata ayıklama turu
  değil. Bir adımın başarısız olduğunu / bitmediğini kendisi söyleyen yanıt (`admits_failure`) çözülmemiş hata,
  teslim edilmeyen dosya (bir denemeden sonra) ve açık yapılacaklar (bir hatırlatmadan sonra) korumalarında korunur.
- **Arka planda süreç bırakan komutlar hemen döner:** `ruflo daemon start` (miras aldığı boruları açık tutan
  daemon) bittikten sonra her seferinde tam 10 sn bekliyordu; borular artık yalnızca çıktı gelirken okunuyor (1,2 sn
  sessizlikte biter). pytest 297.
- **Bir aracı kaldırmak artık bir dizi "hata" değil:**
  - Son komut `Remove-Item … -ErrorAction SilentlyContinue` ya da `2>$null` ise çıkış kodu 0 olur. PowerShell bu
    durumda da `$?` değerini false yapıyordu.
  - Hiçbir şey bulamayan sorgular (`Get-Command x`, `where`, `npm ls -g x`, `pip show`, `Test-Path`, `grep` …)
    hata değil, sonuç sayılır.
  - İki durum sorgusu arasında durumu değiştiren başka bir çağrı varsa döngü sayacı sıfırlanır.
  - Komut olarak yazılan uygulama aracı (`run list_dir`) aracı çalıştırır.
  - Hata rehberine iki kayıt eklendi: boşluklu yolun iki argümana bölünmesi ve `@latest` kaynaklı npm EUSAGE.
  - Çalışma klasörü dışındaki bir dosyayı açmak konsolda yakalanmamış 403 yerine bildirim gösterir.
- **8300 geçmiş taramasından:**
  - Ham satır sonu içeren ya da nesneden sonra cümle gelen MCP argümanları (uzun Linear / Notion metinleri)
    okunur.
  - PowerShell'de `head` / `tail` çalışır.
  - Tarayıcıda en üstte `return` olan ya da IIFE biçimindeki JS kodu çalışır.
  - İki akış parçasına bölünen satıcı çağrı sarmalayıcısı (`</minimax:` + `tool_call>`, NVIDIA'da nemotron) not
    olarak görünüyordu. Artık etiket biçimindeki her kısa kuyruk tamamlanana kadar tutulur ve `<x:tool_call>`
    sarmalayıcıları atılır.
  - pytest 305.

## Proje Durumu: v0.18.5
Dev dosyalar ve sonrası (2026-11-21), model bazında değil tüm sağlayıcılar için. Canlı: NVIDIA Nemotron 3 Ultra
152.690 karakterlik oyunu tek çağrıda yazdı (660 sn, kopmasız, tek doctype), tarayıcıda test etti, tek hatayı
edit_file ile düzeltti. pytest 199.
- **Diske canlı yazım:** akan write_file 2 sn'de bir gerçek dosyaya yazılır (tam satırlar); kopmada yazılan kısım
  kalır, model oradan devam eder (append), baştan yazılan içerik sona eklenmez (tek belge, asla iki doctype). Kurtarma
  işsiz işaretlenen todo maddelerini geri alır.
- **İstek süre sınırı:** bazı sağlayıcılar istek başından ~300 sn sonra bağlantıyı kapatmadan veri göndermeyi
  bırakıyor. NVIDIA Nemotron 3 Ultra'da uygulama mantığı olmadan ölçüldü: max_tokens=32000 ile veri 302 ve 308 sn'de
  durdu (2/2); onsuz düz akış 360 sn'yi geçti, yerel araçlı akış 697 sn'de normal bitti, uygulamanın kendi görevi 660
  sn aktı (0/3). Uygulama max_tokens'ı yalnızca yerel modellere gönderiyor; kullanıcının önceki kopmaları onsuz da
  oldu, bu yüzden sınır modele değil sağlayıcıya ait davranış sayılır: sağlayıcı başına öğrenilir (request_caps.json),
  akış 90 yerine 12 sn sonra kesilir, dosyalar sınıra sığan parçalarla yazılır.
- **Yerel araç çağrısı yalnızca argümanları akıtan sağlayıcıda** (yoksa sessiz "hazırlanıyor"); diğerlerinde metin
  protokolü. Kullanıcı notları arayüz dilinde.
- **Kendini öldürme koruması:** bir model port boşaltmak için `taskkill /f /im python.exe` çalıştırıp uygulamanın
  kendisini kapattı. python / node / uygulama yorumlayıcısını adla öldürmek ve uygulamanın kendi PID'i her kipte
  reddedilir; tek PID ya da stop aracı serbest.
- **Portlar:** `python -m http.server 8080` (çıplak port) artık görülüyor: eski sunucumuz değiştirilir, başka
  programınki için boş port önerilir.
- **Tarayıcı araçları (tam tarama):**
  - tıklama önce bakar: yanıp sönen buton beklemeden tıklanır, üstü örtülü butonda örten katman adıyla söylenir
    (`covered by <div#cover>`); tıklama başına 6 sn yerine 0,2-0,3 sn;
  - basılı tutma (`hold=800`), sürükleme (`drag="120,0"`, `to:x,y`, bir ref'in üstüne; küçük adımlarla), tuşu basılı
    tutma (`hold=1500`); batch'te drag / swipe / longpress;
  - js birden çok ifade çalıştırır, `undefined`'ı öyle söyler (null değil), öğe / liste HTML olarak döner;
  - yakalanmayan hatalar türü ve yeriyle gelir (`ReferenceError: ... (at index.html:3106:21)`);
  - favicon / kaynak haritası / .well-known sayfa hatası sayılmaz; önceki başarısız açılış sonraki sayfada raporlanmaz;
  - browser_batch çit, ham satır sonu ve sondaki virgülü kabul eder, JSON'un nerede bozulduğunu söyler;
  - "3s", "200px", "1.5s" (= 1500 ms) gibi değerler adımı durdurmaz;
  - opaklığı 0 olan ekranlar (başlık ekranının altındaki HUD) görünür sayılmaz;
  - geçmişi olmayan sekmede back sayfayı korur (about:blank'e gidiyordu);
  - ERR_EMPTY_RESPONSE / bağlantı sıfırlama / sertifika hataları açıklanır; eskimiş ref ile kaydırma / ekran görüntüsü
    yeniden bulunur; wait görünür kopyayı bekler;
  - browser_check hiç durulmayan sayfalarda (oyun) zaman aşımına düşmez ve Chromium'u her zaman kapatır; kullanıcının
    kapattığı pencere Playwright sürücüsünü açık bırakmaz; kapanan sekmelerin kayıtları silinir; indirmeler üst üste
    yazılmaz, başarısız olanlar bildirilir.
- **Todo:** başlatılan sunucu "tarayıcıda test et ve hataları düzelt" maddesini artık kapatmaz; düzelt / tarayıcıda
  denetle maddelerini yalnızca model kapatır.
- **Hata rehberi:** `timeout /t` -> Start-Sleep; ERR_EMPTY_RESPONSE -> portu eski bozuk bir sunucu tutuyor.
- Bu turun önceki düzeltmeleri: system_info clean_text, MCP _read_stderr çökmesi, MCP arama kutularının çizgiye
  bitişmesi, 404 HEAD yerine /fs/exists.

## Proje Durumu: v0.18.4
MCP kütüphanesi (16 hazır sunucu, kategori ve arama), kayıt defterinde arama, Dene penceresi ve Sohbette kullan;
mesaj kutusunda # ile MCP aracı seçme, yapıştırınca çipler korunuyor; seçilen araç modele ilk sırada, yoksa açıkça
bildiriliyor. Web / fotoğraf araması kartları; geçen sürenin yanında canlı ve ortalama token/sn; dışa aktarılan
adımlarda süre ve hız. Todo "done" düzeltmesi, Openverse lisans filtresi düzeltmesi.

## Proje Durumu: v0.18.3
Düşüncede ve mesaj kutusunda LaTeX; tur başına token/sn; yanıtta kesme en az 90 sn ve kesmeden önce yeniden
denetim; biten düşünce 30.000 karakter; WebSocket ping zaman aşımı 60 sn.

## Proje Durumu: v0.18.2
Düşünce görünümü, şablon tasarımları, galeri (2026-11-21). Ham düşünce ölçüldü; düz bloklar paragraflara bölünüyor,
HTML / Markdown / kod render ediliyor. Excel tasarımları (pano, bütçe, huni, Gantt'lı takip, takvim, karne, stok),
format başına çizilen küçük resimler, belge türüne uygun örnek içerik. Galeride Tümünü gör modalı ve pasif oklar.
make_doc şablon adını başlık yapmayı reddediyor; antet / altbilgi belgeye özel.

## Proje Durumu: v0.18.1
Akışlar, gerçek tasarımlı şablonlar, zayıf model korumaları (2026-11-21). pytest 173, mock e2e geçti; canlı: evren
qwen3-vl / auto / deepseek-v4.1-flash / qwen3.8-flash, NVIDIA Nemotron 3.5 Super, Gemini, Groq, Cloudflare.
- **Akış kesmeleri:** Evren dosya argümanlarını 5-12 sn'lik parçalarla gönderiyor; bağlantı denetimi sağlıklı
  akışları 48 sn'de kesiyordu. Artık en az 90 sn (8 x boşluk), canlı tutma sinyali gelirken hiç; dosya ortasında 150 sn;
  cümle ortasında duran düşünce 45 sn'de sürdürülür; "veri yok" uyarısı ve canlı düşüncenin kapanması akışın kendi
  temposundan sonra.
- **Düşünce görünümü (ThinkText):** hafif ayrıştırıcı (satır sonu, temel HTML, Markdown, tablo, liste) + kod Monaco'da;
  saniyede 10 güncelleme.
- **Şablonlar:** 35 hazır şablon, 8 düzen; yazı tipi, kenar boşluğu, antet / altbilgi, logo ve özel CSS; PDF, DOCX,
  PPTX ve XLSX'te farklı görünümler; galeri önizlemesi belge motorunun kendisiyle. doc_template inspect / create /
  preview ile referans birebir kopyalanır. Şablon yalnızca tasarımdır; dolgu ve örnek başlıklar reddedilir.
- **Bozuk PDF yazı tipi haritası:** OCR oylamasıyla her dilde onarılır.
- **Zayıf modeller:** yetenek araç listesine eşlikçiler, yetenek içinde de teslimat denetimi, kelimesi kelimesine tekrar
  ve liste döngüsü yakalanır, yapılacaklara uygulama talimatı girmez.
- **Arayüz:** gönderilen / kopyalanan mod mesajlarında çipler, yalnızca var olan dosyalar için dosya çipi, yenilemede aynı
  sohbet ve görüntüleyici, model seçiciler seçili modelde açılır.
- **Diğer:** system_info `now` (tarih, saat, gün, saat dilimi); MiniMax / Moonshot / Z.ai / Requesty / Vercel / Poe /
  Baseten doğrudan adresler.

## Proje Durumu — v0.18.0
Belge şablonları, mod çipleri, üretim/arama adımları, okunur hatalar (2026-11-20). pytest 158, e2e 54/54.
- **Belge şablonları** (tools/doc_templates.py): 14 hazır şablon (PDF / DOCX: tasarım raporu, deney analizi,
  yatırım notu, proje teklifi, toplantı notları, özgeçmiş; XLSX: analitik panosu, finansal bütçe, çalışma takvimi,
  proje takibi; PPTX: iş değerlendirmesi, pazar trendleri, haftalık operasyon, yatırımcı sunumu) + kullanıcının
  kendi şablonları (data/doc_templates). Şablon kimliği aynı zamanda make_doc teması (renkler docs_gen.THEMES'e,
  yazı tipi / kapak CSS'i TEMPLATE_CSS'e) ve bir bölüm taslağı. make_doc `template=`, `doc_template` aracı (list /
  create / delete; Template Creator). API: GET /api/doc-templates, GET /api/doc-templates/{id}/preview (gerçek HTML
  küçük resim), DELETE.
- **Mod çipleri** (ComposerModes.jsx): (+) girdileri (görsel, tanıtım videosu, AI klip, resimden video, ekran
  görüntüsü, Word / PDF / Excel / PowerPoint) renkli çiplerdir; talimat mesajla gider. Belge modları şablon galerisini
  açar (iframe önizlemeler, Şablon oluştur = Template Creator çipi + açıklama). Resimden video, sohbet klasöründeki
  resimleri, ekleri ve yüklemeyi gösteren bir seçici açar.
- **Adım türleri**: generate_image = image_gen, generate_video / animate_image = video_gen, edit_video = video_edit,
  inspect_media = inspect, text_to_speech = speech, speech_to_text = transcribe ("Fotoğraf aranıyor" / "Görsel test"
  yerine); biten düşünce adımı "Düşündü" der.
- **Düşünce gösterimi**: tek satır sonları korunur, <br> ve kaçışlı \n satır sonu olur.
- **Hatalar**: `providers.message_of` her hata biçimini okur (Gemini'nin JSON dizisi, Python gösterimi, Cloudflare
  hataları, iç içe) - arayüzde JSON yok; servisler de kullanır. Arayüz: nedene göre çevrilmiş açıklama (yoğunluk,
  dakikalık sınır, günlük kota, GPU kotası, ödeme, olmayan / kapatılan model, zaman aşımı, güvenlik, yetki); ham metin
  "teknik ayrıntı" altında.
- **Model listeleri**: Gemini yalnızca sohbet adlandırmasıyla (gemini-4-hydrogen gibi kod adlı modeller gizli:
  dakikalarca yanıt vermiyordu); `_chat_by_meta` listelerin kendi alanlarını kullanır (Together type, Mistral
  capabilities.completion_chat, Groq active, kind); NOT_CHAT_EXTRA (davinci / babbage, moderation, sora, dall-e, tts,
  whisper...).
- **AI video yedeklemesi**: ücretli servisin bulunamayan modeli yerine servisin diğer modelleri denenir; zorunlu
  argüman ekleyen Space'lere (last_image) boş değer gönderilir; klipler sırayla üretilir (paralel çağrılar ücretsiz
  GPU kotası için yarışıyordu).
- **Sohbette medya**: kartlar tam video oynatıcıyı ve dalga formlu ses oynatıcıyı kullanır (otomatik oynatma yok,
  kısayollar yalnızca üzerindeyken); görüntüleyici parçaları önceden yüklenir (güncellemeden sonra açınca sayfa
  yenilenmez); stüdyonun render sonucu birkaç saniyede bir baştan başlıyordu (src'de Date.now()) - düzeltildi.
- **Dosyanın sesi**: "Bu sesi kullan" sonrası ton paneli açılır (hız, perde, duygu, stüdyo) ve dosya yeniden yazılır.
- **Teslim kontrolü**: bir dosyanın oluşturulamadığını söyleyen satırlar iddia sayılmaz.

## Proje Durumu — v0.17.1
Gerçek kullanımdan düzeltmeler (2026-11-20). pytest 147, e2e 54/54.
- **Sohbet başına taslak** (lib/drafts.js, Composer): her sohbetin yazı kutusundaki metin + ekler localStorage'da
  tutulur; sohbet yeniden açılınca, sayfa yenilenince ya da elektrik kesilince geri gelir; resimler base64'ünü
  GET /api/sessions/{sid}/upload/raw ile geri alır. İlk yüklemeyle oluşan yeni sohbet taslağını korur.
- **Düşünce gösterimi** (lib/thinkfmt.js): düşüncede çitsiz HTML / kod dil etiketli kod bloğuna, ayraçsız tablo
  |---| satırlı tabloya dönüşür; canlı kutu ve kayıtlı "Düşünüyor" adımı Markdown olarak çizilir (adım <pre> idi).
- **edit_video**: nesne / metin / .mp3 olarak verilen `narration` tek seslendirmeye dönüşür (nesne KeyError 0 =
  "Missing required argument: 0" ile çöküyor ve ses düşüyordu); seslendirme yoksa sonuç "NO voice-over" der.
  KeyError mesajı artık bir değerin biçiminin yanlış olabileceğini söyler.
- **speech_to_text**: ses ffmpeg ile çözülür (faster-whisper'ın PyAV okuyucusu PyAV 19'da metadata_errors ile bozuldu).
- **Teslim kontrolü**: cevaptaki dosya adları Türkçe harf / büyük-küçük harf farkı gözetmeden eşleşir
  (`checks.real_path`, `fold_name`); son cevaba yanlış "oluşturulmadı" notu yerine gerçek yol yazılır
  (`fix_claimed_names`).
- **Sesler**: önizleme düğmesi ikinci basışta durdurur; Chatterbox kurulum ilerlemesi paket ve model klasörü
  boyutunu izler (3 GB model inerken %60'ta duruyordu).

## Proje Durumu — v0.17.0
Yerel stüdyo sesleri ve pro seçiciler (2026-11-20). pytest 144; gerçek testler: 4 Türkçe Piper sesi + Kokoro
kuruldu ve ölçüldü, her motor API üzerinden çalıştı (önizleme Piper 0,7 sn, Kokoro 1,2 sn, Edge 6,7 sn), altyazısı
yakılmış seslendirmeli video (-15,3 LUFS). Chatterbox (3 GB model) gerçek testi: Türkçe 10 sn konuşma işlemcide
33-45 sn; kendi ses referansı izlendi (çıkış 97 Hz, referans 103 Hz; varsayılan ses kadın). resemble-perth
Windows'ta PerthImplicitWatermarker'ı None bırakıyordu ("'NoneType' object is not callable"): işçi işlem yapmayan
filigrana geçer.
- **backend/app/voice/** (yeni): `catalog.py` (Piper dizini + ek Türkçe sesler fahrettin / fettah / 99eren99,
  Kokoro v1.0 int8, Chatterbox dilleri, ilerlemeli kurma / kaldırma, perdeden cinsiyet: otokorelasyon F0, < 160 Hz
  erkek; ölçülen dfki 97, fahrettin 108, 99eren99 83 = erkek, fettah 182 = kadın), `engines.py` (Piper, Kokoro,
  Chatterbox KENDİ uv ortamında data/tts/chatterbox/venv tek kalıcı işçiyle - chatterbox-tts numpy<2 / torch 2.6
  sabitler; Edge ffmpeg ile çözülür), `studio.py` (tek ffmpeg geçişi: none/natural/podcast/broadcast/video/warm,
  tempo korunarak perde, oda yankısı, loudnorm), `render.py` (cümle bölme, kırpılmış duraklamalar, zamanlamalar ->
  .srt, "İsim: satır" diyalogları, dil + cinsiyet + motor sırasına göre yedek zinciri; ayar `voice`).
- **Bağlantılar:** `tts.synthesize` (sesli yanıt / önizleme) ve `speech.text_to_speech` render'dan geçer;
  text_to_speech aracına pitch / emotion / pause / studio / speakers / srt eklendi; edit_video sesi "video" işlemesi
  alır, `subtitles: true` seslendirme cümlelerini videoya yakar (`_burn_subs`, libass, yanına .srt).
- **API:** GET /api/voices, POST /api/voices/install (arka planda, ilerleme), DELETE /api/voices/{id},
  POST /api/voices/preview (ton), POST /api/voices/reference (kendi ses, onay zorunlu); /api/tts/voices birleşik.
- **Kurulum:** "voices" adımı (backend/voice_setup.py: fettah + 99eren99 + Kokoro, PROGRESS satırları);
  gereksinimler: piper-tts, kokoro-onnx (Chatterbox Ayarlar'dan kurulur, asla .venv'e değil).
- **Arayüz:** Ayarlar > Sesler sekmesi (VoicesPane.jsx), yeni VoicePicker (filtreler, indirme, motor / kalite
  rozetleri, ton kaydırıcıları), lib/voices.js; `Select`'e telefonda alttan sayfa, size="sm", nokta / ikon
  seçenekleri eklendi; tüm yerel <select>'ler değiştirildi (görsel/video modeli, Video Stüdyo, Logo, STT); range /
  checkbox / radio / color / file için ortak CSS, telefonda 16 px alanlar.

## Proje Durumu — v0.16.1
Ortak ayar senkronu ve komutlarda Android araç zinciri (2026-11-20). pytest 137.
- **Cloudflare senkronu (arayüz):** görsel kartına yazılan Hesap Kimliği sağlayıcının model listesini hemen yeniler
  (sağlayıcı kartında eski "Account ID is not set" hatası kalıyordu); bir anahtar ya da anahtar düğmesi herhangi bir
  yerde değişince servis rozetleri yenilenir; görsel kartındaki alan kayıttan sonra kayıtlı değeri gösterir. Yeni hata
  kodu `missing_account` (TR/EN).
- **Komutlarda Android / Kotlin:** `mobile.add_to_run_env`, data/mobile içindeki Gradle, adb, emulator, sdkmanager,
  Maestro ve JDK'yı her `run` komutunun PATH'ine ekler (kullanıcının kendi PATH'inden sonra; ANDROID_HOME/JAVA_HOME
  tanımlı değilse). `system_info` araç zincirini listeler (`android_kotlin_toolchain`). Bir model "Gradle yok, Kotlin
  yok" demişti.
- **PowerShell 5.1 gürültüsü:** `tidy_ps_errors`, `2>&1` ile bir programın stderr satırlarına eklenen hata kaydı
  satırlarını (At ...ps1, + CategoryInfo, NativeCommandError) siler; `java -version` artık hata gibi görünmez.

## Proje Durumu — v0.16.0
Medya servisleri, canlı model listeleri, bağlantı denetimi (2026-11-20). pytest 133, mock uçtan uca 54/54; kullanıcının
anahtarlarıyla yalıtılmış geçici klasörde gerçek testler (8 bulut sağlayıcı, 6 Cloudflare görsel modeli, stok, ücretsiz
Wan 2.2 klip).
- **Bağlantı denetimi (streaming.py `_liveness`, router.ping):** 20 sn susan bulut akışına yeni bağlantıdan 1 token'lık
  yoklama: yanıt var -> akış 30 sn'de (aracı bütün gönderen sağlayıcılarda 90 sn) kaldığı yerden sürer, yavaş ->
  beklenir, hata -> sunucu hatası, ulaşılamıyor -> internet / sağlayıcı. Arayüz: hazırlanıyor adımında `probe_*` metinleri.
- **Video servisleri (animate.py, services.CATALOG video türü):** Veo (Gemini anahtarı), fal.ai, Replicate, Runway, sonra
  ücretsiz HF Space'leri; her biri açılıp kapatılır, aynı anda biri çalışır. `/api/video/test/{sid}` (ücretsiz anahtar
  denetimi, `?real=true` klip üretir). (+) > Resimden video. Ayarlar > Web > AI video eski motor kartının yerini aldı.
- **Medya modelleri (tools/mediamodels.py):** servis başına varsayılan + yalnızca o türden seçenekler (Gemini /
  Cloudflare canlı); media.models / video.models ayarları; Cloudflare FLUX.2 multipart; Imagen predict.
- **Ortak anahtarlar:** medya kartına girilen anahtar sağlayıcıyı da açar, tersi de; tek Cloudflare hesap kimliği.
- **Model listeleri:** Gemini kendi API'sinden (pencere, düşünme, görsel, araç); `NOT_CHAT` gömme / ses / koruma /
  yalnızca görsel modelleri her yerde gizler; `infer_caps` adlardan; kapatılan modeller (`model_retired`) gizlenir ve
  istek önerilen yeni modele gider; OpenRouter "reasoning is mandatory" düşünme açık tekrar denenir.
- **MCP:** hazır sunucular tek tıkla eklenir, açılıp kapatılır, silinir; kendi sunucular ayrı sekmede.
- **Kurulum:** konsol uyumlu işaretler, Android kurulumunda canlı ilerleme (`Meter`, `PROGRESS` satırları), gerçek hıza
  göre kalan süre.

## Proje Durumu — v0.15.1
İnternet kesintileri ve kurulum (2026-11-20).
- **Ağ izleyici (`backend/app/netwatch.py`):** her 10 sn'de (çevrimdışıyken 3 sn) DNS + TCP (ya da sistem proxy'si)
  denenir; iki başarısız denemede çevrimdışı, bir başarılıda çevrimiçi sayılır. Değişiklik arayüze gider
  (`system`/`net` olayı, `hello` içinde de): kalıcı "bağlantı kesildi", sonra "geri geldi (N sn kesik kaldı)" bildirimi.
- **Görevler:** bulut modelde ağ hatası `check_now()` ile denetlenir; bilgisayar çevrimdışıysa görev süre sınırı
  olmadan (durdurulabilir) bekler, kotadan deneme harcamaz, model değiştirmez, "parçalı yaz" ipucu almaz; bağlantı
  gelince aynı model ve konuşmayla sürer (`ai_note_back_online`). İzleyici çevrimdışı derken susan akış, takılma
  sınırına kadar beklemek yerine 6 sn'de kesilir.
- **Araçlar:** web araçları (arama, yerel olmayan adres okuma, görsel/video üretimi, seslendirme...) hata vermek yerine
  bağlantıyı bekler; tekrar koruması kesintiden sonra aynı çağrıyı reddetmez (`tooling._run_tool`).
- **Arayüz:** sohbette geçen süreyle "İnternet yok — bağlantı bekleniyor" kutusu; TR/EN metinler; rehber bölümü.
- **Kurulum:** önce bağlantıyı denetler (3 deneme), Windows proxy'sini pip/npm/playwright'a geçirir, çevrimdışıyken
  kurulu olanlarla sürer (`pip --no-index`) ve eksik paketin adını söyler; kayıtta boş satır yok.
- **Temiz zip:** `chat/`, `data/`, `workspace/`, önbellek ve nokta klasörleri yok.
- Testler: `tests/test_netwatch.py`; uçtan uca `NETCUT` senaryosu (`AIIQ_NET_SIM` ile benzetilen kesinti).

## Proje Durumu — v0.15.0
2026-11-20 turu: uzun gerçek çalışmaların adım kayıtlarındaki (PHP mağaza, Kotlin hesap makinesi, Android SDK
güncelleme; `hatalar/`) her hata kök nedenine kadar izlendi ve düzeltildi, ayrıca kullanıcının bu turdaki istekleri
yapıldı. pytest 120, mock uçtan uca 43/43.
- **Etiket protokolü:** nitelik olarak gönderilen bütün dosya (`content="..."`, ayrıca `old=`/`new=`) gerçek sonuna
  kadar okunur (`stream_parser.big_attr_call`); önceden her app.js yazımı `cart: '<svg viewBox=` noktasında (ilk tırnak)
  kesiliyordu. DeepSeek `<｜DSML｜invoke>` çağrıları ayrıştırılır; `</parameter>`, `</tool>`, DSML artıkları notlara
  sızmaz (parçalar arasında tutulur). `todo` sondaki virgülü, tek tırnağı, çitli JSON'u ve düz satırları kabul eder.
- **edit_file:** SEARCH/REPLACE işaretleri kendi satırında olmalı - JS `===` ayırıcı sanılıp dosyalara `=======`
  yazılıyordu. İşaret bırakacak düzenleme / yazma reddedilir.
- **write_file:** boş yeni dosya, bozuk yol (`b u i l d . g r a d l e`), uygulama kayıt satırları (`[To-do ...]`)
  reddedilir / çıkarılır; bozuk karakter (U+FFFD) ve geçici dosya adları bildirilir.
- **Zorunlu 8K bölme yok:** "~8.000 karakter, bu sağlayıcı uzun çağrıları düşürüyor" notları Ayarlar > Ajan > bölerek
  yazma ayarına uyar (kapalı = tek çağrı). 75 sn'lik "araç çağrısını ancak bitince gönderiyor" kesmesi kaldırıldı
  (yazılmakta olan çağrıyı atıyordu); EVREN'in araç argümanlarını akıttığı bilinir.
- **Döngüler:** tekrar, kelime salatası (`_salad_cut`) ya da eyleme geçmeden 48K karakter düşünme kesilir ve tur sağlam
  kısımdan yeniden yapılır (taşınan düşünce, düşünmesiz istek, tekrar cezası); cevap orada bitirilmez.
- **Görevin hafızası:** okunup sonra değişmeyen dosyalar geçmişte bütün kalır (pencerenin dörtte biri,
  `_kept_reads`); todo listesi (`todo_board`) her model devrinde, devam ettirmede ve açık madde notunda gider; birden
  çok dosya adlayan madde hepsi yazılınca işaretlenir; sunucu başlatma kendi maddesini işaretler; `dosya:satır`
  bildiren başarısız komuta o satırlar diskten eklenir (`error_context`).
- **Yönlendirme:** görev sürerken gelen mesajlar birlikte, kullanıcının sözü olarak çitlenmiş, todo listesi ve kısa bir
  kuralla (düzeltme / yeni yön / soru) iletilir; eski taşınan plan düşürülür.
- **Anahtar kelime değil seçim:** yetenekler tetikleyici kelimelerle yüklenmez; model tüm yetenek ve ajanları
  amaçlarıyla görür ve seçer (takım üyeleri ajan rolü alabilir). "Soru" için salt-okuma sınırı yumuşaktır: model
  need_tools ile kaldırır.
- **Android:** `mobile_env status` tüm yolları, kurulu platform / build-tools / imajları, doğrulanmış sürüm setlerini
  (compileSdk 36 = AGP 8.11.1 + Kotlin 2.1.21 + Gradle 8.13 + JDK 17/21) ve kuralları verir; yeni `gradle` ve `sdk`
  eylemleri; Maestro çalışma klasöründe koşar; makinede zaten olan SDK / JDK (Android Studio) kullanılır, sadece
  güncellenir.
- **Kabuk UTF-8:** PowerShell çıktısı, `Get-Content` ve Java araçları (Maestro) UTF-8 okur ve yazar.
- **Arayüz:** canlı düşünce sabit yükseklikte, sonu izleyen bir kutuda akar ve düşünme bitince kapanır; uzun kullanıcı
  ve yönlendirici mesajları Markdown ve kodla katlanır (Daha fazla / az göster); Vite parça uyarıları yok.
- **Kurulum / çalıştırma:** `installer.py` (install.bat çağırır): adımlar, ilerleme çubuğu, geçen / kalan süre, kayıt,
  Türkçe Windows'ta Türkçe diğerlerinde İngilizce, mevcut olanı kullanan mobil kurulum. `run.bat` / başlatıcı: başlık
  kutusu ve okunaklı renkli log (sık yoklamalar gizli, `--verbose` hepsini gösterir).
- **Kod düzeni:** `orchestrator.py` 4.288 -> 1.988 satır (learning, runstate, guards, history, continuity, prompting,
  streaming, tooling); `registry.py` 2.924 -> 459 satır (shell_tools, file_tools, web_tools, media_tools, doc_tools,
  agent_tools). Her ad yeniden dışa aktarılır; TOOLS sırası korunur.

## Proje Durumu — v0.14.3
Süreklilik turu; `evren:qwen3.8-flash-next` ile 4 sa 16 dk süren gerçek testle kanıtlandı (BakkalX Expo + Express +
yönetim paneli + iyzico/PayTR görevi: 301 model turu, 9/9 yapılacak, API duman testi 24/24, iki tarafta `tsc --noEmit`
0 hata, tek bağlantı kopması 1 sn'de toparlandı). pytest 102, mock e2e 43/43.
- **Düşünce kopmada korunur:** `_carry_thinking`, kopan turun (duraklama, zaman aşımı, kopma, model değişimi)
  düşüncesini sonraki isteğe taşır (`THINK_CARRY`, en çok 14K karakter, tek mesaj, devam eden cevaptan önce) ve o
  istek düşünmeden gönderilir (`run.no_think`; EVREN: `chat_template_kwargs.enable_thinking=false`, ölçüldü: 0 düşünme
  tokenı; `reasoning_effort` orada yok sayılıyor). Önceden her yeniden deneme tüm görevi baştan düşünüyordu (birkaç
  kopmada 18 dakika "düşünüyor"). Zaman aşımı / takılmada aynı model iki kez denenir, sonra değiştirilir.
- **Akıtan sağlayıcı "sessiz yazar" sayılmaz:** ölçümler EVREN'in araç argümanlarını parça parça akıttığını gösterdi
  (2.289 parça, en uzun boşluk 2,7 sn). `router.mark_streams_tool_args` bunu sağlayıcı başına öğrenir
  (data/streams_args.json); böyle bir sağlayıcı 75 sn'de "araç çağrısını sonda gönderiyor" diye kesilmez, metin
  protokolüne geçirilmez, stream_tools.json'daki yanlış kayıtlar silinir. "Düşünme bitti" bekleme metni artık
  sağlayıcının sonda gönderdiğini söylemiyor.
- **Anlık silme:** sohbetler hemen kaybolur (iyimser liste, siliniyor / silindi bildirimi); sunucu görevlerini paralel
  durdurur, geliştirme sunucularını kapatır, satırları siler, `session.deleted` yayınlar, klasörü arka planda siler
  (node_modules tüm uygulamayı kilitliyordu). Çalışan sohbetin mesajları silinince 409 yerine görev durdurulur.
  `db.add_message` silinmiş sohbete yazmaz.
- **İstek seli yok:** `/api/models/health` değişiklik olunca `_health_watch` ile WebSocket'ten itilir (sayfa açılışta,
  odakta en fazla 30 sn'de bir ve dakikada bir sorar); bağlam paneli görev sırasında 4 sn yerine 30 sn'de bir yenilenir.
- **system_info part=software:** çalışma klasörü ve bağımlılık dosyaları, kabuklar, CLI araçları, uygulama Python
  paketleri, global npm paketleri, MCP sunucuları ve araçları, etkin arama motorları, kullanılabilir stok / görsel
  servisleri, GitHub bulma ve indirme yolları, yetenekler, ajanlar, komutlar, sağlayıcılar.
- **Adımlar Markdown olarak:** her görevin adım listesinde kopyala / .md indir düğmeleri (`stepsMarkdown`).
- **Canlı testten düzeltmeler:** geçmişteki eski dosya gövdeleri tek satır olur (`_gone_body`) - model "ilk 300
  karakter + kısaltma notu" kalıbını yeni dosyalara kopyalıyordu, dört yazım reddedildi; path'siz write_file append
  yazılmakta olan dosyaya gider; search_code `regex=` içinde gönderilen deseni alır; browser_wait (en çok 60 sn) boş
  kalan ve hata veren sayfada hemen biter; browser_navigate yerel SPA'nın çizilmesini 20 sn'ye kadar bekler; konsol
  kayıtları URL'leri ve başarısız isteklerle gelir; HTML JS kontrolü file:// altında yalnız sunucuda çalışan
  referansları atlar; hazırlanıyor adımı dosya adını (ya da henüz gelmediğini) gösterir.

## Proje Durumu — v0.14.2
Kod taraması (ruff, pyflakes, ön yüzde ESLint, pytest 87, mock e2e 43/43) ve büyük gerçek model testi: Expo +
TypeScript "market süper uygulaması" evren glm-5.3 (503 -> evren auto) ve gemma-4-31b ile uçtan uca kuruldu.
- **Dürüst bitiş:** `missing_deliverables` isteğin adını verdiği kaynak dosyaları da denetler (`REQUESTED_SOURCE`,
  ör. `data/mockProducts.ts`); `_on_disk` node_modules / build klasörlerine girmez. Düzeltme notları uygulamadan
  geldiğini ve sonraki cevabın tam son cevap olması gerektiğini söyler (rapor "düzelttim" ile değişiyordu).
- **Yazımda sözdizimi denetimi:** `write_file` / `edit_file` sonrası `syntax.syntax_errors` (Python `compile`, diğer
  diller tree-sitter; `_syntax_note`); bozuk dosya ayrıştırılana kadar `unresolved` kalır (`track_syntax`).
- **Sorun başına hata ayıklama sınırı:** `max_debug_attempts`, çalışan bir komuttan ya da daha az hata satırından
  sonra yeniden başlar (`ran_ok`, `last_err_count`); yakınsayan tsc döngüsü 5'te kesiliyordu.
- **Kabuk argv:** `argv` + `shell=powershell|bash|cmd` ile programı PATH'te olmayan komut (`Move-Item`, `mv`) o kabukta
  çalışır (`_shell_join`), "kurulu değil" denmez.
- **Takılma sınırı:** `_heartbeat`'in uyarlamalı 45 sn sınırı düşünmenin hemen ardından uygulanmaz (EVREN araç
  çağrısını ancak bitince gönderir); mesaj, sınırın akışın hızından geldiğini söyler.
- **Devre kesici yok (kullanıcı isteği):** hata sayısı artık araçları kapatmaz (`max_debug_attempts` aynı hata
  eşiği oldu, varsayılan 3; `STUCK_STOP` kaldırıldı, `fail_streak` her 4'te uyarır). Aynı hata yeniden gelirse model
  araştırıp denenmemiş bir yol seçer; yalnızca birebir tekrarlanan çağrılar (`round_sigs`) durdurulur.
- **Her şeyi kurabilme:** `mobile.install_java` / `mobile_env action=java` (Adoptium API'den taşınabilir Temurin 17,
  data/mobile/jdk; MSI yok, yönetici yok; `setup` kendisi çağırır); MSI 1618 için `ERROR_PLAYBOOK` (taşınabilir / bekleme).
- **Her sayfada denetim:** `BrowserAgent.news()` her sayfa işleminden sonra console hatalarıyla birlikte başarısız
  istekleri (4xx/5xx, yüklenemeyenler) bildirir ve önce düzeltilmesini ister; `browser_check` ağ hatalarını da listeler.
- **Uzun görevler:** ilerleme özeti görevde yazılan tüm dosyaları listeler (diskte var; düzenlenir, yeniden yazılmaz);
  çalışma kuralları: adımın dosyalarını planla, hepsini tek cevapta yaz, sonra bir kez denetle.
- **Bekleme:** "sağlayıcı yoğun olabilir" yerine `after_think` aşaması ("düşünmeyi bitirdi, cevabını yazıyor").
- **Arayüz:** en alta git butonu ve video göstergesi artık yana kaymıyor (animasyon Tailwind 4 `translate`'ine ikinci
  bir -50% ekliyordu).
- **Gerçek tarayıcıda son test:** `_verified` başlatılmış sunucuyu artık test saymaz; yalnızca sayfayı açmak
  (tarayıcı araçları, web_screenshot, mobile_env) sayılır. Çalışma kuralları / SYSTEM_CONTRACT / mobil beceri: web ve
  Expo web uygulamaları browser_navigate ile açılır, her console / ağ hatası giderilir. `PAGE_ERR`, `HTTP 5xx`,
  `JS error`, 404 js/css, reddedilen paketleri ve sayfa denetimi notunu tutar. Başarısız istekler yanıt anında
  kaydedilir (`BrowserAgent.bad`); 404 / 500 istek kayıtlarında önceden durum kodu yoktu.
- **edit_file:** tutan bloklar kaydedilir, tutmayanlar güncel dosyayla bildirilir (7K altıysa tamamı).
- **todo:** kısa güncellemeler `advance` / `done` / `start` / `add` (`todo_patch`); her sonuçtaki hatırlatma artık tüm
  listeyi yeniden göndermeyi istemiyor (bir Expo görevinde 26 kez tam liste yazılmıştı).
- **Tur 6 sonrası düzeltmeler:** `todo_patch` sayıları her biçimde okur ("4,5,6", "4-8"); `_babble_cut` farklı dillerde art arda gelen minik satırları ("BOOM.", "LFG.", "火.") keser, sonraki istek tekrar cezasıyla gider; edit_file her anahtar yazımını alır (`oldText`, `old_str`, iç içe `changes` / `replacements`); olmayan dosya için klasörün gerçek içeriği listelenir; yerel sayfalar tarayıcı önbelleği kapalı yüklenir; canlı alan son notu yalnızca ondan sonra iş yapılmadıysa gösterir; döngü imzası defter tutma çağrılarını (`BOOKKEEPING`) saymaz, araçları yalnızca 6 birebir aynı tur kapatır.
- **Sohbet medyası:** cevaplardaki yerel dosya bağlantıları (`[x](screenshots/a.png)`) uygulamada açılır (düz bağlantı olarak uygulamanın kendi sayfasına gidiyor, sohbet yenilenmiş gibi görünüyordu); cevap resimleri 460×256 ile sınırlı; görev ekran görüntüleri kompakt kaydırmalı sıra (telefon görüntüleri telefon çerçevesinde, masaüstü tarayıcı çerçevesinde). `wrong_language` diğer Latin dillerini de yakalar (Türkçe sohbette Fransızca cevap); Windows uzun yol hataları için `ERROR_PLAYBOOK`.
- **Tanıtım videosu:** tanitim/video (TR/EN, 16:9 ve 9:16), gerçek panel sahneleri, Gemini seslendirme, CC BY fragman müziği.
- **Diğer:** zaten bitmiş süreçte `stop` hata değil; yeniden derlenmiş paketin dosyaları yoksa ön yüz bir kez kendini
  yeniler (`vite:preloadError`, 404 stil dosyası).
- **Expo:** `create-expo-app --template typescript` (TypeScript paketini iskele yapar) ve `@types/*` 404 için
  `ERROR_PLAYBOOK`; `mobile-app-test` becerisine iskele bölümü (`blank-typescript` / `tabs`, `npx expo install`).
- **Diğer düzeltmeler:** projesiz sohbetin çatalı klasörünü de kopyalar; `messages.jsonl` temizliği yarım satırı
  atlar; `process_manager` 64 KB üstü `\r` ilerleme çubuklarını boşaltır, öldürülen süreci sonsuza dek beklemez;
  `mobile.py` (log satırsız AVD listesi, adb yok, zaman aşımında kill); PROJECT_STATE / summary.md başlıkları
  İngilizce; başlatıcı ve e2e çalıştırıcı Windows konsolunda UTF-8 yazar.

## Proje Durumu — v0.14.1
- **Mobil test:** `tools/mobile.py` (durum / kurulum / başlatma / adb / ekran görüntüsü / Maestro; Android SDK, emülatör, Pixel AVD data/mobile altında; `java_home()` PATH dışındaki JDK 17+'yı bulur), `mobile_env` aracı (`mobile` grubu), install.bat / install.sh'in istenince çağırdığı `backend/mobile_setup.py` (`AIIQ_MOBILE`), `mobile-app-test` yeteneği.
- **AI video:** `generate_video` (`imagegen.generate` ile ilk kare, sonra `animate.animate`), `/api/video/engines` (HF Space çalışma durumu), Ayarlar `VideoEnginesCard`, (+) > Oluştur > AI klip.
- **Araçlar:** `venv_pip` / `PIP_CALL` her pip çağrısını uygulama Python'una yönlendirir (argv dahil); `_unquote_arg`; PATH'te olmayan program için `INSTALL_HINT`; `fetch_url save=` + `_download`; `_github_repo` (dosya dosya 4. okuma -> ZIP); görev klasöründen `cd`; `start` içinde `_port_of` / `_port_busy`; `ERROR_PLAYBOOK` (+ gh auth, yanlış bayraklar); make_doc'ta `placeholder_marks`; stok fotoğraf için `_provider_of`.
- **Orkestratör:** `_auto_todo` yalnızca devam eden maddeyi kapatır; todo birleştirme bitmiş maddeyi yeniden açmaz ve tek "devam ediyor" bırakır; başlık yalnızca `title_auto == 1` iken; `_step` `ACTION_ECHO` satırlarını (tam satır) temizler; bağlantı kopmasında 1 sn sonra yeniden deneme; yetenekler `triggers:` ile otomatik yüklenir (docs, video-studio, localhost-project, mobile-app-test).
- **Ön yüz:** `RangeField` ∞ / Kapalı / Otomatik düğmeleri; `Markdown` resim çözümleyici (sohbet klasörü); `stripActionEcho`; `RichInput` ertelenmiş execCommand; `DocPreview` slayt yerleşimi (`tools/slides_view.py`: konumlu yazı / resim / tablo / grafik, yer tutucu varsayılanları) ve Excel ızgarası (formül çubuğu, birleşik hücreler, genişlikler, dolgular); rehber bölümleri create / testing / settings-buttons.
- **Son düzeltmeler (canlı paket evren auto ve gemma-4-31b ile 9/9):** `editing.parse_blocks` blok türevlerini, JSON düzenleme listelerini ve unified diff'i kabul eder, `edit_file` old/new takma adlarını ya da dosyanın tamamını alır; `stream_parser.attrs` tek tırnaklı öznitelikleri okur; `mcp` aracı `arguments`'ı JSON metni ve üst düzey alanlar olarak alır, eksik zorunluları söyler; `PLACEHOLDER` HTML etiketlerini yakalamaz; `meta.docs` betikle üretilen belgeleri listeler (önizleme kartları); `_make_title` akıl yürüten modellerde geniş bütçeyle, sonra yardımcı modelle yeniden dener; `request_steps` numaralı isteklerden yapılacaklar listesini açar; kaynaklı cevap ajanlarına bir kez araştırma hatırlatılır.
- **Büyük görev düzeltmeleri (evren auto / gemma-4-31b / glm-5.3 ile 15-20 dk gerçek testler):**
  - Model değişimi ve devir: dosya ortasındaki takılmada `_busy_alternative` için `retries >= 2` gerekir; bulut sağlayıcılarda `_heartbeat(adaptive=True)`; quota / payment / plan_required havuz olmadan da başka modele geçer; her geçiş noktasında `HANDOVER` notu.
  - Döngü ve üzerine yazma koruması: yazma / ekleme / kurtarmada `editing.collapse_repeats`, akış sırasında `_file_loop_check` (ProviderError `looping`, `run.file_loops` -> `frequency_penalty`); kurtarılan yolun düz yazımı eklemeye döner; okunmadan üzerine yazılan 1.500 karakterden büyük dosyalar `.session/backups`'a yedeklenir.
  - Yapılacaklar ve test: `todos_auto` + modelin listesiyle birleştirme; yazılı plandan `plan_steps`; `tool_turns == 4` iken tek seferlik liste hatırlatması; `VERIFY_ASK` / `VERIFY_TOOLS` test edilmemiş çalıştır-ve-test yanıtını bir kez geri gönderir (`ai_note_not_verified`).
  - Araçlar: `read_file` `ctx.read_limit`'e (pencerenin %15'i, 12K-40K) kadar tam satır ve sonraki aralığı verir, aynı aralığın tekrarı `read_seen`'den yanıtlanır; `SERVER_CMD` `npm run web/preview`, `expo start`, `flutter run`, `artisan serve`'ü kapsar; başarısız yazım adımının ayrıntısı araç çıktısıdır; `JAVA_HINT` ve `mobile-app-test` önce tarayıcıyı, kurulumda yalnız paket yöneticisini kullanır.
  - Ön yüz: `ProviderIssue` ve `toolErrorLine` (`te_*`, `te_binary` dahil).
  - Tarayıcı: `BrowserAgent.target()` (eskiyen ref -> `remember_refs`'teki rol + ad, etiket / placeholder / tam metin önceliği, ilk görünür eşleşme, gizli eleman hemen bildirilir), örtülü elemanda betikle tıklama, yerel sitelerde ve model işlem yaptıktan sonra `dismiss_popups(cookie_only)` (`acted`), `_batch_step` / `BATCH_ALIASES`; `start` sohbetin kendi sunucusunun portunu betik dosyasından okur; `stop` port veya tek sunucuyu kabul eder; tekrarlanan etkisiz `edit_file` hata sayılır.
  - `fail_streak` model turu başına bir sayılır (`turn_idx` / `fail_turn`); `_summarize_progress` özeti yerine geçtiği metnin dörtte biriyle sınırlar; `verify.MAKERS` resim retinde `stock_photo` / `generate_image` önerir; `CD_ONLY` satır sonunda durur; `FIELD_NEAR_JS` (for= olmayan etiket -> alanı); `_target_keys` (element / target / locator).
  - `SCRIPT_ONLY` tek başına betik adını yorumlayıcısıyla çalıştırır; `read_file` SQLite dosyasını (tablolar, satırlar) açıklar, diğer ikili dosyaları reddeder; `Run.outcomes` aynı çağrının üçüncü aynı sonucunu hataya çevirir; `request_parts` model liste açmazsa 3. turda listeyi açar; açılır liste seçenekleri metin/değerle eşlenir, `browser_form` `{etiket: değer}` alır.
  - `local_page_instead` (web_screenshot, browser_check, browser_navigate): ölü localhost portunda sayfanın HTML dosyası açılır; `_verified` / `TEST_CMD` (kurulum test sayılmaz); `files_nudged` (yazılmayıp cevaba dökülen kod); `todo` kullanıcının dilini ister; `shell=php|python|node` ile dosya adı dosyayı çalıştırır.

  - Son tur: her çalışma isteminde `SYSTEM_CONTRACT` (prompts); `PLAN_GATED` + `plan_refusals` (plan kapısı, request_parts yedeği); `_photo_for` kaldırıldı (resim yazımı stock_photo çağrısıyla reddedilir); `round_sigs` döngü dedektörü, `counted` (yalnız sayı değişen döngüler), `MEDIA_CAP`, `tools_off`; `failure_signature`; `shrink_old_steps` (eski araç trafiği kısaltılır, KEEP_RECENT=6); `ctx_peak` -> `context_stats._peak` (ContextPanel `ctx_peak`); make_doc'ta `_anchor_images`, `docs_gen._image_bytes` file: URI; yorumlayıcı bayrakları (`shell=php -S ...`) `php -S ...` olarak çalışır; alt süreçlerde `PYTHONUTF8`; `_wait_online`; `test_every_tool_runs_its_own_function`.
  - Sonra: `APP_MARKS` / `app_placeholder` uygulamanın kısaltma notlarını dosya içeriği olarak reddeder; `page_state` / `PAGE_ERR` sayfası hata gösteren görevi açık tutar; `<option>` tıklaması üst select'te seçer; yerel sitelerde confirm() kabul edilir; `OLD_STEP_MARK` (`SHRUNK` ile çakışıyordu).

## Proje Durumu — v0.13.0
Medya ve araç turu; EVREN `auto` ve GLM 5.3 ile canlı test edildi; 49 birim testi (`tests/test_checks.py`, `test_media_services.py`, `test_studio.py`, `test_tools.py`) + 43 uçtan uca denetim.
- **Servisler (`tools/services.py`):** anahtarlı görsel (HF, Together, OpenAI, Gemini, Stability, Cloudflare) ve stok (Pexels, Pixabay, Unsplash) servisleriyle sistem servislerinin (Pollinations, Openverse, Commons) `CATALOG`'u; `run()` kullanılabilenleri sırayla dener, `QuotaError` servisi sıfırlanana kadar engeller, en son sistem servisi cevap verir; kullanım `data/service_usage.json`'da; `/api/services`, `/api/media/test/{id}`, `/api/stock/test/{id}`.
- **Video motoru (`tools/video_edit.py`):** zaman çizelgesi JSON'u (sahneler, klipler, müzik, ses, logo, efektler, görünüm, oran), yama biçimi (`scenes{"n":…}`, `clips{"n":…}`, `add_*`, `remove_*`), `numbered_view` (modelin gördüğü: `#` + klip türü), yazı stilinin yazı olmayan klibe gitmesini reddeden koruma, serbest biçimli yazı (`free_text`), `EFFECTS` + `effect_chain`, zoompan/xfade, loudnorm + sidechain kısma, `-/filter_complex` ile filtre grafiği; projeler `<ad>.timeline.json`.
- **Stüdyo API'si (`main.py`):** `/video/media`, `/video/project` GET/PUT, `/video/render`, `/video/live` (modelin değiştirdiği proje; v1.7.7'ye kadar `/video/ai`), `/video/voice`, `/api/video/music` (`tools/music.py`, 8 çevrimdışı stil), `/api/music/library` (yeniden deneme/yedek sorgulu Openverse), `/music/download` (+ CREDITS.txt), `/api/stt`, logo uç noktaları (`tools/logo.py`). `tools/animate.py`: `gradio_client` ile HF ZeroGPU Space'lerinde resimden video.
- **Ön yüz:** `VideoStudio.jsx` (sürüklenip boyutlanan yazı ve katmanlı sahne, denetçi, zaman çizelgesi, `focus()` = neye tıklanırsa ayarlarını açıp oraya gider, müzik kütüphanesi, seslendirme, efekt önizlemesi, canlı AI günlüğü; telefon düzeni: sabit sahne / araç çubuğu / zaman çizelgesi + kayan panel, `pointer:coarse` dokunma tutamaçları), `VoiceLibrary.jsx`, `LogoMaker.jsx`, (+) menüsünde renkli Oluştur bölümü, `lib/errors.js`; backend'deki her `fail()` kodunun TR/EN `err_<kod>` çevirisi var.
- **MCP (`mcp_client.py`):** OAuth 2.1 (bilgi keşfi, DCR, PKCE, `/api/mcp/{id}/oauth`, geri dönüş), `split_command` (npx `-y`), `mcp_search` aracının arkasında `search_servers` (kayıt, npm, GitHub; resmiler önce).
- **Yetenekler:** `video-studio`, `localhost-project` (her yığını localhost'ta: tanı, Win/macOS/Linux'ta çalışma ortamı/paket/veritabanı kur, başlat, test et, raporla). Yetenek dosyasında isteğe bağlı yeni `triggers:` regex'i (`catalog.matching_skills`): eşleşen isteğin sistem istemine "önce use_skill X" satırı eklenir.
- **Döngüler ve hata ayıklama (PHP projesinde gerçek EVREN çalışması):** `checks.ERROR_PLAYBOOK` / `error_playbook()` (yaygın hatalar için yollar); hata ayıklama dalı `same_rounds` sayar ve ikinci aynı hatada pes etmek yerine denenmiş komutları listeleyip farklı yol ister (3'te, sınırsız modda 6'da bırakır); `Run.fail_streak` (`STUCK_WARN`=4 not, `STUCK_STOP`=10 araçlar durur, cevap istenir); `Run.fs_epoch` hiçbir şey değişmeden tekrarlanan `list_dir` / `read_file` / `search_code`'u reddeder; okuma araçları `run.blocked`'a asla girmez. `fetch_url` `save=` + arşiv/kurulum dosyalarını otomatik indirme (`_download`, `DOWNLOAD_EXT`), `_github_repo` bir deponun dosya dosya 4. okumasını ZIP talimatına çevirir, GitHub API 403/429 açıklanır; `list_dir` yolları çalışma klasöründen, olmayan yollar için `_did_you_mean`. Yetenekler `triggers:` ile otomatik yüklenir (araçları daraltmadan), `ai_note_skill_auto`.
- **Testler:** `tests/conftest.py`, herhangi bir test modülü yüklenmeden `AIIQ_DATA`'yı geçici klasöre yönlendirir; gerçek `data/` kullanılacaksa çalışmayı durdurur (önceki bir sıralama bir testin gerçek bir anahtarı silmesine yol açmıştı; geri yüklendi). `run_e2e.py` `AIIQ_E2E_KEEP=1` ile geçici klasörünü saklar.

## Proje Durumu — v0.12.0
Zayıf model turu: EVREN `auto` (bulut) ve Ollama Qwen2.5-Coder 7B (yerel CPU) ile gerçek testler; depoda 43 uçtan uca sahte model denetimi + 6 birim testi.
- **Dürüstlük denetimleri (`agents/checks.py`):**
  - `stream_parser.cli_calls`: komut satırı ya da fonksiyon biçiminde yazılmış araç çağrıları (`write_file path="a" content="..."`, `run(shell=..., command=...)`, kod bloğu içinde ya da dışında) gerçek çağrıya döner (`ai_note_cli_calls`). Yalnızca sohbet turlarında asla.
  - `missing_deliverables(request, answer, root, since)`: istenen PDF/DOCX/XLSX/PPTX (`DELIVERABLES`, `DELIVER_VERB`) görevde yazılmadıysa ya da cevapta adı geçen çıktı dosyası (`CLAIMED_FILE`) diskte yoksa model iki kez uyarılır (`deliver_retries`), sonra cevabın başına `ai_note_not_delivered_final` gelir (`flag_unresolved`).
  - `NOT_FOUND`: hiçbir aracın yazmadığı bir dosyayı adlandıran başarısız komut → web arama ipucu yerine "önce write_file ile oluştur".
  - `tool_hint(request)`: isteğe göre `system_info` / `make_doc` adını veren tek satır (saklanmaz). `TAG_PROTOCOL` doğru ve yanlış çağrı örneği gösterir.
- **Bozuk çıktı:** `providers.stream_error` "token repeat limit" hatasını `degenerate` koduna çevirir; görev döngüsü görünen metni atar, `repeat_penalty=1.18, repeat_last_n=256, temperature=0.4` ile (Ollama seçeneklerine geçer) bir kez yeniden dener, sonra `err_degenerate_detail` verir. Tek karakter tekrarından oluşan son cevap boş sayılır.
- **Yeni araç `system_info` (`tools/sysinfo.py`, `system` grubu):** işlemci, ekran kartı + VRAM, RAM modülleri, anakart, BIOS, diskler, ağ, monitörler, işletim sistemi; Windows'ta PowerShell CIM JSON, Linux'ta lscpu/lspci/lsblk/DMI, macOS'ta system_profiler; seri numaraları atılır.
- **Model kaydı (`llm/modelstats.py`, `data/model_stats.json`):** görev, başarılı, başarısız (`fallback` adımları = başka modele geçilen dahil), ilk token ve tur süresi (EMA); `GET/DELETE /api/models/stats` (`SPEED` okuma hızıyla); Ayarlar > Çoklu model > Model performansı; `multi_model.prefer_fast` açıkken (varsayılan) `router.pick` `rank_key` ile sıralar.
- **Arama:** `messages_fts` (FTS5, `unicode61 remove_diacritics 2`, tetikleyiciler, bir kerelik yeniden kurma; yoksa LIKE), `GET /api/search`, kenar çubuğunda vurgulu `ChatSearch`.
- **Hafif sohbet sayfaları:** `_light_steps` sayfalı mesaj cevaplarında 2000 karakteri aşan adım ayrıntılarını keser (`lazy: {mid, i, chars}`); `GET /api/messages/{mid}/steps/{i}`; `ActivityTrace.Step` açılınca tamamını yükler. Ekler iş parçacığında okunur/kopyalanır (`_with_attachments`).
- **LM Studio bellek koruması:** `router.reload_local(model_id, num_ctx)` (REST unload + load, yoksa `lms` CLI); görevin bellek dalında ve kritik bellekte `memguard.watchdog(..., other_local)` ile kullanılır.
- **Yeniden düzenleme ve testler:** `orchestrator.py` `prompts.py` (istem metinleri) ve `checks.py` (dil, niyetler, denetimler) olarak bölündü; adlar yeniden dışa aktarılır. `tests/e2e/run_e2e.py` + `mock_llm.py` (yalıtılmış veri klasörü, `AIIQ_TEST_PORT`), `tests/test_checks.py`.
- **Gerçek sonuçlar:** EVREN `auto`: sohbet, dosya yazma + çalıştırma, düzenleme, donanım PDF'i (`system_info` + `make_doc`, 22 sn) geçti. Qwen2.5 7B: sohbet ve donanım PDF'i geçti (CPU'da ≈7 dk); dosya görevi önce yazmadığı betiği çalıştırarak başarısız oldu (artık `NOT_FOUND` ipucu bunu karşılıyor). Ollama yeniden başlatıldıktan sonra GPU'da çalıştı (ilk token 40 sn yerine 2,8 sn) ve yalnızca "@@@@" üretti; yeni `degenerate` işleyişi bunu beş deneme ve kaydedilen çöp cevap yerine 14 sn'de açık bir hatayla durdurdu. Sağlıklı bir Qwen çalışmasında dosya görevi tekrarlanamadı.

## Proje Durumu — v0.11.0
Kapsamlı tarama (arka uç ve ön yüz, satır satır); sahte modelle (27 denetim) ve EVREN `auto`, EVREN `glm-5.3`, NVIDIA `nemotron-3-ultra-550b-a55b` ile test edildi.
- **Yalın istem:**
  - `WORK_RULES_LEAN`, `CAPABILITIES_LEAN`, `RULE_TOPICS_LEAN`, `BROWSER_GUIDE_LEAN`, `CHAT_NOTE`; `language_rule(code, lean)`; `hostinfo.prompt_section(short=)`; `tools_prompt(.., lean)` / `tool_schemas(.., lean)`.
  - `lean_for(model, info, mode)`: `agent.prompt_mode` (auto | lean | full); auto = yerel model, pencere ≤ 32K ya da `is_slow` (`data/model_speed.json`: 1K istem tokeni başına ilk tokene kadar geçen ms, `_stream_turn` içinde öğrenilir).
  - İstem sırası: değişmeyen kısım başta (kurallar, dizin, çekirdek araçlar); açılan grupların araçları, ortam ve durum sonda. Yalın istem bir grubu yalnızca o isteğin sözcükleriyle açar; tarayıcı araçları `STRONG_BROWSER` ister.
  - Sohbet yetenek hafızası: `.session/abilities.json` (`_abilities_load/_open/_save`): son 6 görevde kullanılan gruplar açık başlar; "Already open in this chat" bölümü.
  - Ölçüm (token): selamlaşma 1333 → 587; yerel dosya görevi 3361 → 1885; yerel büyük görev 4825 → 2910; bulut 4732 → 3129 ve 9809 → 6133.
- **Süreklilik:**
  - `broke()`: geçici hata, model değişimi ya da bellek rahatlatmada cevabın yazılan kısmı korunur (`CONTINUE_TAG`) ve devam ettirilir; `need_record` bir kez `_ledger(run)` ekler (`RECORD_TAG`: yazılan/okunan dosyalar, komutlar, aramalar, yapılacaklar, devralınan adımlar).
  - `_for_model(messages, model, native)`: metin protokollü modele yerel araç çağrıları etiket olarak; `thinking_blocks` / `extra` yalnızca onları yazan modele (`by`).
  - `_history`: pencereden eski mesajlar için `DIGEST_TAG` dökümü; `_overflow` + `compress(keep_recent=window)` onları özete katar. Başlangıçtaki sıkıştırma hatası artık görevi bitirmez.
  - Takımlar: kayıt noktasında `_team_board`, `ctx.team_prior`; `run_team` bitmiş parçaları atlar; `_member` model değişiminde `log` tutar.
  - Yeni denetim: dosya değişikliği istendi ama dosya değişmedi (`FILE_EDIT_ASK`, `ai_note_no_edit`).
- **Bellek koruması (`llm/memguard.py`):**
  - `reserve(total)`, `limits(total)`, `vram_limits(total)`: makineye göre ölçeklenir. `vram()`: nvidia-smi, Windows kayıt defteri + PDH sayacı (her GPU, her dil), Linux sysfs.
  - `watchdog(state, busy, notify, relief)`: uygulama önbellekleri (`release_app_memory`) → kullanılmayan modeller → küçük pencere (`shrink`, taban 8K; `_CAPS`) → bellekten çıkarma yalnızca `local_guard.emergency_unload` ile.
  - Çalışan görev `_stream_turn` içinde `pressure(model)` görür (ProviderError `memory`), yazılanı kurtarır, pencereyi küçültür ve sürer. `steady()` istekler arasında num_ctx'i sabit tutar.
  - `router.stream_chat` her yerel isteğe aynı `num_ctx`'i verir; yerel turlar `max_tokens` = kalan yer alır; Ollama `done_reason: length` → `truncated`.
- **Olaylar:** `EventBus` dolu kuyrukta hata vermez (birikim atılır + `gap`), `boot` kimliği, `last_seq`. `/ws/events`: `hello` (reset), görev başına `snapshot` (bekleyen onaylarla), `process` tekrarı, 15 sn sinyal, `_coalesce`. İstemci: `socket.js` izleyici, `store.resync`, `boot`.
- **Yarışlar:** `execute` bitişi sarıldı (`run.finishing`, RUNS her zaman boşalır); `cancel_run` tekrar çağrılabilir; `cancel_session` bekler; `orchestrator.shutdown`; `ProcessManager.stop` zaman aşımı.
- **Diğer:** mesaj dizini (`idx_messages_session`), `db.checkpoint`, ayar dosyası önbelleği (`config._read`), `changes` metin önbelleği sınırları, canlı `_Slots.limit`, `_busy_alternative` `cloud_fallback`'e uyar, hataya dayanıklı `list_all_models`, `_make_title` çağrısı düzeltildi.

## Proje Durumu — v0.10.7
- **Toplu silme:**
  - `POST /api/sessions/delete` silinen sohbetler için `delete_session` mantığını kullanır.
  - `POST /api/sessions/{sid}/messages/delete` ({ids} veya {all}) şunları temizler: messages.jsonl satırları, özet (summary_upto kapsıyorsa), run_state/partial; sohbet boşalınca `.session` klasörü.
  - store: `chatSel`/`msgSel`, `toggleSel`, `deleteChats`, `deleteMessages`, `startSelect`, `syncIds` (canlı kimlik → kayıtlı kimlik).
  - Yeniden oynatılan "done" olayı, son 3 mesajda kayıtlı aynı cevap varsa eklenmez.
  - UI: Sidebar "Seç", ChatView `Selectable` / `SelectBar`.
- **Yetenekler:**
  - `CAP_HEAD`; araçsız turda "What you can do" bölümü, beceriler ve `# Agents` listesi (görev istemlerinde de).
  - intents.json `media` ve `design` (14 dil); GROUP_WORDS ve RULE_TOPICS genişletildi.
- **Yazım:**
  - `write_file` tanımı bölmeyi istemez; `agent.split_write_chars` (0 = kapalı) bölme kuralını istemin sonuna ekler.
  - Çıktı sınırı kesmesinde `_salvage` ve append ile devam edilir; kesilen çağrının kısmi argümanları korunur.
- **Düzeltmeler:** `NO_CONF` sabit seçici (React #185); `media` ayar bölümü; hazırlık etiketinde tekrar yok.

## Proje Durumu — v0.10.6
- **Tasarım:** `RULE_TOPICS["design"]` (yapma fiili + sayfa sözcüğü birlikte geçince) ve `design` araç grubu (`stock_photo`, `web_screenshot`); `skills/web-design.md`; CAPABILITIES ve need_tools'ta `design` grubu.
- **stock_photo:** `tools/stock.py`: Openverse (ticari/değiştirilebilir lisans), sonra Wikimedia Commons. Pillow ile 1600 px JPEG; klasör `images/`; yazar/lisans/kaynak döner.
- **Sayfa testi:** `shot.capture` pageerror, console error, requestfailed, HTTP ≥400 ve kırık `<img>` (naturalWidth 0) toplar; `web_screenshot` sonucunda "Problems found" listesi.
- **Bağlam:** Ollama usage `partial: True` (önbellek öneki sayılmaz), oran yalnızca büyüyerek öğrenilir, düşük sayı önbellek isabeti sayılır. `Run.anchor` (model, tahmin, gerçek) ile `real_of(est)`; sınırlar etkin orana (eff) göre. Düşünme metni canlı sayaçtan ve çıktı sayısından düşülür. Kırpma/özetten sonra yerelde hâlâ sığmıyorsa `_grow_local_window(need=...)` ve `ai_note_ctx_grown_conv`.
- **Canlı yanıt:** `closeMarkdown` (açık fence, `**`, `*`, `` ` ``, `~~`, yarım bağlantı); `LiveNote thought` (Brain ikonu, `.note-thought` iki satır); `lastSentence` artık sarmalayıcıları atıyor.
- **RAM koruması:** `llm/memguard.py`:
  - `kv_per_token` (GGUF model_info) ve `safe_window` (psutil boş RAM + yüklü modeller − 3 GB pay − ağırlık) / (KV × paralel × KV türü).
  - `router.context_info` local max/current'ı keser ve `ram` döndürür.
  - `execute` ağırlık sığmazsa `no_memory` hatası verir; paralel > 1 ise not ekler.
  - `watchdog` (main lifespan `_ram_guard`): %8 altında boştaki, %4 altında çalışan Ollama modelini boşaltır ve `model/memory` bildirimini yayınlar.
  - `OLLAMA_NUM_PARALLEL` varsayılanı 1; arayüzde onay ve uyarı (TR/EN).
- **Stok hızlandırma:**
  - `stock.find` virgülle ayrılmış konuları paralel arar (`_find_one`).
  - `_english` sorguyu çevirir; `_score` başlık ve etiketlere göre sıralar; `_simpler` kısaltılmış yedek sorguları dener.
  - Konu başına 30 sn `wait_for` sınırı.
  - `data/stock_cache` (`_from_cache` / `_to_cache`).
- **Döngü koruması:** `_loop_cut`: son 4000 karakterde aynı cümle 4 kez veya daha fazla geçerse akış `break` ile kesilir. Akış `stream.aclose()` ile kapatılır; `ai_note_loop` notu eklenir.
- **Sızıntı:** web_screenshot etiketinde file:// yerine dosya adı; shot `missing file: <göreli>` döner.
- **Değişiklik kartı:** `lib/changes.js` (`opsByFile`, `fileCounts`, `liveFiles`); write_file artık diff, added ve removed taşır; ChangesCard yerinde inceleme (modal yok: akordeon, gruplar, arama, toplam/işlem işlem); LiveChanges aynı kartı `live` ile kullanır; `photo` adım türü; `MIDCALL_STALL=120` (akış ortasında tıkanmada kurtar ve devam et); `_run_jobs` yazmadan sonra bakışı bekletir.
- **Görsel:** `describe_for` görsel model sohbet modeliyle aynı olsa da çalışır.
- **Medya:**
  - `tools/media_inspect.py`, `inspect_media` aracı.
    - Görsel: EXIF, palet, parlaklık, Laplacian netlik, Haar yüz, `docread.ocr_images`.
    - Video: ffprobe, sahne anahtar kareleri, `_sheet`, kare OCR'ı, `describe_for("")`, whisper.
  - Ekli resimler için görsel model yoksa yerel inceleme yapılır.
  - `tools/speech.py`: `speech_to_text` (faster-whisper, .srt/.txt) ve `text_to_speech` (edge-tts, parçalı mp3).
  - `media` grubu ve RULE_TOPICS media genişletildi.
- **Yerel yalın mod:**
  - `router.native_tools` yerelde False döner (profil "native" ile açılır).
  - `LOCAL_DEFAULT_CTX` 16K.
  - `_budget` yerelde en fazla %65.
  - `LOCAL_HISTORY=12`.
  - Taşmada büyütmeden önce `_summarize_progress` çalışır.
- **Devre kesici:**
  - `BUSY_CODES` ve `_busy_alternative` (sıra: fallback_model → havuz → `<sağlayıcı>:auto`, yerel model asla).
  - Geçiş, ikinci meşgul yanıtta ya da `run.stalls >= 2` olunca yapılır; ilk yeniden deneme 5 sn.
  - Görev başında `usage_cooldown` kontrol edilir; meşgul soğuması 90 sn.
  - `MIDCALL_STALL=75`.
- **Ses stüdyosu ve medya kartları:**
  - `/api/sessions/{sid}/tts-file` dosyayı yeniden üretir ve mesaj meta'sındaki `tts.voice` alanını günceller.
  - `OutputGallery`: `MediaCard` (audio/video oynatıcı) ve `VoicePicker` (`/api/tts` ile canlı önizleme).
  - `workspace.OUTPUT_EXTS` ses ve video uzantılarını içerir.
- **Transkript:** `speech.table` (Zaman | Metin); `media_inspect` aynı whisper'ı kullanır.
- **Görsel:** RAM'e sığan küçük yerel Ollama görsel modelleri son aday; renk adları; OpenCV `<5`.
- **RAM koruması 2:**
  - `memguard.commit_free` (GetPerformanceInfo) ve `free_memory`; bekçi 2 sn'de bir, %12/%6 eşikleri; whisper boşaltılır.
  - `threads()` = fiziksel çekirdek − 1, Ollama `num_thread` olarak gönderilir.
  - `KEEP_ALIVE` 10 dk.
- **Akış performansı:**
  - Düşünme adımı en fazla 4 kez/sn gönderilir (`think_at`).
  - `StreamSplitter` `_scan` ile kapanış etiketini kaldığı yerden arar.
  - `PREP_NAME` yalnızca ilk 600 karakterde aranır.
- **Tek çağrı ve duruş:**
  - Kurtarma notu kalanı tek çağrıda ister; `write_file` tanımında parçalama sınırı 40K; SPLIT_HINT en fazla iki parça (25K).
  - `stalled` kodu: native araçla çalışan model metin protokolüne geçer (`silent_writer`); `run.stalls` sayılır.
  - Etiket: `step_retry_stalled` / `cd_stalled`.
  - Append ve kurtarma adımları added/diff taşır.
  - `stock._photo_name`: ilk görsel eksiz kaydedilir.
  - shot eksik dosyada en yakın eşleşmeyi önerir (difflib).
- **Fark görünümü:** `OpDiff`, birden çok işlemde varsayılan görünüm "ops"; "Kod editöründe aç" `openFile(path, true)` çağırır; VoicePicker güncel sesi kullanır.
- **Görsel üretimi ve yetenekler:**
  - `generate_image` (Pollinations FLUX) media ve design gruplarında; `tools/imagegen.py`: token varsa logosuz üretim, `save` görseli yazar; test uç noktası `/api/media/test`.
  - Media sözcükleri genişletildi; media isteği bilgi sorusu (salt okuma) sayılmaz.
  - `_run_tool`, açılmamış grubun aracını grubu açarak çalıştırır (`run.restricted` değilse).
  - Ekler `attachments/` altına kopyalanır.
  - `lastSentence` ~160 karakter ve yazılmakta olan cümleyi gösterir; düşünme satırı en fazla 3 satır.
  - İzin düğmesi `md` altında yalnızca ikon.
- **Atomik yazma:** `config.atomic_write` (settings/secrets). VERSION mavi ekranda NUL olmuştu, düzeltildi.
- **Tarama:** pyflakes temiz (ölü `target` ve gereksiz `global` kaldırıldı); vite build başarılı.

## Proje Durumu — v0.10.5
- **Gerçek token verisi:** `usage` (Ollama prompt_eval_count, OpenAI include_usage, Anthropic input_tokens, Gemini usageMetadata). Model başına oran `_learn_ratio` ile `data/ctx_ratio.json`'a yazılır. Kırpma/özet sınırları bu oranla gerçek token birimine çevrilir. Görev başı sıkıştırmada `LAST_REAL` (sohbetin son gerçek istem boyutu) kullanılır.
- **Taşma:** providers BODY_PATTERNS'e "exceeds the available context size" eklendi. NATIVE_REJECT yalnızca araçla ilgili 400'lerde metin protokolüne geçer. OVERFLOW_SIZES gerçek boyutu okur. `_grow_local_window` pencereyi en az 16K'ya çıkarır ve model olayıyla arayüzü günceller.
- **Görsel model:** `visual.describe_for` (görmeyen modelde web_screenshot / browser_screenshot betimlemesi). `router.supports_images` önce profil, sonra API önbelleği, en son ada bakar.
- **Ayar denetimi:** Ollama `streaming`, Anthropic/Gemini "her zaman akışlı", sıkıştırma eşiği %40-95, cloud_fallback açıklaması.

- **Hız ve katmanlı istem:**
  - SYSTEM_CORE (kimlik + davranış) ve CAPABILITIES (yetenek haritası) sabit kısımdır.
  - RULE_TOPICS (install, media, markdown) `rule_topics` ile görev başına bir kez seçilir; SCREENSHOT_RULE ayrıca eklenir.
  - ENV_SECTION + hostinfo istemin sonuna taşındı. Beceriler ad ve başlıkla listelenir.
  - BROWSER_WORDS'ten URL ve "ekran görüntüsü al" çıkarıldı.
  - Ölçüm: 9.1K → 4.5K token; yerel görev 433 → 180 sn.
- **Takılma:** `_heartbeat` keep-alive ping'lerinde sessizlik saatini sıfırlamaz (evren'de 6 dk takılma giderildi).
- **Görsel:** `visual.describe_for` adayları ölçülen hıza göre sıralar, uyarlamalı süre sınırıyla sırayla dener; aynı anda tek istek (yarışan istek yok); hızlar vision_speed.json'da tutulur, VISION_NAMES önceliklidir, 180 kelimelik betimleme 3,5-4 sn sürer.
- **Koordinasyon:** `whole_calls` (sonda tek parça gelen büyük çağrı → kalıcı metin protokolü), `_call_open` (tamamlanmış çağrı korumayı kapatmaz), toplu iş kuralı + todo ilk adımlarla, `lane="side"` + `_MAIN_ACTIVE` (yan işler ana istekle çakışmaz).
- **Yan işler:** `router.side_model`; yerel modelde başlık bulut modeline gider ya da model çağrılmaz. `browser_screenshot` about:blank'ta hata verir.

## Proje Durumu — v0.10.4
- **Ayarlar:** tüm model seçicilerde yetenek ikonları; yedek ve profil modelinde yetenek kartı; tüm sayısal alanlar kaydırıcı + sayı kutusu (RangeField, logaritmik ölçek, otomatiğe dön).
- **Senkron:** /api/models/health her 5 sn (gizli sekmede durur): yerel sunucu açılıp kapanınca model listesi ve hata durumu güncellenir; ayar dosyası değişince ayarlar yeniden okunur; Test başarılıysa önbellek temizlenir.
- **Yerel çalışma ayarları:** llm/local_runtime.py (Ollama ortam değişkenleri: Windows HKCU\Environment + WM_SETTINGCHANGE, macOS launchctl, Linux data/ollama_env.json; yeniden başlatma; LM Studio REST /api/v1/models/load veya lms --gpu/--ttl).
- **MCP:** mcp_add aracı (mcp_setup grubu); Windows .cmd boşluklu yol düzeltmesi; npm + GitHub + PyPI sunucularıyla uçtan uca test.
- **Araç zinciri:** toolchain.py (static-ffmpeg yedeği, composer.phar + SHA-256, php.ini/PHPRC, data/bin ve NODE_PATH); install.bat winget, install.sh brew/apt/dnf/pacman.
- **Beceriler:** site-test, remote-server, social-media, ads-manager, graphics, mcp-servers, packages, code-review.
- **Sıradaki:** zaman çizelgeli video düzenleyici, görsel üretimi, stok servisleri, isteğe bağlı Docker (WSL2) sandbox.

## Mimari ve Klasör Yapısı
- `/backend` (FastAPI, Process Manager, LLM Router, Agents)
- `/frontend` (React, Vite, Monaco, i18n)
- `/agents` (Planner, Coder, Debugger, Tester)
- `/skills` (Markdown skill tanımları)
- `/languages` (tr.json, en.json)
- `/chat/<sohbet kimliği>/` (projesiz her sohbetin çalışma klasörü: dosyalar, indirilenler, docs/ altında üretilen belgeler)
- `/chat/<sohbet kimliği>/.session/` (gizli oturum kaydı: session.json, messages.jsonl, summary.md, PROJECT_STATE.md, uploads/, scripts/)
- `/chat/projects/` (klasör seçilmeden oluşturulan projeler); `workspace/` v0.10.3'te kaldırıldı (ilk açılışta otomatik taşınır)
- `/tanitim` (GitHub README TR/EN, ekran görüntüleri, banner, R10 BBCode ve HTML tanıtım)

## Tamamlanan Özellikler (Done)
- [x] install.bat / run.bat / requirements.txt (Mevcut)
- [x] Python 3.12 & Node 26 uyumu
- [x] LLM Router (Ollama, LM Studio, OpenAI, Anthropic, Evren API)
- [x] Background Process Manager (Asyncio, WebSocket Log akışı)
- [x] Monaco Editor Entegrasyonu
- [x] i18n (tr/en) ve Otomatik Çeviri

## Devam Eden / Planlanan Görevler (TODO)
- [x] Multi-Agent Swarm Mimarisi (Ajanların birbiriyle chatleşmesi)
- [x] Self-Debugging Loop (Traceback yakalama ve otomatik düzeltme)
- [x] Görsel Geri Bildirim (Playwright + Base64 vision model)
- [x] Git Otomasyonu ve Zaman Makinesi (Smart Rollback)
- [x] Ofis Belge Üretimi (PDF, Word, Excel, PPT)
- [x] v0.6: kesintisiz orkestrasyon, canlı yapılacaklar listesi, otomatik yetenek algılama, belge önizleme, çizim ekranı

### Yol haritası (revize, öncelik sırasıyla)
- [x] Kısmi dosya düzenleme aracı (`edit_file`) + proje içi kod arama (`search_code`) + `read_file` satır aralığı
- [x] Resim görüntüleyici, uygulama içi tarayıcı, geçici sağlayıcı hatalarında yeniden deneme, sabit sistem istemi (önbellek)
- [x] Sembol haritası (regex: fonksiyon/sınıf/metot, `symbols` aracı, proje sohbetinde kod haritası)
- [x] Çoklu model: kota dolunca otomatik geçiş, 5 saatlik/haftalık kota takibi, ajan başına model, `ask_model`; yerel modeller havuza girmez
- [x] Tree-sitter söz dizimi ağacı: kesin tanımlar, `impact` etki analizi (gramerler ilk kullanımda iner; yoksa regex)
- [x] MCP istemcisi: stdio + Streamable HTTP, Ayarlar > MCP, `mcp` aracı, tokenlar secrets.json'da
- [x] Proje hafızası: proje başına AIIQ.md kuralları, genel kurallar, `remember` aracı
- [x] Rehber/Ayarlar/Hakkında sayfaları geniş ekrana göre büyütüldü
- [x] Onaydan önce diff görünümü (onay kartında yeni dosya / düzenleme / üzerine yazma / silme farkı)
- [x] Model profilleri: model başına düşünme, görsel girdi, akış, araç çağrı biçimi, sıcaklık, en fazla çıktı (Ayarlar > Modeller)
- [x] v0.10.0: belge motoru yeniden yazıldı (docs_gen.py: Markdown/HTML -> ortak HTML; Chromium+KaTeX PDF/HTML, python-docx, python-pptx iki sütun, openpyxl; ReportLab+DejaVu yedek), make_doc source=/theme/landscape
- [x] v0.10.0: Ayarlar > Güvenlik: stream_timeout / first_token_timeout / local_stream_timeout / provider_retries, paralel çalışma, sınırsız adım ve hata ayıklama
- [x] v0.10.0: run_state.json kontrol noktası, açılışta yarıda kalan görev kurtarma, resume_note; aynı sohbette çift görev engeli (409)
- [x] v0.10.0: agents/intents.json (14+ dil), SSE keep-alive, akış ortası hata sınıflandırma, kesilen araç çağrısı algılama, write_file append ve tekrar yazma koruması, sızıntı kalıpları
- [x] v0.10.0: sağlayıcı rpm hız sınırı (NVIDIA 40), hesap bakiyesi (OpenRouter/DeepSeek/EVREN), gerçek "Şimdi dene", Nemotron 3 1M bağlam; harita/arama API anahtarı geç bağlama hatası düzeltildi
- [x] v0.10.1: söz/duyuru koruması (is_promise), görsel istendi-belgede yok koruması, resim doğrulama, rakam kanıt denetimi (ctx.evidence), XML alan adlı okuma, belge kaynağı .doc-sources/
- [x] v0.10.1: HTML bileşenleri (kpis, bars, callout, badge, cols) + DOCX/PPTX için görselleştirme, çalışırken yönlendirme (run.steer), devamda araç sonuçları (results), model başlığı (title_auto), canlı süre ve hazırlık aşaması
- [x] v0.10.1: havuz seçimi (sağlayıcı TPM, sağlayıcı dağıtımı, aşama bazlı rezervasyon), etiket protokollü ekip üyeleri, hız sınırında anında model geçişi, ortak görevlerin kapanması
- [x] v0.10.2: kopmada kısmi dosya kurtarma (_salvage, partial_call.json, save_partial), sessiz sağlayıcıda metin protokolüne geçiş, read_file tekrar okuma önbelleği ve base64 kırpma, make_doc ile todo ilerletme, farklı dosyalara paralel yazma
- [x] v0.10.2: HTML utf-8 meta + önizleme charset, JS hata denetimi (js_check), joker yol çipi yok, DOCX kapak/başlık/sayfa x/y, PPTX bölüm bandı, VERSION + set_version.py, görsel model betimleme, dil senkronu, yedek model kapsamı, adım penceresi (60)
- [x] v0.10.2 canlı test: web_screenshot PDF A4 sayfa, looks_python (shell'siz Python kodu), todo'da sonraki madde önceki açık maddeyi kapatır
- [x] v0.10.3: fenced_commands (kod bloğundaki komutu çalıştır), code_nudges sınırı, tools/verify.py (ikili biçime metin yazma engeli + komut çıktısı denetimi), unresolved (başarısız adımı bitti sayma), ffmpeg -y, tam erişimde onaysız silme/riskli komut, VideoPlayer.jsx
- [x] v0.10.3: _own_site (Tam erişimde adı verilen sitede şifre/onaysız düğme; kart hariç), CAPTCHA devrinde görünür pencere + çözülünce otomatik devam (CAPTCHA_STATE_JS), file:// %20 düzeltmesi
- [x] v0.10.3: DISMISS_JS + AGENT.dismiss_popups (her sitede modal/çerez bandı kapatma, çerezde hep Reddet, şifre/kart pencereleri hariç), ayar browser.dismiss_popups
- [x] v0.10.3: workspace/ kaldırıldı -> chat/<id>/ (+ .session/), chat/projects/, workspace.migrate_layout (ilk açılışta taşıma, DB proje yolları), yeni sohbet Dosyalar boş durumu
- [x] v0.10.3: kept_answers (yönlendirmede cevap korunur), biten göreve gelen mesaj -> otomatik takip görevi (skip_user_msg/steer_parts), SILENT_TOOL_LIMIT=75 + kalıcı stream_tools.json, store started yarışı, SteerMessage/steer adım tasarımı, hostinfo.os_line + ortam/yetenek özeti
- [x] v0.10.3: router._Slots (bulut sağlayıcı başına eşzamanlılık kuyruğu, meşgul/429 sonrası 5 dk seri), providers_default concurrency/free_rpm (Ollama Cloud 1, DeepSeek 8, Mistral rpm60/2, SambaNova rpm20, OpenRouter free_rpm20, HF 2, Cerebras 2, evren 3), ayar kartında Eşzamanlı istek
- [x] v0.10.4: model seçicilerde yetenek ikonları, RangeField kaydırıcıları, /api/models/health canlı senkron, Ollama/LM Studio çalışma ayarları, mcp_add + Windows npx düzeltmesi, toolchain (static-ffmpeg, composer, php.ini), install.bat/install.sh araç kurulumu, 8 yeni beceri
- [x] v0.10.5: gerçek usage verisiyle bağlam (oran kaydı, LAST_REAL), Ollama taşma tanıma + pencere büyütme, görsel model ekran görüntüsünde, ayar denetimi
- [ ] İsteğe bağlı Docker (WSL2) sandbox
- [ ] Tam zaman çizelgeli video düzenleyici (ffmpeg, faster-whisper altyazı)
- [ ] Güçlü resim üretimi (Pollinations + anahtarlı servisler, format/ölçü algılama)
- [ ] Stok resim/video servisleri (ücretsiz + ücretli, ücretlide onay)
- [x] Paralel ajan takımları (`team` aracı, bulut havuzu) ve canlı görev panosu
- [x] Sesli yanıt (tarayıcı konuşma sentezi, otomatik okuma) ve sesli komut modu (gönder/durdur/onayla/reddet)
- [x] Takım üyeleri arası mesajlaşma ve ortak görev listesi (team_message / team_tasks)
- [x] Anthropic: araçlarla genişletilmiş düşünme (imzalı düşünme blokları korunur)
- [x] Etkin dil her yerde: düşünme/not/plan/takım raporu; uygulama metinleri languages/*.json `ai_*` anahtarlarından
- [x] Çaba ayarı: API verisinden gerçek seviyeler, yoksa talimatla
- [x] Dar ekran düzeni (container query, kenar çubuğu 1024px altında katman)
- [x] v0.8: web sayfası ekran görüntüsü aracı (`web_screenshot`, sohbette küçük resim + görüntüleyici, görmeyen modele sayfa metni)
- [x] v0.8: sohbet geneli dosya/klasör bırakma alanı, eklenen resme çizim/yazı düzenleyici (orijinal çözünürlük)
- [x] v0.8: edge-tts doğal sesler (kadın/erkek, dile göre ayrı seçim), emoji/sembol okunmaz, tarayıcı sesi yedek
- [x] v0.8: 13 profesyonel skill/ajan, `tools:` ile token tasarruflu araç seti, `save_catalog` (skill/ajan üretici)
- [x] v0.8: en son mesaja in düğmesi, 360 px mesaj kutusu düzeni, otomatik düzen denetimi (sıfır bulgu)
- [x] v0.8: varsayılanda yalnız Ollama açık; anahtar kaydedilince sağlayıcı açılır; her portta çalışır (origin kontrolü)
- [x] v0.8.1: gerçek token sayımı (gömülü tokenizer, araç tanımları dahil), canlı bağlam sayacı, yapılan adımları koruyan sıkıştırma
- [x] v0.8.1: PowerShell 5.1 uyumu (&&/||, rm -rf, del, kalıcı cd, gerçek çıkış kodu), not görünümü, ekip çağrısı birleştirme, döngü kilidi
- [x] v0.9.0: sohbet cevabı doğrudan sohbete (reply_mode), kimlik soruları sohbet sayılır, araç adını etiket yapan zayıf model çağrıları (<research .../>, <run>..</run>) çalışır, resim düzenleyicide el/boşluk/orta tuş ile kaydırma ve imlece yakınlaştırma
- [x] v0.8.1: Retry-After, bağlam aşımı kurtarma, takılan bulut isteği kesme, okumadan cevap kilidi, NVIDIA NIM ve Cloudflare Workers AI sağlayıcıları (hata kodları eşlendi)
- [x] v0.8.5: sızıntısız akış (thinking/reasoning/lone </think>/harmony, GLM ve harmony araç çağrıları, düşünce içi çağrı, boş cevap tekrarı), araç çıktısında anahtar maskeleme + secrets.json koruması, sohbet başına çalışma klasörü, okunur adım ayrıntıları (ham JSON yok)
- [x] v0.8.5: tokenizer ile kategori bazlı bağlam, önbellekli istem/Cloudflare parça kullanımı düzeltmesi, halka-kart senkronu (canlı değer + çalışan model), çift ölçekleme ve sıkıştırma sonrası sayaç düzeltmesi, artımlı canlı sayım, takım üyesi bağlam/token, Gemini düşünce imzası
- [x] v0.8.5: eylem kayıtlı ve dil uyumlu halüsinasyonsuz sıkıştırma; model bilgisi önbelleği (arka planda yenileme), iş parçacığında klasör/istem; araştırmada site çeşitliliği, kısa sayfa eleme, süre sınırı, gereksiz tarayıcı render'ı yok, arşiv hatası düzeltmesi
- [x] v0.8.6: dinamik araç grupları + need_tools, küçük pencerede kısa araç tanımları, araca göre kural bölümleri, sıkıştırma döngüsü düzeltmesi (sabit kısım payı, histerezis, gerçek kazançta adım), Ollama 'No user query found' = bağlam aşımı
- [x] v0.8.6: arka plan tarayıcısı yeni headless + tam profil (UA, dil, ekran), çökme kurtarma ve iki çökmede engel, görünür pencere görev sonunda kapanır, 'Hızlı okuyucu' seçeneği, Kayıtlı oturumlar kartı yeniden tasarım
- [x] v0.8.7: bekleme/rate limit hatası sohbette anında (geri sayım), TPM 413 sınırına sığdırma, ajan çağrısı teslim notu, çoklu ajan (@a @b), YAML tools listesi, güncel PATH, gerçek winget/indirme kuralları, hata sonrası web araması, Start-Process URL notu, shell=python komut satırı düzeltmesi, canlı not/düşünce görünümü, komut detayı, md -> Monaco, sağlayıcı önekli model seçici
- [x] v0.8.8: canlı görev tek sabit alanda (titreme/sızıntı görüntüsü yok), eylem kaydı yankısı gizli, 'çalıştır' isteğinde yalnız kod basılırsa gerçekten çalıştırma, görev sonunda yapılacaklar tamamlanır
- [x] v0.8.9: ajan sunucuları: stop kuralı + start hatırlatması, görev sonrası süreli otomatik kapatma (ayar, geri sayım, yeni görevde duraklatma), run ile sunucu -> arka plan, durdurulan görevin komutu kapanır, açılışta sahipsiz süreç temizliği

## Önemli Kararlar ve Notlar
- **Güvenlik:** PowerShell komutları çalıştırılırken "Tam Yetki" modunda dahi akıllı güvenlik filtresi kullanılacak.
- **VRAM Yönetimi:** 30B/35B modeller yüklenirken FFmpeg gibi arka plan işlemleri otomatik duraklatılacak veya model unload mekanizması devreye girecek.
- **Anti-Bot:** Bot korumaları aşılmaz; engellenen site raporlanır, model başka kaynağa yönelir.
- **Token Tasarrufu:** Ajanlar arası iletişimde gereksiz context şişirilmesi engellenecek, sadece "diff" (fark) ve "traceback" gönderilecek.

## Sıradaki Adım
Önerilen sıradaki işler (değer sırasıyla):
1. Depoda otomatik test paketi (sahte model sunucusu + bu turdaki 27 uçtan uca denetim) ve CI çalıştırması.
2. `agents/orchestrator.py` (3.500 satır) modüllere bölünsün: istem, bağlam, süreklilik, denetimler, görev döngüsü.
3. Adım ayrıntıları ve büyük diff'ler mesaj satırının dışında saklansın (arayüzde gerektiğinde yükleme), sohbetlerde SQLite FTS araması.
4. Model başına okuma hızı ve hata oranı Ayarlar > Modeller'de gösterilsin; havuzdaki en hızlı model otomatik seçilsin.
5. LM Studio: Ollama'daki gibi KV tahmini ve pencere küçültme (bugün koruma yalnızca Ollama modellerini yeniden boyutlandırıyor).
6. İsteğe bağlı Docker (WSL2) sanal ortamı, zaman çizelgeli video düzenleyici, güçlü görsel üretimi, stok servisleri.
