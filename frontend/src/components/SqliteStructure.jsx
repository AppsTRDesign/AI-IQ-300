import { useState } from "react";
import { ArrowRight, KeyRound, Loader2, Pencil, Plus, Trash2, Undo2 } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { sqliteError } from "../lib/errors";
import { RawError } from "./Feedback";
import Select from "./Select";
import { Button, Modal, Toggle, inputCls } from "./ui";

// The structure of one table (2026-12-24, user: "let us edit the structure of .db files too"): columns, indexes, links and the
// definition, each changed in place. The server copies the database before a change (sqlite_structure.py); the last can be undone.
const TYPES = ["INTEGER", "TEXT", "REAL", "NUMERIC", "BLOB", "BOOLEAN", "DATE", "DATETIME"].map((v) => ({ value: v, label: v }));
const typeList = (v) => (!v || TYPES.some((x) => x.value === v) ? TYPES : [{ value: v, label: v }, ...TYPES]);
const EMPTY = { name: "", type: "TEXT", notnull: false, default: "", unique: false, pk: false };

export function ErrorBox({ error, className = "" }) {
  const t = useT();
  if (!error) return null;
  const e = sqliteError(t, error);
  return (
    <div role="alert" className={`rounded-xl border border-danger/25 bg-danger/5 px-3.5 py-2.5 text-[12.5px] ${className}`}>
      <div className="text-danger">{e.text}</div>
      {e.raw && e.raw !== e.text && <RawError text={e.raw} />}
    </div>
  );
}

const Field = ({ label, children }) => <label className="block min-w-0"><span className="mb-1.5 block text-[12px] text-muted">{label}</span>{children}</label>;
const Check = ({ label, value, onChange, disabled }) => (
  <div className="flex items-center justify-between gap-3 rounded-xl border border-line px-3.5 py-2.5 text-[13px]">
    <span className="min-w-0">{label}</span><Toggle checked={value} onChange={onChange} disabled={disabled} label={label} />
  </div>
);

function ColumnFields({ c, set, isNew }) {
  const t = useT();
  return (
    <div className="space-y-3.5">
      <div className="grid gap-3.5 sm:grid-cols-2">
        <Field label={t("sq_name")}><input autoFocus dir="ltr" value={c.name} onChange={(e) => set({ name: e.target.value })} className={`${inputCls} font-mono`} /></Field>
        <Field label={t("sq_type")}><Select value={c.type} options={typeList(c.type)} onChange={(type) => set({ type })} mono ariaLabel={t("sq_type")} /></Field>
      </div>
      <Field label={t("sq_default")}><input dir="ltr" value={c.default} onChange={(e) => set({ default: e.target.value })} className={`${inputCls} font-mono`} /></Field>
      <Check label={t("sq_required")} value={c.notnull} onChange={(notnull) => set({ notnull })} />
      {isNew && <Check label={t("sq_unique")} value={c.unique} onChange={(unique) => set({ unique })} />}
    </div>
  );
}

// kind: { column (null = new) } | { table: "new" | name } | { index: true }
function Editor({ kind, data, change, onClose }) {
  const t = useT();
  const old = kind.column;
  const [c, setC] = useState(old ? { ...EMPTY, ...old, default: old.default ?? "" } : EMPTY);
  const [name, setName] = useState(kind.table && kind.table !== "new" ? kind.table : "");
  const [cols, setCols] = useState([{ ...EMPTY, name: "id", type: "INTEGER", pk: true }, { ...EMPTY }]);
  const [picked, setPicked] = useState([]);
  const [unique, setUnique] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState(null);
  const isTable = !!kind.table, fresh = kind.table === "new", isIndex = !!kind.index;
  const title = fresh ? "sq_new_table" : isTable ? "sq_rename_table" : isIndex ? "sq_new_index" : old ? "sq_edit_column" : "sq_new_column";
  const filled = cols.filter((x) => x.name.trim());
  const ready = fresh ? name.trim() && filled.length : isTable ? name.trim() && name !== kind.table : isIndex ? picked.length : c.name.trim();
  const save = async () => {
    if (!ready || busy) return;
    setBusy(true); setErr(null);
    const body = fresh ? { op: "create_table", table: "", name, columns: filled } : isTable ? { op: "rename_table", name }
      : isIndex ? { op: "create_index", columns: picked, unique } : { op: old ? "edit_column" : "add_column", column: old?.name || "", spec: c };
    const e = await change(body);
    setBusy(false);
    if (e) setErr(e); else onClose();
  };
  const setCol = (i, v) => setCols(cols.map((x, n) => (n === i ? { ...x, ...v } : x)));
  return (
    <Modal title={t(title)} sub={isTable ? undefined : data.table} onClose={onClose} width={fresh ? "max-w-2xl" : "max-w-lg"}
      footer={<><Button variant="ghost" onClick={onClose}>{t("sq_cancel")}</Button>
        <Button variant="primary" disabled={!ready || busy} onClick={save}>{busy && <Loader2 size={14} className="animate-spin" />}{t("sq_save")}</Button></>}>
      <form className="space-y-4" onSubmit={(e) => { e.preventDefault(); save(); }}>
        <button type="submit" hidden />
        <ErrorBox error={err} />
        {isTable && <Field label={t("sq_table_name")}><input autoFocus dir="ltr" value={name} onChange={(e) => setName(e.target.value)} className={`${inputCls} font-mono`} /></Field>}
        {fresh && (
          <div className="space-y-2.5">
            <div className="text-[12px] text-muted">{t("sq_columns")}</div>
            {cols.map((x, i) => (
              <div key={i} className="grid grid-cols-[minmax(0,1fr)_9rem_2rem] items-center gap-2.5 rounded-xl border border-line p-2.5">
                <input dir="ltr" value={x.name} placeholder={t("sq_name")} aria-label={t("sq_name")} onChange={(e) => setCol(i, { name: e.target.value })} className={`${inputCls} font-mono`} />
                <Select value={x.type} options={typeList(x.type)} onChange={(type) => setCol(i, { type })} mono ariaLabel={t("sq_type")} />
                <button type="button" disabled={cols.length < 2} onClick={() => setCols(cols.filter((_, n) => n !== i))} title={t("sq_drop_column")} aria-label={t("sq_drop_column")}
                  className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-hover hover:text-danger disabled:opacity-30"><Trash2 size={14} /></button>
                <div className="col-span-3 flex flex-wrap items-center gap-x-5 gap-y-2 px-1 text-[12.5px] text-muted">
                  {[["pk", "sq_key"], ["notnull", "sq_required"], ["unique", "sq_unique"]].map(([k, l]) => (
                    <label key={k} className="flex items-center gap-2"><input type="checkbox" checked={x[k]} onChange={(e) => setCol(i, { [k]: e.target.checked })} />{t(l)}</label>
                  ))}
                </div>
              </div>
            ))}
            <Button type="button" onClick={() => setCols([...cols, { ...EMPTY }])}><Plus size={14} />{t("sq_new_column")}</Button>
          </div>
        )}
        {isIndex && <>
          <div className="space-y-2">
            <div className="text-[12px] text-muted">{t("sq_columns")}</div>
            <div className="flex flex-wrap gap-2">
              {data.cols.map((x) => {
                const on = picked.includes(x.name);
                return <button key={x.name} type="button" aria-pressed={on} onClick={() => setPicked(on ? picked.filter((n) => n !== x.name) : [...picked, x.name])}
                  className={`rounded-lg border px-3 py-1.5 font-mono text-[12.5px] ${on ? "border-accent bg-accent-soft text-accent" : "border-line hover:bg-hover"}`}>{x.name}</button>;
              })}
            </div>
          </div>
          <Check label={t("sq_unique")} value={unique} onChange={setUnique} />
        </>}
        {!isTable && !isIndex && <ColumnFields c={c} set={(v) => setC({ ...c, ...v })} isNew={!old} />}
        <p className="text-[12px] leading-relaxed text-subtle">{t("sq_backup_note")}</p>
      </form>
    </Modal>
  );
}

const Icon = ({ icon: I, label, danger, ...p }) => (
  <button {...p} title={label} aria-label={label} className={`grid h-8 w-8 shrink-0 place-items-center rounded-lg text-muted hover:bg-hover ${danger ? "hover:text-danger" : "hover:text-fg"}`}><I size={14} /></button>
);

function Block({ title, action, children }) {
  return (
    <section className="overflow-hidden rounded-2xl border border-line bg-elev">
      <div className="flex min-h-12 items-center justify-between gap-3 border-b border-line px-4 py-2"><h3 className="text-[13px] font-semibold">{title}</h3><div className="shrink-0 whitespace-nowrap">{action}</div></div>
      {children}
    </section>
  );
}

// change(body) -> null when done, else the error
export function useStructure(send, after) {
  const t = useT();
  const [open, setOpen] = useState(null);
  const change = async (body) => {
    try {
      const r = await send(body);
      useStore.getState().notify(t(body.op === "undo" ? "sq_undone" : "sq_structure_saved"), "ok");
      await after(r, body);
      return null;
    } catch (e) { return e; }
  };
  const ask = async (title, message, body) => {
    if (!(await useStore.getState().confirm({ title, message, danger: true, confirmLabel: t("delete") }))) return;
    const e = await change(body);
    if (e) { const x = sqliteError(t, e); useStore.getState().notify(x.text, "error", x.raw); }
  };
  return { open, setOpen, change, ask };
}

export default function SqliteStructure({ data, s }) {
  const t = useT();
  const table = data.kind === "table";
  const q = (k, name) => t(k, { name, n: data.total ?? 0 });
  return (
    <div className="scroll-thin min-h-0 flex-1 space-y-5 overflow-auto p-4 md:p-5">
      {table && (
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="me-auto min-w-0 truncate font-mono text-[15px] font-semibold max-sm:w-full max-sm:pb-1">{data.table}</h2>
          {data.can_undo && <Button onClick={() => s.change({ op: "undo" }).then((e) => { if (!e) return; const x = sqliteError(t, e); useStore.getState().notify(x.text, "error", x.raw); })} title={t("sq_undo")}><Undo2 size={14} />{t("sq_undo")}</Button>}
          <Button onClick={() => s.setOpen({ table: data.table })}><Pencil size={13} />{t("sq_rename_table")}</Button>
          <Button variant="danger" onClick={() => s.ask(t("sq_drop_table"), q("sq_q_drop_table", data.table), { op: "drop_table" })}><Trash2 size={13} />{t("sq_drop_table")}</Button>
        </div>
      )}
      <Block title={t("sq_columns")} action={table && <Button onClick={() => s.setOpen({ column: null })}><Plus size={14} />{t("sq_new_column")}</Button>}>
        <div className="overflow-x-auto">
          <table className="w-full text-[12.5px] sm:min-w-[560px]">
            <thead><tr className="text-muted">
              {["sq_column", "sq_type", "sq_required_short", "sq_default"].map((h, i) => <th key={h} className={`px-4 py-2.5 text-start font-medium ${i ? "max-sm:hidden" : ""}`}>{t(h)}</th>)}<th className="w-24" />
            </tr></thead>
            <tbody>{data.cols.map((c) => (
              <tr key={c.name} className="border-t border-line/70 hover:bg-hover/50">
                <td className="px-4 py-2 font-mono">{c.name}{c.pk ? <span className="ms-2 inline-flex items-center gap-1 rounded-md bg-amber-500/10 px-1.5 py-0.5 align-middle font-sans text-[11px] text-amber-600 dark:text-amber-400"><KeyRound size={10} />{t("sq_key")}</span> : null}
                  <div className="pt-0.5 text-[11.5px] text-subtle sm:hidden">{[c.type || "–", c.notnull && t("sq_required_short"), c.default != null && `= ${c.default}`].filter(Boolean).join(" · ")}</div></td>
                <td className="px-4 py-2 font-mono text-sky-600 max-sm:hidden dark:text-sky-400">{c.type || "–"}</td>
                <td className="px-4 py-2 max-sm:hidden">{c.notnull ? <span className="rounded-md bg-accent-soft px-1.5 py-0.5 text-[11px] text-accent">{t("sq_required_short")}</span> : <span className="text-subtle">–</span>}</td>
                <td className="px-4 py-2 font-mono text-muted max-sm:hidden">{c.default ?? "–"}</td>
                <td className="px-3 py-1.5">{table && <div className="flex justify-end gap-1">
                  <Icon icon={Pencil} label={t("sq_edit_column")} onClick={() => s.setOpen({ column: c })} />
                  <Icon icon={Trash2} danger label={t("sq_drop_column")} onClick={() => s.ask(t("sq_drop_column"), q("sq_q_drop_column", c.name), { op: "drop_column", column: c.name })} />
                </div>}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </Block>
      {table && (
        <Block title={t("sq_indexes")} action={<Button onClick={() => s.setOpen({ index: true })}><Plus size={14} />{t("sq_new_index")}</Button>}>
          {data.indexes?.length ? data.indexes.map((i, n) => (
            <div key={i.name} className={`flex items-center gap-3 px-4 py-2 text-[12.5px] ${n ? "border-t border-line/70" : ""}`}>
              <span className="min-w-0 flex-1 truncate font-mono" title={i.name}>{i.columns.join(", ")}<span className="ms-2 text-subtle">{i.name}</span></span>
              {i.unique && <span className="rounded-md bg-accent-soft px-1.5 py-0.5 text-[11px] text-accent">{t("sq_unique")}</span>}
              {i.own ? <Icon icon={Trash2} danger label={t("sq_drop_index")} onClick={() => s.ask(t("sq_drop_index"), q("sq_q_drop_index", i.name), { op: "drop_index", name: i.name })} /> : <span className="h-8 w-8" />}
            </div>
          )) : <p className="px-4 py-3.5 text-[12.5px] leading-relaxed text-muted">{t("sq_no_index")}</p>}
        </Block>
      )}
      {data.foreign_keys?.length > 0 && (
        <Block title={t("sq_links")}>
          {data.foreign_keys.map((f, i) => (
            <div key={i} className={`flex items-center gap-2.5 px-4 py-2.5 font-mono text-[12.5px] ${i ? "border-t border-line/70" : ""}`}>
              {f.column}<ArrowRight size={13} className="text-subtle rtl:rotate-180" /><span className="text-accent">{f.table}.{f.to || "id"}</span>
            </div>
          ))}
        </Block>
      )}
      <Block title={t("sq_definition")}><pre dir="ltr" className="overflow-x-auto whitespace-pre-wrap p-4 font-mono text-[12px] leading-relaxed text-muted">{data.sql}</pre></Block>
    </div>
  );
}

export { Editor as StructureEditor };
