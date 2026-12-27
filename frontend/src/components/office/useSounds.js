import { useEffect, useRef } from "react";
import { play, setVolume } from "../../office/sound";
import { keyOf, niceTitle, running } from "../../office/state";
import { quiet, setSpeech, speakAs } from "../../office/voice";

// What the office lets the user hear: a job begins, the team meets, a part is ready, somebody has a question, the job is over.
// Only what happens while the page is open is heard; what was there when it opened, or came after a lost connection, is not.
const END = { ok: "done", budget: "stop", cancelled: "stop" };
const own = (title, name) => (title && name && title.startsWith(name) ? title.slice(name.length).replace(/^\s*[-–—:]\s*/, "") : title); // "Can - write it": nobody says their own name
// A title written before somebody was renamed still holds the old name; aloud it is always the one on the card now.
const nowNames = (team, s) => [team.lead, ...(team.people || [])].reduce((a, p) => (p?.was || []).filter((w) => w && ![team.lead, ...team.people].some((x) => x?.name === w))
  .reduce((b, w) => b.replace(new RegExp(`(?<![\\p{L}\\p{N}])${w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?![\\p{L}\\p{N}])`, "gu"), p.name), a), s);
const bare = (s) => s.replace(/\s*[:：]\s*(?=[.。])/, "").replace("。。", "。"); // a part called only by its person's name: "Sıradaki iş bende. Başlıyorum."
const begun = new Set();
const FRESH = 20; // seconds: older news is history

// speech: {t, lang} when the people speak too: the lead at the start and the end of a job, a person when its part begins and is ready.
export function useSounds(office, on, volume, connected, speech) {
  const seen = useRef(null);
  useEffect(() => { setVolume(on ? volume : 0); }, [on, volume]);
  useEffect(() => () => { setVolume(0); quiet(); }, []);
  useEffect(() => { setSpeech(volume); }, [volume]);
  const talks = Boolean(on && speech), told = useRef(speech); told.current = speech;
  useEffect(() => { if (!talks) quiet(); }, [talks]);
  useEffect(() => { if (!connected) seen.current = null; }, [connected]);
  useEffect(() => {
    if (!connected || !office.team) return;
    const was = seen.current, now = {}, at = Date.now() / 1000;
    for (const f of Object.values(office.floors)) {
      const m = f.meta, o = was?.[m.id], live = running(f), asks = (m.approvals || []).map((a) => a.approval_id), tail = f.handoffs[f.handoffs.length - 1];
      now[m.id] = { live, asks, meet: Boolean(m.gather?.length), last: tail?.at || 0, parts: Object.fromEntries(f.order.map((id) => [id, f.people[id]]).filter(([, p]) => !p.lead && p.act !== "meet" && !p.met).map(([id, p]) => [id, p.state])) };
      if (!was) continue;
      if (talks) {
        const { t, lang } = told.current, team = office.team, cut = (s) => { const x = nowNames(team, niceTitle(s)).replace(/\s+/g, " ").trim(); return x.length > 70 ? `${x.slice(0, 68).replace(/\s\S*$/, "")}` : x; };
        const lead = (k, id) => speakAs({ id: `${id}${m.id}${Math.round(m.started)}`, text: t(k, { title: cut(m.title || t("office_untitled")) }), voice: team.lead?.voice, lang });
        if (live && !o && at - m.started < FRESH) lead("ofc_v_start", "s");
        for (const [id, state] of Object.entries(now[m.id].parts)) {
          const before = o?.parts?.[id], p = f.people[id], k = state === "working" ? "ofc_v_part" : state === "done" ? "ofc_v_ready" : state === "error" ? "ofc_v_stuck" : "";
          const again = state === "working" && begun.has(`${m.id}${id}${p.title}`); // goes on after a wait: that is no new part
          if (state === "working") begun.add(`${m.id}${id}${p.title}`);
          if (o && k && !again && before !== state && (state === "working" || before) && live) speakAs({ id: `p${id}${state}${Math.round(p.since || 0)}`, text: bare(t(k, { title: cut(own(nowNames(team, p.title || ""), team.people.find((x) => x.id === keyOf(p))?.name || p.name)) })), voice: team.people.find((x) => x.id === keyOf(p))?.voice, lang });
        }
        if (o?.live && !live) lead({ ok: "ofc_v_done", cancelled: "ofc_v_stopped" }[m.status] || "ofc_v_open", "e");
      }
      if (live && !o && at - m.started < FRESH) play("start", { id: `s${m.id}${Math.round(m.started)}` });
      if (o?.live && !live) play(END[m.status] || "error", { id: `e${m.id}${Math.round(m.started)}` });
      const ask = asks.find((a) => !o?.asks.includes(a));
      if (ask) play("ask", { id: `a${ask}` });
      if (!live) continue;
      if (now[m.id].meet && !o?.meet) setTimeout(() => play("meet", { id: `m${m.id}${Math.round(at / 30)}` }), o ? 0 : 900); // after the sound of the start
      const id = (h) => `${h.id}${Math.round(h.at)}`;
      for (const h of f.handoffs) if (h.at > (o?.last ?? at - FRESH) && at - h.at < FRESH && h.from !== "user") {
        if (h.kind === "meet") { if (!now[m.id].meet) play("meet", { id: id(h) }); } else if (h.kind === "report") play("tick", { id: id(h) }); else if (["say", "message", "ask", "answer", "decide"].includes(h.kind)) play("note", { id: id(h) });
      }
    }
    seen.current = now;
  }, [office, connected, talks]);
}
