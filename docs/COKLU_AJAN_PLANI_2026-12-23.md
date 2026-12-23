# Çoklu ajan ve çoklu model planı (2026-12-23, v1.7.3)

Soru: Ajanlar aynı anda, ortak bilgiyle ve kendi deneyimiyle nasıl çalışır; hangi model hangi işi ne kadar iyi yapmış nasıl ölçülür ve iş buna göre nasıl dağıtılır?

İşaretler: `[x]` kanıtla kapandı, `[~]` kısmen doğrulandı, `[ ]` açık.

## 1. Ruflo incelemesi

Ruflo (eski adı Claude Flow), Claude Code ve Codex'in üstüne eklenen bir düzenleme katmanı. GitHub'da yaklaşık 85 bin yıldızı var, MIT lisanslı.

**Alınacak fikirler**
- Döngü: hatırla, çalış, değerlendir, sakla, sonraki işte kullan.
- İşi yapan ile denetleyen aynı ajan olmasın.
- Kısa ve ortak bir görev listesi; görevler birbirine bağlanabilsin.
- Jeton ve maliyet takibi.

**Alınmayacaklar ve nedeni**
- Yüzden fazla ajan, 48 eklenti, vektör veritabanı, "sinir ağı" eğitimi. Kullanıcıların kod incelemeleri (1375 ve 1425 numaralı konular) bazı araçların iş yapmadan "başarılı" yanıtı verdiğini, bazı ölçümlerin uydurma olduğunu yazdı. Geliştirici bir bölümünü sonradan düzelttiğini açıkladı. Bunlar kullanıcı raporudur, kodu biz çalıştırıp doğrulamadık.
- Bizim ölçümümüz bu yüzden yalnız gerçekten olmuş şeylerden (araç sonucu, test, sağlayıcının jeton sayısı) oluşur.

**Araştırmalar**
- [MAST](https://arxiv.org/abs/2503.13657): Çoklu ajan sistemlerinin kazancı çoğu zaman küçük. Hatalar üç yerde toplanıyor: kurulum, ajanların birbirinden habersiz olması, sonucun denetlenmemesi.
- [ACE](https://arxiv.org/abs/2510.04618): Deneyim özetlenip yeniden yazılınca ayrıntı kayboluyor; küçük maddeler halinde eklenmeli.
- [ReasoningBank](https://arxiv.org/abs/2509.25140): Yalnız başarıdan değil, hatadan da ders çıkarılmalı.
- [Kara tahta mimarisi](https://arxiv.org/abs/2507.01701): Ortak tahtayı gören ajanlar daha az jetonla daha iyi sonuç veriyor.
- [BaRP](https://arxiv.org/abs/2510.07429): Model seçimi, kullandıkça öğrenen bir karar olarak kurulmalı.
- [Claude Code ajan ekipleri](https://code.claude.com/docs/en/agent-teams): Biten görev, ona bağlı görevi kendisi açıyor. Aynı dosyaya dokunan ya da sıralı işlerde tek ajan daha iyi.

## 2. Bizde olan ve eksik olan

| Konu | Bugün | Eksik |
|---|---|---|
| Aynı anda çalışma | 6 üyeye kadar; bulut modelleri, Codex, Claude Code, Antigravity | Aşama bitmeden sonraki başlamıyor, en yavaş üye herkesi bekletiyor |
| Ortak bilgi | Mesaj, görev listesi, başlangıçta kod haritası | Üye, ekip arkadaşının çalışırken yazdığı dosyayı görmüyor |
| Hafıza | Sohbetin ve projenin belleği | Role ait deneyim yok; dış programlar ders bırakamıyor |
| Ölçüm | Ana model ve `ask_model` iş türüne göre ölçülüyor | **Ekip üyeleri hiç ölçülmüyor** |
| Dağıtım | Etiket ve genel hata oranı | İş türüne göre başarı kullanılmıyor |
| Denetim | Lider kontrol eder | Liderin düzelttiği iş, üyenin başarısı sayılıyor |

## 3. Maddeler

- [x] Bulgu 347: Ekip üyelerinin işi ölçülmüyor.
  - Çözüm: Her üye bitince model, iş türü, süre, jeton, hız ve sonuç kaydedilir (bulut, yerel ve dış program aynı).
  - Kabul: Gerçek bir ekip görevinden sonra Ayarlar'daki tabloda her üyenin işi görünür.
  - Kanıt: iki gerçek görevde 7 üyenin hepsi (NVIDIA, Codex, Claude Code) iş türü, süre ve jetonla kaydedildi; tabloda görünüyor.
- [x] Bulgu 348: İş dağıtımı, modelin o iş türündeki başarısına bakmıyor.
  - Çözüm: Her model ve iş türü için 0–100 not. Az denenmiş model orta nottan başlar, denendikçe gerçek değerine yaklaşır. Havuz seçimi ve planlayıcı/kodcu/hata ayıklayıcı/testçi rolleri bu nota göre yapılır.
  - Kabul: Kodda iyi, araştırmada zayıf bir model kod işine seçilir, araştırmaya seçilmez.
  - Kanıt: kodda 85, araştırmada 18 notlu model kod işine seçildi, araştırmaya öteki seçildi (yanıtı yazılmış modellerle deneme).
- [x] Bulgu 349: Üyenin yaptığı iş sonradan bozuk çıkarsa kayıtta başarılı kalıyor.
  - Çözüm: Görev bitince geriye bakılır. Lider üyenin dosyasını değiştirdiyse "düzeltildi", görevin testleri geçtiyse "doğrulandı" sayılır; not buna göre değişir.
  - Kabul: İki durum da kayıtta doğru görünür.
  - Kanıt: gerçek görevlerde testler geçince üyeler "doğrulandı" oldu; "düzeltildi" yanıtı yazılmış modellerle denendi.
- [x] Bulgu 350: Ajanların kendi deneyimi yok.
  - Çözüm: Her rolün projede kısa bir deneyim defteri olur. Maddeler iki yoldan gelir: üyenin bıraktığı ders ve uygulamanın gördüğü "bu komut hata verdi, şu çalıştı" çifti. Sonraki işte ilgili maddeler verilir; işe yarayan yükselir, zarar veren silinir.
  - Sınır: Defter projeye ya da projesiz sohbete aittir, başka projeye geçmez (kullanıcının 2026-12-21 kararı).
  - Kabul: İlk görevde öğrenilen, aynı projedeki yeni bir sohbette üyeye gider ve sayacı işler.
  - Kanıt: ilk sohbette Claude Code'un bıraktığı ders, aynı projedeki ikinci sohbette test üyesine verildi ve sayacı 1 oldu.
- [x] Bulgu 351: Aynı anda çalışan üyeler birbirinin yazdığını görmüyor.
  - Çözüm: Bir üye dosya yazınca ötekiler sonraki adımda dosya adını ve içindeki tanımları görür. Başkasının dosyasını değiştiren üyeye söylenir.
  - Kabul: İkinci üye, birincinin işlev adını dosyayı baştan okumadan doğru kullanır.
  - Kanıt: yavaş üye, çalışırken "db wrote db.py: open_db(path, wal=True)" satırını aldı (yanıtı yazılmış modellerle); gerçek görevlerde 4 ve 3 dosya birbirine uydu, 22 ve 43 test geçti.
- [x] Bulgu 352: Bir aşamadaki en yavaş üye, onunla ilgisi olmayanları da bekletiyor.
  - Çözüm: Parça, beklediği parçaları adıyla yazar (`after`). Onlar biter bitmez başlar. Beklediği parça başarısız olursa başlamaz ve nedeni yazılır. `stage` eskisi gibi çalışır.
  - Kabul: Hızlı parçaya bağlı üye, yavaş parça sürerken başlar.
  - Kanıt: bağlı parça 1,9 saniyede başladı, ilgisiz yavaş parça 4,7 saniyeye kadar sürdü; başarısız parçayı bekleyen başlamadı.
- [x] Bulgu 353: Codex, Claude Code ve Antigravity üyeleri ekip planını, proje kurallarını ve rolünü almıyor, ders bırakamıyor.
  - Çözüm: Aynı bilgiler onlara da gider; yanıtın sonundaki `LESSON:` satırı deftere yazılır.
  - Kanıt: gerçek görevde Codex ve Claude Code ders bıraktı, planı ve önceki dersleri aldı.
- [x] Bulgu 354: Lider, kimin neyi iyi yaptığını bilmeden iş dağıtıyor.
  - Çözüm: Çoklu ajan modunda her üyenin ölçülmüş notu lidere kısa olarak verilir.
  - Kanıt: lider talimatında her üyenin notu var; gerçek görevde türü ve beklediği parçaları kendisi yazdı.
- [x] Bulgu 355: Ekip penceresinde modellerin notu görünmüyor.
  - Çözüm: Her üyenin notu, en iyi olduğu iş ve hızı; "Önerilen ekip" düğmesi. Görev panosunda iş türü, jeton ve süre; toplam jeton.
  - Kanıt: masaüstü ve telefon genişliğinde bakıldı, konsol hatası yok; "Önerilen ekip" 5 üyeden 3'ünü seçti.
- [x] Bulgu 356: Ajan dosyaları ekip sisteminden habersiz.
  - Çözüm: Her ajana iş türü (`kind`) eklenir, not ve model seçimi buna bağlanır. Kendi işini denetlemeyen bir `reviewer` ajanı eklenir. Testçi üye sunucu başlatabilir. Bozuk cümleler ve eksik araçlar düzeltilir.
  - Kanıt: 12 ajan dosyası denetimden geçiyor, araç adları kayıttakilerle aynı.
- [x] Bulgu 357: Beceriler ekip çalışmasını anlatmıyor.
  - Çözüm: İşi bölme, ortak adları baştan yazma ve sonucu denetleme için `teamwork` becerisi. Araç listesi yazmayan üç beceri (`git`, `webapp`, `web-design`) denetlendi: araçlar metinden okunuyor, ek listeye gerek yok.
  - Kanıt: 31 beceri denetimden geçiyor.
- [x] Bulgu 358: Yerel model lider olunca ekip kurabilmeli.
  - Kural: Yerel modeller RAM ve VRAM yüzünden havuza alınmaz. Yerel model ana modelken bulut modellerini ve dış programları çağırabilir.
  - Kanıt: Yerel GLM 4.7 (Ollama) lider oldu, onayla iki parçayı NVIDIA'daki iki modele verdi, dosyaları okudu ve denetimi kendisi de çalıştırdı.
- [x] Bulgu 359: Claude Code ekip üyesi olunca komut çalıştıramıyor (gerçek denemede çıktı: 22 testi yazdı, çalıştıramadı).
  - Çözüm: Kendi kabuğu bilerek kapalı. Yerine uygulamanın `run`, `start`, `process` ve `stop` araçları verilir; her komut uygulamanın onay kurallarından geçer.
  - Kabul: Gerçek denemede testi yazan üye onu kendisi çalıştırır.
  - Kanıt: ikinci gerçek görevde Claude Code 21 testini kendisi çalıştırdı, hepsi geçti.
- [x] Bulgu 360: Üye ilk dosyasını yazarken kart uzun süre "0 adım" gösteriyor, takılmış gibi duruyor.
  - Çözüm: Kartta o an düşündüğü ya da yazdığı görünür.
  - Kanıt: gerçek görevde kart, ilk adımdan önce "Düşünüyor" gösterdi.
- [x] Bulgu 361: Bir üye dakikalarca yalnız düşünüp bütün ekibi bekletebiliyor. Hiçbir şey yapmadan susarsa da "bitti" sayılıyor.
  - Neden: Ana görevdeki düşünme sınırı (30.000 karakter) üyelerde yok.
  - Çözüm: Aynı sınır üyelere de konur. Üye düşündüğünün özüyle, düşünme kapalı olarak işe yönlendirilir; yine yapmazsa parça başka modele geçer. Boş biten tur bir kez uyarılır.
  - Kanıt: yanıtı yazılmış modellerle: bir kez düşünen işine döndü, hiç iş yapmayanın parçası başka modele geçti, boş biten tur sürdü.
- [x] Bulgu 362: Ajan deneyiminde iki kusur (ikinci gerçek görevde çıktı).
  - Eskimiş ders silinmiyor: üye "bu not artık geçerli değil" dedi, ders yine puan aldı. Çözüm: Dersler numarasıyla verilir, üye yanlış olanı `OUTDATED: numara` ile kaldırır.
  - Türü yazılmayan parçanın dersi "genel" bölümüne düşüyor, kod yazan sonraki üye onu görmüyor. Çözüm: Tür, işin kendisinden (dosyalar, araçlar) bulunur; türü belli olmayan parça bütün derslerden ilgili olanları alır.
  - Kanıt: yanıtı yazılmış modellerle: eskimiş ders silindi, genel ders kod işine de gitti.
- [x] Bulgu 363: Yerel lider ekibi yanlış kuruyor: üyelerin adı "agent" ve "kind" oldu, görev yazısı model adıydı (yerel GLM ile gerçek denemede çıktı).
  - Neden: Anahtar ve değerle araç çağıran modellere `members` listesinin içindeki alanlar hiç anlatılmıyordu. Model düz alan gönderdi, uygulama her alanı ayrı üye saydı. Görevsiz tek parçada tür ve bağımlılık da düşüyordu.
  - Çözüm: Liste içindeki alanlar kısa olarak yazılır (bütün araçlar için). Alan adları üye sayılmaz, eksik çağrı doğru örnekle geri döner.
  - Kanıt: aynı görev yeniden denendi; iki parça doğru ad ve görevle kuruldu, ikincisi birincisini bekledi.

## 4. Bilerek yapılmayanlar

- Her üye için ek bir "ders çıkar" çağrısı: jeton harcar, zayıf model uydurur. Dersler işin içinden gelir.
- Oylama ve uzlaşma algoritmaları: aynı işi birkaç kez yaptırır, kazancı ölçülmedi.
- Yerel model yanında ikinci yerel model: bilgisayarı dondurabilir.
- İstekteki kelimeye bakıp kendiliğinden ekip kurmak: karar modelin ve kullanıcınındır.
