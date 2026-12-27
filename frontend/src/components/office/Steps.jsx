import { useEffect, useMemo, useRef, useState } from "react";
import { BookOpen, Brain, ChevronDown, Clapperboard, Eye, FilePen, FilePlus2, FileText, Globe, Keyboard, ListChecks, Loader2, MessageCircle, MousePointerClick, Plug, ScanSearch, Search, Sparkles, SquareTerminal, StickyNote, Trash2, Undo2, Users, Wrench } from "lucide-react";
import { api } from "../../lib/api";
import { useStore, useT } from "../../lib/store";
import { languageForPath } from "../../lib/languages";
import { DiffView, fmtDur } from "../ActivityTrace";
import CodeBlock from "../CodeBlock";
import Markdown from "../Markdown";
import ThinkText from "../ThinkText";
import { clockAt } from "./bits";
import { MindBox, useMinds } from "./Mind";

// Every step of a person, each one opens: what it was thinking, what went in, what came out (backend agents/member_log.py).

const ICON = { read: BookOpen, write: FilePlus2, edit: FilePen, delete: Trash2, run: SquareTerminal, search: Search, open: Globe, look: Eye, try: MousePointerClick, click: MousePointerClick, type: Keyboard, shot: ScanSearch, talk: MessageCircle, back: Undo2, plan: ListChecks, report: StickyNote, doc: FileText,
  media: Clapperboard, team: Users, tool: Wrench, skill: Sparkles, mcp: Plug };
const NAMED = ["skill", "mcp", "tool"]; // the word alone says nothing: which skill, which server
const base = (s) => (s === "." ? "" : /^file:/.test(s) ? s.replace(/%20/g, " ").split("/").pop() : /^(https?:|\$ )/.test(s) ? s : /^[^\s]+[\\/][^\s]+\.\w+$/.test(s) ? s.replace(/\\/g, "/").split("/").pop() : s);

// "user", "all": who a message went to, in the user's words; a teammate by its name where it is known
const toWhom = (what, t, name) => (what === "user" ? t("office_you") : what === "all" ? t("team_to_all") : what === "lead" ? t("office_lead") : name?.(what) || what);

// what is open stays open when the list moves on or a step becomes a group (finding 1329)
const OPEN = new Set();
const keep = (k, v) => { if (v) OPEN.add(k); else OPEN.delete(k); };
function Step({ s, url, last, name }) {
  const t = useT(), words = s.kind === "talk" || s.kind === "back", what = words && s.what ? `→ ${toWhom(s.what, t, name)}` : NAMED.includes(s.kind) && s.what && s.what !== s.tool ? s.what : "", about = words ? "" : base(s.what || ""), [open, setOpen] = useState(() => OPEN.has(`${url}#${s.n}`)), [more, setMore] = useState(null), I = ICON[s.kind] || Wrench;
  const toggle = () => { keep(`${url}#${s.n}`, !open); setOpen(!open); };
  // asked for again when the step has gone on: one opened while it ran kept "6 pages opened" under "11 pages opened"
  const now = `${s.what}|${s.ok}|${s.ms}|${s.more}`;
  useEffect(() => {
    if (!open || !s.more) return;
    let here = true;
    api.get(`${url}&n=${s.n}`).then((x) => here && setMore(x)).catch(() => here && setMore((m) => m || { lost: true }));
    return () => { here = false; };
  }, [open, now, url, s.n, s.more]);
  return (
    <li className="relative flex gap-2.5">
      {!last && <span className="absolute bottom-0 start-[13px] top-7 w-px bg-line" />}
      <span className={`z-[1] mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full ${s.ok ? "bg-hover text-muted" : "bg-danger/12 text-danger"}`}><I size={14} /></span>
      <div className="min-w-0 flex-1 pb-1">
        <button type="button" disabled={!s.more && !about} aria-expanded={s.more || about ? open : undefined} title={about} onClick={toggle} className="flex min-h-8 w-full items-center gap-2 rounded-lg px-1.5 py-1 text-start enabled:hover:bg-hover">
          <span className="min-w-0 flex-1 text-[12.5px] leading-snug [overflow-wrap:anywhere]"><span className="flex min-w-0 items-baseline gap-1.5"><span className={`shrink-0 font-medium ${s.ok ? "" : "text-danger"}`}>{t(`ost_${s.kind}`)}</span>{(what || about) && <span className={`min-w-0 truncate text-muted ${what ? "" : "font-mono text-[11.5px]"}`} dir={what ? "auto" : "ltr"}>{what || about}</span>}</span>{!s.ok && <span className="block text-[11px] text-danger">{t("ofc_failed")}</span>}</span>
          {s.mind && <Brain size={12} className="shrink-0 text-subtle" />}
          <span className="shrink-0 text-[11px] tabular-nums text-subtle" title={s.at ? clockAt(s.at) : ""}>{s.ms >= 1000 ? fmtDur(t, s.ms) : s.at ? clockAt(s.at) : ""}</span>
          {(s.more || about) && <ChevronDown size={13} className={`shrink-0 text-subtle transition ${open ? "rotate-180" : ""}`} />}
        </button>
        {open && <div className="fade-in mb-2 ms-1.5 space-y-2">
          {about && !(s.kind === "run" && s.more) && <p className="px-0.5 font-mono text-[11.5px] text-muted [overflow-wrap:anywhere]" dir="ltr">{about}</p>}
          {!s.more ? null : !more ? <Loader2 size={14} className="animate-spin text-subtle" /> : more.lost ? <p className="text-[12px] text-subtle">{t("ofc_steps_lost")}</p> : <>
            <Box title={t("ofc_step_mind")} show={more.mind || more.said}>{more.mind ? <ThinkText text={more.mind} /> : <Markdown text={more.said || ""} />}</Box>
            <Box title={t(words ? "ofc_step_said" : "ofc_step_in")} show={more.in || more.opts} code={!words} foot={more.opts}>{more.in && (words ? <Markdown text={more.in} /> : <Given s={s} text={more.in} />)}</Box>
            <Box title={t("ofc_step_out")} show={more.out} code>{words ? <Markdown text={more.out || ""} /> : <Came s={s} text={more.out || ""} />}</Box></>}
        </div>}
      </div>
    </li>
  );
}
// the same kind of step several times in a row is one line with the names; it opens to the single steps
const ALIKE = new Set(["read", "write", "edit", "delete", "search", "look", "shot", "open", "click", "type", "try", "run", "tool", "mcp"]);
function together(list) {
  const out = [];
  for (const s of list) { const g = out[out.length - 1]; if (g && s.ok && ALIKE.has(s.kind) && g.kind === s.kind && g.rows.every((x) => x.ok)) g.rows.push(s); else out.push({ kind: s.kind, rows: [s] }); }
  return out;
}
function Group({ g, url, last, name }) {
  const t = useT(), gk = `${url}#g${g.rows[0].n}`, [open, setOpen] = useState(() => OPEN.has(gk) || OPEN.has(`${url}#${g.rows[0].n}`)), I = ICON[g.kind] || Wrench, end = g.rows[g.rows.length - 1], names = [...new Set(g.rows.map((s) => base(s.what || "")).filter(Boolean))];
  return (
    <li className="relative flex gap-2.5">
      {!last && <span className="absolute bottom-0 start-[13px] top-7 w-px bg-line" />}
      <span className="z-[1] mt-0.5 grid h-7 w-7 shrink-0 place-items-center rounded-full bg-hover text-muted"><I size={14} /></span>
      <div className="min-w-0 flex-1 pb-1">
        <button type="button" aria-expanded={open} title={names.join("\n")} onClick={() => { keep(gk, !open); setOpen(!open); }} className="flex min-h-8 w-full items-start gap-2 rounded-lg px-1.5 py-1 text-start hover:bg-hover">
          <span className="min-w-0 flex-1 text-[12.5px] leading-snug"><span className="flex items-center gap-1.5"><span className="font-medium">{t(`ost_${g.kind}`)}</span><span className="rounded-full bg-accent-soft px-1.5 text-[10.5px] font-medium tabular-nums text-accent">{g.rows.length}</span></span>
            {!open && names.length > 0 && <span className="line-clamp-2 font-mono text-[11.5px] text-muted [overflow-wrap:anywhere]" dir="ltr">{names.join(", ")}</span>}</span>
          <span className="mt-0.5 shrink-0 text-[11px] tabular-nums text-subtle">{end.at ? clockAt(end.at) : ""}</span><ChevronDown size={13} className={`mt-1 shrink-0 text-subtle transition ${open ? "rotate-180" : ""}`} />
        </button>
        {open && <ol className="fade-in mt-1">{g.rows.map((s, i) => <Step key={s.n} s={s} url={url} name={name} last={i === g.rows.length - 1} />)}</ol>}
      </div>
    </li>
  );
}
// what went in and what came out, as the main chat shows them: code in the editor's colours, a change as a diff
const isJson = (x) => /^\s*[[{]/.test(x) && /[\]}]\s*$/.test(x);
const plain = (text, bad) => <pre className={`max-h-72 overflow-auto whitespace-pre-wrap rounded-xl border border-line bg-code p-2.5 font-mono text-xs [overflow-wrap:anywhere] ${bad ? "text-danger" : "text-muted"}`}>{text}</pre>;
function Given({ s, text }) {
  const path = /\.\w{1,8}$/.test(s.what || "") ? s.what : "";
  if (s.kind === "edit" && /^[-+] /m.test(text)) return <DiffView diff={text} />;
  if (s.kind === "write" || s.kind === "edit") return <CodeBlock code={text} language={languageForPath(path)} path={path || undefined} />;
  if (s.kind === "run") return <CodeBlock code={text} language="powershell" />;
  if (s.tool === "browser_inspect") return <CodeBlock code={text} language="javascript" />;
  return isJson(text) ? <CodeBlock code={text} language="json" /> : plain(text);
}
function Came({ s, text }) {
  if (s.ok && s.kind === "read" && /\.\w{1,8}$/.test(s.what || "")) return <CodeBlock code={text} language={languageForPath(s.what)} />;
  return s.ok && isJson(text) ? <CodeBlock code={text} language="json" /> : plain(text, !s.ok);
}
const Box = ({ title, show, code, foot, children }) => (show ? (
  <div className="min-w-0"><div className="mb-0.5 px-0.5 text-[11px] font-medium text-subtle">{title}</div>
    <div className={code ? "ofc-code" : "think-saved note-md ofc-think max-h-80 overflow-auto rounded-xl border border-line bg-bg px-3 py-1.5 [overflow-wrap:anywhere]"} dir="auto">{children}</div>
    {foot && <div className="mt-1 px-0.5 font-mono text-[11px] text-subtle [overflow-wrap:anywhere]">{foot}</div>}</div>) : null);

export function Steps({ rows, url, live, waits, first = 0, name }) { // first: only the newest are shown until the rest is asked for
  const t = useT(), [shown, setShown] = useState(first || 40), all = useMemo(() => together(rows), [rows]);
  // whole groups from the end: a cut through the first group changed its key and closed what was open (finding 1329)
  let from = all.length, count = 0;
  while (from > 0 && count < shown) { from -= 1; count += all[from].rows.length; }
  // what somebody has open stays on the page: it went away while it was read, when forty newer steps had come
  const read = all.findIndex((g) => OPEN.has(`${url}#g${g.rows[0].n}`) || g.rows.some((s) => OPEN.has(`${url}#${s.n}`)));
  if (read >= 0 && read < from) from = read;
  const groups = all.slice(from), older = all.slice(0, from).reduce((k, g) => k + g.rows.length, 0);
  if (!rows.length) return <p className="py-6 text-center text-[12.5px] text-subtle">{t(waits ? "ofc_flow_wait" : live ? "ofc_flow_empty" : "ofc_steps_lost")}</p>;
  return (
    <>
      {older > 0 && <button type="button" onClick={() => setShown(rows.length - older + 40)} className="mb-1.5 w-full rounded-lg bg-hover py-1.5 text-[12px] font-medium text-muted hover:text-fg">{t("steps_earlier", { n: Math.min(40, older) })}</button>}
      <ol>{groups.map((g, i) => { const last = i === groups.length - 1 && !live; return g.rows.length > 1 ? <Group key={g.rows[0].n} g={g} url={url} name={name} last={last} /> : <Step key={g.rows[0].n} s={g.rows[0]} url={url} name={name} last={last} />; })}</ol>
    </>
  );
}

// the steps of a member on the task board of a chat, asked for when they are opened
export function CardSteps({ id, n, live, name }) {
  const mind = useMinds(`/api/office/mind?id=${id}`, live)[id];
  const t = useT(), sid = useStore((s) => s.sessionId), [rows, setRows] = useState(null), q = `/api/office/steps?sid=${sid}&id=${id}`;
  const last = useRef(0); // steps that come faster than the wait put it off again and again: counted from the last reading
  useEffect(() => { let gone = false; const wait = setTimeout(() => { last.current = Date.now(); api.get(q).then((r) => !gone && setRows(r.steps)).catch(() => !gone && setRows((r) => r || [])); }, Math.max(0, last.current + 1200 - Date.now())); return () => { gone = true; clearTimeout(wait); }; }, [q, n]); // eslint-disable-line react-hooks/exhaustive-deps
  return rows ? <><Steps rows={rows} url={q} first={12} live={live} name={name} />{mind && <div className="mt-2"><MindBox mind={mind} tall /></div>}</> : <div className="grid h-12 place-items-center text-subtle"><Loader2 size={15} className="animate-spin" aria-label={t("loading")} /></div>;
}
