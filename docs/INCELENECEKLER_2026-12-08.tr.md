# Yeniden test sonrası açık işler — 8 Aralık 2026

[English](INCELENECEKLER_2026-12-08.md) · Önceki rapor: [BUYUK_TEST_2026-12-08.tr.md](BUYUK_TEST_2026-12-08.tr.md)

Bu dosya P1–P9 planı uygulandıktan sonra hâlâ incelenmesi gerekenleri listeler. Plan uygulandıktan sonra her modelin düşen görevleri yeniden koşuldu. Bulguların tamamı ve plan önceki rapordadır.

## 1. Yeniden test nasıl bitti

- EVREN auto, Nemotron 3 Ultra 550B ve Nemotron 3.5 Super 120B düşen görevlerini ve Playwright MCP görevini tamamladı.
- Cyber Coder (yerel, CPU) research, eshop ve browser_nav görevlerini koştu. Ardından testi kullanıcı bitirdi. Bu modelde agent_team, wf_video, factory ve mcp_playwright koşmadı. Koşu rapordan önce durdurulduğu için izleri de kaydedilmedi.
- Durdurmadan sonra tüm test süreçleri PID ile kapatıldı. Geçici test klasörlerinde kalan 363 anahtar kopyası (`secrets.json`) silindi. Açık süreç kalmadı.

| Model | Tam geçen | Hâlâ düşen |
|---|---|---|
| EVREN auto | documents, skill_flowchart, file_calc, eshop | multi_file, storefront, todo_project, browser_nav, agent_tester, agent_team, wf_news, wf_table, factory, mcp_playwright |
| 550B | research, agent_team, mcp_playwright | factory |
| 120B | wf_table, mcp_playwright | eshop (bütçe), agent_team, wf_news, factory |
| Cyber Coder | research | eshop (zaman aşımı), browser_nav |

## 2. Yeniden test sırasında düzeltilenler (canlı denetim gerekli)

Bu uygulama hataları yeniden test izlerinde bulundu ve testleriyle birlikte düzeltildi (`tests/test_big_test_fixes.py`, 31 test). Henüz gerçek bir modelle koşulmadılar.

- **R1 Tek fence satırına yazılan araç çağrısı çalışmıyordu.** EVREN ```` ```tool name="read_file" path="calc.py"``` ```` yazdı. Tur, bu metin cevap sayılarak bitti (agent_tester 3 sn'de 0/1). `extract_inline_calls` bu biçimi artık okuyor.
- **R2 Model zaten bağlı olan Playwright MCP'yi kurmaya çalıştı.** EVREN arama yaptı ve uydurma bir npm paketi ekledi (mcp_playwright 0/3). `mcp_search` ve `mcp_add` artık sunucunun bağlı olduğunu söylüyor ve browser_* araçlarını adıyla veriyor. `mcp_search` ayrıca `service=` ve `name=` adlarını da kabul ediyor.
- **R3 Sessiz kalan ekip üyesi akışı görevi 20 dakika tuttu.** 120B'de ikinci team çağrısı üyeleri başlattı. Görev 1200 sn'de iptal edilene kadar hiçbir olay gelmedi. Üye akışı artık olay gelmeyince 240 sn sonra durur (yerel modelde 900 sn). Bir kez daha denenir, sonra o parça bir iletiyle başarısız olur.
- **R4 Fazladan bir kapanış parantezi olan iş akışı taslağı reddediliyordu.** 120B wf_news, HTTP 422 "Extra data" ile bitti. `draft_json` artık hiçbir açılışla eşleşmeyen kapanışları atıyor ve eksik kapanışları ekliyor.

## 3. İncelenecekler

### 3.1 Uygulama

- **I1 App Factory'nin süresi hâlâ yetmiyor (B19 çözülmedi).** 550B'de 45 dk sonunda zaman aşımı oldu. `docs/SECURITY.md` ve `README.md` yazılmadı, 2 aşama açık kaldı. 120B bütçeyle bitti ve 1 aşama açık kaldı. EVREN 289 sn'de bütçeyle bitti; 8 aşamanın 8'i de açıktı. Aşama saati notu yetmiyor. Her aşamanın kendi süre payı olmalı ve belge aşaması süre bitmeden koşmalı.
- **I2 Birkaç saniyede "bütçe" ile biten görevler.** EVREN'de browser_nav 13 sn'de, multi_file 42 sn'de, storefront 127 sn'de "budget" durumuyla bitti. Hangi sınırın kapattığına bakılmalı. Adaylar `task_budget`, açık uyarı ve orkestratördeki yeni `closed_by` eşlemesi.
- **I3 Tarayıcı görevi tarayıcısız cevaplanıyor.** EVREN yalnız `browser_check` kullandı. "1000 kitap" yazdı (gerçek sayı 11). Hiç navigate veya click adımı yapmadı. Cyber Coder 15 dk'da 0 tarayıcı adımı yaptı. Sayfadan alınan bir sayı veya fiyat, o sayfada bir navigate veya snapshot adımı gerektirmeli.
- **I4 Görevin testleri olmadan "testler geçti" deniyor.** todo_project'te EVREN dosyaları `kutuphane/` yerine proje köküne yazdı, tek komut koştu ve işin bittiğini söyledi. Teslim denetimi, istekte adı geçen yollarla yazılan dosyaları karşılaştırmalı.
- **I5 Ekip görevi team aracı olmadan bitiyor.** EVREN agent_team'de raporu kendisi yazdı (0 team çağrısı). 120B'nin ilk team çağrısında aracın kabul etmediği bir üye biçimi vardı ve bu argümanlar izde yok. Reddedilen argümanlar ize yazılmalı ve o biçim kabul edilmeli.
- **I6 Bulut modellerin iş akışı taslakları geçerli JSON değil.** EVREN wf_table'da "Expecting ',' delimiter" hatası verdi. Yerel modeller zaten JSON kipi alıyor. Destekleyen bulut sağlayıcılarda sağlayıcının JSON yanıt biçimi kullanılmalı.
- **I7 Yerel model hızı.** Cyber Coder eshop'un tüm denetimlerini geçti ama 30 dk'yı aştı. research 10 dk sürdü. Sürenin nereye gittiği ölçülmeli: istem okuma, düşünme, araç sonuçları.
- **I8 Durdurulan koşunun izleri kayboluyor.** Koşucu izleri yalnız son raporla birlikte yazıyor, bu yüzden durdurulan bir koşudan incelenecek bir şey kalmıyor. Her görevin izi o görev bitince yazılmalı.

### 3.2 Model davranışı (uygulama değişikliği planlanmadı)

- EVREN multi_file: eski ad `pricing.py` içinde kaldı ve gizli testler düştü.
- EVREN storefront: sepet toplamı yanlıştı (50 yerine 2) ve yenilemede kayboldu.
- EVREN wf_news: özet kaynak URL'lerini vermedi.

## 4. Sonraki adımlar

1. R1–R4 düzeltmeleri, onları ortaya çıkaran görevlerde EVREN ve 120B ile koşulsun: agent_tester, mcp_playwright, agent_team ve wf_news.
2. I1–I8, `eval/reports/20261208-193844`, `20261208-203143` ve `20261208-211109` izlerinden incelensin.
3. Cyber Coder'ın kalan görevleri (agent_team, wf_video, factory, mcp_playwright), uzun bir yerel koşuya vakit olduğunda koşulsun.

## 5. I1–I8 düzeltmeleri (canlı test yapılmadı)

Kullanıcı düzeltmeleri yeni test koşusu olmadan istedi. Her düzeltmenin birim testi `tests/test_big_test_fixes.py` içindedir (37 test). Tam test paketi geçiyor (1018).

- **I1** Bir App Factory aşaması payının iki katını aştığında uygulama sıradaki aşamayı başlatır. Pay bulut modelde 12 dk, yerel modelde 25 dk. Uzun süren aşama listenin sonunda açık kalır ve kullanıcı `ai_note_stage_moved` notunu görür. EVREN'in factory koşusu süre yüzünden değil, eskimiş bir tıklamadaki döngü koruması yüzünden bitmişti.
- **I2** Başkasının sitesindeki (books.toscrape.com) hata artık görevin açık hatası sayılmıyor (`guards.page_state`). Diğer kısa "bütçe" bitişleri (multi_file, storefront) gerçekten açık kalan hatalardı: düşen testler ve yanlış sepet.
- **I3** Bir web adresi verip sayfanın kullanılmasını (aç, tıkla, gezin) isteyen istekte hiç sayfa adımı yapılmadıysa model bir kez geri gönderilir. Yalnız `browser_check` yeterli sayılmaz (`checks.method_gap`).
- **I4** İstek bir klasörde kurmayı söylediğinde ("kutuphane/ klasöründe … yaz"), sonraki cümlelerde sayılan dosyalar o klasörde beklenir. Türkçe ekler de okunur (`models.py'de`). Mevcut teslim denetimi, başka yere yazılan dosyaları adıyla bildirir.
- **I5** Ajan ekibi isteyen bir istekte team aracı hiç çağrılmadıysa model bir kez geri gönderilir. team aracı daha fazla biçim kabul eder: başlık→görev eşlemesi, "Başlık: görev" metinleri, Python biçiminde liste ve metin olarak gönderilmiş liste. Reddedilen çağrı neyi aldığını yazar, böylece iz bunu saklar.
- **I6** İş akışı taslakları, destekleyen bulut sunucularından JSON kipini ister (`response_format`). Sunucu listesi `providers.JSON_MODE_HOSTS` içindedir.
- **I7** Sistem istemindeki istek süre sınırı notu her turun hızıyla hesaplanıyordu. Bu yüzden istem her turda değişiyor ve istem önbelleği hiç kullanılamıyordu. Artık görev başına bir kez hesaplanıyor. Cyber Coder'ın süresinin çoğu, istemin CPU'da okunmasına gidiyor (eshop: tur başına yaklaşık 94 sn). Bağlam sıkıştırması da istemin yeniden okunmasına yol açmaya devam ediyor.
- **I8** Değerlendirme koşucusu rapor klasörünü başta oluşturuyor. Her görevin izini ve `partial.json` dosyasını o görev biter bitmez yazıyor.
