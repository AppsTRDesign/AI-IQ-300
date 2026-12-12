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

# Runs 1 and 2 (same 12 tasks, AI IQ 300 1.0.1 before the FINDINGS fixes) predate runs/: their raw results were
# deleted before run 3, so only the summaries the reports gave at the time are kept here.
EARLIER = {
    "en": ["## Earlier runs (summary only, raw data not kept)", "",
           "Runs 1 and 2 used the same 12 tasks and both Nemotron models, before the fixes in FINDINGS.md. Their "
           "results folders were deleted before run 3, so there is no report or raw data to keep; these are the "
           "mean scores their reports gave. Run 2 is described in detail in [FINDINGS.md](../FINDINGS.md).", "",
           "| Run | Date | Mean score |", "|---|---|---|",
           "| Run 1 | 2026-12-09 | nemotron-3-ultra-550b-a55b: AI IQ 300 90.0, Cline 85.8<br>"
           "nemotron-3.5-super-vl-120b-a12b: AI IQ 300 78.5, Cline 95.0 |",
           "| Run 2 | 2026-12-10 | nemotron-3-ultra-550b-a55b: AI IQ 300 96.2, Cline 87.6<br>"
           "nemotron-3.5-super-vl-120b-a12b: AI IQ 300 88.8, Cline 93.4 |"],
    "tr": ["## Önceki koşular (yalnız özet, ham veri saklanmadı)", "",
           "1. ve 2. koşular aynı 12 görevle ve iki Nemotron modeliyle, FINDINGS.tr.md'deki onarımlardan önce yapıldı. "
           "Sonuç klasörleri 3. koşudan önce silindiği için saklanacak rapor ya da ham veri yok; bunlar raporlarının "
           "verdiği ortalama puanlar. 2. koşu [FINDINGS.tr.md](../FINDINGS.tr.md) içinde ayrıntılı anlatılıyor.", "",
           "| Koşu | Tarih | Ortalama puan |", "|---|---|---|",
           "| 1. koşu | 2026-12-09 | nemotron-3-ultra-550b-a55b: AI IQ 300 90,0, Cline 85,8<br>"
           "nemotron-3.5-super-vl-120b-a12b: AI IQ 300 78,5, Cline 95,0 |",
           "| 2. koşu | 2026-12-10 | nemotron-3-ultra-550b-a55b: AI IQ 300 96,2, Cline 87,6<br>"
           "nemotron-3.5-super-vl-120b-a12b: AI IQ 300 88,8, Cline 93,4 |"],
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
            code = m.get("code") or {}
            agents = ", ".join(f"{label(a)} {v}" + (f" (`{code[a]}`)" if a in code else "")
                               for a, v in (m.get("agents") or {}).items()) or "?"
            models = ", ".join(x.rsplit("/", 1)[-1] for x in m.get("models") or []) or "?"
            report = (f"[{'report' if lang == 'en' else 'rapor'}]({d.name}/report/"
                      f"{'REPORT.md' if lang == 'en' else 'REPORT.tr.md'})") if (d / "report").is_dir() else "-"
            # H3: a run without an end time stopped (or still runs): never shown as a finished one
            done = "" if m.get("finished") else (" (yarım)" if lang == "tr" else " (incomplete)")
            rows.append(f"| {d.name}{done} | {m.get('started', '?')} | {agents} | {models} | {len(m.get('tasks') or [])} "
                        f"| {n} | {'<br>'.join(scores) or '-'} | {report} |")
            if note := (m.get("note_" + lang) or m.get("note")):
                notes.append(f"- **{d.name}:** {note}")
        if notes:
            rows += ["", f"## {t['note']}", ""] + notes
        rows += [""] + EARLIER[lang]
        (RUNS / ("INDEX.md" if lang == "en" else "INDEX.tr.md")).write_text("\n".join(rows) + "\n", encoding="utf-8")
