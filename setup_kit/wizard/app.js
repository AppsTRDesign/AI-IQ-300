// AI IQ 300 setup wizard / module manager. Plain JavaScript, no build step: served by setup_kit/wizard/server.py.
"use strict";
(() => {
  const params = new URLSearchParams(location.hash.slice(1));
  const TOKEN = params.get("t") || "";
  const MANAGE = params.get("manage") === "1";
  const LANGS = ["tr", "en", "de", "fr", "pt", "ar", "ja", "zh"];
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  let I18N = {};
  let lang = "en";
  let S = null; // /api/state
  let chosen = new Set();
  let preset = "";
  let page = 0;
  let prog = null;
  let showLog = false;
  let pollTimer = 0;
  let lost = 0;
  let checks = { version: "", done: {} }; // the computer check while /api/state is being worked out
  let bootErr = "";
  let closed = false;
  let shownPage = ""; // the page #body holds: the same page is updated in place, another one is drawn anew
  const openGroups = {}; // groups the user opened or closed: a tick elsewhere must not undo it
  let hint = ""; // what a tick also chose or dropped (its dependencies / dependents), shown above the list

  const PAGES = MANAGE ? ["features", "summary", "install", "finish"] : ["welcome", "required", "features", "summary", "install", "finish"];
  const PAGE_KEY = { welcome: "step_welcome", required: "step_required", features: "step_features", summary: "step_summary", install: "step_install", finish: "step_finish" };

  const t = (k, vars) => {
    let s = (I18N[lang] && I18N[lang][k]) ?? (I18N.en && I18N.en[k]) ?? k;
    if (vars) for (const [a, b] of Object.entries(vars)) s = s.split(`{${a}}`).join(b);
    return s;
  };
  const nf = () => new Intl.NumberFormat(lang, { maximumFractionDigits: 1 });
  const size = (mb) => (mb >= 1000 ? `${nf().format(mb / 1000)} GB` : `${Math.round(mb)} MB`);
  const clock = (sec) => {
    if (sec == null) return t("estimating");
    sec = Math.max(0, Math.round(sec));
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    return h ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}` : `${m}:${String(s).padStart(2, "0")}`;
  };

  async function api(path, body) {
    const opt = { headers: { "X-Token": TOKEN } };
    if (body !== undefined) Object.assign(opt, { method: "POST", body: JSON.stringify(body), headers: { "X-Token": TOKEN, "Content-Type": "application/json" } });
    const r = await fetch(path, opt);
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || `${r.status}`);
    return r.json();
  }

  // ------------------------------------------------------------------ modules
  const items = () => (S ? S.groups.flatMap((g) => g.items) : []);
  const byId = (id) => items().find((x) => x.id === id);
  const installed = (id) => S && S.installed.includes(id);
  // a module without a text of its own here shows the catalog's, never its id ("m.dotnet", 2026-12-28)
  const tOr = (k, other) => { const s = t(k); return s === k ? other || "" : s; };
  const title = (it) => (it.id.startsWith("tts.") ? it.pack || it.id.slice(4) : tOr(`m.${it.id}`, it.label || it.id));
  const desc = (it) => (it.id.startsWith("tts.") ? `${t("m.tts_d")} · ${t(`tier_${it.tier}`)}` : tOr(`m.${it.id}_d`, it.desc));
  const pending = () => items().filter((it) => chosen.has(it.id) && !installed(it.id));
  // the module manager removes what is installed and unticked (only what the server can remove: never core / deps / wsl,
  // never an agent a desktop app carries)
  const canRemove = (id) => MANAGE && installed(id) && (S.removable || []).includes(id);
  const removals = () => items().filter((it) => canRemove(it.id) && !chosen.has(it.id));
  const bundled = (id) => (S && S.bundled && S.bundled[id]) || null;
  // the first install: what is already here is shown ticked and cannot be changed; the manager: it can be removed
  const fixedItem = (it) => it.locked || (installed(it.id) && (!MANAGE || !canRemove(it.id)));
  const names = (ids) => ids.map((n) => title(byId(n) || { id: n })).join(", ");

  // ticking a module ticks what it needs (Docker for SearXNG ...), all of it at once; unticking one unticks what needs
  // it - in the manager that marks the dependents for removal too
  function toggle(id, on) {
    const it = byId(id);
    if (!it || fixedItem(it)) return;
    hint = "";
    if (on) {
      chosen.add(id);
      const added = [];
      const seen = new Set([id]); // parts may need each other (the Android SDK, JDK, Gradle)
      const want = (x) => (x.needs || []).forEach((n) => {
        if (seen.has(n)) return;
        seen.add(n);
        if (!chosen.has(n)) { chosen.add(n); added.push(n); } // new, or (manager) no longer marked for removal
        const dep = byId(n);
        if (dep) want(dep);
      });
      want(it);
      if (added.length) hint = t("auto_added", { x: names(added), y: title(it) });
    } else {
      chosen.delete(id);
      const dropped = [];
      const drop = (target) => items().forEach((x) => {
        if ((x.needs || []).includes(target) && chosen.has(x.id) && !fixedItem(x)) {
          chosen.delete(x.id);
          dropped.push(x.id);
          drop(x.id);
        }
      });
      drop(id);
      if (dropped.length) hint = t(MANAGE && dropped.some(installed) ? "auto_removed" : "auto_dropped", { x: names(dropped), y: title(it) });
    }
    preset = "";
  }

  function applyPreset(name) {
    preset = name;
    hint = "";
    chosen = new Set([...(S.presets[name] || []), "core", "deps", ...S.installed]);
    [...chosen].forEach((id) => (byId(id)?.needs || []).forEach((n) => chosen.add(n)));
  }

  // ------------------------------------------------------------------ pages
  function sysCard() {
    const os = { windows: "Windows", macos: "macOS", linux: "Linux" }[S.platform] || S.platform;
    return `<div class="card"><div class="kv"><span>${esc(t("sys_os"))}</span><span>${esc(os)}</span></div>
      <div class="kv"><span>${esc(t("sys_folder"))}</span><span class="ltr">${esc(S.root)}</span></div>
      <div class="kv"><span>${esc(t("sys_free"))}</span><span>${esc(nf().format(S.free_gb))} GB</span></div>
      <div class="kv"><span>${esc(t("sys_gpu"))}</span><span>${S.nvidia_gb ? esc(nf().format(S.nvidia_gb)) + " GB" : esc(t("sys_gpu_none"))}</span></div></div>
      <div class="alert ${S.offline ? "warn" : "info"}">${esc(S.offline ? t("net_off") : t("net_ok"))}</div>`;
  }

  // the checks as they end: the first page is complete from the start, only these lines change
  function checkCard() {
    const row = (id, label, show) => {
      const has = id in checks.done;
      const v = checks.done[id];
      const off = id === "net" && has && !v;
      return `<div class="check"><span class="mark ${off ? "off" : ""}">${has ? (off ? "!" : "✓") : '<span class="spin"></span>'}</span>
        <span class="name">${esc(label)}</span><span class="val">${has ? esc(show(v)) : ""}</span></div>`;
    };
    return `<div class="card"><h3>${esc(t("loading"))}</h3>${row("deps", t("step_required"), (v) => v)}${row("modules", t("chk_modules"), () => "")}
      ${row("gpu", t("sys_gpu"), (v) => (v ? `${nf().format(v)} GB` : t("sys_gpu_none")))}${row("net", t("chk_net"), (v) => (v ? "" : t("net_off")))}</div>`;
  }
  const bootCard = () => (S ? sysCard() : bootErr ? `<div class="alert bad">${esc(t("chk_fail"))}<div class="ltr" style="margin-top:4px;font-size:12px">${esc(bootErr)}</div></div>` : checkCard());

  const views = {
    welcome() {
      return `<div class="card hero"><img src="/logo.svg" alt=""><div><h3 style="margin:0 0 4px;font-size:17px">${esc(t("title"))}</h3>
        <div style="color:var(--muted)">${esc(t("subtitle"))}</div></div></div>
        <div class="card"><ul class="bullets"><li>${esc(t("welcome_b1"))}</li><li>${esc(t("welcome_b2"))}</li><li>${esc(t("welcome_b3"))}</li></ul></div>
        ${bootCard()}`;
    },
    required() {
      const icon = { python: "Py", git: "Git", gh: "GH", node: "JS" };
      const rows = S.deps.map((d) => `<div class="row"><div class="ico">${icon[d.id]}</div><div class="txt">
          <div class="t">${esc({ python: "Python 3.12", git: "Git", gh: "GitHub CLI", node: "Node.js + npm" }[d.id])}</div>
          <div class="d">${esc(t("d_" + d.id))}</div></div>
          <div class="right">${d.ok ? `<span class="badge ok">✓ ${esc(t("found"))}</span><div class="ltr">${esc(d.version)}</div>`
            : `<span class="badge acc">${esc(t("will_install"))}</span><div>${esc(t("mb_download", { mb: size(d.mb) }))}</div>`}</div></div>`).join("");
      return `<div class="card">${rows}</div>`;
    },
    features() {
      const presets = MANAGE ? "" : `<div style="font-weight:600;margin-bottom:8px">${esc(t("presets"))}</div><div class="presets">${S.profile_order.map((p) => `
        <button type="button" class="preset ${preset === p ? "on" : ""}" data-preset="${p}"><b>${esc(t("preset_" + p))}</b><span>${esc(t("preset_" + p + "_d"))}</span></button>`).join("")}</div>`;
      const groups = S.groups.map((g) => {
        const isTts = g.id === "voice";
        const rows = g.items.map((it) => {
          const have = installed(it.id);
          const on = chosen.has(it.id) || it.locked;
          const gone = canRemove(it.id) && !chosen.has(it.id);
          const app = bundled(it.id);
          const fixed = fixedItem(it);
          const badges = [
            gone ? `<span class="badge bad">${esc(t("rm_badge"))}</span>` : have ? `<span class="badge ok">✓ ${esc(t("installed"))}</span>` : "",
            app ? `<span class="badge acc">${esc(t("bundled_badge", { a: app.app }))}</span>` : "",
            MANAGE && have && !it.locked && !canRemove(it.id) && !app ? `<span class="badge">${esc(t("rm_fixed"))}</span>` : "",
            S.admin_needed.includes(it.id) && !have ? `<span class="badge warn">${esc(t("admin"))}</span>` : "",
            it.tier === "gpu" && !S.nvidia_gb ? `<span class="badge warn">${esc(t("gpu_only"))}</span>` : "",
            (it.needs || []).length && !have ? `<span class="badge">${esc(t("needs", { x: names(it.needs.filter((n, i, a) => !a.slice(0, i).some((m) => byId(m)?.needs?.includes(n)))) }))}</span>` : "",
          ].join("");
          // why it cannot be changed here: a desktop app carries it, or (manager) it is part of the app itself
          const elsewhere = have && S.foreign && S.foreign[it.id];
          const why = app ? t("bundled_why", { a: app.app }) : elsewhere ? t("foreign_why", { p: elsewhere }) : MANAGE && fixed && have && !it.locked ? t("rm_fixed_why") : "";
          const tip = MANAGE && canRemove(it.id) ? t("rm_tip") : "";
          return `<label class="item ${fixed ? "locked" : ""} ${have && fixed ? "have" : ""} ${gone ? "gone" : ""}" ${tip ? `title="${esc(tip)}"` : ""}><input type="checkbox" data-mod="${esc(it.id)}" ${(on || fixed) && !gone ? "checked" : ""} ${fixed ? "disabled" : ""}>
            <div class="txt"><div class="t">${esc(title(it))} ${badges}</div><div class="d">${esc(desc(it))}</div>${why ? `<div class="why">${esc(why)}</div>` : ""}</div>
            <div class="size">${have || !it.mb ? "—" : size(it.mb)}</div></label>`;
        }).join("");
        const count = g.items.filter((it) => chosen.has(it.id) || it.locked).length;
        const open = openGroups[g.id] ?? (g.id !== "core" && (!isTts || MANAGE || count > 0));
        return `<details class="group" data-group="${g.id}" ${open ? "open" : ""}><summary><span>${esc(t("g_" + g.id))} <span class="badge">${count}/${g.items.length}</span></span><span class="chev">›</span></summary>
          <div class="items">${rows}</div>${isTts ? `<div class="note">${esc(t("packs_note"))}</div>` : ""}</details>`;
      }).join("");
      // at the bottom edge of the list: above it, every tick would push the rows away from under the pointer
      const note = hint ? `<div class="alert info hint">${esc(hint)}</div>` : "";
      const help = `<div class="note" style="padding:0;margin:0 0 14px">${esc(t(MANAGE ? "manage_help" : "install_help"))}</div>`;
      return presets + help + groups + note;
    },
    summary() {
      const list = pending();
      const mb = list.reduce((a, it) => a + (it.mb || 0), 0);
      const minutes = list.reduce((a, it) => a + (it.minutes || 0), 0);
      const needGb = (mb * 2.4) / 1000;
      const low = needGb > S.free_gb;
      const admin = list.some((it) => S.admin_needed.includes(it.id));
      const rows = list.map((it) => `<div class="row"><div class="ico">+</div><div class="txt"><div class="t">${esc(title(it))}</div><div class="d">${esc(desc(it))}</div></div><div class="right">${it.mb ? size(it.mb) : "—"}</div></div>`).join("");
      const gone = removals();
      const rmRows = gone.map((it) => `<div class="row"><div class="ico" style="color:var(--bad)">−</div><div class="txt"><div class="t">${esc(title(it))}</div><div class="d">${esc(desc(it))}</div></div></div>`).join("");
      return `<div class="grid3" style="margin-bottom:14px">
          <div class="card" style="margin:0"><div class="k" style="color:var(--muted);font-size:12px">${esc(t("sum_download"))}</div><div style="font-size:22px;font-weight:700">${size(mb)}</div></div>
          <div class="card" style="margin:0"><div style="color:var(--muted);font-size:12px">${esc(t("sum_time"))}</div><div style="font-size:22px;font-weight:700">${esc(t("approx"))} ${clock(minutes * 60)}</div></div>
          <div class="card" style="margin:0"><div style="color:var(--muted);font-size:12px">${esc(t("sum_disk"))}</div><div style="font-size:22px;font-weight:700">${esc(nf().format(needGb))} GB</div></div></div>
        ${low ? `<div class="alert bad">${esc(t("sum_low", { free: nf().format(S.free_gb) + " GB", need: nf().format(needGb) + " GB" }))}</div>` : ""}
        ${admin ? `<div class="alert warn">${esc(t("sum_admin"))}</div>` : ""}
        ${list.length ? `<div class="card"><h3>${esc(t("sum_items"))}</h3>${rows}</div>` : gone.length ? "" : `<div class="alert info">${esc(t("sum_nothing"))}</div>`}
        ${gone.length ? `<div class="alert warn">${esc(t("rm_confirm"))}</div><div class="card"><h3>${esc(t("sum_remove"))}</h3>${rmRows}</div>` : ""}`;
    },
    install() {
      const p = prog || {};
      const frac = p.fraction || 0;
      const cur = p.current;
      const stepTitle = (k) => (k.startsWith("rm:") ? t("s.rm", { x: title(byId(k.slice(3)) || { id: k.slice(3) }) })
        : k.startsWith("agent.") ? title(byId(k) || { id: k }) : tOr("s." + k, ((p.steps || []).find((s) => s.key === k) || {}).title || k));
      // 2026-12-21 ("time left everywhere, make it one and beautiful"): the time left is shown once, at the top; the
      // panel below tells what is being done now and its bytes, never the tool's command line
      const chip = (cls, k, v) => `<div class="chip ${cls}"><i aria-hidden="true"></i><div><div class="k">${esc(t(k))}</div><div class="v">${v}</div></div></div>`;
      const dl = `${size(p.downloaded_mb || 0)} <small>/ ${size(Math.max(p.total_mb || 0, p.downloaded_mb || 0))}</small>`;
      const sub = cur ? (cur.package || (cur.scripted ? cur.last : cur.item) || "") : "";
      const subBytes = cur && cur.package && cur.pkg_mb ? `${size(cur.pkg_got_mb || 0)} / ${size(cur.pkg_mb)}`
        : cur && cur.count ? t("pkg_count", { n: cur.count[0], t: cur.count[1] }) : "";
      const tail = cur && !cur.scripted && cur.last && cur.last.replace(/^>\s*/, "") !== sub ? cur.last : "";
      const steps = (p.steps || []).filter((s) => !(s.state === "skip" && !s.note)).map((s) => {
        const running = cur && cur.key === s.key && p.state === "running";
        const st = running ? "run" : s.state;
        const mark = { ok: "✓", warn: "!", fail: "×", skip: "–", run: "", wait: "·" }[st] ?? "·";
        const right = running ? `${Math.floor((cur.sub || 0) * 100)}%` : s.state === "wait" ? (s.mb ? size(s.mb) : "") : s.secs ? clock(s.secs) : "";
        return `<div class="row ${st === "skip" ? "skip" : ""}"><div class="ico ${st}">${running ? '<span class="spin"></span>' : mark}</div>
          <div class="txt"><div class="t">${esc(stepTitle(s.key))}</div>${s.note && st !== "run" ? `<div class="d">${esc(s.note === "resumed" || s.note === "önceki kurulum" || s.note === "verified" || s.note === "app" ? t("installed") : s.note)}</div>` : ""}</div>
          <div class="right"><span class="badge ${st === "ok" ? "ok" : st === "warn" ? "warn" : st === "fail" ? "bad" : st === "run" ? "acc" : ""}">${esc(t("state_" + st))}</span><div>${esc(right)}</div></div></div>`;
      }).join("");
      const running = p.state === "running";
      return `<div class="card prog">
          <div class="prog-top"><div class="pct"><b>${Math.floor(frac * 100)}</b><span>%</span></div>
            <div class="eta"><span>${esc(t("remaining"))}</span><b class="${p.finishing ? "fin" : ""}">${p.finishing ? esc(t("finishing")) : running || p.eta ? clock(p.eta) : "0:00"}</b></div></div>
          <div class="bar big ${running ? "live" : ""}"><i style="width:${(frac * 100).toFixed(1)}%"></i></div>
          <div class="chips">${chip("dl", "downloaded", dl)}${chip("sp", "speed", p.speed_mbs ? `${nf().format(p.speed_mbs)} <small>MB/s</small>` : "—")}${chip("tm", "elapsed", clock(p.elapsed || 0))}</div>
          ${cur ? `<div class="now" data-k="${esc(cur.key)}"><div class="now-head"><span class="spin"></span><div class="now-title"><small>${esc(t("current"))}</small>${esc(stepTitle(cur.key))}</div><b class="now-pct">${Math.floor((cur.sub || 0) * 100)}%</b></div>
            <div class="bar thin ${cur.sub ? "" : "indet"}"><i style="width:${((cur.sub || 0) * 100).toFixed(1)}%"></i></div>
            ${sub ? `<div class="now-sub"><span class="ltr">${esc(sub)}</span>${subBytes ? `<span>${esc(subBytes)}</span>` : ""}</div>
            ${cur.package ? `<div class="bar hair ${cur.part ? "" : "indet"}"><i style="width:${((cur.part || 0) * 100).toFixed(1)}%"></i></div>` : ""}` : ""}
            ${tail ? `<div class="last ltr">${esc(tail)}</div>` : ""}</div>` : ""}</div>
        <div class="card slist">${steps}</div>
        <div class="alert info">${esc(t("resume_note"))}</div>
        <button class="btn small" type="button" id="toggle-log">${esc(showLog ? t("hide_details") : t("details"))}</button>
        ${showLog ? `<pre class="log" id="log">${esc((p.log || []).join("\n"))}</pre>` : ""}`;
    },
    finish() {
      const p = prog || {};
      const ok = p.state === "done";
      const warns = (p.steps || []).filter((s) => s.state === "warn" || s.state === "fail");
      const head = ok && !warns.length ? (MANAGE ? "fin_p_managed" : "fin_p_ok") : ok ? "fin_p_warn" : "fin_p_fail";
      const issues = warns.map((s) => `<div class="row"><div class="ico" style="color:var(--${s.state === "fail" ? "bad" : "warn"})">${s.state === "fail" ? "×" : "!"}</div>
        <div class="txt"><div class="t">${esc(s.key.startsWith("rm:") ? t("s.rm", { x: title(byId(s.key.slice(3)) || { id: s.key.slice(3) }) }) : s.key.startsWith("agent.") ? title(byId(s.key) || { id: s.key }) : t("s." + s.key))}</div><div class="d ltr">${esc(s.note)}</div></div></div>`).join("");
      return `<div class="alert ${ok && !warns.length ? "info" : ok ? "warn" : "bad"}">${esc(t(head))}</div>
        ${issues ? `<div class="card">${issues}</div>` : ""}
        ${MANAGE || !ok ? "" : `<div class="card"><h3>${esc(t("guide_h"))}</h3><ol class="bullets">${[1, 2, 3, 4, 5].map((i) => `<li>${esc(t("guide_" + i))}</li>`).join("")}</ol></div>`}
        ${p.log_file ? `<div class="card"><div class="kv"><span>${esc(t("log_file"))}</span><span class="ltr">${esc(p.log_file)}</span></div>
          <button class="btn small" type="button" id="open-log" style="margin-top:8px">${esc(t("open_log"))}</button></div>` : ""}`;
    },
  };

  // ------------------------------------------------------------------ render
  // Brings the nodes on the page to the new HTML without replacing them. The install page is drawn every 0.8 s: with
  // innerHTML the moving bars and spinners started over each time, the log jumped to its top, and a tick lost the focus.
  function morph(from, to) {
    const a = [...from.childNodes], b = [...to.childNodes];
    b.forEach((n, i) => {
      const o = a[i];
      if (!o) return from.appendChild(n);
      if (o.nodeType !== n.nodeType || o.nodeName !== n.nodeName) return o.replaceWith(n);
      if (o.nodeType === 1 && o.dataset.k !== n.dataset.k) return o.replaceWith(n); // another step: its bar starts anew, it does not run back
      if (o.nodeType !== 1) { if (o.data !== n.data) o.data = n.data; return undefined; }
      [...o.attributes].forEach((x) => { if (!n.hasAttribute(x.name)) o.removeAttribute(x.name); });
      [...n.attributes].forEach((x) => { if (o.getAttribute(x.name) !== x.value) o.setAttribute(x.name, x.value); });
      if (o.nodeName === "INPUT") o.checked = n.checked;
      return morph(o, n);
    });
    a.slice(b.length).forEach((n) => n.remove());
  }

  function paint(name, html) {
    const body = $("body");
    if (shownPage !== name) {
      body.innerHTML = html;
      body.scrollTop = 0;
      shownPage = name;
      return;
    }
    const tpl = document.createElement("template");
    tpl.innerHTML = html;
    morph(body, tpl.content);
  }

  function render() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.title = MANAGE ? `AI IQ 300 · ${t("manage_h")}` : t("title");
    $("lang-label").textContent = t("language");
    const version = S ? S.version : checks.version;
    $("ver").textContent = version ? `v${version}${MANAGE ? " · " + t("manage_h") : ""}` : "";
    const name = PAGES[page];
    $("steps").innerHTML = PAGES.map((k, i) => `<li class="${i < page ? "done" : i === page ? "cur" : ""}"><span class="dot">${i < page ? "✓" : i + 1}</span>${esc(t(PAGE_KEY[k]))}</li>`).join("");
    const heads = {
      welcome: ["welcome_h", "welcome_p"], required: ["req_h", "req_p"], features: MANAGE ? ["manage_h", "manage_p"] : ["feat_h", "feat_p"],
      summary: ["sum_h", "sum_p"], install: ["inst_h", "inst_p"],
      finish: [prog && prog.state === "done" ? ((prog.steps || []).some((s) => s.state === "warn") ? "fin_warn" : "fin_ok") : "fin_fail", ""],
    };
    $("kicker").textContent = `${page + 1} / ${PAGES.length} · ${t(PAGE_KEY[name])}`;
    $("h").textContent = t(heads[name][0]);
    $("p").textContent = heads[name][1] ? t(heads[name][1]) : "";
    const logEl = $("log");
    const logAtEnd = logEl ? logEl.scrollTop + logEl.clientHeight >= logEl.scrollHeight - 8 : true;
    paint(name, S || name === "welcome" ? views[name]() : bootCard());
    const nl = $("log");
    if (nl && logAtEnd) nl.scrollTop = nl.scrollHeight;
    const back = $("back"), next = $("next");
    back.textContent = t("back");
    const failed = name === "finish" && !!prog && prog.state === "failed";
    back.style.visibility = failed || (page > 0 && !["install", "finish"].includes(name)) ? "visible" : "hidden";
    back.disabled = closed;
    next.disabled = closed;
    if (closed) { $("foot-note").textContent = t("closed_note"); return; }
    if (!S) { // checking (or the check failed): real labels from the first moment, the step opens when it is done
      next.textContent = t(bootErr ? "retry" : "next");
      next.disabled = !bootErr;
      $("foot-note").textContent = bootErr ? "" : t("loading");
      return;
    }
    if (failed) back.textContent = t("close");
    if (name === "summary") next.textContent = !pending().length && removals().length ? t("apply") : t("install");
    else if (name === "install") { next.textContent = t("next"); next.disabled = !prog || prog.state === "running"; }
    else if (name === "finish") next.textContent = failed ? t("retry") : MANAGE ? t("close") : t("launch");
    else next.textContent = t("next");
    $("foot-note").textContent = name === "install" && lost > 5 ? t("conn_lost") : name === "install" && prog && prog.state === "running" ? t("keep_open") : name === "features" ? `${t("sum_download")}: ${size(pending().reduce((a, it) => a + (it.mb || 0), 0))}${removals().length ? ` · ${t("sum_remove")}: ${removals().length}` : ""}` : "";
  }

  $("body").addEventListener("click", (e) => {
    const preBtn = e.target.closest("[data-preset]");
    if (preBtn) { applyPreset(preBtn.dataset.preset); render(); }
    else if (e.target.closest("#toggle-log")) { showLog = !showLog; render(); }
    else if (e.target.closest("#open-log")) api("/api/open-log", {}).catch(() => {});
    const sum = e.target.closest("summary");
    if (sum) openGroups[sum.parentNode.dataset.group] = !sum.parentNode.open; // the click turns it right after this
  });
  $("body").addEventListener("change", (e) => {
    if (e.target.dataset.mod) { toggle(e.target.dataset.mod, e.target.checked); render(); }
  });

  // a question in the wizard's own look and language (window.confirm says "127.0.0.1:53211 says" with the browser's buttons)
  function ask(text, list, yes) {
    return new Promise((done) => {
      const d = $("ask");
      $("ask-text").textContent = text;
      $("ask-list").innerHTML = list.map((x) => `<span class="badge">${esc(x)}</span>`).join("");
      $("ask-yes").textContent = yes;
      $("ask-no").textContent = t("back");
      let answer = false;
      $("ask-yes").onclick = () => { answer = true; d.close(); };
      $("ask-no").onclick = () => d.close();
      d.onclose = () => done(answer); // Esc too
      d.showModal();
    });
  }

  async function poll() {
    clearTimeout(pollTimer);
    try {
      prog = await api("/api/progress");
      lost = 0;
    } catch {
      lost += 1;
    }
    if (prog && (prog.state === "done" || prog.state === "failed")) {
      page = PAGES.indexOf("finish");
      render();
      return;
    }
    render();
    pollTimer = setTimeout(poll, 500);
  }

  async function startInstall() {
    const next = $("next");
    $("back").disabled = next.disabled = true;
    next.innerHTML = `<span class="spin"></span>${esc(next.textContent)}`;
    try {
      await api("/api/install", { modules: [...chosen], remove: removals().map((it) => it.id), profile: preset || S.profile, lang: lang === "tr" ? "tr" : "en" });
    } catch {
      render();
      $("foot-note").textContent = t("start_fail");
      return;
    }
    prog = null;
    page = PAGES.indexOf("install");
    render();
    poll();
  }

  async function shut() {
    await api("/api/close", {}).catch(() => {});
    closed = true;
    clearInterval(pinger);
    window.close();
    render(); // a browser tab the wizard may not close itself: say that it can be closed
  }

  $("next").addEventListener("click", async () => {
    const name = PAGES[page];
    if (!S) { check(); return; }
    if (name === "summary") {
      const admin = pending().filter((it) => S.admin_needed.includes(it.id));
      if (admin.length && !(await ask(t("sum_admin"), admin.map(title), t("install")))) return;
      const gone = removals();
      if (gone.length && !(await ask(t("rm_confirm"), gone.map(title), t("apply")))) return;
      startInstall();
      return;
    }
    if (name === "finish") {
      if (!prog || prog.state !== "done") { startInstall(); return; } // "try again": the finished steps are skipped
      if (!MANAGE) await api("/api/launch", {}).catch(() => {}); // the module manager is opened by the running app
      shut();
      return;
    }
    if (page < PAGES.length - 1) { page += 1; hint = ""; render(); }
  });
  $("back").addEventListener("click", () => {
    if (PAGES[page] === "finish") shut();
    else if (page > 0) { page -= 1; hint = ""; render(); }
  });
  $("lang").addEventListener("change", (e) => { lang = e.target.value; try { localStorage.setItem("aiiq_setup_lang", lang); } catch { /* private mode */ } render(); });
  window.addEventListener("beforeunload", (e) => { if (prog && prog.state === "running") { e.preventDefault(); e.returnValue = ""; } });
  const pinger = setInterval(() => api("/api/ping").catch(() => {}), 3000);

  async function boot() {
    I18N = await (await fetch("/i18n.json")).json();
    let saved = "";
    try { saved = localStorage.getItem("aiiq_setup_lang") || ""; } catch { /* private mode */ }
    const nav = (navigator.language || "en").slice(0, 2).toLowerCase();
    lang = [params.get("lang"), saved, nav].find((x) => LANGS.includes(x)) || "en";
    $("lang").innerHTML = LANGS.map((l) => `<option value="${l}" ${l === lang ? "selected" : ""}>${esc(I18N._names[l])}</option>`).join("");
    await check();
  }

  async function check() {
    bootErr = "";
    checks.done = {};
    render();
    const watch = setInterval(async () => {
      const c = await api("/api/checks").catch(() => null);
      if (c && !S && !bootErr) { checks = c; render(); }
    }, 250);
    try {
      S = await api("/api/state");
    } catch (e) {
      bootErr = String(e.message || e);
      render();
      return;
    } finally {
      clearInterval(watch);
    }
    hint = "";
    if (MANAGE) chosen = new Set([...S.installed, "core", "deps"]);
    else applyPreset(S.profile_order.includes(S.profile) ? S.profile : "ultimate");
    if (!MANAGE) chosen = new Set([...chosen, ...S.installed]);
    prog = await api("/api/progress").catch(() => null);
    if (prog && prog.state === "running") { page = PAGES.indexOf("install"); poll(); }
    render();
  }
  boot().catch((e) => { $("body").innerHTML = `<div class="alert bad">${esc(String(e))}</div>`; });
})();
