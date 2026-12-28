"""Single working parts for any page (dialog, menu, tabs, combobox, upload, date range, carousel ...), built on the browser's own elements.
Usage: <project folder> dialog,tabs,upload [--demo]     | list | show <name>

Writes css/components.css and js/components.js with only the parts named (called again, more are added) and prints each part's markup to
paste. --demo also writes components.html to try them. The parts use <dialog>, popover, <details name>, :has() and scroll snapping: keyboard,
focus and Esc come from the browser. They read the kit's variables (--brand, --line, --card, --ink, --r) and have fallbacks for any project.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
BASE = ":where(:root){--brand:#2f5d50;--on-brand:#fff;--ink:#1c2421;--muted:#5d6570;--line:#dfe3e1;--card:#fff;--bg:#f7f8f7;--ok:#1f7a4d;--bad:#b3261e;--r:14px}\n.c-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}"
# name: (what for, markup, css, js)
PARTS: dict[str, tuple[str, str, str, str]] = {
    "dialog": ("a question or a form above the page", """<button type="button" class="btn" data-open="ask">Delete</button>
<dialog id="ask" class="c-dialog" aria-labelledby="ask-t"><form method="dialog"><h2 id="ask-t">Delete "Order 1024"?</h2><p>It can be brought back for 30 days.</p><div class="c-acts"><button class="btn ghost" value="no" autofocus>Keep it</button><button class="btn" value="yes">Delete</button></div></form></dialog>""",
               """.c-dialog{width:min(440px,100% - 32px);padding:24px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--ink);overscroll-behavior:contain;opacity:0;translate:0 12px;transition:opacity .2s,translate .2s,display .2s allow-discrete,overlay .2s allow-discrete}
.c-dialog[open]{opacity:1;translate:0}@starting-style{.c-dialog[open]{opacity:0;translate:0 12px}}.c-dialog::backdrop{background:#0008;overflow:hidden;overscroll-behavior:contain}.c-dialog h2{margin:0 0 8px;font-size:1.25rem}.c-acts{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:10px;margin-top:20px}""",
               """// dialog: data-open="id" opens it; the "close" event has dialog.returnValue ("yes" / "no" / "" for Esc)
document.addEventListener("click", e => { const b = e.target.closest("[data-open]"); if (b) { const d = document.getElementById(b.dataset.open); d.returnValue = ""; d.showModal(); } });"""),
    "drawer": ("a panel from the side: menu, filters, details", """<button type="button" class="btn ghost" data-open="side">Filters</button>
<dialog id="side" class="c-drawer" closedby="any" aria-label="Filters"><form method="dialog"><button class="btn ghost" aria-label="Close">×</button></form><p>Content</p></dialog>""",
               ".c-drawer{width:min(400px,92vw);height:100dvh;max-height:none;margin:0 0 0 auto;padding:20px;border:0;background:var(--card);color:var(--ink);overscroll-behavior:contain;translate:100% 0;transition:translate .25s cubic-bezier(.2,.8,.2,1),display .25s allow-discrete,overlay .25s allow-discrete}.c-drawer[open]{translate:0}@starting-style{.c-drawer[open]{translate:100% 0}}.c-drawer::backdrop{background:#0007}.c-drawer>form{display:flex;justify-content:flex-end}", "USES dialog"),
    "menu": ("a short list of actions at a button", """<div class="c-menu"><button type="button" class="btn ghost" popovertarget="m1">Actions</button><ul id="m1" popover><li><button type="button">Rename</button></li><li><button type="button">Copy</button></li><li><a href="#">Open</a></li></ul></div>""",
             ".c-menu{display:inline-block;position:relative}.c-menu [popover]{position:fixed;inset:auto;min-width:190px;margin:6px 0;padding:6px;border:1px solid var(--line);border-radius:12px;background:var(--card);color:var(--ink);box-shadow:0 12px 32px #0002;list-style:none}.c-menu li>*{display:flex;align-items:center;width:100%;min-height:40px;padding:0 12px;border:0;border-radius:8px;background:none;color:inherit;font:inherit;text-align:start;text-decoration:none;cursor:pointer}.c-menu li>:hover,.c-menu li>:focus-visible{background:color-mix(in srgb,var(--brand) 12%,transparent)}",
             """// menu: placed under its button (kept inside the window); arrow keys move, a choice closes it
document.querySelectorAll(".c-menu [popover]").forEach(m => {
  const b = m.parentElement.querySelector("[popovertarget]"), items = () => [...m.querySelectorAll("a,button")];
  m.addEventListener("toggle", e => { if (e.newState !== "open") return; const r = b.getBoundingClientRect(), h = m.offsetHeight; m.style.left = Math.max(8, Math.min(r.left, innerWidth - m.offsetWidth - 8)) + "px"; m.style.top = (r.bottom + h + 12 > innerHeight && r.top > h ? r.top - h - 12 : r.bottom) + "px"; items()[0]?.focus(); });
  m.addEventListener("keydown", e => { const d = { ArrowDown: 1, ArrowUp: -1 }[e.key]; if (d) { e.preventDefault(); const l = items(); l[(l.indexOf(document.activeElement) + d + l.length) % l.length].focus(); } });
  m.addEventListener("click", e => { if (e.target.closest("a,button")) m.hidePopover(); }); addEventListener("scroll", () => m.matches(":popover-open") && m.hidePopover(), { passive: true });
});"""),
    "tooltip": ("one line that explains an icon button", """<span class="c-tip"><button type="button" class="btn ghost" aria-describedby="t1">?</button><span id="t1" role="tooltip">Opens the help</span></span>""",
                ".c-tip{position:relative;display:inline-block}.c-tip [role=tooltip]{position:absolute;bottom:calc(100% + 6px);left:50%;z-index:30;width:max-content;max-width:240px;padding:6px 10px;border-radius:8px;background:var(--ink);color:var(--bg);font-size:.85rem;translate:-50%;opacity:0;visibility:hidden;transition:opacity .15s .2s}.c-tip:hover [role=tooltip],.c-tip:focus-within [role=tooltip]{opacity:1;visibility:visible}", """// tooltip: Esc hides it
document.addEventListener("keydown", e => { if (e.key === "Escape") document.activeElement?.closest?.(".c-tip")?.querySelector("button,a")?.blur(); });"""),
    "tabs": ("two to five views of the same thing", """<div class="c-tabs"><div role="tablist" aria-label="Product"><button role="tab" id="t-a" aria-controls="p-a" aria-selected="true">About</button><button role="tab" id="t-b" aria-controls="p-b">Size</button><button role="tab" id="t-c" aria-controls="p-c">Delivery</button></div><div role="tabpanel" id="p-a" aria-labelledby="t-a" tabindex="0">About</div><div role="tabpanel" id="p-b" aria-labelledby="t-b" tabindex="0" hidden>Size</div><div role="tabpanel" id="p-c" aria-labelledby="t-c" tabindex="0" hidden>Delivery</div></div>""",
             ".c-tabs [role=tablist]{display:flex;gap:4px;overflow-x:auto;border-bottom:1px solid var(--line)}.c-tabs [role=tab]{min-height:44px;padding:0 16px;border:0;border-bottom:3px solid transparent;background:none;color:var(--muted);font:inherit;white-space:nowrap;cursor:pointer}.c-tabs [aria-selected=true]{border-color:var(--brand);color:var(--ink);font-weight:600}.c-tabs [role=tabpanel]{padding:20px 0}.c-tabs [hidden]{display:none}",
             """// tabs: click or arrow keys; the open tab stands in the address (#p-b)
document.querySelectorAll(".c-tabs").forEach(box => {
  const tabs = [...box.querySelectorAll("[role=tab]")], open = (t, focus, keep) => { tabs.forEach(x => { const on = x === t; x.setAttribute("aria-selected", on); x.tabIndex = on ? 0 : -1; document.getElementById(x.getAttribute("aria-controls")).hidden = !on; }); if (focus) t.focus(); if (keep) history.replaceState(null, "", "#" + t.getAttribute("aria-controls")); };
  tabs.forEach((t, i) => { t.addEventListener("click", () => open(t, false, true)); t.addEventListener("keydown", e => { const n = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[e.key]; if (n != null) { e.preventDefault(); open(tabs[(n + tabs.length) % tabs.length], true, true); } }); });
  open(tabs.find(t => "#" + t.getAttribute("aria-controls") === location.hash) || tabs.find(t => t.getAttribute("aria-selected") === "true") || tabs[0]);
});"""),
    "accordion": ("questions of which one is open at a time", """<div class="c-acc"><details name="faq" open><summary>First question</summary><p>Answer</p></details><details name="faq"><summary>Second question</summary><p>Answer</p></details></div>""",
                  ".c-acc details{border-bottom:1px solid var(--line)}.c-acc summary{display:flex;justify-content:space-between;align-items:center;min-height:52px;font-weight:600;cursor:pointer;list-style:none}.c-acc summary::-webkit-details-marker{display:none}.c-acc summary::after{content:\"\";width:9px;height:9px;margin:0 6px;border:solid currentColor;border-width:0 2px 2px 0;rotate:45deg;transition:rotate .2s}.c-acc [open] summary::after{rotate:225deg}.c-acc p{margin:0 0 16px}", ""),
    "combobox": ("choosing from a long list by typing (city, product, person)", """<div class="c-combo" data-options='["Adana","Ankara","Antalya","Bursa","İstanbul","İzmir"]'><label for="city">City</label><input id="city" name="city" role="combobox" aria-expanded="false" aria-autocomplete="list" aria-controls="city-l" autocomplete="off"><ul id="city-l" role="listbox" aria-label="City" hidden></ul></div>""",
                 ".c-combo{position:relative}.c-combo ul{position:absolute;z-index:30;left:0;right:0;max-height:260px;margin:4px 0 0;padding:6px;overflow:auto;border:1px solid var(--line);border-radius:12px;background:var(--card);box-shadow:0 12px 32px #0002;list-style:none}.c-combo [hidden]{display:none}.c-combo li{min-height:40px;padding:8px 12px;border-radius:8px;cursor:pointer}.c-combo li[aria-selected=true]{background:color-mix(in srgb,var(--brand) 14%,transparent)}",
                 """// combobox: data-options holds the list, or data-url an address answering ["..."] for ?q=
document.querySelectorAll(".c-combo").forEach(box => {
  const i = box.querySelector("input"), ul = box.querySelector("ul"), fixed = box.dataset.options ? JSON.parse(box.dataset.options) : null, low = s => s.toLowerCase().normalize("NFD").replace(/\\p{M}/gu, "").replace(/ı/g, "i"); let at = -1, n = 0;
  const close = () => { ul.hidden = true; i.setAttribute("aria-expanded", "false"); i.removeAttribute("aria-activedescendant"); at = -1; };
  const mark = k => { const l = [...ul.children]; if (!l.length) return; at = (k + l.length) % l.length; l.forEach((x, j) => x.setAttribute("aria-selected", j === at)); i.setAttribute("aria-activedescendant", l[at].id); l[at].scrollIntoView({ block: "nearest" }); };
  const take = v => { i.value = v; close(); i.dispatchEvent(new Event("change", { bubbles: true })); };
  const draw = async () => { const me = ++n, q = i.value.trim(); let rows = fixed ? fixed.filter(o => low(o).includes(low(q))) : await fetch(`${box.dataset.url}?q=${encodeURIComponent(q)}`).then(r => r.json()).catch(() => []); if (me !== n) return; rows = rows.slice(0, 50); ul.replaceChildren(...rows.map((o, k) => { const li = document.createElement("li"); li.role = "option"; li.id = `${ul.id}-${k}`; li.textContent = o; li.onmousedown = e => { e.preventDefault(); take(o); }; return li; })); ul.hidden = !rows.length; i.setAttribute("aria-expanded", String(!!rows.length)); at = -1; };
  let t; i.addEventListener("input", () => { clearTimeout(t); t = setTimeout(draw, fixed ? 0 : 200); }); i.addEventListener("focus", draw); i.addEventListener("blur", close);
  i.addEventListener("keydown", async e => { if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); if (ul.hidden) await draw(); mark(e.key === "ArrowDown" ? at + 1 : at < 0 ? -1 : at - 1); } else if (e.key === "Enter" && at > -1) { e.preventDefault(); take(ul.children[at].textContent); } else if (e.key === "Escape" && !ul.hidden) { e.stopPropagation(); close(); } });
});"""),
    "upload": ("files by choosing or dropping, checked before sending, with previews", """<div class="c-up" data-max="5" data-t-big="is larger than 5 MB" data-t-type="is not an allowed kind" data-t-remove="Remove"><label><input type="file" name="files" multiple accept="image/png,image/jpeg,application/pdf"><b>Choose files</b> or drop them here<small>PNG, JPG or PDF, up to 5 MB each</small></label><ul aria-live="polite"></ul></div>""",
               ".c-up label{display:grid;justify-items:center;gap:4px;padding:32px 16px;border:2px dashed var(--line);border-radius:var(--r);text-align:center;cursor:pointer}.c-up label:has(:focus-visible),.c-up label.over{border-color:var(--brand);background:color-mix(in srgb,var(--brand) 6%,transparent)}.c-up input{position:absolute;opacity:0}.c-up small{color:var(--muted)}.c-up ul{display:grid;gap:8px;margin:12px 0 0;padding:0;list-style:none}.c-up li{display:flex;align-items:center;gap:12px}.c-up li img{width:44px;height:44px;border-radius:8px;object-fit:cover}.c-up li span{flex:1;min-width:0;overflow-wrap:anywhere}.c-up li.bad{color:var(--bad)}",
               """// upload: the chosen files stay in the input itself, so the form sends them as usual; the server checks size and kind again
document.querySelectorAll(".c-up").forEach(box => {
  const i = box.querySelector("input"), l = box.querySelector("label"), ul = box.querySelector("ul"), ok = i.accept.split(",").map(s => s.trim()).filter(Boolean); let kept = [];
  const fits = f => !ok.length || ok.some(a => a.startsWith(".") ? f.name.toLowerCase().endsWith(a) : a.endsWith("/*") ? f.type.startsWith(a.slice(0, -1)) : f.type === a);
  const draw = bad => { const dt = new DataTransfer(); kept.forEach(f => dt.items.add(f)); i.files = dt.files; ul.replaceChildren(...kept.map(f => { const li = document.createElement("li"), s = document.createElement("span"), b = document.createElement("button"); if (f.type.startsWith("image/")) { const m = new Image(); m.src = URL.createObjectURL(f); m.alt = ""; m.onload = () => URL.revokeObjectURL(m.src); li.append(m); } s.textContent = `${f.name} (${(f.size / 1048576).toFixed(1)} MB)`; b.type = "button"; b.className = "btn ghost"; b.textContent = box.dataset.tRemove; b.onclick = () => { kept = kept.filter(x => x !== f); draw([]); }; li.append(s, b); return li; }), ...bad.map(t => Object.assign(document.createElement("li"), { className: "bad", textContent: t }))); };
  const add = files => { const bad = []; [...files].forEach(f => { if (!fits(f)) bad.push(`${f.name} ${box.dataset.tType}`); else if (f.size > box.dataset.max * 1048576) bad.push(`${f.name} ${box.dataset.tBig}`); else if (!kept.some(k => k.name === f.name && k.size === f.size)) kept = i.multiple ? [...kept, f] : [f]; }); draw(bad); };
  i.addEventListener("change", () => add(i.files)); ["dragover", "dragleave", "drop"].forEach(n => l.addEventListener(n, e => { e.preventDefault(); l.classList.toggle("over", n === "dragover"); if (n === "drop") add(e.dataTransfer.files); }));
});"""),
    "daterange": ("arrival and departure, from and to", """<fieldset class="c-range"><legend>Stay</legend><label>Arrival <input type="date" name="from" required></label><label>Departure <input type="date" name="to" required></label><output data-one="night" data-many="nights"></output></fieldset>""",
                  ".c-range{display:grid;gap:12px;align-items:end;margin:0;padding:0;border:0;grid-template-columns:repeat(auto-fit,minmax(150px,1fr))}.c-range legend{padding:0 0 8px;font-weight:600}.c-range output{min-height:44px;align-content:center;color:var(--muted)}",
                  """// date range: nothing before today, the second date after the first, nights counted
document.querySelectorAll(".c-range").forEach(r => { const [a, b] = r.querySelectorAll("input"), o = r.querySelector("output"), iso = d => new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10); a.min = iso(new Date()); const run = () => { if (a.value) { const n = new Date(a.value + "T12:00"); n.setDate(n.getDate() + 1); b.min = iso(n); if (b.value && b.value < b.min) b.value = b.min; } const k = a.value && b.value ? Math.round((new Date(b.value) - new Date(a.value)) / 864e5) : 0; o.textContent = k > 0 ? `${k} ${k === 1 ? o.dataset.one : o.dataset.many}` : ""; }; r.addEventListener("change", run); run(); });"""),
    "carousel": ("pictures or cards that slide by finger, wheel or buttons", """<section class="c-car" aria-roledescription="carousel" aria-label="Pictures"><div class="c-track" tabindex="0"><div>1</div><div>2</div><div>3</div><div>4</div></div><p><button type="button" class="btn ghost" data-go="-1" aria-label="Previous">‹</button><button type="button" class="btn ghost" data-go="1" aria-label="Next">›</button></p></section>""",
                 ".c-track{display:grid;grid-auto-flow:column;grid-auto-columns:min(320px,82%);gap:16px;overflow-x:auto;overscroll-behavior-x:contain;scroll-snap-type:x mandatory;scrollbar-width:none}.c-track>*{scroll-snap-align:start;min-height:180px;border-radius:var(--r);background:var(--card);border:1px solid var(--line)}.c-car p{display:flex;gap:8px;margin:12px 0 0}.c-car .btn{min-width:44px}@media(prefers-reduced-motion:no-preference){.c-track{scroll-behavior:smooth}}",
                 """// carousel: the buttons move by one card and rest at the ends; it never moves by itself
document.querySelectorAll(".c-car").forEach(c => { const t = c.querySelector(".c-track"), b = [...c.querySelectorAll("[data-go]")], run = () => { b[0].disabled = t.scrollLeft < 4; b[1].disabled = t.scrollLeft + t.clientWidth > t.scrollWidth - 4; }; b.forEach(x => x.addEventListener("click", () => t.scrollBy({ left: x.dataset.go * (t.children[1].offsetLeft - t.children[0].offsetLeft) }))); t.addEventListener("scroll", run, { passive: true }); addEventListener("resize", run); run(); });"""),
    "lightbox": ("a picture list whose pictures open large", """<div class="c-light"><a href="images/hero.svg"><img src="images/hero.svg" alt="What it shows" width="300" height="200" loading="lazy"></a></div>""",
                 ".c-light{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(min(200px,100%),1fr))}.c-light img{width:100%;aspect-ratio:4/3;object-fit:cover;border-radius:var(--r)}.c-big{max-width:96vw;max-height:94dvh;padding:0;border:0;background:none;color:#fff;overflow:visible}.c-big::backdrop{background:#000d}.c-big img{max-width:96vw;max-height:84dvh}.c-big p{display:flex;gap:12px;align-items:center;justify-content:space-between}",
                 """// lightbox: arrow keys go on, Esc or a click beside the picture closes
document.querySelectorAll(".c-light").forEach(g => g.addEventListener("click", e => { const a = e.target.closest("a"); if (!a) return; e.preventDefault(); const all = [...g.querySelectorAll("a")]; let k = all.indexOf(a); const d = document.createElement("dialog"), m = new Image(), p = document.createElement("p"), t = document.createElement("span"), x = document.createElement("button"); d.className = "c-big"; x.className = "btn"; x.textContent = "×"; x.ariaLabel = "Close"; x.onclick = () => d.close(); const show = n => { k = (n + all.length) % all.length; m.src = all[k].href; m.alt = t.textContent = all[k].querySelector("img").alt; }; p.append(t, x); d.append(m, p); d.onkeydown = v => { if (v.key === "ArrowRight") show(k + 1); if (v.key === "ArrowLeft") show(k - 1); }; d.onclick = v => v.target === d && d.close(); d.onclose = () => d.remove(); document.body.append(d); show(k); d.showModal(); }));"""),
    "stepper": ("a long form in steps; what was typed stays, back works", """<form class="c-steps" data-t="Step"><ol aria-hidden="true"></ol><fieldset><legend>You</legend><label>Name <input name="name" autocomplete="name" required></label></fieldset><fieldset><legend>Address</legend><label>City <input name="town" autocomplete="address-level2" required></label></fieldset><fieldset><legend>Check</legend><p>Look it over, then send.</p></fieldset><p class="c-acts"><button type="button" class="btn ghost" data-back>Back</button><button type="submit" class="btn" data-next="Next" data-send="Send">Next</button></p></form>""",
                ".c-steps ol{display:flex;gap:6px;margin:0 0 20px;padding:0;list-style:none}.c-steps li{flex:1;height:5px;border-radius:3px;background:var(--line)}.c-steps li.on{background:var(--brand)}.c-steps fieldset{margin:0;padding:0;border:0}.c-steps legend{padding:0 0 12px;font-size:1.25rem;font-weight:700}.c-acts{display:flex;justify-content:flex-end;gap:10px}",
                """// steps: each step is checked before the next opens; the answers are kept in this tab until sent
document.querySelectorAll(".c-steps").forEach(f => { const s = [...f.querySelectorAll("fieldset")], ol = f.querySelector("ol"), back = f.querySelector("[data-back]"), next = f.querySelector("[data-next]"), KEY = "steps:" + location.pathname; let k = 0; ol.append(...s.map(() => document.createElement("li"))); try { Object.entries(JSON.parse(sessionStorage.getItem(KEY)) || {}).forEach(([n, v]) => { const e = f.elements[n]; if (e && e.type !== "password" && e.type !== "file") e.value = v; }); } catch { /* nothing kept */ }
  const show = (n, focus) => { k = n; s.forEach((x, i) => { x.hidden = i !== k; x.style.display = i === k ? "" : "none"; }); [...ol.children].forEach((l, i) => l.classList.toggle("on", i <= k)); back.hidden = !k; next.textContent = k === s.length - 1 ? next.dataset.send : next.dataset.next; if (focus) { s[k].tabIndex = -1; s[k].focus(); } };
  f.noValidate = true; back.onclick = () => show(k - 1, true); f.addEventListener("input", () => { const o = {}; new FormData(f).forEach((v, n) => { if (typeof v === "string" && f.elements[n]?.type !== "password") o[n] = v; }); sessionStorage.setItem(KEY, JSON.stringify(o)); });
  f.addEventListener("submit", e => { const bad = [...s[k].querySelectorAll("input,select,textarea")].find(i => !i.checkValidity()); if (bad) { e.preventDefault(); bad.reportValidity(); } else if (k < s.length - 1) { e.preventDefault(); show(k + 1, true); } else sessionStorage.removeItem(KEY); }); show(0); });"""),
    "rating": ("one to five, as real radio buttons", """<fieldset class="c-rate"><legend>Your rating</legend><label><input type="radio" name="r" value="1"><span class="c-sr">1</span></label><label><input type="radio" name="r" value="2"><span class="c-sr">2</span></label><label><input type="radio" name="r" value="3"><span class="c-sr">3</span></label><label><input type="radio" name="r" value="4"><span class="c-sr">4</span></label><label><input type="radio" name="r" value="5"><span class="c-sr">5</span></label></fieldset>""",
               ".c-rate{display:flex;margin:0;padding:0;border:0}.c-rate label{position:relative;width:44px;height:44px;margin:0;cursor:pointer}.c-rate label::before{content:\"★\";font-size:32px;line-height:44px;color:var(--brand)}.c-rate label:has(~label :checked)::before,.c-rate label:has(:checked)::before{color:var(--brand)}.c-rate:not(:has(:checked)) label::before,.c-rate label:has(:checked)~label::before{color:var(--line)}.c-rate input{position:absolute;inset:0;opacity:0}.c-rate label:has(:focus-visible){outline:3px solid color-mix(in srgb,var(--brand) 40%,transparent);border-radius:8px}", ""),
    "code": ("the six digits of a sign-in mail or message", """<div class="c-code"><label for="otp">Code from the message</label><input id="otp" name="code" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9]{6}" maxlength="6" required></div>""",
             ".c-code input{width:9.5ch;padding:10px 12px;border:1px solid var(--line);border-radius:12px;background:var(--card);color:inherit;font:600 1.8rem/1.2 ui-monospace,monospace;letter-spacing:.35ch}", """// code: digits only, a pasted "123 456" fits, the form goes when it is full
document.querySelectorAll(".c-code input").forEach(i => i.addEventListener("input", () => { i.value = i.value.replace(/\\D/g, "").slice(0, 6); if (i.value.length === 6) i.form?.requestSubmit(); }));"""),
    "search": ("command palette: Ctrl K, every page and action by typing", """<button type="button" class="btn ghost" data-open="cmd">Search <kbd>Ctrl K</kbd></button>
<dialog id="cmd" class="c-cmd" closedby="any" aria-label="Search"><input type="search" placeholder="Search pages and actions" aria-label="Search"><ul><li><a href="index.html">Home</a></li><li><a href="contact.html">Contact</a></li></ul><p hidden>Nothing found</p></dialog>""",
               ".c-cmd{width:min(560px,100% - 32px);margin-top:12vh;padding:0;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--ink)}.c-cmd::backdrop{background:#0007}.c-cmd input{width:100%;min-height:56px;padding:0 20px;border:0;border-bottom:1px solid var(--line);background:none;color:inherit;font:inherit;font-size:1.1rem;outline:0;box-shadow:inset 0 -1px var(--line)}.c-cmd input:focus-visible{box-shadow:inset 0 -3px var(--brand)}.c-cmd ul{max-height:50vh;margin:0;padding:8px;overflow:auto;list-style:none}.c-cmd a{display:block;padding:10px 12px;border-radius:8px;color:inherit;text-decoration:none}.c-cmd a:focus-visible{outline:2px solid var(--brand);outline-offset:-2px}.c-cmd a:hover,.c-cmd a:focus{background:color-mix(in srgb,var(--brand) 14%,transparent)}.c-cmd p{padding:0 20px 16px}kbd{padding:2px 6px;border:1px solid var(--line);border-radius:6px;font:.8em ui-monospace,monospace}",
               """// command palette
document.querySelectorAll(".c-cmd").forEach(d => { const i = d.querySelector("input"), li = [...d.querySelectorAll("li")], seen = () => li.filter(x => !x.hidden).map(x => x.firstElementChild), run = () => { const q = i.value.trim().toLocaleLowerCase(); li.forEach(x => { x.hidden = !x.textContent.toLocaleLowerCase().includes(q); }); d.querySelector("p").hidden = seen().length > 0; }; i.addEventListener("input", run); d.addEventListener("close", () => { i.value = ""; run(); }); addEventListener("keydown", e => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); d.open ? d.close() : d.showModal(); } }); d.addEventListener("keydown", e => { const l = seen(), at = l.indexOf(document.activeElement); if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); (e.key === "ArrowUp" && at < 1 ? i : l[Math.min(l.length - 1, at + (e.key === "ArrowDown" ? 1 : -1))])?.focus(); } else if (e.key === "Enter" && at < 0) l[0]?.click(); }); });""" + " USES dialog"),
    "consent": ("cookie choice: refusing is as easy as accepting; nothing loads before", """<section class="c-consent" aria-label="Cookies" hidden><p>We would like to count visits. Nothing is loaded until you choose. <a href="privacy.html">More</a></p><div><button type="button" class="btn ghost" data-consent="no">Refuse</button><button type="button" class="btn ghost" data-consent="yes">Accept</button></div></section>
<!-- a script that needs consent: <script type="text/plain" data-needs-consent src="..."></script>   a link to choose again: <a href="#" data-consent-again> -->""",
                ".c-consent{position:fixed;z-index:60;inset:auto 16px 16px;display:flex;flex-wrap:wrap;gap:12px 24px;align-items:center;justify-content:space-between;max-width:880px;margin-inline:auto;padding:16px 20px;border:1px solid var(--line);border-radius:var(--r);background:var(--card);color:var(--ink);box-shadow:0 12px 40px #0003}.c-consent[hidden]{display:none}.c-consent p{flex:1 1 280px;margin:0}.c-consent div{display:flex;gap:10px}",
                """// consent: kept for this browser; scripts marked data-needs-consent run only after "yes"
document.querySelectorAll(".c-consent").forEach(b => { const run = () => document.querySelectorAll("script[data-needs-consent]").forEach(s => { const n = document.createElement("script"); [...s.attributes].forEach(a => { if (!["type", "data-needs-consent"].includes(a.name)) n.setAttribute(a.name, a.value); }); n.textContent = s.textContent; s.replaceWith(n); }), was = localStorage.getItem("consent"); if (was === "yes") run(); b.hidden = !!was; b.addEventListener("click", e => { const v = e.target.dataset?.consent; if (!v) return; localStorage.setItem("consent", v); b.hidden = true; if (v === "yes") run(); }); document.addEventListener("click", e => { if (e.target.closest("[data-consent-again]")) { e.preventDefault(); b.hidden = false; } }); });"""),
    "progress": ("how far something is, and a ring for waiting", """<div class="c-prog"><label for="pr">Uploading</label><progress id="pr" max="100" value="40">40%</progress></div><span class="c-ring" role="status"><span class="c-sr">Loading</span></span>""",
                 ".c-prog progress{appearance:none;display:block;width:100%;height:8px;margin-top:6px;border:0;border-radius:99px;background:var(--line);overflow:hidden}.c-prog ::-webkit-progress-bar{background:var(--line)}.c-prog ::-webkit-progress-value{border-radius:99px;background:var(--brand);transition:width .3s}.c-prog ::-moz-progress-bar{background:var(--brand)}.c-ring{display:inline-block;width:28px;height:28px;border:3px solid var(--line);border-top-color:var(--brand);border-radius:50%;animation:c-spin .8s linear infinite}@keyframes c-spin{to{rotate:1turn}}", ""),
    "copy": ("a value with a copy button", """<span class="c-copy"><code>npm install kovan</code><button type="button" class="btn ghost" data-copy data-done="Copied">Copy</button></span>""",
             ".c-copy{display:inline-flex;align-items:center;gap:8px;max-width:100%;padding:4px 4px 4px 14px;border:1px solid var(--line);border-radius:12px;background:var(--card)}.c-copy code{overflow-x:auto;white-space:nowrap}", """// copy
document.addEventListener("click", async e => { const b = e.target.closest("[data-copy]"); if (!b) return; const t = b.textContent; try { await navigator.clipboard.writeText(b.parentElement.querySelector("code").textContent); b.textContent = b.dataset.done; } catch { getSelection().selectAllChildren(b.parentElement.querySelector("code")); } setTimeout(() => { b.textContent = t; }, 1500); });"""),
    "reveal": ("sections that come in once while scrolling (never hides content without support)", """<div class="c-in">Content</div>""",
               "@media(prefers-reduced-motion:no-preference){@supports(animation-timeline:view()){.c-in{animation:c-in linear both;animation-timeline:view();animation-range:entry 0% entry 45%}@keyframes c-in{from{opacity:0;translate:0 24px}}}}", ""),
    "countdown": ("time left to a real date", """<p class="c-down" data-to="2027-06-01T19:00:00+03:00" data-labels="days,hours,minutes" data-over="It has begun"></p>""",
                  ".c-down{display:flex;gap:20px;font-variant-numeric:tabular-nums}.c-down span{display:grid;justify-items:center;color:var(--muted)}.c-down b{font-size:2.4rem;line-height:1;color:var(--ink)}", """// countdown
document.querySelectorAll(".c-down").forEach(p => { const names = p.dataset.labels.split(","), run = () => { const m = Math.floor((new Date(p.dataset.to) - Date.now()) / 6e4); if (m <= 0) { p.textContent = p.dataset.over; return; } p.replaceChildren(...[Math.floor(m / 1440), Math.floor(m / 60) % 24, m % 60].map((v, i) => { const s = document.createElement("span"), b = document.createElement("b"); b.textContent = v; s.append(b, names[i]); return s; })); setTimeout(run, 6e4 - Date.now() % 6e4); }; run(); });"""),
    "scrolltop": ("back to the top on long pages", """<a class="c-top btn ghost" href="#" aria-label="Back to top">↑</a>""", ".c-top{position:fixed;right:16px;bottom:16px;z-index:20;min-width:44px;opacity:0;visibility:hidden;transition:opacity .2s,visibility .2s}.c-top.on{opacity:1;visibility:visible}", """// back to top
document.querySelectorAll(".c-top").forEach(a => { const run = () => a.classList.toggle("on", scrollY > innerHeight * 1.5); addEventListener("scroll", run, { passive: true }); run(); });"""),
}


def add(root: Path, names: list[str], demo: bool) -> int:
    css, js = root / "css" / "components.css", root / "js" / "components.js"
    have = set(re.findall(r"/\* part: ([\w-]+) \*/", css.read_text(encoding="utf-8"))) if css.is_file() else set()
    need = list(dict.fromkeys([*[d for n in names for d in re.findall(r"USES ([\w-]+)", PARTS[n][3])], *names]))
    css.parent.mkdir(parents=True, exist_ok=True)
    js.parent.mkdir(parents=True, exist_ok=True)
    old_css = css.read_text(encoding="utf-8") if css.is_file() else BASE + "\n"
    old_js = js.read_text(encoding="utf-8") if js.is_file() else "// Parts from web-design/component; load with <script src=\"js/components.js\" defer></script>\n"
    for n in need:
        if n in have:
            continue
        _w, _m, c, j = PARTS[n]
        old_css += f"\n/* part: {n} */\n{c}\n"
        if code := re.sub(r" ?USES [\w-]+$", "", j).strip():
            old_js += "\n" + code + "\n"
    if "prefers-reduced-motion:reduce" not in old_css:
        old_css += "\n@media(prefers-reduced-motion:reduce){[class^=c-],[class*=' c-']{transition:none!important}}\n"
    css.write_text(old_css, encoding="utf-8")
    js.write_text(old_js, encoding="utf-8")
    print(f"css/components.css and js/components.js: {', '.join(dict.fromkeys([*sorted(have), *need]))}")
    print('link them: <link rel="stylesheet" href="css/components.css"> after your own sheet, <script src="js/components.js" defer></script>\n')
    if demo:
        body = "\n".join(f"<h2>{n}</h2>\n{PARTS[n][1]}" for n in names)
        base = '<link rel="stylesheet" href="css/style.css">' if (root / "css/style.css").is_file() else "<style>.btn{min-height:44px;padding:0 16px;border:1px solid #ccc;border-radius:10px;background:var(--brand);color:#fff;font:inherit}.btn.ghost{background:none;color:inherit}body{font:16px/1.6 system-ui}</style>"
        (root / "components.html").write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Parts</title>{base}<link rel="stylesheet" href="css/components.css"><script src="js/components.js" defer></script></head><body><main style="max-width:760px;margin:auto;padding:24px"><h1>Parts</h1>{body}</main></body></html>\n', encoding="utf-8")
        print("components.html shows them\n")
    for n in names:
        print(f"--- {n}: {PARTS[n][0]}\n{PARTS[n][1]}\n")
    return 0


def main(argv: list[str]) -> int:
    if not argv or argv[0].startswith("-"):
        print(__doc__)
        return 2
    if argv[0] == "list":
        print("\n".join(f"{n:10} {p[0]}" for n, p in PARTS.items()))
        return 0
    names = list(PARTS) if len(argv) > 1 and argv[1] == "all" else [x.strip() for x in (argv[1] if len(argv) > 1 else "").split(",") if x.strip()]
    if bad := [n for n in names if n not in PARTS]:
        print(f"no part {', '.join(bad)}; there are: {', '.join(PARTS)}")
        return 2
    if argv[0] == "show" and names:
        for n in names:
            print("\n\n".join(x for x in PARTS[n] if x))
        return 0
    if not names or not Path(argv[0]).is_dir():
        print(__doc__)
        return 2
    return add(Path(argv[0]), names, "--demo" in argv)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
