import { useCallback, useEffect, useState } from "react";
import {
  Archive, BookMarked, Bot, Brain, ChevronRight, Code2, Copy, Eye, EyeOff, FolderOpen, Gauge, KeyRound, Loader2,
  PanelLeft, PanelRight, Pencil, Plus, Sparkles, SquareTerminal, Trash2, X,
} from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { formatTokens } from "../lib/fileTypes";
import { CATS } from "./ContextPanel";
import { Button, Toggle, inputCls } from "./ui";

// The Environment panel: everything that shapes how the model works in this chat, in one place -
// the folder, the instructions it reads (project AIIQ.md + global rules), what it remembered, the project's
// environment variables, the context use and the files this chat made. Wide screens: a side column (left or right);
// tablets: a drawer over the chat; phones: a bottom sheet.
const SEC_KEY = "aiiq_env_sections";
const loadSecs = () => { try { return JSON.parse(localStorage.getItem(SEC_KEY)) || {}; } catch { return {}; } };
const DEFAULT_OPEN = { folder: true, instructions: true, memory: true, vars: false, context: true, outputs: true };

function Section({ id, icon: Icon, title, count, open, onToggle, children, right }) {
  return (
    <section className="border-b border-line last:border-0">
      <div className="flex items-center gap-1 px-3 py-2">
        <button onClick={() => onToggle(id)} aria-expanded={open}
          className="flex min-w-0 flex-1 items-center gap-2 rounded-lg px-1 py-1 text-[13px] font-medium hover:bg-hover">
          <ChevronRight size={14} className={`shrink-0 text-subtle transition ${open ? "rotate-90" : ""}`} />
          <Icon size={15} className="shrink-0 text-accent" />
          <span className="truncate text-left">{title}</span>
          {count != null && <span className="ml-auto shrink-0 text-xs font-normal text-subtle">{count}</span>}
        </button>
        {right}
      </div>
      {open && <div className="fade-in px-3 pb-3">{children}</div>}
    </section>
  );
}

const IconBtn = ({ icon: Icon, title, onClick, danger, disabled }) => (
  <button title={title} aria-label={title} onClick={onClick} disabled={disabled}
    className={`grid h-7 w-7 shrink-0 place-items-center rounded-lg hover:bg-hover disabled:opacity-40 ${danger ? "text-danger" : "text-muted hover:text-fg"}`}>
    <Icon size={14} />
  </button>
);

function FolderSection({ env, where }) {
  const t = useT();
  const notify = useStore((s) => s.notify);
  const open = async (what) => {
    try { await api.post("/api/environment/open", { ...where, what }); }
    catch (e) { notify(t("env_open_failed"), "error", e.message); }
  };
  const copy = async () => {
    try { await navigator.clipboard.writeText(env.folder); notify(t("env_path_copied"), "ok"); }
    catch (e) { notify(t("env_open_failed"), "error", e.message); }
  };
  return (
    <div className="space-y-2">
      <div className="text-[12.5px] font-medium">{env.project?.name || t("env_chat_folder")}</div>
      <div className="break-all rounded-lg bg-hover/60 px-2 py-1.5 font-mono text-[11.5px] text-muted" title={env.folder}>{env.folder}</div>
      <div className="grid grid-cols-2 gap-1.5">
        <Button className="!px-2 !text-[12px]" onClick={() => open("folder")}><FolderOpen size={13} /> {t("env_reveal")}</Button>
        <Button className="!px-2 !text-[12px]" onClick={() => open("terminal")}><SquareTerminal size={13} /> {t("env_terminal")}</Button>
        <Button className="!px-2 !text-[12px]" onClick={copy}><Copy size={13} /> {t("env_copy_path")}</Button>
        <Button className="!px-2 !text-[12px]" onClick={() => useStore.getState().setView("files")}><Code2 size={13} /> {t("files")}</Button>
      </div>
    </div>
  );
}

// One instructions file: a short preview, inline editing, and (for the project) a model-written draft.
function RulesBox({ title, desc, text, max, onSave, onDraft }) {
  const t = useT();
  const [edit, setEdit] = useState(null);
  const [busy, setBusy] = useState("");
  useEffect(() => { setEdit(null); }, [text]);
  const save = async () => {
    setBusy("save");
    try { await onSave(edit); setEdit(null); } finally { setBusy(""); }
  };
  const draft = async () => {
    setBusy("draft");
    try { const d = await onDraft(); if (d != null) setEdit(d); } finally { setBusy(""); }
  };
  const lines = (text || "").trim().split("\n").filter(Boolean);
  return (
    <div className="rounded-xl border border-line p-2.5">
      <div className="flex items-start gap-1">
        <div className="min-w-0 flex-1">
          <div className="text-[12.5px] font-medium">{title}</div>
          <div className="text-[11px] leading-snug text-subtle">{desc}</div>
        </div>
        {edit == null && <IconBtn icon={Pencil} title={t("edit")} onClick={() => setEdit(text || "")} />}
      </div>
      {edit == null ? (
        lines.length ? (
          <pre className="mt-2 max-h-40 overflow-y-auto whitespace-pre-wrap break-words font-mono text-[11.5px] leading-relaxed text-muted">{lines.slice(0, 12).join("\n")}{lines.length > 12 ? "\n…" : ""}</pre>
        ) : <div className="mt-2 text-[12px] text-subtle">{t("env_rules_empty")}</div>
      ) : (
        <>
          <textarea value={edit} onChange={(e) => setEdit(e.target.value)} autoFocus spellCheck={false} placeholder={t("rules_placeholder")}
            className="mt-2 h-48 w-full resize-y rounded-lg border border-line bg-bg p-2 font-mono text-[12px] leading-relaxed outline-none focus:border-accent" />
          <div className={`text-right text-[10.5px] tabular-nums ${edit.length > max ? "text-danger" : "text-subtle"}`}>{edit.length} / {max}</div>
          <div className="mt-1 flex justify-end gap-1.5">
            <Button variant="ghost" className="!px-2.5 !py-1 !text-[12px]" onClick={() => setEdit(null)}>{t("cancel")}</Button>
            <Button variant="primary" className="!px-2.5 !py-1 !text-[12px]" disabled={!!busy || edit.length > max} onClick={save}>
              {busy === "save" ? <Loader2 size={13} className="animate-spin" /> : t("save")}
            </Button>
          </div>
        </>
      )}
      {onDraft && (
        <button onClick={draft} disabled={!!busy} title={t("env_draft_desc")}
          className="mt-2 flex w-full items-center justify-center gap-1.5 rounded-lg border border-dashed border-line py-1.5 text-[12px] text-muted hover:bg-hover hover:text-fg disabled:opacity-60">
          {busy === "draft" ? <Loader2 size={13} className="animate-spin" /> : <Sparkles size={13} className="text-accent" />}
          {t(busy === "draft" ? "env_drafting" : "env_draft")}
        </button>
      )}
    </div>
  );
}

function MemoryItem({ m, onEdit, onDelete }) {
  const t = useT();
  const lang = useStore((s) => s.prefs.lang);
  const [edit, setEdit] = useState(null);
  const commit = async () => {
    if (edit != null && edit.trim() && edit.trim() !== m.text) await onEdit(m, edit.trim());
    setEdit(null);
  };
  return (
    <li className="group rounded-lg px-2 py-1.5 hover:bg-hover/60">
      <div className="mb-0.5 flex items-center gap-1.5 text-[10.5px] text-subtle">
        <span className={`rounded px-1.5 py-px font-medium ${m.scope === "project" ? "bg-accent/10 text-accent" : "bg-hover text-muted"}`}>
          {t(m.scope === "project" ? "env_scope_project" : "env_scope_global")}
        </span>
        {m.auto && <span title={t("env_saved_by_model")}><Bot size={11} /></span>}
        {m.ts && <span>{new Date(m.ts * 1000).toLocaleDateString(lang === "tr" ? "tr-TR" : "en-US", { day: "numeric", month: "short", year: "numeric" })}</span>}
        <span className="ml-auto flex gap-0.5 opacity-100 transition @md:opacity-0 group-hover:opacity-100 [@media(hover:none)]:opacity-100">
          {edit == null && <IconBtn icon={Pencil} title={t("edit")} onClick={() => setEdit(m.text)} />}
          <IconBtn icon={Trash2} title={t("delete")} danger onClick={() => onDelete(m)} />
        </span>
      </div>
      {edit == null ? <div className="break-words text-[12.5px] leading-snug">{m.text}</div> : (
        <input value={edit} autoFocus onChange={(e) => setEdit(e.target.value)} onBlur={commit}
          onKeyDown={(e) => { if (e.key === "Enter") commit(); if (e.key === "Escape") setEdit(null); }}
          className={`${inputCls} !py-1 !text-[12.5px]`} />
      )}
    </li>
  );
}

function VarsSection({ env, where, onSaved }) {
  const t = useT();
  const notify = useStore((s) => s.notify);
  const fresh = () => env.env.map((v) => ({ key: v.key, value: v.secret ? null : v.value, secret: v.secret, set: v.set, show: false }));
  const [rows, setRows] = useState(fresh);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  useEffect(() => { setRows(fresh()); setDirty(false); }, [env.env]);
  if (!env.env_scope) return <p className="text-[12px] text-subtle">{t("env_vars_none")}</p>;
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
      <p className="text-[11px] leading-snug text-subtle">{t("env_vars_desc")}</p>
      {env.env_scope === "chat" && <p className="text-[11px] text-warn">{t("env_vars_chat")}</p>}
      {rows.map((r, i) => (
        <div key={i} className="flex items-center gap-1">
          <input value={r.key} title={r.key} placeholder={t("env_var_name")} spellCheck={false}
            onChange={(e) => upd(i, { key: e.target.value.toUpperCase().replace(/[^A-Z0-9_]/g, "_") })}
            className={`${inputCls} !w-[42%] !px-2 !py-1 font-mono !text-[11.5px]`} />
          <input value={r.value ?? ""} spellCheck={false} type={r.secret && !r.show ? "password" : "text"} autoComplete="off"
            placeholder={r.value == null && r.set ? t("env_secret_set") : t("env_var_value")}
            onChange={(e) => upd(i, { value: e.target.value })}
            className={`${inputCls} min-w-0 flex-1 !px-2 !py-1 font-mono !text-[11.5px]`} />
          {r.secret && r.value != null && <IconBtn icon={r.show ? EyeOff : Eye} title={t("env_var_value")} onClick={() => upd(i, { show: !r.show })} />}
          <IconBtn icon={X} title={t("delete")} danger onClick={() => { setRows((x) => x.filter((_, k) => k !== i)); setDirty(true); }} />
        </div>
      ))}
      <div className="flex items-center gap-1.5">
        <Button variant="ghost" className="!px-2 !py-1 !text-[12px]" onClick={() => { setRows((r) => [...r, { key: "", value: "", secret: false, set: false }]); setDirty(true); }}>
          <Plus size={13} /> {t("env_add_var")}
        </Button>
        <div className="flex-1" />
        {dirty && <Button variant="primary" className="!px-2.5 !py-1 !text-[12px]" disabled={busy} onClick={save}>
          {busy ? <Loader2 size={13} className="animate-spin" /> : t("save")}</Button>}
      </div>
    </div>
  );
}

function ContextSection() {
  const t = useT();
  const ctx = useStore((s) => s.context);
  const compressing = useStore((s) => s.compressing);
  const threshold = useStore((s) => s.settings?.context?.compress_threshold ?? 80);
  const [val, setVal] = useState(null);
  if (!ctx) return <p className="text-[12px] text-subtle">{t("ctx_no_stats")}</p>;
  const used = ctx.used || 0, cap = ctx.current || 1;
  const pct = Math.min(100, (used / cap) * 100);
  const color = pct >= ctx.threshold ? "var(--danger)" : pct >= ctx.threshold * 0.75 ? "var(--warn)" : "var(--accent)";
  const stats = ctx.stats || {};
  const rows = CATS.filter(([k]) => stats[k] > 0).map(([k, c]) => ({ k, c, v: stats[k] }));
  const st = useStore.getState();
  const commit = async () => {
    if (val == null) return;
    await st.updateSettings({ context: { compress_threshold: val } });
    setVal(null);
    st.loadContext();
  };
  return (
    <div>
      <div className="flex items-baseline justify-between text-[12.5px]">
        <span className="font-medium">{t("pct_used", { n: pct.toFixed(0) })}</span>
        <span className="font-mono text-[11px] text-muted">{formatTokens(used)} / {formatTokens(cap)}</span>
      </div>
      <div className="mt-1.5 flex h-2 overflow-hidden rounded-full bg-hover">
        {rows.length ? rows.map((r) => <div key={r.k} style={{ width: `${(r.v / cap) * 100}%`, background: r.c }} />)
          : <div style={{ width: `${pct}%`, background: color }} />}
      </div>
      <div className="mt-2 space-y-0.5">
        {rows.map((r) => (
          <div key={r.k} className="flex items-center gap-2 text-[11.5px]">
            <span className="h-2 w-2 shrink-0 rounded-[2px]" style={{ background: r.c }} />
            <span className="flex-1 text-muted">{t(`ctx_${r.k}`)}</span>
            <span className="font-mono text-[11px]">{formatTokens(r.v)}</span>
          </div>
        ))}
      </div>
      <div className="mt-3">
        <div className="flex justify-between text-[11.5px]"><span className="text-muted">{t("compress_threshold")}</span><span className="font-mono">%{val ?? threshold}</span></div>
        <input type="range" className="slider mt-1 w-full" min={40} max={95} step={1} value={val ?? threshold} aria-label={t("compress_threshold")}
          onChange={(e) => setVal(+e.target.value)} onMouseUp={commit} onTouchEnd={commit} onKeyUp={commit} />
      </div>
      <button disabled={compressing} onClick={() => st.compressNow()}
        className="mt-2 flex w-full items-center justify-center gap-1.5 rounded-lg border border-line py-1.5 text-[12px] font-medium hover:bg-hover disabled:opacity-50">
        {compressing ? <Loader2 size={13} className="animate-spin" /> : <Archive size={13} />} {t(compressing ? "compressing" : "compress_now")}
      </button>
    </div>
  );
}

function OutputsSection() {
  const t = useT();
  const outputs = useStore((s) => s.context?.outputs) || [];
  const [more, setMore] = useState(false);
  if (!outputs.length) return <p className="text-[12px] text-subtle">{t("no_outputs")}</p>;
  return (
    <div>
      {outputs.slice(0, more ? 200 : 6).map((o) => (
        <button key={o.path} onClick={() => useStore.getState().openFile(o.path)} title={o.path}
          className="flex w-full items-center gap-2 rounded-lg px-1.5 py-1 text-left text-[12.5px] hover:bg-hover">
          <Code2 size={13} className="shrink-0 text-subtle" /><span className="truncate">{o.path.split(/[\\/]/).pop()}</span>
        </button>
      ))}
      {outputs.length > 6 && <button onClick={() => setMore(!more)} className="px-1.5 py-1 text-[11.5px] text-muted hover:text-fg">{t(more ? "show_less" : "show_more")}</button>}
    </div>
  );
}

export default function EnvironmentPanel({ mode = "dock" }) {
  const t = useT();
  const sid = useStore((s) => s.sessionId);
  const projectId = useStore((s) => (s.scope === "project" ? s.projectId : null));
  const running = useStore((s) => !!(s.sessionId && s.runs[s.sessionId]?.status === "running"));
  const side = useStore((s) => s.prefs.envSide || "right");
  const nOut = useStore((s) => s.context?.outputs?.length || 0);
  const [env, setEnv] = useState(null);
  const [secs, setSecs] = useState(() => ({ ...DEFAULT_OPEN, ...loadSecs() }));
  const where = { sid: sid || null, project_id: projectId };
  const st = useStore.getState();
  const load = useCallback(() => {
    const q = new URLSearchParams();
    if (sid) q.set("sid", sid);
    if (projectId) q.set("project_id", projectId);
    return api.get(`/api/environment?${q}`).then(setEnv).catch((e) => st.notify(t("env_open_failed"), "error", e.message));
  }, [sid, projectId]);
  useEffect(() => { load(); }, [load, running]); // a finished task may have remembered rules
  const toggle = (id) => setSecs((x) => { const n = { ...x, [id]: !x[id] }; try { localStorage.setItem(SEC_KEY, JSON.stringify(n)); } catch {} return n; });
  const close = () => st.setPref("envOpen", false);

  const saveProjectRules = async (text) => {
    try { await api.put(`/api/projects/${env.project.id}/rules`, { text }); st.notify(t("rules_saved"), "ok"); await load(); }
    catch (e) { st.notify(t("rules_save_failed"), "error", e.message); throw e; }
  };
  const saveGlobalRules = async (text) => {
    try { await api.put("/api/environment/global_rules", { text }); st.notify(t("rules_saved"), "ok"); await load(); }
    catch (e) { st.notify(t("rules_save_failed"), "error", e.message); throw e; }
  };
  const draft = async () => {
    const model = st.currentModel();
    if (!model) { st.notify(t("env_no_model"), "error"); return null; }
    try {
      const r = await api.post("/api/environment/draft", { ...where, model, lang: st.prefs.lang });
      st.notify(t("env_draft_ready"), "ok");
      return r.text;
    } catch (e) { st.notify(t("env_draft_failed"), "error", e.message); return null; }
  };
  const editMemory = async (m, text) => {
    try {
      const r = await api.post("/api/environment/memory", { ...where, scope: m.scope, old: m.text, new: text });
      setEnv((e) => ({ ...e, memory: r.memory }));
      load();
      if (text == null) st.notify(t("env_rule_deleted"), "ok");
    } catch (e) { st.notify(t("env_rule_missing"), "error", e.message); load(); }
  };
  const deleteMemory = async (m) => {
    if (await st.confirm({ title: t("env_delete_rule_q"), message: m.text, danger: true, confirmLabel: t("delete") })) editMemory(m, null);
  };
  const setAuto = async (on) => {
    setEnv((e) => ({ ...e, auto_memory: on }));
    await api.put("/api/environment/auto_memory", { on }).catch(() => load());
  };

  const body = !env ? (
    <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>
  ) : (
    <>
      <Section id="folder" icon={FolderOpen} title={t("env_folder")} open={secs.folder} onToggle={toggle}>
        <FolderSection env={env} where={where} />
      </Section>
      <Section id="instructions" icon={BookMarked} title={t("env_instructions")} open={secs.instructions} onToggle={toggle}>
        <div className="space-y-2">
          {env.project ? (
            <RulesBox title={t("env_project_rules")} desc={t("env_project_rules_desc")} text={env.rules?.text} max={env.rules_max}
              onSave={saveProjectRules} onDraft={draft} />
          ) : <p className="text-[12px] text-subtle">{t("env_no_project_rules")}</p>}
          <RulesBox title={t("env_global_rules")} desc={t("env_global_rules_desc")} text={env.global_rules} max={env.rules_max} onSave={saveGlobalRules} />
        </div>
      </Section>
      <Section id="memory" icon={Brain} title={t("env_memory")} count={env.memory.length || null} open={secs.memory} onToggle={toggle}>
        <div className="mb-2 flex items-start gap-2 rounded-xl border border-line p-2.5">
          <div className="min-w-0 flex-1">
            <div className="text-[12.5px] font-medium">{t("env_auto_memory")}</div>
            <div className="text-[11px] leading-snug text-subtle">{t("env_auto_memory_desc")}</div>
          </div>
          <Toggle checked={env.auto_memory} onChange={setAuto} />
        </div>
        {env.memory.length ? (
          <ul className="space-y-0.5">
            {env.memory.map((m) => <MemoryItem key={`${m.scope}|${m.text}`} m={m} onEdit={editMemory} onDelete={deleteMemory} />)}
          </ul>
        ) : <p className="text-[12px] text-subtle">{t("env_memory_empty")}</p>}
      </Section>
      <Section id="vars" icon={KeyRound} title={t("env_vars")} count={env.env.length || null} open={secs.vars} onToggle={toggle}>
        <VarsSection env={env} where={where} onSaved={(v) => setEnv((e) => ({ ...e, env: v }))} />
      </Section>
      <Section id="context" icon={Gauge} title={t("env_context")} open={secs.context} onToggle={toggle}>
        <ContextSection />
      </Section>
      <Section id="outputs" icon={Code2} title={t("outputs")} count={nOut || null} open={secs.outputs} onToggle={toggle}>
        <OutputsSection />
      </Section>
    </>
  );

  const head = (
    <div className="flex h-12 shrink-0 items-center gap-1 border-b border-line px-3">
      <span className="flex-1 text-[14px] font-semibold">{t("env_panel")}</span>
      {mode === "dock" && <IconBtn icon={side === "right" ? PanelLeft : PanelRight} title={t(side === "right" ? "env_dock_left" : "env_dock_right")}
        onClick={() => st.setPref("envSide", side === "right" ? "left" : "right")} />}
      <IconBtn icon={X} title={t("close")} onClick={close} />
    </div>
  );

  if (mode === "sheet") {
    return (
      <div className="fixed inset-0 z-40 flex flex-col justify-end">
        <button className="min-h-[15vh] flex-1 bg-black/40" aria-label={t("close")} onClick={close} />
        <div className="fade-in flex max-h-[85vh] flex-col rounded-t-2xl border-t border-line bg-bg shadow-2xl">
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
        <aside className="fade-in flex h-full w-[340px] max-w-[90vw] flex-col border-l border-line bg-bg shadow-2xl">
          {head}
          <div className="min-h-0 flex-1 overflow-y-auto">{body}</div>
        </aside>
      </div>
    );
  }
  return (
    <aside className={`flex w-[320px] shrink-0 flex-col bg-bg ${side === "right" ? "border-l" : "border-r"} border-line`}>
      {head}
      <div className="min-h-0 flex-1 overflow-y-auto">{body}</div>
    </aside>
  );
}
