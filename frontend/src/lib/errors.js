// Normalized provider/agent error codes (backend llm/providers.py classify_error) -> translated message.
// The raw provider message stays available as detail.
const KNOWN = new Set([
  "missing_credentials", "missing_account", "auth", "forbidden", "terms", "payment", "quota", "rate_limit", "context_length", "no_tools",
  "model_not_found", "not_found", "bad_request", "too_large", "timeout", "unavailable", "overloaded", "server",
  "bad_gateway", "moderation", "disabled", "unknown_provider", "bad_model", "empty", "internal", "load_failed",
  "provider", "http", "request", "network", "unknown_kind", "plan_required", "no_checkpoint", "leftover_in_use", "model_down", "model_closed",
]);

// A service test's raw error (search engines, maps, image and photo services answer in English, with HTTP codes)
// -> one of the codes above (or svc_*), so the user reads it in the app's language; the raw text stays as detail.
const SERVICE_RULES = [
  // the browser could not reach this app at all (it was closed or restarting) - not the service: 2026-12-15 three video
  // tests read "service did not answer" while the services were RUNNING
  [/^(TypeError: )?(failed to fetch|networkerror when attempting to fetch resource\.?|load failed)$/i, "svc_app_down"],
  [/exceeded your current quota|quota|credit|billing|insufficient.?balance|limit reached|monthly limit/i, "quota"],
  [/\b429\b|rate.?limit|too many requests/i, "rate_limit"],
  [/blocked|bot check|captcha|anomaly|challenge/i, "svc_blocked"],
  [/account id is not set|account.?id.*(missing|not set)/i, "missing_account"],
  [/no key saved|key missing|not configured|missing api key|missing.*key/i, "missing_credentials"],
  [/\b401\b|unauthori[sz]ed|invalid.*(key|token)|api key not valid/i, "auth"],
  [/\b402\b|payment required/i, "payment"],
  [/\b410\b|deprecated|no longer (supported|available)|decommissioned/i, "svc_model_gone"],
  [/\b403\b|forbidden|permission denied|not enabled/i, "forbidden"],
  [/\b404\b|not found/i, "not_found"],
  [/\b5\d\d\b|bad gateway|service unavailable|internal server error/i, "server"],
  [/timed? ?out|timeout/i, "timeout"],
  [/connecterror|getaddrinfo|name or service|connection (refused|reset)|network/i, "unavailable"],
  [/no results|no photo|no picture|nothing found/i, "svc_empty"],
];

// What a provider's own (English) message means, in the app's language: the specific cause behind a generic code
// ("high demand" behind 503, a per-minute limit behind 429...). The raw text stays under "technical detail".
const PROVIDER_HINTS = [
  [/not found for account/i, "err_model_closed"],
  // the app's own messages first (2026-12-22: a provider's cut read "check your connection")
  [/stream was closed by the provider mid-answer/i, "hint_stream_closed"],
  [/provider stopped for \d+ s in the middle|sent nothing for \d+ s while|ends a request after about \d+ s/i, "hint_provider_stall"],
  [/no answer from the model for \d+ s/i, "hint_no_answer"],
  [/sent only blank lines/i, "hint_blank_stream"],
  [/answers a new request with a server error/i, "hint_server_new"],
  [/unreachable - a new request does not get through/i, "hint_unreachable"],
  [/word salad|kept writing one|repeated the same block|without an action; continuing|same reasoning as an earlier turn|repetition in reasoning|one call grew past/i, "hint_looping"],
  [/free memory is critically low/i, "hint_memory_low"],
  [/model declined this request/i, "hint_refused"],
  [/user moved the task to a faster model/i, "hint_user_switch"],
  [/handoff declined|handoff was not approved/i, "hint_handoff_declined"],
  [/DEGRADED function|function cannot be invoked/i, "err_model_down"],
  [/high demand|currently experiencing|spikes in demand|temporarily overloaded|server is busy|overloaded_error/i, "hint_high_demand"],
  [/per.?minute|requests per min|rpm|tokens per min|tpm|too many requests|rate.?limit/i, "hint_rate_minute"],
  [/per.?day|daily|requests per day|rpd|free tier.*(limit|quota)|exceeded your current quota|RESOURCE_EXHAUSTED/i, "hint_quota_daily"],
  [/free GPU quota|ZeroGPU|gpu quota/i, "hint_gpu_quota"],
  [/insufficient.?balance|payment required|credit|billing/i, "hint_payment"],
  [/not found for API version|is not supported for (generateContent|predict)|model .*not found|no such model/i, "hint_model_missing"],
  [/no longer available|deprecated|retired/i, "hint_model_retired"],
  [/timed? ?out|timeout|deadline/i, "hint_timeout"],
  // the provider's own content filter is down for a moment: nothing was blocked
  [/(safety|moderation|content).{0,60}(temporarily|unavailable|try again)/i, "hint_high_demand"],
  [/safety|blocked|moderation|content policy/i, "hint_safety"],
  [/api key not valid|invalid api key|unauthori[sz]ed|permission denied/i, "hint_auth"],
];
export function providerHint(t, message) {
  const hit = PROVIDER_HINTS.find(([re]) => re.test(String(message || "")));
  return hit ? t(hit[1]) : "";
}

export function serviceError(t, message) {
  const raw = String(message || "");
  const hit = SERVICE_RULES.find(([re]) => re.test(raw));
  const code = hit ? hit[1] : "";
  const title = !code ? t("service_test_failed") : code.startsWith("svc_") ? t(code) : t(`err_${code}`);
  return { code, title, detail: raw };
}

// SQLite's own words about a refused change.
const SQLITE_RULES = [
  [/UNIQUE constraint failed/i, "sqle_unique"],
  [/NOT NULL constraint failed/i, "sqle_notnull"],
  [/FOREIGN KEY constraint failed/i, "sqle_fk"],
  [/database is locked|database table is locked/i, "sqle_locked"],
  [/Cannot add a NOT NULL column/i, "sqle_need_default"],
  [/after drop column|cannot drop|error in (view|index|trigger|table)/i, "sqle_in_use"],
  [/already exists|duplicate column name|already another table/i, "sqle_exists"],
  [/no such (table|column|index)/i, "sqle_missing"],
  [/syntax error|incomplete input|unrecognized token/i, "sqle_syntax"],
];
export function sqliteError(t, e) {
  const raw = String(e?.detail || e?.message || e || "");
  const hit = SQLITE_RULES.find(([re]) => re.test(raw));
  return { text: hit ? t(hit[1]) : e?.message || raw, raw: hit || e?.code === "sqlite_error" ? raw : "" };
}

// Notification channels answer from the backend in English (notifier.NotifyError): the user reads them in the
// app's language; the raw text stays as detail.
const NOTIFY_RULES = [
  [/no device has turned on push/i, "nt_err_no_push_device"],
  [/subscriptions have expired/i, "nt_err_push_expired"],
  [/not a push subscription/i, "nt_err_push_bad"],
  [/discord webhook url/i, "nt_err_discord_url"],
  [/^discord \d+/i, "nt_err_discord"],
  [/telegram bot token/i, "nt_err_telegram_setup"],
  [/save the bot token first/i, "nt_err_telegram_token"],
  [/^telegram:/i, "nt_err_telegram"],
  [/choose an sms provider/i, "nt_err_sms_provider"],
  [/phone number to send/i, "nt_err_sms_phone"],
  [/infobip base url/i, "nt_err_infobip_url"],
  [/save the .* credentials/i, "nt_err_sms_creds"],
  [/osascript is missing|notify-send is missing/i, "nt_err_desktop_missing"],
  [/toast failed/i, "nt_err_toast"],
];
export function notifyError(t, message) {
  const raw = String(message || "");
  const hit = NOTIFY_RULES.find(([re]) => re.test(raw));
  return hit ? t(hit[1]) : raw;
}

// What a raw error means, for every notice and card: { text: one sentence in the app's language, raw: the words of the
// service or the system, shown only on request }. A text that is already for people (the app's own) stays as it is.
// "HTTP 404: Function '8c55…': Not found for account" told the user nothing (2026-12-24).
const TECHNICAL = /\bHTTP \d{3}\b|\b[A-Z]\w*(Error|Exception)\b|Traceback|\berrno\b|WinError|[{}]|https?:\/\/|status code|\bat line \d+/;
export function explain(t, message, code) {
  const raw = String(message || "").trim();
  if (code && KNOWN.has(code)) return { text: t(`err_${code}`), raw };
  if (!raw) return { text: "", raw: "" };
  const hint = providerHint(t, raw);
  if (hint) return { text: hint, raw };
  const own = notifyError(t, raw);
  if (own !== raw) return { text: own, raw };
  if (!TECHNICAL.test(raw)) return { text: raw, raw: "" };
  const s = serviceError(t, raw);
  return { text: s.code ? s.title : t("err_unclear"), raw };
}

export function errorText(t, code, message) {
  const title = KNOWN.has(code) ? t(`err_${code}`) : t("err_generic");
  return { title, detail: message || "" };
}

// The app's own action record ("[Tool actions in this turn ...]") that a model sometimes copies into its text: the
// whole line goes (its JSON has brackets of its own, so "up to the first ]" left the rest visible).
export const ACTION_ECHO = /[ \t]*\[Tool actions in this turn[^\n]*\n?/g;
export const stripActionEcho = (s) => (s || "").replace(ACTION_ECHO, "").trim();

// A failed tool step's English output (written for the model) -> one line in the app's language above it.
const TOOL_RULES = [
  [/^Not run: the command is empty/i, "te_no_command"],
  [/^DENIED by user|The user declined this step/i, "te_declined"],
  [/^NOT ANSWERED/i, "te_unanswered"],
  [/Path escapes workspace|not a file in the working folder/i, "te_outside"],
  [/secrets\.json .*belong to the app|Protected app file/i, "te_protected"],
  [/this kills processes by name/i, "te_kills"],
  [/snippet was not found|No edit (given|found)|matches \d+ places|occurs \d+ times/i, "te_edit"],
  [/^Not saved: this edit would (?:break|write)|would be defined twice|generation loop/i, "te_would_break"],
  [/^Not written: .* already exists/i, "te_exists"],
  [/no change - the file already contains/i, "te_no_change"],
  [/Source version changed|File changed during edit/i, "te_changed"],
  [/is not on the page|No page is open|the page did not open/i, "te_page"],
  [/No usable photo found|photo services could not be searched/i, "te_photo"],
  [/image generation failed/i, "te_image"],
  [/^Give \d+-\d+ parts as|^Nobody here is called/im, "te_team"],
  [/^timeout$|timed out after/i, "te_timeout"],
  [/^not found:|no such (file|folder)|does not exist|cannot find path|ENOENT/im, "te_missing"],
  [/is not installed or not on PATH|not recognized as|command not found/i, "te_program"],
  [/port \d+ is already in use|EADDRINUSE/i, "te_port"],
  [/Same call as before|already ran this exact call/i, "te_repeat"],
  [/placeholders instead of real text/i, "te_placeholder"],
  [/is a binary format/i, "te_binary"],
  [/MCP .* needs |Missing required argument/i, "te_args"],
  [/too large for fetch_url|too large to read/i, "te_too_large"],
  [/answered a web page .* not the/i, "te_not_file"],
  [/download stopped/i, "te_blocked"],
  [/download failed|HTTP [45]\d\d/i, "te_download"],
  [/DENIED|not available for this request|switched off for this task|tools are paused/i, "te_blocked"],
  [/exit_code=-?[1-9]\d*|state=failed|Traceback|Error:/i, "te_command"],
];

export function toolErrorLine(t, detail) {
  const hit = TOOL_RULES.find(([re]) => re.test(String(detail || "")));
  return hit ? t(hit[1]) : "";
}
