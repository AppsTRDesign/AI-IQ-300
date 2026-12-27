import { Pager } from "../Pager";
import { useEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, ChevronLeft, Copy, Download, ExternalLink, FolderOpen, History, Loader2, Play, RotateCcw, Trash2 } from "lucide-react";
import { api } from "../../lib/api";
import { useStore, useT } from "../../lib/store";
import { docKind, fileType, formatSize, isAudio, isImage, isTextFile, isVideo, isWebPage } from "../../lib/fileTypes";
import { toolErrorLine } from "../../lib/errors";
import Markdown from "../Markdown";
import RevealButton from "../Reveal";
import { FaviconStack, SearchResults } from "../SearchCards";
import { Button, copyNote } from "../ui";
import { RUN, STEP, StateIcon, StepIcon, ago, channelName, clock, dayName, duration, fullWhen, nodeTitle, runState, startedBy, toolName } from "./shared";

// The runs of an automation: a list by day, and one run read from the top down: how it ended, what it made (files,
// links, who was told), then the steps one under the other, each closed to a single readable line.

const base = (wid) => `/api/workflows/${wid}`;
const rawUrl = (wid, f) => `${base(wid)}/fs/raw?path=${encodeURIComponent(f)}`;
const nameOf = (f) => f.split(/[\\/]/).pop();
const canOpen = (f) => docKind(f) || isImage(f) || isVideo(f) || isAudio(f) || isWebPage(f) || isTextFile(f);

export function openFile(wid, f, size) {
  const b = { base: base(wid) };
  const dialog = isImage(f) ? { type: "images", paths: [f], index: 0, ...b }
    : isVideo(f) || isAudio(f) ? { type: "media", path: f, kind: isVideo(f) ? "video" : "audio", ...b }
      : { type: "preview", path: f, size, ...b };
  useStore.setState({ dialog });
}

export function FileCard({ wid, f, info = {} }) {
  const t = useT();
  const ft = fileType(f), Icon = ft.icon;
  const open = !info.gone && canOpen(f) ? () => openFile(wid, f, info.size) : null;
  return (
    <div className="flex min-w-0 items-center gap-3 rounded-2xl border border-line bg-elev p-2.5">
      <button onClick={open || undefined} disabled={!open} className="flex min-w-0 flex-1 items-center gap-3 text-start disabled:cursor-default">
        {isImage(f) && !info.gone
          ? <img src={rawUrl(wid, f)} alt="" loading="lazy" className="h-11 w-11 shrink-0 rounded-xl border border-line object-cover" />
          : <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl text-white" style={{ background: info.gone ? "#9ca3af" : ft.color }}><Icon size={20} /></span>}
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[13px] font-semibold" title={f}>{nameOf(f)}</span>
          <span className="block truncate text-[11.5px] text-subtle">
            {info.gone ? t("wf_file_gone") : [ft.label, info.size != null && formatSize(info.size), info.changed && t("wf_file_changed")].filter(Boolean).join(" · ")}</span>
        </span>
      </button>
      {!info.gone && (
        <span className="flex shrink-0 gap-1">
          {open && <button onClick={open} className="rounded-lg bg-hover px-2.5 py-1.5 text-[12px] font-medium hover:bg-active">{t("open")}</button>}
          <a href={`${rawUrl(wid, f)}&download=true`} download={nameOf(f)} title={t("download")} aria-label={`${t("download")} ${nameOf(f)}`}
            className="grid h-[30px] w-[30px] place-items-center rounded-lg bg-hover text-muted hover:bg-active hover:text-fg"><Download size={14} /></a>
          <RevealButton path={f} base={base(wid)} className="grid h-[30px] w-[30px] place-items-center rounded-lg bg-hover text-muted hover:bg-active hover:text-fg" />
        </span>
      )}
    </div>
  );
}

export function SentBadges({ sent }) {
  const t = useT();
  return (
    <span className="flex flex-wrap gap-1.5">
      {Object.entries(sent || {}).map(([c, r]) => (
        <span key={c} title={r === "ok" || r === "off" ? "" : r}
          className={`rounded-full px-2 py-0.5 text-[11.5px] font-medium ${r === "ok" ? "bg-ok/10 text-ok" : r === "off" ? "bg-hover text-subtle" : "bg-danger/10 text-danger"}`}>
          {channelName(t, c)} · {t(r === "ok" ? "wf_sent" : r === "off" ? "wf_sent_off" : "wf_sent_failed")}</span>
      ))}
    </span>
  );
}

const linkName = (t, url, title) => {
  let host = "";
  try { host = new URL(url).hostname; } catch { /* no address */ }
  if (host === "docs.google.com" && url.includes("/spreadsheets/")) host = "sheets";
  const known = { sheets: t("wf_g_sheets"), "docs.google.com": "Google Docs", "drive.google.com": "Google Drive", "mail.google.com": "Gmail" }[host];
  return known ? [known, title].filter(Boolean).join(" · ") : title || host || t("open");
};
export const LinkButton = ({ url, title }) => {
  const t = useT();
  return (
    <a href={url} target="_blank" rel="noreferrer" className="inline-flex max-w-full items-center gap-1.5 rounded-xl border border-line bg-elev px-3 py-2 text-[12.5px] font-medium hover:border-accent hover:text-accent">
      <ExternalLink size={13} className="shrink-0" /><span className="truncate">{linkName(t, url, title)}</span></a>
  );
};

// Runs saved before 22 December 2026 kept everything in one text: the sources, the Drive answer and the channels are
// read out of it, so an old run looks like a new one.
export function readable(st) {
  const s = { ...st }, out = String(st.output || "");
  if (!s.results) {
    const hits = [...out.matchAll(/^## (.+)\nURL: (https?:\S+)/gm)].map(([, title, url]) => ({ title, url, read: true }));
    if (hits.length) s.results = hits;
  }
  s.output = out.replace(/^Engines: [^\n]*\n+/, "");
  const drive = !s.link && out.match(/^Uploaded .* to Google: .*"webViewLink": "([^"]+)"/);
  if (drive) { s.link = drive[1]; s.output = drive[1]; }
  if (!s.sent) {
    const m = out.match(/\n\n((?:(?:desktop|push|discord|telegram|sms): .*(?:\n|$))+)$/);
    if (m) { s.sent = Object.fromEntries(m[1].trim().split("\n").map((l) => l.split(/: (.*)/).slice(0, 2)).map(([c, r]) => [c, /switched off/.test(r) ? "off" : r])); s.output = out.slice(0, m.index); }
  }
  return s;
}

const isText = (n, st) => ["ai", "team", "reply"].includes(n.type) || (st.results?.length && n.type === "tool");
const plain = (s) => String(s || "").replace(/^#+\s*/gm, "").replace(/[*_`>|]+/g, "").replace(/\s+/g, " ").trim();

// A tool words its errors for a model, in English: what happened stands above it in the reader's language.
const said = (t, n, st) => (["tool", "gdrive", "gmail", "gsheet"].includes(n.type) ? toolErrorLine(t, st.error) : "");
function StepError({ n, st }) {
  const t = useT();
  const line = said(t, n, st);
  return <>
    {line && <div>{line}</div>}
    <div className={`whitespace-pre-wrap break-words ${line ? "mt-1 font-mono text-[11.5px] opacity-75" : ""}`}>{st.error}</div>
  </>;
}

function summary(t, n, st) {
  if (st.status === "error") return said(t, n, st) || plain(st.error).slice(0, 220);
  if (st.status === "skipped") return t("wf_st_skipped");
  if (st.status === "running" && st.model) return `${t("wf_st_running")} · ${st.model.split(/[:/]/).pop()}`;
  if (st.status === "waiting" || st.status === "running") return t(`wf_st_${st.status}`);
  if (n.type === "condition") return t(st.branch === "true" ? "wf_went_yes" : "wf_went_no");
  if (st.files?.length) return st.files.map(nameOf).join(", ");
  if (st.results?.length) return t("wf_sources", { n: st.results.length });
  if (n.type === "gmail") return t(st.draft ? "wf_mail_draft" : "wf_mail_sent", { to: st.sent_to === "me" ? t("wf_to_me") : st.sent_to || "" });
  if (n.type === "gsheet") return t("wf_rows_added", { n: st.rows || 0 });
  if (n.type === "trigger") return "";
  if (st.link) return linkName(t, st.link);
  return plain(st.output).slice(0, 220);
}

// Long texts are cut at a readable height and open in place: nothing scrolls inside something that scrolls.
function Clamp({ children, max = 340 }) {
  const t = useT();
  const box = useRef(null);
  const [long, setLong] = useState(false);
  const [open, setOpen] = useState(false);
  useEffect(() => { if (box.current) setLong(box.current.scrollHeight > max + 60); }, [children, max]);
  return (
    <div>
      <div ref={box} className="relative overflow-hidden" style={{ maxHeight: long && !open ? max : undefined }}>
        {children}
        {long && !open && <div className="pointer-events-none absolute inset-x-0 bottom-0 h-16 bg-gradient-to-t from-elev to-transparent" />}
      </div>
      {long && <button onClick={() => setOpen(!open)} className="mt-1.5 text-[12px] font-medium text-accent hover:underline">{t(open ? "show_less" : "show_more")}</button>}
    </div>
  );
}

export function StepOutput({ wid, n, st, info = {} }) {
  const t = useT();
  const copy = () => copyNote(String(st.output || ""));
  const links = st.links?.length ? st.links : st.link ? [{ url: st.link }] : [];
  const text = st.output && st.status !== "skipped" && !(st.link && st.output.includes(st.link)) && n.type !== "condition" && n.type !== "trigger";
  return (
    <div className="space-y-3">
      {st.error && <div className="rounded-xl bg-danger/5 px-3 py-2 text-[12.5px] text-danger"><StepError n={n} st={st} /></div>}
      {st.files?.length > 0 && <div className="grid gap-2">{st.files.map((f) => <FileCard key={f} wid={wid} f={f} info={info[f]} />)}</div>}
      {links.some((l) => l.url) && <div className="flex flex-wrap gap-2">{links.filter((l) => l.url).map((l) => <LinkButton key={l.url} {...l} />)}</div>}
      {st.sent && <SentBadges sent={st.sent} />}
      {st.rules?.length > 0 && (
        <ul className="space-y-1 text-[12.5px]">{st.rules.map((r, i) => (
          <li key={i} className="flex items-start gap-1.5"><StateIcon of={r.ok ? STEP.done : STEP.skipped} size={14} className="mt-0.5" />
            <span className="min-w-0 break-words"><span className="text-subtle">{plain(r.left).slice(0, 120) || "-"}</span> {t(`wf_op_${r.op}`)} {r.right}</span></li>))}</ul>
      )}
      {st.results?.length > 0 && <SearchResults results={st.results} />}
      {text && (st.results?.length ? (
        <details className="text-[12.5px]"><summary className="cursor-pointer text-muted hover:text-fg">{t("wf_full_text")}</summary>
          <div className="mt-2"><Clamp><div className="whitespace-pre-wrap break-words text-[12.5px] leading-relaxed text-muted">{st.output}</div></Clamp></div></details>
      ) : (
        <div className="group relative rounded-xl border border-line px-3.5 py-3">
          <button onClick={copy} title={t("copy")} aria-label={t("copy")} className="absolute end-2 top-2 z-10 rounded-lg bg-elev p-1.5 text-subtle hover:text-fg"><Copy size={13} /></button>
          <Clamp>{isText(n, st) ? <div className="pe-6 text-[13px]"><Markdown text={st.output} /></div>
            : <pre className="whitespace-pre-wrap break-words pe-6 font-mono text-[12px] leading-relaxed">{st.output}</pre>}</Clamp>
        </div>
      ))}
      {(st.model || st.tried?.length > 0) && (
        <div className="text-[11.5px] leading-snug text-subtle">
          {st.model && <div>{t("wf_wrote", { model: st.model })}</div>}
          {st.tried?.map((x, i) => <div key={i} title={x.error} className="text-warn">{t("wf_model_failed", { model: x.model })}</div>)}
        </div>
      )}
    </div>
  );
}

function StepRow({ wf, n, st, info, last, onStep }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const [now, setNow] = useState(0);
  useEffect(() => { // a running step counts, so a slow model is seen to be slow and not stuck
    if (st.status !== "running") return;
    const id = setInterval(() => setNow(Date.now() / 1000), 1000);
    return () => clearInterval(id);
  }, [st.status]);
  const end = st.status === "running" ? now : st.ended;
  const took = st.started && end - st.started >= 1 ? duration(end - st.started) : "";
  const body = st.status !== "waiting" && st.status !== "skipped" && n.type !== "trigger" && (st.output || st.error || st.files?.length || st.sent || st.link);
  const known = wf.nodes.some((x) => x.id === n.id);
  return (
    <li className="relative ps-10">
      {!last && <span className="absolute bottom-0 start-[13px] top-7 w-px bg-line" />}
      <span className="absolute start-0 top-2 grid h-7 w-7 place-items-center rounded-full border border-line bg-elev"><StateIcon of={STEP[st.tolerated ? "stopped" : st.status] || STEP.waiting} size={15} /></span>
      <button onClick={() => body && setOpen(!open)} aria-expanded={body ? open : undefined}
        className={`flex w-full items-center gap-3 rounded-xl px-2 py-2 text-start ${body ? "hover:bg-hover" : "cursor-default"}`}>
        <StepIcon type={n.type} tool={n.tool || n.params?.tool} size={15} box="h-8 w-8" />
        <span className="min-w-0 flex-1">
          <span className="block truncate text-[13.5px] font-medium">{nodeTitle(t, n)}</span>
          <span className={`line-clamp-1 text-[12px] ${st.status === "error" ? "text-danger" : "text-subtle"}`}>{[st.reused && t("wf_reused"), summary(t, n, st)].filter(Boolean).join(" · ")}</span>
        </span>
        {st.results?.length > 0 && <span className="hidden sm:flex"><FaviconStack results={st.results} /></span>}
        {took && <span className="shrink-0 text-[11.5px] tabular-nums text-subtle">{took}</span>}
        {body && <ChevronDown size={15} className={`shrink-0 text-subtle transition-transform ${open ? "rotate-180" : ""}`} />}
      </button>
      {open && body && (
        <div className="fade-in px-2 pb-3 pt-1">
          <StepOutput wid={wf.id} n={n} st={st} info={info} />
          {known && <button onClick={() => onStep(n.id)} className="mt-2 text-[12px] font-medium text-accent hover:underline">{t("wf_open_step")}</button>}
        </div>
      )}
    </li>
  );
}

function RunDetail({ wf, rid, live, onBack, onStep, onRun, openFirst, onOpened }) {
  const t = useT();
  const [run, setRun] = useState(null);
  const [gone, setGone] = useState(false);
  const status = live?.status;
  useEffect(() => {
    let on = true;
    setGone(false);
    api.get(`${base(wf.id)}/runs/${rid}`).then((r) => on && setRun(r)).catch(() => on && setGone(true));
    return () => { on = false; };
  }, [wf.id, rid, status]);
  const files = useMemo(() => [...new Set(Object.values(run?.nodes || {}).flatMap((v) => v.files || []))], [run]);
  useEffect(() => { // the notification's "Open the file"
    if (!openFirst || !run) return;
    const f = files.find((x) => canOpen(x) && !run.file_info?.[x]?.gone);
    if (f) openFile(wf.id, f, run.file_info?.[f]?.size);
    onOpened();
  }, [openFirst, run]);
  if (gone) return <div className="grid h-full place-items-center p-6 text-center text-[13px] text-subtle">{t("err_wf_run_gone")}</div>;
  if (!run || run.id !== rid) return <div className="grid h-40 place-items-center text-subtle"><Loader2 size={18} className="animate-spin" /></div>;

  const nodes = Object.fromEntries(Object.entries(run.nodes || {}).map(([id, v]) => [id, readable({ ...v, ...(live?.nodes?.[id] || {}), output: live?.nodes?.[id]?.output && run.status === "running" ? live.nodes[id].output : v.output })]));
  const byId = Object.fromEntries(wf.nodes.map((n) => [n.id, n]));
  const steps = Object.entries(nodes).map(([id, st]) => ({ st, n: { ...(byId[id] || { type: st.type || "tool", params: {} }), id, ...(st.type ? { type: st.type, tool: st.tool } : {}), label: st.label || byId[id]?.label || (byId[id] || st.type ? "" : id) } }));
  const shown = { ...run, status: status || run.status };
  const state = runState(shown), busy = shown.status === "running";
  const links = steps.flatMap(({ st, n }) => (st.links?.length ? st.links : st.link ? [{ url: st.link, title: n.type === "tool" ? "" : nodeTitle(t, n) }] : [])).filter((l) => l.url);
  const sent = steps.filter(({ st }) => st.sent);
  const bad = steps.find(({ st }) => st.status === "error" && !st.tolerated);
  const answer = !files.length && !links.length && !busy ? [...steps].reverse().find(({ n, st }) => st.status === "done" && st.output && ["ai", "tool", "reply"].includes(n.type)) : null;
  return (
    <div className="mx-auto max-w-3xl space-y-5 px-4 py-4 sm:px-6">
      {onBack && <button onClick={onBack} className="-ms-1 flex items-center gap-1 text-[12.5px] text-muted hover:text-fg"><ChevronLeft size={16} /> {t("wf_runs")}</button>}
      <header className="flex flex-wrap items-center gap-3">
        <span className={`grid h-11 w-11 shrink-0 place-items-center rounded-2xl ${state.bg}`}><StateIcon of={state} size={22} /></span>
        <div className="min-w-[10rem] flex-1">
          <h2 className="text-[16px] font-semibold leading-tight">{t(state.key)}</h2>
          <p className="text-[12.5px] text-subtle">{[fullWhen(run.started), run.ended && run.status !== "missed" && duration(run.ended - run.started), startedBy(t, run.trigger)].filter(Boolean).join(" · ")}</p>
        </div>
        {busy ? null // the page's own header has the stop button
          : ["error", "stopped"].includes(shown.status) && steps.some(({ n, st }) => n.type !== "trigger" && st.status === "done")
            ? <Button variant="primary" onClick={() => onRun(`${base(wf.id)}/runs/${rid}/resume`)} title={t("wf_resume_hint")}><RotateCcw size={14} /> {t("wf_resume")}</Button>
            : <Button onClick={() => onRun()}><Play size={14} /> {t("wf_run_again")}</Button>}
      </header>
      {(bad || shown.error) && !busy && (
        <div className={`rounded-2xl px-4 py-3 text-[13px] ${shown.status === "error" ? "bg-danger/5 text-danger" : "bg-warn/5 text-warn"}`}>
          {bad && <div className="font-semibold">{nodeTitle(t, bad.n)}</div>}
          {bad ? <StepError n={bad.n} st={bad.st} /> : <div className="whitespace-pre-wrap break-words">{shown.error}</div>}
          {bad && byId[bad.n.id] && <button onClick={() => onStep(bad.n.id)} className="mt-1.5 text-[12.5px] font-medium underline">{t("wf_open_step")}</button>}
        </div>
      )}
      {(files.length > 0 || links.length > 0 || sent.length > 0 || answer) && (
        <section className="space-y-3">
          <h3 className="text-[13px] font-semibold">{t("wf_result")}</h3>
          {files.length > 0 && <div className="grid gap-2 sm:grid-cols-[repeat(auto-fill,minmax(18rem,1fr))]">{files.map((f) => <FileCard key={f} wid={wf.id} f={f} info={run.file_info?.[f]} />)}</div>}
          {links.length > 0 && <div className="flex flex-wrap gap-2">{links.map((l) => <LinkButton key={l.url} {...l} />)}</div>}
          {sent.map(({ n, st }) => <SentBadges key={n.id} sent={st.sent} />)}
          {answer && <div className="rounded-2xl border border-line bg-elev px-4 py-3">{isText(answer.n, answer.st) && !answer.st.results
            ? <Clamp><div className="text-[13.5px]"><Markdown text={answer.st.output} /></div></Clamp> : <StepOutput wid={wf.id} n={answer.n} st={answer.st} />}</div>}
        </section>
      )}
      {steps.length > 0 && (
        <section>
          <h3 className="mb-1 text-[13px] font-semibold">{t("wf_steps")}</h3>
          <ol>{steps.map(({ n, st }, i) => <StepRow key={`${rid}${n.id}`} wf={wf} n={n} st={st} info={run.file_info} last={i === steps.length - 1} onStep={onStep} />)}</ol>
        </section>
      )}
    </div>
  );
}

const RUNS_PAGE = 20;
export function Runs({ wf, live, wide, picked, setPicked, onStep, onRun, openFirst, onOpened }) {
  const t = useT();
  const tick = useStore((s) => s.wfTick);
  const wfLive = useStore((s) => s.wfLive);
  const [runs, setRuns] = useState(null);
  const [page, setPage] = useState(null); // null: the page of the opened run
  useEffect(() => { api.get(`${base(wf.id)}/runs`).then((r) => setRuns(r.runs)).catch(() => setRuns([])); }, [wf.id, tick, live?.id]);
  const rid = picked || (wide ? runs?.[0]?.id : null);
  const openFolder = () => api.post(`${base(wf.id)}/folder/open`).catch((e) => useStore.getState().notify(e.message, "error"));
  if (runs === null) return <div className="grid h-40 place-items-center text-subtle"><Loader2 size={18} className="animate-spin" /></div>;
  if (!runs.length && !picked) {
    return (
      <div className="grid h-full place-items-center p-6 text-center">
        <div><History size={34} className="mx-auto mb-3 text-subtle opacity-50" /><p className="mb-3 text-[13px] text-muted">{t("wf_no_runs")}</p>
          <Button variant="primary" onClick={() => onRun()}><Play size={14} /> {t("wf_run")}</Button></div>
      </div>
    );
  }
  const at = Math.max(0, runs.findIndex((r) => r.id === rid)), pages = Math.ceil(runs.length / RUNS_PAGE), pg = Math.min(page ?? Math.floor(at / RUNS_PAGE), Math.max(0, pages - 1));
  const days = [];
  for (const r of runs.slice(pg * RUNS_PAGE, (pg + 1) * RUNS_PAGE)) { const d = dayName(r.started); if (days.at(-1)?.[0] === d) days.at(-1)[1].push(r); else days.push([d, [r]]); }
  const list = (
    <div className={`${wide ? "w-64 shrink-0 border-e border-line" : "w-full"} min-h-0 overflow-y-auto px-2 py-3`}>
      {days.map(([d, rs]) => (
        <div key={d} className="mb-4 space-y-1">
          <div className="px-2 pb-1 text-[11.5px] font-medium text-subtle">{d}</div>
          {rs.map((r) => {
            const cur = { ...r, status: wfLive[r.id]?.status || r.status };
            return (
              <div key={r.id} className={`group flex items-center rounded-xl ${r.id === rid ? "bg-active" : "hover:bg-hover"}`}>
              <button onClick={() => setPicked(r.id)} aria-current={r.id === rid || undefined}
                className="flex min-w-0 flex-1 items-center gap-2.5 rounded-xl px-2.5 py-2 text-start">
                <StateIcon of={runState(cur)} size={16} />
                <span className="min-w-0 flex-1">
                  <span className="block text-[13px] font-medium tabular-nums">{clock(r.started)}</span>
                  <span className="block truncate text-[11.5px] text-subtle">{[startedBy(t, r.trigger), r.files?.length ? t("wf_n_files", { n: r.files.length }) : ""].filter(Boolean).join(" · ")}</span>
                </span>
                <span className="shrink-0 text-[11.5px] tabular-nums text-subtle">{r.ended && !["missed", "running"].includes(r.status) ? duration(r.ended - r.started) : ""}</span>
              </button>
              <button type="button" onClick={async () => { if (await useStore.getState().deleteWork({ wid: wf.id, rid: r.id, title: `${wf.name} · ${fullWhen(r.started)}` })) { setRuns((all) => all.filter((x) => x.id !== r.id)); if (picked === r.id) setPicked(null); } }} title={t("delete")} aria-label={`${t("delete")} ${clock(r.started)}`}
                className="me-1.5 grid h-7 w-7 shrink-0 place-items-center rounded-lg text-subtle opacity-0 transition-opacity hover:bg-active hover:text-danger focus-visible:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100"><Trash2 size={13} /></button>
              </div>
            );
          })}
        </div>
      ))}
      {pages > 1 && <Pager sm page={pg} pages={pages} total={runs.length} size={RUNS_PAGE} onPage={setPage} />}
      <button onClick={openFolder} className="flex w-full items-center gap-2 rounded-xl px-2.5 py-2 text-[12.5px] text-muted hover:bg-hover hover:text-fg"><FolderOpen size={14} /> {t("wf_open_folder")}</button>
    </div>
  );
  const detail = rid && <RunDetail key={rid} wf={wf} rid={rid} live={wfLive[rid]} onBack={wide ? null : () => setPicked(null)} onStep={onStep} onRun={onRun} openFirst={openFirst} onOpened={onOpened} />;
  return <div className="absolute inset-0 flex">{(wide || !rid) && list}{rid && <div className="min-w-0 flex-1 overflow-y-auto">{detail}</div>}</div>;
}
export { RUN, ago, toolName };
