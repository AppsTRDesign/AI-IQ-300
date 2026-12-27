// A number with its decimals as the app's language writes them: 82,35 in Turkish, 82.35 in English (always the digits 0-9).
const made = {};
export function dec(v, digits = 1) {
  const lang = document.documentElement.lang || "en", key = `${lang}|${digits}`;
  made[key] ||= new Intl.NumberFormat(`${lang}-u-nu-latn`, { minimumFractionDigits: digits, maximumFractionDigits: digits, useGrouping: false });
  return made[key].format(Number(v) || 0);
}
