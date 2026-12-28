"""Sound effects from three places: drawn here (sfx.py), made from words by ElevenLabs (the user's key), or free recordings (Openverse)."""
from __future__ import annotations

import asyncio
import re
from pathlib import Path

import httpx

from . import sfx


class SoundError(RuntimeError):
    pass


def _name(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "sound"


def eleven_ready() -> bool:
    from ..voice import cloud
    return "elevenlabs" in cloud.active() and cloud.ready("elevenlabs")


async def built_in(name: str, target: Path, seconds: float = 0, seed: int = 0) -> dict:
    if name not in sfx.SOUNDS:
        raise SoundError(f"no built-in sound {name!r}")
    x = await asyncio.to_thread(sfx.make, name, seconds, seed)
    await asyncio.to_thread(sfx.save, x, target)
    return {"path": target, "duration": round(len(x) / sfx.SR, 2), "source": "built-in"}


async def eleven(prompt: str, target: Path, seconds: float = 0, loop: bool = False, influence: float = .3) -> dict:
    """ElevenLabs' sound generation: any sound from words, 0.5 to 30 s. Costs credits of the user's account."""
    from ..voice import cloud
    if not eleven_ready():
        raise SoundError("ElevenLabs is off or has no key (Settings > Voices > Cloud voices)")
    body = {"text": prompt[:450], "prompt_influence": max(0.0, min(1.0, influence))}
    if seconds:
        body["duration_seconds"] = max(.5, min(30.0, float(seconds)))
    if loop:
        body.update(loop=True, model_id="eleven_text_to_sound_v2")
    async with httpx.AsyncClient(timeout=120) as c:
        r = await c.post(f"{cloud.ELEVEN}/v1/sound-generation", headers={"xi-api-key": cloud.key_of("elevenlabs")}, json=body)
    if r.status_code != 200:
        raise SoundError(str(cloud._err("elevenlabs", r)))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(r.content)
    return {"path": target, "source": "ElevenLabs"}


async def search(q: str, n: int = 20) -> list[dict]:
    """Free recordings that may be used in commercial work, shortest names first as the library ranks them."""
    params = {"q": q.strip()[:80], "license_type": "commercial,modification", "category": "sound_effect", "page_size": min(20, n), "mature": "false"}
    err, rows = None, None
    async with httpx.AsyncClient(timeout=20, headers={"User-Agent": "AI-IQ-300 (sound library)"}) as c:
        for p in (params, {k: v for k, v in params.items() if k != "category"} | {"source": "freesound"}):
            try:
                r = await c.get("https://api.openverse.org/v1/audio/", params=p)
                r.raise_for_status()
                rows = r.json().get("results") or []
                if rows:
                    break
            except (httpx.HTTPError, ValueError) as e:
                err = e
    if rows is None:
        raise SoundError(f"the free sound library did not answer: {str(err)[:200]}")
    out = []
    for x in rows:
        if not str(x.get("url") or "").startswith("https://"):
            continue
        code = str(x.get("license") or "").lower()
        lic = "public domain" if code in ("cc0", "pdm") else f"CC {code.upper()} {x.get('license_version') or ''}".strip()
        out.append({"title": x.get("title") or "?", "creator": x.get("creator") or "?", "license": lic, "duration": round((x.get("duration") or 0) / 1000, 1),
                    "url": x["url"], "source": x.get("foreign_landing_url") or x["url"]})
    return out


async def nearest(want: str) -> list[dict]:
    """The library knows short names only. A sound told in a sentence ("stormy sea, crashing waves with distant thunder", 2026-12-28) is
    looked up by the last two words of its parts (the thing that sounds stands there). Few tries: the library allows 20 requests a minute."""
    parts = [p.strip() for p in re.split(r"[,;.()]|\b(?:with|and|on|at|in|of|from)\b", want) if p.strip()]
    short = [" ".join(p.split()[-2:]) for p in parts]
    for q in [want] if len(want.split()) < 4 else list(dict.fromkeys(short))[:4]:
        if rows := await search(q):
            return rows
    return []


async def recording(row: dict, target: Path) -> dict:
    """A found recording into the folder; its maker is written to CREDITS.txt beside it."""
    async with httpx.AsyncClient(timeout=60, follow_redirects=True, headers={"User-Agent": "AI-IQ-300 (sound library)"}) as c:
        r = await c.get(row["url"])
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith(("audio/", "application/octet-stream")) or len(r.content) > 40_000_000:
        raise SoundError(f"the recording could not be loaded ({r.status_code} {r.headers.get('content-type', '')})")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(r.content)
    with open(target.parent / "CREDITS.txt", "a", encoding="utf-8") as f:
        f.write(f"{target.name}: \"{row['title']}\" by {row['creator']} - {row['license']} - {row['source']}\n")
    return {"path": target, "source": f"\"{row['title']}\" by {row['creator']}, {row['license']}"}


def table() -> str:
    groups: dict[str, list[str]] = {}
    for k, (g, s, endless, _) in sfx.SOUNDS.items():
        groups.setdefault(g, []).append(f"{k}{' (any length)' if endless else ''}")
    return "\n".join(f"{g}: {', '.join(v)}" for g, v in groups.items())
