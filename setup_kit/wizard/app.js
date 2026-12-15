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
    if (!r.ok) throw new Error(`${r.status}`);
    return r.json();
  }

  // ------------------------------------------------------------------ modules
  const items = () => (S ? S.groups.flatMap((g) => g.items) : []);
  const byId = (id) => items().find((x) => x.id === id);
  const installed = (id) => S && S.installed.includes(id);
  const title = (it) => (it.id.startsWith("tts.") ? it.pack || it.id.slice(4) : t(`m.${it.id}`));
  const desc = (it) => (it.id.startsWith("tts.") ? `${t("m.tts_d")} · ${t(`tier_${it.tier}`)}` : t(`m.${it.id}_d`));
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
      const want = (x) => (x.needs || []).forEach((n) => {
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

  const views = {
    welcome() {
      return `<div class="card hero"><img src="/logo.svg" alt=""><div><h3 style="margin:0 0 4px;font-size:17px">${esc(t("title"))}</h3>
        <div style="color:var(--muted)">${esc(t("subtitle"))}</div></div></div>
        <div class="card"><ul class="bullets"><li>${esc(t("welcome_b1"))}</li><li>${esc(t("welcome_b2"))}</li><li>${esc(t("welcome_b3"))}</li></ul></div>
        ${sysCard()}`;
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
            (it.needs || []).length && !have ? `<span class="badge">${esc(t("needs", { x: names(it.needs) }))}</span>` : "",
          ].join("");
          // why it cannot be changed here: a desktop app carries it, or (manager) it is part of the app itself
          const why = app ? t("bundled_why", { a: app.app }) : MANAGE && fixed && have && !it.locked ? t("rm_fixed_why") : "";
          const tip = MANAGE && canRemove(it.id) ? t("rm_tip") : "";
          return `<label class="item ${fixed ? "locked" : ""} ${have && fixed ? "have" : ""} ${gone ? "gone" : ""}" ${tip ? `title="${esc(tip)}"` : ""}><input type="checkbox" data-mod="${esc(it.id)}" ${(on || fixed) && !gone ? "checked" : ""} ${fixed ? "disabled" : ""}>
            <div class="txt"><div class="t">${esc(title(it))} ${badges}</div><div class="d">${esc(desc(it))}</div>${why ? `<div class="why">${esc(why)}</div>` : ""}</div>
            <div class="size">${have || !it.mb ? "—" : size(it.mb)}</div></label>`;
        }).join("");
        const count = g.items.filter((it) => chosen.has(it.id) || it.locked).length;
        const open = g.id !== "core" && (!isTts || MANAGE || count > 0);
        return `<details class="group" ${open ? "open" : ""}><summary><span>${esc(t("g_" + g.id))} <span class="badge">${count}/${g.items.length}</span></span><span class="chev">›</span></summary>
          <div class="items">${rows}</div>${isTts ? `<div class="note">${esc(t("packs_note"))}</div>` : ""}</details>`;
      }).join("");
      const top = hint ? `<div class="alert info">${esc(hint)}</div>` : "";
      const help = `<div class="note" style="margin:0 0 12px">${esc(t(MANAGE ? "manage_help" : "install_help"))}</div>`;
      return presets + help + top + groups;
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
      return `<div class="grid2" style="margin-bottom:14px">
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
        : k.startsWith("agent.") ? title(byId(k) || { id: k }) : t("s." + k));
      const stat = (k, v) => `<div class="stat"><div class="k">${esc(t(k))}</div><div class="v">${v}</div></div>`;
      const dl = `${size(p.downloaded_mb || 0)} / ${size(Math.max(p.total_mb || 0, p.downloaded_mb || 0))}`;
      const curBytes = cur && cur.mb >= 1 ? `${size(cur.got_mb || 0)} / ${size(Math.max(cur.mb, cur.got_mb || 0))}` : "";
      const detail = cur ? [
        cur.count ? t("pkg_count", { n: cur.count[0], t: cur.count[1] }) : "",
        cur.package ? `${cur.package}${cur.pkg_mb ? ` · ${size(cur.pkg_got_mb || 0)} / ${size(cur.pkg_mb)}` : ""}` : cur.item,
      ].filter(Boolean).join(" · ") : "";
      const steps = (p.steps || []).filter((s) => !(s.state === "skip" && !s.note)).map((s) => {
        const running = cur && cur.key === s.key && p.state === "running";
        const st = running ? "run" : s.state;
        const mark = { ok: "✓", warn: "!", fail: "×", skip: "–", run: "", wait: "·" }[st] ?? "·";
        const right = running ? `${Math.round((cur.sub || 0) * 100)}%` : s.state === "wait" ? (s.mb ? size(s.mb) : "") : s.secs ? clock(s.secs) : "";
        return `<div class="row ${st === "skip" ? "skip" : ""}"><div class="ico ${st}">${running ? '<span class="spin"></span>' : mark}</div>
          <div class="txt"><div class="t">${esc(stepTitle(s.key))}</div>${s.note && st !== "run" ? `<div class="d">${esc(s.note === "resumed" || s.note === "önceki kurulum" || s.note === "verified" || s.note === "app" ? t("installed") : s.note)}</div>` : ""}</div>
          <div class="right"><span class="badge ${st === "ok" ? "ok" : st === "warn" ? "warn" : st === "fail" ? "bad" : st === "run" ? "acc" : ""}">${esc(t("state_" + st))}</span><div>${esc(right)}</div></div></div>`;
      }).join("");
      return `<div class="card"><div class="big-pct"><b>${Math.floor(frac * 100)}%</b><span style="color:var(--muted)">${esc(t("remaining"))}: <b>${clock(p.eta)}</b></span></div>
          <div class="bar"><i style="width:${(frac * 100).toFixed(1)}%"></i></div>
          <div class="stats">${stat("downloaded", dl)}${stat("speed", p.speed_mbs ? nf().format(p.speed_mbs) + " MB/s" : "—")}${stat("elapsed", clock(p.elapsed || 0))}${stat("remaining", clock(p.eta))}</div>
          ${cur ? `<div class="cur"><div class="t"><span>${esc(t("current"))}: ${esc(stepTitle(cur.key))}</span><span>${esc(curBytes)}${curBytes ? " · " : ""}${cur.eta != null ? `${esc(t("left_short"))} ${clock(cur.eta)}` : ""}</span></div>
            <div class="bar thin ${cur.sub ? "" : "indet"}"><i style="width:${((cur.sub || 0) * 100).toFixed(1)}%"></i></div>
            ${detail ? `<div class="d" style="margin-top:8px;font-size:12.5px">${esc(detail)}</div>
            <div class="bar thin ${cur.part ? "" : "indet"}" style="margin-top:6px"><i style="width:${((cur.part || 0) * 100).toFixed(1)}%"></i></div>` : ""}
            <div class="last ltr">${esc(cur.last)}</div></div>` : ""}</div>
        <div class="card slist">${steps}</div>
        <div class="alert info">${esc(t("resume_note"))}</div>
        <button class="btn small" type="button" id="toggle-log">${esc(showLog ? t("hide_details") : t("details"))}</button>
        ${showLog ? `<pre class="log" id="log">${esc((p.log || []).join("\n"))}</pre>` : ""}`;
    },
    finish() {
      const p = prog || {};
      const ok = p.state === "done";
      const warns = (p.steps || []).filter((s) => s.state === "warn" || s.state === "fail");
      const head = ok && !warns.length ? "fin_p_ok" : ok ? "fin_p_warn" : "fin_p_fail";
      const issues = warns.map((s) => `<div class="row"><div class="ico" style="color:var(--${s.state === "fail" ? "bad" : "warn"})">${s.state === "fail" ? "×" : "!"}</div>
        <div class="txt"><div class="t">${esc(s.key.startsWith("rm:") ? t("s.rm", { x: title(byId(s.key.slice(3)) || { id: s.key.slice(3) }) }) : s.key.startsWith("agent.") ? title(byId(s.key) || { id: s.key }) : t("s." + s.key))}</div><div class="d ltr">${esc(s.note)}</div></div></div>`).join("");
      return `<div class="alert ${ok && !warns.length ? "info" : ok ? "warn" : "bad"}">${esc(t(head))}</div>
        ${issues ? `<div class="card">${issues}</div>` : ""}
        <div class="card"><h3>${esc(t("guide_h"))}</h3><ol class="bullets">${[1, 2, 3, 4, 5].map((i) => `<li>${esc(t("guide_" + i))}</li>`).join("")}</ol></div>
        ${p.log_file ? `<div class="card"><div class="kv"><span>${esc(t("log_file"))}</span><span class="ltr">${esc(p.log_file)}</span></div>
          <button class="btn small" type="button" id="open-log" style="margin-top:8px">${esc(t("open_log"))}</button></div>` : ""}`;
    },
  };

  // ------------------------------------------------------------------ render
  function render() {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
    document.title = MANAGE ? `AI IQ 300 · ${t("manage_h")}` : t("title");
    $("lang-label").textContent = t("language");
    $("loading") && ($("loading").textContent = t("loading"));
    $("ver").textContent = S && S.version ? `v${S.version}${MANAGE ? " · " + t("manage_h") : ""}` : "";
    const name = PAGES[page];
    $("steps").innerHTML = PAGES.map((k, i) => `<li class="${i < page ? "done" : i === page ? "cur" : ""}"><span class="dot">${i < page ? "✓" : i + 1}</span>${esc(t(PAGE_KEY[k]))}</li>`).join("");
    if (!S) return;
    const heads = {
      welcome: ["welcome_h", "welcome_p"], required: ["req_h", "req_p"], features: MANAGE ? ["manage_h", "manage_p"] : ["feat_h", "feat_p"],
      summary: ["sum_h", "sum_p"], install: ["inst_h", "inst_p"],
      finish: [prog && prog.state === "done" ? ((prog.steps || []).some((s) => s.state === "warn") ? "fin_warn" : "fin_ok") : "fin_fail", ""],
    };
    $("kicker").textContent = `${page + 1} / ${PAGES.length} · ${t(PAGE_KEY[name])}`;
    $("h").textContent = t(heads[name][0]);
    $("p").textContent = heads[name][1] ? t(heads[name][1]) : "";
    const scroll = $("body").scrollTop;
    const logEl = $("log");
    const logAtEnd = logEl ? logEl.scrollTop + logEl.clientHeight >= logEl.scrollHeight - 8 : true;
    $("body").innerHTML = views[name]();
    $("body").scrollTop = scroll;
    const nl = $("log");
    if (nl && logAtEnd) nl.scrollTop = nl.scrollHeight;
    const back = $("back"), next = $("next");
    back.textContent = t("back");
    back.style.visibility = page > 0 && !["install", "finish"].includes(name) ? "visible" : "hidden";
    next.disabled = false;
    if (name === "summary") next.textContent = !pending().length && removals().length ? t("apply") : t("install");
    else if (name === "install") { next.textContent = t("next"); next.disabled = !prog || prog.state === "running"; }
    else if (name === "finish") next.textContent = prog && prog.state === "done" ? t("launch") : t("close");
    else next.textContent = t("next");
    $("foot-note").textContent = name === "install" && prog && prog.state === "running" ? t("keep_open") : name === "features" ? `${t("sum_download")}: ${size(pending().reduce((a, it) => a + (it.mb || 0), 0))}${removals().length ? ` · ${t("sum_remove")}: ${removals().length}` : ""}` : "";
    bindBody();
  }

  function bindBody() {
    document.querySelectorAll("[data-preset]").forEach((b) => b.addEventListener("click", () => { applyPreset(b.dataset.preset); render(); }));
    document.querySelectorAll("input[data-mod]").forEach((c) => c.addEventListener("change", () => { toggle(c.dataset.mod, c.checked); render(); }));
    const tl = $("toggle-log");
    if (tl) tl.addEventListener("click", () => { showLog = !showLog; render(); });
    const ol = $("open-log");
    if (ol) ol.addEventListener("click", () => api("/api/open-log", {}).catch(() => {}));
  }

  async function poll() {
    clearTimeout(pollTimer);
    try {
      prog = await api("/api/progress");
      lost = 0;
    } catch {
      lost += 1;
      if (lost > 5) { $("foot-note").textContent = t("conn_lost"); }
    }
    if (prog && (prog.state === "done" || prog.state === "failed")) {
      page = PAGES.indexOf("finish");
      render();
      return;
    }
    render();
    pollTimer = setTimeout(poll, 800);
  }

  $("next").addEventListener("click", async () => {
    const name = PAGES[page];
    if (name === "summary") {
      const admin = pending().filter((it) => S.admin_needed.includes(it.id));
      if (admin.length && !window.confirm(`${t("sum_admin")}\n\n${admin.map(title).join(", ")}`)) return;
      const gone = removals();
      if (gone.length && !window.confirm(`${t("rm_confirm")}\n\n${gone.map(title).join(", ")}`)) return;
      $("next").disabled = true;
      try {
        await api("/api/install", { modules: [...chosen], remove: gone.map((it) => it.id), profile: preset || S.profile, lang: lang === "tr" ? "tr" : "en" });
      } catch { $("next").disabled = false; return; }
      page += 1;
      render();
      poll();
      return;
    }
    if (name === "finish") {
      if (prog && prog.state === "done") await api("/api/launch", {}).catch(() => {});
      await api("/api/close", {}).catch(() => {});
      window.close();
      return;
    }
    if (page < PAGES.length - 1) { page += 1; render(); $("body").scrollTop = 0; }
  });
  $("back").addEventListener("click", () => { if (page > 0) { page -= 1; render(); } });
  $("lang").addEventListener("change", (e) => { lang = e.target.value; try { localStorage.setItem("aiiq_setup_lang", lang); } catch { /* private mode */ } render(); });
  window.addEventListener("beforeunload", (e) => { if (prog && prog.state === "running") { e.preventDefault(); e.returnValue = ""; } });
  setInterval(() => api("/api/ping").catch(() => {}), 3000);

  async function boot() {
    I18N = await (await fetch("/i18n.json")).json();
    let saved = "";
    try { saved = localStorage.getItem("aiiq_setup_lang") || ""; } catch { /* private mode */ }
    const nav = (navigator.language || "en").slice(0, 2).toLowerCase();
    lang = [params.get("lang"), saved, nav].find((x) => LANGS.includes(x)) || "en";
    $("lang").innerHTML = LANGS.map((l) => `<option value="${l}" ${l === lang ? "selected" : ""}>${esc(I18N._names[l])}</option>`).join("");
    render();
    S = await api("/api/state");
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
