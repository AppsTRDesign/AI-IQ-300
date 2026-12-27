import { Check, RotateCcw, Server } from "lucide-react";
import { useStore, useT } from "../../lib/store";
import { formatTokens } from "../../lib/fileTypes";
import { Button, Toggle } from "../ui";
import RangeField from "../RangeField";
import { Advanced, Card, Page, Row, Segmented, SliderRow } from "./parts";

// Settings page: Agent and security. The permission mode, what a task may use, and (closed) the fine limits.

// The fine limits as they ship (backend config.DEFAULT_SETTINGS.agent): shown until one is changed, and what "back to
// defaults" writes.
const FINE = {
  max_tool_calls: 400, server_ttl_minutes: 0, approval_minutes: 120, max_debug_attempts: 3, unlimited_debug: false, split_write_chars: 0, prompt_mode: "auto",
  first_token_timeout: 300, stream_timeout: 300, local_stream_timeout: 0, provider_retries: 5,
  probe_first: 45, probe_after: 30, probe_cut: 90, stall_floor: 90, midcall_stall: 150,
};
const DISK_GB = 20; // limits.command_disk_gb as it ships
// The silence limits of a cloud stream, in the order they act: key, lowest, highest, step
const SILENCE = [["probe_first", 10, 600, 5], ["probe_after", 5, 300, 5], ["probe_cut", 10, 600, 10], ["stall_floor", 30, 900, 10],
  ["midcall_stall", 30, 900, 10]];

const Group = ({ children }) => <div className="bg-hover/40 px-4 py-2 text-xs font-semibold text-muted @md:px-5">{children}</div>;

export default function Security() {
  const t = useT();
  const s = useStore((x) => x.settings);
  const st = useStore.getState();
  const save = (p) => st.updateSettings({ agent: p });
  const set = (k) => (v) => save({ [k]: v });
  const a = { ...FINE, ...s.agent };
  const disk = s.limits?.command_disk_gb || DISK_GB;
  const changed = disk !== DISK_GB || Object.keys(FINE).some((k) => (a[k] || 0) !== (FINE[k] || 0));
  return (
    <Page>
      <Card title={t("default_permission")} desc={t("default_permission_desc")}>
        {["ask", "auto", "full"].map((m) => (
          <button key={m} aria-pressed={s.permission_mode === m} onClick={() => st.updateSettings({ permission_mode: m })} className="flex w-full items-start gap-3 px-4 py-3.5 text-start hover:bg-hover @md:px-5">
            <div className="min-w-0 flex-1"><div className="text-[13px] font-medium">{t(`perm_${m}`)}</div><div className="mt-0.5 text-xs text-muted">{t(`perm_${m}_desc`)}</div></div>
            {s.permission_mode === m && <Check size={16} className="mt-0.5 shrink-0 text-accent" />}
          </button>
        ))}
        <Advanced title={t("sec_always")}>
          <p className="px-4 py-3 text-xs leading-relaxed text-muted @md:px-5">{t("security_note")}</p>
          <Row stack label={t("allowed_origins")} desc={t("allowed_origins_desc")}>
            <div className="flex flex-wrap gap-1.5">
              {(s.allowed_origins || []).map((o) => <code key={o} className="rounded bg-hover px-1.5 py-0.5 font-mono text-[11.5px] text-subtle">{o}</code>)}
            </div>
          </Row>
        </Advanced>
      </Card>
<Card title={t("agent_limits")} desc={t("agent_limits_desc")}>
        <SliderRow label={t("max_iterations")} desc={t("max_iterations_desc")} value={a.unlimited_iterations ? 0 : a.max_iterations} min={0} max={300}
          zeroLabel={t("budget_unlimited")} onCommit={(v) => save(v ? { max_iterations: v, unlimited_iterations: false } : { unlimited_iterations: true })} />
        <SliderRow label={t("task_budget_tokens")} desc={t("task_budget_tokens_desc")} value={a.max_task_tokens ?? 5000000} min={0} max={100000000} log
          format={formatTokens} zeroLabel={t("budget_unlimited")} onCommit={set("max_task_tokens")} />
        <SliderRow label={t("task_budget_minutes")} desc={t("task_budget_minutes_desc")} value={a.max_task_minutes ?? 0} min={0} max={1440} log
          unit={t("unit_m")} zeroLabel={t("budget_unlimited")} onCommit={set("max_task_minutes")} />
        <SliderRow label={t("command_timeout")} desc={t("command_timeout_desc")} value={a.command_timeout} min={10} max={3600} step={10} unit={t("unit_s")} onCommit={set("command_timeout")} />
        <Row tight label={t("auto_resume")} desc={t("auto_resume_desc")}>
          <Toggle checked={a.auto_resume === true} label={t("auto_resume")} onChange={set("auto_resume")} />
        </Row>
        <Row tight label={t("parallel_tools")} desc={t("parallel_tools_desc")}>
          <Toggle checked={a.parallel_tools !== false} label={t("parallel_tools")} onChange={set("parallel_tools")} />
        </Row>
        <Row tight label={t("guard_card")} desc={t("sec_guard_desc")}>
          <Button className="!px-2.5 !py-1 text-xs" onClick={() => useStore.setState({ settingsTab: "providers" })}><Server size={13} />{t("providers")}</Button>
        </Row>
      </Card>

      <Card>
        <Advanced desc={t("sec_fine_desc")}>
          <Group>{t("sec_task")}</Group>
          <SliderRow label={t("task_budget_calls")} desc={t("task_budget_calls_desc")} value={a.max_tool_calls} min={0} max={5000} log
            zeroLabel={t("budget_unlimited")} onCommit={set("max_tool_calls")} />
          {/* "Unlimited debugging" was this same limit at 6: nothing ever stopped a task for its errors, so it is one slider now */}
          <SliderRow label={t("max_debug")} desc={t("max_debug_desc")} value={a.unlimited_debug ? 6 : Math.min(10, Math.max(2, a.max_debug_attempts || 3))} min={2} max={10}
            onCommit={(v) => save({ max_debug_attempts: v, unlimited_debug: false })} />
          <SliderRow label={t("approval_minutes")} desc={t("approval_minutes_desc")} value={a.approval_minutes} min={0} max={1440} step={5} unit={t("unit_m")} zeroLabel={t("budget_unlimited")}
            onCommit={set("approval_minutes")} />
          <SliderRow label={t("command_disk")} desc={t("command_disk_desc")} value={disk} min={1} max={500} log unit="GB"
            onCommit={(v) => st.updateSettings({ limits: { command_disk_gb: v } })} />
          <SliderRow label={t("server_ttl")} desc={t("server_ttl_desc")} value={a.server_ttl_minutes} min={0} max={120} unit={t("unit_m")} zeroLabel={t("vs_off")}
            onCommit={set("server_ttl_minutes")} />
          <Row label={t("split_write")} desc={t("split_write_desc")}>
            <RangeField value={a.split_write_chars ? +a.split_write_chars : null} min={10000} max={500000} step={5000}
              auto={t("split_write_off")} autoAt={0} onCommit={(v) => save({ split_write_chars: v || 0 })} />
          </Row>
          <Row label={t("prompt_mode")} desc={t("prompt_mode_desc")}>
            <Segmented value={a.prompt_mode || "auto"} onChange={set("prompt_mode")}
              options={[{ id: "auto", label: t("prompt_auto") }, { id: "lean", label: t("prompt_lean") }, { id: "full", label: t("prompt_full") }]} />
          </Row>

          <Group>{t("model_connection")}</Group>
          <SliderRow label={t("first_token_timeout")} desc={t("first_token_timeout_desc")} value={a.first_token_timeout} min={30} max={3600} step={10} unit={t("unit_s")}
            onCommit={set("first_token_timeout")} />
          <SliderRow label={t("stream_timeout")} desc={t("stream_timeout_desc")} value={a.stream_timeout} min={30} max={1800} step={10} unit={t("unit_s")}
            onCommit={set("stream_timeout")} />
          <SliderRow label={t("local_stream_timeout")} desc={t("local_stream_timeout_desc")} value={a.local_stream_timeout} min={0} max={3600} step={30}
            zeroLabel="∞" unit={t("unit_s")} onCommit={set("local_stream_timeout")} />
          <SliderRow label={t("provider_retries")} desc={t("provider_retries_desc")} value={a.provider_retries} min={1} max={10}
            onCommit={set("provider_retries")} />

          <Group>{t("watchdogs")}</Group>
          {SILENCE.map(([k, min, max, step]) => (
            <SliderRow key={k} label={t(k)} desc={t(`${k}_desc`)} value={a[k]} min={min} max={max} step={step} unit={t("unit_s")} onCommit={set(k)} />
          ))}
          <div className="flex justify-end px-4 py-3 @md:px-5">
            <Button className="!px-2.5 !py-1 text-xs" disabled={!changed} onClick={() => st.updateSettings({ agent: FINE, limits: { command_disk_gb: DISK_GB } })}><RotateCcw size={13} />{t("sec_defaults")}</Button>
          </div>
        </Advanced>
      </Card>
    </Page>
  );
}
