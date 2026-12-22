import { useEffect, useMemo, useRef, useState } from "react";
import { ChevronRight, FileUp, Loader2 } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { Button, inputCls } from "./ui";

const TEXT = /\.(md|mdc|markdown|txt)$/i;
const TYPES = ["user", "feedback", "project", "reference"];

// Notes of other agents (Claude Code, Codex, Gemini CLI, Cursor ...) or .md files: pick the places, look at the notes,
// keep the ones wanted. They go into the memory whose window is open.
export default function MemoryImport({ project, sid, scope, onClose, onDone }) {
  const t = useT();
  const st = useStore.getState();
  const where = { sid: sid || null, project_id: project?.id || null };
  const [sources, setSources] = useState(null);
  const [picked, setPicked] = useState(() => new Set());
  const [files, setFiles] = useState([]); // [{name, text}]
  const [items, setItems] = useState(null);
  const [skipped, setSkipped] = useState([]);
  const [on, setOn] = useState(() => new Set());
  const [open, setOpen] = useState(null);
  const [others, setOthers] = useState(false);
  const [busy, setBusy] = useState("");
  const [drag, setDrag] = useState(false);
  const input = useRef(null);
  useEffect(() => {
    const q = new URLSearchParams(Object.entries(where).filter(([, v]) => v));
    api.get(`/api/memory/import/sources?${q}`).then((r) => {
      setSources(r.sources);
      setPicked(new Set(r.sources.filter((s) => s.where === "project").map((s) => s.id)));
    }).catch((e) => { setSources([]); st.notify(t("mem_import_failed"), "error", e.message); });
  }, []);
  const toggle = (set, id) => set((s) => { const n = new Set(s); if (!n.delete(id)) n.add(id); return n; });
  const take = async (list) => {
    const ok = [...list].filter((f) => TEXT.test(f.name));
    if (!ok.length) return list.length ? st.notify(t("mem_import_only_md"), "error") : undefined;
    const read = await Promise.all(ok.map(async (f) => ({ name: f.webkitRelativePath || f.name, text: await f.text() })));
    setFiles((old) => [...old.filter((o) => !read.some((r) => r.name === o.name)), ...read]);
  };
  const show = async () => {
    setBusy("show");
    try {
      const r = await api.post("/api/memory/import/preview", { ...where, sources: [...picked], files });
      setItems(r.items);
      setSkipped(r.skipped);
      setOn(new Set(r.items.filter((x) => x.state !== "same").map((x) => x.key)));
    } catch (e) { st.notify(t("mem_import_failed"), "error", e.message); } finally { setBusy(""); }
  };
  const save = async () => {
    setBusy("save");
    try {
      const r = await api.post("/api/memory/import", { ...where, scope, items: items.filter((x) => on.has(x.key)) });
      st.notify(t("mem_import_done", { n: r.saved }), r.failed.length ? "warn" : "ok", r.failed.map((f) => `${f.name}: ${f.why}`).join("\n"));
      await onDone();
    } catch (e) { st.notify(t("mem_import_failed"), "error", e.message); } finally { setBusy(""); }
  };
  const groups = useMemo(() => ["project", "user", "other"].map((k) => [k, (sources || []).filter((s) => s.where === k)]).filter(([, l]) => l.length), [sources]);
  const setType = (key, type) => setItems((l) => l.map((x) => (x.key === key ? { ...x, type } : x)));

  if (items) return (
    <div className="flex h-full min-h-0 flex-col" data-testid="memory-import-items">
      <div className="mb-2 flex flex-wrap items-center gap-2 text-[12.5px] text-muted">
        <label className="flex cursor-pointer items-center gap-1.5">
          <input type="checkbox" checked={on.size === items.length && items.length > 0} onChange={(e) => setOn(new Set(e.target.checked ? items.map((x) => x.key) : []))} />
          {t("mem_import_count", { n: on.size, all: items.length })}
        </label>
      </div>
      <div className="min-h-0 flex-1 space-y-1 overflow-y-auto">
        {items.map((x) => (
          <div key={x.key} className="rounded-xl border border-line px-2.5 py-1.5">
            <div className="flex items-center gap-2">
              <input type="checkbox" aria-label={x.name} checked={on.has(x.key)} onChange={() => toggle(setOn, x.key)} />
              <button className="min-w-0 flex-1 text-start" onClick={() => setOpen(open === x.key ? null : x.key)}>
                <div className="truncate text-[13px]">{x.name}</div>
                <div className="truncate text-[11.5px] text-subtle">{x.source} · {x.from}{x.description ? ` · ${x.description}` : ""}</div>
              </button>
              {x.hidden > 0 && <span className="shrink-0 text-[11px] text-warn">{t("mem_import_hidden", { n: x.hidden })}</span>}
              {x.state !== "new" && <span className="shrink-0 text-[11px] text-subtle">{t(`mem_import_${x.state}`)}</span>}
              <select value={x.type} aria-label={x.name} onChange={(e) => setType(x.key, e.target.value)} className={`${inputCls} !w-auto shrink-0 !py-0.5 !text-[12px]`}>
                {TYPES.map((k) => <option key={k} value={k}>{t(`env_type_${k}`)}</option>)}
              </select>
            </div>
            {open === x.key && <pre className="mt-1.5 max-h-60 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-hover/60 p-2 font-mono text-[11.5px]">{x.body}</pre>}
          </div>
        ))}
        {!items.length && <p className="py-8 text-center text-[13px] text-subtle">{t("mem_import_empty")}</p>}
        {skipped.length > 0 && <p className="px-1 py-1 text-[11.5px] text-subtle">{t("mem_import_skipped", { list: skipped.join(", ") })}</p>}
      </div>
      <div className="mt-2 flex justify-end gap-2">
        <Button variant="ghost" onClick={() => setItems(null)}>{t("back")}</Button>
        <Button variant="primary" disabled={!on.size || !!busy} onClick={save}>{busy === "save" ? <Loader2 size={14} className="animate-spin" /> : t("mem_import_do", { n: on.size })}</Button>
      </div>
    </div>
  );
  return (
    <div className="flex h-full min-h-0 flex-col" data-testid="memory-import">
      <p className="mb-2 text-[12.5px] text-muted">{t("mem_import_desc")}</p>
      <button onClick={() => input.current?.click()} onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); take(e.dataTransfer.files); }}
        className={`flex w-full items-center justify-center gap-2 rounded-2xl border border-dashed px-3 py-4 text-[13px] ${drag ? "border-accent bg-accent-soft/40" : "border-line hover:bg-hover"}`}>
        <FileUp size={16} className="text-accent" /> {files.length ? t("mem_import_picked", { n: files.length }) : t("mem_import_files")}
      </button>
      <input ref={input} type="file" multiple accept=".md,.mdc,.markdown,.txt" className="hidden" onChange={(e) => { take(e.target.files); e.target.value = ""; }} />
      <div className="mt-2 min-h-0 flex-1 overflow-y-auto">
        {!sources ? <div className="grid h-24 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>
          : !sources.length ? <p className="py-6 text-center text-[12.5px] text-subtle">{t("mem_import_none")}</p>
            : groups.map(([k, list]) => (
              <div key={k} className="pb-1">
                <button disabled={k !== "other"} onClick={() => setOthers(!others)} className="flex w-full items-center gap-1 px-1 pb-0.5 pt-2 text-start text-[11px] font-medium uppercase tracking-wide text-subtle">
                  {k === "other" && <ChevronRight size={12} className={`transition ${others ? "rotate-90" : ""}`} />} {t(`mem_import_where_${k}`)} ({list.length})
                </button>
                {(k !== "other" || others) && list.map((s) => (
                  <label key={s.id} className="flex cursor-pointer items-center gap-2 rounded-xl px-2 py-1.5 text-[13px] hover:bg-hover">
                    <input type="checkbox" checked={picked.has(s.id)} onChange={() => toggle(setPicked, s.id)} />
                    <span className="shrink-0 font-medium">{s.agent}</span>
                    <span className="min-w-0 flex-1 truncate font-mono text-[11.5px] text-subtle" title={s.path}>{s.label}</span>
                    <span className="shrink-0 text-[11.5px] text-subtle">{t("mem_import_n_files", { n: s.files })}</span>
                  </label>
                ))}
              </div>
            ))}
      </div>
      <div className="mt-2 flex justify-end gap-2">
        <Button variant="ghost" onClick={onClose}>{t("cancel")}</Button>
        <Button variant="primary" disabled={(!picked.size && !files.length) || !!busy} onClick={show}>{busy === "show" ? <Loader2 size={14} className="animate-spin" /> : t("mem_import_next")}</Button>
      </div>
    </div>
  );
}
