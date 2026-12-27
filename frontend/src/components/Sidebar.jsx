import { Paged, Pager, usePaged } from "./Pager";
import { Fragment, memo, useEffect, useRef, useState } from "react";
import {
  Archive, ChevronDown, ChevronRight, Folder, FolderOpen, FolderPlus, Loader2, MoreHorizontal, PanelLeftClose, Pencil,
  Pin, PinOff, SquarePen, Trash2, ChevronsDownUp, MessageSquarePlus, ExternalLink, BookMarked, Eye, EyeOff, FolderInput,
  GitFork, Share2, Copy, AppWindow, Check, FolderMinus, Settings2, Search, X, ListChecks, MessageSquare, Minus,
} from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { formatPercent } from "../lib/fileTypes";
import { ContextMenu, MenuItem, MenuSep, SubMenu, copyNote, enterKey } from "./ui";
import { Logo } from "./Brand";

function InlineRename({ value, onDone }) {
  const [v, setV] = useState(value);
  const finish = (save) => onDone(save && v.trim() && v.trim() !== value ? v.trim() : null);
  return (
    <input autoFocus value={v} onChange={(e) => setV(e.target.value)} onBlur={() => finish(true)}
      onClick={(e) => e.stopPropagation()}
      onKeyDown={(e) => { if (e.key === "Enter") finish(true); if (e.key === "Escape") finish(false); }}
      className="w-full rounded-md border border-accent bg-bg px-1.5 py-0.5 text-[13px] outline-none" />
  );
}

// Titles are plain text (no **Markdown**); a long one scrolls right-to-left while the pointer is on the row.
const plain = (s) => (s || "").replace(/\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/[*_`#>~]+/g, "").trim();

function Title({ text, hint }) {
  const box = useRef(null);
  const [shift, setShift] = useState(0);
  const enter = () => { const el = box.current; if (el) setShift(Math.max(0, el.scrollWidth - el.clientWidth)); };
  return (
    <div ref={box} onMouseEnter={enter} onMouseLeave={() => setShift(0)} className={`overflow-hidden whitespace-nowrap ${shift ? "" : "text-ellipsis"}`} title={hint ? `${text}\n${hint}` : text}>
      <span className="inline-block" style={shift ? { animation: `titlescroll ${Math.max(2.5, shift / 28)}s linear 0.3s infinite alternate`, "--shift": `-${shift + 8}px` } : undefined}>{text}</span>
    </div>
  );
}

// Where a row's menu opens: at the pointer; under its button when the keyboard pressed it
const menuAt = (e) => {
  const r = e.currentTarget.getBoundingClientRect();
  return e.clientX || e.clientY ? { x: e.clientX, y: e.clientY } : { x: r.left, y: r.bottom };
};

// The square of select mode: "all" ticked, "some" of a project's chats, or none
const Tick = ({ state }) => (
  <span className={`grid h-4 w-4 shrink-0 place-items-center rounded-[5px] border ${state ? "border-accent bg-accent text-accent-fg" : "border-line bg-elev"}`}>
    {state === "some" ? <Minus size={11} strokeWidth={3} /> : state ? <Check size={11} strokeWidth={3} /> : null}
  </span>
);

const ChatRow = memo(function ChatRow({ s, active, running, nested, project }) {
  const t = useT();
  const [menu, setMenu] = useState(null);
  const [editing, setEditing] = useState(false);
  const projects = useStore((x) => x.projects);
  const st = useStore.getState();
  const openMenu = (e) => { e.preventDefault(); e.stopPropagation(); setMenu(menuAt(e)); };
  const open = () => (sel ? st.toggleSel("chatSel", s.id) : !editing && st.openSession(s.id));
  const unread = !!s.unread && !active && !running;
  // a background job of this chat (download, install) still running after its task: its percent beside the title
  const job = useStore((x) => {
    const j = Object.values(x.processes).find((p) => p.state === "running" && (p.job || p.background) && !p.port && p.kind !== "server"
      && String(p.owner || "").split(":")[0] === s.id && p.pct != null);
    return j ? Math.round(j.pct) : null;
  });
  const sel = useStore((x) => x.chatSel);
  const picked = !!sel?.has(s.id);
  useEffect(() => {
    if (!active) return;
    const on = (e) => e.detail === s.id && setEditing(true);
    addEventListener("aiiq:rename", on);
    return () => removeEventListener("aiiq:rename", on);
  }, [active, s.id]);
  return (
    <>
      <div onClick={open} onContextMenu={openMenu} role="button" tabIndex={0} onKeyDown={enterKey(open)} aria-current={active || undefined}
        className={`group relative flex h-8 cursor-pointer items-center gap-2 rounded-lg pe-1 text-[13px] ${nested ? "ps-2" : "ps-2.5"} ${picked ? "bg-accent-soft text-fg" : active ? "bg-active font-medium text-fg" : unread ? "font-semibold text-fg hover:bg-hover" : "text-muted hover:bg-hover hover:text-fg"}`}>
        {sel && <Tick state={picked} />}
        {running ? <Loader2 size={13} className="shrink-0 animate-spin text-accent" /> : s.pinned ? <Pin size={12} className="shrink-0 text-subtle" /> : null}
        <div className="min-w-0 flex-1">
          {editing ? <InlineRename value={plain(s.title)} onDone={(v) => { setEditing(false); v && st.patchSession(s.id, { title: v }); }} /> : <Title text={plain(s.title) || t("new_chat")} hint={project} />}
        </div>
        {job != null && <span className="shrink-0 rounded bg-accent-soft px-1 font-mono text-[10px] tabular-nums text-accent group-hover:hidden" title={t("proc_background_job")}>{formatPercent(job)}</span>}
        {unread && <span className="h-2 w-2 shrink-0 rounded-full bg-accent group-hover:hidden" title={t("unread")} />}
        <button onClick={openMenu} title={t("files_more")} aria-label={t("files_more")} className="row-action rounded p-0.5 text-subtle hover:bg-active hover:text-fg"><MoreHorizontal size={15} /></button>
      </div>
      {menu && (
        <ContextMenu {...menu} onClose={() => setMenu(null)}>
          <MenuItem icon={Pencil} label={t("rename")} shortcut="Alt+Ctrl+R" onClick={() => setEditing(true)} />
          <MenuItem icon={s.pinned ? PinOff : Pin} label={t(s.pinned ? "unpin" : "pin")} shortcut="Alt+Ctrl+P" onClick={() => st.patchSession(s.id, { pinned: !s.pinned })} />
          <MenuItem icon={unread ? Eye : EyeOff} label={t(unread ? "mark_read" : "mark_unread")}
            onClick={() => st.patchSession(s.id, { unread: !unread })} />
          <SubMenu icon={FolderInput} label={t("move_to_project")}>
            {projects.map((p) => (
              <MenuItem key={p.id} icon={Folder} label={p.name} right={s.project_id === p.id && <Check size={14} className="mt-0.5 text-accent" />}
                onClick={() => s.project_id !== p.id && st.moveSession(s.id, p.id)} />
            ))}
            {projects.length > 0 && <MenuSep />}
            <MenuItem icon={FolderMinus} label={t("move_out_of_project")} right={!s.project_id && <Check size={14} className="mt-0.5 text-accent" />}
              onClick={() => s.project_id && st.moveSession(s.id, null)} />
            {/* "Move to project > New project": the chat goes into the project that is created (it stayed outside) */}
            <MenuItem icon={FolderPlus} label={t("new_project")} onClick={() => useStore.setState({ dialog: { type: "project", moveSession: s.id } })} />
          </SubMenu>
          <MenuSep />
          <MenuItem icon={GitFork} label={t("fork_chat")} onClick={() => st.forkSession(s.id)} />
          <MenuItem icon={Share2} label={t("share_chat")} onClick={() => st.exportSession(s.id, "download")} />
          <SubMenu icon={Copy} label={t("copy")}>
            <MenuItem label={t("copy_title")} onClick={() => copyNote(s.title || "")} />
            <MenuItem label={t("copy_chat_id")} onClick={() => copyNote(s.id)} />
            <MenuItem label={t("copy_as_markdown")} onClick={() => st.exportSession(s.id, "copy")} />
          </SubMenu>
          <MenuItem icon={AppWindow} label={t("open_new_window")} onClick={() => window.open(`${location.pathname}?session=${s.id}`, "_blank")} />
          <MenuSep />
          <MenuItem icon={Archive} label={t("archive")} shortcut="Ctrl+Shift+A" onClick={() => st.patchSession(s.id, { archived: true })} />
          <MenuItem icon={Trash2} label={t("delete_permanently")} danger onClick={() => st.deleteSession(s.id)} />
        </ContextMenu>
      )}
    </>
  );
});

const PROJECT_CHATS = 5;
const ProjectRow = memo(function ProjectRow({ p, chats, expanded, selected, sessionId, runs }) {
  const t = useT();
  const sel = useStore((x) => x.chatSel);
  const picked = sel ? chats.filter((s) => sel.has(s.id)).length : 0;
  // A long project shows its newest chats and one line for the rest: no second pager inside the list
  const [whole, setWhole] = useState(false);
  const open = chats.findIndex((s) => s.id === sessionId);
  const shown = whole ? chats : chats.slice(0, Math.max(PROJECT_CHATS, open + 1));
  const [menu, setMenu] = useState(null);
  const [editing, setEditing] = useState(false);
  const st = useStore.getState();
  const toggle = (e) => { e.stopPropagation(); useStore.setState((s) => ({ expanded: { ...s.expanded, [p.id]: !expanded } })); };
  const openMenu = (e) => { e.preventDefault(); e.stopPropagation(); setMenu(menuAt(e)); };
  const pickAll = () => useStore.setState((x) => {
    const next = new Set(x.chatSel);
    chats.forEach((s) => (picked === chats.length ? next.delete(s.id) : next.add(s.id)));
    return { chatSel: next };
  });
  const select = () => (sel ? pickAll() : !editing && st.selectProject(p.id));
  return (
    <div>
      <div onClick={select} onContextMenu={openMenu} role="button" tabIndex={0} onKeyDown={enterKey(select)} aria-current={selected || undefined}
        className={`group relative flex h-8 cursor-pointer items-center gap-1.5 rounded-lg ps-1 pe-1 text-[13px] ${selected ? "text-fg" : "text-muted hover:text-fg"} hover:bg-hover`}>
        <button onClick={toggle} aria-label={p.name} aria-expanded={expanded} className="rounded p-0.5 text-subtle hover:text-fg">{expanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}</button>
        {sel && <Tick state={!picked ? null : picked === chats.length ? "all" : "some"} />}
        {expanded ? <FolderOpen size={15} className="shrink-0 text-accent" /> : <Folder size={15} className="shrink-0 text-subtle" />}
        <div className={`min-w-0 flex-1 truncate ${selected ? "font-semibold" : "font-medium"}`}>
          {editing ? <InlineRename value={p.name} onDone={(v) => { setEditing(false); v && st.renameProject(p.id, v); }} /> : p.name}
        </div>
        {!!p.pinned && <Pin size={11} className="shrink-0 text-subtle group-hover:hidden" />}
        {chats.length > 0 && <span className="shrink-0 pe-1.5 text-[11px] tabular-nums text-subtle group-hover:hidden">{chats.length}</span>}
        <button title={t("new_chat")} aria-label={t("new_chat")} onClick={(e) => { e.stopPropagation(); st.newChat(p.id); }} className="row-action rounded p-0.5 text-subtle hover:bg-active hover:text-fg"><SquarePen size={14} /></button>
        <button onClick={openMenu} title={t("files_more")} aria-label={t("files_more")} className="row-action rounded p-0.5 text-subtle hover:bg-active hover:text-fg"><MoreHorizontal size={15} /></button>
      </div>
      {expanded && chats.length > 0 && (
        <div className="relative mb-1 ms-[18px] space-y-0.5 border-s border-line ps-2">
          {shown.map((s) => <ChatRow key={s.id} s={s} nested active={s.id === sessionId} running={!!runs[s.id]} />)}
          {(shown.length < chats.length || whole) && chats.length > PROJECT_CHATS && (
            <button onClick={() => setWhole(!whole)} aria-expanded={whole} className="flex h-7 w-full items-center gap-1.5 rounded-lg px-2 text-[12px] text-subtle hover:bg-hover hover:text-fg">
              <ChevronDown size={13} className={whole ? "rotate-180" : ""} />{whole ? t("side_less") : t("side_more_chats", { n: chats.length - shown.length })}
            </button>
          )}
        </div>
      )}
      {menu && (
        <ContextMenu {...menu} onClose={() => setMenu(null)}>
          <MenuItem icon={p.pinned ? PinOff : Pin} label={t(p.pinned ? "unpin" : "pin")} onClick={() => st.pinProject(p.id, !p.pinned)} />
          <MenuItem icon={MessageSquarePlus} label={t("new_chat")} onClick={() => st.newChat(p.id)} />
          <SubMenu icon={Settings2} label={t("edit")}>
            <MenuItem icon={Pencil} label={t("rename")} onClick={() => setEditing(true)} />
            <MenuItem icon={BookMarked} label={t("project_rules")} onClick={() => useStore.setState({ dialog: { type: "rules", projectId: p.id } })} />
          </SubMenu>
          <MenuItem icon={ExternalLink} label={t("open_in_explorer")} onClick={() => api.post(`/api/projects/${p.id}/reveal`)} />
          <MenuItem icon={ChevronsDownUp} label={t("collapse_all")} onClick={() => useStore.setState({ expanded: {} })} />
          <MenuSep />
          <MenuItem icon={Archive} label={t("archive_chats")} onClick={() => st.archiveProjectChats(p.id)} />
          <MenuItem icon={Trash2} label={t("remove_project")} danger onClick={() => st.removeProject(p.id)} />
        </ContextMenu>
      )}
    </div>
  );
});

// Full-text search over every chat (SQLite FTS5 on the server); a hit opens its chat.
function ChatSearch({ q }) {
  const t = useT();
  const [res, setRes] = useState(null);
  useEffect(() => {
    if (!q.trim()) { setRes(null); return; }
    let live = true; // the answer to an earlier text can come last
    const id = setTimeout(() => api.get(`/api/search?q=${encodeURIComponent(q)}`).then((r) => live && setRes(r.results || []), () => live && setRes(false)), 220);
    return () => { live = false; clearTimeout(id); };
  }, [q]);
  if (res === null) return <div className="px-2.5 py-3 text-[12px] text-subtle">{t("searching")}</div>;
  if (!res) return <div className="px-2.5 py-3 text-[12px] text-danger">{t("mcp_find_failed")}</div>;
  if (!res.length) return <div className="px-2.5 py-3 text-[12px] text-subtle">{t("search_no_hits")}</div>;
  const parts = (s) => (s || "").split(/(\[\[.*?\]\])/g).map((p, i) => (p.startsWith("[[") ? <mark key={i} className="rounded bg-accent-soft px-0.5 text-fg">{p.slice(2, -2)}</mark> : p));
  return (
    <div className="space-y-1">
      <Paged items={res} size={10} sm>{(r) => (
        <button key={r.id} onClick={() => useStore.getState().openSession(r.session_id)}
          className="block w-full rounded-lg px-2.5 py-1.5 text-start hover:bg-hover">
          <div className="truncate text-[12.5px] font-medium text-fg">{plain(r.title) || t("new_chat")}</div>
          <div className="line-clamp-2 text-[11.5px] leading-snug text-muted">{r.role === "user" ? "› " : ""}{parts(plain(r.snippet))}</div>
        </button>
      )}</Paged>
    </div>
  );
}

// Which heading a chat stands under: by the local day of its last message
const dayOf = (s, now) => {
  if (s.pinned) return "side_pinned";
  const at = s.updated || s.created || 0, start = new Date(now).setHours(0, 0, 0, 0) / 1000, day = 86400;
  return at >= start ? "side_today" : at >= start - day ? "side_yesterday" : at >= start - 7 * day ? "side_week" : at >= start - 30 * day ? "side_month" : "side_older";
};
const TAB_KEY = "aiiq_side_tab";
const HEAD = "px-2.5 pb-1 text-[11px] font-semibold uppercase tracking-wider text-subtle";

export default function Sidebar() {
  const [q, setQ] = useState("");
  const t = useT();
  const projects = useStore((s) => s.projects);
  const sessions = useStore((s) => s.sessions);
  const expanded = useStore((s) => s.expanded);
  const sessionId = useStore((s) => s.sessionId);
  const projectId = useStore((s) => s.projectId);
  const scope = useStore((s) => s.scope);
  const runKey = useStore((s) => Object.keys(s.runs).sort().join(","));
  const runs = Object.fromEntries(runKey.split(",").filter(Boolean).map((k) => [k, true]));
  const st = useStore.getState();
  const chatSel = useStore((s) => s.chatSel);
  const [tab, setTabState] = useState(() => { try { return localStorage.getItem(TAB_KEY) === "projects" ? "projects" : "chats"; } catch { return "chats"; } });
  const setTab = (k) => { setTabState(k); try { localStorage.setItem(TAB_KEY, k); } catch { /* private window */ } };
  const chats = sessions.filter((x) => x.title), names = Object.fromEntries(projects.map((p) => [p.id, p.name]));
  const byProject = {};
  chats.forEach((s) => s.project_id && (byProject[s.project_id] ||= []).push(s));
  const inTab = tab === "chats" ? chats : chats.filter((s) => names[s.project_id]);
  const list = tab === "chats" ? chats : projects;
  const [rows, pager] = usePaged(list, tab === "chats" ? 30 : 15, tab === "chats" ? chats.findIndex((s) => s.id === sessionId) : projects.findIndex((p) => p.id === projectId), tab);
  const box = useRef(null);
  const now = Date.now();
  const allPicked = !!chatSel && inTab.length > 0 && inTab.every((s) => chatSel.has(s.id));
  const archivePicked = async () => { const ids = [...chatSel]; useStore.setState({ chatSel: null }); for (const id of ids) await st.patchSession(id, { archived: true }); };
  const iconBtn = "grid h-7 w-7 shrink-0 place-items-center rounded-lg text-subtle hover:bg-hover hover:text-fg disabled:pointer-events-none disabled:opacity-40";
  // Shortcuts on the open chat: Alt+Ctrl+R rename, Alt+Ctrl+P pin, Ctrl+Shift+A archive.
  useEffect(() => {
    const on = (e) => {
      const sid = useStore.getState().sessionId;
      const cur = sid && useStore.getState().sessions.find((x) => x.id === sid);
      if (!cur || e.target.closest?.("input,textarea,[contenteditable=true]")) return;
      const k = e.key.toLowerCase();
      if (e.ctrlKey && e.altKey && k === "r") { e.preventDefault(); dispatchEvent(new CustomEvent("aiiq:rename", { detail: sid })); }
      else if (e.ctrlKey && e.altKey && k === "p") { e.preventDefault(); useStore.getState().patchSession(sid, { pinned: !cur.pinned }); }
      else if (e.ctrlKey && e.shiftKey && k === "a") { e.preventDefault(); useStore.getState().patchSession(sid, { archived: true }); }
    };
    addEventListener("keydown", on);
    return () => removeEventListener("keydown", on);
  }, []);

  return (
    <aside className="flex h-full w-[264px] shrink-0 flex-col border-e border-line bg-panel">
      <div className="flex h-12 items-center gap-2 px-3">
        <Logo size={24} />
        <span className="flex-1 text-[14px] font-semibold tracking-tight">AI IQ 300</span>
        <button onClick={() => { st.toggle("projectsOpen"); useStore.setState({ sidebarOpen: false }); }} title={t("sidebar_hide")} aria-label={t("sidebar_hide")} className="rounded-lg p-1.5 text-muted hover:bg-hover"><PanelLeftClose size={16} /></button>
      </div>
      <div className="px-2">
        <button onClick={() => st.newChat()} className="flex h-9 w-full items-center gap-2 rounded-xl px-2.5 text-[13px] font-medium hover:bg-hover">
          <SquarePen size={16} /> {t("new_chat")}
        </button>
        <div className="relative mt-1">
          <Search size={14} className="pointer-events-none absolute start-2.5 top-1/2 -translate-y-1/2 text-subtle" />
          <input value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Escape" && setQ("")}
            placeholder={t("search_chats")}
            className="h-8 w-full rounded-lg border border-transparent bg-transparent ps-8 pe-7 text-[13px] outline-none placeholder:text-subtle hover:bg-hover focus:border-line focus:bg-bg" />
          {q && <button onClick={() => setQ("")} title={t("clear")} aria-label={t("clear")} className="absolute end-1.5 top-1/2 -translate-y-1/2 rounded p-0.5 text-subtle hover:text-fg"><X size={13} /></button>}
        </div>
      </div>

      {q.trim() ? <div className="min-h-0 flex-1 overflow-y-auto px-2 pb-3 pt-2"><ChatSearch q={q} /></div> : (
      <>
        {/* one row that stays: the two lists, or what to do with the selected chats */}
        <div className="flex h-11 shrink-0 items-center gap-1 px-3">
          {chatSel ? (
            <>
              <button onClick={() => useStore.setState({ chatSel: allPicked ? new Set() : new Set(inTab.map((x) => x.id)) })} title={t(allPicked ? "select_none" : "select_all")} aria-label={t(allPicked ? "select_none" : "select_all")}
                className="flex h-7 min-w-0 flex-1 items-center gap-2 rounded-lg px-1.5 text-[12.5px] font-medium hover:bg-hover">
                <Tick state={allPicked ? "all" : chatSel.size ? "some" : null} /><span className="truncate">{t("selected_n", { n: chatSel.size })}</span>
              </button>
              <button onClick={archivePicked} disabled={!chatSel.size} title={t("archive")} aria-label={t("archive")} className={iconBtn}><Archive size={15} /></button>
              <button onClick={() => st.deleteChats([...chatSel])} disabled={!chatSel.size} title={t("delete")} aria-label={t("delete")} className={`${iconBtn} text-danger hover:bg-danger/10 hover:text-danger`}><Trash2 size={15} /></button>
              <button onClick={() => useStore.setState({ chatSel: null })} title={t("cancel")} aria-label={t("cancel")} className={iconBtn}><X size={15} /></button>
            </>
          ) : (
            <>
              <div role="tablist" className="flex min-w-0 flex-1 gap-0.5">
                {[["chats", "side_chats", MessageSquare], ["projects", "projects", Folder]].map(([k, label, Icon]) => (
                  <button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}
                    className={`flex h-7 min-w-0 items-center gap-1.5 rounded-lg px-2 text-[12.5px] ${tab === k ? "bg-active font-semibold text-fg" : "text-muted hover:bg-hover hover:text-fg"}`}>
                    <Icon size={14} className={`shrink-0 ${tab === k ? "text-accent" : "text-subtle"}`} /><span className="truncate">{t(label)}</span>
                  </button>
                ))}
              </div>
              {tab === "projects" && <button title={t("new_project")} aria-label={t("new_project")} onClick={() => useStore.setState({ dialog: { type: "project" } })} className={iconBtn}><FolderPlus size={15} /></button>}
              <button onClick={() => useStore.setState({ chatSel: new Set() })} disabled={!inTab.length} title={t("select_chats")} aria-label={t("select_chats")} className={iconBtn}><ListChecks size={15} /></button>
            </>
          )}
        </div>
        <div ref={box} key={tab} className="min-h-0 flex-1 overflow-y-auto px-2 pb-3">
          {!list.length && (tab === "projects"
            ? <button onClick={() => useStore.setState({ dialog: { type: "project" } })} className="w-full rounded-lg px-2.5 py-2 text-start text-[13px] text-subtle hover:bg-hover">+ {t("new_project")}</button>
            : <div className="px-2.5 py-2 text-[13px] text-subtle">{t("side_no_chats")}</div>)}
          {tab === "projects" ? (
            <div className="space-y-1">
              {rows.map((p) => (
                <ProjectRow key={p.id} p={p} expanded={!!expanded[p.id]} selected={scope === "project" && projectId === p.id}
                  chats={byProject[p.id] || []} sessionId={sessionId} runs={runs} runKey={runKey} />
              ))}
            </div>
          ) : (
            <div className="space-y-0.5">
              {rows.map((s, i) => {
                const day = dayOf(s, now);
                return (
                  <Fragment key={s.id}>
                    {(!i || dayOf(rows[i - 1], now) !== day) && <div className={`${HEAD} ${i ? "pt-4" : "pt-1"}`}>{t(day)}</div>}
                    <ChatRow s={s} project={names[s.project_id]} active={s.id === sessionId} running={!!runs[s.id]} />
                  </Fragment>
                );
              })}
            </div>
          )}
        </div>
        {pager && (
          <div className="flex h-10 shrink-0 items-center justify-between border-t border-line ps-4 pe-2">
            <span className="text-[11.5px] tabular-nums text-subtle">{t("page_range", { a: pager.page * pager.size + 1, b: Math.min(pager.total, (pager.page + 1) * pager.size), n: pager.total })}</span>
            <Pager {...pager} onPage={(p) => { pager.onPage(p); if (box.current) box.current.scrollTop = 0; }} sm />
          </div>
        )}
      </>
      )}
    </aside>
  );
}
