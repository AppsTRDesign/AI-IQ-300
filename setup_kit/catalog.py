"""What the installer can set up, grouped, with sizes, dependencies and the four presets (the old profiles).

Module ids: deps · core · ffmpeg · php · dotnet · imagegen · wsl · searxng · docker · mobile.sdk · mobile.jdk · mobile.gradle · mobile.kotlin ·
mobile.emulator · mobile.maestro · java.env · voices ·
tts.<pack> · pack.<video program> · llamacpp · ngrok · agent.codex · agent.claude · agent.agy ("agents", the older single module, means
all three). installer.py turns a chosen set into its steps (steps_for)."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .picker import Group, Item

# Video programs (backend/app/skillpacks.py reads the same list): module id pack.<id>
PACKS: dict[str, dict] = json.loads((Path(__file__).parents[1] / "backend/app/skillpacks.json").read_text(encoding="utf-8"))
PACK_SETS = {"creator": {"hyperframes", "remotion"}, "ultimate": {"hyperframes", "remotion"}}  # OpenMontage (the largest, AGPL) only when ticked by hand

# Turkish voice packs by tier (backend/app/voice/packs.py order): light runs anywhere, medium is slow on CPU, the
# last five need an NVIDIA GPU. Sizes are the registry's when the virtual environment can import it.
TIER_MB = {"light": 500, "medium": 2000, "gpu": 7000}
# The parts an Android build needs. Each has its own row and is found on its own (2026-12-28), but they are chosen
# and removed together: none of them builds an app without the others.
MOBILE_BASE = ("mobile.sdk", "mobile.jdk", "mobile.gradle", "mobile.kotlin", "mobile.cmdline")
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
    "ffmpeg": ("ffmpeg video kiti", "ffmpeg video kit"),
    "ffmpeg_d": ("Video Stüdyosu ve fotoğraftan video bununla çalışır; ses dönüştürme, ekran kaydı ve konuşma da. Üç video programından ayrıdır.",
                 "The Video Studio and videos from photos run on it; also audio conversion, screen recording and speech. Apart from the three video programs."),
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
    "msdk": ("Android SDK", "Android SDK"),
    "msdk_d": ("Android uygulamalarını derlemek için temel (yönetici izni gerekmez). JDK, Gradle ve Kotlin ile birlikte çalışır.",
               "The base for building Android apps (no admin rights). Works together with the JDK, Gradle and Kotlin."),
    "mjdk": ("JDK 21 (Java)", "JDK 21 (Java)"),
    "mjdk_d": ("Android derlemesinin Java'sı. Bilgisayarda uygun bir JDK varsa (Android Studio'nunki de) o kullanılır.",
               "The Java of Android builds. A fitting JDK on this computer (Android Studio's too) is used as it is."),
    "mgra": ("Gradle", "Gradle"),
    "mgra_d": ("Android projelerini derleyen araç; bir kez kurulur, tüm projeler paylaşır.",
               "The tool that builds Android projects; installed once, shared by every project."),
    "mkot": ("Kotlin derleyicisi", "Kotlin compiler"),
    "mkot_d": ("Kotlin dosyalarının kod denetimi için.", "For the code check of Kotlin files."),
    "mcmd": ("Android komut satırı araçları (cmdline-tools)", "Android command-line tools (cmdline-tools)"),
    "mcmd_d": ("sdkmanager ve avdmanager: SDK paketlerini ve sanal telefonları kurar.", "sdkmanager and avdmanager: they install SDK packages and virtual phones."),
    "mavd": ("Sanal telefon (AVD)", "Virtual phone (AVD)"),
    "mavd_d": ("Emülatörün açtığı cihaz. Sizin bir cihazınız varsa o kullanılır.", "The device the emulator opens. A device of your own is used when there is one."),
    "memu": ("Android emülatörü + sistem görüntüsü + Pixel cihazı", "Android emulator + system image + Pixel device"),
    "memu_d": ("Uygulamayı sanal telefonda açıp ekran görüntüsü almak için (en büyük parça).",
               "To open the app on a virtual phone and take screenshots (the largest part)."),
    "mmae": ("Maestro (arayüz test akışları)", "Maestro (UI test flows)"),
    "mflu": ("Flutter SDK", "Flutter SDK"),
    "mflu_d": ("Tek koddan Android ve iOS uygulaması; Android SDK ve JDK 21 ile çalışır (yönetici izni gerekmez, ~2,6 GB).",
               "One codebase for Android and iOS apps; works with the Android SDK and JDK 21 (no admin rights, ~2.6 GB)."),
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
    "dotnet": (".NET SDK 10 (C#)", ".NET SDK 10 (C#)"),
    "dotnet_d": ("Modellerin C# projelerini derleyip çalıştırması ve C# kod denetimi için (uygulamanın klasörüne, yönetici izni gerekmez, ~300 MB).",
                 "So models can build and run C# projects, and for the C# code check (into the app's folder, no admin rights, ~300 MB)."),
    "imagegen": ("Yerel resim motoru (SD-Turbo, ücretsiz)", "Local image engine (SD-Turbo, free)"),
    "imagegen_d": ("Anahtarsız ve internetsiz resim üretimi; web servisleri dolunca devreye girer. CPU'da bir resim 20-60 sn (~5,2 GB). Başka modeller Ayarlar'dan aranıp kurulur.",
                   "Image generation without a key or the internet; used when the web services are used up. One picture takes 20-60 s on a CPU (~5.2 GB). Other models are searched and installed in Settings."),
    "colibri_d": ("RAM'e sığmayan dev MoE modellerini SSD'den akıtarak çalıştırır. Yalnız motor kurulur, model indirilmez.",
                  "Runs huge MoE models that do not fit in RAM by streaming them from the SSD. Only the engine, no model."),
    "ngrok": ("ngrok (MCP internet adresi)", "ngrok (MCP internet address)"),
    "ngrok_d": ("Claude, Codex ve diğer MCP programlarının bu uygulamanın araçlarına internetten ulaşması için https adresi verir. Ücretsiz ngrok hesabı ister; hesap "
                "uygulamada Ayarlar > MCP > AI IQ 300 MCP > İnternet adresi'nde bağlanır.",
                "Gives the https address through which Claude, Codex and other MCP programs reach this app's tools. Needs a free ngrok account, "
                "connected in the app: Settings > MCP > AI IQ 300 MCP > Internet address."),
    "g_video": ("Video üretimi", "Video making"),
    "pack.hyperframes_d": ("Web sayfası olarak yazılıp MP4'e çevrilen videolar: tanıtım, anlatım, grafik, altyazı.", "Videos written as web pages and rendered to MP4: launch films, explainers, charts, captions."),
    "pack.remotion_d": ("React ile yazılan videolar. Kişilere ve en çok 3 kişilik şirketlere ücretsiz; daha büyükleri lisans alır.",
                        "Videos written in React. Free for persons and companies of up to 3 people; larger ones need a licence."),
    "pack.openmontage_d": ("Uçtan uca video yapım programı (AGPL-3.0): ücretsiz görüntülerden belgesel, anlatım, dublaj, uzun videodan kesit. Kendi ortamına kurulur.",
                           "Whole video productions with its own program (AGPL-3.0): documentaries from free footage, explainers, dubbing, clips from long videos. Has its own environment."),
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
    if any(m.startswith("mobile.") or m == "java.env" for m in out):  # "mobile.sdk" was all four until v1.7.7
        out |= set(MOBILE_BASE)
    if out & {"mobile.emulator", "mobile.avd"}:
        out |= {"mobile.emulator", "mobile.avd"}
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
    base = lambda mid, title, key, mb, mins: Item(  # noqa: E731
        mid, t(title), t(title + "_d"), 0 if mob.get(key) else mb, 0.2 if mob.get(key) else mins,
        needs=tuple(m for m in MOBILE_BASE if m != mid), note=have(bool(mob.get(key))))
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
    # the ffmpeg video kit (Video Studio, edit_video, audio, screen recording) heads the video group, apart from the three programs
    ffmpeg = Item("ffmpeg", t("ffmpeg"), t("ffmpeg_d"), 0 if info.get("ffmpeg") else 90, 0.2 if info.get("ffmpeg") else 2,
                  note=have(info.get("ffmpeg")))
    return [
        Group("core", t("g_core"), [Item("deps", t("deps"), "", 0 if info.get("deps") else 250, 0.3 if info.get("deps") else 4,
                                         locked=True, note=have(info.get("deps"))),
                                    Item("core", t("core"), "", 0 if info.get("core") else 1000,
                                         1 if info.get("core") else 6, locked=True, note=have(info.get("core")))], open=False),
        Group("media", t("g_media"), [Item("imagegen", t("imagegen"), t("imagegen_d"), 0 if info.get("imagegen") else 5230,
                                           0.2 if info.get("imagegen") else 12, note=have(info.get("imagegen")))], open=False),
        Group("servers", t("g_servers"), [
            Item("php", t("php"), t("php_d"), 0 if info.get("php") else 32 if info.get("php_exe") else 72, 0.3 if info.get("php") else 1,
                 note=have(info.get("php"))),
            Item("dotnet", t("dotnet"), t("dotnet_d"), 0 if info.get("dotnet") else 304 if os.name == "nt" else 243, 0.3 if info.get("dotnet") else 3,
                 note=have(info.get("dotnet"))),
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
            base("mobile.sdk", "msdk", "sdk_found", 1025, 7), base("mobile.jdk", "mjdk", "jdk", 190, 1),
            base("mobile.gradle", "mgra", "gradle", 135, 1), base("mobile.kotlin", "mkot", "kotlinc", 91, 0.5),
            base("mobile.cmdline", "mcmd", "cmdline", 150, 1),
            Item("mobile.emulator", t("memu"), t("memu_d"), 0 if mob.get("images") else 3000, 0.5 if mob.get("images") else 15,
                 needs=(*MOBILE_BASE, "mobile.avd"),
                 note=have(bool(mob.get("images")))),
            Item("mobile.avd", t("mavd"), t("mavd_d"), 0, 0.2, needs=("mobile.emulator",), note=have(bool(mob.get("avds")))),
            Item("mobile.maestro", t("mmae"), t("mmae_d"), 0 if mob.get("maestro") else 60, 0.2 if mob.get("maestro") else 1,
                 needs=MOBILE_BASE,
                 note=have(bool(mob.get("maestro")))),
            Item("mobile.flutter", t("mflu"), t("mflu_d"), 0 if mob.get("flutter") else 2600, 0.3 if mob.get("flutter") else 18,
                 needs=MOBILE_BASE, note=have(bool(mob.get("flutter")))),
            Item("java.env", t("java"), t("java_d"), 0, 0.2, needs=("mobile.jdk",),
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
        Group("video", t("g_video"), [ffmpeg, *[Item(f"pack.{k}", p["name"], t(f"pack.{k}_d"), 0 if k in (info.get("packs") or ()) else p["mb"],
                                      0.1 if k in (info.get("packs") or ()) else 8 if p.get("program") else 0.3, needs=tuple(p.get("needs", ())),
                                      note=have(k in (info.get("packs") or ())))
                                 for k, p in PACKS.items()]], open=False),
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
        if "dotnet" in p.get("tools", ()):
            mods.add("dotnet")
        if "ffmpeg" in p.get("tools", ()):
            mods.add("ffmpeg")
        if "ngrok" in p.get("tools", ()):
            mods.add("ngrok")
        if "mobile" in steps:
            mods |= {*MOBILE_BASE, "mobile.emulator", "mobile.avd", "mobile.maestro"}
        if "tts" in steps:
            mods |= every if name == "ultimate" else light
        mods |= {f"pack.{k}" for k in PACK_SETS.get(name, ())}
        if any("ffmpeg" in PACKS[m[5:]].get("needs", ()) for m in mods if m.startswith("pack.")):
            mods.add("ffmpeg")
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
    steps |= {m for m in ("wsl", "searxng", "voices", "llamacpp", "docker", "lmstudio", "colibri", "dotnet", "imagegen") if m in chosen}
    if "php" in chosen:
        steps.add("tools")
    if any(m.startswith("mobile.") for m in chosen):
        steps.add("mobile")
    if "java.env" in chosen:
        steps.add("java")
    if any(m.startswith("tts.") for m in chosen):
        steps.add("tts")
    packs = [m[5:] for m in chosen if m.startswith("pack.")]
    if packs:
        steps.add("packs")
    if any("ffmpeg" in PACKS.get(k, {}).get("needs", ()) for k in packs):
        steps.add("ffmpeg")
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
            mods = {*MOBILE_BASE, "mobile.emulator", "mobile.avd", "mobile.maestro", "mobile.flutter"}
        elif word == "tts":
            mods = {f"tts.{n}" for n, t in tiers.items() if t == "light"}
        elif word == "tts.all":
            mods = {f"tts.{n}" for n in names}
        elif word == "packs":
            mods = {f"pack.{k}" for k in PACK_SETS["ultimate"]}
        elif word == "agents":
            mods = set(AGENT_DEFAULT)
        elif word == "agents.all":
            mods = {f"agent.{a}" for a in AGENTS}
        else:
            mods = {word}
        out = out - mods if drop else out | mods
    return out
