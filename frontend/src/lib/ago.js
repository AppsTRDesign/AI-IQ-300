// "3 minutes ago" in the app's language; a date past a month
export function ago(ts, lang) {
  const s = Date.now() / 1000 - ts;
  const rtf = new Intl.RelativeTimeFormat(lang || "en", { numeric: "auto" });
  if (s < 60) return rtf.format(0, "second");
  if (s < 3600) return rtf.format(-Math.round(s / 60), "minute");
  if (s < 86400) return rtf.format(-Math.round(s / 3600), "hour");
  if (s < 86400 * 30) return rtf.format(-Math.round(s / 86400), "day");
  return new Date(ts * 1000).toLocaleDateString(lang || "en", { day: "numeric", month: "short", year: "numeric" });
}
