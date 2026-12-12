# KV önbellek ve hızlı okuma planı (2026-12-10)

Amaç: Yerel modelde (CPU) asıl zaman kaybı olan **prefill'i** (geçmişin her seferinde yeniden okunmasını) azaltmak.
Sıralama, okuma hızına göre üç katmandır:

1. **Hiç okumamak:** KV zaten RAM'de (Ollama prefix cache).
2. **Windows dosya önbelleği:** Yakın zamanda okunan ya da yazılan dosya RAM'den gelir.
3. **NVMe'den tek parça sıralı okuma:** KV'yi diske yazıp geri yüklemek.

Durum (2026-12-10): **Katman 1 uygulandı**, ek olarak 1.6 (adımlı geçmiş penceresi) ve 1.7 (yerel araç listesi). Canlı test RAM yüzünden yapılamadı, Katman 3 uygulanmadı. Ayrıntılar: [KV_ONBELLEK_UYGULAMA_2026-12-10.md](KV_ONBELLEK_UYGULAMA_2026-12-10.md)

---

## 0. Ölçümler (bu bilgisayar, 2026-12-10)

Ölçüm `FILE_FLAG_NO_BUFFERING` ile, yani Windows önbelleğini atlayarak yapıldı. 4 GB rastgele (sıkışmaz) veri kullanıldı.

| Disk | Sürücü | Sıralı okuma 64 KB blok | 1 MB blok | 8 MB blok | Rastgele 4 KB | Önbellekten (RAM) |
|---|---|---|---|---|---|---|
| KIOXIA Exceria Pro (NVMe) | C:, D: | 0,94 GB/s | 3,37 GB/s | **5,58 GB/s** | 42 MB/s | 7,3 GB/s* |
| EZCOOL S280 (SATA SSD) | **E: (proje + data/)** | 0,37 GB/s | 0,53 GB/s | 0,53 GB/s | 22 MB/s | 7,1 GB/s* |
| WD HDD | F: | ölçülmedi | | | | |

\* Python'un tek iş parçacıklı kopyalama sınırı. RAM gerçekte daha hızlı (2×16 GB DDR5-6000).

Çıkarımlar:
- **1 GB KV:** NVMe'den 8 MB blokla yaklaşık 0,18 sn, SATA'dan 1,9 sn, Windows önbelleğinden yaklaşık 0,14 sn sürer. Üçü de CPU'da prefill'den (dakikalar) kat kat hızlı.
- **Blok boyutu belirleyici:** NVMe'de 64 KB blok 8 MB bloktan 6 kat yavaş. Rastgele küçük okumalar ise işe yaramaz.
- **Disk seçimi:** Proje ve `data/` SATA diskte (E:). KV arşivi **E:'ye konmamalı**, en hızlı diske gitmeli.
- Ollama ayarları zaten yerinde: `OLLAMA_MODELS=D:\OllamaModels` (NVMe), `FLASH_ATTENTION=1`, `KV_CACHE_TYPE=q8_0`, `NUM_PARALLEL=1`, `CONTEXT_LENGTH=16384`, sunucu `KEEP_ALIVE=30m`.

---

## 1. Katman 1: Hiç okumamak (Ollama prefix cache)

Mevcut durum iyi düşünülmüş: Sabit kısım önde, araç sırası korunuyor, başlık çağrısı yan modele gidiyor, yerel modelde ara özet yapılmıyor ve sistem istemi görev boyunca değişmiyor. Kalan açıklar şunlar:

- [ ] **Sorun 1.1: Her yeni görevde tüm geçmiş baştan okunuyor.**
  `_system_prompt` (prompting.py:169) **görev başına** yeniden kuruluyor ve sonuna değişken bloklar ekleniyor: tarih/saat (30 dakikada bir), dosya ağacı, kod haritası, ledger, bellek notları, plan, aktif skill, konuya göre kurallar, "Already open" ve dil kuralı. Bu blokların hepsi sistem mesajının **içinde** ve sohbet geçmişi sistem mesajından **sonra** geliyor. Ollama yalnızca baştan itibaren aynı kalan kısmı yeniden kullanabiliyor. Bu yüzden kuyrukta tek bir bayt değişse bile önceki turların **tamamı** yeniden prefill ediliyor. Ajan dosya yazdıkça dosya ağacı ve ledger her görevde değişiyor, yani pratikte her görevde bu oluyor.
  **Çözüm:** İstemi ikiye ayır.
  - (a) **Sabit sistem mesajı:** Kimlik, kurallar, yetenek haritası, çekirdek araçlar, ajanlar, skill listesi ve kullanıcı kuralları. Sohbet boyunca bayt bayt aynı kalır.
  - (b) **"Görev bağlamı" bloğu:** Tarih, ortam, dosya ağacı, kod haritası, ledger, bellek, plan, aktif skill, konu kuralları ve dil kuralı. Bu blok geçmişin **sonuna**, yeni kullanıcı mesajının hemen önüne (ya da başına) eklenir ve sonraki turlarda **tekrar gönderilmez**. Geçmiş kayıtlara yazılmaz, yalnızca o görevin isteğinde bulunur.

  Kazanç: İkinci görevden itibaren önbellekten gelen kısım "sabit sistem + önceki tüm turlar" olur. Yeniden okunan kısım yalnız yeni blok ve yeni mesajdır (birkaç yüz ile birkaç bin token). Bulut sağlayıcıların prompt cache'i (DeepSeek, OpenAI, Anthropic) de aynı şekilde kazanır.
  Risk: Bazı modeller sistem mesajı dışındaki kurallara daha az uyar. Dil kuralı ve görev bağlamı zaten en sonda olacağı için etkisi artabilir. A/B ile ölçülmeli (bkz. 1.5).

- [ ] **Sorun 1.2: Saat bilgisi önbelleği bozuyor.**
  `_task_clock` 30 dakikada bir değişiyor. 1.1 yapılmazsa bile tek başına yarım saatte bir tüm geçmişi yeniden okutuyor.
  **Çözüm:** 1.1 ile birlikte (b) bloğuna taşınır. Sabit kısma yalnızca saat dilimi kalabilir.

- [ ] **Sorun 1.3: `keep_alive` 10 dakika.**
  İstekte gönderilen `keep_alive` (`local_profile.keep_alive = "10m"`, applied=False), sunucudaki 30 dakikalık değeri eziyor. Kullanıcı 10 dakika okuyup düşündükten sonra yazınca model boşaltılmış oluyor ve **yükleme + tüm geçmişin prefill'i** baştan yapılıyor.
  **Çözüm:** Sohbet açıkken ve memguard RAM'i rahat görüyorsa `keep_alive` 30 dakika olsun (ya da kullanıcı ayarı). RAM sıkışınca bugünkü davranış korunur. Genel kural geçerli: kullanımdaki model kapatılmaz.

- [ ] **Sorun 1.4: Tek slot üzerinde yan çağrılar.**
  `NUM_PARALLEL=1` olduğunda aynı yerel modele giden her farklı istek sohbetin KV'sini siler. Örnekler: geçmiş sıkıştırma (history.py:451), takım çağrısında aynı yerel modelin kullanılması, aynı modelle iki sohbet arasında geçiş. Başlık ve ara özet bu sorunu zaten önlüyor.
  **Çözüm:** Yerel ana modelin bir görevi sürerken yan işler `side_model` varsa ona, yoksa görev sonuna kuyruklansın. İki sohbet arasında gidip gelme sorununun asıl çözümü Katman 3.

- [ ] **Sorun 1.5: Önbellek isabetinin görünmemesi.**
  `cached_tokens` / `fresh_tokens` turn kaydına zaten yazılıyor (streaming.py:442). Ancak hangi değişikliğin önbelleği bozduğu görünmüyor.
  **Çözüm:** Trace'e her görevin ilk turunda "önbellek oranı" ve "önbellek neden kırıldı" bilgisi eklenir. Neden, sabit sistem mesajının hash'i ve geçmişin hash'i önceki görevle karşılaştırılarak bulunur. Eval'e "3 görevlik sohbet, 2. ve 3. görevde önbellek oranı ≥ %80" kabul testi eklenir.

**Kabul ölçütü:** Aynı sohbette 2. ve sonraki görevlerin ilk turunda `fresh_tokens`, (b) bloğu + yeni mesaj kadar olmalı, yani tüm geçmiş kadar olmamalı. İlk token gecikmesi en az yarıya inmeli. Mağaza ve çeviri testlerinde puan düşmemeli.

---

## 2. Katman 2: Windows dosya önbelleği

- [ ] **Sorun 2.1: Model yeniden yüklemesi her seferinde diskten.**
  Ollama CPU modelini tamamen RAM'e okuyor (mmap kapalı). Boşaltılan modelin dosyası Windows'un bekleme (standby) önbelleğinde kalabilir, ama büyük modelde (≥ 20 GB / 32 GB RAM) bu önbellek hızla siliniyor.
  **Çözüm:** Önce ölçülecek. `load_duration` soğuk (önbellek boş) ve sıcak (hemen tekrar) iki kez kaydedilir. Fark küçükse iş yapılmaz, yükleme süresi zaten disk dışındaki adımlardan geliyordur. Fark büyükse (a) sohbet açılınca modeli önceden yüklemek (`activate` zaten var) yeterli olur. (b) Kullanıcının kullanmadığı modelleri boşaltırken dosyaları önbellekten atmak için ayrıca bir şey yapılmaz, Windows bunu kendisi yönetir.

- [ ] **Sorun 2.2: Katman 3 dosyaları için önbellek kullanımı.**
  Yeni yazılan KV dosyası Windows önbelleğinde kalır. Kısa sürede geri dönülürse geri yükleme ~0,14 sn/GB, yani diskten bile hızlıdır.
  **Çözüm:** KV dosyaları normal (tamponlu) G/Ç ile yazılır ve okunur. `NO_BUFFERING` **kullanılmaz**, çünkü sık dönülen sohbette önbellek kazancını kaybettirir. Ayrıca bir RAM disk ya da ek önbellek katmanı **yapılmaz**, Windows bunu zaten yapıyor.

---

## 3. Katman 3: NVMe'den KV kaydet / geri yükle

Ollama'da KV kaydetme veya geri yükleme API'si **yok**. Bu katman için llama.cpp'nin kendi sunucusu (`llama-server`) gerekiyor. Sunucu `--slot-save-path` ile başlatılırsa `POST /slots/{id}?action=save|restore` uçları KV'yi dosyaya yazar ve geri okur. Uygulamada bu sağlayıcı şu an yok (`slot` / `llama-server` araması boş döndü).

- [ ] **Sorun 3.1: llama.cpp sunucusu desteklenmiyor.**
  **Çözüm:** `llama-server` OpenAI uyumlu bir yerel sağlayıcı olarak eklenir. GGUF dosyaları `D:\OllamaModels\blobs` içinden doğrudan kullanılabilir, yani yeniden indirme gerekmez (Ollama manifest'inden blob yolu okunur). Ayarlar Ollama profiliyle aynı tutulur: `-fa on`, `--cache-type-k/v q8_0`, `-c` model başına sabit, `-t` fiziksel çekirdek, `--slot-save-path <hızlı disk>`. Kurulum MSI'sız olmalı (installer.py düzeni). Ollama ve LM Studio'nun yerini almaz, isteğe bağlı bir seçenek olarak eklenir.

- [ ] **Sorun 3.2: KV arşivinin nereye yazılacağı.**
  **Çözüm:** İlk kullanımda adaylar arasında bu planda kullanılan ölçüm küçük ölçekte (256 MB, 8 MB blok) çalıştırılır. Adaylar: `data/` diski, model diski ve kullanıcının seçtiği klasör. En hızlısı seçilir ve sonuç `data/` altına kaydedilir. Bu bilgisayarda seçilecek disk D: (NVMe), E: değil. Seçim Ayarlar'dan değiştirilebilir. Ölçüm makineye özgü olduğu için kural geneldir, sabit bir yol yazılmaz.

- [ ] **Sorun 3.3: Ne zaman kaydedip ne zaman yükleneceği.**
  **Çözüm:**
  - **Kaydet:** Görev bitince değil. Kullanıcı başka sohbete geçince, model boşaltılmadan önce (`keep_alive` dolmadan ya da memguard boşaltmadan önce) ve uygulama kapanırken kaydedilir. Böylece SSD'ye her turda GB'larca yazılmaz.
  - **Yükle:** Sohbet açılınca, kullanıcı daha yazarken arka planda yüklenir. Dosya, sohbet kimliği + model + `num_ctx` + KV türü + sabit sistem hash'i ile adlandırılır. Herhangi biri değişmişse dosya geçersizdir ve normal prefill yapılır. Bu yüzden 1.1 ön şarttır: sabit sistem mesajı değişirse KV dosyası işe yaramaz.
  - **Silme:** Sohbet silinince dosyası da silinir. Toplam boyut için bir üst sınır olur (ör. 20 GB) ve en eski dosya önce silinir.

- [ ] **Sorun 3.4: Dosya boyutu ve kalite.**
  KV boyutu = `kv_per_token × doldurulan token`. Bu hesap memguard'da zaten var, yalnız dolu kısım yazılır. q8_0 ile 16K bağlam orta boy modelde yaklaşık 0,5–1 GB tutar, yani NVMe'de 0,1–0,2 sn. Ek sıkıştırma (zstd/lz4) yapılmaz, çünkü KV verisi iyi sıkışmıyor ve CPU'ya yük bindiriyor.

**Kabul ölçütü:** Aynı yerel modelle A ve B sohbetleri arasında gidip gelirken dönüşteki ilk token gecikmesi en fazla birkaç saniye olmalı (bugün geçmiş uzunluğuna göre dakikalar). Geri yüklenen ve sıfırdan prefill edilen yanıtlar aynı tohumla eşleşmeli (deterministik test).

---

## Önerilen sıra

1. **1.5 ölçüm:** Önce bugünkü önbellek oranı görünür hale getirilir.
2. **1.1 + 1.2:** İstem bölme işi. En büyük kazanç burada ve tüm sağlayıcılara yarar.
3. **1.3 + 1.4:** Küçük işler.
4. **2.1 ölçümü:** Sonuca göre yapılacak bir şey var mı karar verilir.
5. **Katman 3 (3.1 → 3.4):** Ayrı bir sürüm olarak, 1.1 bittikten sonra.

Her adımdan sonra EVREN auto ve yerel modelde (GLM / Cyber Coder) çeviri, mağaza ve uzun sohbet testleri çalıştırılır, ardından trace'lerdeki `fresh_tokens` / `cached_tokens` karşılaştırılır.
