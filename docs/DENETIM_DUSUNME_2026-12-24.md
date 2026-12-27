# Düşünme seviyesi denetimi (24 Aralık 2026)

Soru: üyeler neden dakikalarca düşünüyor, düşünme seviyesi seçimi gerçekten modele ulaşıyor mu? Ana sohbet, takım, ofis, otomasyon, MCP, yerel ve bulut modeller ile kodlama ajanları (Codex, Claude Code, Antigravity) denetlendi.

**Yöntem:** her sağlayıcı için on ayrı seçimle (otomatik, kapalı, düşük, orta, yüksek, en yüksek, yan çağrı ve üç birleşim) uygulamanın göndereceği gerçek istek ağa çıkmadan yakalandı. Sağlayıcının kendi belgesiyle karşılaştırıldı. Kodlama ajanlarında komut satırı okundu. Hız, gerçek modellerle ölçüldü.

## Neden yavaştı

Nemotron 3.5 Super 120B seviye seçilmeyince en yüksekte düşünüyordu. Aynı tek dosyalık iş, uygulama olmadan da aynı sürüyordu:

| Model | Seviye | Süre | Düşünme (karakter) |
|---|---|---|---|
| Nemotron 3.5 Super 120B | yüksek (eski varsayılan) | 26–30 sn | 3240–3681 |
| | orta (yeni varsayılan) | 12–14 sn | 1064–1226 |
| | kapalı | 7–9 sn | 0 |
| DeepSeek v4.1 Flash | otomatik | 39 sn | 3433 |
| | orta | 55 sn | 3083 |
| | düşük | 27 sn | 361 |
| GLM 5.3 (EVREN) | otomatik (en yüksek, eski varsayılan) | 332 sn | 14166 |
| | yüksek (yeni varsayılan) | 54 sn | 63 |

Her satır bir ya da iki ölçümdür; servis yoğunluğu süreyi değiştirir.

Aynı ekip işi (Sayı Tahmin sayfası, üç üye, boş klasör):

| Koşu | Can | Deniz | Toplam |
|---|---|---|---|
| Önce | 231 sn | 270 sn | 619 sn |

## Bulgular

- [x] **515. Otomatik seviye en yüksek demekti:** Nemotron ailesi artık orta, GLM 5.3 yüksek seviyede çalışır. Menüde "Bu modelde: Orta" yazar.
- [x] **516. Modelde olmayan seviye sessizce düşüyordu:** en yakın seviyeye çevrilir.
- [x] **517. Kapalıyken seviye seçmek işe yaramıyordu:** seviye seçince düşünme açılır, kapatınca seçilen seviye gönderilmez. Kişiye verilen seviye modelin genel ayarından önce gelir.
- [x] **518. Düşünmesiz yan çağrılar yine düşünüyordu:** Ollama, Gemini, OpenRouter ve OpenAI'a kapatma isteği hiç gitmiyordu. Başlık, özet ve anlık cevapları etkiliyordu.
- [x] **519. Kabul edilmeyen istek:** Claude Opus 5.6, Sonnet 5.6 ve Gemini 3 düşünmeyi kapatamaz; belgelerine göre "kapat" isteği hata döner. Artık en düşük seviye gider.
- [x] **520. Seviye alanı olan sağlayıcıya yalnız metin gidiyordu:** Z.ai, Kimi, DeepSeek, Mistral ve xAI artık kendi alanlarını alır. OpenRouter'da her modelin kendi seviye listesi okunur.
- [x] **521. Süre sınırı yalnız karakterle ölçülüyordu:** yavaş bulut modeli ana sohbette dakikalarca düşünebiliyordu. 150 saniyeden sonra o ana kadarki düşüncesiyle işe geçer. Yüksek seviyeyi siz seçtiyseniz bu sınır yoktur.
- [x] **522. Kodlama ajanlarında seçim kayboluyordu:** sohbette seçtiğiniz seviye takımda, yan çağrılarda ve otomasyonda kullanılmıyordu. Tek kural: önce o iş için istenen, sonra modelin ayarı, sonra programın ayarı.
- [x] **523. Ofiste ve otomasyonda seçim yoktu:** müdüre, her üyeye ve yapay zekâ adımına seviye alanı eklendi. MCP'de `ask_model`, `ask_models`, `team` ve `external_agent` seviye alır.
- [x] **524. Üyeye çelişen iki talimat gidiyordu:** biri "raporun işi bitirir", öteki "listede bitti işaretle" diyordu; Deniz bunu 34 saniye düşündü. Artık tek yol var: rapor.
- [x] **525. Gereksiz mesaj ve reddedilen deneme dosyası:** üyeye, istekte zaten yazanı tekrar mesaj atmaması söylenir. Klasör dışına yazma reddi artık nereye yazılacağını söyler.
- [x] **526. Arapçada adım satırı bitişikti:** fiil ile dosya adı arasında boşluk var.

Bulgu 512–514 ve 527–533 ofise aittir: [SANAL_OFIS_PLANI_2026-12-24.md](SANAL_OFIS_PLANI_2026-12-24.md).

## Sağlayıcı sağlayıcı sonuç

| Nerede | Kapatma | Seviyeler |
|---|---|---|
| NVIDIA, EVREN | Modelin şablonundaki anahtar; GLM 5.3 en düşükte | Modelin kendi seviyeleri |
| OpenAI | Destekleyende `none`, ötekilerde en düşük | `reasoning_effort` |
| Anthropic | Opus 5.5+, Sonnet 5.6+ ve Fable'da en düşük | `output_config.effort` |
| Gemini | 2.5 Flash kapanır, 3 ve sonrası en düşükte | `reasoning_effort` ya da `thinkingLevel` |
| OpenRouter | Modelin listesine göre | Modelin listesindekiler |
| Z.ai, Kimi, DeepSeek, Mistral, xAI, Groq, Cerebras | Modele göre | Sağlayıcının kendi alanı |
| Ollama | `think: false` | Ollama'nın bildirdiği seviyeler |
| LM Studio, llama.cpp, Colibri | Programın bildirdiği anahtar | Modelin şablonundakiler |
| Codex, Claude Code, Antigravity | Kapatılamaz, en düşük seviye | Programın listesi |
| Alanı bilinmeyen sağlayıcı | Kısa düşünmesi yazıyla istenir | Yazıyla iletilir |

Claude Code'da düşünmeyi tümüyle kapatan bir yol bulunamadı: `MAX_THINKING_TOKENS=0` ile de düşündü. Bu yüzden orada "Kapalı" seçeneği yoktur.

## Doğrulanmayan

- Gerçek istek yalnız NVIDIA, EVREN ve Claude Code'da gönderildi. Öteki sağlayıcılar için hesap yok; alanlar belgelerine göre yazıldı ve gönderilecek istek denetlendi.
- llama.cpp ve Colibri istekleri yakalanamadı: denenen modelin dosyası bu bilgisayarda yok. Ortak kodları NVIDIA ve EVREN ile aynıdır.
- Kapalı olduğu için Ollama'nın kendi seviye listesi okunamadı.

Belgeler: [OpenAI](https://developers.openai.com/api/docs/guides/deployment-checklist), [Anthropic](https://platform.claude.com/docs/en/build-with-claude/thinking/reference/configuration), [Gemini](https://ai.google.dev/gemini-api/docs/openai), [OpenRouter](https://openrouter.ai/docs/guides/best-practices/reasoning-tokens), [Z.ai](https://docs.z.ai/guides/capabilities/thinking), [Kimi](https://platform.kimi.ai/docs/guide/use-reasoning-effort), [DeepSeek](https://api-docs.deepseek.com/guides/thinking_mode/), [Mistral](https://docs.mistral.ai/studio/conversations/reasoning), [xAI](https://docs.x.ai/docs/guides/reasoning), [Groq](https://console.groq.com/docs/reasoning), [Ollama](https://docs.ollama.com/capabilities/thinking).
