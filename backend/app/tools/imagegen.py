"""Image generation through the keyed services (services.CATALOG order: Gemini, Cloudflare FLUX, Hugging Face FLUX,
Together FLUX, OpenAI gpt-image-1, Stability), then the free ones: FLUX.1 in its makers' public Space (no key), and as the last
resort Pollinations (no key).

A service whose key is missing, that is switched off, or that is out of quota (or rate limited) is skipped, and the
next one is used; when all of them are unavailable Pollinations makes the picture. Without a token Pollinations adds
its own small logo to the corner: that is the free tier's attribution and it is kept. With the free token of a
registered account (auth.pollinations.ai, Settings > Web and media > Image generation) the picture comes without it."""
from __future__ import annotations

import asyncio
import base64
import io
import re
from urllib.parse import quote

import httpx

from ..config import get_secret, load_settings
from . import services
from .services import ServiceError

BASE = "https://image.pollinations.ai/prompt/"
TIMEOUT = httpx.Timeout(120, connect=15)
UA = "AI-IQ-300/0.12 (local assistant; image generation)"
GEMINI_MODEL = "gemini-2.5-flash-image"
CF_MODEL = "@cf/black-forest-labs/flux-1-schnell"
TOGETHER_MODEL = "black-forest-labs/FLUX.1-schnell"
HF_MODEL = "black-forest-labs/FLUX.1-schnell"
STABILITY_URL = "https://api.stability.ai/v2beta/stable-image/generate/core"
RATIOS = {"1:1": 1, "16:9": 16 / 9, "9:16": 9 / 16, "4:3": 4 / 3, "3:4": 3 / 4, "3:2": 3 / 2, "2:3": 2 / 3,
          "5:4": 5 / 4, "4:5": 4 / 5, "21:9": 21 / 9, "9:21": 9 / 21}


def token() -> str:
    return get_secret("pollinations_token") or ""


def _size_openai(w: int, h: int) -> str:
    if w > h * 1.2:
        return "1536x1024"
    if h > w * 1.2:
        return "1024x1536"
    return "1024x1024"


def _ratio(w: int, h: int) -> str:
    want = w / max(h, 1)
    return min(RATIOS, key=lambda k: abs(RATIOS[k] - want))


def _image_bytes(sid: str, r: httpx.Response) -> bytes:
    """A raw picture answer (not JSON)."""
    services.check(sid, r)
    if not (r.headers.get("content-type", "").startswith("image/")):
        raise ServiceError(f"no picture in the answer: {r.text[:120]}")
    return r.content


def _b64_json(sid: str, r: httpx.Response, pick) -> bytes:
    """A JSON answer whose picture is base64; pick(json) returns the string (Cloudflare, OpenAI, Together)."""
    services.check(sid, r)
    try:
        b64 = pick(r.json())
    except (KeyError, IndexError, TypeError, ValueError):
        b64 = None
    if not b64:
        raise ServiceError(f"no picture in the answer: {r.text[:120]}")
    return base64.b64decode(b64)


async def _model(sid: str) -> str:
    from . import mediamodels
    return await mediamodels.current("image", sid)


async def _gemini(c: httpx.AsyncClient, prompt: str, w: int, h: int, seed: int | None) -> bytes:
    key = get_secret("gemini_api_key") or ""
    model = await _model("gemini") or GEMINI_MODEL
    base = "https://generativelanguage.googleapis.com/v1beta/models/"
    if model.startswith("imagen"):  # Imagen: the predict API, aspect ratio instead of pixels
        r = await c.post(f"{base}{model}:predict", headers={"x-goog-api-key": key},
                         json={"instances": [{"prompt": prompt}],
                               "parameters": {"sampleCount": 1, "aspectRatio": _ratio(w, h) if _ratio(w, h) in
                                              ("1:1", "3:4", "4:3", "9:16", "16:9") else "1:1"}})
        services.check("gemini", r)
        preds = r.json().get("predictions") or []
        if preds and preds[0].get("bytesBase64Encoded"):
            return base64.b64decode(preds[0]["bytesBase64Encoded"])
        raise ServiceError("no picture in the answer (the prompt may have been filtered)")
    r = await c.post(f"{base}{model}:generateContent",
                     headers={"x-goog-api-key": key},
                     json={"contents": [{"parts": [{"text": prompt}]}],
                           "generationConfig": {"responseModalities": ["IMAGE"]}})
    services.check("gemini", r)
    for cand in r.json().get("candidates") or []:
        for part in (cand.get("content") or {}).get("parts") or []:
            if inline := part.get("inlineData") or part.get("inline_data"):
                return base64.b64decode(inline["data"])
    raise ServiceError("no picture in the answer (the model may have refused the prompt)")


async def _cloudflare(c: httpx.AsyncClient, prompt: str, w: int, h: int, seed: int | None) -> bytes:
    key = get_secret("cloudflare_api_key") or ""
    account = (load_settings().get("media") or {}).get("cloudflare_account") or \
        ((load_settings().get("providers") or {}).get("cloudflare") or {}).get("account_id") or ""
    if not account:
        raise ServiceError("no Cloudflare account id (Settings > Web and media > Image services)")
    model = await _model("cloudflare") or CF_MODEL
    body = {"prompt": prompt}
    if "flux-1-schnell" in model:
        body["steps"] = 4
    else:
        body.update({"width": min(w, 1024), "height": min(h, 1024)})
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{model}"
    if "flux-2" in model:  # FLUX.2 on Workers AI takes multipart form fields, not JSON
        r = await c.post(url, headers={"Authorization": f"Bearer {key}"},
                         files={"prompt": (None, prompt), "width": (None, str(min(w, 1024))),
                                "height": (None, str(min(h, 1024)))})
    else:
        r = await c.post(url, headers={"Authorization": f"Bearer {key}"}, json=body)
    if r.status_code < 400 and r.headers.get("content-type", "").startswith("image/"):  # SDXL models answer a PNG
        services.note_headers("cloudflare", r.headers)
        return r.content
    return _b64_json("cloudflare", r, lambda d: d["result"]["image"])


async def _together(c: httpx.AsyncClient, prompt: str, w: int, h: int, seed: int | None) -> bytes:
    key = get_secret("together_api_key") or ""
    body = {"model": await _model("together") or TOGETHER_MODEL, "prompt": prompt, "width": min(w, 1440), "height": min(h, 1440), "steps": 4,
            "n": 1, "response_format": "b64_json"}
    if seed is not None:
        body["seed"] = seed
    r = await c.post("https://api.together.xyz/v1/images/generations", headers={"Authorization": f"Bearer {key}"}, json=body)
    return _b64_json("together", r, lambda d: d["data"][0]["b64_json"])


async def _openai(c: httpx.AsyncClient, prompt: str, w: int, h: int, seed: int | None) -> bytes:
    key = get_secret("openai_api_key") or ""
    model = await _model("openai") or "gpt-image-1"
    body = {"model": model, "prompt": prompt, "size": _size_openai(w, h), "n": 1}
    if model == "dall-e-3":  # DALL-E 3 sizes, and base64 must be asked for
        body.update(size={"1024x1536": "1024x1792", "1536x1024": "1792x1024"}.get(body["size"], "1024x1024"),
                    response_format="b64_json")
    r = await c.post("https://api.openai.com/v1/images/generations", headers={"Authorization": f"Bearer {key}"},
                     json=body)
    return _b64_json("openai", r, lambda d: d["data"][0]["b64_json"])


_HF_ROUTES: dict[str, tuple[float, str, str]] = {}  # model -> (when, provider, provider's model id)


async def _hf_route(c: httpx.AsyncClient, model: str, key: str) -> tuple[str, str]:
    """Which Inference Provider serves the model now. 2026-12-16: FLUX.1-schnell left HF's own hf-inference ("HTTP 410:
    deprecated ... by provider hf-inference"), so every test said "Service did not answer"; it is live on fal-ai.
    The model page's provider mapping says where it runs (kept an hour)."""
    import time as _t
    if (hit := _HF_ROUTES.get(model)) and _t.time() - hit[0] < 3600:
        return hit[1], hit[2]
    provider, pid = "hf-inference", model
    try:
        r = await c.get(f"https://huggingface.co/api/models/{model}", params={"expand[]": "inferenceProviderMapping"},
                        headers={"Authorization": f"Bearer {key}"} if key else {}, timeout=20)
        live = {p: v for p, v in ((r.json() or {}).get("inferenceProviderMapping") or {}).items()
                if isinstance(v, dict) and v.get("status") == "live" and v.get("task", "text-to-image") == "text-to-image"}
        for p in ("hf-inference", "fal-ai"):  # the two whose request shapes are written below
            if p in live:
                provider, pid = p, live[p].get("providerId") or model
                break
    except (httpx.HTTPError, ValueError, AttributeError):
        pass
    _HF_ROUTES[model] = (_t.time(), provider, pid)
    return provider, pid


async def _huggingface(c: httpx.AsyncClient, prompt: str, w: int, h: int, seed: int | None) -> bytes:
    key = get_secret("huggingface_api_key") or ""
    model = await _model("huggingface") or HF_MODEL
    provider, pid = await _hf_route(c, model, key)
    auth = {"Authorization": f"Bearer {key}"}
    if provider == "fal-ai":  # fal's own body through HF's router (billed to the HF account)
        body = {"prompt": prompt, "image_size": {"width": min(w, 1440), "height": min(h, 1440)}, "sync_mode": True}
        if seed is not None:
            body["seed"] = seed
        r = await c.post(f"https://router.huggingface.co/fal-ai/{pid}", headers=auth, json=body)
        services.check("huggingface", r)
        try:
            url = r.json()["images"][0]["url"]
        except (KeyError, IndexError, TypeError, ValueError):
            raise ServiceError(f"no picture in the answer: {r.text[:120]}") from None
        if url.startswith("data:"):
            return base64.b64decode(url.split(",", 1)[1])
        img = await c.get(url)
        return _image_bytes("huggingface", img)
    params = {"width": min(w, 1440), "height": min(h, 1440)}
    if seed is not None:
        params["seed"] = seed
    r = await c.post(f"https://router.huggingface.co/hf-inference/models/{pid}",
                     headers={**auth, "Accept": "image/png"}, json={"inputs": prompt, "parameters": params})
    return _image_bytes("huggingface", r)


async def _stability(c: httpx.AsyncClient, prompt: str, w: int, h: int, seed: int | None) -> bytes:
    key = get_secret("stability_api_key") or ""
    fields = {"prompt": (None, prompt), "output_format": (None, "png"), "aspect_ratio": (None, _ratio(w, h))}
    if seed is not None:
        fields["seed"] = (None, str(seed))
    model = await _model("stability") or "core"
    url = STABILITY_URL.rsplit("/", 1)[0] + "/" + (model if model in ("core", "ultra", "sd3") else "core")
    r = await c.post(url, headers={"Authorization": f"Bearer {key}", "Accept": "image/*"}, files=fields)
    return _image_bytes("stability", r)


async def _space(c: httpx.AsyncClient, prompt: str, w: int, h: int, seed: int | None) -> bytes:
    """FLUX.1 schnell in the public Space of its makers: no key; a free Hugging Face key only raises the daily share."""
    from pathlib import Path

    def draw() -> bytes:
        from gradio_client import Client
        import tempfile
        key = get_secret("huggingface_api_key") or None
        with tempfile.TemporaryDirectory() as tmp:
            space = services.CATALOG["hf_flux"]["space"]
            client = Client(space, verbose=False, download_files=tmp, **({"token": key} if key else {}))
            out = client.submit(prompt=prompt, seed=seed or 0, randomize_seed=seed is None, width=min(w, 2048), height=min(h, 2048),
                                num_inference_steps=4, api_name="/infer").result(timeout=100)
            first = out[0] if isinstance(out, (list, tuple)) else out
            return Path(first.get("path") if isinstance(first, dict) else first).read_bytes()
    try:
        return await asyncio.to_thread(draw)
    except Exception as e:  # noqa: BLE001 - the Space's own words say whether today's free share is used up
        said = str(e)
        if re.search(r"(?i)quota", said):
            m = re.search(r"(\d+):(\d\d):(\d\d)", said)
            raise services.QuotaError(said[:200], int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) if m else 3600) from e
        raise ServiceError(f"{type(e).__name__}: {said[:160]}") from e


LOCAL_MIN_FREE = 7_000_000_000  # bytes of free memory SD-Turbo needs (a 5.2 GB model and its work)


async def _local(c: httpx.AsyncClient, prompt: str, w: int, h: int, seed: int | None) -> bytes:
    """SD-Turbo with stable-diffusion.cpp on this computer: one step, at its own 512 px (save() scales to the size
    asked for). One picture at a time; not started when memory is short (a local model may be using it)."""
    import os
    import tempfile
    from pathlib import Path
    import psutil
    from ..process_manager import kill_tree
    from ..toolchain import sd_program
    got = sd_program()
    if got is None:
        raise ServiceError("the local image engine is not installed (Settings > Modules)")
    if psutil.virtual_memory().available < LOCAL_MIN_FREE:
        raise ServiceError(f"not enough free memory for the local image engine ({psutil.virtual_memory().available / 1e9:.1f} GB free, 7 GB needed)")
    scale = 512 / max(w, h)
    sw, sh = (max(256, round(n * scale / 64) * 64) for n in (w, h))
    async with _local_turn():
        with tempfile.TemporaryDirectory(prefix="aiiq-sd-") as tmp:
            out = Path(tmp) / "out.png"
            proc = await asyncio.create_subprocess_exec(
                got[0], "-m", got[1], "-p", prompt[:1500], "-o", str(out), "-W", str(sw), "-H", str(sh), "--steps", "1",
                "--cfg-scale", "1.0", "--sampling-method", "euler_a", "-s", str(seed if seed is not None else -1),
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, cwd=tmp,
                creationflags=0x08000000 if os.name == "nt" else 0)
            try:
                said, _ = await asyncio.wait_for(proc.communicate(), 300)
            except asyncio.TimeoutError:
                await asyncio.to_thread(kill_tree, proc.pid)
                raise ServiceError("the local image engine took longer than 5 minutes") from None
            if proc.returncode != 0 or not out.is_file():
                raise ServiceError(f"the local image engine stopped: {said.decode('utf-8', 'replace').strip()[-200:]}")
            return out.read_bytes()


_LOCAL_LOCKS: dict = {}


def _local_turn() -> asyncio.Lock:
    return _LOCAL_LOCKS.setdefault(id(asyncio.get_running_loop()), asyncio.Lock())


ADAPTERS = {"hf_flux": _space, "local_sd": _local, "gemini": _gemini, "cloudflare": _cloudflare, "together": _together, "openai": _openai,
            "huggingface": _huggingface, "stability": _stability}


async def _pollinations(c: httpx.AsyncClient, prompt: str, width: int, height: int, seed: int | None) -> bytes:
    """The system's own service (free FLUX). Two tries: the free service is sometimes busy."""
    tok = token()
    params = {"width": width, "height": height, "model": "flux", "private": "true",
              # its own rewriting helps a few words; a full description came back as something else (red hair, another mood)
              "enhance": "true" if len(prompt) < 60 else "false"}
    headers = {}
    if tok:
        params["nologo"] = "true"
        headers["Authorization"] = f"Bearer {tok}"
    if seed is not None:
        params["seed"] = seed
    last = ""
    # Without a token the service makes one picture every 45 seconds per network and says how long to wait. Three
    # pictures asked for at once all failed and the model slept in a shell: the wait is done here, one after the other.
    async with _turn():
        end = asyncio.get_running_loop().time() + 170
        for _ in range(6):
            if asyncio.get_running_loop().time() > end:
                break
            pause = 0.0
            try:
                r = await c.get(BASE + quote(prompt[:1500], safe=""), params=params, headers=headers)
                if r.status_code == 200 and r.headers.get("content-type", "").startswith("image/"):
                    return r.content
                from ..llm.providers import message_of
                last = f"HTTP {r.status_code}: {(message_of(r.text[:4000]) or r.text)[:200]}"
                if r.status_code in (402, 429) and (m := re.search(r"[Rr]etry after (\d+)\s*s", r.text)):
                    pause = int(m.group(1)) + 2.0
                    if pause > 70:
                        break
                elif r.status_code >= 500:  # busy for a moment
                    pause = 6.0
            except httpx.HTTPError as e:
                last, pause = str(e)[:150] or type(e).__name__, 3.0
            if pause:
                await asyncio.sleep(pause)
    raise RuntimeError(last or "no image")


_LOCKS: dict = {}


def _turn() -> asyncio.Lock:
    """One picture at a time at the free service (a lock belongs to its event loop)."""
    return _LOCKS.setdefault(id(asyncio.get_running_loop()), asyncio.Lock())


def drawn(width: int, height: int) -> tuple[int, int]:
    """The size a picture is made in. The models draw well at about a megapixel; a 400x500 product shot asked for as it
    is came out blurred, with a melted face (2026-12-25). Small ones are made large and scaled down by save()."""
    grow = max(1.0, 1024 / max(width, height), (640_000 / (width * height)) ** 0.5)
    grow = min(grow, 2048 / max(width, height)) if grow > 1 else 1.0
    return tuple(max(256, round(n * grow / 16) * 16) for n in (width, height))


async def generate(prompt: str, width: int = 1024, height: int = 1024, seed: int | None = None) -> tuple[bytes, str, bool]:
    """(image bytes, service id, logo-free). Keyed services first (in order), then the system's own."""
    width, height = drawn(width, height)
    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True, headers={"User-Agent": UA}) as c:
        async def system():
            return await _pollinations(c, prompt, width, height, seed)
        data, sid = await services.run("image", lambda sid: ADAPTERS[sid](c, prompt, width, height, seed), system,
                                       "pollinations")
    return data, sid, sid != "pollinations" or bool(token())


async def generate_with(sid: str, prompt: str, width: int = 256, height: int = 256) -> bytes:
    """One named service alone (Settings > test button): its own error is raised, nothing falls back."""
    async with httpx.AsyncClient(timeout=TIMEOUT, follow_redirects=True, headers={"User-Agent": UA}) as c:
        if sid == "pollinations":
            return await _pollinations(c, prompt, width, height, None)
        if sid not in ADAPTERS:
            raise RuntimeError(f"unknown image service: {sid}")
        return await services.call(sid, lambda: ADAPTERS[sid](c, prompt, width, height, None))


def save(data: bytes, target, size: tuple[int, int] | None = None) -> tuple[int, int]:
    """Writes the picture (JPEG or PNG by the file name), scaled down to the size that was asked for. Returns its size."""
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("RGB")
    if size and im.width >= size[0] and im.height >= size[1] and im.size != size:
        cut = min(im.width / size[0], im.height / size[1])
        w, h = min(im.width, size[0] * cut), min(im.height, size[1] * cut)  # 800 * (1024 / 800) can come out a hair above 1024: every picture of such a size was lost (2026-12-25)
        if w * h >= im.width * im.height * 0.8:  # nearly the same shape: its edges go; another shape is kept whole
            left, top = (im.width - w) / 2, (im.height - h) / 2
            im = im.resize(size, Image.LANCZOS, box=(left, top, left + w, top + h))
        else:
            im.thumbnail((max(size), max(size)), Image.LANCZOS)
    target.parent.mkdir(parents=True, exist_ok=True)
    im.save(target, "PNG" if target.suffix.lower() == ".png" else "JPEG", quality=92)
    return im.size
