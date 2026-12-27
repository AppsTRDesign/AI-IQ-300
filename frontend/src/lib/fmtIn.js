// How long until a moment, and when that is: "in 2 h 5 min (14:30)"
export function fmtIn(t, ts, now, key = "quota_in") {
  if (!ts) return "";
  const s = Math.max(0, ts - now);
  const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.max(1, Math.round((s % 3600) / 60));
  const rel = d ? `${d} ${t("unit_d")} ${h} ${t("unit_h")}` : h ? `${h} ${t("unit_h")} ${m} ${t("unit_min")}` : `${m} ${t("unit_min")}`;
  const at = new Date(ts * 1000).toLocaleString(document.documentElement.lang || [], d ? { weekday: "short", hour: "2-digit", minute: "2-digit" } : { hour: "2-digit", minute: "2-digit" });
  return t(key, { rel, at });
}

// Why a model is not asked now, and until when. Only a time the service itself named is a renewal; a pause of the app's own is
// "tried again in", and what no hour opens (closed to the account, a paid plan, a wrong key) gets no time at all
const NO_TIME = ["model_closed", "plan_required", "auth", "payment"];
export const coolText = (t, c, now) => t(`cd_${c.code}`) + (NO_TIME.includes(c.code) && !c.told ? "" : ` · ${fmtIn(t, c.until, now, c.told ? "quota_in" : "quota_again")}`);
