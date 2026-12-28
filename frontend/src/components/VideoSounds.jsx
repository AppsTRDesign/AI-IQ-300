import { useEffect, useRef, useState } from "react";
import { Loader2, Pause, Play, Plus, Sparkles, X } from "lucide-react";
import { api } from "../lib/api";
import { formatPercent } from "../lib/fileTypes";
import Select from "./Select";

const FX = ["telephone", "radio", "megaphone", "walkie-talkie", "robot", "cyborg", "alien", "monster", "demon", "giant", "chipmunk", "child", "older", "whisper",
  "cave", "hall", "bathroom", "stadium", "underwater", "next-room", "dream", "thoughts", "old-record", "video-game", "choir", "announcer"]; // backend voice/voicefx.py
const field = "w-full min-w-0 rounded-lg border border-line bg-surface px-2 py-1.5 text-[12px] outline-none focus:border-accent";

// a character over a voice: value {fx, fx_amount}
export function FxSelect({ t, value, onChange }) {
  const amount = value.fx_amount ?? 0.6;
  return (
    <div className="space-y-1.5 text-[11.5px] text-muted">
      <div className="flex items-center gap-2"><span className="w-20 shrink-0">{t("vs_fx")}</span>
        <div className="min-w-0 flex-1"><Select size="sm" value={value.fx || ""} onChange={(v) => onChange({ fx: v || undefined })} ariaLabel={t("vs_fx")}
          options={[{ value: "", label: t("vs_fx_none") }, ...FX.map((k) => ({ value: k, label: t(`vs_fx_${k.replace(/-/g, "_")}`) }))]} /></div></div>
      {value.fx && <div className="flex items-center gap-2"><span className="w-20 shrink-0">{t("vs_fx_amount")}</span>
        <input type="range" min={0} max={1} step={0.05} value={amount} aria-label={t("vs_fx_amount")} onChange={(e) => onChange({ fx_amount: +e.target.value })} className="min-w-0 flex-1" />
        <span className="w-10 text-end font-mono tabular-nums">{formatPercent(amount * 100)}</span></div>}
    </div>
  );
}

// built-in effects, free recordings, ElevenLabs: listen, then add at the playhead
export function SoundsPanel({ t, st, onAdd, onClose }) {
  const [info, setInfo] = useState(null);
  const [q, setQ] = useState("");
  const [rows, setRows] = useState(null);
  const [busy, setBusy] = useState("");
  const [playing, setPlaying] = useState("");
  const audio = useRef(null);
  useEffect(() => {
    api.get("/api/sounds").then(setInfo).catch((e) => st.notify(t("vs_lib_failed"), "error", e.message));
    return () => audio.current?.pause();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const play = (id, url) => {
    audio.current?.pause();
    if (playing === id) { setPlaying(""); return; }
    const a = new Audio(url);
    a.onended = () => setPlaying("");
    audio.current = a;
    a.play().catch(() => setPlaying(""));
    setPlaying(id);
  };
  const add = async (id, body, volume) => {
    setBusy(id);
    try { onAdd(await api.post(st.fileApi("/sounds"), body), volume); audio.current?.pause(); setPlaying(""); }
    catch (e) { st.notify(t("vs_lib_failed"), "error", e.message); }
    setBusy("");
  };
  const search = async () => {
    if (!q.trim()) return;
    setBusy("search");
    try { setRows((await api.get(`/api/sounds/search?q=${encodeURIComponent(q.trim())}`)).items); }
    catch (e) { st.notify(t("vs_lib_failed"), "error", e.message); }
    setBusy("");
  };
  const groups = [...new Set((info?.sounds || []).map((s) => s.group))];
  const spin = <Loader2 size={12} className="animate-spin" />;
  return (
    <div className="space-y-3">
      <div className="flex items-center"><h3 className="me-auto text-[13px] font-semibold">{t("vs_sounds")}</h3>
        <button onClick={onClose} aria-label={t("close")} className="rounded-lg p-1 text-muted hover:bg-hover"><X size={15} /></button></div>
      <div className="space-y-1.5">
        <div className="flex gap-1.5">
          <input className={field} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === "Enter" && search()} placeholder={t("vs_snd_search")} aria-label={t("vs_snd_search")} />
          <button onClick={search} disabled={!!busy || !q.trim()} className="shrink-0 rounded-lg bg-accent px-2.5 text-[12px] text-accent-fg disabled:opacity-50">{busy === "search" ? spin : t("vs_lib_go")}</button>
        </div>
        {info?.elevenlabs && <button onClick={() => add("eleven", { prompt: q.trim() })} disabled={!!busy || !q.trim()}
          className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-hover py-1.5 text-[12px] hover:bg-active disabled:opacity-50">{busy === "eleven" ? spin : <Sparkles size={13} />}{t("vs_snd_eleven")}</button>}
        {rows && rows.length === 0 && <div className="text-center text-[11.5px] text-muted">{t("vs_snd_none")}</div>}
        {rows?.length > 0 && <div className="max-h-56 space-y-1 overflow-y-auto">
          {rows.map((r) => (
            <div key={r.url} className="flex items-center gap-1.5 rounded-lg px-1 py-1 text-[11.5px] hover:bg-hover">
              <button onClick={() => play(r.url, r.url)} aria-label={t("vl_listen")} className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-hover">{playing === r.url ? <Pause size={11} /> : <Play size={11} className="ms-0.5" />}</button>
              <span className="min-w-0 flex-1"><span className="block truncate font-medium">{r.title}</span><span className="block truncate text-[10.5px] text-subtle">{r.creator} · {r.license} · {r.duration} s</span></span>
              <button onClick={() => add(r.url, { row: r })} disabled={!!busy} className="shrink-0 rounded-md bg-accent/15 px-1.5 py-0.5 text-[11px] text-accent">{busy === r.url ? spin : t("vs_snd_add")}</button>
            </div>))}
        </div>}
      </div>
      {!info && <div className="grid place-items-center py-6 text-muted">{spin}</div>}
      {groups.map((g) => (
        <div key={g}>
          <h4 className="mb-1 text-[11.5px] font-semibold text-muted">{t(`vs_snd_${g}`)}</h4>
          <div className="grid grid-cols-2 gap-1">
            {info.sounds.filter((s) => s.group === g).map((s) => (
              <div key={s.id} className="flex min-w-0 items-center gap-1 rounded-lg bg-hover/60 ps-1 text-[11.5px]">
                <button onClick={() => play(s.id, `/api/sounds/${s.id}.wav`)} aria-label={`${t("vl_listen")}: ${t(`vs_sn_${s.id.replace(/-/g, "_")}`)}`}
                  className="flex min-w-0 flex-1 items-center gap-1 py-1.5 text-start">{playing === s.id ? <Pause size={11} className="shrink-0 text-accent" /> : <Play size={11} className="shrink-0" />}
                  <span className="truncate">{t(`vs_sn_${s.id.replace(/-/g, "_")}`)}</span></button>
                <button onClick={() => add(s.id, { name: s.id }, g === "place" ? 0.3 : 0.6)} disabled={!!busy} title={t("vs_snd_add")} aria-label={`${t("vs_snd_add")}: ${t(`vs_sn_${s.id.replace(/-/g, "_")}`)}`}
                  className="grid h-7 w-7 shrink-0 place-items-center rounded-lg text-accent hover:bg-active">{busy === s.id ? spin : <Plus size={13} />}</button>
              </div>))}
          </div>
        </div>))}
    </div>
  );
}
