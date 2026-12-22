import { useState } from "react";
import { BookMarked, ChevronDown, Trash2 } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";

const TAG = { saved: "bg-ok/10 text-ok", updated: "bg-accent-soft text-accent", deleted: "bg-danger/10 text-danger" };

// Under an answer: what the memory of this chat (or project) kept from the task. One closed line by default (how many
// notes, their names); opened, every note is a row whose text opens on a tap, and can be thrown away right here.
// User 2026-12-22: the notes stood one under another and grew without end; it has to fold and fit a phone.
export default function MemoryCard({ m }) {
  const t = useT();
  const notify = useStore((s) => s.notify);
  const [busy, setBusy] = useState("");
  const [deleted, setDeleted] = useState({});
  const [open, setOpen] = useState(false);
  const [shown, setShown] = useState({});
  const cards = m.meta?.memory || [];
  if (!cards.length) return null;
  const del = async (c) => {
    setBusy(c.id);
    try { await api.del(`/api/memory/${c.id}`); setDeleted((s) => ({ ...s, [c.id]: true })); }
    catch (e) { notify(t("env_note_failed"), "error", e.message); } finally { setBusy(""); }
  };
  const state = (c) => (c.action === "deleted" || deleted[c.id] ? "deleted" : c.action === "updated" ? "updated" : "saved");
  const counts = cards.reduce((a, c) => ({ ...a, [state(c)]: (a[state(c)] || 0) + 1 }), {});
  return (
    <div className="fade-in mt-3 overflow-hidden rounded-2xl border border-line bg-panel/50 text-[13px]" data-testid="memory-card">
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open}
        className="flex min-h-10 w-full items-center gap-2 px-3 py-2 text-start hover:bg-hover/60">
        <BookMarked size={15} className="shrink-0 text-accent" />
        <span className="shrink-0 font-medium">{t("mem_card_title")}</span>
        <span className="flex shrink-0 gap-1">
          {["saved", "updated", "deleted"].filter((k) => counts[k]).map((k) => (
            <span key={k} className={`rounded-md px-1.5 py-0.5 text-[11px] font-medium ${TAG[k]}`}>{t(`mem_n_${k}`, { n: counts[k] })}</span>
          ))}
        </span>
        {!open && <span className="min-w-0 flex-1 truncate text-[12px] text-subtle">{cards.map((c) => c.name).join(" · ")}</span>}
        <ChevronDown size={15} className={`ms-auto shrink-0 text-subtle transition-transform ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <ul className="divide-y divide-line border-t border-line">
          {cards.map((c) => {
            const st = state(c);
            const more = c.description && c.description !== c.name;
            const isOpen = shown[c.id];
            const typeKey = `env_type_${c.type}`;
            return (
              <li key={c.id} className="px-3 py-1.5">
                <div className="flex min-h-8 items-center gap-2">
                  <button type="button" disabled={!more} onClick={() => setShown((s) => ({ ...s, [c.id]: !s[c.id] }))} aria-expanded={!!isOpen}
                    className="flex min-w-0 flex-1 items-center gap-2 text-start disabled:cursor-default">
                    <span className={`shrink-0 rounded-md px-1.5 py-0.5 text-[11px] font-medium ${TAG[st]}`}>{t(`mem_tag_${st}`)}</span>
                    <span className={`min-w-0 truncate font-medium ${st === "deleted" ? "text-subtle line-through" : ""}`} title={c.name}>{c.name}</span>
                    {more && <ChevronDown size={13} className={`shrink-0 text-subtle transition-transform ${isOpen ? "rotate-180" : ""}`} />}
                  </button>
                  {st !== "deleted" && (
                    <button className="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-subtle hover:bg-hover hover:text-danger" title={t("delete")} aria-label={t("delete")}
                      disabled={!!busy} onClick={() => del(c)}><Trash2 size={14} /></button>
                  )}
                </div>
                {more && isOpen && (
                  <div className="pb-1.5 ps-1 text-[12.5px] leading-snug text-muted">
                    <p className="break-words">{c.description}</p>
                    <div className="mt-1 flex flex-wrap gap-1.5 text-[11px] text-subtle">
                      {c.type && t(typeKey) !== typeKey && <span className="rounded-md bg-elev px-1.5 py-0.5">{t(typeKey)}</span>}
                      {c.scope && <span className="rounded-md bg-elev px-1.5 py-0.5">{t(String(c.scope).startsWith("project") ? "mem_scope_project" : "mem_scope_chat")}</span>}
                    </div>
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
