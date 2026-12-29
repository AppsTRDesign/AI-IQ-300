# AI IQ 300 · Kurulum ve kullanım

Sisteme göre gereksinimler, kurulum paketleri, kurulum sihirbazı ve ilk adımlar. [README](../README.tr.md) sayfasına dön · [English](INSTALL.md)

## 📦 Gereksinimler

| Bileşen | Sürüm | Durum | Ne için? |
|---|---|---|---|
| **Python** | 3.12 | ✅ Zorunlu | Backend (FastAPI) |
| **Node.js** (npm dahil) | 20+ (22 LTS önerilir) | ✅ Zorunlu | Arayüzün derlenmesi |
| **Git** | 2.40+ | ⭐ Önerilir | Zaman makinesi, otomatik commit |
| **Ollama** veya **LM Studio** | güncel | ⭐ Yerel model için (biri yeterli) | Modelleri bilgisayarda çalıştırma |
| **FFmpeg** | 7+ (yoksa uygulama indirir) | ⭐ Önerilir | Video Stüdyosu, video araçları, sesten yazı |
| **PHP** + Composer | 8.2+ | İsteğe bağlı | PHP projelerini çalıştırma (`localhost-project` yeteneği istenince kurar) |
| **.NET SDK** | 8+ | İsteğe bağlı | ASP.NET projeleri (klasik ASP / ASP.NET Framework: Windows + IIS) |
| **WSL2 + Docker** | güncel | İsteğe bağlı | Projeleri konteynerde çalıştırma; yol haritasındaki sandbox |
| **Tarayıcı** | Chrome / Edge / Firefox | ✅ Zorunlu | Arayüz |

> Medya özelliklerinin Python paketleri `requirements.txt` ile gelir: `gradio_client` (ücretsiz AI ile resimden video), `uv` (`uvx` ile Python MCP sunucuları), `edge-tts` (sesler), `faster-whisper` (sesten yazı), `numpy` + `Pillow` (müzik üreteci, logo arka plan temizleme). Video yazıları sistem yazı tiplerini kullanır (Windows ve macOS'ta Arial / Georgia / Impact; Linux'ta `install.sh` DejaVu kurar). Yeni npm paketi gerekmez.

> Söz dizimi ağacı gramerleri ilk kullanımda otomatik iner (bir kez internet gerekir). Birçok MCP sunucusu `npx` (Node.js) ya da `uvx` (Python) ile başlatılır.
> Yerel model kurmak istemiyorsanız Ayarlar > Sağlayıcılar'dan bir bulut API anahtarı (OpenRouter, OpenAI, Anthropic, Gemini, EVREN…) girmeniz yeterli.
> Önerilen donanım: 16 GB+ RAM. GPU ile 7B–14B modeller için 8 GB+ VRAM, 30B+ modeller için 16–24 GB VRAM. GPU'su desteklenmeyen sistemlerde 30B MoE modeller (ör. `qwen3-coder:30b`) 32 GB RAM ile işlemcide de çalışır; yalnızca daha yavaştır.

### 🪟 Windows 10 / 11

Komutlar PowerShell'de çalışır. [winget](https://learn.microsoft.com/windows/package-manager/winget/) Windows 11'de hazır gelir; isterseniz bağlantılardan kurulum dosyasını indirin.

| Bileşen | İndirme | winget ile kurulum |
|---|---|---|
| Python 3.12 | [python.org/downloads/windows](https://www.python.org/downloads/windows/) — kurulumda **"Add python.exe to PATH"** işaretleyin | `winget install Python.Python.3.12` |
| Node.js LTS | [nodejs.org/en/download](https://nodejs.org/en/download) | `winget install OpenJS.NodeJS.LTS` |
| Git | [git-scm.com/download/win](https://git-scm.com/download/win) | `winget install Git.Git` |
| Ollama | [ollama.com/download/windows](https://ollama.com/download/windows) | `winget install Ollama.Ollama` |
| LM Studio | [lmstudio.ai](https://lmstudio.ai/) | `winget install ElementLabs.LMStudio` |
| PHP 8.2+ | [windows.php.net/download](https://windows.php.net/download/) — zip'i açıp klasörü PATH'e ekleyin | — |
| Docker Desktop | [docs.docker.com/desktop/setup/install/windows-install](https://docs.docker.com/desktop/setup/install/windows-install/) | `winget install Docker.DockerDesktop` |
| ngrok (MCP internet adresi için) | [ngrok.com/download](https://ngrok.com/download) | `winget install Ngrok.Ngrok` |

Kurulumdan sonra terminali kapatıp açın ve sürümleri kontrol edin:

```bash
python --version
```
```bash
node --version
```

**WSL2 + Docker (isteğe bağlı):**

1. PowerShell'i **yönetici olarak** açın, WSL2'yi kurun ve bilgisayarı yeniden başlatın:
   ```bash
   wsl --install
   ```
2. WSL'i güncelleyin ve varsayılan sürümün 2 olduğunu doğrulayın:
   ```bash
   wsl --update
   ```
   ```bash
   wsl --status
   ```
3. Docker Desktop'ı kurun (yukarıdaki tablo), açın ve **Settings > General > Use the WSL 2 based engine** seçeneğinin işaretli olduğunu kontrol edin.
4. Çalıştığını doğrulayın:
   ```bash
   docker run hello-world
   ```

> BIOS'ta sanallaştırma (Intel VT-x / AMD-V) açık olmalıdır. Ayrıntılar: [learn.microsoft.com/windows/wsl/install](https://learn.microsoft.com/windows/wsl/install)

### 🐧 Linux (Ubuntu / Debian / Fedora)

**Ubuntu 24.04 / Debian 13** (Python 3.12 depoda hazır):

```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip git curl
```

**Ubuntu 22.04** (Python 3.12 için deadsnakes deposu):

```bash
sudo add-apt-repository -y ppa:deadsnakes/ppa && sudo apt update && sudo apt install -y python3.12 python3.12-venv git curl
```

**Fedora:**

```bash
sudo dnf install -y python3.12 git curl nodejs npm
```

**Node.js 22 LTS** (Ubuntu/Debian, [NodeSource](https://github.com/nodesource/distributions)):

```bash
curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash - && sudo apt install -y nodejs
```

**Ollama** ([ollama.com/download/linux](https://ollama.com/download/linux)):

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

**LM Studio:** [lmstudio.ai](https://lmstudio.ai/) adresinden AppImage'i indirip çalıştırılabilir yapın.

**PHP (isteğe bağlı):**

```bash
sudo apt install -y php-cli php-sqlite3 php-mbstring
```

**Docker Engine (isteğe bağlı,** [docs.docker.com/engine/install](https://docs.docker.com/engine/install/)**):**

```bash
curl -fsSL https://get.docker.com | sh
```
```bash
sudo usermod -aG docker $USER
```

Oturumu kapatıp açtıktan sonra doğrulayın:

```bash
docker run hello-world
```

### 🍎 macOS

[Homebrew](https://brew.sh/) ile: `brew install python@3.12 node git` · Ollama: [ollama.com/download/mac](https://ollama.com/download/mac) · Docker: [Docker Desktop for Mac](https://docs.docker.com/desktop/setup/install/mac-install/)

## 🛠️ Kurulum

**Kurulum paketleri** (GitHub sürümlerinde; `python packaging/build.py` ile derlenir, bkz. [packaging/README.tr.md](../packaging/README.tr.md)):

| Sistem | Dosya | Ne yapar |
|---|---|---|
| Windows 10 / 11 | `AI-IQ-300-Setup.exe` | Kullanıcınız için `%LOCALAPPDATA%\Programs\AI IQ 300` klasörüne kurar (yönetici izni yok), Başlat menüsü / masaüstü kısayolları ve kaldırıcı ekler, sonra kurulum sihirbazını açar |
| Debian / Ubuntu | `ai-iq-300_all.deb` | `sudo apt install ./ai-iq-300_all.deb`, sonra menüden **AI IQ 300** ya da `ai-iq-300`; uygulama `~/.local/share/ai-iq-300` klasöründen çalışır |
| Her Linux | `AI-IQ-300-linux.run` | `sh AI-IQ-300-linux.run`: root gerekmez, menü girişiyle `~/.local/share/ai-iq-300` klasörüne kurar |
| macOS 12+ | zip | `install.command` betiğini çalıştırın (aşağıda). Sürümlerde `.dmg` / `.pkg` yok: yalnızca bir Mac'te `python packaging/build.py macos` ile derlenir |

**Windows, PowerShell ile:** bu satır en yeni kurulum dosyasını indirir (yaklaşık 94 MB) ve açar:

```powershell
$ProgressPreference='SilentlyContinue'; $f="$env:TEMP\AI-IQ-300-Setup.exe"; iwr -UseBasicParsing https://github.com/AppsTRDesign/AI-IQ-300/releases/latest/download/AI-IQ-300-Setup.exe -OutFile $f; Start-Process $f
```

Zip ile aşağıdaki betikler aynı işi yapar:

`install.bat` (Windows), `./install.sh` (Linux) ya da `install.command` dosyasına çift tıklama (macOS) önce Python 3.12'nin olduğundan emin oluyor, sonra **kurulum sihirbazını** kendi penceresinde açıyor; Türkçe, İngilizce, Almanca, Japonca, Çince, Arapça (sağdan sola), Portekizce ya da Fransızca:

1. **Hoş geldiniz:** kurulum klasörü, boş disk, NVIDIA GPU ve internet bağlantısı.
2. **Gerekli araçlar:** Python 3.12, Git, GitHub CLI ve Node.js + npm; bilgisayarda olanlar atlanıyor, eksikler kuruluyor (Windows'ta winget, macOS'te Homebrew, Linux'ta apt / dnf / pacman / zypper).
3. **Özellikler:** hazır bir seçim (Sohbet, Geliştirici, İçerik üretici, Hepsi) ya da kendi seçiminiz, gruplu: **Medya** (SD-Turbo ile yerel resim motoru), **Yerel sunucular ve arama** (PHPStan kod denetimiyle PHP, C# kod denetimiyle .NET SDK, WSL2'de PHP / MySQL test sunucusu, SearXNG arama motoru, Docker Desktop), **Mobil geliştirme** (Android SDK, JDK 21, Gradle, Kotlin derleyicisi ve cmdline-tools: her biri ayrı bulunur, birlikte kurulur; emülatör, sanal telefon, Maestro, Flutter SDK, JDK'nın sisteme tanıtılması), **Sesler** (yerel sesler ve her Türkçe ses paketi), **Araçlar** (llama.cpp, LM Studio, deneysel Colibri motoru, Windows'ta MCP internet adresi için ngrok), **Video üretimi** (ffmpeg, HyperFrames, Remotion, OpenMontage) ve **Kodlama ajanları**. Her biri ne işe yaradığını, indirme boyutunu ve kurulu olup olmadığını gösteriyor.
4. **Özet:** toplam indirme, gereken disk, tahmini süre; disk yetmezse ya da bir modül yönetici izni isterse uyarı.
5. **Kurulum:** bilgisayarın gerçekten aldığı baytlara göre indirilen / toplam, hız ve kalan süre, her adımın kendi çubuğu ve ayrıntı günlüğü.
6. **Bitti:** neyin çalıştığı, neyin uyarı verdiği, ilk adımlar ve AI IQ 300'ü başlatan düğme.

Kurulum yarıda kalırsa (bağlantı, yeniden başlatma) sihirbazı yeniden açın: biten adımlar tekrarlanmaz. Atladıklarınızı sonradan aynı sihirbazı açan **Ayarlar > Modüller**'den ekleyebilirsiniz; kurulu parçaların güncellemeleri de orada görünür ve kurulur. Orada kurulu bir modülün işaretini kaldırırsanız kaldırılır (çekirdek ve veritabanlarınızı tutan WSL Ubuntu orada hiç kaldırılmaz); modülü eksik bir özellik kapalı kalır ve kurmayı önerir. Konsol kurulumu da duruyor: `AIIQ_CONSOLE=1`, ya da soru sormadan `AIIQ_PROFILE=chat|developer|creator|ultimate` veya `AIIQ_MODULES="developer,-wsl,mobile,tts.seda"` ile (`AIIQ_WSL`, `AIIQ_MOBILE`, `AIIQ_SEARXNG`, `AIIQ_TTS` hâlâ çalışıyor); masaüstü olmayan bir Linux sunucusu da onu kullanıyor.

### Windows

```bash
install.bat
```
```bash
run.bat
```

### Linux / macOS

```bash
chmod +x install.sh run.sh
```
```bash
./install.sh
```

`install.sh` masaüstü bildirimlerinin gerektirdiklerini de kurar: Linux'ta `libnotify` (`notify-send`) ve `xdg-utils`, macOS'ta `terminal-notifier`.
```bash
./run.sh
```

Playwright'ın sistem kütüphaneleri eksikse (Linux):

```bash
sudo .venv/bin/python -m playwright install-deps
```

Sunucu yanıt verir vermez tarayıcıda `http://127.0.0.1:8300` açılır (farklı port: `run.bat 9000` / `./run.sh 9000`). İlk açılışta arayüz sistem dilinizde başlar: Türkçe, İngilizce, Almanca, Fransızca, Portekizce, Arapça (bütün düzen sağdan sola), Japonca ve Çince hazır gelir; başka bir dil İngilizce başlar ve Ayarlar > Diller'den eklenebilir.

**İlk model:** Ollama'yı **Ayarlar > Sağlayıcılar**'da açın (uygulama başlatır) ve bir model indirin; LM Studio, llama.cpp ve Colibri de çalıştırabildikleri aynı dosyayı listeler:

```bash
ollama pull qwen3-coder:30b
```

ya da Ayarlar > Sağlayıcılar'dan bir bulut sağlayıcı ekleyip **Test**'e basın.

### Araçların yeri: AIQ_ değişkenleri

Uygulamanın kurduğu ya da kullandığı araçlar bütün bilgisayarda kendi adlarıyla tanınır; böylece sizin `ANDROID_HOME`, `JAVA_HOME` veya `PATH` değerlerinizle karışmaz:

`AIQ_HOME` · `AIQ_DATA` · `AIQ_PYTHON` · `AIQ_ANDROID_HOME` · `AIQ_ADB` · `AIQ_EMULATOR` · `AIQ_CMDLINE_TOOLS` · `AIQ_SDKMANAGER` · `AIQ_AVDMANAGER` · `AIQ_AVD_HOME` · `AIQ_JAVA_HOME` · `AIQ_GRADLE_HOME` · `AIQ_FLUTTER_HOME` · `AIQ_MAESTRO_HOME` · `AIQ_KOTLIN_HOME` · `AIQ_NODE` · `AIQ_NPM` · `AIQ_PHP` · `AIQ_COMPOSER` · `AIQ_GIT` · `AIQ_FFMPEG` · `AIQ_FFPROBE`

Yalnızca gerçekten var olanlar yazılır. Windows: kullanıcı ortam değişkenleri. Linux: `~/.config/aiiq/tools.sh`, kabuğunuz okur. macOS: aynı dosya ve pencereli programlar için `launchctl`. Uygulama bunları açılışta ve her kurulumdan ya da güncellemeden sonra yeniler; Windows'ta kaldırma işlemi siler. Elle: `python -m app.tool_homes` yazar, `python -m app.tool_homes --remove` siler (`backend/` içinde çalıştırın). Kendi değişkenleriniz ve `PATH` bunun için değiştirilmez.

## 🧭 Kullanım

1. Sol menüde **+** ile proje oluşturun ve bir klasör seçin; ajanın çıktıları oraya yazılır.
2. Mesaj kutusunun altından modeli ve izin modunu seçin; bağlam boyutunu model seçicideki etiketten ayarlayın.
3. İsteğinizi yazın. Ajan için `@coder`, `@tester`; yetenek için `/web-design`, `/docs` kullanabilirsiniz ya da modelin kendisinin seçmesine bırakın.
4. **+** menüsünden dosya/klasör ekleyin, çizim yapın, Hedef veya Plan modunu açın.
5. Görev sürerken adım grubuna tıklayıp ayrıntıları görün; yapılacaklar listesinden ilerlemeyi izleyin. Bağlam halkasından kullanım, çıktılar ve arka plan görevleri görünür.
6. Üretilen belgelerin kartına tıklayarak uygulama içinde önizleyin.
7. Düşünme seviyesini model seçicinin yanındaki gösterge menüsünden ayarlayın; model başına ayrıntılar Ayarlar > Modeller > Model profilleri'nde.
8. Araçları Ayarlar > MCP'den bağlayın; Ayarlar > Çoklu model'den bulut modeli havuzu kurun, böylece model kota dolunca geçiş yapabilir ve ajan takımı kurabilir.
9. Sesli yanıtı Ayarlar > Genel'den açıp sesi seçin (kadın/erkek) ya da cevabın altındaki hoparlöre tıklayın.
10. Dosyaları sohbetin herhangi bir yerine bırakın; eklenen resme tıklayıp göndermeden önce üzerine çizin ya da yazın.
11. Bir sayfanın nasıl göründüğünü sorun (ya da modelin kendi sayfalarını kontrol etmesine bırakın): görüntüler adımların altında çıkar, tıklayınca açılır.
12. Kendi yetenek ve ajanlarınızı `@skill-maker` / `@agent-maker` ile ekleyin.
13. Kurulumda yalnızca Ollama açıktır; bir bulut sağlayıcının API anahtarını kaydedince o sağlayıcı açılır.

Ayrıntılı kullanım için uygulamadaki **Rehber** bölümüne bakın.
