import { memo, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Box, Building2, Check, Home, CalendarDays, List, Loader2, Settings2, Users, Volume2, VolumeX, WifiOff, X } from "lucide-react";
import { api } from "../lib/api";
import { useStore, useT } from "../lib/store";
import { applyOffice, crewOf, feedLine, floorFrom, floorsOf, keyOf, roleName, roleOf, running, shortModel, tagOf } from "../office/state";
import { formatPercent } from "../lib/fileTypes";
import { hush, play } from "../office/sound";
import { useSounds } from "./office/useSounds";
import { Popover, Toggle, enterKey } from "./ui";
import Board from "./office/Board";
import Chat from "./office/Chat";
import { JobTabs, Past, bringBack, markSeen, useJobs } from "./office/Jobs";
import Person from "./office/Person";
import { FileWhere } from "./Markdown";
import Team from "./office/Team";
import { Face, RoleChip, TEXT, agentName, say, useDark } from "./office/bits";

// The virtual office: a room where the user's own team works, its chat, its board and its people. Everything on it is what
// the server reports (office/state.js); the 3D room is loaded with the page and freed with it.

/* ---------- the room ---------- */
const Room = memo(function Room({ floorId, people, handoffs, screens, dark, quality, still, onPick, onFail, onWay, api: handle }) {
  const canvas = useRef(null), stage = useRef(null), tags = useRef(new Map()), latest = useRef(null);
  const t = useT();
  const [ready, setReady] = useState(false), [away, setAway] = useState(false), [said, setSaid] = useState({}), heard = useRef(null), line = useRef([]), timer = useRef(0);
  useEffect(() => { // what somebody says now stands over the head for a moment
    const first = heard.current?.id !== floorId, seen = first ? new Set() : heard.current.seen, fresh = first ? [] : handoffs.filter((h) => !seen.has(h.id) && ["say", "message", "ask", "decide"].includes(h.kind));
    handoffs.forEach((h) => seen.add(h.id)); heard.current = { id: floorId, seen };
    line.current = first ? [] : [...line.current, ...fresh].slice(-8);
    const next = () => { // one after the other, as people speak
      const h = line.current.shift();
      timer.current = h ? setTimeout(next, line.current.length ? 2600 : 6000) : 0;
      setSaid(h ? { [h.from]: { text: h.text, ask: h.kind === "ask" } } : {});
    };
    if (fresh.length && !timer.current) next();
  }, [floorId, handoffs]);
  useEffect(() => () => clearTimeout(timer.current), []);
  latest.current = { floorId, people, handoffs, screens, onPick, onFail, onWay };
  const place = useCallback((list) => { // name tags follow their person; two at their desks that would cover each other move apart. Whoever walks past moves nobody's tag and keeps the own one over the head: it goes behind the others (user, 2026-12-26)
    const put = [], wide = canvas.current?.clientWidth || 0;
    for (const [id, x, y, front, leaving, loose] of list.sort((a, b) => a[5] - b[5] || b[2] - a[2])) {
      const el = tags.current.get(id);
      if (!el) continue;
      let top = y;
      const w = el.offsetWidth || 90, h = el.offsetHeight || 34;
      if (!loose) for (const o of put) if (Math.abs(o.x - x) < (o.w + w) / 2 && Math.abs(o.y - top) < h && y - (o.y - h - 2) < 2.2 * h) top = o.y - h - 2; // never far from its person
      top = Math.max(top, h + 2);
      if (loose) el.dataset.under = put.some((o) => Math.abs(o.x - x) < (o.w + w) / 2 - 4 && Math.abs(o.y - top) < h - 4) ? "1" : "";
      else { put.push({ x, y: top, w }); el.dataset.under = ""; }
      el.style.transform = `translate(${x.toFixed(1)}px, ${top.toFixed(1)}px) translate(-50%, -100%)`;
      el.dataset.low = top - h < 74 ? "1" : ""; // no room above: what the person says hangs under the name
      el.style.setProperty("--shift", `${wide > 230 ? Math.round(Math.max(108 - x, Math.min(0, wide - 108 - x))) : 0}px`);
      el.style.visibility = front && !leaving ? "visible" : "hidden";
    }
  }, []);
  useEffect(() => {
    let gone = false, ro = null;
    import("../office/stage").then(({ Stage, canDraw }) => {
      if (gone) return;
      if (!canDraw()) return latest.current.onFail();
      try { stage.current = new Stage(canvas.current, { dark, quality, still, on: { tags: place, pick: (id) => latest.current.onPick(id), lost: () => latest.current.onFail(), way: (ids) => latest.current.onWay(ids), away: (v) => { if (!gone) setAway(v); }, sound: (name, pan, long) => play(name, { pan, long }), ready: () => { if (!gone) setReady(true); } } }); }
      catch (e) { console.error(e); return latest.current.onFail(); }
      handle.current = stage.current;
      canvas.current.__office = stage.current;
      ro = new ResizeObserver(() => stage.current?.resize()); ro.observe(canvas.current); stage.current.resize();
      const l = latest.current;
      stage.current.setState({ id: l.floorId, people: l.people, handoffs: l.handoffs }, l.screens);
    }).catch((e) => { console.error(e); if (!gone) latest.current.onFail(); });
    return () => { gone = true; latest.current.onWay(""); ro?.disconnect(); stage.current?.dispose(); stage.current = null; handle.current = null; };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { stage.current?.setDark(dark); }, [dark]);
  useEffect(() => { stage.current?.setQuality(quality); }, [quality]);
  useEffect(() => { if (stage.current) { stage.current.still = still; stage.current.wake(true); } }, [still]);
  useEffect(() => { stage.current?.setState({ id: floorId, people, handoffs }, screens); }, [floorId, people, handoffs, screens]);
  return (
    <div className="absolute inset-0 overflow-hidden [container-type:size]" dir="ltr">
      <canvas ref={canvas} className="h-full w-full cursor-grab touch-none outline-none active:cursor-grabbing" aria-label={t("office")} />
      {!ready && <div className="absolute inset-0 grid place-items-center text-subtle"><Loader2 size={22} className="animate-spin" /></div>}
      {people.map((p) => (
        <button key={p.id} ref={(el) => { if (el) tags.current.set(p.id, el); else tags.current.delete(p.id); }} onClick={() => onPick(p.id)} dir="auto"
          style={{ visibility: "hidden" }}
          className={`group absolute left-0 top-0 max-w-[168px] ${said[p.id] ? "z-10" : p.free ? "" : "z-[1]"} text-start leading-tight outline-none transition-opacity duration-200 data-[under=1]:opacity-0 ${p.free ? "rounded-full bg-panel/75 px-2 py-0.5 hover:bg-panel" : `flex items-center gap-1.5 rounded-full border bg-panel py-[3px] pe-2.5 ps-[3px] shadow-[0_2px_8px_rgb(0_0_0/0.14)] ${p.picked ? "border-accent" : p.waiting === "approval" ? "border-warn" : "border-line/70"} hover:border-accent`}`}>
          {!p.free && <><span className={`absolute -bottom-[4.5px] left-1/2 h-2 w-2 -translate-x-1/2 rotate-45 border-b border-r bg-panel ${p.picked ? "border-accent" : p.waiting === "approval" ? "border-warn" : "border-line/70"}`} /><Face look={p.look} size={24} state={p.state} className="[@container_(max-height:210px)]:hidden" /></>}
          <span className="relative block min-w-0">
          <span className={`block truncate text-[11.5px] ${p.free ? "font-medium text-muted" : "font-semibold"}`}>{p.name}</span>
          {(p.tag || p.words) && !p.free && <span className={`block truncate text-[10.5px] font-medium [@container_(max-height:210px)]:hidden ${TEXT[p.state] || "text-muted"}`}>{p.tag || p.words}</span>}
          </span>
          {said[p.id] && <span className={`fade-in absolute bottom-full left-1/2 mb-1.5 w-[200px] -translate-x-1/2 group-data-[low=1]:bottom-auto group-data-[low=1]:top-full group-data-[low=1]:mt-1.5 rounded-xl px-2.5 py-1.5 text-start text-[11px] font-normal leading-snug shadow-lg ${said[p.id].ask ? "bg-warn text-white" : "bg-accent text-accent-fg"}`} style={{ marginLeft: "var(--shift, 0px)" }} dir="auto"><span className="line-clamp-3">{said[p.id].text.replace(/[`*#]/g, "")}</span></span>}
        </button>
      ))}
      {ready && away && <button type="button" dir="auto" onClick={() => { onPick(null); stage.current?.home(); }} className="fade-in absolute bottom-3 left-1/2 z-10 flex h-9 -translate-x-1/2 items-center gap-2 whitespace-nowrap rounded-full border border-line bg-elev px-4 text-[12.5px] font-medium shadow-md hover:bg-hover"><Home size={15} className="text-accent" />{t("office_home")}</button>}
    </div>
  );
});

function PersonCard({ p, onClick }) {
  return (
    <div role="button" tabIndex={0} onClick={onClick} onKeyDown={enterKey(onClick)} className={`flex cursor-pointer items-center gap-3 rounded-2xl border bg-elev p-3 text-start transition hover:shadow-md ${p.waiting === "approval" ? "border-warn/60" : "border-line"}`}>
      <Face look={p.look} size={46} state={p.free ? undefined : p.state} />
      <div className="min-w-0 flex-1 leading-snug"><div className="flex min-w-0 items-center gap-1.5"><span className="truncate text-[13.5px] font-medium">{p.name}</span>{p.job && <RoleChip role={p.role} name={p.job} />}</div><div className={`truncate text-[12px] ${TEXT[p.state] || "text-subtle"}`}>{p.words}</div><div className="truncate font-mono text-[10.5px] text-subtle" dir="ltr">{shortModel(p.model)}</div></div>
    </div>
  );
}

function SoundPart({ on, volume, voices }) { // moving the slider lets the user hear how loud it is
  const t = useT(), st = useStore.getState(), timer = useRef(0);
  const set = (v) => { st.setPref("officeVolume", v); clearTimeout(timer.current); timer.current = setTimeout(() => play("tick"), 160); };
  return (
    <div className="mt-1 border-t border-line px-2.5 py-2 text-[13px]">
      <label className="flex items-center gap-2"><span className="flex-1">{t("ofc_sound")}</span><Toggle checked={on} label={t("ofc_sound")} onChange={(v) => { st.setPref("officeSound", v); if (v) setTimeout(() => play("start"), 60); }} /></label>
      {on && <div className="mt-2 flex items-center gap-2.5"><Volume2 size={14} className="shrink-0 text-subtle" /><input type="range" className="slider min-w-0 flex-1" min={10} max={100} step={5} value={volume} aria-label={t("ofc_volume")} onChange={(e) => set(Number(e.target.value))} /><span className="w-9 text-end text-[11.5px] tabular-nums text-subtle">{formatPercent(volume)}</span></div>}
      <p className="mt-1.5 text-[11.5px] leading-snug text-subtle">{t("ofc_sound_hint")}</p>
      {on && <><label className="mt-2.5 flex items-center gap-2"><span className="flex-1">{t("ofc_talking")}</span><Toggle checked={voices} label={t("ofc_talking")} onChange={(v) => st.setPref("officeVoices", v)} /></label>
        <p className="mt-1.5 text-[11.5px] leading-snug text-subtle">{t("ofc_talking_hint")}</p></>}
    </div>
  );
}

function GraphicsMenu({ quality, walk, sound, volume, voices }) {
  const t = useT(), st = useStore.getState(), [open, setOpen] = useState(false);
  return (
    <div className="relative">
      <button onClick={() => setOpen(!open)} title={t("ofc_view_sound")} className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-hover"><Settings2 size={16} /></button>
      {open && (
        <Popover onClose={() => setOpen(false)} className="end-0 top-full mt-1 w-[260px]">
          <div className="px-2.5 pb-1 pt-1.5 text-xs font-medium text-subtle">{t("office_graphics")}</div>
          {["auto", "high", "medium", "low"].map((q) => <button key={q} onClick={() => st.setPref("officeQuality", q)} className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-start text-[13px] hover:bg-hover"><span className="flex-1">{t(`office_q_${q}`)}</span>{quality === q && <Check size={14} className="text-accent" />}</button>)}
          <label className="mt-1 flex items-center gap-2 border-t border-line px-2.5 py-2 text-[13px]"><span className="flex-1">{t("office_walk")}</span><Toggle checked={walk} label={t("office_walk")} onChange={(v) => st.setPref("officeWalk", v)} /></label>
          <SoundPart on={sound} volume={volume} voices={voices} />
        </Popover>
      )}
    </div>
  );
}

const calm = () => typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
const TABS = [["room", Building2, "ofc_tab_room"], ["board", CalendarDays, "ofc_tab_board"], ["team", Users, "ofc_tab_team"]];

/* ---------- a recording of a real task, for a first look: it is played on this page only ---------- */
function useDemo(lang) {
  const [demo, setDemo] = useState(null), timers = useRef([]);
  const stop = useCallback(() => { timers.current.forEach(clearTimeout); timers.current = []; setDemo(null); }, []);
  useEffect(() => stop, [stop]);
  const play = useCallback(async () => {
    const files = import.meta.glob("../office/demo/*.json"), one = files[`../office/demo/${lang}.json`] || files["../office/demo/en.json"];
    if (!one) return;
    const { team, events } = (await one()).default, t0 = events[0].at, gap = Date.now() / 1000 - t0;
    stop();
    const shift = (x) => (Array.isArray(x) ? x.map(shift) : x && typeof x === "object" ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, ["at", "since", "started", "ended"].includes(k) && v ? v + gap : shift(v)])) : x);
    let state = { floors: {}, team, tasks: {}, plans: [], ready: true };
    setDemo(state);
    timers.current = events.map((e) => setTimeout(() => { state = applyOffice(state, "delta", shift(e.p)); setDemo(state); }, (e.at - t0) * 1000));
  }, [lang, stop]);
  return [demo, play, stop];
}
export const HAS_DEMO = Object.keys(import.meta.glob("../office/demo/*.json")).length > 0;

export default function OfficeView() {
  const t = useT(), st = useStore.getState();
  const real = useStore((s) => s.office), pick = useStore((s) => s.officeFloor), connected = useStore((s) => s.connected), dark = useDark(), cli = useStore((s) => s.cliAgents);
  const lang = useStore((s) => s.prefs.lang) || "tr", prefs = useStore((s) => s.prefs), pool = useStore((s) => s.settings?.multi_model), active = useStore((s) => s.settings?.active_model);
  const [tab, setTab] = useState("room"), [flat, setFlat] = useState(false), [failed, setFailed] = useState(false), [who, setWho] = useState(null), [able, setAble] = useState({}), [kept, setKept] = useState(null), [idle, setIdle] = useState(false);
  const [demo, playDemo, stopDemo] = useDemo(lang), stage = useRef(null), office = demo || real, team = office.team;
  const floors = useMemo(() => floorsOf(office), [office]), busy = floors.filter(running).length;
  // "task:<id>" is a task of the board: its floor while it is there, else what its chat has kept of it
  const sid = !demo && pick.startsWith("talk:") ? pick.slice(5) : "", [jobs, older] = useJobs(), [listing, setList] = useState(false), [past, setPastOpen] = useState(false);
  const tid = !demo && pick.startsWith("task:") ? pick.slice(5) : "", task = tid ? real.tasks[tid] : null, open = tid || sid ? floors.find((f) => (tid ? f.meta.task === tid : f.meta.session === sid)) : null, key = tid || sid;
  useEffect(() => {
    if (!key || open) return setKept(null);
    let gone = false;
    api.get(tid ? `/api/office/tasks/${tid}` : `/api/office/talk/${sid}`).then((r) => { if (gone) return; if (r.floor || tid) setKept(r.floor ? { key, floor: r.floor } : null); else st.openSession(sid); /* nothing was answered in it yet */ }).catch((e) => { if (!gone) { if (!tid || useStore.getState().office.tasks[tid]) say(e); /* deleted a moment ago: nothing to say */ useStore.setState({ officeFloor: "" }); } });
    return () => { gone = true; };
  }, [key, Boolean(open), task?.state]); // eslint-disable-line react-hooks/exhaustive-deps
  const old = useMemo(() => (kept && kept.key === key && team ? floorFrom(kept.floor, team) : null), [kept, key, team]);
  const floor = demo ? floors[0] || null : key ? open || old : idle ? null : office.floors[pick] || floors[0] || null;
  const here = useMemo(() => { // a bare file name in the task's talk is the task's own file (finding 1406)
    const known = [...new Set([...Object.values(floor?.people || {}), ...Object.values(floor?.left || {}), ...(floor?.handoffs || [])].flatMap((x) => [...(x.files || []), ...(x.plan || [])]).filter((f) => typeof f === "string"))];
    return { sid: floor?.meta?.session || "", where: (p) => (p.includes("/") ? p : known.find((f) => f.endsWith(`/${p}`)) || p) };
  }, [floor]);
  useEffect(() => { if (busy) setIdle(false); }, [busy]);
  const ended = !demo && floor && !running(floor) ? floor.meta.ended || 0 : 0;
  useEffect(() => { if (ended && !document.hidden) markSeen(floor.meta.task ? `task:${floor.meta.task}` : floor.meta.id, ended); }, [ended, floor?.meta.id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (pick) { setTab("room"); setWho(null); } setList(false); }, [pick]);
  useEffect(() => { api.get("/api/office").then((r) => setAble(r.able || {})).catch(() => {}); }, [busy, pool, active, team]);
  const as = floor?.meta.task ? office.tasks[floor.meta.task]?.as : undefined;
  const crew = useMemo(() => (floor ? crewOf(floor, team, t, as) : []), [floor, team, as, t]);
  const person = crew.find((p) => p.id === who) || null;
  useEffect(() => { if (who && !person) setWho(null); }, [who, person]);
  const want = useStore((s) => s.officeWho); // asked from the chat's task board: the lead had no way to its detail (finding 1430)
  useEffect(() => {
    if (!want || !crew.length) return;
    const p = want === "lead" ? crew.find((x) => x.lead) : crew.find((x) => x.id === want || x.card === want);
    if (p) { setWho(p.id); setTab("room"); }
    useStore.setState({ officeWho: "" });
  }, [want, crew]);

  // the opening: everybody sits in the meeting room while the lead plans; it hands the parts out there, then they go to their desks
  const gather = floor && running(floor) ? (floor.meta.gather || []).join(" ") : "", fid = floor?.meta.id || "", [held, setHeld] = useState({ id: "", who: "" });
  useEffect(() => {
    if (gather) { setHeld({ id: fid, who: gather }); return undefined; }
    const id = setTimeout(() => setHeld({ id: "", who: "" }), 6500);
    return () => clearTimeout(id);
  }, [gather, fid]);
  const room = gather || (held.id === fid && crew.some((p) => !p.lead) ? held.who : "");
  // from the meeting to the desk: the work goes on behind the scenes, what it says shows once the person sits
  const [way, setWay] = useState(""), away = useMemo(() => (gather ? [] : [...new Set([...room.split(" "), ...way.split(" ")])].filter(Boolean)), [gather, room, way]);
  const people = useMemo(() => {
    const sit = room ? room.split(" ") : [], inRoom = (p) => sit.length > 0 && (p.lead || sit.includes(p.id));
    const out = crew.map((p) => (inRoom(p) ? { ...p, meet: true, chair: sit.indexOf(p.id) } : p)).map((p) => { const w = p.meet ? t("office_act_meet") : away.includes(p.id) ? t("ofc_way") : tagOf(p, t); return { ...p, words: w, tag: w, away: !p.meet && away.includes(p.id), picked: p.id === who }; }), here = new Set(out.map((p) => p.id));
    (floor?.meta.guests || []).filter((p) => sit.includes(p.id) && !here.has(p.id)).forEach((p) => out.push({ id: p.id, meet: true, chair: sit.indexOf(p.id), seat: sit.indexOf(p.id), look: p.look, name: p.name, role: null, job: "", model: "", words: t("office_act_meet"), tag: t("office_act_meet"), state: "working", act: "meet", nfiles: 0 })); // multi-agent mode: who will do the parts
    // who sat in the meeting and got no part takes a break in the room; it had walked out of the door (user, 2026-12-26)
    if (!sit.length && crew.some((p) => !p.lead)) (floor?.meta.guests || []).filter((p) => !here.has(p.id)).forEach((p, i) => out.push({ id: p.id, free: true, seat: 6 - i, look: p.look, name: p.name, role: null, job: "", model: "", words: t("ofc_ready_state"), state: "ready" }));
    if (!out.some((p) => p.lead) && team) out.push({ id: "lead", lead: true, seat: 0, look: team.lead.look, name: team.lead.name, job: t("office_lead"), model: active, words: t("ofc_ready_state"), tag: "", state: "ready", nfiles: 0 });
    (team?.people || []).filter((p) => (p.on || sit.includes(p.id)) && !here.has(p.id)).slice(0, 7).forEach((p, i) => { const a = able[p.id], r = roleOf(team, p.role), k = sit.indexOf(p.id); if (k >= 0) { out.push({ id: p.id, meet: true, chair: k, seat: i, look: p.look, name: p.name, role: r, job: roleName(r, t), model: agentName(p.agent, cli, t), words: t("office_act_meet"), tag: t("office_act_meet"), state: "working", act: "meet", nfiles: 0 }); return; } out.push({ id: p.id, free: true, seat: i, look: p.look, name: p.name, role: r, job: roleName(r, t), model: agentName(p.agent, cli, t), words: a?.ok === false ? t(`ofc_able_${a.why}`) : t("ofc_ready_state"), state: a?.ok === false ? "queued" : "ready" }); });
    return out;
  }, [crew, team, able, who, t, cli, active, room, away, floor?.meta.guests]);
  const feed = useMemo(() => (floor ? [...floor.handoffs].reverse().slice(0, 40).map((h) => feedLine(h, floor, team, t)) : []), [floor, team, t]);
  const screens = useMemo(() => {
    const staff = people.filter((p) => !p.free && p.state !== "ready").map((p) => ({ ...p, ...(p.away ? { state: "queued", act: "" } : {}), title: p.job || p.title, model: shortModel(p.model), seat: p.lead ? 0 : [1, 4, 5, 2, 3, 6][p.seat] ?? -1 }));
    return { people: staff, meta: floor?.meta, feed: feed.map((f) => (f.text ? `${f.line}: ${f.text}` : f.line)), t, rtl: document.documentElement.dir === "rtl", lang };
  }, [people, floor, feed, lang]); // eslint-disable-line react-hooks/exhaustive-deps
  // the room knows people, not parts: both ends of a handover by their person
  const moves = useMemo(() => { const k = (id) => { const p = floor?.people[id] || floor?.left?.[id]; return p ? keyOf(p) : id; }; return (floor?.handoffs || []).map((h) => ({ ...h, from: k(h.from), to: k(h.to) })).filter((h) => h.from !== h.to); }, [floor]);

  const list = flat || failed, picked = prefs.officeQuality || "auto", local = Boolean(floor && running(floor) && floor.meta.local);
  const quality = picked === "auto" && local ? "low" : picked; // the processor belongs to the model then
  const walk = prefs.officeWalk ?? !calm(), sound = prefs.officeSound ?? true, volume = prefs.officeVolume ?? 50;
  const voices = prefs.officeVoices ?? false, speech = useMemo(() => (voices ? { t, lang } : null), [voices, t, lang]);
  useSounds(office, sound, volume, Boolean(demo) || connected, speech);
  useEffect(() => hush, []);
  const choose = useCallback((id) => { setWho(id || null); if (id) { setTab("room"); } }, []);
  const go = (id) => { stopDemo(); useStore.setState({ officeFloor: id }); setIdle(!id); setTab("room"); setWho(null); setList(false); };
  const bring = (id) => { bringBack(id); setPastOpen(false); go(id); };
  const openTask = (x) => go(`task:${x.id}`);
  const others = floors.filter((f) => f.meta.id !== floor?.meta.id && f.kind !== "demo").flatMap((f) => (f.meta.approvals || []).map((a) => ({ f, a })));
  const states = useMemo(() => Object.fromEntries(floors.filter(running).flatMap((f) => crewOf(f, team, t)).filter((p) => !p.lead && ["working", "waiting"].includes(p.state)).map((p) => [p.id, { state: p.state, words: tagOf(p, t) }])), [floors, team, t]);
  const todo = Object.values(real.tasks).filter((x) => ["todo", "queued", "failed", "stopped"].includes(x.state)).length;

  return (
    <div className="@container flex min-h-0 min-w-0 flex-1 flex-col">
      <header className="flex shrink-0 flex-wrap items-center gap-x-2 gap-y-1.5 border-b border-line px-3 py-2 sm:px-4">
        <h1 className="sr-only">{t("office")}</h1>
        <nav className="flex shrink-0 rounded-xl bg-hover p-0.5" aria-label={t("office")}>{TABS.map(([id, I, k]) => <button key={id} type="button" aria-pressed={tab === id} onClick={() => setTab(id)} className={`flex h-8 items-center gap-1.5 rounded-[10px] px-2.5 text-[13px] sm:px-3 ${tab === id ? "bg-elev font-medium shadow-sm" : "text-muted hover:text-fg"}`}><I size={15} /><span>{t(k)}</span>{id === "board" && todo > 0 && <span className="rounded-full bg-accent px-1.5 text-[10.5px] font-medium text-accent-fg">{todo}</span>}</button>)}</nav>
        {tab === "room" && <>
          {demo && <button type="button" onClick={stopDemo} className="flex h-8 min-w-0 items-center gap-1.5 rounded-lg bg-accent-soft px-2.5 text-[12.5px] font-medium text-accent"><span className="truncate">{t("ofc_demo_on")}</span><X size={13} className="shrink-0" /></button>}
          {demo ? <span className="flex-1" /> : <><span className="flex-1 @3xl:hidden" /><JobTabs jobs={jobs} onPast={() => setPastOpen(true)} at={key ? pick : floor?.meta.id || ""} listing={listing} onPick={go} onNew={() => go("")} onAll={() => { setWho(null); setList(!listing); }} /></>}
          {!list && <button type="button" onClick={() => { setWho(null); stage.current?.home(); }} title={t("office_home")} className="hidden h-8 w-8 shrink-0 place-items-center rounded-lg text-muted hover:bg-hover sm:grid"><Home size={16} /></button>}
          <div className="flex shrink-0 rounded-lg bg-hover p-0.5">{[[false, Box, "office_view_3d"], [true, List, "office_view_list"]].map(([v, Icon, k]) => <button key={k} type="button" title={t(k)} aria-pressed={list === v} disabled={!v && failed} onClick={() => setFlat(v)} className={`grid h-7 w-8 place-items-center rounded-md ${list === v ? "bg-elev shadow-sm" : "text-muted"} disabled:opacity-40`}><Icon size={15} /></button>)}</div>
          <button type="button" onClick={() => { st.setPref("officeSound", !sound); if (!sound) setTimeout(() => play("start"), 60); }} aria-pressed={sound} title={t(sound ? "ofc_sound_off" : "ofc_sound_on")} aria-label={t(sound ? "ofc_sound_off" : "ofc_sound_on")} className="hidden h-8 w-8 shrink-0 place-items-center rounded-lg text-muted hover:bg-hover @3xl:grid">{sound ? <Volume2 size={16} /> : <VolumeX size={16} />}</button>
          <GraphicsMenu quality={picked} walk={walk} sound={sound} volume={volume} voices={voices} />
        </>}
      </header>
      {!connected && <div role="status" className="flex shrink-0 items-center gap-2 bg-warn/10 px-4 py-1.5 text-[12.5px] text-warn"><WifiOff size={14} />{t("office_offline")}</div>}
      {past && <Past past={older} onBring={bring} onClose={() => setPastOpen(false)} />}
      {tab === "board" && <Board able={able} onOpen={openTask} />}
      {tab === "team" && <Team able={able} states={states} />}
      {tab === "room" && (
        <div className="ofc-split flex min-h-0 flex-1 flex-col @4xl:flex-row">
          <main className={`relative min-h-0 min-w-0 ${list ? "max-h-[38%] shrink-0 overflow-y-auto p-3 @4xl:max-h-none @4xl:flex-1 @4xl:p-4" : `${person ? "h-[24%]" : "h-[36%]"} shrink-0 @4xl:h-auto @4xl:flex-1`}`}>
            {list ? <>
              {failed && <p className="mb-3 rounded-xl bg-hover px-3 py-2 text-[12.5px] text-muted">{t("office_no_3d")}</p>}
              <div className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,250px),1fr))] gap-2">{people.map((p) => <PersonCard key={p.id} p={p} onClick={() => (p.free || p.state === "ready" ? setTab("team") : choose(p.id))} />)}</div>
            </> : <Room floorId={floor?.meta.id || "rest"} people={people} handoffs={moves} screens={screens} dark={dark} quality={quality} still={!walk || !connected} onPick={choose} onFail={() => setFailed(true)} onWay={setWay} api={stage} />}
          </main>
          <aside className="flex min-h-0 flex-1 flex-col border-t border-line @4xl:w-[410px] @4xl:flex-none @4xl:border-s @4xl:border-t-0 @6xl:w-[450px]"><FileWhere.Provider value={here}>
            {person ? <Person key={person.id} floor={floor} person={person} team={team} demo={Boolean(demo)} onClose={() => { setWho(null); if (stage.current?.follow) stage.current.home(); }} onFocus={list ? null : () => stage.current?.focus(person.id)} />
              : key && !floor ? <div className="grid flex-1 place-items-center bg-panel p-6 text-center text-[13px] text-muted">{task && !task.session ? t("ofc_not_started") : <Loader2 className="animate-spin" />}</div>
                : <Chat floor={floor} walking={away} team={team} others={others} able={able} demo={Boolean(demo)} onPerson={choose} onStarted={openTask} onOpenTask={openTask} jobs={jobs} onPast={() => setPastOpen(true)} at={key ? pick : floor?.meta.id || ""} listing={listing && !demo} setList={setList} onJob={go} onDemo={HAS_DEMO ? playDemo : null} />}
          </FileWhere.Provider></aside>
        </div>
      )}
    </div>
  );
}
