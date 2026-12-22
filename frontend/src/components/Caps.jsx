import { Brain, Eye, EyeOff, Wrench, Hourglass, TriangleAlert } from "lucide-react";
import { useT } from "../lib/store";

// Capability badges from the provider's API (tools / vision / thinking). Tool use always works: natively when the
// model supports function calling, otherwise through AI IQ 300's text protocol.
export function CapBadges({ m, size = "md" }) {
  const t = useT();
  if (!m) return null;
  const cls = size === "sm" ? "px-1.5 py-px text-[10px] gap-1" : "px-2 py-1 text-xs gap-1";
  const native = m.native_tools ?? m.tools !== false;
  return (
    <>
      <span title={t(native ? "cap_tools_native_desc" : "cap_tools_text_desc")}
        className={`flex items-center rounded-lg ${cls} ${native ? "bg-ok/10 text-ok" : "bg-hover text-muted"}`}>
        <Wrench size={size === "sm" ? 10 : 12} />{t(native ? "cap_tools_native" : "cap_tools_text")}
      </span>
      {m.vision != null && (
        <span title={t(m.vision ? "cap_vision_desc" : "cap_no_vision_desc")}
          className={`flex items-center rounded-lg ${cls} ${m.vision ? "bg-violet-500/10 text-violet-500" : "bg-hover text-subtle"}`}>
          {m.vision ? <Eye size={size === "sm" ? 10 : 12} /> : <EyeOff size={size === "sm" ? 10 : 12} />}{t(m.vision ? "cap_vision" : "cap_no_vision")}
        </span>
      )}
      {m.thinking && (
        <span title={t("cap_thinking_desc")} className={`flex items-center rounded-lg bg-accent-soft text-accent ${cls}`}>
          <Brain size={size === "sm" ? 10 : 12} />{t("cap_thinking")}
        </span>
      )}
    </>
  );
}

// One icon with its hint: a bold name and what it means (lib/tips.js).
function Cap({ icon: Icon, tone, head, text, size = 11 }) {
  return (
    <span role="img" aria-label={`${head}: ${text}`} title={`${head}\n${text}`} className={`-m-0.5 inline-flex p-0.5 ${tone}`}>
      <Icon size={size} />
    </span>
  );
}

// Compact icon row for dense lists (model picker).
export function CapIcons({ m }) {
  const t = useT();
  if (!m) return null;
  return (
    <span className="flex shrink-0 items-center gap-1 text-subtle">
      {m.down ? <Cap icon={TriangleAlert} size={12} tone="text-danger" head={t(`cd_${m.down}`)} text={t("tip_down")} />
        : m.first_ms >= 15000 && <Cap icon={Hourglass} tone="text-warn" head={t("tip_slow_head")} text={t("tip_slow", { s: Math.round(m.first_ms / 1000) })} />}
      {m.tools && <Cap icon={Wrench} tone="text-ok" head={t("tip_tools_head")} text={t("tip_tools")} />}
      {m.vision && <Cap icon={Eye} tone="text-violet-500" head={t("cap_vision")} text={t("cap_vision_desc")} />}
      {m.thinking && <Cap icon={Brain} tone="text-accent" head={t("cap_thinking")} text={t("tip_thinking")} />}
    </span>
  );
}

export const capsHint = (t, m) => [m.tools && t("cap_tools_native"), m.vision && t("cap_vision"), m.thinking && t("cap_thinking")]
  .filter(Boolean).join(" · ");
