import { useEffect, useState } from "react";
import { FilePlus2, FolderOpen, Copy, Loader2, Trash2, Wand2 } from "lucide-react";
import { api } from "../../lib/api";
import { useStore, useT } from "../../lib/store";
import Select from "../Select";
import { Button, Modal, Toggle, inputCls } from "../ui";
import { Field } from "./Form";
import { StepIcon, toolDesc, toolName, useModelOptions } from "./shared";

// One place to begin: say it in a sentence, take a template, or start empty.
export function NewDialog({ onClose, onCreate }) {
  const t = useT();
  const models = useModelOptions(t);
  const [items, setItems] = useState(null);
  const [text, setText] = useState("");
  const [model, setModel] = useState("");
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  useEffect(() => { api.get("/api/workflows/templates").then((r) => setItems(r.templates)).catch(() => setItems([])); }, []);
  const run = async (what, fn) => {
    setBusy(what); setErr("");
    try { await fn(); }
    catch (e) { setErr([e.message, ...(e.data?.problems || [])].join("\n")); setBusy(""); }
  };
  const draft = () => run("draft", async () => onCreate({ workflow: (await api.post("/api/workflows/draft", { text, model })).workflow }));
  return (
    <Modal title={t("wf_new_title")} onClose={onClose} width="max-w-2xl">
      <div className="space-y-5 text-[13px]">
        <div className="space-y-2.5 rounded-2xl border border-line p-3.5">
          <div className="flex items-center gap-2 text-[13.5px] font-semibold"><Wand2 size={16} className="text-accent" /> {t("wf_say_it")}</div>
          <textarea autoFocus rows={3} value={text} onChange={(e) => setText(e.target.value)} placeholder={t("wf_draft_ph")} className={inputCls} />
          <div className="flex flex-wrap items-center gap-2">
            <div className="min-w-[11rem] flex-1"><Select value={model} onChange={setModel} options={models} searchable size="sm" ariaLabel={t("wf_model")} /></div>
            <Button variant="primary" disabled={!!busy || !text.trim()} onClick={draft}>{busy === "draft" ? <Loader2 size={14} className="animate-spin" /> : <Wand2 size={14} />} {t("wf_draft_make")}</Button>
          </div>
          {err && <div className="whitespace-pre-wrap rounded-xl bg-danger/5 px-3 py-2 text-[12.5px] text-danger">{err}</div>}
        </div>
        <div>
          <div className="mb-2 text-[13.5px] font-semibold">{t("wf_templates")}</div>
          {!items ? <div className="grid place-items-center py-8 text-subtle"><Loader2 size={16} className="animate-spin" /></div> : (
            <div className="grid gap-2.5 sm:grid-cols-2">
              {items.map((x) => (
                <button key={x.id} disabled={!!busy} onClick={() => run(x.id, () => onCreate({ template: x.id }))} className="flex flex-col rounded-2xl border border-line p-3.5 text-start transition hover:border-accent hover:shadow-sm disabled:opacity-60">
                  <span className="flex -space-x-1.5 rtl:space-x-reverse">{[...new Set(x.types)].slice(0, 5).map((k) => <span key={k} className="rounded-xl bg-elev ring-2 ring-elev"><StepIcon type={k} size={14} box="h-7 w-7" /></span>)}</span>
                  <span className="mt-2 text-[13.5px] font-semibold">{x.name}</span>
                  <span className="mt-0.5 text-[12px] leading-snug text-muted">{x.description}</span>
                </button>
              ))}
              <button disabled={!!busy} onClick={() => run("blank", () => onCreate({ name: t("wf_new_name") }))} className="flex flex-col items-start rounded-2xl border border-dashed border-line p-3.5 text-start hover:border-accent disabled:opacity-60">
                <span className="grid h-7 w-7 place-items-center rounded-xl bg-hover text-muted"><FilePlus2 size={14} /></span>
                <span className="mt-2 text-[13.5px] font-semibold">{t("wf_blank")}</span>
                <span className="mt-0.5 text-[12px] leading-snug text-muted">{t("wf_blank_desc")}</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
}

const OWN = ["ai", "team", "gdrive", "gmail", "gsheet", "notify", "condition", "delay", "reply"];
export function Palette({ cat, trigger, onClose, onPick }) {
  const t = useT();
  const [q, setQ] = useState("");
  const has = (...s) => { const n = q.trim().toLocaleLowerCase(document.documentElement.lang || "en"); return !n || s.join(" ").toLocaleLowerCase(document.documentElement.lang || "en").includes(n); };
  const own = OWN.filter((b) => (b !== "reply" || trigger === "message") && has(t(`wf_type_${b}`), t(`wf_type_${b}_desc`)));
  const tools = cat.tools.filter((x) => has(x.name, toolName(t, x.name), toolDesc(t, x)));
  const groups = [...new Set(tools.map((x) => x.group))];
  const card = (key, type, tool, title, desc, pick) => (
    <button key={key} onClick={pick} className="flex items-start gap-3 rounded-2xl border border-line p-2.5 text-start hover:border-accent">
      <StepIcon type={type} tool={tool} size={16} />
      <span className="min-w-0"><span className="block truncate text-[13px] font-medium">{title}</span><span className="line-clamp-2 text-[11.5px] leading-snug text-subtle">{desc}</span></span>
    </button>
  );
  return (
    <Modal title={t("wf_add_node")} onClose={onClose} width="max-w-2xl">
      <div className="space-y-4">
        <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder={t("wf_search_steps")} className={inputCls}
          onKeyDown={(e) => { if (e.key === "Enter" && q.trim()) { if (own[0]) onPick(own[0]); else if (tools[0]) onPick("tool", tools.find((x) => x.group === groups[0]).name); } }} />
        {own.length > 0 && <div className="grid gap-2 sm:grid-cols-2">{own.map((b) => card(b, b, "", t(`wf_type_${b}`), t(`wf_type_${b}_desc`), () => onPick(b)))}</div>}
        {groups.map((g) => (
          <div key={g}>
            <div className="mb-1.5 text-[12.5px] font-semibold text-muted">{t(`wf_group_${g}`)}</div>
            <div className="grid gap-2 sm:grid-cols-2">{tools.filter((x) => x.group === g).map((x) => card(x.name, "tool", x.name, toolName(t, x.name), toolDesc(t, x), () => onPick("tool", x.name)))}</div>
          </div>
        ))}
        {!own.length && !tools.length && <p className="py-6 text-center text-[13px] text-subtle">{t("wf_nothing_found")}</p>}
      </div>
    </Modal>
  );
}

export function WorkflowSettings({ wf, setWf, onDelete, onCopy }) {
  const t = useT();
  const notify = useStore((s) => s.notify);
  const [folder, setFolder] = useState("");
  useEffect(() => { api.get(`/api/workflows/${wf.id}/folder`).then((r) => setFolder(r.path)).catch(() => {}); }, [wf.id]);
  return (
    <div className="mx-auto max-w-2xl space-y-5 px-4 py-5 text-[13px] sm:px-6">
      <Field label={t("wf_description")}><textarea rows={3} value={wf.description || ""} onChange={(e) => setWf({ ...wf, description: e.target.value })} className={inputCls} /></Field>
      <Field label={t("wf_permission")} hint={t("wf_permission_hint")}>
        <Select value={wf.permission_mode || "auto"} onChange={(v) => setWf({ ...wf, permission_mode: v })}
          options={["ask", "auto", "full"].map((m) => ({ value: m, label: t(`perm_${m}`) }))} />
      </Field>
      <label className="flex items-center justify-between gap-3"><span><span className="block text-[12.5px] font-medium">{t("wf_catch_up")}</span><span className="text-[11.5px] text-subtle">{t("wf_catch_up_hint")}</span></span>
        <Toggle checked={!!wf.catch_up} onChange={(v) => setWf({ ...wf, catch_up: v })} label={t("wf_catch_up")} /></label>
      {folder && (
        <div>
          <div className="mb-1 text-[12.5px] font-medium">{t("wf_folder")}</div>
          <div className="flex items-center gap-2">
            <span className="min-w-0 flex-1 truncate rounded-xl border border-line px-3 py-2 font-mono text-[11.5px]" title={folder}>{folder}</span>
            <Button onClick={() => api.post(`/api/workflows/${wf.id}/folder/open`).catch((e) => notify(e.message, "error"))}><FolderOpen size={14} /> {t("open")}</Button>
          </div>
          <span className="mt-1 block text-[11.5px] leading-snug text-subtle">{t("wf_folder_hint")}</span>
        </div>
      )}
      <p className="text-[11.5px] leading-snug text-subtle">{t("wf_awake_hint")}</p>
      <div className="flex flex-wrap gap-2 border-t border-line pt-4">
        <Button onClick={onCopy}><Copy size={13} /> {t("wf_copy")}</Button>
        <Button variant="danger" onClick={onDelete}><Trash2 size={13} /> {t("wf_delete")}</Button>
      </div>
    </div>
  );
}
