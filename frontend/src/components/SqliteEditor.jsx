import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  ArrowDown, ArrowUp, ChevronLeft, ChevronRight, Database, Eye, KeyRound, Loader2, Play, Plus, RefreshCw, Search,
  Table2, Trash2, X,
} from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";

// SQLite editor (2026-12-17): any .db / .sqlite file of a chat or project opens here instead of the code editor.
// Tables and views; a page of rows sorted / searched; a cell edited in place (double-click, Enter saves, Esc cancels);
// rows added and deleted; the table's structure; an SQL console. "Live" reloads the page every few seconds while the
// app that owns the database keeps writing to it (backend: main.py /sqlite, /sqlite/edit, /sqlite/sql).
const PAGE = 100;
const LIVE_MS = 3000;

function Cell({ v }) {
  if (v === null || v === undefined) return <span className="italic text-subtle">NULL</span>;
  if (typeof v === "object" && v.blob !== undefined) return <span className="text-subtle">BLOB · {v.blob} B</span>;
  if (typeof v === "number") return <span className="text-sky-600 dark:text-sky-400">{v}</span>;
  return String(v);
}

function Grid({ columns, rows, cols, sel, setSel, sort, onSort, onEdit, editable, flash, hideFirst }) {
  const t = useT();
  const [edit, setEdit] = useState(null); // { r, c, value }
  const input = useRef(null);
  useEffect(() => { input.current?.focus(); input.current?.select?.(); }, [edit?.r, edit?.c]);
  const save = (nullify = false) => {
    if (!edit) return;
    onEdit(edit.r, edit.c, nullify ? null : edit.value);
    setEdit(null);
  };
  const start = hideFirst ? 1 : 0; // rows of a table start with their rowid; `columns` has only the table's columns
  const allOn = rows.length > 0 && rows.every((r) => sel.has(r[0]));
  return (
    <table className="min-w-full border-separate border-spacing-0 font-mono text-[12px]">
      <thead className="sticky top-0 z-10 bg-elev">
        <tr>
          {editable && (
            <th className="w-8 border-b border-line px-2 py-1.5">
              <input type="checkbox" checked={allOn} onChange={() => setSel(allOn ? new Set() : new Set(rows.map((r) => r[0])))} />
            </th>
          )}
          {columns.map((c) => {
            const meta = cols?.find((x) => x.name === c);
            return (
              <th key={c} onClick={() => onSort?.(c)} className="cursor-pointer select-none whitespace-nowrap border-b border-line px-2 py-1.5 text-start font-semibold hover:bg-hover">
                <span className="inline-flex items-center gap-1">
                  {meta?.pk ? <KeyRound size={11} className="text-amber-500" /> : null}
                  {c}
                  {meta?.type && <span className="font-normal text-subtle">{meta.type.toLowerCase()}</span>}
                  {sort?.col === c && (sort.desc ? <ArrowDown size={11} /> : <ArrowUp size={11} />)}
                </span>
              </th>
            );
          })}
        </tr>
      </thead>
      <tbody>
        {rows.map((r, ri) => (
          <tr key={`${r[0]}-${ri}`} className={`${sel.has(r[0]) ? "bg-accent/10" : "hover:bg-hover/60"} ${flash === r[0] ? "bg-ok/15" : ""}`}>
            {editable && (
              <td className="border-b border-line/60 px-2 py-1">
                <input type="checkbox" checked={sel.has(r[0])} onChange={() => { const s = new Set(sel); s.has(r[0]) ? s.delete(r[0]) : s.add(r[0]); setSel(s); }} />
              </td>
            )}
            {r.slice(start).map((v, c) => {
              // c: the index in columns (the row's hidden rowid, when there is one, is left out of both)
              const on = edit && edit.r === ri && edit.c === c;
              const blob = v && typeof v === "object";
              return (
                <td key={c} title={editable && !blob ? t("sq_edit_hint") : undefined}
                  onDoubleClick={() => editable && !blob && setEdit({ r: ri, c, value: v === null ? "" : String(v) })}
                  className={`max-w-[320px] border-b border-line/60 px-2 py-1 align-top ${on ? "p-0" : "truncate"} ${editable && !blob ? "cursor-text" : ""}`}>
                  {on ? (
                    <div className="flex items-start gap-1 bg-panel p-1 shadow-lg ring-2 ring-accent">
                      <textarea ref={input} rows={Math.min(6, Math.max(1, String(edit.value).split("\n").length))} value={edit.value}
                        onChange={(e) => setEdit({ ...edit, value: e.target.value })}
                        onKeyDown={(e) => {
                          if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); save(); }
                          if (e.key === "Escape") setEdit(null);
                        }}
                        className="min-w-[180px] flex-1 resize-y bg-transparent font-mono text-[12px] outline-none" />
                      <button onClick={() => save(true)} title={t("sq_set_null")} className="rounded bg-hover px-1.5 py-0.5 text-[10.5px] text-muted hover:text-fg">NULL</button>
                    </div>
                  ) : <Cell v={v} />}
                </td>
              );
            })}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function SqliteEditor() {
  const t = useT();
  const dialog = useStore((s) => s.dialog);
  const close = useCallback(() => useStore.setState({ dialog: null }), []);
  const fileApi = useStore((s) => s.fileApi);
  const path = dialog.path;
  const [tab, setTab] = useState("data");
  const [table, setTable] = useState("");
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [q, setQ] = useState("");
  const [qLive, setQLive] = useState("");
  const [sort, setSort] = useState(null);
  const [offset, setOffset] = useState(0);
  const [sel, setSel] = useState(new Set());
  const [live, setLive] = useState(true);
  const [flash, setFlash] = useState(null);
  const [adding, setAdding] = useState(null);
  const [filter, setFilter] = useState("");
  const [sql, setSql] = useState("");
  const [res, setRes] = useState(null);
  // the file belongs to the open chat; with no chat open, to the open project (as fileApi builds the address)
  const { sessionId, scope, projectId } = useStore.getState();
  const pid = !sessionId && scope === "project" ? projectId : null;
  const url = (p) => fileApi(p);

  const load = useCallback(async (quiet = false) => {
    if (!quiet) setBusy(true);
    try {
      const qs = new URLSearchParams({ path, table, limit: PAGE, offset, q: qLive, ...(sort ? { order: sort.col, desc: sort.desc } : {}) });
      const d = await api.get(url(`/sqlite?${qs}`));
      setData(d);
      if (!table && d.table) setTable(d.table);
      setErr("");
    } catch (e) { setErr(e.message); }
    finally { if (!quiet) setBusy(false); }
  }, [path, table, offset, qLive, sort]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { load(); }, [load]);
  useEffect(() => { const h = setTimeout(() => { setOffset(0); setQLive(q); }, 300); return () => clearTimeout(h); }, [q]);
  // live: the page follows the app writing to the database (not while a cell or a new row is being edited)
  useEffect(() => {
    if (!live || tab !== "data") return undefined;
    const h = setInterval(() => { if (!document.querySelector("[data-sq-editing] textarea:focus") && !adding) load(true); }, LIVE_MS);
    return () => clearInterval(h);
  }, [live, tab, load, adding]);
  useEffect(() => {
    const k = (e) => { if (e.key === "Escape" && !e.target.closest?.("textarea, input")) close(); };
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [close]);

  const edit = async (body) => {
    try {
      const r = await api.post(url("/sqlite/edit"), { path, table: data.table, project_id: pid, ...body });
      setErr("");
      return r;
    } catch (e) { setErr(e.message); return null; }
  };
  const onEdit = async (ri, ci, value) => {
    const row = data.rows[ri];
    const r = await edit({ op: "update", rowid: row[0], column: data.columns[ci], value });
    if (r?.row) {
      setData({ ...data, rows: data.rows.map((x, i) => (i === ri ? r.row : x)) });
      setFlash(row[0]);
      setTimeout(() => setFlash(null), 900);
    }
  };
  const del = async () => {
    if (!sel.size || !window.confirm(t("sq_confirm_delete", { n: sel.size }))) return;
    const r = await edit({ op: "delete", rowids: [...sel] });
    if (r) { setSel(new Set()); load(); }
  };
  const insert = async () => {
    const r = await edit({ op: "insert", values: adding });
    if (r) { setAdding(null); setFlash(r.rowid); setTimeout(() => setFlash(null), 1200); load(); }
  };
  const run = async () => {
    if (!sql.trim()) return;
    setBusy(true);
    try {
      setRes(await api.post(url("/sqlite/sql"), { path, sql, project_id: pid }));
      load(true);
    } catch (e) { setRes({ error: e.message }); }
    finally { setBusy(false); }
  };
  const pick = (name) => { setTable(name); setOffset(0); setSort(null); setSel(new Set()); setQ(""); setQLive(""); setAdding(null); };
  const onSort = (c) => setSort((s) => (s?.col === c ? (s.desc ? null : { col: c, desc: true }) : { col: c, desc: false }));

  const objs = useMemo(() => (data?.tables || []).filter((o) => !filter || o.name.toLowerCase().includes(filter.toLowerCase())), [data, filter]);
  const total = data?.total ?? 0;
  const from = total ? offset + 1 : 0;
  const to = Math.min(offset + PAGE, total);
  const editable = !!data?.editable;
  const inputCols = (data?.cols || []).filter((c) => !(c.pk && /int/i.test(c.type)));

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/45 p-3 md:p-6" onClick={close}>
      <div onClick={(e) => e.stopPropagation()} className="flex h-[90vh] w-full max-w-[1400px] flex-col overflow-hidden rounded-2xl border border-line bg-panel shadow-2xl">
        {/* header */}
        <div className="flex items-center gap-3 border-b border-line px-4 py-2.5">
          <Database size={17} className="shrink-0 text-accent" />
          <div className="min-w-0 flex-1">
            <div className="truncate text-[14px] font-semibold">SQLite · {data?.name || path.split(/[\\/]/).pop()}</div>
            <div className="truncate text-[11px] text-subtle">{data?.path}{data?.size ? ` · ${(data.size / 1024).toFixed(0)} KB` : ""}</div>
          </div>
          <button onClick={() => setLive(!live)} title={t("sq_live_hint")}
            className={`flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[12px] ${live ? "border-ok/50 bg-ok/10 text-ok" : "border-line text-muted hover:bg-hover"}`}>
            <span className={`h-2 w-2 rounded-full ${live ? "animate-pulse bg-ok" : "bg-subtle"}`} /> {t("sq_live")}
          </button>
          <button onClick={() => load()} title={t("sq_refresh")} className="rounded-lg p-1.5 text-muted hover:bg-hover hover:text-fg">
            {busy ? <Loader2 size={15} className="animate-spin" /> : <RefreshCw size={15} />}
          </button>
          <button onClick={close} className="rounded-lg p-1.5 text-muted hover:bg-hover hover:text-fg"><X size={16} /></button>
        </div>

        <div className="flex min-h-0 flex-1">
          {/* tables */}
          <aside className="flex w-56 shrink-0 flex-col border-e border-line">
            <div className="p-2">
              <div className="flex items-center gap-1.5 rounded-lg border border-line px-2 py-1">
                <Search size={12} className="text-subtle" />
                <input value={filter} onChange={(e) => setFilter(e.target.value)} placeholder={t("sq_tables")} className="min-w-0 flex-1 bg-transparent text-[12px] outline-none" />
              </div>
            </div>
            <ul className="scroll-thin flex-1 overflow-y-auto px-2 pb-2 text-[12.5px]">
              {objs.map((o) => (
                <li key={o.name}>
                  <button onClick={() => pick(o.name)} className={`flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-start hover:bg-hover ${data?.table === o.name ? "bg-active font-medium" : ""}`}>
                    {o.kind === "view" ? <Eye size={13} className="shrink-0 text-violet-500" /> : <Table2 size={13} className="shrink-0 text-accent" />}
                    <span className="min-w-0 flex-1 truncate font-mono">{o.name}</span>
                    <span className="text-[11px] text-subtle">{o.rows ?? "–"}</span>
                  </button>
                </li>
              ))}
            </ul>
          </aside>

          {/* main */}
          <div className="flex min-w-0 flex-1 flex-col">
            <div className="flex items-center gap-1 border-b border-line px-3 pt-2">
              {["data", "structure", "sql"].map((k) => (
                <button key={k} onClick={() => setTab(k)}
                  className={`rounded-t-lg border-b-2 px-3 py-1.5 text-[12.5px] ${tab === k ? "border-accent font-medium text-fg" : "border-transparent text-muted hover:text-fg"}`}>
                  {t(`sq_${k}`)}
                </button>
              ))}
              {data?.kind === "view" && <span className="ms-auto text-[11.5px] text-subtle">{t("sq_readonly")}</span>}
              {data && !editable && data.kind === "table" && <span className="ms-auto text-[11.5px] text-subtle">{t("sq_readonly")}</span>}
            </div>

            {err && <div className="mx-3 mt-2 rounded-lg bg-red-500/10 px-3 py-2 font-mono text-[12px] text-red-600">{err}</div>}

            {tab === "data" && (
              <>
                <div className="flex flex-wrap items-center gap-2 px-3 py-2">
                  <div className="flex min-w-[200px] flex-1 items-center gap-1.5 rounded-lg border border-line px-2 py-1">
                    <Search size={13} className="text-subtle" />
                    <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("sq_search")} className="min-w-0 flex-1 bg-transparent text-[12.5px] outline-none" />
                  </div>
                  {editable && (
                    <button onClick={() => setAdding(adding ? null : {})} className="flex items-center gap-1 rounded-lg bg-accent px-2.5 py-1 text-[12.5px] font-medium text-accent-fg hover:opacity-90">
                      <Plus size={14} /> {t("sq_add_row")}
                    </button>
                  )}
                  {editable && sel.size > 0 && (
                    <button onClick={del} className="flex items-center gap-1 rounded-lg border border-red-500/40 px-2.5 py-1 text-[12.5px] text-red-600 hover:bg-red-500/10">
                      <Trash2 size={13} /> {t("sq_delete_rows", { n: sel.size })}
                    </button>
                  )}
                  <div className="ms-auto flex items-center gap-1 text-[12px] text-muted">
                    <span>{t("sq_page", { from, to, total })}</span>
                    <button disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))} className="rounded p-1 hover:bg-hover disabled:opacity-30"><ChevronLeft size={14} /></button>
                    <button disabled={to >= total} onClick={() => setOffset(offset + PAGE)} className="rounded p-1 hover:bg-hover disabled:opacity-30"><ChevronRight size={14} /></button>
                  </div>
                </div>
                {adding && (
                  <div className="mx-3 mb-2 rounded-xl border border-accent/40 bg-accent/5 p-3">
                    <div className="grid grid-cols-[repeat(auto-fill,minmax(180px,1fr))] gap-2">
                      {inputCols.map((c) => (
                        <label key={c.name} className="text-[11.5px]">
                          <span className="mb-0.5 flex items-center gap-1 font-mono text-muted">{c.name}<span className="text-subtle">{c.type.toLowerCase()}</span>{c.notnull && c.default === null && <span className="text-red-500">*</span>}</span>
                          <input value={adding[c.name] ?? ""} onChange={(e) => setAdding({ ...adding, [c.name]: e.target.value })}
                            placeholder={c.default !== null && c.default !== undefined ? String(c.default) : ""}
                            onKeyDown={(e) => e.key === "Enter" && insert()}
                            className="w-full rounded-md border border-line bg-panel px-2 py-1 font-mono text-[12px] outline-none focus:border-accent" />
                        </label>
                      ))}
                    </div>
                    <div className="mt-2 flex justify-end gap-2">
                      <button onClick={() => setAdding(null)} className="rounded-lg px-3 py-1 text-[12.5px] text-muted hover:bg-hover">{t("sq_cancel")}</button>
                      <button onClick={insert} className="rounded-lg bg-accent px-3 py-1 text-[12.5px] font-medium text-accent-fg">{t("sq_save")}</button>
                    </div>
                  </div>
                )}
                <div data-sq-editing className="scroll-thin min-h-0 flex-1 overflow-auto border-t border-line">
                  {data?.columns ? (
                    <Grid columns={data.columns} cols={data.cols} rows={data.rows} sel={sel} setSel={setSel} sort={sort} onSort={onSort}
                      onEdit={onEdit} editable={editable} flash={flash} hideFirst />
                  ) : <p className="p-4 text-[13px] text-muted">{data ? t("factory_db_empty") : "…"}</p>}
                </div>
                {editable && <div className="border-t border-line px-3 py-1.5 text-[11px] text-subtle">{t("sq_edit_hint")}</div>}
              </>
            )}

            {tab === "structure" && data?.cols && (
              <div className="scroll-thin min-h-0 flex-1 space-y-4 overflow-auto p-3">
                <table className="min-w-full border-separate border-spacing-0 text-[12.5px]">
                  <thead><tr className="text-start text-muted">
                    {["sq_column", "sq_type", "PK", "NOT NULL", "sq_default"].map((h) => <th key={h} className="border-b border-line px-2 py-1.5 text-start font-medium">{h.startsWith("sq_") ? t(h) : h}</th>)}
                  </tr></thead>
                  <tbody>{data.cols.map((c) => (
                    <tr key={c.name} className="font-mono">
                      <td className="border-b border-line/60 px-2 py-1">{c.pk ? <KeyRound size={11} className="me-1 inline text-amber-500" /> : null}{c.name}</td>
                      <td className="border-b border-line/60 px-2 py-1 text-sky-600 dark:text-sky-400">{c.type}</td>
                      <td className="border-b border-line/60 px-2 py-1">{c.pk ? "✓" : ""}</td>
                      <td className="border-b border-line/60 px-2 py-1">{c.notnull ? "✓" : ""}</td>
                      <td className="border-b border-line/60 px-2 py-1 text-muted">{c.default ?? ""}</td>
                    </tr>
                  ))}</tbody>
                </table>
                {data.indexes?.length > 0 && (
                  <div>
                    <div className="mb-1 text-[12px] font-semibold">{t("sq_indexes")}</div>
                    {data.indexes.map((i) => <div key={i.name} className="font-mono text-[12px] text-muted">{i.unique ? "UNIQUE " : ""}{i.name} ({i.columns.join(", ")})</div>)}
                  </div>
                )}
                {data.foreign_keys?.length > 0 && (
                  <div className="font-mono text-[12px] text-muted">{data.foreign_keys.map((f, i) => <div key={i}>{f.column} → {f.table}.{f.to}</div>)}</div>
                )}
                <pre className="whitespace-pre-wrap rounded-xl bg-elev p-3 font-mono text-[12px]">{data.sql}</pre>
              </div>
            )}

            {tab === "sql" && (
              <div className="flex min-h-0 flex-1 flex-col gap-2 p-3">
                <textarea value={sql} onChange={(e) => setSql(e.target.value)} spellCheck={false}
                  onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) { e.preventDefault(); run(); } }}
                  placeholder={`SELECT * FROM ${data?.table || "table"} LIMIT 50;`}
                  className="h-36 w-full resize-y rounded-xl border border-line bg-elev p-3 font-mono text-[12.5px] outline-none focus:border-accent" />
                <div className="flex items-center gap-2">
                  <button onClick={run} disabled={busy} className="flex items-center gap-1.5 rounded-lg bg-accent px-3 py-1.5 text-[12.5px] font-medium text-accent-fg disabled:opacity-50">
                    {busy ? <Loader2 size={13} className="animate-spin" /> : <Play size={13} />} {t("sq_run")}
                  </button>
                  <span className="text-[11px] text-subtle">Ctrl+Enter</span>
                  {res && !res.error && <span className="ms-auto text-[12px] text-muted">{res.columns ? t("sq_rows_found", { n: res.rows.length + (res.more ? "+" : "") }) : t("sq_rows_changed", { n: res.changed })} · {res.ms} ms</span>}
                </div>
                {res?.error && <div className="rounded-lg bg-red-500/10 px-3 py-2 font-mono text-[12px] text-red-600">{res.error}</div>}
                {res?.columns && (
                  <div className="scroll-thin min-h-0 flex-1 overflow-auto rounded-xl border border-line">
                    <Grid columns={res.columns} rows={res.rows} sel={new Set()} setSel={() => {}} editable={false} onEdit={() => {}} />
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
