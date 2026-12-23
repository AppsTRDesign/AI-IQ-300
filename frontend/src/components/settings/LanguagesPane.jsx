import { useEffect, useMemo, useRef, useState } from "react";
import { Languages, Loader2, Palette, Trash2 } from "lucide-react";
import { useStore, useT, useListTick } from "../../lib/store";
import { api } from "../../lib/api";
import { formatPercent } from "../../lib/fileTypes";
import { langName } from "../../lib/voices";
import { Button } from "../ui";
import Select from "../Select";
import { Card, Col, Cols } from "./parts";

// Settings page: Languages. What is installed, and adding one by machine translation. Which one the app uses is chosen
// in Settings > General.
const MORE = ("af sq am hy az eu be bn bs bg ca hr cs da nl et fi gl ka el gu ha he hi hu is id ga it kn kk km ko ku ky lo lv lt lb "
  + "mk ms ml mt mr mn my ne no ps fa pl pa ro ru sr sd si sk sl so es sw sv ta te th uk ur uz vi cy yo zu zh-TW").split(" ");

export default function LanguagesTab() {
  const t = useT();
  const active = useStore((s) => s.prefs.lang);
  const [langs, setLangs] = useState([]);
  const [code, setCode] = useState("");
  const [job, setJob] = useState(null);
  const live = useRef(true);
  const following = useRef(new Set());
  const st = useStore.getState();
  const load = () => api.get("/api/languages").then((r) => live.current && setLangs(r)).catch(() => {});

  // The translation runs on the server part by part; this follows it until it ends (it goes on when the page is left)
  const follow = async (c, name) => {
    if (following.current.has(c)) return;
    following.current.add(c);
    while (live.current) {
      let j;
      try { j = await api.get(`/api/languages/jobs/${c}`); } catch (e) {
        if (e.status === 404) { setJob(null); break; } // the app was restarted: the translation is gone
      }
      if (j && live.current) setJob(j);
      if (j && ["done", "partial", "failed"].includes(j.state)) {
        if (j.state === "failed") st.notify(t("translate_failed"), "error", j.error);
        else { await load(); st.notify(t(j.state === "done" ? "lang_translate_done" : "lang_translate_partial", { name }), j.state === "done" ? "ok" : "info"); }
        break;
      }
      await new Promise((r) => setTimeout(r, 1000));
    }
    following.current.delete(c);
  };
  useEffect(() => {
    live.current = true;
    return () => { live.current = false; };
  }, []);
  const tick = useListTick("languages"); // added, translated or deleted in any window
  useEffect(() => {
    load();
    api.get("/api/languages/jobs").then((l) => l.forEach((j) => follow(j.code, j.name))).catch(() => {});
  }, [tick]);

  const start = async (c, name) => {
    setJob({ code: c, name, state: "running", parts: [] });
    try { await api.post("/api/languages", { code: c, name }); setCode(""); follow(c, name); }
    catch (x) { setJob(null); st.notify(t("translate_failed"), "error", x.message); }
  };
  const del = async (l) => {
    if (!(await st.confirm({ title: t("delete"), message: t("confirm_delete_item", { name: l.name }), confirmLabel: t("delete"), danger: true }))) return;
    try { await api.del(`/api/languages/${l.code}`); st.notify(t("deleted", { name: l.name }), "ok"); } catch (e) { st.notify(e.message, "error"); }
    load();
  };

  const busy = ["running", "catalog"].includes(job?.state);
  const parts = job?.parts || [];
  const doneN = parts.filter((p) => p.state === "done" || p.state === "failed").length;
  const pct = !busy ? 100 : parts.length ? Math.round((doneN / parts.length) * 95) : 2;
  const options = useMemo(() => {
    const have = new Set(langs.map((l) => l.code));
    const here = new Intl.DisplayNames([active || "en"], { type: "language" });
    return MORE.filter((c) => !have.has(c)).map((c) => ({ value: c, label: langName(c, true), hint: here.of(c), keywords: c }))
      .sort((a, b) => a.hint.localeCompare(b.hint, active || "en"));
  }, [langs, active]);

  return (
    <Cols>
      <Col><Card title={t("installed_languages")} desc={t("lang_pick_desc")}
        action={<Button onClick={() => useStore.setState({ settingsTab: "general" })}><Palette size={14} /> {t("lang_pick_btn")}</Button>}>
        {langs.map((l) => (
          <div key={l.code} className="flex min-h-[46px] flex-wrap items-center gap-x-3 gap-y-1 px-4 py-2.5 @md:px-5">
            <span className="text-[13px] font-medium">{l.name}</span>
            {l.code === active && <span className="rounded-full bg-accent-soft px-2 py-0.5 text-[11px] font-medium text-accent">{t("lang_in_use")}</span>}
            <span className="flex-1" />
            {l.missing > 0 && <>
              <span className="text-xs text-muted">{t("lang_missing", { n: l.missing })}</span>
              <Button className="!px-2.5 !py-1 text-xs" disabled={busy} onClick={() => start(l.code, l.name)}>{t("lang_complete")}</Button>
            </>}
            {!l.shipped && <button onClick={() => del(l)} title={t("delete")} aria-label={t("delete")} disabled={busy && job.code === l.code}
              className="rounded-md p-1 text-subtle hover:text-danger disabled:opacity-40"><Trash2 size={14} /></button>}
          </div>
        ))}
      </Card></Col>
      <Col><Card title={t("add_language")} desc={t("add_language_desc")}>
        <div className="flex gap-2 px-4 py-4 @md:px-5">
          <div className="min-w-0 flex-1"><Select value={code} onChange={setCode} options={options} searchable placeholder={t("lang_choose")} disabled={busy} /></div>
          <Button variant="primary" className="shrink-0" disabled={busy || !code} onClick={() => start(code, langName(code, true))}>
            {busy ? <Loader2 size={14} className="animate-spin" /> : <Languages size={14} />} {t("translate_add")}</Button>
        </div>
        {job && (
          <div className="space-y-2 px-4 py-4 @md:px-5">
            <div className="flex items-center justify-between gap-3 text-[13px]">
              <span className="min-w-0 font-medium">
                {job.state === "done" ? t("lang_translate_done", { name: job.name })
                  : job.state === "partial" ? t("lang_translate_partial", { name: job.name })
                  : job.state === "failed" ? t("translate_failed")
                  : job.state === "catalog" ? t("lang_job_catalog")
                  : t("lang_job_running", { done: doneN, total: parts.length || "…" })}
              </span>
              <span className="font-mono text-xs text-subtle">{formatPercent(pct)}</span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-hover">
              <div className={`h-full rounded-full transition-all ${job.state === "failed" ? "bg-danger" : job.state === "partial" ? "bg-warn" : "bg-accent"}`} style={{ width: `${pct}%` }} />
            </div>
            {job.error && <div className="text-xs text-danger">{job.error}</div>}
          </div>
        )}
      </Card></Col>
    </Cols>
  );
}
