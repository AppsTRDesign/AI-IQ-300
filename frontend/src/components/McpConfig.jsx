import { useState } from "react";
import { Check, ChevronDown, Copy } from "lucide-react";
import { useStore, useT } from "../lib/store";
import { copyText } from "../lib/clipboard";

// The configuration each AI program needs to use AI IQ 300, shared by the Programs tab (this computer, with the token)
// and the Internet address tab (any computer, the address alone).

export const MASK = "••••••••••••••••••••";
export const GROUP_ORDER = ["files", "commands", "web", "browser", "documents", "media", "system", "agents", "memory", "mcp", "other"];
export const TINT = {
  claude_desktop: "#d97757", claude_code: "#c2410c", codex: "#111827", antigravity: "#1a73e8", cursor: "#0f172a", vscode: "#0078d4", vscode_insiders: "#24bfa5",
  windsurf: "#0f766e", gemini: "#4f46e5", generic: "#64748b",
};
export const MONO = { claude_desktop: "CD", claude_code: "CC", codex: "CX", antigravity: "AG", cursor: "CU", vscode: "VS", vscode_insiders: "VI", windsurf: "WS", gemini: "GE", generic: "{ }" };

// The clients' own configuration formats (checked against each program, 2026-12-17; Codex measured with `codex mcp list`)
export function snippet(id, info, tok) {
  const { url, name } = info;
  const open = !tok; // the internet address needs no key: the address itself is the secret
  const auth = `Bearer ${tok}`;
  const headers = open ? {} : { headers: { Authorization: auth } };
  const json = (o) => JSON.stringify(o, null, 2);
  switch (id) {
    case "claude_code": return { lang: "shell", code: `claude mcp add --scope user --transport http ${name} ${url}${open ? "" : ` --header "Authorization: ${auth}"`}` };
    case "antigravity":
      if (open) return { lang: "json", code: json({ mcpServers: { [name]: { serverUrl: url } } }) };
    // falls through
    case "claude_desktop": return { lang: "json", code: json({ mcpServers: { [name]: { command: info.python, args: [info.proxy, url], env: { AIIQ_MCP_TOKEN: tok } } } }) };
    case "codex": return { lang: "toml", code: `[mcp_servers.aiiq_300]\nurl = "${url}"\n${open ? "" : `http_headers = { "Authorization" = "${auth}" }\n`}tool_timeout_sec = 3600` };
    case "cursor": return { lang: "json", code: json({ mcpServers: { [name]: { url, ...headers } } }) };
    case "vscode_insiders":
    case "vscode": return { lang: "json", code: json({ servers: { [name]: { type: "http", url, ...headers } } }) };
    case "windsurf": return { lang: "json", code: json({ mcpServers: { [name]: { serverUrl: url, ...headers } } }) };
    case "gemini": return { lang: "json", code: json({ mcpServers: { [name]: { httpUrl: url, ...headers } } }) };
    default: return { lang: "json", code: json({ name, transport: "streamable-http", url, ...headers }) };
  }
}

export function useCopy() {
  const t = useT();
  const [done, setDone] = useState("");
  const copy = async (text, key = "x") => {
    if (await copyText(text)) { setDone(key); setTimeout(() => setDone(""), 1500); }
    else useStore.getState().notify(t("copy_failed"), "warn");
  };
  return [done, copy];
}

export function CodeBox({ lang, label, code, copyText }) {
  const t = useT();
  const [done, copy] = useCopy();
  return (
    <div className="overflow-hidden rounded-xl border border-line bg-bg">
      <div className="flex items-center justify-between border-b border-line bg-hover/40 px-3 py-1">
        <span className="font-mono text-[11px] text-subtle">{label} · {lang}</span>
        <button onClick={() => copy(copyText)} className="inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[12px] text-muted hover:bg-hover hover:text-fg">
          {done ? <Check size={13} className="text-ok" /> : <Copy size={13} />}{done ? t("mcps_copied") : t("mcps_copy")}</button>
      </div>
      <pre className="max-h-64 overflow-auto px-3 py-2.5 font-mono text-[12px] leading-relaxed"><code>{code}</code></pre>
    </div>
  );
}

const PROGRAMS = [["vscode", "VS Code"], ["cursor", "Cursor"], ["claude_code", "Claude Code"], ["codex", "Codex"],
  ["antigravity", "Antigravity"], ["windsurf", "Windsurf"], ["gemini", "Gemini CLI"], ["generic", ""]];

export function InternetConfigs({ url, base, name = "aiiq-300" }) {
  const t = useT();
  const [open, setOpen] = useState("");
  return (
    <ul className="max-w-3xl divide-y divide-line rounded-xl border border-line">
      {PROGRAMS.map(([id, label]) => {
        const full = snippet(id, { url, name }, "");
        return (
          <li key={id} className="px-3 py-2">
            <button onClick={() => setOpen(open === id ? "" : id)} aria-expanded={open === id} className="flex w-full items-center gap-2.5 text-start">
              <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg font-mono text-[10px] font-bold text-white" style={{ background: TINT[id] }}>{MONO[id]}</span>
              <span className="min-w-0 flex-1 text-[13px] font-medium">{label || t("mcps_c_other")}</span>
              <span className="inline-flex items-center gap-1 text-[12px] text-muted">{t("mcps_c_manual")}<ChevronDown size={13} className={`transition ${open === id ? "rotate-180" : ""}`} /></span>
            </button>
            {open === id && (
              <div className="mt-2 space-y-2">
                <p className="text-[12px] leading-snug text-muted">{t(`mcps_where_${id}`)}</p>
                <CodeBox lang={full.lang} label={label || t("mcps_c_other")} code={snippet(id, { url: `${base}/connect/••••••••/mcp`, name }, "").code} copyText={full.code} />
                <p className="text-[11.5px] text-subtle">{t("duet_cfg_secret")}</p>
              </div>
            )}
          </li>
        );
      })}
    </ul>
  );
}
