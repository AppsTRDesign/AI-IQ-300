import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { ChevronLeft, Crosshair, ExternalLink, Loader2, SendHorizontal, Square } from "lucide-react";
import { api } from "../../lib/api";
import { formatTokens } from "../../lib/fileTypes";
import { useStore, useT } from "../../lib/store";
import { MARKS, endName, running, shortModel, wordsOf } from "../../office/state";
import { Button } from "../ui";
import { Dot, Elapsed, Face, Files, LevelPick, McpTags, RoleChip, SkillTags, TEXT, say } from "./bits";
import { Fate, Quote, Sent, Typing, Words } from "./Talk";
import { MindBox, useMinds } from "./Mind";
import { Duty } from "./Plan";
import { Steps } from "./Steps";

// What the tokens were: read again from the provider's cache, read new, written. 814K looked like a lot of work while
// 775K of it was the same text served from the cache (user, 2026-12-27; finding 1426).
function TokenSplit({ person }) {
  const t = useT(), cached = Math.min(person.cached || 0, person.in || 0), fresh = Math.max(0, (person.in || 0) - cached), out = person.out || 0, all = cached + fresh + out;
  if (!all) return null;
  const pct = (n) => `${Math.round((n / all) * 1000) / 10}%`;
  const parts = [["ofc_tok_cached", cached, "bg-accent/35"], ["ofc_tok_fresh", fresh, "bg-accent"], ["ofc_tok_out", out, "bg-ok"]];
  const tip = [t("ofc_tok_tip", { pct: Math.round((cached / Math.max(1, person.in)) * 100) }), person.calls > 0 && t("ofc_tok_calls", { n: person.calls })].filter(Boolean).join(" · ");
  return (
    <div className="mt-2 px-0.5" title={tip}>
      <div className="flex h-1.5 overflow-hidden rounded-full bg-line/60" role="img" aria-label={tip}>{parts.map(([k, n, c]) => n > 0 && <span key={k} className={`${c} h-full`} style={{ width: pct(n), minWidth: 2 }} />)}</div>
      <dl className="mt-1.5 flex flex-wrap gap-x-3 gap-y-0.5 text-[11px] text-subtle">{parts.map(([k, n, c]) => <div key={k} className="flex min-w-0 items-center gap-1.5"><span className={`h-2 w-2 shrink-0 rounded-sm ${c}`} /><dt>{t(k)}</dt><dd className="font-medium tabular-nums text-muted">{formatTokens(n)}</dd></div>)}</dl>
    </div>
  );
}

// One person, opened from the room, the list or the chat: every step of the work, the talk with it, its task and its report.

export default function Person({ floor, person, team, onClose, onFocus, demo }) {
  const t = useT(), st = useStore.getState(), [more, setMore] = useState(null), [busy, setBusy] = useState(false), [tab, setTab] = useState("flow");
  const { card, lead } = person, fid = floor.meta.id, chat = floor.meta.kind === "chat", over = ["done", "error", "stopped", "skipped"].includes(person.state);
  const live = running(floor) && !over && chat && !demo, known = !demo, talks = chat && !demo && !floor.meta.past;
  const mind = useMinds(`/api/office/mind?floor=${encodeURIComponent(fid)}&id=${encodeURIComponent(card)}`, live && tab === "flow" && person.state === "working")[card];
  const mate = team?.people?.find((x) => x.id === person.person || x.id === person.id);
  const named = (title) => { const p = Object.values(floor.people).find((x) => x.title === title); return p && endName(p.id, floor, team, t); };
  const tick = `${person.state}|${person.act}|${person.what}|${person.steps}|${floor.handoffs.length}`, at = useRef(0), body = useRef(null), stick = useRef(true);
  useEffect(() => { setMore(null); at.current = 0; }, [card]);
  useEffect(() => { // read again when the person moves on, at most every second and a half
    if (!known) return undefined;
    let gone = false;
    const wait = setTimeout(() => { at.current = Date.now(); api.get(`/api/office/person?floor=${encodeURIComponent(fid)}&id=${encodeURIComponent(card)}`).then((r) => !gone && setMore(r)).catch(() => !gone && setMore({ trail: [] })); }, Math.max(0, 1500 - (Date.now() - at.current)));
    return () => { gone = true; clearTimeout(wait); };
  }, [fid, card, tick, known]);
  const ids = new Set(person.parts.map((p) => p.id)), talk = floor.handoffs.filter((h) => ["message", "ask", "say", ...Object.keys(MARKS)].includes(h.kind) && (ids.has(h.from) || ids.has(h.to)));
  const rows = more?.trail || [], report = more?.report || "", task = more?.task || person.task;
  useLayoutEffect(() => { const el = body.current; if (el && stick.current && (tab === "talk" || (tab === "flow" && live))) el.scrollTop = el.scrollHeight; }, [tab, rows.length, talk.length, person.typing, live, !!mind]);
  const stop = async () => { setBusy(true); try { await (lead ? api.post(`/api/runs/${floor.meta.run}/cancel`) : api.post("/api/office/stop", { floor: fid, id: card })); } catch (e) { say(e); } finally { setBusy(false); } };
  const tabs = [["flow", "ofc_tab_flow", rows.length || person.steps], ["talk", "ofc_tab_talk", talk.length], ["task", "office_task"], ...(report ? [["report", "team_report"]] : [])];
  return (
    <section className="fade-in flex min-h-0 flex-1 flex-col bg-panel text-[12.5px]">
      <header className="flex shrink-0 items-center gap-2.5 px-3 pb-2 pt-3">
        <button type="button" onClick={onClose} title={t("back")} className="rounded-lg p-1 text-muted hover:bg-hover"><ChevronLeft size={18} className="rtl:rotate-180" /></button>
        <Face look={person.look} size={44} state={person.state} />
        <div className="min-w-0 flex-1 leading-tight"><div className="flex min-w-0 items-center gap-1.5"><h2 className="truncate text-[15px] font-semibold">{person.name}</h2>{person.job && <RoleChip role={person.role} name={person.job} />}</div><div className="mt-1 truncate font-mono text-[11px] text-subtle" dir="ltr" title={person.model}>{person.model || "—"}</div></div>
        {onFocus && <button type="button" onClick={onFocus} title={t("office_focus")} className="rounded-lg p-1.5 text-muted hover:bg-hover"><Crosshair size={16} /></button>}
        {live && <button type="button" disabled={busy} onClick={stop} title={t(lead ? "office_stop_task" : "office_stop_one")} className="rounded-lg p-1.5 text-danger hover:bg-hover"><Square size={14} /></button>}
      </header>
      <div className="mx-3 shrink-0 rounded-2xl bg-hover/70 px-3 py-2.5">
        <div className="flex items-center gap-2"><Dot state={person.state} live={person.state === "working"} /><span className={`min-w-0 flex-1 truncate font-medium ${TEXT[person.state] || ""}`} dir="auto">{person.meet ? t("office_act_meet") : wordsOf(person, t)}</span></div>
        <dl className="mt-2.5 grid grid-cols-4 divide-x divide-line/70 rounded-xl bg-elev py-2 text-center rtl:divide-x-reverse">{[["ofc_n_time", person.since ? <Elapsed key="e" from={person.since} to={person.ended || (live ? 0 : floor.meta.ended)} /> : "–"], ["ofc_n_steps", person.steps], ["ofc_n_tokens", person.in + person.out > 0 ? formatTokens(person.in + person.out) : "–"], ["ofc_n_files", person.nfiles || person.files.length]].map(([k, v]) => <div key={k} className="min-w-0 px-1"><dd className="truncate text-[13px] font-semibold tabular-nums">{v}</dd><dt className="truncate text-[10.5px] text-subtle">{t(k)}</dt></div>)}</dl>
        <TokenSplit person={person} />
        {(person.local || person.skill || person.mcp) && <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[11.5px] text-subtle">{person.local && <span>{t("local")}</span>}<SkillTags names={person.skill} /><McpTags names={person.mcp} /></div>}
        {known && (lead || mate) && <div className="mt-2 flex items-center gap-2"><span className="min-w-0 flex-1 truncate text-[11.5px] text-muted">{t("think_level")}</span><LevelPick person={lead ? "lead" : mate} team={team} className="w-40 shrink-0" /></div>}
        {person.instead && <p className="mt-1.5 text-[12px] leading-snug text-warn">{t("ofc_instead", { wanted: shortModel(person.instead), model: shortModel(person.model) })}</p>}
        {person.why && <p className="mt-1.5 text-danger">{person.why === "-" ? t("ofc_no_reason") : person.why}</p>}
        {person.state === "skipped" && person.after?.length > 0 && <p className="mt-1.5 text-muted">{t("office_skipped_why", { who: person.after.map((x) => endName(x, floor, team, t)).join(", ") })}</p>}
        {floor.meta.flow && <Button className="mt-2" onClick={() => st.openLink(`#workflows=${floor.meta.flow}.${floor.meta.flow_run}`)}><ExternalLink size={13} /> {t("wf_open_run")}</Button>}
      </div>
      {person.files.length > 0 && <div className="mx-3 mt-2 shrink-0"><Files files={person.files} sid={floor.meta.session} max={4} /></div>}
      <nav className="mt-2 flex shrink-0 gap-1 border-b border-line px-3">{tabs.map(([id, k, n]) => <button key={id} type="button" aria-pressed={tab === id} onClick={() => { stick.current = true; setTab(id); }} className={`-mb-px flex items-center gap-1.5 border-b-2 px-2 py-2 text-[12.5px] ${tab === id ? "border-accent font-medium text-fg" : "border-transparent text-muted hover:text-fg"}`}>{t(k)}{n > 0 && <span className="rounded-full bg-hover px-1.5 text-[10.5px] tabular-nums text-muted">{n}</span>}</button>)}</nav>
      <div ref={body} onScroll={() => { const el = body.current; stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < 60; }} className="min-h-0 flex-1 overflow-y-auto overscroll-contain p-3">
        {tab === "flow" && (known && !more ? <div className="grid h-24 place-items-center text-subtle"><Loader2 size={18} className="animate-spin" /></div> : <>
          <Steps rows={rows} live={live} waits={!person.since && person.state === "waiting"} name={named} url={`/api/office/steps?floor=${encodeURIComponent(fid)}&id=${encodeURIComponent(card)}`} />
          {live && person.state === "working" && <div className="flex items-center gap-2.5 text-[12.5px] text-accent"><span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-accent-soft"><Loader2 size={14} className="animate-spin motion-reduce:animate-none" /></span><span className="min-w-0 truncate" dir="auto">{wordsOf(person, t)}</span></div>}
          {mind && <div className="ms-9 mt-1"><MindBox mind={mind} tall now={person.act === "think"} /></div>}</>)}
        {tab === "talk" && (talk.length ? <div className="space-y-2">{talk.map((h) => <Line key={h.id} h={h} mine={h.from === "user"} floor={floor} team={team} />)}{person.typing && <Typing who={person} />}</div> : person.typing ? <Typing who={person} /> : <p className="py-8 text-center text-subtle">{t(talks ? "ofc_talk_empty" : "ofc_talk_none")}</p>)}
        {tab === "task" && <Duty person={person} task={task} floor={floor} team={team} />}
        {tab === "report" && <div className="ofc-md px-1 py-1" dir="auto"><Quote text={report} sid={floor.meta.session} /></div>}
      </div>
      {talks && <Say floor={floor} person={person} onSent={() => { stick.current = true; setTab("talk"); }} />}
    </section>
  );
}

function Line({ h, mine, floor, team }) {
  const t = useT();
  return (
    <div className={`flex flex-col ${mine ? "items-end" : "items-start"}`}>
      <span className="mb-0.5 px-1 text-[11px] text-subtle">{endName(h.from, floor, team, t)} → {endName(h.to, floor, team, t)}{MARKS[h.kind] && <span className={`ms-1.5 font-medium ${MARKS[h.kind][1]}`}>{t(MARKS[h.kind][0])}</span>}</span>
      <div className={`max-w-[92%] rounded-2xl px-3 py-2 text-[13px] leading-relaxed [overflow-wrap:anywhere] ${mine ? "rounded-ee-md bg-accent-soft" : "rounded-ss-md bg-hover"}`} dir="auto"><Words text={h.text} sid={floor.meta.session} /></div>
      {mine && <Sent h={h} floor={floor} />}
      {h.state && <Fate state={h.state} react={h.react} who={endName(h.to, floor, team, t)} />}
    </div>
  );
}

function Say({ floor, person, onSent }) { // a word to this person: it answers beside its work
  const t = useT(), [text, setText] = useState(""), [busy, setBusy] = useState(false);
  const send = async () => {
    if (!text.trim() || busy) return;
    setBusy(true);
    try { await api.post("/api/office/tell", { floor: floor.meta.id, id: person.lead ? "lead" : person.card, text: text.trim() }); setText(""); onSent(); } catch (e) { say(e); } finally { setBusy(false); }
  };
  return (
    <div className="shrink-0 px-3 pb-3 pt-1.5"><div className="flex items-end gap-1.5 rounded-[20px] border border-line bg-elev py-1 pe-1 ps-3 focus-within:border-accent">
      <textarea value={text} onChange={(e) => setText(e.target.value)} rows={1} placeholder={t("ofc_ask_ph", { name: person.name })} aria-label={t("ofc_ask_ph", { name: person.name })} onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(); } }}
        className="max-h-32 min-h-9 min-w-0 flex-1 !resize-none bg-transparent py-2 text-[13.5px] leading-5 outline-none placeholder:text-subtle [field-sizing:content]" />
      <button type="button" disabled={!text.trim() || busy} onClick={send} title={t("send")} aria-label={t("send")} className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-accent text-accent-fg disabled:opacity-35">{busy ? <Loader2 size={15} className="animate-spin" /> : <SendHorizontal size={15} className="rtl:rotate-180" />}</button>
    </div></div>
  );
}
