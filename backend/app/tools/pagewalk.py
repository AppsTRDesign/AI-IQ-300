"""Every page of the site a task made, opened once before the task ends.

The model opened kitap.php?id=1, saw a good page and was done; the menu's own link kitap.php (no id) showed "Cannot modify
header information ... on line 34" to the user (120B, 2026-12-24). Checks that wait for the model to open the page miss
what it does not open. So the app follows the site's own links in a real browser, on a copy of the project with a server
of its own (a "delete" link then deletes in the copy), and gives back what the server, the pages and their scripts
reported, with file, line and the line's code. After the pages every form is sent once, too: a contact form whose page looked
right answered with a PHP error only when it was sent (2026-12-24)."""
from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unicodedata
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urljoin, urlsplit

from . import code_place

log = logging.getLogger("aiiq.pagewalk")
WEB = {".php", ".html", ".htm", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".css", ".vue", ".svelte", ".twig", ".py", ".sql"}
REPORTS = ("htmlcov", "coverage", "playwright-report", "test-results")
SKIP = ("node_modules", ".git", ".aiiq", ".session", "__pycache__", ".venv", "venv")
PAGES, SECONDS, MAX_BYTES = 40, 45, 200_000_000
_OUTSIDE = re.compile(r"mysql:|mysqli|pgsql:|pg_connect|sqlsrv:|mongodb", re.I)  # data that is not in the copy
# a form that would reach somebody outside, copy or not
_SENDS = re.compile(r"(?<![\w>:$])mail\s*\(|PHPMailer|Symfony\\\\Mailer|curl_(?:exec|init)|fsockopen|stream_socket_client|file_get_contents\(\s*['\"]https?:|SoapClient|GuzzleHttp", re.I)
FORMS, FORM_SECONDS = 16, 25
FORMS_JS = """() => [...document.forms].map((f, i) => ({ i, action: f.action, method: (f.method || 'get').toLowerCase(),
  names: [...f.elements].filter((x) => x.name).map((x) => x.name + (x.type === 'hidden' && !/\\d/.test(x.value) ? '=' + x.value.slice(0, 30) : '')),
  pw: [...f.elements].filter((x) => x.type === 'password').length, asks: [...f.elements].filter((x) => x.checkVisibility() && !['submit', 'button', 'checkbox', 'fieldset'].includes(x.type)).length, bare: ![...f.elements].some((x) => x.name && !['hidden', 'submit', 'button'].includes(x.type)), file: [...f.elements].some((x) => x.type === 'file' && x.required) }))"""
HEAD_JS = "() => [document.title, ...[...document.querySelectorAll('h1, h2')].filter((x) => x.checkVisibility()).slice(0, 2).map((x) => x.innerText.trim())].join(' | ').slice(0, 200)"
DOORS: dict[str, dict[tuple[str, str], dict]] = {}  # site's folder -> {(path of its sign-in page, who): the words that opened it}; in memory only, never written down


def _spot(url: str) -> str:
    """The address without its host: `index.php?p=login` is another page than `index.php?p=home`."""
    u = urlsplit(url)
    return u.path + (f"?{u.query}" if u.query else "")


def _kind(url: str) -> str:
    """Which page of the site this is: its path, and on a site with one entry file the word that chooses the page
    (?p=services); an id or a date is the same page with other data."""
    u = urlsplit(url)
    word = next((f"?{k}={v}" for k, v in parse_qsl(u.query) if re.fullmatch(r"[^\W\d][\w/-]{1,40}", v)), "")
    return u.path + word


def door(root, url: str, values: dict) -> None:
    """A model has signed in to the site it makes: the look at the pages goes in the same way, on its copy."""
    if urlsplit(url).hostname in ("127.0.0.1", "localhost", "::1") and values:
        known = DOORS.setdefault(str(Path(root).resolve()), {})
        key = (_spot(url), str(next(iter(values.values())))[:40])
        known.pop(key, None)
        known[key] = {str(k): str(v) for k, v in values.items()}
        while len(known) > 6:
            known.pop(next(iter(known)))


def lacks_sign_ins(ctx, text: str) -> list[str]:
    """The sign-in pages of the site this task made, and the accounts the app has got in with, that the answer does not name: the user was
    handed a finished site and never told that it had an administration (2026-12-25). Only what the app has opened itself."""
    look = getattr(ctx, "page_look", None) or {}
    doors, keys = look.get("doors") or [], look.get("accounts") or {}
    if not doors or not _new_site(ctx):
        return []
    bare = re.sub(r"https?://[\w.\[\]:-]+", " ", text)
    named = lambda p: re.search(r"(?<![\w-])(?<!\w/)" + re.escape(p.strip("/")) + r"(?![\w-]|\.\w)", bare)  # noqa: E731
    home = (re.search(r"https?://(?:localhost|127\.0\.0\.1)(?::\d+)?", text) or [""])[0]
    rows, said = [], set()
    for (path, who), word in keys.items():
        if who not in text or not named(path):
            said.add(path)
            rows.append(f"{home}{path}: `{who}` / `{word}`")
    return rows + [f"{home}{p}" for p in doors if p.strip("/") and p not in said and not named(p)]


def sign_in_lines(ctx, text: str, lang: str) -> str:
    """What `lacks_sign_ins` found, as the end of the answer."""
    from ..agents.checks import ui_text
    rows = lacks_sign_ins(ctx, text)
    return "\n\n**" + ui_text(lang, "ai_sign_ins") + "**\n" + "\n".join(f"- {r}" for r in rows) if rows else ""


# the form with one password in it: its words, and the same words put in again
# (the password last; without a name the place counts: "#0" is the field before the password, "#1" the password)
DOOR_JS = """(typed) => { const f = [...document.forms].find((f) => [...f.elements].filter((x) => x.type === 'password' && (x.value || typed) && x.checkVisibility()).length === 1);
  if (!f) return null; const all = [...f.elements].filter((x) => x.type === 'password' || x.value && x.checkVisibility() && !['hidden', 'submit', 'button', 'checkbox', 'radio', 'file'].includes(x.type) && x.tagName !== 'BUTTON');
  return Object.fromEntries(all.sort((a, b) => (a.type === 'password') - (b.type === 'password')).map((x) => [x.name || x.id || (x.type === 'password' ? '#1' : '#0'), x.value || typed])); }"""
ENTER_JS = """(values) => { const one = (f) => [...f.elements].filter((x) => x.type === 'password').length === 1;
  const at = (f, n) => { if (!/^#[01]$/.test(n)) return f.elements[n]; const e = [...f.elements].filter((x) => x.checkVisibility() && /^(text|email|tel|number|password)$/.test(x.type)), p = e.findIndex((x) => x.type === 'password'); return e[n === '#1' ? p : p - 1]; };
  const f = [...document.forms].find((f) => one(f) && Object.keys(values).every((n) => at(f, n))); if (!f) return false;
  for (const [n, v] of Object.entries(values)) { const x = at(f, n); x.value = v; x.dispatchEvent(new Event('input', { bubbles: true })); x.dispatchEvent(new Event('change', { bubbles: true })); }
  const b = [...f.elements].find((x) => !x.disabled && x.type === 'submit'); if (b) b.click(); else f.requestSubmit(); return true; }"""
SEND_JS = """(i) => {
  const f = document.forms[i]; if (!f) return false;
  const day = new Date(Date.now() + 864e5).toISOString().slice(0, 10), by = { email: 'deneme@ornek.com', tel: '05551112233', url: 'https://ornek.com', password: 'Deneme123!', date: day, time: '10:30', 'datetime-local': day + 'T10:30', month: day.slice(0, 7), color: '#336699' };
  for (const x of f.elements) {
    if (!x.name || x.disabled || x.readOnly || ['hidden', 'submit', 'button', 'file', 'reset', 'image'].includes(x.type)) continue;
    if (x.type === 'radio') { if (![...f.elements].some((o) => o.name === x.name && o.checked)) x.checked = true; continue; }
    if (x.type === 'checkbox') { if (x.required) x.checked = true; continue; }
    if (x.tagName === 'SELECT') { if (!x.value) { const o = [...x.options].find((o) => o.value && !o.disabled); if (o) x.value = o.value; } }
    else if (!x.value) x.value = ['number', 'range'].includes(x.type) ? (x.min || '1') : by[x.type] || 'Deneme metni bir iki'.slice(0, x.maxLength > 0 ? x.maxLength : 99);
    x.dispatchEvent(new Event('input', { bubbles: true })); x.dispatchEvent(new Event('change', { bubbles: true }));
  }
  const b = [...f.elements].find((x) => !x.disabled && x.type === 'submit'); if (b) b.click(); else f.requestSubmit(); return true; }"""
# What an eye sees at once and no error log says: words cut off by the edge of their own box, words on top of words, words in the
# colour of their ground, a page wider than the phone (a recipe page came out with every line cut at the left, "Malzemeler" read
# "/alzemeler", and the tester, who had read the page as text, called it right: finding 676, 2026-12-25). Only what is certain:
# scrolling boxes, sliders, "..." and folded parts are meant that way.
LOOK_JS = """() => {
  const out = [], W = innerWidth, name = (e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : e.classList.length ? '.' + [...e.classList].slice(0, 2).join('.') : '');
  const texts = [], up = (e) => { const a = []; for (; e && e !== document.documentElement; e = e.parentElement) a.push(e); return a; };
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode() && texts.length < 1200) {
    const t = walk.currentNode, e = t.parentElement; if (!/[\\p{L}\\p{N}]/u.test(t.data) || !e || /^(SCRIPT|STYLE|NOSCRIPT|OPTION|TEXTAREA)$/.test(e.tagName) || !e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    const r = document.createRange(); r.selectNodeContents(t); const b = r.getBoundingClientRect(); if (b.width < 3 || b.height < 5) continue;
    texts.push({ e, b, s: t.data.trim().replace(/\\s+/g, ' ').slice(0, 40), a: up(e) });
  }
  const cut = new Map(), dim = new Map(), lost = new Map();
  const rgb = (c) => { const m = c.match(/[\\d.]+/g); return m && /^rgb/.test(c) ? m.map(Number) : null; };
  const lum = (c) => { const f = c.slice(0, 3).map((v) => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4); return .2126 * f[0] + .7152 * f[1] + .0722 * f[2]; };
  for (const x of texts) {
    let fixed = false;
    for (const p of x.a) {
      const s = getComputedStyle(p), b = p.getBoundingClientRect();
      if (s.position === 'fixed' || s.position === 'sticky') fixed = true;
      if (s.textOverflow === 'ellipsis' || s.webkitLineClamp !== 'none' || /auto|scroll/.test(s.overflowX + s.overflowY) || s.clipPath !== 'none') break;
      if (/hidden|clip/.test(s.overflowX) && b.width > 40 && b.height > 14) {
        const l = b.left - x.b.left, r = x.b.right - b.right, seen = Math.min(x.b.right, b.right) - Math.max(x.b.left, b.left);
        if ((l > 5 || r > 5) && seen > 12 && x.b.bottom > b.top && x.b.top < b.bottom) { cut.set(p, [...(cut.get(p) || []), x.s + (l > 5 ? ' (left edge)' : ' (right edge)')]); break; }
      }
      if (/hidden|clip/.test(s.overflowY) && b.height > 40 && b.width > 40) {
        const low = x.b.bottom - b.bottom, seen = b.bottom - x.b.top;
        if (seen <= 0 && b.height > 60 && !/height|all/.test(s.transitionDuration === '0s' ? '' : s.transitionProperty)) { lost.set(p, [...(lost.get(p) || []), x.s]); break; }
        if (low > 8 && seen > 6 && low < x.b.height) { cut.set(p, [...(cut.get(p) || []), x.s + ' (bottom edge)']); break; }
      }
    }
    x.fixed = fixed;
    const c = rgb(getComputedStyle(x.e).color); let g = null;
    for (const p of x.a) { const s = getComputedStyle(p); if (s.backgroundImage !== 'none' || s.backdropFilter !== 'none' || +s.opacity < 1 || s.mixBlendMode !== 'normal' || s.position === 'absolute' || s.position === 'fixed') { g = 0; break; } const b = rgb(s.backgroundColor); if (b && (b[3] ?? 1) > .98) { g = b; break; } if (b && (b[3] ?? 1) > 0) { g = 0; break; } }
    if (g === null) g = [255, 255, 255];
    if (c && g && (c[3] ?? 1) > .98 && getComputedStyle(x.e).webkitTextFillColor === getComputedStyle(x.e).color && !x.e.closest('[disabled],[aria-disabled=true]')) {
      const a = lum(c), b = lum(g), k = (Math.max(a, b) + .05) / (Math.min(a, b) + .05);
      if (k < 1.9) dim.set(x.e, `"${x.s}" (${name(x.e)}, ${getComputedStyle(x.e).color} on rgb(${g.slice(0, 3).join(', ')}))`);
    }
  }
  for (const [p, w] of [...cut].slice(0, 3)) out.push(`text is cut off by the edge of ${name(p)}: ${w.slice(0, 3).map((x) => '"' + x + '"').join(', ')}${w.length > 3 ? ` and ${w.length - 3} more` : ''}`);
  for (const [p, w] of [...lost].slice(0, 2)) if (w.length > 2) out.push(`${w.length} texts cannot be seen at all, they lie below the edge of ${name(p)} (overflow: hidden, ${Math.round(p.getBoundingClientRect().height)} px high): ${w.slice(0, 4).map((x) => '"' + x + '"').join(', ')}`);
  const on = [];
  for (let i = 0; i < texts.length && on.length < 3; i++) for (let j = i + 1; j < texts.length && j < i + 200; j++) {
    const a = texts[i], b = texts[j]; if (a.fixed || b.fixed || a.e.contains(b.e) || b.e.contains(a.e)) continue;
    const w = Math.min(a.b.right, b.b.right) - Math.max(a.b.left, b.b.left), h = Math.min(a.b.bottom, b.b.bottom) - Math.max(a.b.top, b.b.top);
    if (w < 8 || h < 6 || w * h < .35 * Math.min(a.b.width * a.b.height, b.b.width * b.b.height)) continue;
    const X = Math.max(a.b.left, b.b.left) + w / 2, Y = Math.max(a.b.top, b.b.top) + h / 2; if (X < 0 || X > W) continue;
    scrollTo(0, 0); if (Y > innerHeight) scrollTo(0, Y - innerHeight / 2); const top = document.elementsFromPoint(X, Y - scrollY); const ia = top.indexOf(a.e), ib = top.indexOf(b.e); if (ia < 0 || ib < 0) continue;
    const upper = top.slice(0, Math.max(ia, ib)); if (upper.some((e) => { const c = rgb(getComputedStyle(e).backgroundColor); return c && (c[3] ?? 1) > .9 && !(ia > ib ? a : b).a.includes(e); })) continue;
    on.push(`"${a.s}" and "${b.s}" lie on top of each other`); break;
  }
  scrollTo(0, 0); out.push(...on);
  if (dim.size) out.push('hardly readable, the text has nearly the colour of its ground: ' + [...dim.values()].slice(0, 3).join(', '));
  const wide = document.documentElement.scrollWidth;
  if (wide > W + 4 && !/hidden|clip/.test(getComputedStyle(document.body).overflowX + getComputedStyle(document.documentElement).overflowX)) {
    const e = [...document.body.querySelectorAll('*')].filter((e) => { const b = e.getBoundingClientRect(); return b.width > 0 && b.right > W + 4 && !up(e.parentElement).some((p) => /auto|scroll|hidden|clip/.test(getComputedStyle(p).overflowX)); }).sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right)[0];
    if (e) out.push(`${wide} px wide on a screen of ${W} px, it slides sideways: ${name(e)} reaches past the edge`);
  }
  // A table that slides in its own box is fine; one CELL wider than that box is not: "Süre", "Fiyat" stood there without their
  // values, which lay outside on the right (2026-12-26).
  if (W < 600) for (const box of [...document.body.querySelectorAll('*')].filter((e) => /auto|scroll/.test(getComputedStyle(e).overflowX) && e.clientWidth > 100 && e.scrollWidth > e.clientWidth + 24 && e.checkVisibility())) {
    const c = [...box.querySelectorAll('td, li, dd')].find((e) => !(e.colSpan > 1) && e.getBoundingClientRect().width > box.clientWidth + 8 && e.innerText.trim());
    if (c) { out.push(`${name(box)}: one cell alone is ${Math.round(c.getBoundingClientRect().width)} px wide in a box of ${box.clientWidth} px, so values lie out of sight on the right: "${c.innerText.trim().replace(/\\s+/g, ' ').slice(0, 50)}" -> on a phone let its text wrap (white-space: normal; min-width: 0)`); break; }
  }
  return out; }"""
# What makes a page look unfinished and can be measured, for pages this task has made (also when no model can see just now)
STYLE_JS = """() => {
  const out = [], name = (e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : e.classList.length ? '.' + e.classList[0] : ''), all = (q) => [...document.querySelectorAll(q)].filter((e) => e.checkVisibility() && e.getBoundingClientRect().width > 4);
  const bare = all('input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color]):not([type=file]):not([type=hidden]), select, textarea, button, input[type=submit]').filter((e) => /inset|outset/.test(getComputedStyle(e).borderTopStyle));
  if (bare.length) out.push(`${bare.length} form field(s) or button(s) have the browser's own bare look (${[...new Set(bare.map(name))].slice(0, 4).join(', ')}) -> style input, select, textarea and button where the page has its styles now: font: inherit, padding 10px 14px, border 1px solid, border-radius, a focus colour`);
  // a button or field with a ground or border of its own whose words touch its edges: a whole site was handed in like that as "looks good" (2026-12-26)
  const tight = all('button, a[href], input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color]):not([type=file]):not([type=hidden]), select, textarea').filter((e) => { const s = getComputedStyle(e), field = /INPUT|SELECT|TEXTAREA/.test(e.tagName);
    if (!field && (e.textContent.trim().length < 3 || e.querySelector('img, svg, div, p') || s.display === 'inline' && s.backgroundColor === 'rgba(0, 0, 0, 0)')) return false;
    const box = s.backgroundColor !== 'rgba(0, 0, 0, 0)' && s.backgroundColor !== getComputedStyle(e.parentElement).backgroundColor || parseFloat(s.borderLeftWidth) > 0 && parseFloat(s.borderRightWidth) > 0;
    if (!box || parseFloat(s.paddingLeft) >= 4) return false; if (field) return true;
    const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect().left - e.getBoundingClientRect().left < 4; });
  if (tight.length) out.push(`${tight.length} button(s) or field(s) have no inner space, the words touch the edge (${[...new Set(tight.map(name))].slice(0, 5).join(', ')}) -> padding 10px 16px on the class or element, in a rule that wins here`);
  const hollow = all('a[href], button').filter((e) => !e.textContent.trim() && !e.childElementCount && !e.getAttribute('aria-label') && !e.title && getComputedStyle(e).backgroundImage === 'none' && ['::before', '::after'].every((x) => /^(none|normal|"")$/.test(getComputedStyle(e, x).content)) && e.getBoundingClientRect().height > 8 && /[1-9]/.test(getComputedStyle(e).borderWidth + getComputedStyle(e).padding))
    // a colour to choose or a drawn sign is no leftover: a background of its own that no button with words has, or a mask
    .filter((e) => { const s = getComputedStyle(e), m = s.maskImage || s.webkitMaskImage; if (m && m !== 'none') return false;
      return s.backgroundColor === getComputedStyle(e.parentElement).backgroundColor || /rgba\\(0, 0, 0, 0\\)|transparent/.test(s.backgroundColor) || all('a[href], button').some((o) => o !== e && o.textContent.trim() && getComputedStyle(o).backgroundColor === s.backgroundColor); });
  if (hollow.length) out.push(`${hollow.length} empty button(s) stand on the page, nothing in them (${[...new Set(hollow.map(name))].slice(0, 3).join(', ')}) -> a tag that is closed too late or not at all, or a leftover: take it out`);
  // the first thing of the page glued to the bar above it: headings and cards of five pages began at 0 px (2026-12-25)
  const over = all('body > header, body > nav, body > * > header, body > * > nav, [role=banner]').find((e) => { const b = e.getBoundingClientRect(); return b.top + scrollY < 5 && b.width > innerWidth * .9 && b.height > 30 && b.height < 260; });
  if (over && scrollY === 0) { const foot = over.getBoundingClientRect().bottom; let first = null, side = null;
    for (const e of document.body.querySelectorAll('*')) { if (over.contains(e) || e.contains(over) || !e.checkVisibility()) continue; const s = getComputedStyle(e), b = e.getBoundingClientRect(); if (b.height < 8 || b.width < 20 || b.bottom <= foot || s.position === 'absolute' || s.position === 'fixed') continue;
      if (side && side.contains(e)) continue; if (b.height > innerHeight * .6 && b.width < innerWidth * .4 && (b.left < 5 || b.right > innerWidth - 5)) { side = e; continue; }  // a side menu belongs against the bar (1435)
      const drawn = [...e.childNodes].some((n) => n.nodeType === 3 && n.data.trim()) || /[1-9]/.test(s.borderTopWidth) && s.borderTopStyle !== 'none' || s.boxShadow !== 'none' || s.backgroundImage !== 'none' || !/^(transparent|rgba\\(0, 0, 0, 0\\))$/.test(s.backgroundColor) && s.backgroundColor !== getComputedStyle(document.body).backgroundColor;
      if (drawn) { if (b.width < innerWidth * .97) first = [e, b]; break; } }
    if (first && first[1].top - foot < 6) out.push(`${innerWidth < 500 ? 'on a phone ' : ''}the page begins glued to the top bar (${name(first[0])} stands ${Math.max(0, Math.round(first[1].top - foot))} px below ${name(over)}) -> padding-top: 24px to 40px for the page's main part`); }
  const line = all('a[href]').filter((a) => /underline/.test(getComputedStyle(a).textDecorationLine) && a.querySelector('h1,h2,h3,h4,h5,p,div,img'));
  if (line.length) out.push(`${line.length} card(s) are one link and every text in them is underlined (${name(line[0])}) -> text-decoration: none; color: inherit, a hover effect instead`);
  // width: 100% with the height attribute still in force: the hero photo stood 700 px high and cut to a strip on a phone (2026-12-25)
  const tall = [...document.images].find((i) => { const b = i.getBoundingClientRect(); return i.complete && i.naturalWidth && b.width > innerWidth * .5 && b.height > innerHeight * .8 && b.height / b.width > 1.25 * i.naturalHeight / i.naturalWidth; })
    || (innerWidth > 500 && [...document.images].find((i) => { const b = i.getBoundingClientRect(); return i.complete && i.naturalWidth && b.width > innerWidth * .5 && b.height > innerHeight; }));
  if (tall) { const b = tall.getBoundingClientRect(); out.push(`${innerWidth < 500 ? 'on a phone the' : 'the'} picture ${name(tall)} (${(tall.getAttribute('src') || '').slice(0, 60)}) is ${Math.round(b.height)} px high and ${Math.round(b.width)} px wide on a screen ${innerHeight} px high, it fills everything -> height: auto with aspect-ratio: 16/9 (or a max-height) and object-fit: cover`); }
  if (innerWidth < 500) {
    // the card of the sign-in page stood 33 px from the left edge and 3 from the right: neither cut off nor overlapping, so nothing measured it (2026-12-26)
    const lop = all('body div, body form, body section, body article, body table').find((e) => { const b = e.getBoundingClientRect(), s = getComputedStyle(e), l = b.left, r = innerWidth - b.right;
      if (b.width < innerWidth * .6 || b.height < 60 || Math.abs(l - r) < 12 || Math.min(l, r) > 8 || Math.min(l, r) < -40 || /absolute|fixed|sticky/.test(s.position) || s.float !== 'none' || s.transform !== 'none') return false;
      if (!(parseFloat(s.borderLeftWidth) && parseFloat(s.borderRightWidth) || s.boxShadow !== 'none')) return false;
      for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) { const q = getComputedStyle(p); if (/auto|scroll|hidden|clip/.test(q.overflowX) || /absolute|fixed/.test(q.position) || q.transform !== 'none') return false; }
      return true; });
    if (lop) { const b = lop.getBoundingClientRect(); out.push(`on a phone ${name(lop)} is pushed to one side (${Math.round(b.left)} px free on the left, ${Math.round(innerWidth - b.right)} px on the right) -> the same space on both sides: box-sizing: border-box, max-width: 100% and margin-inline: auto for it, and no wider content in it`); }
    const top = all('header, nav').find((e) => e.getBoundingClientRect().top < 40 && e.getBoundingClientRect().height > 150 && e.getBoundingClientRect().height < 700);
    const row = [...(all('header, nav, [role=banner]').find((e) => e.getBoundingClientRect().top < 40) || document.createElement('i')).querySelectorAll('a, button, label, [role=button]')].filter((e) => e.checkVisibility() && e.textContent.trim() && !e.querySelector('a, button')).map((e) => [e, e.getBoundingClientRect()]).filter(([, b]) => b.width > 4 && b.top < 90);
    const off = row.find(([, b]) => { const a = row[0][1]; return b !== a && b.left > a.right && b.top < a.bottom && a.top < b.bottom && Math.abs((a.top + a.bottom) / 2 - (b.top + b.bottom) / 2) > 5; });
    if (off) out.push(`on a phone ${name(row[0][0])} and ${name(off[0])} in the top bar are not on one line (${Math.round(Math.abs((off[1].top + off[1].bottom) / 2 - (row[0][1].top + row[0][1].bottom) / 2))} px apart) -> align-items: center for the bar and no margin, padding or border of the wide view on its parts`);
    if (top) out.push(`on a phone the ${name(top)} takes ${Math.round(top.getBoundingClientRect().height)} px of the ${innerHeight} px screen before anything else is seen -> logo and a menu button in one row, or the links in one row that scrolls sideways`);
  } else {
    const gone = [...document.images].filter((i) => i.complete && i.naturalWidth && i.naturalWidth < i.getBoundingClientRect().width * .6 && !/svg/.test(i.currentSrc));
    if (gone.length) out.push(`${gone.length} picture(s) are blown up and blurred (${name(gone[0])}, ${gone[0].naturalWidth} px wide shown at ${Math.round(gone[0].getBoundingClientRect().width)} px) -> a larger picture or a smaller place`);
    // one wrote the shared head with .brand, another the style sheet with .logo: the menu stood there in the browser's own look (2026-12-25)
    const known = new Set(); let whole = true;
    const read = (rules) => { for (const r of rules) { if (r.selectorText) for (const m of r.selectorText.matchAll(/\\.((?:[\\w-]|[^\\x00-\\x7f]|\\\\.)+)/g)) known.add(m[1].replace(/\\\\/g, '')); if (r.cssRules) read(r.cssRules); if (r.styleSheet) { try { read(r.styleSheet.cssRules); } catch (e) { if (!/font/.test(r.href)) whole = false; } } } };
    for (const s of document.styleSheets) try { read(s.cssRules); } catch (e) { if (!/font|icon/.test(s.href)) whole = false; }
    if (whole && known.size > 4) {
      const lone = new Set(all('body [class]').filter((e) => !e.closest('svg') && !e.hasAttribute('style') && e.classList.length && e.textContent.trim() && [...e.classList].every((c) => !known.has(c))).map((e) => '.' + e.classList[0]));
      const styled = all('body [class]').filter((e) => !e.closest('svg') && [...e.classList].some((c) => known.has(c))).length;  // names a script or the reader uses need no rule: only a part whose rules are missing is a fault
      if (lone.size > 5 && lone.size > styled) out.push(`no style rule knows ${[...lone].slice(0, 8).join(', ')} -> write these rules, or use the class the style sheet has for it`);
    }
    // the lead's last repair gave the phone a menu button and left it standing beside the links on a computer (2026-12-25)
    const burger = innerWidth > 1000 && all('header *, nav *').find((e) => !e.children.length && /^[\u2630\u2261]$/.test(e.textContent.trim()));
    if (burger) { const bar = burger.closest('header, nav'), n = [...bar.querySelectorAll('a[href]')].filter((a) => a.checkVisibility() && a.getBoundingClientRect().width > 4 && !a.contains(burger)).length;
      if (n > 3) out.push(`on a computer the menu button ${name(burger)} stands beside the ${n} links it is there to open -> display: none for it, shown only in the phone's @media rule, where the links are hidden until it is pressed`); }
    const fields = [...document.forms].filter((f) => f.checkVisibility() && f.querySelector('input[type=password]')).map((f) => f.querySelector('input[type=password]')).filter((e) => e.getBoundingClientRect().width > 700);
    if (fields.length) out.push(`the sign-in form (${name(fields[0].form.parentElement)}) is as wide as the page, its fields are ${Math.round(fields[0].getBoundingClientRect().width)} px wide -> max-width: 420px to 480px and margin: 0 auto for its box`);
    const inner = all('main header, main nav, article header, section header, main footer').find((e) => /sticky|fixed/.test(getComputedStyle(e).position) && !e.style.position);
    if (inner) out.push(`the rule for the page's own ${inner.tagName.toLowerCase()} also hits ${name(inner)} inside the page (it sticks to the top and has the bar's background) -> write that rule for body > ${inner.tagName.toLowerCase()} only`);
    const f = getComputedStyle(document.body).fontFamily; if (/^"?(times|serif)/i.test(f)) out.push('the text stands in the browser\\'s own Times -> a font-family for the whole page');
  }
  return out; }"""
# What lies on or against something else, too small to be seen on a picture of the whole page: the sign on the first letter of the search
# field and two buttons without a gap were handed in as "looks good" (2026-12-26)
CLOSE_JS = """() => {
  const out = [], small = innerWidth < 500, on = small ? 'on a phone ' : '', n = (v) => Math.round(v), name = (e) => e.tagName.toLowerCase() + (e.id ? '#' + e.id : e.classList.length ? '.' + e.classList[0] : '');
  const all = (q) => [...document.body.querySelectorAll(q)].filter((e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && e.getBoundingClientRect().width > 4), say = (e) => (e.innerText || e.value || '').trim().replace(/\\s+/g, ' ').slice(0, 30);
  const clear = (c) => /^(transparent|rgba\\(0, 0, 0, 0\\))$/.test(c), pen = document.createElement('canvas').getContext('2d');
  const fields = all('input:not([type=checkbox]):not([type=radio]):not([type=range]):not([type=color]):not([type=file]):not([type=submit]):not([type=button]), select, textarea');
  for (const f of fields) {
    const s = getComputedStyle(f), b = f.getBoundingClientRect(), words = (f.tagName === 'SELECT' ? f.selectedOptions[0] && f.selectedOptions[0].text : f.value || f.placeholder) || ''; if (!words || /center|right|end/.test(s.textAlign) || s.direction === 'rtl') continue;
    pen.font = `${s.fontWeight} ${s.fontSize} ${s.fontFamily}`; const pad = parseFloat(s.paddingLeft), from = b.left + parseFloat(s.borderLeftWidth) + pad, to = from + Math.min(pen.measureText(words).width, f.clientWidth - pad); let end = 0;
    const near = f.parentElement === document.body ? f.parentElement.children : (f.parentElement.children.length > 1 ? f.parentElement : f.parentElement.parentElement || f.parentElement).querySelectorAll('svg, img, i, span');
    for (const e of near) { if (e.contains(f) || e === f || !e.checkVisibility()) continue; const r = e.getBoundingClientRect(); if (r.width < 6 || r.width > 48 || r.height > 48 || Math.abs((r.top + r.bottom) / 2 - (b.top + b.bottom) / 2) > b.height / 2) continue; if (Math.min(r.right, to) - Math.max(r.left, from) > 3) end = Math.max(end, r.right - b.left); }
    if (/url\\(/.test(s.backgroundImage) && /no-repeat/.test(s.backgroundRepeat) && /^-?[\\d.]+px$/.test(s.backgroundPositionX)) { const x = parseFloat(s.backgroundPositionX), w = parseFloat(s.backgroundSize) || 16; if (x + w > pad + 3 && x < pad + to - from) end = Math.max(end, x + w); }
    if (end) { out.push(`${on}a sign lies on the words of the field ${name(f)} "${words.slice(0, 30)}" (the sign reaches to ${n(end)} px, the words begin at ${n(from - b.left)} px) -> padding-left: ${n(end + 8)}px for the field, in a rule that wins here`); break; }
  }
  const boxed = (e) => { const s = getComputedStyle(e); return !clear(s.backgroundColor) && s.backgroundColor !== getComputedStyle(e.parentElement).backgroundColor || parseFloat(s.borderTopWidth) > 0 && parseFloat(s.borderBottomWidth) > 0 || s.boxShadow !== 'none'; };
  const still = (e) => !e.closest('nav, header, [role=menu], [role=tablist], [role=listbox], dialog') && !/absolute|fixed|sticky/.test(getComputedStyle(e).position);
  const buttons = all('a[href], button, input[type=submit]').filter((e) => { const h = e.getBoundingClientRect().height; return h > 22 && h < 80 && say(e) && still(e) && boxed(e) && !e.closest('ul, ol, aside') }), at = new Map(buttons.map((e) => [e, e.getBoundingClientRect()]));
  const pair = buttons.slice(0, 200).flatMap((a, i) => buttons.slice(i + 1, i + 4).map((c) => [a, c])).find(([a, c]) => { const p = at.get(a), q = at.get(c), gap = q.top - p.bottom; return gap > -3 && gap < 4 && Math.min(p.right, q.right) - Math.max(p.left, q.left) > 8 && Math.abs(p.width - q.width) > 4; });
  if (pair) { let box = pair[0].parentElement; while (box && !box.contains(pair[1])) box = box.parentElement; out.push(`${on}the buttons "${say(pair[0])}" and "${say(pair[1])}" stand one on the other without a gap (${n(at.get(pair[1]).top - at.get(pair[0]).bottom)} px) in ${name(box)} -> one row for them: display: flex; gap: 8px; align-items: center, both the same height`); }
  const blocks = [...all('img, svg, table, div, article, section, li, form, a, button').filter((e) => { const r = e.getBoundingClientRect(); return r.height > 28 && r.width > 60 && r.width < innerWidth * 1.01 && still(e) && (/^(IMG|svg)$/.test(e.tagName) ? r.height > 60 : boxed(e)); }), ...fields].slice(0, 400).map((e) => [e, e.getBoundingClientRect()]);
  const glued = [...all('h1, h2, h3').filter((e) => parseFloat(getComputedStyle(e).fontSize) >= 18 && still(e) && say(e)), ...buttons].map((e) => {
    let r = e.getBoundingClientRect(); if (/^H/.test(e.tagName)) { const x = document.createRange(); x.selectNodeContents(e); r = x.getBoundingClientRect(); }
    let best = null; for (const [o, b] of blocks) if (o !== e && !o.contains(e) && !e.contains(o) && (o.compareDocumentPosition(e) & 4) && b.bottom <= r.top + 3 && Math.min(b.right, r.right) - Math.max(b.left, r.left) > 8 && (!best || b.bottom > best[1].bottom)) best = [o, b];
    if (!best || at.has(e) && at.has(best[0])) return null; const gap = r.top - best[1].bottom; return gap < (at.has(e) ? 7 : 13) && gap > -3 ? [e, best[0], gap] : null; }).filter(Boolean);
  if (glued.length) out.push(`${on}${glued.slice(0, 2).map(([e, o, g]) => `${name(e)} "${say(e)}" stands ${Math.max(0, n(g))} px under ${name(o)}${say(o) ? ` "${say(o)}"` : ''}`).join(', ')}: no space between them -> margin-top: ${/^H/.test(glued[0][0].tagName) ? '32px' : '16px'} or a gap for their box`);
  if (small) { const text = all('h1, h2, p').map((e) => e.getBoundingClientRect().left).filter((x) => x >= 10 && x < 40)[0];
    const row = text && all('div, ul, nav, form, section').find((e) => { if (e.scrollWidth < e.clientWidth + 8 || !/auto|scroll/.test(getComputedStyle(e).overflowX) || e.scrollLeft > 40) return false; const c = [...e.children].find((x) => x.checkVisibility()); return c && c.tagName !== 'TABLE' && c.getBoundingClientRect().left < 4 && c.getBoundingClientRect().width < innerWidth * .8 && boxed(c); });
    if (row) out.push(`on a phone the row ${name(row)} "${say(row).slice(0, 24)}" begins at the edge of the screen, everything else ${n(text)} px further in -> padding-inline and scroll-padding-inline: ${n(text)}px for the row`); }
  return out; }"""
# A search form (GET, one text field): the word is typed into it and the form is sent; "" when it is another kind of form
SEARCH_JS = """([i, word]) => { const f = document.forms[i], t = f ? [...f.elements].filter((e) => e.name && e.tagName === 'INPUT' && /^(text|search)$/.test(e.type)) : [];
  if (t.length !== 1 || [...f.elements].some((e) => /^(password|email|tel|file|date|datetime-local)$/.test(e.type) || e.tagName === 'TEXTAREA')) return '';
  t[0].value = word; for (const n of ['input', 'keyup', 'change']) t[0].dispatchEvent(new Event(n, {bubbles: true}));  // as typing does: a box that filters while one types (finding 1172)
  for (const s of f.querySelectorAll('select')) s.selectedIndex = 0; f.noValidate = true; const go = f.querySelector('button:not([type]), button[type=submit], input[type=submit]'); if (go) go.click(); else f.requestSubmit(); return t[0].name; }"""
PICTURES_JS = """() => [...document.querySelectorAll('img, video, canvas, picture, svg, body *')].filter((e) => { const b = e.getBoundingClientRect(); return b.width > 90 && b.height > 60
  && (/^(img|video|canvas|svg)$/i.test(e.tagName) || /url\\(/.test(getComputedStyle(e).backgroundImage)); }).length"""
SMALLEST_JS = """() => { let s = 0; const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const e = w.currentNode.parentElement; if (/[\\p{L}\\p{N}]{3}/u.test(w.currentNode.data) && e.checkVisibility() && !/^(SCRIPT|STYLE|NOSCRIPT|OPTION)$/.test(e.tagName)) { const f = parseFloat(getComputedStyle(e).fontSize); if (f && (!s || f < s)) s = f; } }
  return Math.round(s * 10) / 10; }"""
SLIDES_JS = """() => [...new Set([...document.body.querySelectorAll('*')].filter((e) => e.scrollWidth > e.clientWidth + 8 && e.clientWidth > 100 && /auto|scroll/.test(getComputedStyle(e).overflowX) && e.checkVisibility())
  .map((e) => (e.querySelector('table') ? 'table in ' : '') + e.tagName.toLowerCase() + (e.classList[0] ? '.' + e.classList[0] : '')))].slice(0, 3)"""
LINKS = "() => [...document.querySelectorAll('a[href]')].map(a => a.href)"


_TEMPLATE = re.compile(r"\{%-?\s*\w|<%[=\s-]|@(?:extends|section|yield)\(")


def _files(root: Path):
    for d, dirs, names in os.walk(root):
        # what a build or a test run leaves behind is not the project: Gradle's own report pages were opened as an Android app's "site" and
        # the model put their CSS right (2026-12-26)
        made = {"build", ".gradle"} if any(n.startswith("build.gradle") for n in names) else ()
        dirs[:] = [x for x in dirs if x not in SKIP and x not in made and x not in REPORTS]
        for n in names:
            yield Path(d) / n


_REMARK = re.compile(r"/\*.*?\*/|<!--.*?-->|(?m:(?<!:)//[^\n]*$|^\s*#[^\n]*$)", re.S)  # "require __DIR__ . '/../layout.php'" stood in a comment as an example
_ABOVE = re.compile(r"""["'(=]\s*/?\.\./|dirname\(\s*__DIR__\s*[,)]""")  # a page in the folder's top that takes something from above it


def _own_site(root: Path, files: list[Path], changed) -> list[Path]:
    """The files of the site that was worked on, when the project holds several, each whole in a folder of its own (the office keeps one
    project): the site with the shortest path was opened instead, and its pages were called fine for another one (finding 1433).
    A folder that takes files from above it ("api", "admin") is a part of the site around it, and so is one below another index page."""
    homes: dict[str, set[Path]] = {}
    for p in files:
        rel = p.relative_to(root).parts
        if p.name.lower() in ("index.php", "index.html"):
            if len(rel) == 1:
                return files  # the project itself is the site
            homes.setdefault(rel[0], set()).add(p)
    if len(homes) < 2:
        return files
    hits: dict[str, int] = {}
    for c in changed or ():
        try:
            rel = (Path(c).resolve().relative_to(root) if Path(c).is_absolute() else Path(str(c).replace("\\", "/"))).parts
        except (OSError, ValueError):
            continue
        if len(rel) > 1 and rel[0] in homes and Path(c).suffix.lower() in WEB:
            hits[rel[0]] = hits.get(rel[0], 0) + 1
    if not hits:
        return files
    top = root / max(hits, key=hits.get)
    mine = [p for p in files if top in p.parents]
    if any(p.parent == top and p.suffix.lower() in (".php", ".html") and p.stat().st_size < 400_000 and _ABOVE.search(_REMARK.sub("", p.read_text("utf-8", "replace"))) for p in mine):
        return files
    return mine


def _plan(root: Path, owner: str, changed=()) -> dict | None:
    """How to open this project: the copy's own server (PHP, plain pages), or the running server of any other kind."""
    from .servers import of_chat, state
    from .shell_tools import PYTHON
    files = list(_files(root))
    if len(files) > 5000 or sum(p.stat().st_size for p in files) > MAX_BYTES:
        return None
    whole, files = files, _own_site(root, files, changed)
    site = None if len(files) == len(whole) else root / files[0].relative_to(root).parts[0]
    mine = of_chat(owner)
    texts = [p for p in files if p.suffix.lower() in (".php", ".env", ".ini", ".json", ".inc") and p.stat().st_size < 400_000]
    here = {str(root).lower(), root.as_posix().lower(), str(root).replace("\\", "\\\\").lower()}
    own_data = not any(_OUTSIDE.search(t) or any(h in t.lower() for h in here)
                       for t in (p.read_text("utf-8", "replace") for p in texts))
    if shutil.which("php") and any(p.suffix.lower() == ".php" for p in files):
        base, extra = None, []
        for p in reversed(mine):
            if m := re.search(r"\bphp(?:\.exe)?\b.*?\s-S\s+\S+([^\n;|&<>]*)", "" if p.__dict__.get("coding_agent") else p.label or " ".join(p.argv), re.I):
                extra = [x.strip("'\"") for x in re.findall(r"\"[^\"]*\"|'[^']*'|\S+", m[1])]
                base = Path(p.cwd or root)
                served = base / extra[extra.index("-t") + 1] if "-t" in extra[:-1] else base
                if site and site.resolve() not in (served.resolve(), *served.resolve().parents):  # it serves another site of the project
                    base, extra = None, []
                    continue
                break
        if base is None:
            tops = sorted((p.parent for p in files if p.name.lower() == "index.php"), key=lambda d: len(d.parts))
            base = tops[0] if tops else next(p for p in files if p.suffix.lower() == ".php").parent
        try:
            rel = base.resolve().relative_to(root)
        except ValueError:
            return None
        return {"argv": ["php", "-S", "127.0.0.1:{port}", *extra], "cwd": rel, "own_data": own_data, "names": "php",
                "forms": own_data and not any(_SENDS.search(p.read_text("utf-8", "replace")) for p in files if p.suffix.lower() == ".php" and p.stat().st_size < 400_000)}
    # a file server on a folder of templates is not the site: its raw Jinja read as "no style sheet, no doctype" (finding 1411)
    if up := next((p for p in reversed(mine) if state(p) == "running" and not ("http.server" in f"{p.label} {' '.join(p.argv or [])}" and p.cwd and _templates(Path(p.cwd)))), None):
        return {"url": f"http://127.0.0.1:{up.port}/", "proc": up, "own_data": False}
    tops = sorted((p.parent for p in files if p.name.lower() == "index.html"), key=lambda d: len(d.parts))
    if tops and not any(p.name == "package.json" for p in files) and not _templates(tops[0]):
        return {"argv": [PYTHON, "-m", "http.server", "{port}", "--bind", "127.0.0.1"], "cwd": tops[0].relative_to(root), "own_data": True}
    return None


def _templates(folder: Path) -> bool:
    """Pages a program fills in (Jinja, Django, Twig, EJS, ERB, Blade): opened as plain files they showed their tags and broken letters,
    and the model was told to rewrite a FastAPI site that worked (2026-12-27)."""
    for p in list(folder.glob("*.htm*"))[:40]:
        if p.stat().st_size < 400_000 and _TEMPLATE.search(p.read_text("utf-8", "replace")):
            return True
    return False


def _rows(copy: Path) -> dict[tuple[str, str], tuple[int, int]]:
    """{(database, table): (rows, rows that repeat another one)} of the copy's SQLite files; ids and times do not count as a difference."""
    out = {}
    for p in _files(copy):
        try:
            if p.suffix.lower() not in (".db", ".sqlite", ".sqlite3") or p.stat().st_size > 20_000_000:
                continue
            con = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True, timeout=0.5)
            try:
                for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
                    q = '"' + t.replace('"', '""') + '"'
                    cols = ['"' + r[1].replace('"', '""') + '"' for r in con.execute(f"PRAGMA table_info({q})")
                            if not r[5] and not re.search(r"(?i)(^|_)id$|tarih|date|time|zaman|_at$|created|updated", r[1])]
                    n = con.execute(f"SELECT COUNT(*) FROM {q}").fetchone()[0]
                    if cols and n:
                        out[(p.relative_to(copy).as_posix(), t)] = (n, n - con.execute(f"SELECT COUNT(*) FROM (SELECT DISTINCT {','.join(cols)} FROM {q})").fetchone()[0])
            finally:
                con.close()
        except (OSError, sqlite3.Error):
            continue
    return out


def _words(copy: Path) -> set[str]:
    """Texts that stand in the copy's SQLite files, to see whether a page shows any of the data."""
    out: set[str] = set()
    for p in _files(copy):
        try:
            if p.suffix.lower() not in (".db", ".sqlite", ".sqlite3") or p.stat().st_size > 20_000_000:
                continue
            con = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True, timeout=0.5)
            try:
                for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
                    for r in con.execute('SELECT * FROM "' + t.replace('"', '""') + '" LIMIT 60'):
                        out |= {" ".join(v.split()) for v in r if isinstance(v, str) and 4 <= len(v) <= 80}
            finally:
                con.close()
        except (OSError, sqlite3.Error):
            continue
    return out


_HASHED = re.compile(r"(?i)^(?:\$2[aby]\$|\$argon2)")
_OURS = re.compile(r"in Unknown on line 0|Unknown: Failed opening required")  # PHP's own start (an extension, the way it was called): never the site's code
_VERIFY = """$d=json_decode(stream_get_contents(STDIN),true);$t=microtime(true);$o=$r=[];foreach($d['p'] as $p){foreach($d['h'] as $i=>$h){if(microtime(true)-$t>5||count($o)>=3)break 2;if(!isset($r[$d['r'][$i]])&&password_verify($p,$h)){$o[$i]=$p;$r[$d['r'][$i]]=1;}}}echo json_encode((object)$o);"""


def _accounts(copy: Path) -> list[tuple[list[str], str]]:
    """(its names, password) of the example accounts the site brings with it: the names from its database, the passwords from the
    code that filled it, each pair confirmed by PHP itself. Without them nobody opened the administration until a model had
    signed in by hand, one page per reply (2026-12-26)."""
    users: list[tuple[tuple, str, str]] = []  # what may be typed as its name, hash, its role
    for p in _files(copy):
        try:
            if p.suffix.lower() not in (".db", ".sqlite", ".sqlite3") or p.stat().st_size > 20_000_000:
                continue
            con = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True, timeout=0.5)
            try:
                for (t,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
                    for r in con.execute('SELECT * FROM "' + t.replace('"', '""') + '" LIMIT 40'):
                        texts = [v for v in r if isinstance(v, str)]
                        if secret := next((v for v in texts if _HASHED.match(v)), ""):
                            names = [v for v in texts if v != secret and 3 <= len(v) <= 80 and not re.search(r"\s|^\+?[\d():-]+$", v)]
                            if names:
                                plain = [v for v in names if "@" not in v]
                                users.append((tuple([*(v for v in names if "@" in v), *plain][:3]), secret, plain[-1] if plain else ""))
            finally:
                con.close()
        except (OSError, sqlite3.Error):
            continue
    if not users:
        return []
    texts = [p.read_text("utf-8", "replace") for p in _files(copy) if p.suffix.lower() in (".php", ".inc", ".env", ".js", ".ts", ".py", ".sql") and p.stat().st_size < 400_000]
    made = re.compile(r"(?:password_hash|hashSync|bcrypt\.hash|hashpw|generate_password_hash)\s*\(\s*(?:(['\"])([^'\"\n]{3,60})\1|\$?([A-Za-z_]\w*))")
    first = [m[2] for s in texts for m in made.finditer(s) if m[2]]
    # the word stands under a name of its own: define('ADMIN_PASS', '...'), $parola = '...', 'password' => '...'
    called = "|".join(sorted({re.escape(m[3]) for s in texts for m in made.finditer(s) if m[3]})) or "(?!)"
    named = re.compile(r"(?i)\b(?:%s|\w*(?:pass|pwd|parola|[sş]ifre)\w*)['\"]?\s*(?:=>|=|:|,)\s*(['\"])([^'\"\s$<>;]{4,40})\1" % called)
    first += [m[2] for s in texts for m in named.finditer(s)]
    more = [m[2] for s in texts if made.search(s) for m in re.finditer(r"(['\"])([^'\"\s$<>=;]{4,40})\1", s)]
    more = [w for w in more if re.search(r"\d", w) and not re.match(r"[\d.:/-]+$|#|\.?/", w) or re.fullmatch(r"\d{4,8}", w)]
    tries = list(dict.fromkeys(first + more))[:40]
    if not tries:
        return []
    kinds: dict[str, tuple] = {}
    for u in users:  # one of each kind: the administrator, a member
        kinds.setdefault(u[2], u)
    some = list(dict.fromkeys([*kinds.values(), *users]))[:8]
    try:
        out = subprocess.run(["php", "-r", _VERIFY], input=json.dumps({"h": [u[1] for u in some], "r": [u[2] or "-" for u in some], "p": tries}), capture_output=True, text=True, timeout=10,
                             encoding="utf-8", creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        found = json.loads(out)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return []
    return [(list(some[int(i)][0]), w) for i, w in found.items()][:3]


def _again(before: dict, after: dict, pages: int) -> list[str]:
    """Rows that only opening pages has put in once more."""
    more = {k: after[k][0] - n for k, (n, d) in before.items() if k in after and pages > 1
            and not re.search(r"(?i)log|visit|view|hit|stat|session|ziyaret|kay[ıi]t|sayac|sayaç|audit|history|token|attempt", k[-1])  # it is there to grow with every page
            and after[k][0] - n >= pages and after[k][1] - d >= 0.8 * (after[k][0] - n)}
    return [f"only opening {pages} more pages put the same rows into the database again ({', '.join(f'{t}: +{n}' for (_, t), n in more.items())}): "
            "the sample data is added with every request. The test that should stop this does not work"] if more else []


def _not_there(copy: Path | None, plan: dict):
    """PHP's own server answers a page nobody has written with index.php and 200. Pages still to come were photographed as "a copy
    of the home page", sent back as a fault, and written although the user had kept them for later (2026-12-25)."""
    argv = plan.get("argv") or []
    if copy is None or argv[:1] != ["php"] or any(a.lower().endswith(".php") for a in argv):  # a router of its own decides
        return lambda url: False
    top = copy / plan["cwd"]
    if "-t" in argv[:-1]:
        top = top / argv[argv.index("-t") + 1]
    try:
        if re.search(r"REQUEST_URI|PATH_INFO|SCRIPT_NAME", (top / "index.php").read_text("utf-8", "replace")):
            return lambda url: False  # index.php may be meant to answer every address
    except OSError:
        return lambda url: False

    def gone(url: str) -> bool:
        path = unquote(urlsplit(url).path).lstrip("/")
        return Path(path).suffix.lower() in (".php", ".html", ".htm") and not (top / path).is_file()
    return gone


def _open_copy(root: Path, plan: dict, box: Path):
    from .servers import php_log_dir
    copy = box / "site"
    shutil.copytree(root, copy, ignore=shutil.ignore_patterns(*SKIP))
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    argv = [a.replace("{port}", str(port)) for a in plan["argv"]]
    argv = [a.replace(str(root), str(copy)).replace(root.as_posix(), copy.as_posix()) for a in argv]
    env = {**os.environ, "PHP_INI_SCAN_DIR": os.environ.get("PHP_INI_SCAN_DIR", "") + os.pathsep + str(php_log_dir()),
           "TMP": str(box), "TEMP": str(box)}
    out = open(box / "server.log", "wb")
    proc = subprocess.Popen(argv, cwd=copy / plan["cwd"], env=env, stdout=out, stderr=out, stdin=subprocess.DEVNULL,
                            executable=shutil.which(argv[0]),
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    out.close()
    for _ in range(60):
        if proc.poll() is not None:
            break
        with socket.socket() as s:
            s.settimeout(0.3)
            if not s.connect_ex(("127.0.0.1", port)):
                return proc, copy, f"http://127.0.0.1:{port}/"
        time.sleep(0.1)
    proc.kill()
    return None, copy, ""


def _here(text: str, copy: Path | None) -> str:
    """The copy's paths as the project's."""
    for a in {str(copy), str(copy.resolve())} if copy else ():
        text = text.replace(a + os.sep, "").replace(a.replace("\\", "/") + "/", "")
    return text


async def opened(ctx, changed: list[str], look: dict) -> list[str]:
    """What this task made, opened as its user would: the site's pages, else the screens of the app on the running emulator."""
    wrong = await walk(ctx.root, ctx.owner, changed, look)
    if not look["shots"]:
        from . import appwalk
        wrong = wrong + await appwalk.for_ctx(ctx, look)
    return await asyncio.to_thread(code_place.tie, ctx.root, wrong)


def _touched(root: Path, since: float) -> list[tuple[str, float]]:
    """The pages written since the task began, whoever wrote them."""
    out = []
    for p in _files(root) if since else ():
        try:
            if p.suffix.lower() in WEB and (at := p.stat().st_mtime) >= since - 1:
                out.append((p.relative_to(root).as_posix(), at))
        except (OSError, ValueError):
            continue
    return sorted(out)[:400]


def told(ctx) -> str:
    """What the one test of the finished work was and what came out, for the lead: nothing of it has to be done again."""
    look = getattr(ctx, "page_look", None) or {}
    if getattr(ctx, "pages_team", None) is None or not look.get("opened") and not look.get("shots"):
        return ""
    wrong, left = list(getattr(ctx, "pages_wrong", None) or []), list(ctx.__dict__.get("design_left") or [])
    app = look.get("kind") == "app"
    head = (f"The app has tested the finished work after the last part: {look.get('opened') or len(look.get('shots') or [])} {'screens' if app else 'pages'} opened"
            + (f", {look['sent']} forms sent" if look.get("sent") else "") + (f", signed in as {', '.join(w for _, w in look['accounts'])}" if look.get("accounts") else "")
            + f", {len(look.get('shots') or [])} pictures in all sizes looked at. ")
    return head + ("Still wrong, put this right yourself in one go:\n" + "\n".join(f"- {r}" for r in [*wrong, *left][:16]) if wrong or left else
                   "Nothing is wrong with how they look; whether they work (buttons, menu, forms, flows) is your detailed test.")


def _state(ctx, made: list) -> tuple:
    return len(ctx.commands), hash(tuple(made))


async def team_look(ctx, changed: list[str]) -> dict:
    """The one test of what a team has made, when nobody writes any more. The lead's own check before the answer is this one as long as
    nothing has changed since: it opened every page once more by itself for 14 minutes (2026-12-26)."""
    look = {"shots": [], "style": {}}
    made = await asyncio.to_thread(_touched, Path(ctx.root), float(getattr(ctx, "started", 0) or 0))
    ctx.pages_wrong = await opened(ctx, changed, look)
    ctx.page_look, ctx.pages_team = look, _state(ctx, made)
    return look


async def due(ctx) -> bool:
    """Pages or an app this task changed that nobody has opened as they are now."""
    from .. import places
    from .appwalk import CODE, built
    # a morning summary that only read opened the page another task was writing in the same folder (2026-12-26)
    if places.for_ctx(ctx) or not (ctx.files_changed or ctx.commands or getattr(ctx, "team_worked", False)):
        return False
    made = await asyncio.to_thread(_touched, Path(ctx.root), float(getattr(ctx, "started", 0) or 0))
    names = {Path(n).suffix.lower() for n in [*ctx.files_changed, *(n for n, _ in made)]}
    if not names & (WEB | CODE) or getattr(ctx, "pages_seen", None) == (len(ctx.files_changed), len(ctx.commands), hash(tuple(made))) or made and getattr(ctx, "pages_team", None) == _state(ctx, made):
        return False
    # something that can be opened has to be there: a Python module's answer is shown as it is written
    if names & (WEB - {".py", ".sql"}) and await asyncio.to_thread(_plan, Path(ctx.root).resolve(), ctx.owner, [*ctx.files_changed, *(n for n, _ in made)]):
        return True
    return bool(names & CODE and await asyncio.to_thread(built, ctx.root, ctx.started))


async def for_task(ctx) -> list[str]:
    """The pages, or the app's screens, after this task's changes. Nothing changed since the last look: that look's answer."""
    from .. import places
    if places.for_ctx(ctx):
        return []
    made = await asyncio.to_thread(_touched, Path(ctx.root), float(getattr(ctx, "started", 0) or 0))
    now = (len(ctx.files_changed), len(ctx.commands), hash(tuple(made)))
    if made and getattr(ctx, "pages_team", None) == _state(ctx, made):
        ctx.pages_seen = now
    if getattr(ctx, "pages_seen", None) != now:
        ctx.page_look = {"shots": [], "style": {}}
        # a site a coding agent of the team wrote is in no record of the lead's: its second look never came (2026-12-25)
        ctx.pages_wrong = await opened(ctx, [*ctx.files_changed, *(n for n, _ in made), *(["index.html"] if getattr(ctx, "whole_look", False) else [])], ctx.page_look)
        ctx.pages_seen = now
    return ctx.pages_wrong


def _unlinked_doors(home: Path) -> list[str]:
    """Pages with a password field that stand on their own (no part another file takes in)."""
    texts = {}
    for f in _files(home):
        if f.suffix.lower() in (".php", ".html", ".htm") and len(texts) < 300 and not any(x.startswith("_") for x in f.relative_to(home).parts):  # _old, _test: left over
            with contextlib.suppress(OSError):
                texts[f] = f.read_text(encoding="utf-8", errors="replace")
    taken = " ".join(m for t in texts.values() for m in re.findall(r"(?:include|require)(?:_once)?\b([^;]{1,200});", t))
    # a piece that index.php takes in by a variable ("include $pageFile") is no page of its own: opened directly it "failed", and a
    # model put a second start-up into seven right files because of it (2026-12-26). A page brings its document or loads one.
    return [f.relative_to(home).as_posix() for f, t in texts.items() if re.search(r"type\s*=\s*[\"']password", t) and "<form" in t and f.name not in taken
            and re.search(r"(?i)<!doctype|<html\b|\b(?:include|require)(?:_once)?\b", t)][:6]


LOOKS = (".php", ".html", ".htm", ".css", ".jsx", ".tsx", ".vue", ".svelte", ".twig", ".kt", ".java", ".dart")


def were(root: Path) -> set[str]:
    """The pages and styles a folder holds before a task begins."""
    return {p.relative_to(root).as_posix() for p in _files(Path(root)) if p.suffix.lower() in LOOKS}


def _new_site(ctx) -> bool:
    """Whether this task made the pages. The look of a site that was there before is its owner's: nobody asked about it. A file's
    birth time alone said "new" after every edit (the file is replaced), and an audit of a finished page became a redesign (2026-12-26)."""
    root, since, had = Path(ctx.root), float(getattr(ctx, "started", 0) or 0), getattr(ctx, "had", None)
    ages = []
    for p in _files(root):
        if p.suffix.lower() in LOOKS:
            if had is not None:
                ages.append(p.relative_to(root).as_posix() not in had)
                continue
            st = p.stat()
            ages.append(getattr(st, "st_birthtime", st.st_ctime) >= since - 2)
    return bool(ages) and sum(ages) > len(ages) / 2


def look_open(ctx) -> bool:
    """Whether the look of the pages is still to be judged, or points of it are waiting for the lead."""
    return bool(ctx.__dict__.get("design_left")) or not ctx.__dict__.get("design_done") or not ctx.__dict__.get("design_last")


async def designed(ctx, look: dict | None = None) -> list[str]:
    """`_designed`, each point with the lines of code it belongs to."""
    rows = await _designed(ctx, look)
    return await asyncio.to_thread(lambda: code_place.tie(ctx.root, code_place.misread(ctx.root, code_place.already(ctx.root, rows))))


async def _designed(ctx, look: dict | None = None) -> list[str]:
    """How the pages of a site this task made look, measured and seen, in two rounds at most: what the first look finds goes back to
    whoever made it, once, and that is the last revision (the user, 2026-12-26); after it only what is measured on the changed pages
    counts, no model looks again. []: good, nothing has changed since the last look, or not this task's site."""
    if left := ctx.__dict__.pop("design_left", None):  # what was still wrong after the team's own repair: the lead does it itself
        # the lead heard these while it worked: one whose files it has changed since is done, not given to it a second time
        # (finding 1417: a Codex lead fixed app.php, then got "app.php calls the undefined mb_textLen()" as "still unfinished")
        found = ctx.__dict__.pop("design_left_files", None) or {}
        root = Path(ctx.root)

        def changed(row: str) -> bool:
            was = found.get(row) or {}
            now = {}
            for f in was:
                try:
                    s = (root / f).stat()
                    now[f] = (s.st_mtime_ns, s.st_size)
                except (OSError, TypeError):
                    now[f] = None
            return bool(was) and now != was
        left = [r for r in dict.fromkeys(left) if not changed(r)]
        if not left:
            return []
        if isinstance(getattr(ctx, "page_look", None), dict):  # the same dict the note is written from: its heading is this one's
            ctx.page_look["left"] = True
        else:
            ctx.page_look = {"left": True}
        return left
    look = look or getattr(ctx, "page_look", None)
    last = getattr(ctx, "design_done", False) or getattr(ctx, "design_marks", None) is not None
    if last and (getattr(ctx, "design_last", False) or getattr(ctx, "design_marks", None) is None) or not look or not look["shots"] or not await asyncio.to_thread(_new_site, ctx):
        return []
    if look.get("kind", "web") == "web":  # the pages this task wrote; the ones from before were looked at when they were made
        made = [n for n, _ in await asyncio.to_thread(_touched, Path(ctx.root), float(getattr(ctx, "started", 0) or 0))]

        def ours(page: str) -> bool:
            f = unquote(urlsplit(page).path).strip("/") or "index."
            return any(n == f or n.endswith("/" + f) or f == "index." and n.rpartition("/")[2].startswith(f) for n in made)
        if mine := [x for x in look["shots"] if ours(_page_of(x[0]))]:
            look = {**look, "shots": mine, "style": {t: kept for t, pages in look["style"].items() if (kept := [p for p in pages if ours(p)])}}
    marks, old = {n: hash(d) for n, d in look["shots"]}, getattr(ctx, "design_marks", None)
    if last:  # after the last repair only what is measured, once and without asking a model: a top bar that filled a quarter of the phone was handed in (2026-12-25)
        moved, ctx.design_last = {_page_of(n) for n in marks if marks[n] != old.get(n)}, True

        def kind(row: str) -> str:
            return re.sub(r"\d+", "#", re.sub(r"\([^)]*\)|\[[^\]]*\]", "", row.partition(": ")[2].partition(" -> ")[0])).strip()
        # what the last revision itself broke; a point it was given and did its own way is not asked for again (2026-12-26)
        said = {kind(r) for r in getattr(ctx, "design_rows", None) or ()}
        now = {**look, "style": {t: kept for t, pages in look["style"].items() if (kept := [p for p in pages if _page_of(p) in moved])}}
        return [r for r in style_rows(now) if kind(r) not in said] if moved else []
    # only what is measured on the pages goes to the model: a vision model's opinion of the screenshots sent makers into
    # rounds of restyling a page that worked (the user, 2026-12-27: "only what gives a certain result stays")
    rows = style_rows(look)
    ctx.design_marks, ctx.design_rows, ctx.design_done = marks, rows, True
    return rows


async def walk(root: Path, owner: str, changed: list[str], look: dict | None = None) -> list[str]:
    """One line for each thing that is wrong on the site's pages ([] when all is well or there is no site to open)."""
    if sys.platform == "win32" and str(root).startswith("\\\\") or not any(Path(c).suffix.lower() in WEB for c in changed):
        return []
    root = Path(root).resolve()
    box, proc = Path(tempfile.mkdtemp(prefix="aiiq_walk_")).resolve(), None
    try:
        plan = await asyncio.to_thread(_plan, root, owner, changed)
        if not plan:
            return []
        copy, url = None, plan.get("url")
        if not url:
            proc, copy, url = await asyncio.to_thread(_open_copy, root, plan, box)
            if not proc:
                return []
        return await asyncio.wait_for(_visit(root, copy, url, plan, box / "server.log", look), SECONDS + FORM_SECONDS + 20)
    except Exception as e:  # noqa: BLE001 - not looked at: nothing is claimed
        log.info("pages not opened: %s: %s", type(e).__name__, e)
        return []
    finally:
        if proc:
            proc.kill()
            await asyncio.to_thread(proc.wait)
        await asyncio.to_thread(shutil.rmtree, box, True)


SIZES = ((1280, 900, 1800, "computer"), (800, 1000, 1500, "tablet"), (390, 844, 1700, "phone"))  # wide, high, how far down the picture goes
SHOTS = 16  # kinds of pages that are photographed


def _page_of(shot: str) -> str:
    return shot.rsplit(" (", 1)[0]


async def _shot(page, wide: int, deep: int) -> bytes:
    """The page from its top, further down than the window: pictures that load on scrolling and parts that fade in are there."""
    from .shot import SCROLL
    await page.evaluate(SCROLL, deep)
    high = await page.evaluate("""async () => { await Promise.race([Promise.all([...document.images].filter((i) => !i.complete).map((i) => new Promise((r) => { i.onload = i.onerror = r; }))), new Promise((r) => setTimeout(r, 1500))]);
      // a side bar as high as the window stays beside the page as it scrolls; on a picture of the whole page it ended half way down and was called a fault (2026-12-26; under a head bar as well, 1247)
      const high = document.documentElement.scrollHeight; for (const e of document.body.querySelectorAll('aside, nav, div, header')) { const s = getComputedStyle(e), b = e.getBoundingClientRect(); if (/sticky|fixed/.test(s.position) && b.height >= innerHeight * .6 && b.bottom >= innerHeight * .95 && b.width > 40 && b.width < innerWidth * .5 && b.top < innerHeight * .4 && b.left > -5 && high > b.bottom + 40) { e.style.height = e.style.minHeight = high - Math.max(0, b.top) + 'px'; e.style.maxHeight = 'none'; } }
      return high; }""")
    return await page.screenshot(type="jpeg", quality=80, full_page=True, animations="disabled", clip={"x": 0, "y": 0, "width": wide, "height": max(300, min(high, deep))})


NAMES_JS = """() => { const n = {}; for (const e of document.body.querySelectorAll('[class]')) { const r = e.getBoundingClientRect();
  if (r.width && r.height && typeof e.className === 'string') for (const c of e.classList) n['.' + c] = (n['.' + c] || 0) + 1 }
  return Object.keys(n).slice(0, 60) }"""


# What stands where on the page, one entry for each class: the one who looks at the picture ties what it sees to the code by it
MAP_JS = """() => { const hex = (c) => { const m = (c || '').match(/[\\d.]+/g); return !m || m[3] === '0' ? '' : '#' + m.slice(0, 3).map((x) => Math.round(+x).toString(16).padStart(2, '0')).join('') };
  const out = [], had = new Set(), n = (v) => Math.round(v);
  for (const e of document.body.querySelectorAll('[class], header, nav, footer, h1, h2, table, form, main > section')) {
    if (!e.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    const r = e.getBoundingClientRect(), s = getComputedStyle(e); if (r.width < 24 || r.height < 12) continue;
    const cls = typeof e.className === 'string' ? e.className.trim() : '', key = e.tagName + cls; if (had.has(key)) continue; had.add(key);
    const say = [...e.childNodes].filter((x) => x.nodeType === 3).map((x) => x.data).join(' ').trim().replace(/\\s+/g, ' ').slice(0, 28);
    const name = e.tagName.toLowerCase() + (cls ? '.' + e.classList[0] : '') + (say ? ` "${say}"` : '');
    const p = e.parentElement && e.parentElement.getBoundingClientRect(), own = hex(s.backgroundColor), pad = s.padding;
    if (p && Math.abs(p.width - r.width) < 3 && Math.abs(p.height - r.height) < 3 && !own && pad === '0px') continue;
    let b = e, ground = ''; while (b && !(ground = hex(getComputedStyle(b).backgroundColor)) && getComputedStyle(b).backgroundImage === 'none') b = b.parentElement;
    out.push({ name, key, cls, box: `${n(r.width)}x${n(r.height)} at ${n(r.left + scrollX)},${n(r.top + scrollY)}`, look: `${n(parseFloat(s.fontSize))}px ${hex(s.color)}${ground ? ' on ' + ground : ''}` + (pad !== '0px' ? ` padding ${pad}` : '') + (/flex|grid/.test(s.display) && s.gap !== 'normal' ? ` gap ${s.gap}` : '') });
    if (out.length > 23) break }
  return out }"""


def map_lines(root, maps: dict) -> dict[str, list[str]]:
    """{page: its elements, each with its size on a computer and a phone, its text, colours and the place of its rule}."""
    code, out = code_place.Code(root), {}
    for page, sizes in maps.items():
        if "app" in sizes:  # a screen of a phone app: its texts, where they stand and where the code writes them
            out[page] = [f"{x}; {at[0]}" if (at := code.text(words)) else x for words, x in sizes["app"]]
            continue
        rows: dict[str, dict] = {}
        for what in ("computer", "phone"):
            for x in sizes.get(what) or []:
                rows.setdefault(x["key"], {})[what] = x
        out[page] = []
        for on in rows.values():
            big, small = on.get("computer"), on.get("phone")
            name, cls = (big or small)["name"], (big or small)["cls"]
            at = code.rule("." + cls.split()[0])[:2] if cls else []
            if cls and not at:  # ready-made classes (Tailwind, Bootstrap): the place is where the markup gives them
                at = code.given(cls, page)[:1]
            out[page].append(f"{name}: " + (big["box"] if big else "not on the computer") + (f" (phone {small['box']})" if small else "") + f", {(big or small)['look']}"
                             + (f" (phone {small['look']})" if big and small and small["look"] != big["look"] else "") + (f"; {', '.join(at)}" if at else ""))
    return out


# The bar's menu button on a phone; a mark is left on it
MENU_JS = """(which) => { document.querySelectorAll('[data-aiiq-menu]').forEach((e) => e.removeAttribute('data-aiiq-menu')); const seen = (e) => e.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && e.getBoundingClientRect().width > 4, bar = [...document.querySelectorAll('header, nav, [role=banner]')].filter(seen);
  const links = () => [...document.querySelectorAll('a[href], button, [role=menuitem], nav input, header input')].filter((a) => seen(a) && a.getBoundingClientRect().right > 4 && a.getBoundingClientRect().left < innerWidth - 4).length;
  const all = [...new Set(bar.flatMap((x) => [...x.querySelectorAll('button, label[for], [role=button], a[href="#"], summary')]))].filter((e) => seen(e) && (e.getBoundingClientRect().width < 90 && e.textContent.trim().length < 3
    || e.textContent.trim().length < 14 && e.tagName !== 'A' && (e.hasAttribute('aria-expanded') || e.hasAttribute('aria-controls') || /(^|[-_ ])(menu|burger|nav-?toggle)/i.test(e.className + ' ' + e.id))));
  const says = (e) => [e.className, e.id, e.getAttribute('aria-label'), e.getAttribute('aria-controls'), e.htmlFor].join(' ');
  const sure = all.filter((e) => /^[\u2630\u2261\u22ee]$/.test(e.textContent.trim()) || /menu|men\u00fc|burger|nav/i.test(says(e) + ' ' + e.textContent)), b = [...sure, ...all.filter((e) => !sure.includes(e) && /toggle/i.test(says(e)))][which || 0];
  if (b) b.setAttribute('data-aiiq-menu', '1');
  return { links: links(), bar: bar.reduce((n, x) => Math.max(n, [...x.querySelectorAll('a[href]')].filter(seen).length), 0), button: b ? b.tagName.toLowerCase() + (b.classList.length ? '.' + b.classList[0] : b.id ? '#' + b.id : '') : '' }; }"""


async def _menu(page, look: dict | None, name: str, before: int) -> list[str]:
    """The menu of the phone pressed once: does it open, and how does it look when it is open?"""
    here = await page.evaluate(MENU_JS)
    if not here["button"]:
        return [f"on a phone the {before} links of the menu are gone and no button opens them -> a menu button in the bar that shows them"] if before > 2 and not here["bar"] else []
    await page.click("[data-aiiq-menu]", timeout=1500)
    await page.wait_for_timeout(450)
    now = await page.evaluate(MENU_JS)
    if now["links"] == here["links"]:
        other = await page.evaluate(MENU_JS, 1)  # the moon beside it (theme-toggle) was taken for the menu
        if other["button"]:
            await page.click("[data-aiiq-menu]", timeout=1500)
            await page.wait_for_timeout(450)
            now = await page.evaluate(MENU_JS)
    if now["links"] == here["links"]:
        return [f"on a phone the menu button {here['button']} was pressed and nothing opened -> its script or :checked rule has to show the links"]
    if look is not None and now["links"] > here["links"] and not any("?menu" in n for n, _ in look["shots"]):
        look["shots"].append((f"{name}?menu (phone)", await page.screenshot(type="jpeg", quality=80, animations="disabled")))
    return []


async def _looks(page, status: int, first: bool, look: dict | None, name: str) -> list[str]:
    """What is wrong to the eye on this page, on a computer, a tablet and a phone; its picture in each size when somebody is to
    look at the design (2026-12-25: five pages on a computer and two on a phone were seen, the faults were on the others)."""
    if status >= 400 or not first:  # another id on the same page looks the same
        return []
    out: list[str] = []
    links = 0
    photo = look is not None and len({_page_of(n) for n, _ in look["shots"]}) < SHOTS
    try:
        from .browser_tools import FACTS_JS
        if (await page.evaluate(FACTS_JS)).get("broke"):  # its error is told already; how it looks says nothing
            return []
        if photo:  # the same page with a filter set (menu.php?category=...) is measured, but not photographed again: a third of the pictures were such ones (2026-12-26)
            same = (urlsplit(name).path, await page.evaluate("() => document.title + '|' + ((document.querySelector('h1') || {}).innerText || '')"))
            photo = same not in look.setdefault("same", set()) or not same[1].partition("|")[2].strip()
            look["same"].add(same)
        for wide, high, deep, what in SIZES:
            if what != "computer":
                await page.set_viewport_size({"width": wide, "height": high})
                await page.wait_for_timeout(100)
            said = {x.partition(": ")[2] for x in out}
            out += [f"on a {what} ({wide} px): {x}" for x in await page.evaluate(LOOK_JS) if x not in said]
            if look is not None and what != "tablet":
                for x in await page.evaluate(STYLE_JS):
                    if what == "computer" or x.startswith("on a phone"):
                        look["style"].setdefault(x, []).append(name)
                with contextlib.suppress(Exception):
                    for x in await page.evaluate(CLOSE_JS):
                        if name not in look["style"].get(x.removeprefix("on a phone "), ()):
                            look["style"].setdefault(x, []).append(name)
            if what == "computer":
                links = (await page.evaluate(MENU_JS))["bar"]
            if photo and what == "computer":  # whoever looks names the page's own classes, not made-up ones (.card for .kart)
                look.setdefault("names", {}).update(dict.fromkeys(await page.evaluate(NAMES_JS)))
                look["pictures"] = look.get("pictures", 0) + await page.evaluate(PICTURES_JS)
                if small := await page.evaluate(SMALLEST_JS):
                    look.setdefault("sizes", {})[name] = small
            if photo and what != "tablet":
                with contextlib.suppress(Exception):
                    look.setdefault("map", {}).setdefault(name, {})[what] = await page.evaluate(MAP_JS)
            if photo and what != "computer" and (own := await page.evaluate(SLIDES_JS)):
                look.setdefault("slides", {})[f"{name} ({what})"] = own
            if photo:
                try:
                    look["shots"].append((f"{name} ({what})", await _shot(page, wide, deep)))
                except Exception as e:  # noqa: BLE001 - one picture less
                    log.info("no picture of %s (%s): %s", name, what, str(e)[:120])
            if what == "phone" and look is not None:
                with contextlib.suppress(Exception):
                    for x in await _menu(page, look, name, links):
                        look["style"].setdefault(x, []).append(name)
    finally:
        await page.set_viewport_size({"width": 1280, "height": 900})
    return out


async def _visit(root: Path, copy: Path | None, base: str, plan: dict, server_log: Path, look: dict | None = None) -> list[str]:
    from playwright.async_api import async_playwright

    from .browser import AUTO_REQUEST, _page_error, locale
    from .browser_tools import FACTS_JS, unfinished_page
    from .servers import errors_in
    from .warm_browser import start as start_browser
    found: dict[str, str] = {}  # what is wrong -> the page it was seen on
    running, t0 = plan.get("proc"), time.monotonic()
    read = running.lines if running else 0

    def said() -> list[str]:
        nonlocal read
        if running:
            rows = list(running.tail)[-min(running.lines - read, 200):] if running.lines > read else []
            read = running.lines
        else:
            data = server_log.read_bytes()
            rows, read = data[read:].decode("utf-8", "replace").splitlines(), len(data)
        return errors_in([r for r in rows if running or not _OURS.search(r)], copy or root)

    gone = await asyncio.to_thread(_not_there, copy, plan)
    async with async_playwright() as p:
        browser = await start_browser(p)
        try:
            context = await browser.new_context(viewport={"width": 1280, "height": 900}, locale=locale())
            host = urlsplit(base).netloc

            async def tab() -> tuple:
                page, wrong = await context.new_page(), []
                page.set_default_timeout(8000)
                page.on("pageerror", lambda e: wrong.append("JavaScript: " + str(_page_error(e)["text"])[:300].replace(base, "")))
                page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and urlsplit(
                    (m.location or {}).get("url") or base).netloc == host and wrong.append("console: " + m.text[:240].replace(base, "")))
                page.on("response", lambda r: r.status >= 400 and urlsplit(r.url).netloc == host and not AUTO_REQUEST.search(r.url)
                        and not r.request.is_navigation_request() and wrong.append(f"{r.url.replace(base, '')} answers {r.status}"))
                # PHP's own server answers a missing picture with index.php and 200: eight broken pictures were "0 wrong" (2026-12-25)
                page.on("response", lambda r: r.status == 200 and r.request.resource_type in ("image", "stylesheet", "script", "font")
                        and urlsplit(r.url).netloc == host and "text/html" in (r.headers.get("content-type") or "")
                        and wrong.append(f"{r.url.replace(base, '')} answers 404"))
                page.on("dialog", lambda d: asyncio.ensure_future(d.accept()))
                return page, wrong
            # The pages are opened one after the other (so an error of the server belongs to its page); measuring and photographing
            # them, most of the time, goes on in their own tabs meanwhile, three at once.
            page, wrong = await tab()
            eyes, few, order = {}, asyncio.Semaphore(3), []

            async def study(page, wrong: list, status: int, name: str) -> list[str]:
                async with few:
                    try:
                        before = len(wrong)
                        return [*await _looks(page, status, True, look, name), *dict.fromkeys(wrong[before:])]
                    except Exception as e:  # noqa: BLE001 - the page went on somewhere else by itself
                        log.info("page %s not looked at: %s", name, str(e)[:120])
                        return []
                    finally:
                        with contextlib.suppress(Exception):
                            await page.close()
            todo, seen, kinds, forms = [(base, "")], set(), {}, {}
            heads: dict[str, set] = {}  # path -> the headings seen there: a filter shows the same page, another word another page
            away: set[str] = set()  # sent on to the sign-in: they are opened again behind it
            if copy:  # an administration nobody links to is part of the site too
                todo += [(urljoin(base, x), "") for x in await asyncio.to_thread(_unlinked_doors, copy / plan["cwd"])]
            first = None  # the rows of the copy's databases once the first page has made them
            while todo and len(seen) < PAGES and time.monotonic() - t0 < SECONDS:
                # every page once before the same page with another id; four of a kind are enough
                url, via = todo.pop(next((i for i, (u, _) in enumerate(todo) if _kind(u) not in kinds), 0))
                url = url.split("#")[0]
                path, kind = urlsplit(url).path, _kind(url)
                if url in seen or kinds.get(kind, 0) >= 4 or kind not in kinds and sum(k.split("?")[0] == path for k in kinds) >= 16:
                    continue
                kinds[kind] = kinds.get(kind, 0) + 1
                same = re.sub(r"index\.(?:php|html?)$", "", path)  # "/" and "/index.php"
                seen.add(url)
                if gone(url):
                    continue  # a page not written yet, see below
                wrong.clear()
                name = unquote(url.replace(base, "")) or "/"
                if look is not None:  # for the live step
                    look["opened"], look["page"] = look.get("opened", 0) + 1, name
                try:
                    resp = await page.goto(url, wait_until="load", timeout=12000)
                    await page.wait_for_timeout(150)
                    status = resp.status if resp else 200
                    links = await page.evaluate(LINKS)
                    if plan.get("forms") and status < 400:
                        for f in await page.evaluate(FORMS_JS):
                            if urlsplit(f["action"]).netloc == host and not f["file"]:
                                forms.setdefault((urlsplit(f["action"]).path, f["method"], *sorted(f["names"])), (url, name, f))
                    facts = await page.evaluate(FACTS_JS)
                    now = list(dict.fromkeys(wrong))
                    if resp and status < 400 and "html" in (resp.headers.get("content-type") or ""):
                        with contextlib.suppress(Exception):
                            now += await asyncio.to_thread(code_place.crooked, await resp.text(), root, urlsplit(page.url).path)
                    if _kind(page.url) != kind:
                        away.add(kind)
                        if urlsplit(page.url).netloc == host:
                            todo.append((page.url, name))  # looked at under its own name: the sign-in page was judged as "profile.php" (2026-12-26)
                    head = await page.evaluate(HEAD_JS)
                    new = head not in heads.setdefault(same, set())
                    heads[same].add(head)
                    if kind not in away and kinds[kind] == 1 and (same == path or same not in kinds or kind != path) and (new or kind == path) and status < 400:
                        order.append(name)
                        eyes[name] = asyncio.create_task(study(page, wrong, status, name))
                        page, wrong = await tab()
                except Exception as e:  # noqa: BLE001 - a download, a page that never ends
                    if "Timeout" in str(e):
                        found.setdefault(f"does not finish loading in 12 s ({name})", name)
                    for x in said():  # the server fell over in the middle of its answer
                        found.setdefault(_here(x, copy)[:600], name)
                    continue
                if first is None and copy:
                    first = await asyncio.to_thread(_rows, copy)
                rows = [*said(), *now]
                if status < 400 and (lacks := unfinished_page(facts, root)):
                    rows.append(lacks.strip(" []"))
                if status == 404 and not rows and not (copy and (copy / plan["cwd"] / unquote(urlsplit(url).path).lstrip("/")).is_file()):
                    continue  # a page not written yet (a site made in parts): the write of its link already said it
                if status >= 400 and not rows:
                    rows = [f"answers {status}" + (f" (linked on {via})" if via else "")]
                for x in rows:
                    found.setdefault(_here(x, copy)[:600] if "answers" not in x else f"{name}: {x}"[:300], name)
                for a in links:
                    u = urlsplit(a)
                    if u.netloc != host or Path(u.path).suffix.lower() not in ("", ".php", ".html", ".htm"):
                        continue
                    if not plan["own_data"] and re.search(r"\d", u.path + "?" + u.query) or not plan["own_data"] and u.query:
                        continue  # its data is the user's own, not a copy: only plain pages are opened
                    todo.append((urljoin(base, a), name))
            for name, rows in zip(eyes, await asyncio.gather(*eyes.values())):
                for x in rows:
                    found.setdefault(_here(x, copy)[:600], name)
            if look is not None:
                look["shots"].sort(key=lambda s: order.index(_page_of(s[0])) if _page_of(s[0]) in order else 99)
            if first:
                for x in _again(first, await asyncio.to_thread(_rows, copy), len(seen) - 1):
                    found.setdefault(x, "database")
            t1, sent = time.monotonic(), 0
            # what only carries hidden values (a delete button) comes last: it may take away what the others need
            for url, name, f in sorted(forms.values(), key=lambda x: x[2]["bare"])[:FORMS]:
                if time.monotonic() - t1 > FORM_SECONDS:
                    break
                try:
                    await page.goto(url, wait_until="load", timeout=8000)
                    said()
                    wrong.clear()
                    answers: list[int] = []
                    hear = lambda r, to=answers: r.request.is_navigation_request() and to.append(r.status)  # noqa: E731
                    page.on("response", hear)
                    try:
                        if not await page.evaluate(SEND_JS, f["i"]):
                            continue
                        await page.wait_for_timeout(250)
                        await page.wait_for_load_state("load", timeout=8000)
                    finally:
                        page.remove_listener("response", hear)
                    sent += 1
                    if look is not None:
                        look["sent"] = sent
                except Exception:  # noqa: BLE001 - a form that opens something else, a page that went away
                    pass
                bad = next((x for x in answers if x >= 500 or x in (404, 405)), 0)
                for x in [*said(), *dict.fromkeys(wrong), *([f"answers {bad}"] if bad else [])]:
                    found.setdefault(f"{name} (after its form is sent): {_here(x, copy)}"[:600], name)
            asks = [(url, name, f) for url, name, f in forms.values() if f["method"] == "get"][:4]
            data = await asyncio.to_thread(_words, copy) if asks and copy else set()
            for url, name, f in asks if data else ():
                if time.monotonic() - t1 > FORM_SECONDS:
                    break
                try:  # a search box that was drawn and wired to nothing: the note book showed every note for any word (2026-12-25)
                    shown, field = [], ""
                    for word in ("", "qzxv9"):
                        await page.goto(url, wait_until="load", timeout=8000)
                        if not (field := await page.evaluate(SEARCH_JS, [f["i"], word])):
                            break
                        await page.wait_for_timeout(200)
                        await page.wait_for_load_state("load", timeout=8000)
                        shown.append(" ".join((await page.evaluate("() => document.body.innerText")).split()))
                    if field and len(shown) == 2 and shown[0] == shown[1] and any(w in shown[0] for w in data):
                        found.setdefault(f"the search box \"{field}\" does nothing: with a word that stands nowhere (qzxv9) the page shows the same entries as with an empty box. Its value has to reach the query that reads them", name)
                except Exception:  # noqa: BLE001 - another kind of form after all
                    pass
            # What stands behind a sign-in: the forms have just made an account in the copy, so the same words sign it in. "Profil" and
            # "Randevularım" used 30 classes no style sheet knew, and no check had ever opened them (2026-12-25).
            doors = [(url, f) for url, _, f in forms.values() if f["pw"] == 1 and f["method"] == "post"][:2]
            if look is not None:
                look["doors"] = list(dict.fromkeys(_spot(url) for url, _, f in forms.values() if f["pw"] == 1 and f["method"] == "post" and f["asks"] <= 2))[:6]
            t2 = time.monotonic()

            async def enter() -> None:
                for url, f in doors:
                    with contextlib.suppress(Exception):
                        await page.goto(url, wait_until="load", timeout=8000)
                        if await page.evaluate(SEND_JS, f["i"]):
                            await page.wait_for_timeout(250)
                            await page.wait_for_load_state("load", timeout=8000)

            async def known(path: str, values: dict) -> bool:
                """In with a sign-in the task itself has used."""
                if late:  # the pages of the account before are still being measured
                    await asyncio.wait(late.values())
                await context.clear_cookies()
                await page.goto(urljoin(base, path.lstrip("/")), wait_until="load", timeout=8000)
                if not await page.evaluate(ENTER_JS, values):
                    return False
                await page.wait_for_timeout(250)
                await page.wait_for_load_state("load", timeout=8000)
                came_in = not await page.evaluate("() => [...document.querySelectorAll('input[type=password]')].some((x) => x.checkVisibility())")
                if came_in and look is not None:
                    look.setdefault("accounts", {})[path, next(iter(values.values()))[:80]] = list(values.values())[-1][:80]
                return came_in

            late, full = {}, {}
            # The accounts the models have used themselves come first: the one the forms have just made has no entries, so the member's table that slid
            # off the phone was never seen, nor any page of the administration (2026-12-25).
            keys = [(who, lambda path=path, values=values: known(path, values)) for (path, who), values in reversed(DOORS.get(str(root), {}).items())][:3] if copy else []

            if copy and doors:
                used = {str(next(iter(v.values()), "")) for v in DOORS.get(str(root), {}).values()}

                async def through(names: list[str], word: str) -> bool:
                    """The administration's own door first for those who can open it, then the others."""
                    paths = sorted(dict.fromkeys(_spot(u) for u, _ in doors), key=lambda x: -x.count("/"))
                    for path in paths:
                        for name in names[:3]:
                            if await known(path, {"#0": name, "#1": word}):
                                return True
                    return False
                keys += [(n[0], lambda n=n, w=w: through(n, w)) for n, w in await asyncio.to_thread(_accounts, copy) if not used & set(n)][:3 - min(len(keys), 2)]

            async def own() -> bool:
                await enter()
                return True
            for who, enter_as in [*keys, *([("", own)] if doors and copy else [])]:
                if who == "" and late or time.monotonic() - t2 > 30:
                    break
                try:
                    if not await enter_as():
                        continue
                except Exception as e:  # noqa: BLE001 - this one does not open
                    log.info("a known sign-in did not work: %s", str(e)[:120])
                    continue
                inside, mine = [], set()
                for start in (page.url, base):
                    with contextlib.suppress(Exception):
                        if page.url != start:
                            await page.goto(start, wait_until="load", timeout=8000)
                        inside += await page.evaluate(LINKS)
                inside = [u.split("#")[0] for u in inside if urlsplit(u).netloc == host]
                while inside and len(mine) < 10 and len(late) < 18 and time.monotonic() - t2 < 40:
                    url = inside.pop(0)
                    path = _kind(url)
                    if re.sub(r"index\.(?:php|html?)$", "", path) in mine | {re.sub(r"index\.(?:php|html?)$", "", x) for x in mine}:  # "admin/" and "admin/index.php"
                        continue
                    if path in kinds and path not in away or path in mine or sum(k.split("?")[0] == path.split("?")[0] for k in mine) >= 8 or Path(urlsplit(url).path).suffix.lower() not in ("", ".php", ".html", ".htm") or gone(url):
                        continue
                    mine.add(path)
                    name = unquote(url.replace(base, "")) or "/"
                    try:
                        said()
                        for again in (True, False):
                            wrong.clear()
                            resp = await page.goto(url, wait_until="load", timeout=8000)
                            if _kind(page.url) == path or not again:
                                break
                            await enter_as()  # sent somewhere else: the page before was the way out
                        if _kind(page.url) != path:
                            continue
                        await page.wait_for_timeout(150)
                        words = len(await page.evaluate("() => document.body.innerText"))
                        if path in full and words < 1.2 * full[path]:  # another account sees the same there
                            continue
                        if path in full:
                            name += f"#{who}"
                        full[path] = words
                        status = resp.status if resp else 200
                        rows = [*said(), *dict.fromkeys(wrong)]
                        if resp and status < 400 and "html" in (resp.headers.get("content-type") or ""):
                            with contextlib.suppress(Exception):
                                rows += await asyncio.to_thread(code_place.crooked, await resp.text(), root, urlsplit(page.url).path)
                        if status >= 400 and not rows:
                            rows = [f"{name}: answers {status} when signed in"]
                        for x in rows:
                            found.setdefault(_here(x, copy)[:600], name)
                        inside += [u.split("#")[0] for u in await page.evaluate(LINKS) if urlsplit(u).netloc == host]
                        if look is not None:
                            look["opened"], look["page"] = look.get("opened", 0) + 1, name
                        order.append(name)
                        late[name] = asyncio.create_task(study(page, wrong, status, name))
                        page, wrong = await tab()
                    except Exception as e:  # noqa: BLE001 - a download, a page that never ends
                        log.info("page %s behind the sign-in: %s", name, str(e)[:120])
            if late:
                for name, rows in zip(late, await asyncio.gather(*late.values())):
                    for x in rows:
                        found.setdefault(_here(x, copy)[:600], name)
                if look is not None:
                    look["shots"].sort(key=lambda s: order.index(_page_of(s[0])) if _page_of(s[0]) in order else 99)
                log.info("%d more pages behind the sign-in in %.1f s", len(late), time.monotonic() - t2)
            log.info("opened %d pages, sent %d forms in %.1f s: %d wrong", len(seen), sent, time.monotonic() - t0, len(found))
        finally:
            await browser.close()
    lost: dict[str, list] = {}  # pictures, styles, scripts that are not there: one line for each page
    for x in [x for x in found if " answers 404" in x and "(linked on" not in x]:
        name = found.pop(x)
        f = unquote(x.split(": ", 1)[-1].replace(" answers 404", ""))
        if not any(f in xs for xs in lost.values()):
            lost.setdefault(name, []).append(f)
    for name, xs in lost.items():
        found[f"{len(xs)} file(s) this page asks for do not exist: " + ", ".join(xs[:4]) + (", ..." if len(xs) > 4 else "")] = name
    return [f"{name}: {x}" if not x.startswith(name) else x for x, name in found.items()][:12]


def _sheets(shots: list[tuple[str, bytes]], on_each: list | None = None) -> list[bytes]:
    """The pages, two or three on a picture, each with its three sizes side by side and named: a look at ten pages costs four or five
    pictures instead of thirty, and the words on them can still be read. The screens of an app stand five in a row."""
    import io

    from PIL import Image, ImageDraw, ImageFont
    pages: dict[str, list] = {}
    deepest, on = {what: deep for _, _, deep, what in SIZES}, set()
    for name, data in shots:
        img = Image.open(io.BytesIO(data)).convert("RGB")
        if img.height >= deepest.get(name.rpartition(" (")[2].rstrip(")"), 10**6):
            on.add(name)  # our picture ends here, the page does not
        w = 260 if "(phone" in name else 380 if name.endswith("(tablet)") else 700
        pages.setdefault(_page_of(name), []).append((name, img.resize((w, max(1, round(img.height * w / img.width))))))
    if any(n.endswith("(computer)") for n, _ in shots):
        rows = list(pages.values())
    else:
        rows = [[]]
        for cell in (c for row in pages.values() for c in row):
            if rows[-1] and sum(i.width + 20 for _, i in rows[-1]) + cell[1].width > 1400:
                rows.append([])
            rows[-1].append(cell)
    font, out = ImageFont.load_default(size=16), []
    # a model that sees makes a picture smaller than about 1570 px on its long side before it looks: three pages under each other were 3000 px
    # high, the pages reached it at half the size and small faults were gone (2026-12-26)
    parts: list[list] = [[]]
    for row in rows:
        high = [max(i.height for _, i in r) + 72 for r in (*parts[-1], row)]
        if parts[-1] and sum(high) > 1600:
            parts.append([])
        parts[-1].append(row)
    for some in parts:
        if on_each is not None:  # which pages stand on which picture
            on_each.append(list(dict.fromkeys(_page_of(n) for r in some for n, _ in r)))
        sheet = Image.new("RGB", (1420, sum(max(i.height for _, i in r) + 72 for r in some)), (90, 96, 110))
        pen, y = ImageDraw.Draw(sheet), 0
        for row in some:
            x = 20
            for name, img in row:
                if name in on:
                    pen.text((x + 2, y + 38 + img.height), "the page goes on", fill="white", font=font)
                name = unicodedata.normalize("NFKD", name.replace("ı", "i")).encode("ascii", "ignore").decode()  # the letters of the sheet are plain ones: a box in a label was taken for a fault of the app
                page, size = _page_of(name), name[len(_page_of(name)):]
                keep = len(page)
                while keep > 4 and pen.textlength((page if keep == len(page) else page[:keep] + "..") + size, font=font) > img.width:
                    keep -= 1
                label = (page if keep == len(page) else page[:keep] + "..") + size
                pen.text((x + 2, y + 9), label, fill="white", font=font)
                sheet.paste(img, (x, y + 36))
                x += img.width + 20
            y += max(i.height for _, i in row) + 72
        buf = io.BytesIO()
        sheet.save(buf, "JPEG", quality=84)
        out.append(buf.getvalue())
    return out


THESE = ("These are pages of one web site as a visitor sees them: each page on a computer, a tablet and a phone, side by side; a name with ?menu is the phone after its menu button was pressed (the grey ground and the names above are not part of it; "
          "where it says 'the page goes on' only our picture ends: what is cut there or stands further down is not missing and no fault). What the site is for, in its owner's words: {goal}\nWhat the owner asked for or wants left out is never a fault; an entry \"Deneme metni bir iki\" was typed by us while trying the forms. ")
LINES = ("each in one line: <page> (<computer, tablet, phone or all>): <what is wrong> -> <the exact change in CSS or HTML>. "
         "In what is wrong, quote in \"...\" a word or text that stands at that very place, exactly as it is written there: the app finds the line of code by it. "
         "The same fault on several pages is one line. ")
DESIGN = (THESE + "Look at every page in every size as a strict senior designer before it goes to the customer. Name only what you see: "
          "a picture that is broken, missing where the page needs one, or does not show what its title says (a drawn picture is as good as a photo: never ask for photos, name a drawing only when it is crude, empty or a lone icon); the bar at the top and the menu (on a phone logo and menu button in one low row, the menu behind it, nothing wrapped or doubled); an empty or unfinished part; no hierarchy, bare or crowded areas, browser-default form fields and buttons, "
          "uneven gaps and widths, colours that do not go together, text that is hard to read or cut off, a word of another language left in a sentence; a tablet or phone view that is only squeezed, runs over the edge or hides something. "
          "{ask} " + LINES + "No praise, no wishes for new functions; an example phone number, address or price is no fault, only the owner knows the real one. When a customer would take it as finished professional work, answer only: GOOD")
APP = ("These are the screens of one Android app as its user sees them: each named above by how one gets there, some also further down, in the dark theme and on a tablet (the grey ground and the names are not part "
       "of it). What the app is for, in its owner's words: {goal}\nWhat the owner asked for or wants left out is never a fault. Look at every screen as a strict senior app designer before it goes to the store. Name only what you see: a picture or icon that is broken, missing or does not fit; an empty or "
       "unfinished screen; no hierarchy, bare or crowded areas, controls in the system's bare default look, uneven gaps, words that are cut off, overlap or cannot be read, colours that do not go together, words or icons "
       "that disappear in the dark theme, content under the status or navigation bar, a tablet view that is only stretched. "
       "No faults: that the screen behind an open window is dimmed; the phone's own clock, icons and line at the edge; the size of icons and text (the pictures here are made smaller than the screens are); "
       "a control or colour name you only suppose. "
       "{ask} each in one line: <screen> (<phone, dark theme, tablet or all>): <what is wrong> -> <the exact change in the layout, theme or code>. "
       "In what is wrong, quote in \"...\" a word or text that stands at that very place, exactly as it is written there: the app finds the line of code by it. "
       "The same fault on several screens is one line. No praise, no wishes for new functions. When a customer would take it as finished professional work, answer only: GOOD")
FIRST = "Only what a customer would notice and complain about: a small distance or shade that is a matter of taste is no line. At most 4 lines, the worst first, fewer is better,"


def style_rows(look: dict) -> list[str]:
    """The measured part of the look, one line for each kind of thing with the pages it was seen on."""
    kinds: dict[str, tuple[str, list[str]]] = {}
    for text, pages in look["style"].items():
        key = re.sub(r"\d+", "#", re.sub(r"\([^)]*\)", "", text)).replace("on a phone the page begins", "the page begins")
        old, on = kinds.get(key) or ("", [])
        kinds[key] = (max(old, text, key=len), on + [p for p in pages if p not in on])  # the fullest line of a kind: it names the most places
    return [f"{', '.join(pages[:5])}: {text}" for text, pages in kinds.values()]


async def design(model: str, goal: str, shots: list[tuple[str, bytes]], kind: str = "web", names=(), lang: str = "", pictures: int | None = None, kit: str = "", sizes=None, slides=None, maps: dict | None = None, known=()) -> tuple[str, list[str]]:
    """The finished pages, looked at by a model that sees (the task's own, else the one from Settings, else the pool):
    (who looked, its lines). The makers wrote five plain pages, tested them as text and handed them in; nobody had seen them
    (finding 676). ("", []) when nobody can look or it is good."""
    if not shots:
        return "", []
    try:
        on_each: list[list[str]] = []
        sheets = await asyncio.to_thread(_sheets, shots, on_each)
    except Exception as e:  # noqa: BLE001 - a picture that cannot be put together: no look
        log.info("no sheet of the pages: %s", e)
        return "", []
    text = (APP if kind == "app" else DESIGN).format(goal=" ".join(goal.split())[:700], ask=FIRST)
    if slides:
        text += ("\nMeasured: these slide sideways inside a box of their own, every column can be reached with a finger, so a column that is cut at the edge there is right and no fault: "
                 + "; ".join(f"{p}: {', '.join(xs)}" for p, xs in list(slides.items())[:20]))
    if kit:
        text += f"\nThe app is written with {kit}: name every change in its words, no other toolkit's."
    if names:
        text += "\nThe classes these pages really have: " + " ".join(list(names)[:90]) + ". Name no other selector; when none fits, say the place in words. A size in pixels you have not been given is a guess: leave it out."
    if sizes:  # "still much too small" was said of 17 px text: the sheet shows the pages smaller than they are (2026-12-25)
        text += ("\nMeasured, the smallest text of each page: " + ", ".join(f"{p} {s} px" for p, s in list(sizes.items())[:20]) + ". The pictures here are made smaller than the pages are: "
                 "text of 14 px and more is not too small.")
    if known:  # measured on the page itself; the look brings what only eyes see
        text += "\nFound already, do not name these again: " + " | ".join(x.partition(" -> ")[0][:200] for x in known[:12])
    if pictures == 0 and kind == "web":  # a café and its ten products without one photo was handed in as done (2026-12-25)
        text += "\nMeasured: no page of this site has a single picture. When a customer would expect pictures on a site like this (food, products, places, people), that is your first line: name where they belong and what each shows, to be drawn as SVG files (say SVG, never ask for photos). A tool, a form or a game needs none, and neither does a site whose owner wants it without pictures."
    if lang:  # the points stand in the team's chat too
        from .registry import _lang_name
        text = (f"You write in {_lang_name(lang)} only.\n{text}\nEvery line in {_lang_name(lang)}, what is wrong and the change too, whatever language this request or the pages are in; "
                "keep the form with ':' and '->', file names and code stay as they are.")
    beside = []
    for pages in on_each if maps else ():  # each picture with what is written about its own pages
        rows = [f"{p}\n" + "\n".join(f"  {x}" for x in maps[p][:24]) for p in pages if maps.get(p)]
        beside.append("\n" + ("Measured on the screens of this picture (text: width x height at x,y in dp; where the code writes it):\n" if kind == "app" else
                              "Measured on the pages of this picture (element: width x height at x,y in CSS pixels, text size, text colour on its ground, padding, gap; the place of its rule):\n")
                      + "\n".join(rows) + "\nSay each change with the element's name, its place (file:line) and the value it has now and should have." if rows else "")
    return await seen(model, text, sheets, 6, beside)  # eight points for a good app, one of them real: five minutes of the model's time (2026-12-26)


SILENT = 35.0  # so long a model that looks may say nothing before the next one is asked beside it


async def seen(model: str, text: str, sheets: list[bytes], most: int, beside: list[str] | None = None) -> tuple[str, list[str]]:
    """The same question about each picture, four at a time (an agent program gets five of them in one go: its start costs more than
    a picture); who does not answer is followed by the next one that sees."""
    import base64

    from .. import external_agents as ext
    from ..llm import router
    from .visual import _speeds, seers
    data = [base64.b64encode(s).decode() for s in sheets]
    left, rows, by, order, eyes = [[i] for i in range(len(data))], [], "", seers(model), []  # the pictures by their number

    async def put_to(who: str, part: list[int]) -> str:
        return await router.complete(who, [{"role": "user", "content": text + "".join(beside[i] for i in part if beside and i < len(beside)), "images": [data[i] for i in part]}], {"think": False, "max_tokens": 900 + 200 * len(part)},
                                     within=(90 if ext.main_agent(who) else 60) + 20 * len(part) + (240 if router.is_local(who) else 0))

    for at, who in enumerate(order):
        if not left:
            break
        if ext.main_agent(who) and len(left) > 1:
            some = [d for part in left for d in part]  # five each: thirteen in one go took 85 s (2026-12-26)
            left = [some[i:i + 5] for i in range(0, len(some), 5)]
        gate = asyncio.Semaphore(4)
        patience = SILENT if _speeds().get(who, 0) < 30 else 5.0  # one that is known to take a minute gets the next one beside it at once
        spare = next((o for o in order[at + 1:at + 2] if not any(ext.main_agent(x) or router.is_local(x) for x in (who, o))), "")

        async def ask(part: list[int], who=who, gate=gate, spare=spare) -> str:
            async with gate:
                tasks = {asyncio.create_task(put_to(who, part), name=who)}
                try:
                    if spare and not (await asyncio.wait(tasks, timeout=patience))[0]:  # one sheet waited 80 s for a model that said nothing, and only then for the next one: 133 s for a look that takes 20 (2026-12-25)
                        tasks.add(asyncio.create_task(put_to(spare, part), name=spare))
                    left_, fault = set(tasks), None
                    while left_:
                        ready, left_ = await asyncio.wait(left_, return_when=asyncio.FIRST_COMPLETED)
                        for t in ready:
                            if not (fault := t.exception()) and t.result().strip():
                                eyes.append(t.get_name())
                                return t.result()
                    if fault:
                        raise fault
                    return ""
                finally:
                    for t in tasks:
                        t.cancel()
        said = await asyncio.gather(*(ask(part) for part in left), return_exceptions=True)
        still = []
        for part, s in zip(left, said):
            if isinstance(s, asyncio.CancelledError):
                raise s
            if isinstance(s, BaseException) or not s.strip():  # busy or blind after all: the next one
                log.info("look by %s: %s", who, str(s)[:160])
                still += [[d] for d in part]
                continue
            by = by or eyes[0]
            rows.append([x.replace("**", "").strip(" -*\t")[:420] for x in s.splitlines() if ("->" in x or "→" in x) and not re.search(r"(?:->|→)\s*(?:n/?a|none|nothing|no change)?\W*$", x, re.I)])
        left = still
    out, had = [], set()
    for x in (r[i] for i in range(12) for r in rows if i < len(r)):  # the worst of each picture first
        key = re.sub(r"\W+", " ", x.partition(":")[2].split("->")[0].lower())[:60]
        if key not in had:
            had.add(key)
            out.append(x)
    return by, out[:most]


ANSWER = "your complete final answer to the user's latest request: what they asked for comes first, these corrections in a line at the end."


def design_note(rows: list[str], look: dict | None = None) -> str:
    if (look or {}).pop("left", False):
        return ("[App note] Your check found these in the members' finished parts while the team worked. Do not hand them out: put them right yourself now, "
                "then give " + ANSWER + "\n" + "\n".join(f"- {r}" for r in rows))
    app = (look or {}).get("kind") == "app"
    return (("[App note] The app you made was opened on the emulator, every screen photographed (dark theme and tablet too), and the pictures looked at as a designer does. What still looks unfinished:\n" if app else
             "[App note] The app opened every finished page in a real browser, photographed it on a computer, a tablet and a phone, and had the pictures looked at as a designer does. What still looks unfinished:\n")
            + "\n".join(f"- {r}" for r in rows)
            + ("\nPut right what is true, all in one go: mostly the theme, colours, dimensions and layouts, so that every screen follows; keep the functions, ids and texts as they are, then build and install once. Then give " + ANSWER if app else
               "\nPut right what is true, all in one reply (decide in a few words, write it straight into the calls), without opening or photographing the pages again: this is the last revision. Mostly where the styles stand now (the shared style sheet, or a single page's own <style>: do not move them), so that every page follows; keep the functions, ids and texts as they are. What the user said comes first: a page or file they want left alone or made later stays so. Then give " + ANSWER))


def note(rows: list[str], look: dict | None = None) -> str:
    if (look or {}).get("kind") == "app":
        return ("[App note] Before the end the built app was opened on the emulator and every control of its screens tapped once. This is wrong:\n" + "\n".join(f"- {r}" for r in rows)
                + "\nFix the cause of each, build and install again, then give " + ANSWER)
    return ("[App note] Before the end the app opened every page this site links to and sent its forms once, in a real browser on a copy. These are "
            "wrong (a visitor sees them):\n" + "\n".join(f"- {r}" for r in rows)
            + "\nFix the cause of each, then give " + ANSWER + " If one was there before this task and the "
              "request does not concern it, say so in the answer.")
