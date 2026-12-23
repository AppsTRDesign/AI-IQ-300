import { useEffect, useState } from "react";
import { Moon } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { Button, Toggle } from "./ui";

// Run without a window (backend/app/background.py): MCP, the internet address and remote control stay reachable while
// the computer is on. Nothing changes while the terminal window is open: on means that the app goes on when that
// window is closed, off that it ends with it (and a windowless app ends at once). Only the computer itself can change it.
// The switch lives in one place, Settings > Remote control (full); other pages say its state and lead there.
export default function BackgroundCard({ full = false }) {
  const t = useT();
  const { notify, confirm } = useStore.getState();
  const [s, setS] = useState(null);
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(0);
  const boot = useStore((x) => x.boot), moving = useStore((x) => x.appMove), bgOn = useStore((x) => x.bgOn);
  useEffect(() => {
    if (moving) return undefined;
    api.get("/api/app/background").then(setS).catch((e) => full && e.code !== "remote_local_only" && setFailed((n) => n + 1));
    return undefined;
  }, [boot, moving, bgOn]);
  if (!s) return !failed ? null : (
    <section className="flex items-center gap-3 rounded-2xl border border-line bg-elev px-4 py-3.5 text-[13px] @md:px-5">
      <Moon size={16} className="shrink-0 text-subtle" /><span className="min-w-0 flex-1"><b className="font-medium">{t("bg_title")}</b> · {t("pw_unknown")}</span>
      <Button onClick={() => api.get("/api/app/background").then(setS).catch((e) => notify(e.message, "error"))}>{t("rc_retry")}</Button>
    </section>
  );
  const put = async (enabled) => {
    const now = await api.get("/api/app/background").catch(() => s);
    if (!enabled && now.hidden && !(await confirm({ title: t("bg_off"), message: t(now.running ? "bg_off_tasks" : "bg_quit_q", { n: now.running }), confirmLabel: t("bg_off_do"), danger: true }))) return;
    setBusy(true);
    try {
      setS(await useStore.getState().persist(() => api.put("/api/app/background", { enabled })));
    } catch { /* said by persist */ }
    setBusy(false);
  };
  const on = s.enabled;
  const state = on ? t(s.hidden ? "bg_state_hidden" : "bg_state_window") : t("bg_state_off");
  return (
    <section className="flex items-center gap-3 rounded-2xl border border-line bg-elev px-4 py-3.5 @md:px-5">
      <Moon size={16} className={`shrink-0 ${on ? "text-accent" : "text-subtle"}`} />
      <div className="min-w-0 flex-1">
        <h3 className="text-[13px] font-medium">{t("bg_title")}</h3>
        <p className="mt-0.5 text-xs leading-snug text-muted">{full && !on ? t("bg_desc") : state}</p>
      </div>
      {full
        ? <Toggle checked={on} disabled={busy || !!moving} label={t("bg_title")} onChange={put} />
        : <Button variant="ghost" className="shrink-0" onClick={() => useStore.setState({ settingsTab: "remote" })}>{t("bg_change")}</Button>}
    </section>
  );
}
