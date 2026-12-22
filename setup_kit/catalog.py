"""What the installer can set up, grouped, with sizes, dependencies and the four presets (the old profiles).

Module ids: deps · core · ffmpeg · php · wsl · searxng · docker · mobile.sdk · mobile.emulator · mobile.maestro · java.env · voices ·
tts.<pack> · llamacpp · ngrok · agent.codex · agent.claude · agent.agy ("agents", the older single module, means
all three). installer.py turns a chosen set into its steps (steps_for)."""
from __future__ import annotations

import os
from .picker import Group, Item

# Turkish voice packs by tier (backend/app/voice/packs.py order): light runs anywhere, medium is slow on CPU, the
# last five need an NVIDIA GPU. Sizes are the registry's when the virtual environment can import it.
TIER_MB = {"light": 500, "medium": 2000, "gpu": 7000}
AGENTS = ("codex", "claude", "agy")
AGENT_DEFAULT = {"agent.codex", "agent.claude", "agent.agy"}  # what "agents" means
AGENT_MB = {"codex": 60, "claude": 70, "agy": 40}

TXT = {
    "g_servers": ("Yerel sunucular (localhost)", "Local servers (localhost)"),
    "g_mobile": ("Mobil geliştirme", "Mobile development"),
    "g_voice": ("Sesler", "Voices"),
    "g_tools": ("Araçlar", "Tools"),
    "g_core": ("Çekirdek (her zaman)", "Core (always)"),
    "g_media": ("Medya", "Media"),
    "ffmpeg": ("ffmpeg (video, ses, ekran kaydı)", "ffmpeg (video, audio, screen recording)"),
    "ffmpeg_d": ("Video stüdyosu, ses dönüştürme ve konuşma için.", "For the video studio, audio conversion and speech."),
    "deps": ("Git, GitHub CLI, Node.js + npm", "Git, GitHub CLI, Node.js + npm") if os.name == "nt" else
            ("Git, GitHub CLI, Node.js + npm, bildirimler", "Git, GitHub CLI, Node.js + npm, notifications"),
    "core": ("Python paketleri, tarayıcı motoru, arayüz", "Python packages, browser engine, interface"),
    "php": ("Windows PHP + 14 eklenti", "Windows PHP + 14 extensions"),
    "php_d": ("Modellerin PHP betiklerini bu bilgisayarda çalıştırması için (yönetici izni gerekmez). PHPStan kod denetimi de kurulur.",
              "So models can run PHP scripts on this computer (no admin rights). The PHPStan code check comes with it."),
    "wsl": ("PHP / MySQL test sunucusu (WSL2 Ubuntu + Apache + MySQL + phpMyAdmin)",
            "PHP / MySQL test server (WSL2 Ubuntu + Apache + MySQL + phpMyAdmin)"),
    "wsl_d": ("Laravel, WordPress ve MySQL siteleri burada çalışır. WSL yoksa yönetici izni ve yeniden başlatma ister.",
              "Laravel, WordPress and MySQL sites run here. Without WSL it needs admin rights and a restart."),
    "searxng": ("SearXNG özel arama motoru (127.0.0.1:8888)", "SearXNG private search engine (127.0.0.1:8888)"),
    "searxng_d": ("Web araştırmasının ana kaynağı: anahtarsız, kotasız. Docker seçiliyse Docker'da, değilse WSL "
                  "Ubuntu'da çalışır.", "The main source of web research: no key, no quota. Runs in Docker when Docker "
                  "is chosen, otherwise in WSL Ubuntu."),
    "docker": ("Docker Desktop", "Docker Desktop"),
    "docker_d": ("Konteyner motoru (yönetici izni ister, WSL2 kullanır). SearXNG, Docker çalışıyorsa onda, değilse WSL'de kurulur.",
                 "Container engine (admin rights, uses WSL2). SearXNG goes into Docker when it runs, else into WSL."),
    "msdk": ("Android SDK + JDK 21 + Gradle", "Android SDK + JDK 21 + Gradle"),
    "msdk_d": ("Android uygulamalarını derlemek için temel (kullanıcı klasörüne, yönetici izni gerekmez). Java/Kotlin kod denetimi (Kotlin derleyicisi) de kurulur.",
               "The base for building Android apps (user folder, no admin rights). The Java/Kotlin code check (Kotlin compiler) comes with it."),
    "memu": ("Android emülatörü + sistem görüntüsü + Pixel cihazı", "Android emulator + system image + Pixel device"),
    "memu_d": ("Uygulamayı sanal telefonda açıp ekran görüntüsü almak için (en büyük parça).",
               "To open the app on a virtual phone and take screenshots (the largest part)."),
    "mmae": ("Maestro (arayüz test akışları)", "Maestro (UI test flows)"),
    "mflu": ("Flutter SDK", "Flutter SDK"),
    "mflu_d": ("Tek koddan Android ve iOS uygulaması; Android SDK ve JDK 21 ile çalışır (yönetici izni gerekmez, ~1,8 GB).",
               "One codebase for Android and iOS apps; works with the Android SDK and JDK 21 (no admin rights, ~1.8 GB)."),
    "mmae_d": ("Mobil uygulamada dokunma / yazma adımlarını otomatik dener.", "Runs tap / type steps on the mobile app."),
    "java": ("JDK'yı Windows'a tanıt (JAVA_HOME + kullanıcı PATH)", "Register the JDK with Windows (JAVA_HOME + user PATH)"),
    "java_d": ("Kurulan taşınabilir JDK, uygulama dışındaki terminallerde de 'java' / 'javac' olarak görünür. Uygulama "
               "kendi içinde bunu zaten yapar.", "The portable JDK shows as 'java' / 'javac' in terminals outside the "
               "app too. The app already does this inside itself."),
    "voices": ("Yerel sesler (Türkçe Piper kadın + erkek, İngilizce Kokoro)", "Local voices (Turkish Piper female + male, English Kokoro)"),
    "voices_d": ("İnternetsiz konuşma, ilk açılıştan itibaren.", "Offline speech from the first start."),
    "tts_light": ("hafif", "light"), "tts_medium": ("orta, CPU'da yavaş", "medium, slow on CPU"),
    "tts_gpu": ("NVIDIA GPU ister", "needs an NVIDIA GPU"),
    "tts_d": ("Türkçe ses paketi: kendi ortamına kurulur, sonradan Ayarlar > Sesler'den de eklenip kaldırılabilir.",
              "Turkish voice pack: installed in its own environment; can be added or removed later in Settings > Voices."),
    "llamacpp": ("llama.cpp llama-server (yerel sohbet önbelleği diske)", "llama.cpp llama-server (local chat cache on disk)"),
    "llamacpp_d": ("Ollama'nın GGUF dosyalarını çalıştırır; uzun yerel sohbetler daha hızlı devam eder.",
                   "Runs Ollama's GGUF files; long local chats resume faster."),
    "lmstudio": ("LM Studio", "LM Studio"),
    "lmstudio_d": ("Yerel modelleri indirip çalıştıran masaüstü uygulaması; Ollama'nın yanında ikinci bir yerel sağlayıcı.",
                   "Desktop app that downloads and runs local models; a second local provider next to Ollama."),
    "colibri": ("Colibri motoru (deneysel)", "Colibri engine (experimental)"),
    "colibri_d": ("RAM'e sığmayan dev MoE modellerini SSD'den akıtarak çalıştırır. Yalnız motor kurulur, model indirilmez.",
                  "Runs huge MoE models that do not fit in RAM by streaming them from the SSD. Only the engine, no model."),
    "ngrok": ("ngrok (MCP internet adresi)", "ngrok (MCP internet address)"),
    "ngrok_d": ("Claude, Codex ve diğer MCP programlarının bu uygulamanın araçlarına internetten ulaşması için https adresi verir. Ücretsiz ngrok hesabı ister; hesap "
                "uygulamada Ayarlar > MCP > AI IQ 300 MCP > İnternet adresi'nde bağlanır.",
                "Gives the https address through which Claude, Codex and other MCP programs reach this app's tools. Needs a free ngrok account, "
                "connected in the app: Settings > MCP > AI IQ 300 MCP > Internet address."),
    "g_agents": ("Kodlama ajanları", "Coding agents"),
    "agent.codex": ("Codex CLI (OpenAI)", "Codex CLI (OpenAI)"),
    "agent.codex_d": ("ChatGPT aboneliğinizle çalışır.", "Runs with your ChatGPT subscription."),
    "agent.claude": ("Claude Code (Anthropic)", "Claude Code (Anthropic)"),
    "agent.claude_d": ("Claude aboneliğinizle çalışır.", "Runs with your Claude subscription."),
    "agent.agy": ("Antigravity CLI (Google)", "Antigravity CLI (Google)"),
    "agent.agy_d": ("Google hesabınızla çalışır.", "Runs with your Google account."),
    "with_app": ("{a} uygulamasıyla geliyor", "comes with the {a} app"),
    "found": ("bu bilgisayarda var", "on this computer"),
    "ready": ("hazır", "ready"),
    "partial": ("eksikler tamamlanır", "missing parts are added"),
    "absent": ("bu bilgisayarda yok", "not on this computer"),
    "docker_off": ("kurulu, şu an çalışmıyor", "installed, not running now"),
    "docker_gone": ("bu bilgisayarda yok (kaldırılmış, eski ayar klasörü duruyor)",
                    "not on this computer (removed, its old settings folder is left)"),
    "sdk_full": ("bu bilgisayarda var · JDK 21 + Gradle kurulu", "on this computer · JDK 21 + Gradle installed"),
    "java_on": ("Windows'a tanıtılmış", "registered with Windows"),
    "java_off": ("JDK kurulu ama Windows PATH'inde değil; uygulama kendi içinde kullanır",
                 "JDK installed but not on the Windows PATH; the app uses it inside itself"),
}


def tx(key: str, lang: str) -> str:
    return TXT[key][0 if lang == "tr" else 1]


def expand(mods: set[str]) -> set[str]:
    """The older module ids in today's: "agents" -> the three agents it covered."""
    out = set(mods)
    if "agents" in out:
        out = (out - {"agents"}) | AGENT_DEFAULT
    return out


def tts_tiers(names: list[str]) -> dict[str, str]:
    return {n: "light" if i < 6 else "medium" if i < 13 else "gpu" for i, n in enumerate(names)}


def build(lang: str, names: list[str], packs: dict, info: dict) -> list[Group]:
    """info: what is already here (php, wsl dict, searxng, docker, mobile dict, voices, tts set, nvidia_gb)."""
    t = lambda k: tx(k, lang)  # noqa: E731
    have = lambda ok: t("found") if ok else ""  # noqa: E731
    w = info.get("wsl") or {}
    wsl_mb = 0 if w.get("ready") else 350 if w.get("ubuntu") else 750
    mob = info.get("mobile") or {}
    sdk_full = bool(mob.get("sdk_found") and mob.get("jdk") and mob.get("gradle"))
    tiers = tts_tiers(names)
    tts_items = []
    for n in names:
        row = packs.get(n) or {}
        tier = tiers[n]
        label = row.get("label") or n
        here = n in (info.get("tts") or set())
        note = t("found") if here else t(f"tts_{tier}")
        mb = 0 if here else row.get("mb") or TIER_MB[tier]  # already installed: nothing to download
        tts_items.append(Item(f"tts.{n}", label, t("tts_d"), mb, mb / 1000 * 3 if mb else 0.2, note=note))
    return [
        Group("core", t("g_core"), [Item("deps", t("deps"), "", 0 if info.get("deps") else 250, 0.3 if info.get("deps") else 4,
                                         locked=True, note=have(info.get("deps"))),
                                    Item("core", t("core"), "", 0 if info.get("core") else 1000,
                                         1 if info.get("core") else 6, locked=True, note=have(info.get("core")))], open=False),
        Group("media", t("g_media"), [Item("ffmpeg", t("ffmpeg"), t("ffmpeg_d"), 0 if info.get("ffmpeg") else 90,
                                           0.2 if info.get("ffmpeg") else 2, note=have(info.get("ffmpeg")))], open=False),
        Group("servers", t("g_servers"), [
            Item("php", t("php"), t("php_d"), 0 if info.get("php") else 32 if info.get("php_exe") else 72, 0.3 if info.get("php") else 1,
                 note=have(info.get("php"))),
            Item("wsl", t("wsl"), t("wsl_d"), wsl_mb, 0.5 if w.get("ready") else 15 if not w.get("ubuntu") else 6,
                 note=t("ready") if w.get("ready") else t("partial") if w.get("ubuntu") else ""),
            Item("searxng", t("searxng"), t("searxng_d"), 0 if info.get("searxng") else 300, 0.2 if info.get("searxng") else 5,
                 needs=("docker",) if info.get("searxng_backend") == "docker" or (
                     not info.get("searxng") and (info.get("docker") or not w.get("ready"))) else (),
                 note=t("ready") if info.get("searxng") else ""),
            Item("docker", t("docker"), t("docker_d"), 0 if info.get("docker") else 600, 0.2 if info.get("docker") else 10,
                 note=(t("found") if info.get("docker_up") else t("docker_off")) if info.get("docker")
                 else t("docker_gone") if info.get("docker_left") else t("absent")),
        ]),
        Group("mobile", t("g_mobile"), [
            Item("mobile.sdk", t("msdk"), t("msdk_d"), (0 if sdk_full else 120 if mob.get("sdk_found") else 1500) + (0 if mob.get("kotlinc") else 91),
                 0.5 if sdk_full else 2 if mob.get("sdk_found") else 10,
                 note=t("sdk_full") if sdk_full else t("partial") if mob.get("sdk_found") else ""),
            Item("mobile.emulator", t("memu"), t("memu_d"), 0 if mob.get("images") else 3000, 0.5 if mob.get("images") else 15,
                 needs=("mobile.sdk",),
                 note=have(bool(mob.get("images")))),
            Item("mobile.maestro", t("mmae"), t("mmae_d"), 0 if mob.get("maestro") else 60, 0.2 if mob.get("maestro") else 1,
                 needs=("mobile.sdk",),
                 note=have(bool(mob.get("maestro")))),
            Item("mobile.flutter", t("mflu"), t("mflu_d"), 0 if mob.get("flutter") else 1800, 0.3 if mob.get("flutter") else 12,
                 needs=("mobile.sdk",), note=have(bool(mob.get("flutter")))),
            Item("java.env", t("java"), t("java_d"), 0, 0.2, needs=("mobile.sdk",),
                 note=t("java_on") if info.get("java_env") else t("java_off") if mob.get("jdk") else ""),
        ], open=True),
        Group("voice", t("g_voice"), [Item("voices", t("voices"), t("voices_d"), 0 if info.get("voices") else 245,
                                           0.2 if info.get("voices") else 2, note=have(info.get("voices"))),
                                      *tts_items], open=False),
        Group("tools", t("g_tools"), [Item("llamacpp", t("llamacpp"), t("llamacpp_d"), 0 if info.get("llamacpp") else 25, 0.3,
                                           note=have(info.get("llamacpp"))),
                                      Item("lmstudio", t("lmstudio"), t("lmstudio_d"), 0 if info.get("lmstudio") else 675,
                                           0.2 if info.get("lmstudio") else 4, note=have(info.get("lmstudio"))),
                                      Item("colibri", t("colibri"), t("colibri_d"), 0 if info.get("colibri") else 24, 0.5,
                                           note=have(info.get("colibri"))),
                                      Item("ngrok", t("ngrok"), t("ngrok_d"), 0 if info.get("ngrok") else 15, 0.3,
                                           note=have(info.get("ngrok")))]),
        Group("agents", t("g_agents"), [agent_item(c, info, t) for c in AGENTS], open=True),
    ]


def agent_item(cmd: str, info: dict, t) -> Item:
    here = (info.get("agents") or {}).get(cmd) or {}
    note = t("with_app").format(a=here["desktop"]) if here.get("desktop") else t("found") if here else ""
    return Item(f"agent.{cmd}", t(f"agent.{cmd}"), t(f"agent.{cmd}_d"), 0 if here else AGENT_MB[cmd],
                0.2 if here else 1, note=note)


def presets(profiles: dict, names: list[str], nvidia: bool) -> dict[str, set[str]]:
    """The four old profiles as module sets (installer.PROFILES stays the source of what each one covers)."""
    tiers = tts_tiers(names)
    light = {f"tts.{n}" for n, tr in tiers.items() if tr == "light"}
    every = {f"tts.{n}" for n, tr in tiers.items() if tr != "gpu" or nvidia}
    out = {}
    for name, p in profiles.items():
        steps = p["steps"]
        mods = {"core"}
        mods |= {s for s in ("wsl", "searxng", "voices", "llamacpp") if s in steps}
        if "agents" in steps:
            mods |= AGENT_DEFAULT
        if "php" in p.get("tools", ()):
            mods.add("php")
        if "ffmpeg" in p.get("tools", ()):
            mods.add("ffmpeg")
        if "ngrok" in p.get("tools", ()):
            mods.add("ngrok")
        if "mobile" in steps:
            mods |= {"mobile.sdk", "mobile.emulator", "mobile.maestro"}
        if "tts" in steps:
            mods |= every if name == "ultimate" else light
        out[name] = mods
    return out


def steps_for(chosen: set[str]) -> set[str]:
    """installer.py step keys for a module set (core steps always)."""
    steps = {"deps", "venv", "pip", "browser", "npm", "build"}
    chosen = expand(chosen)
    steps |= {m for m in chosen if m.startswith("agent.")}
    if "ffmpeg" in chosen:
        steps.add("ffmpeg")
    if "ngrok" in chosen:
        steps.add("ngrok")
    steps |= {m for m in ("wsl", "searxng", "voices", "llamacpp", "docker", "lmstudio", "colibri") if m in chosen}
    if "php" in chosen:
        steps.add("tools")
    if any(m.startswith("mobile.") for m in chosen):
        steps.add("mobile")
    if "java.env" in chosen:
        steps.add("java")
    if any(m.startswith("tts.") for m in chosen):
        steps.add("tts")
    return steps


def from_env(raw: str, names: list[str], base: set[str]) -> set[str]:
    """AIIQ_MODULES (unattended): "php,searxng,mobile,tts.seda" adds, "-wsl" removes, "mobile" means all its
    parts, "tts" the light packs, "tts.all" every pack; a preset name ("developer") starts from that preset."""
    out = set(base)
    tiers = tts_tiers(names)
    for word in raw.replace(" ", ",").split(","):
        word = word.strip().lower()
        if not word:
            continue
        drop = word.startswith("-")
        word = word.lstrip("-+")
        if word == "mobile":
            mods = {"mobile.sdk", "mobile.emulator", "mobile.maestro", "mobile.flutter"}
        elif word == "tts":
            mods = {f"tts.{n}" for n, t in tiers.items() if t == "light"}
        elif word == "tts.all":
            mods = {f"tts.{n}" for n in names}
        elif word == "agents":
            mods = set(AGENT_DEFAULT)
        elif word == "agents.all":
            mods = {f"agent.{a}" for a in AGENTS}
        else:
            mods = {word}
        out = out - mods if drop else out | mods
    return out
