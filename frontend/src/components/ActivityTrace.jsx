import { dec } from "../lib/num";
import { memo, useEffect, useRef, useState } from "react";
import { useSeconds } from "../lib/second";
import {
  Hourglass,
  AlertTriangle, Archive, Brain, Bug, ChevronRight, FileCode2, FileText, FolderTree, GitCommit, Globe,
  Image, ListChecks, Loader2, MessageSquareText, Play, Search, ShieldAlert, Terminal, X, Trash2, Square, Cloud, Share2, Sparkles, RotateCw,
  FilePen, FileSearch, Users, BookMarked, Plug, Camera, MapPin, Cpu, Copy, Download,
  Wand2, Clapperboard, Film, ScanEye, AudioLines, FileAudio, Gauge, Network, Info,
} from "lucide-react";
import { useStore, useT } from "../lib/store";
import { FaviconStack, PhotoResults, SearchResults } from "./SearchCards";
import { api } from "../lib/api";
import { copyText } from "../lib/clipboard";
import CodeBlock from "./CodeBlock";
import { providerHint, stripActionEcho, toolErrorLine } from "../lib/errors";
import Markdown from "./Markdown";
import ThinkText from "./ThinkText";
import ProcProgress from "./ProcProgress";
import { maskSecrets } from "../lib/secrets";
import { formatPercent } from "../lib/fileTypes";
import { useKeptOpen } from "../lib/keptOpen";
import { CommandOutput } from "./ChatBits";

// "2026-11-23-03-47" in the user's own time (toISOString is UTC: a 03:47 export was named 00-47).
const localStamp = (d = new Date()) => {
  const p = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}-${p(d.getHours())}-${p(d.getMinutes())}`;
};

const KIND = {
  thinking: [Brain, "thinking"], plan: [ListChecks, "step_plan"], file: [FileCode2, "step_file"],
  read: [FileText, "step_read"], list: [FolderTree, "step_list"], command: [Terminal, "step_command"],
  process: [Play, "step_process"], job: [Hourglass, "step_job"], search: [Search, "step_search"], fetch: [Globe, "step_fetch"],
  handover: [ScanEye, "step_handover"], visual: [Image, "step_visual"], debug: [Bug, "step_debug"], git: [GitCommit, "step_git"],
  document: [FileText, "step_document"], approval: [ShieldAlert, "approval_needed"], policy: [ShieldAlert, "approval_needed"],
  note: [MessageSquareText, "step_note"], compress: [Archive, "step_compress"], prepare: [Loader2, "step_prepare"],
  delete: [Trash2, "step_delete"], stop: [Square, "step_stop"], fallback: [Cloud, "step_fallback"],
  budget: [AlertTriangle, "step_budget"], skill: [Sparkles, "step_skill"], retry: [RotateCw, "step_retry"],
  edit: [FilePen, "step_edit"], grep: [FileSearch, "step_grep"], delegate: [Users, "step_delegate"], memory: [BookMarked, "step_memory"],
  mcp: [Plug, "step_mcp"], google: [Cloud, "step_google"], social: [Share2, "step_social"], team: [Users, "step_team"], office: [Users, "step_office"], screenshot: [Camera, "step_screenshot"], catalog: [Sparkles, "step_catalog"],
  places: [MapPin, "step_places"], photo: [Image, "step_photo"], system: [Cpu, "step_system"], system_info: [Cpu, "step_system"],
  hardware_info: [Cpu, "step_system"], software_info: [Cpu, "step_system"], mobile_info: [Cpu, "step_system"],
  // made, not searched: a picture or a clip the AI generates, a video cut together, a voice-over, a check of a file
  image_gen: [Wand2, "step_image_gen"], video_gen: [Clapperboard, "step_video_gen"], video_edit: [Film, "step_video_edit"],
  inspect: [ScanEye, "step_inspect"], speech: [AudioLines, "step_speech"], sound: [AudioLines, "step_sound"], transcribe: [FileAudio, "step_transcribe"],
  // F1/F2 (audit 2026-12-09): browser actions and diagrams had no entry and showed the warning icon
  browser: [Globe, "step_browser"], diagram: [Network, "step_diagram"],
  // 2026-12-15: these three showed their raw tool name (external_agent, need_tools, todo)
  external: [Cpu, "step_external"], external_agent: [Cpu, "step_external"], tools_open: [Plug, "step_tools_open"],
  need_tools: [Plug, "step_tools_open"], todo: [ListChecks, "step_todo"],
};

// F7: the four system tools read different things; the step says which
const SYSTEM_KEY = { hardware_info: "step_system_hardware", software_info: "step_system_software", mobile_info: "step_system_mobile" };

// The label key of a step, the same on screen and in the exported Markdown (F3: the export said "Thinking" for a
// finished thought; F4/F5: a finished debug round and a failed command read as still running / as success).
// Notes the app itself wrote (their titles from the orchestrator); every other note is the model's own text (its role
// as the title). Shown apart, so a reader can tell the app's notes from what the model wrote (audit Bulgu 41).
const APP_NOTES = new Set(["language", "context", "tools", "resume", "memory", "budget", "salvage", "online", "loop", "factory", "process", "job", "job_wait", "handoff", "cancel_request", "cancel_result"]);
export const isAppNote = (step) => step.kind === "note" && APP_NOTES.has(step.title);

function stepKey(step) {
  const [, key0] = KIND[step.kind] || [null, step.kind];
  const d = step.data || {};
  let key = step.kind === "retry" && OWN_RETRY.has(step.title) ? `step_retry_${step.title}` : key0;
  if (step.kind === "note" && (step.title === "steer" || step.data?.role === "user")) return "user";
  if (step.kind === "note") return isAppNote(step) || step.data?.role === "system" ? "step_note_app" : "step_note_model";
  if (step.kind === "budget" && d.limit) return `step_budget_${d.limit}`; // which limit: tokens, steps, calls, minutes
  if (step.kind === "document") {
    if (d.tool === "doc_template" || step.title === "doc_template") key = "step_document_template";
    else if (step.status === "error") key = "step_document_failed";
    else if (step.status === "running") key = "step_document_running";
  }
  if (step.kind === "fetch") {
    if (d.cancelled) return "cancelled";
    if (d.download_failed) return "err_download_failed";
    if (d.downloading) return "download";
    if (d.reused || d.local_tool) return "step_system";
  }
  if (step.kind === "fetch" && d.saved) key = "step_fetch_saved";
  if (step.kind === "system" && SYSTEM_KEY[d.tool || step.title]) key = SYSTEM_KEY[d.tool || step.title];
  if (step.status === "running") return RUNNING_KEY[step.kind] || key;
  if (step.status === "error" && (step.kind === "command" || step.kind === "process")) return "step_command_failed";
  if (step.status === "done") return DONE_KEY[step.kind] || key;
  return key;
}

// The words of a heading from what a model wrote: its first readable sentence, without Markdown, HTML tags and code.
// "`$('#modal')` yanlış, düzeltiyorum" gave a heading full of code; a short name (`.env`, `admin.js`) stays. A sentence
// that needs its code to be understood is passed over; with none left, the heading says what the tools did.
const CUT = "\u0001";
export function headline(text) {
  const body = stripActionEcho(String(text || "")).replace(/```[\s\S]*?(?:```|$)/g, "\n");
  for (const raw of body.split("\n")) {
    const line = raw.replace(/^\s*(?:(?:[-*•>]|#{1,6})\s+|\d{1,2}[.)]\s+(?!\p{Ll}))/u, "").replace(/\[([^\]]*)\]\([^)]*\)/g, "$1").replace(/\*\*|__|~~/g, "")
      .replace(/`([^`]*)`/g, (_, c) => (/^[\w./@-]{2,40}$/.test(c) ? c : CUT))
      .replace(/^(\s*<\/?[a-z!][^>]*>)+|(<\/?[a-z!][^>]*>\s*)+$/gi, "").replace(/<\/?[a-z!][^>]*>?|\$\([^)]*\)?/gi, CUT);
    for (const part of line.split(/(?<=\D[.!?。！？…:])\s+|(?<=[。！？])/)) {
      let l = part;
      if (l.includes(CUT)) l = l.match(/^([^\u0001]{12,}?)\s*[:(,;][^:(,;]*\u0001/)?.[1] || "";
      l = l.replace(/\s{2,}/g, " ").trim().replace(/[:,;(]+$/, "");
      if (l.length >= 2 && /\p{L}{2}/u.test(l) && !/[{}]|=>|;$/.test(l)) return l;
    }
  }
  return "";
}

// Internal titles that only repeat the step kind are not shown; error codes (retry) are shown by their name.
const HIDDEN_TITLES = new Set(["thinking", "tools", "context", "planner", "debugger", "approval", "policy", "process", "language",
  "iteration budget exhausted", "unavailable"]);
const shownTitle = (t, step) => {
  if (step.kind === "retry") { const k = `cd_${step.title}`; const v = t(k); return v === k ? step.title : v; }
  const title = step.title === step.kind || HIDDEN_TITLES.has(step.title) ? "" : step.title;
  // Downloaded photos: the service they came from (Pexels, Pixabay, Unsplash, Openverse...).
  const from = step.data?.providers?.length ? step.data.providers.join(", ") : "";
  return from ? `${from} · ${title}` : title;
};

// Retries the app makes itself (a stream that stopped mid-file, a repetition it cut) are not a busy provider.
const OWN_RETRY = new Set(["stalled", "looping", "offline"]);

// While a file step runs (e.g. waiting for approval) nothing has changed yet: present tense.
const RUNNING_KEY = { photo: "step_photo_running", file: "step_file_running", edit: "step_edit_running", delete: "step_delete_running", screenshot: "step_screenshot_running",
  image_gen: "step_image_gen_running", video_gen: "step_video_gen_running", video_edit: "step_video_edit_running", inspect: "step_inspect_running",
  speech: "step_speech_running", sound: "step_sound_running", transcribe: "step_transcribe_running", thinking: "thinking" };
// A finished reasoning step says it is over ("Thought"), the running one "Thinking"
const DONE_KEY = { thinking: "thought", debug: "step_debug_done" };

// Unified diff (edit_file step, approval card): added lines green, removed red, hunk headers muted.
// The differences of a file with its line numbers (old and new), and a plain line between two places instead of "@@ -6,5 +6,6 @@".
// flat: inside a frame of its own already.
export function DiffView({ diff, height = "max-h-80", flat = false }) {
  const rows = [];
  let a = 0, b = 0, first = true;
  for (const l of diff.split("\n")) {
    if (l.startsWith("--- ") || l.startsWith("+++ ")) continue;
    const at = l.match(/^@@ -(\d+)(?:,\d+)? \+(\d+)/);
    if (at) { a = +at[1]; b = +at[2]; rows.push({ k: "at", gap: !first }); first = false; continue; }
    if (l.startsWith("@@")) { rows.push({ k: "at", gap: !first }); first = false; continue; } // "@@ appended @@": a part without line numbers
    const k = l[0] === "+" ? "add" : l[0] === "-" ? "del" : "same";
    if (k === "same" && !l && rows.length === 0) continue;
    rows.push({ k, text: k !== "same" || (a || b) && l[0] === " " ? l.slice(1) : l, a: k === "add" ? "" : a || "", b: k === "del" ? "" : b || "", sign: k === "same" ? "" : l[0] });
    if (k !== "add" && a) a += 1;
    if (k !== "del" && b) b += 1;
  }
  while (rows.length && rows[rows.length - 1].k === "same" && !rows[rows.length - 1].text) rows.pop();
  const wide = `${Math.max(2, String(Math.max(a, b)).length) + 1}ch`;
  return (
    <div dir="ltr" className={`${height} overflow-auto bg-code font-mono text-xs leading-[1.65] ${flat ? "" : "rounded-xl border border-line"}`}>
      <div className="w-max min-w-full py-1">
        {rows.map((r, i) => r.k === "at" ? (r.gap ? <div key={i} className="my-1 border-t border-dashed border-line" /> : null) : (
          <div key={i} className={`flex ${r.k === "add" ? "bg-ok/10" : r.k === "del" ? "bg-danger/10" : ""}`}>
            {b > 0 && <span className="sticky start-0 flex shrink-0 select-none bg-code pe-1 text-end text-[11px] text-subtle/70">
              <span style={{ width: wide }}>{r.a}</span><span style={{ width: wide }}>{r.b}</span></span>}
            <span className={`w-4 shrink-0 select-none text-center ${r.k === "add" ? "text-ok" : "text-danger"}`}>{r.sign}</span>
            <span className={`whitespace-pre pe-3 ${r.k === "same" ? "text-muted" : "text-fg"}`}>{r.text || " "}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

// A compress step's detail is a small JSON object ({before, after, compressed, mode}), never shown raw: a plain
// sentence with the token drop and, for a summary pass, how many messages were folded into it.
function CompressSummary({ detail, t }) {
  let c;
  try { c = JSON.parse(detail); } catch { c = null; }
  if (!c || typeof c.before !== "number" || typeof c.after !== "number") {
    return <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-xl border border-line bg-code p-2.5 font-mono text-xs text-muted">{detail}</pre>;
  }
  const pct = c.before > 0 ? Math.round((1 - c.after / c.before) * 100) : 0;
  return (
    <div className="rounded-xl border border-line bg-panel/60 px-3 py-2 text-xs text-muted">
      <div className="font-mono text-fg/80">
        {c.before.toLocaleString()} → {c.after.toLocaleString()} {t("unit_tokens")}
        {pct > 0 && <span className="ms-1.5 text-ok">(−{formatPercent(pct)})</span>}
      </div>
      {c.mode === "summary" && c.compressed != null && (
        <div className="mt-0.5 text-subtle">{t("compress_messages_folded", { n: c.compressed })}</div>
      )}
      {c.mode === "trim" && <div className="mt-0.5 text-subtle">{t("compress_trim_desc")}</div>}
    </div>
  );
}

// One progress bar per process: under the latest step about it (the start step, then a wait for it showed the same
// download twice).
const procOf = (s) => (s.data || {}).process_id || (s.data || {}).args?.id || ((s.data || {}).tool && ["run", "start"].includes(s.data.tool) ? `cmd:${s.data.command || ""}` : null);
function barAt(steps, step) {
  const key = procOf(step);
  if (!key) return true;
  const ids = new Set([key]);
  if (key.startsWith("cmd:")) for (const s of steps) if ((s.data || {}).command && `cmd:${s.data.command}` === key && s.data.process_id) ids.add(s.data.process_id);
  if ((step.data || {}).process_id) ids.add(step.data.process_id);
  for (let i = steps.length - 1; i >= 0; i -= 1) {
    const k = procOf(steps[i]);
    if (k && (ids.has(k) || ids.has((steps[i].data || {}).process_id))) return steps[i] === step;
  }
  return true;
}

const Step = memo(function Step({ step: given, bar = true, ms }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  // A stored step whose long detail came cut (see the messages API): the whole of it loads when it is opened.
  const [full, setFull] = useState(null);
  useEffect(() => {
    if (!open || full || !given.lazy) return;
    api.get(`/api/messages/${given.lazy.mid}/steps/${given.lazy.i}`).then(setFull).catch(() => {});
  }, [open, full, given.lazy]);
  const given2 = full || given;
  // A reasoning step that is still running has nothing to open yet: its text streams in the live box under the steps
  // (written into both places at once, the stream could be followed in neither). It fills when thinking ends.
  const step = given2.kind === "thinking" && given2.status === "running" ? { ...given2, detail: "" } : given2;
  const [Icon] = isAppNote(step) ? [Info] : KIND[step.kind] || [AlertTriangle];
  // A stream that stopped mid-file is not a busy provider: its own heading (the file is kept and continued).
  const label = stepKey(step);
  const d = step.data || {};
  const running = step.status === "running";
  const showTitle = !["thinking", "note", "compress"].includes(step.kind);
  const noteText = step.kind === "note" ? stripActionEcho(step.detail) : "";
  const noteLine = step.kind === "note" ? headline(noteText) : "";
  const lines = (step.kind === "edit" || step.kind === "file") && step.status === "done" && d.added != null ? ` · +${d.added} −${d.removed}` : "";
  // The live label already names the file and its characters: only the elapsed time is added here (it was shown twice).
  const chars = step.kind === "retry" ? (d.until_online ? (d.seconds != null ? ` · ${fmtDur(t, d.seconds * 1000)}` : "")
    : ` · ${d.seconds} ${t("unit_s")} · #${d.attempt}`) : step.kind !== "prepare" ? ""
    : (d.seconds ? ` · ${fmtDur(t, d.seconds * 1000)}` : "");
  // web_search / research: result cards; stock_photo: the downloaded photos
  const cards = ["web_search", "research"].includes(d.tool) && Array.isArray(d.results) ? d.results : [];
  const photos = d.tool === "stock_photo" && Array.isArray(d.photos) ? d.photos : [];
  return (
    <div className="text-[13px]">
      <button onClick={() => step.detail && setOpen(!open)} aria-expanded={step.detail ? open : undefined}
        className={`flex w-full items-center gap-2 rounded-lg px-1.5 py-1 text-start text-muted ${step.detail ? "hover:bg-hover" : "cursor-default"}`}>
        <span className={`grid h-5 w-5 shrink-0 place-items-center ${step.status === "error" ? "text-danger" : running ? "text-accent" : "text-subtle"}`}>
          {running ? <Loader2 size={14} className="animate-spin" /> : <Icon size={14} />}
        </span>
        <span className={`shrink-0 font-medium ${running ? "shimmer" : "text-fg/80"}`}>{t(label)}</span>
        {noteLine && <span className="truncate text-xs text-subtle">{noteLine}</span>}
        {step.kind === "fetch" && Number.isFinite(d.bytes) && (
          <span className="shrink-0 font-mono text-xs text-subtle">
            {d.bytes.toLocaleString()} B{d.total > 0 ? " / " + d.total.toLocaleString() + " B" : ""}
          </span>
        )}
        {showTitle && <span className="truncate font-mono text-xs text-subtle">{step.kind === "prepare" ? prepareLabel(t, d, step.title) : shownTitle(t, step)}{chars}{lines}</span>}
        {!running && cards.length > 0 && <FaviconStack results={cards} />}
        {!running && photos.length > 0 && <span className="shrink-0 whitespace-nowrap text-[11px] text-subtle">{t("photo_count", { n: photos.length })}</span>}
        <span className="ms-auto flex shrink-0 items-center gap-1">
          {step.status === "error" && <X size={13} className="text-danger" />}
          {ms >= 1000 && !running && <span className="text-[11.5px] tabular-nums text-subtle">{fmtDur(t, ms)}</span>}
          <span className="grid w-3.5 place-items-center text-subtle">{step.detail ? <ChevronRight size={13} className={`transition-transform ${open ? "rotate-90" : "rtl:rotate-180"}`} /> : null}</span>
        </span>
      </button>
      {bar && ["run", "start", "process"].includes(d.tool) && (running || d.process_id) && <ProcProgress processId={d.process_id || d.args?.id || (d.tool === "process" ? (step.title || "").trim() : undefined)} command={d.command} stepId={step.id} />}
      {open && step.detail && (
        <div className="fade-in ms-7 mt-1">
          {d.tool === "write_file" && step.kind !== "note" ? (
            <>
              <CodeBlock code={step.detail} language={d.language} path={d.path} />
              <button onClick={() => useStore.getState().openFile(d.path)} className="text-xs text-accent hover:underline">{t("open_editor")}</button>
            </>
          ) : d.tool === "edit_file" && d.diff ? (
            <>
              <DiffView diff={d.diff} />
              <button onClick={() => useStore.getState().openFile(d.path)} className="text-xs text-accent hover:underline">{t("open_editor")}</button>
            </>
          ) : cards.length > 0 && step.status !== "error" ? (
            <SearchResults results={cards} engines={d.engines} raw={step.detail} />
          ) : photos.length > 0 && step.status !== "error" ? (
            <PhotoResults photos={photos} rawUrl={rawUrl} />
          ) : step.kind === "note" ? (
            <div className="note-md max-h-80 overflow-auto rounded-xl border border-line bg-panel/60 px-3 py-1.5"><Markdown text={noteText} /></div>
          ) : step.kind === "thinking" ? (
            // the saved reasoning, rendered like the live box: Markdown, tables, code in highlighted blocks
            <div className="think-saved note-md max-h-[28rem] overflow-auto rounded-xl border border-line bg-panel/60 px-3 py-1.5"><ThinkText text={step.detail} /></div>
          ) : step.kind === "compress" ? (
            <CompressSummary detail={step.detail} t={t} />
          ) : ["retry", "fallback"].includes(step.kind) ? (
            <ProviderIssue step={step} t={t} />
          ) : ["run", "start"].includes(d.tool) && (d.command || d.args?.argv) ? (
            <>
              {/* The exact command that ran (shell, folder), then its output. */}
              <div className="mb-1 flex flex-wrap items-center gap-x-2 text-[11px] text-subtle">
                <span className="rounded bg-hover px-1.5 py-px font-mono">{d.args?.shell || (d.args?.argv ? "exec" : "")}</span>
                {d.args?.cwd && <span className="truncate font-mono">{d.args.cwd}</span>}
              </div>
              <CodeBlock code={d.command || (Array.isArray(d.args.argv) ? d.args.argv.join(" ") : String(d.args.argv))}
                language={{ powershell: "powershell", powershell5: "powershell", pwsh: "powershell", bash: "shell", cmd: "bat", python: "python", node: "javascript", php: "php" }[d.args?.shell] || "shell"} />
              {step.status === "error" && toolErrorLine(t, step.detail) && (
                <div className="mt-1 rounded-lg bg-danger/5 px-2.5 py-1.5 text-[12.5px] text-danger">{toolErrorLine(t, step.detail)}</div>
              )}
              <CommandOutput text={step.detail} name={String(d.command || d.args?.argv?.[0] || "").trim().split(/\s+/)[0].split(/[\\/]/).pop()} />
            </>
          ) : (
            <>
              {step.status === "error" && toolErrorLine(t, step.detail) ? (
                // in the user's language; the words meant for the model only on request
                <div className="rounded-lg bg-danger/5 px-2.5 py-1.5 text-[12.5px] text-danger">{toolErrorLine(t, step.detail)}
                  <details className="mt-1 text-[11px] text-subtle">
                    <summary className="cursor-pointer select-none">{t("tech_detail")}</summary>
                    <pre className="mt-1 max-h-72 overflow-auto whitespace-pre-wrap font-mono">{step.detail}</pre>
                  </details>
                </div>
              ) : <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-xl border border-line bg-code p-2.5 font-mono text-xs text-muted">{step.detail}</pre>}
            </>
          )}
        </div>
      )}
    </div>
  );
});

// A retry or a switch to another model: what happened in the user's language (from the error code), the provider's
// own English message only under "technical detail".
function ProviderIssue({ step, t }) {
  const d = step.data || {};
  const code = step.kind === "retry" ? step.title : d.reason || "";
  const k = `err_${code}`;
  const what = providerHint(t, step.detail) || (t(k) === k ? "" : t(k));
  return (
    <div className="space-y-1.5 rounded-xl border border-line bg-panel/60 px-3 py-2 text-[12.5px]">
      {step.kind === "fallback" && d.from && <div className="font-medium">{t("fb_switched", { from: d.from, to: d.to || step.title })}</div>}
      <div className="text-muted">{what || t("err_generic")}</div>
      {step.kind === "retry" && d.until_online ? (
        <div className="text-subtle">{d.seconds != null ? t("retry_until_online", { s: d.seconds }) : t("retry_until_online_wait")}</div>
      ) : step.kind === "retry" && d.seconds != null && <div className="text-subtle">{t("retry_wait", { s: d.seconds, n: d.attempt || 1 })}</div>}
      {step.detail && (
        <details className="text-[11px] text-subtle">
          <summary className="cursor-pointer select-none">{t("tech_detail")}</summary>
          <pre className="mt-1 whitespace-pre-wrap font-mono">{step.detail}</pre>
        </details>
      )}
    </div>
  );
}

// Screenshots the model took while working, shown inline (also while the step list is collapsed);
// a click opens them in the image viewer.
export const shotsOf = (steps) => (steps || []).filter((s) => s.kind === "screenshot" && s.status === "done" && s.data?.screenshot
  && /\.(png|jpe?g)$/i.test(s.data.screenshot));
const rawUrl = (path) => useStore.getState().fileApi(`/fs/raw?path=${encodeURIComponent(path)}`);
const screenshotPreviewUrl = (path) => `${rawUrl(path)}&thumbnail=true`;
// A shot whose file is gone (an agent removed it; older chats, before the app kept its own copy): the card dims
// instead of showing a broken-image icon with alt text.
const shotGone = (e) => { const el = e.currentTarget; el.style.visibility = "hidden"; el.parentElement?.classList.add("opacity-40"); };

function ShotStrip({ shots }) {
  const t = useT();
  const paths = shots.map((s) => s.data.screenshot);
  // One compact, scrollable row: phone-sized shots in a phone frame, desktop shots in a browser frame. (Full-width
  // 300 px cards, several per task, pushed the conversation far down.)
  return (
    <div className="ms-2 mt-1.5 flex snap-x gap-2.5 overflow-x-auto pb-1.5 ps-2 [scrollbar-width:thin]">
      {shots.map((s, i) => {
        const [w, h] = s.data.size || [];
        const phone = w && h && h > w * 1.2;
        let host = s.data.url || "";
        try { host = new URL(host).host || host; } catch {}
        const open = (e) => { e.preventDefault(); e.stopPropagation(); useStore.getState().viewImages(paths, i); };
        return (
          <button type="button" key={s.id} onClick={open} title={`${t("open_image")} · ${s.data.title || s.data.url || ""}`}
            className={`group shrink-0 snap-start text-start ${phone ? "w-[112px]" : "w-[232px]"}`}>
            {phone ? (
              <div className="relative h-[220px] overflow-hidden rounded-[20px] border-[3px] border-fg/85 bg-panel shadow-[0_6px_18px_rgb(0_0_0/0.18)] transition group-hover:-translate-y-0.5 group-hover:shadow-[0_10px_24px_rgb(0_0_0/0.25)]">
                <span className="absolute left-1/2 top-1 z-10 h-1.5 w-8 -translate-x-1/2 rounded-full bg-fg/85" />
                <img src={screenshotPreviewUrl(s.data.screenshot)} onError={shotGone} alt={s.data.title || host} loading="lazy" decoding="async" className="h-full w-full object-cover object-top" />
              </div>
            ) : (
              <div className="overflow-hidden rounded-xl border border-line bg-elev shadow-[0_4px_14px_rgb(0_0_0/0.10)] transition group-hover:-translate-y-0.5 group-hover:border-accent/50 group-hover:shadow-[0_8px_22px_rgb(0_0_0/0.16)]">
                <div className="flex items-center gap-1 border-b border-line bg-panel px-2 py-1">
                  <span className="h-1.5 w-1.5 rounded-full bg-[#ff5f57]" /><span className="h-1.5 w-1.5 rounded-full bg-[#febc2e]" /><span className="h-1.5 w-1.5 rounded-full bg-[#28c840]" />
                  <span className="ms-1 min-w-0 flex-1 truncate rounded bg-hover px-1.5 font-mono text-[9.5px] text-subtle">{host}</span>
                </div>
                <img src={screenshotPreviewUrl(s.data.screenshot)} onError={shotGone} alt={s.data.title || host} loading="lazy" decoding="async" className="h-[130px] w-full object-cover object-top" />
              </div>
            )}
            <div className="mt-1 flex items-center gap-1 px-0.5">
              <Camera size={11} className="shrink-0 text-subtle" />
              <span className="min-w-0 flex-1 truncate text-[11px] font-medium text-fg/75">{s.data.title || host}</span>
              {w && h && <span className="shrink-0 font-mono text-[9.5px] text-subtle">{w}×{h}</span>}
            </div>
          </button>
        );
      })}
    </div>
  );
}

// Steps are always grouped under one header. While a run is live the group stays collapsed and shows only the
// current step, so a long task never turns into a long list; a click opens every step (live or finished).
const sec = (ms) => (ms >= 10000 ? dec(ms / 1000, 0) : dec(ms / 1000, 1));
// tokens per second with two decimals (187.60), in the reader's number format
export const fmtTps = (v) => dec(Number(v), 2);

// "42 sn", "1 dk 30 sn", "1 sa 4 dk": how long a task has been (or was) running.
export function fmtDur(t, ms) {
  const s = Math.max(0, Math.round(ms / 1000));
  if (s < 60) return `${s} ${t("unit_s")}`;
  if (s < 3600) return `${Math.floor(s / 60)} ${t("unit_m")} ${s % 60} ${t("unit_s")}`;
  return `${Math.floor(s / 3600)} ${t("unit_h")} ${Math.floor((s % 3600) / 60)} ${t("unit_m")}`;
}

// Ticks every second while the task runs.
function Elapsed({ since }) {
  const t = useT();
  const s = useSeconds(since);
  return <span className="font-mono text-[12px] tabular-nums text-accent">· {fmtDur(t, s * 1000)}</span>;
}

// What the model is doing while a "preparing" step shows: waiting for the first token, writing the answer or a tool
// call (streamed or sent at the end by the provider).
// A tool's label; a tool without one in the language file shows its name ("my location"), never the raw key.
const toolLabel = (t, name) => { const k = `tool_${name}`; const v = t(k); return v && v !== k ? v : String(name || "").replace(/_/g, " "); };

function prepareLabel(t, d, title) {
  const tok = d.prompt_tokens ? (d.prompt_tokens >= 1000 ? `${dec(d.prompt_tokens / 1000, 1)}K` : d.prompt_tokens) : "?";
  // The model only while waiting for its first answer (which one is slow to start); while it writes, the file and
  // its size say everything ("auto · 15.5K" repeated what was already there).
  const model = d.model && d.phase === "first" ? ` · ${String(d.model).split(":").slice(1).join(":")}` : "";
  // Always concrete: which file and how many characters so far, or how long nothing came and what happens next.
  const kb = (n) => (n >= 1000 ? `${dec(n / 1000, 1)}K` : String(n));
  // The file it is about; a write / edit whose path has not arrived yet says so (the model wrote the content first).
  const fileTool = ["write_file", "edit_file", "make_doc", "read_file"].includes(d.tool || title);
  const target = d.target && !/[<>{}\n]/.test(d.target) ? ` · ${d.target}` : (fileTool && d.phase === "tool_stream" ? ` · ${t("prep_target_pending")}` : "");
  // The check has its answer: the provider is up, so no "it may be busy" and no countdown beside it (user, 2026-12-26).
  const alive = d.probe?.state === "alive";
  const text = d.phase === "first" ? t("prep_first", { tok })
    : d.phase === "tool_stream" ? `${t("prep_tool_stream")}: ${toolLabel(t, title)}${target} · ${t("prep_chars", { n: kb(d.chars || 0) })}`
      : d.phase === "tool_silent"
        ? (d.local ? t("prep_tool_silent_local", { s: d.idle || 0 })
            : t("prep_tool_silent_wait", { s: d.idle || 0 }))
        : d.phase === "after_think" ? t("prep_after_think", { s: d.idle || 0 })
        : d.phase === "think_stalled" ? t("prep_think_stalled", { s: d.idle || 0 })
        : alive && d.phase === "stalled" ? t("prep_alive", { s: d.idle || 0, ms: dec((d.probe.ms || 0) / 1000, 1) })
        : d.phase === "stalled" ? (d.stall_in != null ? t("prep_stalled", { s: d.idle || 0, left: d.stall_in }) : t("prep_stalled_local", { s: d.idle || 0 }))
          : d.phase === "writing" ? t("prep_writing") : toolLabel(t, title);
  // The connection check of a silent stream: checking / provider answers (the stream is lost: resuming) / slow (the
  // model is still working) - so "is it working or did it drop?" is answered on screen.
  const probe = d.probe?.state && !(alive && ["stalled", "tool_silent"].includes(d.phase)) ? ` · ${t(`probe_${d.probe.state}`, { s: dec((d.probe.ms || 0) / 1000, 1) })}` : "";
  return text + probe + model;
}

// Where a finished task spent its time. 2026-12-21 ("the performance lines are a tangle, make them tidy and fit a phone"):
// the main numbers as tiles, where the time went as one coloured bar with its legend, the rest as label / value rows.
// The tiles and rows wrap by the room they have (auto-fit), so a phone shows two columns and a wide chat four.
const SPLIT = [["model_ms", "timing_model", "bg-accent"], ["tools_ms", "timing_tools", "bg-ok"], ["team_ms", "timing_team", "bg-[#8b5cf6]"],
  ["side_ms", "timing_side", "bg-[#06b6d4]"], ["retry_ms", "timing_retry", "bg-warn"], ["overhead_ms", "timing_app", "bg-subtle"]];

function TimingRow({ timing }) {
  const t = useT();
  const u = t("unit_s");
  const num = (n) => (n || 0).toLocaleString();
  const tools = Object.entries(timing.tools || {}).sort((a, b) => b[1].ms - a[1].ms).slice(0, 6);
  const tiles = [
    timing.first_ms != null && [t("timing_first"), `${sec(timing.first_ms)} ${u}`, ""],
    [t("timing_model"), `${sec(timing.model_ms)} ${u}`, [timing.turns && t("timing_turns", { n: timing.turns }),
      timing.model_wait_ms && `${t("timing_wait")} ${sec(timing.model_wait_ms)} ${u}`].filter(Boolean).join(" · ")],
    timing.out_tokens > 0 && [t("timing_output"), num(timing.out_tokens), [t("unit_tokens"), timing.tps && `${fmtTps(timing.tps)} ${t("unit_tps")} ${t("speed_avg_short")}`].filter(Boolean).join(" · ")],
    timing.budget?.cap > 0 && [t("timing_budget"), formatPercent(Math.min(100, timing.budget.used / timing.budget.cap * 100)),
      `${num(timing.budget.used)} / ${num(timing.budget.cap)}`, timing.budget.used / timing.budget.cap],
  ].filter(Boolean);
  const split = SPLIT.map(([k, label, color]) => [t(label), timing[k] || 0, color]).filter(([, ms]) => ms > 0);
  const whole = split.reduce((a, [, ms]) => a + ms, 0) || 1;
  const rows = [
    (timing.cached_tokens || timing.fresh_tokens) && [t("timing_prompt"),
      t("timing_prompt_split", { fresh: num(timing.fresh_tokens), cached: num(timing.cached_tokens) })],
    tools.length > 0 && [t("timing_tools"), tools.map(([k, v]) => `${k} ${sec(v.ms)} ${u}${v.n > 1 ? ` ×${v.n}` : ""}`).join(" · ")],
    timing.agents?.n > 0 && [t("timing_agents"), t("timing_agents_split", { n: timing.agents.n, input: num(timing.agents.input),
      cached: num(timing.agents.cached), output: num(timing.agents.output) })
      + ` · ${sec(timing.agents.secs * 1000)} ${u}` + (timing.agents.cost ? ` · $${timing.agents.cost.toFixed(4)}` : "")
      + (timing.agents.failed ? ` · ${t("timing_agents_failed", { n: timing.agents.failed })}` : "")],
    timing.repeats > 0 && [t("timing_repeats"), timing.repeats],
    timing.verified && [t("timing_verified"), t(`verified_${timing.verified}`)],
  ].filter(Boolean);
  return (
    <div className="fade-in mb-1.5 overflow-hidden rounded-xl border border-line bg-panel/40 text-[12px]">
      <div className="grid grid-cols-[repeat(auto-fit,minmax(118px,1fr))] gap-px bg-line">
        {tiles.map(([k, v, sub, frac]) => (
          <div key={k} className="min-w-0 bg-elev px-3 py-2">
            <div className="truncate text-[11px] text-subtle">{k}</div>
            <div className="truncate text-[15px] font-semibold tabular-nums text-fg">{v}</div>
            {frac != null && (
              <div className="mt-1 h-1 overflow-hidden rounded-full bg-hover">
                <div className={`h-full rounded-full ${frac > 0.9 ? "bg-danger" : frac > 0.7 ? "bg-warn" : "bg-accent"}`} style={{ width: `${Math.max(2, Math.min(100, frac * 100))}%` }} />
              </div>
            )}
            {sub && <div className="mt-0.5 line-clamp-2 text-[11px] leading-snug tabular-nums text-muted" title={sub}>{sub}</div>}
          </div>
        ))}
      </div>
      {split.length > 1 && (
        <div className="border-t border-line px-3 py-2">
          <div className="mb-1.5 text-[11px] text-subtle">{t("timing_where")}</div>
          <div className="flex h-2 gap-px overflow-hidden rounded-full bg-hover">
            {split.map(([label, ms, color]) => <div key={label} className={color} style={{ width: `${ms / whole * 100}%` }} title={`${label} ${sec(ms)} ${u}`} />)}
          </div>
          <div className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1">
            {split.map(([label, ms, color]) => (
              <span key={label} className="inline-flex items-center gap-1.5 text-[11.5px] text-muted">
                <span className={`h-2 w-2 shrink-0 rounded-sm ${color}`} />{label}
                <span className="tabular-nums text-fg/80">{sec(ms)} {u}</span>
              </span>
            ))}
          </div>
        </div>
      )}
      {rows.length > 0 && (
        <dl className="divide-y divide-line/70 border-t border-line">
          {rows.map(([k, v]) => (
            <div key={k} className="flex flex-col gap-0.5 px-3 py-1.5 sm:flex-row sm:gap-3">
              <dt className="shrink-0 text-subtle sm:w-36">{k}</dt>
              <dd className="min-w-0 break-words tabular-nums text-muted">{v}</dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  );
}

const STEP_WINDOW = 60;

// The task's steps as Markdown (copy or .md download): what ran, on which file, with the notes, reasoning, errors
// and outputs as they were stored (long stored details come cut; opened steps load in full).
export function stepsMarkdown(t, given, timing, model) {
  const steps = visibleSteps(given);
  const out = [`## ${t(steps.length === 1 ? "steps_one" : "steps", { n: steps.length })}` + (timing?.total_ms != null ? ` · ${fmtDur(t, timing.total_ms)}` : "")
    + (timing?.tps ? ` · ${fmtTps(timing.tps)} ${t("unit_tps")} ${t("speed_avg_short")}` : ""), ""];
  if (model) out.splice(1, 0, `${t("timing_model")}: ${model}`);
  const clockOf = (ts) => new Date(ts * 1000).toISOString().replace("T", " ").slice(0, 19) + "Z";
  for (const s of steps) {
    const key = stepKey(s);
    const d = s.data || {};
    const mark = s.status === "error" ? "❌" : s.status === "running" ? "⏳" : "✅";
    const title = ["thinking", "note", "compress"].includes(s.kind) ? "" : ` \`${shownTitle(t, s)}\``;
    const lines = d.added != null ? ` (+${d.added} −${d.removed})` : "";
    // the step's own time, and the model's output speed next to it when the step was the model writing
    // "not measured" and "under 0.1 s" are different things (Sorun 33)
    const took = (s.ms == null ? (s.status === "running" ? "" : ` · ${t("time_unmeasured")}`) : s.ms < 100 ? ` · <0.1 ${t("unit_s")}` : ` · ${sec(s.ms)} ${t("unit_s")}`)
      + (s.ms > 0 && d.tps ? ` · ${fmtTps(d.tps)} ${t("unit_tps")}` : "");
    out.push(`- ${mark} **${t(key)}**${title}${lines}${took}`);
    const facts = [d.agent && `agent=${d.agent}`, d.model && `model=${d.model}`, d.tool && `tool=${d.tool}`, !d.source && d.role && `role=${d.role}`,
      s.t0 && s.ts && `${clockOf(s.t0)} → ${s.status === "running" ? "…" : clockOf(s.ts)}`, `state=${d.cancelled ? "cancelled" : s.status}`,
      d.exit_code != null && `exit_code=${d.exit_code}`, d.log_path && `log=${d.log_path}`, d.path && `path=${d.path}`].filter(Boolean);
    out.push(`  - ${facts.join(" · ")}`);
    if (d.source && (d.received_at || d.requested_at || d.finished_at)) {
      const at = d.finished_at || d.received_at || d.requested_at;
      out.push("  > " + [d.role, d.source, d.result, new Date(at * 1000).toISOString(), d.run_id].filter(Boolean).join(" · "));
    }
    const detail = String((s.kind === "note" && key !== "user" ? stripActionEcho(s.detail) : s.detail) || "").trim();
    if (detail) {
      const fence = s.kind === "note" || s.kind === "thinking" ? null : "```";
      const body = detail.length > 6000 ? detail.slice(0, 6000) + `\n… [${t("export_cut", { n: (detail.length - 6000).toLocaleString() })}]`
        : s.lazy ? `${detail}\n… [${t("export_cut_stored")}]` : detail;
      out.push(fence ? `  ${fence}\n${body.split("\n").map((l) => "  " + l).join("\n")}\n  ${fence}`
        : body.split("\n").map((l) => "  > " + l).join("\n"));
    }
  }
  return maskSecrets(out.join("\n")) + "\n";
}

// The steps a reader counts: a "preparing" line is only shown while it runs, so the number in the header, the open
// list and the export agree (Sorun 33).
const visibleSteps = (steps) => (steps || []).filter((s) => s.kind !== "prepare" || s.status === "running");

function TraceExport({ steps, timing, model }) {
  const t = useT();
  const md = () => stepsMarkdown(t, steps, timing, model);
  const copy = async (e) => {
    e.stopPropagation();
    const ok = await copyText(md());
    useStore.getState().notify(t(ok ? "steps_copied" : "copy_failed"), ok ? "ok" : "warn");
  };
  const save = (e) => {
    e.stopPropagation();
    const url = URL.createObjectURL(new Blob([md()], { type: "text/markdown;charset=utf-8" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: `steps-${localStamp()}.md` });
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 2000);
  };
  return (
    <span className="ms-1 inline-flex items-center gap-0.5">
      <button onClick={copy} title={t("steps_copy_md")} className="rounded-md p-1 text-subtle hover:bg-hover hover:text-fg"><Copy size={12} /></button>
      <button onClick={save} title={t("steps_export_md")} className="rounded-md p-1 text-subtle hover:bg-hover hover:text-fg"><Download size={12} /></button>
    </span>
  );
}

// The model's output speed next to the elapsed time: live (tokens per second) while it thinks / writes text or code,
// the task's average when it is done. While a tool runs or the model reads, the last value stays, in grey: it used to vanish
// and come back with every step, and the row jumped with it (the user, 2026-12-25). New values glide in.
function SpeedMeter({ tps, at, avg, hold = 3000 }) {
  const t = useT();
  const [, tick] = useState(0);
  useEffect(() => { if (avg != null) return undefined; const i = setInterval(() => tick((n) => n + 1), 1000); return () => clearInterval(i); }, [avg]);
  const shown = useRef({ v: 0, at: 0 });
  const live = avg == null && !!tps && !!at && Date.now() - at < hold;
  if (tps && at && at !== shown.current.at) { const p = shown.current.v; shown.current = { v: p ? p + (tps - p) * 0.4 : tps, at }; }
  const value = avg != null ? avg : shown.current.v || null;
  if (!value) return null;
  return (
    <span title={t(avg != null ? "speed_avg" : "speed_live")}
      className={`inline-flex items-center gap-1 rounded-md px-1.5 py-px font-mono text-[11.5px] tabular-nums transition-colors duration-500 ${live ? "bg-accent-soft text-accent" : "bg-hover text-subtle"}`}>
      <Gauge size={12} className={live ? "animate-pulse" : ""} />{fmtTps(value)} {t("unit_tps")}{avg != null ? ` ${t("speed_avg_short")}` : ""}
    </span>
  );
}

// 2026-12-21 ("our steps are a tangle, group them and let them open and close"): every turn of the model is one
// group - a thinking step starts it, its note and its tool steps belong to it. The group's heading is what the model
// said it was doing in that turn (or what its tools did), with icons and counts, errors and time; finished turns stay
// closed until the reader opens them. The step labels are the ones of the steps, so every language has them.
const TALK = new Set(["thinking", "note", "compress"]);
// Waiting for the model (the request is being read, a retry) belongs to the turn it waits for: alone, it made a group
// "Hazırlanıyor" of its own above a group "Düşünüyor", each repeating its title in a row inside (user 2026-12-22).
const WAIT = new Set(["prepare", "retry"]);
export function groupsOf(steps) {
  const out = [];
  for (const s of steps) {
    const last = out[out.length - 1];
    const worked = last && last.steps.some((x) => !TALK.has(x.kind) && !WAIT.has(x.kind) || x.kind === "thinking" || x.kind === "note");
    // a model that does not show its reasoning starts its turn with what it says
    const says = s.kind === "note" && !isAppNote(s) && last?.steps.some((x) => !TALK.has(x.kind) && !WAIT.has(x.kind));
    if (!last || says || (s.kind === "thinking" || s.kind === "prepare") && worked) out.push({ id: s.id, steps: [] });
    out[out.length - 1].steps.push(s);
  }
  return out;
}

function groupFacts(t, g) {
  const tools = g.steps.filter((s) => !TALK.has(s.kind) && !WAIT.has(s.kind));
  const counts = new Map();
  for (const s of tools) {
    const k = stepKey(s);
    const c = counts.get(k) || { key: k, kind: s.kind, n: 0 };
    c.n += 1;
    counts.set(k, c);
  }
  const line = headline(g.steps.find((s) => s.kind === "note" && !isAppNote(s))?.detail);
  const summary = [...counts.values()].map((c) => (c.n > 1 ? `${t(c.key)} ×${c.n}` : t(c.key))).join(" · ");
  const first = g.steps[0], last = g.steps[g.steps.length - 1];
  const ms = last.ts && (first.t0 || first.ts) ? Math.max(0, (last.ts - (first.t0 || first.ts)) * 1000) : 0;
  const main = [...counts.values()].sort((x, y) => y.n - x.n)[0]?.kind || (line ? "note" : "thinking");
  const running = tools.some((s) => s.status === "running"); // a wait or a thought at work stands in the line under the list, not here
  return {
    title: line || summary || t(running ? "thinking" : "thought"),
    summary: line ? summary : "", main,
    running, errors: g.steps.filter((s) => s.status === "error").length, ms,
  };
}

// The line of what is happening now: always there while the task runs, always the same height, under the list. The turn at work used
// to open by itself, change its heading, lose rows and close again: the end of the list never stood still (user, 2026-12-26).
function NowRow({ steps }) {
  const t = useT();
  const [, tick] = useState(0);
  useEffect(() => { const i = setInterval(() => tick((n) => n + 1), 1000); return () => clearInterval(i); }, []);
  const at = steps.filter((s) => s.status === "running");
  const s = at.at(-1) || steps.at(-1);
  const d = s.data || {};
  const more = at.filter((x) => x.kind !== "prepare" && x.kind !== "thinking").length - 1;
  const [Icon] = KIND[s.kind] || [Loader2];
  const wait = s.kind === "prepare" && s.status === "running";
  const title = wait ? prepareLabel(t, d, s.title) : ["thinking", "note", "compress"].includes(s.kind) ? "" : shownTitle(t, s);
  const since = d.until_online || s.status !== "running" ? 0 : wait && d.seconds ? d.seconds * 1000 : Math.max(0, Date.now() - (s.t0 || s.ts || 0) * 1000);
  const bar = at.filter((x) => ["run", "start", "process"].includes(x.data?.tool)).at(-1); // a download, an install: its percent, time left and Stop
  return (<>
    <div className="flex h-8 items-center gap-2 overflow-hidden px-3 text-[13px]" aria-live="off">
      <span className="grid h-5 w-5 shrink-0 place-items-center text-accent">{at.length ? <Loader2 size={14} className="animate-spin" /> : <Icon size={14} />}</span>
      {!wait && <span className="shimmer shrink-0 font-medium">{t(stepKey(s))}</span>}
      <span className={`min-w-0 flex-1 truncate ${wait ? "shimmer font-medium" : "font-mono text-xs text-subtle"}`}>{title}</span>
      {more > 0 && <span className="shrink-0 text-[11.5px] text-subtle">+{more}</span>}
      <span className="w-20 shrink-0 text-end text-[11.5px] tabular-nums text-subtle">{since >= 1000 ? fmtDur(t, since) : ""}</span>
    </div>
    {wait && d.preview && <pre dir="auto" className="mx-3 mb-1 flex max-h-28 flex-col-reverse overflow-hidden whitespace-pre-wrap rounded-lg border border-line bg-code px-2.5 py-1.5 font-mono text-[11.5px] leading-snug text-muted [overflow-wrap:anywhere]"><span>{d.preview}</span></pre>}
    {bar && <div className="px-3 empty:hidden"><ProcProgress processId={bar.data.process_id || bar.data.args?.id || (bar.data.tool === "process" ? (bar.title || "").trim() : undefined)} command={bar.data.command} stepId={bar.id} /></div>}
  </>);
}

const Group = memo(function Group({ g, live, steps }) {
  const t = useT();
  const f = groupFacts(t, g);
  const [open, setOpen] = useState(false);  // only the reader opens a turn: what runs is in the line under the list
  // the heading already says it: a running wait and a running reasoning step (its text streams in the box below)
  const inner = g.steps.filter((s) => !(s.status === "running" && (s.kind === "prepare" || s.kind === "thinking")));
  if (live && !inner.length) return null;
  // One finished step (a thought, one command) is its own row: a heading "Thought" that opened to a row "Thought"
  // said nothing (user, 2026-12-23).
  if (inner.length === 1 && !f.running) return <div className="px-1.5 py-0.5"><Step step={inner[0]} bar={barAt(steps, inner[0])} ms={f.ms} /></div>;
  const opens = inner.length > 0;
  const isOpen = opens && open;
  const [Icon] = KIND[f.main] || [MessageSquareText];
  return (
    <div className="px-1.5 py-0.5">
      <button type="button" onClick={() => opens && setOpen(!isOpen)} aria-expanded={opens ? isOpen : undefined}
        className={`flex w-full items-center gap-2 rounded-lg px-1.5 py-1 text-start ${opens ? "hover:bg-hover" : "cursor-default"}`}>
        <span className={`grid h-5 w-5 shrink-0 place-items-center ${f.errors ? "text-danger" : "text-subtle"}`}><Icon size={14} /></span>
        <span className="flex min-w-0 flex-1 items-baseline gap-2">
          <span className="truncate text-[13px] font-medium leading-5 text-fg/85"><bdi>{f.title}</bdi></span>
          {f.summary && <span className="hidden max-w-[45%] shrink-0 truncate text-[12px] text-subtle sm:block">{f.summary}</span>}
        </span>
        <span className="flex h-5 shrink-0 items-center gap-1.5 text-[11.5px] tabular-nums text-subtle">
          {f.errors > 0 && <span className="text-danger">{t("steps_failed", { n: f.errors })}</span>}
          {f.ms >= 1000 && !f.running && <span>{fmtDur(t, f.ms)}</span>}
          <span className="grid w-3.5 place-items-center">{opens ? <ChevronRight size={13} className={`transition-transform ${isOpen ? "rotate-90" : "rtl:rotate-180"}`} /> : null}</span>
        </span>
      </button>
      {isOpen && (
        <div className="fade-in ms-[15px] border-s border-line ps-2.5">
          {inner.map((s) => <Step key={s.id} step={s} bar={barAt(steps, s)} />)}
        </div>
      )}
    </div>
  );
  // Every word of the answer renders the list again: a turn whose steps are the same ones stays as it is (only a
  // process's progress bar looks at the steps after it).
}, (a, b) => a.live === b.live && a.g.steps.length === b.g.steps.length && a.g.steps.every((s, i) => s === b.g.steps[i] && !procOf(s)));

// How much of the task's token budget is used (Sorun 37), once it matters (from 10%).
function BudgetMeter({ budget }) {
  const t = useT();
  if (!budget?.cap || budget.used < budget.cap * 0.1) return null;
  const pct = Math.round((budget.used / budget.cap) * 100);
  return (
    <span title={t("budget_live", { used: budget.used.toLocaleString(), cap: budget.cap.toLocaleString(), left: Math.max(0, budget.cap - budget.used).toLocaleString() })}
      className={`rounded-md px-1.5 py-px font-mono text-[11.5px] tabular-nums ${pct >= 80 ? "bg-warn/15 text-warn" : "bg-hover text-subtle"}`}>{t("budget_short")} {formatPercent(pct)}</span>
  );
}

// part: this is one stretch of a longer task (the user wrote in between): its own time stands in the heading, and the
// whole task's figures and export (all) are under the last stretch.
function ActivityTrace({ steps: given, all: whole, part, live, timing, started, tps, tpsAt, tpsHold, budget, model }) {
  const t = useT();
  const [open, setOpen] = useKeptOpen(given?.[0]?.id ? `trace:${given[0].id}` : "", false);
  const [wins, setWins] = useState(1); // how many stretches of older steps were asked for
  const steps = visibleSteps(given);
  if (!steps.length) return null;
  // Long tasks have hundreds of steps: the open list shows the latest ones (older on demand), so the browser does
  // not lay out and re-render every step on each live update.
  // Cut between turns, never inside one: with every new step the cut moved, the first turn became another one, and
  // the list faded in again and closed what the reader had opened (2026-12-23).
  const groups = open ? groupsOf(steps) : [];
  let from = 0;
  for (let n = 0, i = groups.length - 1; i >= 0; i -= 1) { n += groups[i].steps.length; if (n >= STEP_WINDOW * wins) { from = i; break; } }
  const hidden = groups.slice(0, from).reduce((n, g) => n + g.steps.length, 0);
  // What waits or thinks now stands in the line under the list, not in it: counted, the heading said "2 steps" over an empty strip (user, 2026-12-26).
  const count = steps.filter((s) => !(s.status === "running" && (s.kind === "prepare" || s.kind === "thinking"))).length;
  const errors = steps.filter((s) => s.status === "error").length;
  const own = part ? (steps.at(-1).ts - (steps[0].t0 || steps[0].ts)) * 1000 : timing?.total_ms;
  // Closed, the list shows the step at work while the task runs; a finished task shows only its heading (the user, 2026-12-21).
  const current = live;
  const shots = shotsOf(steps);
  return (
    <div className="mb-2">
      <button onClick={() => setOpen(!open)} aria-expanded={open} className="inline-flex items-center gap-1.5 rounded-lg px-1.5 py-0.5 text-[13px] text-muted hover:bg-hover">
        <ChevronRight size={13} className={`transition-transform ${open ? "rotate-90" : "rtl:rotate-180"}`} />
        {live && <Loader2 size={12} className="animate-spin text-accent" />}
        {live && !count ? t("working") : t((live ? "steps_live" : "steps") + (count === 1 ? "_one" : ""), { n: count })}
        {errors > 0 && <span className="text-[12px] text-danger">· {t("steps_failed", { n: errors })}</span>}
        {live && <Elapsed since={started} />}
        {!live && own >= 1000 && <span className="text-[12px] text-subtle">· {fmtDur(t, own)}</span>}
        {live ? <SpeedMeter tps={tps} at={tpsAt} hold={tpsHold} /> : timing?.tps ? <SpeedMeter avg={timing.tps} /> : null}
        {live && <BudgetMeter budget={budget} />}
      </button>
      {(!part || whole) && <TraceExport steps={whole || steps} timing={timing} model={model} />}
      {open && timing?.total_ms != null && <TimingRow timing={timing} />}
      {(open || current) && (
        <div className="mt-1.5">
          {hidden > 0 && (
            <button onClick={() => setWins(wins + 1)} className="mb-1 rounded-lg px-1.5 py-0.5 text-[12px] text-accent hover:bg-hover">
              {t("steps_earlier", { n: hidden })}
            </button>
          )}
          {open && count > 0 ? (
            <div className="overflow-hidden rounded-xl border border-line bg-panel/30 py-1">
              {groups.slice(from).map((g) => <Group key={g.id} g={g} live={live} steps={steps} />)}
              {live && <div className="mt-1 border-t border-line pt-1"><NowRow steps={steps} /></div>}
            </div>
          ) : <div className="rounded-xl border border-line bg-panel/30 py-0.5"><NowRow steps={steps} /></div>}
        </div>
      )}
      {shots.length > 0 && <ShotStrip shots={shots} />}
    </div>
  );
}

export default memo(ActivityTrace);
