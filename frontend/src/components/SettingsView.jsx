import { useEffect } from "react";
import { AlertCircle, BarChart3, Bot, CheckCircle2, Gauge, Globe, Info, Languages, Loader2, Palette, Save, Server, ShieldCheck, Network, Plug, HardDrive, AudioLines, Link2, Smartphone, Bell } from "lucide-react";
import ConnectionsPane from "./ConnectionsPane";
import McpPane from "./McpPane";
import RemotePane from "./RemotePane";
import NotifyPane from "./NotifyPane";
import ModulesPane from "./ModulesPane";
import { useStore, useT } from "../lib/store";
import Select from "./Select";
import VoicesPane from "./VoicesPane";
import General from "./settings/GeneralPane";
import Models from "./settings/ModelsPane";
import Providers from "./settings/ProvidersPane";
import Context from "./settings/ContextPane";
import Web from "./settings/WebPane";
import Security from "./settings/SecurityPane";
import LanguagesTab from "./settings/LanguagesPane";
import MultiModel from "./settings/MultiModelPane";
import Performance from "./settings/PerformancePane";

// Settings: the list of pages and the frame around them. Each page is its own file (settings/*, *Pane).
const GROUPS = [
  { key: "set_g_app", tabs: [
    { id: "general", icon: Palette, key: "set_general" },
    { id: "notify", icon: Bell, key: "set_notify" },
    { id: "security", icon: ShieldCheck, key: "set_security" },
    { id: "remote", icon: Smartphone, key: "set_remote" },
    { id: "languages", icon: Languages, key: "set_languages" },
  ] },
  { key: "set_g_ai", tabs: [
    { id: "providers", icon: Server, key: "providers" },
    { id: "models", icon: Bot, key: "set_models" },
    { id: "multi", icon: Network, key: "set_multi" },
    { id: "performance", icon: BarChart3, key: "ms_title" },
    { id: "context", icon: Gauge, key: "context" },
    { id: "voices", icon: AudioLines, key: "set_voices" },
  ] },
  { key: "set_g_tools", tabs: [
    { id: "web", icon: Globe, key: "set_web" },
    { id: "connections", icon: Link2, key: "set_connections" },
    { id: "mcp", icon: Plug, key: "set_mcp" },
    { id: "modules", icon: HardDrive, key: "set_modules" },
  ] },
];
const TABS = GROUPS.flatMap((g) => g.tabs);

function SaveIndicator() {
  const t = useT();
  const { state, at, error } = useStore((s) => s.saveState);
  const drafts = useStore((s) => s.drafts > 0);
  const time = at ? new Date(at).toLocaleTimeString(document.documentElement.lang || [], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : null;
  const cls = "flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium";
  if (state === "saving") return <span className={`${cls} bg-accent-soft text-accent`}><Loader2 size={13} className="animate-spin" /> {t("saving")}</span>;
  if (state === "error") return <span title={error} className={`${cls} bg-danger/10 text-danger`}><AlertCircle size={13} /> {t("save_failed")}</span>;
  if (drafts) return <span className={`${cls} bg-warn/10 text-warn`}><Save size={13} /> {t("set_draft")}</span>;
  if (state === "saved") return <span className={`${cls} bg-ok/10 text-ok`}><CheckCircle2 size={13} /> {t("all_saved")} · {time}</span>;
  return <span className={`${cls} bg-hover text-muted`}><Save size={13} /> {t("autosave_hint")}</span>;
}

const PANES = { general: General, models: Models, multi: MultiModel, performance: Performance, providers: Providers, context: Context, web: Web, voices: VoicesPane, connections: ConnectionsPane, mcp: McpPane, security: Security, remote: RemotePane, notify: NotifyPane, modules: ModulesPane, languages: LanguagesTab };

export default function SettingsView() {
  const t = useT();
  const settings = useStore((s) => s.settings);
  const tab = useStore((s) => (PANES[s.settingsTab] ? s.settingsTab : "general"));
  useEffect(() => { useStore.getState().loadContext(); }, []);
  if (!settings) return null;
  const Pane = PANES[tab];
  const cur = TABS.find((x) => x.id === tab);
  const go = (id) => (id === "about" ? useStore.getState().setView("about") : useStore.setState({ settingsTab: id }));
  const item = "flex w-full items-center gap-2.5 rounded-xl px-3 py-[7px] text-start text-[13px] transition";
  return (
    <div className="@container/set relative flex min-h-0 flex-1 flex-col">
      <span aria-hidden="true" className="pointer-events-none absolute -top-12 start-0 hidden h-12 w-56 border-e border-line @[1700px]/set:w-64 @3xl/set:block" />
      <div className="flex min-h-0 flex-1 flex-row">
      <nav aria-label={t("settings")} className="hidden w-56 shrink-0 flex-col @[1700px]/set:w-64 overflow-y-auto border-e border-line px-3 py-5 @3xl/set:flex">
        <h1 className="px-3 pb-1 text-lg font-semibold">{t("settings")}</h1>
        {GROUPS.map((g) => (
          <div key={g.key} className="space-y-1 pt-3">
            <div className="px-3 pb-1 text-[11px] font-semibold text-subtle">{t(g.key)}</div>
            {g.tabs.map((x) => (
              <button key={x.id} onClick={() => go(x.id)} aria-current={tab === x.id ? "page" : undefined}
                className={`${item} ${tab === x.id ? "bg-active font-medium" : "text-muted hover:bg-hover hover:text-fg"}`}>
                <x.icon size={16} className="shrink-0" /> <span className="min-w-0 truncate">{t(x.key)}</span>
              </button>
            ))}
          </div>
        ))}
        <button onClick={() => go("about")} className={`${item} mt-auto text-muted hover:bg-hover hover:text-fg`}>
          <Info size={16} className="shrink-0" /> {t("set_about")}
        </button>
      </nav>
      {/* a page opened from another one starts at its top */}
      <div key={tab} className="@container min-h-0 min-w-0 flex-1 overflow-y-auto">
        {/* one column over the whole width: cards of two columns ended at different heights and left holes */}
        <div className="@container px-3 py-4 @xl:px-6 @xl:py-6 @5xl:px-8">
          <div className="sticky top-0 z-10 -mx-1 mb-5 flex flex-wrap items-center justify-between gap-2 bg-bg/90 px-1 py-2 backdrop-blur">
            <h2 className="hidden text-xl font-semibold tracking-tight @3xl/set:block">{t(cur.key)}</h2>
            {/* narrow window or phone: the same grouped list as one menu instead of a row that scrolls sideways */}
            <div className="min-w-[180px] flex-1 @3xl/set:hidden">
              <Select value={tab} onChange={go} searchable={false} ariaLabel={t("settings")}
                options={[...GROUPS.flatMap((g) => g.tabs.map((x) => ({ value: x.id, label: t(x.key), group: t(g.key), icon: <x.icon size={16} /> }))),
                  { value: "about", label: t("set_about"), group: "AI IQ 300", icon: <Info size={16} /> }]} />
            </div>
            <SaveIndicator />
          </div>
          <Pane />
        </div>
      </div>
      </div>
    </div>
  );
}
