import { useMemo } from "react";
import { api } from "./api";
import { useStore, useT } from "./store";

// How long a model may think: one list for every place that offers it (message box, office, automation steps).
// The levels are the model's own (router.effort_spec); a level another model lacks becomes its nearest one on the server.
const ANY = ["off", "low", "medium", "high", "max"]; // the app picks the model: every level can be asked for
export const canStop = (caps) => !caps?.efforts?.length || caps.effort_via === "prompt" || caps.efforts.includes("off");
export const levelsOf = (caps) => { const l = caps?.efforts || []; return caps?.effort_via === "prompt" && !l.includes("off") ? ["off", ...l] : l; };
export const levelNow = (prof, caps) => { const l = levelsOf(caps); return prof?.thinking === "off" || prof?.effort === "off" ? (l.includes("off") ? "off" : l[0] || "") : l.includes(prof?.effort) ? prof.effort : ""; };

export function useCaps(agent) { // agent: "" = the app chooses, a program's id, or provider:model
  const models = useStore((s) => s.models), cli = useStore((s) => s.cliAgents), ext = useStore((s) => s.settings?.external_agents);
  return useMemo(() => {
    if (!agent) return { efforts: ANY, effort_via: "api" };
    const [pid, ...rest] = agent.split(":"), c = !rest.length && cli.find((x) => x.id === agent);
    const list = models[c ? c.pid : pid]?.models || [], id = c ? ext?.[c.id]?.model : rest.join(":");
    return list.find((m) => m.id === id) || (c ? list[0] : undefined);
  }, [agent, models, cli, ext]);
}

export function useLevelOptions(agent) {
  const t = useT(), caps = useCaps(agent);
  return useMemo(() => {
    const l = levelsOf(caps);
    return l.length ? [{ value: "", label: t("effort_auto"), hint: caps.effort_auto ? t("effort_auto_is", { level: t(`effort_${caps.effort_auto}`) }) : undefined }, ...l.map((e) => ({ value: e, label: t(`effort_${e}`) }))] : null;
  }, [caps, t]);
}

export const saveLevel = async (model, effort) => { // the choice for this model everywhere: chat, automation, team, MCP
  const st = useStore.getState(), { thinking, effort: _, ...prof } = st.settings?.model_profiles?.[model] || {};
  await api.put("/api/models/profile", { ...prof, model, ...(effort === "off" ? { thinking: "off" } : { effort: effort || null }) });
  await st.refreshSettings();
  st.loadProviderModels(model.split(":")[0]);
};
