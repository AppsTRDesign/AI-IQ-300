"""One pool of local models: whichever program downloaded a GGUF file, every local program of this computer can use it.

Found: Ollama's store (manifests + blobs), LM Studio's download folder, the llama.cpp and Hugging Face caches, and the
folders the user adds (settings "model_pool"). The same file seen in two places counts once (its file id decides).

Nothing is copied. Each program gets the file where it looks for models:
  - llama.cpp and Colibri are started by the app with the file's own path;
  - LM Studio reads <its models folder>/<publisher>/<model>/<file>.gguf, so the app makes a hard link there. A hard link
    cannot cross drives: then the link is made next to the source ("aiiq-links") and a junction points LM Studio at it
    (macOS / Linux: symbolic links);
  - Ollama takes a file whose SHA-256 is already in its blobs folder ("using existing layer"): a hard link under that
    name, then /api/create. Ollama removes unused blobs when it starts, so the link is made while it runs. On another
    drive Windows has no link Ollama accepts: the pool says so and offers a copy, which only the user starts.

A model deleted in the program that downloaded it leaves the pool: its links go too, so the disk space really comes
back. One the user removed from Ollama's list is not put back there.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import sys
import threading
import time
from pathlib import Path

import httpx

from ..config import DATA_DIR, load_settings

STATE = DATA_DIR / "model_pool.json"
LINKS = "aiiq-links"  # folder beside the source files (same drive) that holds the hard links
SHARED = "aiiq"  # the "publisher" folder in LM Studio's models folder
_LOCK = threading.RLock()
_SCAN: tuple[float, list[dict]] = (0.0, [])
_HEAD: dict[tuple, dict] = {}
_PART = re.compile(r"-(\d{5})-of-(\d{5})$")


def enabled() -> bool:
    return (load_settings().get("model_pool") or {}).get("enabled", True) is not False


def _state() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save(state: dict) -> None:
    try:
        tmp = STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=1, ensure_ascii=False), encoding="utf-8")
        tmp.replace(STATE)
    except OSError:
        pass


# ---------------------------------------------------------------- what a GGUF file says about itself
def header(path: Path) -> dict:
    """The metadata of a GGUF file (architecture, window, chat template ...); long lists (the vocabulary) are skipped.
    {} when it is no GGUF file."""
    try:
        st = path.stat()
        key = (str(path), st.st_size, st.st_mtime_ns)
        if key not in _HEAD:
            _HEAD[key] = _read_header(path)
        return _HEAD[key]
    except (OSError, struct.error, ValueError, MemoryError):
        return {}


_FIXED = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d"}


def _read_header(path: Path) -> dict:
    out: dict = {}
    with open(path, "rb", buffering=1 << 20) as f:
        if f.read(4) != b"GGUF":
            return out
        f.read(4)

        def num(fmt: str):
            return struct.unpack(fmt, f.read(struct.calcsize(fmt)))[0]

        def text() -> bytes:
            return f.read(num("<Q"))

        _tensors, count = num("<Q"), num("<Q")
        for _ in range(min(count, 4096)):
            name, kind = text().decode("utf-8", "replace"), num("<I")
            if kind == 8:
                out[name] = text().decode("utf-8", "replace")
            elif kind == 9:
                inner, n = num("<I"), num("<Q")
                if inner == 8:
                    for _i in range(n):
                        f.seek(num("<Q"), 1)
                elif inner in _FIXED:
                    size = struct.calcsize(_FIXED[inner])
                    if n <= 1024:  # per-layer numbers
                        out[name] = [num(_FIXED[inner]) for _i in range(n)]
                    else:
                        f.seek(size * n, 1)
                else:
                    break
            elif kind in _FIXED:
                out[name] = num(_FIXED[kind])
            else:
                break
    return out


def _head_value(meta: dict, suffix: str):
    return next((v for k, v in meta.items() if k.endswith(suffix) and not k.startswith("tokenizer.")), None)


# ---------------------------------------------------------------- where the programs keep their models
def lmstudio_dir() -> Path | None:
    """LM Studio's models folder (the user can move it in LM Studio: settings.json "downloadsFolder")."""
    home = Path.home() / ".lmstudio"
    try:
        raw = json.loads((home / "settings.json").read_text(encoding="utf-8")).get("downloadsFolder")
    except (OSError, ValueError):
        raw = None
    if raw:
        return Path(raw)
    return home / "models" if home.is_dir() else None


def _cache_dirs() -> list[tuple[str, Path]]:
    home = Path.home()
    hf = Path(os.environ.get("HF_HUB_CACHE") or Path(os.environ.get("HF_HOME") or home / ".cache" / "huggingface") / "hub")
    own = os.environ.get("LLAMA_CACHE")
    if not own:
        own = (Path(os.environ.get("LOCALAPPDATA") or home) / "llama.cpp" if sys.platform == "win32" else
               home / "Library" / "Caches" / "llama.cpp" if sys.platform == "darwin" else home / ".cache" / "llama.cpp")
    return [("llamacpp", Path(own)), ("huggingface", hf)]


def user_dirs() -> list[Path]:
    return [Path(str(p)).expanduser() for p in (load_settings().get("model_pool") or {}).get("folders") or [] if str(p).strip()]


def _ollama_entries() -> list[dict]:
    from .local_runtime import models_dir
    root = models_dir()
    out = []
    for base in (root / "manifests-v2", root / "manifests"):
        for f in sorted(base.rglob("*")) if base.is_dir() else []:
            if not f.is_file():
                continue
            try:
                layers = json.loads(f.read_text(encoding="utf-8")).get("layers") or []
            except (OSError, ValueError, AttributeError):
                continue
            blobs = {kind: [root / "blobs" / str(x.get("digest")).replace(":", "-") for x in layers
                            if str(x.get("mediaType")).endswith(f"image.{kind}")] for kind in ("model", "projector")}
            if len(blobs["model"]) != 1 or not blobs["model"][0].is_file():
                continue  # split or cloud model, unknown layout
            rel = f.relative_to(base).parts  # <host>/library/<name>/<tag> or <host>/<user>/<name>/<tag>
            if len(rel) < 3:
                continue
            name = rel[-2] if rel[-3] == "library" else "/".join(rel[1:-1])
            if any(e["id"] == f"{name}:{rel[-1]}" for e in out):
                continue
            proj = next((p for p in blobs["projector"] if p.is_file()), None)
            out.append({"id": f"{name}:{rel[-1]}", "path": blobs["model"][0], "source": "ollama", "root": root, "mmproj": proj})
    return out


def _file_entries(source: str, root: Path) -> list[dict]:
    if not root.is_dir():
        return []
    out = []
    hub = source == "huggingface"
    for top, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in (LINKS, "blobs", ".locks") and not (Path(top) == root and d == SHARED)
                   and not (hub and Path(top) == root and not d.startswith("models--"))]
        ggufs = [n for n in files if n.lower().endswith(".gguf")]
        proj = next((Path(top) / n for n in sorted(ggufs) if "mmproj" in n.lower()), None)
        for n in sorted(ggufs):
            stem = n[:-5]
            part = _PART.search(stem)
            if "mmproj" in n.lower() or (part and part[1] != "00001"):
                continue
            p = Path(top) / n
            parts = [p]
            if part:
                parts = [p.with_name(f"{stem[:part.start()]}-{i:05d}-of-{part[2]}.gguf") for i in range(1, int(part[2]) + 1)]
                if not all(x.is_file() for x in parts):
                    continue  # still being downloaded
            out.append({"id": _PART.sub("", stem), "path": p, "source": source, "root": root, "mmproj": proj, "parts": parts})
    return out


def _file_id(p: Path) -> tuple:
    st = p.stat()
    return (st.st_dev, st.st_ino) if st.st_ino else (str(p.resolve()),)


def scan(fresh: bool = False) -> list[dict]:
    """Every chat model file on this computer: id, path, parts, size, source, root, mmproj, arch, context, kv."""
    global _SCAN
    if not fresh and time.monotonic() - _SCAN[0] < 5:
        return _SCAN[1]
    from .memguard import kv_per_token
    from .providers import NOT_CHAT
    ours = {v.get("name") for v in (_state().get("ollama") or {}).values() if not v.get("copy")}
    ollama = _ollama_entries()
    found = [e for e in ollama if e["id"] not in ours]
    if enabled():
        if lms := lmstudio_dir():
            found += _file_entries("lmstudio", lms)
        for source, d in _cache_dirs():
            found += _file_entries(source, d)
        for d in user_dirs():
            found += _file_entries("folder", d)
    found += [e for e in ollama if e["id"] in ours]  # what the pool itself put into Ollama never names the model
    out, files, names = [], set(), set()
    for e in found:
        try:
            fid = _file_id(e["path"])
            parts = e.setdefault("parts", [e["path"]])
            size = sum(p.stat().st_size for p in parts)
        except OSError:
            continue
        if fid in files or (e["source"] != "ollama" and NOT_CHAT.search(e["id"])):
            continue
        meta = header(e["path"])
        if not meta or meta.get("general.architecture") in (None, "clip"):
            continue
        files.add(fid)
        n, name = 2, e["id"]
        while e["id"].lower() in names:
            e["id"], n = f"{name}-{n}", n + 1
        names.add(e["id"].lower())
        out.append({**e, "file": fid, "size": size, "arch": meta["general.architecture"],
                    "context": _head_value(meta, ".context_length"), "kv": kv_per_token(meta)})
    _SCAN = (time.monotonic(), out)
    return out


def find(model: str) -> dict | None:
    rows = scan()
    return next((e for e in rows if e["id"] == model), None) or next((e for e in rows if e["id"] == f"{model}:latest"), None)


def signature() -> str:
    """Changes when a model file comes or goes."""
    return hashlib.sha1(repr(sorted((e["id"], e["size"]) for e in scan())).encode()).hexdigest()[:8]


def _remember(model_id: str, e: dict) -> str:
    """The app's own records of a model (its family, call form, thinking switch) from its file. Returns its template."""
    from .families import learn_model
    meta = header(e["path"])
    template = str(meta.get("tokenizer.chat_template") or "")
    learn_model(model_id, template, {"family": e["arch"]}, {k: v for k, v in meta.items() if not k.startswith("tokenizer.")})
    return template


def named(name: str) -> dict | None:
    """The pool's entry of a model as a program names it (LM Studio: without the tag or the quantization)."""
    plain = lambda s: re.sub(r"[^a-z0-9]+", "", s.removesuffix(":latest").lower())  # noqa: E731
    key = plain(name.rsplit("/", 1)[-1])
    rows = [e for e in scan() if plain(e["id"].rsplit("/", 1)[-1]).startswith(key)] if key else []
    return min(rows, key=lambda x: len(x["id"]), default=None)


def learn_as(provider: str, name: str) -> None:
    """The same for a program that lists the file under its own name."""
    if e := named(name):
        _remember(f"{provider}:{name}", e)


def learn(provider: str, e: dict) -> dict:
    """What the file says, for the app's own records and the model list."""
    from . import template_facts
    from .providers import infer_caps
    template = _remember(f"{provider}:{e['id']}", e)
    facts = template_facts.of(f"{provider}:{e['id']}")
    caps = infer_caps(e["id"])
    if template:
        caps["tools"] = caps.get("tools") or ("tools" in template) or None
        caps["thinking"] = bool(facts.get("off") or facts.get("effort") or "<think>" in template)
    caps["vision"] = False  # llama-server and Colibri are started without the picture part (mmproj), whatever the name says
    return {"context": e["context"], "kv_per_token": e["kv"], **caps}


# ---------------------------------------------------------------- links for LM Studio
def _safe(name: str) -> str:
    return re.sub(r"[^\w.-]+", "-", name.removesuffix(":latest")).strip("-.") or "model"


def _link_file(src: Path, dst: Path) -> None:
    """One more name for the same file, never a copy."""
    if dst.exists():
        if _file_id(dst) == _file_id(src):
            return
        dst.unlink()
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dst)
    except OSError:
        os.symlink(src, dst)


def _drop_dir(d: Path) -> None:
    """Removes a model folder this module made: a junction itself, never what it points at; in a real folder only the
    links it holds."""
    if os.path.isjunction(d):
        os.rmdir(d)
        return
    for f in list(d.iterdir()) if d.is_dir() else []:
        if f.suffix == ".gguf":
            f.unlink()
    if d.is_dir():
        d.rmdir()


def _link_names(e: dict) -> list[tuple[Path, str]]:
    base = _safe(e["id"])
    out = [(p, f"{base}{m[0] if (m := _PART.search(p.stem)) else ''}.gguf") for p in e["parts"]]
    return out + ([(e["mmproj"], f"mmproj-{base}.gguf")] if e.get("mmproj") else [])


def link_lmstudio(rows: list[dict], state: dict) -> dict[str, str]:
    """The other programs' files for LM Studio. Returns {model id: why not} for those that could not be linked."""
    home, why = lmstudio_dir(), {}
    links: dict = state.setdefault("lmstudio", {})
    if home is None:
        return why
    shared = home / SHARED
    want = {f"{_safe(e['id'])}-GGUF": e for e in rows if e["source"] != "lmstudio"} if enabled() else {}
    for name in [n for n in links if n not in want or links[n]["src"] != str(want[n]["path"])]:
        rec = links[name]
        if name not in want and enabled() and not Path(rec["root"]).is_dir():
            continue  # its drive is not connected now
        try:
            if os.path.lexists(shared / name):
                _drop_dir(shared / name)
            if rec.get("at"):
                _drop_dir(Path(rec["at"]))
                if not any(Path(rec["at"]).parent.iterdir()):
                    Path(rec["at"]).parent.rmdir()
            links.pop(name)
        except OSError:
            pass  # the model is loaded right now: the next round removes it
    for name, e in want.items():
        try:
            if name in links and all((shared / name / n).exists() for _p, n in _link_names(e)):
                continue
            at = None
            if sys.platform == "win32" and os.path.splitdrive(e["path"])[0].lower() != os.path.splitdrive(home.resolve())[0].lower():
                at = Path(e["root"]) / LINKS / name
            for src, n in _link_names(e):
                _link_file(src, (at or shared / name) / n)
            if at and os.path.lexists(shared / name) and os.path.realpath(shared / name) != os.path.realpath(at):
                _drop_dir(shared / name)  # made by an earlier data folder, or its store has moved
            if at and not os.path.lexists(shared / name):
                import _winapi
                shared.mkdir(parents=True, exist_ok=True)
                _winapi.CreateJunction(str(at), str(shared / name))
            links[name] = {"src": str(e["path"]), "root": str(e["root"]), "at": str(at) if at else ""}
        except OSError as err:
            why[e["id"]] = str(err)[:200]
    return why


# ---------------------------------------------------------------- Ollama
def _key(p: Path) -> str:
    """The file itself, whatever it is called. Not its time: Ollama sets that anew on a blob it takes over, which is the
    same file here, and the pool then took its own model for an unknown one."""
    return "|".join(str(x) for x in (*_file_id(p), p.stat().st_size))


def _digest(p: Path, state: dict) -> str:
    """SHA-256 of a model file (about 30 s for 20 GB), kept for the next time."""
    known = state.setdefault("sha256", {})
    if (k := _key(p)) not in known:
        with open(p, "rb") as f:
            known[k] = hashlib.file_digest(f, "sha256").hexdigest()
    return known[k]


def _ollama_url() -> str:
    cfg = (load_settings().get("providers") or {}).get("ollama") or {}
    return (cfg.get("base_url") or "http://127.0.0.1:11434").rstrip("/") if cfg.get("enabled") else ""


def share_with_ollama(rows: list[dict], state: dict, only: str = "", copy: bool = False) -> dict[str, str]:
    """Models other programs downloaded, added to Ollama's list. Returns {model id: why not}: "other_disk" (a copy is
    needed), "removed" (the user took it off Ollama's list) or what Ollama said."""
    from .local_runtime import models_dir
    why: dict[str, str] = {}
    url, root = _ollama_url(), models_dir()
    reg: dict = state.setdefault("ollama", {})
    if not url or not re.search(r"//(?:localhost|127\.|\[::1\])", url):
        return why
    try:
        with httpx.Client(timeout=httpx.Timeout(3600, connect=2)) as c:
            have = {m["name"].lower() for m in c.get(f"{url}/api/tags", timeout=5).json().get("models") or []}
            for key, rec in list(reg.items()):
                gone = not Path(rec["src"]).exists() and Path(rec["root"]).is_dir()
                if (gone or not enabled()) and not rec.get("copy"):
                    if rec["name"].lower() in have:  # deleted where it was downloaded: its other name goes too
                        c.request("DELETE", f"{url}/api/delete", json={"model": rec["name"]})
                    reg.pop(key)
            for e in rows if enabled() else []:
                if e["source"] == "ollama" or len(e["parts"]) > 1 or (only and e["id"] != only):
                    if len(e["parts"]) > 1:
                        why[e["id"]] = "split"
                    continue
                key = _key(e["path"])
                if (rec := reg.get(key)) and not only:
                    if rec["name"].lower() not in have:
                        why[e["id"]] = "removed"
                    continue
                files = [e["path"], *([e["mmproj"]] if e.get("mmproj") else [])]
                here = os.stat(root).st_dev if root.is_dir() else None
                if not copy and any(p.stat().st_dev != here for p in files):
                    why[e["id"]] = "other_disk"
                    continue
                if (said := (state.get("ollama_said") or {}).get(key)) and not only:
                    why[e["id"]] = said
                    continue
                if not only and time.time() - e["path"].stat().st_mtime < 60:
                    why[e["id"]] = "waiting"  # it may still be written: the next round (localservers.watch)
                    continue
                body, made = {"model": f"{_safe(e['id'])}:latest", "files": {}}, []
                for p in files:
                    d = _digest(p, state)
                    blob = root / "blobs" / f"sha256-{d}"
                    if not blob.exists():
                        if copy:
                            with open(p, "rb") as f:
                                c.post(f"{url}/api/blobs/sha256:{d}", content=iter(lambda f=f: f.read(8 << 20), b"")).raise_for_status()
                        else:
                            os.link(p, blob)
                            made.append(blob)
                    body["files"][p.name if p.suffix == ".gguf" else f"{p.name}.gguf"] = f"sha256:{d}"
                r = c.post(f"{url}/api/create", json=body)
                if r.status_code >= 400 or '"error"' in r.text:
                    said = re.search(r'"error"\s*:\s*"((?:[^"\\]|\\.)*)"', r.text)
                    why[e["id"]] = state.setdefault("ollama_said", {})[key] = (said[1] if said else r.text)[-200:]
                    for blob in made:
                        blob.unlink(missing_ok=True)
                    continue
                reg[key] = {"name": body["model"], "src": str(e["path"]), "root": str(e["root"]), "copy": copy}
                (state.get("ollama_said") or {}).pop(key, None)
                _save(state)
    except (httpx.HTTPError, OSError, ValueError, KeyError) as err:
        if only:
            why[only] = str(err)[:200]
    return why


# ---------------------------------------------------------------- together
_WHY: dict[str, dict[str, str]] = {"lmstudio": {}, "ollama": {}}


def sync(only: str = "", copy: bool = False) -> None:
    """Every program sees every model (blocking: call it from a worker thread)."""
    with _LOCK:
        state, rows = _state(), scan(fresh=True)
        _WHY["lmstudio"] = link_lmstudio(rows, state)
        _save(state)
        said = share_with_ollama(rows, state, only, copy)
        _WHY["ollama"] = {**_WHY["ollama"], **said} if only else said
        if only and not said.get(only):
            _WHY["ollama"].pop(only, None)
        _save(state)
        scan(fresh=True)


def overview() -> dict:
    """For Settings > Providers: each model, who downloaded it, and which program can use it (or why not)."""
    from . import colibri
    from .local_runtime import models_dir
    rows, st = scan(fresh=True), _state()
    reg, linked, known = st.get("ollama") or {}, st.get("lmstudio") or {}, colibri.families()
    out, listed = [], {e["id"].lower() for e in _ollama_entries()}
    for e in rows:
        rec = reg.get(_key(e["path"]))
        in_ollama = e["source"] == "ollama" or bool(rec and rec["name"].lower() in listed)
        in_lms = e["source"] == "lmstudio" or f"{_safe(e['id'])}-GGUF" in linked
        out.append({"id": e["id"], "path": str(e["path"]), "size": e["size"], "source": e["source"], "arch": e["arch"],
                    "ollama": "" if in_ollama else "off" if not _ollama_url() else "removed" if rec else
                    _WHY["ollama"].get(e["id"]) or "waiting",
                    "lmstudio": "" if in_lms else _WHY["lmstudio"].get(e["id"]) or "waiting", "llamacpp": "",
                    "colibri": "" if not known or e["arch"] in known else "family"})
    dirs = [("ollama", models_dir()), ("lmstudio", lmstudio_dir()), *_cache_dirs()]
    return {"enabled": enabled(), "models": out, "folders": [str(p) for p in user_dirs()],
            "places": [{"source": s, "path": str(p)} for s, p in dirs if p and p.is_dir()]}
