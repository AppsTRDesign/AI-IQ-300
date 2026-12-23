import { useT } from "../lib/store";

export const gradeCls = (g) => (g >= 75 ? "text-ok" : g >= 50 ? "text-warn" : "text-danger");

// What a model is good at: its grade in each kind of work it has done, the best first (the team picks members by it).
export function KindGrades({ kinds, max = 6 }) {
  const t = useT();
  const rows = Object.entries(kinds || {}).filter(([k, v]) => k !== "other" && v.tasks && v.grade != null).sort((a, b) => b[1].grade - a[1].grade || b[1].tasks - a[1].tasks).slice(0, max);
  if (!rows.length) return null;
  return (
    <div className="mt-1 flex flex-wrap gap-1">
      {rows.map(([k, v]) => (
        <span key={k} title={t("ms_kinds_hint", { kind: t(`kind_${k}`), g: v.grade, n: v.tasks })} className="rounded-md bg-hover px-1.5 py-px text-[10.5px] text-muted">
          {t(`kind_${k}`)} <b className={`font-semibold tabular-nums ${gradeCls(v.grade)}`}>{v.grade}</b></span>))}
    </div>
  );
}
