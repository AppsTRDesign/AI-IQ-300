// The office as the server tells it (backend app/office.py, office_team.py): one full picture on connect, then only what
// changed. Persons always arrive whole and handovers carry an id, so a lost or repeated message does no harm.

export const EMPTY = { floors: {}, ready: false, team: null, tasks: {}, plans: [] };
const KEEP = 120, DESKS = 6;

export const keyOf = (p) => (p.lead ? "lead" : p.person || p.guest || p.id); // one person with two parts sits on one chair
const seated = (floor, team) => { // everybody has a desk of their own; who is new gets the next free one
  const seats = {}, taken = new Set(), staff = (team?.people || []).map((x) => x.id);
  const keys = [...new Set(floor.order.filter((id) => !floor.people[id].lead).map((id) => keyOf(floor.people[id])))];
  const sit = (k, n) => { seats[k] = n; taken.add(n); };
  for (const k of keys) if (floor.seats?.[k] !== undefined) sit(k, floor.seats[k]);
  for (const k of keys) { const n = staff.indexOf(k); if (seats[k] === undefined && n >= 0 && n < DESKS && !taken.has(n)) sit(k, n); }
  for (const k of keys) if (seats[k] === undefined) { let n = 0; while (taken.has(n)) n += 1; sit(k, n); }
  return { ...floor, seats };
};
export const floorFrom = (f, team, seats) => seated({ meta: f.meta, people: Object.fromEntries(f.people.map((x) => [x.id, x])), order: f.people.map((x) => x.id), handoffs: f.handoffs || [], left: f.left, seats }, team);

export function applyOffice(office, type, p) {
  if (type === "snapshot") {
    const team = p.team || office.team, floors = {};
    for (const f of p.floors || []) floors[f.meta.id] = floorFrom(f, team, office.floors[f.meta.id]?.seats);
    return { floors, team, tasks: Object.fromEntries((p.tasks || []).map((x) => [x.id, x])), plans: p.plans || [], ready: true };
  }
  if (type === "team") return { ...office, team: p };
  if (type === "plans") return { ...office, plans: p.plans };
  if (type === "task") {
    const tasks = { ...office.tasks };
    if (p.gone) delete tasks[p.id]; else tasks[p.id] = p;
    return { ...office, tasks };
  }
  if (type !== "delta") return office;
  const floors = { ...office.floors }, id = p.floor;
  if (p.closed) { delete floors[id]; return { ...office, floors }; }
  const old = floors[id];
  if (!old && !p.meta) return office; // the full picture that follows has it
  const f = { meta: p.meta || old.meta, people: { ...(old?.people || {}) }, order: old?.order || [], handoffs: old?.handoffs || [], seats: old?.seats };
  for (const x of p.people || []) f.people[x.id] = x;
  for (const x of p.gone || []) { if (f.people[x]) f.left = { ...(f.left || old?.left), [x]: f.people[x] }; delete f.people[x]; }
  if (p.left) f.left = { ...p.left, ...f.left };
  f.left ||= old?.left; // who has gone home still has a name in what they said
  f.order = [...f.order.filter((x) => f.people[x]), ...(p.people || []).map((x) => x.id).filter((x) => !f.order.includes(x))];
  if (p.handoffs?.length) { const news = new Map(p.handoffs.map((h) => [h.id, h])), old = f.handoffs.map((h) => { const n = news.get(h.id); news.delete(h.id); return n || h; }); f.handoffs = [...old, ...news.values()].sort((a, b) => a.at - b.at).slice(-KEEP); }
  floors[id] = p.people || p.gone || !f.seats ? seated(f, office.team) : f;
  return { ...office, floors };
}

export const running = (f) => f.meta.status === "running";
export const floorsOf = (office) => Object.values(office.floors).sort((a, b) => running(b) - running(a) || b.meta.started - a.meta.started);
export const askingOf = (office) => Object.values(office.floors).reduce((n, f) => n + (f.meta.approvals?.length || 0), 0);

/* ---- names, roles and words ---- */
export const shortModel = (m) => { const s = String(m || ""); return (/^[\w.-]+:[^\s]/.test(s) ? s.split(":").slice(1).join(":").split("/").pop() : s) || s; };
const hash = (s) => [...String(s)].reduce((n, c) => (n * 31 + c.charCodeAt(0)) >>> 0, 7);

export const roleOf = (team, id) => team?.roles?.find((r) => r.id === id) || null;
export const roleName = (r, t) => (r ? r.name || t(`ofr_${r.id}`) : "");
export const dutiesOf = (r, t) => (r ? r.duties || (r.ready ? t(`ofr_${r.id}_d`).split("\n") : []) : []);
export const workName = (w, t) => (w ? w.name || t(`ofk_${w.id}`) : "");

// "shared-files" as a title reads "Shared files"
export const niceTitle = (s) => { const x = String(s || ""); if (/\s/.test(x) || !/[-_]/.test(x) || /[./\\]/.test(x)) return x; const w = x.replace(/[-_]+/g, " ").trim(); return w.charAt(0).toLocaleUpperCase() + w.slice(1); };

// who a row of the floor is: {name, look, role}. An agent outside the office's team keeps its model's name
export function whoIs(p, team, t, as) {
  if (p.lead) return { name: team?.lead?.name || "Rıfkı", look: team?.lead?.look || 0, role: null, job: t("office_lead") };
  const m = p.person && team?.people?.find((x) => x.id === p.person);
  if (!m && p.name) return { name: p.name, look: p.look, role: null, job: niceTitle(p.title) }; // a member of a team made for one task
  if (!m) return { name: (p.person && p.title) || shortModel(p.model) || p.title || t("office_member"), look: 1 + (hash(p.model || p.id) % 12), role: null, job: "" };
  const role = roleOf(team, as?.[m.id] || m.role);
  return { name: m.name, look: m.look, role, job: roleName(role, t) };
}

const RANK = (p) => (p.state === "working" || (p.waiting && p.waiting !== "member") ? 3 : p.waiting || p.state === "queued" ? 2 : 1);
// the people of a floor, each once: with several parts the one at work counts. id: the person, card: the part
export function crewOf(floor, team, t, as) {
  const out = new Map();
  for (const id of floor.order) {
    const p = floor.people[id], k = keyOf(p), old = out.get(k);
    const best = old && RANK(old) > RANK(p) ? old : p;
    out.set(k, { ...best, id: k, card: best.card || best.id, parts: [...(old?.parts || []), p], files: [...new Set([...(old?.files || []), ...p.files])].slice(-6), nfiles: (old?.nfiles || 0) + p.nfiles, steps: (old?.steps || 0) + p.steps, in: (old?.in || 0) + p.in, cached: (old?.cached || 0) + (p.cached || 0), calls: (old?.calls || 0) + (p.calls || 0), out: (old?.out || 0) + p.out });
  }
  return [...out.values()].map((p) => { const w = whoIs(p, team, t, as); return { ...p, ...w, role: w.role, seat: p.lead ? 0 : floor.seats[p.id] ?? 0, meet: p.lead ? out.size > 1 && [...out.values()].some((x) => x.act === "meet") : p.act === "meet" }; });
}

// what a word between the lead and the team stands for: its label, the label's colour, the bubble's
export const MARKS = { plan: ["ofc_files_plan", "text-muted", "bg-elev", "border border-line"], return: ["ofc_gave_back", "text-danger", "bg-danger/8", "border border-danger/30"], fixed: ["ofc_put_right", "text-ok", "bg-ok/8", "border border-ok/30"],
  check: ["ofc_checked", "text-accent", "bg-accent-soft/60", "border border-accent/30"], order: ["ofc_more_work", "text-accent", "bg-accent-soft/60", "border border-accent/30"] };

export function wordsOf(p, t) {
  if (p.waiting) return t(`office_wait_${p.waiting}`);
  if (p.met && p.state === "done") return t("ofc_ready_state"); // the meeting is over, no work yet
  if (p.state !== "working") return t(`office_state_${p.state}`);
  return t(`office_act_${p.handed ? "report" : p.act || "think"}`); // one or two words everywhere: what exactly stands in the step, opened (user, 2026-12-25)
}
// over a person's head: the state in one or two words
export const tagOf = (p, t) => (p.met && p.state === "done" ? t("ofc_ready_state") : p.waiting ? t(p.waiting === "member" ? "office_state_waiting" : `office_tag_${p.waiting}`) : p.state === "working" ? t(`office_act_${p.handed ? "report" : p.act || "think"}`) : t(`office_state_${p.state}`));

// a name for either end of a handover
export function endName(id, floor, team, t) {
  if (id === "user") return t("office_you");
  if (id === "all") return t("team_to_all");
  const p = floor.people[id] || floor.left?.[id];
  return p ? whoIs(p, team, t).name : t("office_member");
}
export function feedLine(h, floor, team, t) {
  const a = endName(h.from, floor, team, t), b = endName(h.to, floor, team, t), files = (h.files || []).map((f) => f.split("/").pop()).join(", ");
  return { id: h.id, at: h.at, kind: h.kind, text: ["handoff", "report", "made"].includes(h.kind) ? files || h.text : h.text, line: h.kind === "made" ? `${a}: ${t("ofc_made")}` : t(["assign", "handoff", "report"].includes(h.kind) ? `office_feed_${h.kind}` : "office_feed_message", { a, b }) };
}

// A team for a kind of job: for every role it needs somebody who has it, else who does that kind of work, else who is free.
export function castFor(work, team, able) {
  const free = (team?.people || []).filter((p) => p.on && able?.[p.id]?.ok !== false), who = [], as = {}, missing = [];
  const take = (p, r) => { free.splice(free.indexOf(p), 1); who.push(p.id); if (p.role !== r) as[p.id] = r; };
  const later = [];
  for (const r of work?.roles || []) { const p = free.find((x) => x.role === r); if (p) take(p, r); else later.push(r); }
  for (const r of later) {
    const kind = roleOf(team, r)?.kind, wanted = new Set(work.roles);
    const p = free.find((x) => kind && roleOf(team, x.role)?.kind === kind && !wanted.has(x.role)) || free.find((x) => !wanted.has(x.role)) || free[0];
    if (p) take(p, r); else missing.push(r);
  }
  return { work: work?.id || "", who, as, missing };
}

// the mark on the office's place in the side bar: waiting approvals as a number, else a quiet dot while something runs
export function officeMark(s) { const n = askingOf(s.office); return n ? String(n) : Object.values(s.office.floors).some(running) ? "•" : ""; }
