import { useEffect, useMemo, useState } from "react";
import { Bookmark, ChevronDown, FileCode2, MessageSquare, SquareArrowOutUpRight } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { fileCounts, opsByFile } from "../lib/changes";
import { ago } from "../lib/ago";

// Pieces of the chat laid out like a coding agent's window (user request 1341, 2026-12-26).

const plain = (s) => (s || "").replace(/\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/[*_`#>~]+/g, "").trim();

// Lines added and removed in this chat so far: the sum of every task's review card (and of the one that runs now).
function useChatTotals() {
  const messages = useStore((s) => s.messages);
  return useMemo(() => {
    let added = 0, removed = 0, files = 0;
    for (const m of messages) {
      const list = m.meta?.changes?.files;
      if (!list?.length) continue;
      const ops = opsByFile(m.meta?.steps);
      for (const f of list) {
        if (f.binary) continue;
        const c = fileCounts(f, ops[f.path]);
        added += c.added; removed += c.removed; files += 1;
      }
    }
    return { added, removed, files };
  }, [messages]);
}

// The chat's title in the top bar, with its line counter; the counter brings the last review card into view.
export function ChatTitle() {
  const t = useT();
  const title = useStore((s) => plain(s.sessions.find((x) => x.id === s.sessionId)?.title));
  const { added, removed, files } = useChatTotals();
  if (!title) return null;
  const toCard = () => [...document.querySelectorAll("[data-changes]")].at(-1)?.scrollIntoView({ behavior: "smooth", block: "start" });
  return (
    <div className="flex min-w-0 items-center gap-2 px-1">
      <span className="truncate text-[13px] font-medium" title={title}>{title}</span>
      {files > 0 && (
        <button onClick={toCard} title={t("chat_changes_jump")} aria-label={t("chat_changes_jump")}
          className="shrink-0 whitespace-nowrap rounded-md px-1.5 py-0.5 font-mono text-[11.5px] hover:bg-hover">
          <span className="text-ok">+{added}</span> <span className="text-danger">−{removed}</span>
        </button>
      )}
    </div>
  );
}

// The file in front in the editor, when it belongs to this chat's folder: the next message names it, as a coding
// agent's message box does with the file open in the IDE. A click leaves it out of this message (and in again).
export const openFileOf = (s) => {
  const tab = s.editorOpen && s.editor.tabs.find((x) => x.id === s.editor.active);
  return tab?.path && tab.base === s.fileApi("") && s.openFileOff !== tab.id ? tab.path : "";
};

export function OpenFileChip() {
  const t = useT();
  const tab = useStore((s) => { const x = s.editorOpen && s.editor.tabs.find((y) => y.id === s.editor.active); return x?.path && x.base === s.fileApi("") ? x : null; });
  const off = useStore((s) => !!tab && s.openFileOff === tab.id);
  if (!tab) return null;
  return (
    <div className="flex px-3 pt-2.5">
      <button onClick={() => useStore.setState({ openFileOff: off ? "" : tab.id })} aria-pressed={!off}
        title={t(off ? "chat_open_file_add" : "chat_open_file_drop")}
        className={`flex max-w-full items-center gap-1.5 rounded-lg border px-2 py-0.5 text-[11.5px] ${off ? "border-dashed border-line text-subtle line-through" : "border-line bg-panel text-muted hover:text-fg"}`}>
        <FileCode2 size={12} className="shrink-0" /><span className="truncate font-mono">{tab.path.split("/").pop()}</span>
      </button>
    </div>
  );
}

// An empty chat: the chats worked on last, one click back into each (of this project, when a project is open).
export function RecentChats() {
  const t = useT();
  const sessions = useStore((s) => s.sessions);
  const projectId = useStore((s) => (s.scope === "project" ? s.projectId : null));
  const lang = useStore((s) => s.prefs.lang);
  const rows = useMemo(() => sessions.filter((s) => s.title && (!projectId || s.project_id === projectId))
    .sort((a, b) => (b.updated || b.created || 0) - (a.updated || a.created || 0)).slice(0, 5), [sessions, projectId]);
  if (!rows.length) return null;
  return (
    <div className="w-full max-w-md text-start">
      <div className="mb-1.5 px-1 text-[11px] font-semibold uppercase tracking-wider text-subtle">{t("chat_recent")}</div>
      <div className="overflow-hidden rounded-xl border border-line bg-elev">
        {rows.map((s) => (
          <button key={s.id} onClick={() => useStore.getState().openSession(s.id)}
            className="flex w-full items-center gap-2.5 border-b border-line/60 px-3 py-2 text-start last:border-b-0 hover:bg-hover">
            <MessageSquare size={14} className="shrink-0 text-subtle" />
            <span className="min-w-0 flex-1 truncate text-[13px]">{plain(s.title)}</span>
            {(s.updated || s.created) > 0 && <span className="shrink-0 text-[11.5px] text-subtle">{ago(s.updated || s.created, lang)}</span>}
          </button>
        ))}
      </div>
    </div>
  );
}

// Answers kept for later, in this browser: a bookmark under each answer, the list in an empty chat.
const MARKS = "aiiq_bookmarks";
const readMarks = () => { try { return JSON.parse(localStorage.getItem(MARKS) || "[]"); } catch { return []; } };
function useMarks() {
  const [marks, setMarks] = useState(readMarks);
  useEffect(() => {
    const on = () => setMarks(readMarks());
    addEventListener("aiiq-marks", on); addEventListener("storage", on);
    return () => { removeEventListener("aiiq-marks", on); removeEventListener("storage", on); };
  }, []);
  const save = (next) => { try { localStorage.setItem(MARKS, JSON.stringify(next.slice(0, 200))); } catch { /* private window */ } dispatchEvent(new Event("aiiq-marks")); };
  return [marks, save];
}

export function BookmarkButton({ m, className }) {
  const t = useT();
  const sid = useStore((s) => s.sessionId);
  const [marks, save] = useMarks();
  const on = marks.some((x) => x.mid === m.id && x.sid === sid);
  const flip = () => {
    if (on) return save(marks.filter((x) => !(x.mid === m.id && x.sid === sid)));
    const title = plain(useStore.getState().sessions.find((x) => x.id === sid)?.title);
    save([{ sid, mid: m.id, title, text: String(m.content).replace(/\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/[*`#>~]+/g, "").replace(/\s+/g, " ").trim().slice(0, 140), at: Date.now() / 1000 }, ...marks]);
  };
  if (!sid || !m.content) return null;
  return (
    <button onClick={flip} title={t(on ? "bookmark_remove" : "bookmark_add")} aria-label={t(on ? "bookmark_remove" : "bookmark_add")} aria-pressed={on}
      className={`${className} ${on ? "!text-accent" : ""}`}><Bookmark size={14} fill={on ? "currentColor" : "none"} /></button>
  );
}

export function SavedAnswers() {
  const t = useT();
  const lang = useStore((s) => s.prefs.lang);
  const sessions = useStore((s) => s.sessions);
  const [marks, save] = useMarks();
  const rows = marks.filter((x) => sessions.some((s) => s.id === x.sid)).slice(0, 5); // a deleted chat's answers are gone
  if (!rows.length) return null;
  const open = async (x) => {
    await useStore.getState().openSession(x.sid);
    setTimeout(() => useStore.setState({ flash: { messageId: x.mid, text: "", at: Date.now(), done: true } }), 250);
  };
  return (
    <div className="w-full max-w-md text-start">
      <div className="mb-1.5 px-1 text-[11px] font-semibold uppercase tracking-wider text-subtle">{t("bookmarks")}</div>
      <div className="overflow-hidden rounded-xl border border-line bg-elev">
        {rows.map((x) => (
          <div key={x.sid + x.mid} className="group flex items-start gap-2.5 border-b border-line/60 px-3 py-2 last:border-b-0 hover:bg-hover">
            <Bookmark size={14} className="mt-0.5 shrink-0 text-accent" fill="currentColor" />
            <button onClick={() => open(x)} className="min-w-0 flex-1 text-start">
              <div className="truncate text-[12.5px] font-medium">{x.title || t("new_chat")}</div>
              <div className="line-clamp-2 text-[11.5px] leading-snug text-muted">{x.text}</div>
            </button>
            <span className="shrink-0 text-[11px] text-subtle">{ago(x.at, lang)}</span>
            <button onClick={() => save(marks.filter((y) => y !== x))} title={t("bookmark_remove")} aria-label={t("bookmark_remove")}
              className="shrink-0 rounded p-0.5 text-subtle opacity-0 hover:text-fg focus:opacity-100 group-hover:opacity-100 max-sm:opacity-100"><Bookmark size={12} /></button>
          </div>
        ))}
      </div>
    </div>
  );
}

// A command's output in the chat: its last lines, the rest one click away, the whole of it in the editor.
const SHOWN = 8;
export function CommandOutput({ text, name }) {
  const t = useT();
  const [all, setAll] = useState(false);
  const lines = String(text || "").replace(/\n+$/, "").split("\n");
  const hidden = all ? 0 : Math.max(0, lines.length - SHOWN);
  const toEditor = () => useStore.getState().openBuffer({ id: `out:${name}:${lines.length}:${lines.at(-1)?.length || 0}`, title: `${name || "output"}.log`,
    content: String(text || ""), saved: String(text || ""), readonly: true, language: "plaintext" });
  if (!text) return null;
  return (
    <div className="mt-1 overflow-hidden rounded-xl border border-line bg-code">
      {hidden > 0 && (
        <button onClick={() => setAll(true)} className="flex w-full items-center gap-1 border-b border-line/60 px-2.5 py-1 text-start text-[11.5px] text-subtle hover:text-fg">
          <ChevronDown size={12} />{t("cmd_more_lines", { n: hidden })}
        </button>
      )}
      <pre className="max-h-72 overflow-auto whitespace-pre-wrap p-2.5 font-mono text-xs text-muted">{lines.slice(hidden).join("\n")}</pre>
      <div className="flex justify-end border-t border-line/60 px-1.5 py-0.5">
        <button onClick={toEditor} className="flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] text-subtle hover:bg-hover hover:text-fg">
          <SquareArrowOutUpRight size={11} />{t("open_in_editor")}
        </button>
      </div>
    </div>
  );
}
