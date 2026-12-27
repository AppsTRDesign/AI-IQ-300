import { Paged } from "./Pager";
import { thumbProps } from "../lib/thumb";
import { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowDown, ArrowUpDown, Bot, Check as CheckIcon, ChevronLeft, ChevronRight, Download, Eye, FilePlus2, Folder, FolderOpen, FolderPlus, FolderSearch, HardDrive, History, LayoutGrid, List, ListChecks, Loader2,
  MoreHorizontal, PanelLeft, Pencil, Plus, RefreshCw, Search, SquareArrowOutUpRight, Trash2, Upload, X,
  Maximize2, Globe, Play,
} from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { CATEGORIES, docKind, fileCategory, fileType, formatSize, isAudio, isImage, isTextFile, isVideo, isWebPage } from "../lib/fileTypes";
import { DocBody } from "./DocPreview";
import { ContextMenu, MenuItem, MenuSep, Modal } from "./ui";
import CodeBlock from "./CodeBlock";
import RevealButton, { canReveal, reveal } from "./Reveal";

const fmtDate = (s) => new Date(s * 1000).toLocaleString([], { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit" });

function Icon({ item, size = 16 }) {
  if (item.dir) return <Folder size={size} className="shrink-0 text-accent" fill="currentColor" fillOpacity={0.15} />;
  const ft = fileType(item.name);
  const I = ft.icon;
  return <I size={size} className="shrink-0" style={{ color: ft.color }} />;
}

// Left tree: folders only, children loaded lazily on expand.
const TreeNode = memo(function TreeNode({ path, name, depth, cwd, open, toggle, go, kids, onMenu }) {
  const isOpen = open.has(path);
  const children = kids[path];
  return (
    <div>
      <div onClick={() => go(path)} onContextMenu={(e) => onMenu(e, { path, name, dir: true, root: depth === 0 })} style={{ paddingInlineStart: 8 + depth * 14 }}
        className={`group flex h-7 cursor-pointer items-center gap-1 rounded-lg pe-2 text-[13px] ${cwd === path ? "bg-active font-medium" : "hover:bg-hover"}`}>
        <button onClick={(e) => { e.stopPropagation(); toggle(path); }} className="rounded p-0.5 text-subtle hover:text-fg">
          <ChevronRight size={13} className={`transition ${isOpen ? "rotate-90" : ""}`} />
        </button>
        {depth === 0 ? <HardDrive size={15} className="shrink-0 text-muted" /> : isOpen ? <FolderOpen size={15} className="shrink-0 text-accent" /> : <Folder size={15} className="shrink-0 text-accent" />}
        <span className="truncate">{name}</span>
      </div>
      {isOpen && (children ? children.map((c) => (
        <TreeNode key={c.path} path={c.path} name={c.name} depth={depth + 1} cwd={cwd} open={open} toggle={toggle} go={go} kids={kids} onMenu={onMenu} />
      )) : <div style={{ paddingInlineStart: 30 + depth * 14 }} className="py-1"><Loader2 size={12} className="animate-spin text-subtle" /></div>)}
    </div>
  );
});

// What a file is, large: a side column on wide screens, the whole screen on a phone.
function Preview({ item, onClose, onMenu }) {
  const t = useT();
  const st = useStore.getState();
  const [text, setText] = useState(null); // false: it could not be read
  const cat = fileCategory(item.name);
  const raw = st.fileApi(`/fs/raw?path=${encodeURIComponent(item.path)}`);
  useEffect(() => {
    let live = true; // the answer of the file chosen before can come last
    setText(null);
    if (isTextFile(item.name) && item.size < 400_000) {
      api.get(st.fileApi(`/file?path=${encodeURIComponent(item.path)}`)).then((r) => live && setText(r.content)).catch(() => live && setText(false));
    }
    return () => { live = false; };
  }, [item.path, item.mtime]);
  return (
    <aside className="fade-in flex min-h-0 w-full flex-col border-line bg-panel pt-[env(safe-area-inset-top)] md:max-w-md md:border-s lg:w-[380px]">
      <div className="flex items-center gap-2 border-b border-line px-3 py-2 md:px-4 md:py-3">
        <button onClick={onClose} aria-label={t("back")} className="grid h-10 w-9 place-items-center rounded-lg text-muted hover:bg-hover md:hidden"><ChevronLeft size={21} className="rtl:rotate-180" /></button>
        <Icon item={item} size={18} />
        <span className="min-w-0 flex-1 truncate text-[13px] font-semibold">{item.name}</span>
        <button onClick={onMenu} title={t("files_more")} aria-label={t("files_more")} className="grid h-10 w-10 place-items-center rounded-lg text-muted hover:bg-hover md:h-7 md:w-7"><MoreHorizontal size={17} /></button>
        <button onClick={onClose} aria-label={t("close")} className="hidden rounded-lg p-1 text-subtle hover:bg-hover md:block"><X size={16} /></button>
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto p-4">
        {cat === "image" && <button onClick={() => st.viewImages([item.path])} className="block w-full"><img src={raw} alt={item.name} className="mx-auto max-h-[58dvh] cursor-zoom-in md:max-h-72 rounded-xl border border-line bg-bg object-contain" /></button>}
        {isVideo(item.name) && <button onClick={() => st.playMedia(item.path)} className="group relative block w-full overflow-hidden rounded-xl border border-line bg-black"><video src={raw + "#t=0.5"} preload="metadata" muted className="pointer-events-none w-full" /><span className="absolute inset-0 grid place-items-center"><span className="grid h-12 w-12 place-items-center rounded-full bg-black/60 text-white ring-1 ring-white/20 transition group-hover:scale-110 group-hover:bg-accent"><Play size={20} fill="currentColor" className="ms-0.5" /></span></span></button>}
        {isAudio(item.name) && <audio src={raw} controls preload="metadata" className="w-full" />}
        {docKind(item.name) && <div className="h-[58dvh] md:h-80"><DocBody key={`${item.path}:${item.mtime}`} path={item.path} /></div>}
        {text && <CodeBlock code={text.length > 60000 ? text.slice(0, 60000) + "\n…" : text} language={item.ext} path={item.path} />}
        {text === "" && <div className="text-xs text-subtle">{t("empty_file")}</div>}
        {text === false && <div className="text-xs text-danger">{t("load_failed")}</div>}
        <dl className="mt-4 grid grid-cols-[90px_1fr] gap-y-1.5 text-xs">
          <dt className="text-subtle">{t("type")}</dt><dd>{fileType(item.name).label} · {t(`cat_${cat}`)}</dd>
          <dt className="text-subtle">{t("size")}</dt><dd>{formatSize(item.size)}</dd>
          <dt className="text-subtle">{t("modified")}</dt><dd>{fmtDate(item.mtime)}</dd>
          <dt className="text-subtle">{t("path")}</dt><dd className="break-all font-mono">{item.path}</dd>
        </dl>
      </div>
      <div className="flex flex-wrap gap-2 border-t border-line p-3 pb-[max(.75rem,env(safe-area-inset-bottom))] [&>*]:min-h-11 md:[&>*]:min-h-0">
        {isImage(item.name) && <button onClick={() => st.viewImages([item.path])} className="flex min-w-[140px] flex-1 items-center justify-center gap-1.5 whitespace-nowrap rounded-xl bg-accent px-3 py-2 text-[13px] font-medium text-accent-fg hover:opacity-90"><Maximize2 size={14} className="shrink-0" /> <span className="truncate">{t("view_image")}</span></button>}
        {(isVideo(item.name) || isAudio(item.name)) && <button onClick={() => st.playMedia(item.path)} className="flex min-w-[140px] flex-1 items-center justify-center gap-1.5 whitespace-nowrap rounded-xl bg-accent px-3 py-2 text-[13px] font-medium text-accent-fg hover:opacity-90"><Play size={14} className="shrink-0" /> <span className="truncate">{t("media_play")}</span></button>}
        {isWebPage(item.name) && <button onClick={() => st.browse({ path: item.path })} className="flex min-w-[140px] flex-1 items-center justify-center gap-1.5 whitespace-nowrap rounded-xl bg-accent px-3 py-2 text-[13px] font-medium text-accent-fg hover:opacity-90"><Globe size={14} className="shrink-0" /> <span className="truncate">{t("open_browser")}</span></button>}
        {docKind(item.name) && <button onClick={() => st.previewFile(item.path, item.size)} className="flex min-w-[140px] flex-1 items-center justify-center gap-1.5 whitespace-nowrap rounded-xl bg-accent px-3 py-2 text-[13px] font-medium text-accent-fg hover:opacity-90"><Maximize2 size={14} className="shrink-0" /> <span className="truncate">{t("preview")}</span></button>}
        {isTextFile(item.name) && <button onClick={() => st.openFile(item.path, true)} className="flex min-w-[140px] flex-1 items-center justify-center gap-1.5 whitespace-nowrap rounded-xl bg-accent px-3 py-2 text-[13px] font-medium text-accent-fg hover:opacity-90"><SquareArrowOutUpRight size={14} className="shrink-0" /> <span className="truncate">{t("open_editor")}</span></button>}
        <a href={raw + "&download=true"} className="flex min-w-[140px] flex-1 items-center justify-center gap-1.5 whitespace-nowrap rounded-xl border border-line px-3 py-2 text-[13px] font-medium hover:bg-hover"><Download size={14} className="shrink-0" /> <span className="truncate">{t("download")}</span></a>
        <RevealButton path={item.path} className="grid w-11 shrink-0 place-items-center rounded-xl border border-line text-muted hover:bg-hover hover:text-fg" />
      </div>
    </aside>
  );
}

const isPhone = () => matchMedia("(max-width: 767px)").matches;

// A menu at the pointer; on a phone a sheet from the bottom with the file's name on top and finger-sized rows.
function ActionMenu({ menu, onClose, title, children }) {
  useEffect(() => {
    if (!menu.sheet) return undefined;
    const k = (e) => e.key === "Escape" && onClose();
    addEventListener("keydown", k);
    return () => removeEventListener("keydown", k);
  }, []);
  if (!menu.sheet) return <ContextMenu x={menu.x} y={menu.y} onClose={onClose}>{children}</ContextMenu>;
  return (
    <div className="fixed inset-0 z-50 flex items-end bg-black/40" onClick={onClose}>
      <div className="fade-in max-h-[80dvh] w-full overflow-y-auto rounded-t-3xl border-t border-line bg-elev px-3 pb-[max(1rem,env(safe-area-inset-bottom))] pt-2 [&_button]:py-3 [&_button]:text-[15px]">
        <div className="mx-auto mb-2 h-1 w-10 rounded-full bg-active" />
        {title && <div className="flex items-center gap-2.5 border-b border-line px-2.5 pb-3 pt-1 text-[14px] font-semibold">{title}</div>}
        <div className="pt-1">{children}</div>
      </div>
    </div>
  );
}

const dayTime = (s) => {
  const d = new Date(s * 1000), same = d.toDateString() === new Date().toDateString();
  return d.toLocaleString([], same ? { hour: "2-digit", minute: "2-digit" } : { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
};

// Files > AI programs: every MCP program's conversations as cards, and what was made before there were folders.
function Programs({ data, go, onMenu, onOpenLoose, q, marks, mark, setAll, hold, tap }) {
  const t = useT();
  const box = (f) => <span className={marks.size ? "block" : "hidden @md:block @md:opacity-0 @md:group-hover:opacity-100 [@media(hover:none)]:@md:opacity-100"}><Check on={marks.has(f.path)} label={t("select")} onClick={() => mark(f)} /></span>;
  // the whole section at once: the conversations of one program, or the files outside a conversation
  const all = (list) => {
    const on = list.every((f) => marks.has(f.path));
    return <button onClick={() => setAll(list, !on)} className="ms-auto shrink-0 rounded-lg px-2 py-1 text-[12px] font-normal text-muted hover:bg-hover hover:text-fg">{t(on ? "select_none" : "select_all")}</button>;
  };
  const look = (on) => (on ? "border-accent bg-accent-soft" : "border-line bg-elev hover:border-accent/40 hover:bg-hover");
  const hit = (n) => !q || n.toLowerCase().includes(q.toLowerCase());
  const services = data.services.map((s) => ({ ...s, folders: s.folders.filter((f) => hit(f.name) || hit(s.name)) })).filter((s) => s.folders.length || (!q && s.name));
  const loose = data.loose.filter((f) => hit(f.name));
  if (!services.length && !loose.length) {
    return <Empty title={t(q ? "no_results" : "files_mcp_empty")} text={q ? "" : t("files_mcp_empty_desc")} />;
  }
  return (
    <div className="space-y-6 p-3 pb-20 @lg:p-4">
      {services.map((s) => (
        <section key={s.name}>
          <h3 className="mb-2 flex items-center gap-2 px-1 text-[13px] font-semibold">
            <span className="grid h-7 w-7 place-items-center rounded-lg bg-accent-soft text-accent"><Bot size={15} /></span>
            <span className="truncate">{s.name}</span><span className="text-[12px] font-normal text-subtle">{t("files_chats_n", { n: s.folders.length })}</span>
            {s.folders.length > 0 && all(s.folders)}
          </h3>
          <div className="grid gap-2 @lg:grid-cols-2 @4xl:grid-cols-3">
            {s.folders.map((f) => (
              <div key={f.path} role="button" tabIndex={0} onClick={(e) => tap(e, f, () => go(f.path))} onKeyDown={(e) => e.key === "Enter" && go(f.path)} onContextMenu={(e) => onMenu(e, { ...f, dir: true })} {...hold(f)}
                className={`group flex cursor-pointer select-none items-center gap-3 rounded-2xl border px-3 py-2.5 outline-none transition [-webkit-touch-callout:none] focus-visible:ring-2 focus-visible:ring-accent/40 ${look(marks.has(f.path))}`}>
                {box(f)}
                <Folder size={26} className="shrink-0 text-accent" fill="currentColor" fillOpacity={0.15} />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-[13.5px] font-medium">{f.name}</div>
                  <div className="truncate text-[12px] text-muted">{t("files_n", { n: f.files })} · <bdi dir="ltr">{formatSize(f.size)}</bdi> · <bdi>{dayTime(f.mtime)}</bdi></div>
                </div>
                <More onClick={(e) => onMenu(e, { ...f, dir: true })} />
              </div>
            ))}
          </div>
        </section>
      ))}
      {loose.length > 0 && (
        <section>
          <h3 className="flex items-center px-1 text-[13px] font-semibold">{t("files_loose")}{all(loose)}</h3>
          <p className="mb-2 max-w-[70ch] px-1 text-[12px] leading-snug text-muted">{t("files_loose_desc")}</p>
          <div className="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-elev">
            {loose.map((f) => (
              <div key={f.path} onClick={(e) => tap(e, f, () => (f.dir ? go(f.path) : onOpenLoose(f)))} onContextMenu={(e) => onMenu(e, f)} {...hold(f)} className={`group flex cursor-pointer select-none items-center gap-3 px-3 py-2 [-webkit-touch-callout:none] ${marks.has(f.path) ? "bg-accent-soft" : "hover:bg-hover"}`}>
                {box(f)}
                <Icon item={f} size={18} />
                <span className="min-w-0 flex-1 truncate text-[13.5px]">{f.name}</span>
                <span className="shrink-0 text-[12px] text-muted">{f.dir ? t("files_n", { n: f.files }) : formatSize(f.size)}<span className="hidden @md:inline"> · {dayTime(f.mtime)}</span></span>
                <More onClick={(e) => onMenu(e, f)} />
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

const More = ({ onClick }) => {
  const t = useT();
  return (
    <button title={t("files_more")} aria-label={t("files_more")} onClick={(e) => { e.stopPropagation(); onClick(e); }}
      className="-me-1 grid h-9 w-9 shrink-0 place-items-center rounded-lg text-muted hover:bg-active hover:text-fg md:h-7 md:w-7 md:opacity-0 md:focus-visible:opacity-100 md:group-hover:opacity-100 [@media(hover:none)]:!opacity-100"><MoreHorizontal size={17} /></button>
  );
};

const Empty = ({ title, text, children }) => (
  <div className="flex flex-col items-center justify-center gap-2.5 px-6 py-16 text-center">
    <span className="grid h-14 w-14 place-items-center rounded-2xl bg-hover text-subtle"><FolderOpen size={26} /></span>
    <div className="text-[14px] font-semibold">{title}</div>
    {text && <div className="max-w-md text-[12.5px] leading-relaxed text-muted">{text}</div>}
    {children}
  </div>
);

const Check = ({ on, label, onClick }) => (
  <span role="checkbox" aria-checked={on} aria-label={label} tabIndex={0} onClick={(e) => { e.stopPropagation(); onClick(e); }}
    onKeyDown={(e) => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); e.stopPropagation(); onClick(e); } }}
    className={`grid h-5 w-5 shrink-0 cursor-pointer place-items-center rounded-md border ${on ? "border-accent bg-accent text-accent-fg" : "border-subtle/60 bg-bg"}`}>{on && <CheckIcon size={13} strokeWidth={3} />}</span>
);

const SORTS = { name: (a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }), modified: (a, b) => b.mtime - a.mtime,
  size: (a, b) => b.size - a.size, type: (a, b) => (a.ext || "").localeCompare(b.ext || "") || a.name.localeCompare(b.name) };

// The file manager: the chat's working folder (project folder, or chat/<id>/ without a project) and the folders of the
// AI programs connected over MCP. A tap opens, the checkbox or a long press selects, "..." holds everything else.
export default function FilesView() {
  const t = useT();
  const scope = useStore((x) => x.fileScope);
  const mcp = scope === "mcp";
  const scopeKey = useStore((x) => (x.fileScope === "mcp" ? "mcp" : `${x.sessionId}|${x.projectId}|${x.scope}`));
  const fsTick = useStore((x) => x.fsTick);
  const chatId = useStore((x) => x.sessionId);
  const chatTitle = useStore((x) => x.sessions.find((s) => s.id === x.sessionId)?.title || "");
  const projectName = useStore((x) => (x.scope === "project" && x.projects.find((p) => p.id === x.projectId)?.name) || "");
  const view = useStore((x) => x.prefs.filesView || "list");
  const sort = useStore((x) => (SORTS[x.prefs.filesSort] ? x.prefs.filesSort : "name"));
  const st = useStore.getState();
  const [cwd, setCwd] = useState("");
  const [data, setData] = useState({ root: "", items: [] });
  const [programs, setPrograms] = useState(null);
  const [kids, setKids] = useState({});
  const [open, setOpen] = useState(new Set([""]));
  const [q, setQ] = useState("");
  const [cat, setCat] = useState("all");
  const [sel, setSel] = useState(null); // the previewed file
  const [marks, setMarks] = useState(new Set()); // selected paths
  const [menu, setMenu] = useState(null);
  const [rename, setRename] = useState(null);
  const [create, setCreate] = useState(null); // "mkdir" | "newfile"
  const [name, setName] = useState("");
  const [tree, setTree] = useState(true);
  const [ask, setAsk] = useState(null); // a name asked in a dialog (the programs page has no rows to edit)
  const [find, setFind] = useState(false); // the search row on a phone
  const [hist, setHist] = useState(null);
  const [drag, setDrag] = useState(false);
  const [loading, setLoading] = useState(true); // true until the first listing: never flash "folder is empty"
  const fileRef = useRef(null);
  const press = useRef(null);
  const home = mcp && !cwd;
  const here = useRef("");
  here.current = cwd;

  const list = useCallback((path) => api.get(st.fileApi(`/fs/list?path=${encodeURIComponent(path)}`)), [scopeKey]);
  const load = useCallback(async (path, quiet = false) => {
    if (!quiet) setLoading(true);
    const asked = useStore.getState().fileScope;
    try {
      if (asked === "mcp" && !path) { const p = await api.get("/api/mcp-files"); if (useStore.getState().fileScope !== asked) return;
        const there = new Set([...p.services.flatMap((s) => s.folders), ...p.loose].map((f) => f.path));
        setPrograms(p); setMarks((m) => (m.size ? new Set([...m].filter((x) => there.has(x))) : m)); setSel((s) => (s && there.has(s.path) ? s : null)); setLoading(false); return;
      }
      const r = await list(path);
      if (useStore.getState().fileScope !== asked || here.current !== path) return; // switched meanwhile
      if (!r.pending && (r.path || "") !== path) { // this folder is gone (deleted here, in another window or in Windows): up to the one that is left
        const gone = r.path ? `${r.path}/${path.slice(r.path.length + 1).split("/")[0]}` : path.split("/")[0];
        setKids((k) => Object.fromEntries(Object.entries(k).filter(([p]) => p !== gone && !p.startsWith(`${gone}/`))));
        setOpen((o) => new Set([...o].filter((p) => p !== gone && !p.startsWith(`${gone}/`))));
        st.notify(t("files_folder_gone", { name: gone.split("/").pop() }), "info");
        go(r.path || ""); return;
      }
      setData(r);
      setKids((k) => ({ ...k, [path]: r.items.filter((i) => i.dir) }));
      setSel((s) => (s ? r.items.find((i) => i.path === s.path) || null : null));
      setMarks((m) => (m.size ? new Set(r.items.filter((i) => m.has(i.path)).map((i) => i.path)) : m));
    } catch (e) { if (!quiet) { st.notify(t("load_failed"), "error", e.message); setData((d) => ({ ...d, items: [] })); } }
    setLoading(false);
  }, [list]);

  useEffect(() => { setCwd(""); setKids({}); setOpen(new Set([""])); setSel(null); setMarks(new Set()); setData({ root: "", items: [] }); setLoading(true); }, [scopeKey]);
  useEffect(() => { load(cwd); }, [cwd, load]);
  useEffect(() => { if (fsTick) { load(cwd, true); fresh(); } }, [fsTick]); // an agent, a program or another window changed files
  useEffect(() => { // live view while visible: what was added or deleted outside the app within a second, sizes every 4 s
    let last = null, n = 0, busy = false;
    const i = setInterval(async () => {
      if (document.hidden || busy) return;
      busy = true;
      try {
        const { stamp } = await api.get(st.fileApi(`/fs/stamp?path=${encodeURIComponent(cwd)}`));
        const moved = last !== null && stamp !== last;
        last = stamp; n += 1;
        if (moved || n % 4 === 0) await load(cwd, true);
        if (moved) fresh();
      } catch { if (++n % 4 === 0) await load(cwd, true); } finally { busy = false; }
    }, 1000);
    return () => clearInterval(i);
  }, [cwd, load]);

  // the folders open in the tree, read again
  const tree_ = useRef(null);
  tree_.current = open;
  const fresh = () => [...tree_.current].slice(0, 40).forEach((p) => {
    if (p !== here.current && !(mcp && !p)) list(p).then((r) => (r.path || "") === p && setKids((k) => ({ ...k, [p]: r.items.filter((i) => i.dir) }))).catch(() => {});
  });

  const toggle = useCallback(async (path) => {
    setOpen((o) => { const n = new Set(o); n.has(path) ? n.delete(path) : n.add(path); return n; });
    try { const r = await list(path); setKids((k) => ({ ...k, [path]: r.items.filter((i) => i.dir) })); } catch { /* the row stays closed */ }
  }, [list]);
  const go = useCallback((path) => {
    setCwd(path); setSel(null); setMarks(new Set()); setCat("all"); setQ("");
    const parts = path.split("/").filter(Boolean);
    setOpen((o) => new Set([...o, "", ...parts.map((_, i) => parts.slice(0, i + 1).join("/"))]));
  }, []);
  const filesGo = useStore((x) => x.filesGo); // a folder link of an answer (finding 1420): after the scope's reset above
  useEffect(() => { if (filesGo != null) { go(filesGo); useStore.setState({ filesGo: null }); } }, [filesGo, scopeKey, go]);

  useEffect(() => { // the tree's open folders above this one (a jump into a deep folder never listed them)
    if (cwd) open.forEach((p) => { if (!kids[p]) list(p).then((r) => setKids((k) => ({ ...k, [p]: r.items.filter((i) => i.dir) }))).catch(() => {}); });
  }, [open, cwd]);

  const items = useMemo(() => data.items.filter((i) =>
    (!q || i.name.toLowerCase().includes(q.toLowerCase())) && (cat === "all" || (!i.dir && fileCategory(i.name) === cat)))
    .sort((a, b) => b.dir - a.dir || SORTS[sort](a, b)), [data.items, q, cat, sort]);
  const counts = useMemo(() => {
    const c = {};
    for (const i of data.items) if (!i.dir) c[fileCategory(i.name)] = (c[fileCategory(i.name)] || 0) + 1;
    return c;
  }, [data.items]);
  const nDirs = data.items.filter((i) => i.dir).length;

  const op = async (body, okText) => {
    try { await api.post(st.fileApi("/fs/op"), body); if (okText) st.notify(okText, "ok"); load(cwd, true); return true; }
    catch (e) { st.notify(t("op_failed"), "error", e.message); return false; }
  };
  const startCreate = (kind, folder = cwd) => { if (folder !== cwd) go(folder); setCreate(kind); setName(""); };
  const doCreate = async () => {
    if (!name.trim()) return setCreate(null);
    if (await op({ op: create, path: cwd, name: name.trim() }, t(create === "mkdir" ? "folder_created" : "file_created", { name: name.trim() }))) { setCreate(null); setName(""); }
  };
  const doRename = async () => {
    const it = rename; setRename(null);
    if (it && name.trim() && name.trim() !== it.name) await op({ op: "rename", path: it.path, name: name.trim() }, t("renamed", { name: name.trim() }));
  };
  const doDelete = async (it) => {
    if (!(await st.confirm({ title: t("delete"), message: t(it.dir ? "confirm_delete_folder" : "confirm_delete_item", { name: it.name }), confirmLabel: t("delete"), danger: true }))) return;
    if (await op({ op: "delete", path: it.path }, t("deleted", { name: it.name })) && sel?.path === it.path) setSel(null);
  };
  const deleteMarked = async () => {
    const paths = [...marks];
    if (!(await st.confirm({ title: t("delete"), message: t("files_delete_many", { n: paths.length }), confirmLabel: t("delete"), danger: true }))) return;
    let ok = 0;
    const failed = []; // one that a program holds open does not stop the others
    for (const path of paths) {
      try { await api.post(st.fileApi("/fs/op"), { op: "delete", path }); ok++; } catch (e) { failed.push(`${path.split("/").pop()}: ${e.message}`); }
    }
    if (failed.length) st.notify(t("op_failed"), "error", failed.slice(0, 6).join("\n"));
    if (ok) st.notify(t("files_deleted_n", { n: ok }), "ok");
    setMarks(new Set());
    load(cwd, true);
  };
  const download = (url) => { const a = document.createElement("a"); a.href = url; a.download = ""; document.body.append(a); a.click(); a.remove(); };
  const downloadItem = (it) => download(it.dir ? st.fileApi(`/fs/zip?path=${encodeURIComponent(it.path)}`) : st.fileApi(`/fs/raw?path=${encodeURIComponent(it.path)}`) + "&download=true");
  const downloadMarked = () => download(st.fileApi(`/fs/zip?${[...marks].map((p) => `path=${encodeURIComponent(p)}`).join("&")}`));
  const upload = async (files) => {
    if (home) return;
    let ok = 0;
    for (const f of files) {
      try { await api.upload(st.fileApi(`/fs/upload?path=${encodeURIComponent(cwd)}`), f); ok++; }
      catch (e) { st.notify(t("upload_failed", { name: f.name }), "error", e.message); }
    }
    if (ok) st.notify(t("uploaded", { n: ok }), "ok");
    load(cwd, true);
  };
  const mark = (it) => setMarks((m) => { const n = new Set(m); n.has(it.path) ? n.delete(it.path) : n.add(it.path); return n; });
  const openItem = (it) => (it.dir ? go(it.path) : setSel(it));
  const tap = (e, it, go_) => {
    e.stopPropagation();
    if (press.current?.done) { press.current = null; return; } // the end of a long press
    if (marks.size || e.ctrlKey || e.metaKey) mark(it); else if (go_) go_(); else openItem(it);
  };
  const setAll = (list_, on) => setMarks((m) => { const n = new Set(m); list_.forEach((f) => (on ? n.add(f.path) : n.delete(f.path))); return n; });
  const everything = () => (home ? [...(programs?.services || []).flatMap((s) => s.folders), ...(programs?.loose || [])].filter((f) => !q || f.name.toLowerCase().includes(q.toLowerCase())) : items);
  // A finger held on a row selects it (the menu a phone would open instead is on the row's "..." button).
  const hold = (it) => ({
    onTouchStart: () => { const p = { done: false }; p.timer = setTimeout(() => { p.done = true; navigator.vibrate?.(15); mark(it); }, 450); press.current = p; },
    onTouchMove: () => clearTimeout(press.current?.timer),
    onTouchEnd: () => { clearTimeout(press.current?.timer); if (!press.current?.done) press.current = null; },
  });
  // Double click: each kind opens in its own viewer (image viewer, media player, document preview, editor).
  const launch = (it) => (it.dir ? go(it.path) : useStore.getState().openFile(it.path).catch(() => setSel(it)));
  const showHistory = async () => {
    try { setHist(await api.get(st.fileApi("/history"))); } catch { setHist([]); }
  };
  const rollback = async (sha) => {
    if (!(await st.confirm({ title: t("rollback"), message: t("confirm_rollback", { sha }), confirmLabel: t("rollback") }))) return;
    try { await api.post(st.fileApi(`/rollback/${sha}`)); st.notify(t("rolled_back", { sha }), "ok"); load(cwd); showHistory(); }
    catch (e) { st.notify(t("rollback_failed"), "error", e.message); }
  };

  const pending = !mcp && data.pending;
  const crumbs = cwd ? cwd.split("/") : [];
  // a chat's own folder (chat/<id>) is shown with the chat's title instead of its id
  const rootParts = data.root.split(/[\\/]/).filter(Boolean);
  const ownChat = rootParts[rootParts.length - 1] === chatId && rootParts[rootParts.length - 2] === "chat";
  const folderName = (ownChat && chatTitle) || rootParts[rootParts.length - 1] || t("files_scope_chat");
  const rootName = mcp ? t("files_scope_mcp") : folderName;
  const hereName = mcp || pending ? projectName || chatTitle || t("files_scope_chat") : folderName;
  const ctx = useCallback((e, it, kind) => {
    e.preventDefault(); e.stopPropagation();
    if (press.current) { if (press.current.done || e.type === "contextmenu") return; }
    const r = e.type === "click" ? e.currentTarget.getBoundingClientRect() : null;
    setMenu({ x: r ? r.right - 240 : e.clientX, y: r ? r.bottom + 4 : e.clientY, it, kind, sheet: isPhone() });
  }, []);
  const tool = "grid h-10 w-10 shrink-0 place-items-center rounded-xl text-muted hover:bg-hover hover:text-fg md:h-8 md:w-8 md:rounded-lg";
  const marked = items.filter((i) => marks.has(i.path));

  return (
    <div className="flex min-h-0 flex-1">
      {tree && !home && !pending && (
        <div className={`hidden w-60 shrink-0 flex-col border-e border-line bg-panel ${sel ? "2xl:flex" : "lg:flex"}`}>
          <div className="px-3 pb-1 pt-3 text-[11px] font-semibold uppercase tracking-wider text-subtle">{t("folders")}</div>
          <div className="min-h-0 flex-1 overflow-y-auto px-1.5 pb-3">
            <TreeNode path="" name={rootName} depth={0} cwd={cwd} open={open} toggle={toggle} go={go} kids={kids} onMenu={ctx} />
          </div>
        </div>
      )}
      <div className="@container relative flex min-w-0 flex-1 flex-col"
        onDragOver={(e) => { if (!home && !pending) { e.preventDefault(); setDrag(true); } }} onDragLeave={() => setDrag(false)}
        onDrop={(e) => { e.preventDefault(); setDrag(false); upload([...e.dataTransfer.files]); }}>

        {/* where: this chat or project | the programs connected over MCP */}
        <div className="flex items-center gap-2 px-3 pb-2 pt-1">
          <div role="tablist" className="flex min-w-0 flex-1 gap-1 rounded-xl bg-hover p-1 @lg:flex-none">
            {[["", FolderOpen, hereName], ["mcp", Bot, t("files_scope_mcp")]].map(([id, I, label]) => (
              <button key={id} role="tab" aria-selected={(scope || "") === id} onClick={() => useStore.setState({ fileScope: id })} title={label}
                className={`flex min-w-0 flex-1 items-center justify-center gap-1.5 rounded-lg px-3 py-1.5 text-[13px] @lg:max-w-60 @lg:flex-none ${(scope || "") === id ? "bg-elev font-medium shadow-sm" : "text-muted hover:text-fg"}`}>
                <I size={14} className="shrink-0" /><span className="truncate">{label}</span></button>
            ))}
          </div>
          <div className="hidden flex-1 @lg:block" />
          {!pending && <button className={`${tool} md:hidden ${find ? "bg-hover text-fg" : ""}`} title={t("search_files")} aria-label={t("search_files")} onClick={() => { setFind(!find); setQ(""); }}><Search size={17} /></button>}
        </div>

        {pending ? (
          <div className="min-h-0 flex-1 overflow-y-auto">
            <Empty title={t("chat_folder_pending")} text={t("chat_folder_pending_desc")}>
              <button onClick={() => useStore.setState({ fileScope: "mcp" })} className="mt-1 inline-flex items-center gap-1.5 rounded-xl border border-line px-3 py-2 text-[13px] font-medium hover:bg-hover"><Bot size={14} />{t("files_go_mcp")}</button>
            </Empty>
          </div>
        ) : (<>
          <div className="flex items-center gap-0.5 border-b border-line px-2 pb-1.5">
            {!home && <button onClick={() => setTree(!tree)} title={t("folders")} aria-label={t("folders")} className={`${tool} !hidden lg:!grid`}><PanelLeft size={16} /></button>}
            {cwd && <button onClick={() => go(crumbs.slice(0, -1).join("/"))} title={t("back")} aria-label={t("back")} className={`${tool} lg:!hidden`}><ChevronLeft size={19} className="rtl:rotate-180" /></button>}
            <Crumbs root={rootName} parts={crumbs} go={go} />
            {!home && <>
              <button className="hidden items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[13px] hover:bg-hover @3xl:flex" onClick={() => startCreate("newfile")}><FilePlus2 size={15} />{t("new_file")}</button>
              <button className="hidden items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-[13px] hover:bg-hover @3xl:flex" onClick={() => startCreate("mkdir")}><FolderPlus size={15} />{t("new_folder")}</button>
              <button className="hidden items-center gap-1.5 rounded-lg bg-accent px-3 py-1.5 text-[13px] font-medium text-accent-fg hover:opacity-90 @3xl:flex" onClick={() => fileRef.current.click()}><Upload size={15} />{t("upload")}</button>
              <button className={`${tool} @3xl:!hidden`} title={t("files_add")} aria-label={t("files_add")} onClick={(e) => ctx(e, null, "add")}><Plus size={19} /></button>
              <button className={tool} title={t("files_more")} aria-label={t("files_more")} onClick={(e) => ctx(e, null, "view")}><MoreHorizontal size={18} /></button>
            </>}
            {home && <button className={tool} onClick={() => load(cwd)} title={t("refresh")} aria-label={t("refresh")}><RefreshCw size={16} className={loading ? "animate-spin" : ""} /></button>}
            <input ref={fileRef} type="file" multiple hidden onChange={(e) => { upload([...e.target.files]); e.target.value = ""; }} />
          </div>

          <div className={`flex-wrap items-center gap-2 border-b border-line px-3 py-2 ${find || (!home && Object.keys(counts).length > 1) ? "flex" : "hidden md:flex"}`}>
            <div className={`relative w-full @lg:w-60 ${find ? "block" : "hidden md:block"}`}>
              <Search size={14} className="absolute start-3 top-1/2 -translate-y-1/2 text-subtle" />
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("search_files")} autoFocus={find} aria-label={t("search_files")}
                className="w-full rounded-xl border border-line bg-bg py-2 pe-8 ps-9 text-base outline-none focus:border-accent md:py-1.5 md:text-[13px]" />
              {q && <button aria-label={t("clear")} onClick={() => setQ("")} className="absolute end-1.5 top-1/2 -translate-y-1/2 rounded p-1 text-subtle hover:text-fg"><X size={14} /></button>}
            </div>
            {!home && Object.keys(counts).length > 1 && (
              <div className="scroll-thin flex min-w-0 flex-1 gap-1.5 overflow-x-auto">
                {["all", ...CATEGORIES].filter((c) => c === "all" || counts[c]).map((c) => (
                  <button key={c} onClick={() => setCat(c)} aria-pressed={cat === c}
                    className={`shrink-0 rounded-full px-3 py-1.5 text-xs md:py-1 ${cat === c ? "bg-accent text-accent-fg" : "bg-hover text-muted hover:text-fg"}`}>
                    {t(c === "all" ? "all" : `cat_${c}`)}{c !== "all" && <span className="ms-1 opacity-70">{counts[c]}</span>}
                  </button>
                ))}
              </div>
            )}
            {home && <p className="min-w-0 flex-1 text-[12px] leading-snug text-muted">{t("files_mcp_desc")}</p>}
          </div>

          <div className={`relative min-h-0 flex-1 overflow-y-auto overscroll-contain ${drag ? "bg-accent-soft" : ""}`} onClick={() => setSel(null)} onContextMenu={(e) => !home && ctx(e, null, "all")}>
            {home ? (programs ? <Programs data={programs} go={go} onMenu={ctx} onOpenLoose={setSel} q={q} marks={marks} mark={mark} setAll={setAll} hold={hold} tap={tap} /> : <div className="grid h-40 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>) : <>
              {create && (
                <form className="flex items-center gap-2 border-b border-line bg-panel px-3 py-2" onClick={(e) => e.stopPropagation()} onSubmit={(e) => { e.preventDefault(); doCreate(); }}>
                  {create === "mkdir" ? <FolderPlus size={16} className="shrink-0 text-accent" /> : <FilePlus2 size={16} className="shrink-0 text-accent" />}
                  <input autoFocus value={name} onChange={(e) => setName(e.target.value)} placeholder={t(create === "mkdir" ? "folder_name_ph" : "file_name_ph")}
                    onKeyDown={(e) => e.key === "Escape" && setCreate(null)} autoCapitalize="off" spellCheck={false}
                    className="min-w-0 flex-1 rounded-lg border border-line bg-bg px-2.5 py-1.5 text-base outline-none focus:border-accent md:text-[13px]" />
                  <button type="submit" className="rounded-lg bg-accent px-3 py-2 text-xs font-medium text-accent-fg md:py-1.5">{t("create")}</button>
                  <button type="button" aria-label={t("cancel")} onClick={() => setCreate(null)} className="rounded p-1.5 text-subtle hover:text-fg"><X size={15} /></button>
                </form>
              )}
              {items.length === 0 && !loading && <Empty title={t(q || cat !== "all" ? "no_results" : isPhone() ? "files_empty" : "empty_folder_drop")}>
                {!q && cat === "all" && <button onClick={() => fileRef.current.click()} className="mt-1 inline-flex items-center gap-1.5 rounded-xl bg-accent px-3.5 py-2 text-[13px] font-medium text-accent-fg hover:opacity-90"><Upload size={14} />{t("upload")}</button>}
              </Empty>}
              {items.length > 0 && view === "list" && (
                <div className="pb-20">
                  <div className="sticky top-0 z-[1] hidden items-center gap-3 border-b border-line bg-bg px-4 py-1.5 text-[11.5px] text-subtle @md:flex">
                    <Check on={marked.length === items.length} label={t("select_all")} onClick={() => setMarks(marked.length === items.length ? new Set() : new Set(items.map((i) => i.path)))} />
                    {[["name", "min-w-0 flex-1"], ["type", "hidden w-20 @3xl:block"], ["size", "w-20 text-end"], ["modified", "hidden w-36 ps-3 @2xl:block"]].map(([k, c]) => (
                      <button key={k} onClick={() => st.setPref("filesSort", k)} className={`${c} text-start hover:text-fg ${c.includes("text-end") ? "!text-end" : ""} ${sort === k ? "font-semibold text-fg" : ""}`}>{t(k)}{sort === k && <ArrowDown size={11} className={`ms-1 inline ${k === "name" || k === "type" ? "rotate-180" : ""}`} />}</button>))}
                    <span className="w-7" />
                  </div>
                  <Paged items={items} size={60} reset={`${cwd}|${q}|${cat}`}>{(it) => (
                    <div key={it.path} onClick={(e) => tap(e, it)} onDoubleClick={(e) => { e.stopPropagation(); if (!marks.size) launch(it); }} onContextMenu={(e) => ctx(e, it)} {...hold(it)}
                      className={`group flex min-h-14 cursor-pointer select-none items-center gap-3 border-b border-line/60 px-4 py-1.5 [-webkit-touch-callout:none] md:min-h-0 ${marks.has(it.path) || sel?.path === it.path ? "bg-accent-soft" : "hover:bg-hover"}`}>
                      <span className={marks.size ? "block" : "hidden @md:block @md:opacity-0 @md:group-hover:opacity-100 [@media(hover:none)]:@md:opacity-100"}><Check on={marks.has(it.path)} label={t("select")} onClick={() => mark(it)} /></span>
                      {!it.dir && fileCategory(it.name) === "image"
                        ? <img {...thumbProps(st.fileApi(`/fs/raw?path=${encodeURIComponent(it.path)}`))} alt="" loading="lazy" className="h-9 w-9 shrink-0 rounded-lg border border-line object-cover md:h-6 md:w-6 md:rounded" />
                        : <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-hover md:h-6 md:w-6 md:bg-transparent"><Icon item={it} size={isPhone() ? 20 : 16} /></span>}
                      <div className="min-w-0 flex-1">
                        {rename?.path === it.path ? (
                          <input autoFocus value={name} onChange={(e) => setName(e.target.value)} onClick={(e) => e.stopPropagation()} onBlur={doRename}
                            onKeyDown={(e) => { if (e.key === "Enter") doRename(); if (e.key === "Escape") setRename(null); }}
                            className="w-full rounded-lg border border-accent bg-bg px-2 py-1 text-base outline-none md:text-[13px]" />
                        ) : <div className="truncate text-[14px] md:text-[13px]">{it.name}</div>}
                        <div className="truncate text-[12px] text-muted @md:hidden">{it.dir ? t("folder") : <bdi dir="ltr">{formatSize(it.size)}</bdi>} · <bdi>{dayTime(it.mtime)}</bdi></div>
                      </div>
                      <span className="hidden w-20 text-xs text-muted @3xl:block">{it.dir ? t("folder") : fileType(it.name).label}</span>
                      <span className="hidden w-20 whitespace-nowrap text-end text-xs tabular-nums text-muted @md:block">{it.dir ? "—" : formatSize(it.size)}</span>
                      <span className="hidden w-36 whitespace-nowrap ps-3 text-xs tabular-nums text-muted @2xl:block">{fmtDate(it.mtime)}</span>
                      <More onClick={(e) => ctx(e, it)} />
                    </div>
                  )}</Paged>
                  <div className="px-4 py-3 text-[12px] text-subtle">{t("files_summary", { d: nDirs, f: data.items.length - nDirs })}</div>
                </div>
              )}
              {items.length > 0 && view === "grid" && (
                <div className="grid grid-cols-[repeat(auto-fill,minmax(104px,1fr))] gap-2 p-3 pb-20 @md:grid-cols-[repeat(auto-fill,minmax(140px,1fr))]">
                  <Paged items={items} size={60} reset={`${cwd}|${q}|${cat}`}>{(it) => (
                    <div key={it.path} role="button" tabIndex={0} onClick={(e) => tap(e, it)} onKeyDown={(e) => e.key === "Enter" && tap(e, it)} onDoubleClick={(e) => { e.stopPropagation(); if (!marks.size) launch(it); }} onContextMenu={(e) => ctx(e, it)} {...hold(it)}
                      className={`group relative flex cursor-pointer select-none flex-col gap-2 rounded-2xl border p-2 [-webkit-touch-callout:none] ${marks.has(it.path) || sel?.path === it.path ? "border-accent bg-accent-soft" : "border-line hover:bg-hover"}`}>
                      <div className="grid aspect-[4/3] w-full place-items-center overflow-hidden rounded-xl bg-hover">
                        {!it.dir && fileCategory(it.name) === "image"
                          ? <img {...thumbProps(st.fileApi(`/fs/raw?path=${encodeURIComponent(it.path)}`))} alt="" className="h-full w-full object-cover" loading="lazy" />
                          : <Icon item={it} size={34} />}
                      </div>
                      <div className="min-w-0 px-0.5"><div className="truncate text-[12.5px] font-medium">{it.name}</div><div className="truncate text-[11px] text-muted">{it.dir ? t("folder") : formatSize(it.size)}</div></div>
                      <span className={`absolute start-3 top-3 ${marks.size ? "" : "hidden group-hover:block [@media(hover:none)]:!hidden"}`}><Check on={marks.has(it.path)} label={t("select")} onClick={() => mark(it)} /></span>
                      <span className="absolute end-2 top-2 rounded-lg bg-elev/80 backdrop-blur"><More onClick={(e) => ctx(e, it)} /></span>
                    </div>
                  )}</Paged>
                </div>
              )}
            </>}
          </div>

          {marks.size > 0 && (
            <div className="absolute inset-x-3 bottom-3 z-10 mx-auto flex max-w-xl items-center gap-1 rounded-2xl border border-line bg-elev p-1.5 shadow-xl shadow-black/15">
              <button aria-label={t("select_none")} title={t("select_none")} onClick={() => setMarks(new Set())} className={tool}><X size={17} /></button>
              <span className="min-w-0 flex-1 truncate text-[13px] font-medium">{t("selected_n", { n: marks.size })}</span>
              <button onClick={() => setMarks(new Set(everything().map((i) => i.path)))} title={t("select_all")} aria-label={t("select_all")} className={tool}><ListChecks size={17} /></button>
              <button onClick={downloadMarked} className="flex h-10 items-center gap-1.5 rounded-xl px-3 text-[13px] font-medium hover:bg-hover md:h-8"><Download size={16} /><span className="hidden @md:inline">{t("files_zip")}</span><span className="@md:hidden">Zip</span></button>
              <button onClick={deleteMarked} aria-label={t("delete")} className="flex h-10 items-center gap-1.5 rounded-xl px-3 text-[13px] font-medium text-danger hover:bg-danger/10 md:h-8"><Trash2 size={16} /><span className="hidden @md:inline">{t("delete")}</span></button>
            </div>
          )}
        </>)}
      </div>
      {sel && (
        <div className="fixed inset-0 z-40 flex justify-end lg:static lg:z-auto">
          <div className="hidden flex-1 bg-black/30 md:block lg:hidden" onClick={() => setSel(null)} />
          <Preview item={sel} onClose={() => setSel(null)} onMenu={(e) => ctx(e, sel)} />
        </div>
      )}
      {menu && (
        <ActionMenu menu={menu} onClose={() => setMenu(null)} title={menu.it && <><Icon item={menu.it} size={18} /><span className="truncate">{menu.it.name}</span></>}>
          {menu.it ? (
            <>
              <MenuItem icon={menu.it.dir ? FolderOpen : Eye} label={t(menu.it.dir ? "open" : "preview")} onClick={() => openItem(menu.it)} />
              {!menu.it.dir && isWebPage(menu.it.name) && <MenuItem icon={Globe} label={t("open_browser")} onClick={() => st.browse({ path: menu.it.path })} />}
              {!menu.it.dir && isTextFile(menu.it.name) && <MenuItem icon={SquareArrowOutUpRight} label={t("open_editor")} onClick={() => st.openFile(menu.it.path, true)} />}
              <MenuItem icon={Download} label={t(menu.it.dir ? "files_zip" : "download")} onClick={() => downloadItem(menu.it)} />
              {canReveal() && <MenuItem icon={FolderSearch} label={t("env_reveal")} onClick={() => reveal(menu.it.path)} />}
              {menu.it.dir && <MenuItem icon={FilePlus2} label={t("new_file_here")} onClick={() => startCreate("newfile", menu.it.path)} />}
              {menu.it.dir && <MenuItem icon={FolderPlus} label={t("new_folder_here")} onClick={() => startCreate("mkdir", menu.it.path)} />}
              {!menu.it.root && (home || data.items.some((i) => i.path === menu.it.path)) && <MenuItem icon={ListChecks} label={t("select")} onClick={() => mark(menu.it)} />}
              {!menu.it.root && <MenuItem icon={Pencil} label={t("rename")} onClick={() => {
                const parent = menu.it.path.split("/").slice(0, -1).join("/");
                if (home || !data.items.some((i) => i.path === menu.it.path)) go(parent);
                if (home && !parent) { setAsk(menu.it); setName(menu.it.name); return; }
                useStore.getState().setPref("filesView", "list"); // the name is edited in its row
                setRename(menu.it); setName(menu.it.name);
              }} />}
              {!menu.it.root && <><MenuSep /><MenuItem icon={Trash2} label={t("delete")} danger onClick={() => doDelete(menu.it)} /></>}
            </>
          ) : (
            <>
              {menu.kind !== "view" && <>
                <MenuItem icon={Upload} label={t("upload")} onClick={() => fileRef.current.click()} />
                <MenuItem icon={FilePlus2} label={t("new_file")} onClick={() => startCreate("newfile")} />
                <MenuItem icon={FolderPlus} label={t("new_folder")} onClick={() => startCreate("mkdir")} />
              </>}
              {menu.kind === "all" && <MenuSep />}
              {menu.kind !== "add" && <>
                <MenuItem icon={view === "list" ? LayoutGrid : List} label={t(view === "list" ? "files_view_grid" : "files_view_list")} onClick={() => st.setPref("filesView", view === "list" ? "grid" : "list")} />
                {Object.keys(SORTS).map((k) => <MenuItem key={k} icon={ArrowUpDown} label={t("files_sort", { by: t(k) })} active={sort === k} onClick={() => st.setPref("filesSort", k)} />)}
                <MenuSep />
                <MenuItem icon={ListChecks} label={t("select_all")} onClick={() => setMarks(new Set(items.map((i) => i.path)))} />
                <MenuItem icon={Download} label={t("files_zip")} onClick={() => download(st.fileApi(`/fs/zip?path=${encodeURIComponent(cwd || ".")}`))} />
                {canReveal() && <MenuItem icon={FolderSearch} label={t("env_reveal")} onClick={() => reveal(cwd)} />}
                {!mcp && <MenuItem icon={History} label={t("history")} onClick={showHistory} />}
                <MenuItem icon={RefreshCw} label={t("refresh")} onClick={() => load(cwd)} />
              </>}
            </>
          )}
        </ActionMenu>
      )}
      {ask && (
        <Modal title={t("rename")} onClose={() => setAsk(null)}>
          <form className="flex gap-2 pt-1" onSubmit={async (e) => { e.preventDefault(); const it = ask; setAsk(null); if (name.trim() && name.trim() !== it.name) await op({ op: "rename", path: it.path, name: name.trim() }, t("renamed", { name: name.trim() })); }}>
            <input autoFocus value={name} onChange={(e) => setName(e.target.value)} className="min-w-0 flex-1 rounded-xl border border-line bg-bg px-3 py-2 text-base outline-none focus:border-accent md:text-[13px]" />
            <button type="submit" className="rounded-xl bg-accent px-4 text-[13px] font-medium text-accent-fg">{t("save")}</button>
          </form>
        </Modal>
      )}
      {hist && (
        <Modal title={t("history")} onClose={() => setHist(null)}>
          {hist.length === 0 && <div className="py-6 text-center text-[13px] text-subtle">{t("no_history")}</div>}
          <div className="space-y-1.5">
            <Paged items={hist} size={8}>{(h) => (
              <div key={h.sha} className="flex items-center gap-3 rounded-xl border border-line px-3 py-2 text-xs">
                <span className="hidden font-mono text-muted sm:inline">{h.sha}</span>
                <span className="min-w-0 flex-1"><span className="block truncate">{h.message}</span><span className="block text-subtle">{fmtDate(+h.ts)}</span></span>
                <button onClick={() => rollback(h.sha)} className="rounded-lg px-2 py-1.5 font-medium text-accent hover:bg-hover">{t("rollback")}</button>
              </div>
            )}</Paged>
          </div>
        </Modal>
      )}
    </div>
  );
}

// The path as buttons; on a narrow screen it keeps its end (the folder you are in) in sight.
function Crumbs({ root, parts, go }) {
  const ref = useRef(null);
  useEffect(() => { if (ref.current) ref.current.scrollLeft = 1e5 * (document.documentElement.dir === "rtl" ? -1 : 1); }, [parts.length, root]);
  return (
    <nav ref={ref} className="flex min-w-0 flex-1 items-center gap-0.5 overflow-x-auto text-[13.5px] [scrollbar-width:none] md:text-[13px]">
      <button onClick={() => go("")} className={`shrink-0 rounded-md px-1.5 py-1 hover:bg-hover ${parts.length ? "text-muted" : "font-semibold"}`}>{root}</button>
      {parts.map((c, i) => (
        <span key={i} className="flex shrink-0 items-center gap-0.5">
          <ChevronRight size={13} className="text-subtle rtl:rotate-180" />
          <button onClick={() => go(parts.slice(0, i + 1).join("/"))} className={`max-w-48 truncate rounded-md px-1.5 py-1 hover:bg-hover ${i === parts.length - 1 ? "font-semibold" : "text-muted"}`}>{c}</button>
        </span>
      ))}
    </nav>
  );
}
