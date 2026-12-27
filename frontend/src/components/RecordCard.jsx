import { memo, useMemo, useState } from "react";
import { AlertTriangle, Check, ChevronDown, ClipboardList, Copy, FileStack, Folder, ListTodo } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { fileType } from "../lib/fileTypes";
import { copyText } from "../lib/clipboard";

// Under a task that stopped before its end: what is left, what went wrong and why, and the files it made, folder by folder. The server
// sends it as data (agents/task_record.py) and once more as text at the end of the answer; the text is not shown twice.
// Answers stored before 2026-12-26 hold only the text: the card is put together from it, the steps and the list of the task.
const OLD = /\*\*[^*\n]+\*\*\n- \*\*[^*\n]+\*\* · (.*)\n- \*\*[^*\n]+\*\* · .*\n- \*\*[^*\n]+\*\* · (.*)\s*$/;
export function recordOf(m) {
  const text = m.content || "", r = m.meta?.record;
  if (r) return [r, r.text && text.endsWith(r.text) ? text.slice(0, -r.text.length).trimEnd() : text];
  const old = m.meta?.status && m.meta.status !== "ok" && text.match(OLD);
  if (!old) return [null, text];
  const list = (s) => (s === "—" ? [] : s.split(", "));
  const failed = {};
  for (const s of m.meta.steps || []) {
    if (["budget", "note", "thinking"].includes(s.kind)) continue;
    if (s.status === "error") failed[s.title] = { kind: s.kind, text: s.title, why: "" }; else if (s.status === "done") delete failed[s.title];
  }
  const todos = (m.meta.todos || []).filter((x) => x.status !== "completed").map((x) => x.content);
  return [{ files: list(old[1]), failed: Object.values(failed).slice(-15), open: todos.length ? todos : list(old[2]) }, text.slice(0, old.index).trimEnd()];
}

const FEW = 5; // rows of a part that stand open; the rest is one click away

function Part({ icon: Icon, tone, title, n, children, rows }) {
  const t = useT(), [all, setAll] = useState(false);
  return (
    <section className="border-t border-line px-4 py-3">
      <h4 className="mb-2 flex items-center gap-2 text-[12.5px] font-semibold">
        <Icon size={14} className={`shrink-0 ${tone}`} />{title}<span className="rounded-full bg-hover px-1.5 font-mono text-[11px] font-normal tabular-nums text-muted">{n}</span>
      </h4>
      {children(all ? rows : rows.slice(0, FEW))}
      {rows.length > FEW && (
        <button type="button" onClick={() => setAll(!all)} aria-expanded={all} className="mt-1.5 flex items-center gap-1 rounded-md py-1 text-[12px] font-medium text-accent hover:underline">
          <ChevronDown size={13} className={`transition ${all ? "rotate-180" : ""}`} />{all ? t("show_less") : `${t("show_more")} (${rows.length - FEW})`}
        </button>
      )}
    </section>
  );
}

function Fault({ x }) {
  const t = useT(), [done, setDone] = useState(false);
  const copy = async () => { if (await copyText(x.text)) { setDone(true); setTimeout(() => setDone(false), 1400); } else useStore.getState().notify(t("copy_failed"), "warn"); };
  return (
    <li className="rounded-xl border border-line bg-panel/60 px-3 py-2">
      <div className="flex items-start gap-2">
        <code dir="ltr" title={x.text} className="line-clamp-2 min-w-0 flex-1 break-words text-start font-mono text-[12px] leading-[18px] text-fg">{x.text}</code>
        <button type="button" onClick={copy} title={t("copy")} aria-label={t("copy")} className="touch-lg -my-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-md text-subtle hover:bg-hover hover:text-fg">{done ? <Check size={13} className="text-ok" /> : <Copy size={13} />}</button>
      </div>
      {x.why && <p dir="auto" className="mt-1 line-clamp-2 break-words text-[12px] leading-[18px] text-muted">{x.why}</p>}
    </li>
  );
}

function RecordCard({ record }) {
  const t = useT(), [open, setOpen] = useState(true);
  const { files = [], failed = [], open: left = [] } = record;
  const folders = useMemo(() => {
    const by = new Map();
    for (const f of files) {
      const p = String(f).replace(/\\/g, "/"), cut = p.lastIndexOf("/"), dir = cut < 0 ? "" : p.slice(0, cut);
      if (!by.has(dir)) by.set(dir, []);
      by.get(dir).push([p, p.slice(cut + 1)]);
    }
    return [...by].sort((a, b) => (b[0] === "") - (a[0] === "")); // files of the main folder first: below another folder they looked like its own
  }, [files]);
  const sum = [[ListTodo, left.length, "text-accent", t("ai_rec_open")], [AlertTriangle, failed.length, "text-warn", t("ai_rec_errors")], [FileStack, files.length, "text-muted", t("ai_rec_files")]].filter((x) => x[1]);
  return (
    <div className="fade-in my-3 overflow-hidden rounded-2xl border border-line bg-elev shadow-[0_1px_6px_rgb(0_0_0/0.04)]">
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className="flex w-full items-center gap-2.5 px-4 py-2.5 text-start hover:bg-hover/60">
        <ClipboardList size={15} className="shrink-0 text-accent" />
        <span className="min-w-0 truncate text-[13px] font-semibold">{t("ai_rec_title")}</span>
        <span className="ms-auto flex shrink-0 items-center gap-3">
          {sum.map(([Icon, n, tone, label]) => <span key={label} title={label} className="flex items-center gap-1 text-[12px] tabular-nums text-muted"><Icon size={13} className={tone} aria-label={label} />{n}</span>)}
          <ChevronDown size={14} className={`text-subtle transition ${open ? "" : "-rotate-90 rtl:rotate-90"}`} />
        </span>
      </button>
      {open && left.length > 0 && (
        <Part icon={ListTodo} tone="text-accent" title={t("ai_rec_open")} n={left.length} rows={left}>
          {(rows) => <ul className="space-y-1.5">{rows.map((x, i) => (
            <li key={i} className="flex items-start gap-2.5 text-[13.5px] leading-5"><span className="mt-[3px] block h-[15px] w-[15px] shrink-0 rounded-full border-[1.5px] border-dashed border-subtle" /><span className="min-w-0 break-words">{x}</span></li>
          ))}</ul>}
        </Part>
      )}
      {open && failed.length > 0 && (
        <Part icon={AlertTriangle} tone="text-warn" title={t("ai_rec_errors")} n={failed.length} rows={failed}>{(rows) => <ul className="space-y-1.5">{rows.map((x, i) => <Fault key={i} x={x} />)}</ul>}</Part>
      )}
      {open && files.length > 0 && (
        <Part icon={FileStack} tone="text-muted" title={t("ai_rec_files")} n={files.length} rows={folders}>
          {(rows) => <ul className="space-y-2.5">{rows.map(([dir, list]) => (
            <li key={dir} className="min-w-0">
              {dir && <div className="mb-1 flex items-center gap-1.5 text-[11.5px] text-subtle"><Folder size={12} className="shrink-0" /><bdi dir="ltr" title={dir} className="truncate font-mono">{dir}</bdi></div>}
              <div className="flex flex-wrap gap-1.5">{list.map(([p, name]) => { const ft = fileType(p); return (
                <button key={p} type="button" onClick={() => useStore.getState().openFile(p)} title={p}
                  className="flex max-w-full items-center gap-1.5 rounded-lg border border-line bg-panel/60 px-2 py-1 text-[12px] hover:border-accent/50 hover:bg-hover">
                  <ft.icon size={12} className="shrink-0" style={{ color: ft.color }} /><bdi dir="ltr" className="truncate">{name}</bdi>
                </button>); })}</div>
            </li>
          ))}</ul>}
        </Part>
      )}
    </div>
  );
}

export default memo(RecordCard);
