import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App";
import { useStore } from "./lib/store";
import { registerWorker } from "./lib/notify";
import { installTips } from "./lib/tips";

// Automated layout checks (Playwright) switch views through the store; nothing in the app reads this.
window.__aiiq = useStore;

// The app was rebuilt / updated while this tab was open: its hashed files (index-*.css, lazy chunks) are gone (404).
// Reload once to get the new index.html instead of a half-styled page; never in a loop.
const staleReload = () => {
  try {
    const last = Number(sessionStorage.getItem("aiiq_stale_reload") || 0);
    if (Date.now() - last < 30000) return;
    sessionStorage.setItem("aiiq_stale_reload", String(Date.now()));
    // Back to the same chat and the viewer that was being opened (it failed because its chunk was gone).
    const st = useStore.getState();
    if (st.sessionId) {
      sessionStorage.setItem("aiiq_tab", JSON.stringify({ session: st.sessionId, at: Date.now(),
        dialog: st.dialog && typeof st.dialog === "object" && st.dialog.path ? st.dialog : null }));
    }
  } catch { /* no storage: still reload once per page */ }
  location.reload();
};
window.addEventListener("vite:preloadError", (e) => { e.preventDefault(); staleReload(); });
window.addEventListener("error", (e) => {
  const el = e.target;
  if (el && (el.tagName === "LINK" || el.tagName === "SCRIPT") && /\/assets\//.test(el.href || el.src || "")) staleReload();
}, true);

// Something the user asked for failed and its button had no word for it: said here instead of nothing at all
window.addEventListener("unhandledrejection", (e) => {
  if (e.reason?.write) { e.preventDefault(); useStore.getState().notify(e.reason.message, "error"); }
});

createRoot(document.getElementById("root")).render(<App />);

installTips(); // every `title` of the app in one themed tooltip
registerWorker(); // notifications (task finished / approval waiting) on phones and background tabs
