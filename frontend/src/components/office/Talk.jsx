import { memo, useMemo, useState } from "react";
import { Check, CheckCheck, ChevronDown, Clock, Copy, FileStack, Maximize2, TriangleAlert } from "lucide-react";
import { api } from "../../lib/api";
import { useStore, useT } from "../../lib/store";
import { fmtDur } from "../ActivityTrace";
import Markdown from "../Markdown";
import { Button, Modal } from "../ui";
import { Face, Files, clockAt, openTaskFile, say } from "./bits";

// The pieces of a talk in the office: words, who is typing, what became of a message, a report.

// a link to a file of the task opens it here: the page's own links look in the chat that is open in the app
export const Quote = memo(function Quote({ text, sid: given }) {
  // the chat's task board gives no sid: the click was taken and nothing opened (user, 2026-12-27; finding 1429)
  const open_ = useStore((x) => x.sessionId), sid = given || open_;
  const open = (e) => { const a = e.target.closest?.("a[href], button[title]"), href = a?.getAttribute("href") || a?.title || ""; if (!a || (a.tagName === "BUTTON" && !/\.\w{1,6}$/.test(href)) || /^([a-z][a-z0-9+.-]*:|#|\/)/i.test(href)) return; e.preventDefault(); e.stopPropagation(); if (sid) openTaskFile(sid, decodeURIComponent(href.replace(/^\.\//, "").split(/[?#]/)[0])); };
  return <div onClickCapture={open}><Markdown text={text} /></div>;
});

export function Words({ text, sid, lines = 6 }) { // a long message opens on a tap
  const t = useT(), [open, setOpen] = useState(false), long = text.length > lines * 60 || text.split("\n").length > lines + 1;
  return (
    <>
      <div className={`ofc-md ${long && !open ? "max-h-[7.6rem] overflow-hidden [mask-image:linear-gradient(#000_72%,transparent)]" : ""}`}><Quote text={text} sid={sid} /></div>
      {long && <button type="button" onClick={() => setOpen(!open)} className="mt-0.5 flex items-center gap-1 text-[12px] font-medium text-accent">{t(open ? "ofc_less" : "ofc_more")}<ChevronDown size={13} className={open ? "rotate-180" : ""} /></button>}
    </>
  );
}

export const Dots = () => <span className="flex shrink-0 gap-0.5" aria-hidden>{[0, 1, 2].map((i) => <i key={i} className="h-1.5 w-1.5 animate-bounce rounded-full bg-accent motion-reduce:animate-none" style={{ animationDelay: `${i * 0.14}s` }} />)}</span>;
export const Typing = ({ who }) => { const t = useT(); return <div role="status" className="fade-in mt-3 flex items-center gap-2.5"><Face look={who.look} size={32} /><span className="flex items-center gap-2 rounded-2xl rounded-ss-md bg-hover px-3 py-2 text-[12.5px] text-muted"><Dots />{t("ofc_typing", { name: who.name })}</span></div>; };

// under the user's own message: whether the work heard of it too, and what to do when the task is over
export function Sent({ h, floor }) {
  const t = useT(), st = useStore.getState(), [gone, setGone] = useState(false);
  if (!["work", "aside", "later", "lost", "over"].includes(h.sent)) return null;
  const I = ["work", "aside"].includes(h.sent) ? CheckCheck : h.sent === "lost" ? TriangleAlert : Clock;
  return (
    <span className={`mt-1 flex items-center gap-1 pe-1 text-[11px] ${["work", "aside"].includes(h.sent) ? "text-ok" : h.sent === "lost" ? "text-danger" : "text-subtle"}`}><I size={12} />{t(`ofc_sent_${h.sent}`)}
      {h.sent === "over" && !gone && <button type="button" onClick={() => { setGone(true); (floor.meta.task ? api.post("/api/office/again", { sid: floor.meta.session, text: h.text, to: floor.people[h.to]?.person || "" }) : st.officeSend(h.text, floor.meta.session)).catch((e) => { setGone(false); say(e); }); }} className="ms-1 rounded-full bg-accent-soft px-2 py-0.5 font-medium text-accent">{t("ofc_go_on")}</button>}</span>
  );
}

// under a word between two of the team: what became of it, and what the other one said to it
const FATE = { sent: [Check, "text-subtle", "ofc_st_sent"], read: [CheckCheck, "text-subtle", "ofc_st_read"], answered: [CheckCheck, "text-ok", "ofc_st_answered"], late: [Clock, "text-warn", "ofc_st_late"], open: [Clock, "text-warn", "ofc_st_open"] };
export const fateOf = (m) => (m.answered ? "answered" : m.late ? (m.to === "lead" ? "open" : "late") : (m.seen || []).includes(m.to) || (m.got || []).includes(m.to) ? "read" : "sent");
export function Fate({ state, react, who }) {
  const t = useT(), f = FATE[state];
  if (!f) return null;
  const I = f[0];
  return (
    <div className="mt-1 min-w-0">
      {react && <div className="mb-1 ms-1.5 border-s-2 border-line ps-2.5 text-[12.5px] leading-relaxed text-muted [overflow-wrap:anywhere]" dir="auto">{who && <span className="font-medium text-fg">{who}: </span>}{react}</div>}
      <span className={`flex items-center gap-1 ps-1 text-[11px] ${f[1]}`}><I size={12} />{t(f[2])}</span>
    </div>
  );
}

// a report's heading, wherever its first lines have it ("I am done, here is the report" stands before it), and the rest
const HEAD = /^\s*#{1,3}\s+(.+?)\s*#*\s*$/m;
function parted(text) {
  const m = HEAD.exec(text), near = m && m.index < 400 && !text.slice(0, m.index).includes("```");
  const before = near ? text.slice(0, m.index).replace(/^\s*-{3,}\s*$/gm, "").trim() : "";
  return { title: near ? m[1].replace(/[*_`]/g, "") : "", body: (near ? `${before.length > 160 ? `${before}\n\n` : ""}${text.slice(m.index + m[0].length)}` : text).trim() };
}

// a member's report: a card with its head, the first lines and the files; the whole text opens in a window of its own
// What the team hands to the user: a card of its own, the whole text to read, the files at the foot, a wide window on a tap
export function Result({ text, files, sid, who, at, took }) {
  const t = useT(), [open, setOpen] = useState(false), [copied, setCopied] = useState(false);
  const copy = () => navigator.clipboard?.writeText(text).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1500); }).catch(() => {});
  const tool = "grid h-8 w-8 shrink-0 place-items-center rounded-lg text-muted transition hover:bg-hover hover:text-fg";
  const copyIt = <button type="button" onClick={copy} title={t("copy")} aria-label={t("copy")} className={tool}>{copied ? <Check size={15} className="text-ok" /> : <Copy size={15} />}</button>;
  return (
    <div className="overflow-hidden rounded-2xl border border-line bg-elev shadow-sm">
      <div className="flex items-center gap-2.5 border-b border-line py-2 pe-2 ps-3.5">
        <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-ok/12 text-ok"><CheckCheck size={15} /></span>
        <span className="min-w-0 flex-1 leading-tight"><span className="block text-[13px] font-semibold">{t("ofc_result")}</span>{(took > 0 || files.length > 0) && <span className="mt-0.5 block truncate text-[11.5px] tabular-nums text-subtle">{[took > 0 && fmtDur(t, took * 1000), files.length > 0 && t("files_n", { n: files.length })].filter(Boolean).join(" · ")}</span>}</span>
        {copyIt}<button type="button" onClick={() => setOpen(true)} title={t("ofc_wide")} aria-label={t("ofc_wide")} className={tool}><Maximize2 size={14} /></button>
      </div>
      <div className="ofc-md tbl-fit px-3.5 py-3 text-[13.5px] leading-relaxed [overflow-wrap:anywhere]" dir="auto"><Quote text={text} sid={sid} /></div>
      {files.length > 0 && <div className="border-t border-line bg-panel/60 px-3.5 py-3"><Files files={files} sid={sid} max={8} /></div>}
      {open && <Modal title={t("ofc_result")} sub={[who.name, who.job, clockAt(at)].filter(Boolean).join(" · ")} face={<Face look={who.look} size={40} />} width="max-w-4xl" onClose={() => setOpen(false)} actions={copyIt} footer={files.length > 0 && <div className="me-auto min-w-0"><Files files={files} sid={sid} max={12} /></div>}>
        <div className="doc-md tbl-fit" dir="auto"><Quote text={text} sid={sid} /></div></Modal>}
    </div>
  );
}

export function Report({ text, files, sid, who, at, onSteps }) {
  const t = useT(), [open, setOpen] = useState(false), [copied, setCopied] = useState(false), { title, body } = useMemo(() => parted(text), [text]), long = body.length > 420 || body.split("\n").length > 8, steps = onSteps && who.steps > 0;
  const copy = () => navigator.clipboard?.writeText(text).then(() => { setCopied(true); setTimeout(() => setCopied(false), 1500); }).catch(() => {});
  return (
    <div className="overflow-hidden rounded-2xl border border-line bg-elev">
      <div className="flex items-center gap-2 border-b border-line px-3.5 py-2.5"><FileStack size={15} className="shrink-0 text-accent" /><span className="min-w-0 flex-1 truncate text-[13px] font-semibold" dir="auto">{title || t("team_report")}</span>
        {long && <button type="button" onClick={() => setOpen(true)} title={t("ofc_report_open")} aria-label={t("ofc_report_open")} className="grid h-7 w-7 place-items-center rounded-lg text-muted hover:bg-hover hover:text-fg"><Maximize2 size={14} /></button>}</div>
      {body && <div className={`ofc-md tbl-fit px-3.5 py-3 ${long ? "max-h-48 overflow-hidden [mask-image:linear-gradient(#000_70%,transparent)]" : ""}`} dir="auto"><Quote text={body} sid={sid} /></div>}
      {(files?.length > 0 || long || steps) && <div className="space-y-2.5 border-t border-line px-3.5 py-2.5">
        {files?.length > 0 && <Files files={files} sid={sid} />}
        {(long || steps) && <div className="flex flex-wrap gap-x-4 gap-y-1.5">{long && <button type="button" onClick={() => setOpen(true)} className="text-[12px] font-medium text-accent hover:underline">{t("ofc_report_open")}</button>}{steps && <button type="button" onClick={onSteps} className="text-[12px] font-medium text-accent hover:underline">{t("team_steps", { n: who.steps })}</button>}</div>}
      </div>}
      {open && <Modal title={title || t("team_report")} sub={[who.name, who.job, clockAt(at)].filter(Boolean).join(" · ")} face={<Face look={who.look} size={40} />} width="max-w-3xl" onClose={() => setOpen(false)}
        actions={<button type="button" onClick={copy} title={t("copy")} aria-label={t("copy")} className="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-muted hover:bg-hover hover:text-fg">{copied ? <Check size={16} className="text-ok" /> : <Copy size={16} />}</button>}
        footer={(files?.length > 0 || steps) && <><div className="me-auto min-w-0">{files?.length > 0 && <Files files={files} sid={sid} />}</div>{steps && <Button onClick={() => { setOpen(false); onSteps(); }}>{t("team_steps", { n: who.steps })}</Button>}</>}>
        <div className="doc-md tbl-fit" dir="auto"><Quote text={body} sid={sid} /></div></Modal>}
    </div>
  );
}
