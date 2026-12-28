import LinkPeek from "./components/LinkPeek";
import { ChatTitle } from "./components/ChatBits";
import { lazy, Suspense, useEffect, useState } from "react";
import { Loader2, Menu, Moon, PanelRight, Sun, TerminalSquare, WifiOff } from "lucide-react";
import { detectLanguage, useStore, useT } from "./lib/store";
import { connectEvents } from "./lib/socket";
import IconRail from "./components/IconRail";
import Sidebar from "./components/Sidebar";
import ChatView from "./components/ChatView";
import ProcessPanel from "./components/ProcessPanel";
import SettingsView from "./components/SettingsView";
import CatalogView from "./components/CatalogView";
import FilesView from "./components/FilesView";
import { AboutView, GuideView } from "./components/InfoPages";
import ProjectDialog from "./components/ProjectDialog";
import RulesDialog from "./components/RulesDialog";
import EnvironmentPanel from "./components/EnvironmentPanel";
import RemotePair from "./components/RemotePair";
import WorkflowsView from "./components/WorkflowsView";
import OfficeView from "./components/OfficeView";
import { api } from "./lib/api";
import { ConfirmDialog, Toaster } from "./components/Feedback";
import Broken from "./components/Broken";

// Heavy parts load on first use, so the chat opens fast (Monaco alone is ~3 MB).
const EditorPane = lazy(() => import("./components/EditorPane"));
// DocPreview is in the main bundle anyway (the chat and the file list show document cards), so it is imported
// directly: a lazy import of it only made Vite warn on every build.
import DocPreviewDialog from "./components/DocPreview";
const ImageViewer = lazy(() => import("./components/MediaViewer").then((m) => ({ default: m.ImageViewer })));
const MediaPlayer = lazy(() => import("./components/MediaPlayer"));
const VideoStudio = lazy(() => import("./components/VideoStudio"));
const LogoMaker = lazy(() => import("./components/LogoMaker"));
const TTSDialog = lazy(() => import("./components/VoiceLibrary").then((m) => ({ default: m.TTSDialog })));
const STTDialog = lazy(() => import("./components/VoiceLibrary").then((m) => ({ default: m.STTDialog })));
const BrowserDialog = lazy(() => import("./components/MediaViewer").then((m) => ({ default: m.BrowserDialog })));
const SqliteEditor = lazy(() => import("./components/SqliteEditor"));

// The viewers' chunks are fetched once the app is idle: after an update replaced the build (old hashed chunks gone),
// opening a video / image / the studio no longer fails to load and reloads the whole page.
if (typeof window !== "undefined") {
  const warm = () => {
    // every viewer a click in the chat can open, plus the libraries they load themselves
    for (const load of [() => import("./components/MediaPlayer"), () => import("./components/MediaViewer"), () => import("./components/VideoStudio"),
      () => import("./components/EditorPane"), () => import("./components/VoiceLibrary"), () => import("./components/LogoMaker"),
      () => import("docx-preview"), () => import("xlsx"), () => import("./lib/monaco")]) load().catch(() => {});
  };
  (window.requestIdleCallback || ((f) => setTimeout(f, 2500)))(warm);
}

const VIEWS = { chat: ChatView, home: ChatView, settings: SettingsView, skills: CatalogView, agents: CatalogView, files: FilesView,
  guide: GuideView, about: AboutView, workflows: WorkflowsView, office: OfficeView };

// One Environment panel at a time: a side column on wide screens, a drawer over the chat on tablets / small
// laptops, a bottom sheet on phones.
function useWide(q = "(min-width: 1024px)") {
  const [wide, setWide] = useState(() => matchMedia(q).matches);
  useEffect(() => {
    const mq = matchMedia(q);
    const on = () => setWide(mq.matches);
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, [q]);
  return wide;
}

function useTheme() {
  const theme = useStore((s) => s.prefs.theme);
  useEffect(() => {
    const mq = matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      const dark = theme === "dark" || (theme === "system" && mq.matches);
      document.documentElement.classList.toggle("dark", dark);
      document.querySelector('meta[name="theme-color"]:not([media])')?.remove();
      window.__aiiqMonaco?.editor.setTheme(dark ? "vs-dark" : "vs"); // token colors for chat code blocks too
      useStore.setState({ dark });
    };
    apply();
    mq.addEventListener("change", apply);
    return () => mq.removeEventListener("change", apply);
  }, [theme]);
}

function Main() {
  const t = useT();
  const view = useStore((s) => s.view);
  const projectsOpen = useStore((s) => s.projectsOpen);
  const sidebarOpen = useStore((s) => s.sidebarOpen);
  const editorOpen = useStore((s) => s.editorOpen);
  const panel = useStore((s) => s.panel);
  const connected = useStore((s) => s.connected);
  const dialog = useStore((s) => s.dialog);
  const dark = useStore((s) => s.dark);
  const envOpen = useStore((s) => !!s.prefs.envOpen);
  const envSide = useStore((s) => s.prefs.envSide || "right");
  const st = useStore.getState();
  useTheme();
  useEffect(() => {
    let gone = false;
    const start = () => st.bootstrap().then(() => st.loadContext()).catch(() => {
      // one failed request at the start left no chats and no models until F5: asked again until they are here
      if (!gone && !useStore.getState().settings) setTimeout(start, 2000);
    });
    start();
    const go = (e) => st.openLink(e.detail || location.hash); // a notification was clicked while the page is open
    const hash = () => location.hash.length > 1 && st.openLink(location.hash);
    addEventListener("aiiq-open", go);
    addEventListener("hashchange", hash);
    const off = connectEvents();
    return () => { gone = true; removeEventListener("aiiq-open", go); removeEventListener("hashchange", hash); off?.(); };
  }, []);
  const View = VIEWS[view] || ChatView, studio = useStore((s) => s.studio);
  const docked = useWide("(min-width: 1280px)"); // a column beside the chat only where the chat keeps its width
  const phone = !useWide("(min-width: 768px)");
  const envShown = envOpen && (view === "chat" || view === "home");

  return (
    <div className="flex h-full overflow-hidden bg-bg text-[14px] text-fg">
      <IconRail />
      {projectsOpen && <div className="hidden lg:flex"><Sidebar /></div>}
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 flex md:start-14 lg:hidden">
          <div className="fade-in flex h-full shadow-2xl"><div className="flex md:hidden"><IconRail mobile /></div><Sidebar /></div>
          <button className="flex-1 bg-black/40" aria-label={t("close")} onClick={() => st.toggle("sidebarOpen")} />
        </div>
      )}

      {envShown && docked && envSide === "left" && <EnvironmentPanel />}
      <main className="relative flex min-w-0 flex-1 flex-col">
        <header className="flex h-12 shrink-0 items-center gap-1 px-2 sm:px-3">
          <button className="rounded-lg p-2 text-muted hover:bg-hover lg:hidden" title={t("sidebar_show")} aria-label={t("sidebar_show")} onClick={() => st.toggle("sidebarOpen")}><Menu size={19} /></button>
          {!projectsOpen && <button className="hidden rounded-lg p-2 text-muted hover:bg-hover lg:block" title={t("sidebar_show")} aria-label={t("sidebar_show")} onClick={() => st.toggle("projectsOpen")}><Menu size={18} /></button>}
          <div className="flex min-w-0 flex-1">{view === "chat" && <ChatTitle />}</div>
          {!connected && (
            <span className="flex items-center gap-1.5 rounded-full bg-warn/10 px-2.5 py-1 text-xs text-warn"><WifiOff size={12} /> {t("disconnected")}</span>
          )}
          <button title={t("theme")} onClick={() => st.setPref("theme", dark ? "light" : "dark")} className="rounded-lg p-2 text-muted hover:bg-hover">
            {dark ? <Sun size={17} /> : <Moon size={17} />}
          </button>
          {(view === "chat" || view === "home") && (
            <button title={t("env_toggle")} aria-label={t("env_panel")} aria-pressed={envOpen} onClick={() => st.setPref("envOpen", !envOpen)}
              className={`rounded-lg p-2 text-muted hover:bg-hover ${envOpen ? "bg-hover text-fg" : ""}`}>
              <PanelRight size={17} />
            </button>
          )}
          <button title={t("processes")} onClick={() => st.toggle("panel")} className={`rounded-lg p-2 text-muted hover:bg-hover ${panel ? "bg-hover text-fg" : ""}`}>
            <TerminalSquare size={17} />
          </button>
        </header>
        <div className="flex min-h-0 flex-1">
          {/* the side pane (editor, browser) left of the chat on a wide screen, the whole width below it (1341) */}
          {editorOpen && <div className="flex min-w-0 flex-1 lg:max-w-[58%] lg:border-e lg:border-line"><Broken page><Suspense fallback={null}><EditorPane /></Suspense></Broken></div>}
          <div className={`min-w-0 flex-1 flex-col ${editorOpen ? "hidden lg:flex" : "flex"}`}>{studio && View === ChatView ? null /* the studio shows this chat: one message box at a time */ : <Broken page on={view}><View /></Broken>}</div>
        </div>
        {panel && <ProcessPanel />}
      </main>
      {envShown && docked && envSide === "right" && <EnvironmentPanel />}
      {envShown && !docked && <EnvironmentPanel mode={phone ? "sheet" : "drawer"} />}
      {studio && <Broken on={studio} onClose={() => useStore.setState({ studio: null })}><Suspense fallback={null}><VideoStudio key={studio.path} /></Suspense></Broken>}
      <Broken on={dialog} onClose={() => useStore.setState({ dialog: null })}>
      {dialog?.type === "project" && <ProjectDialog />}
      {dialog?.type === "rules" && <RulesDialog />}
      <Suspense fallback={null}>
        {dialog?.type === "preview" && <DocPreviewDialog />}
        {dialog?.type === "images" && <ImageViewer />}
        <LinkPeek />
        {dialog?.type === "browser" && <BrowserDialog />}
        {dialog?.type === "media" && <MediaPlayer />}
        {dialog?.type === "sqlite" && <SqliteEditor />}
        {dialog?.type === "logo" && <LogoMaker />}
        {dialog?.type === "tts" && <TTSDialog />}
        {dialog?.type === "stt" && <STTDialog />}
      </Suspense>
      </Broken>
      <ConfirmDialog />
      <Toaster />
    </div>
  );
}

// Remote control: a phone that is not paired yet gets the pairing screen instead of the app (its /api calls would
// all be refused). On the computer itself whoami answers at once with remote=false.
export default function App() {
  const [gate, setGate] = useState(null);
  const check = () => api.get("/api/remote/whoami").then(setGate).catch(() => setGate({ remote: false, paired: true }));
  useEffect(() => { check(); }, []);
  if (!gate) return <Splash />;
  if (gate.remote && !gate.paired) return <RemotePair onPaired={check} />;
  return <Ready />;
}

// The app is drawn once its words are here (a cached copy makes that immediate): never raw keys such as new_chat.
// Without a copy (the first start) and while the server does not answer, the language is asked again every 2 s.
function Ready() {
  const has = useStore((s) => Object.keys(s.dict).length > 0);
  useEffect(() => {
    if (has) return;
    const load = async () => {
      const st = useStore.getState();
      const lang = st.prefs.lang || detectLanguage(await api.get("/api/languages").catch(() => [{ code: "en" }]));
      await st.loadLanguage(lang).catch(() => {});
    };
    load(); // at once; again every 2 s while the server is not answering
    const id = setInterval(load, 2000);
    return () => clearInterval(id);
  }, [has]);
  return has ? <Broken page><Main /></Broken> : <Splash />;
}

function Splash() {
  return (
    <div className="grid h-dvh place-items-center bg-bg" aria-busy="true">
      <div className="flex flex-col items-center gap-4">
        <img src="/favicon.svg" width={56} height={56} alt="AI IQ 300" className="rounded-[22%]" />
        <Loader2 size={20} className="animate-spin text-accent" />
      </div>
    </div>
  );
}
