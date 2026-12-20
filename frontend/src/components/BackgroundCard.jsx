import { useEffect, useState } from "react";
import { Moon } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { Toggle } from "./ui";

// Run without a window (backend/app/background.py): MCP, the internet address and remote control stay reachable while
// the computer is on. One switch. Nothing changes while the terminal window is open: on means that the app goes on when that
// window is closed, off that it ends with it (and a windowless app ends at once). Only the computer itself can change it.
export default function BackgroundCard() {
  const t = useT();
  const { notify, confirm } = useStore.getState();
  const [s, setS] = useState(null);
  const [busy, setBusy] = useState(false);
  const boot = useStore((x) => x.boot), moving = useStore((x) => x.appMove), bgOn = useStore((x) => x.bgOn);
  useEffect(() => {
    if (moving) return undefined;
    api.get("/api/app/background").then(setS).catch(() => {});
    return undefined;
  }, [boot, moving, bgOn]);
  if (!s) return null;
  const put = async (enabled) => {
    const now = await api.get("/api/app/background").catch(() => s);
    if (!enabled && now.hidden && !(await confirm({ title: t("bg_off"), message: t(now.running ? "bg_off_tasks" : "bg_quit_q", { n: now.running }), confirmLabel: t("bg_off_do"), danger: true }))) return;
    setBusy(true);
    try {
      setS(await api.put("/api/app/background", { enabled }));
    } catch (e) { notify(e.message, "error"); }
    setBusy(false);
  };
  const on = s.enabled;
  return (
    <section className="rounded-2xl border border-line bg-elev px-4 py-4 @md:px-5">
      <div className="flex items-start gap-3">
        <span className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl ${on ? "bg-accent text-accent-fg" : "bg-hover text-subtle"}`}><Moon size={17} /></span>
        <div className="min-w-0 flex-1">
          <h3 className="text-[14px] font-semibold">{t("bg_title")}</h3>
          <p className="mt-0.5 max-w-[78ch] text-[12.5px] leading-relaxed text-muted">{t("bg_desc")}</p>
          {on && <p className="mt-2 flex items-center gap-2 text-[12.5px] leading-snug"><span className={`h-2 w-2 shrink-0 rounded-full bg-ok`} />{t(s.hidden ? "bg_state_hidden" : "bg_state_window")}</p>}
        </div>
        <Toggle checked={on} disabled={busy || !!moving} label={t("bg_title")} onChange={put} />
      </div>
    </section>
  );
}
