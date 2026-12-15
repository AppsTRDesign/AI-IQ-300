import { useEffect, useRef, useState } from "react";
import { ArrowUp, Boxes, Check, FileUp, Folder, FolderPlus, FolderSymlink, FolderUp, HardDrive, Home, Loader2, Plus, X } from "lucide-react";
import { baseName, pickFolder } from "../lib/folders";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";
import { Button, Modal, inputCls } from "./ui";

// Local folder browser backed by /api/fs/dirs (the browser cannot expose real paths itself).
export function FolderBrowser({ onPick, onCancel }) {
  const t = useT();
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [newName, setNewName] = useState(null);
  const mkdir = async () => {
    const name = (newName || "").trim();
    if (!name) return setNewName(null);
    try {
      const r = await api.post("/api/fs/mkdir", { parent: data.path, name });
      setNewName(null);
      useStore.getState().notify(t("folder_created", { name }), "ok");
      go(r.path);
    } catch (e) { setErr(e.message); }
  };
  const go = (path) => api.get(`/api/fs/dirs?path=${encodeURIComponent(path ?? "")}`).then((d) => { setData(d); setErr(""); }).catch((e) => setErr(e.message));
  useEffect(() => { go(null); }, []);
  if (!data) return <div className="flex justify-center py-6"><Loader2 className="animate-spin text-subtle" /></div>;
  return (
    <div className="overflow-hidden rounded-2xl border border-line">
      <div className="flex items-center gap-1 border-b border-line bg-panel px-2 py-1.5">
        <button disabled={data.parent == null} onClick={() => go(data.parent)} className="rounded-lg p-1.5 hover:bg-hover disabled:opacity-30"><ArrowUp size={15} /></button>
        <button onClick={() => go(data.home)} className="rounded-lg p-1.5 hover:bg-hover"><Home size={15} /></button>
        <div className="min-w-0 flex-1 truncate px-1 font-mono text-xs text-muted" title={data.path}>{data.path || t("this_computer")}</div>
        {data.path && newName == null && (
          <button onClick={() => setNewName("")} className="flex items-center gap-1 rounded-lg px-2 py-1 text-xs font-medium hover:bg-hover">
            <FolderPlus size={14} /> {t("new_folder")}
          </button>
        )}
      </div>
      {newName != null && (
        <div className="flex items-center gap-2 border-b border-line px-2 py-1.5">
          <FolderPlus size={15} className="shrink-0 text-accent" />
          <input autoFocus value={newName} onChange={(e) => setNewName(e.target.value)} placeholder={t("folder_name_ph")}
            onKeyDown={(e) => { if (e.key === "Enter") mkdir(); if (e.key === "Escape") setNewName(null); }}
            className="min-w-0 flex-1 rounded-lg border border-line bg-bg px-2 py-1 text-[13px] outline-none focus:border-accent" />
          <Button variant="primary" className="!px-2.5 !py-1" onClick={mkdir}>{t("create")}</Button>
          <button onClick={() => setNewName(null)} className="rounded p-1 text-subtle hover:text-fg"><X size={14} /></button>
        </div>
      )}
      <div className="max-h-56 overflow-y-auto p-1">
        {data.dirs.length === 0 && <div className="px-3 py-4 text-center text-xs text-subtle">{t("empty_folder")}</div>}
        {data.dirs.map((d) => (
          <button key={d.path} onDoubleClick={() => go(d.path)} onClick={() => go(d.path)}
            className="flex w-full items-center gap-2 rounded-lg px-2.5 py-1.5 text-start text-[13px] hover:bg-hover">
            {data.path ? <Folder size={15} className="text-accent" /> : <HardDrive size={15} className="text-muted" />}
            <span className="truncate">{d.name}</span>
          </button>
        ))}
      </div>
      {err && <div className="px-3 pb-2 text-xs text-danger">{err}</div>}
      <div className="flex items-center justify-end gap-2 border-t border-line bg-panel px-2 py-1.5">
        <Button variant="ghost" onClick={onCancel}>{t("cancel")}</Button>
        <Button variant="primary" disabled={!data.path} onClick={() => onPick(data.path)}><Check size={14} /> {t("select_this_folder")}</Button>
      </div>
    </div>
  );
}

// Files from a drop: folders are walked (webkitGetAsEntry) so a dropped folder keeps its structure.
async function droppedFiles(items) {
  const out = [];
  const walk = (entry, dir) => new Promise((resolve) => {
    if (entry.isFile) {
      entry.file((f) => { out.push({ file: f, dir }); resolve(); }, () => resolve());
    } else if (entry.isDirectory) {
      const reader = entry.createReader();
      const all = [];
      const next = () => reader.readEntries(async (batch) => {
        if (!batch.length) {
          for (const e of all) await walk(e, dir ? `${dir}/${entry.name}` : entry.name);
          resolve();
        } else { all.push(...batch); next(); }
      }, () => resolve());
      next();
    } else resolve();
  });
  const entries = [...items].map((it) => it.webkitGetAsEntry?.()).filter(Boolean);
  for (const e of entries) await walk(e, "");
  return out;
}

const fmtSize = (n) => (n < 1024 ? `${n} B` : n < 1048576 ? `${(n / 1024).toFixed(0)} KB` : `${(n / 1048576).toFixed(1)} MB`);

export default function ProjectDialog() {
  const t = useT();
  const [name, setName] = useState("");
  const [goal, setGoal] = useState("");
  const [folders, setFolders] = useState([]); // linked local folders: the first is the project folder
  const [files, setFiles] = useState([]); // [{ file, dir }] uploaded into the project folder
  const [menu, setMenu] = useState(false);
  const [browsing, setBrowsing] = useState(false);
  const [drag, setDrag] = useState(false);
  const [busy, setBusy] = useState("");
  const [err, setErr] = useState("");
  const fileInput = useRef(null);
  const dirInput = useRef(null);
  const menuRef = useRef(null);
  const close = () => useStore.setState({ dialog: null });
  useEffect(() => {
    if (!menu) return;
    const off = (e) => { if (!menuRef.current?.contains(e.target)) setMenu(false); };
    document.addEventListener("mousedown", off);
    return () => document.removeEventListener("mousedown", off);
  }, [menu]);

  const addFolder = (p) => {
    if (!p) return;
    setFolders((f) => (f.includes(p) ? f : [...f, p]));
    if (!name.trim()) setName(baseName(p));
  };
  const linkFolder = async () => {
    setMenu(false);
    setBusy("pick");
    const p = await pickFolder(t("env_pick_folder"));
    setBusy("");
    if (p === "browse") setBrowsing(true);
    else addFolder(p);
  };
  const addFiles = (list) => setFiles((f) => [...f, ...list].slice(0, 500));
  const onPickFiles = (e, keepDirs) => {
    const list = [...(e.target.files || [])].map((file) => {
      const rel = keepDirs ? (file.webkitRelativePath || "").split("/").slice(0, -1).join("/") : "";
      return { file, dir: rel };
    });
    addFiles(list);
    if (keepDirs && !name.trim() && list[0]?.dir) setName(list[0].dir.split("/")[0]);
    e.target.value = "";
  };
  const onDrop = async (e) => {
    e.preventDefault();
    setDrag(false);
    const list = e.dataTransfer.items?.length ? await droppedFiles(e.dataTransfer.items) : [...e.dataTransfer.files].map((file) => ({ file, dir: "" }));
    addFiles(list);
  };
  const create = async () => {
    setBusy("create");
    setErr("");
    try {
      const moveSession = useStore.getState().dialog?.moveSession || null;
      await useStore.getState().createProject(name.trim(), folders[0] || null, { goal: goal.trim(), folders: folders.slice(1), files, moveSession });
      close();
    } catch (e) { setErr(e.message); } finally { setBusy(""); }
  };

  const MenuItem = ({ icon: Icon, label, onClick }) => (
    <button onClick={onClick} className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-start text-[13px] hover:bg-hover">
      <Icon size={15} className="text-muted" /> {label}
    </button>
  );
  const empty = !folders.length && !files.length;
  return (
    <Modal title={t("new_project")} onClose={close} width="max-w-xl"
      footer={<>
        <Button variant="ghost" onClick={close}>{t("cancel")}</Button>
        <Button variant="primary" disabled={!name.trim() || !!busy} onClick={create}>
          {busy === "create" && <Loader2 size={14} className="animate-spin" />}{t("create_project")}
        </Button>
      </>}>
      <label className="mb-1.5 block text-[13px] font-semibold">{t("name")}</label>
      <div className="flex items-center gap-2 rounded-xl border border-line bg-bg px-3 focus-within:border-accent">
        <Boxes size={16} className="shrink-0 text-muted" />
        <input autoFocus className="min-w-0 flex-1 bg-transparent py-2.5 text-[14px] outline-none" value={name}
          placeholder={t("project_name_ph")} onChange={(e) => setName(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && name.trim() && !busy && create()} />
      </div>

      <label className="mb-1.5 mt-5 block text-[13px] font-semibold">
        {t("project_goal")} <span className="font-normal text-subtle">({t("optional")})</span>
      </label>
      <textarea rows={3} value={goal} onChange={(e) => setGoal(e.target.value)} placeholder={t("project_goal_ph")}
        className={`${inputCls} resize-y`} />

      <div className="mt-5 rounded-2xl border border-line">
        <div className="flex items-center justify-between px-4 pb-2 pt-3">
          <span className="text-[13px] font-semibold">{t("project_context")} <span className="font-normal text-subtle">({t("optional")})</span></span>
          <div className="relative" ref={menuRef}>
            <button onClick={(e) => { const r = e.currentTarget.getBoundingClientRect(); setMenu(menu ? false : { top: r.bottom + 4, right: window.innerWidth - r.right }); }} disabled={!!busy} title={t("add")}
              className="grid h-8 w-8 place-items-center rounded-lg hover:bg-hover disabled:opacity-50">
              {busy === "pick" ? <Loader2 size={16} className="animate-spin" /> : <Plus size={17} />}
            </button>
            {menu && (
              <div style={{ top: menu.top, right: menu.right }} className="fade-in fixed z-[60] w-60 max-w-[calc(100vw-16px)] rounded-xl border border-line bg-elev p-1 shadow-xl">
                <MenuItem icon={FileUp} label={t("project_upload_files")} onClick={() => { setMenu(false); fileInput.current?.click(); }} />
                <MenuItem icon={FolderUp} label={t("project_upload_folder")} onClick={() => { setMenu(false); dirInput.current?.click(); }} />
                <MenuItem icon={FolderSymlink} label={t("project_link_folder")} onClick={linkFolder} />
                <MenuItem icon={FolderPlus} label={t("project_new_folder")} onClick={() => { setMenu(false); setBrowsing(true); }} />
              </div>
            )}
          </div>
        </div>
        <input ref={fileInput} type="file" multiple hidden onChange={(e) => onPickFiles(e, false)} />
        <input ref={dirInput} type="file" multiple hidden webkitdirectory="" directory="" onChange={(e) => onPickFiles(e, true)} />
        <div className="px-4 pb-4">
          {browsing && (
            <div className="mb-2"><FolderBrowser onPick={(p) => { setBrowsing(false); addFolder(p); }} onCancel={() => setBrowsing(false)} /></div>
          )}
          <div onDragOver={(e) => { e.preventDefault(); setDrag(true); }} onDragLeave={() => setDrag(false)} onDrop={onDrop}
            className={`rounded-xl border border-dashed px-3 py-3 text-[12.5px] transition ${drag ? "border-accent bg-accent/5" : "border-line"}`}>
            {empty ? (
              <button onClick={linkFolder} className="w-full py-2 text-center text-subtle hover:text-fg">{t("project_context_hint")}</button>
            ) : (
              <div className="space-y-1">
                {folders.map((p, i) => (
                  <div key={p} className="flex items-center gap-2 rounded-lg px-1.5 py-1 hover:bg-hover">
                    <Folder size={15} className="shrink-0 text-accent" />
                    <span className="min-w-0 flex-1 truncate font-mono text-[12px]" title={p}>{p}</span>
                    {i === 0 && <span className="shrink-0 rounded-md bg-accent/10 px-1.5 py-0.5 text-[10.5px] text-accent">{t("project_main_folder")}</span>}
                    <button onClick={() => setFolders((f) => f.filter((x) => x !== p))} className="rounded p-0.5 text-subtle hover:text-fg"><X size={14} /></button>
                  </div>
                ))}
                {files.length > 0 && (
                  <div className="flex items-center gap-2 rounded-lg px-1.5 py-1">
                    <FileUp size={15} className="shrink-0 text-muted" />
                    <span className="min-w-0 flex-1 truncate text-[12px]" title={files.slice(0, 20).map((f) => (f.dir ? `${f.dir}/` : "") + f.file.name).join("\n")}>
                      {t("project_n_files", { n: files.length, size: fmtSize(files.reduce((a, f) => a + f.file.size, 0)) })}
                    </span>
                    <button onClick={() => setFiles([])} className="rounded p-0.5 text-subtle hover:text-fg"><X size={14} /></button>
                  </div>
                )}
                <div className="pt-1 text-center text-[11.5px] text-subtle">{t("project_drop_more")}</div>
              </div>
            )}
          </div>
          {!folders.length && <p className="mt-2 text-[11.5px] text-subtle">{t("pick_folder_hint")}</p>}
        </div>
      </div>
      {err && <div className="mt-3 rounded-xl bg-danger/10 px-3 py-2 text-xs text-danger">{err}</div>}
    </Modal>
  );
}
