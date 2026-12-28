// The panel's working parts, drawn from window.DATA (js/data.js): figures, chart, lists, record, board, calendar, inbox, questions.
// Everything typed by people is written with textContent, so a name can never become markup.
(() => {
  const D = window.DATA, W = D.words, $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const lang = document.documentElement.lang || "en", el = (tag, o = {}, ...kids) => { const e = Object.assign(document.createElement(tag), o); e.append(...kids.filter(k => k != null)); return e; };
  const money = n => new Intl.NumberFormat(lang, { style: "currency", currency: D.currency, maximumFractionDigits: 0 }).format(n), num = n => new Intl.NumberFormat(lang).format(n);
  const day = s => new Intl.DateTimeFormat(lang, { day: "numeric", month: "short", year: "numeric" }).format(new Date(s + "T12:00"));
  const show = (c, v) => c.kind === "money" ? money(v) : c.kind === "number" ? num(v) : c.kind === "date" ? day(v) : c.kind === "state" ? el("span", { className: "st " + v, textContent: D.states[v] || v }) : String(v ?? "");

  // a question before something that cannot be taken back; resolves true or false
  const ask = (text) => new Promise(done => {
    const d = el("dialog", {}, el("form", { method: "dialog" }, el("h2", { textContent: text }), el("div", { className: "acts" }, el("button", { className: "btn ghost", value: "no", textContent: W.cancel, autofocus: true }), el("button", { className: "btn bad", value: "yes", textContent: W.yes }))));
    d.setAttribute("aria-label", text); d.addEventListener("close", () => { done(d.returnValue === "yes"); d.remove(); }); document.body.append(d); d.showModal();
  });
  $$("[data-ask]").forEach(b => b.addEventListener("click", async () => { if (await ask(b.dataset.ask)) b.dispatchEvent(new CustomEvent("confirmed", { bubbles: true })); }));

  $$("[data-kpis]").forEach(box => box.append(...D.kpis.map(k => {
    const d = k.was ? Math.round((k.value - k.was) / k.was * 100) : 0;
    return el("div", { className: "kpi" }, el("span", { textContent: k.label }), el("b", { textContent: k.money ? money(k.value) : num(k.value) }), el("em", { className: d > 0 ? "up" : d < 0 ? "down" : "", textContent: `${d > 0 ? "+" : ""}${d}%` }));
  })));
  $$("[data-today]").forEach(ul => ul.append(...D.today.map(t => el("li", {}, el("a", { href: t.href, textContent: t.text })))));
  $$("[data-log]").forEach(ol => ol.append(...D.log.map(l => el("li", {}, el("time", { textContent: l.at }), el("b", { textContent: l.who + " " }), l.text))));

  // line chart: values can be read with the pointer or the arrow keys
  $$("[data-chart]").forEach(box => {
    const NS = "http://www.w3.org/2000/svg", s = (t, a) => { const e = document.createElementNS(NS, t); for (const k in a) e.setAttribute(k, a[k]); return e; };
    const draw = days => {
      const v = D.series.slice(-days), max = Math.ceil(Math.max(...v) / 20) * 20 || 1, w = Math.max(280, box.clientWidth - 32), h = 240, L = 36, B = 22;
      const x = i => L + i * (w - L) / Math.max(1, v.length - 1), y = n => (h - B) * (1 - n / max);
      const svg = s("svg", { viewBox: `0 0 ${w} ${h}`, role: "img", tabindex: 0, "aria-label": `${$("[data-chart-title]")?.textContent || ""}: ${v[0]} - ${v.at(-1)}` });
      for (let i = 0; i <= 4; i++) { const n = max * i / 4; svg.append(s("line", { x1: L, x2: w, y1: y(n), y2: y(n), stroke: "var(--line)" })); const t = s("text", { x: 0, y: y(n) + 4 }); t.textContent = num(n); svg.append(t); }
      const line = v.map((n, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(n).toFixed(1)}`).join("");
      svg.append(s("path", { d: `${line}L${x(v.length - 1)} ${h - B}L${L} ${h - B}Z`, fill: "var(--brand)", opacity: .1 }), s("path", { d: line, fill: "none", stroke: "var(--brand)", "stroke-width": 2, "stroke-linejoin": "round" }));
      const dot = s("circle", { r: 4, fill: "var(--brand)", stroke: "var(--card)", "stroke-width": 2, visibility: "hidden" }), tip = el("div", { className: "tip", hidden: true }); svg.append(dot);
      let at = v.length - 1;
      const point = i => { at = Math.min(v.length - 1, Math.max(0, i)); const d = new Date(); d.setDate(d.getDate() - (v.length - 1 - at)); dot.setAttribute("cx", x(at)); dot.setAttribute("cy", y(v[at])); dot.setAttribute("visibility", "visible"); tip.hidden = false; tip.textContent = `${new Intl.DateTimeFormat(lang, { day: "numeric", month: "short" }).format(d)}: ${num(v[at])}`; tip.style.left = Math.min(w - 40, Math.max(60, x(at) + 16)) + "px"; tip.style.top = y(v[at]) + 16 + "px"; };
      svg.addEventListener("pointermove", e => { const r = svg.getBoundingClientRect(); point(Math.round(((e.clientX - r.left) * w / r.width - L) / (w - L) * (v.length - 1))); });
      svg.addEventListener("pointerleave", () => { tip.hidden = true; dot.setAttribute("visibility", "hidden"); });
      svg.addEventListener("keydown", e => { const k = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (k) { e.preventDefault(); point(at + k); } });
      box.replaceChildren(svg, tip);
    };
    const radios = $$("input[name=p]", box.parentElement); radios.forEach(r => r.addEventListener("change", () => draw(+r.value)));
    const days = () => +(radios.find(r => r.checked)?.value || 30); draw(days()); let t; addEventListener("resize", () => { clearTimeout(t); t = setTimeout(() => draw(days()), 150); });
  });

  // side sheet with the fields of a row; unsaved changes are asked about before closing
  const sheet = (list, row, saved) => {
    const f = el("form", { noValidate: true }, el("h2", { textContent: row.name || "" })); let dirty = false;
    list.columns.filter(c => c.key !== "id").forEach(c => {
      const id = "e-" + c.key, i = c.kind === "state" ? el("select", { id }, ...Object.entries(D.states).map(([k, v]) => el("option", { value: k, textContent: v }))) : el("input", { id, type: { money: "number", number: "number", date: "date" }[c.kind] || "text", required: true });
      i.name = c.key; i.value = row[c.key] ?? (c.kind === "state" ? "wait" : ""); f.append(el("div", {}, el("label", { htmlFor: id, textContent: c.label }), i));
    });
    f.append(el("div", { className: "acts" }, el("button", { type: "button", className: "btn ghost", textContent: W.cancel, onclick: () => d.requestClose ? d.requestClose() : d.close() }), el("button", { className: "btn", textContent: W.save })));
    const d = el("dialog", { className: "sheet" }, f); d.setAttribute("aria-label", row.name || W.save);
    f.addEventListener("input", () => { dirty = true; });
    d.addEventListener("cancel", async e => { if (dirty) { e.preventDefault(); if (await ask(W.cancel + "?")) { dirty = false; d.close(); } } });
    f.addEventListener("submit", e => { e.preventDefault(); const bad = $$("input", f).find(i => !i.checkValidity()); if (bad) { bad.setAttribute("aria-invalid", "true"); if (!bad.nextElementSibling) bad.after(el("p", { className: "err", textContent: W.required })); bad.focus(); return; }
      new FormData(f).forEach((v, k) => { const c = list.columns.find(x => x.key === k); row[k] = ["money", "number"].includes(c.kind) ? +v : v; }); dirty = false; d.close(); saved(row); window.toast?.(W.saved); });
    d.addEventListener("close", () => d.remove()); document.body.append(d); d.showModal();
  };

  $$("[data-table]").forEach(box => {
    const list = D.lists[box.dataset.table], SIZE = 25, q = new URLSearchParams(location.search), chosen = new Set();
    let sort = q.get("sort") || "", page = +(q.get("page") || 1), state = q.get("state") || "";
    const search = $("[data-q]", box), chips = $("[data-states]", box), has = list.columns.some(c => c.kind === "state"); search.value = q.get("q") || "";
    if (has) chips.append(...[["", W.all], ...Object.entries(D.states)].map(([k, v]) => el("label", {}, el("input", { type: "radio", name: "state", value: k, checked: k === state, onchange: () => { state = k; page = 1; draw(); } }), v))); else chips.hidden = true;
    const rows = () => {
      const w = search.value.trim().toLocaleLowerCase(lang), key = sort.replace("-", ""), dir = sort[0] === "-" ? -1 : 1;
      const r = list.rows.filter(x => (!state || x.state === state) && (!w || list.columns.some(c => String(c.kind === "state" ? D.states[x.state] : x[c.key]).toLocaleLowerCase(lang).includes(w))));
      return key ? r.sort((a, b) => (typeof a[key] === "number" ? a[key] - b[key] : String(a[key]).localeCompare(String(b[key]), lang)) * dir) : r;
    };
    const draw = () => {
      const all = rows(), pages = Math.max(1, Math.ceil(all.length / SIZE)); page = Math.min(page, pages); const now = all.slice((page - 1) * SIZE, page * SIZE);
      const every = el("input", { type: "checkbox", className: "pick", ariaLabel: `${W.pick}: ${W.all}`, checked: now.length > 0 && now.every(r => chosen.has(r)), onchange: e => { now.forEach(r => e.target.checked ? chosen.add(r) : chosen.delete(r)); draw(); } });
      $("thead", box).replaceChildren(el("tr", {}, el("th", {}, every), ...list.columns.map(c => { const th = el("th", { className: ["money", "number"].includes(c.kind) ? "n" : "" }, el("button", { type: "button", textContent: c.label, ariaLabel: `${W.sort} ${c.label}`, onclick: () => { sort = sort === c.key ? "-" + c.key : c.key; draw(); } })); th.scope = "col"; if (sort.replace("-", "") === c.key) th.ariaSort = sort[0] === "-" ? "descending" : "ascending"; return th; })));
      $("tbody", box).replaceChildren(...now.map(r => el("tr", {}, el("td", {}, el("input", { type: "checkbox", className: "pick", checked: chosen.has(r), ariaLabel: `${W.pick} ${r.name}`, onchange: e => { e.target.checked ? chosen.add(r) : chosen.delete(r); draw(); } })), ...list.columns.map(c => { const td = el("td", { className: ["money", "number"].includes(c.kind) ? "n" : "" }, c.key === "name" ? el("a", { href: D.record ? `${D.record}?id=${r.id}` : "#", textContent: r.name, onclick: e => { if (!D.record || box.dataset.table !== "orders") { e.preventDefault(); sheet(list, r, draw); } } }) : show(c, r[c.key])); td.dataset.l = c.label; return td; }))));
      $("[data-count]", box).textContent = `${num(all.length)} ${W.rows}`; $("[data-empty]", box).hidden = all.length > 0; $(".tw", box).hidden = !all.length;
      $("[data-bulk]", box).hidden = !chosen.size; $("[data-chosen]", box).textContent = `${chosen.size} ${W.chosen}`;
      $("[data-pages]", box).replaceChildren(...(pages < 2 ? [] : Array.from({ length: pages }, (_, i) => { const b = el("button", { type: "button", textContent: i + 1, onclick: () => { page = i + 1; draw(); box.scrollIntoView({ block: "start" }); } }); if (i + 1 === page) b.setAttribute("aria-current", "page"); return b; })));
      const a = new URLSearchParams(); if (search.value) a.set("q", search.value); if (state) a.set("state", state); if (sort) a.set("sort", sort); if (page > 1) a.set("page", page); history.replaceState(null, "", a.size ? "?" + a : location.pathname);
    };
    search.addEventListener("input", () => { page = 1; draw(); });
    $("[data-clear]", box).onclick = () => { search.value = ""; state = ""; const f = $("input", chips); if (f) f.checked = true; draw(); };
    $("[data-csv]", box).onclick = () => { const cell = v => `"${String(v ?? "").replace(/^([=+\-@])/, "'$1").replaceAll('"', '""')}"`, text = "\ufeff" + [list.columns.map(c => cell(c.label)), ...rows().map(r => list.columns.map(c => cell(c.kind === "state" ? D.states[r.state] : r[c.key])))].map(l => l.join(";")).join("\r\n"); const a = el("a", { href: URL.createObjectURL(new Blob([text], { type: "text/csv" })), download: box.dataset.table + ".csv" }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); };
    $$("[data-bulk-do]", box).forEach(b => b.onclick = async () => { const set = [...chosen]; if (b.dataset.bulkDo === "delete") { if (!await ask(`${W.ask} (${set.length})`)) return; const before = [...list.rows]; list.rows = list.rows.filter(r => !chosen.has(r)); window.toast?.(W.deleted, { undo: () => { list.rows = before; draw(); } }); } else set.forEach(r => { r.state = "ok"; }); chosen.clear(); draw(); });
    $("[data-new]")?.addEventListener("click", () => sheet(list, { id: Math.max(0, ...list.rows.map(r => +r.id || 0)) + 1 }, r => { list.rows.unshift(r); draw(); }));
    draw();
  });

  $$("[data-record]").forEach(box => { const list = D.lists[box.dataset.record], r = list.rows.find(x => String(x.id) === new URLSearchParams(location.search).get("id")) || list.rows[0]; $("dl", box).append(...list.columns.flatMap(c => [el("dt", { textContent: c.label }), el("dd", {}, show(c, r[c.key]))])); });

  $$("[data-board]").forEach(box => {
    const list = D.lists[box.dataset.board]; let held;
    const draw = () => box.replaceChildren(...Object.entries(D.states).map(([k, v]) => {
      const rows = list.rows.filter(r => r.state === k), col = el("section", {}, el("h2", { textContent: `${v} (${rows.length})` }), ...rows.slice(0, 12).map(r => { const a = el("article", { draggable: true }, el("b", { textContent: r.name }), el("p", { textContent: [r.total != null && money(r.total), r.date && day(r.date)].filter(Boolean).join(" · ") }), el("select", { ariaLabel: `${W.move} ${r.name}`, onchange: e => { r.state = e.target.value; draw(); } }, ...Object.entries(D.states).map(([s, t]) => el("option", { value: s, textContent: t, selected: s === k })))); a.addEventListener("dragstart", () => { held = r; }); return a; }));
      col.addEventListener("dragover", e => { e.preventDefault(); col.classList.add("over"); }); col.addEventListener("dragleave", () => col.classList.remove("over")); col.addEventListener("drop", e => { e.preventDefault(); if (held) { held.state = k; held = null; draw(); } }); return col;
    }));
    $("[data-new]")?.addEventListener("click", () => sheet(list, { id: Date.now() }, r => { list.rows.unshift(r); draw(); })); draw();
  });

  $$("[data-calendar]").forEach(box => {
    const list = D.lists.orders, first = 1, m = new Date(); m.setDate(1);  // weeks start on Monday
    const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    const draw = () => {
      $("[data-month-name]", box).textContent = new Intl.DateTimeFormat(lang, { month: "long", year: "numeric" }).format(m);
      const s = new Date(m); s.setDate(1 - (m.getDay() - first + 7) % 7); const cells = [];
      for (let i = 0; i < 7; i++) { const d = new Date(s); d.setDate(s.getDate() + i); cells.push(el("div", { className: "wd", textContent: new Intl.DateTimeFormat(lang, { weekday: "short" }).format(d) })); }
      for (let i = 0; i < 42; i++) { const d = new Date(s); d.setDate(s.getDate() + i); if (i > 34 && i % 7 === 0 && d.getMonth() !== m.getMonth()) break; const it = list.rows.filter(r => r.date === iso(d)); cells.push(el("div", { className: (d.getMonth() !== m.getMonth() ? "out " : "") + (iso(d) === iso(new Date()) ? "today" : "") }, el("b", { textContent: d.getDate() }), ...it.slice(0, 3).map(r => el("a", { href: D.record ? `${D.record}?id=${r.id}` : "#", title: r.name, textContent: r.name })))); }
      $(".cal", box).replaceChildren(...cells);
    };
    $("[data-prev]", box).onclick = () => { m.setMonth(m.getMonth() - 1); draw(); }; $("[data-next]", box).onclick = () => { m.setMonth(m.getMonth() + 1); draw(); }; $("[data-now]", box).onclick = () => { const n = new Date(); m.setFullYear(n.getFullYear(), n.getMonth(), 1); draw(); };
    $("[data-new]")?.addEventListener("click", () => sheet(list, { id: Date.now(), date: iso(new Date()) }, r => { list.rows.unshift(r); draw(); })); draw();
  });

  $$("[data-inbox]").forEach(box => {
    const open = t => {
      box.classList.add("open"); $$(".threads button", box).forEach((b, i) => D.threads[i] === t ? b.setAttribute("aria-current", "true") : b.removeAttribute("aria-current"));
      const i = el("input", { name: "t", ariaLabel: W.reply, placeholder: W.reply, required: true, autocomplete: "off" }), f = el("form", { onsubmit: e => { e.preventDefault(); if (i.value.trim()) { t.messages.push({ me: true, text: i.value.trim() }); open(t); } } }, i, el("button", { className: "btn", textContent: W.send }));
      $(".talk", box).replaceChildren(el("div", { className: "bh" }, el("button", { type: "button", className: "btn ghost", textContent: W.back, onclick: () => box.classList.remove("open") }), el("h2", { textContent: t.name })), ...t.messages.map(x => el("p", { className: "say" + (x.me ? " me" : ""), textContent: x.text })), f); i.focus();
    };
    $(".threads", box).append(...D.threads.map(t => el("li", {}, el("button", { type: "button", onclick: () => open(t) }, el("b", { textContent: t.name }), el("small", { textContent: `${t.at} · ${t.messages.at(-1).text}` })))));
  });
})();
