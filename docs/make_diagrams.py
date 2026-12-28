"""Draws the diagrams of the README and of docs/WORKFLOW.md: screenshots/diagrams/{system,message,team}-{en,tr}.svg.

    python docs/make_diagrams.py

Standard library only. The look is the one of the logo cards (docs/make_logos.py). Every text stands here in both languages, as (English, Turkish).
"""
from __future__ import annotations

import html
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "screenshots" / "diagrams"
W = 1000
BLUE, VIOLET, GREEN, AMBER, PINK, CYAN = "#5b9dff", "#a78bfa", "#34d399", "#fbbf24", "#f472b6", "#38bdf8"
ICONS = {
    "chat": "M4 5h16v11H9l-5 4z M8 9h8 M8 12h5", "plug": "M9 3v5 M15 3v5 M6 8h12v3a6 6 0 0 1-12 0z M12 17v4",
    "clock": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18 M12 7v5l3 2", "chip": "M7 7h10v10H7z M10 3v4 M14 3v4 M10 17v4 M14 17v4 M3 10h4 M3 14h4 M17 10h4 M17 14h4",
    "cloud": "M7 18a4 4 0 0 1-.5-8A6 6 0 0 1 18 9.500a4.300 4.300 0 0 1-.5 8.500z", "term": "M3 5h18v14H3z M7 9l3 3-3 3 M12 15h5",
    "tool": "M14.500 6.500a4 4 0 0 0-5.300 5.300L3.500 17.500l3 3l5.700-5.700a4 4 0 0 0 5.300-5.300l-2.500 2.500l-3-3z", "book": "M4 4h7a2 2 0 0 1 1 1v15a2 2 0 0 0-1-1H4z M20 4h-7a2 2 0 0 0-1 1v15a2 2 0 0 1 1-1h7z",
    "film": "M3 5h18v14H3z M8 5v14 M16 5v14 M3 9.500h5 M3 14.500h5 M16 9.500h5 M16 14.500h5", "place": "M12 21c5-5 7-8 7-11a7 7 0 0 0-14 0c0 3 2 6 7 11z M12 7.500a2.500 2.500 0 1 0 0 5a2.500 2.500 0 1 0 0-5",
    "phone": "M7 2.500h10v19H7z M10.500 18.500h3", "check": "M12 3l8 3v6c0 5-4 8-8 9c-4-1-8-4-8-9V6z M8.500 12l2.500 2.500l4.500-5", "read": "M4 6h16 M4 11h16 M4 16h9",
    "team": "M9 5a3 3 0 1 0 0 6a3 3 0 1 0 0-6 M3 20a6 6 0 0 1 12 0 M16 6a2.500 2.500 0 1 1 0 5 M17 14a5 5 0 0 1 4 5", "brain": "M12 4a3 3 0 0 0-5 2a3 3 0 0 0-2 5a3 3 0 0 0 2 5a3 3 0 0 0 5 2z M12 4a3 3 0 0 1 5 2a3 3 0 0 1 2 5a3 3 0 0 1-2 5a3 3 0 0 1-5 2z",
    "eye": "M2 12c3-5 6-7 10-7s7 2 10 7c-3 5-6 7-10 7s-7-2-10-7z M12 9a3 3 0 1 0 0 6a3 3 0 1 0 0-6", "save": "M5 3h11l3 3v15H5z M8 3v5h7V3 M8 21v-7h8v7", "hand": "M12 3l9 16H3z M12 9v5 M12 16.500v.5",
}


class Pic:
    def __init__(self, name: str, height: int, title: tuple, lang: int):
        self.name, self.h, self.title, self.lang, self.out = name, height, title[lang], lang, []

    def t(self, pair) -> str:
        return html.escape(pair if isinstance(pair, str) else pair[self.lang])

    def text(self, x, y, s, size=15, fill="#c4cddd", weight=400, anchor="start", spacing=0.0):
        sp = f' letter-spacing="{spacing}"' if spacing else ""
        self.out.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}"{sp}>{self.t(s)}</text>')

    def icon(self, x, y, name, color, size=24):
        self.out.append(f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 24 24"><path d="{ICONS[name]}" fill="none" stroke="{color}" stroke-width="1.700" stroke-linecap="round" stroke-linejoin="round"/></svg>')

    def panel(self, x, y, w, h, color, label=None):
        self.out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="20" fill="{color}" fill-opacity=".045" stroke="{color}" stroke-opacity=".3"/>')
        if label:
            self.text(x + 22, y + 30, label, 13, color, 700, spacing=1.4)

    def card(self, x, y, w, h, color, icon, title, lines=(), size=15):
        self.out.append(f'<g data-w="{w - 16}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#121a29"/><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{color}" fill-opacity=".1" stroke="{color}" stroke-opacity=".55" stroke-width="1.300"/>')
        self.out.append(f'<rect x="{x + 14}" y="{y + 14}" width="36" height="36" rx="10" fill="{color}" fill-opacity=".2"/>')
        self.icon(x + 21, y + 21, icon, color, 22)
        self.text(x + 62, y + 38, title, 17.5, "#ffffff", 650)
        for i, line in enumerate(lines):
            self.text(x + 16, y + 74 + i * 22, line, size)
        self.out.append("</g>")

    def arrow(self, d, color="#7f8ea8"):
        self.out.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2" stroke-opacity=".9" marker-end="url(#a{color[1:]})" class="f"/>')
        self.colors = getattr(self, "colors", set()) | {color}

    def save(self):
        marks = "".join(f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1l8 4l-8 4z" fill="{c}"/></marker>' for c in sorted(getattr(self, "colors", ())))
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {self.h}" width="{W}" height="{self.h}" role="img" aria-label="{self.t(self.title)}"><title>{self.t(self.title)}</title>'
               f'<defs>{marks}<radialGradient id="g1" cx=".15" cy="0" r=".8"><stop offset="0" stop-color="#5b9dff" stop-opacity=".16"/><stop offset="1" stop-color="#5b9dff" stop-opacity="0"/></radialGradient>'
               '<radialGradient id="g2" cx=".9" cy="1" r=".8"><stop offset="0" stop-color="#a78bfa" stop-opacity=".14"/><stop offset="1" stop-color="#a78bfa" stop-opacity="0"/></radialGradient>'
               '<linearGradient id="hub"><stop offset="0" stop-color="#2f6fe4"/><stop offset="1" stop-color="#7c4fe0"/></linearGradient></defs>'
               '<style>text{font-family:"Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif}.f{stroke-dasharray:7 5;animation:f 1.400s linear infinite}@keyframes f{to{stroke-dashoffset:-24}}@media(prefers-reduced-motion:reduce){.f{animation:none}}</style>'
               f'<rect width="{W}" height="{self.h}" rx="24" fill="#0b0f18"/><rect width="{W}" height="{self.h}" rx="24" fill="url(#g1)"/><rect width="{W}" height="{self.h}" rx="24" fill="url(#g2)"/>' + "".join(self.out) + "</svg>\n")
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{self.name}-{('en', 'tr')[self.lang]}.svg").write_text(svg, "utf-8", newline="\n")


def system(lang: int):
    p = Pic("system", 1004, ("AI IQ 300: who asks, who works and with what", "AI IQ 300: kim ister, kim çalışır, neyle çalışır"), lang)
    xs, cw = (30, 350, 670), 300
    p.card(xs[0], 30, cw, 128, BLUE, "chat", ("You", "Siz"), [("Chat, office, Video Studio,", "Sohbet, ofis, Video Stüdyosu,"), ("on the computer or your phone", "bilgisayarda ya da telefonda")])
    p.card(xs[1], 30, cw, 128, VIOLET, "plug", ("Your AI programs", "Yapay zekâ programlarınız"), [("Claude, Codex, Cursor, VS Code,", "Claude, Codex, Cursor, VS Code,"), ("Gemini CLI: over MCP", "Gemini CLI: MCP ile")])
    p.card(xs[2], 30, cw, 128, AMBER, "clock", ("Automations", "Otomasyonlar"), [("At a time, or when a message comes", "Saati gelince ya da mesajla:"), ("from Telegram, Discord, WhatsApp", "Telegram, Discord, WhatsApp")])
    for x, c in zip(xs, (BLUE, VIOLET, AMBER)):
        p.arrow(f"M{x + 150} 160V200", c)
    p.out.append('<rect x="30" y="206" width="940" height="122" rx="20" fill="url(#hub)"/>')
    p.text(500, 246, "AI IQ 300", 27, "#ffffff", 750, "middle")
    for i, s in enumerate((("Reads the request", "İsteği okur"), ("Picks who works", "Çalışanı seçer"), ("Checks the result", "Sonucu denetler"), ("Remembers", "Hatırlar"))):
        x = 54 + i * 226
        p.out.append(f'<rect x="{x}" y="268" width="214" height="40" rx="20" fill="#ffffff" fill-opacity=".17"/>')
        p.text(x + 107, 294, s, 16, "#ffffff", 600, "middle")
    p.arrow("M500 330V362", GREEN)
    p.panel(30, 368, 940, 190, GREEN, ("WHO WORKS: ALONE, AS A TEAM OR IN THE OFFICE", "KİM ÇALIŞIR: TEK BAŞINA, EKİPLE YA DA OFİSTE"))
    xs, cw = (50, 357, 664), 286
    p.card(xs[0], 414, cw, 124, GREEN, "chip", ("Local models", "Yerel modeller"), [("Ollama, LM Studio, llama.cpp,", "Ollama, LM Studio, llama.cpp,"), ("Colibri: on your computer", "Colibri: bilgisayarınızda")])
    p.card(xs[1], 414, cw, 124, GREEN, "cloud", ("Cloud models", "Bulut modeller"), [("29 providers in one pool,", "29 sağlayıcı tek havuzda,"), ("another one when a quota ends", "kota bitince öteki devralır")])
    p.card(xs[2], 414, cw, 124, GREEN, "term", ("Coding agents", "Kodlama ajanları"), [("Codex, Claude Code, Antigravity", "Codex, Claude Code, Antigravity"), ("on your own plan", "kendi aboneliğinizle")])
    p.arrow("M500 560V592", CYAN)
    p.panel(30, 598, 940, 316, CYAN, ("WHAT THEY ALL WORK WITH", "HEPSİNİN ELİNİN ALTINDA"))
    row = [("tool", ("70 tools", "70 araç"), [("Files, commands, web, browser,", "Dosya, komut, web, tarayıcı,"), ("documents, pictures, voice", "belge, görsel, ses")]),
           ("book", ("27 skills, 10 roles", "27 beceri, 10 rol"), [("with 101 ready tools of their own:", "kendi 101 hazır aracıyla:"), ("design, SEO, security, tests …", "tasarım, SEO, güvenlik, test …")]),
           ("film", ("Video Studio", "Video Stüdyosu"), [("19 templates, 54 sounds, voices,", "19 şablon, 54 ses, seslendirme,"), ("HyperFrames and Remotion", "HyperFrames ve Remotion")]),
           ("plug", ("Your connectors", "Bağlayıcılarınız"), [("GitHub, Google, Notion and more", "GitHub, Google, Notion ve"), ("over MCP; social accounts", "dahası MCP ile; sosyal hesaplar")]),
           ("place", ("Where commands run", "Komutların çalıştığı yer"), [("This computer, WSL, SSH,", "Bu bilgisayar, WSL, SSH,"), ("Codespaces, Dev Tunnel", "Codespaces, Dev Tunnel")]),
           ("phone", ("Phone apps", "Telefon uygulamaları"), [("Android Studio and its emulator,", "Android Studio ve emülatörü,"), ("Xcode on a Mac", "Mac'te Xcode")])]
    for i, (icon, title, lines) in enumerate(row):
        p.card(xs[i % 3], 644 + (i // 3) * 132, cw, 120, CYAN, icon, title, lines)
    p.out.append(f'<rect x="30" y="934" width="940" height="46" rx="23" fill="{GREEN}" fill-opacity=".14" stroke="{GREEN}" stroke-opacity=".5"/>')
    p.text(500, 963, ("Out come sites, apps, documents and films that were opened and checked first", "Ortaya önce açılıp denetlenmiş siteler, uygulamalar, belgeler ve filmler çıkar"), 16.5, "#d1fae5", 600, "middle")
    p.save()


def message(lang: int):
    p = Pic("message", 890, ("The path of a message", "Bir mesajın yolu"), lang)
    p.card(30, 30, 460, 142, BLUE, "read", ("1  Read the request", "1  İsteği oku"), [("Your own choices count at once: @agent, /skill,", "Seçtikleriniz hemen geçerli: @ajan, /yetenek,"), ("#MCP, mode, place. No word opens a tool:", "#MCP, kip, yer. Hiçbir kelime araç açmaz:"), ("the model decides what the work needs.", "işe ne gerektiğine model karar verir.")])
    p.card(510, 30, 460, 142, VIOLET, "team", ("2  Pick who works", "2  Çalışanı seç"), [("Local: only when the memory is enough.", "Yerel: yalnız bellek yetiyorsa."), ("Cloud: quota looked at first. Coding agent:", "Bulut: önce kotaya bakılır. Kodlama ajanı:"), ("its own program. Team: a lead with members.", "kendi programı. Ekip: müdür ve üyeler.")])
    p.arrow("M491 101H506", BLUE)
    p.arrow("M740 174V212", VIOLET)
    p.panel(30, 218, 940, 384, CYAN, ("3  THE WORK LOOP, UNTIL THE WORK IS DONE", "3  ÇALIŞMA DÖNGÜSÜ, İŞ BİTENE KADAR"))
    xs = (50, 358, 666)
    p.card(xs[0], 264, 284, 146, CYAN, "brain", ("Think and write", "Düşün ve yaz"), [("Thinking, text and steps", "Düşünce, metin ve adımlar"), ("appear live, also from", "canlı görünür; Codex ve"), ("Codex and Claude Code", "Claude Code'da da")])
    p.card(xs[1], 264, 284, 146, CYAN, "tool", ("Use the tools", "Araçları kullan"), [("Several at the same time.", "Birkaçı aynı anda."), ("One file, one writer:", "Bir dosyaya tek yazar:"), ("nothing is overwritten", "kimse kimseyi ezmez")])
    p.card(xs[2], 264, 284, 146, CYAN, "check", ("Check what happened", "Ne olduğuna bak"), [("The file on disk, the exit code,", "Diskteki dosya, çıkış kodu,"), ("the tests, the code that uses", "testler, değişen kodu"), ("what was changed", "kullanan öteki kodlar")])
    p.arrow("M336 337H354", CYAN)
    p.arrow("M644 337H662", CYAN)
    p.arrow("M808 412V446H192V414", CYAN)
    p.out.append('<rect x="392" y="431" width="216" height="30" rx="15" fill="#0d1624"/>')
    p.text(500, 451, ("result or exact error", "sonuç ya da tam hata"), 15, CYAN, 600, "middle")
    p.card(50, 486, 438, 98, AMBER, "chat", ("You write while it works", "O çalışırken yazarsınız"), [("Read at the next step; nothing starts again", "Sonraki adımda okunur; iş baştan başlamaz")])
    p.card(512, 486, 438, 98, AMBER, "hand", ("Your approval", "Onayınız"), [("Asked before risky steps, as you have set it", "Riskli adımdan önce, ayarınıza göre sorulur")])
    p.arrow("M500 604V642", GREEN)
    p.card(30, 648, 460, 142, GREEN, "eye", ("4  Open it and look", "4  Aç ve bak"), [("Pages are opened, forms tried, documents read", "Sayfalar açılır, formlar denenir, belgeler geri"), ("back. A sure fault goes back into the loop with", "okunur. Kesin hata, satırıyla birlikte döngüye"), ("its line, a few times at most.", "döner; bu en çok birkaç kez olur.")])
    p.card(510, 648, 460, 142, GREEN, "save", ("5  Save and answer", "5  Kaydet ve yanıtla"), [("Checkpoint, record of the chat and memory.", "Kontrol noktası, sohbet kaydı ve hafıza."), ("Continue goes on from there; Undo puts the", "Devam oradan sürdürür; Geri al dosyaları"), ("files back.", "eski hâline getirir.")])
    p.arrow("M491 719H506", GREEN)
    p.out.append(f'<rect x="30" y="814" width="940" height="46" rx="23" fill="{GREEN}" fill-opacity=".14" stroke="{GREEN}" stroke-opacity=".5"/>')
    p.text(500, 843, ("The answer, its steps and the files. What is not finished is said plainly.", "Yanıt, adımları ve dosyalar. Bitmeyen bir şey varsa açıkça söylenir."), 16.5, "#d1fae5", 600, "middle")
    p.save()


def team(lang: int):
    p = Pic("team", 770, ("A team at work", "Bir ekip çalışırken"), lang)
    p.card(230, 30, 540, 120, VIOLET, "team", ("The lead plans", "Müdür planlar"), [("Splits the work and writes the file plan: whose file it is,", "İşi böler, dosya planını yazar: dosya kimin,"), ("what it gives to the others and what it uses of theirs", "ötekilere ne verir, onlardan ne kullanır")])
    p.panel(30, 208, 940, 334, CYAN, ("MEMBERS WORK, EACH WITH A MODEL, ROLE AND TOOLS OF THEIR OWN", "ÜYELER ÇALIŞIR: HER BİRİNİN MODELİ, ROLÜ VE ARAÇLARI KENDİNE"))
    p.arrow("M500 152V202", VIOLET)
    xs = (50, 358, 666)
    p.card(xs[0], 254, 284, 124, CYAN, "chip", ("Backend", "Arka uç"), [("starts at once", "hemen başlar"), ("on a cloud model", "bulut modeliyle")])
    p.card(xs[1], 254, 284, 124, CYAN, "eye", ("Pages", "Sayfalar"), [("start at the same time", "aynı anda başlar"), ("with Claude Code", "Claude Code ile")])
    p.card(xs[2], 254, 284, 124, CYAN, "book", ("Texts", "Metinler"), [("start at the same time", "aynı anda başlar"), ("on another cloud model", "başka bir bulut modeliyle")])
    p.arrow("M192 380V418", CYAN)
    p.arrow("M500 380V418", CYAN)
    p.arrow("M808 380V418", CYAN)
    p.card(50, 424, 900, 100, BLUE, "plug", ("A part that needs the others", "Ötekilere ihtiyacı olan parça"), [("Starts the moment the parts it needs are done and gets their reports and files", "İhtiyacı olan parçalar biter bitmez başlar; raporlarını ve dosyalarını alır")])
    p.arrow("M500 544V588", GREEN)
    p.card(30, 594, 460, 146, GREEN, "check", ("The lead goes over it all", "Müdür hepsini gözden geçirir"), [("Runs and tests the whole project and puts", "Projenin tamamını çalıştırıp dener, yanlışı"), ("right itself what is wrong. No part goes", "kendisi düzeltir. Hiçbir parça üyeye"), ("back to a member.", "geri gönderilmez.")])
    p.card(510, 594, 460, 146, AMBER, "chat", ("You can talk to anyone", "Herkesle konuşabilirsiniz"), [("The lead or a member answers beside the work.", "Müdür ya da üye işin yanında yanıtlar."), ("In the office you see it in 3D: who meets, who", "Ofiste 3B izlersiniz: kim toplantıda, kim"), ("writes, who tests.", "yazıyor, kim deniyor.")])
    p.save()


if __name__ == "__main__":
    for lang in (0, 1):
        system(lang), message(lang), team(lang)
    print("drawn:", ", ".join(sorted(f.name for f in OUT.glob("*.svg"))))
