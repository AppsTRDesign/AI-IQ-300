import { lazy, Suspense, useEffect, useState } from "react";
import Editor from "@monaco-editor/react";
import { Globe, Save, X } from "lucide-react";
import { isWebPage } from "../lib/fileTypes";
import { useStore, useT } from "../lib/store";
import { languageForPath } from "../lib/languages";
import Markdown from "./Markdown";
import RevealButton from "./Reveal";
import "../lib/monaco";

const BrowserDialog = lazy(() => import("./MediaViewer").then((m) => ({ default: m.BrowserDialog })));

// .md files: Code | Preview | Split (2026-12-16 user request: a Markdown file opened only as raw code). The preview is
// the chat's own Markdown renderer and follows unsaved edits; the choice is remembered.
const MD_VIEW = "aiiq_md_view";
const isMarkdown = (p) => /\.(md|markdown|mdx)$/i.test(p || "");

// The side pane beside the chat (left of it on a wide screen): Monaco editor tabs and the browser as one more tab
// (user request 1341). Ctrl+S saves files that belong to the session workspace.
export default function EditorPane() {
  const editor = useStore((s) => s.editor);
  const dark = useStore((s) => s.dark);
  const { editBuffer, closeBuffer, saveBuffer, toggle } = useStore.getState();
  const t = useT();
  const tab = editor.tabs.find((x) => x.id === editor.active);
  const web = editor.tabs.find((x) => x.kind === "browser");
  const md = isMarkdown(tab?.path || tab?.title);
  const [mdView, setMdView] = useState(() => { try { return localStorage.getItem(MD_VIEW) || "preview"; } catch { return "preview"; } });
  const pickView = (v) => { setMdView(v); try { localStorage.setItem(MD_VIEW, v); } catch {} };
  const view = md ? mdView : "code";
  useEffect(() => {
    const h = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "s" && (tab?.path || tab?.onSave)) { e.preventDefault(); saveBuffer(tab.id); }
    };
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  }, [tab?.id, tab?.path]);

  return (
    <section className="flex h-full min-w-0 flex-1 flex-col">
      <div className="scroll-thin flex items-center overflow-x-auto border-b border-line bg-panel">
        {editor.tabs.map((x) => {
          const dirty = (x.path || x.onSave) && x.content !== x.saved;
          return (
            <div key={x.id} onClick={() => useStore.setState((s) => ({ editor: { ...s.editor, active: x.id } }))}
              className={`flex shrink-0 cursor-pointer items-center gap-1.5 border-e border-line px-3 py-1.5 text-xs ${x.id === editor.active ? "bg-bg" : "text-muted"}`}>
              {x.kind === "browser" && <Globe size={12} className="shrink-0 text-accent" />}
              <span className={x.kind === "browser" ? "" : "font-mono"}>{(x.path || x.title || "").split("/").pop()}{dirty ? " •" : ""}</span>
              <button onClick={(e) => { e.stopPropagation(); closeBuffer(x.id); }} className="rounded hover:bg-active"><X size={12} /></button>
            </div>
          );
        })}
        <div className="flex-1" />
        {md && (
          <div role="tablist" className="me-1 flex shrink-0 overflow-hidden rounded-md border border-line text-[11px]">
            {[["code", "md_view_code"], ["preview", "md_view_preview"], ["split", "md_view_split"]].map(([v, k]) => (
              <button key={v} role="tab" aria-selected={view === v} onClick={() => pickView(v)}
                className={`px-2 py-0.5 ${view === v ? "bg-active text-fg" : "text-muted hover:text-fg"}`}>{t(k)}</button>
            ))}
          </div>
        )}
        {tab?.path && isWebPage(tab.path) && (
          <button onClick={async () => { if (tab.content !== tab.saved && !(await saveBuffer(tab.id))) return; useStore.getState().browse({ path: tab.path }); }}
            title={t("open_browser")} className="px-2 text-muted hover:text-fg"><Globe size={15} /></button>
        )}
        {tab?.path && <RevealButton path={tab.path} base={tab.base} size={15} className="px-2 text-muted hover:text-fg" />}
        {tab?.readonly && <span className="mx-1 shrink-0 whitespace-nowrap rounded-md bg-hover px-1.5 py-0.5 text-[11px] text-muted" title={tab.path ? t("ed_readonly_why") : undefined}>{t("ed_readonly")}</span>}
        {tab?.path && !tab.readonly && (
          <button onClick={() => saveBuffer(tab.id)} title={t("save")} className="px-2 text-muted hover:text-fg"><Save size={15} /></button>
        )}
        <button onClick={() => toggle("editorOpen")} className="px-2 text-muted hover:text-fg"><X size={15} /></button>
      </div>
      {web && ( // kept while another tab is in front: the page, its sign-in and console are still there when it comes back
        <div className={tab?.id === web.id ? "flex min-h-0 flex-1 flex-col" : "hidden"}>
          <Suspense fallback={null}><BrowserDialog key={web.nonce} target={web.target} docked onClose={() => closeBuffer(web.id)} /></Suspense>
        </div>
      )}
      {tab?.kind === "browser" ? null : tab ? (
        <div className="flex min-h-0 flex-1">
          {view !== "preview" && (
            <div className={`min-w-0 ${view === "split" ? "w-1/2 border-e border-line" : "flex-1"}`}>
              <Editor
                path={tab.id}
                language={tab.language || languageForPath(tab.path || tab.title)}
                value={tab.content}
                onChange={(v) => editBuffer(tab.id, v ?? "")}
                theme={dark ? "vs-dark" : "vs"}
                // Turkish and other non-Latin letters (ı, ş, ğ...) were boxed as "ambiguous characters" in every line
                options={{ readOnly: !!tab.readonly, fontSize: 13, minimap: { enabled: view !== "split" }, automaticLayout: true, wordWrap: "on", tabSize: 2,
                  unicodeHighlight: { ambiguousCharacters: false, nonBasicASCII: false, invisibleCharacters: true } }}
              />
            </div>
          )}
          {view !== "code" && (
            <div className={`scroll-thin min-w-0 overflow-y-auto px-6 py-4 ${view === "split" ? "w-1/2" : "flex-1"}`}>
              <Markdown text={tab.content || ""} />
            </div>
          )}
        </div>
      ) : (
        <div className="grid flex-1 place-items-center text-subtle">{t("select_file")}</div>
      )}
    </section>
  );
}
