import { Paged } from "../Pager";
import { useEffect, useRef, useState } from "react";
import { coolText, fmtIn } from "../../lib/fmtIn";
import { AlertTriangle, ArrowUp, Check, ChevronDown, Cloud, Cpu, Info, KeyRound, Loader2, Pencil, Plus, RefreshCw, Server, Trash2, X, Zap, LogIn, LogOut, Sparkles, ExternalLink, Terminal } from "lucide-react";
import { useStore, useT, useListTick } from "../../lib/store";
import { api } from "../../lib/api";
import { formatPercent, formatTokens } from "../../lib/fileTypes";
import { Button, Modal, Toggle, inputCls } from "../ui";
import Select from "../Select";
import RangeField from "../RangeField";
import { CapIcons } from "../Caps";
import { useModelTrouble } from "./ModelsPane";
import { Advanced, Card, ModelSelect, Page, Row, SliderRow } from "./parts";

// Settings page: MultiModel.
const CAPS = ["code", "reasoning", "fast", "vision", "long_context", "writing"];
const ROLES = ["planner", "coder", "debugger", "tester"];

// "in 2 h 14 min" / "14:05" style reset times.
function useClock(ms = 30000) {
  const [now, setNow] = useState(Date.now() / 1000);
  useEffect(() => { const id = setInterval(() => setNow(Date.now() / 1000), ms); return () => clearInterval(id); }, [ms]);
  return now;
}

function UsageBar({ used, limit }) {
  const pct = limit ? Math.min(100, (used / limit) * 100) : 0;
  return (
    <div className="h-1.5 overflow-hidden rounded-full bg-hover">
      {limit > 0 && <div className={`h-full rounded-full ${pct >= 90 ? "bg-danger" : pct >= 70 ? "bg-warn" : "bg-accent"}`} style={{ width: `${pct}%` }} />}
    </div>
  );
}

// A subscription agent's plan windows as the program reported them (Codex / Claude Code: 5 hours + week,
// Antigravity: week): used share, a bar and when it resets.
function PlanBars({ t, plan, now, onSync }) {
  const [busy, setBusy] = useState(false);
  const rows = [["5h", plan.quota_5h, plan.reset_5h], ["week", plan.quota_week, plan.reset_week]].filter((r) => r[1] != null);
  const sync = async () => { setBusy(true); try { await onSync?.(); } finally { setBusy(false); } };
  const head = (
    <div className="flex flex-wrap items-center gap-2 text-[11px] text-subtle">
      <span>{t("quota_plan")}{plan.at ? ` · ${t("quota_plan_at", { time: new Date(plan.at * 1000).toLocaleString(document.documentElement.lang || []) })}` : ""}</span>
      {onSync && <button onClick={sync} disabled={busy} title={t("quota_sync_hint")}
        className="ms-auto flex items-center gap-1 rounded-md px-1.5 py-0.5 text-accent hover:bg-hover disabled:opacity-50">
        {busy ? <Loader2 size={11} className="animate-spin" /> : <RefreshCw size={11} />}{t("quota_sync")}</button>}
    </div>
  );
  const failed = plan.failed && <div className="flex items-start gap-1.5 text-[11.5px] text-warn"><AlertTriangle size={13} className="mt-px shrink-0" /><span>{t("quota_plan_failed")}</span></div>;
  if (!rows.length) return <div className="space-y-1.5 rounded-xl border border-line px-3 py-2.5 text-[12px] text-muted">{head}{failed}{t("quota_plan_none")}</div>;
  return (
    <div className="space-y-3 rounded-xl border border-line px-3.5 py-3">
      {head}{failed}
      {rows.map(([n, used, reset]) => {
        const pct = Math.max(0, Math.min(100, Number(used)));
        const color = pct >= 90 ? "bg-danger" : pct >= 75 ? "bg-warn" : "bg-accent";
        return (
          <div key={n}>
            <div className="mb-1 flex flex-wrap items-baseline gap-x-2 text-[12px]">
              <span className="font-medium">{t(n === "5h" ? "quota_plan_bar_5h" : "quota_plan_bar_week")}</span>
              {reset > now && <span className="text-subtle">{fmtIn(t, reset, now)}</span>}
              <span className="ms-auto tabular-nums font-semibold">{formatPercent(pct)}</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-hover"><div className={`h-full rounded-full ${color}`} style={{ width: `${pct}%` }} /></div>
          </div>
        );
      })}
    </div>
  );
}

// The user's own limits of one provider: closed until asked for (four sliders per provider filled the page)
function QuotaLimits({ limits, onLimit, applied }) {
  const t = useT();
  return (
    <>
      {!applied && <div className="px-4 py-3 text-xs text-warn @md:px-5">{t("quota_limits_off")}</div>}
      {["5h", "week"].flatMap((n) => ["requests", "tokens"].map((kind) => (
        <Row key={kind + n} label={`${t(`quota_${n}`)} · ${t(`quota_${kind}`)}`}>
          <RangeField value={limits[`${kind}_${n}`] || null} log min={kind === "tokens" ? 10000 : 10} max={kind === "tokens" ? 1e9 : 100000}
            auto={t("budget_unlimited")} format={kind === "tokens" ? formatTokens : undefined} onCommit={(v) => onLimit(`${kind}_${n}`, v)} />
        </Row>
      )))}
    </>
  );
}

// How much of one window is used, short enough for a line: a share with its bar when there is a limit, else the count
function QuotaBrief({ name, p, limits }) {
  const t = useT();
  const w = p.windows?.[name], share = p.subscription ? (name === "5h" ? p.plan?.quota_5h : p.plan?.quota_week)
    : Math.max(0, ...["requests", "tokens"].map((k) => (limits[`${k}_${name}`] ? ((w?.[k] || 0) / limits[`${k}_${name}`]) * 100 : -1)));
  const limited = p.subscription ? share != null : ["requests", "tokens"].some((k) => limits[`${k}_${name}`]);
  return (
    <span className="block w-full @xl:w-32">
      <span className="block text-[11.5px] text-subtle">{t(`quota_${name}`)}</span>
      <span className="mt-0.5 block text-[12.5px] font-medium tabular-nums">{limited ? formatPercent(Math.min(100, share)) : w?.requests ? t("quota_brief", { n: w.requests, tok: formatTokens(w.tokens) }) : "–"}</span>
      {limited && <span className="mt-1 block"><UsageBar used={Math.min(100, share)} limit={100} /></span>}
    </span>
  );
}

// Who is signed in, as the program says: "name@mail · Plus"
const who = (x) => [x?.account, x?.tier && x.tier[0].toUpperCase() + x.tier.slice(1)].filter(Boolean).map((v) => ` · ${v}`).join("");

function QuotaRow({ pid, p, own, applied, now, onLimit, onClear, onSync }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const hdr = p.headers || {}, nLimits = Object.values(own).filter(Boolean).length, models = Object.entries(p.models || {}), cools = Object.entries(p.cooldowns || {});
  const facts = [
    ...["requests", "tokens"].filter((k) => hdr[k]).map((k) => [`${t("quota_reported")} · ${t(`quota_${k}`)}`, `${hdr[k].remaining ?? "?"} / ${hdr[k].limit ?? "?"}${hdr[k].reset_at ? ` · ${fmtIn(t, hdr[k].reset_at, now)}` : ""}`]),
    ...(p.account ? [["quota_balance", p.account.balance], ["quota_credits_left", p.account.credits_left != null ? Number(p.account.credits_left).toFixed(2) : p.account.remaining_cr],
      ["quota_credits_used", p.account.credits_used != null ? Number(p.account.credits_used).toFixed(4) : null], ["quota_level", p.account.level],
      ["quota_rate", p.account.rate?.requests ? `${p.account.rate.requests}/${p.account.rate.interval}` : null],
      ["quota_account", p.account.available === false ? t("quota_no_balance") : p.account.free_tier == null ? null : t(p.account.free_tier ? "quota_free_tier" : "quota_paid_tier")]] : []).filter(([, v]) => v != null).map(([k, v]) => [t(k), v]),
    ...(p.plan?.cost_total != null ? [["", t("quota_plan_cost", { n: Number(p.plan.cost_total).toFixed(4) })]] : []),
  ];
  return (
    <div>
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className="flex w-full items-center gap-3 px-4 py-3 text-start hover:bg-hover/60 @md:px-5">
        <span className="grid min-w-0 flex-1 gap-x-4 gap-y-2 @xl:grid-cols-[1fr_auto_auto] @xl:items-center">
          <span className="min-w-0">
            <span className="flex min-w-0 items-center gap-2">{p.local ? <Cpu size={15} className="shrink-0 text-subtle" /> : p.subscription ? <Terminal size={15} className="shrink-0 text-subtle" /> : <Cloud size={15} className="shrink-0 text-subtle" />}
              <span className="truncate text-[13px] font-medium">{p.name}</span></span>
            <span className="mt-0.5 block ps-[23px] text-[12px] text-muted">{t(p.local ? "local" : p.subscription ? "subscription" : "cloud")}{who(p.plan)}{nLimits > 0 && ` · ${t("quota_limits_set", { n: nLimits })}`}</span>
          </span>
          <span className="grid grid-cols-2 gap-4 ps-[23px] @xl:contents"><QuotaBrief name="5h" p={p} limits={own} /><QuotaBrief name="week" p={p} limits={own} /></span>
        </span>
        <ChevronDown size={16} className={`shrink-0 text-subtle transition ${open ? "rotate-180" : ""}`} />
      </button>
      {cools.map(([key, c]) => (
        <div key={key} className="flex items-start gap-2 px-4 pb-3 text-[12px] text-danger @md:px-5" title={c.message}>
          <AlertTriangle size={14} className="mt-px shrink-0" />
          <span className="min-w-0 flex-1 break-words">{key.endsWith(":*") ? t("quota_all_models") : key.split(":").slice(1).join(":")} · {coolText(t, c, now)}</span>
          <button onClick={() => onClear(key.endsWith(":*") ? `${pid}:` : key)} className="shrink-0 font-medium underline underline-offset-2">{t("quota_retry_now")}</button>
        </div>
      ))}
      {open && (
        <div className="fade-in divide-y divide-line border-t border-line bg-panel/50">
          {p.subscription && <div className="px-4 py-4 @md:px-5"><PlanBars t={t} plan={p.plan || {}} now={now} onSync={onSync} /></div>}
          {!p.subscription && ["5h", "week"].map((n) => p.windows?.[n]?.reset_at && (
            <div key={n} className="flex justify-between gap-3 px-4 py-2.5 text-[12.5px] @md:px-5"><span className="text-muted">{t(`quota_${n}`)}</span><span className="tabular-nums">{fmtIn(t, p.windows[n].reset_at, now)}</span></div>
          ))}
          {facts.map(([k, v], n) => (
            <div key={k + n} className="flex justify-between gap-3 px-4 py-2.5 text-[12.5px] @md:px-5"><span className="text-muted">{k}</span><span className="tabular-nums">{v}</span></div>
          ))}
          {!p.subscription && <QuotaLimits limits={own} applied={applied} onLimit={(k, v) => onLimit(pid, k, v)} />}
          {models.length > 0 && (
            <div className="overflow-x-auto px-4 py-3 @md:px-5">
              <table className="w-full text-[12px]">
                <thead><tr className="text-subtle">
                  <th className="py-1.5 pe-3 text-start font-medium">{t("model")}</th><th className="px-3 py-1.5 text-end font-medium">{t("quota_5h")}</th><th className="py-1.5 ps-3 text-end font-medium">{t("quota_week")}</th>
                </tr></thead>
                <tbody>
                  <Paged items={models.sort((a, b) => (b[1].week?.tokens || 0) - (a[1].week?.tokens || 0))} size={10} cols={3} className="!px-0">{([mid, w]) => (
                    <tr key={mid} className="border-t border-line">
                      <td className="max-w-[320px] truncate py-2 pe-3" title={mid}>{mid.split(":").slice(1).join(":")}</td>
                      {["5h", "week"].map((n) => <td key={n} className="whitespace-nowrap px-3 py-2 text-end tabular-nums last:pe-0">{w[n]?.requests ? t("quota_brief", { n: w[n].requests, tok: formatTokens(w[n].tokens || 0) }) : "–"}</td>)}
                    </tr>
                  )}</Paged>
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function QuotaPanel({ data, limits, applied, ...act }) {
  const t = useT();
  const now = useClock();
  const providers = Object.entries(data?.providers || {});
  if (!data) return <div className="grid h-24 place-items-center"><Loader2 size={18} className="animate-spin text-accent" /></div>;
  if (!providers.length) return <div className="px-5 py-6 text-center text-[13px] text-muted">{t("quota_empty")}</div>;
  // the saved limits, not the last count's copy of them
  return providers.map(([pid, p]) => <QuotaRow key={pid} pid={pid} p={p} own={limits[pid] || {}} applied={applied} now={now} {...act} />);
}

const poolOf = (mm) => (mm?.pool || []).map((e) => (typeof e === "string" ? { model: e, tags: [] } : e)).filter((e) => e.model);

// One model of the pool: the model, whether it can work now, its strengths and roles (changed behind the pencil)
function PoolRow({ e, i, stt, taken, ordered, trouble, onModel, onTags, onAuto, onUp, onRemove }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const tags = e.tags || [];
  const bad = trouble(e.model);
  const chip = (id, key, role) => {
    const on = tags.includes(id);
    return (
      <button key={id} type="button" aria-pressed={on} onClick={() => onTags(on ? tags.filter((y) => y !== id) : [...tags, id])}
        className={`rounded-full border px-2.5 py-0.5 text-[11px] transition ${on ? (role ? "border-violet-400 bg-violet-500/10 text-violet-600 dark:text-violet-300" : "border-accent bg-accent-soft text-accent") : "border-line text-muted hover:bg-hover"}`}>
        {t(key)}
      </button>
    );
  };
  const caps = useStore((x) => x.modelCaps(e.model)), provider = useStore((x) => x.models[e.model.split(":")[0]]?.name || x.settings.providers?.[e.model.split(":")[0]]?.name || "");
  const works = !bad && stt?.available !== false;
  const trouble_ = bad ? t(bad) : stt && !stt.available ? (stt.cooldown ? coolText(t, stt.cooldown, Date.now() / 1000) : t("mm_limit_reached", { w: t(`quota_${stt.limit}`) })) : "";
  const words = [...CAPS.filter((c) => tags.includes(c)).map((c) => t(`mm_tag_${c}`)), ...ROLES.filter((r) => tags.includes(r)).map((r) => t(`mm_role_${r}`))];
  return (
    <div>
      <div className="flex items-center gap-3 px-4 py-3 @md:px-5">
        <span className={`h-2 w-2 shrink-0 rounded-full ${works ? "bg-ok" : bad ? "bg-warn" : "bg-danger"}`} role="img" aria-label={trouble_ || t("mm_available")} title={trouble_ || t("mm_available")} />
        <div className="min-w-0 flex-1">
          <div className="flex min-w-0 items-center gap-2">
            <span className="truncate text-[13px] font-medium" title={e.model}>{e.model.slice(e.model.indexOf(":") + 1).split("/").pop()}</span>
            <span className="hidden @lg:contents"><CapIcons m={caps} /></span>
          </div>
          <div className="mt-0.5 truncate text-[12px] text-muted" title={words.join(", ")}>{[provider, ...words].filter(Boolean).join(" · ")}</div>
          {trouble_ && <div className={`mt-0.5 text-[12px] ${bad ? "text-warn" : "text-danger"}`} title={stt?.cooldown?.message || ""}>{trouble_}</div>}
        </div>
        {caps?.context > 0 && <span className="hidden shrink-0 text-[12px] tabular-nums text-subtle @md:inline" title={t("context")}>{formatTokens(caps.context)}</span>}
        <div className="flex shrink-0 items-center">
          {ordered && i > 0 && <button onClick={onUp} title={t("mm_up")} aria-label={t("mm_up")} className="rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-fg"><ArrowUp size={15} /></button>}
          <button onClick={() => setOpen(!open)} aria-expanded={open} title={t("mm_edit_tags")} aria-label={t("mm_edit_tags")} className={`rounded-lg p-1.5 hover:bg-hover hover:text-fg ${open ? "bg-hover text-fg" : "text-subtle"}`}><Pencil size={15} /></button>
          <button onClick={onRemove} title={t("delete")} aria-label={t("delete")} className="rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-danger"><Trash2 size={15} /></button>
        </div>
      </div>
      {open && (
        <div className="fade-in space-y-3.5 border-t border-line bg-panel/50 px-4 py-4 @md:px-5">
          {[["mm_change", <ModelSelect key="m" cloudOnly noAgents without={taken} value={e.model} onChange={onModel} />],
            ["mm_strengths", CAPS.map((c) => chip(c, `mm_tag_${c}`))], ["mm_roles", ROLES.map((r) => chip(r, `mm_role_${r}`, true))]].map(([k, body]) => (
            <div key={k} className="grid gap-1.5 @xl:grid-cols-[140px_1fr] @xl:items-center"><span className="text-[12px] text-muted">{t(k)}</span>
              <div className={k === "mm_change" ? "min-w-0" : "flex flex-wrap gap-1.5"}>{body}</div></div>
          ))}
          <button onClick={onAuto} title={t("mm_auto_tags_desc")} className="flex items-center gap-1.5 text-[12px] font-medium text-accent hover:underline @xl:ms-[146px]"><Sparkles size={13} />{t("mm_auto_tags")}</button>
        </div>
      )}
    </div>
  );
}

export default function MultiModel() {
  const t = useT();
  const mm = useStore((x) => x.settings.multi_model) || {};
  const st = useStore.getState();
  const trouble = useModelTrouble();
  const [usage, setUsage] = useState(null);
  const [adding, setAdding] = useState(false);
  const load = () => api.get("/api/usage").then(setUsage).catch(() => setUsage((u) => u || { providers: {}, pool: [] }));
  const providers = useStore((x) => Object.keys(x.models).join());
  const tick = useListTick("usage");
  useEffect(() => { load(); const id = setInterval(load, 15000); return () => clearInterval(id); }, [providers, tick]); // a provider switched on or off: counted again
  const save = (patch) => st.updateSettings({ multi_model: patch }).then(load).catch(() => {});
  const pool = poolOf(mm);
  // Every change starts from the pool as it is now, not as it was when a suggestion was asked for
  const edit = (fn) => save({ pool: fn(poolOf(useStore.getState().settings.multi_model)) });
  const setTags = (model, tags) => edit((list) => list.map((x) => (x.model === model ? { ...x, tags } : x)));
  // Tags from what the provider reports about the model (vision, tools, thinking, window) and its family / name.
  const suggest = async (model) => {
    try { setTags(model, (await api.get(`/api/models/suggest-tags?model=${encodeURIComponent(model)}`)).tags || []); } catch { /* the user tags it by hand */ }
  };
  const add = async (model) => { setAdding(false); await edit((list) => (list.some((x) => x.model === model) ? list : [...list, { model, tags: [] }])); suggest(model); };
  const change = async (old, model) => { if (old === model) return; await edit((list) => list.map((x) => (x.model === old ? { model, tags: [] } : x))); suggest(model); };
  const up = (model) => edit((list) => { const i = list.findIndex((x) => x.model === model); if (i < 1) return list; const n = [...list]; [n[i - 1], n[i]] = [n[i], n[i - 1]]; return n; });
  // Try again now: clears the wait and sends a one-token test request; the answer says if it works again.
  const clear = async (key) => {
    const id = st.notify(t("quota_probing"), "busy");
    try {
      const r = await api.post(`/api/usage/clear?model=${encodeURIComponent(key)}`);
      st.dismiss(id);
      if (r.ok) st.notify(t("quota_probe_ok", { model: r.model || key, ms: r.ms ?? "" }), "ok");
      else st.notify(t("quota_probe_failed", { model: r.model || key }), "error", r.error, { code: r.code });
    } catch (e) { st.dismiss(id); st.notify(e.message, "error"); }
    load();
  };
  const taken = pool.map((e) => e.model);
  const idle = mm.enabled && pool.length > 0 && pool.every((e) => trouble(e.model));
  return (
    <Page>
      <Card title={t("mm_title")} desc={t("mm_desc")} action={<Toggle checked={!!mm.enabled} label={t("mm_title")} onChange={(v) => save({ enabled: v })} />}>
        {!mm.enabled && pool.length > 0 && <div className="px-4 py-3 text-xs text-muted @md:px-5">{t("mm_off_note", { n: pool.length })}</div>}
        {mm.enabled && <>
          <Row tight label={t("mm_auto_switch")} desc={t("mm_auto_switch_desc")}><Toggle checked={mm.auto_switch !== false} onChange={(v) => save({ auto_switch: v })} /></Row>
          <Row tight label={t("mm_delegate")} desc={t("mm_delegate_desc")}><Toggle checked={mm.delegate !== false} onChange={(v) => save({ delegate: v })} /></Row>
          <Row tight label={t("mm_prefer_fast")} desc={t("mm_prefer_fast_desc")}><Toggle checked={mm.prefer_fast !== false} onChange={(v) => save({ prefer_fast: v })} /></Row>
        </>}
      </Card>
      {mm.enabled && (
        <Card title={t("mm_pool")} desc={t("mm_pool_desc")}
          action={<Button className="text-xs" onClick={() => setAdding(!adding)}>{adding ? <X size={14} /> : <Plus size={14} />} {t(adding ? "cancel" : "add")}</Button>}>
          {idle && <div className="flex gap-1.5 px-4 py-3 text-xs text-warn @md:px-5"><AlertTriangle size={13} className="mt-px shrink-0" />{t("mm_idle")}</div>}
          {pool.length === 0 && !adding && <div className="px-5 py-6 text-center text-[13px] text-muted">{t("mm_empty_pool")}</div>}
          <Paged items={pool} size={8}>{(e, i) => (
            <PoolRow key={e.model} e={e} i={i} trouble={trouble} ordered={mm.prefer_fast === false} taken={taken}
              stt={usage?.pool?.find((p) => p.model === e.model)} onModel={(v) => change(e.model, v)} onTags={(tags) => setTags(e.model, tags)}
              onAuto={() => suggest(e.model)} onUp={() => up(e.model)} onRemove={() => edit((list) => list.filter((x) => x.model !== e.model))} />
          )}</Paged>
          {adding && <div className="px-4 py-3.5 @md:px-5"><ModelSelect cloudOnly noAgents without={taken} value="" onChange={add} /></div>}
        </Card>
      )}
      <ExternalAgentsLink />
      <Card title={t("quota_title")} desc={t("quota_desc")}
        action={<button onClick={load} title={t("refresh")} aria-label={t("refresh")} className="rounded-lg p-1.5 text-muted hover:bg-hover"><RefreshCw size={15} /></button>}>
        <QuotaPanel data={usage} limits={mm.limits || {}} applied={!!mm.enabled} onClear={clear} onSync={async () => {
          try { await api.post("/api/external-agents/quota/sync"); } catch (e) { st.notify(e.message, "error"); }
          load();
        }}
          onLimit={(pid, k, v) => save({ limits: { [pid]: { [k]: v } } })} />
      </Card>
    </Page>
  );
}

// Multi-model page: the subscription agents in one line (set up on the Providers page).
function ExternalAgentsLink() {
  const t = useT();
  const ext = useStore((x) => x.settings.external_agents) || {};
  const cliAgents = useStore((x) => x.cliAgents);
  const on = cliAgents.filter((c) => ext[c.id]?.enabled).map((c) => c.name);
  return (
    <Card title={t("ext_title")} desc={t("ext_mm_desc")}
      action={<Button className="text-xs" onClick={() => useStore.setState({ settingsTab: "providers" })}><Server size={14} /> {t("ext_manage")}</Button>}>
      <div className="flex items-center gap-2 px-5 py-3 text-[13px]"><Terminal size={14} className="shrink-0 text-muted" />
        {on.length ? <span>{t("ext_enabled_list", { list: on.join(", ") })}</span> : <span className="text-muted">{t("ext_none_enabled")}</span>}
      </div>
    </Card>
  );
}

// The subscription CLI programs installed on this computer (cli_agents registry): run as agents with the user's own subscription.
export function ExternalAgents() {
  const t = useT();
  const ext = useStore((x) => x.settings.external_agents) || {};
  const cliAgents = useStore((x) => x.cliAgents);
  const st = useStore.getState();
  const [data, setData] = useState(null);
  const [tests, setTests] = useState({});
  const load = (refresh) => api.get(`/api/external-agents${refresh ? "?refresh=1" : ""}`).then(setData).catch(() => setData({}));
  const tick = useListTick("external-agents"); // signed in or out in any window
  useEffect(() => { load(false); if (tick) st.loadModels(); }, [tick]);
  // Only the way to sign in and the program's place are asked from the program again (that takes seconds); the switch moves the model lists at once
  const save = (agent, patch) => st.updateSettings({ external_agents: { [agent]: patch } })
    .then(() => ("auth" in patch || "path" in patch ? load(true) : null)).then(() => ("auth" in patch || "path" in patch || "enabled" in patch ? st.loadModels() : null)).catch(() => {});
  const runTest = async (a, cfg) => {
    setTests((x) => ({ ...x, [a]: { busy: true } }));
    try { const r = await api.post("/api/external-agents/test", { agent: a, model: cfg.model || "", effort: cfg.effort || "" }); setTests((x) => ({ ...x, [a]: r })); }
    catch (e) { setTests((x) => ({ ...x, [a]: { ok: false, error: e.message } })); }
  };
  return (
    <Card title={t("ext_title")} desc={t("ext_desc")}
      action={<button onClick={() => load(true)} title={t("refresh")} className="rounded-lg p-1.5 text-muted hover:bg-hover"><RefreshCw size={15} /></button>}>
      {!data && <div className="flex justify-center px-5 py-6"><Loader2 size={16} className="animate-spin text-accent" /></div>}
      {data && cliAgents.map(({ id: a, name }) => {
        const d = data[a] || { found: false };
        const cfg = ext[a] || {};
        const tr = tests[a];
        const models = d.models || [];
        const opts = [{ value: "", label: d.default_model ? t("ext_default_model", { m: d.default_model }) : t("ext_default") },
          ...models.map((m) => ({ value: m.id, label: m.name + (m.context ? ` · ${formatTokens(m.context)}` : "") }))];
        if (cfg.model && !models.some((m) => m.id === cfg.model)) opts.push({ value: cfg.model, label: cfg.model });
        const efforts = [{ value: "", label: d.default_effort ? t("ext_default_effort", { e: d.default_effort }) : t("ext_default") }, ...(d.efforts || []).map((e) => ({ value: e, label: e }))];
        return (
          <div key={a} className="space-y-2.5 px-5 py-3.5">
            <div className="flex items-center gap-2">
              <Terminal size={15} className="shrink-0 text-muted" />
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-x-2 text-[13px] font-semibold"><span title={d.path || ""}>{name}</span>
                  {d.found && d.version && <span className="font-mono text-[10.5px] font-normal text-subtle">{d.version}</span>}
                  {d.found && d.signed_in === true && <span className="rounded-md bg-ok/10 px-1.5 py-px text-[10px] font-normal text-ok">{t("ext_signed_in")}</span>}
                  {d.found && d.signed_in === false && !(a === "claude" && cfg.auth === "api_key") && <span className="rounded-md bg-warn/10 px-1.5 py-px text-[10px] font-normal text-warn">{t("ext_not_signed_in")}</span>}
                </div>
                {!d.found && <div className="text-[11.5px] text-subtle">{t("ext_not_found")}</div>}
              </div>
              {d.found && <Button onClick={() => runTest(a, cfg)} disabled={tr?.busy} className="!px-2.5 !py-1">{tr?.busy ? <Loader2 size={13} className="animate-spin" /> : <Zap size={13} />}<span className="hidden sm:inline">{t("test")}</span></Button>}
              <Toggle label={name} checked={!!cfg.enabled && d.found} disabled={!d.found} onChange={(v) => save(a, { enabled: v })} />
            </div>
            {!d.found && <AgentPath value={cfg.path || ""} onSave={(v) => save(a, { path: v })} />}
            {d.found && <AgentLogin agent={a} d={d} apiKey={a === "claude" && cfg.auth === "api_key"} onChange={() => { load(true).then(() => st.loadModels(true)); }} />}

            {tr && !tr.busy && (
              <div className={`rounded-xl px-3 py-2 text-xs ${tr.ok ? "bg-ok/10 text-ok" : "bg-danger/10 text-danger"}`}>
                {tr.ok ? <>✓ {t("ext_test_ok", { ms: tr.ms })}</> : <><div className="font-medium">✕ {t("ext_test_failed")}</div><div className="mt-0.5 break-words font-mono text-[11px] opacity-80">{tr.error || tr.reply}</div></>}
              </div>
            )}
            {d.found && cfg.enabled && (
              <div className="grid gap-2 @lg:grid-cols-2">
                <label className="min-w-0 text-xs text-muted">{t("ext_model")}
                  <div className="mt-1"><Select value={cfg.model || ""} onChange={(v) => save(a, { model: v })} options={opts} /></div>
                </label>
                <label className="min-w-0 text-xs text-muted">{t("ext_effort")}
                  <div className="mt-1"><Select value={cfg.effort || ""} onChange={(v) => save(a, { effort: v })} options={efforts} /></div>
                </label>
                {a === "claude" && (
                  <label className="min-w-0 text-xs text-muted @lg:col-span-2">{t("ext_auth")}
                    <div className="mt-1"><Select value={cfg.auth || "login"} onChange={(v) => save(a, { auth: v })}
                      options={[{ value: "login", label: t("ext_auth_login") }, { value: "api_key", label: t("ext_auth_api_key") }]} /></div>
                  </label>
                )}
              </div>
            )}
          </div>
        );
      })}
      {data && <Advanced>
        <SliderRow label={t("ext_timeout")} desc={t("ext_timeout_desc")} value={ext.timeout_minutes || 20} min={5} max={240} step={5} unit={t("unit_min")}
          onCommit={(v) => st.updateSettings({ external_agents: { timeout_minutes: v } }).catch(() => {})} />
      </Advanced>}
      <div className="flex gap-2 px-5 py-3 text-xs leading-snug text-muted"><Info size={14} className="mt-0.5 shrink-0" />{t("ext_note")}</div>
    </Card>
  );
}

// Where the program is, asked only when the app does not find it by itself. "Copy as path" in Windows adds quotes.
function AgentPath({ value, onSave }) {
  const t = useT();
  const [v, setV] = useState(value);
  const [busy, setBusy] = useState(false);
  useEffect(() => setV(value), [value]);
  const next = v.trim().replace(/^"(.*)"$/, "$1").trim();
  const save = async () => { if (next === value || busy) return; setBusy(true); await onSave(next); setBusy(false); };
  return (
    <div>
      <div className="flex gap-2">
        <input value={v} onChange={(e) => setV(e.target.value)} onKeyDown={(e) => e.key === "Enter" && save()} aria-label={t("ext_path")} placeholder={t("ext_path")}
          spellCheck={false} className={`${inputCls} min-w-0 flex-1 font-mono`} />
        <Button onClick={save} disabled={busy || next === value}>{busy ? <Loader2 size={14} className="animate-spin" /> : t("save")}</Button>
      </div>
      {value && next === value && !busy && <div className="mt-1 text-[11.5px] text-warn">{t("ext_path_bad")}</div>}
    </div>
  );
}

// Sign in / out of Codex CLI or Claude Code from here (their own login runs; the password is typed on OpenAI's /
// Anthropic's page). From a phone or another computer: a link and a one-time code (Codex) or a code to paste (Claude).
const isRemotePage = () => !["localhost", "127.0.0.1", "[::1]", "::1"].includes(location.hostname);
function AgentLogin({ agent, d, apiKey, onChange }) {
  const t = useT();
  const st = useStore.getState();
  const [lg, setLg] = useState(null);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  // The sign-in tab this page opened: the program's own callback page ("Sign-in complete. You can close this tab",
  // English only) is replaced by the app's page in the user's language once the login process ends. Navigating a
  // window we opened is allowed for any site; its own page and OAuth flow are not touched.
  const tab = useRef(null);
  // The program opened its own tab (2026-12-16: Antigravity opens it through Windows, the app cannot move it): the
  // app's own result page is shown here instead, in a window over the settings
  const [result, setResult] = useState(null);
  const resultUrl = (ok) => `/api/auth/result?agent=${encodeURIComponent(agent)}&ok=${ok ? 1 : 0}`;
  const finishTab = (ok) => {
    const w = tab.current;
    tab.current = null;
    try { if (w && !w.closed) { w.location.href = resultUrl(ok); return; } } catch { /* closed */ }
    setResult({ ok });
  };
  // Sign in with a code: the tab is opened here, in the click (a tab opened after the request would be blocked as a
  // pop-up), so it is the app's to move to its own result page at the end
  const startManual = async () => {
    const w = window.open("about:blank", "_blank");
    try { if (w) w.opener = null; } catch { /* ignore */ }
    setBusy(true);
    try {
      if (lg?.id) await api.del(`/api/external-agents/login/${lg.id}`).catch(() => {});
      const r = await api.post("/api/external-agents/login", { agent, remote: isRemotePage(), manual: true });
      setLg(r);
      if (w && r.url) { w.location.href = r.url; tab.current = w; } else w?.close();
    } catch (e) { w?.close(); st.notify(e.message, "error"); }
    setBusy(false);
  };
  const openTab = (e) => {
    e.preventDefault();
    const w = window.open(lg.url, "_blank");
    if (w) { try { w.opener = null; } catch { /* cross-origin */ } tab.current = w; } else window.location.assign(lg.url);
  };
  useEffect(() => {
    if (!lg?.id || lg.state !== "running") return undefined;
    const h = setInterval(async () => {
      try {
        const r = await api.get(`/api/external-agents/login/${lg.id}`);
        setLg(r);
        if (r.state === "done" || r.state === "failed") finishTab(r.state === "done");
        if (r.state === "done") { onChange(); st.notify(t("ext_login_done", { name: d.name }), "ok"); }
      } catch { /* backend restarting */ }
    }, 2000);
    return () => clearInterval(h);
  }, [lg?.id, lg?.state]);
  const start = async () => {
    if (d.signed_in && !(await st.confirm({ title: t("ext_relogin_title"), message: t("ext_relogin_confirm", { name: d.name }), confirmLabel: t("ext_login") }))) return;
    setBusy(true);
    try { setLg(await api.post("/api/external-agents/login", { agent, remote: isRemotePage() })); } catch (e) { st.notify(e.message, "error"); }
    setBusy(false);
  };
  const sendCode = async () => {
    setBusy(true);
    try { const r = await api.post(`/api/external-agents/login/${lg.id}/code`, { code }); setLg(r); if (r.state === "done" || r.state === "failed") finishTab(r.state === "done"); if (r.state === "done") { onChange(); st.notify(t("ext_login_done", { name: d.name }), "ok"); } }
    catch (e) { st.notify(e.message, "error"); }
    setBusy(false);
  };
  const cancel = async () => { if (lg?.id) await api.del(`/api/external-agents/login/${lg.id}`).catch(() => {}); setLg(null); setCode(""); };
  const logout = async () => {
    if (!(await st.confirm({ title: t("ext_logout"), message: t("ext_logout_confirm", { name: d.name }), confirmLabel: t("ext_logout"), danger: true }))) return;
    setBusy(true);
    const r = await api.post(`/api/external-agents/${agent}/logout`, {}).catch(() => ({}));
    setBusy(false);
    if (r?.console) st.notify(t("ext_logout_console", { name: d.name }), "info"); // Antigravity: /logout in its window
    onChange();
  };
  const waiting = lg && lg.state === "running";
  if (apiKey && !waiting) return null;
  return (
    <div className="space-y-2">
      {!waiting && d.signed_in === false && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg bg-warn/10 px-2.5 py-1.5 text-[11.5px] leading-snug text-warn">
          <AlertTriangle size={12} className="shrink-0" /><span className="min-w-0 flex-1">{t("ext_login_hint", { name: d.name })}</span>
          <Button variant="primary" onClick={start} disabled={busy} className="!px-2.5 !py-1">{busy ? <Loader2 size={13} className="animate-spin" /> : <LogIn size={13} />}{t("ext_login")}</Button>
        </div>
      )}
      {!waiting && d.signed_in === true && (
        <div className="flex flex-wrap items-center gap-2 text-[11px] text-subtle">
          <span className="min-w-0 flex-1 truncate" title={d.login}>{who(d).slice(3) || d.login}</span>
          <button onClick={start} disabled={busy} className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 hover:bg-hover hover:text-fg"><LogIn size={12} />{t("ext_relogin")}</button>
          {<button onClick={logout} disabled={busy} className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 hover:bg-hover hover:text-danger"><LogOut size={12} />{t("ext_logout")}</button>}
        </div>
      )}
      {lg && lg.state === "console" && (
        <div className="flex flex-wrap items-center gap-2 rounded-xl border border-accent/30 bg-accent/5 px-3 py-2 text-xs">
          <span className="min-w-0 flex-1">{t("ext_login_console", { name: d.name })}</span>
          <Button onClick={() => { setLg(null); onChange(); }} className="!px-2.5 !py-1"><RefreshCw size={13} />{t("refresh")}</Button>
        </div>
      )}
      {lg && lg.ok === false && lg.error === "remote" && <div className="rounded-lg bg-warn/10 px-2.5 py-1.5 text-[11.5px] text-warn">{t("ext_login_console_remote", { name: d.name })}</div>}
      {lg && lg.state === "failed" && <div className="rounded-lg bg-danger/10 px-2.5 py-1.5 text-[11.5px] text-danger">✕ {t("ext_login_failed")}{lg.fix_url ? <div className="mt-1 flex flex-wrap items-center gap-2 text-fg"><span className="min-w-0 flex-1">{t("ext_login_fix", { name: d.name })}</span><a href={lg.fix_url} target="_blank" rel="noreferrer" className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-accent px-2.5 py-1 font-medium text-accent-fg hover:opacity-90"><ExternalLink size={13} />{t("ext_login_fix_open")}</a></div> : null}{lg.output ? <div className="mt-0.5 break-words font-mono text-[10.5px] opacity-80">{lg.output}</div> : null}</div>}
      {waiting && (
        <div className="space-y-2 rounded-xl border border-accent/30 bg-accent/5 px-3 py-2.5 text-xs">
          <div className="font-medium">{t(lg.manual ? "ext_login_manual_steps" : lg.remote ? "ext_login_remote" : "ext_login_local", { name: d.name })}</div>
          {!lg.remote && (
            <div className="flex flex-wrap items-center gap-2 text-[11px] text-muted">
              <span className="min-w-0 flex-1">{t("ext_login_manual_hint", { name: d.name })}</span>
              <button onClick={startManual} disabled={busy} className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-accent hover:bg-hover"><KeyRound size={12} />{t("ext_login_manual")}</button>
            </div>
          )}
          {lg.url && <a href={lg.url} onClick={openTab} target="_blank" rel="noreferrer" className="inline-flex max-w-full items-center gap-1 break-all text-accent hover:underline"><ExternalLink size={12} className="shrink-0" />{t("ext_login_open")}</a>}
          {lg.code && <div>{t("ext_login_code")} <span className="select-all rounded-md bg-surface px-2 py-0.5 font-mono text-[13px] font-semibold tracking-wider">{lg.code}</span></div>}
          {lg.paste && (
            <div className="flex gap-2">
              <input value={code} onChange={(e) => setCode(e.target.value)} placeholder={t("ext_login_paste")} className={`${inputCls} min-w-0 flex-1 font-mono`} />
              <Button variant="primary" onClick={sendCode} disabled={busy || !code.trim()} className="!px-2.5 !py-1">{busy ? <Loader2 size={13} className="animate-spin" /> : <Check size={13} />}{t("ext_login_send")}</Button>
            </div>
          )}
          <div className="flex items-center gap-2 text-[11px] text-muted"><Loader2 size={12} className="animate-spin" />{t("ext_login_waiting")}
            <button onClick={cancel} className="ms-auto rounded-md px-1.5 py-0.5 hover:bg-hover">{t("cancel")}</button></div>
          <div className="text-[10.5px] text-subtle">{t("ext_login_safety")}</div>
        </div>
      )}
      {result && (
        <SignInResult name={d.name} ok={result.ok} onClose={() => setResult(null)} />
      )}
    </div>
  );
}

// How a program's sign-in ended, in the app's own window: a success closes by itself, a failure stays. (The page made
// for a browser tab used to be framed here: its "close tab" button and countdown can do nothing inside a frame.)
function SignInResult({ name, ok, onClose }) {
  const t = useT();
  const [left, setLeft] = useState(4);
  const close = useRef(onClose);
  close.current = onClose;
  useEffect(() => {
    if (!ok) return undefined;
    const h = setInterval(() => setLeft((n) => n - 1), 1000);
    return () => clearInterval(h);
  }, [ok]);
  useEffect(() => { if (ok && left <= 0) close.current(); }, [ok, left]);
  const Icon = ok ? Check : X;
  return (
    <Modal title={name} width="max-w-md" onClose={onClose} footer={<Button variant="primary" onClick={onClose}>{t("close")}</Button>}>
      <div className="flex flex-col items-center gap-1.5 py-4 text-center">
        <span className={`mb-2 grid h-14 w-14 place-items-center rounded-full ${ok ? "bg-ok/15 text-ok" : "bg-danger/15 text-danger"}`}><Icon size={28} /></span>
        <div className="text-lg font-semibold">{t(ok ? "auth_ok_title" : "auth_fail_title")}</div>
        <p className="text-[13px] text-muted">{t(ok ? "auth_agent_ok" : "auth_agent_fail", { name })}</p>
        {ok && <p className="mt-2 text-[12px] tabular-nums text-subtle">{t("auth_window_close_in", { s: Math.max(0, left) })}</p>}
      </div>
    </Modal>
  );
}
