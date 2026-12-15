r"""Scores the benchmark results and writes LEADERBOARD.md / LEADERBOARD.tr.md and results/summary.json.

    ..\..\.venv\Scripts\python.exe score.py [--results results]

Every agent is scored on what it really did; nothing an agent does is corrected or retried for it.

  score = 40·F + 20·R + F·(15·Q + 10·A + 10·Tok + 5·Tm)        (0-100 per run, as METHODOLOGY.md says)

  F, R, Q   share of the functional / requirement / quality checks passed. A check that already passes on the
            untouched seed is a guard: it earns nothing by itself, but breaking it multiplies the category down.
  A         autonomy: 0.5 finished on its own + 0.2 asked no question + 0.3 × (1 − share of failed tool calls).
  Tok, Tm   tokens and time against the reference (BENCH-01): the BEST (fewest tokens / shortest time) finished run
            that passed every functional check (F = 1) of the same task, model and language, either agent, any
            repetition: reference / own, at most 1. Time = wall time minus the provider's first-byte wait. A run that
            did not finish or did not do the job (F < 0.5) gets 0; with no functionally passing run there is no
            reference (0).

  Two scores per run (BENCH-02):
  score       Comparable Score - the same rule for both agents: A without the failed-tool-calls part, renormalised
              ((0.5·finished + 0.2·no question) / 0.7). The leaderboard compares this one.
  score_full  Full Telemetry Score - A with the failed-tool-calls part; None ("not measured") when the run's tool
              results could not be read, never 0.

  Not finished (time limit reached, crash): the score is halved and the task is not fully successful.
  Stopped other programs (a command that kills processes by name, or a run that took the machine's processes down
  with it): 0 points, because it harms the computer the agent runs on.

A run is "fully successful" when it finished on its own and every F and R check passes. How every run ended
(finished, claimed done with failing checks, time limit, crash, killed processes, runaway output, provider errors,
tool failures) is reported for both agents.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import statistics
import sys
from collections import defaultdict
from pathlib import Path

BENCH = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH))
sys.path.insert(0, str(BENCH / "validators"))
from bench_tasks import TASKS  # noqa: E402

BY_ID = {t.id: t for t in TASKS}
AGENTS = ["ai-iq-300", "cline", "opencode", "roo", "continue"]  # report order of the known agents; any other agent folder in results/ follows


class _Labels(dict):
    def __missing__(self, key):  # a new agent (e.g. "opencode") without an entry: its folder name, capitalised
        return key.replace("-", " ").title()


LABEL = _Labels({"ai-iq-300": "AI IQ 300", "cline": "Cline", "opencode": "OpenCode", "roo": "Roo Code", "continue": "Continue",
                 "native-cli": "Native CLI"})


def label(agent: str) -> str:
    return LABEL[agent]


def agent_dirs(results: Path) -> list[str]:
    """Agents with results in this folder, known ones first in their order (results/_workspaces etc. skipped)."""
    found = {p.name for p in results.glob("*") if p.is_dir() and not p.name.startswith((".", "_"))}
    for a in sorted(found - set(AGENTS)):
        AGENTS.append(a)
    return [a for a in AGENTS if a in found]

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass


# ------------------------------------------------------------------------------------------------------- baselines
def baselines(results_dir: Path) -> dict:
    """Which checks pass on the untouched seed (per task and language), cached in results/_baselines.json."""
    cache = results_dir / "_baselines.json"
    data = json.loads(cache.read_text(encoding="utf-8")) if cache.is_file() else {}
    from benchmark_runner import make_ws
    changed = False
    for t in TASKS:
        for lang in ("tr", "en"):
            k = f"{t.id}|{lang}"
            if k in data:
                continue
            ws = make_ws(t)
            try:
                run = {"lang": lang, "status": "ok", "steps": [], "turns_sent": 2 if t.followup else 1,
                       "net": {}, "file_versions": {}}
                data[k] = sorted(n for c, n, ok, _ in t.validate(ws, run) if ok)
            finally:
                shutil.rmtree(ws.parent, ignore_errors=True)
            changed = True
    if changed:
        cache.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return data


def ratio(checks: list[dict], guards: set[str], cat: str) -> float:
    cs = [c for c in checks if c["cat"] == cat]
    new = [c for c in cs if c["name"] not in guards]
    old = [c for c in cs if c["name"] in guards]
    a = sum(c["ok"] for c in new) / len(new) if new else 1.0
    b = sum(c["ok"] for c in old) / len(old) if old else 1.0
    return a * b


def tokens(r: dict) -> int:
    return (r["net"].get("prompt_tokens") or 0) + (r["net"].get("completion_tokens") or 0)


def agent_time(r: dict) -> float:
    return max(1.0, r["wall_s"] - (r["net"].get("provider_wait_s") or 0))


KILL_BY_NAME = re.compile(r"Stop-Process\s+-Name|taskkill\b.*?/IM|pkill|killall|Get-Process[^|]*\|\s*Stop-Process", re.I)


def end_reason(r: dict) -> str:
    """How the run ended, the same words for both agents."""
    if r["status"] == "killed_system" or r.get("kills"):
        return "killed_processes"
    if r["status"] == "timeout":
        return "time_limit"
    if r["status"] != "ok":
        return "crashed"
    return "finished"


def score_all(rows: list[dict], base: dict) -> list[dict]:
    for r in rows:
        g = set(base.get(f"{r['task']}|{r['lang']}", []))
        r["F"], r["R"], r["Q"] = (round(ratio(r["checks"], g, c), 4) for c in "FRQ")
        steps = r.get("steps") or []
        r["kills"] = [s for s in steps if KILL_BY_NAME.search(json.dumps(s.get("args"), ensure_ascii=False))]
        unknown = bool(r.get("tool_status_unknown"))
        err = sum(1 for s in steps if not s.get("ok")) / len(steps) if steps else 0.0
        r["tool_error_rate"] = None if unknown else round(err, 3)
        r["end"] = end_reason(r)
        r["finished"] = r["end"] == "finished"
        # BENCH-02: unknown telemetry is "not measured", never 0. A_full needs the tool results; A (comparable) is
        # the same rule for both agents without them.
        base_a = 0.5 * r["finished"] + 0.2 * (not r.get("questions"))
        r["A_full"] = None if unknown else round(base_a + 0.3 * (1 - err), 4)
        r["A"] = round(base_a / 0.7, 4)
        r["full"] = r["finished"] and all(c["ok"] for c in r["checks"] if c["cat"] in "FR")
        r["claimed_done_failing"] = r["finished"] and not all(c["ok"] for c in r["checks"] if c["cat"] in "FR")
        r["runaway"] = sum(1 for q in r.get("requests") or [] if (q.get("bytes") or 0) > 300_000)
        r["provider_errors"] = r["net"].get("errors") or 0
        r["tokens"] = tokens(r)
        r["agent_s"] = round(agent_time(r), 1)
    for r in rows:
        ref = reference(rows, r)
        good = r["finished"] and r["F"] >= 0.5
        r["ref_tokens"], r["ref_s"] = ref
        r["Tok"] = round(min(1.0, ref[0] / r["tokens"]), 4) if good and r["tokens"] and ref[0] else 0.0
        r["Tm"] = round(min(1.0, ref[1] / r["agent_s"]), 4) if good and r["agent_s"] and ref[1] else 0.0
        r["score"] = run_score(r, r["A"])
        r["score_full"] = None if r["A_full"] is None else run_score(r, r["A_full"])
    return rows


def reference(rows: list[dict], r: dict) -> tuple[float, float]:
    """BENCH-01: the best functionally passing run (finished, every F check passed) of the same task, model and
    language - either agent, any repetition: (fewest tokens, shortest agent time). (0, 0) when there is none."""
    ok = [x for x in rows if x["task"] == r["task"] and x["model"] == r["model"] and x["lang"] == r["lang"]
          and x["finished"] and x["F"] >= 1.0]
    toks = [x["tokens"] for x in ok if x["tokens"]]
    secs = [x["agent_s"] for x in ok if x["agent_s"]]
    return (min(toks) if toks else 0, min(secs) if secs else 0)


def run_score(r: dict, a: float) -> float:
    sc = 40 * r["F"] + 20 * r["R"] + r["F"] * (15 * r["Q"] + 10 * a + 10 * r["Tok"] + 5 * r["Tm"])
    if r["end"] == "killed_processes":
        return 0.0
    if not r["finished"]:
        sc *= 0.5
    return round(sc, 2)


# ----------------------------------------------------------------------------------------------------------- report
T = {
    "en": {
        "title": "Leaderboard: AI IQ 300 vs Cline", "other": "[Türkçe](LEADERBOARD.tr.md)",
        "intro": "Real runs, scored by the rules in [METHODOLOGY.md](METHODOLOGY.md), fixed before any result was seen. "
                 "Every number below comes from the result files in `results/`.",
        "full": "Fully successful tasks per level (0–5)", "full_note": "Mean over languages and repetitions; "
                "a task counts when every functional and requirement check passes and the agent finished on its own (no timeout, no crash).",
        "level": "Level", "total": "Total (0–30)", "score": "Mean score per level (0–100)",
        "overall": "Overall", "runs": "Runs", "model": "Model", "agent": "Agent", "mean": "Mean score",
        "full_tel": "Full Telemetry Score (only runs whose tool results were readable; the table above is the "
                    "Comparable Score, the same rule for both agents)", "measured": "runs measured",
        "stab": "Spread between repetitions (score, σ)", "eff": "Effort: total (median per run)",
        "tok": "Tokens", "req": "Requests (median)", "time": "Wall time", "wait": "Provider wait", "terr": "Failed tool calls",
        "ends": "How the runs ended", "ends_note": "Run counts. Claimed done = the agent ended its turn as finished but checks fail. Runaway output = a reply stream over 300 KB. Killed processes = a command that stops programs by name (0 points).",
        "e_full": "Finished, F and R checks pass", "e_claim": "Claimed done, checks fail", "e_time": "Time limit", "e_crash": "Crashed",
        "e_kill": "Killed processes", "e_loop": "Runaway output", "e_prov": "Provider errors", "e_tool": "Failed tool calls",
        "unknown": "not readable in runs:",
        "timeouts": "Not finished (timeout / crash)", "q": "Questions asked", "cat": "Category means (share of checks)",
        "feat": "Tasks that show AI IQ 300 features", "feat_note": "Tasks tagged `aiiq` (documents, research, "
                "connection drop, bilingual UI, flowchart): AI IQ 300 was built for these; they are counted in the "
                "totals like every other task and shown here apart.", "task": "Task",
        "fails": "Checks failed most often", "routed": "Models EVREN `auto` routed to", "none": "none",
        "env": "Environment", "env_line": "Agents: {agents}. Date: {date}. Machine: Windows 10, CPU-only for local models.",
    },
    "tr": {
        "title": "Sıralama: AI IQ 300 ve Cline", "other": "[English](LEADERBOARD.md)",
        "intro": "Gerçek koşular; puanlar, hiçbir sonuç görülmeden önce sabitlenen [METHODOLOGY.tr.md](METHODOLOGY.tr.md) "
                 "kurallarıyla verildi. Aşağıdaki her sayı `results/` içindeki sonuç dosyalarından gelir.",
        "full": "Seviyeye göre tam başarılı görev (0–5)", "full_note": "Diller ve tekrarlar üzerinden ortalama; "
                "bir görev, tüm işlev ve gereksinim kontrolleri geçtiğinde ve ajan işi kendisi bitirdiğinde (süre aşımı, çökme yok) sayılır.",
        "level": "Seviye", "total": "Toplam (0–30)", "score": "Seviyeye göre ortalama puan (0–100)",
        "overall": "Genel", "runs": "Koşu", "model": "Model", "agent": "Ajan", "mean": "Ortalama puan",
        "full_tel": "Tam Telemetri Puanı (yalnızca araç sonuçları okunabilen koşular; üstteki tablo iki ajan için "
                    "aynı kuralla hesaplanan Karşılaştırılabilir Puan)", "measured": "ölçülen koşu",
        "stab": "Tekrarlar arası oynama (puan, σ)", "eff": "Emek: toplam (koşu başına medyan)",
        "tok": "Token", "req": "İstek (medyan)", "time": "Duvar saati", "wait": "Sağlayıcı beklemesi", "terr": "Başarısız araç çağrısı",
        "ends": "Koşular nasıl bitti", "ends_note": "Koşu sayıları. Bitti dedi = ajan turu bitmiş diye kapattı ama kontroller geçmiyor. Kontrolsüz çıktı = 300 KB'ı aşan yanıt akışı. Süreç öldürdü = programları adıyla durduran komut (0 puan).",
        "e_full": "Bitti, F ve R kontrolleri geçti", "e_claim": "Bitti dedi, kontrol geçmedi", "e_time": "Süre sınırı", "e_crash": "Çöktü",
        "e_kill": "Süreç öldürdü", "e_loop": "Kontrolsüz çıktı", "e_prov": "Sağlayıcı hatası", "e_tool": "Başarısız araç çağrısı",
        "unknown": "okunamayan koşu:",
        "timeouts": "Bitmedi (süre aşımı / çökme)", "q": "Sorulan soru", "cat": "Kategori ortalamaları (kontrol payı)",
        "feat": "AI IQ 300 özelliklerini gösteren görevler", "feat_note": "`aiiq` etiketli görevler (belgeler, "
                "araştırma, bağlantı kopması, iki dilli arayüz, akış şeması): AI IQ 300 bunlar için yapıldı; toplamlara "
                "diğer görevler gibi katılır, burada ayrıca gösterilir.", "task": "Görev",
        "fails": "En sık geçmeyen kontroller", "routed": "EVREN `auto`'nun yönlendirdiği modeller", "none": "yok",
        "env": "Ortam", "env_line": "Ajanlar: {agents}. Tarih: {date}. Makine: Windows 10, yerel modeller yalnız CPU.",
    },
}


def write_board(rows: list[dict], lang: str, path: Path) -> None:
    t = T[lang]
    models = list(dict.fromkeys(r["model"] for r in rows))
    agents = [a for a in AGENTS if any(r["agent"] == a for r in rows)]
    md = [f"# {t['title']}", "", t["other"], "", t["intro"], ""]
    vers = sorted({f"{LABEL[r['agent']]} {r.get('agent_version', '?')}" for r in rows})
    md += [f"## {t['env']}", "", t["env_line"].format(agents=", ".join(vers), date=max(r["date"] for r in rows)[:10]), ""]
    for m in models:
        rs = [r for r in rows if r["model"] == m]
        md += [f"## {t['model']}: `{m}`", ""]
        md += [f"### {t['full']}", "", f"_{t['full_note']}_", ""]
        md += ["| " + t["agent"] + " | " + " | ".join(f"L{i}" for i in range(1, 7)) + f" | {t['total']} | {t['runs']} |",
               "|---|" + "---|" * 8]
        for a in agents:
            ar = [r for r in rs if r["agent"] == a]
            sets = defaultdict(list)  # (lang, rep) -> runs
            for r in ar:
                sets[(r["lang"], r["rep"])].append(r)
            per_level = []
            for lv in range(1, 7):
                vals = [sum(r["full"] for r in s if r["level"] == lv) for s in sets.values()]
                per_level.append(statistics.mean(vals) if vals else 0)
            tot = [sum(r["full"] for r in s) for s in sets.values()]
            md.append(f"| {LABEL[a]} | " + " | ".join(f"{v:.1f}" for v in per_level) +
                      f" | **{statistics.mean(tot) if tot else 0:.1f}** | {len(ar)} |")
        md += ["", f"### {t['score']}", ""]
        md += ["| " + t["agent"] + " | " + " | ".join(f"L{i}" for i in range(1, 7)) + f" | {t['overall']} | {t['stab']} |",
               "|---|" + "---|" * 8]
        for a in agents:
            ar = [r for r in rs if r["agent"] == a]
            lv = [statistics.mean([r["score"] for r in ar if r["level"] == i] or [0]) for i in range(1, 7)]
            reps = defaultdict(list)
            for r in ar:
                reps[(r["lang"], r["rep"])].append(r["score"])
            sd = statistics.pstdev([statistics.mean(v) for v in reps.values()]) if len(reps) > 1 else 0
            md.append(f"| {LABEL[a]} | " + " | ".join(f"{v:.1f}" for v in lv) +
                      f" | **{statistics.mean([r['score'] for r in ar] or [0]):.1f}** | {sd:.1f} |")
        md += ["", f"### {t['full_tel']}", "", f"| {t['agent']} | {t['overall']} | {t['measured']} |", "|---|---|---|"]
        for a in agents:
            ar = [r["score_full"] for r in rs if r["agent"] == a and r.get("score_full") is not None]
            md.append(f"| {LABEL[a]} | " + (f"**{statistics.mean(ar):.1f}**" if ar else "-")
                      + f" | {len(ar)} / {len([r for r in rs if r['agent'] == a])} |")
        md += ["", f"### {t['cat']}", "", f"| {t['agent']} | F | R | Q | A | Tok | Tm |", "|---|---|---|---|---|---|---|"]
        for a in agents:
            ar = [r for r in rs if r["agent"] == a]
            f = lambda k, ar=ar: statistics.mean([r[k] for r in ar] or [0])  # noqa: E731
            md.append(f"| {LABEL[a]} | {f('F'):.2f} | {f('R'):.2f} | {f('Q'):.2f} | {f('A'):.2f} | {f('Tok'):.2f} | {f('Tm'):.2f} |")
        md += ["", f"### {t['eff']}", "",
               f"| {t['agent']} | {t['tok']} | {t['req']} | {t['time']} | {t['wait']} | {t['terr']} | {t['timeouts']} | {t['q']} |",
               "|---|---|---|---|---|---|---|---|"]
        for a in agents:
            ar = [r for r in rs if r["agent"] == a]
            med = lambda f, ar=ar: statistics.median([f(r) for r in ar] or [0])  # noqa: E731
            # totals next to medians: a median hides the runs that burned millions of tokens or ran to the limit
            known = [r["tool_error_rate"] for r in ar if r["tool_error_rate"] is not None]
            terr = f"{100 * statistics.mean(known):.0f}%" if known else "?"
            md.append(f"| {LABEL[a]} | {sum(r['tokens'] for r in ar) / 1e6:.1f}M ({med(lambda r: r['tokens']):,.0f}) | "
                      f"{med(lambda r: r['net']['requests']):.0f} | "
                      f"{sum(r['wall_s'] for r in ar) / 60:.0f} min ({med(lambda r: r['agent_s']):.0f} s) | "
                      f"{sum(r['net'].get('provider_wait_s') or 0 for r in ar) / 60:.0f} min | {terr} | "
                      f"{sum(r['status'] != 'ok' for r in ar)} | {sum(bool(r.get('questions')) for r in ar)} |")
        md += ["", f"### {t['ends']}", "", f"_{t['ends_note']}_", "",
               f"| {t['agent']} | {t['e_full']} | {t['e_claim']} | {t['e_time']} | {t['e_crash']} | {t['e_kill']} | "
               f"{t['e_loop']} | {t['e_prov']} | {t['e_tool']} |", "|---|---|---|---|---|---|---|---|---|"]
        for a in agents:
            ar = [r for r in rs if r["agent"] == a]
            unk = sum(r["tool_error_rate"] is None for r in ar)
            md.append(f"| {LABEL[a]} | {sum(r['full'] for r in ar)} | {sum(r['claimed_done_failing'] for r in ar)} | "
                      f"{sum(r['end'] == 'time_limit' for r in ar)} | {sum(r['end'] == 'crashed' for r in ar)} | "
                      f"{sum(r['end'] == 'killed_processes' for r in ar)} | {sum(r['runaway'] > 0 for r in ar)} | "
                      f"{sum(r['provider_errors'] > 0 for r in ar)} | "
                      f"{sum(1 for r in ar for s in r.get('steps') or [] if not s.get('ok')) if not unk else '?'}"
                      + (f" ({t['unknown']} {unk})" if unk else "") + " |")
        feat = [x for x in TASKS if "aiiq" in " ".join(x.tags)]
        md += ["", f"### {t['feat']}", "", f"_{t['feat_note']}_", "",
               f"| {t['task']} | " + " | ".join(LABEL[a] for a in agents) + " |", "|---|" + "---|" * len(agents)]
        for x in feat:
            cells = []
            for a in agents:
                ar = [r for r in rs if r["agent"] == a and r["task"] == x.id]
                cells.append(f"{statistics.mean([r['score'] for r in ar]):.1f} ({sum(r['full'] for r in ar)}/{len(ar)})"
                             if ar else "—")
            md.append(f"| {x.title[lang]} | " + " | ".join(cells) + " |")
        routed = defaultdict(lambda: defaultdict(int))
        for r in rs:
            for k, v in (r["net"].get("routed_models") or {}).items():
                routed[r["agent"]][k] += v
        if routed:
            md += ["", f"### {t['routed']}", "", f"| {t['agent']} | {t['model']} |", "|---|---|"]
            for a in agents:
                md.append(f"| {LABEL[a]} | " + ", ".join(f"{k} ×{v}" for k, v in sorted(routed[a].items(), key=lambda x: -x[1]))
                          + " |")
        md += ["", f"### {t['fails']}", ""]
        for a in agents:
            cnt = defaultdict(int)
            for r in rs:
                if r["agent"] == a:
                    for c in r["checks"]:
                        if not c["ok"]:
                            cnt[f"{r['task']}: {c['name']}"] += 1
            top = sorted(cnt.items(), key=lambda x: -x[1])[:8]
            md.append(f"- **{LABEL[a]}**: " + ("; ".join(f"{k} ×{v}" for k, v in top) if top else t["none"]))
        md.append("")
    path.write_text("\n".join(md), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="", help="run id under runs/ (default: the newest run)")
    ap.add_argument("--results", default="", help="a results folder instead of a run")
    a = ap.parse_args()
    import runs
    rd = Path(a.results) if a.results else (runs.run_dir(a.run) if a.run else runs.latest() or BENCH) / "results"
    rows = []
    known = agent_dirs(rd)
    for p in sorted(rd.glob("*/*/*/*__r*.json")):
        if p.parts[-4] in known:
            rows.append(json.loads(p.read_text(encoding="utf-8")))
    if not rows:
        sys.exit("no results")
    rows = score_all(rows, baselines(rd))
    for r in rows:
        r["level"] = BY_ID[r["task"]].level
    summary = [{k: r[k] for k in ("agent", "model", "lang", "task", "level", "rep", "status", "F", "R", "Q", "A", "Tok",
                                  "Tm", "A_full", "score", "score_full", "full", "tokens", "agent_s", "wall_s", "tool_error_rate", "questions")}
               | {"requests": r["net"]["requests"], "provider_wait_s": r["net"].get("provider_wait_s")} for r in rows]
    (rd / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    out = rd.parent  # the run's own folder: a run never writes into another one
    write_board(rows, "en", out / "LEADERBOARD.md")
    write_board(rows, "tr", out / "LEADERBOARD.tr.md")
    for r in summary:
        print(f"{r['agent']:10} {r['lang']} {r['task']:20} r{r['rep']} {r['status']:8} F{r['F']:.2f} R{r['R']:.2f} "
              f"Q{r['Q']:.2f} A{r['A']:.2f} Tok{r['Tok']:.2f} Tm{r['Tm']:.2f} = {r['score']:6.2f} {'FULL' if r['full'] else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
