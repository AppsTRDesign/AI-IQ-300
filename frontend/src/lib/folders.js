import { api } from "./api";

// The system's own folder dialog (Explorer on Windows), opened on this computer by the app server.
// Returns the chosen path, null when the user cancelled, or "browse" when no system dialog is available
// (a phone using remote control, or a server without a desktop): the caller then shows the in-app folder browser.
export async function pickFolder(title = "", start = "") {
  try {
    const r = await api.post("/api/fs/pick_folder", { title, start });
    return r.path || null;
  } catch {
    return "browse";
  }
}

export const baseName = (p) => (p || "").split(/[\\/]/).filter(Boolean).pop() || p || "";
