import { ago } from "../lib/ago";
import { Paged } from "./Pager";
import { useCallback, useEffect, useRef, useState } from "react";
import { ModuleNotice } from "./ModulesPane";
import {
  Archive, ArrowLeft, Download, BellRing, Brain, ChevronRight, CircleCheck, Code2, Copy, Eye, EyeOff, Folder, FolderOpen, FolderPlus, Gauge,
  Globe, KeyRound, Laptop, Loader2, MonitorSmartphone, PanelLeft, PanelRight, Pencil, Play, Plus, RefreshCw, Server, Settings2, Sparkles,
  Square, SquareTerminal, StickyNote, Trash2, X,
} from "lucide-react";
import { useStore, useT, useListTick } from "../lib/store";
import { api } from "../lib/api";
import { copyText } from "../lib/clipboard";
import { formatPercent, formatTokens } from "../lib/fileTypes";
import { ContextMeter, elapsed } from "./ContextPanel";
import { FolderBrowser } from "./ProjectDialog";
import { pickFolder } from "../lib/folders";
import Markdown from "./Markdown";
import MemoryImport from "./MemoryImport";
import RevealButton from "./Reveal";
import { Button, Toggle, inputCls, useDialogFocus } from "./ui";
import { pendingBell } from "../lib/notify";

// The Environment panel, laid out like Claude's: a short list on top (the workspace, its folder with a menu,
// Instructions, Memory, Remote Control), then the context use and the files this chat made. Instructions, Memory and
// "Edit environment" open as dialogs; on phones every dialog is a full-height sheet and Memory goes list -> note.
// Wide screens: a side column (left or right); tablets: a drawer over the chat; phones: a bottom sheet.
const SEC_KEY = "aiiq_env_sections";
const loadSecs = () => { try { return JSON.parse(localStorage.getItem(SEC_KEY)) || {}; } catch { return {}; } };
const DEFAULT_OPEN = { context: true, outputs: false, servers: true, tasks: true };

const openPlace = (body) => api.post("/api/environment/open", body)
  .catch((e) => useStore.getState().notify(useStore.getState().t("env_open_failed"), "error", e.message));

const IconBtn = ({ icon: Icon, title, onClick, danger, disabled }) => (
  <button title={title} aria-label={title} onClick={onClick} disabled={disabled}
    className={`grid h-8 w-8 shrink-0 place-items-center rounded-lg hover:bg-hover disabled:opacity-40 ${danger ? "text-danger" : "text-muted hover:text-fg"}`}>
    <Icon size={15} />
  </button>
);

function Row({ icon: Icon, label, sub, right, onClick, active, title }) {
  return (
    <div className={`group flex min-h-[40px] items-center gap-2.5 rounded-xl px-2.5 text-[13.5px] ${active ? "bg-hover" : ""} ${onClick ? "cursor-pointer hover:bg-hover" : ""}`}
      onClick={onClick} role={onClick ? "button" : undefined} tabIndex={onClick ? 0 : undefined} title={title}
      onKeyDown={(e) => { if (onClick && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); onClick(e); } }}>
      <Icon size={17} className="shrink-0 text-muted" />
      <span className="min-w-0 flex-1 truncate">{label}{sub && <span className="text-muted"> · {sub}</span>}</span>
      {right}
    </div>
  );
}

function Section({ id, icon: Icon, title, count, open, onToggle, children }) {
  return (
    <section className="border-t border-line">
      <button onClick={() => onToggle(id)} aria-expanded={open}
        className="flex w-full items-center gap-2 px-4 py-2.5 text-[13px] font-medium hover:bg-hover/60">
        <Icon size={15} className="shrink-0 text-muted" />
        <span className="flex-1 truncate text-start">{title}</span>
        {count != null && <span className="text-xs font-normal text-subtle">{count}</span>}
        <ChevronRight size={14} className={`shrink-0 text-subtle transition ${open ? "rotate-90" : ""}`} />
      </button>
      {open && <div className="fade-in px-4 pb-3">{children}</div>}
    </section>
  );
}

// A dialog: centred card on wide screens, a full-height sheet on phones. `back` puts an arrow before the title.
function Dialog({ title, onClose, back, children, footer, wide }) {
  const t = useT();
  const box = useDialogFocus();
  const close = useRef(onClose);
  close.current = onClose;
  useEffect(() => {
    const k = (e) => { if (e.key === "Escape" && !e.defaultPrevented) close.current(); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, []);
  return (
    <div ref={box} tabIndex={-1} role="dialog" aria-modal="true" aria-label={typeof title === "string" ? title : undefined}
      className="fixed inset-0 z-50 flex outline-none items-end justify-center bg-black/40 backdrop-blur-[2px] sm:items-center sm:p-4"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className={`fade-in flex h-[100dvh] w-full flex-col overflow-hidden border-line bg-elev shadow-2xl sm:h-auto sm:max-h-[88vh] sm:rounded-3xl sm:border ${wide ? "sm:max-w-4xl" : "sm:max-w-2xl"}`}>
        <div className="flex items-center gap-1 px-4 pb-2 pt-[max(1rem,env(safe-area-inset-top))] sm:px-5 sm:pt-4">
          {back && <IconBtn icon={ArrowLeft} title={t("back")} onClick={back} />}
          <h2 className="min-w-0 flex-1 truncate text-[15.5px] font-semibold">{title}</h2>
          <IconBtn icon={X} title={t("close")} onClick={onClose} />
        </div>
        <div className="min-h-0 min-w-0 flex-1 overflow-y-auto overflow-x-hidden px-4 pb-4 sm:px-5">{children}</div>
        {footer && <div className="flex flex-wrap items-center gap-2 px-4 pb-[max(0.75rem,env(safe-area-inset-bottom))] pt-3 sm:px-5">{footer}</div>}
      </div>
    </div>
  );
}

// Folder row menu (Show in Explorer, Copy path, Open in terminal, Files)
function FolderMenu({ env, where, onClose, anchor }) {
  const t = useT();
  const notify = useStore((s) => s.notify);
  const ref = useRef(null);
  useEffect(() => {
    const h = (e) => { if (ref.current && !ref.current.contains(e.target) && !anchor.current?.contains(e.target)) onClose(); };
    document.addEventListener("pointerdown", h);
    return () => document.removeEventListener("pointerdown", h);
  }, []);
  const open = (what) => { onClose(); openPlace({ ...where, what }); };
  const copy = async () => {
    onClose();
    const ok = await copyText(env.folder);
    notify(t(ok ? "env_path_copied" : "copy_failed"), ok ? "ok" : "warn");
  };
  const Item = ({ icon: Icon, label, onClick }) => (
    <button onClick={onClick} className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-start text-[13px] hover:bg-hover">
      <Icon size={15} className="text-muted" /> {label}
    </button>
  );
  return (
    <div ref={ref} className="fade-in absolute start-2 end-2 top-full z-30 mt-1 rounded-2xl border border-line bg-elev p-1.5 shadow-xl shadow-black/15">
      <Item icon={FolderOpen} label={t("env_reveal")} onClick={() => open("folder")} />
      <div className="my-1 border-t border-line" />
      <Item icon={Copy} label={t("env_copy_path")} onClick={copy} />
      <Item icon={Code2} label={t("files")} onClick={() => { onClose(); useStore.getState().setView("files"); }} />
      <div className="my-1 border-t border-line" />
      <Item icon={SquareTerminal} label={t("env_open_terminal")} onClick={() => open("terminal")} />
    </div>
  );
}

// Instructions: the folder's AIIQ.md, or (personal) the rules for every chat.
function InstructionsDialog({ env, where, start = "folder", onClose, onSaved }) {
  const t = useT();
  const st = useStore.getState();
  const [mode, setMode] = useState(start);
  const initial = mode === "folder" ? env.rules?.text || "" : env.global_rules || "";
  const [text, setText] = useState(initial);
  const [busy, setBusy] = useState("");
  useEffect(() => { setText(mode === "folder" ? env.rules?.text || "" : env.global_rules || ""); }, [mode]);
  const dirty = text !== initial;
  const over = text.length > env.rules_max;
  const save = async () => {
    setBusy("save");
    try {
      if (mode === "folder") await api.put("/api/environment/folder_rules", { ...where, text });
      else await api.put("/api/environment/global_rules", { text });
      st.notify(t("rules_saved"), "ok");
      await onSaved();
      onClose();
    } catch (e) { st.notify(t("rules_save_failed"), "error", e.message); } finally { setBusy(""); }
  };
  const draft = async () => {
    const model = st.currentModel();
    if (!model) { st.notify(t("env_no_model"), "error"); return; }
    setBusy("draft");
    try {
      const r = await api.post("/api/environment/draft", { ...where, model, lang: st.prefs.lang });
      setText(r.text);
      st.notify(t("env_draft_ready"), "ok");
    } catch (e) { st.notify(t("env_draft_failed"), "error", e.message); } finally { setBusy(""); }
  };
  const name = env.project?.name || env.folder_name;
  return (
    <Dialog title={mode === "folder" ? t("env_instr_title", { name }) : t("env_personal_rules")} onClose={onClose}
      back={mode === "personal" && start === "folder" ? () => setMode("folder") : onClose}
      footer={<>
        {mode === "folder" ? (
          <div className="flex min-w-0 flex-1 items-center gap-2 text-[12px] text-muted">
            <code className="font-mono text-[11.5px] text-fg">AIIQ.md</code>
            <span className="truncate" title={env.rules?.path}>{env.rules?.exists ? env.rules.path : t("env_created_on_save")}</span>
          </div>
        ) : <div className="flex-1 text-[12px] text-muted">{t("env_personal_desc")}</div>}
        {mode === "folder" && (
          <button onClick={() => setMode("personal")} className="flex items-center gap-0.5 rounded-lg px-2 py-1 text-[12.5px] text-muted hover:bg-hover hover:text-fg">
            {t("env_personal_rules")} <ChevronRight size={14} />
          </button>
        )}
        <div className="flex w-full justify-end sm:w-auto">
          <Button variant="primary" disabled={!dirty || over || !!busy} onClick={save}>
            {busy === "save" ? <Loader2 size={14} className="animate-spin" /> : t("save")}
          </Button>
        </div>
      </>}>
      <p className="mb-3 text-[13px] text-muted">{t(mode === "folder" ? "env_instr_desc" : "env_personal_lead")}</p>
      <div className="relative">
        <textarea value={text} onChange={(e) => setText(e.target.value)} autoFocus spellCheck={false}
          placeholder={t(mode === "folder" ? "env_instr_placeholder" : "rules_placeholder")}
          className="h-[52vh] w-full resize-none rounded-2xl border border-transparent bg-hover/70 p-3.5 pb-14 font-mono text-[12.5px] leading-relaxed outline-none focus:border-accent sm:h-80" />
        {mode === "folder" && (
          <button onClick={draft} disabled={!!busy} title={t("env_draft_desc")}
            className="absolute bottom-3 end-3 flex items-center gap-1.5 rounded-xl border border-line bg-elev px-3 py-1.5 text-[12.5px] font-medium shadow-sm hover:bg-hover disabled:opacity-60">
            {busy === "draft" ? <Loader2 size={13} className="animate-spin" /> : <Sparkles size={13} className="text-accent" />}
            {t(busy === "draft" ? "env_drafting" : "env_draft")}
          </button>
        )}
      </div>
      <div className={`mt-1 text-end text-[10.5px] tabular-nums ${over ? "text-danger" : "text-subtle"}`}>{text.length} / {env.rules_max}</div>
    </Dialog>
  );
}



// A note is its title and its text. It stays in the memory it is in: every chat and every project has its own.
function NoteEditor({ note, scope, onCancel, onSaved }) {
  const t = useT();
  const st = useStore.getState();
  const [f, setF] = useState({ name: note?.name || "", body: note?.body || "" });
  const [busy, setBusy] = useState(false);
  const save = async () => {
    setBusy(true);
    try {
      const r = note ? await api.put(`/api/memory/${note.id}`, { ...f, type: note.type }) : await api.post("/api/memory", { ...f, scope });
      onSaved(r);
    } catch (e) { st.notify(t("env_note_failed"), "error", e.message); } finally { setBusy(false); }
  };
  return (
    <div className="space-y-2.5">
      <input value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} placeholder={t("env_note_name")} aria-label={t("env_note_name")} className={inputCls} autoFocus />
      {note && <div className="break-all px-1 font-mono text-[11px] text-subtle">{note.path}</div>}
      <textarea value={f.body} onChange={(e) => setF({ ...f, body: e.target.value })} placeholder={t("env_note_body")} aria-label={t("env_note_body")}
        className={`${inputCls} h-72 resize-y font-mono !text-[12.5px] leading-relaxed`} />
      <div className="flex justify-end gap-2">
        <Button variant="ghost" onClick={onCancel}>{t("cancel")}</Button>
        <Button variant="primary" disabled={busy || !f.name.trim() || !f.body.trim()} onClick={save}>
          {busy ? <Loader2 size={14} className="animate-spin" /> : t("save")}
        </Button>
      </div>
    </div>
  );
}

// Settings > MCP > MCP server: what the programs connected over MCP keep.
export function McpMemory() {
  const t = useT();
  const [env, setEnv] = useState(null);
  const fail = (e) => useStore.getState().notify(t("env_note_failed"), "error", e.message);
  const load = () => api.get("/api/environment?sid=mcp-server").then(setEnv).catch(fail);
  const auto = (on) => api.put("/api/environment/auto_memory", { on }).then(load).catch(fail);
  return (
    <>
      <Button onClick={load}><Brain size={14} /> {t("env_memory")}</Button>
      {env && <MemoryDialog env={env} sid={null} onClose={() => setEnv(null)} onChanged={load} onAuto={auto} />}
    </>
  );
}

const scopeKind = (n) => (n.scope === "mcp" ? "mcp" : n.scope.startsWith("chat:") ? "chat" : "project");

export function MemoryDialog({ env, sid, onClose, onChanged, onAuto }) {
  const t = useT();
  const st = useStore.getState();
  const lang = useStore((s) => s.prefs.lang);
  const notes = env.notes || [];
  const [sel, setSel] = useState(notes[0]?.id || null);
  const [mobileDetail, setMobileDetail] = useState(false);
  const [edit, setEdit] = useState(null); // null | "new" | "import" | note
  const [tab, setTab] = useState("notes"); // notes | ledger | workmem
  const lists = env.note_lists || []; // each space's MEMORY.md, the index the app keeps
  const note = notes.find((n) => n.id === sel);
  const index = lists.find((x) => `list:${x.scope}` === sel);
  const pick = (id) => { setSel(id); setEdit(null); setMobileDetail(true); };
  const del = async (n) => {
    if (!(await st.confirm({ title: t("env_delete_note_q"), message: n.name, danger: true, confirmLabel: t("delete") }))) return;
    try { await api.del(`/api/memory/${n.id}`); st.notify(t("env_rule_deleted"), "ok"); setSel(null); setMobileDetail(false); await onChanged(); }
    catch (e) { st.notify(t("env_note_failed"), "error", e.message); }
  };
  const groups = ["chat", "project", "mcp"].map((k) => [k, notes.filter((n) => scopeKind(n) === k)]).filter(([, l]) => l.length);
  const list = (
    <div className={`flex min-h-0 flex-col sm:w-72 sm:shrink-0 sm:border-e sm:border-line sm:pe-3 ${mobileDetail ? "hidden sm:flex" : "flex"}`}>
      <div className="mb-1 flex items-center justify-between px-1">
        <span className="flex-1 text-[12px] text-subtle">{t("env_saved_notes")}</span>
        {env.note_scope && <><button onClick={() => { setEdit("import"); setMobileDetail(true); }} title={t("mem_import_title")} className="flex items-center gap-1 rounded-lg px-2 py-1 text-[12px] text-muted hover:bg-hover hover:text-fg">
          <Download size={13} /> {t("mem_import")}
        </button>
        <button onClick={() => { setEdit("new"); setMobileDetail(true); }} className="flex items-center gap-1 rounded-lg px-2 py-1 text-[12px] text-muted hover:bg-hover hover:text-fg">
          <Plus size={13} /> {t("env_new_note")}
        </button></>}
      </div>
      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto pb-2">
        {notes.length ? groups.map(([k, list]) => (
          <div key={k} className="space-y-1.5">
            <div className="px-3 pb-0.5 pt-2 text-[11px] font-medium uppercase tracking-wide text-subtle">{t(`env_group_${k}`)}</div>
            <Paged items={list} size={10} sm>{(n) => (
              <button key={n.id} onClick={() => pick(n.id)}
                className={`w-full rounded-xl px-3 py-2.5 text-start text-[13px] ${n.id === sel && !edit ? "bg-accent-soft font-medium text-accent" : "hover:bg-hover"}`}>
                <div className="truncate">{n.name}</div>
                <div className="truncate text-[11px] text-subtle">{t(n.history ? "env_by_app" : `env_type_${n.type}`)} · {ago(n.updated, lang)}</div>
              </button>
            )}</Paged>
            {lists.filter((x) => scopeKind(x) === k).map((x) => (
              <button key={x.scope} onClick={() => pick(`list:${x.scope}`)}
                className={`w-full rounded-xl px-3 py-2.5 text-start text-[13px] ${sel === `list:${x.scope}` && !edit ? "bg-accent-soft font-medium text-accent" : "hover:bg-hover"}`}>
                <div className="truncate">{t("mem_list")}</div>
                <div className="truncate text-[11px] text-subtle">MEMORY.md</div>
              </button>
            ))}
          </div>
        )) : <p className="px-2 py-6 text-center text-[12.5px] text-subtle">{t("env_memory_empty")}</p>}
      </div>
    </div>
  );
  const detail = (
    <div className={`min-h-0 min-w-0 flex-1 overflow-y-auto sm:ps-1 ${mobileDetail ? "block" : "hidden sm:block"}`}>
      {edit === "import" ? (
        <MemoryImport project={env.project} sid={sid} scope={env.note_scope} onClose={() => { setEdit(null); setMobileDetail(false); }}
          onDone={async () => { setEdit(null); setMobileDetail(false); await onChanged(); }} />
      ) : edit ? (
        <NoteEditor note={edit === "new" ? null : edit} scope={env.note_scope}
          onCancel={() => { setEdit(null); if (edit === "new") setMobileDetail(false); }}
          onSaved={async (r) => { setEdit(null); await onChanged(); setSel(r.id); }} />
      ) : note ? (
        <div>
          <h3 className="text-[15px] font-semibold leading-snug">{note.name}</h3>
          {note.description && <p className="mt-0.5 text-[13px] text-muted">{note.description}</p>}
          <div className="mt-1 break-all font-mono text-[11px] text-subtle">{note.path}</div>
          <div className="mt-1 text-[12px] text-subtle">{t("env_saved_ago", { when: ago(note.updated, lang) })} · {t(`env_type_${note.type}`)}</div>
          {(note.source || note.by) && <div className="mt-0.5 break-words text-[12px] text-subtle">
            {note.source ? t("env_from_agent", { agent: note.source }) : t("env_by", { who: note.by === "user" ? t("env_by_user") : note.by === "app" ? t("env_by_app") : note.by })}
          </div>}
          <div className="mt-3 flex flex-wrap gap-2">
            {!note.history && <Button className="!py-1 !text-[12.5px]" onClick={() => setEdit(note)}><Pencil size={13} /> {t("edit")}</Button>}
            <Button variant="danger" className="!py-1 !text-[12.5px]" onClick={() => del(note)}><Trash2 size={13} /> {t("delete")}</Button>
          </div>
          <div className="mt-3 rounded-2xl border border-line p-3.5 text-[13.5px]"><Markdown text={note.body} /></div>
        </div>
      ) : index ? (
        <div>
          <h3 className="text-[15px] font-semibold leading-snug">{t("mem_list")}</h3>
          <div className="mt-1 break-all font-mono text-[11px] text-subtle">{index.path}</div>
          <div className="mt-1 text-[12px] text-subtle">{t("env_saved_ago", { when: ago(index.updated, lang) })} · {t("mem_list_hint")}</div>
          <ul className="mt-3 list-disc space-y-1.5 rounded-2xl border border-line p-3.5 ps-8 text-[13.5px]">
            {index.body.split("\n").filter(Boolean).map((ln, i) => {
              const m = /^- \[(.*)\]\(([\w-]+)\.md\) — (.*)$/.exec(ln);
              const n = m && notes.find((x) => x.scope === index.scope && x.file === m[2]);
              return <li key={i}>{n ? <button className="text-start font-medium hover:underline" onClick={() => pick(n.id)}>{m[1]}</button> : m?.[1] || ln}{m?.[3] ? ` — ${m[3]}` : ""}</li>;
            })}
          </ul>
        </div>
      ) : <p className="py-10 text-center text-[13px] text-subtle">{t("env_pick_note")}</p>}
    </div>
  );
  const tabs = sid === null && !env.project ? ["notes"] : sid ? ["notes", "lessons", "ledger", "workmem"] : ["notes", "lessons"];
  return (
    <Dialog wide title={t("env_memory")} onClose={onClose} back={tab === "notes" && mobileDetail ? () => { setMobileDetail(false); setEdit(null); } : undefined}
      footer={<div className="flex w-full items-center gap-2 text-[12.5px] text-muted">
        <Toggle checked={env.auto_memory} onChange={onAuto} />
        <span className="min-w-0 flex-1">{t(env.auto_memory ? "env_auto_on" : "env_auto_off")}</span>
      </div>}>
      {tabs.length > 1 && (
        <div role="tablist" className="mb-3 flex gap-1 border-b border-line">
          {tabs.map((k) => (
            <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}
              className={`-mb-px border-b-2 px-3 py-1.5 text-[13px] transition ${tab === k ? "border-accent font-medium text-fg" : "border-transparent text-muted hover:text-fg"}`}>
              {t(`env_tab_${k}`)}
            </button>
          ))}
        </div>
      )}
      {/* every tab, also while it loads, has the same height: the window got small and large again with each tab (user, 2026-12-26) */}
      <div className="h-[calc(100%-3.25rem)] sm:h-[60vh]">
        {tab === "notes" && <div className="flex h-full min-h-0 flex-col gap-3 sm:flex-row">{list}{detail}</div>}
        {tab === "lessons" && <LessonsTab key={sid} sid={sid} project={env.project} />}
        {tab === "ledger" && <LedgerTab key={sid} sid={sid} />}
        {tab === "workmem" && <WorkmemTab key={sid} sid={sid} />}
      </div>
    </Dialog>
  );
}

// What the agents of a team learned in this project (or chat): given to the next one that does such work, thrown away here.
function LessonsTab({ sid, project }) {
  const t = useT();
  const st = useStore.getState();
  const [rows, setRows] = useState(null);
  const q = sid ? `sid=${sid}` : `project_id=${project?.id || project || ""}`;
  const load = useCallback(() => api.get(`/api/memory?${q}`).then((r) => setRows(r.lessons || [])).catch(() => setRows([])), [q]);
  useEffect(() => { load(); }, [load]);
  const del = async (r) => {
    try { await api.del(`/api/memory/lessons/${encodeURIComponent(r.role)}/${r.id}?${q}`); await load(); }
    catch (e) { st.notify(t("env_note_failed"), "error", e.message); }
  };
  if (!rows) return <div className="grid h-full place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;
  return (
    <div className="h-full space-y-2 overflow-y-auto">
      <p className="text-[12.5px] text-muted">{t("lessons_desc")}</p>
      {rows.length === 0 && <p className="py-8 text-center text-[12.5px] text-subtle">{t("lessons_empty")}</p>}
      <ul className="space-y-1.5">
        <Paged items={rows} size={8} sm>{(r) => (
          <li key={r.role + r.id} className="flex items-start gap-2 rounded-xl border border-line px-3 py-2">
            <div className="min-w-0 flex-1">
              <div className="break-words text-[13px]">{r.text}</div>
              <div className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] text-subtle">
                <span className="rounded-md bg-accent-soft px-1.5 py-px font-medium text-accent">{t(`kind_${r.role}`) === `kind_${r.role}` ? r.role : t(`kind_${r.role}`)}</span>
                {r.good + r.bad > 0 && <span>{t("lessons_used", { good: r.good, bad: r.bad })}</span>}
                {r.by && <span className="truncate">{r.by === "app" ? t("env_by_app") : r.by}</span>}
              </div>
            </div>
            <IconBtn icon={Trash2} title={t("delete")} onClick={() => del(r)} />
          </li>
        )}</Paged>
      </ul>
    </div>
  );
}

// The chat's ledger as the agent carries it: the engine's evidence (read-only: files, commands, checks, failures,
// tasks) and the user's own notes for this chat (editable), which the next task's prompt includes.
function useSessionMemoryView(sid, view) {
  const [data, setData] = useState(null);
  const version = useRef(0);
  const ledgerTick = useStore((s) => s.ledgerTick);
  const fileTick = useStore((s) => view === "workmem" ? s.fsTick : 0);
  const workmemTick = useStore((s) => view === "workmem" ? s.workmemTick : 0);
  const load = useCallback(async () => {
    const id = ++version.current;
    try {
      const next = await api.get(`/api/sessions/${sid}/${view}`);
      if (version.current === id) setData(next);
    } catch {
      if (version.current === id) setData({ ledger: {}, text: "", error: true });
    }
  }, [sid, view]);
  useEffect(() => {
    const timer = setTimeout(load, 100);
    return () => { clearTimeout(timer); version.current++; };
  }, [load, ledgerTick, fileTick, workmemTick]);
  return [data, load];
}

function LedgerTab({ sid }) {
  const t = useT();
  const st = useStore.getState();
  const [d, load] = useSessionMemoryView(sid, "ledger");
  const [text, setText] = useState("");
  const [editing, setEditing] = useState(null); // { id, text }
  const run = async (fn) => { try { await fn(); await load(); } catch (e) { st.notify(t("env_note_failed"), "error", e.message); } };
  const add = () => text.trim() && run(async () => { await api.post(`/api/sessions/${sid}/ledger/notes`, { text }); setText(""); });
  const save = () => run(async () => { await api.put(`/api/sessions/${sid}/ledger/notes/${editing.id}`, { text: editing.text }); setEditing(null); });
  const del = (n) => run(() => api.del(`/api/sessions/${sid}/ledger/notes/${n.id}`));
  const clear = async () => {
    if (!(await st.confirm({ title: t("ledger_clear_q"), message: t("ledger_clear_desc"), danger: true, confirmLabel: t("delete") }))) return;
    run(() => api.del(`/api/sessions/${sid}/ledger`));
  };
  if (!d) return <div className="grid h-full place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;
  const led = d.ledger || {};
  const files = Object.entries(led.files || {}).reverse();
  const part = (title, rows) => rows.length > 0 && (
    <div>
      <div className="mb-1 text-[11px] font-medium uppercase tracking-wide text-subtle">{title} ({rows.length})</div>
      <ul className="space-y-0.5 text-[12.5px]"><Paged items={rows} size={10} sm>{(r) => r}</Paged></ul>
    </div>
  );
  const stateCls = (s) => (s === "PASSED" ? "text-emerald-500" : s === "FAILED" ? "text-red-500" : "text-amber-500");
  const cur = led.current;
  return (
    <div className="h-full space-y-4 overflow-y-auto">
      <div>
        <div className="mb-1 flex items-center justify-between">
          <span className="text-[11px] font-medium uppercase tracking-wide text-subtle">{t("ledger_notes")}</span>
          <span className="text-[11px] text-subtle">{t("ledger_notes_hint")}</span>
        </div>
        <ul className="space-y-1">
          <Paged items={(led.notes || [])} size={8} sm>{(n) => (
            <li key={n.id} className="flex items-start gap-2 rounded-xl border border-line px-2.5 py-1.5 text-[13px]">
              {editing?.id === n.id ? (
                <>
                  <input autoFocus value={editing.text} onChange={(e) => setEditing({ ...editing, text: e.target.value })}
                    onKeyDown={(e) => { if (e.key === "Enter") save(); if (e.key === "Escape") setEditing(null); }} className={`${inputCls} flex-1`} />
                  <Button className="!py-1 !text-[12px]" onClick={save}>{t("save")}</Button>
                </>
              ) : (
                <>
                  <span className="min-w-0 flex-1 whitespace-pre-wrap break-words">{n.text}</span>
                  <IconBtn icon={Pencil} title={t("edit")} onClick={() => setEditing({ id: n.id, text: n.text })} />
                  <IconBtn icon={Trash2} title={t("delete")} onClick={() => del(n)} />
                </>
              )}
            </li>
          )}</Paged>
        </ul>
        <div className="mt-1.5 flex gap-2">
          <input value={text} maxLength={1000} placeholder={t("ledger_note_ph")} onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && add()} className={`${inputCls} flex-1`} />
          <Button className="!py-1 !text-[12.5px]" disabled={!text.trim()} onClick={add}><Plus size={13} /> {t("add")}</Button>
        </div>
      </div>
      <div className="rounded-xl bg-hover/50 px-3 py-2 text-[12px] text-muted">{t("ledger_evidence_hint")}</div>
      {cur && (
        <div className={`rounded-xl border px-3 py-2 text-[12.5px] ${cur.running ? "border-accent/35 bg-accent-soft/40" : "border-amber-500/40"}`}>
          <div className="flex items-center gap-1.5 font-medium">{cur.running && <Loader2 size={13} className="animate-spin text-accent" />}{t(cur.running ? "ledger_running" : "ledger_interrupted", { at: cur.at })}</div>
          <div className="mt-0.5 text-muted">{cur.request}</div>
          {(cur.files || []).length > 0 && <div className="mt-0.5 break-all font-mono text-[11.5px] text-subtle">{cur.files.join(", ")}</div>}
        </div>
      )}
      {part(t("ledger_checks"), (led.checks || []).map((c, i) => (
        <li key={i} className="flex gap-2"><span className={`w-16 shrink-0 font-mono text-[11px] ${stateCls(c.state)}`}>{c.state}</span><span className="break-all font-mono text-[11.5px]">{c.command}</span></li>)))}
      {part(t("ledger_files"), files.map(([p, v]) => (
        <li key={p} className="flex gap-2"><span className="min-w-0 flex-1 break-all font-mono text-[11.5px]">{p}</span><span className="shrink-0 text-[11px] text-subtle">{t("ledger_task_n", { n: v.task })}</span></li>)))}
      {part(t("ledger_commands"), [...(led.commands || [])].reverse().map((c, i) => (
        <li key={i} className="break-all font-mono text-[11.5px]">{c.cmd}</li>)))}
      {part(t("ledger_failures"), [...(led.failures || [])].reverse().map((f, i) => (
        <li key={i} className="text-[12px]"><span className="font-mono text-red-500">{f.tool}</span> <span className="text-muted">{f.error}</span></li>)))}
      {part(t("ledger_tasks"), [...(led.task_log || [])].reverse().map((x) => (
        <li key={x.n} className="text-[12px]"><span className="text-subtle">{x.n}. {x.at} [{x.status}]</span> {x.request}</li>)))}
      {!led.tasks && !cur && <p className="py-6 text-center text-[12.5px] text-subtle">{t("ledger_empty")}</p>}
      {(led.tasks || cur || (led.notes || []).length > 0) && (
        <Button variant="danger" className="!py-1 !text-[12.5px]" onClick={clear}><Trash2 size={13} /> {t("ledger_clear")}</Button>
      )}
    </div>
  );
}

// The working-memory block exactly as the next turn sends it to the model (read-only, rebuilt from the disk).
function WorkmemTab({ sid }) {
  const t = useT();
  const [d, load] = useSessionMemoryView(sid, "workmem");
  if (!d) return <div className="grid h-full place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;
  return (
    <div className="h-full space-y-2 overflow-y-auto">
      <div className="flex items-center gap-2">
        <span className="min-w-0 flex-1 text-[12px] text-muted">{t("workmem_hint")}</span>
        <IconBtn icon={RefreshCw} title={t("refresh")} onClick={load} />
      </div>
      {d.text ? <pre className="whitespace-pre-wrap break-words rounded-xl border border-line p-3 font-mono text-[11.5px] leading-relaxed">{d.text}</pre>
        : <p className="py-6 text-center text-[12.5px] text-subtle">{t("workmem_empty")}</p>}
    </div>
  );
}

function VarsEditor({ env, where, onSaved }) {
  const t = useT();
  const notify = useStore((s) => s.notify);
  const fresh = () => env.env.map((v) => ({ key: v.key, value: v.secret ? null : v.value, secret: v.secret, set: v.set, show: false }));
  const [rows, setRows] = useState(fresh);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => { setRows(fresh()); setDirty(false); }, [env.env]);
  if (!env.env_scope) return <p className="text-[12.5px] text-subtle">{t("env_vars_none")}</p>;
  const upd = (i, patch) => { setRows((r) => r.map((x, k) => (k === i ? { ...x, ...patch } : x))); setDirty(true); };
  const save = async () => {
    setBusy(true);
    try {
      const r = await api.put("/api/environment/env", { ...where, items: rows.filter((x) => x.key.trim()).map((x) => ({ key: x.key.trim(), value: x.value })) });
      notify(t("env_vars_saved"), "ok");
      onSaved(r.env);
    } catch (e) { notify(t("env_vars_failed"), "error", e.message); } finally { setBusy(false); }
  };
  return (
    <div className="space-y-2">
      <p className="text-[12px] leading-snug text-subtle">{t("env_vars_desc")}</p>
      {env.env_scope === "chat" && <p className="text-[12px] text-warn">{t("env_vars_chat")}</p>}
      {rows.map((r, i) => (
        <div key={i} className="flex flex-wrap items-center gap-1 sm:flex-nowrap">
          <input value={r.key} title={r.key} placeholder={t("env_var_name")} spellCheck={false}
            onChange={(e) => upd(i, { key: e.target.value.toUpperCase().replace(/[^A-Z0-9_]/g, "_") })}
            className={`${inputCls} !w-full !px-2 !py-1.5 font-mono !text-[12px] sm:!w-[40%]`} />
          <input value={r.value ?? ""} spellCheck={false} type={r.secret && !r.show ? "password" : "text"} autoComplete="off"
            placeholder={r.value == null && r.set ? t("env_secret_set") : t("env_var_value")}
            onChange={(e) => upd(i, { value: e.target.value })}
            className={`${inputCls} min-w-0 flex-1 !px-2 !py-1.5 font-mono !text-[12px]`} />
          {r.secret && r.value != null && <IconBtn icon={r.show ? EyeOff : Eye} title={t("env_var_value")} onClick={() => upd(i, { show: !r.show })} />}
          <IconBtn icon={X} title={t("delete")} danger onClick={() => { setRows((x) => x.filter((_, k) => k !== i)); setDirty(true); }} />
        </div>
      ))}
      <div className="flex items-center gap-1.5">
        <Button variant="ghost" className="!px-2 !py-1 !text-[12.5px]" onClick={() => { setRows((r) => [...r, { key: "", value: "", secret: false, set: false }]); setDirty(true); }}>
          <Plus size={13} /> {t("env_add_var")}
        </Button>
        <div className="flex-1" />
        {dirty && <Button variant="primary" className="!px-3 !py-1 !text-[12.5px]" disabled={busy} onClick={save}>
          {busy ? <Loader2 size={13} className="animate-spin" /> : t("save")}</Button>}
      </div>
    </div>
  );
}

function EditEnvDialog({ env, where, onClose, onOpen, onSaved, setEnv }) {
  const t = useT();
  const st = useStore.getState();
  const [page, setPage] = useState("main");
  const [name, setName] = useState(env.project?.name || "");
  const [busy, setBusy] = useState("");
  const [browsing, setBrowsing] = useState(false);
  const extra = env.folders || [];
  const saveFolders = async (folders) => {
    setBusy("save");
    try {
      const r = await api.put("/api/environment/folders", { ...where, folders });
      setEnv((e) => ({ ...e, folders: r.folders }));
    } catch (e) { st.notify(t("env_folder_failed"), "error", e.message); } finally { setBusy(""); }
  };
  const addFolder = async () => {
    setBusy("add");
    const p = await pickFolder(t("env_pick_folder"), env.folder);
    setBusy("");
    if (p === "browse") setBrowsing(true);
    else if (p) saveFolders([...extra.map((f) => f.path), p]);
  };
  const save = async () => {
    if (env.project && name.trim() && name.trim() !== env.project.name) {
      try { await st.renameProject(env.project.id, name.trim()); await onSaved(); }
      catch (e) { st.notify(t("env_open_failed"), "error", e.message); return; }
    }
    onClose();
  };
  const Card = ({ children, onClick }) => (
    <button onClick={onClick} className="flex w-full items-center gap-3 rounded-2xl border border-line px-4 py-3 text-start hover:bg-hover/60">
      <div className="min-w-0 flex-1">{children}</div>
      <ChevronRight size={16} className="shrink-0 text-subtle" />
    </button>
  );
  if (page === "vars") {
    return (
      <Dialog title={t("env_vars")} onClose={onClose} back={() => setPage("main")}>
        <VarsEditor env={env} where={where} onSaved={(v) => setEnv((e) => ({ ...e, env: v }))} />
      </Dialog>
    );
  }
  return (
    <Dialog title={t("env_edit")} onClose={onClose}
      footer={<div className="flex w-full justify-end gap-2"><Button variant="ghost" onClick={onClose}>{t("cancel")}</Button><Button variant="primary" onClick={save}>{t("save")}</Button></div>}>
      <div className="space-y-4">
        <div>
          <div className="mb-1.5 text-[13px] font-medium">{t("env_name")}</div>
          <div className="flex items-center gap-2 rounded-xl bg-hover/70 px-3">
            <Laptop size={16} className="text-muted" />
            <input value={env.project ? name : t("env_chat_folder")} disabled={!env.project} onChange={(e) => setName(e.target.value)}
              className="min-w-0 flex-1 bg-transparent py-2.5 text-[13.5px] outline-none disabled:text-muted" />
          </div>
        </div>
        <div>
          <div className="mb-1.5 flex items-center justify-between">
            <span className="text-[13px] font-medium">{t("env_folders")}</span>
            <Button className="!px-2.5 !py-1 !text-[12.5px]" disabled={!!busy} onClick={addFolder}>
              {busy === "add" ? <Loader2 size={14} className="animate-spin" /> : <Plus size={14} />} {t("add")}
            </Button>
          </div>
          {browsing && (
            <div className="mb-2">
              <FolderBrowser onPick={(p) => { setBrowsing(false); saveFolders([...extra.map((f) => f.path), p]); }} onCancel={() => setBrowsing(false)} />
            </div>
          )}
          <div className="divide-y divide-line overflow-hidden rounded-2xl border border-line">
            <div className="flex items-center gap-3 px-4 py-3">
              <Folder size={17} className="shrink-0 text-muted" />
              <div className="min-w-0 flex-1">
                <div className="truncate text-[13.5px]" title={env.folder}>{env.folder_name}</div>
                <button onClick={() => onOpen("instructions")} className="flex items-center gap-0.5 text-[12px] text-muted hover:text-fg">
                  {env.rules?.exists ? "AIIQ.md" : t("env_add_rules_file")} <ChevronRight size={12} />
                </button>
              </div>
              <span className="hidden text-[12px] text-subtle sm:inline">{t(env.git ? "env_git_repo" : "env_not_git")}</span>
              <IconBtn icon={FolderOpen} title={t("env_reveal")} onClick={() => openPlace({ ...where, what: "folder" })} />
            </div>
            {extra.map((f) => (
              <div key={f.path} className="flex items-center gap-3 px-4 py-3">
                <Folder size={17} className="shrink-0 text-muted" />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-[13.5px]" title={f.path}>{f.name}</div>
                  <div className="truncate text-[12px] text-subtle">{f.path}</div>
                </div>
                <span className="hidden text-[12px] text-subtle sm:inline">{t(f.git ? "env_git_repo" : "env_not_git")}</span>
                <IconBtn icon={FolderOpen} title={t("env_reveal")} onClick={() => openPlace({ ...where, what: "folder", path: f.path })} />
                <IconBtn icon={X} title={t("env_remove_folder")} onClick={() => saveFolders(extra.map((x) => x.path).filter((p) => p !== f.path))} />
              </div>
            ))}
          </div>
          {!where.sid && !env.project && <p className="mt-1.5 text-[11.5px] text-subtle">{t("env_folders_after_start")}</p>}
        </div>
        <Card onClick={() => onOpen("memory")}>
          <div className="text-[13.5px] font-medium">{t("env_memory")}</div>
          <div className="text-[12px] text-muted">{t("env_n_notes", { n: (env.notes || []).length })}</div>
        </Card>
        <Card onClick={() => setPage("vars")}>
          <div className="text-[13.5px] font-medium">{t("env_vars")}</div>
          <div className="text-[12px] text-muted">{env.env.length ? t("env_n_vars", { n: env.env.length }) : t("env_vars_empty_short")}</div>
        </Card>
      </div>
    </Dialog>
  );
}

function ContextSection() {
  const t = useT();
  const ctx = useStore((s) => s.context);
  const compressing = useStore((s) => s.compressing || (!!s.bgCompress && s.bgCompress === s.sessionId));
  const live = useStore((s) => !!(s.sessionId && s.runs[s.sessionId]));
  const threshold = useStore((s) => s.settings?.context?.compress_threshold ?? 80);
  const [val, setVal] = useState(null);
  if (!ctx) return <p className="text-[12px] text-subtle">{t("ctx_no_stats")}</p>;
  const st = useStore.getState();
  const commit = async () => {
    if (val == null) return;
    await st.updateSettings({ context: { compress_threshold: val } }).catch(() => {}); // it said why; the slider goes back
    setVal(null);
    st.loadContext();
  };
  return (
    <div>
      <ContextMeter ctx={ctx} live={live} />
      <div className="mt-3">
        <div className="flex justify-between text-[12px]"><span className="text-muted">{t("compress_threshold")}</span><span className="font-mono">{formatPercent(val ?? threshold)}</span></div>
        <p className="text-[11px] leading-snug text-subtle">{t("env_threshold_desc")}</p>
        <input type="range" className="slider mt-1 w-full" min={40} max={95} step={1} value={val ?? threshold} aria-label={t("compress_threshold")}
          onChange={(e) => setVal(+e.target.value)} onMouseUp={commit} onTouchEnd={commit} onKeyUp={commit} />
      </div>
      <button disabled={compressing} onClick={() => st.compressNow()}
        className="mt-2 flex w-full items-center justify-center gap-1.5 rounded-xl border border-line py-2 text-[12.5px] font-medium hover:bg-hover disabled:opacity-50">
        {compressing ? <Loader2 size={13} className="animate-spin" /> : <Archive size={13} />} {t(compressing ? "compressing" : "compress_now")}
      </button>
    </div>
  );
}

function OutputsSection() {
  const t = useT();
  const outputs = useStore((s) => s.context?.outputs) || [];
  if (!outputs.length) return <p className="text-[12px] text-subtle">{t("no_outputs")}</p>;
  return (
    <div>
      <Paged items={outputs} size={8} sm>{(o) => (
        <div key={o.path} className="group flex items-center rounded-lg hover:bg-hover">
          <button onClick={() => useStore.getState().openFile(o.path)} title={o.path}
            className="flex min-w-0 flex-1 items-center gap-2 px-1.5 py-1.5 text-start text-[12.5px]">
            <Code2 size={13} className="shrink-0 text-subtle" /><span className="truncate">{o.path.split(/[\\/]/).pop()}</span>
          </button>
          <RevealButton path={o.path} size={13} className="shrink-0 rounded-md p-1.5 text-subtle opacity-0 hover:text-fg focus-visible:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100" />
        </div>
      )}</Paged>
    </div>
  );
}

// Servers: dev servers tasks started (they keep running until stopped here) and the WSL PHP sites. A site whose
// port does not answer is shown as down; opening it starts WSL again (the in-app browser wakes it first).
function useServers() {
  const procs = useStore((s) => s.processes);
  const [data, setData] = useState(null);
  const sid = useStore((s) => s.sessionId);
  const load = useCallback(() => api.get(`/api/servers${sid ? `?sid=${sid}` : ""}`)
    .then((r) => useStore.getState().sessionId === sid && setData(r)).catch(() => {}), [sid]);
  const tick = useStore((s) => s.serversTick); // a server / site started, stopped or served: reload at once
  const sig = Object.values(procs).filter((p) => p.background).map((p) => p.id + p.state).join();
  useEffect(() => { load(); const i = setInterval(load, 15000); return () => clearInterval(i); }, [load, sig, tick]);
  const list = data ? [...data.processes.map((p) => ({ ...p, kind: "proc" })), ...data.sites.map((x) => ({ ...x, kind: "site", id: `site:${x.name}` }))] : null;
  return [list, load, data?.again || null];
}

// This chat's servers first; those of other chats stand folded below them. A finished project whose server is closed can be
// started again from here (the same way as the factory board's Live preview).
function ServersSection({ list, reload, again }) {
  const t = useT();
  const [busy, setBusy] = useState("");
  const sid = useStore((s) => s.sessionId);
  const [others, setOthers] = useState(false);
  const restart = async () => {
    setBusy("again");
    try { const r = await api.post(`/api/sessions/${sid}/factory/start`); useStore.getState().browse({ url: r.url }); }
    catch (e) { useStore.getState().notify(t("env_server_start_failed"), "error", e.message); }
    setBusy(""); reload();
  };
  const open = (url) => url && useStore.getState().browse({ url });
  const stop = async (s, start = false) => {
    setBusy(s.id);
    try {
      await (s.kind === "site" ? api.post(`/api/servers/sites/${encodeURIComponent(s.name)}/${start ? "start" : "stop"}`)
        : api.post(`/api/processes/${s.id}/stop`));
    } catch (e) { useStore.getState().notify(t(start ? "env_server_start_failed" : "env_server_stop_failed"), "error", e.message); }
    setBusy(""); reload();
  };
  if (!list) return <div className="py-1"><Loader2 size={14} className="animate-spin text-subtle" /></div>;
  const mine = (s) => (s.kind === "site" ? !!sid && s.here : !!sid && String(s.owner || "").startsWith(`${sid}:`));
  const here = list.filter(mine), rest = list.filter((s) => !mine(s));
  const start = again && (
    <button onClick={restart} disabled={!!busy} title={again.command}
      className="flex w-full items-center gap-2 rounded-lg px-1.5 py-1.5 text-start text-[12.5px] hover:bg-hover disabled:opacity-60">
      {busy === "again" ? <Loader2 size={13} className="shrink-0 animate-spin text-accent" /> : <Play size={13} fill="currentColor" className="shrink-0 text-ok" />}
      <span className="shrink-0 font-medium">{t("env_start_again")}</span>
      <span className="min-w-0 flex-1 truncate text-end font-mono text-[11px] text-subtle">{again.command}</span>
    </button>
  );
  if (!list.length) return <><p className="text-[12px] text-subtle">{t("env_no_servers")}</p>{start && <div className="mt-1">{start}</div>}<ModuleNotice need="wsl" className="mt-2" /></>;
  const rows = (items) => items.map((s) => (
        <div key={s.id} className="flex items-center gap-2 rounded-lg px-1.5 py-1.5 text-[12.5px] hover:bg-hover/60" title={s.path || s.label}>
          {s.kind === "site" ? <Globe size={14} className="shrink-0 text-subtle" /> : <Server size={14} className="shrink-0 text-subtle" />}
          <span className="min-w-0 flex-1 truncate">
            {s.kind === "site" ? s.name : <span className="font-mono text-[12px]">{s.label}</span>}
            {s.kind === "site" && <span className="text-subtle"> · {t("env_wsl_site")}</span>}
          </span>
          {s.kind === "site" && (s.stopped ? <span className="text-[11px] text-subtle">{t("env_site_paused")}</span>
            : !s.up && <span className="text-[11px] text-warn">{t("env_site_down")}</span>)}
          {/* a background job's 6-hour cap is no warning; its own short limit (and a server's) is */}
          {s.expires_at && !(s.job && s.expires_at - Date.now() / 1000 > 3600) && <span className="text-[11px] text-warn">{t("stops_in", { m: Math.max(1, Math.ceil((s.expires_at - Date.now() / 1000) / 60)) })}</span>}
          {s.url && !s.stopped && <button onClick={() => open(s.url)} title={t("env_open_page")}
            className="shrink-0 rounded px-1 font-mono text-[11.5px] text-muted hover:bg-hover hover:text-fg">localhost:{s.port}</button>}
          {s.stopped ? (
            <button onClick={() => stop(s, true)} disabled={busy === s.id} title={t("env_start_site")} aria-label={t("env_start_site")}
              className="grid h-6 w-6 shrink-0 place-items-center rounded text-ok hover:bg-hover disabled:opacity-40">
              {busy === s.id ? <Loader2 size={11} className="animate-spin" /> : <Play size={11} fill="currentColor" />}
            </button>
          ) : (
            <button onClick={() => stop(s)} disabled={busy === s.id} title={t(s.kind === "site" ? "env_stop_site" : "env_stop_server")}
              aria-label={t("stop")} className="grid h-6 w-6 shrink-0 place-items-center rounded text-danger hover:bg-hover disabled:opacity-40">
              {busy === s.id ? <Loader2 size={11} className="animate-spin" /> : <Square size={10} fill="currentColor" />}
            </button>
          )}
        </div>
  ));
  return (
    <div>
      {here.length ? rows(here) : <p className="px-1.5 py-1 text-[12px] text-subtle">{t("env_no_servers")}</p>}
      {start}
      {rest.length > 0 && (
        <>
          <button onClick={() => setOthers(!others)} aria-expanded={others} className="flex w-full items-center gap-1.5 rounded-lg px-1.5 py-1.5 text-start text-[12px] text-muted hover:bg-hover">
            <ChevronRight size={13} className={`shrink-0 transition ${others ? "rotate-90" : "rtl:rotate-180"}`} /> {t("env_other_servers", { n: rest.length })}
          </button>
          {others && rows(rest)}
        </>
      )}
    </div>
  );
}

// Background tasks of this chat: commands still running (with their time) and how many finished / failed; a row
// opens the process panel with its output.
const isLive = (p) => p.state === "running" || p.state === "cancelling" || p.state === "queued";
// this chat's commands; servers (listed under Servers) are left out
const chatTasks = (procs, sid, servers) => Object.values(procs).filter((p) => sid && String(p.owner || "").startsWith(`${sid}:`)
  && !(servers || []).some((x) => x.id === p.id));

function TasksSection({ tasks }) {
  const t = useT();
  const [, tick] = useState(0);
  const running = tasks.filter(isLive);
  const finished = tasks.filter((p) => !isLive(p));
  const failed = finished.filter((p) => p.state === "failed" || p.state === "timed_out" || (p.exit_code != null && p.exit_code !== 0)).length;
  useEffect(() => {
    if (!running.length) return;
    const i = setInterval(() => tick((n) => n + 1), 1000);
    return () => clearInterval(i);
  }, [running.length]);
  const show = () => useStore.setState({ panel: true });
  const name = (p) => p.label || (p.argv || []).slice(-1)[0]?.split(/[\\/]/).pop() || p.id;
  if (!tasks.length) return <p className="text-[12px] text-subtle">{t("no_running_tasks")}</p>;
  return (
    <div>
      {running.map((p) => (
        <div key={p.id} onClick={show} role="button" className="flex cursor-pointer items-center gap-2 rounded-lg px-1.5 py-1.5 text-[12.5px] hover:bg-hover" title={name(p)}>
          <SquareTerminal size={14} className="shrink-0 text-subtle" />
          <span className="min-w-0 flex-1 truncate font-mono text-[12px]">{name(p)}</span>
          {p.started && <span className="text-[11px] text-subtle">{elapsed(t, p.started)}</span>}
          <button onClick={(e) => { e.stopPropagation(); api.post(`/api/processes/${p.id}/stop`); }} title={t("stop")} aria-label={t("stop")}
            className="grid h-6 w-6 shrink-0 place-items-center rounded text-danger hover:bg-hover"><Square size={10} fill="currentColor" /></button>
        </div>
      ))}
      {finished.length > 0 && (
        <button onClick={show} className="flex w-full items-center gap-2 rounded-lg px-1.5 py-1.5 text-start text-[12.5px] text-muted hover:bg-hover">
          <CircleCheck size={14} className="shrink-0 text-subtle" />
          <span className="flex-1">{t("finished_n", { n: finished.length })}</span>
          {failed > 0 && <span className="text-[11.5px] text-danger">{t("failed_n", { n: failed })}</span>}
        </button>
      )}
    </div>
  );
}

function RemoteToggle() {
  const [on, setOn] = useState(null);
  const saved = useStore((s) => JSON.stringify(s.settings?.remote || 0)); // changed in Settings or another window
  useEffect(() => { api.get("/api/remote").then((r) => setOn(!!r.enabled)).catch(() => setOn(undefined)); }, [saved]);
  if (on === undefined) return null; // the phone itself (remote endpoints are local only)
  const flip = async (v) => {
    setOn(v);
    try { const r = await api.put("/api/remote", { enabled: v }); setOn(!!r.enabled); } catch (e) { setOn(!v); useStore.getState().notify(e.message, "error"); }
  };
  return <span onClick={(e) => e.stopPropagation()}><Toggle checked={!!on} onChange={flip} disabled={on === null} /></span>;
}

// This chat's bell: when a turn ends the app's server tells the channels that are switched on in Settings >
// Notifications. The row names them; with none on it leads there.
function BellRow({ sid }) {
  const t = useT();
  const settings = useStore((s) => s.settings); // a new object whenever anything was saved, in any window
  const [on, setOn] = useState(sid ? null : pendingBell.on);
  const [chans, setChans] = useState(null);
  const show = (r) => { setChans(r.channels || []); setOn(sid ? !!r.chats?.[sid] : pendingBell.on); };
  useEffect(() => {
    if (sid) pendingBell.on = false; // a new chat has no id yet: its bell is applied when the chat is created
    let live = true;
    api.get("/api/notify/chats").then((r) => live && show(r)).catch(() => {});
    return () => { live = false; };
  }, [sid, settings]);
  const flip = async (v) => {
    setOn(v);
    if (!sid) { pendingBell.on = v; return; }
    try { show(await api.put(`/api/notify/chats/${sid}`, { on: v })); } catch (e) { setOn(!v); useStore.getState().notify(t("save_failed"), "error", e.message); }
  };
  const name = (c) => (c === "desktop" ? t("nt_desktop") : c === "push" ? t("nt_push") : c === "sms" ? "SMS" : c[0].toUpperCase() + c.slice(1));
  return <Row icon={BellRing} label={t("env_notify")} title={t("env_notify_hint")}
    sub={!chans ? "" : chans.length ? chans.map(name).join(" · ") : t("env_notify_none")}
    onClick={chans && !chans.length ? () => { useStore.getState().setView("settings"); useStore.setState({ settingsTab: "notify" }); } : undefined}
    right={<span onClick={(e) => e.stopPropagation()}><Toggle checked={!!on} onChange={flip} disabled={on === null} label={t("env_notify")} /></span>} />;
}

export default function EnvironmentPanel({ mode = "dock" }) {
  const t = useT();
  const sid = useStore((s) => s.sessionId);
  const dict = useStore((s) => s.dict);
  const projectId = useStore((s) => (s.scope === "project" ? s.projectId : null));
  const running = useStore((s) => !!(s.sessionId && s.runs[s.sessionId]?.status === "running"));
  const side = useStore((s) => s.prefs.envSide || "right");
  const nOut = useStore((s) => s.context?.outputs?.length || 0);
  const procs = useStore((s) => s.processes);
  const [servers, reloadServers, again] = useServers();
  const tasks = chatTasks(procs, sid, servers);
  const [env, setEnv] = useState(null);
  const [dialog, setDialog] = useState(null); // instructions | personal | memory | edit
  const [menu, setMenu] = useState(false);
  const folderRef = useRef(null);
  const [secs, setSecs] = useState(() => ({ ...DEFAULT_OPEN, ...loadSecs() }));
  const where = { sid: sid || null, project_id: projectId };
  const st = useStore.getState();
  const load = useCallback(() => {
    const q = new URLSearchParams();
    if (sid) q.set("sid", sid);
    if (projectId) q.set("project_id", projectId);
    // before the chat exists its folder is the placeholder "_new": show "New chat" instead of the internal name
    return api.get(`/api/environment?${q}`).then((e) => setEnv(e.folder_name === "_new" ? { ...e, folder_name: t("new_chat") } : e)).catch((e) => st.notify(t("env_open_failed"), "error", e.message));
  }, [sid, projectId, dict]); // dict: the "New chat" label follows the language once it has loaded
  const memoryTick = useStore((s) => s.memoryTick);
  const autoMem = useStore((s) => s.settings?.agent?.auto_memory); // the same switch is in Settings > General
  const envTick = useListTick("environment");
  useEffect(() => { load(); }, [load, running, memoryTick, autoMem, envTick]); // notes saved while a task runs show at once
  const toggle = (id) => setSecs((x) => { const n = { ...x, [id]: !x[id] }; try { localStorage.setItem(SEC_KEY, JSON.stringify(n)); } catch {} return n; });
  const close = () => st.setPref("envOpen", false);
  const setAuto = async (on) => {
    setEnv((e) => ({ ...e, auto_memory: on }));
    await api.put("/api/environment/auto_memory", { on }).catch((e) => { st.notify(t("save_failed"), "error", e.message); load(); });
  };

  const parent = env ? env.folder.replace(/[\\/][^\\/]*$/, "") : "";
  const body = !env ? (
    <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>
  ) : (
    <>
      <div className="space-y-1 px-2 py-2">
        <Row icon={Laptop} label={env.project?.name || t("env_chat_folder")}
          right={<IconBtn icon={Settings2} title={t("env_edit")} onClick={(e) => { e.stopPropagation(); setDialog("edit"); }} />} />
        <div className="relative" ref={folderRef}>
          <Row icon={Folder} label={env.folder_name} sub={parent.split(/[\\/]/).slice(-2).join("\\")} title={env.folder}
            active={menu} onClick={() => setMenu(!menu)} />
          {menu && <FolderMenu env={env} where={where} anchor={folderRef} onClose={() => setMenu(false)} />}
        </div>
        {(env.folders || []).map((f) => (
          <Row key={f.path} icon={FolderOpen} label={f.name} sub={f.path.split(/[\\/]/).slice(-3, -1).join("\\")} title={f.path}
            onClick={() => openPlace({ ...where, what: "folder", path: f.path })} />
        ))}
        <Row icon={StickyNote} label={t("env_instructions")} onClick={() => setDialog("instructions")}
          right={<span className="text-[12.5px] text-muted">{env.rules?.text?.trim() ? t("edit") : t("add")}</span>} />
        <Row icon={Brain} label={t("env_memory")} onClick={() => setDialog("memory")}
          right={<span className="text-[12px] text-subtle">{(env.notes || []).length || ""}</span>} />
        <Row icon={MonitorSmartphone} label={t("env_remote")} right={<RemoteToggle />} />
        <BellRow sid={sid} />
      </div>
      <Section id="context" icon={Gauge} title={t("env_context")} open={secs.context} onToggle={toggle}>
        <ContextSection />
      </Section>
      <Section id="outputs" icon={Code2} title={t("outputs")} count={nOut || null} open={secs.outputs} onToggle={toggle}>
        <OutputsSection />
      </Section>
      <Section id="servers" icon={Server} title={t("env_servers")} count={servers?.filter((s) => s.here || (sid && String(s.owner || "").startsWith(`${sid}:`))).length || null} open={secs.servers} onToggle={toggle}>
        <ServersSection list={servers} reload={reloadServers} again={again} />
      </Section>
      <Section id="tasks" icon={SquareTerminal} title={t("bg_tasks")} count={tasks.filter(isLive).length || null} open={secs.tasks} onToggle={toggle}>
        <TasksSection tasks={tasks} />
      </Section>
      {(dialog === "instructions" || dialog === "personal") && (
        <InstructionsDialog env={env} where={where} start={dialog === "personal" ? "personal" : "folder"} onClose={() => setDialog(null)} onSaved={load} />
      )}
      {dialog === "memory" && <MemoryDialog env={env} sid={sid} onClose={() => setDialog(null)} onChanged={load} onAuto={setAuto} />}
      {dialog === "edit" && (
        <EditEnvDialog env={env} where={where} setEnv={setEnv} onClose={() => setDialog(null)} onSaved={load}
          onOpen={(d) => setDialog(d)} />
      )}
    </>
  );

  const head = (
    <div className="flex h-12 shrink-0 items-center gap-1 px-4">
      <span className="flex-1 text-[13px] font-medium text-muted">{t("env_panel")}</span>
      {mode === "dock" && <IconBtn icon={side === "right" ? PanelLeft : PanelRight} title={t(side === "right" ? "env_dock_left" : "env_dock_right")}
        onClick={() => st.setPref("envSide", side === "right" ? "left" : "right")} />}
      <IconBtn icon={X} title={t("close")} onClick={close} />
    </div>
  );

  if (mode === "sheet") {
    return (
      <div className="fixed inset-0 z-40 flex flex-col justify-end">
        <button className="min-h-[10vh] flex-1 bg-black/40" aria-label={t("close")} onClick={close} />
        <div className="fade-in flex max-h-[90dvh] flex-col rounded-t-3xl border-t border-line bg-bg shadow-2xl">
          <div className="mx-auto mt-2 h-1 w-10 rounded-full bg-active" />
          {head}
          <div className="min-h-0 flex-1 overflow-y-auto pb-[env(safe-area-inset-bottom)]">{body}</div>
        </div>
      </div>
    );
  }
  if (mode === "drawer") {
    return (
      <div className="fixed inset-0 z-40 flex justify-end">
        <button className="flex-1 bg-black/25" aria-label={t("close")} onClick={close} />
        <aside className="fade-in flex h-full w-[340px] max-w-[90vw] flex-col border-s border-line bg-bg shadow-2xl">
          {head}
          <div className="min-h-0 flex-1 overflow-y-auto">{body}</div>
        </aside>
      </div>
    );
  }
  return (
    <aside className={`flex w-[320px] shrink-0 flex-col bg-bg ${side === "right" ? "border-s" : "border-e"} border-line`}>
      {head}
      <div className="min-h-0 flex-1 overflow-y-auto">{body}</div>
    </aside>
  );
}
