import { createContext, useContext, useEffect, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { ChevronRight, Copy, Download, ExternalLink, MessageSquarePlus, PenLine, X } from "lucide-react";
import { copyText } from "../lib/clipboard";
import { restoreImages } from "../lib/drafts";
import { useStore, useT } from "../lib/store";
import { fileType, formatSize } from "../lib/fileTypes";

// Small shared UI primitives.

export function useOutside(ref, onClose, active = true, anchor = null) {
  useEffect(() => {
    if (!active) return;
    // A press on the anchor (the button that opened the popover) is left to the button's own toggle,
    // so clicking it again closes the popover instead of closing and reopening it.
    const h = (e) => ref.current && !ref.current.contains(e.target) && !anchor?.()?.contains(e.target) && onClose();
    const k = (e) => e.key === "Escape" && onClose();
    document.addEventListener("mousedown", h);
    document.addEventListener("keydown", k);
    return () => { document.removeEventListener("mousedown", h); document.removeEventListener("keydown", k); };
  }, [active, onClose]);
}

// Keeps Tab inside an open dialog; returns what undoes it and gives the focus back to `had`, the element that had it
export function trapFocus(box, had) {
  const k = (e) => {
    if (e.key !== "Tab" || e.defaultPrevented) return;
    const all = [...box.querySelectorAll("a[href],button,input,select,textarea,iframe,[tabindex],[contenteditable=true]")]
      .filter((x) => x.tabIndex >= 0 && !x.disabled && x.getClientRects().length);
    const at = document.activeElement, end = e.shiftKey ? all[0] : all.at(-1);
    if (all.length && at !== end && at !== box) return;
    e.preventDefault();
    (e.shiftKey ? all.at(-1) : all[0])?.focus();
  };
  box.addEventListener("keydown", k);
  return () => { box.removeEventListener("keydown", k); if (box.contains(document.activeElement) || document.activeElement === document.body) had?.focus?.(); };
}

// For a dialog that is mounted when it opens: the focus moves in (unless a field took it already), stays, and goes back
export function useDialogFocus() {
  const box = useRef(null);
  const [had] = useState(() => document.activeElement); // before the dialog's own autoFocus
  useLayoutEffect(() => {
    if (!box.current.contains(document.activeElement)) box.current.focus({ preventScroll: true });
    return trapFocus(box.current, had);
  }, []);
  return box;
}

// Copies a text and says whether that worked
export async function copyNote(text) {
  const ok = await copyText(text), st = useStore.getState();
  st.notify(st.t(ok ? "copied" : "copy_failed"), ok ? "ok" : "warn");
}

// A button on a `group` card: on hover, when the keyboard is on it, always on touch screens (in a list row: .row-action)
export const ON_CARD = "opacity-0 focus-visible:opacity-100 group-hover:opacity-100 [@media(hover:none)]:opacity-100";
export const enterKey = (fn) => (e) => { if (e.key === "Enter" && e.target === e.currentTarget) fn(e); }; // a row that is a button

export function Popover({ children, onClose, className = "", style }) {
  const ref = useRef(null);
  const [dx, setDx] = useState(0);
  useOutside(ref, onClose, true, () => ref.current?.parentElement);
  // Anchored to its button, a wide popover could run off the left or right edge on a phone or a narrow window
  // (the model picker went off-screen to the left): it is shifted back inside the viewport, 8 px from the edge.
  useLayoutEffect(() => {
    const fit = () => {
      const el = ref.current;
      if (!el) return;
      const r = el.getBoundingClientRect();
      const left = r.left - dx;
      const right = r.right - dx;
      const w = document.documentElement.clientWidth;
      setDx(left < 8 ? 8 - left : right > w - 8 ? Math.max(8 - left, w - 8 - right) : 0);
    };
    fit();
    addEventListener("resize", fit);
    return () => removeEventListener("resize", fit);
  }, [dx]);
  return (
    <div ref={ref} style={{ ...style, ...(dx ? { translate: `${dx}px 0` } : {}) }}
      className={`fade-in z-40 ${style?.position ? "" : "absolute"} rounded-2xl border border-line bg-elev p-1.5 shadow-xl shadow-black/10 ${className}`}>
      {children}
    </div>
  );
}

export function MenuItem({ icon: Icon, label, desc, onClick, right, danger, active, shortcut, color }) {
  return (
    <button onClick={onClick}
      className={`flex w-full items-start gap-2.5 rounded-xl px-2.5 py-2 text-start text-[13px] [&+&]:mt-1 ${danger ? "text-danger" : ""} ${active ? "bg-accent-soft" : "hover:bg-hover"}`}>
      {Icon && (color
        ? <span className={`grid h-6 w-6 shrink-0 place-items-center rounded-lg ${color}`}><Icon size={14} /></span>
        : <Icon size={15} className={`mt-0.5 shrink-0 ${danger ? "" : "text-muted"}`} />)}
      <span className="min-w-0 flex-1">
        <span className="block truncate">{label}</span>
        {desc && <span className="mt-0.5 block text-xs leading-snug text-muted">{desc}</span>}
      </span>
      {right}
      {shortcut && <span className="mt-0.5 shrink-0 text-xs text-subtle">{shortcut}</span>}
    </button>
  );
}

export const MenuSep = () => <div className="mx-2 my-1 border-t border-line" />;

// A menu entry that opens a nested menu to the side on hover/click: where there is room, on a phone over the menu itself.
export function SubMenu({ icon: Icon, label, children }) {
  const [open, setOpen] = useState(false);
  const [place, setPlace] = useState("");
  const ref = useRef(null);
  const timer = useRef(null);
  const show = () => {
    clearTimeout(timer.current);
    const r = ref.current.getBoundingClientRect(), right = r.right + 236 <= innerWidth, left = r.left >= 236;
    setPlace(right && !(left && document.documentElement.dir === "rtl") ? "left-full top-[-6px] ml-1 w-56" : left ? "right-full top-[-6px] mr-1 w-56"
      : r.bottom > innerHeight / 2 ? "inset-x-0 bottom-full" : "inset-x-0 top-full");
    setOpen(true);
  };
  const hide = () => { timer.current = setTimeout(() => setOpen(false), 160); };
  return (
    <div ref={ref} className="relative" onMouseEnter={show} onMouseLeave={hide}>
      <button onClick={(e) => { e.stopPropagation(); open ? setOpen(false) : show(); }}
        className={`flex w-full items-center gap-2.5 rounded-xl px-2.5 py-2 text-start text-[13px] hover:bg-hover ${open ? "bg-hover" : ""}`}>
        {Icon && <Icon size={15} className="shrink-0 text-muted" />}
        <span className="min-w-0 flex-1 truncate">{label}</span>
        <ChevronRight size={14} className="shrink-0 text-subtle" />
      </button>
      {open && (
        <div className={`fade-in absolute z-50 max-h-[45vh] overflow-y-auto rounded-2xl border border-line bg-elev p-1.5 shadow-xl shadow-black/15 ${place}`}>
          {children}
        </div>
      )}
    </div>
  );
}

// Right-click / "..." menu positioned at the cursor, clamped to the viewport.
export function ContextMenu({ x, y, onClose, children }) {
  const ref = useRef(null);
  const [pos, setPos] = useState({ left: x, top: y });
  useOutside(ref, onClose);
  useLayoutEffect(() => {
    const r = ref.current.getBoundingClientRect();
    setPos({ left: Math.min(x, innerWidth - r.width - 8), top: Math.min(y, innerHeight - r.height - 8) });
  }, [x, y]);
  return (
    <div ref={ref} style={pos} onClick={onClose}
      className="fade-in fixed z-50 w-60 rounded-2xl border border-line bg-elev p-1.5 shadow-xl shadow-black/15">
      {children}
    </div>
  );
}

export function Modal({ title, sub, face, actions, onClose, children, footer, width = "max-w-lg" }) {
  const t = useT();
  const box = useDialogFocus();
  // Escape closes the dialog, unless an inner control (e.g. an open Select) already handled it.
  const close = useRef(onClose);
  close.current = onClose;
  useEffect(() => {
    const k = (e) => { if (e.key === "Escape" && !e.defaultPrevented) close.current(); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, []);
  return (
    <div ref={box} tabIndex={-1} role="dialog" aria-modal="true" aria-label={typeof title === "string" ? title : undefined}
      className="fixed inset-0 z-50 flex items-end justify-center bg-black/40 p-0 outline-none backdrop-blur-[2px] sm:items-center sm:p-4"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      {/* the width class alone: "max-w-[100vw]" next to it won in the built CSS and every dialog spread over the
          whole window (2026-12-15, MCP tool test); w-full inside the padded overlay already keeps it on screen */}
      <div className={`fade-in flex max-h-[90vh] w-full ${width} flex-col overflow-hidden rounded-t-3xl border border-line bg-elev shadow-2xl sm:rounded-3xl`}>
        <div className="flex shrink-0 items-center gap-3 border-b border-line px-5 py-3.5">
          {face}
          <div className="min-w-0 flex-1"><h2 className="break-words text-[15px] font-semibold leading-snug">{title}</h2>{sub && <p className="mt-0.5 truncate text-[12px] text-subtle">{sub}</p>}</div>
          {actions}
          <button onClick={onClose} title={t("close")} aria-label={t("close")} className="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-muted hover:bg-hover hover:text-fg"><X size={18} /></button>
        </div>
        <div className="min-h-0 min-w-0 flex-1 overflow-y-auto overflow-x-hidden overscroll-contain px-5 py-5 [overflow-wrap:anywhere]">{children}</div>
        {footer && <div className="flex shrink-0 flex-wrap justify-end gap-2 border-t border-line px-5 py-3">{footer}</div>}
      </div>
    </div>
  );
}

export function Button({ variant = "default", className = "", ...p }) {
  const v = {
    primary: "bg-accent text-accent-fg hover:opacity-90 disabled:opacity-40",
    default: "border border-line bg-elev hover:bg-hover disabled:opacity-50",
    ghost: "hover:bg-hover",
    danger: "border border-line text-danger hover:bg-hover disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:bg-transparent",
  }[variant];
  return <button {...p} className={`inline-flex items-center justify-center gap-1.5 rounded-xl px-3 py-1.5 text-[13px] font-medium transition ${v} ${className}`} />;
}

export const RowName = createContext(""); // a switch without a name of its own is read out with the name of its row
export function Toggle({ checked, onChange, disabled, label }) {
  const row = useContext(RowName);
  return (
    <button type="button" role="switch" aria-checked={checked} aria-label={label || row || undefined} disabled={disabled} onClick={() => onChange(!checked)}
      className={`relative h-5 w-9 shrink-0 rounded-full transition ${checked ? "bg-accent" : "bg-subtle/35"} disabled:opacity-50`}>
      <span className={`absolute top-0.5 h-4 w-4 rounded-full bg-white shadow transition-all ${checked ? "start-[18px]" : "start-0.5"}`} />
    </button>
  );
}

export const inputCls = "w-full rounded-xl border border-line bg-bg px-3 py-2 text-[13px] outline-none transition placeholder:text-subtle focus:border-accent focus:ring-2 focus:ring-accent/20";

// A picture in the message box or in a sent message: the picture itself, its actions behind a right click (long press)
const pngOf = async (src) => {
  const blob = await (await fetch(src)).blob();
  if (blob.type === "image/png") return blob;
  const bmp = await createImageBitmap(blob), c = document.createElement("canvas");
  c.width = bmp.width; c.height = bmp.height;
  c.getContext("2d").drawImage(bmp, 0, 0);
  return new Promise((res) => c.toBlob(res, "image/png"));
};

function PictureTile({ file, src, onRemove, onEdit, onAdd, onFail }) {
  const t = useT();
  const [menu, setMenu] = useState(null);
  const st = useStore.getState();
  const copy = async () => {
    try { await navigator.clipboard.write([new ClipboardItem({ "image/png": pngOf(src) })]); st.notify(t("copied"), "ok"); } catch { st.notify(t("copy_failed"), "warn"); }
  };
  const blobUrl = async () => URL.createObjectURL(await (await fetch(src)).blob());
  const save = async () => { const a = document.createElement("a"); a.href = await blobUrl(); a.download = file.name || "image.png"; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); };
  const openTab = async () => { const w = window.open("", "_blank"); const u = await blobUrl(); if (w) w.location = u; };
  const view = () => st.viewImages([src]);
  return (
    <div className="group relative shrink-0" onContextMenu={(e) => { e.preventDefault(); e.stopPropagation(); setMenu({ x: e.clientX, y: e.clientY }); }}>
      <button type="button" onClick={view} title={file.name} aria-label={file.name} className="block overflow-hidden rounded-2xl border border-line bg-panel transition hover:border-accent/50">
        <img src={src} alt={file.name} onError={onFail} draggable={false} className={onRemove ? "h-[104px] w-[104px] object-cover" : "h-[132px] min-w-[96px] max-w-[260px] object-cover"} />
      </button>
      {onRemove && <button onClick={onRemove} title={t("remove")} aria-label={t("remove")} className="absolute -end-1.5 -top-1.5 grid h-5 w-5 place-items-center rounded-full bg-fg text-bg shadow-sm ring-2 ring-elev hover:opacity-85"><X size={12} strokeWidth={2.5} /></button>}
      {onEdit && <button onClick={onEdit} title={t("draw_edit_hint")} aria-label={t("edit")} className={`absolute bottom-1.5 end-1.5 grid h-7 w-7 place-items-center rounded-lg bg-black/60 text-white hover:bg-black/75 ${ON_CARD}`}><PenLine size={14} /></button>}
      {menu && createPortal(
        <ContextMenu {...menu} onClose={() => setMenu(null)}>
          <MenuItem icon={Copy} label={t("img_copy")} onClick={copy} />
          <MenuItem icon={Download} label={t("img_save")} onClick={save} />
          <MenuItem icon={ExternalLink} label={t("img_new_tab")} onClick={openTab} />
          {onEdit && <MenuItem icon={PenLine} label={t("edit")} onClick={onEdit} />}
          {onAdd && <MenuItem icon={MessageSquarePlus} label={t("add_to_chat")} onClick={onAdd} />}
          {onRemove && <><MenuSep /><MenuItem icon={X} label={t("remove")} onClick={onRemove} /></>}
        </ContextMenu>, document.body)}
    </div>
  );
}

export function FileChip({ file, onRemove, onEdit, compact }) {
  const t = useT();
  const sid = useStore((s) => s.sessionId);
  const [broken, setBroken] = useState(false);
  const picture = file.kind === "image" && !broken && (file.b64 ? `data:${file.mime || "image/png"};base64,${file.b64}`
    : compact && sid ? `/api/sessions/${sid}/upload/raw?name=${encodeURIComponent(file.name)}` : "");
  if (picture) return <PictureTile file={file} src={picture} onRemove={onRemove} onEdit={onEdit} onFail={() => setBroken(true)}
    onAdd={compact ? async () => { const add = await restoreImages(sid, [file]); useStore.setState((s) => ({ attachments: [...s.attachments, ...add] })); } : undefined} />;
  const ft = fileType(file.name);
  const Icon = ft.icon;
  return (
    <div className={`group relative flex shrink-0 items-center gap-2 rounded-xl border border-line bg-elev ${compact ? "px-2 py-1" : "w-44 p-2"} ${onEdit ? "cursor-pointer transition hover:border-accent/60" : ""}`}
      onClick={onEdit} title={onEdit ? t("draw_edit_hint") : undefined} role={onEdit && "button"} tabIndex={onEdit && 0} onKeyDown={onEdit && enterKey(onEdit)}>
      <div className={`grid shrink-0 place-items-center rounded-lg text-white ${compact ? "h-6 w-6" : "h-9 w-9"}`} style={{ background: ft.color }}>
        <Icon size={compact ? 13 : 17} />
      </div>
      <div className="min-w-0">
        <div className="truncate text-xs font-medium">{file.name}</div>
        {!compact && <div className="text-[11px] text-subtle">{ft.label} · {formatSize(file.size)}</div>}
      </div>
      {onRemove && (
        <button onClick={(e) => { e.stopPropagation(); onRemove(); }} title={t("remove")} aria-label={t("remove")} className={`absolute -end-1.5 -top-1.5 rounded-full bg-fg p-0.5 text-bg ${ON_CARD}`}><X size={11} /></button>
      )}
    </div>
  );
}
