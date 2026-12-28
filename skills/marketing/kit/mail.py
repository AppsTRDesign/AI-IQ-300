"""An e-mail that looks right in every mail program, from plain Markdown: Outlook, Gmail, phones, dark theme, with its text version.
Usage: <mail.md> <out.html> [--brand "#hex"] [--logo https://...] [--from "Brand, full address"] [--unsubscribe https://... or "{{unsubscribe}}"] [--lang tr]

First lines of the file: "Subject: ..." and "Preview: ..." (the grey line in the inbox). Then # heading, text, lists, **bold**, [links](https://...),
![what it shows](https://picture), and a button as a line of its own: [[Book a table]](https://...). Checks subject length, picture addresses, weight
(Gmail cuts at 102 KB), missing unsubscribe. Sends nothing.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2] / "_lib"))
sys.path.insert(0, str(HERE.parents[2] / "web-design" / "kit"))
import webkit as wk  # noqa: E402
from colours import hexed, ratio, readable, rgb  # noqa: E402

FONT = "font-family:-apple-system,'Segoe UI',Roboto,Helvetica,Arial,sans-serif"


def inline(t: str, brand: str) -> str:
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*([^*\s][^*]*)\*", r"<em>\1</em>", t)
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", rf'<a href="\2" style="color:{brand};text-decoration:underline">\1</a>', t)


def main(argv: list[str]) -> None:
    plain, o = wk.args(argv)
    if len(plain) < 2:
        print(__doc__)
        raise SystemExit(2)
    src = Path(plain[0]).read_text(encoding="utf-8")
    head = dict((m[1].lower(), m[2].strip()) for m in re.finditer(r"(?im)^(subject|preview):\s*(.+)$", src))
    body = re.sub(r"(?im)^(subject|preview):.*\n?", "", src).strip()
    brand = rgb(o.get("brand", "#1f4e79"))
    on = rgb("#ffffff") if ratio(brand, rgb("#ffffff")) >= 3 else rgb("#1a1a1a")
    btn, link = hexed(readable(brand, on)), hexed(readable(brand, rgb("#ffffff")))
    out, text, pics = [], [], []
    p = f"margin:0 0 16px;{FONT};font-size:16px;line-height:1.6;color:#333333"
    for part in re.split(r"\n\s*\n", body):
        part = part.strip()
        if m := re.fullmatch(r"\[\[(.+?)\]\]\((\S+)\)", part):
            out.append(f'<table role="presentation" cellpadding="0" cellspacing="0" border="0" style="margin:8px 0 24px"><tr><td align="center" bgcolor="{btn}" style="border-radius:8px"><a href="{html.escape(m[2])}" '
                       f'style="display:inline-block;padding:14px 28px;{FONT};font-size:16px;font-weight:600;color:{hexed(on)};text-decoration:none;border-radius:8px">{html.escape(m[1])}</a></td></tr></table>')
            text.append(f"{m[1]}: {m[2]}")
        elif m := re.fullmatch(r"!\[(.*?)\]\((\S+)\)", part):
            pics.append(m[2])
            out.append(f'<img src="{html.escape(m[2])}" alt="{html.escape(m[1])}" width="536" style="display:block;width:100%;max-width:536px;height:auto;border:0;border-radius:8px;margin:0 0 20px;{FONT};font-size:14px;color:#666666">')
            text.append(f"[{m[1]}]")
        elif part.startswith("#"):
            n = len(part) - len(part.lstrip("#"))
            t = part.lstrip("# ")
            out.append(f'<h{min(n, 3)} style="margin:0 0 {14 if n == 1 else 10}px;{FONT};font-size:{(28, 21, 17)[min(n, 3) - 1]}px;line-height:1.3;color:#111111">{inline(t, link)}</h{min(n, 3)}>')
            text.append(t.upper() if n == 1 else t)
        elif re.fullmatch(r"-{3,}", part):
            out.append('<div style="border-top:1px solid #e5e5e5;margin:8px 0 24px;line-height:1px;font-size:1px">&nbsp;</div>')
        elif re.match(r"([-*]|\d+\.)\s", part):
            tag = "ol" if part[0].isdigit() else "ul"
            rows = [re.sub(r"^([-*]|\d+\.)\s+", "", x) for x in part.split("\n")]
            out.append(f'<{tag} style="margin:0 0 16px;padding-left:22px">' + "".join(f'<li style="margin:0 0 8px;{FONT};font-size:16px;line-height:1.6;color:#333333">{inline(r, link)}</li>' for r in rows) + f"</{tag}>")
            text.append("\n".join("- " + r for r in rows))
        else:
            out.append(f'<p style="{p}">' + "<br>".join(inline(x, link) for x in part.split("\n")) + "</p>")
            text.append(re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", part.replace("**", "")))
    un, who = o.get("unsubscribe", ""), o.get("from", "")
    foot = html.escape(who) + (f'<br><a href="{html.escape(un)}" style="color:#666666">' + {"tr": "Listeden çık", "de": "Abmelden", "fr": "Se désabonner", "pt": "Cancelar inscrição", "ar": "إلغاء الاشتراك", "ja": "配信停止", "zh": "退订"}.get(o.get("lang", ""), "Unsubscribe") + "</a>" if un else "")
    logo = f'<tr><td style="padding:28px 32px 0"><img src="{html.escape(o["logo"])}" alt="{html.escape(who.split(",")[0])}" height="36" style="display:block;height:36px;width:auto;border:0"></td></tr>' if o.get("logo") else ""
    rtl = ' dir="rtl"' if o.get("lang") == "ar" else ""
    page = f"""<!DOCTYPE html>
<html lang="{o.get('lang', 'en')}"{rtl}>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="color-scheme" content="light dark"><meta name="supported-color-schemes" content="light dark">
<title>{html.escape(head.get('subject', ''))}</title>
<style>@media (max-width:600px){{.pad{{padding:24px 20px!important}}}}@media (prefers-color-scheme:dark){{.bg{{background:#111!important}}.card{{background:#1c1c1c!important}}.card h1,.card h2,.card h3{{color:#fff!important}}.card p,.card li{{color:#ddd!important}}}}</style></head>
<body class="bg" style="margin:0;padding:0;background:#f4f4f4">
<div style="display:none;max-height:0;overflow:hidden;font-size:1px;color:#f4f4f4">{html.escape(head.get('preview', ''))}{'&#847;&zwnj;&nbsp;' * 40}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" class="bg" style="background:#f4f4f4"><tr><td align="center" style="padding:24px 8px">
<!--[if mso]><table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0"><tr><td><![endif]-->
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" class="card" style="max-width:600px;background:#ffffff;border-radius:12px">{logo}
<tr><td class="pad" style="padding:32px">
{chr(10).join(out)}
</td></tr></table>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="max-width:600px"><tr><td align="center" style="padding:20px 32px;{FONT};font-size:12px;line-height:1.6;color:#666666">{foot}</td></tr></table>
<!--[if mso]></td></tr></table><![endif]-->
</td></tr></table></body></html>
"""
    f = Path(plain[1])
    f.write_text(page, encoding="utf-8")
    f.with_suffix(".txt").write_text("\n\n".join(text) + (f"\n\n--\n{who}\n{un}" if who or un else "") + "\n", encoding="utf-8")
    say, s = [], head.get("subject", "")
    say += ["no Subject: line"] if not s else [f"the subject has {len(s)} characters: a phone shows about 40"] if len(s) > 50 else []
    say += ["no Preview: line: the inbox shows the first words of the text"] if not head.get("preview") else ["the preview should be under 90 characters"] if len(head["preview"]) > 90 else []
    say += [f"the picture must lie on the web (https://): {x}" for x in [*pics, o.get("logo", "https://")] if not x.startswith("https://")]
    say += ["no --unsubscribe: required for advertising mail (and by Gmail and Yahoo)"] if not un else []
    say += ["no --from with name and postal address: required in many countries"] if not who else []
    say += [f"{len(page.encode()) // 1024} KB: Gmail cuts at 102 KB"] if len(page.encode()) > 100_000 else []
    say += [f"{n} buttons: one main thing per mail"] if (n := len(re.findall(r"(?m)^\[\[", body))) > 2 else []
    say += ["capitals and exclamation marks read like spam"] if re.search(r"!!|[A-ZÇĞİÖŞÜ]{4,}\s+[A-ZÇĞİÖŞÜ]{4,}", s) else []
    print(f"written: {f} ({len(page.encode()) // 1024} KB) and {f.with_suffix('.txt').name}" + ("\n- " + "\n- ".join(say) if say else "\nnothing to put right"))


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
