import { useEffect, useState, useSyncExternalStore } from "react";
import { AlertTriangle, ArrowUpCircle, ChevronDown, CircleOff, Download, Hand, Loader2, RefreshCw, ShieldAlert, X } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { formatPercent } from "../lib/fileTypes";
import { bytes, clock } from "./ProcProgress";
import { Button, Toggle } from "./ui";
import { Advanced, Card, Page, Row } from "./settings/parts";

// Modules of this installation (2026-12-15). installer.py is the one source: /api/modules runs its --status-json and
// the "Add / remove" button starts the same setup wizard the first install used (in manager mode), so the app and the
// wizard always show the same modules. Features whose module is missing stay passive and say so (ModuleNotice) with a
// button that opens the manager.
// Both states live outside the components: a page that is left and opened again shows the same work still going on,
// and every notice follows what the manager installed.
const box = (state) => {
  const subs = new Set();
  const sub = (f) => { subs.add(f); return () => subs.delete(f); };
  return { get: () => state, set: (p) => { state = { ...state, ...p }; subs.forEach((f) => f()); }, use: () => useSyncExternalStore(sub, () => state) };
};
const tt = (...a) => useStore.getState().t(...a);
const say = (...a) => useStore.getState().notify(...a);

// ---- what is installed (the check takes a few seconds: one answer for every pane and notice)
const mods = box({ d: null, busy: false, err: "" });
let pending = null;
export function loadModules(fresh = false) {
  if (mods.get().d && !fresh) return Promise.resolve(mods.get().d);
  if (pending && !fresh) return pending;
  mods.set({ busy: true, err: "" });
  const mine = api.get(`/api/modules${fresh ? "?fresh=1" : ""}`)
    .then((d) => { if (pending === mine) mods.set({ d }); return d; })
    .catch((e) => { if (pending === mine) mods.set({ err: String(e?.message || e) }); throw e; })
    .finally(() => { if (pending === mine) { pending = null; mods.set({ busy: false }); } });
  pending = mine;
  return mine;
}
const readModules = (fresh) => loadModules(fresh).catch(() => {});

let watching = 0, managerUrl = "";
export async function openManager() {
  // opened at the click: after the wizard's start (some seconds) the browser would block the window
  const w = window.open("", "aiiq-modules", "width=1040,height=760");
  let blank = false;
  try { blank = !!w && w.location.href === "about:blank"; } catch { /* the manager is already in it */ }
  let r;
  try { r = await api.post("/api/modules/manager", {}); } catch (e) { if (blank) w.close(); throw e; }
  if (!w) throw new Error(tt("mod_popup"));
  if (blank || r.url !== managerUrl) w.location.href = r.url; else w.focus();
  managerUrl = r.url;
  clearInterval(watching);
  watching = setInterval(() => {
    if (!w.closed) return;
    clearInterval(watching);
    readModules(true); loadUpdates(); // what was added or removed there
  }, 1000);
}

// ---- updates (2026-12-22). The server does them one after another and says what is at work; this follows it, also
// while another page is open.
const upd = box({ u: null, level: "" });
let timer = 0;
function takeUpdates(u) {
  const old = upd.get().u;
  upd.set({ u });
  const at = (x) => new Set([x?.now, ...(x?.queue || [])].filter(Boolean));
  const left = at(u), ended = [...at(old)].filter((id) => !left.has(id));
  for (const id of ended) {
    const p = u.items.find((x) => x.id === id) || {};
    if (p.result === "ok") say(tt("upd_done", { name: p.name, v: p.installed || "" }), "ok");
    else if (p.result === "busy") say(tt("upd_busy", { name: p.name }), "error");
    else if (p.result === "cancelled") say(tt("upd_cancelled", { name: p.name }), "ok");
    else if (p.result === "declined") say(tt("upd_declined", { name: p.name }), "error");
    else if (p.result === "failed") say(`${p.name}: ${tt("upd_failed")}`, "error", p.output || "");
  }
  if (ended.length && !left.size) readModules(true);
  follow(1500);
}
function follow(ms) {
  const { u, level } = upd.get();
  clearTimeout(timer);
  if (u?.checking || u?.now || u?.queue?.length || u?.level_now?.api || level) timer = setTimeout(loadUpdates, ms);
}
function loadUpdates() {
  return api.get("/api/modules/updates").then(takeUpdates).catch(() => {
    follow(6000);
    if (!upd.get().u) timer = setTimeout(loadUpdates, 6000); // the app is restarting
  });
}
function checkUpdates() {
  upd.set({ u: { ...upd.get().u, checking: true } });
  return api.get("/api/modules/updates?check=1").then(takeUpdates)
    .catch((e) => { say(tt("upd_check_failed"), "error", e.message); return loadUpdates(); });
}
const startUpdate = (id) => {
  const u = upd.get().u;
  const ids = id === "all" ? u.items.filter(isBehind).map((p) => p.id) : [id];
  upd.set({ u: { ...u, queue: [...new Set([...(u.queue || []), ...ids])] } });
  return api.post(`/api/modules/updates/${id}`, {}).then(takeUpdates)
    .catch((e) => { upd.set({ u }); say(tt("upd_failed"), "error", e.message); });
};
const cancelUpdate = (id) => api.del(`/api/modules/updates/${id}`).then(takeUpdates).catch((e) => say(tt("upd_failed"), "error", e.message));
async function setAuto(id, on) {
  const put = (v) => upd.set({ u: { ...upd.get().u, items: upd.get().u.items.map((p) => (p.id === id ? { ...p, auto: v } : p)) } });
  put(on);
  try { takeUpdates(await api.put(`/api/modules/updates/${id}/auto`, { on })); } catch (e) { put(!on); say(tt("save_failed"), "error", e.message); }
}

// ---- programs that serve something: what runs now, read from the program itself, and a switch that starts / stops it
const NAMES = { ollama: "Ollama", lmstudio: "LM Studio", llamacpp: "llama.cpp", colibri: "Colibri", docker: "Docker Desktop", searxng: "SearXNG", wsl: "WSL" };
const pow = box({ s: null });
const loadPower = () => api.get("/api/modules/power").then((s) => pow.set({ s })).catch(() => {});
async function setPower(id, on) {
  const st = useStore.getState(), was = pow.get().s, row = was[id];
  if (!on && id === "docker" && !(await st.confirm({ title: tt("pw_docker_q"), message: row.containers ? tt("pw_docker_msg", { n: row.containers }) : "", confirmLabel: tt("pw_stop"), danger: true }))) return;
  pow.set({ s: { ...was, [id]: { ...row, run: on ? "starting" : "stopping", error: "" } } });
  try { pow.set({ s: await api.post(`/api/modules/power/${id}`, { on }) }); } catch (e) { say(tt("pw_failed", { name: NAMES[id] }), "error", e.message); loadPower(); }
}
function Power({ local }) {
  const t = useT();
  const { s } = pow.use();
  const tick = useStore((x) => x.localTick);
  const moving = Object.values(s || {}).some((r) => /ing$/.test(r.run));
  useEffect(() => { loadPower(); }, [tick]);
  useEffect(() => {
    const id = setInterval(() => { if (!document.hidden) loadPower(); }, moving ? 2000 : 12000);
    return () => clearInterval(id);
  }, [moving]);
  if (!s || !Object.keys(s).length) return null;
  return (
    <Card title={t("pw_title")} desc={t("pw_desc")}>
      <div className="grid gap-2.5 p-4 @2xl:grid-cols-2 @5xl:grid-cols-3 @md:px-5">
        {Object.entries(s).map(([id, r]) => {
          const on = r.run === "on", going = r.run === "starting" || r.run === "stopping";
          const more = on ? (r.models?.length ? t("pw_models", { m: r.models.join(", ") }) : r.containers ? t("pw_containers", { n: r.containers }) : (r.systems || []).join(", "))
            : r.run === "off" && (r.start ? r.waits && t("pw_waits") : t("pw_waits_model"));
          const state = t({ on: "pw_on", off: "pw_off", starting: "pw_starting", stopping: "pw_stopping" }[r.run] || "pw_unknown");
          return (
            <div key={id} data-power={id} className="flex items-center gap-3 rounded-xl border border-line px-3.5 py-3">
              <span className={`h-2 w-2 shrink-0 rounded-full ${on ? "bg-ok" : going ? "animate-pulse bg-warn" : "bg-subtle/50"}`} />
              <div className="min-w-0 flex-1">
                <div className="truncate text-[13px] font-medium">{NAMES[id]}</div>
                <div className={`truncate text-xs ${r.error ? "text-danger" : "text-muted"}`} title={r.error || (r.fixed ? t("pw_wsl") : more || state)}>{r.error ? r.error : `${state}${more ? ` · ${more}` : ""}`}</div>
              </div>
              {going ? <Loader2 size={15} className="shrink-0 animate-spin text-muted" />
                : local && !r.fixed && (r.start || on) && <Toggle checked={on} label={`${NAMES[id]}: ${state}`} onChange={(v) => setPower(id, v)} />}
            </div>
          );
        })}
      </div>
    </Card>
  );
}
async function setLevel(api_, on) {
  upd.set({ level: api_ });
  follow(1500); // a level not installed yet downloads: its progress on the row
  try {
    const r = await api.put(`/api/mobile/levels/${api_}`, { on });
    if (r.result === "ok") say(tt(on ? "lvl_on_done" : "lvl_off_done", { v: api_ }), "ok");
    else say(tt("upd_failed"), "error", r.output || "");
  } catch (e) { say(tt("upd_failed"), "error", e.message); }
  upd.set({ level: "" });
  loadUpdates();
}
const isBehind = (p) => p.found && p.outdated && !p.managed;

const size = (mb) => (mb >= 1000 ? `${(mb / 1000).toFixed(1)} GB` : `${Math.round(mb)} MB`);
const modKey = (id) => `mod_${id.replace(/\./g, "_")}`;

// One installed program: its name, its version, and whether it updates itself
function Line({ name, title, version, p, sub, missing, local }) {
  const t = useT();
  const v = !p ? version
    : p.managed === "desktop" ? t("upd_desktop", { v: p.installed })
    : p.managed === "system" ? t("upd_system", { v: p.installed })
    : p.installed || (p.checked_at ? t("upd_error") : t("upd_never"));
  const unknown = p && !p.managed && p.checked_at && p.installed && !p.latest;
  return (
    <div className={`flex min-h-[38px] items-center gap-3 py-1.5 pe-4 text-[12.5px] @md:pe-5 ${sub ? "ps-9 @md:ps-10" : "ps-4 @md:ps-5"}`}>
      <span className="min-w-0 flex-1 truncate" title={title || ""}>{name}</span>
      <span className={`max-w-[45%] truncate text-end tabular-nums ${missing ? "text-danger" : "text-muted"}`} title={unknown ? t("upd_unknown") : typeof v === "string" ? v : ""}>
        {v}{unknown && <AlertTriangle size={11} className="ms-1 inline text-warn" />}
      </span>
      <span className={MODE}>{p && !p.managed && <Mode p={p} disabled={!local} />}</span>
    </div>
  );
}
const MODE = "flex w-[116px] shrink-0 justify-end";
// Said in words, not with a switch: a switch beside a program's name read as "the program is off"
function Mode({ p, disabled }) {
  const t = useT();
  const I = p.auto ? RefreshCw : Hand;
  return (
    <button type="button" disabled={disabled} aria-pressed={!!p.auto} onClick={() => setAuto(p.id, !p.auto)} aria-label={`${p.name}: ${t(p.auto ? "upd_mode_auto" : "upd_mode_hand")}`}
      title={[t("upd_mode_tip"), p.admin && t("upd_admin_hint")].filter(Boolean).join("\n")}
      className={`inline-flex max-w-full items-center gap-1.5 rounded-lg border px-2 py-1 text-[11.5px] font-medium transition disabled:cursor-default ${p.auto ? "border-accent/40 bg-accent-soft text-accent" : "border-line text-muted enabled:hover:bg-hover enabled:hover:text-fg"}`}>
      <I size={11} className="shrink-0" /><span className="truncate">{t(p.auto ? "upd_mode_auto" : "upd_mode_hand")}</span>
    </button>
  );
}

// Android levels: switched on / off by the user, never updated; on brings the level's Gradle and JDK, and only the
// levels that are on reach the models (mobile_info)
function Levels({ p, u, level }) {
  const t = useT();
  const now = u.level_now;
  const [open, setOpen] = useState(false);
  const shown = open || !!now?.api || !!level;
  const on = (p.levels || []).filter((l) => l.on).map((l) => l.api);
  return (
    <div>
      <button type="button" onClick={() => setOpen(!shown)} aria-expanded={shown}
        className="flex min-h-[38px] w-full items-center gap-3 py-1.5 pe-4 ps-9 text-start text-[12.5px] hover:bg-hover/60 @md:pe-5 @md:ps-10">
        <span className="min-w-0 flex-1 truncate">{t("lvl_title")}</span>
        <span className="truncate text-muted">{on.join(", ") || "-"}</span>
        <span className={MODE}><ChevronDown size={14} className={`text-subtle transition ${shown ? "rotate-180" : ""}`} /></span>
      </button>
      {shown && (
        <div className="space-y-0.5 pb-2 pe-4 ps-9 @md:pe-5 @md:ps-10">
          <p className="pb-1 text-[11.5px] leading-snug text-subtle">{t("lvl_hint")}</p>
          {(p.levels || []).map((l) => {
            const at = now?.api === l.api;
            const note = at ? `${formatPercent(now.pct)} · ${now.detail}` : [!l.installed && t("lvl_not_installed"), l.on && l.gradle && !l.gradle_ok && t("lvl_gradle_missing", { v: l.gradle }),
              !l.verified && t("lvl_docs"), p.primary === l.api && t("lvl_primary")].filter(Boolean).join(" · ");
            return (
              <div key={l.api} className="flex min-h-[34px] items-center gap-3 text-[12px]">
                <span className="shrink-0 font-medium">Android {l.api}</span>
                <span className="min-w-0 flex-1 truncate text-muted" title={t("lvl_set", { gradle: l.gradle || "-", jdk: (l.jdk || "-").replace(" or ", " / "), agp: l.agp || "-" })}>{note}</span>
                {at || level === l.api ? <Loader2 size={13} className="shrink-0 animate-spin text-muted" />
                  : <Toggle checked={!!l.on} label={`Android ${l.api}`} disabled={!u.local || !!level || !!now?.api || (!l.installed && !l.known)} onChange={(v) => setLevel(l.api, v)} />}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

// what the update at work is doing: the download in numbers, or what it waits for
function Step({ s }) {
  const t = useT();
  if (!s) return <div className="text-xs text-muted">{t("upd_running")}</div>;
  if (s.phase !== "download") return <div className={`text-xs ${s.phase === "admin" ? "font-medium text-warn" : "text-muted"}`}>{t(s.phase === "admin" ? "upd_ph_admin" : s.phase === "check" ? "upd_checking" : "upd_ph_install")}</div>;
  const pct = s.total ? (s.done / s.total) * 100 : 0;
  return (
    <div>
      <div className="flex flex-wrap gap-x-3 text-xs tabular-nums text-muted">
        <span>{t("upd_ph_download")}{s.total ? ` ${formatPercent(pct)}` : "…"}</span>
        {s.total > 0 && <span>{bytes(s.done)} / {bytes(s.total)}</span>}
        {s.speed > 0 && <span>{bytes(s.speed)}/s</span>}
        {s.speed > 0 && s.total > 0 && <span>{t("upd_eta", { t: clock((s.total - s.done) / s.speed) })}</span>}
      </div>
      <div role="progressbar" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100} className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-hover"><div className="h-full rounded-full bg-accent transition-[width] duration-700" style={{ width: `${pct}%` }} /></div>
    </div>
  );
}

function Updates({ u }) {
  const t = useT();
  if (!u?.items) return <Card title={t("upd_title")}><div className="grid h-16 place-items-center"><Loader2 size={15} className="animate-spin text-accent" /></div></Card>;
  const at = new Set([u.now, ...(u.queue || [])].filter(Boolean));
  const rows = u.items.filter((p) => at.has(p.id) || (p.found && !p.managed && (p.outdated || p.result === "failed")));
  const waiting = rows.filter((p) => isBehind(p) && !at.has(p.id));
  const blind = u.items.some((p) => p.found && !p.managed && p.checked_at && p.installed && !p.latest);
  const head = !u.checked_at ? t("upd_summary_never") : rows.length ? t("upd_summary_n", { n: rows.length }) : t(blind ? "upd_summary_blind" : "upd_summary_ok");
  return (
    <Card title={t("upd_title")} desc={u.checked_at ? `${head} · ${t("upd_last", { t: new Date(u.checked_at * 1000).toLocaleString(document.documentElement.lang || undefined, { dateStyle: "medium", timeStyle: "short" }) })}` : head}
      action={(
        <div className="flex flex-wrap gap-2">
          <Button variant="ghost" onClick={checkUpdates} disabled={u.checking || !!u.now}><RefreshCw size={13} className={u.checking ? "animate-spin" : ""} />{t(u.checking ? "upd_checking" : "upd_check")}</Button>
          {waiting.length > 1 && u.local && <Button variant="primary" onClick={() => startUpdate("all")} disabled={u.checking}><ArrowUpCircle size={13} />{t("upd_all", { n: waiting.length })}</Button>}
        </div>
      )}>
      {rows.map((p) => (
        <div key={p.id} className="flex items-center gap-3 px-4 py-2.5 @md:px-5">
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-1.5 text-[13px] font-medium"><span className="truncate">{p.name}</span>
              {p.admin && <ShieldAlert size={12} className="shrink-0 text-subtle" aria-label={t("upd_admin")}><title>{t("upd_admin_hint")}</title></ShieldAlert>}</div>
            <div className="truncate text-xs tabular-nums text-muted"><bdi dir="ltr">{p.installed || "?"}{p.latest && p.latest !== p.installed ? ` → ${p.latest}` : ""}</bdi></div>
            {u.now === p.id && <div className="mt-1.5"><Step s={u.step} /></div>}
            {p.result === "failed" && !at.has(p.id) && <div className="truncate text-xs text-danger" title={p.output}>{t("upd_failed")}{p.output ? `: ${p.output}` : ""}</div>}
          </div>
          {at.has(p.id) ? (
            <span className="flex shrink-0 items-center gap-2 text-[12.5px] text-muted">
              {u.now === p.id ? <Loader2 size={14} className="animate-spin" /> : t("upd_queued")}
              {u.local && (u.now !== p.id || u.step?.phase === "download") && <Button onClick={() => cancelUpdate(p.id)}><X size={13} />{t("cancel")}</Button>}
            </span>
          )
            : u.local && <Button className="shrink-0" onClick={() => startUpdate(p.id)} disabled={u.checking}>{t(p.result === "failed" ? "rc_retry" : "upd_update")}</Button>}
        </div>
      ))}
    </Card>
  );
}

// A passive feature: shown where the feature lives when its module is not installed.
export function ModuleNotice({ need, className = "" }) {
  const t = useT();
  const { d } = mods.use();
  const [busy, setBusy] = useState(false);
  useEffect(() => { readModules(); }, []);
  if (!d || d.installed.includes(need)) return null;
  return (
    <div className={`flex flex-wrap items-center gap-2 rounded-xl border border-warn/40 bg-warn/10 px-3 py-2 text-[12.5px] ${className}`}>
      <CircleOff size={14} className="shrink-0 text-warn" />
      <span className="min-w-0 flex-1">{t("mod_passive", { name: t(modKey(need)) })}</span>
      <Button onClick={() => { setBusy(true); openManager().catch((e) => say(tt("mod_open_failed"), "error", e.message)).finally(() => setBusy(false)); }}>
        {busy ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}{t("mod_install")}
      </Button>
    </div>
  );
}

const DEPS = { python: "Python", git: "Git", gh: "GitHub CLI", node: "Node.js" };

export default function ModulesPane() {
  const t = useT();
  const { d, busy, err } = mods.use();
  const { u, level } = upd.use();
  const [opening, setOpening] = useState(false);
  const autos = useStore((s) => JSON.stringify(s.settings?.module_updates || 0)); // switched in another window
  useEffect(() => { readModules(); }, []);
  useEffect(() => { loadUpdates(); }, [autos]);
  const manage = () => { setOpening(true); openManager().catch((e) => say(tt("mod_open_failed"), "error", e.message)).finally(() => setOpening(false)); };

  const on = (id) => d.installed.includes(id);
  const found = (u?.items || []).filter((p) => p.found);
  const groups = (d?.groups || []).filter((g) => g.id !== "core").map((g) => ({ ...g, items: g.items.filter((it) => !it.id.startsWith("tts.")), packs: g.items.filter((it) => it.id.startsWith("tts.")) }));
  // a program installed some other way is in the list above, not here (the JDK's PATH entry and the SDK are more than their part)
  const there = (id) => !["java.env", "mobile.sdk"].includes(id) && found.some((p) => p.module === id);
  const missing = d ? groups.flatMap((g) => g.items.filter((it) => !on(it.id) && !there(it.id))) : [];
  const listed = new Set(d ? groups.flatMap((g) => g.items.filter((it) => on(it.id)).map((it) => it.id)) : []);
  // parts of no installed module (Git, Node, Ollama, cloudflared ...) are the base tools; Android levels stay reachable without the SDK
  const base = found.filter((p) => !listed.has(p.module) && p.managed !== "levels");
  const levels = found.find((p) => p.managed === "levels");
  const caption = (text) => <div className="bg-hover/40 px-4 py-1.5 text-[11.5px] font-medium text-muted @md:px-5">{text}</div>;

  return (
    <Page>
      {u && !u.local && <p className="px-1 text-[12.5px] text-muted">{t("mod_only_pc")}</p>}
      <Power local={!!u?.local} />
      <Updates u={u} />
      <Card title={t("mod_title")} desc={t("mod_desc")} action={(
        <div className="flex gap-1.5">
          <button onClick={() => readModules(true)} disabled={busy} title={t("mod_refresh")} aria-label={t("mod_refresh")} className="rounded-xl p-2 text-muted hover:bg-hover hover:text-fg"><RefreshCw size={14} className={busy ? "animate-spin" : ""} /></button>
          {u?.local && <Button onClick={manage} disabled={opening}>{opening ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}{t("mod_open")}</Button>}
        </div>
      )}>
        {err && <div className="px-5 py-3 text-[12.5px] text-danger">{t("mod_check_failed")}<span className="block break-words text-xs text-muted">{err}</span></div>}
        {!d && !err && <div className="px-5 py-4 text-[12.5px] text-muted"><Loader2 size={13} className="me-1.5 inline animate-spin" />{t("mod_checking")}</div>}
        {d && (
          <>
            <div className="@[1240px]:grid @[1240px]:grid-cols-2 @[1240px]:divide-x @[1240px]:divide-line rtl:divide-x-reverse">
            {[0, 1].map((side) => (
            <div key={side} className={`min-w-0 divide-y divide-line ${side ? "border-t border-line @[1240px]:border-t-0" : ""}`}>
            <div className={`flex items-center gap-3 px-4 py-2 text-[11.5px] font-medium text-subtle @md:px-5 ${side ? "hidden @[1240px]:flex" : ""}`}>
              <span className="min-w-0 flex-1">{t("mod_col_program")}</span><span>{t("mod_col_version")}</span><span className={MODE} title={t("upd_mode_tip")}>{t("mod_col_update")}</span>
            </div>
            {!side && <div>
              {caption(t("upd_base_tools"))}
              {(d.deps || []).filter((x) => !base.some((p) => p.id === x.id)).map((x) => (
                <Line key={x.id} name={DEPS[x.id] || x.id} version={(x.version || "").replace(/^[a-z ]*v?(?=\d)/i, "").split(" ")[0] || t(x.ok ? "mod_present" : "mod_missing")} missing={!x.ok} />
              ))}
              {base.map((p) => <Line key={p.id} name={p.name} p={p} local={u?.local} />)}
            </div>}
            {groups.filter((g) => ["mobile", "voice", "agents"].includes(g.id) === !!side).map((g) => {
              const items = g.items.filter((it) => on(it.id));
              const packs = g.packs.filter((it) => on(it.id)).length;
              if (!items.length && !packs) return null;
              return (
                <div key={g.id}>
                  {caption(t(`mod_g_${g.id}`))}
                  {items.map((it) => {
                    const own = found.filter((p) => p.module === it.id), app = d.bundled?.[it.id]?.app;
                    const title = app ? t("mod_bundled_why", { a: app }) : t(`${modKey(it.id)}_d`);
                    if (own.length === 1 && own[0].managed !== "levels") return <Line key={it.id} name={own[0].name} title={title} p={own[0]} local={u?.local} />;
                    return (
                      <div key={it.id}>
                        <Line name={t(modKey(it.id))} title={title} version={app ? t("mod_bundled", { a: app }) : t("mod_present")} />
                        {own.map((p) => (p.managed === "levels" ? <Levels key={p.id} p={p} u={u} level={level} /> : <Line key={p.id} sub name={p.name} p={p} local={u?.local} />))}
                      </div>
                    );
                  })}
                  {packs > 0 && (
                    <Row tight label={<span className="text-[12.5px] font-normal">{t("mod_packs", { n: packs, all: g.packs.length })}</span>}>
                      <Button variant="ghost" onClick={() => useStore.setState({ settingsTab: "voices" })}>{t("set_voices")}</Button>
                    </Row>
                  )}
                </div>
              );
            })}
            </div>
            ))}
            </div>
            {missing.length > 0 && (
              <Advanced title={t("mod_missing_n", { n: missing.length })} desc={t("mod_missing_d")}>
                {missing.map((it) => (
                  <div key={it.id}>
                    <Row tight label={t(modKey(it.id))} desc={t(`${modKey(it.id)}_d`)}>{it.mb ? <span className="text-[12px] tabular-nums text-muted">{size(it.mb)}</span> : null}</Row>
                    {it.id === "mobile.sdk" && levels && <Levels p={levels} u={u} level={level} />}
                  </div>
                ))}
              </Advanced>
            )}
          </>
        )}
      </Card>
    </Page>
  );
}
