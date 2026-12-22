import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Bell, Check, ChevronLeft, Copy, FolderOpen, GitBranch, History, LayoutTemplate, Loader2, Maximize2, MessageCircle, Play,
  Plus, Power, Reply, Settings2, ShieldCheck, Sparkles, Square, Timer, Trash2, Wand2, Workflow, Wrench, X, Zap, ZoomIn,
  ZoomOut,
} from "lucide-react";
import { api } from "../lib/api";
import { useStore, useT } from "../lib/store";
import Select from "./Select";
import { Button, Modal, Toggle, inputCls } from "./ui";

// Workflow Studio: automations drawn as a graph of the app's own tools. A trigger (manual, daily, interval, cron),
// then AI prompt / tool / condition / delay / notify nodes joined by edges. Desktop: a canvas (drag nodes, drag from
// a node's bottom port onto another node to connect, drag the background to pan). Phone: the same graph as a step
// list, each step opening its settings in a sheet. Runs show live on the nodes; history keeps each node's output.

const NW = 232; // node width on the canvas
const NH = 78; // node height on the canvas
const TYPES = {
  trigger: { icon: Zap, tone: "text-amber-500" },
  ai: { icon: Sparkles, tone: "text-violet-500" },
  tool: { icon: Wrench, tone: "text-sky-500" },
  condition: { icon: GitBranch, tone: "text-orange-500" },
  delay: { icon: Timer, tone: "text-teal-500" },
  notify: { icon: Bell, tone: "text-pink-500" },
  reply: { icon: Reply, tone: "text-emerald-500" },
};
// Where a "message received" trigger listens (backend workflows/inbox.py)
const CHANNELS = ["telegram", "discord", "whatsapp", "sms", "webhook"];
const CH_NAME = { telegram: "Telegram", discord: "Discord", whatsapp: "WhatsApp", sms: "SMS" };
const chName = (t, c) => (c === "webhook" ? t("wf_ch_webhook") : CH_NAME[c] || "?");
// The tools' texts for people in the active language (languages/*.json wft_<tool>, wfp_<tool>__<arg>); the
// registry's own English text, written for models, when a language has none (2026-12-16: "only English").
const own = (t, key, fallback) => { const v = t(key); return v && v !== key ? v : fallback; };
const toolDesc = (t, x) => own(t, `wft_${x.name}`, x.description);
const argHint = (t, tool, k, sch) => own(t, `wfp_${tool}__${k}`, sch.description ? String(sch.description) : "");
const STATUS_RING = {
  running: "border-accent ring-2 ring-accent/30 animate-pulse",
  done: "border-ok ring-2 ring-ok/20",
  error: "border-danger ring-2 ring-danger/25",
  skipped: "border-line opacity-60",
  stopped: "border-warn ring-2 ring-warn/20",
  waiting: "border-line",
};
const STATUS_DOT = { running: "bg-accent", done: "bg-ok", error: "bg-danger", skipped: "bg-subtle", stopped: "bg-warn", waiting: "bg-line" };
const LONG_ARGS = new Set(["content", "text", "prompt", "timeline", "body", "arguments", "task", "criteria", "command", "query", "note", "source"]);

const uid = (nodes, base) => {
  const ids = new Set(nodes.map((n) => n.id));
  let i = 1;
  while (ids.has(`${base}${i}`)) i += 1;
  return `${base}${i}`;
};

function useWide(q = "(min-width: 768px)") {
  const [wide, setWide] = useState(() => matchMedia(q).matches);
  useEffect(() => {
    const mq = matchMedia(q);
    const on = () => setWide(mq.matches);
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, [q]);
  return wide;
}

function useModelOptions() {
  const models = useStore((s) => s.models);
  const t = useT();
  return useMemo(() => [{ value: "", label: t("wf_model_auto") }, ...Object.entries(models).flatMap(([pid, p]) =>
    (p.models || []).map((m) => ({ value: `${pid}:${m.id}`, label: m.id, group: `${p.name} · ${p.local ? t("local") : t("cloud")}` })))], [models, t]);
}

// A short line under the node's title: what it does.
function subtitle(t, n) {
  const p = n.params || {};
  if (n.type === "trigger") {
    if (p.kind === "daily") return t("wf_trig_daily_at", { time: p.time || "09:00" });
    if (p.kind === "interval") return t("wf_trig_every", { n: p.minutes || 60 });
    if (p.kind === "cron") return `cron ${p.cron || ""}`;
    if (p.kind === "message") return t("wf_trig_msg_on", { ch: chName(t, p.channel) });
    return t("wf_trig_manual");
  }
  if (n.type === "tool") return p.tool || t("wf_choose_tool");
  if (n.type === "ai") return p.model || t("wf_model_auto");
  if (n.type === "condition") return `${(p.left || "").slice(0, 24)} ${t(`wf_op_${p.op || "contains"}`)} ${(p.right || "").slice(0, 16)}`;
  if (n.type === "delay") return `${p.seconds || 0} ${t("unit_s")}`;
  if (n.type === "notify") return p.title || "";
  if (n.type === "reply") return (p.text || "").slice(0, 40);
  return "";
}

const nodeTitle = (t, n) => n.label || t(`wf_type_${n.type}`);

export default function WorkflowsView() {
  const t = useT();
  const wide = useWide("(min-width: 1100px)"); // the list stays beside the editor only where both fit
  const tick = useStore((s) => s.wfTick);
  const [list, setList] = useState(null);
  const [cat, setCat] = useState(null);
  const [sel, setSel] = useState(null);
  const [dialog, setDialog] = useState(null); // "templates" | "draft"
  const load = useCallback(() => api.get("/api/workflows").then((r) => setList(r.workflows)).catch(() => setList([])), []);
  useEffect(() => { load(); api.get("/api/workflows/node-types").then(setCat).catch(() => {}); }, [load]);
  useEffect(() => { if (tick) load(); }, [tick, load]);

  const create = async (body) => {
    const w = await api.post("/api/workflows", body);
    await load();
    setSel(w.id);
    setDialog(null);
  };
  const current = list?.find((w) => w.id === sel);
  const showList = wide || !current;

  return (
    <div className="flex min-h-0 flex-1">
      {showList && (
        <aside className={`${wide ? "w-72 border-e border-line" : "flex-1"} flex min-h-0 shrink-0 flex-col`}>
          <div className="flex items-center gap-2 px-4 pb-2 pt-3">
            <Workflow size={18} className="text-accent" />
            <h1 className="flex-1 text-[15px] font-semibold">{t("wf_title")}</h1>
            <Button onClick={() => create({ name: t("wf_new_name") })} title={t("wf_new")}><Plus size={14} /> {t("wf_new")}</Button>
          </div>
          <p className="px-4 pb-3 text-[12px] leading-snug text-muted">{t("wf_desc")}</p>
          <div className="flex gap-2 px-4 pb-3">
            <button onClick={() => setDialog("templates")} className="flex flex-auto whitespace-nowrap items-center justify-center gap-1.5 rounded-xl border border-line px-2 py-2 text-[12.5px] hover:bg-hover"><LayoutTemplate size={14} /> {t("wf_templates")}</button>
            <button onClick={() => setDialog("draft")} className="flex flex-auto whitespace-nowrap items-center justify-center gap-1.5 rounded-xl border border-line px-2 py-2 text-[12.5px] hover:bg-hover"><Wand2 size={14} /> {t("wf_from_sentence")}</button>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto px-2 pb-4">
            {list === null && <div className="grid place-items-center py-10 text-subtle"><Loader2 size={18} className="animate-spin" /></div>}
            {list?.length === 0 && <div className="px-3 py-8 text-center text-[12.5px] text-subtle">{t("wf_empty")}</div>}
            {list?.map((w) => <ListRow key={w.id} w={w} active={w.id === sel} onClick={() => setSel(w.id)} onChange={load} />)}
          </div>
        </aside>
      )}
      {current && cat ? (
        <Editor key={current.id} initial={current} cat={cat} onBack={wide ? null : () => setSel(null)} onChanged={load}
          onDeleted={() => { setSel(null); load(); }} />
      ) : wide && (
        <div className="grid flex-1 place-items-center p-6 text-center text-[13px] text-subtle">
          <div><Workflow size={36} className="mx-auto mb-3 opacity-40" />{t("wf_pick")}</div>
        </div>
      )}
      {dialog === "templates" && <TemplatesDialog onClose={() => setDialog(null)} onPick={(id) => create({ template: id })} />}
      {dialog === "draft" && <DraftDialog onClose={() => setDialog(null)} onMade={(wf) => create({ workflow: wf })} />}
    </div>
  );
}

const channelName = (t, c) => ({ desktop: t("nt_desktop").split(" (")[0], push: t("nt_push"), sms: "SMS" })[c] || c[0].toUpperCase() + c.slice(1);

// The switch alone, from the list or the editor: saved by itself, so neither writes the other's steps back
const flipWorkflow = (id, on, after) => api.put(`/api/workflows/${id}/enabled`, { on })
  .catch((e) => useStore.getState().notify(useStore.getState().t("save_failed"), "error", e.message)).then(after);

function ListRow({ w, active, onClick, onChange }) {
  const t = useT();
  const wfLive = useStore((s) => s.wfLive);
  const live = Object.values(wfLive).find((r) => r.workflow_id === w.id && r.status === "running");
  const trig = (w.nodes || []).find((n) => n.type === "trigger");
  const last = w.last_run;
  const toggle = (on) => flipWorkflow(w.id, on, onChange);
  return (
    <div onClick={onClick} role="button" tabIndex={0} onKeyDown={(e) => e.key === "Enter" && onClick()}
      className={`mb-1 flex cursor-pointer items-center gap-2.5 rounded-xl px-3 py-2.5 ${active ? "bg-active" : "hover:bg-hover"}`}>
      <span className={`h-2 w-2 shrink-0 rounded-full ${live ? "animate-pulse bg-accent" : last ? STATUS_DOT[last.status === "ok" ? "done" : last.status] || "bg-line" : "bg-line"}`} />
      <div className="min-w-0 flex-1">
        <div className="truncate text-[13px] font-medium">{w.name}</div>
        <div className="truncate text-[11px] text-subtle">
          {trig ? subtitle(t, trig) : ""}{w.next_at && w.enabled ? ` · ${t("wf_next")} ${new Date(w.next_at * 1000).toLocaleString([], { weekday: "short", hour: "2-digit", minute: "2-digit" })}` : ""}
        </div>
      </div>
      <span onClick={(e) => e.stopPropagation()} title={t("wf_enabled_hint")}><Toggle checked={!!w.enabled} onChange={toggle} /></span>
    </div>
  );
}

// ---------------------------------------------------------------------------------------------------------------
function Editor({ initial, cat, onBack, onChanged, onDeleted }) {
  const t = useT();
  const wide = useWide();
  const st = useStore.getState();
  const [wf, setWf] = useState(initial);
  const [selNode, setSelNode] = useState(null);
  const [selEdge, setSelEdge] = useState(null);
  const [side, setSide] = useState(null); // "history" | "settings" | null (the node inspector when a node is selected)
  const [saved, setSaved] = useState(true);
  const [problems, setProblems] = useState(initial.problems || []);
  const [palette, setPalette] = useState(false);
  // raw store slices only: a selector that builds a new object on every call re-renders forever (React #185)
  const wfLive = useStore((s) => s.wfLive);
  const wfApprovals = useStore((s) => s.wfApprovals);
  const live = useMemo(() => {
    const runs = Object.entries(wfLive).filter(([, r]) => r.workflow_id === wf.id);
    runs.sort((a, b) => (b[1].started || 0) - (a[1].started || 0));
    return runs[0] ? { id: runs[0][0], ...runs[0][1] } : null;
  }, [wfLive, wf.id]);
  const approvals = useMemo(() => wfApprovals.filter((a) => live && a.run_id === `wf-${live.id}`), [wfApprovals, live]);
  const running = live?.status === "running";

  // autosave: the graph is written shortly after the last change
  const quiet = useRef(wf); // the copy that came from the server: nothing to save
  const mine = useRef(wf), at = useRef(initial.updated || 0);
  mine.current = wf;
  const body = ({ enabled, ...rest }) => rest; // eslint-disable-line no-unused-vars -- the switch is saved on its own
  useEffect(() => { // changed in another window or by the switch in the list: shown here, unless a change of this window is on its way
    if (!saved || (initial.updated || 0) < at.current) return; // a list read before the last save is older than the screen
    at.current = initial.updated || 0;
    quiet.current = initial;
    setWf(initial); setProblems(initial.problems || []);
  }, [initial]);
  useEffect(() => {
    if (quiet.current === wf) return undefined;
    setSaved(false);
    const h = setTimeout(async () => {
      try {
        const r = await api.put(`/api/workflows/${wf.id}`, body(wf));
        at.current = r.updated || 0;
        setProblems(r.problems || []);
        if (mine.current !== wf) return; // typed on meanwhile: that is saved next
        setSaved(true);
        onChanged();
      } catch (e) { st.notify(t("save_failed"), "error", e.message); }
    }, 600);
    return () => clearTimeout(h);
  }, [wf]);

  const update = (fn) => setWf((w) => fn(structuredClone(w)));
  const setNode = (id, patch) => update((w) => { const n = w.nodes.find((x) => x.id === id); Object.assign(n, typeof patch === "function" ? patch(n) : patch); return w; });
  const addNode = (type, tool) => {
    update((w) => {
      const id = uid(w.nodes, type === "tool" ? (tool || "tool").replace(/[^a-z]/gi, "").slice(0, 10) || "tool" : type);
      const anchor = w.nodes.find((n) => n.id === selNode) || w.nodes[w.nodes.length - 1];
      const pos = anchor ? { x: anchor.pos.x, y: anchor.pos.y + 150 } : { x: 80, y: 60 };
      const params = type === "tool" ? { tool, args: {} } : type === "condition" ? { left: "", op: "contains", right: "" }
        : type === "delay" ? { seconds: 60 } : type === "notify" ? { title: w.name, text: "" } : type === "ai" ? { prompt: "", model: "" } : {};
      w.nodes.push({ id, type, label: "", params, pos, retry: 0, timeout: type === "tool" && ["edit_video", "generate_video", "animate_image"].includes(tool) ? 1800 : 600 });
      if (anchor) w.edges.push({ from: anchor.id, to: id, cond: anchor.type === "condition" ? "true" : "" });
      setTimeout(() => setSelNode(id), 0);
      return w;
    });
    setPalette(false);
    setSide(null);
  };
  const removeNode = (id) => {
    if (id === "trigger" || wf.nodes.find((n) => n.id === id)?.type === "trigger") return;
    update((w) => { w.nodes = w.nodes.filter((n) => n.id !== id); w.edges = w.edges.filter((e) => e.from !== id && e.to !== id); return w; });
    setSelNode(null);
  };
  const removeEdge = (i) => { update((w) => { w.edges.splice(i, 1); return w; }); setSelEdge(null); };

  useEffect(() => {
    const onKey = (e) => {
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable) return;
      if (e.key !== "Delete" && e.key !== "Backspace") return;
      if (selEdge != null) removeEdge(selEdge);
      else if (selNode) removeNode(selNode);
    };
    addEventListener("keydown", onKey);
    return () => removeEventListener("keydown", onKey);
  });

  const run = async () => {
    try {
      await saveNow();
      await api.post(`/api/workflows/${wf.id}/run`);
    } catch (e) { st.notify(t("wf_run_failed"), "error", e.message); }
  };
  const saveNow = async () => { const r = await api.put(`/api/workflows/${wf.id}`, body(wf)); at.current = r.updated || 0; setProblems(r.problems || []); setSaved(mine.current === wf); return r; };
  const stop = () => live && api.post(`/api/workflows/runs/${live.id}/stop`);
  const del = async () => {
    if (!(await st.confirm({ title: t("wf_delete_q"), message: wf.name, confirmLabel: t("delete"), danger: true }))) return;
    await api.del(`/api/workflows/${wf.id}`);
    onDeleted();
  };
  const node = wf.nodes.find((n) => n.id === selNode);
  const panel = side || (node ? "node" : null);

  return (
    <div className="flex min-h-0 min-w-0 flex-1 flex-col">
      {/* toolbar */}
      <div className="flex flex-wrap items-center gap-2 border-b border-line px-3 py-2">
        {onBack && <button onClick={onBack} className="rounded-lg p-1.5 text-muted hover:bg-hover" aria-label={t("back")}><ChevronLeft size={18} /></button>}
        <input value={wf.name} onChange={(e) => setWf({ ...wf, name: e.target.value })} aria-label={t("wf_name")}
          className="min-w-[9rem] flex-1 rounded-lg bg-transparent px-2 py-1 text-[15px] font-semibold outline-none hover:bg-hover focus:bg-hover" />
        <span className="hidden text-[11px] text-subtle sm:inline">{saved ? t("saved") : t("wf_saving")}</span>
        <label className="flex items-center gap-1.5 text-[12px] text-muted" title={t("wf_enabled_hint")}>
          <Power size={13} /><span className="hidden sm:inline">{t("wf_enabled")}</span>
          <Toggle checked={!!initial.enabled} onChange={(v) => flipWorkflow(wf.id, v, onChanged)} label={t("wf_enabled")} />
        </label>
        <Button onClick={() => setPalette(true)}><Plus size={14} /> <span className="hidden sm:inline">{t("wf_add_node")}</span></Button>
        <button onClick={() => setSide(side === "history" ? null : "history")} title={t("wf_history")} className={`rounded-lg p-2 hover:bg-hover ${side === "history" ? "bg-hover text-fg" : "text-muted"}`}><History size={16} /></button>
        <button onClick={() => { setSide(side === "settings" ? null : "settings"); setSelNode(null); }} title={t("wf_settings")} className={`rounded-lg p-2 hover:bg-hover ${side === "settings" ? "bg-hover text-fg" : "text-muted"}`}><Settings2 size={16} /></button>
        {running
          ? <Button onClick={stop}><Square size={13} /> {t("stop")}</Button>
          : <Button variant="primary" disabled={problems.length > 0} onClick={run} title={problems[0] || ""}><Play size={14} /> {t("wf_run")}</Button>}
      </div>
      {problems.length > 0 && (
        <div className="border-b border-warn/30 bg-warn/5 px-4 py-1.5 text-[12px] text-warn">{problems.slice(0, 3).join(" · ")}</div>
      )}
      {approvals.map((a) => <ApprovalBar key={a.approval_id} a={a} />)}
      {live && live.status !== "running" && live.error && (
        <div className="border-b border-danger/30 bg-danger/5 px-4 py-1.5 text-[12px] text-danger">{live.error}</div>
      )}

      <div className="flex min-h-0 flex-1">
        <div className="relative min-w-0 flex-1">
          {wide
            ? <Canvas wf={wf} live={live} selNode={selNode} selEdge={selEdge} onSelNode={(id) => { setSelNode(id); setSelEdge(null); if (id) setSide(null); }}
                onSelEdge={(i) => { setSelEdge(i); setSelNode(null); }} setNode={setNode} update={update} />
            : <StepList wf={wf} live={live} onPick={(id) => { setSelNode(id); setSide(null); }} />}
          {selEdge != null && wide && (
            <div className="absolute bottom-3 left-1/2 flex -translate-x-1/2 items-center gap-2 rounded-xl border border-line bg-elev px-3 py-1.5 text-[12px] shadow-lg">
              {t("wf_edge_selected")}<Button onClick={() => removeEdge(selEdge)}><Trash2 size={13} /> {t("delete")}</Button>
            </div>
          )}
        </div>
        {panel && wide && (
          <aside className="flex w-[340px] shrink-0 flex-col border-s border-line">
            <SidePanel panel={panel} wf={wf} setWf={setWf} node={node} cat={cat} live={live} setNode={setNode} update={update}
              onClose={() => { setSide(null); setSelNode(null); }} onRemove={removeNode} onDelete={del} />
          </aside>
        )}
      </div>
      {panel && !wide && (
        <Modal title={panel === "node" ? nodeTitle(t, node) : t(panel === "history" ? "wf_history" : "wf_settings")} onClose={() => { setSide(null); setSelNode(null); }} width="max-w-lg">
          <SidePanel panel={panel} wf={wf} setWf={setWf} node={node} cat={cat} live={live} setNode={setNode} update={update} sheet
            onClose={() => { setSide(null); setSelNode(null); }} onRemove={removeNode} onDelete={del} />
        </Modal>
      )}
      {palette && <Palette cat={cat} onClose={() => setPalette(false)} onPick={addNode} />}
    </div>
  );
}

function ApprovalBar({ a }) {
  const t = useT();
  const answer = (approved) => api.post(`/api/approvals/${a.approval_id}`, { hash: a.hash, approved }).catch(() => {});
  const op = a.op || {};
  return (
    <div className="flex flex-wrap items-center gap-2 border-b border-accent/30 bg-accent-soft px-4 py-2 text-[12.5px]">
      <ShieldCheck size={15} className="text-accent" />
      <span className="min-w-0 flex-1 truncate"><b>{t("wf_approval")}</b> · <span className="font-mono">{op.tool || op.kind || a.category}</span> {op.path || op.command || op.url || ""}</span>
      <Button onClick={() => answer(false)}><X size={13} /> {t("deny")}</Button>
      <Button variant="primary" onClick={() => answer(true)}><Check size={13} /> {t("approve")}</Button>
    </div>
  );
}

// ---------------------------------------------------------------------------------------------------------------
function Canvas({ wf, live, selNode, selEdge, onSelNode, onSelEdge, setNode, update }) {
  const t = useT();
  const box = useRef(null);
  const [view, setView] = useState({ x: 0, y: 0, z: 1 });
  const [link, setLink] = useState(null); // {from, cond, x, y}: an edge being drawn
  const drag = useRef(null);
  const byId = Object.fromEntries(wf.nodes.map((n) => [n.id, n]));
  const toCanvas = (cx, cy) => {
    const r = box.current.getBoundingClientRect();
    return { x: (cx - r.left - view.x) / view.z, y: (cy - r.top - view.y) / view.z };
  };
  const fit = useCallback(() => {
    if (!box.current || !wf.nodes.length) return;
    const r = box.current.getBoundingClientRect();
    const xs = wf.nodes.map((n) => n.pos.x), ys = wf.nodes.map((n) => n.pos.y);
    const minX = Math.min(...xs) - 40, minY = Math.min(...ys) - 40, maxX = Math.max(...xs) + NW + 40, maxY = Math.max(...ys) + NH + 60;
    const z = Math.max(0.35, Math.min(1.2, Math.min(r.width / (maxX - minX), r.height / (maxY - minY))));
    setView({ z, x: (r.width - (maxX - minX) * z) / 2 - minX * z, y: Math.max(10, (r.height - (maxY - minY) * z) / 2) - minY * z });
  }, [wf.nodes.length]);
  useEffect(() => { fit(); }, [wf.id]);

  const onDown = (e) => {
    if (e.button !== 0 || e.target.closest("[data-wf-node]") || e.target.closest("[data-wf-edge]")) return;
    drag.current = { kind: "pan", sx: e.clientX, sy: e.clientY, ox: view.x, oy: view.y };
    onSelNode(null);
    onSelEdge(null);
    e.currentTarget.setPointerCapture(e.pointerId);
  };
  const onMove = (e) => {
    const d = drag.current;
    if (link) { const p = toCanvas(e.clientX, e.clientY); setLink({ ...link, x: p.x, y: p.y }); }
    if (!d) return;
    if (d.kind === "pan") setView((v) => ({ ...v, x: d.ox + e.clientX - d.sx, y: d.oy + e.clientY - d.sy }));
    if (d.kind === "node") {
      const dx = (e.clientX - d.sx) / view.z, dy = (e.clientY - d.sy) / view.z;
      if (Math.abs(dx) + Math.abs(dy) > 2) d.moved = true;
      setNode(d.id, { pos: { x: Math.round(d.ox + dx), y: Math.round(d.oy + dy) } });
    }
  };
  const onUp = (e) => {
    if (link) {
      const el = document.elementFromPoint(e.clientX, e.clientY)?.closest("[data-wf-node]");
      const to = el?.getAttribute("data-wf-node");
      if (to && to !== link.from && byId[to]?.type !== "trigger") {
        update((w) => {
          if (!w.edges.some((x) => x.from === link.from && x.to === to && x.cond === link.cond)) w.edges.push({ from: link.from, to, cond: link.cond });
          return w;
        });
      }
      setLink(null);
    }
    // the pointer is captured by the canvas while a node is pressed, so the node never gets its own click: a press
    // without movement selects it here
    if (drag.current?.kind === "node" && !drag.current.moved) onSelNode(drag.current.id);
    drag.current = null;
  };
  const onWheel = (e) => {
    const r = box.current.getBoundingClientRect();
    const z = Math.max(0.3, Math.min(1.8, view.z * (e.deltaY < 0 ? 1.1 : 0.9)));
    const mx = e.clientX - r.left, my = e.clientY - r.top;
    setView({ z, x: mx - ((mx - view.x) / view.z) * z, y: my - ((my - view.y) / view.z) * z });
  };
  const zoom = (f) => setView((v) => ({ ...v, z: Math.max(0.3, Math.min(1.8, v.z * f)) }));

  const port = (n, cond) => ({ x: n.pos.x + (cond === "true" ? NW * 0.3 : cond === "false" ? NW * 0.7 : NW / 2), y: n.pos.y + NH });
  const path = (a, b) => {
    const dy = Math.max(40, Math.abs(b.y - a.y) / 2);
    return `M ${a.x} ${a.y} C ${a.x} ${a.y + dy}, ${b.x} ${b.y - dy}, ${b.x} ${b.y}`;
  };

  return (
    <div ref={box} dir="ltr" onPointerDown={onDown} onPointerMove={onMove} onPointerUp={onUp} onWheel={onWheel}
      className="wf-canvas absolute inset-0 touch-none select-none overflow-hidden"
      style={{ backgroundImage: "radial-gradient(var(--color-line, rgba(127,127,127,.25)) 1px, transparent 1px)", backgroundSize: `${20 * view.z}px ${20 * view.z}px`, backgroundPosition: `${view.x}px ${view.y}px` }}>
      <div className="absolute start-0 top-0 origin-top-left" style={{ transform: `translate(${view.x}px, ${view.y}px) scale(${view.z})` }}>
        <svg className="pointer-events-none absolute start-0 top-0 overflow-visible" width="1" height="1">
          {wf.edges.map((e, i) => {
            const a = byId[e.from], b = byId[e.to];
            if (!a || !b) return null;
            const p1 = port(a, a.type === "condition" ? e.cond || "true" : ""), p2 = { x: b.pos.x + NW / 2, y: b.pos.y };
            const on = live?.nodes?.[e.from]?.status === "done" && (!e.cond || live?.nodes?.[e.to]?.status !== "skipped");
            return (
              <g key={i} data-wf-edge className="pointer-events-auto cursor-pointer" onClick={(ev) => { ev.stopPropagation(); onSelEdge(i); }}>
                <path d={path(p1, p2)} stroke="transparent" strokeWidth="14" fill="none" />
                <path d={path(p1, p2)} fill="none" strokeWidth={selEdge === i ? 3 : 2}
                  className={selEdge === i ? "stroke-accent" : on ? "stroke-ok" : "stroke-[color:var(--color-subtle,#9ca3af)]"} style={{ opacity: selEdge === i || on ? 1 : 0.55 }} />
                {e.cond && <text x={(p1.x + p2.x) / 2 + 6} y={(p1.y + p2.y) / 2} className={`text-[11px] font-semibold ${e.cond === "true" ? "fill-ok" : "fill-danger"}`}>{t(e.cond === "true" ? "wf_yes" : "wf_no")}</text>}
              </g>
            );
          })}
          {link && (() => { const a = byId[link.from]; return a ? <path d={path(port(a, link.cond), { x: link.x, y: link.y })} fill="none" strokeWidth="2" strokeDasharray="6 4" className="stroke-accent" /> : null; })()}
        </svg>
        {wf.nodes.map((n) => {
          const T = TYPES[n.type] || TYPES.tool;
          const status = live?.nodes?.[n.id]?.status;
          return (
            <div key={n.id} data-wf-node={n.id} style={{ left: n.pos.x, top: n.pos.y, width: NW, height: NH }}
              className={`absolute rounded-2xl border bg-elev shadow-sm transition-shadow ${status ? STATUS_RING[status] : selNode === n.id ? "border-accent ring-2 ring-accent/25" : "border-line hover:shadow-md"} ${n.disabled ? "opacity-50" : ""}`}
              onPointerDown={(e) => {
                if (e.button !== 0 || e.target.closest("[data-port]")) return;
                e.stopPropagation();
                drag.current = { kind: "node", id: n.id, sx: e.clientX, sy: e.clientY, ox: n.pos.x, oy: n.pos.y };
                box.current.setPointerCapture(e.pointerId);
              }}
              onClick={(e) => { e.stopPropagation(); onSelNode(n.id); }}>
              {n.type !== "trigger" && <span className="absolute -top-1.5 left-1/2 h-3 w-3 -translate-x-1/2 rounded-full border-2 border-elev bg-subtle" />}
              <div className="flex h-full cursor-grab items-center gap-2.5 px-3 active:cursor-grabbing">
                <span className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-hover ${T.tone}`}><T.icon size={17} /></span>
                <div className="min-w-0 flex-1">
                  <div className="truncate text-[13px] font-semibold">{nodeTitle(t, n)}</div>
                  <div className="truncate font-mono text-[11px] text-subtle">{subtitle(t, n)}</div>
                </div>
                {status && <span className={`h-2.5 w-2.5 shrink-0 rounded-full ${STATUS_DOT[status]} ${status === "running" ? "animate-pulse" : ""}`} title={t(`wf_st_${status}`)} />}
              </div>
              {(n.type === "condition" ? ["true", "false"] : [""]).map((c) => (
                <span key={c} data-port role="button" aria-label={t("wf_connect")} title={t("wf_connect")}
                  onPointerDown={(e) => {
                    e.stopPropagation();
                    const p = port(n, c);
                    setLink({ from: n.id, cond: c, x: p.x, y: p.y + 20 });
                    box.current.setPointerCapture(e.pointerId);
                  }}
                  style={{ left: (c === "true" ? NW * 0.3 : c === "false" ? NW * 0.7 : NW / 2) - 8 }}
                  className={`absolute -bottom-2 h-4 w-4 cursor-crosshair rounded-full border-2 border-elev ${c === "true" ? "bg-ok" : c === "false" ? "bg-danger" : "bg-accent"} hover:scale-125`} />
              ))}
            </div>
          );
        })}
      </div>
      <div className="absolute bottom-3 end-3 flex flex-col overflow-hidden rounded-xl border border-line bg-elev shadow">
        <button onClick={() => zoom(1.15)} className="p-2 text-muted hover:bg-hover" aria-label={t("wf_zoom_in")}><ZoomIn size={15} /></button>
        <button onClick={() => zoom(0.87)} className="p-2 text-muted hover:bg-hover" aria-label={t("wf_zoom_out")}><ZoomOut size={15} /></button>
        <button onClick={fit} className="p-2 text-muted hover:bg-hover" aria-label={t("wf_fit")}><Maximize2 size={15} /></button>
      </div>
      <div className="pointer-events-none absolute start-3 end-14 top-2 hidden truncate text-[11px] text-subtle lg:block">{t("wf_canvas_hint")}</div>
    </div>
  );
}

// Phone: the graph as steps in run order.
function StepList({ wf, live, onPick }) {
  const t = useT();
  const order = useMemo(() => {
    const indeg = Object.fromEntries(wf.nodes.map((n) => [n.id, 0]));
    wf.edges.forEach((e) => { if (e.to in indeg) indeg[e.to] += 1; });
    const out = [], q = wf.nodes.filter((n) => !indeg[n.id]).map((n) => n.id), seen = new Set();
    while (q.length) {
      const id = q.shift();
      if (seen.has(id)) continue;
      seen.add(id); out.push(id);
      wf.edges.filter((e) => e.from === id).forEach((e) => { indeg[e.to] -= 1; if (indeg[e.to] <= 0) q.push(e.to); });
    }
    return [...out, ...wf.nodes.map((n) => n.id).filter((id) => !seen.has(id))];
  }, [wf]);
  const byId = Object.fromEntries(wf.nodes.map((n) => [n.id, n]));
  return (
    <div className="absolute inset-0 overflow-y-auto px-3 py-3">
      {order.map((id, i) => {
        const n = byId[id];
        const T = TYPES[n.type] || TYPES.tool;
        const status = live?.nodes?.[id]?.status;
        const ins = wf.edges.filter((e) => e.to === id);
        return (
          <div key={id}>
            {i > 0 && <div className="ms-7 h-4 border-s-2 border-line" />}
            <button onClick={() => onPick(id)} className={`flex w-full items-center gap-3 rounded-2xl border bg-elev px-3 py-3 text-start ${status ? STATUS_RING[status] : "border-line"}`}>
              <span className={`grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-hover ${T.tone}`}><T.icon size={18} /></span>
              <div className="min-w-0 flex-1">
                <div className="truncate text-[14px] font-semibold">{nodeTitle(t, n)}</div>
                <div className="truncate text-[12px] text-subtle">{subtitle(t, n)}</div>
                {ins.some((e) => e.cond) && <div className="text-[11px] text-subtle">{ins.map((e) => `${nodeTitle(t, byId[e.from] || { type: "tool" })}${e.cond ? ` · ${t(e.cond === "true" ? "wf_yes" : "wf_no")}` : ""}`).join(", ")}</div>}
              </div>
              {status && <span className={`h-2.5 w-2.5 rounded-full ${STATUS_DOT[status]}`} />}
            </button>
          </div>
        );
      })}
    </div>
  );
}

// ---------------------------------------------------------------------------------------------------------------
function Palette({ cat, onClose, onPick }) {
  const t = useT();
  const [q, setQ] = useState("");
  const builtin = ["ai", "condition", "delay", "notify", "reply"];
  const tools = cat.tools.filter((x) => !q || `${x.name} ${toolDesc(t, x)} ${x.description}`.toLowerCase().includes(q.toLowerCase()));
  const groups = [...new Set(tools.map((x) => x.group))];
  return (
    <Modal title={t("wf_add_node")} onClose={onClose} width="max-w-2xl">
      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 md:grid-cols-5">
          {builtin.map((b) => {
            const T = TYPES[b];
            return (
              <button key={b} onClick={() => onPick(b)} className="flex flex-col items-start gap-1 rounded-xl border border-line p-3 text-start hover:bg-hover">
                <T.icon size={17} className={T.tone} /><span className="text-[13px] font-medium">{t(`wf_type_${b}`)}</span>
                <span className="text-[11px] leading-snug text-subtle">{t(`wf_type_${b}_desc`)}</span>
              </button>
            );
          })}
        </div>
        <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("wf_search_tools")} className={inputCls} />
        <div className="max-h-[45vh] space-y-3 overflow-y-auto pe-1">
          {groups.map((g) => (
            <div key={g}>
              <div className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-subtle">{t(`wf_group_${g}`)}</div>
              <div className="grid gap-1.5 sm:grid-cols-2">
                {tools.filter((x) => x.group === g).map((x) => (
                  <button key={x.name} onClick={() => onPick("tool", x.name)} title={toolDesc(t, x)}
                    className="rounded-xl border border-line px-3 py-2 text-start hover:bg-hover">
                    <div className="font-mono text-[12.5px] font-medium">{x.name}</div>
                    <div className="line-clamp-2 text-[11px] leading-snug text-subtle">{toolDesc(t, x)}</div>
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </Modal>
  );
}

// ---------------------------------------------------------------------------------------------------------------
function SidePanel({ panel, wf, setWf, node, cat, live, setNode, update, onClose, onRemove, onDelete, sheet }) {
  const t = useT();
  const title = panel === "node" ? nodeTitle(t, node) : t(panel === "history" ? "wf_history" : "wf_settings");
  return (
    <>
      {!sheet && (
        <div className="flex items-center gap-2 border-b border-line px-4 py-2.5">
          <span className="flex-1 truncate text-[13.5px] font-semibold">{title}</span>
          <button onClick={onClose} className="rounded-lg p-1 text-muted hover:bg-hover" aria-label={t("close")}><X size={16} /></button>
        </div>
      )}
      <div className={sheet ? "" : "min-h-0 flex-1 overflow-y-auto px-4 py-3"}>
        {panel === "node" && node && <NodeForm wf={wf} node={node} cat={cat} live={live} setNode={setNode} update={update} onRemove={onRemove} />}
        {panel === "settings" && <WorkflowSettings wf={wf} setWf={setWf} onDelete={onDelete} />}
        {panel === "history" && <RunHistory wf={wf} />}
      </div>
    </>
  );
}

function Field({ label, hint, children }) {
  return (
    <label className="block">
      <span className="mb-1 block text-[12px] font-medium">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-[11px] leading-snug text-subtle">{hint}</span>}
    </label>
  );
}

function NodeForm({ wf, node, cat, live, setNode, update, onRemove }) {
  const t = useT();
  const models = useModelOptions();
  const p = node.params || {};
  const sending = useStore((s) => s.settings?.notify?.channels) || ["desktop", "push"]; // the channels that are switched on
  const focused = useRef(null); // the last text field: variable chips insert there
  const setP = (patch) => setNode(node.id, (n) => ({ params: { ...n.params, ...patch } }));
  const text = (key, { rows = 0, ph = "", obj = p, set = setP } = {}) => {
    const props = {
      value: obj[key] ?? "", placeholder: ph,
      onChange: (e) => set({ [key]: e.target.value }),
      onFocus: (e) => { focused.current = { el: e.target, apply: (v) => set({ [key]: v }) }; },
      className: `${inputCls} ${rows ? "font-mono text-[12.5px] leading-relaxed" : ""}`,
    };
    return rows ? <textarea rows={rows} {...props} /> : <input {...props} />;
  };
  const insert = (token) => {
    const f = focused.current;
    if (!f?.el) { navigator.clipboard?.writeText(token); useStore.getState().notify(t("copied"), "ok"); return; }
    const { el } = f, s = el.selectionStart ?? el.value.length, e = el.selectionEnd ?? s;
    f.apply(el.value.slice(0, s) + token + el.value.slice(e));
    requestAnimationFrame(() => { el.focus(); el.setSelectionRange(s + token.length, s + token.length); });
  };
  const upstream = useMemo(() => {
    const seen = new Set(), q = [node.id];
    while (q.length) { const id = q.shift(); wf.edges.filter((e) => e.to === id).forEach((e) => { if (!seen.has(e.from)) { seen.add(e.from); q.push(e.from); } }); }
    return wf.nodes.filter((n) => seen.has(n.id) && n.type !== "trigger");
  }, [wf, node.id]);
  const tool = cat.tools.find((x) => x.name === p.tool);
  const out = live?.nodes?.[node.id];

  return (
    <div className="space-y-3.5 text-[13px]">
      <Field label={t("wf_label")}><input value={node.label} placeholder={t(`wf_type_${node.type}`)} onChange={(e) => setNode(node.id, { label: e.target.value })} className={inputCls} /></Field>

      {node.type === "trigger" && <TriggerForm p={p} setP={setP} text={text} wf={wf} />}

      {node.type === "reply" && <>
        <Field label={t("wf_reply_text")} hint={t("wf_reply_hint")}>{text("text", { rows: 4, ph: "{{answer.output}}" })}</Field>
      </>}

      {node.type === "ai" && <>
        <Field label={t("wf_model")}><Select value={p.model || ""} onChange={(v) => setP({ model: v })} options={models} searchable /></Field>
        <Field label={t("wf_prompt")} hint={t("wf_prompt_hint")}>{text("prompt", { rows: 7, ph: t("wf_prompt_ph") })}</Field>
        <label className="flex items-center justify-between gap-3"><span><span className="block text-[12px] font-medium">{t("wf_json")}</span><span className="text-[11px] text-subtle">{t("wf_json_hint")}</span></span>
          <Toggle checked={!!p.json} onChange={(v) => setP({ json: v })} /></label>
        <details><summary className="cursor-pointer text-[12px] text-muted">{t("wf_system")}</summary><div className="mt-2">{text("system", { rows: 3 })}</div></details>
      </>}

      {node.type === "tool" && <>
        <Field label={t("wf_tool")}>
          {/* a new tool keeps the arguments it has too (the query of research went on to fetch_url) */}
          <Select value={p.tool || ""} onChange={(v) => { const nt = cat.tools.find((x) => x.name === v); setP({ tool: v, args: Object.fromEntries(Object.entries(p.args || {}).filter(([k]) => nt?.schema.properties[k])) }); }} searchable mono
            options={cat.tools.map((x) => ({ value: x.name, label: x.name, group: t(`wf_group_${x.group}`), hint: toolDesc(t, x).slice(0, 90) }))} />
        </Field>
        {tool && <p className="text-[11.5px] leading-snug text-muted">{toolDesc(t, tool).slice(0, 320)}{toolDesc(t, tool).length > 320 ? "…" : ""}</p>}
        {tool && Object.entries(tool.schema.properties).map(([k, sch]) => {
          const args = p.args || {};
          const setA = (patch) => setP({ args: { ...args, ...patch } });
          const req = tool.schema.required.includes(k);
          const lab = <span className="flex items-center gap-1.5"><span className="font-mono">{k}</span>{req && <span className="text-danger">*</span>}<span className="font-mono text-[10.5px] font-normal text-subtle">{sch.type || "json"}</span></span>;
          if (sch.enum) return <Field key={k} label={lab}><Select value={String(args[k] ?? "")} onChange={(v) => setA({ [k]: v })} options={[{ value: "", label: "—" }, ...sch.enum.filter((x) => x !== "").map((x) => ({ value: String(x), label: String(x) }))]} /></Field>;
          if (sch.type === "boolean") return <label key={k} className="flex items-center justify-between text-[12px]">{lab}<Toggle checked={args[k] === true || args[k] === "true"} onChange={(v) => setA({ [k]: v })} /></label>;
          const long = k === tool.main || LONG_ARGS.has(k) || ["object", "array"].includes(sch.type);
          return <Field key={k} label={lab} hint={argHint(t, tool.name, k, sch).slice(0, 160)}>{text(k, { rows: long ? (k === "timeline" ? 8 : 4) : 0, obj: args, set: setA })}</Field>;
        })}
      </>}

      {node.type === "condition" && <>
        <Field label={t("wf_cond_left")}>{text("left", { ph: "{{step.output}}" })}</Field>
        <Field label={t("wf_cond_op")}><Select value={p.op || "contains"} onChange={(v) => setP({ op: v })} options={cat.condition_ops.map((o) => ({ value: o, label: t(`wf_op_${o}`) }))} /></Field>
        {!["empty", "not_empty"].includes(p.op) && <Field label={t("wf_cond_right")}>{text("right")}</Field>}
        <p className="text-[11.5px] leading-snug text-subtle">{t("wf_cond_hint")}</p>
      </>}

      {node.type === "delay" && <Field label={t("wf_seconds")}><input type="number" min={0} max={86400} value={p.seconds ?? 60} onChange={(e) => setP({ seconds: Number(e.target.value) })} className={inputCls} /></Field>}

      {node.type === "notify" && <>
        <Field label={t("wf_notify_title")}>{text("title")}</Field>
        <Field label={t("wf_notify_text")} hint={t("wf_notify_hint")}>{text("text", { rows: 3 })}</Field>
        <Field label={t("wf_notify_channels")}>
          <div className="flex flex-wrap gap-1.5">
            {["desktop", "push", "discord", "telegram", "sms"].map((c) => {
              const on = (p.channels || []).includes(c);
              return <button key={c} type="button" aria-pressed={on} onClick={() => setP({ channels: on ? (p.channels || []).filter((x) => x !== c) : [...(p.channels || []), c] })}
                className={`rounded-lg px-2.5 py-1 text-[12px] transition ${on ? "bg-accent text-accent-fg" : "bg-hover text-muted hover:text-fg"} ${sending.includes(c) ? "" : "opacity-50"}`}>{channelName(t, c)}</button>;
            })}
          </div>
          {(p.channels || []).some((c) => !sending.includes(c)) && (
            <button type="button" onClick={() => { useStore.getState().setView("settings"); useStore.setState({ settingsTab: "notify" }); }} className="mt-1.5 text-start text-[11.5px] leading-snug text-warn hover:underline">
              {t("wf_notify_off", { list: p.channels.filter((c) => !sending.includes(c)).map((c) => channelName(t, c)).join(", ") })}</button>
          )}
        </Field>
      </>}

      {node.type !== "trigger" && (
        <div>
          <div className="mb-1 text-[12px] font-medium">{t("wf_vars")}</div>
          <div className="flex flex-wrap gap-1">
            {[...upstream.map((n) => `{{${n.id}.output}}`), ...upstream.filter((n) => n.type === "tool").map((n) => `{{${n.id}.file}}`),
              ...(wf.nodes.find((n) => n.type === "trigger")?.params?.kind === "message"
                ? ["{{trigger.text}}", "{{trigger.name}}", "{{trigger.from}}", "{{trigger.channel}}"] : []),
              "{{trigger.date}}", "{{trigger.time}}"].map((v) => (
              <button key={v} onMouseDown={(e) => e.preventDefault()} onClick={() => insert(v)} className="rounded-md bg-hover px-1.5 py-0.5 font-mono text-[11px] text-muted hover:text-fg">{v}</button>
            ))}
          </div>
        </div>
      )}

      {node.type !== "trigger" && <InputsForm wf={wf} node={node} update={update} />}

      {node.type !== "trigger" && (
        <div className="grid grid-cols-2 gap-2">
          <Field label={t("wf_retry")}><input type="number" min={0} max={5} value={node.retry || 0} onChange={(e) => setNode(node.id, { retry: Number(e.target.value) })} className={inputCls} /></Field>
          <Field label={t("wf_timeout")}><input type="number" min={5} max={7200} value={node.timeout || 600} onChange={(e) => setNode(node.id, { timeout: Number(e.target.value) })} className={inputCls} /></Field>
        </div>
      )}

      {out && (
        <div className={`rounded-xl border px-3 py-2 ${out.status === "error" ? "border-danger/40 bg-danger/5" : "border-line"}`}>
          <div className="mb-1 text-[11.5px] text-muted">{t(`wf_st_${out.status}`)}{out.attempts > 1 ? ` · ${t("wf_attempts", { n: out.attempts })}` : ""}</div>
          {out.error && <div className="mb-1 whitespace-pre-wrap text-[12px] text-danger">{out.error}</div>}
          {out.output && <pre className="max-h-56 overflow-auto whitespace-pre-wrap break-words font-mono text-[11.5px] leading-relaxed">{out.output}</pre>}
          <FileLinks wid={wf.id} files={out.files} />
        </div>
      )}

      {node.type !== "trigger" && (
        <div className="flex items-center justify-between gap-2 border-t border-line pt-3">
          <label className="flex items-center gap-2 text-[12px] text-muted"><Toggle checked={!node.disabled} onChange={(v) => setNode(node.id, { disabled: !v })} /> {t("wf_node_on")}</label>
          <Button onClick={() => onRemove(node.id)}><Trash2 size={13} /> {t("wf_remove_node")}</Button>
        </div>
      )}
    </div>
  );
}

function TriggerForm({ p, setP, text, wf }) {
  const t = useT();
  const kind = p.kind || "manual";
  const days = p.days || [0, 1, 2, 3, 4, 5, 6];
  return <>
    <Field label={t("wf_trigger")}>
      <Select value={kind} onChange={(v) => setP({ kind: v, ...(v === "daily" && !p.time ? { time: "09:00" } : {}), ...(v === "interval" && !p.minutes ? { minutes: 60 } : {}), ...(v === "cron" && !p.cron ? { cron: "0 9 * * 1-5" } : {}), ...(v === "message" && !p.channel ? { channel: "telegram" } : {}) })}
        options={["manual", "daily", "interval", "cron", "message"].map((k) => ({ value: k, label: t(`wf_trig_${k}`) }))} />
    </Field>
    {kind === "daily" && <>
      <Field label={t("wf_time")}><input type="time" value={p.time || "09:00"} onChange={(e) => setP({ time: e.target.value })} className={inputCls} /></Field>
      <div>
        <div className="mb-1 text-[12px] font-medium">{t("wf_days")}</div>
        <div className="flex flex-wrap gap-1">
          {[1, 2, 3, 4, 5, 6, 0].map((d) => (
            <button key={d} onClick={() => setP({ days: days.includes(d) ? days.filter((x) => x !== d) : [...days, d] })}
              className={`rounded-lg px-2.5 py-1 text-[12px] ${days.includes(d) ? "bg-accent text-white" : "bg-hover text-muted"}`}>{t(`wf_day_${d}`)}</button>
          ))}
        </div>
      </div>
    </>}
    {kind === "interval" && <Field label={t("wf_minutes")}><input type="number" min={1} max={10080} value={p.minutes ?? 60} onChange={(e) => setP({ minutes: Number(e.target.value) })} className={inputCls} /></Field>}
    {kind === "cron" && <Field label="cron" hint={t("wf_cron_hint")}>{text("cron", { ph: "0 9 * * 1-5" })}</Field>}
    {kind === "message" && <MessageTrigger p={p} setP={setP} text={text} wf={wf} />}
    <p className="text-[11.5px] leading-snug text-subtle">{t(kind === "manual" ? "wf_trig_manual_hint" : kind === "message" ? "wf_trig_msg_hint" : "wf_trig_timed_hint")}</p>
  </>;
}

// "Message received": where messages come from, who may write, which words start it, and how to connect the service.
function MessageTrigger({ p, setP, text, wf }) {
  const t = useT();
  const ch = p.channel || "telegram";
  const notify = useStore((s) => s.notify);
  const [tunnel, setTunnel] = useState("");
  useEffect(() => { api.get("/api/remote").then((r) => setTunnel(r.tunnel_url || "")).catch(() => {}); }, []);
  const hooked = ["whatsapp", "sms", "webhook"].includes(ch);
  const path = wf?.hook_path || "";
  const url = tunnel && path ? tunnel.replace(/\/$/, "") + path : "";
  const copy = (v) => navigator.clipboard?.writeText(v).then(() => notify(t("copied"), "ok")).catch(() => {});
  return <>
    <Field label={t("wf_msg_channel")}>
      <Select value={ch} onChange={(v) => setP({ channel: v })} options={CHANNELS.map((c) => ({ value: c, label: chName(t, c) }))} />
    </Field>
    <div className="rounded-xl bg-hover/60 px-3 py-2 text-[11.5px] leading-snug text-muted">
      <MessageCircle size={13} className="me-1 inline align-[-2px]" />{t(`wf_msg_setup_${ch}`)}
      {wf?.enabled && wf?.listen && !hooked && <div className={`mt-1 ${wf.listen === "on" ? "text-ok" : "text-warn"}`}>{wf.listen === "on" ? t("wf_msg_listening") : wf.listen}</div>}
    </div>
    {hooked && (
      <Field label={t("wf_msg_hook")} hint={url ? t("wf_msg_hook_hint") : t("wf_msg_hook_need_tunnel")}>
        <div className="flex gap-1.5">
          <input readOnly value={url || path} className={`${inputCls} font-mono text-[11px]`} onFocus={(e) => e.target.select()} />
          <Button onClick={() => copy(url || path)}><Copy size={13} /></Button>
        </div>
      </Field>
    )}
    <Field label={t("wf_msg_allow")} hint={t("wf_msg_allow_hint")}>{text("allow", { ph: ch === "telegram" ? "123456789" : ch === "discord" ? "username" : "+905xxxxxxxxx" })}</Field>
    <Field label={t("wf_msg_match")} hint={t("wf_msg_match_hint")}>{text("match", { ph: t("wf_msg_match_ph") })}</Field>
    <Field label={t("wf_msg_sample")} hint={t("wf_msg_sample_hint")}>{text("sample", { rows: 2 })}</Field>
  </>;
}

// Which steps lead into this one (the phone has no canvas to draw edges on; on a computer it is the same as dragging).
function InputsForm({ wf, node, update }) {
  const t = useT();
  const others = wf.nodes.filter((n) => n.id !== node.id);
  const ins = wf.edges.filter((e) => e.to === node.id);
  const toggle = (src, cond) => update((w) => {
    const i = w.edges.findIndex((e) => e.from === src && e.to === node.id && e.cond === cond);
    if (i >= 0) w.edges.splice(i, 1); else w.edges.push({ from: src, to: node.id, cond });
    return w;
  });
  return (
    <details open={ins.length === 0}>
      <summary className="cursor-pointer text-[12px] font-medium">{t("wf_inputs")} <span className="font-normal text-subtle">({ins.length})</span></summary>
      <div className="mt-2 space-y-1">
        {others.map((n) => (n.type === "condition" ? ["true", "false"] : [""]).map((c) => {
          const on = ins.some((e) => e.from === n.id && e.cond === c);
          return (
            <label key={n.id + c} className="flex items-center gap-2 text-[12px]">
              <input type="checkbox" checked={on} onChange={() => toggle(n.id, c)} className="accent-[var(--color-accent,#2563eb)]" />
              <span className="truncate">{nodeTitle(t, n)}{c && <span className={c === "true" ? "text-ok" : "text-danger"}> · {t(c === "true" ? "wf_yes" : "wf_no")}</span>}</span>
            </label>
          );
        }))}
      </div>
    </details>
  );
}

function WorkflowSettings({ wf, setWf, onDelete }) {
  const t = useT();
  const [folder, setFolder] = useState("");
  useEffect(() => { api.get(`/api/workflows/${wf.id}/folder`).then((r) => setFolder(r.path)).catch(() => {}); }, [wf.id]);
  return (
    <div className="space-y-3.5 text-[13px]">
      <Field label={t("wf_description")}><textarea rows={3} value={wf.description || ""} onChange={(e) => setWf({ ...wf, description: e.target.value })} className={inputCls} /></Field>
      <Field label={t("wf_permission")} hint={t("wf_permission_hint")}>
        <Select value={wf.permission_mode || "auto"} onChange={(v) => setWf({ ...wf, permission_mode: v })}
          options={["ask", "auto", "full"].map((m) => ({ value: m, label: t(`perm_${m}`) }))} />
      </Field>
      <label className="flex items-center justify-between gap-3"><span><span className="block text-[12px] font-medium">{t("wf_catch_up")}</span><span className="text-[11px] text-subtle">{t("wf_catch_up_hint")}</span></span>
        <Toggle checked={!!wf.catch_up} onChange={(v) => setWf({ ...wf, catch_up: v })} /></label>
      {folder && (
        <Field label={t("wf_folder")} hint={t("wf_folder_hint")}>
          <div className="flex items-center gap-2 rounded-xl border border-line px-3 py-2">
            <FolderOpen size={14} className="shrink-0 text-muted" /><span className="min-w-0 flex-1 truncate font-mono text-[11.5px]" title={folder}>{folder}</span>
            <button onClick={() => { navigator.clipboard?.writeText(folder); useStore.getState().notify(t("copied"), "ok"); }} className="text-muted hover:text-fg" aria-label={t("copy")}><Copy size={13} /></button>
          </div>
        </Field>
      )}
      <p className="text-[11.5px] leading-snug text-subtle">{t("wf_awake_hint")}</p>
      <div className="border-t border-line pt-3"><Button onClick={onDelete}><Trash2 size={13} /> {t("wf_delete")}</Button></div>
    </div>
  );
}

function FileLinks({ wid, files }) {
  if (!files?.length) return null;
  const url = (f) => `/api/workflows/${wid}/file?path=${encodeURIComponent(f)}`;
  return (
    <div className="mt-2 space-y-1.5">
      {files.map((f) => /\.(png|jpe?g|webp|gif)$/i.test(f)
        ? <a key={f} href={url(f)} target="_blank" rel="noreferrer"><img src={url(f)} alt={f} className="max-h-40 rounded-lg border border-line" /></a>
        : /\.(mp4|webm|mov)$/i.test(f)
          ? <video key={f} src={url(f)} controls className="max-h-52 w-full rounded-lg border border-line" />
          : /\.(mp3|wav|ogg|m4a)$/i.test(f)
            ? <audio key={f} src={url(f)} controls className="w-full" />
            : <a key={f} href={url(f)} target="_blank" rel="noreferrer" className="block truncate font-mono text-[11.5px] text-accent hover:underline">{f}</a>)}
    </div>
  );
}

function RunHistory({ wf }) {
  const t = useT();
  const tick = useStore((s) => s.wfTick);
  const [runs, setRuns] = useState(null);
  const [open, setOpen] = useState(null);
  useEffect(() => { api.get(`/api/workflows/${wf.id}/runs`).then((r) => setRuns(r.runs)).catch(() => setRuns([])); }, [wf.id, tick]);
  const show = async (rid) => setOpen(open?.id === rid ? null : await api.get(`/api/workflows/${wf.id}/runs/${rid}`));
  const byId = Object.fromEntries(wf.nodes.map((n) => [n.id, n]));
  if (runs === null) return <div className="grid place-items-center py-8 text-subtle"><Loader2 size={16} className="animate-spin" /></div>;
  if (!runs.length) return <div className="py-8 text-center text-[12.5px] text-subtle">{t("wf_no_runs")}</div>;
  return (
    <div className="space-y-1.5">
      {runs.map((r) => (
        <div key={r.id} className="rounded-xl border border-line">
          <button onClick={() => show(r.id)} className="flex w-full items-center gap-2 px-3 py-2 text-start">
            <span className={`h-2 w-2 rounded-full ${STATUS_DOT[r.status === "ok" ? "done" : r.status] || "bg-line"}`} />
            <span className="flex-1 text-[12.5px]">{new Date(r.started * 1000).toLocaleString([], { dateStyle: "short", timeStyle: "short" })}</span>
            <span className="text-[11px] text-subtle">{t(`wf_trig_${r.trigger?.kind === "schedule" ? "timed" : "manual"}_short`)}{r.ended ? ` · ${Math.max(1, Math.round(r.ended - r.started))} ${t("unit_s")}` : ""}</span>
          </button>
          {open?.id === r.id && (
            <div className="space-y-2 border-t border-line px-3 py-2">
              {open.error && <div className="text-[12px] text-danger">{open.error}</div>}
              {Object.entries(open.nodes || {}).map(([nid, v]) => (
                <div key={nid}>
                  <div className="flex items-center gap-1.5 text-[12px] font-medium"><span className={`h-1.5 w-1.5 rounded-full ${STATUS_DOT[v.status] || "bg-line"}`} />{byId[nid] ? nodeTitle(t, byId[nid]) : nid}<span className="font-normal text-subtle">· {t(`wf_st_${v.status}`)}</span></div>
                  {v.error && <div className="whitespace-pre-wrap text-[11.5px] text-danger">{v.error}</div>}
                  {v.output && v.status !== "skipped" && <pre className="mt-0.5 max-h-32 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-hover px-2 py-1 font-mono text-[11px]">{String(v.output).slice(0, 4000)}</pre>}
                  <FileLinks wid={wf.id} files={v.files} />
                </div>
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

// ---------------------------------------------------------------------------------------------------------------
function TemplatesDialog({ onClose, onPick }) {
  const t = useT();
  const [items, setItems] = useState(null);
  useEffect(() => { api.get("/api/workflows/templates").then((r) => setItems(r.templates)).catch(() => setItems([])); }, []);
  return (
    <Modal title={t("wf_templates")} onClose={onClose} width="max-w-2xl">
      {!items ? <div className="grid place-items-center py-8"><Loader2 size={16} className="animate-spin" /></div> : (
        <div className="space-y-2.5">
          {items.map((x) => (
            <button key={x.id} onClick={() => onPick(x.id)} className="w-full rounded-2xl border border-line p-4 text-start hover:bg-hover">
              <div className="text-[14px] font-semibold">{x.name}</div>
              <div className="mt-0.5 text-[12px] leading-snug text-muted">{x.description}</div>
              <div className="mt-2 flex flex-wrap items-center gap-1 text-[11px] text-subtle">
                {x.steps.map((s, i) => <span key={i} className="flex items-center gap-1">{i > 0 && <span>→</span>}<span className="rounded-md bg-hover px-1.5 py-0.5">{s}</span></span>)}
              </div>
            </button>
          ))}
          <p className="text-[11.5px] text-subtle">{t("wf_templates_hint")}</p>
        </div>
      )}
    </Modal>
  );
}

function DraftDialog({ onClose, onMade }) {
  const t = useT();
  const models = useModelOptions();
  const [text, setText] = useState("");
  const [model, setModel] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const go = async () => {
    setBusy(true); setErr("");
    try { onMade((await api.post("/api/workflows/draft", { text, model })).workflow); }
    catch (e) { setErr(e.message); }
    finally { setBusy(false); }
  };
  return (
    <Modal title={t("wf_from_sentence")} onClose={onClose} width="max-w-xl"
      footer={<Button variant="primary" disabled={busy || !text.trim()} onClick={go}>{busy ? <Loader2 size={14} className="animate-spin" /> : <Wand2 size={14} />} {t("wf_draft_make")}</Button>}>
      <div className="space-y-3 text-[13px]">
        <textarea autoFocus rows={4} value={text} onChange={(e) => setText(e.target.value)} placeholder={t("wf_draft_ph")} className={inputCls} />
        <Field label={t("wf_model")}><Select value={model} onChange={setModel} options={models} searchable /></Field>
        <p className="text-[11.5px] leading-snug text-subtle">{t("wf_draft_hint")}</p>
        {err && <div className="rounded-xl border border-danger/40 bg-danger/5 px-3 py-2 text-[12px] text-danger">{err}</div>}
      </div>
    </Modal>
  );
}
