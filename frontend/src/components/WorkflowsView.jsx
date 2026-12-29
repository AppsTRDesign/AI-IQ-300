import { Paged } from "./Pager";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Check, ChevronLeft, CloudOff, Loader2, Play, Plus, ShieldCheck, Square, Workflow, X } from "lucide-react";
import { api } from "../lib/api";
import { useStore, useT } from "../lib/store";
import { Canvas, NH, StepList } from "./workflows/Canvas";
import { NewDialog, Palette, WorkflowSettings } from "./workflows/Dialogs";
import { NodeForm } from "./workflows/Form";
import { Runs } from "./workflows/Runs";
import { RUN, StateIcon, ago, nodeTitle, runState, scheduleText, toolName, triggerIcon, triggerOf, useWide, when } from "./workflows/shared";
import { Button, Modal, Toggle } from "./ui";

// Automations: the app's own tools joined into flows that run by themselves. The list on the left; one automation has
// its steps (Canvas, Form), its runs (Runs) and its settings.

const uid = (nodes, base) => {
  const ids = new Set(nodes.map((n) => n.id));
  let i = 1;
  while (ids.has(`${base}${i}`)) i += 1;
  return `${base}${i}`;
};
const LAST = "aiiq_wf_last";
// The switch alone, from the list or the editor: saved by itself, so neither writes the other's steps back
const flipWorkflow = (id, on, after) => api.put(`/api/workflows/${id}/enabled`, { on })
  .catch((e) => useStore.getState().notify(useStore.getState().t("save_failed"), "error", e.message)).then(after);

export default function WorkflowsView() {
  const t = useT();
  const wide = useWide("(min-width: 1100px)"); // the list stays beside the editor only where both fit
  const tick = useStore((s) => s.wfTick);
  const target = useStore((s) => s.wfOpen); // a notification was clicked: {wid, rid, file}
  const [list, setList] = useState(null);
  const [failed, setFailed] = useState(false);
  const [cat, setCat] = useState(null); // the kinds of steps: the editor cannot draw anything without them
  const [noCat, setNoCat] = useState("");
  const [sel, setSel] = useState(null);
  const [making, setMaking] = useState(false);
  const load = useCallback(() => api.get("/api/workflows").then((r) => {
    setList(r.workflows); setFailed(false);
    useStore.setState((s) => { // a page opened while something runs or waits shows it as well, not only what happens from now on
      const wfLive = { ...s.wfLive };
      for (const x of r.running) wfLive[x.id] = { ...wfLive[x.id], workflow_id: x.workflow_id, status: "running", started: x.started, test: x.test,
        nodes: { ...Object.fromEntries(Object.entries(x.nodes).map(([k, v]) => [k, { ...wfLive[x.id]?.nodes?.[k], status: v }])) } };
      for (const [id, x] of Object.entries(wfLive)) if (x.status === "running" && !r.running.some((y) => y.id === id) && Date.now() / 1000 - (x.started || 0) > 5) delete wfLive[id];
      return { wfLive, wfApprovals: r.approvals };
    });
  }).catch(() => { setFailed(true); setList((l) => l || []); }), []);
  const loadCat = useCallback(() => api.get("/api/workflows/node-types").then(setCat).catch((e) => setNoCat(e.message)), []);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { // again until they are there
    if (cat) return undefined;
    loadCat();
    const h = setInterval(loadCat, 5000);
    return () => clearInterval(h);
  }, [cat, loadCat]);
  useEffect(() => { if (tick) load(); }, [tick, load]);
  useEffect(() => { // the one opened last, else the first; on a phone the list comes first
    if (!list || target || list.some((w) => w.id === sel)) return;
    // The open one is gone (deleted here or in another window): it stayed chosen and the page waited for it for ever
    if (!list.length || !wide) { if (sel) setSel(null); return; }
    const last = localStorage.getItem(LAST);
    setSel(list.some((w) => w.id === last) ? last : list[0].id);
  }, [list, wide, sel, target]);
  useEffect(() => { if (sel) localStorage.setItem(LAST, sel); }, [sel]);
  useEffect(() => {
    if (!target || !list) return;
    if (list.some((w) => w.id === target.wid)) setSel(target.wid);
    else { if (!failed) useStore.getState().notify(t("err_wf_gone"), "info"); useStore.setState({ wfOpen: null }); }
  }, [target, list]);

  const create = async (body) => {
    const w = await api.post("/api/workflows", body);
    await load();
    setSel(w.id);
    setMaking(false);
  };
  const current = list?.find((w) => w.id === sel);
  const showList = wide || !current;

  return (
    <div className="flex min-h-0 flex-1">
      {showList && (
        <aside className={`${wide ? "w-[300px] border-e border-line" : "flex-1"} flex min-h-0 shrink-0 flex-col`}>
          <div className="flex items-center gap-2 px-4 pb-3 pt-3.5">
            <h1 className="flex-1 text-[17px] font-semibold">{t("wf_title")}</h1>
            <Button variant="primary" onClick={() => setMaking(true)}><Plus size={14} /> {t("wf_new")}</Button>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto px-2 pb-4">
            {list === null && <div className="grid place-items-center py-10 text-subtle"><Loader2 size={18} className="animate-spin" /></div>}
            {failed && <button onClick={load} className="mx-2 mb-2 rounded-xl bg-danger/5 px-3 py-2 text-start text-[12.5px] text-danger">{t("err_app_down")}</button>}
            {list?.length === 0 && !failed && (
              <div className="px-4 py-10 text-center">
                <Workflow size={36} className="mx-auto mb-3 text-subtle opacity-50" />
                <p className="mb-4 text-[13px] leading-relaxed text-muted">{t("wf_desc")}</p>
                <Button variant="primary" onClick={() => setMaking(true)}><Plus size={14} /> {t("wf_new_title")}</Button>
              </div>
            )}
            <Paged items={list || []} size={15} sm at={(list || []).findIndex((w) => w.id === sel)}>{(w) => <ListRow key={w.id} w={w} active={wide && w.id === sel} onClick={() => setSel(w.id)} onChange={load} />}</Paged>
          </div>
        </aside>
      )}
      {current && cat ? (
        <Editor key={current.id} initial={current} cat={cat} onBack={wide ? null : () => setSel(null)} onChanged={load} target={target?.wid === current.id ? target : null}
          onDeleted={() => { setList((l) => l?.filter((w) => w.id !== current.id)); load(); }} onCopy={(wf) => create({ workflow: { ...wf, name: `${wf.name} (2)` } })} />
      ) : (current || (wide && list?.length > 0)) && (
        <div className="flex flex-1 flex-col items-center justify-center gap-3 p-6 text-center text-[13px] text-subtle">
          {noCat ? <><CloudOff size={22} /><p>{noCat}</p></> : <Loader2 size={18} className="animate-spin" />}
          <div className="flex gap-2">
            {!wide && <Button onClick={() => setSel(null)}>{t("back")}</Button>}
            {noCat && <Button onClick={loadCat}>{t("reload")}</Button>}
          </div>
        </div>
      )}
      {making && <NewDialog onClose={() => setMaking(false)} onCreate={create} />}
    </div>
  );
}

function ListRow({ w, active, onClick, onChange }) {
  const t = useT();
  const wfLive = useStore((s) => s.wfLive);
  const asks = useStore((s) => s.wfApprovals);
  const live = Object.entries(wfLive).find(([, r]) => r.workflow_id === w.id && r.status === "running");
  const waits = live && asks.some((a) => a.run_id === `wf-${live[0]}`);
  const p = triggerOf(w)?.params || {}, Icon = triggerIcon(p), last = w.last_run;
  const state = live ? RUN.running : last && runState(last);
  const line = waits ? t("wf_waits_ok") : live ? t("wf_run_running") : last ? `${t(state.key)} · ${ago(last.ended)}` : t("wf_never_ran");
  return (
    <div onClick={onClick} role="button" tabIndex={0} onKeyDown={(e) => e.key === "Enter" && e.target === e.currentTarget && onClick()} aria-current={active || undefined}
      className={`mb-1 flex cursor-pointer items-center gap-3 rounded-2xl px-3 py-2.5 ${active ? "bg-active" : "hover:bg-hover"}`}>
      <span className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl ${w.enabled ? "bg-accent-soft text-accent" : "bg-hover text-subtle"}`}><Icon size={17} /></span>
      <span className="min-w-0 flex-1">
        <span className="block truncate text-[13.5px] font-medium">{w.name}</span>
        <span className="block truncate text-[11.5px] text-muted">{scheduleText(t, p)}</span>
        <span className={`flex items-center gap-1 truncate text-[11.5px] ${waits ? "font-medium text-warn" : "text-subtle"}`}>{waits ? <ShieldCheck size={12} /> : state && <StateIcon of={state} size={12} />}<span className="truncate">{line}</span></span>
      </span>
      <span onClick={(e) => e.stopPropagation()} title={t("wf_enabled_hint")}><Toggle checked={!!w.enabled} label={`${t("wf_enabled")}: ${w.name}`} onChange={(on) => flipWorkflow(w.id, on, onChange)} /></span>
    </div>
  );
}

const body = ({ enabled, ...rest }) => rest; // eslint-disable-line no-unused-vars -- the switch is saved on its own

function Editor({ initial, cat, onBack, onChanged, onDeleted, onCopy, target }) {
  const t = useT();
  const wide = useWide();
  const st = useStore.getState();
  const [wf, setWf] = useState(initial);
  const [tab, setTab] = useState(target?.rid ? "runs" : "steps");
  const [picked, setPicked] = useState(target?.rid || null); // the run that is read
  const [openFirst, setOpenFirst] = useState(!!target?.file);
  const [selNode, setSelNode] = useState(null);
  const [selEdge, setSelEdge] = useState(null);
  const [state, setState] = useState("saved"); // saved | saving | failed
  const [problems, setProblems] = useState(initial.problems || []);
  const [palette, setPalette] = useState(null); // {edge}: which connection the new step goes into, null = after the chosen step
  useEffect(() => { // a notification clicked while this automation is open
    if (!target) return;
    if (target.rid) { setTab("runs"); setPicked(target.rid); setOpenFirst(!!target.file); }
    useStore.setState({ wfOpen: null });
  }, [target]);

  // raw store slices only: a selector that builds a new object on every call re-renders forever (React #185)
  const wfLive = useStore((s) => s.wfLive);
  const wfApprovals = useStore((s) => s.wfApprovals);
  const live = useMemo(() => {
    const runs = Object.entries(wfLive).filter(([, r]) => r.workflow_id === wf.id).sort((a, b) => (b[1].started || 0) - (a[1].started || 0));
    return runs[0] ? { id: runs[0][0], ...runs[0][1] } : null;
  }, [wfLive, wf.id]);
  const [lastRun, setLastRun] = useState(null); // after a reload the steps still show what they gave the last time
  const lastId = initial.last_run?.id;
  useEffect(() => { if (lastId) api.get(`/api/workflows/${wf.id}/runs/${lastId}`).then(setLastRun).catch(() => {}); }, [lastId, wf.id]);
  const approvals = useMemo(() => wfApprovals.filter((a) => live && a.run_id === `wf-${live.id}`), [wfApprovals, live]);
  const running = live?.status === "running";
  const atWork = running ? wf.nodes.filter((n) => live.nodes?.[n.id]?.status === "running") : [];

  // Autosave: shortly after the last change, again until it succeeds, and at once when the page is left
  const quiet = useRef(wf); // the copy that came from the server: nothing to save
  const mine = useRef(wf), at = useRef(initial.updated || 0), again = useRef(0);
  mine.current = wf;
  const turn = useRef(null); // one after the other: of two on their way at once the older could be written last
  const save = () => (turn.current = Promise.resolve(turn.current).then(send));
  const send = async () => {
    const sent = mine.current;
    if (quiet.current === sent) return true;
    try {
      const r = await api.put(`/api/workflows/${sent.id}`, body(sent));
      at.current = r.updated || 0;
      setProblems(r.problems || []);
      if (mine.current === sent) { quiet.current = sent; setState("saved"); }
      onChanged();
      return true;
    } catch (e) {
      setState("failed");
      again.current = setTimeout(() => quiet.current !== mine.current && save(), 5000);
      return e;
    }
  };
  useEffect(() => { // changed in another window or by the switch in the list: shown here, unless a change of this window is on its way
    if (quiet.current !== mine.current || (initial.updated || 0) < at.current) return; // a list read before the last save is older than the screen
    at.current = initial.updated || 0;
    quiet.current = initial;
    setWf(initial); setProblems(initial.problems || []);
  }, [initial]);
  useEffect(() => {
    if (quiet.current === wf) return undefined;
    setState("saving");
    clearTimeout(again.current);
    const h = setTimeout(save, 600);
    return () => clearTimeout(h);
  }, [wf]);
  useEffect(() => {
    const leave = () => quiet.current !== mine.current && fetch(`/api/workflows/${wf.id}`, { method: "PUT", keepalive: true, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body(mine.current)) }).catch(() => {});
    addEventListener("pagehide", leave);
    return () => { removeEventListener("pagehide", leave); clearTimeout(again.current); if (quiet.current !== mine.current) save(); };
  }, []);

  const update = (fn) => setWf((w) => fn(structuredClone(w)));
  const setNode = (id, patch) => update((w) => { const n = w.nodes.find((x) => x.id === id); if (n) Object.assign(n, typeof patch === "function" ? patch(n) : patch); return w; });
  const addNode = (type, tool) => {
    const id = uid(wf.nodes, type === "tool" ? (tool || "tool").replace(/[^a-z]/gi, "").slice(0, 10) || "tool" : type);
    const edge = palette.edge != null ? wf.edges[palette.edge] : null;
    update((w) => {
      const anchor = w.nodes.find((n) => n.id === (edge ? edge.from : selNode)) || w.nodes.reduce((a, b) => (b.pos.y > a.pos.y ? b : a), w.nodes[0]);
      const params = type === "tool" ? { tool, args: {} } : type === "condition" ? { match: "all", rules: [{ left: "", op: "contains", right: "" }] }
        : type === "delay" ? { seconds: 60 } : type === "notify" ? { title: w.name, text: "" } : type === "ai" ? { prompt: "", model: "" } : type === "team" ? { task: "", work: "", who: [], as: {}, model: "" } : {};
      const n = { id, type, label: "", params, pos: { x: 0, y: 0 }, retry: 0, timeout: ["edit_video", "generate_video", "animate_image"].includes(tool) ? 1800 : type === "team" ? 7200 : 600 };
      if (edge) {
        const to = w.nodes.find((x) => x.id === edge.to);
        n.pos = { x: to.pos.x, y: to.pos.y };
        for (const x of w.nodes) if (x.pos.y >= to.pos.y - 5) x.pos.y += NH + 62; // room for it
        w.edges.splice(palette.edge, 1, { from: edge.from, to: id, cond: edge.cond || "" }, { from: id, to: edge.to, cond: type === "condition" ? "true" : "" });
      } else if (anchor) {
        n.pos = { x: anchor.pos.x, y: anchor.pos.y + NH + 62 };
        while (w.nodes.some((x) => Math.abs(x.pos.x - n.pos.x) < 200 && Math.abs(x.pos.y - n.pos.y) < NH + 10)) n.pos.x += 300; // never on top of another
        w.edges.push({ from: anchor.id, to: id, cond: anchor.type === "condition" ? (w.edges.some((e) => e.from === anchor.id && e.cond === "true") ? "false" : "true") : "" });
      }
      w.nodes.push(n);
      return w;
    });
    setPalette(null); setSelEdge(null); setSelNode(id);
  };
  const undoable = (before, text) => st.notify(text, "info", "", { actions: [{ label: t("undo"), run: () => { setWf(before); st.dismiss(useStore.getState().toasts.find((x) => x.text === text)?.id); } }] });
  const removeNode = (id) => {
    const n = wf.nodes.find((x) => x.id === id);
    if (!n || n.type === "trigger") return;
    undoable(wf, t("wf_removed", { name: nodeTitle(t, n) }));
    update((w) => { // the steps before it go on to the steps after it: the flow is not cut in two
      const ins = w.edges.filter((e) => e.to === id), outs = w.edges.filter((e) => e.from === id);
      w.nodes = w.nodes.filter((x) => x.id !== id);
      w.edges = w.edges.filter((e) => e.from !== id && e.to !== id);
      if (n.type !== "condition") for (const a of ins) for (const b of outs) if (!w.edges.some((e) => e.from === a.from && e.to === b.to && (e.cond || "") === (a.cond || ""))) w.edges.push({ from: a.from, to: b.to, cond: a.cond || "" });
      return w;
    });
    setSelNode(null);
  };
  const removeEdge = (i) => { undoable(wf, t("wf_unlinked")); update((w) => { w.edges.splice(i, 1); return w; }); setSelEdge(null); };
  useEffect(() => {
    const onKey = (e) => {
      if (tab !== "steps" || useStore.getState().dialog || document.querySelector('[role="dialog"]')) return;
      if (/^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName) || document.activeElement?.isContentEditable) return;
      if (e.key === "Escape") { setSelNode(null); setSelEdge(null); }
      if (e.key !== "Delete" && e.key !== "Backspace") return;
      if (selEdge != null) removeEdge(selEdge);
      else if (selNode) removeNode(selNode);
    };
    addEventListener("keydown", onKey);
    return () => removeEventListener("keydown", onKey);
  });

  const start = async (url = `/api/workflows/${wf.id}/run`, show = true) => {
    if (quiet.current !== mine.current) { const ok = await save(); if (ok !== true) { st.notify(t("save_failed"), "error", ok.message); return; } }
    try {
      const { run_id } = await api.post(url);
      if (show && tab === "runs") setPicked(run_id);
    } catch (e) { st.notify(t("wf_run_failed"), "error", e.message); }
  };
  const stop = () => live && api.post(`/api/workflows/runs/${live.id}/stop`).catch((e) => st.notify(e.message, "error"));
  const del = async () => {
    if (await st.deleteWork({ wid: wf.id, title: wf.name })) { quiet.current = mine.current; onDeleted(); }
  };
  const node = wf.nodes.find((n) => n.id === selNode);
  const trig = triggerOf(wf);
  const openStep = (id) => { setTab("steps"); setSelNode(id); };
  const close = () => setSelNode(null);
  const form = node && <NodeForm key={node.id} wf={{ ...wf, enabled: initial.enabled, listen: initial.listen, hook_path: initial.hook_path }} node={node} cat={cat} seen={{ ...lastRun?.nodes, ...Object.fromEntries(Object.entries(live?.nodes || {}).filter(([, v]) => v.output)) }} live={live?.nodes?.[node.id]?.status && !["waiting", "skipped"].includes(live.nodes[node.id].status) ? live : { nodes: lastRun?.nodes, status: live?.status }}
    setNode={setNode} update={update} onRemove={removeNode} onTry={(nid) => start(`/api/workflows/${wf.id}/nodes/${nid}/try`, false)} />;
  const tabs = [["steps", t("wf_steps")], ["runs", t("wf_runs")], ["settings", t("wf_tab_settings")]];

  return (
    <div className="flex min-h-0 min-w-0 flex-1 flex-col">
      <header className="border-b border-line px-3 pt-2.5 sm:px-4">
        <div className="flex items-center gap-2">
          {onBack && <button onClick={onBack} className="-ms-1 rounded-lg p-1.5 text-muted hover:bg-hover" aria-label={t("back")}><ChevronLeft size={18} /></button>}
          <div className="min-w-0 flex-1">
            <input value={wf.name} onChange={(e) => setWf({ ...wf, name: e.target.value })} aria-label={t("wf_name")}
              className="-ms-1.5 w-full truncate rounded-lg bg-transparent px-1.5 rtl:text-right py-0.5 text-[16px] font-semibold outline-none hover:bg-hover focus:bg-hover" />
            <button onClick={() => trig && openStep(trig.id)} className="flex max-w-full items-center gap-1.5 truncate text-[12px] text-muted hover:text-fg">
              <span className="truncate">{scheduleText(t, trig?.params)}{initial.enabled && initial.next_at ? ` · ${t("wf_next")} ${when(initial.next_at)}` : ""}</span></button>
          </div>
          <span title={t("wf_enabled_hint")} className="flex shrink-0 items-center gap-2 text-[12.5px] text-muted"><span className="hidden sm:inline">{t(initial.enabled ? "wf_enabled" : "wf_disabled")}</span>
            <Toggle checked={!!initial.enabled} onChange={(v) => flipWorkflow(wf.id, v, onChanged)} label={t("wf_enabled")} /></span>
          {running
            ? <Button onClick={stop}><Square size={13} /> {t("stop")}</Button>
            : <Button variant="primary" disabled={problems.length > 0} onClick={() => start()} title={problems[0] || t("wf_run")} aria-label={t("wf_run")}><Play size={14} /> <span className="hidden sm:inline">{t("wf_run")}</span></Button>}
        </div>
        <div className="mt-1.5 flex items-end gap-1">
          <div role="tablist" className="flex min-w-0 flex-1 gap-1">
            {tabs.map(([id, label]) => (
              <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)} className={`-mb-px flex items-center gap-1.5 border-b-2 px-2.5 pb-2 pt-1 text-[13px] ${tab === id ? "border-accent font-medium" : "border-transparent text-muted hover:text-fg"}`}>
                {label}{id === "runs" && running && <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-accent" />}</button>
            ))}
          </div>
          <span className={`flex items-center gap-1 pb-2 text-[11.5px] ${state === "failed" ? "text-danger" : "text-subtle"}`}>
            {state === "failed" && <CloudOff size={13} />}<span className={state === "failed" ? "" : "hidden sm:inline"}>{t(state === "failed" ? "wf_save_retry" : state === "saving" ? "wf_saving" : "saved")}</span></span>
        </div>
      </header>
      {approvals.map((a) => <ApprovalBar key={a.approval_id} a={a} step={atWork.length === 1 ? nodeTitle(t, atWork[0]) : ""} />)}
      {tab === "steps" && problems.length > 0 && (
        <div className="border-b border-warn/30 bg-warn/5 px-4 py-2 text-[12.5px] text-warn">{problems.slice(0, 3).map((x) => <div key={x}>{x}</div>)}</div>
      )}
      {tab === "steps" && live && ["error", "stopped"].includes(live.status) && live.error && (
        <button onClick={() => { if (!live.test) { setTab("runs"); setPicked(live.id); } }} className="border-b border-danger/30 bg-danger/5 px-4 py-2 text-start text-[12.5px] text-danger">{live.error}</button>
      )}
      <div className="relative flex min-h-0 flex-1">
        {tab === "steps" && <>
          <div className="relative min-w-0 flex-1">
            {wide
              ? <Canvas wf={wf} live={live} selNode={selNode} selEdge={selEdge} onSelNode={(id) => { setSelNode(id); setSelEdge(null); }}
                  onSelEdge={(i) => { setSelEdge(i); setSelNode(null); }} setNode={setNode} update={update} onAdd={(edge) => setPalette({ edge })} onRemoveEdge={removeEdge} />
              : <StepList wf={wf} live={live} onPick={setSelNode} onAdd={() => setPalette({ edge: null })} />}
            {wide && <Button onClick={() => setPalette({ edge: null })} className="absolute start-3 top-3 shadow-sm"><Plus size={14} /> {t("wf_add_node")}</Button>}
          </div>
          {node && wide && (
            <aside className="flex w-[360px] shrink-0 flex-col border-s border-line lg:w-[390px]">
              <div className="flex items-center gap-2 border-b border-line px-4 py-2.5">
                <span className="min-w-0 flex-1"><span className="block truncate text-[14px] font-semibold">{nodeTitle(t, node)}</span>
                  {node.label && <span className="block truncate text-[11.5px] text-subtle">{node.type === "tool" ? toolName(t, node.params.tool) : t(`wf_type_${node.type}`)}</span>}</span>
                <button onClick={close} className="rounded-lg p-1.5 text-muted hover:bg-hover" aria-label={t("close")}><X size={16} /></button>
              </div>
              <div className="min-h-0 flex-1 overflow-y-auto px-4 py-3.5">{form}</div>
            </aside>
          )}
          {node && !wide && <Modal title={nodeTitle(t, node)} onClose={close} width="max-w-lg">{form}</Modal>}
        </>}
        {tab === "runs" && <Runs wf={wf} live={live} wide={wide} picked={picked} setPicked={setPicked} onStep={openStep} onRun={start} openFirst={openFirst} onOpened={() => setOpenFirst(false)} />}
        {tab === "settings" && <div className="min-w-0 flex-1 overflow-y-auto"><WorkflowSettings wf={wf} setWf={setWf} onDelete={del} onCopy={() => onCopy(body(wf))} /></div>}
      </div>
      {palette && <Palette cat={cat} trigger={trig?.params?.kind} onClose={() => setPalette(null)} onPick={addNode} />}
    </div>
  );
}

function ApprovalBar({ a, step }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  const answer = (approved) => api.post(`/api/approvals/${a.approval_id}`, { hash: a.hash, approved }).catch((e) => useStore.getState().notify(e.message, "error"));
  const op = a.op || {};
  const what = op.file || op.path || op.command || op.url || "";
  const more = [op.method && `${op.method} ${op.url || ""}`, op.file, op.body, op.command].filter(Boolean).join("\n");
  return (
    <div className="border-b border-accent/30 bg-accent-soft px-4 py-2.5 text-[13px]">
      <div className="flex flex-wrap items-center gap-2">
        <ShieldCheck size={16} className="shrink-0 text-accent" />
        <span className="min-w-[10rem] flex-1"><span className="block font-semibold">{t("wf_approval")}</span>
          <button onClick={() => setOpen(!open)} aria-expanded={open} className="line-clamp-1 break-all text-start text-[12px] text-muted hover:text-fg">{step || toolName(t, op.tool || op.kind || a.category)}{what && ` · ${what}`}</button></span>
        <Button onClick={() => answer(false)}><X size={13} /> {t("deny")}</Button>
        <Button variant="primary" onClick={() => answer(true)}><Check size={13} /> {t("approve")}</Button>
      </div>
      {open && more && <pre className="mt-2 max-h-48 overflow-auto whitespace-pre-wrap break-words rounded-xl bg-elev px-3 py-2 font-mono text-[11.5px]">{more}</pre>}
    </div>
  );
}
