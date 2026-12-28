import { dec } from "../lib/num";
import { memo, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";

import { api } from "../lib/api";
import { copyText } from "../lib/clipboard";
import { liveFiles } from "../lib/changes";
import { providerHint, stripActionEcho } from "../lib/errors";
import { formatTokens } from "../lib/fileTypes";
import { ArrowDown, Brain, Check, ListChecks, Copy, CornerDownRight, FileUp, Folder, Laptop, MessageSquare, Loader2, MessageSquarePlus, MessageSquareText, RotateCw, ShieldAlert, Square, Trash2, Volume2, WifiOff, Hourglass, Zap } from "lucide-react";
import TaskBoard from "./TaskBoard";
import ChangesCard from "./ChangesCard";
import { BookmarkButton, RecentChats, SavedAnswers } from "./ChatBits";
import { onSpeech, speak, speakingId, speechOpts, speechSupported, stopSpeech } from "../lib/speech";
import { PlaceButton } from "./PlacePicker";
import { useStore, useT } from "../lib/store";
import Markdown from "./Markdown";
import ThinkText from "./ThinkText";
import Collapsible from "./Collapsible";
import ActivityTrace, { DiffView, fmtDur, isAppNote, shotsOf } from "./ActivityTrace";
import Composer from "./Composer";
import { Thinking, Logo } from "./Brand";
import { FileChip } from "./ui";
import { SentChips, chipsFromText } from "./ComposerModes";
import { ErrorNote } from "./Feedback";
import FactoryBoard from "./FactoryBoard";
import Broken from "./Broken";
import TodoList from "./TodoList";
import RecordCard, { recordOf } from "./RecordCard";
import { DocCard } from "./DocPreview";
import OutputGallery from "./OutputGallery";
import UndoCard from "./UndoCard";
import MemoryCard from "./MemoryCard";

// Screenshots already show inline in the step trace, so the gallery under the answer leaves them out.
// (the step shows the app's own copy in .aiiq/shots; the file the tool wrote is data.path)
const withoutShots = (outputs, steps) => {
  const shots = new Set(shotsOf(steps).flatMap((s) => [s.data.screenshot, s.data.path].filter(Boolean)));
  return shots.size ? (outputs || []).filter((p) => !shots.has(p)) : outputs;
};
// Web Factory: the app's own page and asset files (index.html, favicon.svg...) are served by its server; opened as
// files they have no styles or data ("index.html" with no design, 2026-12-16). The app opens from Live preview.
const APP_ASSET = /\.(html?|css|m?js|svg|ico|webmanifest)$/i;
const factoryOutputs = (outputs, factory) => (factory ? (outputs || []).filter((p) => !APP_ASSET.test(p)) : outputs);

// What a file write will change, shown before the user decides: new file, overwrite, edit or deletion.
function ChangePreview({ p }) {
  const t = useT();
  const [full, setFull] = useState(false);
  return (
    <div>
      <div className="mb-1.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs">
        <span className={`rounded-md px-1.5 py-0.5 font-medium ${p.kind === "delete" ? "bg-danger/10 text-danger" : p.kind === "new" ? "bg-ok/10 text-ok" : "bg-accent-soft text-accent"}`}>
          {t(`preview_${p.kind}`)}</span>
        <span className="min-w-0 truncate font-mono text-muted" title={p.path}>{p.path}</span>
        {!p.binary && <span className="font-mono tabular-nums"><span className="text-ok">+{p.added}</span> <span className="text-danger">−{p.removed}</span></span>}
        {p.diff && <button onClick={() => setFull(!full)} className="ms-auto text-accent hover:underline">{t(full ? "preview_collapse" : "preview_expand")}</button>}
      </div>
      {p.binary ? <div className="rounded-xl bg-elev p-2.5 text-xs text-muted">{t("preview_binary")}</div>
        : p.diff ? <DiffView diff={p.diff} height={full ? "max-h-[70vh]" : "max-h-72"} />
        : <div className="rounded-xl bg-elev p-2.5 text-xs text-muted">{t("preview_empty")}</div>}
      {p.truncated && <div className="mt-1 text-[11px] text-subtle">{t("preview_truncated")}</div>}
    </div>
  );
}

const Approval = memo(function Approval({ sid, a }) {
  const t = useT();
  const op = a.op || {};
  const label = t(`appr_${a.category}`);
  const category = label.startsWith("appr_") ? a.category : label;
  return (
    <div className="fade-in my-2 rounded-2xl border border-warn/40 bg-warn/10 p-3 text-[13px]">
      <div className="mb-1.5 flex items-center gap-1.5 font-semibold text-warn"><ShieldAlert size={15} /> {t("approval_needed")} · {category}</div>
      {a.preview ? <ChangePreview p={a.preview} /> : op.tool === "handoff" ? (
        // a local task going on with a cloud model: said in words, not the raw operation (user 2026-12-22)
        <div className="space-y-1 leading-snug text-fg">
          {op.role && t(`mm_role_${op.role}`) !== `mm_role_${op.role}` && <p className="font-medium">{t("appr_handoff_role", { role: t(`mm_role_${op.role}`), model: op.model })}</p>}
          <p>{t("appr_handoff_text", { model: op.model })}</p>
        </div>
      ) : (
        <pre className="max-h-48 overflow-auto whitespace-pre-wrap rounded-xl bg-elev p-2.5 font-mono text-xs">
          {op.command || op.path || op.url || op.query || (op.server ? [`${op.server} · ${op.name}`, Object.keys(op.arguments || {}).length ? JSON.stringify(op.arguments, null, 2) : ""].filter(Boolean).join("\n") : JSON.stringify(op, null, 2))}
        </pre>
      )}
      {op.cwd && <div className="mt-1 truncate font-mono text-[11px] text-subtle">{op.cwd}</div>}
      {op.place && <div className="mt-1 truncate text-[11.5px] font-medium text-accent">{op.place}</div>}
      <div className="mt-2.5 flex gap-2">
        <button onClick={() => useStore.getState().answerApproval(sid, a, true)} className="rounded-xl bg-accent px-3.5 py-1.5 font-medium text-accent-fg">{t("approve")}</button>
        <button onClick={() => useStore.getState().answerApproval(sid, a, false)} className="rounded-xl border border-line bg-elev px-3.5 py-1.5 hover:bg-hover">{t("deny")}</button>
      </div>
    </div>
  );
});

// Documents the run generated (make_doc, or a script the model ran: meta.docs), shown as clickable cards under the answer.
// A document deleted later in the same task (moved, replaced) gets no card: its card opened "Not Found".
const docKey = (p) => String(p || "").replace(/\\/g, "/").replace(/^\.\//, "").toLowerCase();
const docsOf = (steps, made = []) => {
  const last = {};
  for (const s of steps || []) if (s.status === "done" && ["make_doc", "delete_file"].includes(s.data?.tool) && s.data.path) last[docKey(s.data.path)] = s.data.tool;
  const byKey = new Map();
  for (const p of [...(steps || []).filter((s) => s.status === "done" && s.data?.tool === "make_doc" && s.data.path).map((s) => s.data.path), ...(made || [])]) {
    const k = docKey(p);
    if (last[k] !== "delete_file" && !byKey.has(k)) byKey.set(k, p);
  }
  return [...byKey.values()];
};

// Read an answer aloud (browser speech synthesis); a second click stops it.
function SpeakButton({ m }) {
  const t = useT();
  const [on, setOn] = useState(speakingId() === m.id);
  useEffect(() => onSpeech((id) => setOn(id === m.id)), [m.id]);
  if (!speechSupported() || !m.content) return null;
  const prefs = useStore.getState().prefs;
  return (
    <button onClick={() => (on ? stopSpeech() : speak(m.id, m.content, speechOpts(prefs)))}
      title={t(on ? "voice_stop" : "voice_read")}
      className={`grid h-7 w-7 touch-lg place-items-center rounded-lg hover:bg-hover ${on ? "text-accent" : "text-subtle hover:text-fg"}`}>
      {on ? <Square size={12} fill="currentColor" /> : <Volume2 size={14} />}
    </button>
  );
}

// Copy / delete (and read aloud) under every message; shown on hover, always on touch screens.
function MessageActions({ m, align = "start" }) {
  const t = useT();
  const [copied, setCopied] = useState(false);
  const busy = useStore((s) => !!s.runs[s.sessionId] && m.role === "user" && s.messages.at(-1) === m);
  const copy = async () => {
    if (await copyText(m.content || "")) { setCopied(true); setTimeout(() => setCopied(false), 1400); }
    else useStore.getState().notify(t("copy_failed"), "warn");
  };
  const btn = "grid h-7 w-7 touch-lg place-items-center rounded-lg text-subtle hover:bg-hover hover:text-fg";
  return (
    <div className={`msg-actions mt-1 flex items-center gap-0.5 ${align === "end" ? "justify-end" : ""}`}>
      {m.content && <button onClick={copy} title={t("copy")} className={btn}>{copied ? <Check size={14} className="text-ok" /> : <Copy size={14} />}</button>}
      {m.role === "assistant" && <SpeakButton m={m} />}
      {m.role === "assistant" && <BookmarkButton m={m} className={btn} />}
      <button onClick={() => useStore.getState().deleteMessage(m)} disabled={busy}
        title={t("delete")} className={`${btn} hover:!text-danger disabled:opacity-30`}><Trash2 size={14} /></button>
      <button onClick={() => useStore.getState().startSelect(m)}
        title={t("select_messages")} className={btn}><ListChecks size={14} /></button>
    </div>
  );
}

// A message the user wrote while a task ran. It stands where the model read it, between the steps before and after it.
function SteerBubble({ text, attachments, at, m, said }) {
  const t = useT();
  const time = at ? new Date(at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "";
  return (
    <div className="msg my-4 flex flex-col items-end gap-1.5" data-mid={m?.id}>
      {attachments?.length > 0 && <div className="flex max-w-[90%] flex-wrap justify-end gap-1.5">{attachments.map((a, i) => <FileChip key={i} file={a} compact />)}</div>}
      <Collapsible className="msg-body max-w-[90%] rounded-3xl rounded-ee-lg bg-hover px-4 py-2.5 sm:max-w-[80%]"><Markdown text={text || ""} mentions /></Collapsible>
      <div className="flex items-center gap-1 pe-1 text-[11.5px] text-subtle">
        <CornerDownRight size={12} className="rtl:-scale-x-100" />{t("steer_label")}{time && <span className="tabular-nums">· {time}</span>}
      </div>
      {m && <MessageActions m={m} align="end" />}
      {said && <div className="me-auto max-w-[90%] rounded-3xl rounded-es-lg border border-line bg-elev px-4 py-2.5 sm:max-w-[80%]"><Markdown text={said} /></div>}
    </div>
  );
}

const isSteer = (x) => x.kind === "note" && x.title === "steer";
// The stored message of a steering step: its id, or (older chats) the moment it arrived.
const steerKey = (x) => (x.data?.mid ? `#${x.data.mid}` : `@${x.data?.received_at}`);

// A task from top to bottom: its steps, cut where the user's messages were read and where an answer was finished before
// the task went on. texts: the exact text of those answers (a stored message), else the steps' own.
function Timeline({ steps, texts, live, timing, model, ...rest }) {
  const parts = useMemo(() => {
    const out = [];
    let kept = 0;
    for (const x of steps || []) {
      if (isSteer(x)) out.push({ id: x.id, user: x });
      else if (x.data?.kept && x.kind === "note" && (live || texts)) { out.push({ id: x.id, text: texts ? texts[kept] : x.detail }); kept += 1; }
      else if (out.at(-1)?.steps) out.at(-1).steps.push(x);
      else out.push({ id: `s-${x.id}`, steps: [x] });
    }
    return out;
  }, [steps, texts, live]);
  const cut = parts.length > 1;
  const lastSteps = parts.findLastIndex((p) => p.steps);
  const n = parts.length - 1;
  return parts.map((p, i) => (p.user ? <SteerBubble key={p.id} text={p.user.detail} attachments={p.user.data?.attachments?.filter((a) => !a.studio)} at={p.user.data?.received_at} said={p.user.data?.said} />
    : p.steps ? <ActivityTrace key={p.id} steps={p.steps} part={cut} all={i === lastSteps ? steps : undefined} model={model} timing={i === lastSteps ? timing : undefined}
      live={live && i === n} {...(live && i === n ? rest : {})} />
      : p.text ? <div key={p.id} className="msg-body my-3"><Markdown text={p.text} /></div> : null));
}

// What the model said to a message written meanwhile stands under that message: not once more in the text.
const unsaid = (text, steps, live) => (steps || []).reduce((out, x) => {
  const said = isSteer(x) && x.data?.said;
  const rest = said && out?.includes(said) ? out.replace(said, () => "").replace(/\n{3,}/g, "\n\n").trim() : "";
  return rest || (live && said && out?.includes(said) ? "" : out);
}, text);

// The answers that lead a stored message were already shown between the steps: what is left is the final one.
const SEP = "\n\n---\n\n";
function answerParts(m, content = m.content) {
  const lens = m.meta?.kept;
  if (!lens?.length || !content) return [undefined, content];
  const texts = [];
  let at = 0;
  for (const len of lens) { texts.push(content.slice(at, at + len)); at += len + SEP.length; }
  return [texts, content.slice(at)];
}

// Under an unfinished task: go on from its saved progress. Shown only when the server says there is one (Sorun 40).
// A task that stopped at a limit says which one, and offers more budget or an end (Sorun 39).
// Beside a model that does not answer (queued or broken on its provider's side): a model that answers right now, really asked
// just before. While the task runs it goes on with that model; after it ended, the saved task is resumed with it.
function FasterModel({ sid, than, className = "", go }) {
  const t = useT();
  const [alt, setAlt] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    let on = true;
    api.get(`/api/models/fast?than=${encodeURIComponent(than)}`).then((r) => on && setAlt(r.model ? r : {})).catch(() => on && setAlt({}));
    return () => { on = false; };
  }, [than]);
  if (!alt?.model) return null;
  const pick = async () => {
    setBusy(true);
    try {
      await useStore.getState().selectModel(alt.model);
      if (go) go(); else await api.post(`/api/sessions/${sid}/switch_model`, { model: alt.model });
    } catch (e) { useStore.getState().notify(e.message, "error"); setBusy(false); }
  };
  return (
    <button onClick={pick} disabled={busy} className={`inline-flex max-w-full items-center gap-1.5 rounded-xl border border-accent/40 bg-accent/10 px-3 py-1.5 text-[13px] font-medium text-accent hover:bg-accent/15 disabled:opacity-60 ${className}`}>
      {busy ? <Loader2 size={13} className="animate-spin" /> : <Zap size={13} />}
      <span className="truncate">{t("fast_go_on", { model: alt.model.split("/").pop().replace(/^[^:]*:/, "") })}</span>
      <span className="shrink-0 text-[11.5px] font-normal opacity-80">{dec(alt.ms / 1000, 1)} {t("unit_s")}</span>
    </button>
  );
}

// The request arrived, but the provider has put it in the queue of this model: said plainly, with a way out.
function QueueNotice({ sid, step }) {
  const t = useT();
  const d = step.data || {};
  return (
    <div className="fade-in my-2 rounded-2xl border border-line bg-panel/60 px-3.5 py-2.5 text-[13px]">
      <div className="flex items-center gap-2 font-medium"><Hourglass size={14} className="shrink-0 text-warn" />{t("queue_title", { s: d.seconds || d.idle })}</div>
      <div className="mt-0.5 text-[12.5px] leading-snug text-muted">{t("queue_text", { model: String(d.model).split("/").pop() })}</div>
      <FasterModel sid={sid} than={d.model} className="mt-2" />
    </div>
  );
}

function ResumeBar({ m }) {
  const t = useT();
  const b = m.meta?.budget;
  const go = (budgetAdd) => useStore.getState().send(t("continue_prompt"), { resume: true, budgetAdd });
  const cls = "inline-flex items-center gap-1.5 rounded-xl border border-line bg-elev px-3 py-1.5 text-[13px] font-medium hover:border-accent hover:text-accent";
  const slow = ["model_down", "model_closed", "timeout", "overloaded", "stalled"].includes(m.meta?.errorCode) && m.meta?.model;
  if (!b) return (
    <div className="mt-2 flex flex-wrap gap-2">
      {slow && <FasterModel than={m.meta.model} go={() => go(0)} />}
      <button onClick={() => go(0)} className={cls}><RotateCw size={13} /> {t("resume_task")}</button>
    </div>
  );
  return (
    <div className="mt-2 rounded-xl border border-warn/30 bg-warn/5 px-3 py-2.5">
      <div className="text-[12.5px] text-muted">{b.text}</div>
      <div className="mt-2 flex flex-wrap gap-2">
        <button onClick={() => go(b.limit === "tokens" ? b.add : 0)} className={cls}>
          <RotateCw size={13} /> {t(`budget_more_${b.limit}`, { n: b.limit === "tokens" ? formatTokens(b.add) : b.add })}
        </button>
        <button onClick={() => useStore.getState().finishTask(m)} className={cls}><Check size={13} /> {t("budget_finish")}</button>
      </div>
    </div>
  );
}

const Message = memo(function Message({ m, last }) {
  const t = useT();
  if (m.role === "user" && m.meta?.steer) return <SteerBubble m={m} text={m.content} attachments={m.meta.attachments?.filter((a) => !a.studio)} at={m.meta.received_at} />;
  if (m.role === "user" && m.meta?.app_event) {
    // A background job (download, install) ended and woke the chat: written by the app, not by the user
    return (
      <div className="msg my-1 rounded-xl border border-line bg-panel/60 px-3 py-1.5 text-[12.5px] text-muted" data-mid={m.id}>
        <div className="mb-0.5 text-[11px] font-semibold uppercase tracking-wide text-accent">{t("job_wake_label")}</div>
        <Collapsible max={90} className="break-words"><Markdown text={m.content || ""} /></Collapsible>
      </div>
    );
  }
  if (m.role === "user") {
    const atts = (m.meta?.attachments || []).filter((a) => !a.studio);
    const chips = m.meta?.chips?.length ? m.meta.chips : chipsFromText(t, m.content);
    const strip = chips.find((c) => c.strip)?.strip;
    const body = strip && m.content?.startsWith(strip) ? m.content.slice(strip.length).trim() : m.content;
    return (
      <div className="msg flex flex-col items-end gap-1.5" data-mid={m.id}>
        {atts.length > 0 && <div className="flex max-w-[90%] flex-wrap justify-end gap-1.5">{atts.map((a, i) => <FileChip key={i} file={a} compact />)}</div>}
        <SentChips chips={chips} />
        {body && (
          <Collapsible className="msg-body max-w-[90%] rounded-3xl rounded-ee-lg bg-hover px-4 py-2.5 sm:max-w-[80%]">
            <Markdown text={body} mentions />
          </Collapsible>
        )}
        <MessageActions m={m} align="end" />
      </div>
    );
  }
  const [record, rest] = recordOf(m);
  const [texts, whole] = answerParts(m, rest);
  const final = unsaid(whole, m.meta?.steps);
  return (
    <div className="msg" data-mid={m.id}>
      <Timeline steps={m.meta?.steps} texts={texts} timing={m.meta?.timing} model={m.meta?.model} />
      <TaskBoard steps={m.meta?.steps} />
      {final && <div className="msg-body"><Markdown text={final} /></div>}
      {record && <RecordCard record={record} />}
      {m.meta?.factory ? <FactoryBoard todos={m.meta.todos} /> : <TodoList todos={m.meta?.todos} folded={!!record} />}
      {docsOf(m.meta?.steps, m.meta?.docs).length > 0 && <div className="mt-3 flex flex-wrap gap-2">{docsOf(m.meta.steps, m.meta.docs).map((p) => <DocCard key={p} path={p} />)}</div>}
      <OutputGallery paths={factoryOutputs(withoutShots(m.meta?.outputs, m.meta?.steps), m.meta?.factory)} steps={m.meta?.steps} />
      {m.meta?.changes?.files?.length > 0 && <ChangesCard changes={m.meta.changes} steps={m.meta?.steps} />}
      {m.meta?.error && <ErrorNote code={m.meta.errorCode} message={m.meta.error} />}
      {m.meta?.status === "cancelled" && <div className="text-[13px] text-subtle">{t("cancelled")}</div>}
      {m.meta?.undo && <UndoCard undo={m.meta.undo} />}
      <MemoryCard m={m} />
      {last && m.meta?.resumable && <ResumeBar m={m} />}
      <MessageActions m={m} />
    </div>
  );
});

// Select mode (the "select" button under a message): a checkbox at every message, a click anywhere on one toggles it.
// Messages still being saved (a live id) cannot be picked until the chat reloads them.
function Selectable({ m, children }) {
  const sel = useStore((s) => s.msgSel);
  if (!sel) return children;
  const ok = typeof m.id === "number";
  const picked = sel.has(m.id);
  return (
    <div onClick={async () => { if (ok) return useStore.getState().toggleSel("msgSel", m.id); await useStore.getState().syncIds(useStore.getState().sessionId); }}
      className={`-mx-2 flex cursor-pointer gap-2 rounded-2xl px-2 py-1 transition ${picked ? "bg-accent-soft/60 ring-1 ring-accent/40" : "hover:bg-hover/60"} ${ok ? "" : "opacity-60"}`}>
      <span className={`mt-2 grid h-[18px] w-[18px] shrink-0 place-items-center rounded-md border ${picked ? "border-accent bg-accent text-accent-fg" : "border-line bg-elev"}`}>
        {picked && <Check size={12} strokeWidth={3} />}
      </span>
      <div className="pointer-events-none min-w-0 flex-1 select-none [&_.msg-actions]:hidden">{children}</div>
    </div>
  );
}

// The bar of select mode: how many are picked, select all / none, delete the selection, delete the whole chat
// history (messages, summaries, saved progress), cancel.
function SelectBar({ messages }) {
  const t = useT();
  const sel = useStore((s) => s.msgSel);
  if (!sel) return null;
  const st = useStore.getState();
  const ids = messages.map((m) => m.id).filter((x) => typeof x === "number");
  const all = sel.size === ids.length && ids.length > 0;
  return (
    <div className="sticky top-2 z-20 mb-3 flex flex-wrap items-center gap-1.5 rounded-2xl border border-line bg-elev/95 px-3 py-2 text-[12.5px] shadow-lg backdrop-blur">
      <span className="me-auto font-medium">{t("selected_n", { n: sel.size })}</span>
      <button onClick={() => useStore.setState({ msgSel: all ? new Set() : new Set(ids) })} className="rounded-lg px-2 py-1 hover:bg-hover">{t(all ? "select_none" : "select_all")}</button>
      <button onClick={() => st.deleteMessages(false)} disabled={!sel.size}
        className="flex items-center gap-1 rounded-lg bg-danger/10 px-2 py-1 font-medium text-danger hover:bg-danger/20 disabled:opacity-40"><Trash2 size={13} />{t("delete_selected")}</button>
      <button onClick={() => st.deleteMessages(true)} className="rounded-lg px-2 py-1 text-danger hover:bg-danger/10">{t("delete_all_messages")}</button>
      <button onClick={() => useStore.setState({ msgSel: null })} className="rounded-lg px-2 py-1 text-muted hover:bg-hover">{t("cancel")}</button>
    </div>
  );
}

// Text selected in a message: a floating "Add to chat" button; with an optional comment it becomes a quote that
// goes with the next message. It closes when the selection goes away or on a click elsewhere.
function SelectionAsk({ root }) {
  const t = useT();
  const [sel, setSel] = useState(null); // { text, messageId, x, y }
  const [commenting, setCommenting] = useState(false);
  const [comment, setComment] = useState("");
  const box = useRef(null);
  const read = useCallback(() => {
    const s = getSelection();
    if (!s || s.isCollapsed || !s.rangeCount) return null;
    const text = s.toString().trim();
    const a = s.anchorNode?.parentElement?.closest?.("[data-mid]"), f = s.focusNode?.parentElement?.closest?.("[data-mid]");
    if (!text || !a || a !== f || !root.current?.contains(a)) return null;
    const r = s.getRangeAt(0).getBoundingClientRect();
    return { text: text.slice(0, 4000), messageId: a.dataset.mid, x: r.left + r.width / 2, y: r.top };
  }, [root]);
  useEffect(() => {
    const el = root.current;
    const up = () => setTimeout(() => { if (!commenting) setSel(read()); }, 0);
    const change = () => { if (!commenting && getSelection()?.isCollapsed) setSel(null); };
    const down = (e) => {
      if (box.current && !box.current.contains(e.target)) { if (commenting) setSel(null); setCommenting(false); setComment(""); }
    };
    const esc = (e) => { if (e.key === "Escape") { setSel(null); setCommenting(false); } };
    const scroll = () => { if (!commenting) setSel(null); };
    el?.addEventListener("mouseup", up);
    el?.addEventListener("keyup", up);
    el?.addEventListener("scroll", scroll);
    document.addEventListener("selectionchange", change);
    document.addEventListener("mousedown", down);
    document.addEventListener("keydown", esc);
    return () => {
      el?.removeEventListener("mouseup", up); el?.removeEventListener("keyup", up); el?.removeEventListener("scroll", scroll);
      document.removeEventListener("selectionchange", change); document.removeEventListener("mousedown", down);
      document.removeEventListener("keydown", esc);
    };
  }, [read, commenting, root]);
  if (!sel) return null;
  const add = () => {
    useStore.getState().addQuote({ text: sel.text, comment: comment.trim(), messageId: sel.messageId });
    setSel(null); setCommenting(false); setComment("");
    getSelection()?.removeAllRanges();
    dispatchEvent(new CustomEvent("aiiq:focus-composer"));
  };
  const left = Math.min(Math.max(12, sel.x), innerWidth - 12);
  return (
    <div ref={box} style={{ left, top: Math.max(8, sel.y - 8) }} onMouseDown={(e) => { if (!commenting) e.preventDefault(); }}
      className="fade-in fixed z-50 -translate-x-1/2 -translate-y-full">
      {commenting ? (
        <div className="flex w-[min(360px,90vw)] items-center gap-1.5 rounded-2xl border border-line bg-elev p-1.5 ps-3 shadow-xl">
          <input autoFocus value={comment} onChange={(e) => setComment(e.target.value)} placeholder={t("quote_comment_ph")}
            onKeyDown={(e) => { if (e.key === "Enter") add(); }} className="min-w-0 flex-1 bg-transparent text-[13px] outline-none placeholder:text-subtle" />
          <button onClick={add} title={t("add_to_chat")} className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-fg text-bg"><Check size={14} /></button>
        </div>
      ) : (
        <div className="flex items-center overflow-hidden rounded-xl border border-line bg-elev text-[12.5px] shadow-xl">
          <button onClick={add} className="flex items-center gap-1.5 px-2.5 py-1.5 font-medium hover:bg-hover"><MessageSquarePlus size={14} />{t("add_to_chat")}</button>
          <span className="h-5 border-s border-line" />
          <button onClick={() => setCommenting(true)} className="px-2.5 py-1.5 text-muted hover:bg-hover hover:text-fg">{t("add_comment")}</button>
        </div>
      )}
    </div>
  );
}

// A quote chip in the message box was clicked: its message scrolls into view and the quoted words blink.
function findRange(body, text) {
  const walker = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
  const nodes = [];
  let all = "";
  for (let n = walker.nextNode(); n; n = walker.nextNode()) { nodes.push([n, all.length]); all += n.data; }
  // compare with whitespace collapsed; map each kept character back to its raw index
  let hay = "";
  const map = [];
  for (let i = 0; i < all.length; i++) {
    const ws = /\s/.test(all[i]);
    if (ws && hay.endsWith(" ")) continue;
    map.push(i);
    hay += ws ? " " : all[i];
  }
  const needle = text.replace(/\s+/g, " ").trim().slice(0, 300);
  const at = hay.indexOf(needle);
  if (at < 0 || !needle) return null;
  const startRaw = map[at], endRaw = map[at + needle.length - 1];
  const pos = (raw) => { for (let k = nodes.length - 1; k >= 0; k--) if (nodes[k][1] <= raw) return [nodes[k][0], raw - nodes[k][1]]; return null; };
  const a = pos(startRaw), b = pos(endRaw);
  if (!a || !b) return null;
  const r = new Range();
  r.setStart(a[0], a[1]);
  r.setEnd(b[0], Math.min(b[1] + 1, b[0].data.length));
  return r;
}

function useFlash(root) {
  const flash = useStore((s) => s.flash);
  useEffect(() => {
    if (!flash || !root.current) return;
    const el = root.current.querySelector(`[data-mid="${CSS.escape(String(flash.messageId))}"]`);
    if (!el) return;
    // a finished answer is read from its beginning; a quoted message is shown in the middle
    const tall = flash.done && el.offsetHeight > root.current.clientHeight * 0.8;
    el.scrollIntoView({ behavior: "smooth", block: tall ? "start" : "center" });
    if (flash.done) {
      el.classList.remove("flash-done");
      void el.offsetWidth;
      el.classList.add("flash-done");
      const end = setTimeout(() => el.classList.remove("flash-done"), 6500);
      return () => { clearTimeout(end); el.classList.remove("flash-done"); };
    }
    const body = el.querySelector(".msg-body") || el;
    body.classList.remove("flash-msg");
    void body.offsetWidth;
    body.classList.add("flash-msg");
    const hl = window.CSS?.highlights && window.Highlight;
    const range = hl ? findRange(body, flash.text) : null;
    let on = true, n = 0;
    const tick = () => {
      if (range) { if (on) CSS.highlights.set("aiiq-flash", new Highlight(range)); else CSS.highlights.delete("aiiq-flash"); }
      on = !on; n += 1;
    };
    tick();
    const iv = setInterval(() => { tick(); if (n > 7) { clearInterval(iv); if (range) CSS.highlights.set("aiiq-flash", new Highlight(range)); } }, 380);
    const off = setTimeout(() => { if (hl) CSS.highlights.delete("aiiq-flash"); body.classList.remove("flash-msg"); }, 6000);
    return () => { clearInterval(iv); clearTimeout(off); if (hl) CSS.highlights.delete("aiiq-flash"); };
  }, [flash, root]);
}


// The reasoning while the model thinks: the whole stream, not one sentence that was replaced again and again (it could
// not be followed). A box of fixed height that stays at the end as text arrives, unless the user scrolled up to read.
// It exists only while a thinking step is running: when thinking ends (an answer, a tool call, a timeout, an error)
// it goes, and the finished reasoning is in the "Thinking" step of the list.
// One box for everything it thinks and says while it works; between two steps the last words stay in it, dimmed: with every step it vanished
// and came back and the page jumped (user, 2026-12-26). It grows with the text at once. A shorter text gets a lower box, but only when it is still
// short a moment later (a new thought starts with one word and fills the box again), and it goes there softly: it used to keep its greatest height.
function LiveWords({ text, kind }) {
  const box = useRef(null);
  const stick = useRef(true);
  const inner = useRef(null);
  const shown = useThrottled(text, text.length > 12000 ? 120 : 0);
  useLayoutEffect(() => {
    const el = box.current, words = inner.current;
    let later = 0;
    const need = () => { const c = getComputedStyle(el); return Math.min(words.offsetHeight + parseFloat(c.paddingTop) + parseFloat(c.paddingBottom), parseFloat(c.maxHeight)); };
    const fit = () => {
      const h = need();
      if (h >= el.offsetHeight - 1 || !el.style.height) { clearTimeout(later); later = 0; el.style.height = `${h}px`; }
      else if (!later) later = setTimeout(() => { later = 0; el.style.height = `${need()}px`; }, 1200);
      if (stick.current) el.scrollTop = el.scrollHeight;
    };
    fit();
    const watch = new ResizeObserver(fit);
    watch.observe(words);
    return () => { watch.disconnect(); clearTimeout(later); };
  }, []);
  const onScroll = () => {
    const el = box.current;
    if (!el) return;
    stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 28;
    el.toggleAttribute("data-cut", el.scrollTop > 2);
  };
  const Icon = kind === "say" ? MessageSquareText : Brain;
  return (
    <div className="mb-1 ms-[7px] flex gap-2 border-s border-line py-1 ps-[17px]">
      <Icon size={13} className={`mt-[7px] shrink-0 ${kind === "think" ? "animate-pulse text-accent/70" : "text-subtle"}`} />
      <div ref={box} onScroll={onScroll} className={`think-live think-short note-md min-w-0 flex-1 transition-[opacity,height] duration-200 ${kind === "rest" ? "opacity-60" : ""}`}>
        <div ref={inner} className="flow-root">{kind === "say" ? <Markdown text={shown.trim()} live /> : <ThinkText text={shown.trim()} live />}</div>
      </div>
    </div>
  );
}

// A provider error the app is waiting out (rate limit, overload, server error): shown at once in the chat with the
// reason and a countdown, not only as a folded step, so a waiting task never looks frozen.
function RetryNotice({ step }) {
  const t = useT();
  const d = step.data || {};
  const end = useRef(0);
  const [, tick] = useState(0);
  // from when the wait began: coming back to the chat does not start it again
  if (!end.current) end.current = Math.min(Date.now(), step.ts ? step.ts * 1000 : Infinity) + (d.seconds || 0) * 1000;
  useEffect(() => { const i = setInterval(() => tick((n) => n + 1), 1000); return () => clearInterval(i); }, []);
  const left = Math.max(0, Math.ceil((end.current - Date.now()) / 1000));
  const k = `cd_${step.title}`;
  const label = t(k) === k ? step.title : t(k);
  if (d.until_online) {
    // This computer is offline: no countdown (it waits as long as it takes), the time without internet counts up.
    const gone = Math.max(0, Math.floor((Date.now() - (step.ts ? step.ts * 1000 : end.current)) / 1000));
    return (
      <div className="fade-in my-2 rounded-2xl border border-warn/40 bg-warn/10 px-3.5 py-2.5 text-[13px]">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 font-medium text-warn">
          <WifiOff size={14} className="animate-pulse" />
          <span>{t("step_retry_offline")}</span>
          <span className="font-normal text-muted">{fmtDur(t, gone * 1000)} · {label}</span>
        </div>
        <div className="mt-1 text-[12px] leading-snug text-muted">{t("err_offline")}</div>
      </div>
    );
  }
  return (
    <div className="fade-in my-2 rounded-2xl border border-warn/40 bg-warn/10 px-3.5 py-2.5 text-[13px]">
      <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 font-medium text-warn">
        <RotateCw size={14} className="animate-spin [animation-duration:2.5s]" />
        <span>{label}</span>
        <span className="font-normal text-muted">{t("retry_notice", { s: left, n: d.attempt || 1 })}</span>
      </div>
      {/* what it means in the user's language; the provider's own text only under "technical detail" */}
      <div className="mt-1 text-[12.5px] leading-snug text-muted">{providerHint(t, step.detail) || (t(`err_${step.title}`) !== `err_${step.title}` ? t(`err_${step.title}`) : t("err_generic"))}</div>
      {step.detail && (
        <details className="mt-1 text-[11px] text-subtle">
          <summary className="cursor-pointer select-none">{t("tech_detail")}</summary>
          <div className="mt-0.5 break-words font-mono">{step.detail}</div>
        </details>
      )}
    </div>
  );
}

// Files the running task has written so far (live; the full review card with diffs comes when it ends).
// The same counts as the review card (the sum of each operation), and the full diff view, which follows the task.
// The same grouped card as the final review, filled from the running task's steps and updated with each operation.
function LiveChanges({ steps }) {
  const list = useMemo(() => liveFiles(steps), [steps]);
  const changes = useMemo(() => ({ files: list }), [list]);
  if (!list.length) return null;
  return <div className="fade-in"><ChangesCard changes={changes} steps={steps} live /></div>;
}

// Only this component re-renders while a run streams.
// A long answer is parsed as Markdown again for every update: at 60 updates a second that grew slower with every
// paragraph (the whole text, each frame). Long texts are redrawn a few times a second instead; short ones at once.
function useThrottled(value, ms) {
  const [shown, setShown] = useState(value);
  const last = useRef(0);
  useEffect(() => {
    const wait = ms - (Date.now() - last.current);
    if (wait <= 0) { last.current = Date.now(); setShown(value); return undefined; }
    const timer = setTimeout(() => { last.current = Date.now(); setShown(value); }, wait);
    return () => clearTimeout(timer);
  }, [value, ms]);
  return ms > 0 ? shown : value;
}

function LiveRun({ sid }) {
  const live = useStore((s) => s.runs[sid]);
  const n = live?.text?.length || 0;
  const shownText = useThrottled(live?.text || "", n > 12000 ? 350 : n > 4000 ? 160 : 0);
  if (!live) return null;
  const run = shownText === live.text ? live : { ...live, text: shownText };
  const waiting = [...run.steps].reverse().find((x) => x.kind === "retry" && x.status === "running");
  const lastStep = run.steps[run.steps.length - 1];
  const queued = !run.error && !waiting && lastStep?.kind === "prepare" && lastStep.status === "running" && lastStep.data?.phase === "first"
    && !lastStep.data.local && (lastStep.data.seconds || 0) >= 12 ? lastStep : null;
  const running = run.steps.some((x) => x.status === "running");
  // The latest note only while nothing newer happened: a model that wrote "Here is my plan:" once and then worked
  // for an hour through thinking + tool steps kept showing that first note as if it were what it was saying now.
  // the app's own notes (a handoff, the language, memory) are in the steps already: never shown as what the model says
  const told = new Set(run.steps.filter(isSteer).map((x) => x.data?.said).filter(Boolean)); // stands under the user's message already
  const sinceSaid = run.steps.slice(run.steps.findLastIndex((x) => isSteer(x) && x.data?.said) + 1); // not back to words from before the answer
  const lastNoteAt = run.steps.findLastIndex((x) => x.kind === "note" && x.detail && !told.has(x.detail.trim()) && !isAppNote(x) && !isSteer(x) && !x.data?.kept);
  const workAfter = lastNoteAt >= 0 && run.steps.slice(lastNoteAt + 1).some((x) => !["prepare", "retry", "thinking"].includes(x.kind));
  const lastNote = lastNoteAt >= 0 && !workAfter ? run.steps[lastNoteAt] : null;
  // The slot shows the streaming text, else the latest note. While the model reasons, the live reasoning box shows the
  // whole stream instead - only while that thinking step is really running and is the latest activity (a retry, a
  // tool or an error after it means thinking is over: the box closed after a timeout only when the task ended).
  const lastIdx = run.steps.findLastIndex((x) => x.kind !== "prepare");
  const thinking = lastIdx >= 0 && run.steps[lastIdx].kind === "thinking" && run.steps[lastIdx].status === "running"
    && run.steps[lastIdx].detail ? run.steps[lastIdx] : null;
  // The words of a coding program that wait until its pages have been opened (runstate._emit): shown here as they come.
  const held = run.steps.findLast((x) => x.kind === "prepare" && x.status === "running" && x.data?.words)?.data.words || "";
  const text = unsaid(stripActionEcho(run.text), run.steps, true);
  // While no tool ran, a text longer than a sentence streams straight into the chat as the answer; a short line (the
  // sentence before a tool call) and everything written between tools stays in the slot under the steps.
  const tooled = run.steps.some((x) => !["thinking", "prepare", "retry", "fallback", "compress", "note"].includes(x.kind));
  const asAnswer = !tooled && text && (text.length > 160 || text.includes("\n"));
  // A coding program's text is never cleared between its steps: a thought that came after it is what happens now (with only
  // "no text yet" as the rule the box stood still at the first sentence for the whole task; finding 1488).
  const thinkLive = !!thinking && !run.error && (!(text || held) || !run.saidLast);
  const thoughtLast = !!text && run.saidLast === false; // and it stays there, dimmed, while the step it led to runs
  const slot = asAnswer || thinkLive || thoughtLast ? "" : [text, held].filter(Boolean).join("\n\n") || lastNote?.detail || "";
  const words = thinkLive ? thinking.detail : asAnswer ? held : slot || thoughtLast && run.steps.findLast((x) => x.kind === "thinking" && x.detail)?.detail || sinceSaid.findLast((x) => x.kind === "thinking" && x.detail || x.kind === "note" && x.detail && !told.has(x.detail.trim()) && !isAppNote(x) && !isSteer(x))?.detail || "";
  return (
    <div>
      <Timeline steps={run.steps} live started={run.started} tps={run.tps} tpsAt={run.tpsAt} tpsHold={run.tpsHold} budget={run.budget} />
      <TaskBoard steps={run.steps} />
      {run.approvals.map((a) => <Approval key={a.approval_id} sid={sid} a={a} />)}
      {words && <LiveWords key="words" text={words} kind={thinkLive ? "think" : slot ? "say" : "rest"} />}
      {asAnswer && <Markdown text={text} live />}
      {run.factory ? <FactoryBoard todos={run.todos} live /> : <TodoList todos={run.todos} live />}
      <LiveChanges steps={run.steps} />
      {queued && <QueueNotice sid={sid} step={queued} />}
      {waiting && !run.error && <RetryNotice key={waiting.id} step={waiting} />}
      {/* Before the first step: show that the task started (later the live step line shows the activity; toggling
          this indicator between steps made the chat blink). */}
      {!run.error && !running && !run.steps.length && !slot && !thinkLive && !asAnswer && run.approvals.length === 0 && <Thinking role={run.role} compact={false} />}
      {run.error && <ErrorNote code={run.errorCode} message={run.error} />}
    </div>
  );
}

function ScopeTabs() {
  const t = useT();
  const project = useStore((s) => s.projects.find((p) => p.id === s.projectId));
  const scope = useStore((s) => s.scope);
  const tab = (active) => `flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-[13px] transition ${active ? "border-line bg-elev font-medium shadow-sm" : "border-transparent text-muted hover:bg-hover"}`;
  return (
    <div className="flex flex-wrap items-center justify-center gap-2">
      {project && (
        <div className="flex flex-wrap justify-center gap-1.5 rounded-full bg-panel p-1">
          <button onClick={() => { useStore.setState({ scope: "project" }); useStore.getState().loadContext(); }} className={tab(scope === "project")}>
            <Folder size={14} /> {project.name}
          </button>
          <button onClick={() => useStore.setState({ scope: "computer" })} className={tab(scope === "computer")}>
            <MessageSquare size={14} /> {t("place_no_project")}
          </button>
        </div>
      )}
      <PlaceButton look="hero" />
    </div>
  );
}

// Scrolled up in a long chat: a round button above the message box brings the latest message back.
// While a task runs it shows the working dots, and the arrow on hover (always on touch screens).
function JumpButton({ live, onClick }) {
  const t = useT();
  return (
    <button onClick={onClick} title={t("jump_latest")} aria-label={t("jump_latest")}
      className="jump-in group absolute -top-12 left-1/2 z-30 grid h-9 w-9 -translate-x-1/2 place-items-center rounded-full border border-line bg-elev text-muted shadow-[0_4px_16px_rgb(0_0_0/0.12)] transition hover:border-accent/50 hover:text-fg">
      {live ? (
        <>
          <span className="flex gap-[3px] group-hover:hidden [@media(hover:none)]:hidden">
            {[0, 1, 2].map((i) => <span key={i} className="pulse-dot h-[5px] w-[5px] rounded-full bg-accent" style={{ animationDelay: `${i * 0.18}s` }} />)}
          </span>
          <ArrowDown size={16} className="hidden group-hover:block [@media(hover:none)]:block" />
        </>
      ) : <ArrowDown size={16} />}
    </button>
  );
}

// Reads a dropped folder entry recursively; each file keeps its path inside the folder as relPath.
const readTree = async (entry) => {
  if (entry.isFile) {
    const f = await new Promise((res, rej) => entry.file(res, rej));
    f.relPath = entry.fullPath.replace(/^\//, "");
    return [f];
  }
  const reader = entry.createReader();
  const out = [];
  for (;;) {
    const batch = await new Promise((res, rej) => reader.readEntries(res, rej));
    if (!batch.length) return out;
    for (const e of batch) out.push(...await readTree(e));
  }
};

// Drop zone over the whole chat: a full overlay while files are dragged in, then files and folders go to the composer.
function useDropZone() {
  const [over, setOver] = useState(false);
  const depth = useRef(0);
  const hasFiles = (e) => [...(e.dataTransfer?.types || [])].includes("Files") && !e.target.closest?.("[role=dialog]");
  const handlers = {
    onDragEnter: (e) => { if (!hasFiles(e)) return; e.preventDefault(); depth.current += 1; setOver(true); },
    onDragOver: (e) => { if (!hasFiles(e)) return; e.preventDefault(); e.dataTransfer.dropEffect = "copy"; },
    onDragLeave: (e) => { if (!hasFiles(e)) return; depth.current = Math.max(0, depth.current - 1); if (!depth.current) setOver(false); },
    onDrop: async (e) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      depth.current = 0;
      setOver(false);
      const entries = [...e.dataTransfer.items].map((i) => i.webkitGetAsEntry?.()).filter(Boolean);
      const plain = [...e.dataTransfer.files];
      const files = [], folders = [];
      if (entries.length === plain.length) {
        for (const [i, en] of entries.entries()) {
          if (en.isDirectory) folders.push(await readTree(en));
          else files.push(plain[i]);
        }
      } else files.push(...plain);
      dispatchEvent(new CustomEvent("aiiq:drop", { detail: { files, folders: folders.filter((f) => f.length) } }));
    },
  };
  return [over, handlers];
}

function DropOverlay() {
  const t = useT();
  return (
    <div className="drop-in pointer-events-none absolute inset-0 z-40 grid place-items-center p-3 backdrop-blur-md sm:p-5"
      style={{ background: "color-mix(in srgb, var(--bg) 90%, transparent)" }}>
      <div className="flex h-full w-full flex-col items-center justify-center gap-4 rounded-[28px] border-2 border-dashed border-accent px-6 text-center shadow-[inset_0_0_80px_color-mix(in_srgb,var(--accent)_10%,transparent)]"
        style={{ background: "color-mix(in srgb, var(--accent) 7%, var(--elev))" }}>
        <div className="grid h-16 w-16 place-items-center rounded-2xl bg-accent text-accent-fg shadow-lg shadow-accent/25">
          <FileUp size={30} strokeWidth={1.8} />
        </div>
        <div className="space-y-1.5">
          <div className="text-[19px] font-semibold tracking-tight">{t("drop_title")}</div>
          <div className="max-w-sm text-[13px] leading-relaxed text-muted">{t("drop_sub")}</div>
        </div>
      </div>
    </div>
  );
}

function SafeRun({ sid }) {
  const step = useStore((s) => ((s.runs[sid]?.text?.length || 0) >> 8) + (s.runs[sid]?.steps?.length || 0)); // tried again as it grows
  return <Broken on={step}><LiveRun sid={sid} /></Broken>;
}

// studio: the narrow chat of the Video Studio, with its own first words
export default function ChatView({ studio }) {
  const t = useT();
  const sessionId = useStore((s) => s.sessionId);
  const messages = useStore((s) => s.messages);
  const hasRun = useStore((s) => !!s.runs[s.sessionId]);
  const project = useStore((s) => s.projects.find((p) => p.id === s.projectId));
  const scope = useStore((s) => s.scope);
  const scroller = useRef(null);
  const stick = useRef(true);
  const loading = useStore((s) => s.loadingMessages);
  const hasMore = useStore((s) => s.hasMore);
  const loadingOlder = useStore((s) => s.loadingOlder);
  const failed = useStore((s) => s.loadFailed);
  const empty = messages.length === 0 && !hasRun && !loading && !failed;
  useFlash(scroller);

  // Older pages load while scrolling up; the view keeps its place when they are added above.
  const keep = useRef(null);
  const older = async () => {
    const el = scroller.current;
    if (!el || keep.current) return;
    keep.current = { h: el.scrollHeight, top: el.scrollTop };
    const n = await useStore.getState().loadOlder();
    if (!n) keep.current = null;
  };
  useLayoutEffect(() => {
    const el = scroller.current;
    if (keep.current && el) {
      stick.current = false;
      el.scrollTop = keep.current.top + (el.scrollHeight - keep.current.h);
      keep.current = null;
    }
  }, [messages]);

  // Follow the stream only while the user is at the bottom.
  const [away, setAway] = useState(false); // scrolled up from the bottom: show the jump button
  const onScroll = () => {
    const el = scroller.current;
    stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80;
    setAway(!stick.current && el.scrollHeight - el.scrollTop - el.clientHeight > 120);
    if (el.scrollTop < 240 && hasMore && !loadingOlder) older();
  };
  const toBottom = () => {
    const el = scroller.current;
    stick.current = true;
    el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
  };
  useLayoutEffect(() => { stick.current = true; setAway(false); }, [sessionId]);
  useEffect(() => {
    const el = scroller.current;
    if (!el) return;
    const ro = new ResizeObserver(() => { if (stick.current) el.scrollTop = el.scrollHeight; });
    ro.observe(el.firstElementChild);
    return () => ro.disconnect();
  }, [empty, loading]);

  // A message sent during a task shows in that task's timeline (or in the queue above the message box), not a second
  // time above the steps. One whose task is not on this page stays an ordinary message.
  const liveSteer = useStore((s) => {
    const r = s.runs[s.sessionId];
    return r ? [...(r.queue || []).map((h) => `#${h.mid}`), ...r.steps.filter(isSteer).map(steerKey)].join(" ") : "";
  });
  const shown = useMemo(() => {
    const placed = new Set(liveSteer.split(" "));
    for (const m of messages) if (m.role === "assistant") for (const x of m.meta?.steps || []) if (isSteer(x)) placed.add(steerKey(x));
    return messages.filter((m) => !(m.role === "user" && m.meta?.steer && (placed.has(`#${m.id}`) || placed.has(`@${m.meta.received_at}`))));
  }, [messages, liveSteer]);

  const [dropping, drop] = useDropZone();

  return (
    <div className="relative flex min-h-0 flex-1 flex-col" {...drop}>
      {dropping && <DropOverlay />}
      <div ref={scroller} onScroll={onScroll} className="min-h-0 flex-1 overflow-y-auto">
        {loading ? (
          <div className="flex h-full flex-col items-center justify-center gap-3 text-[13px] text-muted">
            <Loader2 size={22} className="animate-spin text-accent" />
            {t("loading_messages")}
          </div>
        ) : failed && !messages.length && !hasRun ? (
          <div className="flex h-full flex-col items-center justify-center gap-3 text-[13px] text-muted">
            <WifiOff size={22} className="text-warn" />{t("chat_load_failed")}
            <button onClick={() => useStore.getState().openSession(sessionId)} className="flex items-center gap-1.5 rounded-lg border border-line px-3 py-1.5 text-fg hover:bg-hover"><RotateCw size={13} />{t("rc_retry")}</button>
          </div>
        ) : empty && studio ? (
          <div className="flex h-full flex-col justify-end gap-2 p-3">
            <p className="text-[13px] leading-relaxed text-muted">{t("vs_chat_hello")}</p>
            {["1", "2", "3"].map((k) => <button key={k} onClick={() => dispatchEvent(new CustomEvent("aiiq:back", { detail: { text: t(`vs_chat_idea_${k}`) } }))} className="rounded-xl border border-line px-3 py-2 text-start text-[12.5px] hover:border-accent hover:bg-hover">{t(`vs_chat_idea_${k}`)}</button>)}
          </div>
        ) : empty ? (
          <div className="flex h-full flex-col items-center justify-center gap-5 px-4 pb-8 text-center">
            <Logo size={52} />
            <div className="-mb-2 text-[13px] font-medium text-muted">{t("welcome_hi")}</div>
            <h1 className="max-w-xl text-[22px] font-semibold tracking-tight sm:text-[28px]">
              {project && scope === "project" ? t("what_work", { project: project.name }) : t("what_work_pc")}
            </h1>
            <ScopeTabs />
            <p className="max-w-md text-[13px] leading-relaxed text-subtle">{t("welcome_sub")}</p>
            <RecentChats />
            <SavedAnswers />
          </div>
        ) : (
          <div className={`mx-auto w-full max-w-[60rem] ${studio ? "space-y-5 px-3 py-4" : "space-y-7 px-4 py-6 sm:px-6"}`}>
            {hasMore && (
              <div className="flex justify-center">
                <button onClick={older} disabled={loadingOlder} className="flex items-center gap-1.5 rounded-full border border-line bg-elev px-3 py-1 text-xs text-muted hover:text-fg">
                  {loadingOlder ? <Loader2 size={12} className="animate-spin" /> : <ArrowDown size={12} className="rotate-180" />}
                  {t(loadingOlder ? "loading_messages" : "load_older")}
                </button>
              </div>
            )}
            <SelectBar messages={messages} />
            {shown.map((m, i) => <Selectable key={m.key || m.id} m={m}><Broken on={m}><Message m={m} last={!hasRun && i === shown.length - 1} /></Broken></Selectable>)}
            {hasRun && <SafeRun sid={sessionId} />}
          </div>
        )}
      </div>
      <SelectionAsk root={scroller} />
      <div className="relative">
        {away && !empty && <JumpButton live={hasRun} onClick={toBottom} />}
        <Composer />
      </div>
    </div>
  );
}
