"""Draws the README's logo rows and AI program cards (screenshots/logos/*.svg) from two icon packages.

python docs/make_logos.py <folder with the unpacked npm packages>
  s16/, s10/  simple-icons 16.0.0 and 10.0.0 (CC0)      lobe/  @lobehub/icons-static-svg (MIT)
A program without a logo there gets a plain sign of its own (SIGNS). The names are the makers' trademarks; they only say what works with the app.
"""
from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "screenshots" / "logos"
P = 'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"'
SIGNS = {
    "llamacpp": f'<g {P}><path d="M7 21v-6c-2-1-3-3-3-5V4l2 3h3c5 0 9 2 9 7v7M11 21v-4h4v4"/><path d="M8 11h.01"/></g>',
    "colibri": f'<g {P}><path d="M2 5l8 4c3-4 8-4 9 0l3 1-3 1c0 5-4 7-8 7l-4 3 1-5C5 14 3 10 2 5z"/><path d="M16 9h.01"/></g>',
    "imagegen": f'<g {P}><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M3 16l5-5 4 4 3-3 6 6"/><circle cx="15.500" cy="8.500" r="1.500"/></g>',
    "phpstan": f'<g {P}><path d="M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z"/><path d="M8.500 12l2.500 2.500 4.500-5"/></g>',
    "maestro": f'<g {P}><rect x="6" y="2" width="12" height="20" rx="3"/><path d="M10.500 9l4 3-4 3z"/></g>',
    "hyperframes": f'<g {P}><rect x="3" y="7" width="13" height="13" rx="2"/><path d="M8 7V4h13v13h-5"/><path d="M8 11l4 2.500L8 16z"/></g>',
    "remotion": f'<g {P}><path d="M6 4c6 1 11 4 14 8-3 4-8 7-14 8-2-5-2-11 0-16z"/><path d="M9.500 9c2.500.5 4 1.500 5.500 3-1.500 1.500-3 2.500-5.500 3z"/></g>',
    "openmontage": f'<g {P}><path d="M3 9h18v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2zM3 9l1.500-5 16 2.500L21 9M9 5l1 4M15 6l1 3"/></g>',
    "pdf": f'<g {P}><path d="M6 2h8l5 5v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zM14 2v5h5M8 13h8M8 17h5"/></g>',
    "piper": f'<g {P}><path d="M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5 11a7 7 0 0 0 14 0M12 18v3"/></g>',
    "requesty": f'<g {P}><path d="M4 12h12M12 7l5 5-5 5M20 5v14"/></g>', "unbound": f'<g {P}><path d="M7 5v7a5 5 0 0 0 10 0M17 3v5M14.500 5.500L17 3l2.500 2.500"/></g>',
    "litellm": f'<g {P}><path d="M4 6h5l6 12h5M4 18h5l2-4M13 10l2-4h5"/></g>', "evren": f'<g {P}><circle cx="12" cy="12" r="4"/><ellipse cx="12" cy="12" rx="10" ry="4" transform="rotate(-25 12 12)"/></g>',
}
# name | icon ("s:" simple-icons, "l:" lobe, "-" own sign) | colour when the icon has none of its own
ROWS = {
    "local": "Ollama|l:ollama|#fff,LM Studio|l:lmstudio|#8b7bff,llama.cpp|-llamacpp|#ff9f5a,Colibri|-colibri|#35d6a8,Image engine|-imagegen|#f472b6",
    "cloud": "OpenAI|l:openai|#fff,Anthropic|l:anthropic|#f0c9a8,Google Gemini|l:gemini-color|,NVIDIA NIM|l:nvidia-color|,Mistral|l:mistral-color|,DeepSeek|l:deepseek-color|,Groq|l:groq|#ff6b45,OpenRouter|l:openrouter|#a5b4fc,"
             "xAI Grok|l:grok|#fff,Hugging Face|l:huggingface-color|,Together|l:together-color|,Cerebras|l:cerebras-color|,Fireworks AI|l:fireworks|#a78bfa,SambaNova|l:sambanova-color|,Cloudflare|l:cloudflare-color|,Vercel|l:vercel|#fff,"
             "Bedrock|l:bedrock-color|,Vertex AI|l:vertexai-color|,Qwen|l:qwen-color|,Kimi|l:moonshot|#fff,MiniMax|l:minimax-color|,Z.ai (GLM)|l:zai|#fff,Baseten|l:baseten|#5eead4,Poe|l:poe-color|,"
             "Ollama Cloud|l:ollama|#fff,LiteLLM|-litellm|#7dd3fc,Requesty|-requesty|#86efac,Unbound|-unbound|#c4b5fd,Evren|-evren|#f9a8d4",
    "code": "Git|s:git|,GitHub|s:github|,Node.js|s:nodedotjs|,npm|s:npm|,Python|s:python|,PHP|s:php|,Composer|s:composer|,PHPStan|-phpstan|#60a5fa,"
            ".NET / C#|s:dotnet|,TypeScript|s:typescript|,Docker|s:docker|,WSL Ubuntu|s:ubuntu|,Apache|s:apache|,MySQL|s:mysql|,phpMyAdmin|s:phpmyadmin|,PowerShell|s:powershell|,"
            "Laravel|s:laravel|,WordPress|s:wordpress|,Playwright|s:playwright|,Chrome|s:googlechrome|,SearXNG|l:searxng-color|,cloudflared|l:cloudflare-color|,ngrok|s:ngrok|,VS Code|s:visualstudiocode|",
    "mobile": "Android Studio|s:androidstudio|,Android SDK|s:android|,Gradle|s:gradle|,Kotlin|s:kotlin|,OpenJDK|s:openjdk|,Flutter|s:flutter|,Maestro|-maestro|#a78bfa,Xcode (Mac)|s:xcode|",
    "media": "HyperFrames|-hyperframes|#5eead4,Remotion|-remotion|#60a5fa,OpenMontage|-openmontage|#fbbf24,FFmpeg|s:ffmpeg|,ElevenLabs|l:elevenlabs|#fff,Piper voices|-piper|#fda4af,Whisper|l:openai|#fff,Pexels|s:pexels|,"
             "Word|s:microsoftword|,Excel|s:microsoftexcel|,PowerPoint|s:microsoftpowerpoint|,PDF|-pdf|#f87171,Unsplash|s:unsplash|,Pixabay|s:pixabay|,Hugging Face|l:huggingface-color|,Openverse|s:openverse|",
    "connect": "Gmail|s:gmail|,Calendar|s:googlecalendar|,Drive|s:googledrive|,Google Sheets|s:googlesheets|,Notion|s:notion|,Atlassian|s:atlassian|,Linear|s:linear|,ClickUp|s:clickup|,"
               "Todoist|s:todoist|,Airtable|s:airtable|,Dropbox|s:dropbox|,Miro|s:miro|,Zapier|s:zapier|,Figma|l:figma-color|,GitLab|s:gitlab|,Sentry|s:sentry|,"
               "Supabase|s:supabase|,Netlify|s:netlify|,Stripe|s:stripe|,PayPal|s:paypal|,PostHog|s:posthog|,Datadog|s:datadog|,Telegram|s:telegram|,Exa|l:exa-color|",
}
AGENT, MCP = ("CODING AGENT", "KODLAMA AJANI"), ("INTEGRATION", "ENTEGRASYON")
CARDS = [
    ("claude-code", "Claude Code", "l:claudecode-color", "#e8916c", AGENT, "Works inside the app, on your Claude plan", "Uygulamanın içinde, Claude aboneliğinizle çalışır"),
    ("codex", "Codex", "l:codex-color", "#4cc3e8", AGENT, "Works inside the app, on your ChatGPT plan", "Uygulamanın içinde, ChatGPT aboneliğinizle çalışır"),
    ("antigravity", "Antigravity", "l:antigravity-color", "#8ab4f8", AGENT, "Works inside the app, on your Google account", "Uygulamanın içinde, Google hesabınızla çalışır"),
    ("chatgpt", "ChatGPT", "l:openai", "#3fd6a0", MCP, "Reaches the tools through the https address", "Araçlara https adresinden ulaşır"),
    ("claude", "Claude Desktop", "l:claude-color", "#d97757", MCP, "All tools and the model pool in one click", "Tüm araçlar ve model havuzu tek tıkla"),
    ("cursor", "Cursor", "l:cursor", "#c7cdd9", MCP, "All tools and the model pool in one click", "Tüm araçlar ve model havuzu tek tıkla"),
    ("vscode", "VS Code", "s:visualstudiocode", "#3ea6f2", MCP, "All tools and the model pool in one click", "Tüm araçlar ve model havuzu tek tıkla"),
    ("gemini-cli", "Gemini CLI", "l:geminicli-color", "#a78bfa", MCP, "All tools and the model pool in one click", "Tüm araçlar ve model havuzu tek tıkla"),
]
FONT = "font-family=\"'Segoe UI',system-ui,-apple-system,'Helvetica Neue',Arial,sans-serif\""


def light(c: str) -> str:
    """A brand's dark colour made readable on the dark tile, its hue kept."""
    import colorsys
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, lum, s = colorsys.rgb_to_hls(r, g, b)
    if .2126 * r + .7152 * g + .0722 * b >= .36:
        return c
    if s < .15:
        return "#ffffff"
    r, g, b = colorsys.hls_to_rgb(h, max(lum, .7), s)
    return "#" + "".join(f"{round(v * 255):02x}" for v in (r, g, b))


class Icons:
    def __init__(self, base: Path):
        self.base, self.n = base, 0
        rows = json.loads(next((base / "s16/package").rglob("simple-icons.json")).read_text(encoding="utf-8"))
        old = json.loads(next((base / "s10/package").rglob("simple-icons.json")).read_text(encoding="utf-8"))
        self.hex = {re.sub(r"[^a-z0-9]", "", x["title"].lower().replace("+", "plus").replace(".", "dot")): "#" + x["hex"] for d in (old, rows) for x in (d if isinstance(d, list) else d["icons"])}

    def get(self, ref: str, colour: str, x: float, y: float, size: float) -> str:
        self.n += 1
        if ref.startswith("-"):
            return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 24 24" color="{colour}">{SIGNS[ref[1:]]}</svg>'
        kind, name = ref.split(":")
        f = self.base / "lobe/package/icons" / f"{name}.svg" if kind == "l" else next((p for v in ("s16", "s10") if (p := self.base / v / "package/icons" / f"{name}.svg").is_file()), None)
        if not f or not f.is_file():
            raise SystemExit(f"no icon {ref}")
        text = f.read_text(encoding="utf-8")
        box = re.search(r'viewBox="([^"]+)"', text)[1]
        body = re.sub(r"<title>.*?</title>", "", re.search(r"(?s)<svg[^>]*>(.*)</svg>", text)[1])
        for i in set(re.findall(r'id="([^"]+)"', body)):  # ids of several logos in one picture must not meet
            body = body.replace(f'id="{i}"', f'id="i{self.n}{i}"').replace(f"url(#{i})", f"url(#i{self.n}{i})").replace(f'href="#{i}"', f'href="#i{self.n}{i}"')
        c = colour or light(self.hex.get(name, "#ffffff"))
        return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{box}" fill="{c}" color="{c}">{body}</svg>'


def row(icons: Icons, spec: str) -> str:
    items, per, w, h, gap = [x.split("|") for x in spec.split(",")], 8, 104, 84, 8
    lines = [items[i:i + per] for i in range(0, len(items), per)]
    W = per * w + (per - 1) * gap
    out = []
    for r, line in enumerate(lines):
        left = (W - len(line) * w - (len(line) - 1) * gap) / 2
        for c, (name, ref, colour) in enumerate(line):
            x, y = left + c * (w + gap), r * (h + gap)
            out.append(f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="13" fill="#11151f" stroke="#2b3345"/>' + icons.get(ref, colour, x + w / 2 - 15, y + 15, 30)
                       + f'<text x="{x + w / 2}" y="{y + 66}" fill="#dbe2ee" font-size="12" font-weight="600" text-anchor="middle" {FONT}>{html.escape(name)}</text>')
    H = len(lines) * (h + gap) - gap
    return f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{html.escape(", ".join(i[0] for i in items))}">' + "".join(out) + "</svg>\n"


def card(icons: Icons, title: str, ref: str, tone: str, label: str, line: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 440 112" width="440" height="112" role="img" aria-label="{html.escape(f"{title}: {line}")}">'
            f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{tone}" stop-opacity=".2"/><stop offset=".55" stop-color="{tone}" stop-opacity=".05"/></linearGradient>'
            f'<radialGradient id="gl"><stop offset="0" stop-color="{tone}" stop-opacity=".34"/><stop offset="1" stop-color="{tone}" stop-opacity="0"/></radialGradient></defs>'
            f'<rect x="1" y="1" width="438" height="110" rx="14" fill="#0b0f18"/><rect x="1" y="1" width="438" height="110" rx="14" fill="url(#bg)" stroke="{tone}" stroke-opacity=".6" stroke-width="1.3"/>'
            f'<circle cx="50" cy="56" r="42" fill="url(#gl)"/>' + icons.get(ref, "" if ref.endswith("-color") or ref.startswith("s:") else tone, 28, 34, 44)
            + f'<path d="M94 24v64" stroke="{tone}" stroke-opacity=".28"/><g {FONT}><text x="112" y="37" fill="{tone}" font-size="12.5" font-weight="700" letter-spacing="1.6">{label}</text>'
              f'<text x="112" y="67" fill="#ffffff" font-size="26" font-weight="700">{html.escape(title)}</text><text x="112" y="91" fill="{tone}" font-size="13.500">{html.escape(line)}</text></g>'
              f'<path d="M322 109.500h66" stroke="{tone}" stroke-width="2.4" stroke-linecap="round"/></svg>\n')


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    icons = Icons(Path(sys.argv[1]))
    OUT.mkdir(parents=True, exist_ok=True)
    for name, spec in ROWS.items():
        (OUT / f"{name}.svg").write_text(row(icons, spec), encoding="utf-8", newline="\n")
    for file, title, ref, tone, label, en, tr in CARDS:
        for i, (lang, line) in enumerate((("en", en), ("tr", tr))):
            (OUT / f"{file}-{lang}.svg").write_text(card(icons, title, ref, tone, label[i], line), encoding="utf-8", newline="\n")
    print(f"{len(list(OUT.glob('*.svg')))} files, {sum(f.stat().st_size for f in OUT.glob('*.svg')) // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
