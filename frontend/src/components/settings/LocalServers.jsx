import { dec } from "../../lib/num";
import { Paged } from "../Pager";
import { useEffect, useRef, useState } from "react";
import { AlertTriangle, Check, ChevronDown, FlaskConical, Gauge, HardDrive, Info, Loader2, Play, Plus, Power, RefreshCw, Save, X } from "lucide-react";
import { useStore, useT } from "../../lib/store";
import { api } from "../../lib/api";
import { formatPercent, formatTokens } from "../../lib/fileTypes";
import { Button, Toggle, inputCls } from "../ui";
import RangeField from "../RangeField";
import { Advanced, Row, Segmented, useDraft } from "./parts";

// Settings > Providers: the local programs (Ollama, LM Studio, llama.cpp, Colibri), their shared model pool and the
// memory guard. Every program's card has the same order: how it is now, its models, then one closed "Advanced".
// The switch in the card's row starts and stops the program; the button here only starts it again.

const Spin = ({ size = 13 }) => <Loader2 size={size} className="animate-spin" />;
const Loading = () => { const t = useT(); return <div className="flex items-center gap-2 text-xs text-muted"><Spin />{t("loading")}</div>; };
const Small = ({ busy, icon: Icon, children, ...p }) => (
  <Button {...p} className="!px-2.5 !py-1 text-xs">{busy ? <Spin /> : <Icon size={13} />}{children}</Button>
);
const Note = ({ tone = "warn", icon: Icon = AlertTriangle, children }) => (
  <div className={`flex items-start gap-1.5 rounded-lg px-2.5 py-1.5 text-[11.5px] leading-snug ${tone === "warn" ? "bg-warn/10 text-warn" : tone === "ok" ? "bg-ok/10 text-ok" : "bg-hover text-muted"}`}>
    <Icon size={12} className="mt-0.5 shrink-0" /><span className="min-w-0 [overflow-wrap:anywhere]">{children}</span>
  </div>
);
const Box = ({ children }) => <div className="overflow-hidden rounded-xl border border-line">{children}</div>;
const Bar = ({ icon: Icon = Power, text, children }) => (
  <div className="flex flex-wrap items-center gap-2 rounded-xl border border-line px-3 py-2">
    <Icon size={14} className="shrink-0 text-accent" />
    <span className="min-w-0 flex-1 text-[12.5px] [overflow-wrap:anywhere]">{text}</span>
    {children}
  </div>
);
const Pre = ({ children }) => <pre className="mt-1 max-h-48 overflow-auto whitespace-pre-wrap break-all rounded-lg bg-hover px-2 py-1.5 font-mono text-[10.5px]">{children}</pre>;
const Details = ({ title, children }) => (
  <details className="px-4 py-3 text-xs text-muted @md:px-5"><summary className="cursor-pointer select-none hover:text-fg">{title}</summary>{children}</details>
);
const offText = (rt) => (rt.power ? `rt_${rt.power}` : rt.waits ? "rt_waits" : "rt_stopped");
const saved = (fn) => useStore.getState().persist(fn); // the header of the page follows; a failure is said there and as a message
const bare = (id) => String(id || "").replace(/:latest$/, "");

// Asks again while the panel is open (not in a hidden tab); an answer that comes after a save never undoes it.
function usePoll(url, ms) {
  const [d, setD] = useState(null);
  const turn = useRef(0);
  const set = (v) => { turn.current += 1; setD(v); };
  const load = () => {
    const mine = turn.current;
    return api.get(url).then((v) => mine === turn.current && setD(v)).catch(() => mine === turn.current && setD((x) => x || { error: true }));
  };
  const tick = useStore((s) => s.localTick);
  useEffect(() => { load(); const i = setInterval(() => !document.hidden && load(), ms); return () => clearInterval(i); }, [url, tick]);
  return [d, set, load];
}

export function LocalPanel({ id, cfg, here, models, advanced, reload }) {
  const Panel = cfg.colibri ? ColibriPanel : cfg.kind === "llamacpp" ? LlamaCppPanel : !here ? null : cfg.kind === "ollama" ? OllamaPanel : LmStudioPanel;
  // a server the user runs, or one on another computer: nothing of it is started or set from here
  if (!Panel) return <>{models}<Box><Advanced>{advanced}</Advanced></Box></>;
  return <Panel id={id} cfg={cfg} models={models} advanced={advanced} reload={reload} />;
}

function OllamaPanel({ id, cfg, models, advanced, reload }) {
  const t = useT();
  const st = useStore.getState();
  const [rt, setRt, load] = usePoll(`/api/local/${id}/runtime`, 6000);
  const [busy, setBusy] = useState("");
  const [undo, setUndo] = useState(0); // the parallel slider goes back when its question is answered with no
  if (!rt) return <Loading />;
  if (rt.error) return <>{models}<Box><Advanced>{advanced}</Advanced></Box></>;
  const run = async (what, fn, failed = "save_failed") => {
    setBusy(what);
    try { const r = await fn(); if (r?.kind) setRt(r); return r; }
    catch (e) { st.notify(t(failed), "error", e.message); return null; }
    finally { setBusy(""); }
  };
  const v = rt.vars || {};
  const loaded = rt.loaded || [];
  const set = (k) => async (val) => {
    setBusy("save");
    try { setRt(await saved(() => api.put(`/api/local/${id}/runtime`, { values: { [k]: val ?? "" } }))); } catch { /* said */ }
    setBusy("");
  };
  const auto = { id: "", label: t("prof_auto") };
  const onOff = [auto, { id: "1", label: t("prof_on") }, { id: "0", label: t("prof_off") }];
  // Two measured profiles (2026-12-22): f16 KV in both; Flash Attention on = fastest reading, off = fastest writing.
  const profile = rt.profile_kind || (v.OLLAMA_FLASH_ATTENTION || v.OLLAMA_KV_CACHE_TYPE ? "custom" : "off");
  const setProfile = async (kind) => {
    if (kind === profile || kind === "custom") return;
    if (kind !== "off" && !(await st.confirm({ title: t(`rt_profile_${kind}_title`), message: t("rt_profile_confirm"),
      items: [t(kind === "write" ? "rt_profile_fa_off" : "rt_profile_fa"), t("rt_profile_kv"), t("rt_profile_parallel"), t("rt_profile_keep"), t("rt_profile_threads"), t("rt_profile_ctx")],
      confirmLabel: t("rt_profile_apply") }))) return;
    await run("profile", () => api.post(`/api/local/${id}/profile?kind=${kind}`), "rt_profile_failed");
  };
  // Prompt reading speed: a few num_batch / num_thread pairs measured by Ollama itself; the fastest is kept.
  const tune = async () => {
    const model = loaded[0]?.name || "";
    if (!model) { st.notify(t("rt_tune_no_model"), "error"); return; }
    if (!(await st.confirm({ title: t("rt_tune_title"), message: t("rt_tune_confirm", { model }), confirmLabel: t("rt_tune_button") }))) return;
    const r = await run("tune", () => api.post(`/api/local/${id}/tune`, { model }), "rt_tune_failed");
    if (r?.ok) st.notify(t("rt_tune_done", { tps: r.best.tokens_per_s, b: r.best.num_batch, th: r.best.num_thread }), "ok");
    else if (r) st.notify(t("rt_tune_failed"), "error");
    load();
  };
  const restart = async () => {
    const r = await run("restart", () => api.post(`/api/local/${id}/restart`), "rt_restart_failed");
    if (r?.ok) { st.notify(t("rt_restarted", { v: r.version || "" }), "ok"); st.loadProviderModels(id, true); }
    else if (r) st.notify(t("rt_restart_failed"), "error", t(`rt_${r.error}`) !== `rt_${r.error}` ? t(`rt_${r.error}`) : r.error);
    load(); reload?.();
  };
  const parallel = async (n) => {
    // Every slot has its own context memory: a higher value is confirmed with what it costs.
    if (n > 1 && n > (+v.OLLAMA_NUM_PARALLEL || 1) && !(await st.confirm({ title: t("rt_parallel"), message: t("rt_parallel_confirm", { n }), confirmLabel: t("save") }))) { setUndo(undo + 1); return; }
    set("OLLAMA_NUM_PARALLEL")(n);
  };
  const cmds = Object.entries(v).filter(([k, val]) => val && k !== "OLLAMA_CONTEXT_LENGTH")
    .map(([k, val]) => (rt.platform === "win32" ? `setx ${k} ${val}` : `export ${k}=${val}`));
  return (
    <>
      {(cfg.enabled || rt.running || rt.power || !rt.installed) && <Bar text={<>
        {rt.running && !rt.power ? t("rt_running", { v: rt.version || "?" }) : t(rt.installed ? offText(rt) : "rt_not_installed")}
        {loaded.map((m) => {
          const gpu = m.size ? Math.round((m.vram / m.size) * 100) : 0;
          return <span key={m.name} title={t("rt_vram_hint")} className="ms-2 inline-block rounded-md bg-hover px-1.5 py-px font-mono text-[11px]">{bare(m.name)} · {gpu ? `GPU ${formatPercent(gpu)}` : "CPU"}</span>;
        })}</>}>
        {rt.installed && cfg.enabled && <Small busy={busy === "restart"} icon={Power} variant={rt.pending?.length ? "primary" : undefined} disabled={!!busy || !!rt.power} onClick={restart}>{t(rt.running ? "rt_restart" : "rt_start")}</Small>}
      </Bar>}
      {rt.running && !cfg.enabled && !rt.power && <Note tone="info" icon={Info}>{t("prov_outside")}</Note>}
      {rt.power_error && cfg.enabled && !rt.running && <Note>{t("rt_restart_failed")}: {t(`rt_${rt.power_error}`) !== `rt_${rt.power_error}` ? t(`rt_${rt.power_error}`) : rt.power_error}</Note>}
      {rt.pending?.length > 0 && rt.running && <Note>{t("rt_pending", { n: rt.pending.length })}</Note>}
      {rt.disk === "HDD" && <Note>{t("rt_disk_hdd", { path: rt.models_dir || "" })}</Note>}
      {models}
      <Box>
        <div className="divide-y divide-line">
          <Row label={t("rt_profile")} desc={t("rt_profile_hint")}>
            <Segmented value={profile} onChange={setProfile} options={[{ id: "off", label: t("prof_auto") }, { id: "read", label: t("rt_profile_read") }, { id: "write", label: t("rt_profile_write") },
              ...(profile === "custom" ? [{ id: "custom", label: t("prov_preset_custom") }] : [])]} />
          </Row>
          <Row label={t("rt_keep_alive")} desc={t("rt_keep_alive_desc")}>
            <Segmented value={v.OLLAMA_KEEP_ALIVE || ""} onChange={set("OLLAMA_KEEP_ALIVE")}
              options={[auto, { id: "10m", label: t("rt_min", { n: 10 }) }, { id: "30m", label: t("rt_min", { n: 30 }) }, { id: "1h", label: t("rt_hour", { n: 1 }) }, { id: "-1", label: t("rt_keep_forever") }]} />
          </Row>
          <Advanced>
            <Row label={t("rt_vulkan")} desc={t("rt_vulkan_desc")}><Segmented value={v.OLLAMA_VULKAN || ""} onChange={set("OLLAMA_VULKAN")} options={onOff} /></Row>
            {v.OLLAMA_VULKAN !== "0" && (
              <Row label={t("rt_vk_f16")} desc={t("rt_vk_f16_desc")}>
                <Segmented value={v.GGML_VK_DISABLE_F16 || ""} onChange={set("GGML_VK_DISABLE_F16")} options={[auto, { id: "1", label: t("rt_f16_off") }]} />
              </Row>
            )}
            <Row label={t("rt_flash")} desc={t("rt_flash_desc")}><Segmented value={v.OLLAMA_FLASH_ATTENTION || ""} onChange={set("OLLAMA_FLASH_ATTENTION")} options={onOff} /></Row>
            <Row label={t("rt_kv")} desc={t("rt_kv_desc")}>
              <Segmented value={v.OLLAMA_KV_CACHE_TYPE || ""} onChange={set("OLLAMA_KV_CACHE_TYPE")}
                options={[auto, { id: "f16", label: t("rt_kv_f16") }, { id: "q8_0", label: t("rt_kv_q8") }, { id: "q4_0", label: t("rt_kv_q4") }]} />
              {v.OLLAMA_KV_CACHE_TYPE && v.OLLAMA_KV_CACHE_TYPE !== "f16" && v.OLLAMA_FLASH_ATTENTION === "0" && <div className="mt-1.5"><Note>{t("rt_kv_needs_fa")}</Note></div>}
            </Row>
            <Row label={t("rt_parallel")} desc={t("rt_parallel_desc")}>
              <RangeField key={undo} value={v.OLLAMA_NUM_PARALLEL ? +v.OLLAMA_NUM_PARALLEL : null} min={1} max={16} auto={t("rt_parallel_default")} autoAt={1} onCommit={parallel} />
              {+v.OLLAMA_NUM_PARALLEL > 1 && <div className="mt-1.5"><Note>{t("rt_parallel_warn", { n: v.OLLAMA_NUM_PARALLEL })}</Note></div>}
            </Row>
            <Row label={t("rt_max_loaded")} desc={t("rt_max_loaded_desc")}>
              <RangeField value={v.OLLAMA_MAX_LOADED_MODELS ? +v.OLLAMA_MAX_LOADED_MODELS : null} min={1} max={8} auto={t("prof_auto")} autoAt={3} onCommit={set("OLLAMA_MAX_LOADED_MODELS")} />
            </Row>
            <Row tight label={t("rt_tune")} desc={rt.tuned ? t("rt_tuned", { tps: rt.tuned.prefill_tps ?? "?", b: rt.tuned.num_batch, th: rt.tuned.num_thread }) : t("rt_tune_desc")}>
              <div className="flex flex-wrap justify-end gap-2">
                <Small busy={busy === "tune"} icon={Gauge} disabled={!!busy || !rt.running} onClick={tune}>{t("rt_tune_button")}</Small>
                {rt.tuned && <Small busy={busy === "untune"} icon={X} disabled={!!busy} onClick={() => run("untune", () => api.del(`/api/local/${id}/tune`))}>{t("rt_tune_reset")}</Small>}
              </div>
            </Row>
            {cmds.length > 0 && <Details title={t("rt_commands")}><Pre>{cmds.join("\n")}</Pre></Details>}
            {advanced}
          </Advanced>
        </div>
      </Box>
    </>
  );
}

function LmStudioPanel({ id, cfg, models, advanced, reload }) {
  const t = useT();
  const st = useStore.getState();
  const [rt, setRt, load] = usePoll(`/api/local/${id}/runtime`, 6000);
  const [busy, setBusy] = useState("");
  if (!rt) return <Loading />;
  if (rt.error) return <>{models}<Box><Advanced>{advanced}</Advanced></Box></>;
  const r = rt.runtime || {};
  const set = (k) => async (v) => {
    setBusy("save");
    try { setRt(await saved(() => api.put(`/api/local/${id}/runtime`, { values: { ...r, [k]: v ?? "" } }))); } catch { /* said */ }
    setBusy("");
  };
  const restart = async () => {
    setBusy("start");
    const out = await api.post(`/api/local/${id}/restart`).catch((e) => ({ ok: false, error: e.message }));
    setBusy("");
    if (out.ok) st.loadProviderModels(id, true);
    else st.notify(t("rt_lms_start_failed"), "error", out.error);
    load(); reload?.();
  };
  const auto = { id: "", label: t("prof_auto") };
  const onOff = [auto, { id: "on", label: t("prof_on") }, { id: "off", label: t("prof_off") }];
  return (
    <>
      {(cfg.enabled || rt.running || rt.power) && <Bar text={t(rt.running && !rt.power ? "colibri_health_ready" : offText(rt))}>
        {rt.lms && cfg.enabled && <Small busy={busy === "start"} icon={Power} disabled={!!busy || !!rt.power} onClick={restart}>{t(rt.running ? "rt_restart" : "rt_start")}</Small>}
      </Bar>}
      {rt.running && !cfg.enabled && !rt.power && <Note tone="info" icon={Info}>{t("prov_outside")}</Note>}
      {rt.power_error && cfg.enabled && !rt.running && <Note>{t("rt_lms_start_failed")}: {rt.power_error}</Note>}
      {models}
      <Box>
        <Advanced desc={t("rt_lms_desc")}>
          <Row label={t("rt_gpu_offload")} desc={t("rt_gpu_offload_desc")}>
            <Segmented value={r.gpu || ""} onChange={set("gpu")} options={[auto, { id: "max", label: t("rt_full") }, { id: "0.75", label: "75%" }, { id: "0.5", label: "50%" }, { id: "0.25", label: "25%" }, { id: "off", label: t("prof_off") }]} />
          </Row>
          <Row label={t("rt_ttl")} desc={t("rt_ttl_desc")}>
            <RangeField value={r.ttl} min={60} max={86400} log auto={t("prof_auto")} autoAt={3600} unit="s" onCommit={set("ttl")} />
          </Row>
          <Row label={t("rt_flash")} desc={t("rt_flash_desc")}><Segmented value={r.flash_attention || ""} onChange={set("flash_attention")} options={onOff} /></Row>
          <Row label={t("rt_kv_gpu")} desc={t("rt_kv_gpu_desc")}>
            <Segmented value={r.offload_kv || ""} onChange={set("offload_kv")} options={[auto, { id: "on", label: "GPU" }, { id: "off", label: "RAM" }]} />
          </Row>
          <Row label={t("rt_batch")} desc={t("rt_batch_desc")}>
            <RangeField value={r.eval_batch} min={32} max={8192} log auto={t("prof_auto")} autoAt={512} onCommit={set("eval_batch")} />
          </Row>
          {(r.gpu || r.ttl) && (!rt.lms || r.flash_attention || r.offload_kv || r.eval_batch) && (
            <div className="px-4 py-3 @md:px-5"><Note>{t(rt.lms ? "rt_lms_one_way" : "rt_lms_missing")}</Note></div>
          )}
          {advanced}
        </Advanced>
      </Box>
    </>
  );
}

// llama.cpp: the app starts llama-server itself at the first request; each chat's KV cache is kept on disk
function LlamaCppPanel({ id, models, advanced, reload }) {
  const t = useT();
  const st = useStore.getState();
  const [s, setS, load] = usePoll("/api/llamacpp", 5000);
  const [busy, setBusy] = useState("");
  if (!s) return <Loading />;
  if (s.error) return <>{models}<Box><Advanced>{advanced}</Advanced></Box></>;
  const restart = async () => {
    setBusy("restart");
    const out = await api.post(`/api/local/${id}/restart`).catch((e) => ({ ok: false, error: e.message }));
    if (!out.ok) st.notify(t("rt_server_failed", { name: "llama.cpp" }), "error", out.error);
    await load(); reload?.();
    setBusy("");
  };
  const install = async () => {
    setBusy("install");
    st.notify(t("llamacpp_installing"), "ok");
    try { setS(await api.post("/api/llamacpp/install")); st.loadProviderModels(id, true); reload?.(); }
    catch (e) { st.notify(t("llamacpp_install_failed"), "error", e.message); }
    setBusy("");
  };
  return (
    <>
      <Bar text={!s.installed ? t("llamacpp_not_installed") : s.running ? t("llamacpp_running", { m: bare(s.model), ctx: formatTokens(s.ctx) }) : t("colibri_health_idle")}>
        {!s.installed && <Small busy={busy === "install"} icon={Plus} variant="primary" disabled={!!busy} onClick={install}>{t("llamacpp_install")}</Small>}
        {s.running && <Small busy={busy === "restart"} icon={Power} disabled={!!busy} onClick={restart}>{t("rt_restart")}</Small>}
      </Bar>
      {models}
      <Box>
        <Advanced>
          {s.installed && (
            <Row label={t("llamacpp_build", { b: s.build || "?" })}>
              <Small busy={busy === "install"} icon={RefreshCw} disabled={!!busy} onClick={install}>{t("llamacpp_update")}</Small>
            </Row>
          )}
          <Row label={t("llamacpp_kv", { n: s.kv_files, gb: s.kv_gb })} desc={t("llamacpp_kv_desc")}>
            <span className="break-all font-mono text-[10.5px] text-subtle">{s.kv_dir}</span>
          </Row>
          {advanced}
        </Advanced>
      </Box>
    </>
  );
}

// Colibri: its `coli serve` OpenAI-compatible server, started with the model picked in the list
function ColibriPanel({ id, cfg, models, advanced, reload }) {
  const t = useT();
  const st = useStore.getState();
  const [s, setS] = useState(null);
  const [form, setForm] = useState(null);
  const [busy, setBusy] = useState("");
  const seen = useRef("");
  const load = () => api.get("/api/colibri").then((r) => {
    setS(r);
    // a model picked in the model list starts here too: the form follows it (what the user is typing stays)
    const now = JSON.stringify(r.config);
    setForm((f) => (!f || (now !== seen.current && JSON.stringify(f) === seen.current) ? r.config : f));
    seen.current = now;
  }).catch(() => setS((x) => x || { error: true }));
  const tick = useStore((x) => x.localTick);
  useEffect(() => { load(); const i = setInterval(() => !document.hidden && load(), 5000); return () => clearInterval(i); }, [tick]);
  if (!s) return <Loading />;
  if (s.error || !form) return <>{models}<Box><Advanced>{advanced}</Advanced></Box></>;
  const errText = (e) => (t(e) !== e ? t(e) : e);
  const dirty = JSON.stringify(form) !== JSON.stringify(s.config);
  const put = async () => {
    const r = await api.put("/api/colibri", form);
    setS(r); setForm(r.config); seen.current = JSON.stringify(r.config);
  };
  const save = async () => {
    setBusy("save");
    try { await saved(put); st.notify(t("saved"), "ok"); st.loadProviderModels(id, true); } catch { /* said */ }
    setBusy("");
  };
  const act = async (what) => {
    setBusy(what);
    try {
      if (what !== "stop" && dirty) await put(); // it starts with what the form shows, not with what was saved before
      if (what === "restart") {
        const out = await api.post(`/api/local/${id}/restart`);
        if (!out.ok) st.notify(t("colibri_start_failed"), "error", out.detail || errText(out.error));
      } else {
        await api.post(`/api/colibri/${what}`);
        if (what === "start") st.notify(t("colibri_starting"), "ok");
      }
    } catch (e) { st.notify(t("colibri_start_failed"), "error", e.code === "colibri_start_failed" ? e.detail : errText(e.code || e.message)); }
    await load(); reload?.();
    setBusy("");
  };
  const field = (k, label, ph, num) => (
    <label className="flex min-w-0 flex-col gap-1 text-[11.5px] text-muted">{label}
      <input className={inputCls + " font-mono text-xs"} value={num && !Number(form[k]) ? "" : (form[k] ?? "")} placeholder={ph} inputMode={num ? "numeric" : undefined}
        onChange={(e) => setForm({ ...form, [k]: num ? e.target.value.replace(/\D/g, "") : e.target.value })} />
    </label>
  );
  const idle = s.health === "down" && s.launcher;
  return (
    <>
      <Bar text={<>{t(idle ? "colibri_health_idle" : `colibri_health_${s.health}`)}
        {(s.process || idle) && s.config.model_dir && <span className="ms-2 rounded-md bg-hover px-1.5 py-px font-mono text-[11px]">{bare(s.serving || s.config.model_id)}</span>}</>}>
        {s.process && <Small busy={busy === "restart"} icon={RefreshCw} disabled={!!busy} onClick={() => act("restart")}>{t("rt_restart")}</Small>}
        {s.process ? <Small busy={busy === "stop"} icon={Power} disabled={!!busy} onClick={() => act("stop")}>{t("colibri_stop")}</Small>
          : cfg.enabled && s.launcher && form.model_dir && s.health !== "ready" && (
            <Small busy={busy === "start"} icon={Play} disabled={!!busy} onClick={() => act("start")}>{t("colibri_start")}</Small>)}
      </Bar>
      {!s.launcher && form.dir && <Note>{t("colibri_no_launcher")}</Note>}
      {models}
      <Box>
        <Advanced>
          <div className="px-4 py-3.5 @md:px-5">
            <div className="grid gap-2 @xl:grid-cols-2">
              {field("model_dir", t("colibri_model_dir"), "D:\\models\\model.gguf")}
              {field("model_id", t("colibri_model_id"), "colibri")}
              {field("ctx", t("colibri_ctx"), t("prof_auto"), true)}
              {field("max_tokens", t("colibri_max_tokens"), t("prof_auto"), true)}
              {field("ram_gb", t("colibri_ram_gb"), t("prof_auto"), true)}
              {field("kv_slots", t("colibri_kv_slots"), "1", true)}
              {field("port", t("colibri_port"), "8000", true)}
              {field("dir", t("colibri_dir"), t("prof_auto"))}
              {field("python", t("colibri_python"), t("prof_auto"))}
            </div>
            <div className="mt-2.5 flex flex-wrap items-center gap-2">
              <Small busy={busy === "save"} icon={Save} variant={dirty ? "primary" : undefined} disabled={!!busy || !dirty} onClick={save}>{t("save")}</Small>
              {dirty && s.process && <span className="text-[11px] text-warn">{t("colibri_after_restart")}</span>}
            </div>
          </div>
          <Details title={t("colibri_command")}><Pre>{s.command}</Pre></Details>
          {s.log && <Details title={t("colibri_log")}><Pre>{s.log}</Pre></Details>}
          {advanced}
        </Advanced>
      </Box>
    </>
  );
}

// A line of the "Local models" card that opens: icon, name, one short fact, its switch.
function Fold({ icon: Icon, title, fact, checked, onSwitch, disabled, open, setOpen, children }) {
  return (
    <div className="px-4 py-3 sm:px-5">
      <div className="flex items-center gap-3">
        <button type="button" onClick={() => setOpen(!open)} aria-expanded={open} className="flex min-w-0 flex-1 items-center gap-2 text-start">
          <Icon size={14} className="shrink-0 text-accent" />
          <span className="truncate text-[13px] font-semibold">{title}</span>
          {fact && <span className="hidden shrink-0 rounded-md bg-hover px-1.5 py-px text-[10px] text-muted sm:inline">{fact}</span>}
          <ChevronDown size={14} className={`ms-auto shrink-0 text-subtle transition ${open ? "rotate-180" : ""}`} />
        </button>
        <Toggle checked={checked} disabled={disabled} label={title} onChange={onSwitch} />
      </div>
      {open && <div className="fade-in mt-3 grid gap-3 sm:ps-5">{children}</div>}
    </div>
  );
}

// One pool of local model files: who downloaded each model and which local program can use it (llm/localpool.py)
const PROGRAMS = [["ollama", "Ollama"], ["lmstudio", "LM Studio"], ["llamacpp", "llama.cpp"], ["colibri", "Colibri"]];

export function ModelPool({ status }) {
  const t = useT();
  const st = useStore.getState();
  const [open, setOpen] = useState(false);
  const [d, setD] = useState(null);
  const [busy, setBusy] = useState("");
  const [dir, setDir] = useState("");
  const conf = useStore((s) => s.settings?.model_pool); // switched here, in another window or by the model
  const load = () => api.get("/api/local/pool").then(setD).catch(() => setD((x) => x || { error: true }));
  useEffect(() => { load(); if (!open) return; const i = setInterval(() => !document.hidden && load(), 8000); return () => clearInterval(i); }, [open, JSON.stringify(conf)]);
  if (!d) return null;
  if (d.error) return <Row tight label={t("pool_title")} desc={t("pw_unknown")}><Button onClick={load}>{t("rc_retry")}</Button></Row>;
  const gb = (n) => `${dec(n / 2 ** 30, 1)} GB`;
  const save = async (patch) => {
    setBusy("save");
    try { setD(await saved(() => api.put("/api/local/pool", patch))); setDir(""); st.loadModels(true); } catch { /* said */ }
    setBusy("");
  };
  const toOllama = async (m) => {
    if (m.ollama === "other_disk" && !(await st.confirm({ title: t("pool_copy"), message: t("pool_copy_confirm", { model: m.id, gb: gb(m.size) }), confirmLabel: t("pool_copy") }))) return;
    setBusy(m.id);
    try { setD(await api.post("/api/local/pool/ollama", { model: m.id })); st.loadProviderModels("ollama", true); }
    catch (e) { st.notify(t("save_failed"), "error", e.message); }
    setBusy("");
  };
  const src = (s) => ({ ...Object.fromEntries(PROGRAMS), huggingface: "Hugging Face", folder: t("pool_own_folder") }[s] || s);
  const why = (r) => (["family", "other_disk", "removed", "split", "waiting", "off"].includes(r) ? t(`pool_${r}`) : r);
  const programs = PROGRAMS.filter(([k]) => status[k]?.installed !== false); // one that is not installed needs no row of reasons
  return (
    <Fold icon={HardDrive} title={t("pool_title")} fact={t("n_models", { n: d.models.length })} checked={d.enabled} disabled={!!busy}
      onSwitch={(v) => save({ enabled: v })} open={open} setOpen={setOpen}>
      <p className="text-xs leading-snug text-muted">{t("pool_desc")}</p>
      {d.models.length > 0 && (
        <div className="divide-y divide-line rounded-xl border border-line">
          <Paged items={d.models} size={10}>{(m) => {
            const ok = programs.filter(([k]) => !m[k]);
            return (
              <div key={m.id} className="px-3 py-2">
                <div className="flex flex-wrap items-baseline gap-x-2">
                  <span className="min-w-0 break-all font-mono text-[12px] font-medium" title={m.path}>{bare(m.id)}</span>
                  <span className="text-[11px] text-subtle">{gb(m.size)} · {t("pool_from", { name: src(m.source) })}</span>
                </div>
                <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px]">
                  {ok.length > 0 && <span className="inline-flex items-center gap-1 text-ok"><Check size={11} className="shrink-0" />{ok.map(([, n]) => n).join(", ")}</span>}
                  {programs.filter(([k]) => m[k]).map(([k, n]) => <span key={k} className="rounded-md bg-warn/10 px-1.5 py-px text-warn">{n}: {why(m[k])}</span>)}
                  {["other_disk", "removed"].includes(m.ollama) && (
                    <button disabled={!!busy} onClick={() => toOllama(m)} className="inline-flex items-center gap-1 text-accent hover:underline disabled:opacity-50">
                      {busy === m.id && <Spin size={11} />}{t(m.ollama === "removed" ? "pool_add" : "pool_copy")}</button>
                  )}
                </div>
              </div>
            );
          }}</Paged>
        </div>
      )}
      {!d.models.length && <div className="text-xs text-subtle">{t("pool_empty")}</div>}
      <div>
        <div className="mb-1.5 text-xs font-medium">{t("pool_places")}</div>
        <div className="flex flex-wrap gap-1.5">
          {d.places.map((p) => <span key={p.path} className="break-all rounded-lg bg-hover px-2 py-0.5 font-mono text-[10.5px] text-muted">{p.path}</span>)}
          {d.folders.map((p) => (
            <span key={p} className="inline-flex items-center gap-1 break-all rounded-lg bg-hover px-2 py-0.5 font-mono text-[10.5px]">{p}
              <button title={t("delete")} disabled={!!busy} onClick={() => save({ folders: d.folders.filter((x) => x !== p) })} className="text-subtle hover:text-danger"><X size={11} /></button></span>
          ))}
        </div>
        <div className="mt-2 flex gap-2">
          <input className={`${inputCls} font-mono text-xs`} value={dir} onChange={(e) => setDir(e.target.value)} placeholder={t("pool_folder_ph")}
            onKeyDown={(e) => e.key === "Enter" && dir.trim() && !busy && save({ folders: [...d.folders, dir.trim()] })} />
          <Button disabled={!dir.trim() || !!busy} onClick={() => save({ folders: [...d.folders, dir.trim()] })}><Plus size={13} />{t("pool_add_folder")}</Button>
        </div>
      </div>
    </Fold>
  );
}

// The RAM / VRAM guard of local models: what this computer has now, whether the chosen local model fits, its settings.
export function MemoryGuard() {
  const t = useT();
  const st = useStore.getState();
  const g = useStore((s) => s.settings?.local_guard) || {};
  const [open, setOpen] = useState(false);
  const [d, setD] = useState(null);
  const load = () => api.get("/api/system/memory").then(setD).catch(() => setD((x) => x || { error: true }));
  useEffect(() => { load(); if (!open) return; const i = setInterval(() => !document.hidden && load(), 8000); return () => clearInterval(i); }, [open, g.enabled, g.reserve_gb, g.load_check]);
  const on = g.enabled !== false;
  const save = (p) => st.updateSettings({ local_guard: p }).catch(() => {});
  const m = d?.machine || {};
  const md = d?.model;
  const Stat = ({ label, value, hint }) => (
    <div className="min-w-0 rounded-lg bg-hover px-2.5 py-1.5" title={hint}>
      <div className="truncate text-[10.5px] text-subtle">{label}</div>
      <div className="truncate font-mono text-[12.5px] font-medium">{value}</div>
    </div>
  );
  return (
    <Fold icon={Gauge} title={t("guard_card")} fact={m.ram_free_gb != null && t("guard_free", { v: m.ram_free_gb })} checked={on} onSwitch={(v) => save({ enabled: v })} open={open} setOpen={setOpen}>
      <p className="text-xs leading-snug text-muted">{t(on ? "guard_card_desc" : "guard_off_note")}</p>
      {m.ram_total_gb != null && (
        <div className="grid grid-cols-2 gap-1.5 @2xl:grid-cols-4">
          <Stat label={t("guard_ram")} value={`${m.ram_free_gb} / ${m.ram_total_gb} GB`} />
          <Stat label={t("guard_usable")} value={m.usable_gb == null ? "?" : `${dec(Math.max(0, m.usable_gb - (on ? m.reserve_gb || 0 : 0)), 1)} GB`} hint={m.commit_free_gb != null ? t("guard_commit", { v: m.commit_free_gb }) : undefined} />
          <Stat label={t("guard_vram")} value={m.vram_total_gb ? `${m.vram_free_gb ?? "?"} / ${m.vram_total_gb} GB` : t("guard_no_vram")} hint={m.vram_total_gb ? undefined : t("guard_no_vram_sub")} />
          <Stat label={t("guard_cpu")} value={`${m.cores} / ${m.logical}`} hint={t("guard_cores", { c: m.cores, l: m.logical })} />
        </div>
      )}
      {on && md && (
        <Note tone={md.fits ? "ok" : "warn"} icon={md.fits ? Check : AlertTriangle}>
          {t(md.fits ? "guard_model_fits" : g.load_check === "warn" ? "guard_model_short_warn" : "guard_model_short", { model: bare(md.id.split(":").slice(1).join(":")), need: md.need_gb, free: md.free_gb, ctx: formatTokens(md.max_ctx || 0) })}
        </Note>
      )}
      {on && (
        <Box>
          <div className="divide-y divide-line">
            <Row label={t("guard_load_check")} desc={t("guard_load_check_desc")}>
              <Segmented value={g.load_check === "warn" ? "warn" : "block"} onChange={async (v) => {
                if (v === "warn" && !(await st.confirm({ title: t("guard_warn_only"), message: t("guard_warn_confirm"), confirmLabel: t("guard_warn_only"), danger: true }))) return;
                save({ load_check: v });
              }} options={[{ id: "block", label: t("guard_block") }, { id: "warn", label: t("guard_warn_only") }]} />
            </Row>
            <Row label={t("guard_reserve")} desc={t("guard_reserve_desc")}>
              <RangeField value={g.reserve_gb ? +g.reserve_gb : null} min={0.5} max={16} step={0.5} unit=" GB"
                auto={t("guard_reserve_auto", { v: m.reserve_auto_gb ?? "?" })} autoAt={m.reserve_auto_gb || 3}
                onCommit={(v) => save({ reserve_gb: v ?? 0 })} />
            </Row>
            <Row tight label={t("guard_emergency")} desc={t("guard_emergency_desc")}><Toggle checked={!!g.emergency_unload} onChange={(v) => save({ emergency_unload: v })} /></Row>
            <Row tight label={t("guard_spare_core")} desc={t("guard_spare_core_desc")}><Toggle checked={!!g.spare_core} onChange={(v) => save({ spare_core: v })} /></Row>
          </div>
        </Box>
      )}
    </Fold>
  );
}

export const Experimental = ({ kind }) => { const t = useT(); return <Note tone="info" icon={FlaskConical}>{t(kind === "llamacpp" ? "provider_experimental_llamacpp" : "provider_experimental_colibri")}</Note>; };
