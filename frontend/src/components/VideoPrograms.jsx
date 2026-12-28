import { useCallback, useEffect, useRef, useState } from "react";
import { Bot, ChevronLeft, Loader2, Play, Search, X } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { inputCls } from "./ui";
import Select from "./Select";

// The installed video programs in the studio's side pane: HyperFrames' ready parts, Remotion's compositions and OpenMontage's
// tools. "ready" is the app's own: whole templates and moving parts, there without any program. What is made becomes a file of the working folder and lands on the timeline (backend/app/video_studio.py).
const NAMES = { ready: "AI IQ", hyperframes: "HyperFrames", remotion: "Remotion", openmontage: "OpenMontage" };
const field = `${inputCls} !px-2 !py-1.5 !text-[12.5px]`;
const btn = "flex items-center justify-center gap-1 rounded-lg px-2.5 py-1.5 text-[12px] disabled:opacity-40";
const label = "mb-0.5 block text-[11px] text-muted";

// One input for a value whose kind the program tells (text, number, yes/no, colour, choice).
function Value({ id, spec, value, onChange, media }) {
  const type = Array.isArray(spec.type) ? spec.type[0] : spec.type;
  const options = (spec.enum || spec.options || []).map((o) => (typeof o === "object" && o ? o.value ?? o.id : o));
  if (options.length) return <Select value={String(value ?? spec.default ?? options[0])} onChange={(v) => onChange(options.find((o) => String(o) === v) ?? v)} options={options.map((o) => ({ value: String(o), label: String(o) }))} />;
  if (type === "boolean") return <input type="checkbox" checked={!!(value ?? spec.default)} onChange={(e) => onChange(e.target.checked)} aria-label={spec.label || id} />;
  if (type === "number" || type === "integer") return <input type="number" step={type === "integer" ? 1 : "any"} min={spec.min ?? spec.minimum} max={spec.max ?? spec.maximum} value={value ?? spec.default ?? ""} onChange={(e) => onChange(e.target.value === "" ? undefined : +e.target.value)} className={field} aria-label={spec.label || id} />;
  if (type === "color") return <input type="color" value={/^#[0-9a-f]{6}$/i.test(value ?? spec.default) ? value ?? spec.default : "#ffffff"} onChange={(e) => onChange(e.target.value)} className="h-8 w-full rounded-lg border border-line bg-transparent" aria-label={spec.label || id} />;
  if (media && id.endsWith("path") && !id.startsWith("output")) return <Select value={value || ""} onChange={onChange} options={[{ value: "", label: "-" }, ...media.map((m) => ({ value: m.path, label: m.path }))]} />;
  return <input value={value ?? spec.default ?? ""} onChange={(e) => onChange(e.target.value)} className={field} aria-label={spec.label || id} />;
}

export default function VideoPrograms({ media, sel, tl, onDone, onAsk, onClose }) {
  const t = useT();
  const st = useStore.getState();
  const [progs, setProgs] = useState(null);
  const [tab, setTab] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [note, setNote] = useState("");
  useEffect(() => {
    api.get("/api/video/programs").then((d) => { setProgs(d); setTab(Object.keys(NAMES).find((k) => d[k]?.installed) || ""); }).catch((e) => { setProgs({}); setErr(e.message); });
  }, []);
  const make = useCallback(async (pid, body, as) => {
    setBusy(true); setErr(""); setNote("");
    try {
      const r = await api.post(st.fileApi(`/video/programs/${pid}`), { ...body, project_id: st.projectId || null });
      setNote(r.project ? r.notes?.join(" ") || "" : r.files?.length ? t("vs_pg_done", { f: r.files[0].split("/").pop(), s: Math.round(r.ms / 1000) }) : JSON.stringify(r.data).slice(0, 600));
      await onDone(r, as);
    } catch (e) { setErr(e.detail && e.detail !== e.message ? `${e.message}: ${e.detail}` : e.message); } finally { setBusy(false); }
  }, [onDone, st, t]);
  const props = { t, media, sel, tl, make, busy, onAsk, setErr };
  const have = progs ? Object.keys(NAMES).filter((k) => progs[k]?.installed) : [];
  return (
    <div className="space-y-2.5">
      <div className="flex items-center">
        <span className="text-[13px] font-semibold">{t("vs_programs")}</span>
        <button onClick={onClose} title={t("close")} className="ms-auto rounded-lg p-1 text-muted hover:bg-hover"><X size={15} /></button>
      </div>
      {!progs && <Loader2 size={16} className="animate-spin text-muted" />}
      {progs && have.length < 2 && tab !== "ready" && <p className="text-[12.5px] text-muted">{t("vs_pg_none")}</p>}
      {have.length > 0 && (
        <div className="flex gap-1" role="tablist">
          {have.map((k) => <button key={k} role="tab" aria-selected={tab === k} title={progs[k].version} onClick={() => { setTab(k); setErr(""); setNote(""); }}
            className={`whitespace-nowrap rounded-lg px-1.5 py-1 text-[12px] ${tab === k ? "bg-active font-medium" : "text-muted hover:bg-hover"}`}>{NAMES[k]}</button>)}
        </div>
      )}
      {busy && <p className="flex items-center gap-1.5 text-[12px] text-muted"><Loader2 size={13} className="animate-spin" />{t("vs_pg_busy")}</p>}
      {err && <p role="alert" className="break-words rounded-lg bg-warn/10 px-2 py-1.5 text-[12px] text-warn">{err}</p>}
      {note && <p role="status" className="break-words rounded-lg bg-hover px-2 py-1.5 text-[12px]">{note}</p>}
      {tab === "ready" && <Ready {...props} />}
      {tab === "hyperframes" && <Parts {...props} />}
      {tab === "remotion" && <Compositions {...props} />}
      {tab === "openmontage" && <Montage {...props} />}
    </div>
  );
}

function useLoad(url, setErr) {
  const [d, setD] = useState(null);
  useEffect(() => {
    if (!url) { setD(null); return undefined; }
    let live = true;
    setD(null);
    const h = setTimeout(() => api.get(url).then((r) => live && setD(r)).catch((e) => { if (live) { setD({ items: [] }); setErr(e.detail || e.message); } }), url.includes("q=") ? 300 : 0);
    return () => { live = false; clearTimeout(h); };
  }, [url]); // eslint-disable-line react-hooks/exhaustive-deps
  return d;
}

const Back = ({ t, onClick, name }) => <button onClick={onClick} className="flex items-center gap-1 text-[12.5px] font-medium"><ChevronLeft size={14} aria-label={t("vs_pg_back")} />{name}</button>;

// The app's own picture of the part (public/video-parts/hf), else the one its maker shows, else its words
function PartPicture({ x }) {
  const from = [x.own && `/video-parts/hf/${x.name}.webp`, x.preview?.poster].filter(Boolean);
  const [i, setI] = useState(0);
  if (i >= from.length) return <div className="grid aspect-video place-items-center bg-gradient-to-br from-accent/25 to-violet-500/20 px-2 text-center text-[11px] font-medium">{x.title || x.name}</div>;
  return <img src={from[i]} onError={() => setI(i + 1)} alt="" loading="lazy" referrerPolicy="no-referrer" className="aspect-video w-full bg-black object-contain" />;
}

function Parts({ t, make, busy, tl, media, onAsk, setErr }) {
  const [q, setQ] = useState("");
  const [name, setName] = useState("");
  const [vals, setVals] = useState({});
  const [texts, setTexts] = useState({});
  const [secs, setSecs] = useState(0);
  const [files, setFiles] = useState({});
  const [shown, setShown] = useState(40); // the rest comes while scrolling
  const more = useRef(null);
  useEffect(() => { setShown(40); }, [q]);
  useEffect(() => {
    if (!more.current) return undefined;
    const o = new IntersectionObserver((e) => { if (e[0].isIntersecting) setShown((n) => n + 40); }, { rootMargin: "400px" });
    o.observe(more.current);
    return () => o.disconnect();
  });
  const list = useLoad(name ? "" : `/api/video/programs/hyperframes?q=${encodeURIComponent(q)}`, setErr);
  const part = useLoad(name ? `/api/video/programs/hyperframes?name=${name}` : "", setErr);
  if (name) {
    const size = { "9:16": "1080x1920", "1:1": "1080x1080", "4:5": "1080x1350" }[tl.aspect] || "1920x1080";
    const go = (as) => make("hyperframes", { name, values: vals, texts: Object.fromEntries(Object.entries(texts).filter(([a, b]) => a !== b)), seconds: secs || 0, size, files }, as);
    return (
      <div className="space-y-2">
        <Back t={t} name={part?.title || name} onClick={() => setName("")} />
        {!part && <Loader2 size={16} className="animate-spin text-muted" />}
        {part?.bare && <>
          <p className="text-[11.5px] leading-snug text-muted">{part.description}</p>
          <p className="rounded-lg bg-hover px-2 py-1.5 text-[12px] leading-snug">{t("vs_pg_bare")}</p>
          <Ask t={t} onAsk={onAsk} wrap={(idea) => t("vs_pg_ask_part", { part: name, idea })} />
        </>}
        {part?.name && !part.bare && <>
          <p className="text-[11.5px] leading-snug text-muted">{part.description}</p>
          {part.values.map((v) => <div key={v.id}><span className={label} title={v.description}>{v.label || v.id}</span><Value id={v.id} spec={v} value={vals[v.id]} onChange={(x) => setVals((o) => ({ ...o, [v.id]: x }))} /></div>)}
          {part.texts.length > 0 && <span className="block text-[12px] font-medium">{t("vs_pg_texts")}</span>}
          {part.texts.map((x) => <input key={x} aria-label={x} value={texts[x] ?? x} onChange={(e) => setTexts((o) => ({ ...o, [x]: e.target.value }))} className={field} />)}
          {(part.pictures || []).map((f) => <div key={f}><span className={label}>{f.split("/").pop()}</span><Select value={files[f] || ""} onChange={(v) => setFiles((o) => ({ ...o, [f]: v }))}
            options={[{ value: "", label: t("vs_pg_example") }, ...media.filter((m) => m.kind === "image").map((m) => ({ value: m.path, label: m.path }))]} /></div>)}
          <div><span className={label}>{t("vs_pg_seconds")}</span><input type="number" min={0.5} max={120} step={0.5} value={secs || part.seconds} onChange={(e) => setSecs(+e.target.value)} className={field} aria-label={t("vs_pg_seconds")} /></div>
          <div className="flex flex-wrap gap-1.5">
            <button disabled={busy} onClick={() => go("layer")} className={`${btn} bg-accent text-accent-fg`}>{t("vs_pg_make")}</button>
            <button disabled={busy} onClick={() => go("scene")} className={`${btn} bg-hover hover:bg-active`}>{t("vs_pg_make_scene")}</button>
          </div>
        </>}
      </div>
    );
  }
  return (
    <div className="space-y-2">
      <div className="relative"><Search size={13} className="absolute start-2 top-2.5 text-subtle" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("vs_pg_search")} aria-label={t("vs_pg_search")} className={`${field} !ps-7`} /></div>
      {!list ? <Loader2 size={16} className="animate-spin text-muted" /> : <span className="text-[11px] text-subtle">{t("vs_pg_count", { n: list.total || 0 })}</span>}
      <div className="grid grid-cols-2 gap-2">
        {(list?.items || []).slice(0, shown).map((x) => (
          <button key={x.name} title={x.description} onClick={() => { setName(x.name); setVals({}); setTexts({}); setSecs(0); setFiles({}); }} className="overflow-hidden rounded-xl border border-line bg-elev text-start hover:border-accent">
            <PartPicture x={x} />
            <span className="block truncate px-1.5 py-1 text-[11px]">{x.title || x.name}</span>
          </button>
        ))}
      </div>
      {list?.items.length > shown && <div ref={more} className="flex h-10 items-center justify-center"><Loader2 size={15} className="animate-spin text-muted" /></div>}
    </div>
  );
}

// whole templates (a new project from texts and pictures) and moving parts (a layer)
function Ready({ t, make, busy, tl, media, setErr }) {
  const [view, setView] = useState("templates");
  const [one, setOne] = useState(null);
  const [vals, setVals] = useState({});
  const [picked, setPicked] = useState([]);
  const d = useLoad("/api/video/programs/ready", setErr);
  const lang = document.documentElement.lang || "en";
  const set = (k, v) => setVals((o) => ({ ...o, [k]: v }));
  const open = (x) => { setOne(x); setVals(view === "parts" ? {} : { size: x.sizes.includes(tl.aspect) ? tl.aspect : x.sizes[0], theme: x.theme, music: x.music || "none" }); setPicked([]); };
  const title = (x) => (view === "templates" ? t(`vs_tp_${x.id.replaceAll("-", "_")}`) : x.id.replaceAll("-", " "));
  if (!d) return <Loader2 size={16} className="animate-spin text-muted" />;
  const themes = <div><span className={label}>{t("vs_f_theme")}</span><div className="flex flex-wrap gap-1.5">{Object.entries(d.themes || {}).map(([k, c]) => (
    <button key={k} title={k} aria-label={k} aria-pressed={(vals.theme || "night") === k} onClick={() => set("theme", k)} className={`flex overflow-hidden rounded-md border-2 ${(vals.theme || "night") === k ? "border-accent" : "border-line"}`}>
      {[c[3], c[0], c[1]].map((x, i) => <span key={i} className="h-6 w-3" style={{ background: x }} />)}</button>))}</div></div>;
  const text = (k, ph) => <div key={k}><span className={label}>{t(`vs_f_${k}`)}</span>{["items", "lines"].includes(k)
    ? <textarea rows={4} value={(vals[k] ?? "").replaceAll("|", "\n")} placeholder={ph} aria-label={t(`vs_f_${k}`)} onChange={(e) => set(k, e.target.value.replaceAll("\n", "|"))} className={`${field} resize-y`} />
    : k === "image" || k === "logo" ? <Select value={vals[k] || ""} onChange={(v) => set(k, v)} options={[{ value: "", label: "-" }, ...media.filter((m) => m.kind === "image").map((m) => ({ value: m.path, label: m.path }))]} />
      : <input value={vals[k] ?? ""} placeholder={ph} aria-label={t(`vs_f_${k}`)} onChange={(e) => set(k, e.target.value)} className={field} />}</div>;
  if (one && view === "parts") {
    const size = { "9:16": "9:16", "1:1": "1:1", "4:5": "4:5" }[tl.aspect] || "16:9";
    const go = (as) => make("ready", { name: one.id, comp: one.solid ? "solid" : "Main", values: { lang, size, ...vals } }, as);
    return (
      <div className="space-y-2">
        <Back t={t} name={title(one)} onClick={() => setOne(null)} />
        <img src={`/video-parts/${one.id}.webp`} alt="" className="mx-auto max-h-56 rounded-lg bg-[#667]" />
        {Object.entries(one.fields).map(([k, v]) => text(k, String(v).replaceAll("|", "\n")))}
        {themes}
        {one.place && <div><span className={label}>{t("vs_f_place")}</span><Select value={vals.place || one.place} onChange={(v) => set("place", v)} options={["top", "middle", "bottom"].map((v) => ({ value: v, label: t(`vs_f_${v}`) }))} /></div>}
        {one.seconds > 0 && <div><span className={label}>{t("vs_pg_seconds")}</span><input type="number" min={0.5} max={300} step={0.5} value={vals.seconds ?? one.seconds} onChange={(e) => set("seconds", e.target.value)} className={field} aria-label={t("vs_pg_seconds")} /></div>}
        <div className="flex flex-wrap gap-1.5">
          <button disabled={busy} onClick={() => go("layer")} className={`${btn} bg-accent text-accent-fg`}>{t("vs_pg_make")}</button>
          {one.solid && <button disabled={busy} onClick={() => go("scene")} className={`${btn} bg-hover hover:bg-active`}>{t("vs_pg_make_scene")}</button>}
        </div>
      </div>
    );
  }
  if (one) {
    const usable = media.filter((m) => (one.talk ? m.kind === "video" : m.kind !== "audio"));
    const toggle = (p) => setPicked((o) => (o.includes(p) ? o.filter((x) => x !== p) : one.talk ? [p] : [...o, p]));
    return (
      <div className="space-y-2">
        <Back t={t} name={title(one)} onClick={() => setOne(null)} />
        <img src={`/video-parts/t-${one.id}.webp`} alt="" className="mx-auto max-h-56 rounded-lg bg-[#667]" />
        {one.id !== "youtube-end" && <div><span className={label}>{t(one.talk ? "vs_f_talk" : "vs_f_media")}</span>
          {!usable.length && <p className="text-[11.5px] text-subtle">{t("vs_f_no_media")}</p>}
          <div className="flex max-h-32 flex-wrap gap-1 overflow-y-auto">{usable.map((m) => (
            <button key={m.path} aria-pressed={picked.includes(m.path)} onClick={() => toggle(m.path)} title={m.path} className={`max-w-full truncate rounded-md border px-1.5 py-0.5 text-[11px] ${picked.includes(m.path) ? "border-accent bg-active" : "border-line text-muted hover:bg-hover"}`}>
              {picked.includes(m.path) && !one.talk ? `${picked.indexOf(m.path) + 1}. ` : ""}{m.path.split("/").pop()}</button>))}</div></div>}
        {["title", "sub", "brand", ...(one.talk ? [] : ["items", "price", "old"]), "cta", "logo"].map((k) => text(k, k === "items" ? t("vs_f_items_ph") : ""))}
        <div><span className={label}>{t("vs_f_size")}</span><Select value={vals.size} onChange={(v) => set("size", v)} options={d.sizes.map((v) => ({ value: v, label: v }))} /></div>
        {themes}
        <div><span className={label}>{t("vs_f_music")}</span><Select value={vals.music} onChange={(v) => set("music", v)} options={[{ value: "none", label: "-" }, ...d.music.map((v) => ({ value: v, label: t(`vs_music_${v}`) })), ...media.filter((m) => m.kind === "audio").map((m) => ({ value: m.path, label: m.path }))]} /></div>
        <button disabled={busy || (one.talk && !picked.length)} onClick={() => make("ready", { name: one.id, comp: "template", values: { lang, ...vals, media: picked.join("|") } }, "project")} className={`${btn} inline-flex items-center gap-1.5 bg-accent text-accent-fg`}>{busy && <Loader2 size={13} className="animate-spin" />}{t(busy ? "vs_pg_busy" : "vs_tp_make")}</button>
        <p className="text-[11px] text-subtle">{t("vs_tp_note")}</p>
      </div>
    );
  }
  const rows = (view === "templates" ? d.templates : d.parts.filter((p) => p.kind !== "caption")) || [];
  return (
    <div className="space-y-2">
      <div className="flex gap-1">{["templates", "parts"].map((v) => <button key={v} aria-pressed={view === v} onClick={() => setView(v)} className={`rounded-md px-2 py-0.5 text-[11.5px] ${view === v ? "bg-active font-medium" : "text-muted hover:bg-hover"}`}>{t(`vs_tp_${v}`)}</button>)}</div>
      <div className="grid grid-cols-2 gap-2">
        {rows.map((x) => (
          <button key={x.id} title={title(x)} onClick={() => open(x)} className="overflow-hidden rounded-xl border border-line bg-elev text-start hover:border-accent">
            <img src={`/video-parts/${view === "templates" ? "t-" : ""}${x.id}.webp`} alt="" loading="lazy" className="aspect-square w-full bg-[#667] object-contain" />
            <span className="block truncate px-1.5 py-1 text-[11px]">{title(x)}</span>
          </button>
        ))}
      </div>
    </div>
  );
}

function Ask({ t, onAsk, wrap }) {
  const [idea, setIdea] = useState("");
  return (
    <div className="space-y-1.5">
      <textarea value={idea} onChange={(e) => setIdea(e.target.value)} rows={3} placeholder={t("vs_pg_idea")} aria-label={t("vs_pg_idea")} className={`${field} resize-none`} />
      <button disabled={!idea.trim()} onClick={() => { onAsk(wrap(idea.trim())); setIdea(""); }} className={`${btn} bg-accent text-accent-fg`}><Bot size={13} />{t("vs_pg_ask")}</button>
    </div>
  );
}

function Compositions({ t, make, busy, onAsk, setErr }) {
  const [project, setProject] = useState("");
  const [comp, setComp] = useState(null);
  const [vals, setVals] = useState({});
  const list = useLoad("/api/video/programs/remotion", setErr);
  const comps = useLoad(project ? `/api/video/programs/remotion?name=${project}` : "", setErr);
  return (
    <div className="space-y-2">
      {!list && <Loader2 size={16} className="animate-spin text-muted" />}
      {list?.items.length === 0 && <p className="text-[12px] text-muted">{t("vs_pg_no_project")}</p>}
      {list?.items.length > 0 && <Select value={project} onChange={(v) => { setProject(v); setComp(null); setVals({}); }} options={[{ value: "", label: "-" }, ...list.items.map((p) => ({ value: p, label: p }))]} />}
      {project && !comps && <Loader2 size={16} className="animate-spin text-muted" />}
      {project && (comps?.items || []).map((c) => (
        <button key={c.id} onClick={() => { setComp(c); setVals({}); }} className={`block w-full rounded-lg border px-2 py-1.5 text-start text-[12px] ${comp?.id === c.id ? "border-accent" : "border-line hover:bg-hover"}`}>
          {c.id} <span className="text-muted">{c.width}x{c.height} · {(c.durationInFrames / c.fps).toFixed(1)} s</span></button>
      ))}
      {comp && Object.entries(comp.defaultProps || {}).filter(([, v]) => ["string", "number", "boolean"].includes(typeof v)).map(([k, v]) => (
        <div key={k}><span className={label}>{k}</span><Value id={k} spec={{ type: typeof v, default: v }} value={vals[k]} onChange={(x) => setVals((o) => ({ ...o, [k]: x }))} /></div>
      ))}
      {comp && <button disabled={busy} onClick={() => make("remotion", { name: project, comp: comp.id, values: { ...comp.defaultProps, ...vals } }, "scene")} className={`${btn} bg-accent text-accent-fg`}>{t("vs_pg_make_scene")}</button>}
      <Ask t={t} onAsk={onAsk} wrap={(idea) => t("vs_pg_ask_remotion", { idea })} />
    </div>
  );
}

function Montage({ t, make, busy, media, sel, onAsk, setErr }) {
  const [view, setView] = useState("tools");
  const [tool, setTool] = useState(null);
  const [vals, setVals] = useState({});
  const [line, setLine] = useState("");
  const d = useLoad("/api/video/programs/openmontage", setErr);
  // tools that work on one file of the media list; the others belong to whole productions, which the model runs
  const tools = (d?.items || []).filter((x) => x.input_schema?.properties?.input_path);
  if (tool) {
    const s = tool.input_schema;
    const need = s.required || [];
    const simple = Object.entries(s.properties).filter(([k, v]) => k !== "output_path" && (need.includes(k) || ["string", "number", "integer", "boolean"].includes(v.type)));
    return (
      <div className="space-y-2">
        <Back t={t} name={tool.name.replaceAll("_", " ")} onClick={() => setTool(null)} />
        <p className="text-[11.5px] leading-snug text-muted">{tool.about}</p>
        {simple.map(([k, v]) => <div key={k}><span className={label} title={v.description}>{k.replaceAll("_", " ")}{need.includes(k) ? " *" : ""}</span><Value id={k} spec={v} value={vals[k]} media={media} onChange={(x) => setVals((o) => ({ ...o, [k]: x }))} /></div>)}
        <button disabled={busy || need.some((k) => k !== "output_path" && (vals[k] ?? s.properties[k]?.default ?? "") === "")} className={`${btn} bg-accent text-accent-fg`}
          onClick={() => make("openmontage", { name: tool.name, values: Object.fromEntries(Object.entries(vals).filter(([, v]) => v !== "" && v !== undefined)) }, "scene")}><Play size={13} />{t("vs_pg_run")}</button>
      </div>
    );
  }
  return (
    <div className="space-y-2">
      <div className="flex gap-1">{["tools", "lines"].map((v) => <button key={v} onClick={() => setView(v)} className={`rounded-md px-2 py-0.5 text-[11.5px] ${view === v ? "bg-active font-medium" : "text-muted hover:bg-hover"}`}>{t(`vs_pg_${v}`)}</button>)}</div>
      {!d && <Loader2 size={16} className="animate-spin text-muted" />}
      {view === "tools" && tools.map((x) => (
        <button key={x.name} onClick={() => { setTool(x); setVals(sel?.src ? { input_path: sel.src } : {}); }} className="block w-full rounded-lg border border-line px-2 py-1.5 text-start hover:bg-hover">
          <span className="block text-[12.5px]">{x.name.replaceAll("_", " ")}</span><span className="line-clamp-2 text-[11px] text-muted">{x.about}</span></button>
      ))}
      {view === "lines" && d && <>
        <Select value={line} onChange={setLine} options={[{ value: "", label: "-" }, ...(d.pipelines || []).map((p) => ({ value: p.id, label: p.id }))]} />
        {line && <p className="text-[11.5px] leading-snug text-muted">{d.pipelines.find((p) => p.id === line)?.about}</p>}
        {line && <Ask t={t} onAsk={onAsk} wrap={(idea) => t("vs_pg_ask_line", { line, idea })} />}
      </>}
    </div>
  );
}
