"""The file icons of the cards and the download page: every ending has a colour and a sign (drawn here, 24 x 24 lines)."""
from __future__ import annotations

import html

SIGNS = {
    "code": "M9 7l-5 5 5 5M15 7l5 5-5 5",
    "sheet": "M4 5h16v14H4zM4 9.7h16M4 14.4h16M10 5v14",
    "text": "M5 6h14M5 10h14M5 14h14M5 18h8",
    "slides": "M3 4h18M5 4v11h14V4M12 15v5M8.500 20h7",
    "image": "M4 5h16v14H4zM4 16l5-5 4.500 4.500L16 13l4 4M15.500 9h.01",
    "video": "M4 6h11v12H4zM15 10.500l5-3v9l-5-3",
    "audio": "M9 18V6l10-2v12M9 18a2.500 2.500 0 1 1-5 0 2.500 2.500 0 0 1 5 0M19 16a2.500 2.500 0 1 1-5 0 2.500 2.500 0 0 1 5 0",
    "zip": "M5 3.500h14v17H5zM12 3.500v2M12 7.500v2M12 11.500v2M10.500 15.500h3v2.500h-3z",
    "db": "M5 6c0-1.700 3.100-3 7-3s7 1.300 7 3-3.100 3-7 3-7-1.300-7-3M5 6v12c0 1.700 3.100 3 7 3s7-1.300 7-3V6M5 12c0 1.700 3.100 3 7 3s7-1.300 7-3",
    "term": "M5 7l5 5-5 5M12 17h7",
    "data": "M9 4c-2 0-3 1-3 3v2c0 1.500-1 3-2 3 1 0 2 1.500 2 3v2c0 2 1 3 3 3M15 4c2 0 3 1 3 3v2c0 1.500 1 3 2 3-1 0-2 1.500-2 3v2c0 2-1 3-3 3",
    "web": "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M3 12h18M12 3c5 5.500 5 12.500 0 18M12 3c-5 5.500-5 12.500 0 18",
    "app": "M12 3l8 4.500v9L12 21l-8-4.500v-9zM4 7.500l8 4.500 8-4.500M12 12v9",
    "font": "M5 19l7-15 7 15M7.800 13h8.400",
    "mail": "M4 6h16v12H4zM4 7l8 6 8-6",
    "book": "M12 6c-2-1.500-5-2-8-2v14c3 0 6 .5 8 2 2-1.500 5-2 8-2V4c-3 0-6 .5-8 2zM12 6v14",
    "key": "M15 4a5 5 0 1 0 0 10 5 5 0 0 0 0-10M11.500 12.500L4 20M7 17l2.500 2.500",
    "gear": "M12 8.500a3.500 3.500 0 1 0 0 7 3.500 3.500 0 0 0 0-7M12 3v3M12 18v3M3 12h3M18 12h3M5.600 5.600l2.200 2.200M16.200 16.200l2.200 2.200M5.600 18.400l2.200-2.200M16.200 7.800l2.200-2.200",
    "file": "M7 3h7l4 4v14H7zM14 3v4h4",
}
_GROUPS = (
    ("text", "#dc2626", "pdf"), ("text", "#2b579a", "doc docx odt rtf pages"), ("text", "#64748b", "txt log nfo srt vtt"),
    ("text", "#475569", "md markdown mdx rst"), ("sheet", "#15803d", "xls xlsx xlsm csv tsv ods numbers"),
    ("slides", "#c2410c", "ppt pptx odp key"), ("book", "#7c3aed", "epub mobi"),
    ("image", "#db2777", "png jpg jpeg gif webp svg bmp ico avif tif tiff heic psd ai fig"),
    ("video", "#9333ea", "mp4 mov avi mkv webm m4v ogv"), ("audio", "#0891b2", "mp3 wav ogg flac m4a aac opus weba mid"),
    ("zip", "#a16207", "zip rar 7z tar gz tgz bz2 xz"), ("db", "#0284c7", "sql db sqlite sqlite3 db3 mdb accdb"),
    ("term", "#334155", "sh bash zsh bat cmd ps1 psm1"), ("web", "#e34f26", "html htm vue svelte astro"),
    ("code", "#7c4dff", "css scss sass less"), ("code", "#a16207", "js mjs cjs jsx"), ("code", "#3178c6", "ts tsx"),
    ("code", "#3776ab", "py ipynb pyw"), ("code", "#6875a8", "php blade"), ("code", "#b91c1c", "java rb jsp"), ("code", "#7f52ff", "kt kts"),
    ("code", "#047857", "c h cpp hpp cc cs go rs swift dart lua r pl scala ex asm m vb"),
    ("data", "#b45309", "json jsonl yml yaml toml xml plist geojson"), ("gear", "#57534e", "ini env conf cfg properties lock gradle editorconfig gitignore dockerfile"),
    ("app", "#0f766e", "exe msi apk aab ipa dmg deb rpm appimage jar iso dll so"), ("app", "#9a3412", "glb gltf obj stl fbx blend"),
    ("font", "#be185d", "ttf otf woff woff2 eot"), ("mail", "#1d4ed8", "eml msg ics vcf"), ("key", "#854d0e", "pem crt cer pfx"))
KINDS = {e: (color, sign) for sign, color, exts in _GROUPS for e in exts.split()}
NONE = ("#475569", "file")


def badge(ext: str) -> str:
    """The icon as HTML (the card's script draws the same one)."""
    color, sign = KINDS.get(ext, NONE)
    return (f'<span class="badge" style="background:{color}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{SIGNS[sign]}"/></svg>'
            f'<b>{html.escape(ext[:5].upper())}</b></span>')

# The app's logo for the programs that show one beside a server (MCP "icons") and for the cards
LOGO_PNG = (
    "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"
    "AABJRU5ErkJggg=="
)
LOGO = [{"src": "data:image/png;base64," + LOGO_PNG, "mimeType": "image/png", "sizes": ["64x64"]}]
