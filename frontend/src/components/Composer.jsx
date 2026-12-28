import { canStop, levelNow, levelsOf, saveLevel } from "../lib/effort";
import { Suspense, lazy, memo, useEffect, useMemo, useRef, useState } from "react";
import { Factory, Smartphone, Film, Palette, Volume2, FileAudio, Image as ImageIcon, Clapperboard,
  ArrowUp, Bot, Camera, Check, ChevronDown, ChevronRight, Chrome, Cpu, Cloud, FileSpreadsheet, FileText, FileType2, FolderGit2, FolderUp, ListTodo, Loader2, Mic,
  Paperclip, PenTool, Plus, Presentation, RefreshCw, Search, Settings2, Shield, ShieldCheck, ShieldAlert, SlidersHorizontal, Sparkles, Square, Target, Gauge, AudioLines,
  MessageSquareQuote, Pencil, Trash2, X, Brain, LayoutTemplate, Plug, Users, Terminal, Headphones,
} from "lucide-react";
import { loc, useStore, useT } from "../lib/store";
import * as speech from "../lib/speech";
import { api } from "../lib/api";
import { formatTokens } from "../lib/fileTypes";
import SteerQueue from "./SteerQueue";
import { OpenFileChip, openFileOf } from "./ChatBits";
import { draftKey, getDraft, moveDraft, restoreImages, saveDraft } from "../lib/drafts";
import { ImagePicker, McpToolPicker, MODES, ModeChips, TemplateGallery, chipsFromText, flagChips, modeChips, modeInstruction } from "./ComposerModes";
import { McpArgFields, argsFromVals, valsFromArgs } from "./McpArgs";
import { Button, FileChip, inputCls, MenuItem, MenuSep, Modal, Popover, useOutside } from "./ui";
import { PlaceButton } from "./PlacePicker";
import RichInput from "./RichInput";
import CatalogPicker from "./CatalogPicker";
import ContextPanel from "./ContextPanel";
import DrawingDialog from "./DrawingDialog";
import { CapIcons } from "./Caps";
import { KindGrades, gradeCls } from "./KindGrades";
import { coolText } from "../lib/fmtIn";

const PERMS = [
  { id: "ask", key: "perm_ask", icon: Shield },
  { id: "auto", key: "perm_auto", icon: ShieldCheck },
  { id: "full", key: "perm_full", icon: ShieldAlert },
];

// ---------- permission mode menu ----------
const PermissionMenu = memo(function PermissionMenu() {
  const t = useT();
  const mode = useStore((s) => s.settings?.permission_mode || "auto");
  const [open, setOpen] = useState(false);
  const set = (id) => { useStore.getState().updateSettings({ permission_mode: id }); setOpen(false); };
  useEffect(() => {
    if (!open) return;
    const k = (e) => { const i = Number(e.key) - 1; if (PERMS[i]) set(PERMS[i].id); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [open]);
  const cur = PERMS.find((p) => p.id === mode) || PERMS[1];
  return (
    <div className="relative">
      <button onClick={() => setOpen(!open)}
        title={t(cur.key)} className={`flex h-8 shrink-0 items-center gap-1 whitespace-nowrap rounded-full px-2 text-[13px] hover:bg-hover @xl:px-2.5 ${mode === "full" ? "text-warn" : "text-muted"}`}>
        <cur.icon size={15} className="shrink-0" /><span className="hidden whitespace-nowrap @xl:inline">{t(cur.key)}</span><ChevronDown size={13} className="hidden shrink-0 @min-[430px]:block" />
      </button>
      {open && (
        <Popover onClose={() => setOpen(false)} className="bottom-full start-0 mb-2 w-[300px]">
          <div className="px-2.5 pb-1 pt-1.5 text-xs font-medium text-subtle">{t("mode")}</div>
          {PERMS.map((p, i) => (
            <MenuItem key={p.id} label={t(p.key)} desc={t(p.key + "_desc")} onClick={() => set(p.id)} shortcut={String(i + 1)}
              right={mode === p.id && <Check size={15} className="mt-0.5 shrink-0 text-accent" />} />
          ))}
        </Popover>
      )}
    </div>
  );
});

// ---------- reasoning effort ----------
// Levels come from the model's API data (router.effort_spec); "prompt" models get an instruction instead.
export const EffortMenu = memo(function EffortMenu() {
  const t = useT();
  const model = useStore((s) => s.prefs.model || s.settings?.active_model || "");
  const caps = useStore((s) => s.modelCaps(model));
  const prof = useStore((s) => s.settings?.model_profiles?.[model]) || {};
  const [open, setOpen] = useState(false);
  const levels = levelsOf(caps);
  if (!model || !levels.length) return null;
  const cur = levelNow(prof, caps);
  const set = async (effort) => {
    setOpen(false);
    const st = useStore.getState();
    try {
      await saveLevel(model, effort);
    } catch (e) { st.notify(t("profile_save_failed"), "error", e.message); }
  };
  return (
    <div className="relative">
      <button onClick={() => setOpen(!open)} title={t("effort")}
        className={`flex h-8 shrink-0 items-center gap-1 rounded-full px-1.5 text-[12.5px] hover:bg-hover @3xl:px-2 ${open ? "bg-hover text-fg" : cur ? "text-accent" : "text-muted"}`}>
        <Gauge size={14} /><span className="hidden @3xl:inline">{t(cur ? `effort_${cur}` : "effort_auto")}</span><ChevronDown size={12} className="hidden @3xl:block" />
      </button>
      {open && (
        <Popover onClose={() => setOpen(false)} className="bottom-full end-0 mb-2 w-[290px]">
          <div className="px-2.5 pb-1 pt-1.5 text-xs leading-snug text-subtle">{t(caps.effort_via === "prompt" ? "effort_desc_prompt" : "effort_desc_api")}{!canStop(caps) && ` ${t("effort_no_off")}`}</div>
          {["", ...levels].map((l) => (
            <MenuItem key={l || "auto"} label={t(l ? `effort_${l}` : "effort_auto")} desc={l ? null : caps.effort_auto ? t("effort_auto_is", { level: t(`effort_${caps.effort_auto}`) }) : t("effort_auto_desc")} onClick={() => set(l)}
              right={cur === l && <Check size={15} className="mt-0.5 shrink-0 text-accent" />} />
          ))}
        </Popover>
      )}
    </div>
  );
});

// ---------- thinking on/off ----------
// Shown only when the model's API data says it can think (Ollama capabilities, OpenRouter reasoning, Anthropic...);
// saved in the model profile, which every request of that model follows.
const ThinkToggle = memo(function ThinkToggle() {
  const t = useT();
  const model = useStore((s) => s.prefs.model || s.settings?.active_model || "");
  const caps = useStore((s) => s.modelCaps(model));
  const prof = useStore((s) => s.settings?.model_profiles?.[model]) || {};
  if (!model || !(caps?.can_think ?? caps?.thinking) || !canStop(caps)) return null; // one that always thinks has only its levels
  const on = prof.thinking !== "off" && !(prof.effort === "off" && prof.thinking !== "on");
  const flip = async () => {
    const st = useStore.getState();
    try {
      await api.put("/api/models/profile", { vision: "auto", streaming: "auto", tools: "auto", ...prof, ...(prof.effort === "off" ? { effort: null } : {}), model, thinking: on ? "off" : "on" });
      await st.refreshSettings();
      st.loadProviderModels(model.split(":")[0]);
    } catch (e) { st.notify(t("profile_save_failed"), "error", e.message); }
  };
  return (
    <button onClick={flip} title={t(on ? "think_on_hint" : "think_off_hint")}
      className={`flex h-8 shrink-0 items-center gap-1 rounded-full px-1.5 text-[12.5px] hover:bg-hover @3xl:px-2 ${on ? "text-accent" : "text-muted"}`}>
      <Brain size={14} /><span className="hidden @3xl:inline">{t(on ? "think_on" : "think_off")}</span>
    </button>
  );
});

// ---------- model picker ----------
// Context window of a local model, editable right here (synced with Settings > Context and the context panel).
function ContextEditor({ id, max, current, onDone }) {
  const t = useT();
  const [v, setV] = useState(current || max || 32768);
  const presets = [8192, 16384, 32768, 65536, 131072, 262144].filter((n) => !max || n <= max);
  const save = async (n) => {
    setV(n);
    try { await useStore.getState().setModelContext(id, n); onDone?.(); } catch { setV(current || max || 32768); } // said by the store
  };
  return (
    <div className="fade-in mx-1 mb-1.5 rounded-xl border border-line bg-bg p-2.5" onClick={(e) => e.stopPropagation()}>
      <div className="mb-1.5 flex items-center justify-between text-[12px]">
        <span className="font-medium">{t("context_size")}</span>
        <span className="font-mono text-muted">{formatTokens(v)}{max ? ` / ${formatTokens(max)}` : ""}</span>
      </div>
      <input type="range" className="slider w-full" min={2048} max={max || 262144} step={1024} value={v}
        onChange={(e) => setV(+e.target.value)} onMouseUp={() => save(v)} onTouchEnd={() => save(v)} onKeyUp={(e) => e.key.startsWith("Arrow") && save(v)} />
      <div className="mt-2 flex flex-wrap gap-1">
        {presets.map((n) => (
          <button key={n} onClick={() => save(n)}
            className={`rounded-md px-1.5 py-0.5 font-mono text-[11px] ${n === v ? "bg-accent text-accent-fg" : "bg-hover text-muted hover:text-fg"}`}>{formatTokens(n)}</button>
        ))}
      </div>
    </div>
  );
}

// Provider id as shown before a model name: "ollama_cloud" -> "ollama-cloud".
const prefixOf = (pid) => String(pid || "").replace(/_/g, "-");

export const ModelPicker = memo(function ModelPicker() {
  const t = useT();
  const models = useStore((s) => s.models);
  const status = useStore((s) => s.modelStatus);
  const overrides = useStore((s) => s.settings?.context?.num_ctx) || {};
  const ctx = useStore((s) => s.context);
  const model = useStore((s) => s.prefs.model || s.settings?.active_model || "");
  const [open, setOpen] = useState(false);
  const [q, setQ] = useState("");
  const [edit, setEdit] = useState(null);
  const [loading, setLoading] = useState(false);
  // Every model carries its provider prefix (ollama:, ollama-cloud:, openrouter:...): searching "openrouter:" or
  // "cloud qwen" finds the right one among providers that serve models of the same name.
  const groups = useMemo(() => {
    const words = q.toLowerCase().split(/\s+/).filter(Boolean);
    return Object.entries(models)
      .map(([pid, p]) => ({ pid, ...p, models: p.models.filter((m) => {
        const hay = `${prefixOf(pid)}:${m.id} ${pid}:${m.id} ${p.name || ""}`.toLowerCase();
        return words.every((w) => hay.includes(w));
      }) }))
      .filter((g) => !q || g.models.length)
      .sort((a, b) => b.local - a.local);
  }, [models, q]);
  const pidOf = model.split(":")[0];
  const off = useStore((s) => s.modelsKnown && !!pidOf && !s.models[pidOf]); // its provider or program was switched off
  const short = off ? t("select_model") : model.split(":").slice(1).join(":") || model || t("select_model");
  const switching = status?.state === "switching" && status.model === model;
  const refresh = async () => {
    if (loading) return;
    setLoading(true);
    try { await useStore.getState().loadModels(true); } finally { setLoading(false); }
  };
  // The window actually used: the saved override, the live value of the active model, or the model maximum.
  // Local models without a saved size run with the model file's num_ctx, else the backend default (router.LOCAL_DEFAULT_CTX).
  // The live value first: with little free memory a model is loaded with a smaller window than the one chosen.
  const currentOf = (id, m, local) => (ctx?.model === id ? ctx.current : null) || overrides[id]
    || (local ? Math.min(m.default_ctx || 32768, m.context || Infinity) : m.context);

  return (
    <div className="relative min-w-[52px] max-w-[150px] shrink @min-[430px]:min-w-[92px] @lg:max-w-[240px]">
      {/* the model's own name first: in a narrow bar "nvidia:nvi..." did not say which model runs */}
      <button onClick={() => setOpen(!open)} title={model || ""} className={`flex h-8 max-w-full items-center gap-1 rounded-full px-2 text-[13px] hover:bg-hover @lg:px-2.5 ${open ? "bg-hover text-fg" : "text-muted"}`}>
        {switching ? <Loader2 size={13} className="shrink-0 animate-spin text-accent" /> : null}
        <span className="truncate">{model && pidOf && !off && <span className="hidden text-subtle @3xl:inline">{prefixOf(pidOf)}:</span>}{String(short || "").split("/").pop()}</span>
        {ctx?.model === model && ctx.current && !off && <span className="hidden shrink-0 font-mono text-[10.5px] text-subtle @3xl:inline">{formatTokens(ctx.current)}</span>}
        <ChevronDown size={13} className={`shrink-0 transition ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <Popover onClose={() => { setOpen(false); setEdit(null); }} className="bottom-full end-0 mb-2 flex max-h-[min(520px,72vh)] w-[min(380px,calc(100vw-24px))] flex-col p-0">
          <div className="flex items-center gap-2 border-b border-line px-3 py-2.5">
            <Search size={14} className="text-subtle" />
            <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("search_models")} className="min-w-0 flex-1 bg-transparent text-[13px] outline-none" />
            <button onClick={refresh} title={t("refresh")} className="rounded-md p-1 text-subtle hover:bg-hover"><RefreshCw size={13} className={loading ? "animate-spin" : ""} /></button>
          </div>
          <div ref={(el) => { if (el && !el.dataset.jumped) { el.dataset.jumped = "1"; requestAnimationFrame(() => el.querySelector("[data-active]")?.scrollIntoView({ block: "center" })); } }}
            className="min-h-0 flex-1 overflow-y-auto px-2 py-1.5">
            {groups.length === 0 && <div className="px-3 py-6 text-center text-xs text-subtle">{t("no_model")}</div>}
            {groups.map((g, gi) => (
              <div key={g.pid} className={gi ? "mt-2 border-t border-line pt-2" : ""}>
                <div className="flex items-center gap-1.5 px-2 pb-1.5 pt-1 text-[11px] font-semibold uppercase tracking-wide text-subtle">
                  {g.local ? <Cpu size={12} className="text-accent" /> : <Cloud size={12} className="text-accent" />}
                  <span className="truncate normal-case tracking-normal text-[12px] text-fg">{g.name}</span>
                  <span className={`rounded px-1 py-px text-[10px] font-medium normal-case tracking-normal ${g.subscription ? "bg-accent/10 text-accent" : "bg-hover"}`}>{g.local ? t("local") : g.subscription ? t("subscription") : t("cloud")}</span>
                  {g.loading && <Loader2 size={12} className="animate-spin text-accent" />}
                  {g.error && <span className="ms-auto truncate normal-case tracking-normal text-danger" title={g.error}>{t("offline")}</span>}
                </div>
                <div className="space-y-1">
                  {g.models.map((m) => {
                    const id = `${g.pid}:${m.id}`;
                    const active = id === model;
                    const cur = currentOf(id, m, g.local);
                    return (
                      <div key={id}>
                        <div onClick={() => { useStore.getState().selectModel(id); setOpen(false); setEdit(null); }} role="button"
                          data-active={active ? "" : undefined}
                          className={`group flex cursor-pointer items-center gap-2 rounded-xl border px-2.5 py-2 text-[13px] transition ${active ? "border-accent/40 bg-accent-soft" : "border-transparent hover:bg-hover"}`}>
                          <span className={`min-w-0 flex-1 truncate ${active ? "font-medium" : ""}`} title={`${prefixOf(g.pid)}:${m.id}`}>
                            <span className="font-normal text-subtle">{prefixOf(g.pid)}:</span>{m.id}</span>
                          <CapIcons m={m} />
                          {cur && (
                            <button onClick={(e) => { e.stopPropagation(); if (g.local) setEdit(edit === id ? null : id); }}
                              title={g.local ? t("edit_context") : t("context")}
                              className={`flex shrink-0 items-center gap-1 rounded-md px-1.5 py-0.5 font-mono text-[10.5px] ${g.local ? "bg-elev text-muted ring-1 ring-line hover:text-accent hover:ring-accent" : "bg-hover text-muted"}`}>
                              {formatTokens(cur)}{g.local && m.context && cur !== m.context ? <span className="text-subtle">/{formatTokens(m.context)}</span> : null}
                              {g.local && <SlidersHorizontal size={10} />}
                            </button>
                          )}
                          {active && <Check size={14} className="shrink-0 text-accent" />}
                        </div>
                        {edit === id && <ContextEditor id={id} max={m.context} current={cur} />}
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
          <div className="border-t border-line p-1.5">
            <MenuItem icon={Settings2} label={t("manage_models")} onClick={() => { useStore.getState().setView("settings"); useStore.setState({ settingsTab: "providers" }); setOpen(false); }} />
            {status?.state === "error" && <div className="px-2.5 pb-1 text-xs text-danger">{status.message}</div>}
          </div>
        </Popover>
      )}
    </div>
  );
});

// ---------- quotes added from messages ("Add to chat") ----------
function QuoteChips() {
  const t = useT();
  const quotes = useStore((s) => s.quotes);
  const [open, setOpen] = useState(false);
  const [edit, setEdit] = useState(null);
  const [flashing, setFlashing] = useState(false);
  const ref = useRef(null);
  useOutside(ref, () => { setOpen(false); setEdit(null); }, open);
  if (!quotes.length) return null;
  const st = useStore.getState();
  const show = (q) => { st.flashQuote(q); setFlashing(true); setTimeout(() => setFlashing(false), 1900); };
  return (
    <div ref={ref} className="relative px-3 pt-3" onMouseEnter={() => setOpen(true)}>
      <div className={`inline-flex items-center gap-1.5 rounded-xl border border-line bg-hover px-2.5 py-1 text-[12.5px] font-medium ${flashing ? "chip-flash" : ""}`}>
        <button onClick={() => (quotes.length === 1 ? show(quotes[0]) : setOpen(!open))} className="flex items-center gap-1.5">
          <MessageSquareQuote size={14} className="text-accent" />{t("quotes_n", { n: quotes.length })}
        </button>
        <button onClick={() => useStore.setState({ quotes: [] })} title={t("remove")} className="rounded-full p-0.5 text-subtle hover:bg-active hover:text-fg"><X size={12} /></button>
      </div>
      {open && (
        <div className="fade-in absolute bottom-full start-3 z-40 mb-1 w-[min(420px,calc(100vw-40px))] rounded-2xl border border-line bg-elev p-1.5 shadow-xl"
          onMouseLeave={() => !edit && setOpen(false)}>
          {quotes.map((q, i) => (
            <div key={q.id} className="group flex items-start gap-2 rounded-xl px-2.5 py-2 hover:bg-hover">
              <span className="mt-0.5 text-xs text-subtle">{i + 1}.</span>
              <div className="min-w-0 flex-1 cursor-pointer" onClick={() => show(q)} title={t("show_in_chat")}>
                <div className="text-[11px] text-subtle">{t("selected_text")}:</div>
                <div className="line-clamp-2 text-[13px]">{q.text}</div>
                {edit === q.id ? (
                  <input autoFocus defaultValue={q.comment} placeholder={t("quote_comment_ph")} onClick={(e) => e.stopPropagation()}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") { useStore.setState((s) => ({ quotes: s.quotes.map((x) => (x.id === q.id ? { ...x, comment: e.target.value } : x)) })); setEdit(null); }
                      if (e.key === "Escape") setEdit(null);
                    }}
                    className="mt-1 w-full rounded-lg border border-line bg-bg px-2 py-1 text-[12.5px] outline-none focus:border-accent" />
                ) : q.comment ? <div className="mt-0.5 text-[12.5px] text-muted">“{q.comment}”</div> : null}
              </div>
              <button onClick={() => setEdit(q.id)} title={t("edit")} className="rounded p-1 text-subtle hover:text-fg"><Pencil size={13} /></button>
              <button onClick={() => st.removeQuote(q.id)} title={t("remove")} className="rounded p-1 text-subtle hover:text-danger"><Trash2 size={13} /></button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

const OfficeCrew = lazy(() => import("./office/Give").then((m) => ({ default: m.Crew })));

// The team of a chat stays with it, also after the page was loaded again: every chat has its own
const TEAMS = "aiiq_chat_teams";
const teams = () => { try { return JSON.parse(localStorage.getItem(TEAMS)) || {}; } catch { return {}; } };
const teamOf = (sid) => teams()[sid] || null;
const keepTeam = (sid, v) => { if (!sid) return; const all = teams(); delete all[sid]; if (v) all[sid] = v; try { localStorage.setItem(TEAMS, JSON.stringify(Object.fromEntries(Object.entries(all).slice(-200)))); } catch { /* private window */ } };

export default function Composer() {
  const t = useT();
  const sessionId = useStore((s) => s.sessionId);
  const running = useStore((s) => !!s.runs[s.sessionId]);
  const attachments = useStore((s) => s.attachments);
  const catalog = useStore((s) => s.catalog);
  const lang = useStore((s) => s.prefs.lang);
  const [text, setTextState] = useState("");
  const [before, setBefore] = useState(""); // text before the caret (for / and @ suggestions)
  const [menu, setMenu] = useState(false);
  const [picker, setPicker] = useState(null); // "/" or "@" browse list opened from the + menu
  const [planMode, setPlanMode] = useState(false);
  const [goalMode, setGoalMode] = useState(false);
  const [teamMode, setTeamMode] = useState(() => teamOf(sessionId)); // Multi-agent mode: { members: [model ids, "codex", "claude"] }
  const [teamPick, setTeamPick] = useState(false);
  const multiOn = useStore((s) => !!s.settings?.multi_model?.enabled || Object.values(s.models).some((p) => !p.local)); // any cloud model or coding agent can be a member
  const known = useStore((s) => !!s.settings && Object.keys(s.models).length > 0); // before the lists are there nothing can be said about it
  const chooseTeam = (v) => { setTeamMode(v); keepTeam(useStore.getState().sessionId, v); };
  useEffect(() => { if (known && !multiOn) setTeamMode(null); }, [multiOn, known]); // the pool was switched off: no team on the next message
  const [factoryMode, setFactoryMode] = useState(""); // "web" | "app" factory: eight stages, design to package
  const [factoryPick, setFactoryPick] = useState(""); // the factory just chosen: one model or a team is asked first
  const [drawing, setDrawing] = useState(false);
  const folderInput = useRef(null);
  const [listening, setListening] = useState(false);
  const [sel, setSel] = useState(0);
  const [editing, setEditing] = useState(null); // index of the attached image open in the editor
  const fileInput = useRef(null);
  const imageVideoInput = useRef(null); // (+) > Image to video: pick a photo, attach it, ask for animate_image
  const ta = useRef(null); // the rich editor's handle
  const st = useStore.getState();
  const names = useMemo(() => ({ "@": new Set(catalog.agents.map((x) => x.name)), "/": new Set(catalog.skills.map((x) => x.name)) }), [catalog]);
  // Callers that used to set the textarea value: plain text into the editor (function form keeps working).
  // A local model reads the prompt's fixed part while the user is still writing (backend llm/warm.py): asked once when
  // an empty box gets its first character. The server answers at once and does nothing when it is already read.
  const typing = !!text.trim();
  useEffect(() => {
    const s = useStore.getState();
    const m = s.currentModel?.() || s.prefs.model || s.settings?.active_model || "";
    if (typing && !running && m && s.models[m.split(":")[0]]?.local) api.post("/api/models/warm", { model: m, session: sessionId || "" }).catch(() => {});
  }, [typing]); // eslint-disable-line react-hooks/exhaustive-deps
  const setText = (v) => {
    const next = typeof v === "function" ? v(ta.current?.getMarkdown() || "") : v;
    if (!next) ta.current?.clear(); else ta.current?.setText(next);
  };

  // Per-chat drafts (lib/drafts): leaving a chat keeps what was typed and attached; coming back brings it back,
  // also after a reload or a power cut. A new chat that gets created by an upload keeps its draft (it moves along).
  const shownKey = useRef(null);
  const latest = useRef(null); // {key, text, att}: what the composer of the shown chat holds right now
  const draftTimer = useRef(null);
  useEffect(() => {
    const key = draftKey(sessionId);
    const prev = shownKey.current;
    // the chat being left: its draft is saved at once (newChat already emptied the store's attachments)
    clearTimeout(draftTimer.current);
    if (prev && latest.current?.key === prev) saveDraft(prev, latest.current.text, latest.current.att);
    shownKey.current = key;
    const s = useStore.getState();
    if (prev === "new" && key !== "new" && !s.loadingMessages && !s.messages.length && !getDraft(key)) {
      moveDraft("new", key); // the new chat was just created (first upload / send): same draft
      ta.current?.focus();
      return;
    }
    const d = getDraft(key);
    if (d?.text) ta.current?.setText(d.text); else ta.current?.clear();
    useStore.setState({ attachments: d?.attachments || [] });
    if (d?.attachments?.some((a) => a.kind === "image")) {
      restoreImages(sessionId, d.attachments).then((att) => { if (shownKey.current === key) useStore.setState({ attachments: att }); });
    }
    ta.current?.focus();
  }, [sessionId]);
  useEffect(() => { // save while typing / attaching (debounced), and at once when the page closes
    if (shownKey.current == null) return;
    clearTimeout(draftTimer.current);
    const key = shownKey.current;
    latest.current = { key, text: ta.current?.getMarkdown() ?? text, att: attachments };
    draftTimer.current = setTimeout(() => saveDraft(key, latest.current.text, latest.current.att), 400);
  }, [text, attachments]);
  useEffect(() => {
    const flush = () => latest.current && saveDraft(latest.current.key, ta.current?.getMarkdown() ?? latest.current.text, useStore.getState().attachments);
    addEventListener("beforeunload", flush);
    addEventListener("pagehide", flush);
    return () => { removeEventListener("beforeunload", flush); removeEventListener("pagehide", flush); };
  }, []);
  useEffect(() => { // a message that waited for the model comes back (to edit it, or because the task was stopped)
    const back = (e) => {
      const { text: again, attachments: files } = e.detail || {};
      const now = ta.current?.getMarkdown()?.trim() || "";
      ta.current?.setText([again, now].filter(Boolean).join("\n\n"));
      if (files?.length) restoreImages(useStore.getState().sessionId, files).then((a) => useStore.setState((s) => ({ attachments: [...s.attachments, ...a] })));
      ta.current?.focus();
    };
    addEventListener("aiiq:back", back);
    return () => removeEventListener("aiiq:back", back);
  }, []);
  useEffect(() => {
    const f = () => ta.current?.focus();
    addEventListener("aiiq:focus-composer", f);
    return () => removeEventListener("aiiq:focus-composer", f);
  }, []);

  const mention = useMemo(() => {
    const m = before.match(/(?:^|[\s\u00a0])([@/#])([\w./-]*)$/);
    if (!m) return null;
    if (m[1] === "#") return { trigger: "#", query: m[2] }; // MCP tools (the picker loads them; empty: how to add)
    const list = m[1] === "/" ? catalog.skills : catalog.agents;
    return list.length ? { trigger: m[1], query: m[2] } : null;
  }, [before, catalog]);
  const pickItems = useRef([]);
  useEffect(() => setSel(0), [mention?.query, mention?.trigger]);

  // (+) menu modes: a coloured chip (make an image / a video / a document...) instead of an instruction typed into
  // the box; document modes show their template gallery; image-to-video asks for the picture first.
  const [mode, setMode] = useState(null); // {id}
  const [tpl, setTpl] = useState(null); // a template of the gallery, or {creator: true}
  const [image, setImage] = useState(""); // image to video: the picture (folder path or attachment name)
  const [gallery, setGallery] = useState(false);
  const [imgPicker, setImgPicker] = useState(false);
  const [mcpPicker, setMcpPicker] = useState(false);
  const [argsOpen, setArgsOpen] = useState(false); // the MCP tool's argument fields under its chip
  const mcpTools = useStore((s) => s.mcpTools);
  const mcpSchema = (tool) => mcpTools.find((x) => x.name === tool)?.schema || {};
  // An MCP tool picked (# list, + menu, Settings > Try): its chip, and its arguments as fields to fill in
  const pickMcp = (tool, vals = {}) => {
    setMode({ id: "mcp", tool, vals, args: argsFromVals(mcpSchema(tool), vals) }); setTpl(null); setImage(""); setGallery(false);
    setArgsOpen(Object.keys(mcpSchema(tool).properties || {}).length > 0 || !mcpTools.length);
    ta.current?.focus();
  };
  const setMcpVals = (vals) => setMode((m) => ({ ...m, vals, args: argsFromVals(mcpSchema(m.tool), vals) }));
  useEffect(() => { useStore.getState().loadMcpTools(); }, []);
  // Settings > MCP > Try > "Use in chat": that tool arrives here as an MCP chip
  const mcpTool = useStore((s) => s.mcpTool);
  useEffect(() => {
    if (!mcpTool) return;
    pickMcp(typeof mcpTool === "string" ? mcpTool : mcpTool.tool, typeof mcpTool === "string" ? {} : mcpTool.vals);
    useStore.setState({ mcpTool: null });
    ta.current?.focus();
  }, [mcpTool]);
  const chooseMode = (id) => {
    setMenu(false);
    setMode({ id }); setTpl(null); setImage("");
    setGallery(!!MODES[id].doc);
    if (id === "img2video") setImgPicker(true);
    if (id === "mcp") setMcpPicker(true);
    ta.current?.focus();
  };
  const clearMode = () => { setMode(null); setTpl(null); setImage(""); setGallery(false); };
  const mcpIds = useStore((s) => s.mcpIds);
  useEffect(() => { // the chosen tool's server was deleted: nothing left to call
    if (mode?.id === "mcp" && mode.tool && mcpIds && !mcpIds.includes(mode.tool.split("/")[0])) clearMode();
  }, [mcpIds]);
  const pickTemplate = (tp) => {
    setTpl(tp); setGallery(false);
    if (!ta.current?.getMarkdown()?.trim()) ta.current?.setText(t("tpl_use_text"));
    ta.current?.focus();
  };
  const startCreator = () => {
    setTpl({ creator: true }); setGallery(false);
    ta.current?.setText(t("tpl_creator_text"));
    ta.current?.focus();
  };
  // A file is still on its way: the message waits for it (it went out without the file) and is sent when it is here.
  const uploading = useStore((s) => s.uploading);
  const [waits, setWaits] = useState(false);
  useEffect(() => { if (waits && !uploading.length) { setWaits(false); submit(); } }, [waits, uploading.length]);
  const chatWas = useRef(sessionId);
  useEffect(() => { if (chatWas.current) setWaits(false); chatWas.current = sessionId; }, [sessionId]); // another chat was opened
  // Plan, goal, team, factory and the coloured mode belong to the chat they were chosen in: they went along to the next chat opened
  const modesOf = useRef({}), modesNow = useRef(null), modesKey = useRef(null);
  modesNow.current = { planMode, goalMode, teamMode, factoryMode, mode, tpl, image };
  useEffect(() => {
    const key = draftKey(sessionId), prev = modesKey.current;
    modesKey.current = key;
    if (prev == null || prev === key) return;
    const s = useStore.getState();
    if (prev === "new" && !s.loadingMessages && !modesOf.current[key]) { delete modesOf.current.new; keepTeam(key, modesNow.current.teamMode); return; } // the new chat got its number: the same chat; the next new chat starts clean (finding 1327)
    modesOf.current[prev] = modesNow.current;
    const m = modesOf.current[key] || {};
    setPlanMode(!!m.planMode); setGoalMode(!!m.goalMode); setTeamMode(modesOf.current[key] ? m.teamMode || null : teamOf(key)); setFactoryMode(m.factoryMode || "");
    setMode(m.mode || null); setTpl(m.tpl || null); setImage(m.image || ""); setGallery(false); setFactoryPick(""); setTeamPick(false);
  }, [sessionId]);
  const submit = (override) => {
    if (override == null && useStore.getState().uploading.length) return setWaits(true);
    const typed = (override ?? ta.current?.getMarkdown() ?? text).trim();
    if (!typed && !(mode && (tpl || image || mode.tool))) return; // while a task runs the message steers it (store.send)
    const prefix = modeInstruction(t, mode, tpl, image);
    const value = (prefix + typed).trim();
    const agentName = (id) => st.cliAgents?.find((c) => c.id === id)?.name || id.split(":").slice(1).join(":") || id;
    st.send(value, { planMode, goalMode, factoryMode, teamMode, openFile: openFileOf(useStore.getState()),
      chips: [...modeChips(t, mode, tpl, image, prefix), ...flagChips(t, { teamMode, factoryMode, goalMode, planMode }, agentName)] });
    if (override == null) ta.current?.clear();
    clearMode();
    setFactoryMode("");
  };
  const insert = (name, sig = mention?.trigger) => {
    if (sig === "#") { ta.current?.dropTrigger(); setPicker(null); pickMcp(name); return; } // the tool chip + its fields
    ta.current?.insertMention(sig, name); setPicker(null);
  };
  const addFiles = (files) => st.addAttachments(files);
  // A whole folder goes into the chat's working folder with its structure; the message mentions where it is.
  const addFolder = async (files) => {
    if (!files.length) return;
    const sid = await st.ensureSession();
    const rel = (f) => f.relPath || f.webkitRelativePath;
    const top = rel(files[0]).split("/")[0];
    const id = st.notify(t("uploading_folder", { name: top, n: files.length }), "busy");
    let ok = 0;
    for (const f of files) {
      const dir = rel(f).split("/").slice(0, -1).join("/");
      try { await api.upload(`/api/sessions/${sid}/fs/upload?path=${encodeURIComponent(dir)}`, f); ok += 1; } catch {}
    }
    st.dismiss(id);
    st.notify(t("folder_uploaded", { name: top, n: ok }), ok === files.length ? "ok" : "warn");
    useStore.setState((s) => ({ fsTick: s.fsTick + 1 }));
    ta.current?.insertText(`${ta.current?.getMarkdown() ? " " : ""}${t("folder_ref", { name: top })} `);
  };
  // Files and folders dropped anywhere on the chat (ChatView's drop zone) arrive here.
  const dropRef = useRef(null);
  dropRef.current = ({ files, folders }) => { if (files.length) addFiles(files); for (const f of folders) addFolder(f); };
  useEffect(() => {
    const on = (e) => dropRef.current(e.detail);
    addEventListener("aiiq:drop", on);
    return () => removeEventListener("aiiq:drop", on);
  }, []);
  const onKeyDown = (e) => {
    // Backspace in an empty box takes the template chip off, then the mode chip
    if (e.key === "Backspace" && mode && !ta.current?.getMarkdown()) {
      e.preventDefault();
      if (tpl) setTpl(null); else clearMode();
      return;
    }
    const n = pickItems.current.length;
    if (mention && n) {
      if (e.key === "ArrowDown") { e.preventDefault(); return setSel((sel + 1) % n); }
      if (e.key === "ArrowUp") { e.preventDefault(); return setSel((sel - 1 + n) % n); }
      if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); return insert(pickItems.current[sel].name); }
      if (e.key === "Escape") { e.preventDefault(); return setBefore(""); }
    }
  };
  const hearing = useRef(null);
  const mic = () => {
    if (hearing.current) return hearing.current.stop(); // pressed again: what was said so far is written
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return st.notify(t("mic_unsupported"), "error");
    const r = new SR();
    r.lang = speech.speechLocale(lang);
    r.onresult = (e) => ta.current?.insertText((ta.current?.getMarkdown() ? " " : "") + e.results[0][0].transcript);
    r.onend = () => { hearing.current = null; setListening(false); };
    hearing.current = r;
    setListening(true);
    try { r.start(); } catch { r.onend(); }
  };
  const prefix = (p) => { setText((x) => p + x); setMenu(false); };
  const hasMessages = useStore((s) => s.messages.length > 0); // the empty chat has the same button in the middle of the page
  const plusRef = useRef(null);
  const menuRef = useRef(null);
  useOutside(menuRef, () => setMenu(false), menu, () => plusRef.current);
  const pickerRef = useRef(null);
  useOutside(pickerRef, () => setPicker(null), !!picker);

  // Voice task control (lib/voiceControl): commands run the app, other speech is dictated into the box.
  const [voice, setVoice] = useState("off");
  const vc = useRef(null);
  const textRef = useRef(text);
  textRef.current = text;
  const onVoice = useRef(null);
  onVoice.current = ({ cmd, text: said }) => {
    const s = useStore.getState();
    const sid = s.sessionId;
    const full = [textRef.current, said].filter(Boolean).join(" ").trim();
    if (!cmd) { if (said) setText(full); return; }
    const done = (key) => s.notify(t(key), "ok");
    if (cmd === "send") {
      if (!full) return s.notify(t("voice_nothing_to_send"), "warn");
      if (running) return s.notify(t("voice_busy"), "warn");
      setText("");
      s.send(full, { planMode, goalMode, factoryMode, teamMode });
      setFactoryMode("");
      return done("voice_cmd_send");
    }
    if (cmd === "stop") { if (running) { s.cancelRun(); done("voice_cmd_stop"); } return; }
    if (cmd === "approve" || cmd === "deny") {
      const a = sid && s.runs[sid]?.approvals?.[0];
      if (!a) return s.notify(t("voice_no_approval"), "warn");
      s.answerApproval(sid, a, cmd === "approve");
      return done(cmd === "approve" ? "voice_cmd_approve" : "voice_cmd_deny");
    }
    if (cmd === "new") { s.newChat(); return done("voice_cmd_new"); }
    if (cmd === "clear") return setText("");
    if (cmd === "read") {
      const m = [...(s.messages || [])].reverse().find((x) => x.role === "assistant" && x.content);
      if (m) speech.speak(m.id, m.content, speech.speechOpts(s.prefs));
      return;
    }
    if (cmd === "quiet") return Promise.resolve(speech.stopSpeech());
    if (cmd === "off") vc.current?.disable();
  };
  useEffect(() => () => vc.current?.dispose(), []);
  // Live voice talk (lib/talk): each finished spoken turn is sent, the answer is read aloud, then it listens again.
  const [talk, setTalk] = useState("off");
  const [heard, setHeard] = useState("");
  const tk = useRef(null);
  useEffect(() => () => { tk.current?.dispose(); useStore.setState({ talk: false }); }, []);
  const toggleTalk = async () => {
    if (talk === "speaking") return speech.stopSpeech(); // pressed while it reads: the reading stops, it listens again
    if (talk !== "off") { tk.current?.disable(); return speech.stopSpeech(); }
    if (voice !== "off") vc.current?.disable(); // one listener at a time
    if (hearing.current) hearing.current.stop();
    const { createTalk } = await import("../lib/talk");
    tk.current?.dispose();
    tk.current = createTalk({ lang: lang || "tr", onHeard: setHeard,
      onSaid: (said) => useStore.getState().send(said, { voice: true }),
      onState: (x) => {
        setTalk(x === "denied" ? "off" : x);
        useStore.setState({ talk: x === "listening" || x === "speaking" });
        if (x === "denied") st.notify(t("mic_denied"), "error");
      } });
    if (!tk.current) return st.notify(t("mic_unsupported"), "error");
    tk.current.enable();
    st.notify(t("talk_hint"), "info");
  };
  const toggleVoice = async () => {
    if (talk !== "off") tk.current?.disable();
    if (voice !== "off") return vc.current?.disable();
    const { createVoiceControl } = await import("../lib/voiceControl");
    vc.current?.dispose();
    vc.current = createVoiceControl({ lang: lang || "tr", onResult: (r) => onVoice.current(r),
      onState: (x) => { setVoice(x === "denied" ? "off" : x); if (x === "denied") st.notify(t("mic_denied"), "error"); } });
    if (!vc.current) return st.notify(t("mic_unsupported"), "error");
    vc.current.enable();
    st.notify(t("voice_on_hint"), "info");
  };

  return (
    <div className="@container mx-auto w-full max-w-[60rem] px-2.5 pb-[max(10px,env(safe-area-inset-bottom))] sm:px-4 sm:pb-5">
      <SteerQueue sid={sessionId} />
      <div className="relative rounded-[26px] border border-line bg-elev shadow-[0_2px_12px_rgb(0_0_0/0.06)] transition focus-within:shadow-[0_4px_20px_rgb(0_0_0/0.09)]">
        {attachments.length + uploading.length > 0 && (
          <div className="flex gap-2 overflow-x-auto px-3 pt-3">
            {attachments.map((a, i) => (
              <FileChip key={i} file={a} onEdit={a.kind === "image" && a.b64 ? () => setEditing(i) : undefined}
                onRemove={() => useStore.setState((s) => ({ attachments: s.attachments.filter((_, j) => j !== i) }))} />
            ))}
            {uploading.map((f) => (
              <span key={f.id} className="flex max-w-48 shrink-0 items-center gap-2 self-center rounded-xl border border-line bg-panel px-3 py-2 text-xs text-muted">
                <Loader2 size={13} className="shrink-0 animate-spin text-accent" /><span className="truncate">{f.name}</span></span>
            ))}
          </div>
        )}

        <QuoteChips />
        <OpenFileChip />

        {mention && !picker && (
          <CatalogPicker trigger={mention.trigger} query={mention.query} typed sel={sel}
            onSel={(i, items) => { pickItems.current = items; setSel(i); }} onPick={(name) => insert(name)} />
        )}
        {picker && (
          <div ref={pickerRef}>
            <CatalogPicker trigger={picker} onPick={(name) => insert(name, picker)} onClose={() => setPicker(null)} />
          </div>
        )}

        {menu && (
          <div ref={menuRef} className="fade-in absolute bottom-full start-0 end-0 z-40 mb-2 max-h-[min(520px,62vh)] overflow-y-auto rounded-2xl border border-line bg-elev p-1.5 shadow-xl">
            <div className="px-2.5 pb-0.5 pt-1 text-[11px] font-semibold uppercase tracking-wider text-subtle">{t("add")}</div>
            <MenuItem icon={Paperclip} color="bg-blue-500/15 text-blue-500" label={t("files_and_folders")} desc={t("files_desc")} onClick={() => { fileInput.current.click(); setMenu(false); }} />
            <MenuItem icon={FolderUp} color="bg-sky-500/15 text-sky-500" label={t("folder")} onClick={() => { folderInput.current.click(); setMenu(false); }} />
            <MenuItem icon={Sparkles} color="bg-amber-500/15 text-amber-500" label={t("skills")} desc={t("skills_pick_desc")} shortcut="/" onClick={() => { setMenu(false); setPicker("/"); }} />
            <MenuItem icon={Bot} color="bg-violet-500/15 text-violet-500" label={t("agents")} desc={t("agents_pick_desc")} shortcut="@" onClick={() => { setMenu(false); setPicker("@"); }} />
            <MenuItem icon={Chrome} color="bg-green-500/15 text-green-600" label={t("add_chrome")} desc={t("add_chrome_desc")} onClick={() => prefix("@tester ")} />
            <MenuItem icon={FolderGit2} color="bg-indigo-500/15 text-indigo-500" label={t("work_in_project")} onClick={() => { useStore.setState({ dialog: { type: "project" } }); setMenu(false); }} />
            <MenuItem icon={Factory} color="bg-emerald-500/15 text-emerald-600" label={t("factory")} desc={t("factory_desc")} onClick={() => { setMenu(false); if (factoryMode === "web") setFactoryMode(""); else setFactoryPick("web"); }} right={factoryMode === "web" && <Check size={14} className="mt-0.5 text-accent" />} />
            <MenuItem icon={Smartphone} color="bg-blue-500/15 text-blue-600" label={t("app_factory")} desc={t("app_factory_desc")} onClick={() => { setMenu(false); if (factoryMode === "app") setFactoryMode(""); else setFactoryPick("app"); }} right={factoryMode === "app" && <Check size={14} className="mt-0.5 text-accent" />} />
            {/* Multi-agent mode works on the multi-model pool: with the pool off the item explains that and opens its settings */}
            <MenuItem icon={Users} color="bg-orange-500/15 text-orange-500" label={t("team_mode")} desc={t(multiOn ? "team_mode_desc" : "team_mode_off")}
              onClick={() => { setMenu(false); if (multiOn) setTeamPick(true); else { useStore.getState().setView("settings"); useStore.setState({ settingsTab: "multi" }); } }}
              right={teamMode ? <Check size={14} className="mt-0.5 text-accent" /> : !multiOn && <span className="mt-0.5 shrink-0 rounded-full bg-hover px-1.5 py-px text-[10px] font-medium text-subtle">{t("team_mode_off_badge")}</span>} />
            <MenuItem icon={Target} color="bg-rose-500/15 text-rose-500" label={t("goal")} desc={t("goal_desc")} onClick={() => { setGoalMode(!goalMode); setMenu(false); ta.current?.focus(); }} right={goalMode && <Check size={14} className="mt-0.5 text-accent" />} />
            <MenuItem icon={ListTodo} color="bg-teal-500/15 text-teal-500" label={t("plan_mode")} desc={t("plan_mode_desc")} onClick={() => { setPlanMode(!planMode); setMenu(false); ta.current?.focus(); }} right={planMode && <Check size={14} className="mt-0.5 text-accent" />} />
            <MenuItem icon={PenTool} color="bg-fuchsia-500/15 text-fuchsia-500" label={t("drawing")} desc={t("drawing_desc")} onClick={() => { setDrawing(true); setMenu(false); }} />
            <div className="@min-[360px]:hidden"><MenuItem icon={Headphones} color="bg-emerald-500/15 text-emerald-600" label={t(talk === "off" ? "talk_on" : "talk_off")} onClick={() => { setMenu(false); toggleTalk(); }} /></div>
            <div className="@min-[400px]:hidden"><MenuItem icon={AudioLines} color="bg-emerald-500/15 text-emerald-500" label={t(voice === "on" ? "voice_mode_off" : "voice_mode_on")} onClick={() => { setMenu(false); toggleVoice(); }} /></div>
            <MenuItem icon={Camera} color="bg-cyan-500/15 text-cyan-500" label={t("web_shot")} desc={t("web_shot_desc")} onClick={() => chooseMode("web_shot")} />
            <MenuItem icon={Plug} color="bg-violet-500/15 text-violet-500" label={t("mcp_tool")} desc={t("mcp_tool_desc")} shortcut="#" onClick={() => { setMenu(false); setPicker("#"); }} />
            <MenuSep />
            <div className="px-2.5 pb-0.5 pt-1 text-[11px] font-semibold uppercase tracking-wider text-subtle">{t("create_menu")}</div>
            <MenuItem icon={Clapperboard} color="bg-violet-500/15 text-violet-500" label={t("vs_title")} desc={t("vs_menu_desc")} onClick={() => { useStore.getState().openStudio(""); setMenu(false); }} />
            <MenuItem icon={Film} color="bg-pink-500/15 text-pink-500" label={t("make_video")} desc={t("make_video_desc")} onClick={() => chooseMode("make_video")} />
            <MenuItem icon={Sparkles} color="bg-rose-500/15 text-rose-500" label={t("make_aiclip")} desc={t("make_aiclip_desc")} onClick={() => chooseMode("make_aiclip")} />
            <MenuItem icon={ImageIcon} color="bg-pink-500/15 text-pink-600" label={t("img2video")} desc={t("img2video_desc")} onClick={() => chooseMode("img2video")} />
            <MenuItem icon={Palette} color="bg-amber-500/15 text-amber-500" label={t("lm_title")} desc={t("lm_menu_desc")} onClick={() => { useStore.setState({ dialog: { type: "logo" } }); setMenu(false); }} />
            <MenuItem icon={ImageIcon} color="bg-orange-500/15 text-orange-500" label={t("make_image")} desc={t("make_image_desc")} onClick={() => chooseMode("make_image")} />
            <MenuItem icon={Volume2} color="bg-emerald-500/15 text-emerald-500" label={t("vl_tts_title")} desc={t("vl_tts_menu_desc")} onClick={() => { useStore.setState({ dialog: { type: "tts" } }); setMenu(false); }} />
            <MenuItem icon={FileAudio} color="bg-sky-500/15 text-sky-500" label={t("vl_stt_title")} desc={t("vl_stt_menu_desc")} onClick={() => { useStore.setState({ dialog: { type: "stt" } }); setMenu(false); }} />
            <MenuSep />
            <div className="px-2.5 pb-0.5 pt-1 text-[11px] font-semibold uppercase tracking-wider text-subtle">{t("plugins")}</div>
            <MenuItem icon={FileText} color="bg-blue-600/15 text-blue-600" label={t("documents")} desc={t("documents_desc")} onClick={() => chooseMode("docx")} />
            <MenuItem icon={FileType2} color="bg-red-500/15 text-red-500" label={t("pdf")} desc={t("pdf_desc")} onClick={() => chooseMode("pdf")} />
            <MenuItem icon={FileSpreadsheet} color="bg-green-600/15 text-green-600" label={t("spreadsheets")} desc={t("spreadsheets_desc")} onClick={() => chooseMode("xlsx")} />
            <MenuItem icon={Presentation} color="bg-orange-600/15 text-orange-600" label={t("presentations")} desc={t("presentations_desc")} onClick={() => chooseMode("pptx")} />
          </div>
        )}

        {gallery && mode && MODES[mode.id].doc && (
          <div className="absolute bottom-full start-0 end-0 z-30">
            <TemplateGallery kind={MODES[mode.id].doc} selected={tpl?.id} onPick={pickTemplate} onCreate={startCreator} onClose={() => setGallery(false)} />
          </div>
        )}
        {imgPicker && <ImagePicker onClose={() => setImgPicker(false)} onPick={(p) => { setImage(p.path || p.name); setImgPicker(false); ta.current?.focus(); }} />}
        <ModeChips mode={mode} tpl={tpl} image={image} onClear={clearMode} onClearTpl={() => { setTpl(null); if (mode && MODES[mode.id].doc) setGallery(true); }}
          onPickImage={() => (mode?.id === "mcp" ? setMcpPicker(true) : setImgPicker(true))}
          argsOpen={argsOpen} onToggleArgs={() => setArgsOpen((o) => !o)} />
        {mode?.id === "mcp" && mode.tool && argsOpen && (
          <div className="fade-in mx-3 mt-2 rounded-xl border border-violet-500/25 bg-violet-500/[0.04] px-3 py-2.5">
            <div className="mb-2 flex items-start gap-2">
              <span className="min-w-0 flex-1 text-[11.5px] leading-snug text-muted line-clamp-2">{mcpTools.find((x) => x.name === mode.tool)?.description || t("mcp_args_hint")}</span>
              <button onClick={() => setMcpPicker(true)} className="shrink-0 text-[11.5px] text-accent hover:underline">{t("mcp_change_tool")}</button>
            </div>
            <McpArgFields compact schema={mcpSchema(mode.tool)} vals={mode.vals || {}} onChange={setMcpVals} />
          </div>
        )}
        {mcpPicker && <McpToolPicker onClose={() => { setMcpPicker(false); if (mode?.id === "mcp" && !mode.tool) clearMode(); }}
          onPick={(tool) => { setMcpPicker(false); pickMcp(tool); }} />}
        {mode && MODES[mode.id].doc && !gallery && !tpl && (
          <button onClick={() => setGallery(true)} className="mx-3 mt-1 inline-flex items-center gap-1 text-[11.5px] text-accent hover:underline"><LayoutTemplate size={12} />{t("tpl_show")}</button>
        )}
        <RichInput ref={ta} names={names} placeholder={mode ? t(`mode_ph_${mode.id}`) : t("placeholder")} onKeyDown={onKeyDown} onSubmit={() => submit()}
          onChange={(md, b) => { setTextState(md); setBefore(b); }}
          onPaste={(e) => {
            const f = [...e.clipboardData.files];
            if (f.length) { e.preventDefault(); addFiles(f); return; }
            // A copied message that starts with a mode's instruction (MCP tool, make an image...): the chip comes back
            // instead of the raw instruction text (a template's instruction stays text: it cannot be rebuilt here)
            const pasted = e.clipboardData.getData("text/plain") || "";
            const chips = mode ? [] : chipsFromText(t, pasted);
            if (chips.length && MODES[chips[0].id] && !chips.some((c) => c.kind === "tpl")) {
              e.preventDefault();
              const tool = chips.find((c) => c.kind === "tool")?.label;
              const args = chips.find((c) => c.kind === "args")?.args;
              if (tool) { pickMcp(tool, valsFromArgs(mcpSchema(tool), args)); setArgsOpen(false); }
              else { setMode({ id: chips[0].id }); setTpl(null); setImage(""); }
              const rest = pasted.slice((chips[0].strip || "").length).trim();
              if (rest) ta.current?.insertText(rest, false);
            }
          }} />
        <MathPreview text={text} />

        <div className="flex min-w-0 items-center gap-0.5 px-2 pb-2">
          <div className="relative">
            <button ref={plusRef} onClick={() => setMenu(!menu)} className={`grid h-8 w-8 touch-lg place-items-center rounded-full hover:bg-hover ${menu ? "bg-hover text-fg" : "text-muted"}`} title={t("add")}><Plus size={18} className={`transition ${menu ? "rotate-45" : ""}`} /></button>
          </div>
          <input ref={fileInput} type="file" multiple hidden onChange={(e) => { addFiles([...e.target.files]); e.target.value = ""; }} />
          <input ref={imageVideoInput} type="file" accept="image/*" hidden onChange={(e) => {
            const files = [...e.target.files]; e.target.value = "";
            if (!files.length) return;
            addFiles(files);
            setText((x) => t("img2video_prefix", { name: files[0].name }) + x);
            ta.current?.focus();
          }} />
          <input ref={folderInput} type="file" multiple hidden webkitdirectory="" directory="" onChange={(e) => { addFolder([...e.target.files]); e.target.value = ""; }} />
          {drawing && <DrawingDialog onClose={() => setDrawing(false)} onSend={(f) => addFiles([f])} />}
          {editing != null && attachments[editing] && (
            <DrawingDialog image={attachments[editing]} onClose={() => setEditing(null)}
              onSend={(f) => st.addAttachments([f], editing)} />
          )}
          <PermissionMenu />
          {hasMessages && <PlaceButton />}
          {planMode && <button onClick={() => setPlanMode(false)} className="flex items-center gap-1 rounded-full bg-accent-soft px-2.5 py-0.5 text-xs font-medium text-accent"><ListTodo size={12} />{t("plan_mode")} ✕</button>}
          {factoryMode && <button onClick={() => setFactoryMode("")} title={t(factoryMode === "app" ? "app_factory_desc" : "factory_desc")} className={`flex min-w-[46px] shrink-[4] items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium ${factoryMode === "app" ? "bg-blue-500/12 text-blue-700 dark:text-blue-300" : "bg-emerald-500/12 text-emerald-700 dark:text-emerald-300"}`}>{factoryMode === "app" ? <Smartphone size={12} className="shrink-0" /> : <Factory size={12} className="shrink-0" />}<span className="hidden truncate @md:inline">{t(factoryMode === "app" ? "app_factory" : "factory")}</span><span className="shrink-0">✕</span></button>}
          {teamMode && <button onClick={() => chooseTeam(null)} title={(teamMode.names || teamMode.members).join(", ")} className="flex min-w-[46px] shrink-[4] items-center gap-1 rounded-full bg-orange-500/12 px-2.5 py-0.5 text-xs font-medium text-orange-700 dark:text-orange-300"><Users size={12} className="shrink-0" /><span className="hidden truncate @md:inline">{t("team_mode")}</span>{(teamMode.names || teamMode.members).length > 0 && <span className="shrink-0">· {(teamMode.names || teamMode.members).length}</span>}<span className="shrink-0">✕</span></button>}
          {factoryPick && <FactoryHow kind={factoryPick} team={multiOn} onClose={() => setFactoryPick("")}
            onOne={() => { setFactoryMode(factoryPick); setTeamMode(null); setFactoryPick(""); ta.current?.focus(); }}
            onTeam={() => { setFactoryMode(factoryPick); setFactoryPick(""); setTeamPick(true); }} />}
          {teamPick && <TeamPicker value={teamMode} onClose={() => setTeamPick(false)} onPick={(v) => { chooseTeam(v); setTeamPick(false); ta.current?.focus(); }} />}
          {talk !== "off" && <button onClick={toggleTalk} title={t(talk === "speaking" ? "talk_speaking" : "talk_off")}
            className="flex min-w-[46px] max-w-[60%] shrink-[2] items-center gap-1.5 rounded-full bg-emerald-500/12 px-2.5 py-0.5 text-xs font-medium text-emerald-700 dark:text-emerald-300">
            <span className={`h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-500 ${talk === "listening" ? "animate-pulse" : ""}`} />
            <span className="truncate">{heard || t(talk === "speaking" ? "talk_speaking" : running ? "talk_thinking" : "talk_listening")}</span></button>}
          {goalMode && <button onClick={() => setGoalMode(false)} className="flex items-center gap-1 rounded-full bg-violet-500/12 px-2.5 py-0.5 text-xs font-medium text-violet-600 dark:text-violet-300"><Target size={12} />{t("goal")} ✕</button>}
          <div className="flex-1" />
          <ModelPicker />
          <EffortMenu />
          <ThinkToggle />
          <ContextPanel />
          <button onClick={toggleVoice} title={t(voice === "on" ? "voice_mode_off" : "voice_mode_on")}
            className={`h-8 w-8 touch-lg shrink-0 place-items-center rounded-full hover:bg-hover ${voice === "on" ? "grid bg-accent-soft text-accent" : "hidden text-muted @min-[400px]:grid"}`}>
            <AudioLines size={17} className={voice === "on" ? "animate-pulse" : ""} /></button>
          <button onClick={toggleTalk} title={t(talk === "off" ? "talk_on" : "talk_off")}
            className={`h-8 w-8 touch-lg shrink-0 place-items-center rounded-full hover:bg-hover ${talk !== "off" ? "grid bg-emerald-500/15 text-emerald-600" : "hidden text-muted @min-[360px]:grid"}`}>
            <Headphones size={17} className={talk === "listening" ? "animate-pulse" : ""} /></button>
          <button onClick={mic} title={t("dictate")} className={`grid h-8 w-8 touch-lg shrink-0 place-items-center rounded-full hover:bg-hover ${listening ? "text-danger" : "text-muted"}`}><Mic size={17} /></button>
          {running ? (
            <>
              {text.trim() && <button onClick={() => submit()} title={t("steer_send")} className="grid h-8 w-8 touch-lg shrink-0 place-items-center rounded-full bg-accent text-accent-fg"><ArrowUp size={17} /></button>}
              <button onClick={st.cancelRun} title={t("stop")} className="grid h-8 w-8 touch-lg shrink-0 place-items-center rounded-full bg-fg text-bg"><Square size={11} fill="currentColor" /></button>
            </>
          ) : (
            <button onClick={() => submit()} disabled={!text.trim() && !(mode && (tpl || image))} title={t("send")} className="grid h-8 w-8 touch-lg shrink-0 place-items-center rounded-full bg-accent text-accent-fg transition disabled:opacity-35">{waits ? <Loader2 size={16} className="animate-spin" /> : <ArrowUp size={17} />}</button>
          )}
        </div>
      </div>
    </div>
  );
}

// LaTeX typed in the message box ($...$, $$...$$, \(...\), \[...\]): a small preview of the formulas under it, so the
// user sees they are recognised. Debounced; nothing is drawn for text without a math marker.
function MathPreview({ text }) {
  const [html, setHtml] = useState("");
  useEffect(() => {
    if (!/\$|\\\(|\\\[/.test(text || "")) { setHtml(""); return undefined; }
    const id = setTimeout(() => {
      import("katex").then(({ default: katex }) => {
        const found = [];
        const re = /\$\$([\s\S]+?)\$\$|\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|(?<![\\$\w])\$(?!\s)([^$\n]{1,200}?[^\s$\\])\$(?!\w)/g;
        let m;
        while ((m = re.exec(text)) && found.length < 6) {
          const f = m[1] || m[2] || m[3] || m[4];
          if (!f || /^\d[\d.,]*$/.test(f) || /^[\s.…]*$/.test(f)) continue;
          try { found.push(katex.renderToString(f.trim(), { throwOnError: false, strict: "ignore", displayMode: false })); } catch { /* skip */ }
        }
        setHtml(found.join('<span class="mx-2 text-subtle">·</span>'));
      }).catch(() => setHtml(""));
    }, 250);
    return () => clearTimeout(id);
  }, [text]);
  if (!html) return null;
  return (
    <div className="mx-3 mb-1 flex items-center gap-2 overflow-x-auto rounded-lg bg-hover/60 px-2 py-1 text-[13px] [scrollbar-width:thin]">
      <span className="shrink-0 font-mono text-[10.5px] uppercase tracking-wide text-subtle">LaTeX</span>
      <span className="whitespace-nowrap" dangerouslySetInnerHTML={{ __html: html }} />
    </div>
  );
}

// Multi-agent mode (+ menu): the members the lead hands parts to - the multi-model pool and the subscription agents
// (Codex CLI, Claude Code, Antigravity CLI). The chat's own main model is the lead, shown on top; its subscription program
// can be a member too, but only when the user ticks it (finding 1395: "all members Haiku" under a Haiku lead could not be chosen).
const ROLE_TAGS = ["planner", "coder", "debugger", "tester"];

// A factory asks first who builds: the chat's model alone, or a team led by it (2026-12-24).
function FactoryHow({ kind, team, onClose, onOne, onTeam }) {
  const t = useT();
  const lead = useStore((s) => s.prefs.model || s.settings?.active_model || "");
  const card = (Icon, tone, title, desc, onClick, off) => (
    <button type="button" onClick={onClick} disabled={off}
      className="flex w-full items-start gap-3.5 rounded-2xl border border-line p-4 text-start transition hover:border-accent hover:bg-accent-soft/40 focus-visible:border-accent disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:border-line disabled:hover:bg-transparent">
      <span className={`grid h-10 w-10 shrink-0 place-items-center rounded-xl ${tone}`}><Icon size={18} /></span>
      <span className="min-w-0 flex-1">
        <span className="block text-[14px] font-semibold">{title}</span>
        <span className="mt-1 block text-[12.5px] leading-relaxed text-muted">{desc}</span>
      </span>
      <ChevronRight size={16} className="mt-3 shrink-0 text-subtle rtl:rotate-180" />
    </button>
  );
  return (
    <Modal title={`${t(kind === "app" ? "app_factory" : "factory")} · ${t("factory_how_title")}`} onClose={onClose}>
      <div className="space-y-3">
        {card(Brain, "bg-accent-soft text-accent", <>{t("factory_how_single")} <span className="font-normal text-subtle">· {lead.split(":").slice(1).join(":") || lead}</span></>, t("factory_how_single_d"), onOne)}
        {card(Users, "bg-orange-500/12 text-orange-600 dark:text-orange-400", t("factory_how_team"), t(team ? "factory_how_team_d" : "factory_how_none"), onTeam, !team)}
      </div>
    </Modal>
  );
}

export function TeamPicker({ value, onClose, onPick }) {
  const t = useT();
  const office = useStore((s) => s.office.team), [own, setOwn] = useState(!!value?.people?.length), [able, setAble] = useState({});
  const [cast, setCast] = useState({ work: "", who: value?.people || [], as: value?.as || {} }), staff = cast.who.map((id) => office?.people.find((p) => p.id === id)).filter(Boolean);
  useEffect(() => { api.get("/api/office").then((r) => setAble(r.able || {})).catch(() => {}); }, []);
  const pickOwn = () => onPick({ members: [...new Set(staff.map((p) => p.agent).filter(Boolean))], people: staff.map((p) => p.id), as: cast.as, names: staff.map((p) => p.name) });
  const settings = useStore((s) => s.settings);
  const lead = useStore((s) => s.prefs.model || s.settings?.active_model || "");
  const mm = settings?.multi_model || {};
  const ext = settings?.external_agents || {};
  const cliAgents = useStore((x) => x.cliAgents);
  const leadCli = cliAgents.find((c) => c.pid && lead.startsWith(c.pid + ":"));
  const pool = (mm.pool || []).map((e) => (typeof e === "string" ? { model: e, tags: [] } : e))
    .filter((e) => e.model && e.model !== lead && settings?.providers?.[e.model.split(":")[0]]?.enabled !== false)
    .map((e) => ({ id: e.model, label: e.model.split(":").slice(1).join(":") || e.model, provider: e.model.split(":")[0], tags: e.tags || [] }));
  const agents = cliAgents.filter((c) => ext[c.id]?.enabled)
    .map(({ id, name }) => ({ id, label: name, provider: ext[id]?.model || t("ext_program_default"), tags: [] }));
  const usual = [...pool, ...agents].filter((o) => o.id !== leadCli?.id); // ticked unasked: never the lead's own program
  // Every other cloud model that is switched on can be a member too; a model of this computer leads and is never one
  const models = useStore((s) => s.models);
  const [q, setQ] = useState("");
  const others = useMemo(() => {
    const have = new Set(pool.map((o) => o.id));
    return Object.entries(models).filter(([, p]) => !p.local && !p.subscription)
      .flatMap(([pid, p]) => p.models.map((m) => ({ id: `${pid}:${m.id}`, label: m.id, provider: p.name || pid, tags: [] })))
      .filter((o) => o.id !== lead && !have.has(o.id));
  }, [models, lead, settings]); // eslint-disable-line react-hooks/exhaustive-deps
  const all = [...pool, ...agents, ...others];
  const [stats, setStats] = useState(null); // what the app has measured of each model (Settings > Models)
  const [cooling, setCooling] = useState({}); // closed for the account, out of quota...: said on the row, not chosen beforehand
  const waits = (id, all_ = cooling) => all_[id] || all_[`${id.split(":")[0]}:*`];
  useEffect(() => {
    api.get("/api/models/stats").then((r) => {
      setStats(r.models || {}); setCooling(r.cooling || {});
      if (!value?.members) setSel((x) => new Set([...x].filter((id) => !waits(id, r.cooling || {}))));
    }).catch(() => setStats({}));
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const record = (o) => {
    const cli = cliAgents.find((c) => c.id === o.id);
    return stats?.[cli ? `${cli.pid}:${ext[o.id]?.model || ""}` : o.id];
  };
  // The best member of each kind of work, four at most; one that nobody has measured yet fills a free place.
  const suggest = () => {
    const best = {};
    all.filter((o) => !waits(o.id)).forEach((o) => Object.entries(record(o)?.kinds || {}).forEach(([k, v]) => {
      if (["code", "tests", "review", "research", "analysis", "writing"].includes(k) && v.grade >= 60 && v.grade > (best[k]?.grade || 0)) best[k] = { id: o.id, grade: v.grade };
    }));
    const ids = [...new Set(Object.values(best).sort((a, b) => b.grade - a.grade).map((b) => b.id))];
    setSel(new Set([...ids, ...usual.filter((o) => !record(o)?.tasks && !waits(o.id)).map((o) => o.id)].slice(0, 4)));
  };
  const [sel, setSel] = useState(() => new Set((value?.members || usual.map((o) => o.id)).filter((id) => all.some((o) => o.id === id))));
  const toggle = (id) => setSel((x) => { const n = new Set(x); n.has(id) ? n.delete(id) : n.add(id); return n; });
  const setGroup = (rows, on) => setSel((x) => { const n = new Set(x); rows.forEach((o) => (on ? n.add(o.id) : n.delete(o.id))); return n; });
  const leadName = leadCli ? `${leadCli.name} · ${lead.split(":").slice(1).join(":") || t("ext_program_default")}` : (lead.split(":").slice(1).join(":") || lead);
  const group = (title, Icon, rows) => rows.length > 0 && (
    <section>
      <div className="mb-1.5 flex items-center gap-2 px-0.5">
        <Icon size={13} className="text-muted" />
        <h3 className="text-[12px] font-semibold text-muted">{title}</h3>
        <span className="rounded-full bg-hover px-1.5 text-[11px] text-subtle">{rows.filter((o) => sel.has(o.id)).length}/{rows.length}</span>
        <button type="button" onClick={() => setGroup(rows, !rows.every((o) => sel.has(o.id)))}
          className="ms-auto rounded-md px-1.5 py-0.5 text-[11px] font-medium text-accent hover:bg-accent-soft">
          {t(rows.every((o) => sel.has(o.id)) ? "team_mode_clear" : "team_mode_all")}</button>
      </div>
      <div className="space-y-1.5">
        {rows.map((o) => (
          <label key={o.id} className={`flex cursor-pointer items-start gap-3 rounded-xl border px-3 py-2.5 transition ${sel.has(o.id) ? "border-accent bg-accent-soft/40" : "border-line hover:bg-hover"}`}>
            <input type="checkbox" checked={sel.has(o.id)} onChange={() => toggle(o.id)} className="mt-0.5 accent-[var(--color-accent)]" />
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <span className="truncate text-[13px] font-medium">{o.label}</span>
                <span className="shrink-0 rounded-md bg-hover px-1.5 py-px text-[10px] text-subtle">{o.provider}</span>
                {stats && <span className="ms-auto shrink-0 text-[11px] text-subtle" title={t("ms_grade_hint")}>{record(o)?.tasks
                  ? <>{t("ms_grade")} <b className={`tabular-nums ${gradeCls(record(o).grade)}`}>{record(o).grade}</b></> : t("team_new_model")}</span>}
              </div>
              {waits(o.id) && <div className="mt-1 text-[11.5px] font-medium text-danger">{coolText(t, waits(o.id), Date.now() / 1000)}</div>}
              {o.tags.length > 0 && (
                <div className="mt-1.5 flex flex-wrap gap-1">
                  {o.tags.map((x) => (
                    <span key={x} className={`rounded-full px-1.5 py-px text-[10.5px] ${ROLE_TAGS.includes(x) ? "bg-violet-500/12 text-violet-700 dark:text-violet-300" : "bg-accent-soft text-accent"}`}>
                      {t(ROLE_TAGS.includes(x) ? `mm_role_${x}` : `mm_tag_${x}`)}</span>))}
                </div>)}
              <KindGrades kinds={record(o)?.kinds} />
            </div>
          </label>
        ))}
      </div>
    </section>
  );
  return (
    <Modal title={t("team_mode")} onClose={onClose}
      footer={own ? <>
        <span className="me-auto self-center text-[12px] text-muted">{t("team_mode_selected", { n: staff.length })}</span>
        <Button onClick={onClose}>{t("cancel")}</Button>
        <Button variant="primary" disabled={!staff.length} onClick={pickOwn}><Users size={14} /> {t("team_mode_use")}</Button>
      </> : <>
        <span className="me-auto self-center text-[12px] text-muted">{t("team_mode_selected", { n: sel.size })}</span>
        {all.length > 1 && <Button onClick={suggest} disabled={!stats} title={t("team_suggest_hint")}><Sparkles size={14} /> {t("team_suggest")}</Button>}
        <Button onClick={onClose}>{t("cancel")}</Button>
        <Button variant="primary" onClick={() => onPick({ members: all.filter((o) => sel.has(o.id)).map((o) => o.id) })}><Users size={14} /> {t("team_mode_use")}</Button>
      </>}>
      <div className="mb-3 flex rounded-xl bg-hover p-0.5" role="tablist">{[[false, "team_by_models"], [true, "team_by_people"]].map(([v, k]) => <button key={k} type="button" role="tab" aria-selected={own === v} onClick={() => setOwn(v)} className={`h-9 flex-1 rounded-[10px] px-3 text-[13px] ${own === v ? "bg-elev font-medium shadow-sm" : "text-muted hover:text-fg"}`}>{t(k)}</button>)}</div>
      {own ? (office?.people?.length ? <Suspense fallback={<div className="grid h-32 place-items-center text-subtle"><Loader2 size={18} className="animate-spin" /></div>}><OfficeCrew value={cast} onChange={setCast} able={able} auto="ofc_crew_pick" /></Suspense>
        : <p className="rounded-xl bg-hover px-3 py-3 text-[13px] text-muted">{t("team_no_people")}</p>) : <>
      <p className="mb-3 text-[13px] leading-snug text-muted">{t("team_mode_pick_desc")}</p>
      <div className="mb-3 flex items-center gap-3 rounded-xl border border-line bg-hover/60 px-3 py-2.5">
        <span className="grid h-8 w-8 touch-lg shrink-0 place-items-center rounded-lg bg-orange-500/15 text-orange-500">{leadCli ? <Terminal size={15} /> : <Brain size={15} />}</span>
        <div className="min-w-0 flex-1">
          <div className="text-[11px] font-semibold text-subtle">{t("team_mode_lead")}</div>
          <div className="truncate text-[13px] font-medium">{leadName}</div>
        </div>
        <span className="hidden max-w-[45%] text-end text-[11px] leading-snug text-muted sm:block">{t("team_mode_lead_desc")}</span>
      </div>
      <details className="group mb-3 rounded-xl border border-line px-3 py-2 text-[12px] text-muted">
        <summary className="cursor-pointer list-none font-medium text-fg">{t("team_mode_how_title")}<ChevronDown size={13} className="ms-1 inline transition group-open:rotate-180" /></summary>
        <ol className="mt-2 list-decimal space-y-1 ps-4 leading-snug">
          <li>{t("team_mode_how_1")}</li><li>{t("team_mode_how_2")}</li><li>{t("team_mode_how_3")}</li><li>{t("team_mode_how_4")}</li>
        </ol>
      </details>
      {all.length === 0 && <div className="rounded-xl bg-hover px-3 py-3 text-[13px] text-muted">{t("team_mode_none")}</div>}
      <div className="space-y-4">
        {group(t("team_mode_pool"), Cloud, pool)}
        {group(t("team_mode_cli"), Terminal, agents)}
        {others.length > 0 && (
          <section>
            <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("team_mode_search", { n: others.length })} className={`${inputCls} mb-2`} />
            {group(t("team_mode_others"), Cloud, others.filter((o) => sel.has(o.id) || (q.trim() ? q.toLowerCase().split(/\s+/).every((w) => `${o.provider} ${o.id}`.toLowerCase().includes(w)) : others.length <= 12)).slice(0, 40))}
          </section>
        )}
      </div>
      </>}
    </Modal>
  );
}
