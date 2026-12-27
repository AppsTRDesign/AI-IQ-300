"""The file plan of a job that is split (user decision 2026-12-25): which file is whose, what it gives to the others and what it
uses of theirs, written by the lead before anybody starts.

Until now the parts shared one free text. Nobody could tell from it whose a file was, so members read each other's files to find
out and wrote into each other's files (run 7: 83 minutes, 22 needless reads, four pages written twice). Now each part lists its
own files; the app checks the list, gives every member only its own files and what they touch, and keeps others out of them.

The same plan serves a team of the app, of an MCP program and of coding agents (the team tool), and one model alone (todo files=).
Nothing here reads words of a request: only the plan's own fields and what is on the disk."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

MADE_LATER = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".db", ".sqlite", ".sqlite3", ".log", ".mp4", ".mp3", ".pdf", ".zip"}  # what the running work makes itself
_ENDS = {"php", "html", "htm", "css", "scss", "js", "mjs", "cjs", "ts", "tsx", "jsx", "vue", "svelte", "py", "java", "kt", "kts", "dart", "go", "rs", "rb", "cs", "c", "h", "cpp",
         "xml", "sql", "db", "sqlite", "json", "yaml", "yml", "toml", "md", "txt", "docx", "xlsx", "pptx", "pdf", "csv", "svg", "png", "jpg", "jpeg", "webp", "sh", "ps1", "bat"}
PATH_KEYS, GIVES_KEYS, USES_KEYS = ("path", "file", "name", "filename"), ("gives", "provides", "exports", "defines", "content"), ("uses", "needs", "imports", "depends_on", "requires")


_LIBRARIES = {"chart", "vue", "three", "d3", "node", "next", "nuxt", "react", "express", "alpine", "p5", "anime", "moment", "day",
              "leaflet", "socket.io", "ember", "backbone", "underscore", "lodash", "jquery", "angular", "svelte", "nest", "phaser", "pixi",
              "tone", "matter", "paper", "fabric", "konva", "gsap", "swiper", "aos", "lottie", "highcharts", "echarts", "plotly", "mapbox"}


def norm(root, path) -> str:
    """A path as the plan compares it: from the task's folder, with forward slashes."""
    p = str(path or "").strip().strip("\"'`").replace("\\", "/")
    base = str(root).replace("\\", "/").rstrip("/") + "/"
    if p.casefold().startswith(base.casefold()):
        p = p[len(base):]
    while p.startswith("./"):
        p = p[2:]
    return re.sub(r"/{2,}", "/", p).strip("/") if "://" not in p else p


def _text(v) -> str:
    if isinstance(v, str):
        return " ".join(v.split())
    if isinstance(v, (list, tuple)):
        return "; ".join(t for x in v if (t := _text(x)))
    if isinstance(v, dict):
        return "; ".join(f"{k}: {_text(x)}" if _text(x) else str(k) for k, x in v.items())
    return "" if v is None else str(v)


def _names(v) -> list[str]:
    """The files another file uses, as models write them: a list, one text with commas, [{"path": ...}]."""
    if isinstance(v, str):
        v = re.split(r"[,;\n]", v)
    if isinstance(v, dict):
        v = list(v)
    return [t for x in v or () if (t := str(next((x[k] for k in PATH_KEYS if x.get(k)), "") if isinstance(x, dict) else x).strip())] if isinstance(v, (list, tuple)) else []


def rows(root, files) -> list[dict]:
    """[{path, gives, uses}] from what a model sent: objects, plain paths, {"path": "what it gives"}."""
    if isinstance(files, str):
        try:
            files = json.loads(files)
        except ValueError:
            files = _names(files)
    if isinstance(files, dict):
        files = [files] if any(files.get(k) for k in PATH_KEYS) else [{"path": k, **(v if isinstance(v, dict) else {"gives": v})} for k, v in files.items()]
    out: dict[str, dict] = {}
    for f in files if isinstance(files, (list, tuple)) else ():
        if isinstance(f, str):
            f = {"path": f}
        if not isinstance(f, dict):
            continue
        path = norm(root, next((f[k] for k in PATH_KEYS if f.get(k)), ""))
        if path and "://" not in path and path not in out:
            out[path] = {"path": path, "gives": _text(next((f[k] for k in GIVES_KEYS if f.get(k)), ""))[:1500],
                         "uses": list(dict.fromkeys(u for x in _names(next((f[k] for k in USES_KEYS if f.get(k)), ())) if (u := norm(root, x)) and u != path))}
    return list(out.values())


def _is_file(name: str) -> bool:
    """A name that is meant to be a file: "the session" or "PDO" in a list of uses is no missing file."""
    return "://" not in name and not re.search(r"[*?()\s]", name) and name.rsplit("/", 1)[-1].rpartition(".")[2].lower() in _ENDS and "." in name


class Plan:
    """The files of all parts of one team call."""

    def __init__(self, root, members: list[dict]):
        self.root = Path(root)
        self.since = time.time()  # a planned file older than this is from before the team (an earlier, stopped run in the office's one folder: finding 1290)
        self.parts = [rows(root, m.get("files")) for m in members]
        self.titles = [str(m.get("title") or f"#{i + 1}") for i, m in enumerate(members)]
        self.at: dict[str, int] = {}  # path (small letters) -> the part that writes it
        self.row: dict[str, dict] = {}
        self.shared: dict[int, list[str]] = {}  # part -> files it listed that belong to another part
        for i, part in enumerate(self.parts):
            for f in part:
                self.at.setdefault(f["path"].casefold(), i)
                self.row.setdefault(f["path"].casefold(), f)

    def __bool__(self) -> bool:
        return bool(self.at)

    def find(self, name: str) -> str:
        """The planned file somebody means: its path, or its bare name when only one file has it."""
        low = name.casefold()
        if low in self.at:
            return low
        hits = [p for p in self.at if p.endswith("/" + low) or low.endswith("/" + p)]
        return hits[0] if len(hits) == 1 else ""

    def owner(self, path: str) -> int | None:
        return self.at.get(norm(self.root, path).casefold())

    def users(self, path: str) -> list[tuple[int, str]]:
        return [(i, f["path"]) for i, part in enumerate(self.parts) for f in part if any(self.find(u) == path.casefold() for u in f["uses"])]

    def used_by(self, i: int) -> set[str]:
        """The files of the others that the files of this part use."""
        return {p for f in self.parts[i] for u in f["uses"] if (p := self.find(u)) and self.at[p] != i} if i < len(self.parts) else set()

    def _there(self, name: str) -> bool:
        if (self.root / name).exists():
            return True
        try:
            from .checks import _on_disk
            return bool(_on_disk(self.root, name, strict=False))
        except Exception:  # noqa: BLE001 - when unsure, it is no gap
            return True

    def lost(self) -> list[str]:
        """What a file uses and nobody writes, in words for a model that works alone."""
        return [f"{f['path']} uses {', '.join(no)}, which is not in the plan and not in the folder." for part in self.parts for f in part
                if (no := [u for u in f["uses"] if self._nobody(u)])]

    def _nobody(self, u: str) -> bool:
        return _is_file(u) and Path(u).suffix.lower() not in MADE_LATER and not self._library(u) and not self.find(u) and not self._there(u)

    def _library(self, u: str) -> bool:
        """"Chart.js", "Vue.js": a library, no file of this project (2026-12-26, finding 1323). A model alone was still told
        "index.html uses Chart.js, which is not in the plan and not in the folder" (finding 1413)."""
        return "/" not in u and u.lower().endswith(".js") and (not any("/" not in p and p.endswith(".js") for p in self.at)
                                                                or u[:-3].casefold() in _LIBRARIES)

    def settle(self) -> None:
        """What the lead left open is settled here, the call never goes back (user, 2026-12-26: "the lead's step fails all the time"; a call
        sent again took the lead two minutes). A file two parts list belongs to the first one; a file nobody writes to the first that uses it."""
        for i, part in enumerate(self.parts):
            for f in [f for f in part if self.at[f["path"].casefold()] != i]:
                part.remove(f)
                self.shared.setdefault(i, []).append(f["path"].casefold())
                own = self.row[f["path"].casefold()]
                own["gives"] = own["gives"] or f["gives"]
        for i, part in enumerate(self.parts):
            for u in [u for f in part for u in f["uses"] if self._nobody(u)]:
                if not self.find(u):
                    row = {"path": u, "gives": "", "uses": [], "open": True}
                    part.append(row)
                    self.at[u.casefold()], self.row[u.casefold()] = i, row

    def learn(self, text: str) -> None:
        """What the lead settled in its common words instead of in the list: "[partials/ustbilgi.php] (E) - uses $baslik ...". A read of that file
        before it was there was answered "what it gives is not settled", with the settled text standing in the task (2026-12-26)."""
        own, block = None, []
        for line in [*text.splitlines(), ""]:
            m = re.match(r"\W{0,8}((?:[\w.-]+/)*[\w-][\w.-]*\.\w{1,8})\b", line)
            hit = m and self.find(m[1])
            if hit or not line.strip() and own and block and block[-1] == "":
                if own and not self.row[own].get("gives"):
                    self.row[own]["told"] = "\n".join(block).strip()[:1800]
                own, block = None, []
            if hit:
                own = hit
            if own:
                block.append(line.strip() and line)
        if own and block and not self.row[own].get("gives"):
            self.row[own]["told"] = "\n".join(block).strip()[:1800]

    def _line(self, f: dict, names: list[str], me: int) -> str:
        links = []
        for u in f["uses"]:
            k = self.at.get(self.find(u))
            links.append(u if k is None or k == me else f"{self.row[self.find(u)]['path']} ({names[k]})")
        by = [f"{p} ({names[k]})" if k != me else p for k, p in self.users(f["path"])]
        return f"- {f['path']}" + (f": gives {f['gives']}" if f["gives"] else "") + (f" | uses {', '.join(links)}" if links else "") + (f" | used by {', '.join(by)}" if by else "") \
            + (" | nobody had planned it: write it when it is really needed" if f.get("open") else "")

    def _on_disk(self, files: list[dict]) -> str:
        """Which of them can be read at all (user, 2026-12-26: a member read its seven unwritten files one by one, all seven failed)."""
        there = [f["path"] for f in files if (self.root / f["path"]).is_file()]
        if not there:
            return "None of them exists yet: there is nothing to read, write them."
        said = "All of them exist already" if len(there) == len(files) else f"Only these exist already: {', '.join(there)}. The rest is new: there is nothing to read, write it"
        return said + (" (from before this task: write them as your part says, keep only what still fits)." if all(self._before(p) for p in there) else ".")

    def _before(self, path: str) -> bool:
        try:
            return (self.root / path).stat().st_mtime < self.since - 1
        except OSError:
            return False

    def older(self, path: str, me: str, names) -> str:
        """A planned file of another member that lies there from before the team and was not written in this task yet: the reader is told so,
        with what it will give, instead of building on an old copy as if it were the teammate's work (finding 1290)."""
        k = self.owner(path)
        if k is None or self.titles[k] == me or not (self.root / norm(self.root, path)).is_file() or not self._before(norm(self.root, path)):
            return ""
        f = self.row[norm(self.root, path).casefold()]
        return (f"[{f['path']} is the part of {names(self.titles[k])} in this task and not written by them yet: the copy below is from before this task. "
                + (f"It will give exactly this, build on it: {said}]" if (said := f["gives"] or f.get("told")) else "Ask its owner for the names you need.]"))

    def unwritten(self, path: str, me: str, names, gone=()) -> str:
        """The answer to a read of a planned file that is not there yet: whose it is and what it will give. "" when it is not planned."""
        k = self.owner(path)
        if k is None:  # a folder of the plan nobody has written into yet
            low = norm(self.root, path).casefold() + "/"
            inside = [p for p in self.at if p.startswith(low)]
            return "" if not inside or (self.root / norm(self.root, path)).exists() else \
                f"{path} is not there yet, its files are being written. It will give exactly this:\n" + "\n".join(
                    f"- {self.row[p]['path']} ({'yours' if self.titles[self.at[p]] == me else names(self.titles[self.at[p]])})" + (f": {self.row[p]['gives'][:600]}" if self.row[p]["gives"] else "") for p in inside)
        f = self.row[norm(self.root, path).casefold()]
        if self.titles[k] == me:
            return f"{f['path']} is your own file and not written yet: there is nothing to read, write it."
        if self.titles[k] in gone:  # its owner has ended or failed without it: waiting brings nothing (finding 1322)
            return (f"{f['path']} was planned for {names(self.titles[k])}, whose part has ended without it: it will not come. "
                    "Build without it, or ask the lead with team_message who writes it.")
        return f"{f['path']} is not written yet, it is the file of {names(self.titles[k])}; you hear of it with your tool results the moment it is there. " + (
            f"It will give exactly this, build on it: {said}" if (said := f["gives"] or f.get("told")) else "What it gives is not settled: ask its owner with team_message for the names you need.")

    def for_part(self, i: int, names: list[str]) -> str:
        """What one member needs of the plan: its own files whole, the files they use as their owners will write them, and where the rest is."""
        if not self:
            return ""
        out = ["[The file plan. The lead has settled it before the start and every file has one owner; it holds also for files that are not there yet.]"]
        if mine := self.parts[i]:
            out.append("Your files. You write these and nobody else does; what they give stays exactly as it stands here, the others build on it. " + self._on_disk(mine) + "\n"
                       + "\n".join(self._line(f, names, i) for f in mine))
        from ..tools import verify
        if quiet := [f["path"] for f in mine if not f["gives"] and not f.get("told") and not f.get("open") and verify.kind(Path(f["path"])) == "other" and not f["path"].lower().endswith(".svg")
                     and any(k != i for k, _ in self.users(f["path"]))]:  # a drawing has no names to send: its member sent the same note seven times (2026-12-26)
            out.append(f"The others build on {', '.join(quiet)} and do not know yet what it gives: send them its names (functions with parameters, tables, variables, classes) with one team_message to all before you write it.")
        near = dict.fromkeys([*self.shared.get(i, ()), *(p for f in mine for u in f["uses"] if (p := self.find(u)) and self.at[p] != i)])
        if near:
            out.append("What your files use of the others. Build on it as it stands here; there is no need to read these files or to ask for it:\n"
                       + "\n".join(f"- {self.row[p]['path']} ({names[self.at[p]]})" + (f": gives {self.row[p]['gives']}" if self.row[p]["gives"] else "") for p in near))
        rest: dict[int, list[str]] = {}
        for p, k in self.at.items():
            if k != i and p not in near:
                rest.setdefault(k, []).append(self.row[p]["path"])
        if rest:
            out.append("The other files, for links and names: " + "; ".join(f"{names[k]}: {', '.join(fs[:30])}" for k, fs in rest.items()))
        out.append("A file of somebody else is not written or deleted by you; an edit_file on it goes to its owner as your request. A file that is only for trying something out goes into the task's temp folder.")
        return "\n".join(out)

    def whole(self, names: list[str]) -> str:
        """The plan as the user reads it in the team chat."""
        return "\n".join(f"- **{names[i]}:** " + ", ".join(f["path"] for f in part) for i, part in enumerate(self.parts) if part)

    def ready(self, done: set[int]) -> list[str]:
        """The files that can be tried now: their part has ended, and so has the part of everything they use."""
        ok: dict[str, bool] = {}

        def good(p: str, way: tuple = ()) -> bool:
            if p not in ok:
                ok[p] = self.at[p] in done and all(good(u, (*way, p)) for x in self.row[p]["uses"] if (u := self.find(x)) and u not in way and u != p)
            return ok[p]
        return [self.row[p]["path"] for p in self.at if good(p)]

    def loose(self, files) -> list[str]:
        """Files the team has made that stand in nobody's plan."""
        return [f for f in files if norm(self.root, f).casefold() not in self.at] if self else []


# ---- one model alone ------------------------------------------------------------------------------------------------------
def for_one(root, files) -> tuple[list[dict], str]:
    """(the plan, what is missing in it) of a model that does the whole job itself (todo files=)."""
    plan = Plan(root, [{"title": "you", "files": files}])
    return plan.parts[0], "\n".join(f"- {x}" for x in plan.lost())


def as_lines(files: list[dict], root) -> str:
    """The plan of one model for its working memory: what is written already is on the code map, so only what is still to come keeps its text."""
    out = []
    for f in files:
        there = (Path(root) / f["path"]).is_file()
        out.append(f"- [{'x' if there else ' '}] {f['path']}" + ("" if there else (f": gives {f['gives']}" if f["gives"] else "") + (f" | uses {', '.join(f['uses'])}" if f["uses"] else "")))
    return "\n".join(out)
