"""Cut-off file writes are staged, never written into the target file.

A write cut by an output limit, a dropped connection or a power cut used to go straight into the file: an existing,
working file was replaced by (or extended with) half of a rewrite until the model continued it, and when it never did,
the project was left broken. Now the written part goes to `.aiiq/partial/<path>.part` with a small record (the mode
and the sha256 of the target as it was). The target keeps its working content. The model's continuation commits
`base + saved part + continuation` in one atomic, verified write, and only if the target is still the version the part
was cut from (otherwise nothing is overwritten and the model is told). A part that is never continued stays aside,
listed in the task's status, and can be discarded.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from . import safe_io

STAGE_DIR = Path(".aiiq") / "partial"


def _sha(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""
    except OSError:
        return "?"


def stage_file(root, rel: str) -> Path:
    return Path(root) / STAGE_DIR / (rel.replace("\\", "/").strip("/").replace("/", "__") + ".part")


def _meta_file(stage: Path) -> Path:
    return stage.with_name(stage.name + ".json")


def load(root, rel: str) -> dict | None:
    """The staged part of `rel` with its record, or None."""
    stage = stage_file(root, rel)
    try:
        meta = json.loads(_meta_file(stage).read_text(encoding="utf-8"))
        meta["text"] = stage.read_text(encoding="utf-8")
        meta["stage"] = stage
        return meta
    except (OSError, ValueError):
        return None


def save(root, rel: str, text: str, mode: str, base_sha: str) -> Path:
    """Stage `text` (mode: new / append / rewrite) for `rel`, cut from the target whose sha256 was `base_sha`."""
    stage = stage_file(root, rel)
    stage.parent.mkdir(parents=True, exist_ok=True)
    safe_io.atomic_write_text(stage, text)
    safe_io.atomic_write_text(_meta_file(stage), json.dumps(
        {"path": rel, "mode": mode, "base_sha": base_sha, "chars": len(text),
         "sha": hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest(), "t": time.time()}))
    return stage


def drop(root, rel: str) -> None:
    stage = stage_file(root, rel)
    for p in (stage, _meta_file(stage)):
        try:
            p.unlink(missing_ok=True)
        except OSError:
            pass


def pending(root) -> list[dict]:
    """Every staged part under root that was never committed (for the task's status)."""
    out = []
    folder = Path(root) / STAGE_DIR
    if folder.is_dir():
        for meta_file in sorted(folder.glob("*.part.json")):
            try:
                meta = json.loads(meta_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            out.append({"path": meta.get("path"), "chars": meta.get("chars", 0), "mode": meta.get("mode"),
                        "stage": str(meta_file.with_suffix("").relative_to(Path(root))).replace("\\", "/")})
    return out


def valid(meta: dict, target: Path) -> bool:
    """The staged text is intact and the target is still the version it was cut from."""
    text = meta.get("text") or ""
    intact = hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest() == meta.get("sha")
    return intact and _sha(target) == (meta.get("base_sha") or "")


def target_sha(target: Path) -> str:
    return _sha(target)
