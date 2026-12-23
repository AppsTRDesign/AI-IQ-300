# Erişilebilirlik

[English](ACCESSIBILITY.md) · **Türkçe** · [README](../README.tr.md)

AI IQ 300 klavyeyle, ekran okuyucuyla, telefonla ya da sesle herkes tarafından kullanılabilmeli. Bu sayfa neyi
hedeflediğimizi, neyin çalıştığını, neyin eksik olduğunu bildiğimizi ve bir engeli bize nasıl iletebileceğinizi anlatır.

## Taahhüdümüz

Uygulamanın arayüzünde [Web İçeriği Erişilebilirlik Yönergeleri (WCAG) 2.2](https://www.w3.org/TR/WCAG22/) AA
seviyesini hedefliyoruz; bir erişilebilirlik engelini özellik isteği değil hata olarak ele alıyoruz.

**Bu bir hedef, uyumluluk iddiası değil.** Uygulama WCAG 2.2 AA'ya göre denetlenmedi. [Bilinen eksikler](#bilinen-eksikler)
bölümündeki açıklar yüzünden bugün bu seviyeyi tam karşılamıyor:
- canlı alanların ekran okuyuculara duyurulması;
- bazı etiketlerin renk kontrastı;
- editör ve zaman çizelgesinin yalnız klavyeyle kullanımı.

## Desteklenen ortamlar

- **Tarayıcılar:** güncel Chrome, Edge, Firefox ve Safari; uygulama `localhost` üzerinde sunulan bir web sayfasıdır.
- **Cihazlar:** masaüstü ve telefon düzenleri (360 px genişlikten itibaren); telefonda alttan açılan paneller ve daha
  büyük dokunma alanları.
- **Yardımcı teknolojiler:** yalnız tarayıcının erişilebilirlik ağacıyla denetlendi. NVDA, Ekran Okuyucu (Narrator) ve
  VoiceOver gibi ekran okuyucular henüz test edilmedi; etiketli denetimlerle çalışmaları beklenir ama doğrulanmadı.
- **İşletim sistemleri:** Windows 10/11, Linux ve macOS.

## Şu an çalışanlar

- **İki dil:** arayüzün tamamı, rehberler ve modelin kendi notları seçilen dili (Türkçe ya da İngilizce) izler.
- **Açık ve koyu tema:** sistem ayarına göre ya da elle seçilir.
- **Klavye kullanımı:** açılır listeler Enter, Boşluk ya da ok tuşlarıyla açılır, oklarla gezilir, Escape ile kapanır;
  pencereler Escape ile kapanır; sohbet Enter ile gönderilir.
- **Etiketler:** yalnızca simgeden oluşan düğmelerin bir adı vardır (`aria-label` ya da `title`); listeler durumlarını
  bildirir (`aria-expanded`).
- **Ses:** cevaplar yerel ya da bulut seslerle okunabilir; sesli komutlar ("gönder", "durdur", "onayla", "reddet",
  "yeni sohbet") sohbeti yönetir; dikte mesaj kutusunu doldurur.
- **Telefon ve uzaktan kullanım:** uygulama uzaktan kontrolle telefondan büyük satırlar ve tam ekran panellerle
  kullanılır.
- **Daha az çaba:** uzun görevler canlı bir yapılacaklar listesiyle kendi başına ilerler; kullanıcının her adımı
  izlemesi gerekmez.

## Bilinen eksikler

- Kod editörü (Monaco) ve Video Stüdyosu zaman çizelgesi öncelikle fareyle kullanılır; bazı çizelge düzenlemeleri hâlâ
  fare ya da dokunma gerektirir.
- Diyagramlar, grafikler ve üretilen resimler için henüz otomatik metin karşılığı yok; modelin cevabı genellikle
  bunları anlatır.
- Bazı canlı alanlar (akan cevap, adım listesi) değiştikçe ekran okuyuculara duyurulmaz.
- Açık temada bazı ikincil etiketlerin (`text-subtle`) renk kontrastı AA seviyesinin altında kalabilir.

## Bir engeli bildirme

*Bug report / Hata bildirimi* formuyla bir issue açın ve başlığa **erişilebilirlik** kelimesini ekleyin. Sayfayı, ne
yapmaya çalıştığınızı, kullandığınız tarayıcıyı ve yardımcı teknolojiyi ve ne olduğunu yazın. Herkese açık bildirmek
istemezseniz [GitHub'da özel bildirim](https://github.com/AppsTRDesign/AI-IQ-300/security/advisories/new) kullanın.
7 gün içinde yanıt veririz.
