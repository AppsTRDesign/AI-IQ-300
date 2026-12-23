import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { CircleHelp, LayoutList, Maximize2, Plus, ZoomIn, ZoomOut } from "lucide-react";
import { useT } from "../../lib/store";
import { STEP, StateIcon, StepIcon, nodeTitle, subtitle } from "./shared";

// The graph. A computer: a canvas (drag steps, drag from a step's lower dot onto another step to connect, drag the
// background to move). A phone: the same graph as a list in run order.

export const NW = 240, NH = 74;
const RING = { running: "border-accent", done: "border-ok/60", error: "border-danger", skipped: "border-line opacity-60", stopped: "border-warn", waiting: "border-line" };

export function runOrder(wf) {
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
}

// Every step one row under the steps it waits for, the steps of a row side by side
export function arrange(wf) {
  const depth = {};
  for (const id of runOrder(wf)) depth[id] = Math.max(0, ...wf.edges.filter((e) => e.to === id && e.from in depth).map((e) => depth[e.from] + 1));
  const rows = {};
  for (const n of wf.nodes) (rows[depth[n.id]] ||= []).push(n);
  for (const [d, row] of Object.entries(rows)) row.forEach((n, i) => { n.pos = { x: Math.round((i - (row.length - 1) / 2) * (NW + 60)), y: d * (NH + 62) }; });
  return wf;
}

export function Canvas({ wf, live, selNode, selEdge, onSelNode, onSelEdge, setNode, update, onAdd, onRemoveEdge }) {
  const t = useT();
  const box = useRef(null);
  const [view, setView] = useState({ x: 0, y: 0, z: 1 });
  const [link, setLink] = useState(null); // {from, cond, x, y}: an edge being drawn
  const [help, setHelp] = useState(false);
  const drag = useRef(null);
  const byId = Object.fromEntries(wf.nodes.map((n) => [n.id, n]));
  const toCanvas = (cx, cy) => {
    const r = box.current.getBoundingClientRect();
    return { x: (cx - r.left - view.x) / view.z, y: (cy - r.top - view.y) / view.z };
  };
  const fit = useCallback((all) => { // by itself never so small that the names cannot be read: then the top is shown
    if (!box.current || !wf.nodes.length) return;
    const r = box.current.getBoundingClientRect();
    const xs = wf.nodes.map((n) => n.pos.x), ys = wf.nodes.map((n) => n.pos.y);
    const minX = Math.min(...xs) - 40, minY = Math.min(...ys), maxX = Math.max(...xs) + NW + 40, maxY = Math.max(...ys) + NH, top = 52; // the "Add step" button keeps its row
    const wide = r.width / (maxX - minX), high = (r.height - top - 24) / (maxY - minY);
    const z = Math.max(0.35, Math.min(1, wide, all === true ? high : Math.max(0.9, high)));
    setView({ z, x: (r.width - (maxX - minX) * z) / 2 - minX * z, y: Math.max(top, (r.height - (maxY - minY) * z) / 2) - minY * z });
  }, [wf]);
  // The step's form beside it takes room: the steps keep their size and the chosen one stays in sight
  const show = () => {
    const n = byId[selNode], r = box.current.getBoundingClientRect();
    if (!n) return false;
    setView((v) => {
      const z = Math.max(0.85, v.z), y = n.pos.y * z + v.y;
      return { z, x: r.width / 2 - (n.pos.x + NW / 2) * z, y: v.z === z && y > 40 && y + NH * z < r.height - 60 ? v.y : r.height / 2 - (n.pos.y + NH / 2) * z };
    });
    return true;
  };
  const count = wf.nodes.length;
  const fitted = useRef(0);
  useEffect(() => { // a new size of the canvas or a new workflow: fitted; adding a step only when it lands outside
    const seen = new ResizeObserver(() => { const w = box.current?.clientWidth || 0; if (w && Math.abs(w - fitted.current) > 4) { fitted.current = w; if (!show()) fit(); } });
    seen.observe(box.current);
    return () => seen.disconnect();
  }, [fit, selNode]);
  const before = useRef(count);
  useEffect(() => { if (count !== before.current) { before.current = count; fit(); } }, [count, fit]);
  const [again, setAgain] = useState(0); // "Arrange": fitted once the new places are drawn
  useEffect(() => { if (again) fit(); }, [again]);

  const onDown = (e) => {
    if (e.button !== 0 || e.target.closest("[data-wf-node],[data-wf-edge],[data-wf-ui]")) return;
    drag.current = { kind: "pan", sx: e.clientX, sy: e.clientY, ox: view.x, oy: view.y };
    onSelNode(null); onSelEdge(null); setHelp(false);
    e.currentTarget.setPointerCapture(e.pointerId);
  };
  const onMove = (e) => {
    const d = drag.current;
    if (link) { const p = toCanvas(e.clientX, e.clientY); setLink({ ...link, x: p.x, y: p.y }); }
    if (!d) return;
    if (d.kind === "pan") setView((v) => ({ ...v, x: d.ox + e.clientX - d.sx, y: d.oy + e.clientY - d.sy }));
    if (d.kind === "node") {
      const dx = (e.clientX - d.sx) / view.z, dy = (e.clientY - d.sy) / view.z;
      if (!d.moved && Math.abs(dx) + Math.abs(dy) < 4) return; // a press is not a move
      d.moved = true;
      setNode(d.id, { pos: { x: Math.round(d.ox + dx), y: Math.round(d.oy + dy) } });
    }
  };
  const onUp = (e) => {
    if (link) {
      const to = document.elementFromPoint(e.clientX, e.clientY)?.closest("[data-wf-node]")?.getAttribute("data-wf-node");
      if (to && to !== link.from && byId[to]?.type !== "trigger") {
        update((w) => {
          if (!w.edges.some((x) => x.from === link.from && x.to === to && x.cond === link.cond)) w.edges.push({ from: link.from, to, cond: link.cond });
          return w;
        });
      }
      setLink(null);
    }
    // the canvas holds the pointer while a step is pressed, so the step never gets its own click: chosen here
    if (drag.current?.kind === "node" && !drag.current.moved) onSelNode(drag.current.id);
    drag.current = null;
  };
  const zoomAt = (f, mx, my) => setView((v) => {
    const z = Math.max(0.3, Math.min(1.8, v.z * f));
    return { z, x: mx - ((mx - v.x) / v.z) * z, y: my - ((my - v.y) / v.z) * z };
  });
  const onWheel = (e) => { const r = box.current.getBoundingClientRect(); zoomAt(e.deltaY < 0 ? 1.1 : 0.9, e.clientX - r.left, e.clientY - r.top); };
  const zoom = (f) => zoomAt(f, box.current.clientWidth / 2, box.current.clientHeight / 2);

  const port = (n, cond) => ({ x: n.pos.x + (cond === "true" ? NW * 0.3 : cond === "false" ? NW * 0.7 : NW / 2), y: n.pos.y + NH });
  const path = (a, b) => { const dy = Math.max(30, Math.abs(b.y - a.y) / 2); return `M ${a.x} ${a.y} C ${a.x} ${a.y + dy}, ${b.x} ${b.y - dy}, ${b.x} ${b.y}`; };
  const ends = (e) => { const a = byId[e.from], b = byId[e.to]; return a && b ? [port(a, a.type === "condition" ? e.cond || "true" : ""), { x: b.pos.x + NW / 2, y: b.pos.y }] : null; };
  const tool = "grid h-9 w-9 place-items-center text-muted hover:bg-hover hover:text-fg";

  return (
    <div ref={box} dir="ltr" onPointerDown={onDown} onPointerMove={onMove} onPointerUp={onUp} onWheel={onWheel}
      className="wf-canvas absolute inset-0 touch-none select-none overflow-hidden"
      style={{ backgroundImage: "radial-gradient(var(--color-line, rgba(127,127,127,.25)) 1px, transparent 1px)", backgroundSize: `${22 * view.z}px ${22 * view.z}px`, backgroundPosition: `${view.x}px ${view.y}px` }}>
      <div className="absolute start-0 top-0 origin-top-left" style={{ transform: `translate(${view.x}px, ${view.y}px) scale(${view.z})` }}>
        <svg className="pointer-events-none absolute start-0 top-0 overflow-visible" width="1" height="1">
          {wf.edges.map((e, i) => {
            const p = ends(e);
            if (!p) return null;
            const on = live?.nodes?.[e.from]?.status === "done" && live?.nodes?.[e.to]?.status && !["skipped", "waiting"].includes(live.nodes[e.to].status);
            return (
              <g key={i} data-wf-edge className="pointer-events-auto cursor-pointer" onClick={() => onSelEdge(selEdge === i ? null : i)}>
                <path d={path(...p)} stroke="transparent" strokeWidth="16" fill="none" />
                <path d={path(...p)} fill="none" strokeWidth={selEdge === i ? 3 : 2}
                  className={selEdge === i ? "stroke-accent" : on ? "stroke-ok" : "stroke-[color:var(--color-subtle,#9ca3af)]"} style={{ opacity: selEdge === i || on ? 1 : 0.5 }} />
                {e.cond && <text x={p[0].x + (e.cond === "true" ? -10 : 10)} y={p[0].y + 24} textAnchor={e.cond === "true" ? "end" : "start"} className={`text-[12px] font-semibold ${e.cond === "true" ? "fill-ok" : "fill-danger"}`}>{t(e.cond === "true" ? "wf_yes" : "wf_no")}</text>}
              </g>
            );
          })}
          {link && byId[link.from] && <path d={path(port(byId[link.from], link.cond), { x: link.x, y: link.y })} fill="none" strokeWidth="2" strokeDasharray="6 4" className="stroke-accent" />}
        </svg>
        {wf.nodes.map((n) => {
          const status = live?.nodes?.[n.id]?.status, on = selNode === n.id;
          return (
            <div key={n.id} data-wf-node={n.id} style={{ left: n.pos.x, top: n.pos.y, width: NW, height: NH }} title={nodeTitle(t, n)}
              className={`absolute rounded-2xl border bg-elev shadow-sm transition-shadow ${status ? RING[status] : "border-line"} ${on ? "outline outline-2 outline-offset-2 outline-accent" : "hover:shadow-md"} ${n.disabled ? "opacity-50" : ""}`}
              onPointerDown={(e) => {
                if (e.button !== 0 || e.target.closest("[data-port]")) return;
                e.stopPropagation();
                drag.current = { kind: "node", id: n.id, sx: e.clientX, sy: e.clientY, ox: n.pos.x, oy: n.pos.y };
                box.current.setPointerCapture(e.pointerId);
              }}>
              {n.type !== "trigger" && <span className="absolute -top-1.5 left-1/2 h-3 w-3 -translate-x-1/2 rounded-full border-2 border-elev bg-subtle" />}
              <div dir={document.documentElement.dir || "ltr"} className="flex h-full cursor-grab items-center gap-3 px-3 active:cursor-grabbing">
                <StepIcon type={n.type} tool={n.params?.tool} />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-[13px] font-semibold"><bdi>{nodeTitle(t, n)}</bdi></div>
                  <div className="truncate text-[11.5px] text-subtle"><bdi>{subtitle(t, n)}</bdi></div>
                </div>
                {status && status !== "waiting" && <span title={t(`wf_st_${status}`)}><StateIcon of={STEP[status] || STEP.waiting} size={17} /></span>}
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
        {selEdge != null && ends(wf.edges[selEdge] || {}) && (() => {
          const [a, b] = ends(wf.edges[selEdge]);
          return (
            <div data-wf-ui style={{ left: (a.x + b.x) / 2, top: (a.y + b.y) / 2 }} className="absolute flex -translate-x-1/2 -translate-y-1/2 items-center gap-0.5 whitespace-nowrap rounded-xl border border-line bg-elev p-1 text-[12px] shadow-lg">
              <button onClick={() => onAdd(selEdge)} className="flex items-center gap-1 rounded-lg px-2 py-1 font-medium text-accent hover:bg-hover"><Plus size={13} /> {t("wf_insert")}</button>
              <button onClick={() => onRemoveEdge(selEdge)} className="rounded-lg px-2 py-1 text-danger hover:bg-hover">{t("wf_unlink")}</button>
            </div>
          );
        })()}
      </div>
      <div data-wf-ui className="absolute bottom-3 end-3 flex overflow-hidden rounded-xl border border-line bg-elev shadow-sm">
        <button onClick={() => zoom(0.87)} className={tool} title={t("wf_zoom_out")} aria-label={t("wf_zoom_out")}><ZoomOut size={15} /></button>
        <button onClick={() => zoom(1.15)} className={tool} title={t("wf_zoom_in")} aria-label={t("wf_zoom_in")}><ZoomIn size={15} /></button>
        <button onClick={() => fit(true)} className={tool} title={t("wf_fit")} aria-label={t("wf_fit")}><Maximize2 size={15} /></button>
        <button onClick={() => { update(arrange); setAgain((n) => n + 1); }} className={tool} title={t("wf_arrange")} aria-label={t("wf_arrange")}><LayoutList size={15} /></button>
        <button onClick={() => setHelp(!help)} aria-expanded={help} className={tool} title={t("wf_help")} aria-label={t("wf_help")}><CircleHelp size={15} /></button>
      </div>
      {help && <div data-wf-ui dir="auto" className="fade-in absolute bottom-14 end-3 w-72 max-w-[calc(100%-1.5rem)] rounded-2xl border border-line bg-elev p-3 text-[12.5px] leading-relaxed text-muted shadow-lg">{t("wf_canvas_hint")}</div>}
    </div>
  );
}

export function StepList({ wf, live, onPick, onAdd }) {
  const t = useT();
  const order = useMemo(() => runOrder(wf), [wf]);
  const byId = Object.fromEntries(wf.nodes.map((n) => [n.id, n]));
  return (
    <div className="absolute inset-0 overflow-y-auto px-3 py-3">
      {order.map((id, i) => {
        const n = byId[id], status = live?.nodes?.[id]?.status;
        const conds = wf.edges.filter((e) => e.to === id && e.cond && byId[e.from]);
        return (
          <div key={id}>
            {i > 0 && <div className="ms-8 h-4 border-s-2 border-line" />}
            <button onClick={() => onPick(id)} className={`flex w-full items-center gap-3 rounded-2xl border bg-elev px-3 py-3 text-start ${status ? RING[status] : "border-line"} ${n.disabled ? "opacity-50" : ""}`}>
              <StepIcon type={n.type} tool={n.params?.tool} size={18} box="h-10 w-10" />
              <span className="min-w-0 flex-1">
                <span className="block truncate text-[14px] font-semibold">{nodeTitle(t, n)}</span>
                <span className="block truncate text-[12px] text-subtle">{subtitle(t, n)}</span>
                {conds.length > 0 && <span className="block truncate text-[11.5px] text-orange-500">{conds.map((e) => `${nodeTitle(t, byId[e.from])}: ${t(e.cond === "true" ? "wf_yes" : "wf_no")}`).join(", ")}</span>}
              </span>
              {status && status !== "waiting" && <StateIcon of={STEP[status] || STEP.waiting} size={17} />}
            </button>
          </div>
        );
      })}
      <div className="ms-8 h-4 border-s-2 border-dashed border-line" />
      <button onClick={() => onAdd(null)} className="flex w-full items-center justify-center gap-1.5 rounded-2xl border border-dashed border-line py-3 text-[13px] font-medium text-muted hover:bg-hover"><Plus size={15} /> {t("wf_add_node")}</button>
    </div>
  );
}
