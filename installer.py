"""AI IQ 300 installer UI (called by install.bat; standard library only, so it runs before the virtual env exists).

Shows every step with what is being installed, a live progress bar, elapsed time and the estimated time left,
in Turkish on a Turkish Windows and in English everywhere else. A full log goes to data/logs/install-*.log.

    python installer.py            (install.bat passes the Python 3.12 it found)

What to install is chosen in a checkbox tree (setup_kit/picker.py): a preset (the four profiles) first, then any
module on or off - local servers (PHP, WSL PHP/MySQL, SearXNG, Docker), mobile parts (SDK, emulator, Maestro, JDK on
the Windows PATH), voices (default voices and each Turkish pack) and tools (llama.cpp, coding agents).
Environment (unattended installs): AIIQ_PROFILE=chat|developer|creator|ultimate picks the preset,
AIIQ_MODULES="php,searxng,-wsl,mobile,tts.seda" changes it (see setup_kit/catalog.from_env); the older AIIQ_TTS /
AIIQ_MOBILE / AIIQ_WSL / AIIQ_SEARXNG answers still work. AIIQ_LANG=tr / en forces the language."""
from __future__ import annotations

import hashlib
import json
import locale
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from setup_kit import catalog, eta, picker  # noqa: E402 - standard library only, next to this file

VENV_PY = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
LOG_DIR = ROOT / "data" / "logs"


# --- language -----------------------------------------------------------------------------------------------------
def ui_lang() -> str:
    forced = os.environ.get("AIIQ_LANG", "").lower()[:2]
    if forced in ("tr", "en"):
        return forced
    if os.name == "nt":
        try:
            import ctypes
            if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x1F:  # LANG_TURKISH
                return "tr"
        except (AttributeError, OSError):
            pass
    loc = (locale.getlocale()[0] or os.environ.get("LANG", "") or "").lower()
    return "tr" if loc.startswith(("tr", "turkish")) else "en"


LANG = ui_lang()
T = {
    "title": ("AI IQ 300 · Kurulum", "AI IQ 300 · Setup"),
    "sub": ("Yerel ve bulut LLM'lerle çalışan otonom yazılım geliştirme merkezi",
            "Autonomous software development center for local and cloud LLMs"),
    "plan": ("Kurulacaklar", "Install plan"),
    "pick_title": ("Kurulacak modüller - hazır seçim: {p}", "Modules to install - preset: {p}"),
    "pick_keys": ("↑↓ gez · Boşluk seç · →/← grubu aç/kapa · A grubun hepsi · 1-4 hazır seçim · Enter devam · Esc değiştirmeden geç",
                  "↑↓ move · Space toggle · →/← open/close group · A whole group · 1-4 preset · Enter continue · Esc keep the preset"),
    "pick_total": ("Seçilenler:", "Chosen:"),
    "pick_presets": ("1 AI Chat · 2 Developer · 3 Creator · 4 Ultimate", "1 AI Chat · 2 Developer · 3 Creator · 4 Ultimate"),
    "pick_plain": ("Değiştirmek için numaralar (ör. 3 7), hazır seçim için p1-p4, Enter = devam: ",
                   "Numbers to toggle (e.g. 3 7), p1-p4 for a preset, Enter = continue: "),
    "pick_chosen": ("Seçilen modüller: {m}", "Chosen modules: {m}"),
    "docker": ("Docker Desktop (konteyner motoru)", "Docker Desktop (container engine)"),
    "java": ("JDK'yı Windows'a tanıtma (JAVA_HOME + kullanıcı PATH)", "Registering the JDK with Windows (JAVA_HOME + user PATH)"),
    "java_none": ("JDK bulunamadı: önce mobil SDK modülü kurulmalı", "No JDK found: the mobile SDK module comes first"),
    "java_first": ("Sistem PATH'inde daha eski bir Java önce geliyordu ({p}); JDK 21 sistem PATH'inin başına eklendi.",
                   "An older Java came first on the system PATH ({p}); JDK 21 was put at the front of the system PATH."),
    "java_still": ("Sistem PATH'indeki başka bir Java hâlâ önce geliyor ({p}): yönetici izni verilmedi. Terminalde 'java' "
                   "o sürümü açar; uygulama kendi içinde JDK 21'i kullanır.",
                   "Another Java still comes first on the system PATH ({p}): administrator permission was not given. "
                   "'java' in a terminal opens that one; the app itself uses JDK 21."),
    "java_shadow": ("Sistem PATH'indeki başka bir Java önce gelir: {p}. Uygulama kendi içinde JDK 21'i kullanır.",
                    "Another Java on the system PATH comes first: {p}. The app uses JDK 21 inside itself."),
    "java_where": ("Java (JDK, taşınabilir; Windows uygulama listesinde görünmez): {p}",
                   "Java (JDK, portable; not in the Windows app list): {p}"),
    "deps": ("Gerekli araçlar (Git, GitHub CLI, Node.js + npm)", "Required tools (Git, GitHub CLI, Node.js + npm)") if os.name == "nt" else
            ("Gerekli araçlar (Git, GitHub CLI, Node.js + npm, bildirimler)", "Required tools (Git, GitHub CLI, Node.js + npm, notifications)"),
    "ffmpeg": ("ffmpeg (video ve ses)", "ffmpeg (video and audio)"),
    "ngrok": ("ngrok (MCP internet adresi)", "ngrok (MCP internet address)"),
    "lmstudio": ("LM Studio (yerel modeller, ~675 MB)", "LM Studio (local models, ~675 MB)"),
    "packs": ("Video programları", "Video programs"),
    "colibri": ("Colibri motoru (dev MoE modelleri, deneysel)", "Colibri engine (huge MoE models, experimental)"),
    "dotnet": (".NET SDK 10 + C# kod denetimi (~300 MB)", ".NET SDK 10 + C# code check (~300 MB)"),
    "imagegen": ("Yerel resim motoru (stable-diffusion.cpp + SD-Turbo, ~5,2 GB)", "Local image engine (stable-diffusion.cpp + SD-Turbo, ~5.2 GB)"),
    "tools": ("PHP ve eklentileri", "PHP and extensions"),
    "venv": ("Python sanal ortamı", "Python virtual environment"),
    "pip": ("Python paketleri", "Python packages"),
    "browser": ("Tarayıcı motoru (Chromium)", "Browser engine (Chromium)"),
    "npm": ("Arayüz paketleri (npm)", "Front-end packages (npm)"),
    "build": ("Arayüz derlemesi", "Front-end build"),
    "voices": ("Yerel sesler (Türkçe kadın + erkek Piper, İngilizce Kokoro; ~245 MB)",
               "Local voices (Turkish female + male Piper, English Kokoro; ~245 MB)"),
    "mobile": ("Mobil test ortamı (Android SDK, JDK, Gradle, emülatör, Maestro)",
               "Mobile test environment (Android SDK, JDK, Gradle, emulator, Maestro)"),
    "llamacpp": ("llama.cpp llama-server (yerel sohbet KV önbelleği diske; ~25 MB)",
                 "llama.cpp llama-server (local chat KV cache on disk; ~25 MB)"),
    "agents": ("Kodlama ajanları (Codex CLI, Claude Code, Antigravity CLI)",
               "Coding agents (Codex CLI, Claude Code, Antigravity CLI)"),
    "agent.codex": ("Codex CLI (OpenAI)", "Codex CLI (OpenAI)"),
    "agent.claude": ("Claude Code (Anthropic)", "Claude Code (Anthropic)"),
    "agent.agy": ("Antigravity CLI (Google)", "Antigravity CLI (Google)"),
    "agent_bundled": ("{n} {owner} uygulamasının içinde geliyor ({p}); onu bozmamak için silinmedi. Bu kopyayı "
                      "kaldırmak için {owner} uygulamasını Windows Ayarlar > Uygulamalar'dan kaldırın.",
                      "{n} comes inside the {owner} app ({p}); it was not deleted so that app keeps working. To remove "
                      "this copy, uninstall {owner} in Windows Settings > Apps."),
    "wsl_kernel": ("WSL 2 çekirdeği eksik ya da eski: 'wsl --update' çalıştırılıyor (yönetici izni ister). "
                   "Dağıtımlarınız ve içindeki veriler olduğu gibi kalır.",
                   "The WSL 2 kernel is missing or old: running 'wsl --update' (asks for administrator permission). "
                   "Your distros and their data stay as they are."),
    "wsl_kernel_fail": ("WSL 2 çekirdeği güncellenemedi: yönetici PowerShell'de 'wsl --update' çalıştırıp sihirbazı "
                        "yeniden açın.", "The WSL 2 kernel could not be updated: run 'wsl --update' in an administrator "
                        "PowerShell and open the wizard again."),
    "docker_wait": ("Docker Desktop açılıyor, motorun hazır olması bekleniyor (ilk açılışta en çok 5 dakika)",
                    "Opening Docker Desktop and waiting for its engine (up to 5 minutes the first time)"),
    "docker_down": ("Docker Desktop kurulu ama motoru açılmadı: Docker Desktop'ı bir kez açıp koşullarını kabul edin, "
                    "sonra modül yöneticisinden SearXNG'yi yeniden kurun.",
                    "Docker Desktop is installed but its engine did not start: open Docker Desktop once and accept its "
                    "terms, then install SearXNG again from the module manager."),
    "agents_signin": ("giriş: uygulamada Ayarlar > Sağlayıcılar > Abonelik ajanları",
                      "sign in: in the app, Settings > Providers > Subscription agents"),
    "searxng": ("SearXNG (kendi bilgisayarınızda özel web arama motoru, 127.0.0.1:8888)",
                "Docker + SearXNG (a private web search engine on this computer, 127.0.0.1:8888)"),
    "sx_title": ("SearXNG: web araştırmasında Google, Bing, DuckDuckGo ve 70'ten fazla kaynağı anahtarsız ve kotasız "
                 "birlikte arar; sorgular yalnızca sizin bilgisayarınızdan çıkar. Docker ile çalışır.",
                 "SearXNG: web research searches Google, Bing, DuckDuckGo and 70+ sources together, with no key and no "
                 "quota; queries leave only from your computer. It runs in Docker."),
    "sx_docker_have": ("Docker bu bilgisayarda kurulu: yalnızca SearXNG eklenir (~250 MB).",
                       "Docker is installed on this computer: only SearXNG is added (~250 MB)."),
    "sx_docker_new": ("Docker Desktop kurulur (~600 MB, yönetici izni ister; WSL2 kullanır, ilk kurulumda yeniden "
                      "başlatma isteyebilir), sonra SearXNG eklenir (~250 MB).",
                      "Docker Desktop is installed (~600 MB, asks for administrator permission; uses WSL2, may ask for "
                      "a restart the first time), then SearXNG is added (~250 MB)."),
    "sx_ready": ("SearXNG zaten çalışıyor", "SearXNG is already running"),
    "sx_ask": ("Docker + SearXNG kurulsun mu? [e/H]: ", "Install Docker + SearXNG? [y/N]: "),
    "sx_no_daemon": ("Docker çalışmıyor: Docker Desktop'ı açın (ilk açılışta lisansı kabul edin) ve install.bat'ı "
                     "yeniden çalıştırın", "Docker is not running: open Docker Desktop (accept its terms the first "
                     "time) and run install.bat again"),
    "sx_restart": ("Docker Desktop kuruldu: Windows'u yeniden başlatıp install.bat'ı tekrar çalıştırın",
                   "Docker Desktop installed: restart Windows and run install.bat again"),
    "sx_no_docker": ("Docker bulunamadı: docs.docker.com/engine/install adresinden kurup install.sh'ı yeniden "
                     "çalıştırın", "Docker not found: install it from docs.docker.com/engine/install and run "
                     "install.sh again"),
    "elapsed": ("geçen", "elapsed"),
    "left": ("kalan", "left"),
    "step": ("Adım", "Step"),
    "ok": ("tamam", "done"),
    "skip": ("atlandı", "skipped"),
    "warn": ("uyarı", "warning"),
    "fail": ("hata", "failed"),
    "found": ("bulundu", "found"),
    "missing": ("yok", "missing"),
    "mob_found": ("Bu bilgisayarda bulunanlar (yeniden kurulmaz, sadece eksikler eklenir ve eskiler güncellenir):",
                  "Already on this computer (not installed again; only missing parts are added and old ones updated):"),
    "mob_ask": ("Mobil uygulama test ortamı kurulsun/güncellensin mi? [E/h]: ",
                "Set up / update the mobile app test environment? [Y/n]: "),
    "mob_new": ("Android SDK bulunamadı: kullanıcı klasörüne kurulur (yönetici izni gerekmez, birkaç GB, bir kez).",
                "No Android SDK found: it is installed in the user folder (no admin, several GB, once)."),
    "tts": ("Türkçe ses paketleri (TTS, seçilenler)", "Turkish voice packs (TTS, the chosen ones)"),
    "wsl": ("PHP/MySQL test sunucusu (WSL2 Ubuntu + Apache + PHP + MySQL + phpMyAdmin)",
            "PHP/MySQL test server (WSL2 Ubuntu + Apache + PHP + MySQL + phpMyAdmin)"),
    "wsl_title": ("PHP / MySQL test sunucusu (WSL2): modeller PHP, Laravel, WordPress ve MySQL sitelerini burada "
                  "çalıştırıp test eder; phpMyAdmin dahil.",
                  "PHP / MySQL test server (WSL2): the models run and test PHP, Laravel, WordPress and MySQL sites "
                  "here; phpMyAdmin included."),
    "wsl_found": ("Bu bilgisayarda bulunanlar (yeniden kurulmaz, sadece eksikler eklenir):",
                  "Already on this computer (not installed again; only missing parts are added):"),
    "wsl_no_wsl": ("WSL kurulu değil: Windows yönetici izni ister (UAC) ve ardından yeniden başlatma gerekir; "
                   "sonra install.bat'ı tekrar çalıştırın.",
                   "WSL is not installed: Windows asks for administrator permission (UAC) and then a restart; "
                   "run install.bat again after it."),
    "wsl_no_ubuntu": ("Ubuntu yok: Ubuntu 24.04 kurulur (~400 MB) ve paketler eklenir (~350 MB).",
                      "No Ubuntu yet: Ubuntu 24.04 is installed (~400 MB) and the packages added (~350 MB)."),
    "wsl_ask": ("PHP/MySQL test sunucusu kurulsun/tamamlansın mı? [E/h]: ",
                "Set up / complete the PHP/MySQL test server? [Y/n]: "),
    "wsl_restart": ("WSL için yeniden başlatma bekleniyor. Windows'u yeniden başlatıp install.bat'ı tekrar çalıştırın",
                    "WSL pending restart. restart Windows and run install.bat again"),
    "tts_title": ("Türkçe yerel ses paketleri (TTS) kurulsun mu? Her paket kendi ortamına kurulur; sonradan "
                  "Ayarlar > Sesler'den de eklenip silinebilir.",
                  "Install the local Turkish voice packs (TTS)? Each pack gets its own environment; they can also be "
                  "added or removed later in Settings > Voices."),
    "tts_hw_cuda": ("Bu bilgisayar: NVIDIA GPU ({gb} GB) - GPU paketleri kurulabilir.",
                    "This computer: NVIDIA GPU ({gb} GB) - the GPU packs can be installed."),
    "tts_hw_cpu": ("Bu bilgisayar: NVIDIA GPU yok - GPU paketleri atlanır, orta paketler CPU'da yavaş çalışır.",
                   "This computer: no NVIDIA GPU - the GPU packs are skipped; the medium packs are slow on a CPU."),
    "tts_0": ("Hayır, şimdi değil", "No, not now"),
    "tts_1": ("Hafif: Seda, Clarvia, Supertonic, EMA Lightning, Ahenk Cep, Pocket TTS (~3 GB, her bilgisayar) - önerilen",
              "Light: Seda, Clarvia, Supertonic, EMA Lightning, Ahenk Cep, Pocket TTS (~3 GB, any computer) - recommended"),
    "tts_2": ("Hafif + Orta: + MMS, Türkçe VITS, OpenBible, XTTS v2, Anka, Freya, Drifting (~17 GB)",
              "Light + Medium: + MMS, Turkish VITS, OpenBible, XTTS v2, Anka, Freya, Drifting (~17 GB)"),
    "tts_3": ("Hepsi: + Kızagan, Trendyol, Ahenk, Nefes, Fish S2 Pro (NVIDIA GPU; ~53 GB)",
              "All: + Kizagan, Trendyol, Ahenk, Nefes, Fish S2 Pro (NVIDIA GPU; ~53 GB)"),
    "tts_4": ("Kendim seçeyim (listeden numara ya da ad)", "Let me choose (numbers or names from the list)"),
    "tts_5": ("Hepsi, GPU paketleri NVIDIA olmadan da (CPU'da çalışır ama çok yavaş; deneme için)",
              "All, the GPU packs without NVIDIA too (they run on the CPU, very slowly; for trying them)"),
    "tts_needs_gpu": ("NVIDIA GPU ister - yoksa atlanır", "needs an NVIDIA GPU - skipped without one"),
    "tts_nc": ("ticari değil", "non-commercial"),
    "tts_names": ("seda clarvia supertonic ema ahenkcep pocket mms turkvits openbible xtts anka freya drifting "
                  "kizagan trendyol ahenk nefes fish", "seda clarvia supertonic ema ahenkcep pocket mms turkvits "
                  "openbible xtts anka freya drifting kizagan trendyol ahenk nefes fish"),
    "tts_lic": ("Not: MMS, XTTS v2, Anka ve Fish S2 Pro ticari kullanıma kapalı lisanslıdır; XTTS v2 Coqui CPML "
                "koşullarının kabulüyle kurulur.",
                "Note: MMS, XTTS v2, Anka and Fish S2 Pro are licensed for non-commercial use only; XTTS v2 is "
                "installed by accepting the Coqui CPML terms."),
    "tts_ask": ("Seçim [0-5, Enter=1]: ", "Choice [0-5, Enter=1]: "),
    "tts_pick": ("Paketler (ör. 1 2 10 ya da seda xtts): ", "Packs (e.g. 1 2 10 or seda xtts): "),
    "prof_title": ("Kurulum profili: ne için kullanacaksınız? Seçmediğiniz modüller kurulmaz; sonradan install.bat'ı "
                   "yeniden çalıştırıp başka bir profil seçerek eklenir (kurulu olanlar yeniden kurulmaz).",
                   "Setup profile: what will you use it for? Modules you leave out are not installed; run install.bat "
                   "again and pick another profile to add them later (what is installed stays)."),
    "prof_chat": ("AI Chat - sohbet ve web araştırması, en az bağımlılık (~1 GB, ~5 dk)",
                  "AI Chat - chat and web research, the fewest dependencies (~1 GB, ~5 min)"),
    "prof_developer": ("Developer - kod, Git, GitHub CLI, PHP + MySQL (WSL2) ve mobil test ortamları (~6-12 GB)",
                       "Developer - code, Git, GitHub CLI, PHP + MySQL (WSL2) and mobile test environments (~6-12 GB)"),
    "prof_creator": ("Creator - video, ses, müzik ve görsel üretimi: FFmpeg, yerel sesler, Türkçe ses paketleri (~2-20 GB)",
                     "Creator - video, voice, music and image making: FFmpeg, local voices, Turkish voice packs (~2-20 GB)"),
    "prof_ultimate": ("Ultimate - bütün modüller (her şey sorulur)", "Ultimate - every module (everything is asked)"),
    "prof_ask": ("Seçim [1-4, Enter={d}]: ", "Choice [1-4, Enter={d}]: "),
    "prof_last": ("önceki kurulum", "previous setup"),
    "prof_chosen": ("Profil: {p}", "Profile: {p}"),
    "done": ("Kurulum tamamlandı", "Setup complete"),
    "done_warn": ("Kurulum tamamlandı (uyarılarla)", "Setup complete (with warnings)"),
    "failed": ("Kurulum durdu", "Setup stopped"),
    "start": ("Başlatmak için:  run.bat", "To start:  run.bat"),
    "log": ("Ayrıntılı kayıt", "Full log"),
    "total": ("Toplam süre", "Total time"),
    "no_winget": ("winget yok: araçlar elle kurulabilir (uygulama ffmpeg ve Composer'ı kendisi indirir)",
                  "winget not available: install the tools by hand (the app fetches ffmpeg and Composer itself)"),
    "net_check": ("İnternet bağlantısı kontrol ediliyor…", "Checking the internet connection…"),
    "net_ok": ("İnternet bağlantısı var", "Internet connection OK"),
    "net_proxy": ("Sistem proxy'si kullanılıyor: {px}", "Using the system proxy: {px}"),
    "net_off": ("İnternete ulaşılamıyor ({why}). Wi-Fi/kablo, DNS, VPN veya güvenlik duvarını kontrol edin. "
                "Bilgisayarda zaten kurulu olanlarla çevrimdışı devam ediliyor; eksik bir şey varsa bağlantı gelince "
                "install.bat'ı yeniden çalıştırın.",
                "The internet cannot be reached ({why}). Check Wi-Fi/cable, DNS, VPN or the firewall. Continuing offline "
                "with what is already installed; if something is missing, run install.bat again once you are online."),
    "offline": ("çevrimdışı", "offline"),
    "retry_net": ("Bağlantı sorunu - yeniden deneniyor ({n}/{of}), inenler önbellekte kalıyor…",
                  "Connection problem - trying again ({n}/{of}); what was downloaded stays cached…"),
    "need_net": ("internet gerekiyor - eksik: {what}. Bağlantıyı kontrol edip install.bat'ı yeniden çalıştırın",
                 "needs the internet - missing: {what}. Check the connection and run install.bat again"),
    "net_lost": ("bağlantı koptu ({what}). Bağlantıyı kontrol edip install.bat'ı yeniden çalıştırın",
                 "the connection dropped ({what}). Check the connection and run install.bat again"),
}


def tr(key: str, **kw) -> str:
    if key.startswith("rm:") and key not in T:  # a removal step of the module manager: "Remove: <module>"
        return ("Kaldır: " if LANG == "tr" else "Remove: ") + key[3:]
    s = T[key][0 if LANG == "tr" else 1]
    return s.format(**kw) if kw else s


# --- terminal -----------------------------------------------------------------------------------------------------
TTY = sys.stdout.isatty()
if os.name == "nt":
    os.system("")  # turns on ANSI escape handling in the Windows console
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
C = {"r": "\x1b[0m", "b": "\x1b[1m", "d": "\x1b[2m", "cy": "\x1b[36m", "gr": "\x1b[32m", "ye": "\x1b[33m",
     "re": "\x1b[31m", "mg": "\x1b[35m", "bl": "\x1b[34m"} if TTY else {k: "" for k in ("r", "b", "d", "cy", "gr", "ye", "re", "mg", "bl")}
WIDTH = max(60, min(100, shutil.get_terminal_size((90, 20)).columns - 2))
# The classic Windows console (conhost, raster / Consolas font) shows "?" for ✓ ✗ ╭ and braille spinners; Windows
# Terminal, VS Code and other terminals draw them. Fancy glyphs only where they render, a safe set everywhere else
# (√ × ┌ ─ █ ░ exist in every console font and in code page 437 / 850 / 857).
FANCY = os.name != "nt" or bool(os.environ.get("WT_SESSION") or os.environ.get("TERM_PROGRAM"))


def _console_font() -> str:
    """The classic console's font face ('Consolas', 'Lucida Console', '' for raster 'Terminal' fonts)."""
    if os.name != "nt":
        return ""
    try:
        import ctypes
        from ctypes import wintypes

        class FontInfo(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.ULONG), ("nFont", wintypes.DWORD), ("dwFontSize", wintypes._COORD),
                        ("FontFamily", wintypes.UINT), ("FontWeight", wintypes.UINT), ("FaceName", wintypes.WCHAR * 32)]
        info = FontInfo()
        info.cbSize = ctypes.sizeof(FontInfo)
        handle = ctypes.windll.kernel32.GetStdHandle(-11)
        if ctypes.windll.kernel32.GetCurrentConsoleFontEx(handle, False, ctypes.byref(info)):
            return info.FaceName
    except Exception:  # noqa: BLE001 - only a cosmetic choice
        pass
    return "Consolas"


# Consolas / Lucida Console (the default since Windows 10) have √ × ┌ █ ░ ·; a raster font only has code-page glyphs
RASTER = os.name == "nt" and not FANCY and _console_font() in ("", "Terminal")
G = ({"ok": "✓", "fail": "✗", "warn": "!", "skip": "–", "have": "✓", "miss": "✗", "tl": "╭", "tr": "╮", "bl": "╰",
      "br": "╯", "dot": "·"} if FANCY else
     {"ok": "+" if RASTER else "√", "fail": "x" if RASTER else "×", "warn": "!", "skip": "-",
      "have": "+" if RASTER else "√", "miss": "x" if RASTER else "×", "tl": "┌", "tr": "┐", "bl": "└", "br": "┘",
      "dot": "·"})
if not FANCY:
    G.update(ok="[OK]", fail="[X]", warn="[!]", have="+", miss="x")
SPIN = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏" if FANCY else "|/-\\"


def fmt(sec: float) -> str:
    sec = int(max(0, sec))
    return f"{sec // 60:d}:{sec % 60:02d}" if sec < 3600 else f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def _bytes(num: str, unit: str | None) -> float:
    """"15,3" + "MB" -> bytes (pip / winget / docker print KB, MB, GB, with or without "i")."""
    try:
        n = float(num.replace(",", "."))
    except ValueError:
        return 0.0
    u = (unit or "B").upper().replace("I", "")
    return n * {"B": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9}.get(u, 1)


def banner() -> None:
    ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip() if (ROOT / "VERSION").exists() else ""
    line = "─" * (WIDTH - 2)
    print(f"{C['cy']}{G['tl']}{line}{G['tr']}{C['r']}")
    for text, style in ((f"  {tr('title')} {(' v' + ver) if ver else ''}", C["b"]), (f"  {tr('sub')}", C["d"])):
        text = text[:WIDTH - 4]
        pad = WIDTH - 2 - len(text)
        print(f"{C['cy']}│{C['r']}{style}{text}{C['r']}{' ' * max(0, pad)}{C['cy']}│{C['r']}")
    print(f"{C['cy']}{G['bl']}{line}{G['br']}{C['r']}")


# --- steps --------------------------------------------------------------------------------------------------------
class Step:
    def __init__(self, key: str, weight: float, fn) -> None:
        self.key, self.weight, self.fn = key, weight, fn
        self.children = []
        self.state, self.secs, self.note = "wait", 0.0, ""


SIZE_PAIR = re.compile(r"(\d+(?:[.,]\d+)?)\s*([KMG]i?B)?\s*/\s*(\d+(?:[.,]\d+)?)\s*([KMG]i?B)", re.I)
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]|\x1b\][^\x07]*\x07")


def plain(text: str) -> str:
    """A tool's output line without colour / cursor codes (vite and npm colour even a pipe): the log file and the
    wizard's details showed "[32m✓[39m built in 19.6s" (2026-12-17)."""
    return ANSI.sub("", text).replace("\r", "")


class UI:
    """Live terminal dashboard. Keep redirected output readable and append-only."""
    rows = 6

    def __init__(self, steps: list[Step]) -> None:
        self.steps, self.t0, self.cur = steps, time.monotonic(), None
        self.lock, self.stop = threading.RLock(), False
        self.log = open(LOG_DIR / (time.strftime("install-%Y%m%d-%H%M%S") + f"-{os.getpid()}.log"), "w", encoding="utf-8")
        self.drawn = False
        self.err = self.last = self.item = self.package = ""
        self.sub = self.part = 0.0
        # bytes of this step's downloads as the tools themselves print them (pip --progress-bar raw, winget's
        # "12 MB / 600 MB", docker pull layers): file or layer -> [received, size]. Empty: the tool printed none.
        self.dl: dict[str, list[float]] = {}
        self.count = (0, 0)  # pip: requirements resolved / requirements in the file
        self.clock = None  # the time left (setup_kit/eta.py), the same calculation the setup wizard shows
        # the step is one of our own setup scripts ("PROGRESS <0..1> <detail>"): its fraction is weighted by MB, so
        # what is still to come = the step's size x (1 - fraction) (the wizard's total follows it)
        self.scripted = False
        self.history_file = LOG_DIR / "durations.json"
        try:
            data = json.loads(self.history_file.read_text(encoding="utf-8"))
            self.history = {k: float(v) for k, v in data.items() if isinstance(v, (float, int)) and 2 <= v <= 86400}
        except (OSError, ValueError, AttributeError):
            self.history = {}

    def begin(self, label: str, estimate: float = 0) -> None:
        with self.lock:
            self.item, self.item_t, self.part = label, time.monotonic(), 0.0
            self.package = ""
            self.budget = self.history.get(label, estimate)
            self.last = ""
            self.line("  > " + label)

    def observe(self, text: str) -> None:
        """A package download can restart at zero inside one longer command."""
        with self.lock:
            name = re.search(r"^(?:Downloading|Building wheel for|Fetching)\s+([^\s(]+)", text.strip(), re.I)
            if name:
                label = name[1].split("?")[0].rsplit("/", 1)[-1]
                if label and label != self.package:
                    self.package, self.package_t, self.part = label, time.monotonic(), 0.0
            elif text.lstrip().startswith(("Installing collected", "Successfully installed", "Collecting ", "Using cached")):
                self.package, self.part = "", 0.0
            if size := re.search(r"^Downloading\s+\S+\s+\((\d+(?:\.\d+)?)\s*([kMG]?B)\)", text.strip()):
                self.dl.setdefault(self.package, [0.0, 0.0])[1] = _bytes(size[1], size[2])  # pip: "x.whl (15.3 MB)"
            layer = re.search(r"^([0-9a-f]{12}): (Downloading|Download complete|Pull complete|Extracting)", text.strip())
            if pw := re.search(r"(\d{1,3}(?:\.\d+)?)%\s+of\s+(\d+(?:[.,]\d+)?)\s*([KMG]i?B)", text):
                size = _bytes(pw[2], pw[3])  # Playwright: "|■■■■   |  40% of 172.8 MiB"
                if size:
                    self.part = min(1.0, float(pw[1]) / 100)
                    self.dl[self.package or self.item] = [size * self.part, size]
            elif m := SIZE_PAIR.search(text):
                cur, size = _bytes(m[1], m[2] or m[4]), _bytes(m[3], m[4])
                if size:
                    self.part = min(1.0, cur / size)
                    key = layer[1] if layer else self.package or self.item
                    self.dl[key] = [min(cur, size), size]
            elif layer and layer[2] in ("Download complete", "Pull complete") and layer[1] in self.dl:
                self.dl[layer[1]][0] = self.dl[layer[1]][1]
            elif m := re.search(r"(?<![\d.])(\d{1,3}(?:\.\d+)?)\s*%", text):
                self.part = min(1.0, float(m[1]) / 100)

    def script_bytes(self, detail: str) -> None:
        """2026-12-21 ("1.9 GB downloaded while Flutter was at 410 MB, no speed"): our setup scripts print the bytes
        of each download in their PROGRESS detail ("Flutter 3.50.3 · 410 MB / 1.87 GB", "12/40 MB"). Without them the
        wizard counted the whole computer's traffic up to the step's estimate and stood there."""
        with self.lock:
            self.scripted = True
            if m := SIZE_PAIR.search(detail):
                cur, size = _bytes(m[1], m[2] or m[4]), _bytes(m[3], m[4])
                if size:
                    label = detail[:m.start()].split(" · ")[0].strip(" ·") or self.item
                    self.dl[label] = [min(cur, size), size]

    def raw_progress(self, cur: int, size: int) -> None:
        """pip --progress-bar raw: "Progress <received> of <size>" for the file being downloaded."""
        with self.lock:
            if size:
                self.dl[self.package or self.item] = [float(min(cur, size)), float(size)]
                self.part = min(1.0, cur / size)

    def dl_bytes(self) -> tuple[float, float]:
        """(received, known size) of this step's downloads so far, in bytes."""
        with self.lock:
            return sum(v[0] for v in self.dl.values()), sum(v[1] for v in self.dl.values())

    def finish(self, code: int) -> None:
        with self.lock:
            elapsed = time.monotonic() - self.item_t
            if code == 0 and elapsed >= 2:
                self.history[self.item] = round(elapsed, 1)
            self.cur.children.append((self.item, elapsed, code))
            if code and not self.err:
                self.err = self.last or f"{self.item} · exit {code}"
            self.line(f"  {self.item}  [{fmt(elapsed)}]  exit {code}")
            self.item = self.package = ""

    @staticmethod
    def remaining(seconds, fraction, budget):
        if seconds >= 2 and 0.01 <= fraction < 1:
            return seconds * (1 - fraction) / fraction
        if fraction >= 1:
            return 0
        return budget - seconds if budget > seconds else None

    def draw(self) -> None:
        if not TTY:
            return
        with self.lock:
            if not self.cur:
                return
            now = time.monotonic()
            active = [s for s in self.steps if s.state != "skip"]
            i = active.index(self.cur)
            elapsed = now - self.cur_t
            clock = self.clock
            if now - clock.eta_t >= 0.5:
                eta.account(clock)
            overall, left = clock.eta, clock.cur_left
            if overall is not None and left is not None:
                left = min(left, overall)  # the step's time is part of the whole
            f = clock.shown  # moves with the step's bar and the time left (setup_kit/eta.py, account)
            width = max(24, min(104, shutil.get_terminal_size((90, 20)).columns - 2))
            spin = SPIN[int(now * 8) % len(SPIN)]
            pending = "hesaplanıyor" if LANG == "tr" else "estimating"

            def clean(text):
                return re.sub(r"[\x00-\x1f\x7f]", "", re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", text))

            def row(text, color):
                return C[color] + clean(text)[:width] + C["r"]

            def meter(name, frac, spent, eta, color):
                tail = f" {fmt(spent)}  ETA " + (f"~{fmt(eta)}" if eta is not None else pending)
                label = f" {name:<10}"
                size = width - len(label + tail) - 6
                if size < 5:
                    return row(f"{name}{tail}", color)
                n = int(size * frac)
                bar = "█" * n + "░" * (size - n)
                pct = f"{int(100 * frac):3d}%" if frac or name == total else f"  {spin} "
                return row(f"{label}{bar} {pct}{tail}", color)

            total = "Genel" if LANG == "tr" else "Overall"
            child = "Alt görev" if LANG == "tr" else "Task"
            age = now - self.item_t if self.item else 0
            item_left = self.remaining(age, self.part, self.budget) if self.item else None
            task = self.item or tr(self.cur.key)
            if self.package:
                age = now - self.package_t
                task = self.package + "  ·  " + task
                item_left = self.remaining(age, self.part, 0)
            lines = [
                meter(total, f, now - self.t0, overall, "gr"),
                row(f" {spin}  {i+1:02}/{len(active):02}   {tr(self.cur.key)}", "b"),
                meter(tr("step"), eta.step_fraction(clock, self.cur), elapsed, left, "cy"),
                row(f"   └─ {task}", "b"),
                meter(child, self.part, age, item_left, "cy"),
                row("      " + self.last, "d"),
            ]
            if self.drawn:
                sys.stdout.write(f"\x1b[{self.rows}F")
            sys.stdout.write("".join(f"\x1b[2K{ln}\n" for ln in lines))
            sys.stdout.flush()
            self.drawn = True

    def clear(self) -> None:
        if TTY and self.drawn:
            up = f"\x1b[{self.rows}F"
            sys.stdout.write(up + "\x1b[2K\n" * self.rows + up)
            self.drawn = False


    def line(self, text: str) -> None:
        text = plain(text)
        self.log.write(text + "\n")
        self.log.flush()
        t = text.strip()
        if t:
            self.last = t
        if not TTY and t:
            print("   " + t[:WIDTH])

    def result(self, s: Step) -> None:
        with self.lock:
            self.clear()
        mark = {"ok": f"{C['gr']}{G['ok']}", "warn": f"{C['ye']}{G['warn']}", "fail": f"{C['re']}{G['fail']}",
                "skip": f"{C['d']}{G['skip']}"}[s.state]
        word = tr({"ok": "ok", "warn": "warn", "fail": "fail", "skip": "skip"}[s.state])
        note = f"  {C['d']}{s.note}{C['r']}" if s.note else ""
        print(f" {mark}{C['r']} {tr(s.key):<58} {C['d']}{fmt(s.secs):>6}  {word}{C['r']}{note}")

        for label, elapsed, code in s.children:
            status = f"exit {code}" if code else G["ok"]
            print(f"   {C['d']}└─ {label}  {fmt(elapsed)}  {status}{C['r']}")

    def run(self, state) -> bool:
        ticker = threading.Thread(target=self._tick, daemon=True)
        ticker.start()
        here = [tr(s.key) for s in self.steps if s.state == "skip" and s.note]
        if here:  # what was found on this computer and is not installed again, first in the log
            self.line(("Kurulu, atlanan: " if LANG == "tr" else "Already here, skipped: ") + ", ".join(here))
        try:
            for s in self.steps:
                if s.state == "skip":
                    continue
                if s.state == "warn":
                    self.line(f"[!] {s.note}")
                    continue
                with self.lock:
                    self.cur_t, self.sub, self.last = time.monotonic(), 0.0, ""
                    self.cur = s
                    self.err = ""
                    self.dl, self.count, self.scripted = {}, (0, 0), False
                self.line(f"== {tr(s.key)}")
                try:
                    res = s.fn(self)
                    s.state = res if res in ("ok", "warn", "skip") else "ok"
                except (StepError, OSError) as e:
                    s.state, s.note = "fail", str(e)
                if s.state in ("warn", "fail"):
                    # the tool's last error line, once (a note that already says it is not repeated)
                    err = re.sub(r"^\[(WARN|ERROR)\]\s*", "", self.err or "").strip()
                    if err and not s.key.startswith(("agent", "wsl")) and err not in s.note \
                            and re.sub(r"^\[(WARN|ERROR)\]\s*", "", s.note or "") not in err:
                        s.note = (s.note + " · " + err).strip(" ·")
                    elif err and s.note and re.sub(r"^\[(WARN|ERROR)\]\s*", "", s.note) in err:
                        s.note = err
                    self.line(f"[{s.state}] {tr(s.key)} | {s.note or self.err}")
                s.secs = time.monotonic() - self.cur_t
                if s.state == "ok":
                    self.line(f"[ok] {tr(s.key)} · {fmt(s.secs)}" + (f" · {s.note}" if s.note else ""))
                with self.lock:
                    self.cur = None
                    self.result(s)
                if s.state == "fail":
                    self.line(("Kurulum durdu: " if LANG == "tr" else "Setup stopped: ") + tr(s.key))
                    return False
                if s.state == "ok" and not s.key.startswith("rm:"):  # a removal is no install to resume
                    state["done"][s.key] = fingerprint(s.key)
                    atomic_json(STATE, state)
                atomic_json(self.history_file, self.history)
            tool_paths()
            warned = [tr(s.key) for s in self.steps if s.state == "warn"]
            self.line(f"== {fmt(time.monotonic() - self.t0)} · " + ((("Kurulum bitti, uyarılı adımlar: " if LANG == "tr"
                      else "Setup finished, steps with a warning: ") + ", ".join(warned)) if warned
                      else "Kurulum bitti" if LANG == "tr" else "Setup finished"))
            return True
        finally:
            self.stop = True
            ticker.join()
            self.clear()

    def _tick(self) -> None:
        while not self.stop:
            self.draw()
            time.sleep(0.12)


class StepError(Exception):
    pass


def tool_paths(remove: bool = False) -> None:
    """AIQ_ANDROID_HOME, AIQ_JAVA_HOME, AIQ_NODE ...: where the tools are after this run (backend/app/tool_homes.py). The app
    writes them at its start too, so a failure here costs nothing."""
    if not VENV_PY.is_file():
        return
    try:
        subprocess.run([str(VENV_PY), "-m", "app.tool_homes", *(["--remove"] if remove else [])], cwd=ROOT / "backend", capture_output=True,
                       timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        pass


def sh(ui: UI, argv: list[str], *, cwd: Path = ROOT, total_lines: int = 0, count: re.Pattern | None = None,
       env: dict | None = None, ok_codes=(0,)) -> int:
    """Runs a command, streams its output into the log and the live line; sub-progress from matching lines."""
    if argv[0] == "winget":
        label = argv[argv.index("--id") + 1]
    elif argv[0] in ("brew", "sudo", "pkexec", "apt-get", "dnf", "pacman", "zypper"):
        label = " ".join(a for a in argv[:5] if not a.startswith("-"))
    elif "--global" in argv:
        label = "npm · " + argv[argv.index("--global") + 1]
    elif Path(argv[0]).stem.lower() == "docker":
        label = "docker " + " ".join(argv[1:3])
    elif Path(argv[0]).stem.lower() in ("powershell", "pwsh", "wsl"):
        label = "wsl --update" if "--update" in " ".join(argv) else " ".join(argv[:3])
    elif "-m" in argv:
        label = " ".join(argv[2:5]) if argv[2] != "venv" else "python · venv"
        if "requirements.txt" in argv:
            label = "pip · requirements.txt"
    else:
        label = " ".join([Path(argv[1]).name, *argv[2:]]) if argv[1].endswith(".py") else "npm " + " ".join(argv[1:3])
    estimate = ui.cur.weight
    if label == "pip install --upgrade":
        estimate = 15
    ui.begin(label, estimate)
    ui.err = ""
    try:
        p = subprocess.Popen(argv, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL,
                             # PIP_CONSTRAINT=<empty file>: the app's own updates are not held by the version lock
                             # the app puts on its .venv for agents' pip runs (backend/app/venvlock.py)
                             env={**os.environ, **NET_ENV, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1",
                                  "NO_COLOR": "1", "FORCE_COLOR": "0", "NPM_CONFIG_COLOR": "false",
                                  "PIP_CONSTRAINT": os.devnull, **(env or {})})
    except OSError as e:
        ui.line(f"{argv[0]}: {e}")
        ui.err = str(e)
        ui.finish(127)
        return 127
    try:
        return consume(ui, p, total_lines, count)
    except BaseException:
        if p.poll() is None:
            p.kill()
            p.wait()
        raise
    finally:
        p.stdout.close()


def consume(ui, p, total_lines, count):
    seen = 0
    def records():
        buffer = b""
        while chunk := p.stdout.read1(8192):
            *lines, buffer = re.split(br"[\r\n]", buffer + chunk)
            yield from lines
        if buffer:
            yield buffer

    for raw in records():
        if not raw:
            continue
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("cp1254", errors="replace")
        # "\r\n" is one line end; a bare "\r" is a progress redraw - keep only its last state
        for part in text.rstrip("\r\n").split("\r"):
            if not part.strip():
                continue
            if part.startswith("PROGRESS "):  # "PROGRESS 0.4213 detail" from mobile_setup.py: the step's own progress
                try:
                    frac, _, detail = part[9:].partition(" ")
                    ui.package = ""
                    ui.part = ui.sub = max(ui.sub, min(0.999, float(frac)))
                except ValueError:
                    continue
                ui.last = detail.strip()
                ui.script_bytes(ui.last)
                if int(ui.sub * 20) != getattr(ui, "_logged", -1):  # the log gets every 5 %, not every redraw
                    ui._logged = int(ui.sub * 20)
                    ui.log.write(f"{int(ui.sub * 100):3d}% {detail.strip()}\n")
                continue
            if m := re.match(r"^Progress (\d+) of (\d+)\s*$", part):  # pip --progress-bar raw: bytes, not logged
                ui.raw_progress(int(m[1]), int(m[2]))
                continue
            ui.observe(part)
            ui.line(part)
            if ERR_LINE.search(part) or part.startswith(("[WARN]", "[ERROR]", "npm error")) or re.match(r"^\w+(Error|Exception):", part):
                ui.err = part.strip()
            if total_lines and count and count.search(part):
                seen += 1
                ui.count = (min(seen, total_lines), total_lines)
                ui.sub = min(0.90, seen / total_lines * 0.70)
                if not ui.package:
                    ui.part = ui.sub
    code = p.wait()
    ui.finish(code)
    return code


ERR_LINE = re.compile(r"^\s*(ERROR:|npm (ERR!|error)|error:|Error:)")
NET_ERR = re.compile(r"getaddrinfo|NewConnectionError|Name or service not known|ENOTFOUND|EAI_AGAIN|ECONNREFUSED|"
                     r"ETIMEDOUT|ConnectTimeout|Failed to establish a new connection|No matching distribution found|"
                     r"Could not find a version that satisfies", re.I)


# --- network ------------------------------------------------------------------------------------------------------
def system_proxy() -> dict:
    """pip, npm and playwright do not read the Windows Internet settings proxy by themselves - pass it on."""
    try:
        import urllib.request
        px = urllib.request.getproxies()
    except Exception:  # noqa: BLE001 - a broken registry value must not stop the installer
        return {}
    env = {}
    for scheme in ("https", "http"):
        val = px.get(scheme)
        if val and not (os.environ.get(f"{scheme.upper()}_PROXY") or os.environ.get(f"{scheme}_proxy")):
            env[f"{scheme.upper()}_PROXY"] = val if "://" in val else f"http://{val}"
    return env


NET_ENV = system_proxy()
NET_HOSTS = ("pypi.org", "files.pythonhosted.org", "registry.npmjs.org", "github.com")


def net_problem(tries: int = 3) -> str:
    """'' when the package servers can be reached, else a short reason. Retries a few times: a Wi-Fi that has just
    woken up or a VPN still connecting answers a few seconds later."""
    import socket
    why = ""
    for attempt in range(tries):
        for host in NET_HOSTS:
            try:
                if NET_ENV:  # behind a proxy only the proxy itself has to answer
                    from urllib.parse import urlsplit
                    u = urlsplit(next(iter(NET_ENV.values())))
                    socket.create_connection((u.hostname, u.port or 80), timeout=6).close()
                    return ""
                socket.create_connection((host, 443), timeout=6).close()
            except socket.gaierror:
                why = f"DNS: {host}"
                break
            except OSError as e:
                why = f"{host}: {e.strerror or e}"
                break
        else:
            return ""
        if attempt + 1 < tries:
            time.sleep(3)
    return why


OFFLINE = False
PIP_NET = ["--retries", "3", "--timeout", "25", "--disable-pip-version-check"]


# --- the steps themselves -------------------------------------------------------------------------------------------
def _fail(ui: UI, what: str) -> StepError:
    """A clear reason instead of a bare command name: the network, or the tool's own last ERROR line."""
    if OFFLINE or NET_ERR.search(ui.err or ""):
        return StepError(tr("net_lost" if not OFFLINE else "need_net", what=_missing(ui.err) or what))
    return StepError(ui.err[:160] if ui.err else what)


def _again(ui: UI, run, tries: int = 3) -> int:
    """Runs a download step; a failure that looks like the network (a dropped connection, an index page that did not
    load: "from versions: none") is retried after the connection answers again - what was downloaded stays cached."""
    code = run()
    for attempt in range(1, tries):
        if code == 0 or OFFLINE or not (NET_ERR.search(ui.err or "") or "versions: none" in (ui.err or "")):
            return code
        ui.line(tr("retry_net", n=attempt + 1, of=tries))
        for _ in range(20):  # up to ~2 minutes for the connection to come back
            if not net_problem(tries=1):
                break
            time.sleep(4)
        code = run()
    return code


def _missing(err: str) -> str:
    m = re.search(r"(?:requirement|found for) ([A-Za-z0-9_.\-\[\]]+)", err or "")
    return m.group(1) if m else ""


# --- required tools (2026-12-15) ------------------------------------------------------------------------------------
# Git, GitHub CLI and Node.js + npm are required; ffmpeg is an optional module (video, audio, voice). install.bat /
# install.sh only make sure Python 3.12 is there; these steps install the rest, in the console installer and in the
# setup wizard alike (setup_kit/wizard runs the same steps).
DEPS = {  # name: (command, version arguments, winget id, Homebrew formula, Linux packages)
    "git": ("git", ["--version"], "Git.Git", "git", "git"),
    "gh": ("gh", ["--version"], "GitHub.cli", "gh", "gh"),
    "node": ("node", ["--version"], "OpenJS.NodeJS.LTS", "node", "nodejs npm"),
    "ffmpeg": ("ffmpeg", ["-version"], "Gyan.FFmpeg", "ffmpeg", "ffmpeg"),
    "ngrok": ("ngrok", ["version"], "Ngrok.Ngrok", "ngrok", "ngrok"),
}
if os.name != "nt":  # desktop notifications whose click opens the finished chat (backend/app/notifier.py)
    DEPS["notify"] = ("terminal-notifier", ["-help"], "", "terminal-notifier", "") if sys.platform == "darwin" else \
        ("notify-send", ["--version"], "", "", "libnotify-bin xdg-utils")  # the names of apt; others in _linux_install
REQUIRED = ("git", "gh", "node") + (("notify",) if os.name != "nt" else ())
NOTIFY_PKGS = {"dnf": "libnotify xdg-utils", "pacman": "libnotify xdg-utils", "zypper": "libnotify-tools xdg-utils"}


def refresh_path() -> None:
    """A tool winget / Homebrew just installed is on the PATH of new processes only: read the PATH again now."""
    seen: list[str] = []
    parts = [os.environ.get("PATH", "")]
    if os.name == "nt":
        try:
            import winreg
            for hive, sub in ((winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
                              (winreg.HKEY_CURRENT_USER, "Environment")):
                try:
                    with winreg.OpenKey(hive, sub) as key:
                        parts.append(os.path.expandvars(winreg.QueryValueEx(key, "Path")[0]))
                except OSError:
                    pass
        except ImportError:
            pass
        la, ad, pf = os.environ.get("LOCALAPPDATA", ""), os.environ.get("APPDATA", ""), os.environ.get("ProgramFiles", "")
        parts += [rf"{la}\Microsoft\WindowsApps", rf"{la}\Microsoft\WinGet\Links", rf"{ad}\npm", rf"{pf}\nodejs",
                  rf"{pf}\Git\cmd", rf"{pf}\GitHub CLI"]
    else:
        parts += ["/opt/homebrew/bin", "/usr/local/bin", str(Path.home() / ".local" / "bin")]
    for chunk in parts:
        for d in chunk.split(os.pathsep):
            if d and d.lower() not in (x.lower() for x in seen):
                seen.append(d)
    os.environ["PATH"] = os.pathsep.join(seen)


def dep_version(name: str) -> str:
    """The tool's version line, or "" when it is missing or too old (Node.js 20+ with npm)."""
    cmd, args = DEPS[name][0], DEPS[name][1]
    exe = shutil.which(cmd)
    if not exe:
        return ""
    try:
        out = subprocess.run([exe, *args], capture_output=True, text=True, timeout=30, encoding="utf-8",
                             errors="replace", stdin=subprocess.DEVNULL).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""
    first = (out.strip().splitlines() or [""])[0].strip()
    if name == "notify":  # no version worth showing; a click needs xdg-open on Linux
        return cmd if sys.platform == "darwin" or shutil.which("xdg-open") else ""
    if name == "node":
        m = re.match(r"v(\d+)", first)
        if not m or int(m[1]) < 20 or not shutil.which("npm"):
            return ""
    return first[:80]


def _linux_install(ui, pkgs: str) -> int:
    mgr = next((m for m in ("apt-get", "dnf", "pacman", "zypper") if shutil.which(m)), "")
    if not mgr:
        raise StepError(f"no package manager found - install: {pkgs}")
    if pkgs == DEPS["notify"][4]:
        pkgs = NOTIFY_PKGS.get(mgr, pkgs)
    argv = {"apt-get": ["apt-get", "install", "-y"], "dnf": ["dnf", "install", "-y"],
            "pacman": ["pacman", "-S", "--noconfirm"], "zypper": ["zypper", "--non-interactive", "install"]}[mgr]
    return sh(ui, _elevated(argv + pkgs.split()))


def _elevated(argv: list[str]) -> list[str]:
    if os.geteuid() != 0:  # type: ignore[attr-defined]
        if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode == 0:
            argv = ["sudo", "-n", *argv]
        elif shutil.which("pkexec") and os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
            argv = ["pkexec", *argv]  # the desktop's own password dialog
        else:
            raise StepError("sudo " + " ".join(argv))
    return argv


def _pkg_install(ui, name: str) -> None:
    _, _, wid, brew, apt = DEPS[name]
    if os.name == "nt":
        if not shutil.which("winget"):
            raise StepError("WinGet (App Installer) is missing: https://aka.ms/getwinget")
        sh(ui, ["winget", "install", "--id", wid, "--exact", "--source", "winget", "--silent",
                "--accept-package-agreements", "--accept-source-agreements", "--disable-interactivity"])
    elif sys.platform == "darwin":
        if not shutil.which("brew"):
            raise StepError(f"Homebrew is needed (https://brew.sh), then: brew install {brew}")
        sh(ui, ["brew", "install", brew])
    else:
        _linux_install(ui, apt)
    refresh_path()
    if not dep_version(name):
        raise StepError(f"{name}: installed but not found on the PATH - open a new terminal and run setup again")


def step_deps(ui) -> str:
    refresh_path()
    missing = [n for n in REQUIRED if not dep_version(n)]
    for i, name in enumerate(missing):
        ui.sub = i / max(1, len(missing))
        _pkg_install(ui, name)
    return "ok"


def step_ngrok(ui) -> str:
    """The internet address of the MCP server (Settings > MCP > AI IQ 300 MCP > Internet address). Only the
    program: the user's ngrok account is entered in the app."""
    refresh_path()
    if not dep_version("ngrok"):
        _pkg_install(ui, "ngrok")
    return "ok"


def step_ffmpeg(ui) -> str:
    refresh_path()
    if not dep_version("ffmpeg"):
        _pkg_install(ui, "ffmpeg")
    return "ok"


PHP_PKGS = {"apt-get": "php-cli php-mbstring php-xml php-curl php-zip", "dnf": "php-cli php-mbstring php-xml php-pdo",
            "pacman": "php", "zypper": "php8 php8-mbstring php8-xmlreader php8-zip"}


def checkers(ui: UI, kinds: list[str]) -> str:
    """The code checkers a module brings (PHPStan with PHP, the Kotlin compiler with the mobile SDK): the app's own
    download code (backend/app/toolchain.py, SHA-256 checked), run in the app's environment. "" when all are there."""
    # run live (backend/checkers_setup.py prints PROGRESS lines with the bytes): the bar and the byte counter move
    # while PHPStan / the Kotlin compiler come down, instead of a silent wait
    out = LOG_DIR / f"checkers-{os.getpid()}.json"
    out.unlink(missing_ok=True)
    sh(ui, [str(VENV_PY), str(ROOT / "backend" / "checkers_setup.py"), "--out", str(out), *kinds],
       env={"AIIQ_DATA": str(Path(os.getenv("AIIQ_DATA") or ROOT / "data"))})
    try:
        st = json.loads(out.read_text(encoding="utf-8"))
        out.unlink(missing_ok=True)
    except (OSError, ValueError):
        st = {k: (ui.err or "no answer")[-200:] for k in kinds}
    ui.line("code check: " + ", ".join(f"{k} {v}" for k, v in st.items()))
    bad = [f"{k}: {v}" for k, v in st.items() if v not in ("phpstan.phar", "kotlinc", "dotnet", "sdcpp")]
    return "; ".join(bad)


def step_tools(ui: UI) -> str:
    if not _php_exe() and not OFFLINE:
        if os.name == "nt":
            sh(ui, ["winget", "install", "--id", "PHP.PHP.8.4", "--exact", "--silent",
                    "--accept-source-agreements", "--accept-package-agreements"])
        elif sys.platform == "darwin":
            if shutil.which("brew"):
                sh(ui, ["brew", "install", "php"])
        else:
            mgr = next((m for m in PHP_PKGS if shutil.which(m)), "")
            if mgr:
                _linux_install(ui, PHP_PKGS[mgr])
        refresh_path()
    if not _php_exe():
        ui.cur.note = "PHP"
        return "warn"
    # just installed: php may be only in winget's package folder, and checkers_setup.py looks for it on the PATH
    if not shutil.which("php"):
        os.environ["PATH"] = os.pathsep.join([str(Path(_php_exe()).parent), os.environ.get("PATH", "")])
    note = _php_extensions(ui) or "PHP"
    if not OFFLINE and (bad := checkers(ui, ["php"])):  # the PHP module is not complete without its code check
        ui.cur.note = f"{note} · PHPStan: {bad}"
        return "warn"
    ui.cur.note = f"{note} + PHPStan" if (_data() / "bin/phpstan.phar").is_file() else note
    return "ok"


def _php_exe() -> str:
    """php on PATH, or the one winget just put in its package folder (PATH of this process is not refreshed)."""
    if found := shutil.which("php"):
        return found
    base = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    return next((str(p) for p in sorted(base.glob("PHP.PHP.*/php.exe"), reverse=True)), "") if base.is_dir() else ""


def php_ready(data: Path) -> bool:
    """PHP counts with its extensions and its code check (PHPStan): the module installs all three. The step is skipped by
    this same test; it looked at PHP alone, so a missing PHPStan was never installed by running the setup again."""
    return bool(_php_exe()) and ((data / "bin/php.ini").is_file() or os.name != "nt") and (data / "bin/phpstan.phar").is_file()


def dotnet_sdk(data: Path) -> str:
    """The .NET SDK the app uses (toolchain.dotnet_exe makes the same choice): its own, else one on this computer."""
    name = "dotnet.exe" if os.name == "nt" else "dotnet"
    for exe in (data / "bin" / "dotnet" / name, Path(shutil.which("dotnet") or "")):
        if exe.name and exe.is_file() and any((Path(os.path.realpath(exe)).parent / "sdk").glob("*/Roslyn/bincore/csc.dll")):
            return str(exe)
    return ""


def _php_extensions(ui: UI) -> str:
    """The extensions bundled with the Windows PHP (openssl, curl, mbstring, zip, intl, gd, sodium ...) switched on:
    winget's build loads almost none of them, so Composer and many PHP tasks failed. The same code as the app's start
    (backend/app/php_setup.py, standard library only); the setting is kept for the user, so every php - also one
    started outside the app - reads it. The user's own php.ini is not changed."""
    php = _php_exe()
    if not php or sys.platform != "win32":
        return ""
    try:
        sys.path.insert(0, str(ROOT / "backend"))
        from app.php_setup import ensure_extensions  # noqa: PLC0415
        data = Path(os.environ.get("AIIQ_DATA") or ROOT / "data")
        status, env = ensure_extensions(php, data / "bin")
    except Exception as e:  # noqa: BLE001 - PHP works without them; the app tries again at every start
        ui.line(f"php extensions: {e}")
        return ""
    ui.line(f"php extensions: {status}")
    import winreg  # noqa: PLC0415
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_SET_VALUE) as key:
        for name, value in env.items():
            winreg.SetValueEx(key, name, 0, winreg.REG_EXPAND_SZ, value)
            os.environ[name] = value
    if env:  # new windows and terminals see the variable without a sign-out
        import ctypes  # noqa: PLC0415
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 5000, None)
    return "php+" + status.split("+")[-1] if "+" in status else ""


def step_venv(ui: UI) -> str:
    if intact("venv"):
        return "ok"
    if (ROOT / ".venv").exists() and not (ROOT / ".venv" / "pyvenv.cfg").exists():
        if any((ROOT / ".venv").iterdir()):
            raise StepError("Incomplete .venv / Eksik .venv. Rename .venv and retry.")
    if (ROOT / ".venv" / "pyvenv.cfg").exists():
        cfg = (ROOT / ".venv" / "pyvenv.cfg").read_text(encoding="utf-8", errors="replace")
        if not re.search(r"(?m)^version = 3\.12\.", cfg):
            raise StepError(".venv uyumsuz / incompatible. Rename .venv and retry.")
    if sh(ui, [sys.executable, "-m", "venv", str(ROOT / ".venv")]) != 0:
        raise StepError("python -m venv")
    return "ok"


def step_pip(ui: UI) -> str:
    if not OFFLINE:  # optional: an old pip still installs everything
        sh(ui, [str(VENV_PY), "-m", "pip", "install", "--upgrade", "pip", *PIP_NET])
    reqs = [ln for ln in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]
    # offline: --no-index passes when everything is already installed and names the first missing package if not
    # --progress-bar raw: "Progress <bytes> of <size>" per file, so the wizard shows real bytes and the real total
    code = _again(ui, lambda: sh(ui, [str(VENV_PY), "-m", "pip", "install", "-r", "requirements.txt", *PIP_NET,
                                      "--progress-bar", "raw", *(["--no-index"] if OFFLINE else [])],
                                 total_lines=len(reqs), count=re.compile(r"^(Collecting|Requirement already satisfied)\b")))
    if code != 0:
        raise _fail(ui, "pip install -r requirements.txt")
    ui.cur.note = f"{len(reqs)}" + (f" · {tr('offline')}" if OFFLINE else "")
    return "ok"


def _chromium_lacks() -> list[str]:
    """Linux: the system libraries that the installed Chromium does not find."""
    if not sys.platform.startswith("linux") or not shutil.which("ldd"):
        return []
    found = [p for d in _chromium_dirs() for n in ("chrome", "chrome-headless-shell") for p in d.glob(f"*/{n}")]
    out = "".join(subprocess.run(["ldd", str(p)], capture_output=True, text=True).stdout for p in found)
    return sorted(set(re.findall(r"(\S+) => not found", out)))


def _chromium_ready() -> bool:
    return any(d.name.startswith("chromium-") for d in _chromium_dirs())


def _chromium_dirs() -> list[Path]:
    cache = Path(os.environ.get("LOCALAPPDATA", Path.home())) if os.name == "nt" else (
        Path.home() / "Library/Caches" if sys.platform == "darwin" else Path(os.getenv("XDG_CACHE_HOME", Path.home() / ".cache")))
    base = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or cache / "ms-playwright")
    return list(base.glob("chromium*-*")) if base.is_dir() else []


def step_browser(ui: UI) -> str:
    if OFFLINE:
        ui.cur.note = tr("offline")
        return "ok" if _chromium_ready() else "warn"
    if sh(ui, [str(VENV_PY), "-m", "playwright", "install", "chromium"]) == 0:
        if not _chromium_lacks():
            return "ok"
        # a Linux without a desktop (server, WSL) has no NSS / ALSA: Chromium was there and never started (2026-12-24)
        deps = [str(VENV_PY), "-m", "playwright", "install-deps", "chromium"]
        try:
            sh(ui, _elevated(deps))
        except StepError:
            pass  # no password at hand: the line below says what to run
        if not _chromium_lacks():
            return "ok"
        ui.cur.note = "sudo " + " ".join(f"'{a}'" if " " in a else a for a in deps)
        return "warn"
    ui.cur.note = (ui.err or "")[:120]
    return "warn"


def _npm() -> str:
    return shutil.which("npm.cmd") or shutil.which("npm") or "npm"


def step_npm(ui: UI) -> str:
    if OFFLINE:
        if (ROOT / "frontend" / "node_modules" / "vite").is_dir():
            ui.cur.note = tr("offline")
            return "ok"
        raise StepError(tr("need_net", what="frontend/node_modules"))
    if _again(ui, lambda: sh(ui, [_npm(), "install", "--no-fund", "--no-audit"], cwd=ROOT / "frontend",
                             total_lines=60, count=re.compile(r"added|changed|http fetch|reify"))) != 0:
        raise _fail(ui, "npm install")
    return "ok"


# Each CLI must actually launch. An orphaned npm shim is not an installation.
# (name, command, winget id, npm package); each one is its own module "agent.<command>" (2026-12-16).
AGENTS = (
    ("Codex CLI", "codex", "OpenAI.Codex", "@openai/codex"),
    ("Claude Code", "claude", "Anthropic.ClaudeCode", "@anthropic-ai/claude-code"),
    ("Antigravity CLI", "agy", "Google.AntigravityCLI", None),
)
AGENT_MOD = {a[1]: f"agent.{a[1]}" for a in AGENTS}
AGENT_DEFAULT = ("agent.codex", "agent.claude", "agent.agy")  # what the older single "agents" module meant
AGENT_MB = {"codex": 60, "claude": 70, "agy": 40}  # download of one install (npm / winget), MB


def agent_spec(cmd: str) -> tuple:
    return next(a for a in AGENTS if a[1] == cmd)


# Desktop apps that carry their own copy of a CLI (user decision 2026-12-16): while such an app is there, its agent
# counts as installed and is never removed here; without it, the module installs and removes like any other.
DESKTOP = {"codex": ("ChatGPT", ("OpenAI/Codex/bin/*/codex.exe",)),
           "claude": ("Claude", ("Programs/Claude*/**/claude-code/*/*/claude.exe",)),
           "agy": ("Antigravity", ("Programs/Antigravity*/bin/agy.exe", "Programs/Antigravity*/resources/app/bin/agy.exe"))}


def cli_origin(path: Path) -> tuple[str, str]:
    """Where a found CLI comes from: (kind, owner app). kind: npm · winget · native (its own installer, ~/.local/bin)
    · app (inside a desktop app: ChatGPT's Codex, the Claude app's Claude Code ... - never deleted here) · other."""
    p = str(path).replace("/", "\\").lower()
    if "\\openai\\codex\\bin\\" in p:
        return "app", "ChatGPT"
    if "\\claude\\claude-code\\" in p or "anthropicpbc.claude_" in p or "\\packages\\claude_" in p:
        return "app", "Claude"
    if "\\winget\\" in p:
        return "winget", ""
    if path.suffix.lower() in (".cmd", ".ps1") or "\\npm\\" in p or "\\node_modules\\" in p:
        return "npm", ""
    if path.parent == Path.home() / ".local" / "bin":
        return "native", ""
    # any other program folder (%LOCALAPPDATA%\Programs\<app>, Program Files\<app>, WindowsApps): a desktop app's copy
    if m := re.search(r"\\(?:appdata\\local\\programs|program files(?: \(x86\))?|windowsapps)\\([^\\]+)\\", p):
        owner = str(path).replace("/", "\\")[m.start(1):m.end(1)]  # same indices: p is this string, lower-cased
        return "app", owner.split("_")[0].replace("OpenAI.", "")
    return "other", ""


def cli_copies(cmd: str, wid: str) -> list[tuple[Path, str, str]]:
    """Every copy of a CLI on this computer (a file check, nothing is run): (path, kind, owner), one per real file."""
    out, seen = [], set()
    for path in cli_candidates(cmd, wid):
        try:
            if not path.is_file():
                continue
            real = path.resolve()
        except OSError:
            continue
        if real in seen:
            continue
        seen.add(real)
        out.append((path, *cli_origin(path)))
    return out


def cli_candidates(cmd, wid):
    home = Path.home()
    local = Path(os.getenv("LOCALAPPDATA", home / "AppData/Local"))
    roaming = Path(os.getenv("APPDATA", home / "AppData/Roaming"))
    prefix = os.environ.get("NPM_CONFIG_PREFIX")
    dirs = [home / ".local/bin", roaming / "npm", local / "Microsoft/WinGet/Links",
            Path(os.getenv("ProgramFiles", "C:/Program Files")) / "WinGet/Links"]
    if prefix:
        dirs.append(Path(prefix))
    for ext in (".exe", ".cmd"):
        if hit := shutil.which(cmd + ext):
            yield Path(hit)
        for folder in dirs:
            yield folder / (cmd + ext)
    if cmd == "codex":
        yield from (local / "OpenAI/Codex/bin").glob("*/codex.exe")
    if cmd == "claude":
        yield from (roaming / "Claude/claude-code").glob("*/*/claude.exe")
        for pkg in ("AnthropicPBC.Claude_*", "Claude_*"):  # the Claude app (MSIX) keeps its own copy
            yield from (local / "Packages").glob(f"{pkg}/LocalCache/Roaming/Claude/claude-code/*/*/claude.exe")
    if os.name == "nt":
        for pattern in DESKTOP.get(cmd, ("", ()))[1]:  # a desktop app's own copy
            yield from local.glob(pattern)
    for base in (local / "Microsoft/WinGet/Packages", dirs[3].parent / "Packages") if wid else ():
        yield from base.glob(f"{wid}_*/**/{cmd}.exe")
    if not prefix and cmd != "agy":
        try:
            result = subprocess.run([_npm(), "prefix", "-g"], capture_output=True, text=True, timeout=12)
            if result.returncode == 0 and result.stdout.strip():
                yield Path(result.stdout.strip()) / (cmd + ".cmd")
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass


def find_cli(cmd, wid):
    seen = set()
    for path in cli_candidates(cmd, wid):
        if path in seen or not path.is_file():
            continue
        seen.add(path)
        try:
            test = subprocess.run([str(path), "--version"], capture_output=True, timeout=15,
                                  stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
        except (OSError, subprocess.TimeoutExpired):
            continue
        version = (test.stdout or test.stderr).strip()
        if test.returncode == 0 and re.search(r"\d+\.\d+", version):
            return path, version.splitlines()[0]
    return None


def step_agent(ui: UI, cmd: str) -> str:
    """One coding agent (its own module): npm first, then WinGet; it counts only when `<cmd> --version` answers."""
    name, _, wid, package = agent_spec(cmd)
    me = ui.cur
    found = find_cli(cmd, wid)
    if not found and OFFLINE:
        me.note = tr("offline")
        return "warn"
    attempts = []
    if package and shutil.which("npm.cmd" if os.name == "nt" else "npm"):
        attempts.append([_npm(), "install", "--global", package, "--no-fund", "--no-audit"])
    if wid and os.name == "nt" and shutil.which("winget"):
        attempts.append(["winget", "install", "--id", wid, "--exact", "--source", "winget",
                         "--silent", "--disable-interactivity", "--accept-source-agreements",
                         "--accept-package-agreements"])
    reasons = []
    for i, argv in enumerate(attempts):
        if found:
            break
        ui.sub = i / max(1, len(attempts))
        code = sh(ui, argv)
        found = find_cli(cmd, wid)
        if not found:
            detail = ui.err or ("--version failed" if not code else ui.last)
            reasons.append(f"{Path(argv[0]).name} ({code}) {detail}")
            if code == 0:  # Avoid installing a second copy after a successful package operation.
                break
    if found:
        path, version = found
        ui.line(f"[OK] {name} | {version} | {path}")
        me.note = f"{version} · {path}"
        os.environ["PATH"] = str(path.parent) + os.pathsep + os.environ["PATH"]
        return "ok"
    me.note = " / ".join(reasons) or "npm / WinGet unavailable"
    return "warn"


def step_build(ui: UI) -> str:
    if sh(ui, [_npm(), "run", "build"], cwd=ROOT / "frontend", total_lines=12,
          count=re.compile(r"transforming|rendering|computing|built in|modules")) != 0:
        raise StepError((ui.err or "npm run build")[:160])
    return "ok"


def step_voices(ui: UI) -> str:
    """Default local voices (data/tts): offline speech from the first start; a failure is only a warning (the app
    falls back to the online voices and downloads others from Settings > Voices)."""
    me = next(s for s in ui.steps if s.key == "voices")
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    code = sh(ui, [str(VENV_PY), str(ROOT / "backend" / "voice_setup.py")])
    if code != 0:
        me.note = (ui.err or "")[:120]
    return "ok" if code == 0 else "warn"


TTS_PICK: list[str] = []  # what ask_tts chose: tiers (light / medium / all) or pack names


def step_tts(ui: UI) -> str:
    """The chosen Turkish voice packs (backend/voice_packs.py): each pack in its own environment, PyTorch picked for
    this computer by uv. A pack that fails is a warning; the app works without it."""
    me = next(s for s in ui.steps if s.key == "tts")
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    code = sh(ui, [str(VENV_PY), str(ROOT / "backend" / "voice_packs.py"), *TTS_PICK])
    if code != 0:
        me.note = (ui.err or "")[:120]
    return "ok" if code == 0 else "warn"


def nvidia_gb() -> float:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return 0.0
    try:
        out = subprocess.run([exe, "--query-gpu=memory.total", "--format=csv,noheader,nounits"], capture_output=True,
                             text=True, timeout=10).stdout
        return round(max(float(x) for x in out.split() if x.replace(".", "").isdigit()) / 1024, 1)
    except (OSError, subprocess.SubprocessError, ValueError):
        return 0.0


def ask_tts() -> list[str]:
    """The voice-pack question: none, a tier, everything, or chosen packs. AIIQ_TTS=light|medium|all|0|"seda xtts"
    answers it without asking (unattended installs)."""
    names = tr("tts_names").split()
    pre = os.environ.get("AIIQ_TTS", "").strip().lower()
    choice = {"0": [], "no": [], "1": ["light"], "light": ["light"], "2": ["light", "medium"],
              "medium": ["light", "medium"], "3": ["all"], "all": ["all"], "5": ["all", "--force"],
              "force": ["all", "--force"]}
    if pre:
        if pre == "all --force":
            return ["all", "--force"]
        return choice.get(pre, [x for x in pre.split() if x in names or x == "--force"])
    gb = nvidia_gb()
    print(f"\n {C['b']}{tr('tts_title')}{C['r']}")
    print(f"   {C['d']}{tr('tts_hw_cuda', gb=gb) if gb else tr('tts_hw_cpu')}{C['r']}")
    for i in range(6):
        if i == 5 and gb:
            continue  # with an NVIDIA GPU "all" already installs the GPU packs
        print(f"   {C['cy']}{i}{C['r']}) {tr(f'tts_{i}')}")
    print(f"   {C['d']}{tr('tts_lic')}{C['r']}")
    if not sys.stdin or not sys.stdin.isatty():
        return []
    try:
        ans = input(" " + tr("tts_ask")).strip() or "1"
        if ans == "4":
            info = pack_table()
            for i, n in enumerate(names, 1):
                row = info.get(n, {})
                mark = "" if row.get("fit", "ok") != "no" else f"  {C['ye']}{tr('tts_needs_gpu')}{C['r']}"
                print(f"   {C['cy']}{i:>2}{C['r']}) {n:11} {row.get('label', '')}{mark}")
            raw = input(" " + tr("tts_pick")).strip().lower().replace(",", " ").split()
            out = [names[int(x) - 1] if x.isdigit() and 0 < int(x) <= len(names) else x for x in raw]
            return list(dict.fromkeys(x for x in out if x in names))
    except EOFError:
        return []
    return choice.get(ans, ["light"])


def pack_table() -> dict:
    """Every pack's size, licence and whether it fits this computer, from backend/app/voice/packs.py (the same
    registry the app uses), so the list here never drifts from it."""
    try:
        sys.path.insert(0, str(ROOT / "backend"))
        from app.voice import packs  # noqa: PLC0415
        out = {}
        for e, p in packs.PACKS.items():
            f = packs.fit(e)
            nc = "" if p.get("commercial", True) else f", {tr('tts_nc')}"
            out[e] = {"fit": f["state"], "mb": p["mb"], "label": f"{p['name']} ({p['license']}{nc})"}
        return out
    except Exception:  # noqa: BLE001 - the venv is not ready yet: names alone still work
        return {}


def step_mobile(ui: UI) -> str:
    me = next(s for s in ui.steps if s.key == "mobile")
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    # mobile_setup.py reports "PROGRESS <0..1> <detail>" (bytes downloaded, sdkmanager's own %) -> live bars + ETA
    if os.name != "nt":
        java = shutil.which("java")
        info = subprocess.run([java, "-version"], capture_output=True, text=True) if java else None
        if not info or not re.search(r'version "(1[7-9]|[2-9]\d)', info.stderr + info.stdout):
            for pm, args in (("brew", ["install", "--cask", "temurin@17"]),
                             ("apt-get", ["install", "-y", "openjdk-17-jdk"]),
                             ("dnf", ["install", "-y", "java-17-openjdk"]),
                             ("pacman", ["-S", "--needed", "--noconfirm", "jdk17-openjdk"])):
                if shutil.which(pm):
                    prefix = ["sudo"] if pm != "brew" and os.geteuid() else []
                    ui.begin("Java 17", 90)
                    with ui.lock:
                        ui.clear()
                        ui.finish(subprocess.call(prefix + [pm, *args]))
                    break
    if "flutter" in MOBILE_PARTS and sys.platform.startswith("linux"):
        mgr = next((m for m in FLUTTER_PKGS if shutil.which(m)), "")
        if mgr:
            _linux_install(ui, FLUTTER_PKGS[mgr])
    code = sh(ui, [str(VENV_PY), str(ROOT / "backend" / "mobile_setup.py"), "--parts", ",".join(MOBILE_PARTS or ["sdk"])])
    if code != 0:
        me.note = (ui.err or "")[:120]
    return "ok" if code == 0 else "warn"


MOBILE_PARTS: list[str] = []  # the chosen parts of the mobile module (sdk / emulator / maestro / flutter)
# what Flutter needs on Linux besides the SDK (docs.flutter.dev, Linux setup); macOS and Windows need only git (deps)
FLUTTER_PKGS = {"apt-get": "curl git unzip xz-utils zip libglu1-mesa", "dnf": "curl git unzip xz zip mesa-libGLU",
                "pacman": "curl git unzip xz zip glu", "zypper": "curl git unzip xz zip Mesa-libGLU1"}


def step_llamacpp(ui: UI) -> str:
    """llama.cpp's official llama-server build into data/bin/llama.cpp (backend/llamacpp_setup.py, PROGRESS lines).
    It runs the GGUF files Ollama already has and saves each local chat's KV cache to disk. A failure is a warning:
    Ollama keeps working without it."""
    me = next(s for s in ui.steps if s.key == "llamacpp")
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    code = sh(ui, [str(VENV_PY), str(ROOT / "backend" / "llamacpp_setup.py")])
    if code != 0:
        me.note = (ui.err or ui.last or "")[:120]
    return "ok" if code == 0 else "warn"


def _lmstudio() -> str:
    """LM Studio on this computer: the program, or its headless form (`llmster`). `lms` alone does not count: it stays
    in ~/.lmstudio with the user's models when the program is removed, and the module could then not be installed again."""
    home = Path.home()
    spots = [Path(os.environ.get("LOCALAPPDATA", home)) / "Programs" / "LM Studio" / "LM Studio.exe",
             Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "LM Studio" / "LM Studio.exe",
             Path("/Applications/LM Studio.app"), home / ".lmstudio" / "llmster"]
    return next((str(p) for p in spots if p.exists()), "")


def step_lmstudio(ui: UI) -> str:
    me = next(s for s in ui.steps if s.key == "lmstudio")
    if _lmstudio():
        me.note = tr("found")
        return "ok"
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    sh(ui, ["winget", "install", "--id", "ElementLabs.LMStudio", "--exact", "--silent",
            "--accept-source-agreements", "--accept-package-agreements"])
    if not _lmstudio():
        me.note = (ui.err or ui.last or "")[:120]
        return "warn"
    return "ok"


def step_colibri(ui: UI) -> str:
    """The Colibri engine into data/bin/colibri (backend/colibri_setup.py). Models are the user's own step."""
    me = next(s for s in ui.steps if s.key == "colibri")
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    code = sh(ui, [str(VENV_PY), str(ROOT / "backend" / "colibri_setup.py")])
    if code != 0:
        me.note = (ui.err or ui.last or "")[:120]
    return "ok" if code == 0 else "warn"


def step_dotnet(ui: UI) -> str:
    """The .NET SDK into data/bin/dotnet (the app's own download code, SHA-512 checked): C# builds and the C# code check."""
    me = next(s for s in ui.steps if s.key == "dotnet")
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    if bad := checkers(ui, ["csharp"]):
        me.note = bad[:160]
        return "warn"
    return "ok"


def step_imagegen(ui: UI) -> str:
    """The free local image engine into data/bin/sdcpp: stable-diffusion.cpp's CPU build and SD-Turbo, SHA-256 checked."""
    me = next(s for s in ui.steps if s.key == "imagegen")
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    if bad := checkers(ui, ["image"]):
        me.note = bad[:160]
        return "warn"
    return "ok"


PACKS_PICK: list[str] = []  # the chosen video programs (setup_kit/catalog.py PACKS)


def step_packs(ui: UI) -> str:
    """The video programs whole into data/video (backend/app/skillpacks.py). One that fails is a warning."""
    me = next(s for s in ui.steps if s.key == "packs")
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    code = sh(ui, [str(VENV_PY), "-m", "app.skillpacks", "install", *PACKS_PICK], cwd=ROOT / "backend")
    if code != 0:
        me.note = (ui.err or ui.last or "")[:120]
    return "ok" if code == 0 else "warn"


def packs_here() -> set[str]:
    return {p.parent.name for p in (_data() / "video").glob("*/index.json")} & set(catalog.PACKS)


# --- Docker + SearXNG (optional) -----------------------------------------------------------------------------------
# The app's web research uses SearXNG first when Settings > Web and media has its address (backend/app/tools/web.py).
SX_PORT = 8888
SX_URL = f"http://127.0.0.1:{SX_PORT}"
SX_NAME = "aiiq-searxng"
SX_IMAGE = "searxng/searxng:latest"
SX_DIR = ROOT / "data" / "searxng"


def _docker() -> str:
    found = shutil.which("docker")
    if found:
        return found
    if os.name == "nt":  # installed in this run: not on this process's PATH yet
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),):
            p = Path(base) / "Docker" / "Docker" / "resources" / "bin" / "docker.exe"
            if p.is_file():
                return str(p)
    return ""


def _docker_up(exe: str) -> bool:
    try:
        return subprocess.run([exe, "info", "--format", "{{.ServerVersion}}"], capture_output=True,
                              timeout=20).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def searxng_ok() -> bool:
    """SearXNG answers a JSON search on its port (the format the app asks for)."""
    import urllib.request
    try:
        with urllib.request.urlopen(f"{SX_URL}/search?q=test&format=json", timeout=6) as r:
            return r.status == 200 and b"results" in r.read(200000)
    except Exception:  # noqa: BLE001 - not there yet
        return False


SX_BACKEND = ["auto"]  # "docker" when the Docker module is chosen, else auto (Docker when it runs, else WSL)


def sx_backend() -> str:
    """How this app's SearXNG runs: docker · wsl · "" (not installed)."""
    try:
        return str(json.loads((SX_DIR / "state.json").read_text(encoding="utf-8")).get("backend") or "")
    except (OSError, ValueError, AttributeError):
        return ""


def sx_installed() -> bool:
    """Installed by this app (data/searxng/state.json). It runs only while the app runs, so "answers now" is not
    the test (the app starts it again by itself)."""
    try:
        return bool(json.loads((SX_DIR / "state.json").read_text(encoding="utf-8")).get("backend"))
    except (OSError, ValueError):
        return False


KERNEL_GONE = re.compile(r"kernel file is not found|requires an update to its kernel component|"
                         r"çekirdek dosyası bulunamadı|çekirdek bileşenine yönelik bir güncelleştirme", re.I)


def wsl_kernel_missing() -> bool:
    """WSL 2 is there but its kernel is not (measured 2026-12-16: after Docker Desktop's install/removal `wsl --status`
    said "The WSL 2 kernel file is not found" and every distro, Docker and SearXNG stopped working)."""
    exe = shutil.which("wsl.exe") if os.name == "nt" else ""
    if not exe:
        return False
    try:
        r = subprocess.run([exe, "--status"], capture_output=True, timeout=40, env={**os.environ, "WSL_UTF8": "1"})
    except (OSError, subprocess.TimeoutExpired):
        return False
    raw = (r.stdout or b"") + (r.stderr or b"")
    text = raw.decode("utf-16-le", "replace") if raw.count(b"\x00") > len(raw) // 4 else raw.decode("utf-8", "replace")
    return bool(KERNEL_GONE.search(text.replace("\x00", "")))


WSL_KERNEL = [False]  # the plan saw the kernel error in the Ubuntu probe: the WSL step updates it first


def ensure_wsl_kernel(ui: UI, force: bool = False) -> bool:
    """`wsl --update` (UAC) when the kernel is missing. Distros and their data are not touched.
    force: the error came from starting a distro (`wsl --status` does not always repeat it)."""
    if not force and not wsl_kernel_missing():
        return True
    ui.line(tr("wsl_kernel"))
    for args in ("'--update'", "'--update','--web-download'"):
        sh(ui, ["powershell", "-NoProfile", "-Command",
                f"Start-Process wsl.exe -ArgumentList {args} -Verb RunAs -Wait -WindowStyle Hidden"])
        if not wsl_kernel_missing() and not (force and (wsl_check() or {}).get("blocked")):
            return True
    return False


def docker_engine(ui: UI, wait: int = 300) -> bool:
    """Docker's engine answers, else Docker Desktop is opened and waited for (its first start takes minutes)."""
    exe = _docker()
    if not exe:
        return False
    if _docker_up(exe):
        return True
    app = Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Docker" / "Docker" / "Docker Desktop.exe"
    if os.name != "nt" or not app.is_file():
        return False
    ui.line(tr("docker_wait"))
    ui.begin("Docker Desktop", wait)
    subprocess.Popen([str(app)], creationflags=0x00000008 | 0x00000200)  # DETACHED_PROCESS | NEW_PROCESS_GROUP
    t0 = time.monotonic()
    while time.monotonic() - t0 < wait:
        ui.part = (time.monotonic() - t0) / wait
        if _docker_up(exe):
            ui.finish(0)
            return True
        time.sleep(3)
    ui.finish(1)
    return False


def step_searxng(ui: UI) -> str:
    """SearXNG in Docker or as a WSL2 Ubuntu service (backend/searxng_setup.py: PROGRESS lines -> live bar).
    Docker chosen or installed: Docker only (its engine is started and waited for; no silent switch to WSL, which
    failed on 2026-12-16 with a missing WSL kernel while Docker had just been installed)."""
    me = next(s for s in ui.steps if s.key == "searxng")
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    backend = "docker" if SX_BACKEND[0] == "docker" or _docker() else SX_BACKEND[0]
    if os.name == "nt" and not ensure_wsl_kernel(ui):  # both Docker Desktop and the WSL service need it
        me.note = tr("wsl_kernel_fail")
        return "warn"
    if backend == "docker" and not docker_engine(ui):
        me.note = tr("docker_down")
        return "warn"
    code = sh(ui, [str(VENV_PY), str(ROOT / "backend" / "searxng_setup.py"), "--backend", backend])
    if code != 0:
        me.note = re.sub(r"^\[(WARN|ERROR)\]\s*", "", ui.err or ui.last or f"exit {code}")[:300]
        return "warn"
    me.note = SX_URL
    return "ok"


def step_docker(ui: UI) -> str:
    me = next(s for s in ui.steps if s.key == "docker")
    if _docker():
        me.note = tr("found")
        return "ok"
    if os.name != "nt":
        me.note = tr("sx_no_docker")
        return "warn"
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    sh(ui, ["winget", "install", "--id", "Docker.DockerDesktop", "--exact", "--silent",
            "--accept-source-agreements", "--accept-package-agreements"])
    if not _docker():
        me.note = tr("sx_restart")
        return "warn"
    if not ensure_wsl_kernel(ui):  # Docker Desktop runs on WSL 2: without its kernel the engine never starts
        me.note = tr("wsl_kernel_fail")
        return "warn"
    return "ok"


def app_jdk() -> str:
    try:
        jdk = json.loads((ROOT / "data" / "mobile" / "paths.json").read_text(encoding="utf-8")).get("jdk") or ""
    except (OSError, ValueError):
        jdk = ""
    return jdk if jdk and (Path(jdk) / "bin" / "java.exe").is_file() else ""


_SYS_ENV = r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"


def _reg_path(hive, sub: str) -> list[str]:
    import winreg
    try:
        with winreg.OpenKey(hive, sub) as key:
            return [x for x in str(winreg.QueryValueEx(key, "Path")[0]).split(";") if x.strip()]
    except OSError:
        return []


def java_shadow(jdk: str) -> str:
    """The folder of another java.exe that a new terminal finds before the app's JDK ("" when none): Windows puts the
    system PATH before the user's, so Oracle's java8path there answered a bare "java" with Java 8 although JAVA_HOME
    and the user PATH named JDK 21 and the wizard showed the step as done (user, 2026-12-21)."""
    import winreg
    want = os.path.normcase(os.path.abspath(str(Path(jdk) / "bin")))
    for x in _reg_path(winreg.HKEY_LOCAL_MACHINE, _SYS_ENV) + _reg_path(winreg.HKEY_CURRENT_USER, "Environment"):
        d = os.path.normcase(os.path.abspath(os.path.expandvars(x.strip().rstrip("\\"))))
        if d == want:
            return ""
        if (Path(d) / "java.exe").is_file():
            return d
    return ""


def java_env_ok() -> bool:
    """The app's JDK is the user's JAVA_HOME, its bin folder is on the PATH, and no other Java comes before it there
    (what step_java writes)."""
    jdk = app_jdk()
    if os.name != "nt" or not jdk:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            home = str(winreg.QueryValueEx(key, "JAVA_HOME")[0])
            try:
                path = str(winreg.QueryValueEx(key, "Path")[0])
            except OSError:
                path = ""
    except OSError:
        return False
    bin_dir = str(Path(jdk) / "bin").rstrip("\\").lower()
    same = lambda a, b: os.path.normcase(os.path.abspath(os.path.expandvars(a.rstrip("\\")))) == \
        os.path.normcase(os.path.abspath(b))  # noqa: E731
    return bool(home) and same(home, jdk) and any(x and same(x, bin_dir) for x in path.split(";")) and not java_shadow(jdk)


def step_java(ui: UI) -> str:
    """The portable JDK (data/mobile/jdk) on the user's PATH and as JAVA_HOME, so terminals outside the app see it
    too. Only the user's own environment changes (HKCU), never the system's; nothing is removed."""
    me = next(s for s in ui.steps if s.key == "java")
    jdk = app_jdk()
    if not jdk or os.name != "nt":
        me.note = tr("java_none")
        return "warn"
    import ctypes
    import winreg
    bin_dir = str(Path(jdk) / "bin")
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
        try:
            path, kind = winreg.QueryValueEx(key, "Path")
        except OSError:
            path, kind = "", winreg.REG_EXPAND_SZ
        parts = [x for x in path.split(";") if x]
        if not any(x.rstrip("\\").lower() == bin_dir.lower() for x in parts):
            winreg.SetValueEx(key, "Path", 0, kind, ";".join([bin_dir, *parts]))
        winreg.SetValueEx(key, "JAVA_HOME", 0, winreg.REG_SZ, jdk)
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 5000, None)  # WM_SETTINGCHANGE
    # Windows puts the system PATH before the user's: an older Java there (Oracle's java8path) still answers a bare
    # "java". The JDK goes to the front of the system PATH then (administrator permission, UAC); nothing is removed.
    other = java_shadow(jdk)
    if other:
        ps = ("$p='HKLM:\\" + _SYS_ENV + "'; $v=(Get-Item $p).GetValue('Path','','DoNotExpandEnvironmentNames'); "
              f"Set-ItemProperty -Path $p -Name Path -Type ExpandString -Value ('{bin_dir};' + $v)")
        import base64
        enc = base64.b64encode(ps.encode("utf-16-le")).decode()  # no quoting through two shells
        sh(ui, ["powershell", "-NoProfile", "-Command",
                f"Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList '-NoProfile','-EncodedCommand','{enc}'"])
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 5000, None)
        if java_shadow(jdk):
            me.note = tr("java_still", p=other)
            return "warn"
        me.note = tr("java_first", p=other)
        return "ok"
    me.note = jdk
    return "ok"


def step_wsl(ui: UI) -> str:
    """WSL2 + Ubuntu + Apache + PHP + MySQL + phpMyAdmin (backend/wsl_setup.py: PROGRESS lines -> live bar + ETA).
    Exit 3: WSL was switched on and Windows must restart; a failure is a warning (the app works without it)."""
    me = next(s for s in ui.steps if s.key == "wsl")
    if OFFLINE:
        me.note = tr("offline")
        return "warn"
    if not ensure_wsl_kernel(ui, force=WSL_KERNEL[0]):
        me.note = tr("wsl_kernel_fail")
        return "warn"
    code = sh(ui, [str(VENV_PY), str(ROOT / "backend" / "wsl_setup.py")])
    if code == 3:
        me.note = tr("wsl_restart")
    elif code != 0:
        me.note = ui.err or ui.last or f"WSL exit {code}"
    return "ok" if code == 0 else "warn"


def _wsl_out(argv: list[str], stdin: str | None = None, timeout: int = 90) -> tuple[int, str]:
    try:
        r = subprocess.run(argv, input=stdin.encode() if stdin else None, capture_output=True, timeout=timeout,
                           env={**os.environ, "WSL_UTF8": "1"})
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""
    raw = (r.stderr if r.returncode and r.stderr else r.stdout) or b""
    text = raw.decode("utf-16-le", "replace") if raw.count(b"\x00") > len(raw) // 4 else raw.decode("utf-8", "replace")
    return r.returncode, text.replace("\x00", "")


def wsl_check() -> dict | None:
    if os.name != "nt":
        return None
    exe = shutil.which("wsl.exe")
    if not exe:
        return {"wsl": False}
    rc, out = _wsl_out([exe, "-l", "-v"], timeout=30)
    names = []
    if rc == 0:
        for line in out.splitlines():
            m = re.match(r"^\s*\*?\s*(Ubuntu\S*)\s+.+?\s+2\s*$", line, re.I)
            if m:
                names.append(m[1])
    if not names:
        status, detail = _wsl_out([exe, "--status"], timeout=30)
        if status == 0 or rc == 0:
            return {"wsl": True, "ubuntu": None}
        import winreg
        def exists(key):
            try:
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key):
                    return True
            except OSError:
                return False
        pending = exists(r"SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending")
        installed = any(exists("SYSTEM\\CurrentControlSet\\Services\\" + s) for s in ("WslService", "LxssManager"))
        text = detail + "\n" + out
        optional = "WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED" in text
        if optional and pending:
            return {"wsl": True, "blocked": tr("wsl_restart") + " [WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED]"}
        if installed or not optional:
            error = next((x for x in text.splitlines() if "Wsl/" in x), (detail or out).strip()[:240])
            msg = ("WSL yanıt vermiyor. Otomatik kurulum atlandı." if LANG == "tr"
                   else "WSL unavailable. Automatic reinstallation skipped.")
            return {"wsl": installed, "blocked": f"{msg} {error or status}"}
        return {"wsl": False}
    distro = sorted(names, reverse=True)[0]
    probe = ("export PATH=/usr/sbin:/sbin:$PATH; "
             "for c in php mysql apache2 composer; do command -v $c >/dev/null && echo HAVE=$c; done; "
             "[ -f /usr/share/phpmyadmin/index.php ] && echo HAVE=phpmyadmin; "
             "mysql --version 2>/dev/null | grep -qi mariadb && echo HAVE=mariadb; true\n")
    code, output = _wsl_out([exe, "-d", distro, "-u", "root", "--", "bash", "-s"], probe, timeout=120)
    if code:
        return {"wsl": True, "ubuntu": distro, "blocked": f"{distro} · exit {code} · {output[-250:]}"}
    found = set(re.findall(r"HAVE=(\w+)", output))
    ready = {"php", "mysql", "apache2", "composer", "phpmyadmin"} <= found
    return {"wsl": True, "ubuntu": distro, "have": found, "ready": ready}


def _dirs(p: Path) -> list[str]:
    try:
        return sorted(x.name for x in p.iterdir() if x.is_dir())
    except OSError:
        return []


def find_tools():
    """backend/app/find_tools.py (standard library only), loaded by its path: the app's packages may not be installed yet."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("aiiq_find_tools", ROOT / "backend" / "app" / "find_tools.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def mobile_check() -> dict:
    """What the machine already has (SDK, JDK, Gradle, Maestro), found with the standard library only - the same
    places backend/app/tools/mobile.py looks (it runs before the virtual environment exists on a fresh install)."""
    home, ft = Path.home(), find_tools()
    saved = {}
    try:
        saved = json.loads((ROOT / "data" / "mobile" / "paths.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    local = Path(os.environ.get("LOCALAPPDATA", home / "AppData/Local"))
    sdks = [Path(v) for v in (saved.get("sdk"), os.environ.get("ANDROID_SDK_ROOT"), os.environ.get("ANDROID_HOME")) if v]
    sdks += [local / "Android/Sdk", home / "Library/Android/sdk", home / "Android/Sdk", Path("C:/Android/Sdk"),
             *ft.sdks(), ROOT / "data" / "mobile" / "android-sdk"]
    sdk = next((p for p in sdks if p.is_dir() and any((p / d).is_dir() for d in ("platform-tools", "cmdline-tools", "platforms"))), None)
    jdk = next((str(p) for v, p in ft.jdks() if v in ft.JDK_FITS), None)
    exe = "java.exe" if os.name == "nt" else "java"
    for pat in ("C:/Program Files/Eclipse Adoptium/jdk-*", "C:/Program Files/Java/jdk-*", "C:/Program Files/Microsoft/jdk-*",
                "C:/Program Files/Android/Android Studio/jbr", str(ROOT / "data/mobile/jdk/jdk-*"),
                str(ROOT / "data/mobile/jdk/jdk-*/Contents/Home"), "/Library/Java/JavaVirtualMachines/*/Contents/Home",
                "/usr/lib/jvm/*", "/Applications/Android Studio.app/Contents/jbr/Contents/Home", "/opt/android-studio/jbr"):
        import glob
        for d in sorted(glob.glob(pat), reverse=True):
            m = re.search(r"(?:jdk|openjdk|temurin)-?(\d+)", d)
            if (Path(d) / "bin" / exe).exists() and (int(m.group(1)) if m else ft.java_major(Path(d))) in ft.JDK_FITS:
                jdk = jdk or d
    gradle = next((g for g in [saved.get("gradle")] if g and Path(g).is_file()), None) or ft.first("gradle") or next(iter(sorted((ROOT / "data/mobile/gradle").glob("gradle-*/bin/gradle*"))), None) \
        or shutil.which("gradle")
    images = []
    if sdk:
        for api in _dirs(sdk / "system-images"):
            for tag in _dirs(sdk / "system-images" / api):
                images += [f"{api};{tag};{abi}" for abi in _dirs(sdk / "system-images" / api / tag)]
    return {"sdk": str(sdk) if sdk else None, "sdk_found": bool(sdk), "jdk": jdk, "gradle": str(gradle) if gradle else None,
            "platforms": _dirs(sdk / "platforms") if sdk else [], "build_tools": _dirs(sdk / "build-tools") if sdk else [],
            "images": images, "avds": ft.avds(),
            "cmdline": str(cl) if sdk and ((cl := ft.cmdline(sdk)) / "bin").is_dir() else None,
            "maestro": str(m / "bin") if (m := ft.first("maestro")) else None,
            "flutter": str(f) if (f := ROOT / "data/mobile/flutter/bin").is_dir() else str(f) if (f := ft.first("flutter")) else None,
            "kotlinc": str(k) if (k := ROOT / "data/bin/kotlinc") and (k / "lib/kotlin-compiler.jar").is_file() else str(k) if (k := ft.first("kotlin")) else None}


# --- setup profiles -----------------------------------------------------------------------------------------------
# What each profile installs. The core (Python packages, browser engine, the interface) is always there; the rest is
# per profile. Re-running install.bat with a bigger profile adds only what is missing.
CORE = {"tools", "venv", "pip", "browser", "npm", "build", "llamacpp", "agents"}
PROFILES = {
    "chat": {"steps": CORE | {"searxng"}, "tools": ("git",)},
    "developer": {"steps": CORE | {"mobile", "wsl", "searxng"}, "tools": ("git", "gh", "php", "dotnet")},
    "creator": {"steps": CORE | {"voices", "tts", "searxng"}, "tools": ("ffmpeg", "git")},
    "ultimate": {"steps": CORE | {"voices", "tts", "mobile", "wsl", "searxng"}, "tools": ("ffmpeg", "git", "gh", "php", "dotnet", "ngrok")},
}
PROFILE_ORDER = ["chat", "developer", "creator", "ultimate"]
PROFILE_FILE = ROOT / "data" / "install_profile.json"
PROFILE = "ultimate"


def last_profile() -> str:
    try:
        return json.loads(PROFILE_FILE.read_text(encoding="utf-8")).get("profile", "")
    except (OSError, ValueError):
        return ""


def save_profile(name: str) -> None:
    """The app reads it (About page) and the next install.bat offers it as the default."""
    try:
        PROFILE_FILE.parent.mkdir(parents=True, exist_ok=True)
        PROFILE_FILE.write_text(json.dumps({"profile": name, "at": time.time()}), encoding="utf-8")
    except OSError:
        pass


def ask_profile() -> str:
    """AIIQ_PROFILE=chat|developer|creator|ultimate (or 1-4) answers without asking (unattended installs)."""
    pre = os.environ.get("AIIQ_PROFILE", "").strip().lower()
    if pre:
        if pre.isdigit() and 1 <= int(pre) <= 4:
            return PROFILE_ORDER[int(pre) - 1]
        if pre in PROFILES:
            return pre
    last = last_profile()
    default = last if last in PROFILES else "ultimate"
    if not sys.stdin or not sys.stdin.isatty():
        return default
    print(f"\n {C['b']}{tr('prof_title')}{C['r']}")
    for i, name in enumerate(PROFILE_ORDER, 1):
        mark = f"  {C['d']}({tr('prof_last')}){C['r']}" if name == last else ""
        print(f"   {C['cy']}{i}{C['r']}) {tr('prof_' + name)}{mark}")
    try:
        ans = input(" " + tr("prof_ask", d=PROFILE_ORDER.index(default) + 1)).strip().lower()
    except EOFError:
        return default
    if ans.isdigit() and 1 <= int(ans) <= 4:
        return PROFILE_ORDER[int(ans) - 1]
    return ans if ans in PROFILES else default


def detect() -> dict:
    """What is already on this computer, for the notes beside each module (found / ready / missing parts are added)."""
    data = Path(os.getenv("AIIQ_DATA") or ROOT / "data")
    nt = os.name == "nt"
    marked = {p.name.removesuffix(".ready.json") for p in (data / "tts").glob("*/*.ready.json")}
    docker = _docker()
    java_env = java_env_ok()
    # core brings the Python / JS / TS code check (npm: pyright, typescript)
    return {"core": VENV_PY.exists() and all((FRONT / "node_modules" / n).is_dir() for n in ("vite", "pyright", "typescript")),
            "php": php_ready(data),
            "php_exe": bool(_php_exe()), "wsl": (wsl_check() or {}) if nt else {},
            "searxng": sx_installed(), "searxng_backend": sx_backend(),
            "docker": bool(docker), "docker_up": bool(docker) and _docker_up(docker),
            "docker_left": nt and not docker and (Path(os.environ.get("APPDATA", "")) / "Docker").is_dir(),
            "java_env": java_env, "mobile": mobile_check(),
            "voices": any((data / "tts/piper").glob("*.onnx")), "tts": marked, "ngrok": nt and bool(dep_version("ngrok")),
            "llamacpp": (data / "bin/llama.cpp/llama-server.exe").is_file(), "agents": agents_here(),
            "packs": packs_here(), "lmstudio": bool(_lmstudio()), "colibri": (data / "bin/colibri/coli").is_file(),
            "dotnet": bool(dotnet_sdk(data)),
            "imagegen": (data / "bin/sdcpp/sd_turbo.safetensors").is_file()}


def agents_here() -> dict[str, dict]:
    """The coding agents found on this computer (a file check, no run): command -> where it is and how it came.
    desktop: the desktop app that carries its own copy (that agent is installed and not removed here)."""
    found = {}
    if os.name != "nt":
        return found
    for name, cmd, wid, _ in AGENTS:
        copies = cli_copies(cmd, wid)
        if not copies:
            continue
        app = next((c for c in copies if c[1] == "app"), None)
        found[cmd] = {"name": name, "path": str(copies[0][0]), "kinds": sorted({c[1] for c in copies}),
                      "desktop": app[2] if app else "", "desktop_path": str(app[0]) if app else ""}
    return found


def agent_removable(info: dict | None) -> bool:
    """Removable here only when no desktop app carries it (user decision 2026-12-16)."""
    return bool(info) and not info.get("desktop")


def _legacy(mods: set[str], names: list[str]) -> tuple[set[str], bool]:
    """The older one-question answers (AIIQ_TTS / MOBILE / WSL / SEARXNG) applied to a module set."""
    yes, no = ("1", "y", "e", "yes", "evet"), ("0", "n", "h", "no", "hayir", "hayır")
    used = False
    if os.environ.get("AIIQ_TTS", "").strip():
        used = True
        mods = {m for m in mods if not m.startswith("tts.")}
        pick = ask_tts()
        tiers = catalog.tts_tiers(names)
        want = set()
        for x in pick:
            if x == "all":
                want |= {n for n, t in tiers.items() if t != "gpu" or "--force" in pick or nvidia_gb()}
            elif x in ("light", "medium"):
                want |= {n for n, t in tiers.items() if t == x}
            elif x in names:
                want.add(x)
        mods |= {f"tts.{n}" for n in want}
    for env, group in (("AIIQ_MOBILE", {*catalog.MOBILE_BASE, "mobile.emulator", "mobile.avd", "mobile.maestro", "mobile.flutter"}), ("AIIQ_WSL", {"wsl"}),
                       ("AIIQ_SEARXNG", {"searxng"})):
        v = os.environ.get(env, "").strip().lower()
        if v in yes:
            mods, used = mods | group, True
        elif v in no:
            mods, used = mods - group, True
    return mods, used


SIZES: dict[str, float] = {}  # MB each module downloads (0: already here), for the time left (setup_kit/eta.py)


def choose_modules(profile: str) -> set[str]:
    names = tr("tts_names").split()
    info = detect()
    groups = catalog.build(LANG, names, pack_table(), info)
    SIZES.update({it.id: it.mb for g in groups for it in g.items})
    gb = nvidia_gb()
    sets = catalog.presets(PROFILES, names, bool(gb))
    chosen = set(sets.get(profile, sets["ultimate"]))
    raw = os.environ.get("AIIQ_MODULES", "").strip()
    if raw:
        first = raw.replace(" ", ",").split(",")[0].lower()
        base = set(sets[first]) if first in sets else chosen
        return catalog.from_env(raw.split(",", 1)[1] if first in sets and "," in raw else "" if first in sets else raw,
                                names, base)
    chosen, used = _legacy(chosen, names)
    if used or not (sys.stdin and sys.stdin.isatty()):
        return chosen
    chosen |= {m for m, ok in (("docker", info["docker"]), ("java.env", info["java_env"])) if ok}
    if not gb:  # GPU packs stay visible (licence / size) but are not part of a preset on a machine without NVIDIA
        chosen -= {f"tts.{n}" for n, t in catalog.tts_tiers(names).items() if t == "gpu"} - set(sets.get(profile, ()))
    text = {"title": tr("pick_title", p=tr("prof_" + profile).split(" - ")[0]), "keys": tr("pick_keys"),
            "total": tr("pick_total"), "presets": tr("pick_presets"), "plain_ask": tr("pick_plain")}
    ui = picker.Picker(groups, chosen, {k: sets[k] for k in PROFILE_ORDER}, text, C, LANG)
    print()
    return ui.run() if picker.interactive() else ui.run_plain()


STATE = ROOT / "data" / "install-resume.json"


def atomic_json(path: Path, data: dict) -> None:
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    temp.replace(path)


def previous() -> dict:
    if os.environ.get("AIIQ_FRESH") == "1":
        return {}
    try:
        state = json.loads(STATE.read_text(encoding="utf-8"))
        if (isinstance(state, dict) and state.get("platform") == sys.platform
                and isinstance(state.get("done"), dict) and isinstance(state.get("choices"), dict)):
            return state
    except (OSError, ValueError):
        pass
    return {}


def fingerprint(key: str) -> str:
    digest = hashlib.sha256(f"{sys.version}|{ROOT}|{key}".encode())
    # UI edits must not invalidate hours of model downloads.
    paths = []
    inputs = {"mobile": "mobile_setup.py", "voices": "voice_setup.py", "tts": "voice_packs.py",
              "llamacpp": "llamacpp_setup.py", "wsl": "wsl_setup.py"}
    if key in inputs:
        paths.append(ROOT / "backend" / inputs[key])
    if key == "tts":
        digest.update(json.dumps(TTS_PICK).encode())
    if key == "packs":
        digest.update(json.dumps(PACKS_PICK).encode())
    if key == "mobile":
        digest.update(json.dumps(MOBILE_PARTS).encode())
    if key in {"venv", "pip", "browser", "tts", "mobile", "voices", "llamacpp"} and VENV_PY.exists():
        digest.update(str(VENV_PY.stat().st_mtime_ns).encode())
    if key in {"npm", "build"}:
        paths += [FRONT / name for name in ("package.json", "package-lock.json", ".npmrc")]
        if key == "build":
            paths += sorted(p for p in FRONT.iterdir() if p.is_file())
            for folder in ("src", "public"):
                paths += sorted(p for p in (FRONT / folder).rglob("*") if p.is_file())
    elif key in {"pip", "browser"}:
        paths += sorted(ROOT.glob("requirements*.txt"))
    for path in paths:
        if path.is_file():
            digest.update(str(path).encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


FRONT = ROOT / "frontend"


def intact(key: str) -> bool:
    if key in ("venv", "pip"):
        try:
            return subprocess.run([str(VENV_PY), "-I", "-c",
                                   "import sys, pip; sys.exit(sys.version_info[:2] != (3,12))"],
                                  capture_output=True, timeout=15).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            return False
    if key == "npm":
        return (FRONT / "node_modules" / "vite").is_dir()
    if key == "build":
        return (FRONT / "dist" / "index.html").is_file()
    if key == "browser":
        return _chromium_ready()
    data = Path(os.getenv("AIIQ_DATA") or ROOT / "data")
    if key == "tools":
        return php_ready(data)
    if key == "llamacpp":
        return (data / "bin/llama.cpp/llama-server.exe").is_file()
    if key == "colibri":
        return (data / "bin/colibri/coli").is_file()
    if key == "dotnet":
        return bool(dotnet_sdk(data))
    if key == "imagegen":
        return (data / "bin/sdcpp/sd_turbo.safetensors").is_file()
    if key == "mobile":
        m = mobile_check()
        return bool(m["sdk_found"] and m["jdk"] and m["gradle"] and m["kotlinc"] and m["cmdline"]) and ("emulator" not in MOBILE_PARTS or bool(m["images"] and m["avds"])) and (
            "maestro" not in MOBILE_PARTS or bool(m["maestro"]))
    if key == "voices":
        return any((data / "tts/piper").glob("*.onnx")) and any((data / "tts/kokoro").glob("*.onnx"))
    if key == "tts":
        marked = {p.name.removesuffix(".ready.json") for p in (data / "tts").glob("*/*.ready.json")}
        selected = set(TTS_PICK) - {"--force"}
        if "all" in selected:
            selected = set(tr("tts_names").split()) if "--force" in TTS_PICK else set(tr("tts_names").split()[:13])
        elif "light" in selected:
            selected = set(tr("tts_names").split()[:13 if "medium" in selected else 6])
        return bool(marked) and selected <= marked
    if key in {"agents", "wsl", "java", "docker", "lmstudio"} or key.startswith("agent."):
        return False  # Re-probe external tools, never trust a stale record.
    if key == "searxng":
        return sx_installed()
    if key == "packs":
        return set(PACKS_PICK) <= packs_here()
    return True


def restore(steps, choices):
    old = previous()
    done = old.get("done", {})
    active = {step.key for step in steps if step.state != "skip"}
    valid = {k: v for k, v in done.items() if k not in active}
    for s in steps:
        if s.state == "skip":
            continue
        if s.key in {"pip", "browser", "tts", "mobile", "voices", "llamacpp"} and "venv" not in valid:
            continue
        if s.key == "browser" and "pip" not in valid:
            continue
        if s.key == "build" and "npm" not in valid:
            continue
        if s.key.startswith("agent"):
            continue
        stamp = fingerprint(s.key)
        if (done.get(s.key) == stamp or (s.key in {"venv", "tts", "voices", "llamacpp"}
                                       and os.getenv("AIIQ_FRESH") != "1")) and intact(s.key):
            valid[s.key] = stamp
            s.state = "skip"
            s.note = "önceki kurulum" if LANG == "tr" else "resumed"
    skipped = [step.key for step in steps if step.note and step.state == "skip"]
    if skipped:
        print((" Kurulu · " if LANG == "tr" else " Already installed · ") + ", ".join(skipped))
    state = {"platform": sys.platform, "choices": choices, "done": valid}
    atomic_json(STATE, state)
    return state


# --- module removal (the in-app module manager, FINDINGS5 E16) ------------------------------------------------------
# What each module removes. Folders are deleted only inside this app's data folder; a program the module installed
# with a package manager is uninstalled with the same one. Never removable here: core, deps (the app itself) and wsl
# (the Ubuntu distro holds the user's databases and sites - Windows' own "wsl --unregister" is the user's call).
REMOVABLE = ("ffmpeg", "php", "searxng", "docker", *catalog.MOBILE_BASE, "mobile.emulator", "mobile.avd", "mobile.maestro", "mobile.flutter", "java.env",
             "voices", "llamacpp", "ngrok", "lmstudio", "colibri", "dotnet", "imagegen")


def removable(mid: str, agents: dict | None = None) -> bool:
    """agents: agents_here() - a coding agent a desktop app carries is not removable here."""
    if mid.startswith("agent."):
        return agents is None or agent_removable(agents.get(mid[6:]))
    return mid in REMOVABLE or mid.startswith(("tts.", "pack."))


def not_ours(mob: dict) -> dict[str, str]:
    """The mobile parts this computer had before (Android Studio's SDK, a JDK of another program): {module id: path}. The
    app uses them and never deletes them, so the module manager shows them without a way to remove them."""
    at = {"mobile.sdk": mob.get("sdk"), "mobile.cmdline": mob.get("cmdline"), "mobile.jdk": mob.get("jdk"), "mobile.gradle": mob.get("gradle"), "mobile.kotlin": mob.get("kotlinc"),
          "mobile.emulator": mob.get("images") and mob.get("sdk"), "mobile.flutter": mob.get("flutter")}
    out = {m: str(p) for m, p in at.items() if p and not _inside(p, _data())}
    if (avds := mob.get("avds")) and not any(a["name"] == "aiiq_pixel" for a in avds):
        out["mobile.avd"] = avds[0]["path"]
    return out


def _data() -> Path:
    return Path(os.getenv("AIIQ_DATA") or ROOT / "data")


def _inside(p: Path | str | None, base: Path) -> bool:
    try:
        return bool(p) and Path(p).resolve().is_relative_to(base.resolve())
    except (OSError, ValueError):
        return False


def _rmtree(ui, p: Path) -> bool:
    """Deletes a folder of this app's data (read-only files too). False when it was not there."""
    if not p.exists():
        return False
    if not _inside(p, _data()) and not _inside(p, Path.home() / ".maestro"):
        raise StepError(f"refused: {p} is outside the app's data folder")

    def unlock(fn, path, _exc):
        os.chmod(path, 0o700)
        fn(path)
    ui.line(f"  - {p}")
    shutil.rmtree(p, onexc=unlock) if sys.version_info >= (3, 12) else shutil.rmtree(p, onerror=unlock)
    return True


def _pkg_remove(ui, wid: str, brew: str = "") -> int:
    if os.name == "nt" and shutil.which("winget"):
        return sh(ui, ["winget", "uninstall", "--id", wid, "--exact", "--silent", "--disable-interactivity",
                       "--accept-source-agreements"])
    if sys.platform == "darwin" and brew and shutil.which("brew"):
        return sh(ui, ["brew", "uninstall", brew])
    raise StepError("remove it with your system's package manager")


def _user_env(drop_var: str = "", drop_path: str = "") -> None:
    """HKCU only (what step_java / the PHP setup wrote): one variable and one PATH entry go."""
    if os.name != "nt":
        return
    import ctypes
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
        if drop_var:
            try:
                winreg.DeleteValue(key, drop_var)
            except OSError:
                pass
        if drop_path:
            try:
                path, kind = winreg.QueryValueEx(key, "Path")
                parts = [x for x in path.split(";") if x and x.rstrip("\\").lower() != drop_path.rstrip("\\").lower()]
                winreg.SetValueEx(key, "Path", 0, kind, ";".join(parts))
            except OSError:
                pass
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 5000, None)  # WM_SETTINGCHANGE


def remove_module(ui, mid: str) -> str:
    """One module's removal; the note says what went. 'warn' when something stays (said in the note)."""
    me = ui.cur
    data = _data()
    if mid.startswith("tts."):
        code = sh(ui, [str(VENV_PY), str(ROOT / "backend" / "voice_packs.py"), "--remove", mid[4:]])
        if code:
            raise StepError(f"voice_packs.py --remove {mid[4:]}: exit {code}")
        me.note = mid[4:]
        return "ok"
    if mid.startswith("pack."):
        code = sh(ui, [str(VENV_PY), "-m", "app.skillpacks", "remove", mid[5:]], cwd=ROOT / "backend")
        if code:
            raise StepError(ui.err or ui.last or f"exit {code}")
        me.note = ui.last.removeprefix("[OK] ")[:200]
        return "ok"
    if mid == "voices":
        gone = [n for n in ("piper", "kokoro") if _rmtree(ui, data / "tts" / n)]
        me.note = ", ".join(gone) or "—"
        return "ok"
    if mid == "llamacpp":
        _rmtree(ui, data / "bin" / "llama.cpp")
        return "ok"
    if mid == "colibri":
        _rmtree(ui, data / "bin" / "colibri")
        return "ok"
    if mid == "dotnet":
        _rmtree(ui, data / "bin" / "dotnet")
        if left := dotnet_sdk(data):
            me.note = f"dotnet is still on the PATH: {left} (not installed by this app)"
            return "warn"
        return "ok"
    if mid == "imagegen":
        _rmtree(ui, data / "bin" / "sdcpp")
        return "ok"
    if mid == "lmstudio":  # its models (~/.lmstudio) stay: they are the user's downloads
        _pkg_remove(ui, "ElementLabs.LMStudio")
        for _ in range(60):  # its uninstaller goes on for some seconds after winget has said "done"
            if not Path(_lmstudio() or "-").is_file():
                break
            time.sleep(0.5)
        return "ok"
    if mid == "searxng":
        code = sh(ui, [str(VENV_PY), str(ROOT / "backend" / "searxng_setup.py"), "--remove"])
        if code:
            raise StepError(ui.err or ui.last or f"exit {code}")
        me.note = ui.last.removeprefix("[OK] ")[:160]
        return "ok"
    if mid == "php":
        exe = _php_exe()
        if exe and _inside(exe, data):
            _rmtree(ui, Path(exe).parent)
        elif exe:
            _pkg_remove(ui, "PHP.PHP.8.4")
        for p in (data / "bin" / "php.d",):
            _rmtree(ui, p)
        (data / "bin" / "php.ini").unlink(missing_ok=True)
        (data / "bin" / "phpstan.phar").unlink(missing_ok=True)  # its code check goes with it
        _user_env(drop_var="PHP_INI_SCAN_DIR")
        refresh_path()
        if _php_exe():
            me.note = f"php is still on the PATH: {_php_exe()} (not installed by this app)"
            return "warn"
        return "ok"
    if mid == "ffmpeg":
        _pkg_remove(ui, "Gyan.FFmpeg", "ffmpeg")
        refresh_path()
        if dep_version("ffmpeg"):
            me.note = f"ffmpeg is still on the PATH: {shutil.which('ffmpeg')} (another copy)"
            return "warn"
        return "ok"
    if mid == "ngrok":
        _pkg_remove(ui, "Ngrok.Ngrok")
        refresh_path()
        if dep_version("ngrok"):
            _pkg_remove(ui, "9MVS1J51GMK6")  # the Microsoft Store's copy, which ngrok's own page recommends
        if dep_version("ngrok"):
            me.note = f"ngrok is still on the PATH: {shutil.which('ngrok')} (another copy)"
            return "warn"
        return "ok"
    if mid == "docker":
        _pkg_remove(ui, "Docker.DockerDesktop")
        if _docker():
            me.note = tr("sx_restart")
            return "warn"
        return "ok"
    if mid.startswith("agent."):
        return remove_agent(ui, mid[6:])
    if mid == "java.env":
        jdk = app_jdk()
        if jdk:
            _user_env(drop_var="JAVA_HOME", drop_path=str(Path(jdk) / "bin"))
        return "ok"
    mob = mobile_check()
    sdk = mob.get("sdk")
    if mid == "mobile.maestro":
        if not _rmtree(ui, Path.home() / ".maestro") and mob.get("maestro"):
            me.note = f"not installed by this app: {mob['maestro']}"
            return "warn"
        return "ok"
    if mid == "mobile.flutter":
        if not _rmtree(ui, data / "mobile" / "flutter") and mob.get("flutter"):
            me.note = f"not installed by this app: {mob['flutter']}"
            return "warn"
        return "ok"
    if mid == "mobile.emulator":
        if sdk and not _inside(sdk, data):
            me.note = f"the Android SDK is not this app's ({sdk}): left as it is"
            return "warn"
        for sub in ("system-images", "emulator"):
            _rmtree(ui, Path(sdk) / sub) if sdk else None
        return "ok"
    if mid == "mobile.cmdline":
        if sdk and _inside(sdk, data):
            _rmtree(ui, Path(sdk) / "cmdline-tools")
        return "ok"
    if mid == "mobile.avd":  # only the device this app made
        avd = find_tools().avd_home()
        for p in (avd / "aiiq_pixel.avd", avd / "aiiq_pixel.ini"):
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)
            elif p.is_file():
                p.unlink(missing_ok=True)
        return "ok"
    if mid == "mobile.jdk":
        if jdk := app_jdk():
            _user_env(drop_var="JAVA_HOME", drop_path=str(Path(jdk) / "bin"))
        _rmtree(ui, data / "mobile" / "jdk")
        return "ok"
    if mid == "mobile.gradle":
        _rmtree(ui, data / "mobile" / "gradle")
        return "ok"
    if mid == "mobile.kotlin":
        _rmtree(ui, data / "bin" / "kotlinc")
        (data / "mobile" / "paths.json").unlink(missing_ok=True)  # with it the app fetches Kotlin again at its next start
        return "ok"
    if mid == "mobile.sdk":
        _rmtree(ui, data / "mobile" / "android-sdk")
        if not any((data / "mobile" / d).is_dir() for d in ("jdk", "gradle", "flutter")):
            _rmtree(ui, data / "mobile")  # its download leftovers and settings too
        if sdk and not _inside(sdk, data):
            me.note = f"the Android SDK at {sdk} is not this app's: left as it is"
            return "warn"
        return "ok"
    raise StepError(f"{mid} cannot be removed here")


def _rm_under(ui, p: Path, bases: list[Path]) -> bool:
    """Deletes a file, a link or a folder only inside one of these folders (read-only files too)."""
    try:
        if not (p.exists() or p.is_symlink()):
            return False
        if not any(p.absolute().is_relative_to(b.absolute()) and p.absolute() != b.absolute() for b in bases):
            raise StepError(f"refused: {p} is outside {', '.join(map(str, bases))}")
        ui.line(f"  - {p}")
        if p.is_dir() and not p.is_symlink():
            shutil.rmtree(p, onexc=lambda fn, path, _e: (os.chmod(path, 0o700), fn(path)))
        else:
            p.unlink()
        return True
    except OSError as e:
        ui.line(f"  ! {p}: {e}")
        return False


def remove_agent(ui, cmd: str) -> str:
    """One coding agent, the way each copy came: npm uninstall, winget uninstall --force (a portable package winget
    calls "modified" refuses without it; its folder, link and PATH entry go by hand if it still stays), the native
    installer's ~/.local/bin copy. A desktop app's own copy (ChatGPT -> Codex, Claude -> Claude Code ...) is never
    deleted. Sign-ins and settings (~/.codex, ~/.claude ...) stay."""
    name, _, wid, package = agent_spec(cmd)
    me = ui.cur
    copies = cli_copies(cmd, wid)
    kinds = {c[1] for c in copies}
    local = Path(os.getenv("LOCALAPPDATA", Path.home() / "AppData/Local"))
    if "npm" in kinds and package and shutil.which("npm.cmd" if os.name == "nt" else "npm"):
        sh(ui, [_npm(), "uninstall", "--global", package])
        roaming = Path(os.getenv("APPDATA", Path.home() / "AppData/Roaming")) / "npm"
        for path, kind, _ in cli_copies(cmd, wid):  # a shim npm left behind (its package is gone)
            if kind == "npm" and not (path.parent / "node_modules" / package).exists():
                for ext in ("", ".cmd", ".ps1"):
                    _rm_under(ui, path.with_name(cmd + ext), [roaming, path.parent])
    if "winget" in kinds and wid and shutil.which("winget"):
        sh(ui, ["winget", "uninstall", "--id", wid, "--exact", "--silent", "--force", "--disable-interactivity",
                "--accept-source-agreements"])
        pkgs = local / "Microsoft" / "WinGet" / "Packages"
        for path, kind, _ in cli_copies(cmd, wid):
            if kind != "winget":
                continue
            folder = next((p for p in [path, *path.parents] if p.parent == pkgs and p.name.startswith(wid + "_")), None)
            if folder:
                _rm_under(ui, folder, [pkgs])
                _user_env(drop_path=str(folder))
            _rm_under(ui, local / "Microsoft" / "WinGet" / "Links" / f"{cmd}.exe", [local / "Microsoft" / "WinGet" / "Links"])
    if "native" in kinds:
        _rm_under(ui, Path.home() / ".local" / "bin" / f"{cmd}.exe", [Path.home() / ".local" / "bin"])
        if cmd == "claude":  # the native installer's versions (the settings in ~/.claude stay)
            _rm_under(ui, Path.home() / ".local" / "share" / "claude", [Path.home() / ".local" / "share"])
    refresh_path()
    left = cli_copies(cmd, wid)
    app = [c for c in left if c[1] == "app"]
    other = [c for c in left if c[1] != "app"]
    notes = [tr("agent_bundled", n=name, owner=c[2], p=c[0]) for c in app[:1]]
    if other:
        notes.append(("Kaldırılamayan kopya: " if LANG == "tr" else "Copy left: ") + "; ".join(str(c[0]) for c in other))
    me.note = " ".join(notes) or name
    return "warn" if left else "ok"


def removal_steps(mods: list[str]) -> list:
    """Steps for the module manager, dependents first (the emulator before the SDK it lives in)."""
    # SearXNG before Docker: its container is removed with Docker's own command
    order = {"mobile.emulator": 0, "mobile.avd": 0, "mobile.cmdline": 1, "mobile.maestro": 0, "mobile.flutter": 0, "java.env": 0, "searxng": 0, "mobile.jdk": 1,
             "mobile.gradle": 1, "mobile.kotlin": 1, "docker": 1, "mobile.sdk": 2}
    out = []
    for mid in sorted((m for m in mods if removable(m)), key=lambda m: (order.get(m, 0), m)):
        out.append(Step(f"rm:{mid}", 120 if mid in ("docker", "ffmpeg", "php") else 40 if mid.startswith("agent.") else 20,
                        lambda ui, m=mid: remove_module(ui, m)))
    return out


def build_plan(chosen: set[str], profile: str = "ultimate") -> tuple[list, dict, list[str], list[str]]:
    """The steps for a chosen module set, with the resume state: (steps, choices, verified agents, notes). The
    console installer (main) and the setup wizard (setup_kit/wizard) both run exactly these steps."""
    global PROFILE
    PROFILE = profile
    notes: list[str] = []
    steps = [Step("deps", 90, step_deps), Step("ffmpeg", 60, step_ffmpeg),
             Step("ngrok", 20, step_ngrok),
             Step("venv", 15, step_venv), Step("pip", 240, step_pip),
             Step("browser", 90, step_browser), Step("npm", 60, step_npm), Step("build", 30, step_build),
             # after the Python packages: PHPStan is downloaded by the app's own code, which runs in that environment. PHP
             # came first, so on a new install its code check always ended in "file not found" (2026-12-28)
             Step("tools", 60, step_tools),
             Step("llamacpp", 30, step_llamacpp), Step("voices", 90, step_voices), Step("tts", 900, step_tts), Step("mobile", 600, step_mobile),
             Step("java", 2, step_java), Step("wsl", 600, step_wsl), Step("docker", 600, step_docker),
             Step("lmstudio", 180, step_lmstudio), Step("colibri", 15, step_colibri), Step("packs", 30, step_packs),
             Step("dotnet", 60, step_dotnet), Step("imagegen", 540, step_imagegen),
             Step("searxng", 120, step_searxng),
             *(Step(AGENT_MOD[a[1]], 45, lambda ui, c=a[1]: step_agent(ui, c)) for a in AGENTS)]
    wanted = catalog.steps_for(chosen)
    if os.name != "nt":  # PHP ("tools") is installed with brew / the distribution's packages there
        wanted -= {"wsl", "llamacpp", "voices", "docker", "java", "ngrok", "lmstudio", *AGENT_MOD.values()}
    deps_step = next(s for s in steps if s.key == "deps")
    missing = [n for n in REQUIRED if not dep_version(n)]
    deps_step.weight = 75 * len(missing)
    if not missing:
        deps_step.state, deps_step.note = "skip", "verified"
    for s in steps:
        if s.key not in wanted and s.state != "skip":
            s.state = "skip"
    # Tools that are already here are checked now, on this computer, and shown as installed from the start: Docker
    # Desktop installed by hand and a JDK registration made earlier stayed "waiting" in the list until their turn,
    # because only a record of this installer's own earlier run counted (user report 2026-12-17). An external tool is
    # never taken from that record (intact() says so); the check is the same one the step itself makes.
    probes = {"docker": lambda: bool(_docker()), "lmstudio": lambda: bool(_lmstudio()), "java": java_env_ok, "ffmpeg": lambda: bool(dep_version("ffmpeg")),
              "ngrok": lambda: bool(dep_version("ngrok")),
              "tools": lambda: intact("tools")}
    for s in steps:
        if s.state != "skip" and s.key in probes:
            try:
                here = probes[s.key]()
            except Exception:  # noqa: BLE001 - not sure: the step runs and checks again
                here = False
            if here:
                s.state, s.note = "skip", "verified"
    names = tr("tts_names").split()
    TTS_PICK[:] = [n for n in names if f"tts.{n}" in chosen]
    if TTS_PICK and not nvidia_gb() and any(catalog.tts_tiers(names)[n] == "gpu" for n in TTS_PICK):
        TTS_PICK.append("--force")  # a GPU pack chosen by hand on a machine without NVIDIA: the user's choice
    tts_step = next(s for s in steps if s.key == "tts")
    if not TTS_PICK:
        tts_step.state = "skip"
    else:  # the weight follows the download (~2 s per 10 MB with its install)
        tts_step.weight = max(60, sum(catalog.TIER_MB[catalog.tts_tiers(names)[n]] for n in TTS_PICK if n in names) * 0.2)
    # only what is not here yet: a pack that is here is renewed on the Modules page, with the other updates
    PACKS_PICK[:] = [k for k in catalog.PACKS if f"pack.{k}" in chosen and k not in packs_here()]
    packs_step = next(s for s in steps if s.key == "packs")
    if not PACKS_PICK:
        packs_step.state = "skip"
    else:
        packs_step.weight = sum(120 if catalog.PACKS[k].get("program") else 6 for k in PACKS_PICK)
    MOBILE_PARTS[:] = [p for p in ("sdk", "emulator", "maestro", "flutter") if f"mobile.{p}" in catalog.expand(chosen)]
    info = mobile_check() if "mobile" in wanted and os.name == "nt" else None
    mobile = "mobile" in wanted
    mobile_step = next(s for s in steps if s.key == "mobile")
    if mobile and info and info.get("sdk_found"):
        mobile_step.weight = 120  # an SDK is there: only updates and missing parts
    elif mobile and "emulator" not in MOBILE_PARTS:
        mobile_step.weight = 300
    winfo = wsl_check() if "wsl" in wanted else None
    wsl_step = next(s for s in steps if s.key == "wsl")
    if winfo and winfo.get("ready"):
        notes.append(f"[OK] WSL2 · {winfo['ubuntu']} · PHP / MySQL / Apache / Composer / phpMyAdmin")
        wsl_step.state = "skip"
    elif winfo and winfo.get("blocked") and KERNEL_GONE.search(winfo["blocked"]):
        # 2026-12-16 ("WSL is not installed any more, it used to be"): the Ubuntu probe failed only because the WSL 2
        # kernel needs an update; the step was marked as a warning here and never ran, so its own `wsl --update`
        # never came (it came later, in the SearXNG step). Now the step runs: the kernel first, then the setup.
        WSL_KERNEL[0] = True
        wsl_step.weight = 480
    elif winfo and winfo.get("blocked"):
        wsl_step.note = winfo["blocked"]
        wsl_step.state = "warn"
        wsl_step.weight = 0
    elif "wsl" in wanted:  # the weight follows the work left: a new Ubuntu, only packages, or only the settings
        have = (winfo or {}).get("have") or set()
        wsl_step.weight = 900 if not (winfo or {}).get("ubuntu") else 60 if {"php", "apache2", "mysql", "phpmyadmin"} <= have else 420
    SX_BACKEND[0] = "docker" if "docker" in wanted or _docker() else "auto"
    sx_step = next(s for s in steps if s.key == "searxng")
    if "searxng" in wanted and sx_installed():
        notes.append(f"[OK] SearXNG · {SX_URL}")
        sx_step.state, sx_step.note = "skip", tr("sx_ready")
    choices = {"PROFILE": profile, "MODULES": ",".join(sorted(chosen)), "TTS": " ".join(TTS_PICK) or "0",
               "MOBILE": str(int(mobile)), "WSL": str(int(wsl_step.state != "skip")),
               "SEARXNG": str(int("searxng" in wanted))}
    verified = []
    for name, cmd, wid, _ in AGENTS:  # a chosen agent that already answers is not installed again
        if AGENT_MOD[cmd] in wanted and (hit := find_cli(cmd, wid)):
            verified.append(f"[OK] {name} · {hit[1]} · {hit[0]}")
            step = next(s for s in steps if s.key == AGENT_MOD[cmd])
            step.state, step.note = "skip", "verified"
    return steps, choices, verified, notes


def main() -> int:
    global OFFLINE
    if sys.argv[1:] == ["--check-extras"]:
        warnings = 0
        mods = set((previous().get("choices") or {}).get("MODULES", "agents").split(","))
        picked = set(catalog.expand(mods))
        for name, cmd, wid, _ in AGENTS:
            if AGENT_MOD[cmd] not in picked:
                continue
            hit = find_cli(cmd, wid)
            if hit:
                print(f"[OK] {name} · {hit[1]} · {hit[0]}")
            else:
                print(f"[!] {name} · {cmd} --version")
                warnings += 1
        if sx_installed() or searxng_ok():
            print(f"[OK] SearXNG · {SX_URL}")
        info = wsl_check()
        if info:
            if info.get("blocked"):
                print("[!] " + info["blocked"])
                warnings += 1
            elif info.get("wsl"):
                print("[OK] WSL · " + (info.get("ubuntu") or "WSL2 Ubuntu yok / no WSL2 Ubuntu"))
            else:
                print("[!] WSL")
                warnings += 1
        return 4 if warnings else 0
    if sys.argv[1:2] == ["--status-json"]:  # the app's Modules page: what is installed, as JSON
        from setup_kit.wizard import server as wizard
        st = wizard.catalog_state(sys.modules[__name__], True)
        print(json.dumps(st, ensure_ascii=False))
        return 0
    if sys.argv[1:2] == ["--wizard"]:  # the setup wizard (install.bat / install.sh / the app's module manager)
        if sys.version_info[:2] != (3, 12):
            print("Python 3.12 required")
            return 1
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        from setup_kit.wizard import server as wizard
        return wizard.serve(sys.modules[__name__], manage="--manage" in sys.argv, open_window="--no-window" not in sys.argv)
    if os.environ.pop("AIIQ_READY", "") != "1":
        if sys.argv[1:] not in ([], ["--check"], ["--deps-only"]):
            print("installer.py [--check | --deps-only]")
            return 2
        cmd = ["cmd.exe", "/d", "/c", "install.bat"] if os.name == "nt" else ["bash", "install.sh"]
        return subprocess.call(cmd + sys.argv[1:], cwd=ROOT, env={**os.environ, "AIIQ_NO_PAUSE":"1"})
    if sys.version_info[:2] != (3, 12):
        print("Python 3.12 required")
        return 1
    for path in (ROOT / "requirements.txt", FRONT / "package.json"):
        if not path.is_file():
            print(f"[X] Proje dosyası eksik / Missing project file: {path}")
            return 1
    record = previous()
    prior = {} if record.get("complete") else record.get("choices", {})
    if os.getenv("AIIQ_PROFILE", prior.get("PROFILE")) != prior.get("PROFILE"):
        prior = {}
    for key in ("PROFILE", "MODULES", "TTS", "MOBILE", "WSL", "SEARXNG"):
        if isinstance(prior.get(key), str):
            os.environ.setdefault("AIIQ_" + key, prior[key])
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    banner()
    print(f" {C['d']}{tr('net_check')}{C['r']}", end="\r", flush=True)
    why = net_problem()
    print("\x1b[2K" if TTY else "", end="")
    if why:
        OFFLINE = True
        print(f" {C['ye']}! {tr('net_off', why=why)}{C['r']}")
    else:
        print(f" {C['gr']}{G['ok']}{C['r']} {tr('net_ok')}")
        if NET_ENV:
            print(f"   {C['d']}{tr('net_proxy', px='***')}{C['r']}")
    global PROFILE
    PROFILE = ask_profile() if os.name == "nt" else "ultimate"
    if os.name == "nt":
        print(f" {C['gr']}{G['ok']}{C['r']} {tr('prof_chosen', p=tr('prof_' + PROFILE).split(' - ')[0])}")
    chosen = choose_modules(PROFILE) if os.name == "nt" else catalog.from_env(
        os.environ.get("AIIQ_MODULES", ""), tr("tts_names").split(), catalog.presets(PROFILES, tr("tts_names").split(), True)["ultimate"])
    if os.name == "nt":
        shown = sorted(m for m in chosen if m != "core" and not m.startswith("tts."))
        packs = sum(m.startswith("tts.") for m in chosen)
        print(f" {C['gr']}{G['ok']}{C['r']} " + tr("pick_chosen", m=", ".join(shown + ([f"tts ×{packs}"] if packs else [])) or "-"))
    steps, choices, verified, notes = build_plan(chosen, PROFILE)
    for n in notes:
        print(" " + n)
    wanted = catalog.steps_for(chosen)
    if os.name != "nt":
        wanted -= {"tools", "wsl", "llamacpp", "voices", "docker", "java", "ngrok", "lmstudio", *AGENT_MOD.values()}
    state = restore(steps, choices)
    pending = [s for s in steps if s.state == "wait"]
    if pending:
        print(f"\n {C['b']}{tr('plan')}{C['r']}")
    else:
        print(" Kurulacak yeni paket yok." if LANG == "tr" else " No new packages to install.")
    for i, s in enumerate(pending):
        print(f"   {C['cy']}{i + 1:02}{C['r']}  {tr(s.key)}  {C['d']}~{fmt(s.weight)}{C['r']}")
    print()
    ui = UI(steps)
    ui.clock = eta.start(ui, steps, chosen, SIZES)
    for message in verified:
        print(" " + message)
        ui.log.write(message + "\n")
    ui.line(f"network: {'OFFLINE - ' + why if why else 'ok'}; proxy: {bool(NET_ENV)}; "
            f"python: {sys.version.split()[0]}; lang: {LANG}")
    t0 = time.time()
    try:
        ok = ui.run(state)
    finally:
        ui.clock.meter.on = False
        ui.log.close()
    if ok and os.name == "nt":
        save_profile(PROFILE)
    warn = any(s.state == "warn" for s in steps)
    if ok:
        count_ok = sum(s.state == "ok" for s in steps)
        resumed = sum(s.state == "skip" and bool(s.note) for s in steps)
        warnings = sum(s.state == "warn" for s in steps)
        summary = (f"{resumed} zaten kurulu   ·   {count_ok} tamamlandı   ·   {warnings} uyarı" if LANG == "tr"
                   else f"{resumed} already installed   ·   {count_ok} completed   ·   {warnings} warnings")
        print(f"\n {C['cy']}{'─' * (WIDTH - 2)}{C['r']}\n {C['b']}{summary}{C['r']}")
    color = C["gr"] if ok and not warn else C["ye"] if ok else C["re"]
    title = tr("done") if ok and not warn else tr("done_warn") if ok else tr("failed")
    print(f"\n {color}{C['b']}{title}{C['r']}  ·  {tr('total')} {fmt(time.time() - t0)}")
    for step in steps:
        if step.state in ("warn", "fail"):
            print(f" [{step.state.upper()}] {tr(step.key)}\n    {step.note or 'See log'}")
    if (jdk := app_jdk()) and "mobile" in wanted:
        print(" " + tr("java_where", p=jdk))
    print(f" {C['d']}{tr('log')}: {ui.log.name}{C['r']}")
    if ok:
        print(f"\n {C['cy']}{C['b']}{tr('start') if os.name == 'nt' else './run.sh'}{C['r']}\n")
    if not ok or warn:
        print(" Sorunu giderdikten sonra tekrar çalıştırın. Yeni seçimler için AIIQ_FRESH=1." if LANG == "tr"
              else " Resolve the issue before retrying. Set AIIQ_FRESH=1 to choose again.")
    if ok and not warn:
        state["complete"] = True
        atomic_json(STATE, state)
    return (4 if warn else 0) if ok else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError as exc:
        print(f"[X] {exc}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print(f"\n{C['r']}Kurulum durduruldu / Setup interrupted. Run again to resume.")
        sys.exit(130)
