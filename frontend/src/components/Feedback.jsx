import { useEffect, useRef, useState } from "react";
import { AlertCircle, AlertTriangle, CheckCircle2, ChevronRight, Info, Loader2, X } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { errorText, explain } from "../lib/errors";
import { trapFocus } from "./ui";

// System notifications: stacked toasts (bottom-right on desktop, top on mobile), never blocking.
export function Toaster() {
  const toasts = useStore((s) => s.toasts);
  const ms = useStore((s) => s.modelStatus);
  const t = useT();
  const busyId = useRef(null);
  useEffect(() => {
    const st = useStore.getState();
    if (busyId.current) { st.dismiss(busyId.current); busyId.current = null; }
    if (!ms) return;
    if (ms.state === "switching") busyId.current = st.notify(t("model_switching", { model: ms.model }), "busy");
    else if (ms.state === "ready") st.notify(ms.message ? t(`model_msg_${ms.message}`) : t("model_ready", { model: ms.model }), ms.message ? "info" : "ok");
    else if (ms.state === "error") st.notify(t("model_load_failed"), "error", ms.message);
    else if (ms.state === "memory") st.notify(t("ram_guard_title"), "warn", ms.message); // the RAM guard unloaded a model
    if (ms.state !== "switching") useStore.setState({ modelStatus: null });
  }, [ms?.state, ms?.model, ms?.message]);
  const ICON = { ok: CheckCircle2, error: AlertCircle, busy: Loader2, warn: AlertTriangle, info: Info };
  const COLOR = { ok: "text-ok", error: "text-danger", busy: "text-accent animate-spin", warn: "text-warn", info: "text-accent" };
  return (
    <div className="pointer-events-none fixed inset-x-0 top-3 z-[70] flex flex-col items-center gap-2 px-3 sm:inset-x-auto sm:bottom-5 sm:end-5 sm:top-auto sm:items-end">
      {toasts.map((x) => {
        const Icon = ICON[x.kind] || Info;
        return (
          <div key={x.id} data-toast={x.id} className="fade-in pointer-events-auto flex w-full max-w-sm items-start gap-2.5 rounded-2xl border border-line bg-elev px-3.5 py-3 text-[13px] shadow-xl shadow-black/10">
            <Icon size={17} className={`mt-px shrink-0 ${COLOR[x.kind] || ""}`} />
            <div className="min-w-0 flex-1">
              <div className="font-medium leading-snug">{x.text}</div>
              {x.detail && <div className={`mt-0.5 whitespace-pre-line break-words text-xs text-muted ${x.actions ? "" : "line-clamp-3"}`}>{x.detail}</div>}
              {x.raw && <RawError text={x.raw} />}
              {x.actions?.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-2">
                  {x.actions.map((a) => <button key={a.label} onClick={a.run} className="rounded-lg border border-line px-2 py-1 text-xs font-medium hover:border-accent hover:text-accent">{a.label}</button>)}
                </div>
              )}
            </div>
            <button onClick={() => useStore.getState().dismiss(x.id)} title={t("close")} aria-label={t("close")} className="rounded-md p-0.5 text-subtle hover:bg-hover hover:text-fg"><X size={14} /></button>
          </div>
        );
      })}
    </div>
  );
}

// The words of the service or the system, closed until the user asks for them. An open one stays: the notice waits.
export function RawError({ text }) {
  const t = useT();
  const [open, setOpen] = useState(false);
  return (
    <div className="mt-1.5">
      <button type="button" aria-expanded={open} onClick={(e) => { useStore.getState().hold(e.currentTarget.closest("[data-toast]")?.dataset.toast); setOpen(!open); }}
        className="flex items-center gap-1 text-[11.5px] text-subtle hover:text-fg">
        <ChevronRight size={12} className={`transition-transform ${open ? "rotate-90" : "rtl:rotate-180"}`} />{t("tech_detail")}
      </button>
      {open && <pre dir="ltr" className="mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-panel px-2.5 py-2 font-mono text-[11px] leading-relaxed text-muted">{text}</pre>}
    </div>
  );
}

// Styled confirm dialog (replaces window.confirm). Enter confirms, Escape cancels.
export function ConfirmDialog() {
  const c = useStore((s) => s.confirmState);
  const t = useT();
  const btn = useRef(null);
  const box = useRef(null);
  const [checked, setChecked] = useState(false); // an option of the question (c.check): off every time it opens
  useEffect(() => {
    if (!c) return;
    setChecked(false);
    const free = trapFocus(box.current, document.activeElement);
    btn.current?.focus();
    // before every other listener: Escape answers the question alone, the dialog under it stays open
    const k = (e) => { if (e.key === "Escape") { e.stopPropagation(); useStore.getState().closeConfirm(false); } };
    window.addEventListener("keydown", k, true);
    return () => { window.removeEventListener("keydown", k, true); free(); };
  }, [c]);
  if (!c) return null;
  const close = (v) => useStore.getState().closeConfirm(v);
  return (
    <div ref={box} tabIndex={-1} role="alertdialog" aria-modal="true" aria-label={c.title} className="fixed inset-0 z-[80] flex outline-none items-end justify-center bg-black/40 backdrop-blur-[2px] sm:items-center sm:p-4"
      onMouseDown={(e) => e.target === e.currentTarget && close(false)}>
      <div className="fade-in flex max-h-[80vh] w-full max-w-md flex-col rounded-t-3xl border border-line bg-elev p-5 shadow-2xl sm:rounded-3xl">
        <div className="flex min-h-0 flex-1 items-start gap-3 overflow-y-auto">
          <div className={`grid h-10 w-10 shrink-0 place-items-center rounded-2xl ${c.danger ? "bg-danger/10 text-danger" : "bg-accent-soft text-accent"}`}>
            {c.danger ? <AlertTriangle size={19} /> : <Info size={19} />}
          </div>
          <div className="min-w-0 flex-1">
            <h3 className="break-words text-[15px] font-semibold [overflow-wrap:anywhere]">{c.title}</h3>
            {c.message && <p className="mt-1 whitespace-pre-line break-words text-[13px] leading-relaxed text-muted [overflow-wrap:anywhere]">{c.message}</p>}
            {c.items?.length > 0 && (
              <ul className="mt-2 max-h-48 space-y-0.5 overflow-y-auto rounded-xl border border-line bg-bg px-3 py-2 text-[12px]">
                {c.items.map((it, i) => <li key={i} className="break-all font-mono text-muted">{it}</li>)}
              </ul>
            )}
            {c.check && (
              <label className="mt-3 flex cursor-pointer items-start gap-2 text-[13px]">
                <input type="checkbox" className="mt-0.5" checked={checked} onChange={(e) => setChecked(e.target.checked)} />
                <span className="min-w-0 break-words">{c.check}</span>
              </label>
            )}
          </div>
        </div>
        <div className="mt-5 flex shrink-0 flex-wrap justify-end gap-2">
          <button onClick={() => close(false)} className="rounded-xl px-3.5 py-2 text-[13px] font-medium hover:bg-hover">{c.cancelLabel || t("cancel")}</button>
          <button ref={btn} onClick={() => close(c.check && checked ? "checked" : true)}
            className={`rounded-xl px-3.5 py-2 text-[13px] font-medium text-white ${c.danger ? "bg-danger hover:opacity-90" : "bg-accent hover:opacity-90"}`}>
            {c.confirmLabel || t("ok")}
          </button>
        </div>
      </div>
    </div>
  );
}

// Inline error card for failed runs: translated title + provider detail.
export function ErrorNote({ code, message }) {
  const t = useT();
  const e = errorText(t, code, message), said = explain(t, message, "");
  if (e.title === t("err_generic") && said.text) e.title = said.text;
  return (
    <div className="fade-in mt-2 flex items-start gap-2.5 rounded-2xl border border-danger/25 bg-danger/5 px-3.5 py-2.5 text-[13px]">
      <AlertCircle size={16} className="mt-px shrink-0 text-danger" />
      <div className="min-w-0">
        <div className="font-medium text-danger">{e.title}</div>
        {e.detail && e.detail !== e.title && <RawError text={e.detail} />}
      </div>
    </div>
  );
}
