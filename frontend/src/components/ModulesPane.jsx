import { useEffect, useState } from "react";
import { CheckCircle2, CircleOff, Download, Loader2, Package, RefreshCw } from "lucide-react";
import { useT } from "../lib/store";
import { api } from "../lib/api";
import { Button } from "./ui";

// Modules of this installation (2026-12-15). installer.py is the one source: /api/modules runs its --status-json and
// the "Open the module manager" button starts the same setup wizard the first install used (in manager mode), so the
// app and the wizard always show the same modules. Features whose module is missing stay passive and say so
// (ModuleNotice) with a button that opens the manager.

let cache = null; // one status for every pane and notice of the page (the check takes a few seconds)
let pending = null;

export function loadModules(fresh = false) {
  if (cache && !fresh) return Promise.resolve(cache);
  if (pending && !fresh) return pending;
  pending = api.get(`/api/modules${fresh ? "?fresh=1" : ""}`).then((d) => { cache = d; return d; }).finally(() => { pending = null; });
  return pending;
}

export async function openManager() {
  const r = await api.post("/api/modules/manager", {});
  if (r?.url) window.open(r.url, "aiiq-modules", "width=1040,height=760");
  cache = null;
}

export function useModules() {
  const [d, setD] = useState(cache);
  useEffect(() => { let on = true; loadModules().then((x) => on && setD(x)).catch(() => {}); return () => { on = false; }; }, []);
  return d;
}

const size = (mb) => (mb >= 1000 ? `${(mb / 1000).toFixed(1)} GB` : `${Math.round(mb)} MB`);

// A passive feature: shown where the feature lives when its module is not installed.
export function ModuleNotice({ need, className = "" }) {
  const t = useT();
  const d = useModules();
  const [busy, setBusy] = useState(false);
  if (!d || d.installed.includes(need)) return null;
  return (
    <div className={`flex flex-wrap items-center gap-2 rounded-xl border border-warn/40 bg-warn/10 px-3 py-2 text-[12.5px] ${className}`}>
      <CircleOff size={14} className="shrink-0 text-warn" />
      <span className="min-w-0 flex-1">{t("mod_passive", { name: t(`mod_${need.replace(".", "_")}`) })}</span>
      <Button onClick={() => { setBusy(true); openManager().catch(() => {}).finally(() => setBusy(false)); }}>
        {busy ? <Loader2 size={13} className="animate-spin" /> : <Download size={13} />}{t("mod_install")}
      </Button>
    </div>
  );
}

export default function ModulesPane() {
  const t = useT();
  const [d, setD] = useState(cache);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const load = (fresh) => { setErr(""); setBusy(true); loadModules(fresh).then(setD).catch((e) => setErr(String(e?.message || e))).finally(() => setBusy(false)); };
  useEffect(() => { load(false); }, []);
  const open = () => { setErr(""); openManager().catch((e) => setErr(String(e?.message || e))); };
  const groups = d?.groups || [];
  const on = (id) => d?.installed?.includes(id);
  return (
    <div className="space-y-4">
      <section className="rounded-2xl border border-line bg-elev">
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line px-4 py-3.5 @md:px-5">
          <div className="min-w-0">
            <h3 className="flex items-center gap-2 text-[14px] font-semibold"><Package size={15} />{t("mod_title")}</h3>
            <p className="mt-0.5 text-xs text-muted">{t("mod_desc")}</p>
          </div>
          <div className="flex gap-2">
            <Button variant="ghost" onClick={() => load(true)} disabled={busy}><RefreshCw size={13} className={busy ? "animate-spin" : ""} />{t("mod_refresh")}</Button>
            <Button onClick={open}><Download size={13} />{t("mod_open")}</Button>
          </div>
        </div>
        {err && <div className="px-5 py-3 text-[12.5px] text-danger">{err}</div>}
        {!d && !err && <div className="px-5 py-4 text-[12.5px] text-muted"><Loader2 size={13} className="me-1 inline animate-spin" />{t("mod_checking")}</div>}
        {d && (
          <div className="grid grid-cols-2 gap-2 px-5 py-3 text-[12.5px] @2xl:grid-cols-4">
            {(d.deps || []).map((x) => (
              <div key={x.id} className="rounded-lg bg-hover px-2.5 py-1.5">
                <div className="flex items-center gap-1.5 font-medium">{x.ok ? <CheckCircle2 size={13} className="text-ok" /> : <CircleOff size={13} className="text-danger" />}{{ python: "Python 3.12", git: "Git", gh: "GitHub CLI", node: "Node.js + npm" }[x.id]}</div>
                <div className="truncate text-[11px] text-muted">{x.version || t("mod_missing")}</div>
              </div>
            ))}
          </div>
        )}
      </section>
      {groups.filter((g) => g.id !== "core").map((g) => {
        const tts = g.id === "voice";
        const items = tts ? g.items.filter((it) => !it.id.startsWith("tts.")) : g.items;
        const packs = tts ? g.items.filter((it) => it.id.startsWith("tts.")) : [];
        return (
          <section key={g.id} className="rounded-2xl border border-line bg-elev">
            <div className="border-b border-line px-4 py-3 text-[13.5px] font-semibold @md:px-5">{t(`mod_g_${g.id}`)}</div>
            <div className="divide-y divide-line">
              {items.map((it) => {
                // a coding agent a desktop app carries (ChatGPT -> Codex ...): installed, removed only with that app
                const app = d?.bundled?.[it.id]?.app;
                return (
                  <div key={it.id} className="flex items-start gap-3 px-4 py-3 @md:px-5">
                    {on(it.id) ? <CheckCircle2 size={16} className="mt-0.5 shrink-0 text-ok" /> : <CircleOff size={16} className="mt-0.5 shrink-0 text-subtle" />}
                    <div className="min-w-0 flex-1">
                      <div className="text-[13px] font-medium">{t(`mod_${it.id.replace(".", "_")}`)}</div>
                      <div className="text-xs text-muted">{t(`mod_${it.id.replace(".", "_")}_d`)}</div>
                      {app && <div className="mt-1 text-[11.5px] text-subtle">{t("mod_bundled_why", { a: app })}</div>}
                    </div>
                    <span className={`shrink-0 rounded-md px-2 py-0.5 text-[11px] font-medium ${on(it.id) ? "bg-ok/15 text-ok" : "bg-hover text-muted"}`}>
                      {on(it.id) ? (app ? t("mod_bundled", { a: app }) : t("mod_on")) : `${t("mod_off")}${it.mb ? ` · ${size(it.mb)}` : ""}`}
                    </span>
                  </div>
                );
              })}
              {packs.length > 0 && (
                <div className="px-4 py-3 text-[12.5px] @md:px-5">
                  <div className="mb-1.5 font-medium">{t("mod_packs", { n: packs.filter((p) => on(p.id)).length, all: packs.length })}</div>
                  <div className="flex flex-wrap gap-1.5">
                    {packs.map((p) => (
                      <span key={p.id} title={p.pack} className={`rounded-md px-1.5 py-0.5 text-[11px] ${on(p.id) ? "bg-ok/15 text-ok" : "bg-hover text-muted"}`}>{p.id.slice(4)}</span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </section>
        );
      })}
    </div>
  );
}
