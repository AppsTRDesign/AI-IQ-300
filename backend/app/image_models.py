"""Local image models for stable-diffusion.cpp (data/bin/sdcpp): searched on Hugging Face, installed, chosen, tried and removed.

SD-Turbo comes with the engine; every other model is a folder data/bin/sdcpp/models/<id>/ with its model.json. A family says how a
model is run: Stable Diffusion checkpoints are one whole file, FLUX and Z-Image are the picture network plus text encoder and
decoder files, which models share (models/_shared). A single .safetensors / .gguf checkpoint put into data/bin/sdcpp by hand is
found too. Only .safetensors and .gguf are taken: other formats can run code when they are opened.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import shutil
import tempfile
import time
from pathlib import Path

import httpx

from .config import DATA_DIR, atomic_write, load_settings
from .toolchain import SD_HOME, sd_exe

MODELS = SD_HOME / "models"
SHARED = MODELS / "_shared"
TESTS = DATA_DIR / "image_tests"
HF = "https://huggingface.co"
UA = {"User-Agent": "AI-IQ-300 (local image models)"}
KEEP_TESTS = 12

AE = ("vae", "second-state/FLUX.1-schnell-GGUF", "ae.safetensors")
QWEN = ("llm", "unsloth/Qwen3-4B-GGUF", "Qwen3-4B-Q4_0.gguf")
# base: words of the base model's name that tell the family; full: the file is a whole checkpoint (-m)
FAMILIES: dict[str, dict] = {
    "sd1": {"name": "Stable Diffusion 1.5", "base": ("stable-diffusion-v1", "dreamshaper-8", "sd-1.5", "sd1.5"), "full": (1.4, 8), "px": 512},
    "sd2": {"name": "Stable Diffusion 2", "base": ("stable-diffusion-2", "sd-turbo"), "full": (1.4, 8), "px": 512},
    "sdxl": {"name": "SDXL", "base": ("stable-diffusion-xl", "sdxl"), "full": (6, 8), "px": 1024},
    "flux": {"name": "FLUX.1", "base": ("flux.1-schnell", "flux.1-dev"), "px": 1024,
             "with": (AE, ("clip_l", "second-state/FLUX.1-schnell-GGUF", "clip_l.safetensors"), ("t5xxl", "second-state/FLUX.1-schnell-GGUF", "t5xxl-Q4_0.gguf"))},
    "flux2": {"name": "FLUX.2 klein 4B", "base": ("flux.2-klein-4b",), "px": 1024,
              "with": (("vae", "Comfy-Org/flux2-klein-4B", "split_files/vae/flux2-vae.safetensors"), QWEN)},
    "zimage": {"name": "Z-Image", "base": ("z-image-turbo",), "px": 1024, "with": (AE, QWEN)},
}
TURBO = {"id": "sd-turbo", "name": "SD-Turbo", "family": "sd2", "file": "sd_turbo.safetensors", "repo": "stabilityai/sd-turbo", "steps": 1, "cfg": 1.0,
         "sampler": "euler_a", "px": 512, "licence": "stabilityai community"}
# Tried ways to start with, best for a computer without a strong graphics card first; note = the text key in the language files
GOOD = [
    {"repo": "Lykon/dreamshaper-8-lcm", "file": "DreamShaper8_LCM.safetensors", "family": "sd1", "name": "DreamShaper 8 LCM", "note": "im_n_dream"},
    {"repo": "leejet/FLUX.2-klein-4B-GGUF", "file": "flux-2-klein-4b-Q4_0.gguf", "family": "flux2", "name": "FLUX.2 klein 4B", "note": "im_n_flux2"},
    {"repo": "leejet/Z-Image-Turbo-GGUF", "file": "z_image_turbo-Q4_0.gguf", "family": "zimage", "name": "Z-Image Turbo", "note": "im_n_zimage"},
    {"repo": "ByteDance/SDXL-Lightning", "file": "sdxl_lightning_4step.safetensors", "family": "sdxl", "name": "SDXL Lightning", "note": "im_n_sdxl"},
    {"repo": "leejet/FLUX.1-schnell-gguf", "file": "flux1-schnell-q4_0.gguf", "family": "flux", "name": "FLUX.1 schnell", "note": "im_n_flux"},
]
NOT_WHOLE = re.compile(r"lora|inpaint|refiner|vae|controlnet|control_net|unet|text_encoder|clip|t5|adapter|safety|upscal|embedding|mmproj", re.I)
JOB: dict = {"state": "idle"}  # the one download: {state, id, name, done, total, error}
_task: asyncio.Task | None = None


class ModelError(RuntimeError):
    pass


def _run_of(family: str, name: str) -> dict:
    """Steps, guidance and sampler a model is made for, told by its family and its name."""
    n = name.lower()
    px = FAMILIES[family]["px"]
    if family == "zimage":
        return {"steps": 8, "cfg": 1.0, "sampler": "euler", "px": px}
    if family == "flux2":
        return {"steps": 4, "cfg": 1.0, "sampler": "euler", "px": px}
    if family == "flux":
        return {"steps": 4 if "schnell" in n else 20, "cfg": 1.0, "sampler": "euler", "px": px}
    if re.search(r"sd[ _-]?xl[ _-]turbo", n):  # made for 512 px and no guidance
        return {"steps": 4, "cfg": 1.0, "sampler": "euler_a", "px": 512}
    if m := re.search(r"(?<!\d)(\d+)[ _-]?steps?", n):
        few = max(1, min(50, int(m.group(1))))
        return {"steps": few, "cfg": 1.0 if few <= 8 else 6.0, "sampler": "euler", "px": px, **({"scheduler": "sgm_uniform"} if few <= 8 else {})}
    if "lcm" in n:
        return {"steps": 6, "cfg": 1.5, "sampler": "lcm", "px": px}
    if "turbo" in n:
        return {"steps": 1 if family == "sd2" else 6, "cfg": 1.0 if family == "sd2" else 2.0, "sampler": "euler_a", "px": px}
    if re.search(r"lightning|hyper", n):
        return {"steps": 8, "cfg": 1.0, "sampler": "euler", "scheduler": "sgm_uniform", "px": px}
    return {"steps": 20, "cfg": 7.0 if family != "sdxl" else 6.0, "sampler": "euler_a", "px": px}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:70] or "model"


def _bytes(m: dict) -> int:
    return sum(p.stat().st_size for p in m["files"].values() if p.is_file())


def installed() -> list[dict]:
    """Every model that can run now, SD-Turbo first; files: {sd-cli option: path}."""
    out = []
    if (f := SD_HOME / TURBO["file"]).is_file():
        out.append({**TURBO, "files": {"model": f}})
    if SD_HOME.is_dir():
        for f in sorted(SD_HOME.iterdir()):  # a checkpoint the user put here
            if f.suffix.lower() in (".safetensors", ".gguf") and f.name != TURBO["file"] and f.stat().st_size > 1.4e9:
                fam = _family_of([f.stem]) or ("sdxl" if f.stat().st_size > 6e9 else "sd1")
                if "full" in FAMILIES[fam]:
                    out.append({"id": _slug(f.stem), "name": f.stem, "family": fam, "file": f.name, "repo": "", "own": True, **_run_of(fam, f.stem), "files": {"model": f}})
    for j in sorted(MODELS.glob("*/model.json")):
        try:
            m = json.loads(j.read_text(encoding="utf-8"))
            files = {k: (MODELS / v).resolve() for k, v in m["files"].items()}
        except (OSError, ValueError, KeyError, AttributeError):
            continue
        if m.get("family") in FAMILIES and all(p.is_relative_to(MODELS.resolve()) and p.is_file() for p in files.values()):
            out.append({**m, "id": j.parent.name, "files": files})
    try:
        own = json.loads((MODELS / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        own = {}
    return [{**m, **(own.get(m["id"]) or {})} for m in out]


def chosen(mid: str = "") -> dict | None:
    have = installed()
    want = mid or (load_settings().get("media") or {}).get("local_model") or ""
    return next((m for m in have if m["id"] == want), None if mid else have[0] if have else None)


def ready() -> bool:
    return bool(sd_exe() and chosen())


def need_ram(m: dict) -> int:
    return int(_bytes(m) * 1.1 + 1.3e9)


def view() -> dict:
    import psutil
    now = chosen() or {}
    return {"installed": bool(sd_exe()), "chosen": now.get("id") or "", "first": bool((load_settings().get("media") or {}).get("local_first")),
            "enabled": "local_sd" not in ((load_settings().get("media") or {}).get("disabled") or []),
            "folder": str(SD_HOME), "free_disk": _free_disk(), "free_ram": psutil.virtual_memory().available, "job": JOB, "tests": tests(),
            "models": [{**{k: v for k, v in m.items() if k != "files"}, "family_name": FAMILIES[m["family"]]["name"], "bytes": _bytes(m), "ram": need_ram(m),
                        "files": sorted(p.name for p in m["files"].values()), "removable": m["id"] != "sd-turbo" and not m.get("own")} for m in installed()]}


def _free_disk() -> int:
    d = SD_HOME
    while not d.exists():
        d = d.parent
    return shutil.disk_usage(d).free


def tune(mid: str, patch: dict) -> None:
    """The user's own steps, guidance and size of a model."""
    if not chosen(mid):
        raise ModelError(f"no local image model {mid}")
    limits = {"steps": (1, 60, int), "cfg": (0.0, 20.0, float), "px": (256, 1536, int)}
    f = MODELS / "settings.json"
    try:
        own = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        own = {}
    if patch.get("reset"):
        own.pop(mid, None)
    for k, (lo, hi, kind) in limits.items():
        if patch.get(k) is not None:
            v = max(lo, min(hi, kind(patch[k])))
            own.setdefault(mid, {})[k] = round(v / 64) * 64 if k == "px" else v
    MODELS.mkdir(parents=True, exist_ok=True)
    atomic_write(f, json.dumps(own, indent=1))


# ---------------------------------------------------------------- search
def _family_of(names) -> str:
    text = " ".join(str(n) for n in names if n).lower().replace("_", "-")
    for fam in ("flux2", "zimage", "flux", "sdxl", "sd2", "sd1"):
        if any(b in text for b in FAMILIES[fam]["base"]):
            return fam
    # no base model named: the kind of program it was made for tells it
    return "sdxl" if "diffusers:stablediffusionxlpipeline" in text else "sd1" if "diffusers:stablediffusionpipeline" in text else ""


def _files_of(d: dict, fam: str) -> list[dict]:
    lo, hi = FAMILIES[fam].get("full") or (1.4, 60)
    out = []
    for s in d.get("siblings") or []:
        name, size = s.get("rfilename") or "", s.get("size") or 0
        if "/" in name and "full" in FAMILIES[fam] or not name.endswith((".safetensors", ".gguf") if "full" in FAMILIES[fam] else ".gguf"):
            continue
        if NOT_WHOLE.search(name) or not lo * 1e9 <= size <= hi * 1e9 or not (s.get("lfs") or {}).get("sha256"):
            continue
        out.append({"file": name, "bytes": size})
    return sorted(out, key=lambda x: x["bytes"])[:12]


async def _repo(c: httpx.AsyncClient, repo: str) -> dict:
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ModelError("a model's address is owner/name")
    r = await c.get(f"{HF}/api/models/{repo}", params={"blobs": "true"})
    if r.status_code != 200:
        raise ModelError(f"Hugging Face: {repo}: HTTP {r.status_code}")
    return r.json()


def _row(d: dict, known: dict | None = None) -> dict | None:
    card = d.get("cardData") or {}
    base = card.get("base_model") or []
    fam = (known or {}).get("family") or _family_of([d.get("id"), *([base] if isinstance(base, str) else base), *(d.get("tags") or [])])
    if not fam or not (files := _files_of(d, fam)):
        return None
    if known:
        files = [f for f in files if f["file"] == known["file"]] + [f for f in files if f["file"] != known["file"]]
    shared = [f for f in FAMILIES[fam].get("with", ()) if not (SHARED / Path(f[2]).name).is_file()]
    return {"repo": d["id"], "name": (known or {}).get("name") or d["id"].split("/")[-1], "family": fam, "family_name": FAMILIES[fam]["name"], "files": files,
            "extra": len(shared), "licence": str(card.get("license_name") or card.get("license") or ""), "gated": bool(d.get("gated")),
            "downloads": d.get("downloads") or 0, "note": (known or {}).get("note") or "", "url": f"{HF}/{d['id']}"}


async def search(q: str = "") -> list[dict]:
    """Without words the tried ones; with words Hugging Face's text-to-image models this engine can run."""
    async with httpx.AsyncClient(timeout=30, follow_redirects=True, headers=UA) as c:
        gate = asyncio.Semaphore(6)

        async def one(repo: str, known: dict | None = None):
            async with gate:
                try:
                    return _row(await _repo(c, repo), known)
                except (ModelError, httpx.HTTPError, ValueError):
                    return None
        if not q.strip():
            rows = await asyncio.gather(*(one(g["repo"], g) for g in GOOD))
        else:
            q = q.strip()[:80].removeprefix(HF + "/")
            if re.fullmatch(r"[\w.-]+/[\w.-]+", q):
                found = [q]
            else:
                r = await c.get(f"{HF}/api/models", params=[("search", q), ("pipeline_tag", "text-to-image"), ("sort", "downloads"), ("limit", "40"),
                                                          ("expand[]", "cardData"), ("expand[]", "tags"), ("expand[]", "downloads")])
                r.raise_for_status()
                found = [d["id"] for d in r.json() if not re.search(r"nsfw|not-for-all-audiences", " ".join([d["id"], *(d.get("tags") or [])]), re.I) and _family_of([d["id"], *(d.get("tags") or [])])][:20]
            rows = await asyncio.gather(*(one(x) for x in found))
    return [r for r in rows if r]


# ---------------------------------------------------------------- install, remove
async def _fetch(c: httpx.AsyncClient, repo: str, name: str, meta: dict, to: Path) -> None:
    """One file, checked against the SHA-256 Hugging Face publishes; a broken download goes on where it stopped."""
    want = next(((s.get("lfs") or {}).get("sha256") for s in meta.get("siblings") or [] if s.get("rfilename") == name), None)
    if not want:
        raise ModelError(f"{name} is not in {repo} any more")
    if to.is_file():
        JOB["done"] += to.stat().st_size
        return
    to.parent.mkdir(parents=True, exist_ok=True)
    part, sha = to.with_name(to.name + ".part"), hashlib.sha256()

    def old() -> int:
        n = 0
        if part.is_file():
            with open(part, "rb") as f:
                while chunk := f.read(1 << 22):
                    sha.update(chunk)
                    n += len(chunk)
        return n
    have, JOB["file"] = await asyncio.to_thread(old), Path(name).name
    JOB["done"] += have
    for again in range(4):
        try:
            async with c.stream("GET", f"{HF}/{repo}/resolve/main/{name}", headers={"Range": f"bytes={have}-"} if have else {}) as r:
                if r.status_code == 416:  # it was whole already
                    break
                if r.status_code not in (200, 206):
                    raise ModelError(f"{Path(name).name}: HTTP {r.status_code}")
                if have and r.status_code == 200:  # the server starts from the beginning
                    JOB["done"], have, sha = JOB["done"] - have, 0, hashlib.sha256()
                with open(part, "ab" if have else "wb") as f:
                    async for chunk in r.aiter_bytes(1 << 20):
                        await asyncio.to_thread(f.write, chunk)
                        sha.update(chunk)
                        have += len(chunk)
                        JOB["done"] += len(chunk)
            break
        except httpx.HTTPError:
            if again == 3:
                raise
            await asyncio.sleep(3 * (again + 1))
    if sha.hexdigest() != want:
        part.unlink(missing_ok=True)
        raise ModelError(f"{Path(name).name}: the download is damaged (checksum); start it again")
    part.replace(to)


async def _install(repo: str, file: str) -> None:
    async with httpx.AsyncClient(timeout=httpx.Timeout(60, connect=20), follow_redirects=True, headers=UA) as c:
        meta = await _repo(c, repo)
        known = next((g for g in GOOD if g["repo"] == repo), None)
        row = _row(meta, known)
        if not row or file not in [f["file"] for f in row["files"]]:
            raise ModelError("this file is not a model the engine can run")
        if row["gated"]:
            raise ModelError("its makers give this model only to signed-in people: " + row["url"])
        fam = FAMILIES[row["family"]]
        mid = _slug(f"{repo.split('/')[-1]}-{Path(file).stem}" if len(row["files"]) > 1 else repo.split("/")[-1])
        todo = [("model" if "full" in fam else "diffusion-model", repo, file, meta, MODELS / mid / Path(file).name)]
        metas: dict[str, dict] = {}
        for opt, r, name in fam.get("with", ()):
            metas[r] = metas.get(r) or await _repo(c, r)
            todo.append((opt, r, name, metas[r], SHARED / Path(name).name))
        sizes = [next((s.get("size") or 0 for s in m["siblings"] if s["rfilename"] == n), 0) for _, _, n, m, _ in todo]
        JOB.update(id=mid, name=row["name"], total=sum(sizes), done=0)
        missing = sum(s for s, t in zip(sizes, todo) if not t[4].is_file())
        if _free_disk() < missing + 2e9:
            raise ModelError(f"not enough disk space: {missing / 1e9:.1f} GB needed")
        for _, r, name, m, to in todo:
            await _fetch(c, r, name, m, to)
        info = {"name": row["name"], "repo": repo, "file": file, "family": row["family"], "licence": row["licence"], "at": int(time.time()),
                **_run_of(row["family"], f"{repo} {file}"), "files": {opt: to.relative_to(MODELS).as_posix() for opt, _, _, _, to in todo}}
        atomic_write(MODELS / mid / "model.json", json.dumps(info, ensure_ascii=False, indent=1))


def start(repo: str, file: str) -> dict:
    global _task
    if JOB.get("state") == "running":
        raise ModelError("another model is being downloaded")
    if not sd_exe():
        raise ModelError("the local image engine is not installed (Settings > Modules)")
    JOB.clear()
    JOB.update(state="running", repo=repo, name=repo.split("/")[-1], done=0, total=0, error="")

    async def work():
        try:
            await _install(repo, file)
            JOB["state"] = "done"
        except asyncio.CancelledError:
            JOB["state"] = "stopped"
        except Exception as e:  # noqa: BLE001 - told on the page
            JOB.update(state="error", error=str(e)[:300] or type(e).__name__)
    _task = asyncio.create_task(work())
    return JOB


def stop() -> None:
    if _task and not _task.done():
        _task.cancel()


def remove(mid: str) -> None:
    d = (MODELS / mid).resolve()
    if d.parent != MODELS.resolve() or mid.startswith("_") or not (d / "model.json").is_file():
        raise ModelError(f"no local image model {mid}")
    shutil.rmtree(d)
    used = {p.name for m in installed() for p in m["files"].values() if p.parent == SHARED.resolve()}
    for f in SHARED.glob("*") if SHARED.is_dir() else ():  # shared files nobody uses any more; a half download stays to go on
        if f.name not in used and f.suffix != ".part":
            f.unlink(missing_ok=True)


# ---------------------------------------------------------------- draw
_LOCKS: dict = {}


async def draw(prompt: str, w: int, h: int, seed: int | None = None, mid: str = "") -> tuple[bytes, dict]:
    """One picture with the chosen (or the named) model; (PNG, what was done). One at a time, not when memory is short."""
    import psutil

    from .process_manager import kill_tree
    exe, m = sd_exe(), chosen(mid)
    if not exe or not m:
        raise ModelError("the local image engine is not installed (Settings > Modules)")
    scale = m["px"] / max(w, h)
    sw, sh = (max(256, round(n * scale / 64) * 64) for n in (w, h))
    async with _LOCKS.setdefault(id(asyncio.get_running_loop()), asyncio.Lock()):
        free = psutil.virtual_memory().available
        if free < need_ram(m):
            raise ModelError(f"not enough free memory for {m['name']} ({free / 1e9:.1f} GB free, {need_ram(m) / 1e9:.1f} GB needed)")
        with tempfile.TemporaryDirectory(prefix="aiiq-sd-") as tmp:
            out, t0 = Path(tmp) / "out.png", time.monotonic()
            args = [exe, *[x for k, p in m["files"].items() for x in (f"--{k}", str(p))], "-p", prompt[:1500], "-o", str(out), "-W", str(sw), "-H", str(sh),
                    "--steps", str(m["steps"]), "--cfg-scale", str(m["cfg"]), "--sampling-method", m["sampler"], "-s", str(seed if seed is not None else -1)]
            if m.get("scheduler"):
                args += ["--scheduler", m["scheduler"]]
            proc = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, cwd=tmp,
                                                        creationflags=0x08000000 if os.name == "nt" else 0)
            try:
                said, _ = await asyncio.wait_for(proc.communicate(), 1800)
            except BaseException as e:  # too long, or the user stopped: the program must not go on
                await asyncio.shield(asyncio.to_thread(kill_tree, proc.pid))
                if isinstance(e, asyncio.TimeoutError):
                    raise ModelError(f"{m['name']} took longer than 30 minutes") from None
                raise
            text = said.decode("utf-8", "replace")
            if proc.returncode != 0 or not out.is_file():
                bad = [x for x in text.splitlines() if "ERROR" in x.upper()] or [x for x in text.replace("\r", "\n").splitlines() if x.strip() and "it - ETA" not in x and "s/it" not in x] or ["no message"]
                raise ModelError(f"{m['name']} stopped: {' '.join(bad[-3:])[-300:]}")
            used = re.search(r"seed (\d+)", text)
            return out.read_bytes(), {"model": m["name"], "id": m["id"], "width": sw, "height": sh, "steps": m["steps"], "cfg": m["cfg"],
                                      "sampler": m["sampler"], "seed": seed if seed is not None else int(used.group(1)) if used else None,
                                      "seconds": round(time.monotonic() - t0, 1)}


# ---------------------------------------------------------------- the test button
def tests() -> list[dict]:
    out = []
    for j in sorted(TESTS.glob("*.json"), reverse=True)[:KEEP_TESTS]:
        try:
            out.append({**json.loads(j.read_text(encoding="utf-8")), "file": j.stem + ".png"})
        except (OSError, ValueError):
            continue
    return out


async def test(prompt: str, w: int, h: int, seed: int | None, mid: str) -> dict:
    data, info = await draw(prompt, w, h, seed, mid)
    TESTS.mkdir(parents=True, exist_ok=True)
    name = f"{int(time.time() * 1000)}"
    (TESTS / f"{name}.png").write_bytes(data)
    info = {**info, "prompt": prompt[:1500], "at": int(time.time()), "bytes": len(data)}
    atomic_write(TESTS / f"{name}.json", json.dumps(info, ensure_ascii=False))
    for j in sorted(TESTS.glob("*.json"), reverse=True)[KEEP_TESTS:]:
        j.unlink(missing_ok=True)
        j.with_suffix(".png").unlink(missing_ok=True)
    return {**info, "file": f"{name}.png"}
