# Kurulum paketleri

[English](README.md) · **Türkçe**

AI IQ 300'ün kurulum paketlerini temiz sürümden (`docs/make_clean_zip.py`: sohbet, anahtar ya da kullanıcı verisi yok) tek komut derler:

```
python packaging/build.py            # bu bilgisayarın derleyebildiği tüm paketler
python packaging/build.py windows    # ya da: linux, macos
```

Paketler `packages/` klasörüne çıkar (sürüm zip'ine hiç girmez). Her paket uygulamayı kopyalar, sonra `install.bat` / `install.sh` ile aynı kurulum sihirbazını açar (`installer.py --wizard`): Python 3.12, Git, Node.js ve seçtiğiniz modüller orada, gerçek indirme ilerlemesi, hız ve kalan süreyle kurulur.

| Paket | Derleyen | Derlendiği yer | Kurulduğu yer |
|---|---|---|---|
| `AI-IQ-300-Setup-<s>.exe` | Inno Setup 6 (`winget install JRSoftware.InnoSetup`) | Windows | `%LOCALAPPDATA%\Programs\AI IQ 300`, kullanıcıya özel, yönetici izni yok |
| `ai-iq-300_<s>_all.deb` | `dpkg-deb` (Linux ya da Windows'ta WSL) | Linux / Windows + WSL | `/opt/ai-iq-300` (salt okunur kopya), `~/.local/share/ai-iq-300` klasöründen çalışır |
| `AI-IQ-300-<s>-linux.run` | yalnız Python | her yer | `~/.local/share/ai-iq-300`, root gerekmez |
| `AI-IQ-300-<s>.pkg` / `.dmg` | `pkgbuild`, `hdiutil` | macOS | `/Applications/AI IQ 300.app`, `~/Library/Application Support/AI IQ 300` klasöründen çalışır |

GitHub Actions (`.github/workflows/packages.yml`) Windows ve Linux paketlerini her `v*` etiketinde derleyip sürüme ekler. macOS paketleri bir Mac'te derlenir (`python packaging/build.py macos`) ve elle yüklenir: macOS işleyicisi GitHub Actions'ta takılıp hata verdi.

## Uygulama neden kullanıcı klasöründen çalışıyor

AI IQ 300 `data/`, `chat/`, `workspace/`, `.venv` ve `frontend/node_modules` klasörlerini zip'teki gibi kendi dosyalarının yanında tutar. Bu yüzden Windows paketi kullanıcıya özel kurar; Linux ve macOS paketleri salt okunur bir kopya tutar ve onu ilk açılışta ve her güncellemeden sonra size ait bir klasöre kopyalar. Verileriniz, sohbetleriniz ve sanal ortam güncellemelerde korunur.

## Her paket ne yapar

- **Windows:** Başlat menüsünde *AI IQ 300* (`run.bat`) ve *Kurulum ve modüller* (`install.bat`), isteğe bağlı masaüstü kısayolu, Ayarlar > Uygulamalar'da kaldırıcı. Bitiş sayfası kurulum sihirbazını açar. Kaldırıcı çalışan AI IQ 300'ü durdurur (PID'i `data/app_control.json` dosyasından), uygulamayı, `.venv`, `node_modules` ve derlenmiş arayüzü kaldırır, `data/`, `chat/` ve `workspace/` klasörlerini silmeden önce sorar (sessiz kaldırma bunları korur). Diller: İngilizce, Türkçe, Fransızca, Japonca, Portekizce.
- **Linux `.deb`:** `sudo apt install ./ai-iq-300_<s>_all.deb`. Menüdeki *AI IQ 300* ve `ai-iq-300` komutu uygulamayı başlatır; `ai-iq-300 --setup` kurulum sihirbazını / modül yöneticisini açar. Paketi kaldırmak `~/.local/share/ai-iq-300` klasörünü bırakır.
- **Linux `.run`:** `sh AI-IQ-300-<s>-linux.run` `~/.local/share/ai-iq-300` klasörüne kurar ya da günceller, `~/.local/bin/ai-iq-300`, menü girişi ve simgeyi ekler, sonra kurulum sihirbazını açar.
- **macOS** (bir Mac'te derlendiyse; GitHub sürümlerinde macOS paketi yok): `.dmg`'yi açıp *AI IQ 300*'ü Uygulamalar'a sürükleyin ya da `.pkg`'yi çalıştırın. Uygulama ilk açılışta Terminal'de kurulumu, sonra uygulamayı açar. Paketler henüz imzalı ve onaylı (notarized) değil: ilk açılışta uygulamaya sağ tıklayıp Aç'ı seçin.

## 2026-12-15 denetimleri

- `.exe`: Inno Setup 6 ile derlendi; geçici klasöre sessiz kurulum (1213 dosya, üç Başlat menüsü kısayolu), sessiz kaldırma dosyaları ve kısayolları kaldırdı, `data/` korundu.
- `.deb`: WSL üzerinden derlendi; `dpkg-deb -I / -c` denetim dosyasını, `root:root` sahiplerini ve çalıştırılabilir betikleri gösteriyor. Başlatıcı geçici bir ev klasöründe çalıştırıldı: uygulamayı kopyalayıp kuruluma geçti.
- `.run`: geçici bir ev klasörüne açıldı ve kuruldu (başlatıcı, menü girişi, çalıştırılabilir `install.sh`).
- macOS: ne burada ne GitHub Actions'ta derleniyor; Mac gerekir.
