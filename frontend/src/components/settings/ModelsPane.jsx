import { useEffect, useState } from "react";
import { AlertTriangle, Cloud, Cpu, Loader2, RefreshCw, RotateCcw, Server, Trash2 } from "lucide-react";
import { useStore, useT, useListTick } from "../../lib/store";
import { api } from "../../lib/api";
import { formatTokens } from "../../lib/fileTypes";
import { errorText } from "../../lib/errors";
import { Button, Toggle } from "../ui";
import { CapBadges } from "../Caps";
import RangeField from "../RangeField";
import { KindGrades, gradeCls } from "../KindGrades";
import { Advanced, Card, Row, Segmented, ModelSelect } from "./parts";

// Settings page: Models.
const NO_CONF = {};
function ModelSummary({ id }) {
  const t = useT();
  const models = useStore((s) => s.models);
  const ctx = useStore((s) => s.context);
  const [pid, ...rest] = (id || "").split(":");
  const p = models[pid];
  const m = p?.models.find((x) => x.id === rest.join(":"));
  if (!id) return null;
  return (
    <div className="flex flex-wrap items-center gap-2 text-xs">
      <span className="flex items-center gap-1 rounded-lg bg-hover px-2 py-1">{p?.local ? <Cpu size={12} /> : <Cloud size={12} />}{p?.name || pid}</span>
      {(m?.context || (ctx?.model === id && ctx.max)) && <span className="rounded-lg bg-hover px-2 py-1">{t("context")}: {formatTokens(m?.context || ctx.max)}</span>}
      {m && <CapBadges m={m} />}
      {!m && !p?.loading && <span className="flex items-center gap-1 rounded-lg bg-warn/10 px-2 py-1 text-warn"><AlertTriangle size={12} />{t("model_unavailable")}</span>}
    </div>
  );
}

// A model saved for a job of its own: can it be used right now? "" = yes, else what to say about it.
export function useModelTrouble() {
  const models = useStore((s) => s.models);
  return (id) => {
    if (!id) return "";
    const p = models[id.split(":")[0]];
    if (!p) return Object.values(models).some((x) => x.loading) || !Object.keys(models).length ? "" : "helper_off";
    if (p.subscription) return "helper_agent";
    if (p.loading) return "";
    if (p.error) return "helper_down";
    return p.models.some((m) => `${id.split(":")[0]}:${m.id}` === id) ? "" : "model_unavailable";
  };
}

const Warn = ({ children }) => <div className="mt-2 flex items-start gap-1.5 text-xs text-warn"><AlertTriangle size={13} className="mt-px shrink-0" /><span className="min-w-0">{children}</span></div>;

// One line under the active model: how many models there are to choose from, and which provider does not answer
function ProvidersLine() {
  const t = useT();
  const models = useStore((s) => s.models);
  const [busy, setBusy] = useState(false);
  const list = Object.values(models);
  const down = list.filter((p) => p.error && !p.loading);
  const refresh = async () => { setBusy(true); try { await useStore.getState().loadModels(true); } finally { setBusy(false); } };
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 px-4 py-3 text-xs text-muted @md:px-5">
      <span>{list.length ? t("models_to_choose", { n: list.reduce((n, p) => n + p.models.length, 0), p: list.length }) : t("no_usable_providers")}</span>
      {down.length > 0 && <span className="min-w-0 text-warn" title={down.map((p) => errorText(t, p.code, p.error).title).join("\n")}>{t("providers_down", { list: down.map((p) => p.name).join(", ") })}</span>}
      <span className="ms-auto flex gap-1.5">
        <Button className="!px-2.5 !py-1 text-xs" disabled={busy} onClick={refresh}><RefreshCw size={13} className={busy ? "animate-spin" : ""} /> {t("refresh")}</Button>
        <Button className="!px-2.5 !py-1 text-xs" onClick={() => useStore.setState({ settingsTab: "providers" })}><Server size={13} /> {t("providers")}</Button>
      </span>
    </div>
  );
}

export default function Models() {
  const t = useT();
  const s = useStore((x) => x.settings);
  const active = useStore((x) => x.prefs.model || x.settings?.active_model || "");
  const trouble = useModelTrouble();
  const st = useStore.getState();
  const visionBad = trouble(s.vision_model), backupBad = trouble(s.fallback_model);
  const blind = !visionBad && s.vision_model && st.modelCaps(s.vision_model)?.vision === false;
  return (
    <div className="space-y-4">
      <Card title={t("active_model")} desc={t("active_model_desc")}>
        <div className="space-y-3 px-4 py-4 @md:px-5">
          <ModelSelect value={active} onChange={(v) => st.selectModel(v)} />
          <ModelSummary id={active} />
        </div>
        <ProvidersLine />
      </Card>
      <Card title={t("helper_models")}>
        <Row stack label={t("vision_model")} desc={t("vision_model_desc")}>
          <ModelSelect value={s.vision_model} allowEmpty vision noAgents onChange={(v) => st.updateSettings({ vision_model: v })} />
          {visionBad ? <Warn>{t(visionBad)}</Warn> : blind ? <Warn>{t("vision_model_no_vision")}</Warn> : null}
        </Row>
        <Row tight label={t("fallback_model")} desc={t("fallback_model_desc")}>
          <Toggle checked={!!s.cloud_fallback} label={t("fallback_model")} onChange={(v) => st.updateSettings({ cloud_fallback: v })} />
        </Row>
        {s.cloud_fallback && (
          <div className="px-4 py-3.5 @md:px-5">
            <ModelSelect value={s.fallback_model} allowEmpty noAgents without={[active]} onChange={(v) => st.updateSettings({ fallback_model: v })} />
            {!s.fallback_model ? <Warn>{t("fallback_pick")}</Warn> : backupBad ? <Warn>{t(backupBad)}</Warn>
              : s.fallback_model === active ? <Warn>{t("fallback_same")}</Warn> : null}
          </div>
        )}
      </Card>
      <ModelProfiles active={active} />
      <Card><Advanced title={t("ms_title")} desc={t("ms_desc")}><ModelStats /></Advanced></Card>
    </div>
  );
}

// Settings of one model: how much it thinks, and what its provider reports wrongly. "Auto" keeps the provider's own.
const PROFILE_KEYS = ["thinking", "vision", "streaming", "tools"];

function ModelProfiles({ active }) {
  const t = useT();
  const profiles = useStore((x) => x.settings?.model_profiles) || NO_CONF;
  const [picked, setPicked] = useState(""); // empty: the active model, also after it changes
  const [busy, setBusy] = useState(false);
  const model = picked || active;
  const p = profiles[model] || NO_CONF;
  const caps = useStore((x) => x.modelCaps(model));
  const agent = useStore((x) => !!x.models[model.split(":")[0]]?.subscription);
  // The change shows at once; the next one starts from it, not from what the server last said
  const save = async (next) => {
    const st = useStore.getState();
    const clean = Object.fromEntries(Object.entries(next).filter(([, v]) => v != null && v !== "" && v !== "auto"));
    useStore.setState((x) => ({ settings: { ...x.settings, model_profiles: { ...x.settings.model_profiles, [model]: clean } } }));
    setBusy(true);
    try {
      await st.persist(() => api.put("/api/models/profile", { model, ...Object.fromEntries(PROFILE_KEYS.map((k) => [k, clean[k] || "auto"])),
        temperature: clean.temperature ?? null, max_tokens: clean.max_tokens ?? null, effort: clean.effort || null }));
      await st.loadProviderModels(model.split(":")[0]);
      if (model === st.currentModel()) st.loadContext();
    } catch { await st.refreshSettings().catch(() => {}); } finally { setBusy(false); }
  };
  const set = (patch) => save({ ...(useStore.getState().settings?.model_profiles?.[model] || {}), ...patch });
  const auto = { id: "auto", label: t("prof_auto") };
  const onOff = [auto, { id: "on", label: t("prof_on") }, { id: "off", label: t("prof_off") }];
  // One control for thinking: off, the model's own levels, or plain on when it has none
  const levels = (caps?.efforts || []).filter((l) => l !== "off" && l !== "on");
  const think = p.thinking === "off" || p.effort === "off" ? "off" : levels.includes(p.effort) ? p.effort
    : p.thinking === "on" || p.effort === "on" ? "on" : "auto";
  const thinkOptions = [auto, ...(agent ? [] : [{ id: "off", label: t("prof_off") }]),
    ...(levels.length && think !== "on" ? [] : agent ? [] : [{ id: "on", label: t("prof_on") }]),
    ...levels.map((l) => ({ id: l, label: t(`effort_${l}`) }))];
  const setThink = (v) => set(levels.includes(v) ? { thinking: null, effort: v } : { thinking: v, effort: null });
  const others = Object.keys(profiles).filter((m) => m !== model && Object.keys(profiles[m] || {}).length);
  const own = Object.keys(p).length > 0;
  return (
    <Card title={t("model_profiles")} desc={t("model_profiles_desc")}
      action={busy ? <Loader2 size={15} className="animate-spin text-accent" />
        : own ? <Button className="!px-2.5 !py-1 text-xs" onClick={() => save({})}><RotateCcw size={13} />{t("prof_reset")}</Button> : null}>
      <div className="space-y-2.5 px-4 py-4 @md:px-5">
        <ModelSelect value={model} onChange={setPicked} />
        {others.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5 text-xs text-muted">
            <span>{t("prof_saved")}:</span>
            {others.map((m) => <button key={m} onClick={() => setPicked(m)} title={m} className="max-w-full truncate rounded-lg bg-hover px-2 py-0.5 hover:text-fg">{m.split(":").slice(1).join(":")}</button>)}
          </div>
        )}
      </div>
      {model && thinkOptions.length > 1 && <Row stack label={t("prof_thinking")} desc={t("prof_thinking_desc")}><Segmented value={think} options={thinkOptions} onChange={setThink} /></Row>}
      {model && !agent && (
        <Advanced key={model}>
          <Row label={t("prof_temperature")} desc={t("prof_temperature_desc")}>
            <RangeField value={p.temperature} min={0} max={2} step={0.05} auto={t("prof_auto")} autoAt={0.7} format={(v) => v.toFixed(2)}
              onCommit={(v) => set({ temperature: v })} />
          </Row>
          <Row label={t("prof_max_tokens")} desc={t("prof_max_tokens_desc")}>
            <RangeField value={p.max_tokens} min={256} max={Math.max(8192, Math.min(1000000, caps?.context || 131072))} log auto={t("prof_auto")}
              autoAt={4096} format={formatTokens} onCommit={(v) => set({ max_tokens: v })} />
          </Row>
          <Row label={t("prof_vision")} desc={t("prof_vision_desc")}><Segmented value={p.vision || "auto"} options={onOff} onChange={(v) => set({ vision: v })} /></Row>
          <Row label={t("prof_tools")} desc={t("prof_tools_desc")}>
            <Segmented value={p.tools || "auto"} onChange={(v) => set({ tools: v })}
              options={[auto, { id: "native", label: t("prof_native") }, { id: "tags", label: t("prof_tags") }]} />
          </Row>
          <Row label={t("prof_streaming")} desc={t("prof_streaming_desc")}><Segmented value={p.streaming || "auto"} options={onOff} onChange={(v) => set({ streaming: v })} /></Row>
        </Advanced>
      )}
    </Card>
  );
}

// Measured per-model record (tasks, failures, first-token wait, turn time, prompt reading speed).
const fmtMs = (v) => (v == null ? "–" : v >= 10000 ? `${Math.round(v / 1000)} s` : v >= 1000 ? `${(v / 1000).toFixed(1)} s` : `${Math.round(v)} ms`);
const fmtTps = (v) => (v >= 100 ? Math.round(v) : v.toFixed(1));
function ModelStats() {
  const t = useT();
  const [data, setData] = useState(null);
  const load = () => api.get("/api/models/stats").then((r) => setData(r.models || {})).catch(() => setData({}));
  const tick = useListTick("models");
  useEffect(() => { load(); }, [tick]);
  const rows = Object.entries(data || {}).sort((a, b) => (b[1].tasks || 0) - (a[1].tasks || 0));
  const reset = async () => {
    const st = useStore.getState();
    if (!(await st.confirm({ title: t("ms_reset"), message: t("ms_reset_confirm"), confirmLabel: t("ms_reset"), danger: true }))) return;
    await api.del("/api/models/stats").catch((e) => st.notify(e.message, "error"));
    load();
  };
  const pctCls = (p, warn, bad) => (p >= bad ? "text-danger" : p >= warn ? "text-warn" : "text-ok");
  // The columns once, for the table and the phone cards alike.
  const cols = [
    { key: "tasks", label: t("ms_tasks"), value: (v) => v.tasks || 0 },
    { key: "grade", label: t("ms_grade"), hint: t("ms_grade_hint"), value: (v) => (v.tasks ? v.grade : "–"), cls: (v) => (v.tasks ? gradeCls(v.grade) : "") },
    { key: "fail", label: t("ms_fail"), value: (v) => (v.tasks ? t("ms_pct", { n: v.fail_pct }) : "–"), cls: (v) => pctCls(v.fail_pct, 15, 40) },
    { key: "partial", label: t("ms_partial"), hint: t("ms_partial_hint"), value: (v) => (v.tasks ? t("ms_pct", { n: v.partial_pct || 0 }) : "–"),
      cls: (v) => (v.partial_pct ? pctCls(v.partial_pct, 15, 40) : "text-subtle") },
    { key: "median", label: t("ms_median"), hint: t("ms_median_hint"), value: (v) => fmtMs(v.median_ms) },
    { key: "tokok", label: t("ms_tok_ok"), hint: t("ms_tok_ok_hint"), value: (v) => (v.tokens_per_verified ? formatTokens(v.tokens_per_verified) : "–") },
    { key: "stages", label: t("ms_stages"), hint: t("ms_stages_hint"), value: (v) => ["new", "repair", "verify"].map((k) => {
      const g = v.stages?.[k]; return g?.n ? `${g.ok}/${g.n}` : "–"; }).join(" · ") },
    { key: "first", label: t("ms_first"), value: (v) => fmtMs(v.first_ms) },
    { key: "turn", label: t("ms_turn"), value: (v) => fmtMs(v.turn_ms) },
    { key: "read", label: t("ms_read"), hint: t("ms_read_hint"), value: (v) => fmtMs(v.read_ms_per_1k) },
    { key: "tps", label: t("ms_speed"), hint: t("ms_speed_hint"), value: (v) => (v.tps ? `${fmtTps(v.tps)} ${t("ms_tps_unit")}` : "–") },
  ];
  return (
    <div>
      {rows.length > 0 && <div className="flex justify-end gap-1 px-4 pt-2 @md:px-5">
        <button onClick={load} title={t("refresh")} className="rounded-lg p-1.5 text-muted hover:bg-hover"><RefreshCw size={15} /></button>
        <button onClick={reset} title={t("ms_reset")} className="rounded-lg p-1.5 text-muted hover:bg-hover hover:text-danger"><Trash2 size={15} /></button>
      </div>}
      {!data ? <div className="grid h-20 place-items-center"><Loader2 size={16} className="animate-spin text-accent" /></div>
        : rows.length === 0 ? <div className="px-5 py-6 text-center text-[13px] text-muted">{t("ms_empty")}</div> : (<>
        {/* Wide screens: one table. Phones (< 640 px): one card per model, the full name on top (U6). */}
        <div className="hidden overflow-x-auto px-5 py-3 sm:block">
          <table className="w-full text-[12.5px]">
            <thead><tr className="text-start text-subtle">
              <th className="py-1.5 pe-3 text-start font-medium">{t("ms_model")}</th>
              {cols.map((c) => <th key={c.key} className="whitespace-nowrap px-2 text-start font-medium" title={c.hint}>{c.label}</th>)}
            </tr></thead>
            <tbody>{rows.map(([m, v]) => (
              <tr key={m} className="border-t border-line" title={v.last_error ? `${t("ms_last_error")}: ${v.last_error}` : ""}>
                <td className="max-w-[320px] py-1.5 pe-3"><div className="truncate font-mono text-[12px]" title={m}>{m}</div><KindGrades kinds={v.kinds} /></td>
                {cols.map((c) => <td key={c.key} className={`whitespace-nowrap px-2 tabular-nums ${c.cls?.(v) || ""}`}>{c.value(v)}</td>)}
              </tr>
            ))}</tbody>
          </table>
        </div>
        <ul className="grid gap-2 px-4 py-3 sm:hidden">
          {rows.map(([m, v]) => (
            <li key={m} className="rounded-xl border border-line bg-panel/60 px-3 py-2">
              <div className="break-all font-mono text-[12px] text-fg">{m}</div>
              <KindGrades kinds={v.kinds} />
              <dl className="mt-1.5 grid grid-cols-3 gap-x-2 gap-y-1 text-[11.5px]">
                {cols.map((c) => (
                  <div key={c.key} className="min-w-0">
                    <dt className="truncate text-subtle">{c.label}</dt>
                    <dd className={`tabular-nums ${c.cls?.(v) || ""}`}>{c.value(v)}</dd>
                  </div>
                ))}
              </dl>
              {v.last_error && <div className="mt-1.5 break-words text-[11px] text-danger/80">{t("ms_last_error")}: {v.last_error}</div>}
            </li>
          ))}
        </ul>
      </>)}
    </div>
  );
}
