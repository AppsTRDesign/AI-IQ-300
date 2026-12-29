# AI IQ 300 nasıl çalışır

> [English](WORKFLOW.md) · [README](../README.tr.md) · [Proje durumu](PROJECT_STATE.tr.md)

İlk kelimeden bitmiş ve denetlenmiş işe: kim ister, kim çalışır, neyle çalışır ve bir şey ters gidince ne olur.

| Neyi merak ediyorsunuz? | Bölüm |
|---|---|
| sistemde neler var | [1. Sistemin tamamı](#1-sistemin-tamamı) |
| bir mesaja ne olur | [2. Bir mesajın yolu](#2-bir-mesajın-yolu) |
| işi kim yapar | [3. İşi kim yapar](#3-i̇şi-kim-yapar) |
| ekip işi nasıl bölüşür | [4. Bir ekip çalışırken](#4-bir-ekip-çalışırken) |
| sonuç nasıl denetlenir | [5. Denetim ve teslim](#5-denetim-ve-teslim) |
| durdurma, biten kota ya da hatadan sonra ne olur | [6. İşler plana göre gitmediğinde](#6-i̇şler-plana-göre-gitmediğinde) |
| bağlam nasıl küçük ve hızlı kalır | [7. Bağlam ve hız](#7-bağlam-ve-hız) |
| bütün bunlar kodda nerede | [8. Kodda nerede](#8-kodda-nerede) |

## 1. Sistemin tamamı

<p align="center"><img src="../screenshots/diagrams/system-tr.svg" alt="Kim ister, kim çalışır, neyle çalışır" width="100%"></p>

<details>
<summary><b>Aynı şema Mermaid kodu olarak</b></summary>

```mermaid
flowchart TB
  YOU["💬 <b>Siz</b><br/>sohbet · ofis · Video Stüdyosu · telefon"]
  PROG["🔌 <b>Yapay zekâ programlarınız</b><br/>Claude · Codex · Cursor · VS Code · Gemini CLI"]
  AUTO["⏰ <b>Otomasyonlar</b><br/>saatinde ya da mesajla"]
  HUB["🧠 <b>AI IQ 300</b><br/>isteği okur · çalışanı seçer · sonucu denetler · hatırlar"]
  YOU --> HUB
  PROG -- MCP --> HUB
  AUTO --> HUB
  subgraph WHO["Kim çalışır: tek başına, ekiple ya da ofiste"]
    direction LR
    LOCAL["💻 <b>Yerel modeller</b><br/>Ollama · LM Studio<br/>llama.cpp · Colibri"]
    CLOUD["☁️ <b>Bulut modeller</b><br/>29 sağlayıcı<br/>tek havuz"]
    AGENTS["⌨️ <b>Kodlama ajanları</b><br/>Codex · Claude Code<br/>Antigravity"]
    LOCAL ~~~ CLOUD ~~~ AGENTS
  end
  HUB --> WHO
  subgraph WITH["Hepsinin elinin altında"]
    direction LR
    TOOLS["🛠️ <b>71 araç</b><br/>dosya · komut · web<br/>tarayıcı · belge"]
    SKILLS["📚 <b>27 beceri · 10 rol</b><br/>kendi 101 hazır<br/>aracıyla"]
    VIDEO["🎬 <b>Video Stüdyosu</b><br/>19 şablon · 54 ses<br/>HyperFrames · Remotion"]
    CONN["🔗 <b>Bağlayıcılarınız</b><br/>GitHub · Google · Notion<br/>sosyal hesaplar"]
    PLACE["📍 <b>Komutların çalıştığı yer</b><br/>bu bilgisayar · WSL · SSH<br/>Codespaces · Dev Tunnel"]
    PHONE["📱 <b>Telefon uygulamaları</b><br/>Android Studio<br/>Xcode (Mac)"]
    TOOLS ~~~ SKILLS ~~~ VIDEO
    CONN ~~~ PLACE ~~~ PHONE
  end
  WHO --> WITH
  WITH --> DONE(["✅ Önce açılıp denetlenmiş siteler, uygulamalar, belgeler ve filmler"])
  classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef prog fill:#ede9fe,stroke:#7c3aed,color:#3b0764,stroke-width:1.5px
  classDef auto fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef hub fill:#4f46e5,stroke:#312e81,color:#ffffff,stroke-width:2px
  classDef work fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  classDef tool fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:1.5px
  class YOU you
  class PROG prog
  class AUTO auto
  class HUB hub
  class LOCAL,CLOUD,AGENTS,DONE work
  class TOOLS,SKILLS,VIDEO,CONN,PLACE,PHONE tool
  style WHO fill:#16a34a1a,stroke:#16a34a,stroke-width:1.5px
  style WITH fill:#0284c71a,stroke:#0284c7,stroke-width:1.5px
```

</details>

Uygulama sizin bilgisayarınızda çalışır. İsteyen kim olursa olsun (siz, başka bir yapay zekâ programı ya da bir otomasyon),
işi aynı modeller, araçlar ve denetimler yapar.

## 2. Bir mesajın yolu

<p align="center"><img src="../screenshots/diagrams/message-tr.svg" alt="Bir mesajın yolu" width="100%"></p>

<details>
<summary><b>Aynı şema Mermaid kodu olarak</b></summary>

```mermaid
flowchart TB
  READ["📖 <b>1 · İsteği oku</b><br/>@ajan, /yetenek, #MCP, kip ve yer hemen geçerli"]
  PICK["👥 <b>2 · Çalışanı seç</b><br/>bellek, kota, ekip ya da kodlama ajanı"]
  READ --> PICK
  subgraph LOOP["3 · Çalışma döngüsü, iş bitene kadar"]
    direction LR
    THINK["🧠 <b>Düşün ve yaz</b><br/>sohbette canlı"]
    USE["🛠️ <b>Araçları kullan</b><br/>birkaçı aynı anda"]
    CHECK["🛡️ <b>Ne olduğuna bak</b><br/>dosya, çıkış kodu, testler"]
    THINK --> USE --> CHECK
    CHECK -- "sonuç ya da tam hata" --> THINK
  end
  PICK --> LOOP
  WRITE["💬 <b>O çalışırken yazarsınız</b>"] -. "sonraki adım" .-> LOOP
  ASK["✋ <b>Onayınız</b>"] -. "riskli adımdan önce" .-> LOOP
  LOOK{"👁️ <b>4 · Aç ve bak</b><br/>kesin bir hata var mı?"}
  LOOP --> LOOK
  LOOK -- "Evet, satırıyla" --> LOOP
  LOOK -- "Hayır" --> SAVE["💾 <b>5 · Kaydet ve yanıtla</b><br/>kontrol noktası · sohbet kaydı · hafıza"]
  SAVE --> DONE(["✅ Yanıt, adımları ve dosyalar"])
  classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef prog fill:#ede9fe,stroke:#7c3aed,color:#3b0764,stroke-width:1.5px
  classDef auto fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef hub fill:#4f46e5,stroke:#312e81,color:#ffffff,stroke-width:2px
  classDef work fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  classDef tool fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:1.5px
  class READ you
  class PICK prog
  class THINK,USE,CHECK tool
  class WRITE,ASK auto
  class LOOK,SAVE,DONE work
  style LOOP fill:#0284c71a,stroke:#0284c7,stroke-width:1.5px
```

</details>

- **İsteği oku.** Kelimelerinizden yalnız yanıtın dili okunur. Hiçbir kelime araç açmaz, kural eklemez. Model her becerinin ve
  araç grubunun kısa bir satırını görür, işe gerekeni kendisi açar (`use_skill`, `need_tools`); böylece küçük ve yerel modeller
  kısa bir istem alır. Açtığınız her MCP sunucusu modele kendi açıklamasıyla gider.
- **Çalışanı seç.** Yerel model yalnız bellek yetiyorsa yüklenir. Bulut modelin kotasına önceden bakılır.
- **Çalışma döngüsü.** Model düşünür, yazar, araç çağırır; gerçekte ne olduğu ona geri döner. Çağrı biçimi sohbette hiç
  görünmez. Korumalar bitmeyen tekrarları, saçmalamayı ve içerik kaybettirecek yeniden yazımları durdurur.
- **Aç ve bak.** Yalnız söz veren, olmayan dosyayı anan ya da başarısız bir denetim bırakan yanıt gerçek hatayla geri döner.
  Bu en çok birkaç kez olur; görev her zaman bir sona ulaşır.
- **Kaydet ve yanıtla.** Sohbetin kaydı (dosyalar, komutlar, hatalar) ve hafıza yazılır; sonraki görev yapılanı bilerek başlar.

## 3. İşi kim yapar

| Yol | Ne zaman | Nasıl çalışır |
|---|---|---|
| **Tek model** | sorular, tek dosyalar, küçük değişiklikler | yerel ya da bulut, bir model döngünün tamamını yürütür |
| **Kodlama ajanı** | kendi aboneliğinizle büyük kod işleri | Codex, Claude Code ya da Antigravity kendi programında çalışır; uygulamanın tarayıcısı, belgeleri, görselleri ve becerileri ona bir köprüyle, sizin onaylarınızla ulaşır |
| **Ekip (Çoklu ajan)** | birkaç parçalı işler | müdür planlar, üyeler aynı anda çalışır, her biri kendi modeliyle |
| **Sanal ofis** | aynı ekip, adlarıyla ve görev panosuyla | iş verin, kimin ne yaptığını 3B izleyin, herkesle konuşun, takvimle planlayın |
| **Web Factory / App Factory** | tek istekten bütün bir site ya da telefon uygulaması | plandan pakete sekiz sabit aşama; ekiple 2-4. aşamalar aynı anda yazılır |
| **Otomasyon** | tekrarlanan işler | saatinde ya da bir mesajla başlar; adımları istem, araç, koşul, Google, bildirim ve ekiptir |

## 4. Bir ekip çalışırken

<p align="center"><img src="../screenshots/diagrams/team-tr.svg" alt="Bir ekip çalışırken" width="100%"></p>

<details>
<summary><b>Aynı şema Mermaid kodu olarak</b></summary>

```mermaid
flowchart TB
  LEAD["🧭 <b>Müdür planlar</b><br/>dosya kimin, ne verir, ne kullanır"]
  subgraph TEAM["Üyeler çalışır: her birinin modeli, rolü ve araçları kendine"]
    direction TB
    BACK["⚙️ <b>Arka uç</b><br/>bulut modeli"]
    PAGES["🖥️ <b>Sayfalar</b><br/>Claude Code"]
    TEXTS["📝 <b>Metinler</b><br/>başka bir bulut modeli"]
    AFTER["🔗 <b>Ötekilere ihtiyacı olan parça</b><br/>onlar biter bitmez başlar"]
    BACK --> AFTER
    PAGES --> AFTER
    TEXTS --> AFTER
  end
  LEAD --> TEAM
  TEAM --> FINAL["🛡️ <b>Müdür hepsini gözden geçirir</b><br/>çalıştırır, dener, düzeltir"]
  FINAL --> DONE(["✅ Tek, bitmiş bir proje"])
  TALK["💬 <b>Herkesle konuşabilirsiniz</b><br/>iş sürer"] -.-> TEAM
  classDef you fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef prog fill:#ede9fe,stroke:#7c3aed,color:#3b0764,stroke-width:1.5px
  classDef auto fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef hub fill:#4f46e5,stroke:#312e81,color:#ffffff,stroke-width:2px
  classDef work fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  classDef tool fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e,stroke-width:1.5px
  class LEAD prog
  class BACK,PAGES,TEXTS tool
  class AFTER you
  class FINAL,DONE work
  class TALK auto
  style TEAM fill:#0284c71a,stroke:#0284c7,stroke-width:1.5px
```

</details>

- **Dosya planı** her dosyanın kimin olduğunu, ötekilere ne verdiğini ve onlardan ne kullandığını söyler. Böylece birbirine
  bağlı parçalar aynı anda yazılabilir.
- **Üyeler birbirinin dosyalarını** yazıldıkça görür ve birbirine soru sorabilir.
- **Müdür geri göndermez, düzeltir.** Sonunda projenin tamamını çalıştırıp dener, yanlış olanı kendisi düzeltir.
- **Öğrenilen kalır.** Her parça iş türüne göre ölçülür, her rol proje için kısa dersler saklar.

## 5. Denetim ve teslim

```mermaid
flowchart TD
  T["Araç çalıştı"] --> V{"Türünün doğrulayıcısı"}
  V --> F["Dosya: diskteki içerik yazılanla aynı mı, ayrıştırılıyor mu"]
  V --> D["Belge: geri okunur, başlıklar, tablolar, sayılar, şablon"]
  V --> R["Komut: çıkış kodu, çıktıda hata, test raporu"]
  V --> G["Git, görsel, ses / video, tarayıcı, iş akışı"]
  F --> S{"Sonuç"}
  D --> S
  R --> S
  G --> S
  S -->|"PASS"| OK(["Yapılacak madde aynı adımda kapanır"])
  S -->|"PARTIAL / FAILED"| FIX["Bulgular modele gider<br/>onarılabilir mi, ne eksik"]
  S -->|"UNVERIFIED"| UN["Denetlenemedi: asla PASS sayılmaz<br/>sohbetin kaydında durur"]
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class T start
  class V,S ask
  class FIX,UN warn
  class OK ok
  class F,D,R,G step
```

- **Belgeler (make_doc).** İstek önce bir belge tanımına çevrilir: başlık, bölümler ve sıraları, sayfa, kelime ve tablo
  sayıları. Belge geçici dosyaya üretilir, geri okunup denetlenir, sonra tek bir yeniden adlandırmayla yerine konur.
  Bozuk bir üretim iyi bir dosyanın yerini almaz.
  - Kendi stili olmayan tam bir HTML sayfası şablondan geçer. Kendi tasarımı olan sayfaya dokunulmaz.
  - Kaynaktaki tablolar Word / PowerPoint'te kaybolursa `TABLES_LOST` verilir. PDF tarayıcının varsayılan yazı tipiyle
    çıkarsa `TEMPLATE_NOT_APPLIED` verilir.
- **Testler.** Bir test koşusu ancak çıktısı gerçekten çalışan testler bildirirse geçmiş sayılır. Sonuçlar komut ve
  kapsam başına tutulur. Başarısız bir test ancak onu kapsayan geçen bir koşuyla temizlenir. Geçişten sonra değişen
  dosyalar sonucu ESKİ (STALE) yapar.
- **Yapılacaklar listesi.** Üç durum var: bekliyor, sürüyor, bitti. Madde, onu teslim eden işle aynı adımda kapanır. İş
  diskteyse ve hiçbir denetim başarısız değilse unutulan işaretler sessizce kapanır.
- **Durum bloğu.** Başarısız denetim, sözdizimi hatası, eksik ya da yarım dosyayla biten bir cevaba uygulamanın kendi
  "bitmedi" bloğu eklenir.
- **Değişeni kullanan kod.** Dosya yazıldıktan sonra dil sunucuları ve derleyiciler onu çağıran koda da bakar: PHP, Python,
  JavaScript, TypeScript, Java, Kotlin, C# ve Dart. Adı değişen bir yöntem ya da eksik bir import, satırıyla söylenir.
- **Sayfalar ve ekranlar.** Yanıttan önce uygulama biten sayfaları kendisi açar, formları bir kopya üzerinde dener, gerekirse
  giriş yapar. Kesin olan yanlış modele döner; yanıt bundan önce değil, sonra gösterilir.

<a id="4-uç-durumlar"></a>

## 6. İşler plana göre gitmediğinde

Her şema kodun bugünkü davranışını izler. Mavi başlangıç, mor soru, sarı koruma, yeşil sonuçtur.

### 6.1 Görev sürerken yazarsınız

```mermaid
flowchart TD
  M(["💬 Görev sürerken yazarsınız"]) --> Q["Mesaj kuyrukta, görünür biçimde bekler"]
  Q --> T{"Kim çalışıyor?"}
  T -->|"Tek model"| O["Düşünüyorsa hemen okur,<br/>dosya ya da yanıt yazıyorsa o bitince"]
  T -->|"Ekip"| L["Müdür üyelerin yanında yanıtlar<br/>ekibin işi sürer"]
  T -->|"Codex, Claude Code"| C["Mesajı sonraki adımının<br/>sonucuyla birlikte alır"]
  O --> G(["Görev mesajınızla sürer<br/>bitmiş olan kalır"])
  L --> G
  C --> G
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class M start
  class T ask
  class G ok
  class Q,O,L,C step
```

- **Claude Code ve Codex** mesajı, resimleriyle birlikte, elindeki adım bitince aynı işin içinde alır: hiçbir şey kesilmez, bu yüzden "Hemen oku" düğmesi yoktur. Model önce o mesajın altına cevabını yazar, sonra işe devam eder. Antigravity'de **"Hemen oku"** sonraki uygulama aracını 20 saniyeye kadar bekler; tur ancak ondan sonra kesilir.
  Ekip çalışırken hiç kesilmez: müdür işin yanında yanıtlar.
- Durdur'a bastığınızda okunmamış mesaj, mesaj kutusuna geri döner.

### 6.2 Görev ortasında durdurma

```mermaid
flowchart TD
  S(["⏹ Kullanıcı Durdur'a basar"]) --> C["Model akışı iptal edilir"]
  C --> K["Hemen temizlenir:<br/>bekleyen onaylar · görünür tarayıcı ·<br/>çalışan komutlar · bu görevin sunucuları"]
  K --> R["Çalışan adımlar durduruldu olarak işaretlenir<br/>yapılan adımlar Devam için saklanır"]
  R --> L["Sohbet defteri görevi iptal edildi olarak kaydeder"]
  L --> M(["Mesaj: Durduruldu<br/>düğmeler: Devam · Bu görevin dosya değişikliklerini geri al"])
  M -->|"Devam"| RES["Devam: yapılan adımların kaydı<br/>modele gider, hiçbiri tekrarlanmaz"]
  M -->|"Geri al"| U{"Dosya hâlâ görevin<br/>bıraktığı gibi mi?"}
  U -->|"Evet"| B["Geri konur: eski içerik döner,<br/>yeni dosyalar silinir, silinenler geri gelir"]
  U -->|"Hayır, sonra değişmiş"| KEEP["Olduğu gibi bırakılır ve listelenir"]
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class S start
  class U ask
  class KEEP warn
  class M,RES,B ok
  class C,K,R,L step
```

- **Geri alınanlar:** `write_file`, `edit_file` ve `delete_file` ile değişen dosyalar. Her dosyanın görevin ilk
  değişikliğinden önceki hâli, sohbetin son 5 görevi için saklanır.
- **Geri alınmayanlar:** kabuk komutlarının yaptığı değişiklikler (derleme, `npm install`, bir betik). Projelerde
  bunları Dosyalar altındaki git zaman makinesi karşılar.
- Görevden sonra kullanıcının (ya da sonraki bir görevin) değiştirdiği dosyanın üzerine geri alma asla yazmaz.

### 6.3 İki ajan aynı dosyayı değiştirir

```mermaid
flowchart TD
  A["Ajan A app.js'i yazar"] --> V["Uygulama not eder: app.js sürüm 2, yazan A"]
  B["Ajan B (sürüm 1'i okumuştu) app.js'in tamamını yeniden yazar"] --> CHK{"B sürüm 2'yi gördü mü?"}
  V --> CHK
  CHK -->|"Hayır"| REF["Reddedilir: sen okuduktan sonra A değiştirdi<br/>yeniden oku, yalnızca kendi bölümünü değiştir"]
  REF --> RD["B: read_file, ardından edit_file"]
  RD --> LOCK
  CHK -->|"Evet"| LOCK["Dosya başına kilit: aynı anda tek yazar"]
  LOCK --> AT["Atomik değiştirme: geçici dosya, sonra takas<br/>diskteki baytlar denetlenir; uyuşmazsa eski içerik döner"]
  AT --> OK(["İki değişiklik de korunur"])
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class A start
  class CHK ask
  class REF warn
  class OK ok
  class V,B,RD,LOCK,AT step
```

- `edit_file` ve `write_file append` her zaman dosyanın kilit altındaki o anki hâline uygulanır; başka ajanın
  değişikliğini kaybettirmez.
- Tam yeniden yazım yalnızca **aynı görevin** başka bir ajanı dosyayı, bu ajan son okuduktan sonra değiştirdiyse
  reddedilir. Sohbetin sonraki bir görevi paralel yazar sayılmaz.
- Yeniden yazım üçüncü denemede geçer; böylece tamamı okunamayacak kadar büyük bir dosya çıkmaza girmez. Eski sürümü
  `.aiiq/backups` klasöründe durur.

### 6.4 Görev ortasında model değişir

```mermaid
flowchart TD
  E{"Kota bitti, sağlayıcı meşgul<br/>ya da bağlantı koptu"} -->|"Çoklu model açık, otomatik geçiş"| P["En müsait havuz modeli seçilir<br/>(görev başına en çok 3 geçiş)"]
  E -->|"Kapalı"| W["Bekle ve aynı modeli yeniden dene<br/>ya da devam ettirilebilir hatayla dur"]
  P --> H["Aynı konuşma + devir notu:<br/>yapılacaklar listesi aynen, [x] olanlar bitti"]
  H --> D["Yapılmış çağrıların kaydı<br/>+ yazılan dosyalar (diskte var)"]
  D --> G["Tekrar korumaları: aynı sonucu veren aynı çağrı<br/>yeniden çalıştırılmaz"]
  G --> CUT{"Dosya yazılırken mi koptu?"}
  CUT -->|"Evet"| SV["Yazılan kısım kaydedilir<br/>yeni model append ile devam eder"]
  CUT -->|"Hayır"| GO(["Yeni model kaldığı maddeden devam eder"])
  SV --> GO
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class E,CUT ask
  class GO ok
  class P,W,H,D,G,SV step
```

- **Yedek model** (Ayarlar > Modeller) bütün bir sohbeti devralabilir; Codex, Claude Code ya da Antigravity devam edemediğinde
  de, yedek bunlardan biri olduğunda da. Sohbeti, dosyaları ve yapılacaklar listesini okur.
- Ekipte parçayı başka bir model alır; ilk modelin yaptıkları ve ötekilerle anlaştıkları da ona gider.

### 6.5 İşe yaramayan düzeltme

**Devre kesici yoktur.** Hata kodlamanın parçasıdır; hata sayısı bir görevi asla durdurmaz, dosya ve komut araçlarını
kapatmaz. Uygulamanın engellediği şey *aynı* şeyin tekrar tekrar olmasıdır.

```mermaid
flowchart TD
  F["Bir araç çağrısı başarısız olur"] --> S1{"Aynı komut az önce iki kez başarısız oldu<br/>ve o zamandan beri dosya değişmedi mi?"}
  S1 -->|"Evet"| NR["Üçüncü kez çalıştırılmaz:<br/>bayrakları değil yolu değiştir"]
  S1 -->|"Hayır"| S2{"Aynı çağrılar, aynı dosyalarda, aynı<br/>sonucu 6. kez mi veriyor?"}
  S2 -->|"Evet"| CL["Gerçek bir döngü: araçlar kapanır, model<br/>yapılanı ve kalanı neyin durdurduğunu yazar"]
  S2 -->|"Hayır"| ON(["Model tam hatayı görür ve çalışmaya devam eder"])
  NR --> ON
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class F start
  class S1,S2 ask
  class NR,CL warn
  class ON ok
```

- **Dene, düzelt, yeniden dene döngü sayılmaz:** dosyaların içeriğine bakılır. Değişmiş dosyalarda aynı çağrı normal çalışır.
- **İşin kendisi için gerekmeyen bir araç** aynı dosyalarda aynı hatayı üç kez verirse bir şey değişene kadar bekler. Dosya,
  komut ve okuma araçları bu yüzden asla kapanmaz.
- **Tuşa basılmasını bekleyen komut** (`Ok to proceed?`) tanınır; modele sorusuz nasıl çalıştıracağı söylenir.
- **Adım sınırı** (Ayarlar > Ajan ve güvenlik, varsayılan 60, sınırsız da olabilir) görevi bitirir; "Devam" yapılanların
  kaydıyla sürdürür.

### 6.6 Dosya yazımı yarıda kesilir

```mermaid
flowchart TD
  W["Model büyük bir dosyayı yazıyor"] --> CUT{"Akış yarıda mı kesildi?<br/>bağlantı · çıktı sınırı · durdurma"}
  CUT -->|"Hayır"| OK(["Dosya tek seferde yazılır ve doğrulanır"])
  CUT -->|"Evet"| ST["Yazılan kısım hazırlık dosyasına gider<br/>.aiiq/partial · özetiyle (hash)"]
  ST --> KEEP["Çalışan dosyaya dokunulmaz"]
  KEEP --> CONT["Model devamını yazar"]
  CONT --> JOIN["İki parça birleştirilir, sözdizimi denetlenir<br/>tek atomik yazımla dosyaya geçer"]
  JOIN --> OK
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class W start
  class CUT ask
  class OK ok
  class ST,KEEP,CONT,JOIN step
```

Yarım bir yazım çalışan dosyanın üzerine asla yazılmaz. Aynı cevapta gelen bir `git add .` yarım dosyayı işleyemez.

### 6.7 Model sunulmamış bir aracı çağırır

```mermaid
flowchart TD
  C["Model, grubu kapalı bir aracı çağırır<br/>(ör. docs kapalıyken make_doc)"] --> K{"Uygulamada böyle bir araç var mı?"}
  K -->|"Evet"| O["Grubu açılır, tur bir kez yeniden istenir<br/>(her araç için bir kez)"]
  K -->|"Hayır"| N["Modele araç adlarının listesi söylenir"]
  O --> GO(["Model aynı aracı bu kez çağırabilir"])
  classDef start fill:#dbeafe,stroke:#2563eb,color:#1e3a8a,stroke-width:1.5px
  classDef step fill:#f1f5f9,stroke:#64748b,color:#0f172a
  classDef ask fill:#ede9fe,stroke:#7c3aed,color:#3b0764
  classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f,stroke-width:1.5px
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d,stroke-width:1.5px
  class C start
  class K ask
  class GO ok
  class O,N step
```

Sağlayıcının "tool not in request.tools" reddi de böyle ele alınır; yerel araç çağrısı kapatılmaz.

### 6.8 Bilgisayar ya da uygulama kapanır

Görevin kaydı disktedir. "Devam" oradan sürdürür: biten ekip parçaları yeniden çalışmaz, yazılan dosyalar kalır. Açarsanız
(Ayarlar > Ajan ve güvenlik) görev sonraki açılışta kendiliğinden sürer; en çok iki kez denenir ve yalnız bir gün içinde.

## 7. Bağlam ve hız

- **Her model için tek eşik:** uzun bir sohbetin pencerenin ne kadarı dolunca kısaltılacağını Ayarlar > Bağlam belirler
  (başta %80). Ondan önce yalnız eski araç sonuçları kısalır. Modelin okuduğu ve yazdığı dosyalar yer oldukça bütün kalır.
- **Yerel modeller:** sınır, model seçicide ayarlanan penceredir. Eski adımlar topluca ve seyrek kısaltılır, çünkü bilgisayar
  değişen yerden sonrasını yeniden okumak zorundadır.
- **Önbellek:** sistem istemi ve araç listesi görev boyunca bayt bayt aynı kalır. Değişen kısım isteğin sonuna gider; yerel
  sunucular ve bulut önbellekleri istemi yeniden okumaz.
- **Kodlama ajanları** kendi oturumunda sürer; önceki mesajlar yeniden gönderilmez.
- **Görev bütçesi:** token, araç çağrısı ve dakika sınırı (Ayarlar > Ajan ve güvenlik). Bitince model yapılanı ve kalanı yazar,
  "Devam" sürdürür.

## 8. Kodda nerede

| Adım | Modül |
|---|---|
| İş sürerken gelen mesajlar | `agents/steering.py`, `backend/app/office_talk.py` |
| Ana model olarak Codex, Claude Code ve Antigravity | `agents/external_main.py`, `backend/app/cli_agents/`, `backend/app/agent_bridge.py` |
| Yedek model, kapanmadan sonra devam | `agents/backup.py`, `agents/auto_resume.py` |
| Müdürün kuralı, dosya planı, rolün öğrendikleri | `agents/lead_rule.py`, `agents/fileplan.py`, `agents/experience.py` |
| Sanal ofis | `backend/app/office.py`, `office_team.py`, `frontend/src/office/` |
| Web Factory, App Factory | `agents/factory.py` |
| Otomasyonlar | `backend/app/workflows/` |
| Beceriler, roller ve hazır araçları | `skills/`, `agents/`, `skills/kit.py` |
| Değişeni kullanan kodun denetimi | `tools/langserver.py`, `tools/code_links.py` |
| Biten sayfaların ve ekranların açılması | `agents/handover.py`, `tools/pagewalk.py`, `tools/appwalk.py` |
| Video Stüdyosu, ses, yerel görsel modelleri | `backend/app/video_studio.py`, `tools/sfx.py`, `backend/app/image_models.py` |
| MCP sunucusu olarak uygulama | `backend/app/mcp_server.py` |
| Bu sayfanın şemaları | `docs/make_diagrams.py` |
| Cevap dili, cevap denetimleri | `backend/app/agents/checks.py` |
| Skill'in açtığı gruplar, sunulmamış araç | `agents/tooling.py`, `agents/orchestrator.py` |
| MCP sunucuları ve modele giden MCP bölümü | `backend/app/mcp_client.py` |
| Araç doğrulayıcıları (PASS / PARTIAL / FAILED / UNVERIFIED) | `backend/app/verification/` |
| Belge üretimi ve geri okuma denetimi | `tools/docs_gen.py`, `tools/doc_check.py`, `tools/doc_tools.py` |
| Test kanıtı, durum bloğu | `agents/evidence.py` |
| Çalışma belleği | `agents/workmem.py` |
| Yarıda kesilen yazımlar | `tools/staging.py` |
| Sistem istemi (kimlik, kurallar, yetenek haritası) | `agents/prompts.py`, `agents/prompting.py` |
| Çalışma döngüsü, son denetimler | `agents/orchestrator.py` |
| Akan bir tur, takılmalar, döngüler | `agents/streaming.py`, `agents/stream_parser.py` |
| Araçları çalıştırma, yapılacaklar, tekrar koruması | `agents/tooling.py` |
| Çıktı korumaları (tekrar, saçmalama, kelime salatası) | `agents/guards.py` |
| Kontrol noktaları, devam, kesilen dosyalar | `agents/continuity.py` |
| Sohbet defteri (önceki görevler ne yaptı; `recall`) | `agents/ledger.py` |
| Dosya kilitleri, atomik yazım, paralel değişiklik denetimi | `tools/safe_io.py` |
| Bir görevin dosya değişikliklerini geri alma | `tools/undo.py` |
| Tekrarlayan hata notları, tekrar korumaları | `agents/tooling.py` |
| Model değişiminden sonra devir | `agents/continuity.py` (`_handover`), `agents/orchestrator.py` |
| Ajan ekipleri | `agents/team.py` |
| Sağlayıcılar, yönlendirme, kotalar, model aileleri | `llm/providers.py`, `llm/router.py`, `llm/usage.py`, `llm/families.py` |
| Modelin kendi şablonundan çağrı biçimi, düşünme ve örnekleme | `llm/template_facts.py` |
| Yalnızca değişen bağlamın gönderilmesi | `agents/context_delta.py` |
| Görev sonunda bellek notları | `agents/memory_keeper.py` |
| Komutların çalıştığı yer (WSL, SSH, Codespaces, Dev Tunnel) | `backend/app/places.py` |
| Yerel programlar, ortak model havuzu, önceden okuma | `llm/localservers.py`, `llm/localpool.py`, `llm/warm.py` |
| Yerel modeller için RAM / VRAM koruması | `llm/memguard.py` |
| Colibri motoru (deneysel) | `llm/colibri.py` |
| Araçlar (dosya, kabuk, web, tarayıcı, belge, medya, şema, sistem) | `backend/app/tools/` |
| Sohbet, şemalar, önizlemeler | `frontend/src/components/` |
