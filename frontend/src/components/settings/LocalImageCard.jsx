import { useCallback, useEffect, useState } from "react";
import { Check, Download, ExternalLink, FolderOpen, HardDrive, Loader2, Play, Search, SlidersHorizontal, Trash2, X } from "lucide-react";
import { dec } from "../../lib/num";
import { useStore, useT } from "../../lib/store";
import { api } from "../../lib/api";
import { Button, Toggle, inputCls } from "../ui";
import { ModuleNotice } from "../ModulesPane";
import Select from "../Select";
import { Card, Row } from "./parts";

// The image engine of this computer (backend/app/image_models.py): the installed models with their sizes, a test that shows the
// picture and how it was made, and the search that installs other models beside SD-Turbo.
const gb = (n) => `${dec(n / 1e9, 1)} GB`;
const why = (e) => (e.detail && e.detail !== e.message ? `${e.message}: ${e.detail}` : e.message);
const picture = (f) => `/api/image/local/tests/${f}`;

export default function LocalImageCard() {
  const t = useT();
  const st = useStore.getState();
  const sig = useStore((x) => JSON.stringify(x.settings?.media));
  const [d, setD] = useState(null);
  const [err, setErr] = useState("");
  const load = useCallback(() => api.get("/api/image/local").then(setD).catch((e) => setErr(why(e))), []);
  const running = d?.job?.state === "running";
  useEffect(() => { load(); }, [sig, load]);
  useEffect(() => { if (!running) return undefined; const h = setInterval(load, 1500); return () => clearInterval(h); }, [running, load]);
  const act = async (fn) => { setErr(""); try { await fn(); } catch (e) { setErr(why(e)); } await load(); };
  const media = (p) => act(() => st.updateSettings({ media: p }));
  if (!d) return null;
  const off = st.settings?.media?.disabled || [];
  return (
    <Card title={<span className="flex items-center gap-2"><HardDrive size={15} className="text-subtle" />{t("im_title")}</span>} desc={t("im_desc")}>
      {!d.installed ? <div className="p-4"><ModuleNotice need="imagegen" /></div> : <div className="divide-y divide-line">
        <Row tight label={t("im_use")} desc={t("im_use_d")}>
          <Toggle checked={d.enabled} label={t("im_use")} onChange={(v) => media({ disabled: v ? off.filter((x) => x !== "local_sd") : [...off, "local_sd"] })} />
        </Row>
        <Row tight label={t("im_first")} desc={t("im_first_d")}>
          <Toggle checked={d.first} disabled={!d.enabled} label={t("im_first")} onChange={(v) => media({ local_first: v })} />
        </Row>
        <div className="space-y-2 px-4 py-3.5 @md:px-5">
          <div className="flex flex-wrap items-center gap-2 text-[13px] font-medium">{t("im_models")}
            <button onClick={() => act(() => api.post("/api/image/local/folder"))} title={d.folder} aria-label={t("im_folder")} className="rounded-lg p-1 text-muted hover:bg-hover"><FolderOpen size={14} /></button>
            <span className="ms-auto text-xs font-normal text-subtle">{t("im_space", { disk: gb(d.free_disk), ram: gb(d.free_ram) })}</span></div>
          {d.models.map((m) => <Model key={m.id} m={m} on={m.id === d.chosen} ram={d.free_ram} onPick={() => media({ local_model: m.id })}
            onTune={(p) => act(() => api.put(`/api/image/local/models/${m.id}`, p))}
            onRemove={async () => (await st.confirm({ title: t("im_remove"), message: t("im_remove_q", { name: m.name, size: gb(m.bytes) }), confirmLabel: t("im_remove"), danger: true })) && act(() => api.del(`/api/image/local/models/${m.id}`))} />)}
          {err && <p role="alert" className="break-words text-xs text-danger">{err}</p>}
        </div>
        {d.models.length > 0 && <Test d={d} onDone={load} />}
        <Find d={d} onInstall={(repo, file) => act(() => api.post("/api/image/local/install", { repo, file }))} onStop={() => act(() => api.post("/api/image/local/stop"))} />
      </div>}
    </Card>
  );
}

function Model({ m, on, ram, onPick, onTune, onRemove }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const num = (k, step, min, max) => (
    <label className="text-[11px] text-muted">{t(`im_${k}`)}
      <input key={m[k]} type="number" defaultValue={m[k]} step={step} min={min} max={max} onBlur={(e) => +e.target.value !== m[k] && e.target.value !== "" && onTune({ [k]: +e.target.value })} className={`${inputCls} mt-0.5 !py-1.5`} /></label>
  );
  return (
    <div className={`rounded-xl border px-3 py-2.5 ${on ? "border-accent" : "border-line"}`}>
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <button role="radio" aria-checked={on} aria-label={m.name} onClick={onPick} className={`grid h-5 w-5 shrink-0 place-items-center rounded-full border ${on ? "border-accent bg-accent text-accent-fg" : "border-line hover:border-accent"}`}>{on && <Check size={12} />}</button>
        <div className="min-w-0 flex-1 leading-tight">
          <div className="truncate text-[13px] font-medium">{m.name}</div>
          <div className="text-[11.5px] text-subtle">{[m.family_name, gb(m.bytes), `${m.px} px`, t("im_steps_n", { n: m.steps }), m.licence].filter(Boolean).join(" · ")}</div>
        </div>
        <button onClick={() => setOpen(!open)} aria-expanded={open} aria-label={t("im_tune")} title={t("im_tune")} className="rounded-lg p-1.5 text-muted hover:bg-hover"><SlidersHorizontal size={14} /></button>
        {m.removable && <button onClick={onRemove} aria-label={t("im_remove")} title={t("im_remove")} className="rounded-lg p-1.5 text-danger hover:bg-hover"><Trash2 size={14} /></button>}
      </div>
      {m.ram > ram && <p className="mt-1.5 text-[11.5px] text-warn">{t("im_ram", { need: gb(m.ram), free: gb(ram) })}</p>}
      {open && <div className="mt-2 grid grid-cols-3 gap-2">{num("steps", 1, 1, 60)}{num("cfg", 0.5, 0, 20)}{num("px", 64, 256, 1536)}
        <button onClick={() => onTune({ reset: true })} className="col-span-3 justify-self-start text-[11.5px] text-accent hover:underline">{t("im_reset")}</button></div>}
    </div>
  );
}

const SHAPES = { "1:1": [1024, 1024], "16:9": [1280, 720], "9:16": [720, 1280], "4:3": [1152, 864] };

function Test({ d, onDone }) {
  const t = useT();
  const [prompt, setPrompt] = useState(null);
  const [model, setModel] = useState("");
  const [shape, setShape] = useState("1:1");
  const [seed, setSeed] = useState("");
  const [since, setSince] = useState(0);
  const [, tick] = useState(0);
  const [err, setErr] = useState("");
  const [shown, setShown] = useState("");
  useEffect(() => { if (!since) return undefined; const h = setInterval(() => tick((n) => n + 1), 1000); return () => clearInterval(h); }, [since]);
  const text = prompt ?? "a cozy coffee shop at sunset, a red bicycle in front, photo";
  const go = async () => {
    setErr(""); setSince(Date.now());
    try {
      const r = await api.post("/api/image/local/test", { prompt: text, model: model || d.chosen, width: SHAPES[shape][0], height: SHAPES[shape][1], seed: seed === "" ? null : +seed });
      setShown(r.file);
      await onDone();
    } catch (e) { setErr(why(e)); }
    setSince(0);
  };
  const cur = d.tests.find((x) => x.file === shown) || d.tests[0];
  return (
    <div className="space-y-2.5 px-4 py-3.5 @md:px-5">
      <div className="text-[13px] font-medium">{t("im_test")} <span className="text-xs font-normal text-subtle">· {t("im_test_d")}</span></div>
      <textarea rows={2} value={text} onChange={(e) => setPrompt(e.target.value)} aria-label={t("im_prompt")} placeholder={t("im_prompt")} className={`${inputCls} resize-none`} />
      <div className="flex flex-wrap items-center gap-2">
        <div className="min-w-40 flex-1"><Select value={model || d.chosen} onChange={setModel} ariaLabel={t("im_models")} options={d.models.map((m) => ({ value: m.id, label: m.name }))} /></div>
        <div className="w-24"><Select value={shape} onChange={setShape} ariaLabel={t("im_shape")} options={Object.keys(SHAPES).map((x) => ({ value: x, label: x }))} /></div>
        <input type="number" min={0} value={seed} onChange={(e) => setSeed(e.target.value)} placeholder={t("im_seed")} aria-label={t("im_seed")} className={`${inputCls} !w-32`} />
        <Button onClick={go} disabled={!!since || !text.trim()} className="whitespace-nowrap">{since ? <Loader2 size={14} className="animate-spin" /> : <Play size={14} />} {since ? t("im_working", { s: Math.round((Date.now() - since) / 1000) }) : t("im_make")}</Button>
      </div>
      {err && <p role="alert" className="break-words text-xs text-danger">{err}</p>}
      {cur && <figure className="overflow-hidden rounded-xl border border-line">
        <a href={picture(cur.file)} target="_blank" rel="noreferrer"><img src={picture(cur.file)} alt={cur.prompt} className="max-h-[420px] w-full bg-hover object-contain" /></a>
        <figcaption className="space-y-0.5 px-3 py-2 text-xs text-muted">
          <div className="font-medium text-fg">{cur.model} · {t("im_took", { s: dec(cur.seconds, 1) })}</div>
          <div>{[`${cur.width}x${cur.height}`, t("im_steps_n", { n: cur.steps }), `CFG ${cur.cfg}`, cur.sampler, cur.seed !== null && `${t("im_seed")} ${cur.seed}`, `${Math.round(cur.bytes / 1024)} KB`].filter(Boolean).join(" · ")}</div>
          <div className="line-clamp-2">{cur.prompt}</div>
        </figcaption></figure>}
      {d.tests.length > 1 && <div className="flex gap-1.5 overflow-x-auto pb-1">{d.tests.map((x) => (
        <button key={x.file} onClick={() => setShown(x.file)} title={`${x.model} · ${x.seconds} s`} aria-label={`${x.model}, ${x.seconds} s`} className={`h-14 w-14 shrink-0 overflow-hidden rounded-lg border ${x.file === cur?.file ? "border-accent" : "border-line"}`}><img src={picture(x.file)} alt="" loading="lazy" className="h-full w-full object-cover" /></button>))}</div>}
    </div>
  );
}

function Find({ d, onInstall, onStop }) {
  const t = useT();
  const [q, setQ] = useState("");
  const [rows, setRows] = useState(null);
  const [err, setErr] = useState("");
  const [open, setOpen] = useState(false);
  const [file, setFile] = useState({});
  const find = async (words) => {
    setErr(""); setRows(null); setOpen(true);
    try { setRows((await api.get(`/api/image/local/search?q=${encodeURIComponent(words)}`)).items); } catch (e) { setErr(why(e)); setRows([]); }
  };
  const job = d.job || {};
  const run = job.state === "running";
  const have = new Set(d.models.map((m) => `${m.repo}/${m.file}`));
  return (
    <div className="space-y-2.5 px-4 py-3.5 @md:px-5">
      <div className="text-[13px] font-medium">{t("im_find")} <span className="text-xs font-normal text-subtle">· {t("im_find_d")}</span></div>
      <div className="flex flex-wrap gap-2">
        <input value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && find(q)} placeholder={t("im_find_ph")} aria-label={t("im_find")} className={`${inputCls} min-w-40 flex-1`} />
        <Button onClick={() => find(q)} className="whitespace-nowrap"><Search size={14} /> {t(q.trim() ? "im_search" : "im_good")}</Button>
      </div>
      {run && <div className="rounded-xl border border-line px-3 py-2.5 text-xs">
        <div className="flex items-center gap-2"><Loader2 size={13} className="animate-spin" /><span className="min-w-0 flex-1 truncate">{job.name} · {job.file || ""} · {gb(job.done || 0)} / {gb(job.total || 0)}</span>
          <button onClick={onStop} aria-label={t("im_stop")} title={t("im_stop")} className="rounded-lg p-1 text-muted hover:bg-hover"><X size={14} /></button></div>
        <div role="progressbar" aria-label={job.name} aria-valuemin={0} aria-valuemax={100} aria-valuenow={job.total ? Math.round((job.done / job.total) * 100) : 0} className="mt-2 h-1.5 overflow-hidden rounded-full bg-hover"><div className="h-full bg-accent" style={{ width: `${job.total ? Math.min(100, (job.done / job.total) * 100) : 0}%` }} /></div></div>}
      {job.state === "error" && <p role="alert" className="break-words text-xs text-danger">{job.error}</p>}
      {job.state === "done" && <p role="status" className="text-xs text-ok">{t("im_ready", { name: job.name })}</p>}
      {err && <p role="alert" className="break-words text-xs text-danger">{err}</p>}
      {open && !rows && <Loader2 size={16} className="animate-spin text-muted" />}
      {rows?.length === 0 && !err && <p className="text-xs text-muted">{t("im_none")}</p>}
      {(rows || []).map((r) => {
        const f = r.files.find((x) => x.file === file[r.repo]) || r.files[0];
        const there = have.has(`${r.repo}/${f.file}`);
        return (
          <div key={r.repo} className="rounded-xl border border-line px-3 py-2.5">
            <div className="flex flex-wrap items-center gap-x-2 text-[13px]"><span className="font-medium">{r.name}</span><a href={r.url} target="_blank" rel="noreferrer" aria-label={r.url} title={r.url} className="text-subtle hover:text-accent"><ExternalLink size={12} /></a></div>
            <div className="text-[11.5px] text-subtle">{[r.family_name, r.licence, t("im_downloads", { n: r.downloads.toLocaleString() })].filter(Boolean).join(" · ")}</div>
            {r.note && <p className="mt-1 text-xs text-muted">{t(r.note)}</p>}
            {r.extra > 0 && <p className="mt-1 text-[11.5px] text-muted">{t("im_extra", { n: r.extra })}</p>}
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <div className="min-w-48 flex-1"><Select mono value={f.file} ariaLabel={r.name} onChange={(v) => setFile((o) => ({ ...o, [r.repo]: v }))} options={r.files.map((x) => ({ value: x.file, label: `${x.file.split("/").pop()} · ${gb(x.bytes)}` }))} /></div>
              {r.gated ? <span className="text-xs text-warn">{t("im_gated")}</span>
                : <Button disabled={run || there} onClick={() => onInstall(r.repo, f.file)} className="whitespace-nowrap">{there ? <Check size={14} /> : <Download size={14} />} {t(there ? "im_have" : "im_install")}</Button>}
            </div>
          </div>
        );
      })}
    </div>
  );
}
