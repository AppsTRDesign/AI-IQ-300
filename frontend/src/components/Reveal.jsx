import { FolderSearch } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { api } from "../lib/api";

// The file manager opens on the computer the app runs on: from a phone or another computer it would open there, unseen.
export const canReveal = () => ["localhost", "127.0.0.1", "[::1]", "::1"].includes(location.hostname);

// base: the files' address when it is not the open chat's (an automation, a file open in the editor).
export async function reveal(path, base) {
  const st = useStore.getState();
  const [root, query] = (base || "").split("?");
  try { await api.post(base ? `${root}/fs/reveal${query ? `?${query}` : ""}` : st.fileApi("/fs/reveal"), { path }); } catch (e) { st.notify(e.message, "error"); }
}

export default function RevealButton({ path, base, size = 14, className = "shrink-0 rounded-lg p-1.5 text-subtle hover:bg-hover hover:text-fg" }) {
  const t = useT();
  if (!canReveal()) return null;
  return (
    <button type="button" onClick={(e) => { e.preventDefault(); e.stopPropagation(); reveal(path, base); }} title={t("env_reveal")} aria-label={t("env_reveal")} className={className}>
      <FolderSearch size={size} />
    </button>
  );
}
