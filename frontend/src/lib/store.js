import { applyOffice, EMPTY } from "../office/state";
import { waitForApp } from "./appMove";
import { create } from "zustand";
import { copyText } from "./clipboard";
import { api, setErrorTranslator } from "./api";
import { explain } from "./errors";
import { docKind, formatTokens, isAudio, isImage, isSqlite, isTextFile, isVideo, isWebPage } from "./fileTypes";
// Static: the chat, settings and voice library import speech.js directly, so a dynamic import here split nothing off
// and only made Vite warn on every build.
import * as speech from "./speech";
import { pendingBell } from "./notify";
import { addToDraft } from "./drafts";

// The device's position for map searches (the browser asks the user's permission once; Wi-Fi/GPS through the OS).
function answerLocation(id) {
  const send = (body) => api.post(`/api/location/${id}`, body).catch(() => {});
  if (!navigator.geolocation) { send({ error: "geolocation not supported" }); return; }
  navigator.geolocation.getCurrentPosition(
    (pos) => send({ lat: pos.coords.latitude, lon: pos.coords.longitude, accuracy: pos.coords.accuracy }),
    (err) => send({ error: err.code === 1 ? "permission denied" : err.code === 3 ? "timeout" : "position unavailable" }),
    { enableHighAccuracy: true, timeout: 15000, maximumAge: 120000 },
  );
}

// Throttle for the live "context" event's periodic full resync (see applyEvents): the quick per-event patch below
// only ever touches `used`, so if the running model changes mid-task (quota auto-switch) its window/threshold
// would otherwise stay stale until the panel is opened - this keeps them in sync without refetching every tick.
let _ctxResyncAt = 0;
let _ctxLiveAt = 0; // revision of the last live context event
let _turnStats = null; // the parts of the current turn's request (live context events add the output to them)

const readB64 = (file) => new Promise((res) => {
  const r = new FileReader();
  r.onload = () => res(String(r.result).split(",")[1]);
  r.readAsDataURL(file);
});

// First start: the browser/OS language if a translation exists, otherwise English.
export function detectLanguage(available) {
  const codes = new Map(available.map((l) => [l.code.toLowerCase(), l.code])); // "zh-TW" and the browser's "zh-tw"
  for (const tag of navigator.languages?.length ? navigator.languages : [navigator.language || "en"]) {
    const full = (tag || "").toLowerCase();
    if (codes.has(full)) return codes.get(full);
    const base = full.split("-")[0];
    if (codes.has(base)) return codes.get(base);
  }
  return "en";
}

const PAGE = 30; // messages per page when a chat opens / while scrolling up
const PREFS_KEY = "aiiq.prefs";
const loadPrefs = () => { try { return JSON.parse(localStorage.getItem(PREFS_KEY)) || {}; } catch { return {}; } };
const savePrefs = (p) => { try { localStorage.setItem(PREFS_KEY, JSON.stringify(p)); } catch {} };
const RTL_LANGS = new Set(["ar", "fa", "he", "ur", "ps", "sd", "ug", "yi", "dv", "ku"]);
{ // the saved language's direction before the first paint (its dictionary is cached too), so an Arabic page never flashes LTR
  const l = String(loadPrefs().lang || "").split("-")[0];
  if (l) { document.documentElement.lang = l; document.documentElement.dir = RTL_LANGS.has(l) ? "rtl" : "ltr"; }
}
// The language pack of the last visit: the first screen is drawn in it at once. It used to come only after the
// settings, projects and the whole chat list, so the app showed raw keys (new_chat, welcome_hi) at every start and
// kept them while the server was not answering yet (user 2026-12-13). The fresh copy replaces it a moment later.
const DICT_KEY = "aiiq.dict";
const cachedDict = (code) => {
  try {
    const c = JSON.parse(localStorage.getItem(DICT_KEY));
    return c && c.code === code && c.dict && typeof c.dict === "object" ? c.dict : {};
  } catch { return {}; }
};
const cacheDict = (code, dict) => { try { localStorage.setItem(DICT_KEY, JSON.stringify({ code, dict })); } catch { /* full */ } };

// The same chat open in two windows of this browser: one of them reads the answer aloud, the one in front first
function sayOnce(id, say) {
  if (!navigator.locks) { say(); return; }
  setTimeout(() => navigator.locks.request(`aiiq-say-${id}`, { ifAvailable: true }, (lock) => {
    if (!lock) return undefined;
    say();
    return new Promise((done) => setTimeout(done, 5000));
  }).catch(() => {}), document.hasFocus() ? 0 : document.hidden ? 800 : 400);
}

const fmtBytes = (v) => {
  const u = ["B", "KB", "MB", "GB", "TB"];
  let i = 0, n = v || 0;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i += 1; }
  return `${n.toFixed(i < 2 ? 0 : 1)} ${u[i]}`;
};

export const emptyRun = (extra = {}) => ({ id: null, text: "", steps: [], todos: [], approvals: [], queue: [], status: "starting", error: null, role: null, started: Date.now(), ...extra });

// Runs are kept per session, so a run keeps streaming in the background while another chat is open.
// What browsers say when a request cannot reach the app at all (Chrome, Firefox, Safari)
const BROWSER_DOWN = /^(TypeError: )?(failed to fetch|networkerror when attempting to fetch resource\.?|load failed|network error)$/i;

const endedTick = {}; // per chat: how many tasks this page saw end (openSession: did one end while the chat was loading?)
let saving = 0, saveTurn = Promise.resolve(); // settings changes on their way (updateSettings)
// The server's own merge (backend config._merge): objects by key, everything else replaced, null removes a key
const plain = (x) => x && typeof x === "object" && !Array.isArray(x);
function mergeSettings(base, patch) {
  const out = { ...(base || {}) };
  for (const [k, v] of Object.entries(patch || {})) {
    if (v === null) delete out[k];
    else out[k] = plain(v) ? mergeSettings(plain(out[k]) ? out[k] : {}, v) : v;
  }
  return out;
}

let making = null; // the chat that is being created for a first message or file
const quotesOf = new Map(); // chat id ('' = the new one) -> its quotes

let studioRef = null; // the open Video Studio: saves its project and tells what is on it
export const setStudioRef = (f) => { studioRef = f; };

export const useStore = create((set, get) => ({
  view: "chat",
  sidebarOpen: false,
  projectsOpen: true,
  editorOpen: false,
  openFileOff: "", // the editor tab the user left out of the next messages (ChatBits OpenFileChip)
  panel: null,
  connected: false,
  prefs: { theme: "system", ...loadPrefs() },
  dict: cachedDict(loadPrefs().lang),
  settings: null,
  models: {},
  cliAgents: [{ id: "codex", name: "Codex CLI", pid: "codex-cli" }, { id: "claude", name: "Claude Code", pid: "claude-code" }, { id: "agy", name: "Antigravity CLI", pid: "antigravity-cli" }], // replaced by /api/external-agents/list
  modelStatus: null, // { model, state, message } for local model switching
  catalog: { skills: [], agents: [] },
  mcpTools: [], // [{name: "server/tool", description}] of the running MCP servers (the composer's # picker)
  mcpTool: null, // a tool sent from Settings > MCP > Try to the composer
  // Workflow Studio: live runs ({run_id: {workflow_id, status, nodes: {node_id: {status, output, error, files}}}}),
  // approval cards of workflow steps, and a counter the list watches to reload.
  wfLive: {},
  wfApprovals: [],
  wfTick: 0,
  wfOpen: null, // {wid, rid, file}: a notification leads to this run (WorkflowsView opens it)
  listTick: {}, // useListTick: what a page lists was changed in any window
  projects: [],
  sessions: [],
  expanded: {},
  sessionId: null,
  projectId: null,
  scope: "project",
  pendingPlace: null, // where the commands of a chat that does not exist yet will run (PlacePicker.jsx)
  localTick: 0, // a local model program started, stopped or took a model into memory
  placeTick: 0,
  messages: [],
  runs: {}, // sessionId -> live run
  context: null,
  attachments: [],
  talk: false, // live voice talk is on in the message box: answers are read aloud
  processes: {},
  logs: {},
  editor: { tabs: [], active: null },
  dialog: null, // { type, ... }
  toasts: [], // stacked, auto-dismissing system notifications
  net: { online: true }, // this computer's internet (backend netwatch.py): a drop pauses cloud tasks until it is back
  netToast: null,
  confirmState: null, // { title, message, confirmLabel, danger, resolve }
  saveState: { state: "idle", at: null, error: null }, // settings persistence indicator
  lastSeq: 0,
  boot: "", // the backend's start id: a different one after a reconnect means the app restarted (see socket.js)
  fileScope: "", // Files: "" = the chat's or project's folder, "mcp" = the folders of the programs connected over MCP
  fsTick: 0, // bumps whenever an agent writes/deletes a file -> file manager refreshes at once
  memoryTick: 0, // bumps when a memory note is saved or deleted (by the model, the app or the user)
  ledgerTick: 0,
  workmemTick: 0,
  serversTick: 0, // bumps when a server / WSL site starts, stops or is served -> Servers list reloads at once

  setView: (view) => set({ view, sidebarOpen: false }),
  // A folder named in an answer ([kutuphane](kutuphane/)) opens the Files page there; it was read as a file and the
  // server's bare "Not Found" came up (finding 1420). sid: the chat the folder belongs to, from the office.
  async openFolder(path, sid) {
    if (sid && sid !== get().sessionId) await get().openSession(sid);
    set({ filesGo: String(path || "").replace(/^\.?\//, "").replace(/\/+$/, ""), fileScope: "" });
    get().setView("files");
  },
  toggle: (k) => set((s) => ({ [k]: !s[k] })),
  // Only this key is written over what is saved: a window opened earlier never puts back another window's old choice
  setPref: (k, v) => {
    savePrefs({ ...loadPrefs(), [k]: v });
    set((s) => ({ prefs: { ...s.prefs, [k]: v } }));
    if (k === "voiceReply" && !v) quietReply();
  },
  // The app's window was closed and it goes on in the background ("background"), or the user ended it ("end"): one small
  // notice, the page stays usable and requests that fail meanwhile say nothing (lib/appMove.js).
  appMove: "",
  modelsKnown: false, // the provider list was read once: an empty one now means that nothing is switched on
  bgOn: false, // "Run in the background" is on: a lost connection on this computer means the app comes back by itself
  moveApp(to) {
    if (get().appMove) return;
    const { t, boot, notify, dismiss } = get();
    const ended = to === "end";
    let id = ended ? notify(t("bg_ended"), "info", t("bg_ended_desc"), { sticky: true }) : null;
    set({ appMove: to });
    waitForApp({ boot, ended,
      late: () => { if (!ended) id = notify(t("bg_moving"), "busy", t("bg_moving_desc")); },
      done: (ok, changed) => {
        set({ appMove: "" });
        if (id) dismiss(id);
        if (!ok) notify(t("bg_slow"), "error", "", { sticky: true });
        else if (changed && id) notify(t("bg_back"), "ok");
      } });
  },
  notify(text, kind = "info", detail, { sticky = false, actions, code } = {}) {
    if (get().appMove && kind === "error") return "";
    // A browser's own network words from a direct fetch (media, voices, previews) - never shown in English
    const down = (s) => typeof s === "string" && BROWSER_DOWN.test(s.trim());
    if (down(text)) [text, detail] = [get().t("err_app_down"), detail && !down(detail) ? detail : ""];
    else if (down(detail)) detail = get().t("err_app_down");
    let raw = "";
    if (kind === "error" || kind === "warn") { // what it means, in the app's language; the raw words on request
      const head = explain(get().t, text);
      if (head.raw) [text, detail] = [get().t("op_failed"), detail || text];
      if (detail || code) ({ text: detail, raw } = explain(get().t, detail, code));
      if (detail === text) detail = "";
    }
    const id = Math.random().toString(36).slice(2);
    set((s) => { // four at most; one that waits for the user is not pushed out by the short ones
      const all = [...s.toasts.filter((x) => x.text !== text), { id, text, kind, detail, raw, actions, stays: sticky || kind === "busy" }];
      const over = all.filter((x) => !x.stays && x.id !== id).slice(0, Math.max(0, all.length - 4));
      return { toasts: all.filter((x) => !over.includes(x)) };
    });
    if (kind !== "busy" && !sticky) setTimeout(() => { if (!get().toasts.find((x) => x.id === id)?.stays) get().dismiss(id); }, kind === "error" ? 9000 : 3500);
    return id;
  },
  hold: (id) => set((s) => ({ toasts: s.toasts.map((x) => (x.id === id ? { ...x, stays: true } : x)) })), // being read
  dismiss: (id) => set((s) => ({ toasts: s.toasts.filter((x) => x.id !== id) })),
  // Internet dropped / came back: one notice that stays while offline, replaced by a short "back" notice.
  applyNet(n) {
    const { net, netToast, t } = get();
    const online = n.online !== false;
    if (online === net.online && !(n.quiet === false)) { set({ net: { ...net, ...n, online } }); return; }
    if (netToast) get().dismiss(netToast);
    let id = null;
    if (!online) id = get().notify(t("net_down"), "busy");
    else if (!n.quiet) get().notify(n.down_secs ? t("net_up_after", { s: n.down_secs }) : t("net_up"), "ok");
    set({ net: { ...n, online }, netToast: id });
  },
  // Promise-based replacement for window.confirm(), rendered as a styled modal.
  confirm: (opts) => new Promise((resolve) => set({ confirmState: { ...opts, resolve } })),
  closeConfirm(result) {
    const c = get().confirmState;
    set({ confirmState: null });
    c?.resolve(result);
  },
  // Any settings write goes through here so the UI can always show "saving / saved / failed".
  async persist(fn) {
    set({ saveState: { state: "saving", at: get().saveState.at, error: null } });
    try {
      const r = await fn();
      set({ saveState: { state: "saved", at: Date.now(), error: null } });
      return r;
    } catch (e) {
      set({ saveState: { state: "error", at: get().saveState.at, error: e.message } });
      get().notify(get().t("save_failed"), "error", e.message);
      e.write = false; // said already (main.jsx says the failures nobody else did)
      throw e;
    }
  },
  // File API base for the current chat; before a chat exists it targets the selected project (else no folder yet).
  fileApi(path) {
    const { sessionId, scope, projectId, view, fileScope, dialog } = get();
    if (dialog?.base) return dialog.base + path; // a viewer opened on a file of an automation
    if (view === "files" && fileScope === "mcp") return `/api/sessions/mcp${path}`;
    const q = !sessionId && scope === "project" && projectId ? `project_id=${projectId}` : "";
    const sep = path.includes("?") ? "&" : "?";
    return `/api/sessions/${sessionId || "new"}${path}${q ? sep + q : ""}`;
  },

  // One language for the whole app: settings.language, chosen in Settings > General. Every window and phone follows it,
  // and the server writes its notes, summaries and notifications in it. pick: the user chose this language now.
  // (Each window used to write its own language over the setting when it opened: a phone turned the computer's
  // automations English.)
  async loadLanguage(code, { pick = false } = {}) {
    const chosen = () => { const s = get().settings; return !pick && s?.language_set && s.language ? s.language : code; };
    const want = chosen();
    let dict;
    try { dict = await api.get(`/api/languages/${want}`); } catch (e) {
      if (e.status !== 404 || want === "en") throw e;
      return get().loadLanguage("en", { pick: true }); // the language was deleted
    }
    if (chosen() !== want) return get().loadLanguage(code); // the setting arrived meanwhile
    code = want;
    get().setPref("lang", code);
    if (pick && get().settings) get().updateSettings({ language: code, language_set: true }).catch(() => {});
    document.documentElement.lang = code;
    // right-to-left languages mirror the whole layout (logical classes); code, editors and timelines stay LTR
    document.documentElement.dir = RTL_LANGS.has(String(code).split("-")[0]) ? "rtl" : "ltr";
    cacheDict(code, dict);
    set({ dict });
    setErrorTranslator((c) => dict[`err_${c}`] || null);
  },
  followLanguage() { // the app's language was changed in another window, on the phone or by a program
    const s = get().settings;
    if (s?.language_set && s.language && s.language !== get().prefs.lang) get().loadLanguage(s.language).catch(() => {});
  },
  t(key, vars = {}) {
    const raw = get().dict[key] ?? key;
    return raw.replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? "");
  },

  async bootstrap() {
    // the language first and on its own: it does not wait for the chat list (a long one took seconds)
    const known = get().prefs.lang;
    const langDone = (async () => {
      const lang = known || detectLanguage(await api.get("/api/languages").catch(() => [{ code: "en" }]));
      try { await get().loadLanguage(lang); } catch { await get().loadLanguage("en"); }
    })();
    const [settings, projects, sessions] = await Promise.all([
      api.get("/api/settings"), api.get("/api/projects"), api.get("/api/sessions"),
    ]);
    set({ settings, projects, sessions, expanded: Object.fromEntries(projects.map((p) => [p.id, true])) });
    await langDone.catch(() => {});
    // the first window ever tells the app its language; every later one follows the app's
    if (!settings.language_set && get().prefs.lang) get().updateSettings({ language: get().prefs.lang, language_set: true }).catch(() => {});
    else get().followLanguage();
    // Spoken replies had a voice of their own per language in this browser; the one place is now Settings > Voices.
    // A choice made there wins; one made only here moves over once.
    const { voiceBy, voiceRate, ...prefs } = get().prefs; // eslint-disable-line no-unused-vars
    if (voiceBy !== undefined || voiceRate !== undefined) {
      const have = settings.voice?.defaults || {};
      const old = Object.fromEntries(Object.entries(voiceBy || {}) // the browser's own voices ("urn:...") have no place there
        .filter(([l, v]) => !have[l] && typeof v === "string" && /^(?!urn:)[a-z0-9_]+:/.test(v)).map(([l, v]) => [l, v.replace(/^edge:/, "")]));
      set({ prefs }); savePrefs(prefs);
      if (Object.keys(old).length) get().updateSettings({ voice: { defaults: old } }).catch(() => {});
    }
    get().loadModels().then(() => get().startSync());
    api.get("/api/external-agents/list").then((l) => Array.isArray(l) && l.length && set({ cliAgents: l })).catch(() => {});
    get().loadCatalog();
    get().syncProcesses();
    // The office's own folder is never where a chat starts by itself: a new chat landed among the office's files (2026-12-28)
    const mine = projects.find((p) => !p.office);
    if (projects.length) set(mine ? { projectId: mine.id } : { projectId: projects[0].id, scope: "computer" });
    // "Open in new window": ?session=<id> opens that chat in this window.
    // A reload (an update replaced the build, F5) returns to the chat this tab had open, with its open viewer.
    let tab = {};
    try { tab = JSON.parse(sessionStorage.getItem("aiiq_tab") || "{}"); } catch { /* none */ }
    const want = new URLSearchParams(location.search).get("session") || tab.session;
    if (location.hash.length > 1 && await get().openLink(location.hash)) return; // a notification was clicked
    if (want && sessions.some((x) => x.id === want)) {
      await get().openSession(want);
      if (tab.dialog && tab.session === want && Date.now() - (tab.at || 0) < 60000) set({ dialog: tab.dialog });
    }
  },
  // Each provider's models load in parallel and appear as soon as they arrive (no waiting for the slowest one).
  // refresh: ask every provider again instead of the server's 5-minute cache (the refresh button).
  async loadModels(refresh = false) {
    let providers;
    try { providers = await api.get("/api/models/providers"); } catch { return; }
    set((s) => ({ models: Object.fromEntries(Object.entries(providers).map(([pid, p]) =>
      [pid, s.models[pid] ? { ...s.models[pid], ...p } : { ...p, models: [], loading: true }])), modelsKnown: true }));
    await Promise.all(Object.keys(providers).map((pid) => get().loadProviderModels(pid, refresh)));
    get().ensureModel();
  },
  // Live sync: a local server (Ollama, LM Studio) that starts or stops, and settings changed in another window or
  // by the backend, show up within seconds without a reload. The server watches and pushes a "health" event over the
  // WebSocket only when something changed; the page asks itself only at start, when it gets focus again (at most every
  // 30 s) and once a minute as a safety net. Polling every 3 s filled the server log with health requests.
  _health: { rev: null, listRev: {}, busy: false },
  async applyHealth(h) {
    const hs = get()._health;
    if (!h || hs.busy) return;
    hs.busy = true;
    try {
      // Providers, model settings and subscription programs decide what the model lists hold. Compared with the last
      // check, not with the settings on screen: those are refreshed a moment earlier by their own event.
      const listed = () => { const x = get().settings || {}; return JSON.stringify([x.providers, x.model_profiles, x.external_agents]); };
      if (hs.rev !== null && h.settings_rev !== hs.rev && get().saveState?.state !== "saving") {
        await get().refreshSettings();
        if (listed() !== hs.listed) await get().loadModels(); // the server dropped its copy of what changed
      }
      hs.listed = listed();
      hs.rev = h.settings_rev;
      // a subscription agent signed in or out (or its models changed): the picker's groups follow
      // (also the first time: the page may have loaded its list before the server finished checking them)
      if (h.agents_rev && h.agents_rev !== hs.agentsRev) {
        await get().loadModels(hs.agentsRev != null);
        get().loadContext?.(); // the chosen agent model's window / efforts follow too
      }
      if (h.agents_rev) hs.agentsRev = h.agents_rev;
      for (const [pid, up] of Object.entries(h.local || {})) {
        const p = get().models[pid];
        const changed = up && h.models_rev?.[pid] && hs.listRev[pid] && hs.listRev[pid] !== h.models_rev[pid];
        if (up && h.models_rev?.[pid]) hs.listRev[pid] = h.models_rev[pid];
        if (!p) { if (up) await get().loadModels(true); continue; }
        if (p.loading) continue;
        if (up && (p.error || !p.models.length || changed)) {
          await get().loadProviderModels(pid, true);
          get().ensureModel();
        } else if (!up && !p.error) {
          set((s) => ({ models: { ...s.models, [pid]: { ...s.models[pid], error: `${p.name}: ${s.t("err_unavailable")}`, code: "unavailable" } } }));
        }
      }
    } catch { /* backend restarting: the next check tries again */ }
    hs.busy = false;
  },
  startSync() {
    if (get()._syncing) return;
    set({ _syncing: true });
    let last = 0;
    const tick = async (force) => {
      if (document.hidden || (!force && Date.now() - last < 30000)) return;
      last = Date.now();
      try { await get().applyHealth(await api.get("/api/models/health")); } catch { /* backend restarting */ }
    };
    tick(true);
    setInterval(() => tick(true), 60000);
    addEventListener("focus", () => tick(false));
    document.addEventListener("visibilitychange", () => !document.hidden && tick(false));
  },
  // If no model is chosen yet (fresh install) or the chosen one disappeared, use the first available model.
  ensureModel() {
    const cur = get().currentModel();
    const all = Object.entries(get().models).sort(([, a], [, b]) => b.local - a.local)
      .flatMap(([pid, p]) => p.models.map((m) => `${pid}:${m.id}`));
    if (cur && all.includes(cur)) return;
    const saved = get().settings?.active_model || ""; // the choice every window and the server share
    if (!all.length) { // nothing usable: forget a remembered model of a provider that is off now
      const stale = get().prefs.model;
      if (stale && get().modelsKnown && !get().models[stale.split(":")[0]]) get().setPref("model", "");
      return;
    }
    const old = cur || get().prefs.model || saved, [pid] = old.split(":");
    if (cur && (get().models[pid]?.error || get().models[pid]?.loading)) return; // provider temporarily down: keep the user's choice
    // a subscription program that is switched on but not answering yet (still being checked, signed out): kept too
    const cli = get().cliAgents.find((c) => c.pid === pid);
    if (cli && !get().models[pid] && get().settings?.external_agents?.[cli.id]?.enabled) return;
    const next = all.includes(saved) ? saved : all[0];
    get().setPref("model", next);
    // the server uses the shared choice too (workflows, titles, memory guard): it must not stay on a model that is off
    if (saved !== next) get().updateSettings({ active_model: next }).catch(() => {});
    if (old && old !== next) get().notify(get().t("model_moved", { old: old.split(":").slice(1).join(":"), new: next.split(":").slice(1).join(":") }), "info");
    get().loadContext();
  },
  async loadProviderModels(pid, refresh = false) {
    set((s) => (s.models[pid] ? { models: { ...s.models, [pid]: { ...s.models[pid], loading: true } } } : {}));
    try {
      const r = await api.get(`/api/models/of/${pid}${refresh ? "?refresh=true" : ""}`);
      set((s) => ({ models: { ...s.models, [pid]: { ...r, loading: false } } }));
      return r;
    } catch (e) {
      set((s) => ({ models: { ...s.models, [pid]: { ...(s.models[pid] || {}), loading: false, error: e.message } } }));
      return null;
    }
  },
  // After a provider's key/URL/switch is saved: re-check only that provider at once and report the result.
  async refreshProvider(pid) {
    const t = get().t;
    const providers = await api.get("/api/models/providers").catch(() => ({}));
    if (!providers[pid]) {
      set((s) => { const m = { ...s.models }; delete m[pid]; return { models: m }; });
      get().ensureModel(); // the chosen model went with its provider
      return;
    }
    set((s) => ({ models: { ...s.models, [pid]: { ...providers[pid], models: s.models[pid]?.models || [], loading: true } } }));
    const r = await get().loadProviderModels(pid, true);
    if (r?.error) get().notify(t("provider_models_error", { name: r.name }), "error", r.error);
    else if (r) get().notify(t("provider_models_found", { name: r.name, n: r.models.length }), "ok");
  },
  loadMcpTools: () => api.get("/api/mcp").then((all) => set({ mcpIds: Object.keys(all || {}), mcpAbout: Object.fromEntries(Object.entries(all || {}).map(([k, x]) => [k, { name: x.name || k, about: x.about || "" }])), mcpOn: Object.keys(all || {}).filter((k) => all[k].enabled !== false && !all[k].broken), mcpTools: Object.entries(all || {}).filter(([, s]) => s.running)
    .flatMap(([sid, s]) => (s.tools || []).map((tl) => ({ name: `${sid}/${tl.name}`, description: tl.description || "", schema: tl.input_schema || {} }))) }))
    .catch(() => {}),
  loadCatalog: () => Promise.all([api.get("/api/skills?packs=1"), api.get("/api/agents")])
    .then(([skills, agents]) => set({ catalog: { skills, agents } })).catch(() => {}),

  // The change shows at once and the saves go out one after another: two switches flipped quickly each start from the
  // other's result (they are lists of what is off), and an older answer never puts a switch back.
  async updateSettings(patch) {
    set((s) => ({ settings: mergeSettings(s.settings, patch) }));
    saving += 1;
    const turn = saveTurn.then(() => get().persist(() => api.patch("/api/settings", patch)));
    saveTurn = turn.catch(() => {});
    let settings;
    try { settings = await turn; } catch (e) {
      saving -= 1;
      if (!saving) await get().refreshSettings().catch(() => {}); // what is really saved
      throw e;
    }
    saving -= 1;
    if (!saving) set((s) => ({ settings: { ...settings, secrets: s.settings?.secrets } }));
    // The Cloudflare account id is shared with the image card: typed there, the provider re-reads its models too
    if (patch?.media && "cloudflare_account" in patch.media && settings?.providers?.cloudflare) get().refreshProvider("cloudflare");
  },
  async setSecret(name, value) {
    await get().persist(() => api.put("/api/secrets", { name, value }));
    await get().refreshSettings();
    if (name.endsWith("_api_key")) get().refreshProvider(name.slice(0, -8));
  },
  async refreshSettings() {
    const settings = await api.get("/api/settings");
    if (saving) return; // a change on its way is newer than this answer
    const was = get().settings?.active_model, now = settings.active_model;
    set({ settings });
    get().followLanguage();
    // the model was changed in another window, on the phone or by the server (a retired model's successor)
    if (was !== undefined && now && now !== was && now !== get().prefs.model && get().models[now.split(":")[0]]) {
      get().setPref("model", now);
      get().loadContext();
    }
  },

  currentModel() {
    const m = get().prefs.model || get().settings?.active_model || "";
    // A model remembered from earlier whose provider is now off (or gone) is not offered: nothing asks for it
    const models = get().models;
    return m && get().modelsKnown && !models[m.split(":")[0]] ? "" : m;
  },
  async selectModel(model) {
    get().setPref("model", model);
    const pid = model.split(":")[0];
    if (get().models[pid]?.local) set({ modelStatus: { model, state: "switching" } });
    set((s) => ({ settings: s.settings ? { ...s.settings, active_model: model } : s.settings }));
    saving += 1;
    try { await get().persist(() => api.post("/api/models/activate", { model })); } finally { saving -= 1; }
    get().loadContext();
  },
  // One place to change a model's context window: the model picker, the context panel and Settings all call it,
  // so every view shows the same value at once.
  async setModelContext(model, n) {
    const r = await get().persist(() => api.put("/api/models/context", { model, num_ctx: n }));
    set((s) => ({
      context: s.context?.model === model ? { ...s.context, current: r.current, compress_at: 0 } : s.context, // its limit follows (loadContext)
      settings: s.settings ? { ...s.settings, context: { ...s.settings.context,
        num_ctx: { ...(s.settings.context?.num_ctx || {}), [model]: r.current } } } : s.settings,
    }));
    get().loadContext();
    get().notify(get().t("context_size_saved", { n: r.current >= 1000 ? `${Math.round(r.current / 1000)}K` : r.current }), "ok");
    return r;
  },
  async loadContext() {
    const model = get().currentModel();
    if (!model) return;
    const asked = _ctxLiveAt, sid = get().sessionId;
    try {
      const ctx = await api.get(`/api/sessions/${sid || "new"}/context?model=${encodeURIComponent(model)}`);
      if (get().sessionId !== sid || get().currentModel() !== model) return;
      // A live count that arrived while this request was on its way is newer than the answer: keep it.
      const prev = get().context;
      const keepLive = _ctxLiveAt !== asked && prev && get().runs[sid];
      // sid: whose numbers and Outputs these are - the panel shows another chat's list never (Bulgu 15)
      set({ context: { ...(keepLive ? { ...ctx, used: prev.used, stats: prev.stats ?? ctx.stats,
        current: prev.current ?? ctx.current, threshold: prev.threshold ?? ctx.threshold, compress_at: prev.compress_at ?? ctx.compress_at,
        model: prev.model ?? ctx.model } : ctx), sid: sid || null } });
    } catch {}
  },

  // projects & sessions
  async createProject(name, path, extra = {}) {
    // extra: { goal, folders, files: [{ file, dir }] } from the New project dialog; files are uploaded into the
    // project folder (folder uploads keep their structure) before the panel and the chat switch to the project.
    const p = await api.post("/api/projects", { name, path, goal: extra.goal || null, folders: extra.folders || [] });
    for (const { file, dir } of extra.files || []) {
      const q = new URLSearchParams({ project_id: p.id, ...(dir ? { path: dir } : {}) });
      await api.upload(`/api/sessions/new/fs/upload?${q}`, file).catch(() => {});
    }
    set((s) => ({ projects: [p, ...s.projects], projectId: p.id, scope: "project", expanded: { ...s.expanded, [p.id]: true } }));
    if (extra.moveSession) {
      // Opened from a chat's "Move to project > New project": that chat moves into the new project and stays open
      // (before, a new empty chat opened and the chat had to be moved a second time).
      await get().moveSession(extra.moveSession, p.id);
      await get().openSession(extra.moveSession);
      return p;
    }
    get().newChat();
    return p;
  },
  async renameProject(id, name) {
    await api.patch(`/api/projects/${id}`, { name });
    set((s) => ({ projects: s.projects.map((p) => (p.id === id ? { ...p, name } : p)) }));
  },
  // Files of a deleted chat or project that another program holds open: where they are, what happens next, retry.
  leftoverNotice(type, p) {
    const t = get().t;
    if (type === "leftover_gone") { get().notify(t("left_gone", { title: p.title || "…" }), "ok", p.path); return; }
    const id = get().notify(t("left_title", { n: p.left, title: p.title || "…" }), "warn", `${p.path}\n${t("left_desc")}`, {
      sticky: true, actions: [{ label: t("left_retry"), run: async () => {
        get().dismiss(id);
        try {
          const r = await api.post("/api/leftovers/delete", { path: p.path });
          if (!r.left) get().notify(t("left_gone", { title: p.title || "…" }), "ok", p.path);
        } catch (e) { get().notify(e.message, "error"); }
      } }] });
  },
  // What a delete removes and what it leaves, for the confirm window.
  // One piece of work is a chat, a task of the office and a run of an automation: deleted in one place it is gone in all
  // (backend gone.py). This is what the question names beside the thing itself.
  async goesAlong(what) {
    const t = get().t, x = await api.post("/api/office/also", what).catch(() => null);
    const parts = x ? ["chats", "tasks", "plans", "runs"].filter((k) => x[k]).map((k) => t(`del_also_${k}`, { n: x[k] })) : [];
    return parts.length ? t("del_also", { what: parts.join(", ") }) : "";
  },
  async deleteWork({ sid, tid, wid, rid, title }) { // from the office or an automation; true when it is gone
    const t = get().t;
    if (sid) return get().deleteSession(sid);
    const url = tid ? `/api/office/tasks/${tid}` : rid ? `/api/workflows/${wid}/runs/${rid}` : `/api/workflows/${wid}`;
    const more = await get().goesAlong(tid ? { tids: [tid] } : rid ? { runs: [[wid, rid]] } : { wids: [wid] });
    if (!(await get().confirm({ title: t(tid ? "ofc_delete_q" : rid ? "wf_run_delete_q" : "wf_delete_q"), message: [title, more].filter(Boolean).join("\n\n"), confirmLabel: t("delete"), danger: true }))) return false;
    try { await api.del(url); return true; } catch (e) { get().notify(e.message, "error"); return false; }
  },
  leaveChat(id) { // the chat is gone: an empty one takes its place, and whoever is on another page stays there
    if (get().sessionId !== id) return;
    const view = get().view;
    get().newChat();
    if (view !== "chat") set({ view });
  },
  async deleteFacts(ids) {
    const t = get().t;
    const along = await get().goesAlong({ sids: ids });
    const infos = await Promise.all(ids.slice(0, 20).map((id) => api.get(`/api/sessions/${id}/delete_info`).catch(() => null)));
    const ok = infos.filter(Boolean);
    const files = ok.reduce((n, x) => n + x.files, 0), size = ok.reduce((n, x) => n + x.bytes, 0);
    const lines = [];
    if (files) lines.push(t(ok.some((x) => x.partial) || ids.length > 20 ? "del_files_min" : "del_files", { n: files.toLocaleString(), size: fmtBytes(size) }));
    if (along) lines.push(along);
    const projects = [...new Set(ok.map((x) => x.project).filter(Boolean))], outside = [...new Set(ok.flatMap((x) => x.outside || []))];
    if (projects.length || outside.length) lines.push(t("del_stays"));
    return { text: lines.join("\n"), items: [...projects, ...outside] };
  },
  async removeProject(id) {
    const t = get().t;
    const info = await api.get(`/api/projects/${id}/delete_info`).catch(() => null);
    const extra = info?.own ? { check: t("project_delete_files", { n: info.files.toLocaleString() + (info.partial ? "+" : ""), size: fmtBytes(info.bytes) }) } : {};
    const yes = await get().confirm({ title: t("remove_project"), message: t("confirm_remove_project"), items: info ? [info.path] : [],
      confirmLabel: t("remove_project"), danger: true, ...extra });
    if (!yes) return;
    const r = await api.del(`/api/projects/${id}${yes === "checked" ? "?files=true" : ""}`);
    if (r?.path) get().notify(t(r.files_deleted ? "project_files_deleting" : "project_files_stay"), "info", r.path);
    set((s) => ({ projects: s.projects.filter((p) => p.id !== id), sessions: s.sessions.filter((x) => x.project_id !== id),
      ...(s.projectId === id ? { projectId: null } : {}), // an open chat that belongs to another place stays open
      ...(s.sessions.find((x) => x.id === s.sessionId)?.project_id === id || (s.projectId === id && !s.sessionId) ? { sessionId: null, messages: [] } : {}) }));
  },
  async patchSession(id, patch) {
    await api.patch(`/api/sessions/${id}`, patch);
    if (patch.archived) {
      set((s) => ({ sessions: s.sessions.filter((x) => x.id !== id) }));
      if (get().sessionId === id) get().newChat();
    } else get().refreshSessions();
  },
  async deleteSession(id) {
    const t = get().t;
    const facts = await get().deleteFacts([id]);
    if (!(await get().confirm({ title: t("delete_chat"), message: [t("confirm_delete_chat"), facts.text].filter(Boolean).join("\n\n"),
      items: facts.items, confirmLabel: t("delete"), danger: true }))) return false;
    try { await api.del(`/api/sessions/${id}`); } catch (e) { get().notify(e.message, "error"); return false; }
    set((s) => ({ sessions: s.sessions.filter((x) => x.id !== id) }));
    get().leaveChat(id);
    return true;
  },
  newChat(projectId) {
    try { sessionStorage.removeItem("aiiq_tab"); } catch { /* no storage */ }
    // the previous chat's outputs and count are not this new chat's (they stayed until the next load arrived)
    get().keepQuotes("");
    set((s) => ({ sessionId: null, messages: [], hasMore: false, loadingMessages: false, loadFailed: false, attachments: [], msgSel: null, view: "chat", sidebarOpen: false,
      context: s.context ? { ...s.context, used: 0, stats: {}, outputs: [], summarized: false, sid: null } : null,
      ...(projectId ? { projectId, scope: "project" } : {}) }));
    get().loadContext();
  },
  selectProject(id) { set((s) => ({ projectId: id, scope: "project", expanded: { ...s.expanded, [id]: true } })); get().newChat(); },
  async openSession(id) {
    try { sessionStorage.setItem("aiiq_tab", JSON.stringify({ session: id })); } catch { /* no storage */ }
    const s = get().sessions.find((x) => x.id === id);
    // The chat opens with its latest page (a long chat no longer loads every message at once); a loading state
    // shows until it arrives, older pages load while scrolling up (loadOlder).
    get().keepQuotes(id);
    set({ sessionId: id, view: "chat", sidebarOpen: false, messages: [], hasMore: false, loadingMessages: true, loadFailed: false, msgSel: null,
      context: id === get().sessionId ? get().context : null,
      projectId: s?.project_id || get().projectId, scope: s?.project_id ? "project" : "computer",
      sessions: get().sessions.map((x) => (x.id === id && x.unread ? { ...x, unread: 0 } : x)) });
    get().loadContext();
    let page, active;
    try {
      for (let n = 0, at; n < 3 && at !== (endedTick[id] || 0); n++) { // a task that ended meanwhile: both answers are from before its end
        at = endedTick[id] || 0;
        [page, active] = await Promise.all([api.get(`/api/sessions/${id}/messages?limit=${PAGE}`), api.get(`/api/sessions/${id}/active`)]);
      }
    } catch (e) {
      if (get().sessionId === id) set({ loadingMessages: false, loadFailed: true }); // the chat says so, with "try again"
      get().notify(e.message, "error");
      return;
    }
    if (get().sessionId !== id) return;
    set((st) => {
      const runs = { ...st.runs };
      if (active?.run_id && !runs[id]) runs[id] = emptyRun({ id: active.run_id, text: active.text, steps: active.steps, todos: active.todos || [], factory: active.factory, role: active.role, queue: active.queue || [], status: "running", started: active.started ? active.started * 1000 : Date.now() });
      // Live events may have created the run first (after a reload) with "now" as its start: the server's start
      // time wins, so the elapsed time goes on instead of starting again at 0.
      else if (active?.run_id && active.started) runs[id] = { ...runs[id], id: runs[id].id || active.run_id, started: active.started * 1000 };
      if (!active?.run_id) delete runs[id];
      // The live run's user message is already stored; the answer is not yet.
      return { messages: page.messages, hasMore: page.has_more, loadingMessages: false, runs };
    });
  },
  hasMore: false,
  loadFailed: false,
  loadingMessages: false,
  loadingOlder: false,
  async loadOlder() {
    const { sessionId: id, messages, hasMore, loadingOlder } = get();
    const first = messages.find((m) => typeof m.id === "number");
    if (!id || !hasMore || loadingOlder || !first) return 0;
    set({ loadingOlder: true });
    try {
      const page = await api.get(`/api/sessions/${id}/messages?limit=${PAGE}&before=${first.id}`);
      if (get().sessionId !== id) return 0;
      set((s) => ({ messages: [...page.messages, ...s.messages], hasMore: page.has_more }));
      return page.messages.length;
    } catch { return 0; } finally { set({ loadingOlder: false }); }
  },
  // Messages added live ("local-…" sent here, "run-…" answers) get their stored ids once saved, matched by role and
  // text from the end: then they can be selected, deleted and quoted like any loaded message.
  // Messages stored by the server itself (a background job's end woke the chat): added to the open chat.
  async pullNew(sid) {
    const page = await api.get(`/api/sessions/${sid}/messages?limit=${PAGE}`).catch(() => null);
    if (!page || get().sessionId !== sid) return;
    const have = new Set(get().messages.map((m) => m.id));
    const top = Math.max(0, ...get().messages.filter((m) => typeof m.id === "number").map((m) => m.id));
    const add = page.messages.filter((m) => typeof m.id === "number" && m.id > top && !have.has(m.id));
    if (!add.length) return;
    // A stored answer still on screen under its live id ("run-…", before syncIds) takes that place: the app's revision run
    // began 300 ms after the answer and the answer showed twice until a reload (user, 2026-12-27; finding 1428).
    set((st) => {
      const msgs = [...st.messages], same = (a, b) => a.role === b.role && (a.content || "").trim() === (b.content || "").trim();
      for (const m of add) {
        const i = msgs.findIndex((x) => typeof x.id !== "number" && same(x, m));
        if (i >= 0) msgs[i] = m; else msgs.push(m);
      }
      return { messages: msgs };
    });
  },
  async syncIds(sid) {
    if (get().sessionId !== sid || !get().messages.some((m) => typeof m.id !== "number")) return;
    const page = await api.get(`/api/sessions/${sid}/messages?limit=${PAGE}`).catch(() => null);
    if (!page || get().sessionId !== sid) return;
    const stored = [...page.messages];
    const taken = new Set(get().messages.filter((m) => typeof m.id === "number").map((m) => m.id));
    set((s) => ({
      messages: s.messages.map((m) => {
        if (typeof m.id === "number") return m;
        const hit = stored.slice().reverse().find((x) => !taken.has(x.id) && x.role === m.role && (x.content || "").trim() === (m.content || "").trim());
        if (!hit) return m;
        taken.add(hit.id);
        return { ...m, id: hit.id, key: m.key || m.id, meta: { ...hit.meta, ...m.meta } }; // the same place in the page: what was opened in it stays open
      }),
    }));
  },
  // Select mode from a message's "select" button: live ids are resolved first, so every message can be picked.
  async startSelect(m) {
    const sid = get().sessionId;
    set({ msgSel: new Set() });
    if (sid) await get().syncIds(sid);
    const cur = get().messages.find((x) => x === m || (x.role === m.role && x.content === m.content));
    if (cur && typeof cur.id === "number") set({ msgSel: new Set([cur.id]) });
  },
  // Selection (chat list and messages): a Set of ids while select mode is on, null otherwise.
  chatSel: null,
  msgSel: null,
  toggleSel(kind, id) {
    set((s) => {
      const cur = new Set(s[kind] || []);
      cur.has(id) ? cur.delete(id) : cur.add(id);
      return { [kind]: cur };
    });
  },
  async deleteChats(ids) {
    const t = get().t;
    if (!ids.length) return;
    const facts = await get().deleteFacts(ids);
    if (!(await get().confirm({ title: t("delete_chats", { n: ids.length }), message: [t("confirm_delete_chats"), facts.text].filter(Boolean).join("\n\n"),
      items: facts.items, confirmLabel: t("delete"), danger: true }))) return;
    // Gone from the list at once (also a chat that is still working); the server stops their tasks and removes the
    // folders in the background. Waiting for the answer first looked like nothing happened until a reload.
    const gone = new Set(ids);
    const before = get().sessions;
    set((s) => ({ sessions: s.sessions.filter((x) => !gone.has(x.id)), chatSel: null,
      runs: Object.fromEntries(Object.entries(s.runs).filter(([k]) => !gone.has(k))) }));
    if (gone.has(get().sessionId)) get().newChat();
    const busy = get().notify(t("deleting_chats", { n: ids.length }), "busy");
    try {
      await api.post("/api/sessions/delete", { ids });
      get().dismiss(busy);
      get().notify(t("deleted_chats", { n: ids.length }), "ok");
    } catch (e) {
      get().dismiss(busy);
      set({ sessions: before });
      get().notify(e.message, "error");
    }
  },
  async deleteMessages(all) {
    const t = get().t, sid = get().sessionId;
    const sel = get().msgSel || new Set();
    const ids = all ? [] : [...sel].filter((x) => typeof x === "number");
    if (!sid || (!all && !ids.length)) return;
    if (!(await get().confirm({ title: all ? t("delete_all_messages") : t("delete_messages", { n: ids.length }),
      message: t("confirm_delete_messages"), confirmLabel: t("delete"), danger: true }))) return;
    // Removed from the screen at once (a running task is stopped by the server first); restored if it fails.
    const gone = new Set(ids);
    const before = get().messages;
    set((s) => ({ messages: all ? [] : s.messages.filter((m) => !gone.has(m.id)), msgSel: null }));
    const n = all ? before.length : ids.length;
    const busy = get().notify(t("deleting_messages", { n }), "busy");
    try {
      await api.post(`/api/sessions/${sid}/messages/delete`, all ? { all: true } : { ids });
    } catch (e) {
      get().dismiss(busy);
      if (get().sessionId === sid) set({ messages: before }); // another chat may be open by now
      return get().notify(e.message, "error");
    }
    get().dismiss(busy);
    get().notify(t("deleted_messages", { n }), "ok");
    get().loadContext();
  },
  async deleteMessage(m) {
    const t = get().t, sid = get().sessionId;
    if (!(await get().confirm({ title: t("delete_message"), message: t("confirm_delete_message"), confirmLabel: t("delete"), danger: true }))) return;
    if (typeof m.id === "number") {
      try { await api.del(`/api/sessions/${sid}/messages/${m.id}`); } catch (e) { return get().notify(e.message, "error"); }
    } else if (sid) { // a message added live (id "run-..."/"local-..."): reload to learn its stored id, then delete
      try {
        const page = await api.get(`/api/sessions/${sid}/messages?limit=${PAGE}`);
        const stored = page.messages.slice().reverse().find((x) => x.role === m.role && x.content === m.content);
        if (stored) await api.del(`/api/sessions/${sid}/messages/${stored.id}`);
      } catch (e) { return get().notify(e.message, "error"); }
    }
    set((s) => ({ messages: s.messages.filter((x) => x !== m) }));
    get().loadContext();
  },
  // "Add to chat": text selected in a message goes with the next message as a quote (optional comment).
  quotes: [],
  keepQuotes(next) { // they belong to their chat: one taken in chat A went out with a message in chat B
    const now = get().sessionId || "";
    if (now === next) return;
    quotesOf.set(now, get().quotes);
    set({ quotes: quotesOf.get(next) || [] });
    quotesOf.delete(next);
  },
  addQuote(q) { set((s) => ({ quotes: [...s.quotes, { ...q, id: Math.random().toString(36).slice(2) }] })); },
  removeQuote(id) { set((s) => ({ quotes: s.quotes.filter((q) => q.id !== id) })); },
  // Where a notification leads: "/#chat=<id>" opens the chat and marks its newest answer, "#workflows" and
  // "#settings=<section>" open those pages. The address is cleared, so a reload does not jump there again.
  async openLink(url) {
    const hash = String(url || "").split("#")[1] || "";
    const [what, id] = hash.split("=");
    if (!what) return false;
    if (location.hash) history.replaceState(null, "", location.pathname + location.search);
    set({ studio: null });
    if (what === "workflows") { // "#workflows=<automation>.<run>[.file]": that run, with .file its document too
      const [wid, rid, file] = (id || "").split(".");
      set({ view: "workflows", sidebarOpen: false, dialog: null, wfOpen: wid ? { wid, rid: rid || "", file: file === "file" } : null });
      return true;
    }
    if (what === "office") { set({ view: "office", officeFloor: decodeURIComponent(id || ""), sidebarOpen: false, dialog: null }); return true; }
    if (what === "settings") { set({ view: "settings", settingsTab: id || "general", sidebarOpen: false }); return true; }
    if (what !== "chat") return false;
    if (!get().sessions.some((x) => x.id === id)) await get().refreshSessions().catch(() => {});
    if (!get().sessions.some((x) => x.id === id)) { get().notify(get().t("notify_chat_gone"), "info"); return false; }
    if (get().sessionId !== id || get().view !== "chat" || !get().messages.length) await get().openSession(id);
    const last = [...get().messages].reverse().find((m) => m.role === "assistant");
    if (last && get().sessionId === id) setTimeout(() => set({ flash: { messageId: last.id, text: "", at: Date.now(), done: true } }), 250); // drawn first
    return true;
  },
  flash: null, // { messageId, text, at }: the quoted text blinks in its message
  flashQuote(q) { set({ flash: { messageId: q.messageId, text: q.text, at: Date.now() } }); },
  async moveSession(id, projectId) {
    try { await api.patch(`/api/sessions/${id}`, { project_id: projectId || null, move: true }); }
    catch (e) { return get().notify(e.message, "error"); }
    await get().refreshSessions();
    if (get().sessionId === id) set({ projectId: projectId || get().projectId, scope: projectId ? "project" : "computer" });
    get().notify(get().t("chat_moved"), "ok");
  },
  async forkSession(id) {
    try {
      const s = await api.post(`/api/sessions/${id}/fork`);
      await get().refreshSessions();
      get().openSession(s.id);
    } catch (e) { get().notify(e.message, "error"); }
  },
  async exportSession(id, mode = "copy") {
    const r = await api.get(`/api/sessions/${id}/export`);
    if (mode === "copy") return (await copyText(r.markdown)) ? get().notify(get().t("copied"), "ok") : get().notify(get().t("copy_failed"), "error");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([r.markdown], { type: "text/markdown" }));
    a.download = `${(r.title || "chat").replace(/[\\/:*?"<>|]+/g, "_").slice(0, 60)}.md`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  },
  async pinProject(id, pinned) {
    await api.patch(`/api/projects/${id}`, { pinned });
    set({ projects: await api.get("/api/projects") });
  },
  async archiveProjectChats(id) {
    const t = get().t;
    if (!(await get().confirm({ title: t("archive_chats"), message: t("confirm_archive_chats"), confirmLabel: t("archive") }))) return;
    await api.post(`/api/projects/${id}/archive_chats`);
    await get().refreshSessions();
    if (get().sessions.every((x) => x.id !== get().sessionId)) get().newChat(id);
  },
  // A file and a folder dropped together ask at the same moment: both get the one new chat.
  ensureSession() {
    const open = get().sessionId;
    return open ? Promise.resolve(open) : (making ||= get().makeSession().finally(() => { making = null; }));
  },
  async makeSession() {
    const { scope, projectId } = get();
    const s = await api.post("/api/sessions", { project_id: scope === "project" ? projectId : null });
    if (pendingBell.on) { // the bell was switched on before the chat existed
      pendingBell.on = false;
      try { await api.put(`/api/notify/chats/${s.id}`, { on: true }); } catch { /* the toggle shows it off */ }
    }
    const place = get().pendingPlace;
    if (place && !s.project_id) { // chosen before the chat existed; it answered then, so a failure now is said and the chat stays here
      try { await api.put("/api/places", { sid: s.id, id: place.id, dir: place.dir || "" }); } catch (e) { get().notify(e.message, "error", e.detail); }
    }
    if (get().sessionId) set((st) => ({ sessions: [s, ...st.sessions.filter((x) => x.id !== s.id)], pendingPlace: null })); // another chat was opened meanwhile
    else set((st) => ({ sessionId: s.id, sessions: [s, ...st.sessions.filter((x) => x.id !== s.id)], pendingPlace: null }));
    return s.id;
  },
  // Uploads files into the chat; images keep a base64 copy for vision models. replaceAt swaps an existing attachment.
  uploading: [], // [{ id, name }] shown as waiting chips; the message box sends when they are here
  async addAttachments(files, replaceAt = -1) {
    const jobs = [...files].map((f) => ({ f, id: Math.random().toString(36).slice(2), name: f.name }));
    set((s) => ({ uploading: [...s.uploading, ...jobs.map(({ id, name }) => ({ id, name }))] }));
    try {
      const sid = await get().ensureSession();
      for (const { f, id } of jobs) {
        try {
          const meta = await api.upload(`/api/sessions/${sid}/upload`, f);
          const b64 = meta.kind === "image" ? await readB64(f) : undefined;
          const item = { ...meta, b64, mime: f.type || undefined };
          if (get().sessionId !== sid) addToDraft(sid, "", [item]); // the user went to another chat: it waits in its own
          else set((s) => ({ attachments: replaceAt >= 0 ? s.attachments.map((x, i) => (i === replaceAt ? item : x)) : [...s.attachments, item] }));
        } catch (e) { get().notify(e.message, "error", f.name); }
        set((s) => ({ uploading: s.uploading.filter((x) => x.id !== id) }));
      }
    } catch (e) { get().notify(e.message, "error"); } // no chat could be made for them
    const mine = new Set(jobs.map((j) => j.id));
    set((s) => ({ uploading: s.uploading.filter((x) => !mine.has(x.id)) }));
  },
  async refreshSessions() {
    const list = await api.get("/api/sessions");
    set({ sessions: list.map((x) => (x.id === get().sessionId ? { ...x, unread: 0 } : x)) }); // the open chat is read
  },

  modelCaps(id = get().currentModel()) {
    const [pid, ...rest] = id.split(":");
    return get().models[pid]?.models.find((m) => m.id === rest.join(":"));
  },
  async send(text, opts = {}) {
    let sid;
    const { attachments, quotes } = get(); // taken before the chat is made: another chat opened meanwhile keeps its own (finding 1333)
    try { sid = await get().ensureSession(); } catch (e) { // no chat for it: the text is not lost
      dispatchEvent(new CustomEvent("aiiq:back", { detail: { text } }));
      return get().notify(e.message, "error");
    }
    const { settings } = get();
    if (quotes.length) { // quoted parts of earlier messages go first, each with its optional comment
      text = quotes.map((q) => q.text.split("\n").map((l) => `> ${l}`).join("\n") + (q.comment ? `\n\n${q.comment}` : "")).join("\n\n")
        + "\n\n" + text;
      set((s) => ({ quotes: s.quotes.filter((q) => !quotes.includes(q)) }));
    }
    const images = attachments.filter((a) => a.kind === "image" && a.b64).map((a) => a.b64);
    if (images.length && get().modelCaps()?.vision === false) get().notify(get().t("no_vision_warning"), "warn");
    const meta = attachments.map(({ b64, ...a }) => a);
    if (get().studio && studioRef) meta.push(await studioRef()); // what is open in the Video Studio, saved first
    if (opts.openFile && !get().studio) meta.push({ kind: "ref", name: opts.openFile.split("/").pop(), path: opts.openFile }); // the file open in the editor (1341)
    // The chat is working: the message goes to the running task. It waits in the queue above the message box until the
    // model reads it, then it takes its place between the steps (see Timeline in ChatView).
    const busy = !!get().runs[sid] && get().runs[sid].status !== "error";
    const localId = `local-${Date.now()}`;
    const mine = { id: localId, role: "user", content: text, meta: { attachments: meta, ...(opts.chips?.length ? { chips: opts.chips } : {}) } };
    const queued = (f) => set((s) => (s.runs[sid] ? { runs: { ...s.runs, [sid]: { ...s.runs[sid], queue: f(s.runs[sid].queue || []) } } } : {}));
    if (busy) { queued((q) => [...q, { id: localId, text, attachments: meta, at: Date.now() / 1000 }]); set((s) => ({ attachments: s.attachments.filter((a) => !attachments.includes(a)) })); }
    else set((s) => ({ ...(s.sessionId === sid ? { messages: [...s.messages, mine] } : {}), runs: { ...s.runs, [sid]: emptyRun({ factory: opts.factoryMode || "" }) }, attachments: s.attachments.filter((a) => !attachments.includes(a)) }));
    try {
      const { run_id, steered } = await api.post(`/api/sessions/${sid}/chat`, {
        text, model: get().currentModel(), permission_mode: settings?.permission_mode,
        resume: !!opts.resume, plan_mode: !!opts.planMode, goal_mode: !!opts.goalMode, factory_mode: opts.factoryMode || "", team_mode: !!opts.teamMode, team_members: opts.teamMode?.members || [], team_people: opts.teamMode?.people || [], team_as: opts.teamMode?.as || {}, images, attachments: meta, ui_lang: get().prefs.lang,
        chips: opts.chips || [], budget_add: opts.budgetAdd || 0, voice: !!opts.voice,
      });
      if (steered) return;
      if (busy) set((s) => (s.sessionId === sid ? { messages: [...s.messages, mine] } : {})); // the task ended just before: an ordinary new request
      const stop = get().runs[sid]?.stopWanted; // Stop was pressed before the task had a number
      set((s) => ({ runs: { ...s.runs, [sid]: { ...(s.runs[sid] || emptyRun()), id: run_id, status: "running", stopWanted: false } } }));
      if (stop) api.post(`/api/runs/${run_id}/cancel`).catch((e) => get().notify(e.message, "error"));
      if (!get().sessions.find((x) => x.id === sid)?.title) get().refreshSessions();
    } catch (e) {
      if (busy) { // not taken: back into the message box, the running task goes on
        queued((q) => q.filter((x) => x.id !== localId));
        get().backToComposer(sid, text, attachments);
        get().notify(e.message, "error");
        return;
      }
      if (e.status) {
        // Sorun 40 (2026-12-19): the server answered and refused (no task to resume, chat busy...). That is no lost
        // connection: the message that was not taken is removed again, the chat stays as it was (the Continue button
        // comes back) and the real reason is shown - "could not send" over a locked chat hid a 409 no_checkpoint.
        set((s) => {
          const runs = { ...s.runs };
          delete runs[sid];
          return { messages: s.messages.filter((m) => m.id !== localId), runs };
        });
        if (!opts.resume) get().backToComposer(sid, text, attachments); // "Continue" is a button, not a typed message
        get().notify(e.message, "error");
        return;
      }
      set((s) => ({ runs: { ...s.runs, [sid]: { ...s.runs[sid], status: "error", error: e.message, errorCode: e.status ? e.code || "request" : "request" } } }));
    }
  },
  // The office page: a word to the lead of a running task (its chat), without leaving the page.
  office: EMPTY, officeFloor: "", officeWho: "", // officeWho: the person to open once the floor is there ("lead" or a card id)
  async officeSend(text, sid) {
    if (sid === get().sessionId) return get().send(text);
    await api.post(`/api/sessions/${sid}/chat`, { text, model: get().currentModel(), permission_mode: get().settings?.permission_mode, ui_lang: get().prefs.lang });
  },
  // A message that waits for the model: "read it now", take it back to edit it, or delete it.
  syncProcesses: () => api.get("/api/processes").then((list) => set((s) => ({
    processes: Object.fromEntries(list.map(({ tail, ...p }) => [p.id, p])), // eslint-disable-line no-unused-vars
    logs: { ...Object.fromEntries(list.filter((p) => p.tail?.length && (s.logs[p.id]?.length || 0) < p.tail.length).map((p) => [p.id, p.tail.map((line) => ({ line, ts: p.last_progress || p.started }))])), ...Object.fromEntries(Object.entries(s.logs).filter(([id, l]) => l.length && !list.some((p) => p.id === id && p.tail?.length > l.length))) }, // a reload holds a few lines: the server's longer tail wins (finding 1332)
  }))).catch(() => {}),
  async steerNow(sid, id) {
    try { await api.post(`/api/sessions/${sid}/steer/${id}/now`); } catch (e) { if (e.status !== 409) get().notify(e.message, "error"); }
  },
  async steerTake(sid, id, edit) {
    try {
      const r = await api.del(`/api/sessions/${sid}/steer/${id}`);
      if (edit) get().backToComposer(sid, r.text, r.attachments);
    } catch (e) { get().notify(e.status === 409 ? get().t("steer_gone") : e.message, e.status === 409 ? "info" : "error"); }
  },
  backToComposer(sid, text, attachments) {
    if (get().sessionId === sid) dispatchEvent(new CustomEvent("aiiq:back", { detail: { text, attachments } }));
    else addToDraft(sid, text, attachments);
  },
  // "Finish as it is" under a task that stopped at a limit: the saved progress is dropped, the answer stays.
  async finishTask(m) {
    const sid = get().sessionId;
    try {
      await api.post(`/api/sessions/${sid}/finish`);
      set((s) => ({ messages: s.messages.map((x) => (x.id === m.id ? { ...x, meta: { ...x.meta, resumable: false } } : x)) }));
    } catch (e) { get().notify(e.message, "error"); }
  },
  async cancelRun() {
    const sid = get().sessionId, run = get().runs[sid];
    if (run?.id) await api.post(`/api/runs/${run.id}/cancel`);
    else if (run) set((s) => ({ runs: { ...s.runs, [sid]: { ...s.runs[sid], stopWanted: true } } }));
  },
  async answerApproval(sid, a, approved) {
    try { await api.post(`/api/approvals/${a.approval_id}`, { hash: a.hash, approved }); } catch (e) {
      // not delivered: the card stays, or the task waits with nothing to press (404/409: answered or over already)
      if (e.status !== 404 && e.status !== 409) return get().notify(e.message, "error");
    }
    set((s) => ({ runs: { ...s.runs, [sid]: { ...s.runs[sid], approvals: (s.runs[sid]?.approvals || []).filter((x) => x.approval_id !== a.approval_id) } } }));
  },

  // editor
  compressing: false,
  bgCompress: null, // chat whose context is being compressed in the background after its task
  async compressNow() {
    const sid = get().sessionId;
    const t = get().t;
    if (get().compressing) return; // one compression at a time
    if (!sid) return get().notify(t("nothing_to_compress"), "info");
    if (get().runs[sid]) return get().notify(t("compress_busy"), "info");
    set({ compressing: true });
    const id = get().notify(t("compressing"), "busy");
    try {
      const r = await api.post(`/api/sessions/${sid}/compress`, { model: get().currentModel() });
      get().dismiss(id);
      // a coding agent (Codex CLI / Claude Code / Antigravity) compacts its own session: its new size comes with the next answer
      const msg = r.mode === "agent" ? t((r.native ?? r.agent === "claude") ? "ext_compressed_native" : "ext_compressed_summary")
        : r.compressed ? t("compressed_result", { n: r.compressed, before: formatTokens(r.before), after: formatTokens(r.after) }) : t("nothing_to_compress");
      get().notify(msg, r.compressed ? "ok" : "info");
      get().loadContext();
    } catch (e) { get().dismiss(id); get().notify(t("compress_failed"), "error", e.message); }
    finally { set({ compressing: false }); }
  },
  previewFile: (path, size) => set({ dialog: { type: "preview", path, size } }),
  openSqlite: (path) => set({ dialog: { type: "sqlite", path } }),
  playMedia: (path) => set({ dialog: { type: "media", path, kind: isVideo(path) ? "video" : "audio" } }),
  // Video Studio: a video, its <name>.timeline.json, or "" for a new project
  // It stands beside the dialogs, not among them: a picture opened from its chat closed the studio
  studio: null,
  openStudio: (path = "") => set({ studio: { path }, dialog: null }),
  viewImages: (paths, index = 0) => set({ dialog: { type: "images", paths, index } }),
  // { path } in the working folder or { url }. A URL copied out of the task's notes can carry their ⟦ ⟧ brackets or a
  // trailing period ("http://127.0.0.1:4180⟧" left the pane blank, 2026-12-16): cut at the first such character.
  // On a wide screen the page opens as a tab of the side pane, beside the chat (user request 1341, 2026-12-26); on a
  // phone or tablet, where there is no room beside the chat, in the full-screen window as before.
  browse: (target) => {
    const to = { ...target, ...(target?.path && !target.base && get().sessionId ? { base: get().fileApi("") } : {}), ...(target?.url ? { url: String(target.url).trim().replace(/[⟦⟧<>"'`\s].*$/, "").replace(/[.,;:)\]]+$/, "") } : {}) };
    if (target?.modal || get().studio || !window.matchMedia("(min-width: 1024px)").matches) return set({ dialog: { type: "browser", ...to } });
    set({ dialog: null });
    get().openBuffer({ id: "browser", kind: "browser", title: get().t("browser"), target: to, nonce: Date.now() });
  },
  // Each kind opens in its own viewer; editor=true opens any text file (also HTML) in the code editor.
  async openFile(path, editor = false) {
    if (!editor && /\.timeline\.json$/i.test(path)) return get().openStudio(path); // a video project opens where it plays
    if (isSqlite(path)) return get().openSqlite(path); // a database is a table editor, also from "open in editor"
    if (!editor) {
      if (docKind(path)) return get().previewFile(path); // office/PDF documents open in the previewer
      if (isImage(path)) return get().viewImages([path]);
      if (isVideo(path) || isAudio(path)) return get().playMedia(path); // video player / audio player with waveform
      if (isWebPage(path)) return get().browse({ path });
    }
    if (!isTextFile(path)) { // binary without a viewer (db, zip, exe...): download it
      window.open(get().fileApi(`/fs/raw?path=${encodeURIComponent(path)}`) + "&download=true");
      return;
    }
    // A link to a file outside the working folder (~/.claude-flow/config.json written by a command) is refused by the
    // server (403): say so instead of an uncaught promise error in the console on every click.
    const base = get().fileApi(""); // saving goes back to this folder, also from another page or chat
    const id = `${base}:${path}`; // the same name in two chats is two files
    const old = get().editor.tabs.find((x) => x.id === id);
    if (old && old.content !== old.saved) { // changes not saved yet are never read over
      set((s) => ({ editor: { ...s.editor, active: id }, editorOpen: true }));
      return;
    }
    let content, readonly;
    try {
      ({ content, readonly } = await api.get(get().fileApi(`/file?path=${encodeURIComponent(path)}`)));
    } catch (e) {
      // a folder named without its "/" (finding 1420): its Files page, not "not found"
      if (e.status === 404 && await api.get(get().fileApi(`/fs/list?path=${encodeURIComponent(path)}`)).then(() => true, () => false)) return get().openFolder(path);
      get().notify(e.message || get().t("save_failed"), "error", path);
      return;
    }
    get().openBuffer({ id, path, base, content, saved: content, readonly });
  },
  openBuffer(tab) {
    set((s) => {
      const tabs = s.editor.tabs.some((t) => t.id === tab.id)
        ? s.editor.tabs.map((t) => (t.id === tab.id ? { ...t, ...tab } : t)) : [...s.editor.tabs, tab];
      return { editor: { tabs, active: tab.id }, editorOpen: true, studio: null }; // the editor is a pane of the chat page
    });
  },
  editBuffer(id, content) {
    set((s) => ({ editor: { ...s.editor, tabs: s.editor.tabs.map((t) => (t.id === id ? { ...t, content } : t)) } }));
  },
  async closeBuffer(id) {
    const tab = get().editor.tabs.find((t) => t.id === id);
    if (tab && (tab.path || tab.onSave) && tab.content !== tab.saved
      && !(await get().confirm({ title: get().t("ed_close_q"), message: (tab.path || tab.title || "").split("/").pop(), confirmLabel: get().t("ed_close_do"), danger: true }))) return;
    set((s) => {
      const tabs = s.editor.tabs.filter((t) => t.id !== id);
      return { editor: { tabs, active: tabs.at(-1)?.id || null }, editorOpen: tabs.length > 0 && s.editorOpen };
    });
  },
  async saveBuffer(id) {
    const tab = get().editor.tabs.find((t) => t.id === id);
    if (!tab || tab.readonly || !(tab.onSave || tab.path)) return false;
    try {
      if (tab.onSave) await tab.onSave(tab.content);
      else {
        const [root, query] = tab.base.split("?");
        await api.put(`${root}/file${query ? `?${query}` : ""}`, { path: tab.path, content: tab.content });
      }
    } catch (e) {
      get().notify(get().t("save_failed"), "error", e.message);
      return false;
    }
    // what was sent is saved; letters typed meanwhile still wait
    set((s) => ({ editor: { ...s.editor, tabs: s.editor.tabs.map((t) => (t.id === id ? { ...t, saved: tab.content } : t)) } }));
    get().notify(get().t("saved"), "ok");
    return true;
  },

  // After a reconnect that could not be filled from the replay buffer (or a restarted app): what may have changed
  // while this page was not listening is read again - the chat list, the open chat's messages (an answer that
  // finished meanwhile) and the processes. Running tasks arrive as snapshots through the socket itself.
  // A chat, project, skill, agent or MCP server was made, renamed, pinned or deleted in any window: read once, a
  // moment after the last change of a row of them.
  listsChanged(what) {
    const w = (get()._lists ||= {});
    clearTimeout(w[what]);
    w[what] = setTimeout(async () => {
      try {
        if (what.startsWith("local:")) {
          const pid = what.slice(6);
          set((st) => ({ localTick: st.localTick + 1 }));
          if (get().settings?.providers?.[pid]?.enabled) await get().loadProviderModels(pid);
          return;
        }
        if (what === "workflows") api.get("/api/office/plans").then((plans) => set((st) => ({ office: { ...st.office, plans } }))).catch(() => {});
        if (what === "places") return set((st) => ({ placeTick: st.placeTick + 1 }));
        if (what === "chats") {
          const projects = await api.get("/api/projects");
          set((st) => ({ projects, ...(st.projectId && !projects.some((x) => x.id === st.projectId) ? { projectId: null } : {}) }));
          await get().refreshSessions();
        } else if (what === "settings") { // another window, a phone, the model or an MCP program
          // a provider switched, added, deleted or given a key there: the model lists here follow
          const sig = (x) => JSON.stringify([x?.model_pool, Object.entries(x?.external_agents || {}).map(([id, c]) => [id, !!c?.enabled])]) + JSON.stringify(Object.entries(x?.providers || {}).map(([id, c]) => [id, !!c.enabled, c.base_url, c.account_id, !!x.secrets?.[`${id}_api_key`]]));
          const before = sig(get().settings);
          await get().refreshSettings();
          if (sig(get().settings) !== before) await get().loadModels();
        }
        else if (what === "workflows") set((st) => ({ wfTick: st.wfTick + 1 }));
        else if (what === "mcp") { set((st) => ({ mcpTick: (st.mcpTick || 0) + 1 })); await get().loadMcpTools(); }
        else if (what === "skills" || what === "agents") await get().loadCatalog();
        else set((st) => ({ listTick: { ...st.listTick, [what]: (st.listTick[what] || 0) + 1 } }));
      } catch { /* the app is restarting: resync() reads them */ }
    }, 250);
  },
  async resync() {
    get().listsChanged("chats");
    get().listsChanged("settings");
    const sid = get().sessionId;
    get().refreshSessions().catch(() => {});
    get().syncProcesses();
    if (!sid) return;
    try {
      const page = await api.get(`/api/sessions/${sid}/messages?limit=${PAGE}`);
      if (get().sessionId !== sid) return;
      set((s) => {
        // Messages already loaded further up stay; the latest page replaces everything from its first message on
        // (live "run-…" / "local-…" entries are in it now with their stored ids).
        const first = page.messages[0]?.id;
        const older = first == null ? [] : s.messages.filter((m) => typeof m.id === "number" && m.id < first);
        return { messages: [...older, ...page.messages], hasMore: older.length ? s.hasMore : page.has_more };
      });
      get().loadContext();
    } catch {}
  },

  // Events are applied in batches (one state update per animation frame) to avoid flicker.
  applyEvents(events) {
    const s = get();
    let runs = s.runs, processes = s.processes, logs = s.logs, messages = s.messages;
    let { modelStatus, lastSeq } = s;
    let refresh = false, context = null, windowStats = null, fsTick = s.fsTick, serversTick = s.serversTick, memoryTick = s.memoryTick;
    let workmemTick = s.workmemTick;
    const newOut = []; // files the open chat's task just wrote: the Outputs list shows them at once
    const touchRun = (sid) => {
      if (runs === s.runs) runs = { ...runs };
      runs[sid] = { ...(runs[sid] || emptyRun({ status: "running" })) };
      return runs[sid];
    };
    let boot = s.boot, resync = false, netEvt = null, office = s.office;
    let wfLive = s.wfLive, wfApprovals = s.wfApprovals, wfTick = s.wfTick;
    const logCopied = new Set(); // a process's log array is copied once per batch, not once per line
    for (const e of events) {
      const p = e.payload || {};
      if (e.topic === "ledger") {
        if (p.session_id === s.sessionId) set({ ledgerTick: e.seq });
        continue;
      }
      if (e.topic === "system") {
        if (e.type === "net") netEvt = p;
        if (e.type === "ended") get().moveApp("end");
        if (e.type === "background") set({ bgOn: p.on });
        if (e.type === "hello") {
          if (p.net) netEvt = { ...p.net, quiet: p.net.online }; // a (re)connect: say nothing when all is fine
          boot = p.boot;
          if (get().bgOn !== !!p.background) set({ bgOn: !!p.background });
          if (p.reset) {
            // The full state follows (a new page, the app restarted, or this client was away longer than the replay
            // buffer reaches): the server's numbering counts from here, and every running task arrives as a snapshot.
            lastSeq = e.seq || 0;
            runs = {};
            logs = {};
            logCopied.clear();
            resync = true;
          }
        }
        continue;
      }
      lastSeq = Math.max(lastSeq, e.seq || 0);
      if (e.topic === "office") {
        if (e.type === "chats") { get().listsChanged("chats"); setTimeout(() => get().refreshSessions().catch(() => {}), 300); continue; }
        office = applyOffice(office, e.type, p);
        if (p.gone === true || p.closed) setTimeout(() => { if ([`task:${p.id}`, p.floor].includes(get().officeFloor) && !(p.closed && get().office.tasks[get().officeFloor.slice(5)])) set({ officeFloor: "" }); }, 0);
        continue;
      }
      if (e.topic === "run" && e.type === "snapshot") { // a running task as it is right now (see "hello")
        if (runs === s.runs) runs = { ...runs };
        runs[p.session_id] = emptyRun({ id: p.run_id, text: p.text || "", steps: p.steps || [], todos: p.todos || [], factory: p.factory, role: p.role,
          queue: p.queue || [], budget: p.budget || null, chat: !!p.chat, approvals: p.approvals || [], status: "running", started: p.started ? p.started * 1000 : Date.now() });
        continue;
      }
      if (e.topic === "servers") { serversTick += 1; continue; }
      if (e.topic === "lists") { if (Date.now() / 1000 - e.ts < 60) get().listsChanged(p.what); continue; }
      if (e.topic === "files") { fsTick += 1; continue; } // made, renamed, deleted in any window or by an MCP program
      if (e.topic === "workflow") {
        if (wfLive === s.wfLive) wfLive = { ...wfLive };
        if (e.type === "run") {
          const cur = wfLive[p.id] || { nodes: {} };
          const nodes = { ...cur.nodes };
          for (const [k, v] of Object.entries(p.nodes || {})) nodes[k] = { ...(nodes[k] || {}), status: v };
          wfLive[p.id] = { ...cur, workflow_id: p.workflow_id, status: p.status, error: p.error, started: p.started, ended: p.ended, test: p.test || cur.test, nodes };
          if (p.status !== "running") wfTick += 1;
        } else if (e.type === "node") {
          const cur = wfLive[p.run_id] || { workflow_id: p.workflow_id, status: "running", nodes: {} };
          wfLive[p.run_id] = { ...cur, nodes: { ...cur.nodes, [p.node_id]: p } };
        } else if (e.type === "notify" && Date.now() / 1000 - e.ts < 20) {
          const go = (file) => () => { get().dismiss(tid); get().openLink(`#workflows=${p.workflow_id}.${p.run_id}${file ? ".file" : ""}`); };
          let tid = 0;
          setTimeout(() => { tid = get().notify(p.title, "ok", p.text, { sticky: true, actions: [...(p.files?.length ? [{ label: get().t("wf_open_file"), run: go(true) }] : []), { label: get().t("wf_open_run"), run: go(false) }] });
            setTimeout(() => get().dismiss(tid), 15000); }, 0);
        }
        continue;
      }
      if (e.topic === "memory") {
        memoryTick += 1;
        if (e.type === "kept" && p.session_id === s.sessionId) { // the card under the answer (a live answer has no stored id yet)
          const i = messages.findIndex((m) => m.id === p.message_id);
          const at = i >= 0 ? i : messages.findLastIndex((m) => m.role === "assistant" && typeof m.id !== "number");
          if (at >= 0) messages = messages.map((m, k) => (k === at ? { ...m, meta: { ...m.meta, memory: p.cards } } : m));
        }
        continue;
      }
      if (e.topic === "process") {
        if (e.type === "started" || e.type === "exit" || (e.type === "state" && p.background)) serversTick += 1;
        if (e.type === "log") {
          if (logs === s.logs) logs = { ...logs };
          if (!logCopied.has(p.process_id)) { logs[p.process_id] = [...(logs[p.process_id] || [])]; logCopied.add(p.process_id); }
          logs[p.process_id].push({ stream: p.stream, line: p.line, ts: e.ts });
        } else {
          if (processes === s.processes) processes = { ...processes };
          const next = { ...(processes[p.process_id] || { id: p.process_id, owner: p.owner }) };
          if (e.type === "started") Object.assign(next, { argv: p.argv, pid: p.pid, cwd: p.cwd, label: p.label || "", state: "running", started: e.ts, background: !!p.background });
          if (e.type === "state") Object.assign(next, { state: p.state, ...("expires_at" in p ? { expires_at: p.expires_at } : {}), ...(p.background ? { background: true } : {}) });
          if (e.type === "exit") Object.assign(next, { state: p.state, exit_code: p.exit_code });
          if (e.type === "progress") Object.assign(next, { progress: p.text || "", pct: p.pct ?? null, meter: p.meter || {} });
          if (e.type === "state" && "job" in p) next.job = !!p.job;
          if (e.type === "state" && p.kind) next.kind = p.kind;
          if (p.port) next.port = p.port;
          if (e.type === "state" && "stalled" in p) next.stalled = !!p.stalled;
          processes[p.process_id] = next;
        }
        continue;
      }
      if (e.topic === "session" && e.type === "deleted") { // deleted here or in another window: gone from the list
        if (Date.now() / 1000 - e.ts < 60) refresh = true;
        serversTick += 1; // its servers / sites go with it: the Servers list reloads
        setTimeout(() => { get().leaveChat(p.session_id); if (get().officeFloor === `talk:${p.session_id}`) set({ officeFloor: "" }); }, 0); // open here, deleted in another window
        continue;
      }
      if (e.topic === "session" && e.type === "context") { // compressed in the background (or its start / end)
        if (p.session_id === s.sessionId && Date.now() / 1000 - e.ts < 600) {
          if (p.busy != null) setTimeout(() => set({ bgCompress: p.busy ? p.session_id : null }), 0);
          if (!p.busy && !runs[p.session_id]) setTimeout(() => get().loadContext(), 0);
        }
        continue;
      }
      if (e.topic === "session" && e.type === "notice") { // the app wrote a note into the chat (a background job ended)
        if (Date.now() / 1000 - e.ts < 60) { refresh = true; if (p.session_id === s.sessionId) setTimeout(() => get().pullNew(p.session_id), 200); }
        continue;
      }
      if (e.topic === "session" && (e.type === "leftover" || e.type === "leftover_gone")) { // Sorun 60: a deleted chat's files
        if (Date.now() / 1000 - e.ts < 60) setTimeout(() => get().leftoverNotice(e.type, p), 0);
        continue;
      }
      if (e.topic === "health") { // local servers / settings changed (pushed by the server, no polling)
        setTimeout(() => get().applyHealth(p), 0);
        continue;
      }
      if (e.topic === "model" && e.type === "context") { // the backend grew a local window: picker and panel follow
        const c = context != null ? null : s.context; // the size and its limit change together, at once
        if (c && c.model === p.model) windowStats = { ...(windowStats || {}), current: p.current, threshold: p.threshold ?? c.threshold, compress_at: p.compress_at || 0 };
        setTimeout(() => get().loadContext(), 0);
        continue;
      }
      if (e.topic === "model") { modelStatus = { model: p.model, state: e.type, message: p.message }; continue; }
      if (e.type === "location.request") { // the model asked where the user is (map search "near me")
        if (Date.now() / 1000 - e.ts < 20) answerLocation(p.request_id); // never for replayed old requests
        continue;
      }
      if (e.topic !== "run") continue;
      if (e.type === "title") { // the model named the chat after its first answer
        set((st) => ({ sessions: st.sessions.map((x) => (x.id === p.session_id ? { ...x, title: p.title, title_auto: 2 } : x)) }));
        continue;
      }
      if (e.type.startsWith("approval.") && String(p.run_id || "").startsWith("wf-")) { // a workflow step asks
        wfApprovals = [...wfApprovals.filter((x) => x.approval_id !== p.approval_id), ...(e.type === "approval.request" ? [p] : [])];
        continue;
      }
      if (e.type.startsWith("approval.")) {
        const sid = Object.keys(runs).find((k) => runs[k].id === p.run_id);
        if (!sid) continue;
        const run = touchRun(sid);
        const rest = run.approvals.filter((x) => x.approval_id !== p.approval_id);
        run.approvals = e.type === "approval.request" ? [...rest, p] : rest;
        continue;
      }
      const sid = p.session_id;
      if (!sid) continue;
      // a chat made or woken elsewhere (another window, a background job's end): the list shows it at once
      if (!s.sessions.some((x) => x.id === sid) && Date.now() / 1000 - e.ts < 60) refresh = true;
      if (e.type === "started" && Date.now() / 1000 - e.ts < 60) {
        if (p.app_event) refresh = true;  // the woken chat moves to the top
        // The app's note shows in the open chat, and so does a message given elsewhere: the office's "go on" was missing from
        // it until a reload (finding 1432). One sent here is on screen already, under its live id.
        if (sid === s.sessionId) setTimeout(() => {
          if (p.app_event || !get().messages.some((m) => m.role === "user" && typeof m.id !== "number")) get().pullNew(sid);
        }, 300);
      }
      if (e.type === "done") {
        endedTick[sid] = (endedTick[sid] || 0) + 1;
        if (sid === s.sessionId) workmemTick++;
        // The error may have arrived in this same batch (only in the local copy yet): read it before the run goes.
        const live = runs[sid] || s.runs[sid];
        if (runs[sid]) { if (runs === s.runs) runs = { ...runs }; delete runs[sid]; }
        // A replayed "done" (the page loaded after the task ended) of an answer already loaded from the chat is not
        // added a second time (it showed twice, and the copy could not be selected or deleted).
        // Only the LAST message counts: an answer equal to an earlier one ("Tamam.", a repeated greeting) after a new
        // question is a new answer, not a replay (2026-12-08: the second identical reply never showed until reload).
        const lastMsg = messages[messages.length - 1];
        const known = !!lastMsg && lastMsg.role === "assistant" && typeof lastMsg.id === "number"
          && (lastMsg.content || "").trim() === (p.text || "").trim();
        if (sid === s.sessionId && !known) {
          messages = [...messages, { id: `run-${p.run_id}`, role: "assistant", content: p.text,
            meta: { steps: p.steps, todos: p.todos, factory: p.factory, outputs: p.outputs, timing: p.timing, changes: p.changes, status: p.status, resumable: p.resumable, budget: p.budget, model: p.model, ...(p.kept?.length ? { kept: p.kept } : {}), ...(p.record ? { record: p.record } : {}), error: live?.error, errorCode: live?.errorCode } }];
          setTimeout(() => get().syncIds(sid), 400); // the stored ids replace the live ones (select, delete)
          context = p.context_used;
          setTimeout(() => get().loadContext(), 0); // refresh the detailed context stats
          api.patch(`/api/sessions/${sid}`, { unread: false }).catch(() => {}); // seen: the answer is on screen
          const pr = s.prefs;  // spoken replies: only answers of a run seen live here (not history replays)
          if ((pr.voiceReply || get().talk) && s.runs[sid] && p.status === "ok" && p.text) {
            sayOnce(`run-${p.run_id}`, () => speech.speak(`run-${p.run_id}`, p.text, speech.speechOpts(pr)));
          }
        }
        refresh = true;
        continue;
      }
      if (e.type === "budget") { // what the task has used of its token budget (once a turn)
        if (runs[sid]) touchRun(sid).budget = p;
        continue;
      }
      if (e.type === "speed") { // live output speed of the running task (tokens per second, one event a second)
        if (runs[sid]) {
          const run = touchRun(sid);
          run.tps = p.tps;
          run.tpsAt = Date.now();
          // a subscription agent reports its speed once per model request (seconds apart): it stays shown longer
          run.tpsHold = p.hold ? p.hold * 1000 : 3000;
        }
        continue;
      }
      if (e.type === "context") { // live context use while the task runs (each model turn)
        if (sid === s.sessionId) {
          context = p.used;
          if (p.stats && p.current) {
            windowStats = { stats: p.stats, current: p.current, threshold: p.threshold, model: p.model,
              ...(p.compress_at ? { compress_at: p.compress_at } : {}) };
            _turnStats = p.stats;
            workmemTick++;
          } else if (p.out != null && _turnStats) {
            // plan 7 (2026-12-09): while the model writes, the parts are the turn's request (scaled to the request
            // size the provider reported) plus what was written so far - they add up to the header's count
            const parts = Object.entries(_turnStats).filter(([k, v]) => !k.startsWith("_") && v > 0);
            const sum = parts.reduce((a, [, v]) => a + v, 0) || 1;
            const k = (p.base || sum) / sum;
            const stats = Object.fromEntries(parts.map(([n, v]) => [n, Math.round(v * k)]));
            stats.messages = (stats.messages || 0) + p.out;
            for (const [n, v] of Object.entries(_turnStats)) if (n.startsWith("_")) stats[n] = v;
            windowStats = { stats };
          }
          // The task's model can change mid-run (quota auto-switch, a team member's own model): refetch the
          // window/threshold for it every few seconds so the ring's percentage never compares `used` against a
          // stale cap (the bug a user would see as the ring reading red until the panel is opened and resyncs it).
          const now = Date.now();
          _ctxLiveAt++;
          // A model switch mid-task (quota switch, pool model): load that model's window at once.
          const switched = p.model && s.context && s.context.model !== p.model;
          // The live count itself comes with this event; the detailed panel data is refetched rarely (a request every
          // 4 s for the whole task, scanning every stored step, was most of the server log during long tasks).
          if (switched || now - _ctxResyncAt > 30000) { _ctxResyncAt = now; get().loadContext(); }
        }
        continue;
      }
      if (e.type === "steer_back") { // stopped before the model read them: the messages return to the message box
        const gone = new Set(p.ids || []);
        if (sid === s.sessionId) messages = messages.filter((m) => !gone.has(m.id));
        // a replayed event never types into the box again
        if (Date.now() / 1000 - e.ts < 20) setTimeout(() => get().backToComposer(sid, p.text, p.attachments), 0);
        continue;
      }
      if (e.type === "steer" && !runs[sid] && !(p.queue || []).length) continue; // the queue of a task that has ended
      const run = touchRun(sid);
      run.id = run.id || p.run_id;
      run.status = "running";
      if (e.type === "delta") { run.text += p.text; if (!p.kept) run.saidLast = true; } // kept: words shown before, now part of the answer
      else if (e.type === "reset_text") run.text = "";
      else if (e.type === "steer") run.queue = p.queue || [];
      else if (e.type === "agent") run.role = p.role;
      else if (e.type === "todos") { run.todos = p.todos; if (p.factory) run.factory = p.factory; }
      else if (e.type === "step_remove") run.steps = run.steps.filter((x) => x.id !== p.step_id);
      else if (e.type === "error") { run.error = p.message; run.errorCode = p.code; }
      else if (e.type === "step") {
        if (p.step.status === "done" && ["write_file", "edit_file", "delete_file", "make_doc"].includes(p.step.data?.tool)) fsTick += 1;
        if (p.step.status === "done" && sid === s.sessionId && ["write_file", "edit_file", "make_doc"].includes(p.step.data?.tool) && p.step.data?.path)
          newOut.push({ path: p.step.data.path, ts: p.step.ts });
        if (p.step.status === "done" && p.step.data?.tool === "wsl_env") serversTick += 1;
        if (p.step.status === "done" && p.step.data?.tool === "save_catalog") get().loadCatalog(); // new skill/agent shows at once
        // A Markdown file the task wrote in the open chat opens in the editor (Monaco) at once: once per file and run.
        const mdPath = p.step.data?.path;
        if (p.step.status === "done" && sid === s.sessionId && ["write_file", "edit_file"].includes(p.step.data?.tool)
            && /\.(md|markdown|mdx)$/i.test(mdPath || "") && !(run.openedMd || []).includes(mdPath)) {
          run.openedMd = [...(run.openedMd || []), mdPath];
          setTimeout(() => get().openFile(mdPath).catch(() => {}), 0);
        }
        if (p.step.kind === "thinking" && (p.step.detail || "").length > 4000) p.step.detail = "…" + p.step.detail.slice(-4000);
        const i = run.steps.findIndex((x) => x.id === p.step.id);
        // which came last, a thought or words: a coding program's words stay in run.text for the whole task (ChatView)
        if (p.step.status === "running" && p.step.kind === "thinking" && p.step.detail && p.step.detail !== run.steps[i]?.detail) run.saidLast = false;
        else if (p.step.kind === "prepare" && p.step.data?.words && p.step.data.words !== run.steps[i]?.data?.words) run.saidLast = true;
        run.steps = i < 0 ? [...run.steps, p.step] : run.steps.map((x, j) => (j === i ? p.step : x));
      }
    }
    for (const id of logCopied) if (logs[id].length > 2000) logs[id] = logs[id].slice(-2000);
    // live counts and outputs come only for the open chat (sid === s.sessionId above): they are this chat's
    let ctxNext = context != null ? { ...s.context, ...windowStats, used: context, sid: s.sessionId } : windowStats ? { ...s.context, ...windowStats } : null;
    if (newOut.length && (ctxNext || s.context)) {
      const base = ctxNext || s.context, seen = new Set();
      const mine = (base.sid ?? null) === (s.sessionId ?? null) ? base.outputs || [] : []; // never another chat's list
      const outputs = [...newOut.reverse(), ...mine].filter((o) => !seen.has(o.path) && seen.add(o.path));
      ctxNext = { ...base, outputs, sid: s.sessionId };
    }
    set({ runs, processes, logs, messages, modelStatus, lastSeq, fsTick, serversTick, memoryTick, workmemTick, boot, wfLive, wfApprovals, wfTick, office, ...(ctxNext ? { context: ctxNext } : {}) });
    if (refresh) get().refreshSessions();
    if (resync && s.boot) get().resync(); // not on the first connection of a page (bootstrap loads everything)
    if (netEvt) get().applyNet(netEvt);
  },
}));

// Localized catalog metadata (title_<lang>, description_<lang>) with fallback to the generic field.
export const loc = (item, field) => item?.[`${field}_${useStore.getState().prefs.lang}`] || item?.[field] || "";

// Spoken replies switched off: the one being read now stops too (a reply started by its own button goes on)
const quietReply = () => { if (String(speech.speakingId() || "").startsWith("run-")) speech.stopSpeech(); };

// Goes up when what a page lists ("voices", "languages", "usage"…) changed in any window: the page reads it again
export const useListTick = (what) => useStore((s) => s.listTick[what] || 0);
export const useT = () => {
  useStore((s) => s.dict);
  return useStore.getState().t;
};

// Theme and spoken replies belong to this browser: a change in one of its windows shows in the others at once.
// (The language is the whole app's: followLanguage. What is open or sorted how stays each window's own.)
addEventListener("storage", (e) => {
  if (e.key !== PREFS_KEY) return;
  const p = loadPrefs(), now = useStore.getState().prefs;
  const next = Object.fromEntries(["theme", "voiceReply"].filter((k) => p[k] !== undefined && p[k] !== now[k]).map((k) => [k, p[k]]));
  if (Object.keys(next).length) useStore.setState({ prefs: { ...now, ...next } });
  if (next.voiceReply === false) quietReply();
});
