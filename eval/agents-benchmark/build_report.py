r"""The benchmark report: one HTML page and one Markdown file per language, with charts, built from results/.

    ..\..\.venv\Scripts\python.exe build_report.py [--results results] [--out report]

Writes report/report.html, report/report.tr.html, report/REPORT.md, report/REPORT.tr.md and report/charts/<lang>/*.jpg
(the Markdown files embed the JPG charts; the HTML pages carry the same charts inline as SVG with hover tooltips).
Every run is scored by score.py (unchanged rules, see METHODOLOGY.md); this file only measures and draws.
"""
from __future__ import annotations

import argparse
import html
import io
import json
import re
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import score  # noqa: E402

BENCH = Path(__file__).resolve().parent
AGENTS = score.AGENTS
NAME = score.LABEL
# Reference palette (dataviz skill), one fixed slot per agent in every chart: 1 blue AI IQ 300, 2 orange Cline,
# 3 aqua OpenCode, 4 yellow Roo Code, 5 magenta Continue (validated together: validate_palette.js, light).
COLOR = {"ai-iq-300": "#257de0", "cline": "#f47230", "opencode": "#00b894", "roo": "#f2a600", "continue": "#ee7fac"}
SLOTS = ["#00b894", "#f2a600", "#ee7fac"]  # slots 3-5 for an agent not named above, in fixed order, never cycled


def colors_for(agents: list[str]) -> None:
    """A colour per agent: the two known ones keep theirs; new agents take the next free slot in order."""
    # free = palette colours no agent OF THIS REPORT uses (2026-12-15: counting every known agent left no slot, so a
    # two-agent report with a new agent - native-cli - stopped with "more than 5 agents")
    used = {COLOR[a] for a in agents if a in COLOR}
    free = [c for c in [*SLOTS, COLOR["cline"]] if c not in used]
    for a in agents:
        if a not in COLOR:
            if not free:
                sys.exit(f"more than {len(SLOTS) + 2} agents in one report: split the report (no generated colours)")
            COLOR[a] = free.pop(0)
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
COMMAND_TOOLS = re.compile(r"command|^run$|^run_|bash|shell|terminal|powershell|exec", re.I)
ENDS = ["full", "claimed", "work_done", "time_limit", "crashed", "killed_processes"]

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

T = {
    "en": {
        "title": "Agent benchmark: AI IQ 300 vs Cline", "other": "Türkçe", "other_md": "REPORT.tr.md",
        "other_html": "report.tr.html",
        "intro": "Both agents got the same task at the same moment, with the same model, through the same measuring "
                 "proxy. Models ran one after another. Nothing an agent did was corrected or retried: the first attempt "
                 "is the result. Rules: METHODOLOGY.md.",
        "summary": "Summary", "model": "Model", "agent": "Agent", "level": "Level", "task": "Task",
        "score": "Mean score (0–100)", "success": "Fully successful", "success_rate": "Success rate",
        "failed": "Not successful", "tok_in": "Input tokens", "tok_out": "Output tokens", "tok_total": "Total tokens",
        "tok_s": "Output tokens / s", "tok_s_med": "Output tokens / s per request (median)", "time": "Time", "time_total": "Total time", "requests": "Requests",
        "tools": "Tool calls", "tools_failed": "Failed tool calls", "cmds_failed": "Commands with a non-zero exit",
        "breaking": "Task-breaking errors", "prov_err": "Provider errors (HTTP ≥ 400)", "limited": "Rate limited (402/429)",
        "questions": "Questions asked", "claimed": "Claimed done, checks fail", "ttft": "First token (median)",
        "tok_per_success": "Tokens per successful task", "pts_100k": "Points per 100K tokens",
        "pts_min": "Points per minute", "wins": "Task wins (higher score)", "ties": "ties", "checks": "Checks",
        "end": "Ended", "failed_checks": "Failed checks", "none": "none", "started": "Started",
        "first": "first", "second": "second", "key": "API key", "status": "Status",
        "e_full": "Finished, functional checks pass", "e_full_all": "Finished, all checks",
        "e_full_q": "Finished, functional checks pass; a quality check fails", "e_claimed": "Claimed done, checks fail", "e_time_limit": "Time limit",
        "e_crashed": "Crashed / error", "e_killed_processes": "Killed processes",
        "e_work_done": "Did not finish, but every F and R check passes", "full_q": "All checks pass (quality too)",
        "work_done": "Did not finish, work complete",
        "c_score_level": "Mean score per level", "c_success": "Fully successful tasks",
        "c_tokens": "Tokens used (all tasks)", "c_speed": "Output speed", "c_time": "Time per task",
        "c_task_score": "Score per task", "c_errors": "Errors", "c_ends": "How the runs ended",
        "u_score": "points", "u_tasks": "tasks", "u_tok": "tokens", "u_toks": "tokens/s", "u_min": "minutes",
        "u_count": "count", "u_runs": "runs",
        "per_task": "Every run", "details": "Run details", "env": "Environment", "metrics": "What is measured",
        "metrics_list": [
            "**Score (0–100)** = 40·F + 20·R + F·(15·Q + 10·A + 10·Tok + 5·Tm): F functional checks, R requirements, "
            "Q quality, A autonomy, Tok and Tm tokens and time against the best passing run of the same task. "
            "Not finished: halved. Killed other programs: 0.",
            "**Fully successful** = finished on its own and every functional and requirement check passed.",
            "**Task-breaking errors** = runs that did not finish: time limit, crash / agent error, killed processes.",
            "**Commands with a non-zero exit** = tool calls that ran a shell command and ended with an exit code other "
            "than 0, deliberate error-case tests included (a CLI that must refuse bad input exits 1 or 2); **failed tool "
            "calls** = all failed calls.",
            "**Output tokens / s** = output tokens ÷ the time the provider was streaming (overlaps counted once).",
            "**Output tokens / s per request (median)** = each request's output tokens ÷ its own streaming time, the median of all requests: one long runaway request cannot pull it down.",
            "**First token** = median wait from a request to the first byte of the answer (the provider's share).",
            "**Points per 100K tokens / per minute** = cost-efficiency: what each token and minute bought.",
            "**Claimed done, checks fail** = the agent ended as finished, but the validators say the job is not done.",
            "**All checks pass (quality too)** = every check passed, the quality checks (ruff, console errors) too.",
            "**Did not finish, work complete** = the run ended without finishing (provider error, time limit, crash), "
            "yet every functional and requirement check passes: the work was done, the ending was not.",
            "**—** in the failed tool call / command rows = not measured: the agent's CLI does not report whether a "
            "command failed (Roo Code gives no exit code), so no count is shown instead of a false 0. **≥N (k not "
            "measured)** = N failures in the measured runs, k runs not measured.",
        ],
        "env_line": "Agents: {agents}. Models: {models}. Language of the prompts: {langs}. Date: {date}.{keys}",
        "na": "—", "not_measured": "not measured",
        "keys_line": " Rate limits (402/429) per API key: {keys}.",
    },
    "tr": {
        "title": "Ajan karşılaştırması: AI IQ 300 ve Cline", "other": "English", "other_md": "REPORT.md",
        "other_html": "report.html",
        "intro": "İki ajan aynı görevi aynı anda, aynı modelle ve aynı ölçüm proxy'si üzerinden aldı. Modeller sırayla "
                 "koşturuldu. Hiçbir ajanın yaptığı düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. "
                 "Kurallar: METHODOLOGY.tr.md.",
        "summary": "Özet", "model": "Model", "agent": "Ajan", "level": "Seviye", "task": "Görev",
        "score": "Ortalama puan (0–100)", "success": "Tam başarılı", "success_rate": "Başarı oranı",
        "failed": "Başarısız", "tok_in": "Girdi token", "tok_out": "Çıktı token", "tok_total": "Toplam token",
        "tok_s": "Çıktı token / sn", "tok_s_med": "İstek başına çıktı token / sn (medyan)", "time": "Süre", "time_total": "Toplam süre", "requests": "İstek",
        "tools": "Araç çağrısı", "tools_failed": "Başarısız araç çağrısı", "cmds_failed": "Sıfır olmayan çıkışlı komut",
        "breaking": "Görevi bozan hata", "prov_err": "Sağlayıcı hatası (HTTP ≥ 400)", "limited": "Hız sınırı (402/429)",
        "questions": "Sorulan soru", "claimed": "Bitti dedi, kontrol geçmedi", "ttft": "İlk token (medyan)",
        "tok_per_success": "Başarılı görev başına token", "pts_100k": "100K token başına puan",
        "pts_min": "Dakika başına puan", "wins": "Görev galibiyeti (yüksek puan)", "ties": "berabere",
        "checks": "Kontrol", "end": "Bitiş", "failed_checks": "Geçmeyen kontroller", "none": "yok",
        "started": "Başlama", "first": "önce", "second": "sonra", "key": "API anahtarı", "status": "Durum",
        "e_full": "Bitti, işlev kontrolleri geçti", "e_full_all": "Bitti, tüm kontroller",
        "e_full_q": "Bitti, işlev kontrolleri geçti; bir kalite kontrolü geçmedi", "e_claimed": "Bitti dedi, kontrol geçmedi", "e_time_limit": "Süre sınırı",
        "e_crashed": "Çöktü / hata", "e_killed_processes": "Süreç öldürdü",
        "e_work_done": "Bitmedi, ama tüm F ve R kontrolleri geçti", "full_q": "Tüm kontroller geçti (kalite de)",
        "work_done": "Bitmedi, iş tam",
        "c_score_level": "Seviyeye göre ortalama puan", "c_success": "Tam başarılı görev",
        "c_tokens": "Kullanılan token (tüm görevler)", "c_speed": "Çıktı hızı", "c_time": "Görev başına süre",
        "c_task_score": "Görev başına puan", "c_errors": "Hatalar", "c_ends": "Koşular nasıl bitti",
        "u_score": "puan", "u_tasks": "görev", "u_tok": "token", "u_toks": "token/sn", "u_min": "dakika",
        "u_count": "adet", "u_runs": "koşu",
        "per_task": "Tüm koşular", "details": "Koşu ayrıntıları", "env": "Ortam", "metrics": "Neler ölçülüyor",
        "metrics_list": [
            "**Puan (0–100)** = 40·F + 20·R + F·(15·Q + 10·A + 10·Tok + 5·Tm): F işlev kontrolleri, R gereksinimler, "
            "Q kalite, A özerklik, Tok ve Tm aynı görevin en iyi geçen koşusuna göre token ve süre. "
            "Bitmeyen koşu: yarıya iner. Başka programları öldüren: 0.",
            "**Tam başarılı** = işi kendisi bitirdi ve tüm işlev ve gereksinim kontrolleri geçti.",
            "**Görevi bozan hata** = bitmeyen koşular: süre sınırı, çökme / ajan hatası, süreç öldürme.",
            "**Sıfır olmayan çıkışlı komut** = kabuk komutu çalıştırıp 0 dışında bir çıkış koduyla biten araç çağrıları; "
            "kasıtlı hata durumu testleri de dahil (kötü girdiyi reddetmesi gereken bir CLI 1 ya da 2 ile çıkar); "
            "**başarısız araç çağrısı** = tümü.",
            "**Çıktı token / sn** = çıktı token ÷ sağlayıcının yanıt akıttığı süre (çakışmalar bir kez sayılır).",
            "**İstek başına çıktı token / sn (medyan)** = her isteğin çıktı tokeni ÷ kendi akış süresi, tüm isteklerin medyanı: tek bir uzun, kontrolden çıkmış istek onu aşağı çekemez.",
            "**İlk token** = istekten yanıtın ilk baytına kadar bekleme medyanı (sağlayıcının payı).",
            "**100K token / dakika başına puan** = maliyet verimi: her token ve dakikanın ne getirdiği.",
            "**Bitti dedi, kontrol geçmedi** = ajan işi bitmiş diye kapattı, doğrulayıcılar iş bitmedi diyor.",
            "**Tüm kontroller geçti (kalite de)** = kalite kontrolleri (ruff, konsol hataları) dahil her kontrol geçti.",
            "**Bitmedi, iş tam** = koşu bitmeden kapandı (sağlayıcı hatası, süre sınırı, çökme), ama tüm işlev ve "
            "gereksinim kontrolleri geçiyor: iş yapıldı, kapanış yapılmadı.",
            "**—** başarısız araç çağrısı / komut satırlarında = ölçülmedi: ajanın CLI'si bir komutun kalıp kalmadığını "
            "bildirmiyor (Roo Code çıkış kodu vermiyor); sahte bir 0 yerine sayı gösterilmiyor. **≥N (k ölçülmedi)** = "
            "ölçülen koşularda N hata, k koşu ölçülmedi.",
        ],
        "env_line": "Ajanlar: {agents}. Modeller: {models}. Görev dili: {langs}. Tarih: {date}.{keys}",
        "na": "—", "not_measured": "ölçülmedi",
        "keys_line": " API anahtarı başına hız sınırı (402/429): {keys}.",
    },
}


# ------------------------------------------------------------------------------------------------------- measuring
def _union(iv: list[tuple[float, float]]) -> float:
    total, cur = 0.0, None
    for a, b in sorted(iv):
        if cur and a <= cur[1]:
            cur[1] = max(cur[1], b)
        else:
            if cur:
                total += cur[1] - cur[0]
            cur = [a, b]
    return total + (cur[1] - cur[0] if cur else 0.0)


def end_text(t: dict, r: dict) -> str:
    """How one run ended. "full" needs every functional (F) and requirement (R) check; a failed quality (Q)
    check does not stop it, so a full run with a failed check says so instead of "all checks"."""
    end = r["m"]["end2"]
    if end != "full":
        return t[f"e_{end}"]
    return t["e_full_q"] if any(not c["ok"] for c in r["checks"]) else t["e_full_all"]


def measure(r: dict) -> dict:
    recs = r.get("requests") or []
    steps = r.get("steps") or []
    net = r.get("net") or {}
    gen = _union([(q["first_byte"], q["end"]) for q in recs if q.get("first_byte") and q.get("end")])
    ttft = [q["first_byte"] - q["start"] for q in recs if q.get("first_byte")]
    failed = [s for s in steps if not s.get("ok")]
    fr_ok = all(c["ok"] for c in r["checks"] if c["cat"] in "FR")
    end = ("full" if r["full"] else "claimed" if r["claimed_done_failing"] else
           "work_done" if fr_ok and r["end"] in ("crashed", "time_limit") else r["end"])
    # X3: a command whose failure the agent does not report makes both counts "not measured", never a false 0
    unknown = any(s.get("status_unknown") for s in steps)
    return {
        "tok_in": net.get("prompt_tokens") or 0, "tok_out": net.get("completion_tokens") or 0,
        "cached": net.get("cached_tokens") or 0, "requests": net.get("requests") or 0,
        "gen_s": gen, "tok_s": (net.get("completion_tokens") or 0) / gen if gen > 0 else None,
        # each streamed request's own speed: the total above is pulled down by one long runaway request
        "req_rates": [q["completion_tokens"] / (q["end"] - q["first_byte"]) for q in recs
                      if q.get("completion_tokens") and q.get("first_byte") and q.get("end")
                      and q["end"] - q["first_byte"] > 0.05],
        "ttft": statistics.median(ttft) if ttft else None, "tools": len(steps),
        "tools_failed": None if unknown else len(failed),
        "cmds_failed": None if unknown else sum(1 for s in failed if COMMAND_TOOLS.search(str(s.get("tool") or ""))),
        "full_q": int(r["finished"] and all(c["ok"] for c in r["checks"])),
        "breaking": int(r["end"] != "finished"), "prov_err": net.get("errors") or 0,
        "limited": r.get("provider_limited") or 0, "end2": end,
        "failed_checks": [c["name"] for c in r["checks"] if not c["ok"]],
    }


def load(results: Path) -> list[dict]:
    known = score.agent_dirs(results)
    colors_for(known)
    rows = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(results.glob("*/*/*/*__r*.json"))
            if p.parts[-4] in known]
    if not rows:
        sys.exit(f"no results in {results}")
    rows = score.score_all(rows, score.baselines(results))
    for r in rows:
        r["level"] = score.BY_ID[r["task"]].level
        r["m"] = measure(r)
    return rows


def aggregate(rows: list[dict]) -> dict:
    n = len(rows)
    full = sum(r["full"] for r in rows)
    tok = sum(r["m"]["tok_in"] + r["m"]["tok_out"] for r in rows)
    gen = sum(r["m"]["gen_s"] for r in rows)
    out = sum(r["m"]["tok_out"] for r in rows)
    wall = sum(r["wall_s"] for r in rows)
    pts = sum(r["score"] for r in rows)
    ttft = [r["m"]["ttft"] for r in rows if r["m"]["ttft"] is not None]
    return {
        "runs": n, "score": pts / n if n else 0, "full": full, "failed": n - full, "rate": full / n if n else 0,
        "tok_in": sum(r["m"]["tok_in"] for r in rows), "tok_out": out, "tok": tok,
        "tok_s": out / gen if gen else None,
        "tok_s_med": statistics.median(rates) if (rates := [x for r in rows for x in r["m"]["req_rates"]]) else None,
        "wall": wall, "requests": sum(r["m"]["requests"] for r in rows),
        "tools": sum(r["m"]["tools"] for r in rows),
        "tools_failed": None if any(r["m"]["tools_failed"] is None for r in rows) else sum(r["m"]["tools_failed"] for r in rows),
        "cmds_failed": None if any(r["m"]["cmds_failed"] is None for r in rows) else sum(r["m"]["cmds_failed"] for r in rows),
        # M3-2 (FINDINGS3): one unmeasured run hid 61 measured failures; the measured part is kept for the table
        "unmeasured": sum(r["m"]["tools_failed"] is None for r in rows),
        "tools_failed_part": sum(r["m"]["tools_failed"] or 0 for r in rows),
        "cmds_failed_part": sum(r["m"]["cmds_failed"] or 0 for r in rows),
        "full_q": sum(r["m"]["full_q"] for r in rows), "work_done": sum(r["m"]["end2"] == "work_done" for r in rows),
        "breaking": sum(r["m"]["breaking"] for r in rows),
        "prov_err": sum(r["m"]["prov_err"] for r in rows), "limited": sum(r["m"]["limited"] for r in rows),
        "questions": sum(int(r.get("questions") or 0) for r in rows),
        "claimed": sum(r["claimed_done_failing"] for r in rows), "ttft": statistics.median(ttft) if ttft else None,
        "tok_per_success": tok / full if full else None, "pts_100k": pts / tok * 100_000 if tok else None,
        "pts_min": pts / (wall / 60) if wall else None,
        "ends": Counter(r["m"]["end2"] for r in rows),
    }


# ---------------------------------------------------------------------------------------------------------- format
def fnum(x, d: int = 0, na: str = "—") -> str:
    if x is None:
        return na
    if isinstance(x, float) and d:
        return f"{x:,.{d}f}"
    return f"{round(x):,}"


def fmin(s) -> str:
    return "—" if s is None else f"{s / 60:.1f} min" if s >= 60 else f"{s:.0f} s"


def short_model(m: str) -> str:
    mid = m.partition(":")[2] or m
    mid = mid.split("/")[-1]
    return {"nemotron-3-ultra-550b-a55b": "Nemotron 3 Ultra 550B",
            "nemotron-3.5-super-vl-120b-a12b": "Nemotron 3.5 Super 120B"}.get(mid, mid)


# ---------------------------------------------------------------------------------------------------------- charts
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.titlecolor": INK, "axes.titlesize": 11,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
                     "svg.fonttype": "none"})


class Chart:
    """One figure; bars get hover tooltips in the SVG (a <title> inside each bar's group)."""

    def __init__(self, ncols: int, title: str, sub: str, w: float = 10, h: float = 3.8, share: bool = True):
        # panels of the same measure share one scale, so two models are compared on the same axis
        self.fig, axes = plt.subplots(1, ncols, figsize=(w, h), squeeze=False, sharex=share, sharey=share)
        self.axes = list(axes[0])
        self.h = h
        self.fig.text(0.01, 1 - 0.3 / h, title, ha="left", va="center", fontsize=13, color=INK, fontweight="bold")
        self.fig.text(0.01, 1 - 0.55 / h, sub, ha="left", va="center", color=INK2, fontsize=9.5)
        self.tips: dict[str, str] = {}

    def bar(self, ax, x, h, width, color, tip, horizontal=False):
        b = (ax.barh(x, h, height=width, color=color, edgecolor="white", linewidth=2) if horizontal
             else ax.bar(x, h, width=width, color=color, edgecolor="white", linewidth=2))[0]
        gid = f"tip{len(self.tips)}"
        b.set_gid(gid)
        self.tips[gid] = tip
        return b

    def finish(self, legend_agents: list[str]) -> None:
        for ax in self.axes:
            ax.set_axisbelow(True)
            ax.tick_params(length=0)
        handles = [plt.Rectangle((0, 0), 1, 1, color=COLOR[a]) for a in legend_agents]
        self.fig.legend(handles, [NAME[a] for a in legend_agents], loc="upper right", ncol=len(legend_agents),
                        frameon=False, bbox_to_anchor=(0.995, 1 - 0.1 / self.h))
        self.fig.tight_layout(rect=(0, 0, 1, 1 - 0.75 / self.h))

    def save(self, jpg: Path) -> str:
        jpg.parent.mkdir(parents=True, exist_ok=True)
        self.fig.savefig(jpg, dpi=150, format="jpg", pil_kwargs={"quality": 90}, facecolor="white")
        buf = io.StringIO()
        self.fig.savefig(buf, format="svg", facecolor="white")
        plt.close(self.fig)
        svg = buf.getvalue()
        svg = svg[svg.index("<svg"):]
        for gid, tip in self.tips.items():
            svg = svg.replace(f'<g id="{gid}">', f'<g id="{gid}" class="mark"><title>{html.escape(tip)}</title>', 1)
        svg = re.sub(r'(<svg[^>]*?)\swidth="[^"]+"\sheight="[^"]+"', r'\1 width="100%"', svg, count=1)
        return svg


def grouped(ch: Chart, ax, cats: list[str], series: dict[str, list], fmt, unit: str, title: str, labels=True,
            horizontal=False):
    agents = [a for a in AGENTS if a in series]
    w = 0.8 / max(1, len(agents))
    for j, a in enumerate(agents):
        for i, v in enumerate(series[a]):
            pos = i + (j - (len(agents) - 1) / 2) * w
            val = v or 0
            ch.bar(ax, pos, val, w, COLOR[a], f"{NAME[a]} · {cats[i]}: {fmt(v)} {unit}", horizontal)
            if labels and v is not None:
                if horizontal:
                    ax.annotate(fmt(v), (val, pos), xytext=(3, 0), textcoords="offset points", va="center",
                                fontsize=8, color=INK2)
                else:
                    ax.annotate(fmt(v), (pos, val), xytext=(0, 2), textcoords="offset points", ha="center",
                                fontsize=8, color=INK2)
    if horizontal:
        ax.set_yticks(range(len(cats)), cats)
        if not ax.yaxis_inverted():  # shared axes: inverting the second panel would flip both back
            ax.invert_yaxis()
        ax.grid(True, axis="x", color=GRID)
    else:
        ax.set_xticks(range(len(cats)), cats)
        ax.grid(True, axis="y", color=GRID)
    ax.set_title(title, loc="left", fontsize=10.5)
    ax.margins(y=0.12) if not horizontal else ax.margins(x=0.12)


def build_charts(rows: list[dict], models: list[str], lang: str, out: Path) -> dict[str, str]:
    t = T[lang]
    agents = [a for a in AGENTS if any(r["agent"] == a for r in rows)]
    d = out / "charts" / lang
    by = {(m, a): [r for r in rows if r["model"] == m and r["agent"] == a] for m in models for a in agents}
    svgs = {}
    nm = len(models)

    def mean(xs):
        return sum(xs) / len(xs) if xs else None

    # 1 score per level
    ch = Chart(nm, t["c_score_level"], f"{t['u_score']} 0–100 · L1 → L6", h=4)
    for ax, m in zip(ch.axes, models):
        levels = sorted({r["level"] for r in rows})
        grouped(ch, ax, [f"L{lv}" for lv in levels],
                {a: [mean([r["score"] for r in by[(m, a)] if r["level"] == lv]) for lv in levels] for a in agents},
                lambda v: fnum(v), t["u_score"], short_model(m))
        ax.set_ylim(0, 105)
    ch.finish(agents)
    svgs["score_level"] = ch.save(d / "score_level.jpg")

    # 2 success count per model
    ch = Chart(1, t["c_success"], f"{t['u_tasks']} / {max(len(by[(m, a)]) for m in models for a in agents)}", w=7)
    grouped(ch, ch.axes[0], [short_model(m) for m in models],
            {a: [sum(r["full"] for r in by[(m, a)]) for m in models] for a in agents}, lambda v: fnum(v), t["u_tasks"], "")
    ch.finish(agents)
    svgs["success"] = ch.save(d / "success.jpg")

    # 3 tokens: input / output (two panels, one scale each - never a dual axis)
    ch = Chart(2, t["c_tokens"], t["u_tok"], share=False)
    k = lambda v: "—" if v is None else f"{v / 1e6:.2f}M" if v >= 1e6 else f"{v / 1e3:.0f}K"  # noqa: E731
    for ax, key, ttl in ((ch.axes[0], "tok_in", t["tok_in"]), (ch.axes[1], "tok_out", t["tok_out"])):
        grouped(ch, ax, [short_model(m) for m in models],
                {a: [sum(r["m"][key] for r in by[(m, a)]) for m in models] for a in agents}, k, t["u_tok"], ttl)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: k(v)))
    ch.finish(agents)
    svgs["tokens"] = ch.save(d / "tokens.jpg")

    # 4 speed
    ch = Chart(1, t["c_speed"], t["u_toks"], w=7)
    grouped(ch, ch.axes[0], [short_model(m) for m in models],
            {a: [aggregate(by[(m, a)])["tok_s"] for m in models] for a in agents}, lambda v: fnum(v, 1), t["u_toks"], "")
    ch.finish(agents)
    svgs["speed"] = ch.save(d / "speed.jpg")

    tasks = list(dict.fromkeys(r["task"] for r in sorted(rows, key=lambda r: (r["level"], r["task"]))))

    def per_task(key):
        return {a: [[next((key(r) for r in by[(m, a)] if r["task"] == tk), None) for tk in tasks] for m in models]
                for a in agents}

    # 5 time per task, 6 score per task (horizontal, small multiples per model)
    for name, ttl, unit, key, fmt in (("time", t["c_time"], t["u_min"], lambda r: r["wall_s"] / 60, lambda v: fnum(v, 1)),
                                      ("task_score", t["c_task_score"], t["u_score"], lambda r: r["score"], lambda v: fnum(v))):
        ch = Chart(nm, ttl, unit, h=0.42 * len(tasks) + 1.8)
        vals = per_task(key)
        for mi, (ax, m) in enumerate(zip(ch.axes, models)):
            grouped(ch, ax, tasks, {a: vals[a][mi] for a in agents}, fmt, unit, short_model(m), horizontal=True)
            if mi:
                ax.tick_params(axis="y", labelleft=False)
        ch.finish(agents)
        svgs[name] = ch.save(d / f"{name}.jpg")

    # 7 errors
    keys = [("tools_failed", t["tools_failed"]), ("cmds_failed", t["cmds_failed"]), ("breaking", t["breaking"]),
            ("prov_err", t["prov_err"])]
    ch = Chart(nm, t["c_errors"], t["u_count"], h=4.2)
    for ax, m in zip(ch.axes, models):
        grouped(ch, ax, [lbl.split(" (")[0] for _, lbl in keys],
                {a: [aggregate(by[(m, a)])[kk] for kk, _ in keys] for a in agents}, lambda v: fnum(v), t["u_count"],
                short_model(m))
        ax.tick_params(axis="x", labelsize=8)
    ch.finish(agents)
    svgs["errors"] = ch.save(d / "errors.jpg")

    # 8 how the runs ended
    ch = Chart(nm, t["c_ends"], t["u_runs"], h=4.2)
    for ax, m in zip(ch.axes, models):
        grouped(ch, ax, [t[f"e_{e}"] for e in ENDS],
                {a: [aggregate(by[(m, a)])["ends"].get(e, 0) for e in ENDS] for a in agents}, lambda v: fnum(v),
                t["u_runs"], short_model(m))
        ax.tick_params(axis="x", labelsize=7.5, rotation=15)
    ch.finish(agents)
    svgs["ends"] = ch.save(d / "ends.jpg")
    return svgs


# ---------------------------------------------------------------------------------------------------------- tables
SUMMARY_KEYS = [("score", lambda v: fnum(v, 1)), ("full", fnum), ("full_q", fnum), ("work_done", fnum), ("failed", fnum), ("rate", lambda v: f"{v * 100:.0f}%"),
                ("tok_in", fnum), ("tok_out", fnum), ("tok", fnum), ("tok_s", lambda v: fnum(v, 1)), ("tok_s_med", lambda v: fnum(v, 1)),
                ("ttft", lambda v: "—" if v is None else f"{v:.1f} s"), ("wall", fmin), ("requests", fnum),
                ("tools", fnum), ("tools_failed", fnum), ("cmds_failed", fnum), ("breaking", fnum),
                ("prov_err", fnum), ("limited", fnum), ("claimed", fnum), ("questions", fnum),
                ("tok_per_success", fnum), ("pts_100k", lambda v: fnum(v, 2)), ("pts_min", lambda v: fnum(v, 2))]
LABEL_KEY = {"score": "score", "full": "success", "full_q": "full_q", "work_done": "work_done", "failed": "failed", "rate": "success_rate", "tok_in": "tok_in",
             "tok_out": "tok_out", "tok": "tok_total", "tok_s": "tok_s", "tok_s_med": "tok_s_med", "ttft": "ttft", "wall": "time_total",
             "requests": "requests", "tools": "tools", "tools_failed": "tools_failed", "cmds_failed": "cmds_failed",
             "breaking": "breaking", "prov_err": "prov_err", "limited": "limited", "claimed": "claimed",
             "questions": "questions", "tok_per_success": "tok_per_success", "pts_100k": "pts_100k", "pts_min": "pts_min"}
LOWER_BETTER = {"failed", "tok_in", "tok_out", "tok", "ttft", "wall", "requests", "tools_failed", "cmds_failed",
                "breaking", "prov_err", "claimed", "questions", "tok_per_success"}
NEUTRAL = {"tools", "limited", "work_done"}


def partial(agg: dict, k: str, t: dict) -> str:
    """'—' when no run of the agent was measured, else '≥N (k not measured)' (M3-2, FINDINGS3)."""
    if k not in ("tools_failed", "cmds_failed") or agg["unmeasured"] >= agg["runs"]:
        return "—"
    return f"≥{agg[k + '_part']:,} ({agg['unmeasured']} {t['not_measured']})"


def summary_table(rows, m, agents, t) -> tuple[list[str], list[list[str]], list[list[bool]]]:
    ag = {a: aggregate([r for r in rows if r["model"] == m and r["agent"] == a]) for a in agents}
    head = ["", *[NAME[a] for a in agents]]
    body, best = [], []
    for k, f in SUMMARY_KEYS:
        vals = [ag[a][k] for a in agents]
        line = [t[LABEL_KEY[k]], *[f(v) if v is not None else partial(ag[a], k, t) for a, v in zip(agents, vals)]]
        nums = [v for v in vals if v is not None]
        win = [False] * len(vals)
        if len(nums) == len(vals) > 1 and k not in NEUTRAL and len(set(nums)) > 1:
            target = min(nums) if k in LOWER_BETTER else max(nums)
            win = [v == target for v in vals]
        body.append(line)
        best.append([False, *win])
    return head, body, best


def head_to_head(rows, m, agents) -> dict:
    out = Counter()
    for tk in {r["task"] for r in rows if r["model"] == m}:
        sc = {r["agent"]: r["score"] for r in rows if r["model"] == m and r["task"] == tk}
        if len(sc) < 2:
            continue
        hi = max(sc.values())
        win = [a for a, v in sc.items() if v == hi]
        out["tie" if len(win) > 1 else win[0]] += 1
    return out


def run_rows(rows, m, t):
    lst = sorted((r for r in rows if r["model"] == m), key=lambda r: (r["level"], r["task"], AGENTS.index(r["agent"])))
    head = [t["level"], t["task"], t["agent"], t["started"], t["key"], t["end"], t["checks"], t["score"].split(" (")[0],
            t["tok_in"], t["tok_out"], t["tok_s"], t["time"], t["requests"], t["tools_failed"], t["cmds_failed"]]
    body = []
    for r in lst:
        mm = r["m"]
        body.append([f"L{r['level']}", r["task"], NAME[r["agent"]], t.get(r.get("started") or "", "—"),
                     r.get("api_key") or "—", end_text(t, r), f"{sum(c['ok'] for c in r['checks'])}/{len(r['checks'])}",
                     fnum(r["score"], 1), fnum(mm["tok_in"]), fnum(mm["tok_out"]), fnum(mm["tok_s"], 1),
                     fmin(r["wall_s"]), fnum(mm["requests"]), fnum(mm["tools_failed"]), fnum(mm["cmds_failed"])])
    return head, body, lst


# ------------------------------------------------------------------------------------------------------------ write
def md_table(head, body, best=None) -> list[str]:
    out = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    for i, line in enumerate(body):
        cells = [f"**{c}**" if best and best[i][j] else c for j, c in enumerate(line)]
        out.append("| " + " | ".join(str(c).replace("|", "/") for c in cells) + " |")
    return out


def env_line(rows, t) -> str:
    vers = sorted({f"{NAME[r['agent']]} {r.get('agent_version', '?')}" + (f" (code `{CODE[r['agent']]}`)" if r["agent"] in CODE else "")
                   for r in rows})
    models = list(dict.fromkeys(short_model(r["model"]) + f" (`{r['model']}`)" for r in rows))
    # M3-4 (FINDINGS3): start and end of the round, not only the last run's time
    first, last = min(r["date"] for r in rows)[:16], max(r["date"] for r in rows)[:16]
    date = first if first == last else f"{first} – {last[11:] if first[:10] == last[:10] else last}"
    # M3-1 (FINDINGS3): agents on different keys hit different limits; the rate limits per key are shown with it
    per_key = Counter()
    for r in rows:
        per_key[r.get("api_key") or "?"] += r["m"]["limited"]
    keys = t["keys_line"].format(keys=", ".join(f"{k} {v}" for k, v in sorted(per_key.items()))) if per_key else ""
    return t["env_line"].format(agents=", ".join(vers), models=", ".join(models),
                                langs=", ".join(sorted({r["lang"] for r in rows})), date=date, keys=keys)


# run.json "code": {agent: git commit of the code that ran}, shown next to the version in the report
CODE: dict = {}

CHART_ORDER = ["score_level", "success", "tokens", "speed", "task_score", "time", "errors", "ends"]


def write_md(rows, models, agents, lang, out: Path) -> None:
    t = T[lang]
    md = [f"# {t['title']}", "", f"[{t['other']}]({t['other_md']})", "", t["intro"], "", f"## {t['env']}", "",
          env_line(rows, t), "", f"## {t['summary']}", ""]
    for m in models:
        h2h = head_to_head(rows, m, agents)
        head, body, best = summary_table(rows, m, agents, t)
        md += [f"### {short_model(m)}", "", f"{t['wins']}: " + ", ".join(f"{NAME[a]} {h2h.get(a, 0)}" for a in agents)
               + f", {t['ties']} {h2h.get('tie', 0)}", ""] + md_table(head, body, best) + [""]
    for c in CHART_ORDER:
        md += [f"![{c}](charts/{lang}/{c}.jpg)", ""]
    md += [f"## {t['per_task']}", ""]
    for m in models:
        head, body, lst = run_rows(rows, m, t)
        md += [f"### {short_model(m)}", ""] + md_table(head, body) + [""]
        md += [f"#### {t['details']}", ""]
        for r in lst:
            mm = r["m"]
            fc = ", ".join(f"`{x}`" for x in mm["failed_checks"]) or t["none"]
            err = (r.get("error") or "").strip().replace("\n", " ")[:300]
            md += [f"- **L{r['level']} {r['task']} · {NAME[r['agent']]}** — {end_text(t, r)}; "
                   f"{t['failed_checks']}: {fc}" + (f"; error: `{err}`" if err else "")
                   + (f"; {t['ttft']}: {mm['ttft']:.1f} s" if mm["ttft"] is not None else "")
                   + (f"; {t['limited']}: {mm['limited']}" if mm["limited"] else "")]
        md.append("")
    md += [f"## {t['metrics']}", ""] + [f"- {x}" for x in t["metrics_list"]] + [""]
    (out / ("REPORT.md" if lang == "en" else "REPORT.tr.md")).write_text("\n".join(md), encoding="utf-8")


CSS = """
:root{--ink:#191919;--ink2:#666;--line:#e6e6e6;--plane:#f9f9f9;--a:#257de0;--b:#f47230}
*{box-sizing:border-box}body{margin:0;background:var(--plane);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1180px;margin:0 auto;padding:32px 24px 64px}
h1{font-size:28px;margin:0 0 4px}h2{font-size:20px;margin:40px 0 12px}h3{font-size:16px;margin:24px 0 8px}
.muted{color:var(--ink2)}.lang{float:right;font-size:14px}a{color:#1b64be}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin:16px 0}
.tile{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.tile .k{font-size:12px;color:var(--ink2);text-transform:uppercase;letter-spacing:.04em}
.tile .row{display:flex;justify-content:space-between;align-items:baseline;margin-top:6px}
.tile .v{font-size:24px;font-weight:650;font-variant-numeric:tabular-nums}
.dot{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:middle}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;margin:14px 0;overflow:auto}
.card svg{display:block;max-width:100%;height:auto}.card .mark:hover{opacity:.75}
table{border-collapse:collapse;width:100%;font-size:13.5px;font-variant-numeric:tabular-nums;background:#fff}
th,td{padding:6px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th:first-child,td:first-child,td.l,th.l{text-align:left}thead th{color:var(--ink2);font-weight:600;position:sticky;top:0;background:#fff}
td.best{font-weight:700}tr:hover td{background:#f4f8fd}
details{margin:6px 0}summary{cursor:pointer}code{background:#f0f0f0;padding:1px 4px;border-radius:4px;font-size:12.5px}
ul.m li{margin:4px 0}
"""


def html_table(head, body, best=None, left_cols=1) -> str:
    th = "".join(f'<th class="{"l" if i < left_cols else ""}">{html.escape(str(h))}</th>' for i, h in enumerate(head))
    trs = []
    for i, line in enumerate(body):
        tds = "".join(f'<td class="{"l " if j < left_cols else ""}{"best" if best and best[i][j] else ""}">'
                      f"{html.escape(str(c))}</td>" for j, c in enumerate(line))
        trs.append(f"<tr>{tds}</tr>")
    return f"<table><thead><tr>{th}</tr></thead><tbody>{''.join(trs)}</tbody></table>"


def md_inline(s: str) -> str:
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", s)


def write_html(rows, models, agents, lang, svgs, out: Path) -> None:
    t = T[lang]
    p = [f'<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" '
         f'content="width=device-width,initial-scale=1"><title>{html.escape(t["title"])}</title><style>{CSS}</style>'
         f'</head><body><main><a class="lang" href="{t["other_html"]}">{t["other"]}</a>',
         f"<h1>{html.escape(t['title'])}</h1><p class='muted'>{html.escape(t['intro'])}</p>",
         f"<p class='muted'>{md_inline(env_line(rows, t))}</p>",
         "<p>" + " ".join(f'<span class="dot" style="background:{COLOR[a]}"></span>{NAME[a]}&nbsp;&nbsp;' for a in agents)
         + "</p>", f"<h2>{t['summary']}</h2><div class='tiles'>"]
    for m in models:
        ag = {a: aggregate([r for r in rows if r["model"] == m and r["agent"] == a]) for a in agents}
        for key, lbl, f in (("score", t["score"], lambda v: fnum(v, 1)), ("full", t["success"], fnum),
                            ("tok", t["tok_total"], fnum), ("wall", t["time_total"], fmin)):
            p.append(f"<div class='tile'><div class='k'>{html.escape(short_model(m))} · {html.escape(lbl)}</div>"
                     + "".join(f"<div class='row'><span><span class='dot' style='background:{COLOR[a]}'></span>"
                               f"{NAME[a]}</span><span class='v'>{f(ag[a][key])}"
                               + (f"<span class='muted' style='font-size:13px'> / {ag[a]['runs']}</span>" if key == "full" else "")
                               + "</span></div>" for a in agents) + "</div>")
    p.append("</div>")
    for m in models:
        h2h = head_to_head(rows, m, agents)
        head, body, best = summary_table(rows, m, agents, t)
        p += [f"<h3>{html.escape(short_model(m))}</h3><p class='muted'>{t['wins']}: "
              + ", ".join(f"{NAME[a]} {h2h.get(a, 0)}" for a in agents) + f", {t['ties']} {h2h.get('tie', 0)}</p>",
              html_table(head, body, best)]
    for c in CHART_ORDER:
        p.append(f"<div class='card'>{svgs[c]}</div>")
    p.append(f"<h2>{t['per_task']}</h2>")
    for m in models:
        head, body, lst = run_rows(rows, m, t)
        p += [f"<h3>{html.escape(short_model(m))}</h3><div class='card'>{html_table(head, body, left_cols=6)}</div>"]
        for r in lst:
            mm = r["m"]
            checks = "".join(f"<li>{'✔' if c['ok'] else '✘'} {html.escape(c['cat'])} · {html.escape(c['name'])}"
                             + (f" <span class='muted'>({html.escape(c['info'][:160])})</span>" if c["info"] and not c["ok"] else "")
                             + "</li>" for c in r["checks"])
            err = (r.get("error") or "").strip()
            p.append(f"<details><summary><b>L{r['level']} {html.escape(r['task'])}</b> · {NAME[r['agent']]} · "
                     f"{end_text(t, r)} · {fnum(r['score'], 1)}</summary><div class='card'>"
                     + (f"<p><b>Error:</b> <code>{html.escape(err[:500])}</code></p>" if err else "")
                     + f"<ul>{checks}</ul><p class='muted'>{t['ttft']}: "
                     + (f"{mm['ttft']:.1f} s" if mm["ttft"] is not None else "—")
                     + f" · {t['tools']}: {mm['tools']} · {t['questions']}: {r.get('questions') or 0}"
                     + f" · {t['limited']}: {mm['limited']}</p>"
                     + f"<p class='muted'>{html.escape((r.get('answer') or '')[-600:])}</p></div></details>")
    p += [f"<h2>{t['metrics']}</h2><ul class='m'>" + "".join(f"<li>{md_inline(x)}</li>" for x in t["metrics_list"])
          + "</ul></main></body></html>"]
    (out / ("report.html" if lang == "en" else "report.tr.html")).write_text("".join(p), encoding="utf-8")


def texts_for(agents: list[str], sequential: bool) -> None:
    """Title and intro as the run really was: the agents in it, and whether they ran together or one after another."""
    names = [NAME[a] for a in agents]
    # 2026-12-15: two-agent runs kept the first round's "AI IQ 300 vs Cline" whatever ran; the title names the agents
    # of this run, and a subscription CLI run says what it compares (the same program alone and inside the app)
    if "native-cli" in agents:
        T["en"]["title"] = "CLI benchmark: each coding agent alone and inside AI IQ 300"
        T["tr"]["title"] = "CLI karşılaştırması: her kodlama ajanı tek başına ve AI IQ 300 içinde"
        T["en"]["intro"] = ("Each subscription coding agent (Claude Code, Codex CLI, Antigravity CLI) got the same task "
                            "twice with the same model and effort: once on its own (Native CLI) and once as the main "
                            "model of AI IQ 300 (with the app's tools over MCP). The two runs went one after another and "
                            "the one that starts changes with every task. Nothing was corrected or retried: the first "
                            "attempt is the result. Rules: METHODOLOGY.md.")
        T["tr"]["intro"] = ("Her abonelik kodlama ajanı (Claude Code, Codex CLI, Antigravity CLI) aynı görevi aynı model "
                            "ve çaba seviyesiyle iki kez aldı: bir kez tek başına (Native CLI), bir kez AI IQ 300'ün ana "
                            "modeli olarak (uygulamanın araçları MCP ile). İki koşu sırayla yapıldı ve ilk başlayan her "
                            "görevde değişti. Hiçbir şey düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. "
                            "Kurallar: METHODOLOGY.tr.md.")
        return
    if len(names) >= 2:
        T["en"]["title"] = "Agent benchmark: " + ", ".join(names[:-1]) + " and " + names[-1]
        T["tr"]["title"] = "Ajan karşılaştırması: " + ", ".join(names[:-1]) + " ve " + names[-1]
    if sequential:
        T["en"]["intro"] = ("Every agent got the same task with the same model, through the same measuring proxy, one "
                            "after another (a local model on one machine serves one request at a time; running together "
                            "would make each wait for the others). The agent that starts changes with every task. Nothing "
                            "an agent did was corrected or retried: the first attempt is the result. Rules: METHODOLOGY.md.")
        T["tr"]["intro"] = ("Her ajan aynı görevi aynı modelle ve aynı ölçüm proxy'si üzerinden sırayla aldı (tek "
                            "makinedeki yerel model aynı anda tek istek işler; birlikte koşmak her ajanı ötekileri "
                            "beklemek zorunda bırakırdı). Görevi ilk alan ajan her görevde değişti. Hiçbir ajanın yaptığı "
                            "düzeltilmedi ya da yeniden denenmedi: ilk deneme sonuçtur. Kurallar: METHODOLOGY.tr.md.")
    elif len(names) > 2:
        T["en"]["intro"] = T["en"]["intro"].replace("Both agents", "All agents")
        T["tr"]["intro"] = T["tr"]["intro"].replace("İki ajan", "Bütün ajanlar")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="", help="run id under runs/ (default: the newest run)")
    ap.add_argument("--results", default="", help="a results folder instead of a run (then give --out too)")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    import runs
    run = None if a.results else (runs.run_dir(a.run) if a.run else runs.latest())
    if not a.results and run is None:
        sys.exit("no run in runs/ - give --run <id> or --results <folder> --out <folder>")
    meta = runs.meta(run) if run else {}
    CODE.update(meta.get("code") or {})
    rows = load(Path(a.results) if a.results else run / "results")
    out = Path(a.out) if a.out else (run / "report" if run else BENCH / "report")
    out.mkdir(parents=True, exist_ok=True)
    models = list(dict.fromkeys(r["model"] for r in sorted(rows, key=lambda r: r["date"])))
    agents = [x for x in AGENTS if any(r["agent"] == x for r in rows)]
    texts_for(agents, bool(meta.get("sequential")))
    for lang in ("en", "tr"):
        svgs = build_charts(rows, models, lang, out)
        write_md(rows, models, agents, lang, out)
        write_html(rows, models, agents, lang, svgs, out)
    (out / "summary.json").write_text(json.dumps(
        {m: {a: {k: v for k, v in aggregate([r for r in rows if r["model"] == m and r["agent"] == a]).items()
                 if k != "ends"} for a in agents} for m in models}, ensure_ascii=False, indent=1), encoding="utf-8")
    if run is not None:
        runs.write_index()
    print(f"report: {out / 'report.html'} · {out / 'REPORT.md'} · {len(rows)} runs · {time.strftime('%H:%M:%S')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
