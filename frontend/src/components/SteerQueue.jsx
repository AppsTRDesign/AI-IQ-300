import { useState } from "react";
import { Clock3, CornerDownRight, Loader2, Paperclip, Pencil, X, Zap } from "lucide-react";
import { useStore, useT } from "../lib/store";

// Messages written while a task runs, above the message box until the model reads them. It reads them at once while it
// thinks; a file or an answer it is writing is finished first - or stopped with "Read now" (the written part is kept).
// When it is read, a message leaves this list and takes its place between the steps.
export default function SteerQueue({ sid }) {
  const t = useT();
  const queue = useStore((s) => s.runs[sid]?.queue);
  const [busy, setBusy] = useState("");
  if (!queue?.length) return null;
  const st = useStore.getState();
  const act = async (id, f) => { setBusy(id); try { await f(); } finally { setBusy(""); } };
  const btn = "grid h-7 w-7 place-items-center rounded-lg text-subtle transition hover:bg-hover hover:text-fg disabled:opacity-40";
  return (
    <div className="fade-in mx-3 -mb-3 overflow-hidden rounded-t-2xl border border-b-0 border-line bg-panel pb-3 sm:mx-5" role="status">
      <div className="flex items-center gap-1.5 px-3.5 pb-0.5 pt-2 text-[11.5px] text-subtle">
        <Clock3 size={12} className="shrink-0" /><span className="min-w-0 truncate">{t("steer_queue_hint")}</span>
      </div>
      <ul className="max-h-[30vh] overflow-y-auto">
        {queue.map((h) => {
          const sending = String(h.id).startsWith("local-");
          const wait = sending || h.now || busy === h.id;
          return (
            <li key={h.id} className="flex items-start gap-2 py-1 pe-2 ps-3.5">
              <CornerDownRight size={14} className="mt-[7px] shrink-0 text-accent rtl:-scale-x-100" />
              <div className="min-w-0 flex-1 py-1">
                <p className="line-clamp-2 whitespace-pre-wrap break-words text-[13.5px] leading-snug" title={h.text}>{h.text}</p>
                {(h.beside || h.said) && <p className="mt-1 whitespace-pre-wrap break-words border-s-2 border-accent/40 ps-2 text-[12.5px] leading-snug text-muted" dir="auto">{h.said || t("steer_beside")}</p>}
                {h.said && <p className="mt-0.5 text-[11px] text-subtle">{t("steer_said")}</p>}
                {h.attachments?.some((a) => !a.studio) && (
                  <p className="mt-0.5 flex items-center gap-1 truncate text-[11.5px] text-subtle"><Paperclip size={11} className="shrink-0" />{h.attachments.filter((a) => !a.studio).map((a) => a.name).join(", ")}</p>
                )}
              </div>
              <div className="flex shrink-0 items-center">
                {/* auto: a coding agent gets it with its next step by itself, there is nothing to cut */}
                {(!h.auto || sending) && <button onClick={() => act(h.id, () => st.steerNow(sid, h.id))} disabled={wait} title={t("steer_now_tip")}
                  className="me-0.5 inline-flex h-7 items-center gap-1 rounded-lg px-2 text-[12px] font-medium text-accent transition hover:bg-accent-soft disabled:opacity-60">
                  {wait ? <Loader2 size={12} className="animate-spin" /> : <Zap size={12} />}
                  <span className="hidden sm:inline">{t(sending ? "steer_sending" : h.now ? "steer_reading" : "steer_now")}</span>
                </button>}
                <button onClick={() => act(h.id, () => st.steerTake(sid, h.id, true))} disabled={wait} title={t("steer_edit")} className={btn}><Pencil size={13} /></button>
                <button onClick={() => act(h.id, () => st.steerTake(sid, h.id, false))} disabled={wait} title={t("steer_remove")} className={btn}><X size={14} /></button>
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
