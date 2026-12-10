r"""Benchmark runs, each in its own folder: runs/<id>/results, runs/<id>/report and runs/<id>/run.json.

A new run never writes into an earlier one, so every run's numbers can be published on their own (other models,
other agents such as a future opencode adapter, other task sets). runs/INDEX.md and INDEX.tr.md list them all.

    run id: YYYY-MM-DD_HHMM, with an optional label (2026-12-10_2215_after-fixes)
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

BENCH = Path(__file__).resolve().parent
RUNS = BENCH / "runs"


def new_id(label: str = "") -> str:
    rid = time.strftime("%Y-%m-%d_%H%M")
    label = re.sub(r"[^\w.-]+", "-", label.strip()).strip("-")[:40]
    return f"{rid}_{label}" if label else rid


def run_dir(rid: str) -> Path:
    if not re.fullmatch(r"[\w.-]+", rid or ""):
        raise SystemExit(f"bad run id: {rid!r}")
    return RUNS / rid


def all_runs() -> list[Path]:
    """Run folders, oldest first (by the id, which starts with the date)."""
    return sorted(p for p in RUNS.glob("*") if p.is_dir() and (p / "results").is_dir()) if RUNS.is_dir() else []


def latest() -> Path | None:
    runs = all_runs()
    return runs[-1] if runs else None


def meta(d: Path) -> dict:
    try:
        return json.loads((d / "run.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_meta(d: Path, **fields) -> dict:
    """Merge fields into runs/<id>/run.json (no key, no secret: agents, versions, models, tasks, dates)."""
    m = {**meta(d), **fields}
    d.mkdir(parents=True, exist_ok=True)
    (d / "run.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    return m


TEXT = {
    "en": {"title": "Benchmark runs", "other": "INDEX.tr.md", "other_name": "Türkçe",
           "intro": "Every run has its own folder; a new run never changes an earlier one. Newest first.",
           "cols": ["Run", "Date", "Agents", "Models", "Tasks", "Runs", "Mean score", "Report"],
           "note": "Notes"},
    "tr": {"title": "Benchmark koşuları", "other": "INDEX.md", "other_name": "English",
           "intro": "Her koşunun kendi klasörü var; yeni bir koşu öncekileri değiştirmez. En yenisi üstte.",
           "cols": ["Koşu", "Tarih", "Ajanlar", "Modeller", "Görev", "Çalıştırma", "Ortalama puan", "Rapor"],
           "note": "Notlar"},
}


def write_index() -> None:
    """runs/INDEX.md and runs/INDEX.tr.md: one row per run, from run.json and report/summary.json."""
    from score import label
    for lang, t in TEXT.items():
        rows = [f"# {t['title']}", "", f"[{t['other_name']}]({t['other']})", "", t["intro"], "",
                "| " + " | ".join(t["cols"]) + " |", "|" + "---|" * len(t["cols"])]
        notes = []
        for d in reversed(all_runs()):
            m = meta(d)
            try:
                summ = json.loads((d / "report" / "summary.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                summ = {}
            scores = []
            for model, per in summ.items():
                if isinstance(per, dict):
                    short = model.rsplit("/", 1)[-1]
                    scores.append(short + ": " + ", ".join(f"{label(a)} {v['score']:.1f}" for a, v in per.items()
                                                           if isinstance(v, dict) and "score" in v))
            n = sum(1 for _ in (d / "results").glob("*/*/*/*__r*.json"))
            agents = ", ".join(f"{label(a)} {v}" for a, v in (m.get("agents") or {}).items()) or "?"
            models = ", ".join(x.rsplit("/", 1)[-1] for x in m.get("models") or []) or "?"
            report = (f"[{'report' if lang == 'en' else 'rapor'}]({d.name}/report/"
                      f"{'REPORT.md' if lang == 'en' else 'REPORT.tr.md'})") if (d / "report").is_dir() else "-"
            rows.append(f"| {d.name} | {m.get('started', '?')} | {agents} | {models} | {len(m.get('tasks') or [])} "
                        f"| {n} | {'<br>'.join(scores) or '-'} | {report} |")
            if note := (m.get("note_" + lang) or m.get("note")):
                notes.append(f"- **{d.name}:** {note}")
        if notes:
            rows += ["", f"## {t['note']}", ""] + notes
        (RUNS / ("INDEX.md" if lang == "en" else "INDEX.tr.md")).write_text("\n".join(rows) + "\n", encoding="utf-8")
