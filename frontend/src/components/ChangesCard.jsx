import { dec } from "../lib/num";
import { Paged } from "./Pager";
import { memo, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import {
  ChevronDown, ChevronLeft, ChevronRight, FileCode2, FileImage, FileText, FileSpreadsheet, Film, Database, Archive, File as FileIcon,
  Code2, GitCompareArrows, Search, SquareArrowOutUpRight, X,
} from "lucide-react";
import { useStore, useT } from "../lib/store";
import { fileCategory, fileType } from "../lib/fileTypes";
import { fileCounts, opsByFile } from "../lib/changes";
import { DiffView } from "./ActivityTrace";
import RevealButton from "./Reveal";
import { useKeptOpen } from "../lib/keptOpen";

const STATUS = {
  added: ["A", "bg-ok/12 text-ok"], modified: ["M", "bg-warn/15 text-warn"], deleted: ["D", "bg-danger/12 text-danger"],
};
const OP_KEY = { write_file: "step_file", edit_file: "step_edit", make_doc: "step_document", delete_file: "step_delete", stock_photo: "step_photo" };
const kb = (n) => (n >= 1048576 ? `${dec(n / 1048576, 1)} MB` : n < 1024 ? `${n || 0} B` : `${Math.round(n / 1024)} KB`); // a 0-byte "video" must not look like 1 KB
// Groups in the order they are shown; each file goes to the group of its type.
const GROUPS = [
  ["document", FileText], ["code", FileCode2], ["sheet", FileSpreadsheet], ["image", FileImage], ["media", Film],
  ["data", Database], ["archive", Archive], ["other", FileIcon],
];

const Lines = ({ added, removed }) => (
  <span className="shrink-0 whitespace-nowrap font-mono text-[11px]"><span className="text-ok">+{added}</span> <span className="text-danger">−{removed}</span></span>
);

const changed = (d) => String(d || "").split("\n").filter((l) => /^[+-](?!\+\+ |-- )/.test(l)).join("\n");

// The history of one file: a row of tabs (the total, then every write and edit), and under it the code of the chosen one only. All
// of them stood open under each other, headings between code, and nothing could be found (user, 2026-12-26).
function History({ f, list, net, live }) {
  const t = useT();
  // The total also beside a single operation that shows less than it: a member or a command wrote the rest, or its own difference was not kept
  const tabs = useMemo(() => {
    const each = list.map((o, i) => ({ ...o, n: i + 1 })), more = net && (list.length > 1 || changed(net) !== changed(list[0]?.diff));
    return [...(more ? [{ id: "net", total: true, diff: net }] : []), ...(more && each.length === 1 && !each[0].diff ? [] : each)];
  }, [net, list]);
  const [picked, setPicked] = useState(null);  // null: the total, while the task runs the newest
  const at = tabs.find((x) => x.id === picked) || (live ? tabs[tabs.length - 1] : tabs[0]);
  const row = useRef(null);
  // only the row of tabs moves: a page that scrolled to the open tab with every word held the chat in place (2026-12-26)
  useEffect(() => {
    const el = row.current, tab = el?.querySelector("[aria-selected=true]");
    if (!tab) return;
    const a = el.getBoundingClientRect(), b = tab.getBoundingClientRect();
    if (b.left < a.left) el.scrollLeft -= a.left - b.left; else if (b.right > a.right) el.scrollLeft += b.right - a.right;
  }, [at?.id]);
  if (!at) return null;
  const i = tabs.indexOf(at);
  const arrow = "grid h-6 w-6 shrink-0 place-items-center rounded-md text-subtle hover:bg-hover hover:text-fg disabled:opacity-30";
  return (
    <div className="mx-3 mb-3 mt-1 overflow-hidden rounded-xl border border-line bg-elev">
      <div className="flex items-center gap-1 border-b border-line bg-panel/60 px-1.5 py-1">
        {tabs.length > 1 && <button type="button" className={arrow} disabled={i <= 0} onClick={() => setPicked(tabs[i - 1].id)} title={t("diffs_before")} aria-label={t("diffs_before")}><ChevronLeft size={14} className="rtl:rotate-180" /></button>}
        <div ref={row} role="tablist" className="scroll-none flex min-w-0 flex-1 items-center gap-1 overflow-x-auto">
          {tabs.map((x) => (
            <button key={x.id} type="button" role="tab" aria-selected={x === at} onClick={() => setPicked(x.id)}
              className={`flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md px-2 py-1 text-[11.5px] ${x === at ? "bg-elev font-medium text-fg shadow-sm ring-1 ring-line" : "text-muted hover:bg-hover hover:text-fg"}`}>
              {x.total ? <GitCompareArrows size={12} /> : <span className="tabular-nums text-subtle">{x.n}</span>}
              {x.total ? t("diffs_view_net") : t(OP_KEY[x.tool] || x.tool)}
              {!x.total && x.added != null && <Lines added={x.added} removed={x.removed} />}
            </button>
          ))}
        </div>
        {tabs.length > 1 && <button type="button" className={arrow} disabled={i >= tabs.length - 1} onClick={() => setPicked(tabs[i + 1].id)} title={t("diffs_after")} aria-label={t("diffs_after")}><ChevronRight size={14} className="rtl:rotate-180" /></button>}
        {f.status !== "deleted" && (
          <button type="button" onClick={() => useStore.getState().openFile(f.path, true)}
            className="ms-1 flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-[11.5px] font-medium text-accent hover:bg-hover">
            <Code2 size={12} /><span className="hidden sm:inline">{t("open_editor")}</span>
          </button>
        )}
      </div>
      {at.diff ? <DiffView key={at.id} diff={at.diff} height="max-h-[22rem]" flat /> : <div className="px-3 py-3 text-[12px] text-subtle">{t("diffs_no_diff")}</div>}
    </div>
  );
}

// One file: an accordion. Open, it shows the file's diff - its total change, or each operation one by one.
function Row({ f, ops, open, onToggle, live }) {
  const t = useT();
  const [letter, cls] = STATUS[f.status] || STATUS.modified;
  const ft = fileType(f.path);
  const list = ops || [];
  const net = f.diff || (list.length === 1 ? list[0].diff : "");
  const hasDiff = !f.binary && (net || list.some((o) => o.diff));
  return (
    <div data-file={f.path} className="border-t border-line first:border-t-0">
      <div className="flex min-w-0 items-center gap-2 px-3 py-1.5 text-[12.5px]">
        <button onClick={onToggle} disabled={!hasDiff} className="flex min-w-0 flex-1 items-center gap-2 text-start disabled:cursor-default">
          {hasDiff ? (open ? <ChevronDown size={13} className="shrink-0 text-subtle" /> : <ChevronRight size={13} className="shrink-0 text-subtle" />)
            : <ft.icon size={13} className="shrink-0" style={{ color: ft.color }} />}
          <span className={`grid h-4 w-4 shrink-0 place-items-center rounded text-[10px] font-bold ${cls}`} title={t(`change_${f.status}`)}>{letter}</span>
          <span className={`truncate font-mono ${f.status === "deleted" ? "text-muted line-through" : ""}`} title={f.path}>{f.path}</span>
        </button>
        {list.length > 1 && <span className="shrink-0 rounded-md bg-hover px-1.5 py-px text-[10.5px] text-muted" title={t("changes_edits_hint")}>{t("changes_edits", { n: list.length })}</span>}
        {f.source && (
          <span className={`hidden shrink-0 rounded-md px-1.5 py-px text-[10.5px] font-medium sm:inline ${f.source === "command" ? "bg-accent-soft text-accent" : "bg-hover text-muted"}`}
            title={t(f.source === "command" ? "change_by_command_hint" : "change_by_tool_hint")}>
            {t(f.source === "command" ? "change_by_command" : "change_by_tool")}
          </span>
        )}
        {f.binary ? <span className="shrink-0 text-[11px] text-subtle">{f.size != null ? (f.status === "modified" ? `${kb(f.size_before)} → ${kb(f.size)}` : kb(f.size)) : ""}</span>
          : <Lines {...fileCounts(f, list)} />}
        {f.status !== "deleted" && (
          <button onClick={() => useStore.getState().openFile(f.path)} title={t("open")} className="shrink-0 rounded p-0.5 text-subtle hover:bg-hover hover:text-fg">
            <SquareArrowOutUpRight size={12} />
          </button>
        )}
        {f.status !== "deleted" && <RevealButton path={f.path} size={12} className="shrink-0 rounded p-0.5 text-subtle hover:bg-hover hover:text-fg" />}
      </div>
      {open && hasDiff && (
        <History f={f} list={list.length ? list : [{ id: "net1", tool: f.status === "added" ? "write_file" : "edit_file", diff: net, ...fileCounts(f, list) }]} net={f.diff} live={live} />
      )}
    </div>
  );
}

function Group({ id, Icon, files, ops, openSet, toggle, live, start }) {
  const t = useT();
  const [open, setOpen] = useState(start);
  const text = files.filter((f) => !f.binary);
  const sum = text.reduce((a, f) => { const c = fileCounts(f, ops[f.path]); return { added: a.added + c.added, removed: a.removed + c.removed }; }, { added: 0, removed: 0 });
  const bytes = files.filter((f) => f.binary).reduce((n, f) => n + (f.size || 0), 0);
  return (
    <div className="border-t border-line first:border-t-0">
      <button onClick={() => setOpen(!open)} className="flex w-full items-center gap-2 bg-panel/60 px-3 py-1.5 text-start text-[12px] font-medium hover:bg-hover">
        {open ? <ChevronDown size={13} className="text-subtle" /> : <ChevronRight size={13} className="text-subtle" />}
        <Icon size={13} className="text-muted" />
        <span>{t(`cat_${id}`)}</span>
        <span className="rounded-full bg-hover px-1.5 text-[10.5px] text-muted">{files.length}</span>
        <span className="ms-auto font-normal">{text.length ? <Lines {...sum} /> : bytes ? <span className="text-[11px] text-subtle">{kb(bytes)}</span> : null}</span>
      </button>
      {open && <Paged items={files} size={20}>{(f) => <Row key={f.path} f={f} ops={ops[f.path]} open={openSet.has(f.path)} onToggle={() => toggle(f.path)} live={live} />}</Paged>}
    </div>
  );
}

// Review card: every file the task added, changed or deleted, by tools or by commands/scripts, grouped by type
// (code, documents, images...). The same card shows the files of a running task, updated with every operation, and
// the final review. Line counts add up every operation of the task, the same numbers its steps show (written +597,
// edited +2 −2 twice: +601 −4); changes made by commands use the net diff. Each file is an accordion; "Open all
// diffs" opens them all in place, with a search; a file's writes and edits are tabs above its one piece of code.
function ChangesCard({ changes, steps, live = false }) {
  const t = useT();
  const files = changes.files;
  const many = files.length > 8;
  const [open, setOpen] = useKeptOpen(steps?.[0]?.id ? `changes:${steps[0].id}` : "", live || files.length <= 12);
  const [openSet, setOpenSet] = useState(() => new Set());
  const [review, setReview] = useState(false);
  const [query, setQuery] = useState("");
  const ops = useMemo(() => opsByFile(steps), [steps]);
  const byCommand = files.filter((f) => f.source === "command").length;
  const totals = useMemo(() => files.filter((f) => !f.binary).reduce((a, f) => {
    const c = fileCounts(f, ops[f.path]);
    return { added: a.added + c.added, removed: a.removed + c.removed };
  }, { added: 0, removed: 0 }), [files, ops]);
  const shown = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return files;
    return files.filter((f) => f.path.toLowerCase().includes(q) || (f.diff || "").toLowerCase().includes(q)
      || (ops[f.path] || []).some((o) => (o.diff || "").toLowerCase().includes(q)));
  }, [files, ops, query]);
  const groups = useMemo(() => {
    const by = {};
    for (const f of shown) (by[fileCategory(f.path)] ||= []).push(f);
    return GROUPS.filter(([id]) => by[id]?.length).map(([id, Icon]) => [id, Icon, by[id]]);
  }, [shown]);
  // One file at a time, so the list stays a list; in the review of all differences each one is folded by itself.
  // The clicked row keeps its place although the one above it closes; it moves up only as far as its code needs.
  const box = useRef(null), held = useRef(null);
  const rowOf = (p) => [...(box.current?.querySelectorAll("[data-file]") || [])].find((el) => el.dataset.file === p);
  useLayoutEffect(() => {
    const h = held.current, el = h && rowOf(h.p);
    held.current = null;
    if (!el) return;
    box.current.scrollTop += el.getBoundingClientRect().top - h.top;
    if (!openSet.has(h.p)) return;
    const a = box.current.getBoundingClientRect(), b = el.getBoundingClientRect();
    if (b.bottom > a.bottom) box.current.scrollTop += Math.min(b.bottom - a.bottom, b.top - a.top);
  }, [openSet]);
  const toggle = (p) => { const el = rowOf(p); held.current = el ? { p, top: el.getBoundingClientRect().top } : null; setOpenSet((s) => { const n = new Set(review ? s : []); s.has(p) ? n.delete(p) : n.add(p); return n; }); };
  const openAll = () => {
    if (review) { setReview(false); setOpenSet(new Set()); return; }
    setReview(true); setOpen(true);
    setOpenSet(new Set(files.filter((f) => !f.binary).map((f) => f.path)));
  };
  return (
    <div data-changes className="my-2 overflow-hidden rounded-2xl border border-line bg-elev">
      <div className="flex items-center gap-2 px-3 py-2">
        <button onClick={() => setOpen(!open)} className="flex min-w-0 flex-1 items-center gap-1.5 text-start text-[13px] font-medium">
          {open ? <ChevronDown size={14} className="text-subtle" /> : <ChevronRight size={14} className="text-subtle" />}
          <GitCompareArrows size={15} className="text-accent" />
          {t(live ? "changes_live" : "changes_title", { n: files.length + (changes.more || 0) })}
          <span className="text-[11.5px] font-normal"><Lines {...totals} /></span>
          {live && <span className="flex items-center gap-1 rounded-full bg-accent-soft px-1.5 py-px text-[10.5px] font-medium text-accent"><span className="h-1.5 w-1.5 animate-pulse rounded-full bg-accent" /><span className="max-sm:hidden">{t("diffs_live")}</span></span>}
          {byCommand > 0 && <span className="hidden truncate text-[11.5px] font-normal text-subtle sm:inline">· {t("changes_by_commands", { n: byCommand })}</span>}
        </button>
        {!open && groups.length > 1 && (
          <span className="hidden shrink-0 gap-1 md:flex">
            {groups.map(([id, Icon, list]) => (
              <span key={id} className="flex items-center gap-1 rounded-md bg-hover px-1.5 py-px text-[10.5px] text-muted"><Icon size={11} />{list.length}</span>
            ))}
          </span>
        )}
        {files.some((f) => !f.binary) && (
          <button onClick={openAll} className="shrink-0 rounded-lg px-2 py-0.5 text-[11.5px] text-accent hover:bg-hover">{t(review ? "changes_collapse" : "changes_expand")}</button>
        )}
      </div>
      {open && review && (
        <div className="flex flex-wrap items-center gap-2 border-t border-line bg-panel/40 px-3 py-1.5">
          <label className="flex min-w-[180px] flex-1 items-center gap-1.5 rounded-lg border border-line bg-elev px-2 py-1 text-[12px] focus-within:border-accent">
            <Search size={13} className="shrink-0 text-subtle" />
            <input value={query} onChange={(e) => setQuery(e.target.value)} placeholder={t("diffs_search")}
              className="min-w-0 flex-1 bg-transparent outline-none placeholder:text-subtle" />
            {query && <button onClick={() => setQuery("")} className="text-subtle hover:text-fg"><X size={12} /></button>}
          </label>
          {query && <span className="text-[11px] text-subtle">{t("diffs_found", { n: shown.length })}</span>}
        </div>
      )}
      {open && (
        <div ref={box} className={`${review ? "max-h-[75vh]" : "max-h-[420px]"} overflow-y-auto border-t border-line`}>
          {groups.length > 1 || many
            ? groups.map(([id, Icon, list]) => <Group key={`${id}-${review}`} id={id} Icon={Icon} files={list} ops={ops} openSet={openSet} toggle={toggle} live={live} start={live || review || !many || list.length <= 4} />)
            : <Paged items={shown} size={20}>{(f) => <Row key={f.path} f={f} ops={ops[f.path]} open={openSet.has(f.path)} onToggle={() => toggle(f.path)} live={live} />}</Paged>}
          {!shown.length && <div className="px-3 py-3 text-[12px] text-subtle">{t("diffs_none")}</div>}
          {(changes.more > 0 || changes.partial) && (
            <div className="border-t border-line px-3 py-1.5 text-[11.5px] text-subtle">
              {changes.more > 0 && t("changes_more", { n: changes.more })} {changes.partial && t("changes_partial")}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default memo(ChangesCard);
