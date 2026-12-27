import { useEffect, useMemo, useRef, useState } from "react";
import { ChevronDown, Copy, FlaskConical, Loader2, MessageCircle, Plus, Trash2, X } from "lucide-react";
import { api } from "../../lib/api";
import { useLevelOptions } from "../../lib/effort";
import { useStore, useT } from "../../lib/store";
import Select from "../Select";
import { Segmented } from "../settings/parts";
import { Button, Toggle, copyNote, inputCls } from "../ui";
import { StepOutput, readable } from "./Runs";
import { Crew } from "../office/Give";
import { CHANNELS, STEP, StateIcon, argHint, argName, channelName, chName, nodeTitle, rulesOf, scheduleText, toolDesc, toolName, useModelOptions, weekday, when } from "./shared";

// One step's settings: what it needs first, the rest folded away; at the end "Try this step" and its result.

const LONG_ARGS = new Set(["content", "text", "prompt", "timeline", "body", "arguments", "task", "criteria", "command", "query", "note", "source", "code", "edits"]);
const CODE_ARGS = new Set(["timeline", "body", "arguments", "command", "code", "edits", "fields", "actions", "argv", "expected_outputs", "speakers"]);

export function Field({ label, hint, children, req }) {
  return (
    <label className="block">
      <span className="mb-1 block text-[12.5px] font-medium">{label}{req && <span className="text-danger"> *</span>}</span>
      {children}
      {hint && <span className="mt-1 block text-[11.5px] leading-snug text-subtle">{hint}</span>}
    </label>
  );
}
const Switch = ({ label, hint, ...p }) => (
  <label className="flex items-center justify-between gap-3"><span className="min-w-0"><span className="block text-[12.5px] font-medium">{label}</span>{hint && <span className="block text-[11.5px] leading-snug text-subtle">{hint}</span>}</span>
    <Toggle {...p} label={label} /></label>
);
function Fold({ label, open: first = false, children }) {
  const [open, setOpen] = useState(first);
  return (
    <div className="border-t border-line pt-2.5">
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className="flex w-full items-center justify-between py-0.5 text-start text-[12.5px] font-medium text-muted hover:text-fg">
        {label}<ChevronDown size={14} className={`transition-transform ${open ? "rotate-180" : ""}`} /></button>
      {open && <div className="mt-2.5 space-y-3.5">{children}</div>}
    </div>
  );
}

// A length of time as a number and its unit, kept in the unit the server reads (seconds or minutes)
function Span({ value, onChange, units, min = 1, label }) {
  const t = useT();
  const best = () => [...units].reverse().find(([, n]) => value && value % n === 0) || units[0];
  const [u, setU] = useState(best);
  const [txt, setTxt] = useState(String((value || 0) / u[1]));
  const put = (s, unit) => { setTxt(s); const n = Number(s); if (s !== "" && n >= 0) onChange(Math.max(min, Math.round(n * unit[1]))); };
  return (
    <div className="flex gap-2">
      <input type="number" min={0} step="any" value={txt} aria-label={label} onChange={(e) => put(e.target.value, u)} onBlur={() => setTxt(String((value || 0) / u[1]))} className={`${inputCls} min-w-0 flex-1`} />
      <div className="w-32 shrink-0"><Select value={u[0]} ariaLabel={label} onChange={(v) => { const n = units.find((x) => x[0] === v); setU(n); put(txt, n); }} options={units.map(([k]) => ({ value: k, label: t(k) }))} /></div>
    </div>
  );
}
const SECONDS = [["wf_u_sec", 1], ["wf_u_min", 60], ["wf_u_hour", 3600]];
const MINUTES = [["wf_u_min", 1], ["wf_u_hour", 60], ["wf_u_day", 1440]];

const goTo = (tab) => { useStore.getState().setView("settings"); useStore.setState({ settingsTab: tab }); };

// The fields an earlier AI step gave as JSON in its last run: "kur" of {"kur": 41.5} is offered by its name
function jsonFields(out) {
  try {
    const v = JSON.parse(String(out || "").trim().replace(/^```(?:json)?\s*|\s*```$/g, ""));
    return v && typeof v === "object" && !Array.isArray(v) ? Object.keys(v).filter((k) => /^[\w-]+$/.test(k)).slice(0, 12) : [];
  } catch { return []; }
}

export function NodeForm({ wf, node, cat, live, seen, setNode, update, onRemove, onTry }) {
  const t = useT();
  const models = useModelOptions(t);
  const p = node.params || {};
  const sending = useStore((s) => s.settings?.notify?.channels) || ["desktop", "push"]; // the channels that are switched on
  const focused = useRef(null); // the last text field: a value chosen below goes in there
  const setP = (patch) => setNode(node.id, (n) => ({ params: { ...n.params, ...patch } }));
  const text = (key, { rows = 0, ph = "", obj = p, set = setP, code = false } = {}) => {
    const val = obj[key];
    const props = {
      value: val == null ? "" : typeof val === "string" ? val : JSON.stringify(val, null, 1), placeholder: ph, spellCheck: !code,
      onChange: (e) => set({ [key]: e.target.value }),
      onFocus: (e) => { focused.current = { el: e.target, apply: (v) => set({ [key]: v }) }; },
      className: `${inputCls} ${code ? "font-mono text-[12.5px]" : ""} ${rows ? "leading-relaxed" : ""}`,
    };
    return rows ? <textarea rows={rows} {...props} /> : <input {...props} />;
  };
  const insert = (token) => {
    const f = focused.current;
    if (!f?.el?.isConnected) { copyNote(token); return; }
    const { el } = f, s = el.selectionStart ?? el.value.length, e = el.selectionEnd ?? s;
    f.apply(el.value.slice(0, s) + token + el.value.slice(e));
    requestAnimationFrame(() => { el.focus(); el.setSelectionRange(s + token.length, s + token.length); });
  };
  const upstream = useMemo(() => {
    const seen = new Set(), q = [node.id];
    while (q.length) { const id = q.shift(); wf.edges.filter((e) => e.to === id).forEach((e) => { if (!seen.has(e.from)) { seen.add(e.from); q.push(e.from); } }); }
    return wf.nodes.filter((n) => seen.has(n.id) && n.type !== "trigger");
  }, [wf, node.id]);
  const levels = useLevelOptions(node.type === "ai" ? node.params?.model || "" : "");
  const lastText = [...upstream].reverse().find((n) => ["ai", "tool", "team"].includes(n.type));
  const fileFrom = [...upstream].reverse().find((n) => n.type === "tool");
  const tool = cat.tools.find((x) => x.name === p.tool);
  const trig = wf.nodes.find((n) => n.type === "trigger")?.params || {};
  const values = [
    ...upstream.flatMap((n) => [
      ["ai", "tool", "team"].includes(n.type) && [`{{${n.id}.output}}`, `${nodeTitle(t, n)} · ${t("wf_v_text")}`],
      ...(n.type === "ai" && n.params?.json ? jsonFields(seen?.[n.id]?.output).map((k) => [`{{${n.id}.json.${k}}}`, `${nodeTitle(t, n)} · ${k}`]) : []),
      n.type === "tool" && [`{{${n.id}.file}}`, `${nodeTitle(t, n)} · ${t("wf_v_file")}`],
      ["gdrive", "gsheet"].includes(n.type) && [`{{${n.id}.link}}`, `${nodeTitle(t, n)} · ${t("wf_v_link")}`],
    ]).filter(Boolean),
    ...(trig.kind === "message" ? [["{{trigger.text}}", t("wf_v_msg")], ["{{trigger.name}}", t("wf_v_name")], ["{{trigger.from}}", t("wf_v_from")]] : []),
    ["{{trigger.date}}", t("wf_v_date")], ["{{trigger.time}}", t("wf_v_time")], ["{{trigger.month}}", t("wf_v_month")],
  ];
  const google = ["gdrive", "gmail", "gsheet"].includes(node.type);
  const st = live?.nodes?.[node.id];
  const running = live?.status === "running";

  const argField = (k) => {
    const sch = tool.schema.properties[k], args = p.args || {}, req = (tool.schema.required || []).includes(k);
    const setA = (patch) => setP({ args: { ...args, ...patch } });
    const label = argName(t, k), hint = argHint(t, tool.name, k, sch).slice(0, 180);
    if (sch.enum) return <Field key={k} label={label} req={req}><Select value={String(args[k] ?? "")} onChange={(v) => setA({ [k]: v })} options={[{ value: "", label: t("wf_default") }, ...sch.enum.filter((x) => x !== "").map((x) => ({ value: String(x), label: ["true", "false"].includes(String(x)) ? t(String(x) === "true" ? "wf_yes" : "wf_no") : String(x) }))]} /></Field>;
    if (sch.type === "boolean") return <Switch key={k} label={label} hint={hint} checked={args[k] === true || args[k] === "true"} onChange={(v) => setA({ [k]: v })} />;
    const long = k === tool.main || LONG_ARGS.has(k) || ["object", "array"].includes(sch.type);
    return <Field key={k} label={label} req={req} hint={tool.name === "research" && k === "query" ? t("wf_research_hint") : hint}>{text(k, { rows: long ? (k === "timeline" ? 8 : 4) : 0, obj: args, set: setA, code: CODE_ARGS.has(k) })}</Field>;
  };
  const props = Object.keys(tool?.schema.properties || {});
  // what kind of document and what it is called decide the result: not hidden among the other settings
  const first = props.filter((k) => (tool.schema.required || []).includes(k) || k === tool.main || (p.tool === "make_doc" && ["type", "path"].includes(k)) || (p.args?.[k] !== undefined && p.args[k] !== ""));
  const [shown, setShown] = useState(first); // stays put while typing: a field never jumps between the two lists
  useEffect(() => setShown(first), [node.id, p.tool]);
  const top = props.filter((k) => shown.includes(k)), rest = props.filter((k) => !shown.includes(k));

  return (
    <div className="space-y-3.5 text-[13px]">
      <Field label={t("wf_label")}><input value={node.label} placeholder={nodeTitle(t, { ...node, label: "" })} onChange={(e) => setNode(node.id, { label: e.target.value })} className={inputCls} /></Field>

      {node.type === "trigger" && <TriggerForm p={p} setP={setP} text={text} wf={wf} />}
      {node.type === "reply" && <Field label={t("wf_reply_text")} hint={t("wf_reply_hint")} req>{text("text", { rows: 4, ph: "{{answer.output}}" })}</Field>}

      {node.type === "ai" && <>
        <Field label={t("wf_prompt")} req>{text("prompt", { rows: 8, ph: t("wf_prompt_ph") })}</Field>
        {!p.prompt && (
          <div>
            <div className="mb-1 text-[11.5px] text-subtle">{t("wf_ai_ready")}</div>
            <div className="flex flex-wrap gap-1.5">{["sum", "report", "mail", "translate", "extract"].map((k) => (
              <button key={k} type="button" onClick={() => setP({ prompt: `${t(`wf_ai_${k}_p`)}\n\n${lastText ? `{{${lastText.id}.output}}` : trig.kind === "message" ? "{{trigger.text}}" : ""}`.trim() })}
                className="rounded-full border border-line px-2.5 py-1 text-[12px] hover:border-accent hover:text-accent">{t(`wf_ai_${k}`)}</button>))}</div>
          </div>
        )}
        <Field label={t("wf_model")}><Select value={p.model || ""} onChange={(v) => setP({ model: v, effort: "" })} options={models} searchable /></Field>
        {levels && <Field label={t("think_level")} hint={t("think_level_hint")}><Select value={levels.some((l) => l.value === p.effort) ? p.effort : ""} onChange={(v) => setP({ effort: v })} options={levels} /></Field>}
      </>}

      {node.type === "team" && <>
        <Field label={t("ofc_task")} req hint={t("wf_team_hint")}>{text("task", { rows: 6, ph: t("ofc_task_ph") })}</Field>
        <Crew value={{ work: p.work || "", who: p.who || [], as: p.as || {} }} onChange={setP} />
        <Field label={t("ofc_lead_model")}><Select value={p.model || ""} onChange={(v) => setP({ model: v })} options={models} searchable /></Field>
      </>}

      {node.type === "tool" && <>
        <Field label={t("wf_tool")} hint={tool ? toolDesc(t, tool).split("\n")[0].slice(0, 220) : ""}>
          {/* a new tool keeps the values it has too (the query of research goes on to web_search) */}
          <Select value={p.tool || ""} onChange={(v) => { const nt = cat.tools.find((x) => x.name === v); setP({ tool: v, args: Object.fromEntries(Object.entries(p.args || {}).filter(([k]) => nt?.schema.properties[k])) }); }} searchable
            options={cat.tools.map((x) => ({ value: x.name, label: toolName(t, x.name), keywords: x.name, group: t(`wf_group_${x.group}`), hint: toolDesc(t, x).slice(0, 90) }))} />
        </Field>
        {top.map(argField)}
        {rest.length > 0 && <Fold key={p.tool} label={t("wf_more_fields", { n: rest.length })}>{rest.map(argField)}</Fold>}
      </>}

      {google && cat.google === false && (
        <button onClick={() => goTo("connections")} className="w-full rounded-xl bg-warn/10 px-3 py-2 text-start text-[12.5px] text-warn hover:underline">{t("wf_google_connect")}</button>
      )}
      {node.type === "gdrive" && <>
        <Field label={t("wf_g_file")} req hint={t("wf_g_file_hint")}>{text("file", { ph: fileFrom ? `{{${fileFrom.id}.file}}` : "" })}</Field>
        <Field label={t("wf_g_folder")} hint={t("wf_g_folder_hint")}>{text("folder", { ph: "https://drive.google.com/drive/folders/…" })}</Field>
        <Field label={t("wf_g_name")} hint={t("wf_g_name_hint")}>{text("name")}</Field>
      </>}
      {node.type === "gmail" && <>
        <Field label={t("wf_g_to")} hint={t("wf_g_to_hint")}>{text("to", { ph: t("wf_to_me") })}</Field>
        <Field label={t("wf_g_subject")} req>{text("subject")}</Field>
        <Field label={t("wf_g_text")}>{text("text", { rows: 6, ph: lastText ? `{{${lastText.id}.output}}` : "" })}</Field>
        <Field label={t("wf_g_files")} hint={t("wf_g_file_hint")}>{text("files", { ph: fileFrom ? `{{${fileFrom.id}.file}}` : "" })}</Field>
        <Switch label={t("wf_g_draft")} hint={t("wf_g_draft_hint")} checked={p.draft === true || p.draft === "true"} onChange={(v) => setP({ draft: v })} />
      </>}
      {node.type === "gsheet" && <>
        <Field label={t("wf_g_sheet")} req>{text("sheet", { ph: "https://docs.google.com/spreadsheets/d/…" })}</Field>
        <Field label={t("wf_g_tab")} hint={t("wf_g_tab_hint")}>{text("tab")}</Field>
        <Field label={t("wf_g_rows")} req hint={t("wf_g_rows_hint")}>{text("rows", { rows: 4, ph: "{{trigger.date}} | …" })}</Field>
      </>}

      {node.type === "condition" && <ConditionForm p={p} setNode={setNode} id={node.id} cat={cat} text={text} ph={lastText ? `{{${lastText.id}.output}}` : ""} />}

      {node.type === "delay" && <>
        <Segmented value={p.until !== undefined ? "until" : "for"} label={t("wf_type_delay")} options={[{ id: "for", label: t("wf_wait_for") }, { id: "until", label: t("wf_wait_until") }]}
          onChange={(v) => setNode(node.id, { params: v === "until" ? { until: "09:00" } : { seconds: 60 } })} />
        {p.until !== undefined ? <Field label={t("wf_time")} hint={t("wf_until_hint")}><input type="time" value={p.until} onChange={(e) => setP({ until: e.target.value })} className={inputCls} /></Field>
          : <Field label={t("wf_wait_how")}><Span key={node.id} value={p.seconds ?? 60} onChange={(v) => setP({ seconds: v })} units={SECONDS} min={0} label={t("wf_wait_how")} /></Field>}
      </>}

      {node.type === "notify" && <>
        <Field label={t("wf_notify_title")} req>{text("title")}</Field>
        <Field label={t("wf_notify_text")}>{text("text", { rows: 3 })}</Field>
        <div>
          <div className="mb-1 text-[12.5px] font-medium">{t("wf_notify_where")}</div>
          <div className="flex flex-wrap gap-1.5">
            {["desktop", "push", "discord", "telegram", "sms"].map((c) => {
              const on = (p.channels || []).includes(c);
              return <button key={c} type="button" aria-pressed={on} onClick={() => setP({ channels: on ? (p.channels || []).filter((x) => x !== c) : [...(p.channels || []), c] })}
                className={`rounded-lg px-2.5 py-1 text-[12px] transition ${on ? "bg-accent text-accent-fg" : "bg-hover text-muted hover:text-fg"} ${sending.includes(c) ? "" : "opacity-50"}`}>{channelName(t, c)}</button>;
            })}
          </div>
          {!(p.channels || []).length && <p className="mt-1 text-[11.5px] text-subtle">{t("wf_notify_all")}</p>}
          {(p.channels || []).some((c) => !sending.includes(c)) && (
            <button type="button" onClick={() => goTo("notify")} className="mt-1.5 text-start text-[11.5px] leading-snug text-warn hover:underline">
              {t("wf_notify_off", { list: p.channels.filter((c) => !sending.includes(c)).map((c) => channelName(t, c)).join(", ") })}</button>
          )}
        </div>
        <Field label={t("wf_g_files")} hint={t("wf_notify_files_hint")}>{text("files", { ph: fileFrom ? `{{${fileFrom.id}.file}}` : "" })}</Field>
      </>}

      {!["trigger", "delay"].includes(node.type) && (
        <div>
          <div className="mb-1 text-[12.5px] font-medium">{t("wf_vars")}</div>
          <div className="flex flex-wrap gap-1.5">
            {values.map(([v, name]) => (
              <button key={v} type="button" title={v} onMouseDown={(e) => e.preventDefault()} onClick={() => insert(v)} className="max-w-full truncate rounded-lg bg-hover px-2 py-1 text-[11.5px] text-muted hover:bg-active hover:text-fg">{name}</button>
            ))}
          </div>
        </div>
      )}

      {node.type !== "trigger" && (
        <Fold label={t("wf_advanced")} open={!wf.edges.some((e) => e.to === node.id)}>
          {node.type === "ai" && <>
            <Switch label={t("wf_fallback")} hint={t("wf_fallback_hint")} checked={p.fallback !== false} onChange={(v) => setP({ fallback: v })} />
            <Switch label={t("wf_json")} hint={t("wf_json_hint")} checked={!!p.json} onChange={(v) => setP({ json: v })} />
            <Field label={t("wf_system")}>{text("system", { rows: 3 })}</Field>
          </>}
          <Field label={t("wf_on_error")}><Select value={node.on_error || "stop"} onChange={(v) => setNode(node.id, { on_error: v })}
            options={[{ value: "stop", label: t("wf_on_error_stop") }, { value: "continue", label: t("wf_on_error_go") }]} /></Field>
          <Field label={t("wf_retry")}><Select value={String(node.retry || 0)} onChange={(v) => setNode(node.id, { retry: Number(v) })}
            options={[0, 1, 2, 3, 4, 5].map((n) => ({ value: String(n), label: n ? t("wf_retry_n", { n }) : t("wf_retry_0") }))} /></Field>
          {node.type !== "delay" && <Field label={t("wf_timeout")}><Span key={node.id} value={node.timeout || 600} onChange={(v) => setNode(node.id, { timeout: Math.min(7200, v) })} units={SECONDS} min={5} label={t("wf_timeout")} /></Field>}
          <InputsForm wf={wf} node={node} update={update} />
          <Switch label={t("wf_node_on")} checked={!node.disabled} onChange={(v) => setNode(node.id, { disabled: !v })} />
        </Fold>
      )}

      {st && !["waiting", "skipped"].includes(st.status) && node.type !== "trigger" && (
        <div className="border-t border-line pt-3">
          <div className="mb-2 flex items-center gap-1.5 text-[12.5px] font-medium"><StateIcon of={STEP[st.status] || STEP.waiting} size={15} /> {t("wf_last_result")}
            {st.attempts > 1 && <span className="font-normal text-subtle">· {t("wf_attempts", { n: st.attempts })}</span>}</div>
          <StepOutput wid={wf.id} n={{ ...node, tool: p.tool }} st={readable(st)} />
        </div>
      )}

      {node.type !== "trigger" && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line pt-3">
          <Button onClick={() => onTry(node.id)} disabled={running} title={t("wf_try_hint")}>{running ? <Loader2 size={14} className="animate-spin" /> : <FlaskConical size={14} />} {t("wf_try")}</Button>
          <Button variant="danger" onClick={() => onRemove(node.id)}><Trash2 size={13} /> {t("wf_remove_node")}</Button>
        </div>
      )}
    </div>
  );
}

function ConditionForm({ p, setNode, id, cat, text, ph }) {
  const t = useT();
  const rules = rulesOf(p);
  const put = (rs, match = p.match || "all") => setNode(id, { params: { match, rules: rs } });
  return (
    <div className="space-y-2.5">
      {rules.length > 1 && <Segmented value={p.match || "all"} label={t("wf_match")} onChange={(v) => put(rules, v)} options={[{ id: "all", label: t("wf_match_all") }, { id: "any", label: t("wf_match_any") }]} />}
      {rules.map((r, i) => {
        const set = (patch) => put(rules.map((x, j) => (j === i ? { ...x, ...patch } : x)));
        return (
          <div key={i} className="space-y-2 rounded-2xl border border-line p-2.5">
            <div className="flex items-start gap-1.5"><div className="min-w-0 flex-1">{text("left", { obj: r, set, ph: ph || t("wf_cond_left") })}</div>
              {rules.length > 1 && <button type="button" onClick={() => put(rules.filter((_, j) => j !== i))} aria-label={t("remove")} title={t("remove")} className="rounded-lg p-2 text-subtle hover:bg-hover hover:text-danger"><X size={14} /></button>}</div>
            <Select value={r.op || "contains"} ariaLabel={t("wf_cond_op")} onChange={(v) => set({ op: v })} options={cat.condition_ops.map((o) => ({ value: o, label: t(`wf_op_${o}`) }))} />
            {!["empty", "not_empty"].includes(r.op) && text("right", { obj: r, set, ph: r.op === "ai" ? t("wf_cond_ask_ph") : t("wf_cond_right"), rows: r.op === "ai" ? 2 : 0 })}
          </div>
        );
      })}
      <Button onClick={() => put([...rules, { left: rules.at(-1)?.left || "", op: "contains", right: "" }])}><Plus size={14} /> {t("wf_rule_add")}</Button>
      <p className="text-[11.5px] leading-snug text-subtle">{t("wf_cond_hint")}</p>
    </div>
  );
}

const KINDS = ["manual", "daily", "monthly", "once", "interval", "message", "cron"];
const START = { daily: { time: "09:00", days: [1, 2, 3, 4, 5] }, monthly: { day: 1, time: "09:00" }, interval: { minutes: 60 }, cron: { cron: "0 9 * * 1-5" }, message: { channel: "telegram" } };
export function TriggerForm({ p, setP, text, wf, kinds = KINDS }) {
  const t = useT();
  const kind = p.kind || "manual";
  const days = p.days || [0, 1, 2, 3, 4, 5, 6];
  const [next, setNext] = useState([]);
  const sig = JSON.stringify([kind, p.time, p.days, p.day, p.at, p.minutes, p.cron]);
  useEffect(() => {
    if (["manual", "message"].includes(kind)) { setNext([]); return undefined; }
    const h = setTimeout(() => api.post("/api/workflows/upcoming", { params: p }).then((r) => setNext(r.upcoming)).catch(() => setNext([])), 250);
    return () => clearTimeout(h);
  }, [sig]);
  const soon = () => { const d = new Date(Date.now() + 36e5); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 16); };
  const pick = (v) => setP({ kind: v, ...Object.fromEntries(Object.entries(v === "once" ? { at: soon() } : START[v] || {}).filter(([k]) => p[k] === undefined || p[k] === "")) });
  return <>
    <Field label={t("wf_trigger")}><Select value={kind} onChange={pick} options={kinds.map((k) => ({ value: k, label: t(`wf_trig_${k}`) }))} /></Field>
    {kind === "daily" && (
      <div>
        <div className="mb-1 text-[12.5px] font-medium">{t("wf_days")}</div>
        <div className="grid grid-cols-7 gap-1">
          {[1, 2, 3, 4, 5, 6, 0].map((d) => (
            <button key={d} type="button" aria-pressed={days.includes(d)} title={weekday(d)} onClick={() => setP({ days: days.includes(d) ? days.filter((x) => x !== d) : [...days, d] })}
              className={`rounded-lg py-1.5 text-[12px] ${days.includes(d) ? "bg-accent text-accent-fg" : "bg-hover text-muted hover:text-fg"}`}>{t(`wf_day_${d}`)}</button>
          ))}
        </div>
      </div>
    )}
    {kind === "monthly" && <Field label={t("wf_month_day")} hint={t("wf_month_day_hint")}><Select value={String(p.day || 1)} onChange={(v) => setP({ day: Number(v) })} options={Array.from({ length: 31 }, (_, i) => ({ value: String(i + 1), label: String(i + 1) }))} searchable={false} /></Field>}
    {["daily", "monthly"].includes(kind) && <Field label={t("wf_time")}><input type="time" value={p.time || "09:00"} onChange={(e) => setP({ time: e.target.value })} className={inputCls} /></Field>}
    {kind === "once" && <Field label={t("wf_once_at")}><input type="datetime-local" value={p.at || ""} onChange={(e) => setP({ at: e.target.value })} className={inputCls} /></Field>}
    {kind === "interval" && <Field label={t("wf_every")}><Span value={p.minutes ?? 60} onChange={(v) => setP({ minutes: Math.min(10080, v) })} units={MINUTES} label={t("wf_every")} /></Field>}
    {kind === "cron" && <Field label={t("wf_trig_cron")} hint={t("wf_cron_hint")}>{text("cron", { ph: "0 9 * * 1-5", code: true })}</Field>}
    {kind === "message" && <MessageTrigger p={p} setP={setP} text={text} wf={wf} />}
    {next.length > 0 ? (
      <div className="rounded-2xl bg-hover/60 px-3 py-2.5 text-[12.5px]">
        <div className="font-medium">{scheduleText(t, p)}</div>
        <ul className="mt-1 space-y-0.5 text-muted">{next.map((x) => <li key={x} className="tabular-nums">{when(x)}</li>)}</ul>
        {!wf.enabled && <div className="mt-1.5 text-[11.5px] text-warn">{t("wf_off_note")}</div>}
      </div>
    ) : ["manual", "message"].includes(kind) && <p className="text-[11.5px] leading-snug text-subtle">{t(kind === "manual" ? "wf_trig_manual_hint" : "wf_trig_msg_hint")}</p>}
  </>;
}

// "Message received": where messages come from, who may write, which words start it, and how to connect the service.
function MessageTrigger({ p, setP, text, wf }) {
  const t = useT();
  const ch = p.channel || "telegram";
  const [tunnel, setTunnel] = useState("");
  useEffect(() => { api.get("/api/remote").then((r) => setTunnel(r.tunnel_url || "")).catch(() => {}); }, []);
  const hooked = ["whatsapp", "sms", "webhook"].includes(ch);
  const path = wf?.hook_path || "";
  const url = tunnel && path ? tunnel.replace(/\/$/, "") + path : "";
  const copy = copyNote;
  return <>
    <Field label={t("wf_msg_channel")}>
      <Select value={ch} onChange={(v) => setP({ channel: v })} options={CHANNELS.map((c) => ({ value: c, label: chName(t, c) }))} />
    </Field>
    <div className="rounded-xl bg-hover/60 px-3 py-2 text-[11.5px] leading-snug text-muted">
      <MessageCircle size={13} className="me-1 inline align-[-2px]" />{t(`wf_msg_setup_${ch}`)}
      {wf?.enabled && wf?.listen && !hooked && <div className={`mt-1 ${wf.listen === "on" ? "text-ok" : "text-warn"}`}>{wf.listen === "on" ? t("wf_msg_listening") : wf.listen}</div>}
    </div>
    {hooked && (
      <Field label={t("wf_msg_hook")} hint={url ? t("wf_msg_hook_hint") : t("wf_msg_hook_need_tunnel")}>
        <div className="flex gap-1.5">
          <input readOnly value={url || path} className={`${inputCls} font-mono text-[11px]`} onFocus={(e) => e.target.select()} />
          <Button onClick={() => copy(url || path)} aria-label={t("copy")}><Copy size={13} /></Button>
        </div>
      </Field>
    )}
    <Field label={t("wf_msg_allow")} hint={t("wf_msg_allow_hint")}>{text("allow", { ph: ch === "telegram" ? "123456789" : ch === "discord" ? "username" : "+905xxxxxxxxx" })}</Field>
    <Field label={t("wf_msg_match")} hint={t("wf_msg_match_hint")}>{text("match", { ph: t("wf_msg_match_ph") })}</Field>
    <Field label={t("wf_msg_sample")} hint={t("wf_msg_sample_hint")}>{text("sample", { rows: 2 })}</Field>
  </>;
}

// Which steps lead into this one (the phone has no canvas to draw edges on; on a computer it is the same as dragging).
function InputsForm({ wf, node, update }) {
  const t = useT();
  const toggle = (src, cond) => update((w) => {
    const i = w.edges.findIndex((e) => e.from === src && e.to === node.id && (e.cond || "") === cond);
    if (i >= 0) w.edges.splice(i, 1); else w.edges.push({ from: src, to: node.id, cond });
    return w;
  });
  return (
    <div>
      <div className="mb-1 text-[12.5px] font-medium">{t("wf_inputs")}</div>
      <div className="space-y-1">
        {wf.nodes.filter((n) => n.id !== node.id).map((n) => (n.type === "condition" ? ["true", "false"] : [""]).map((c) => (
          <label key={n.id + c} className="flex items-center gap-2 text-[12.5px]">
            <input type="checkbox" checked={wf.edges.some((e) => e.from === n.id && e.to === node.id && (e.cond || "") === c)} onChange={() => toggle(n.id, c)} className="accent-[var(--color-accent,#2563eb)]" />
            <span className="truncate">{nodeTitle(t, n)}{c && <span className={c === "true" ? "text-ok" : "text-danger"}> · {t(c === "true" ? "wf_yes" : "wf_no")}</span>}</span>
          </label>
        )))}
      </div>
    </div>
  );
}
