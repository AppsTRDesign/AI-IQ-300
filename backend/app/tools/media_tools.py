"""Media and device tools: stock_photo, inspect_media, generate_image, edit_video, animate_image, generate_video, mobile_env, speech_to_text, text_to_speech, sound_effect.

Split out of registry.py (round 2026-11-20). registry imports this module at its end and re-exports every name, so registry.X keeps working; import tools from registry, not from here."""
from __future__ import annotations
import asyncio
import json
import re
import shlex
import shutil
import time
from pathlib import Path
from .. import policy

from ..voice import voicefx
from . import registry
from .registry import S, ToolResult, _network_gate, _path, _rel, clip, gate, keep_shot, tool  # noqa: F401
from .shell_tools import _did_you_mean


@tool("stock_photo", '<tool name="stock_photo" folder="images" count="3" wide="true">coffee shop interior</tool>',
      "Only when the user asked for photos: finds real ones and downloads them into the working folder, web-sized. "
      "The pictures of a page or app you build are not photos: draw them as SVG files (write_file). "
      "The photo services the user saved a key "
      "for (Pexels, Pixabay, Unsplash) are searched first, in order; one that is out of quota or rate limited is skipped "
      "and the next takes over; when none is usable the free Openverse / Wikimedia Commons photos are used (commercial-use "
      "licenses). Get ALL the photos in ONE call: list the subjects separated by commas "
      "(\"latte art cup, iced coffee, croissant, coffee shop interior\"); they are searched in parallel, one photo "
      "each (count = total). Short concrete English subjects work best. Use the returned relative paths (never hotlink "
      "a photo URL). Returns each file with its author and license for a credit line.",
      {"query": S("Subjects in English, comma separated: one call for all photos"), "folder": S("Folder in the working directory (default images)"),
       "count": {"type": "integer", "description": "How many photos (1-8, default 1)"},
       "wide": {"type": "boolean", "description": "Landscape photos only (hero/banner); default true"}},
      main="query", required=("query",))
async def stock_photo(ctx, args, body):
    from . import stock
    query = (args.get("query") or body).strip()
    if not query:
        return ToolResult(False, "Say what the photo should show.")
    if msg := await registry._network_gate(ctx, {"tool": "stock_photo", "url": "https://api.openverse.org"}):
        return ToolResult(False, msg)
    folder = _path(ctx, (args.get("folder") or "images").strip() or "images")
    if msg := await gate(ctx, {"tool": "stock_photo", "path": str(folder)}, policy.decide_file_write(folder / "x.jpg", ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    wide = str(args.get("wide", True)).lower() not in ("false", "0", "no")
    try:
        got = await stock.find(query, folder, int(re.sub(r"\D", "", str(args.get("count") or "")) or 1), wide)
    except Exception as e:  # network down, Pillow missing...
        return ToolResult(False, f"photo search failed: {str(e)[:200]}")
    if not got and (why := stock.trouble()):  # nobody searched: other words change nothing
        return ToolResult(False, f"The photo services could not be searched now ({'; '.join(why)[:300]}). Other words do not help, do not repeat the search: "
                                 "draw these pictures as SVG files, and tell the user in one sentence that they are not photos and why (a free "
                                 "Pexels, Pixabay or Unsplash key in Settings > Web and media lifts this limit).")
    if not got:
        return ToolResult(False, f"No usable photo found for {query!r}: try other, simpler English words, or use "
                                 "your own SVG drawing instead.")
    lines = []
    for g in got:
        rel = _rel(ctx, g["path"])
        ctx.files_changed.append(rel)
        lines.append(f"- {rel} ({g['width']}x{g['height']}) \"{g['title'][:70]}\" by {g['author']} · {g['license']} · {g['source']}")
    providers = list(dict.fromkeys(_provider_of(g.get("source") or g.get("url") or "") for g in got))
    return ToolResult(True, f"Downloaded {len(got)} photo(s) from {', '.join(providers)}; use these relative paths in the "
                            f"page (src=\"{_rel(ctx, got[0]['path'])}\") and add a small credit line (author, license, "
                            "source site) in the footer:\n" + "\n".join(lines),
                      {"files": [_rel(ctx, g["path"]) for g in got], "providers": providers,
                       # the step's photo grid: thumbnail, title, author, license, where it came from
                       "photos": [{"path": _rel(ctx, g["path"]), "title": str(g.get("title") or "")[:90],
                                   "author": str(g.get("author") or "")[:60], "license": str(g.get("license") or "")[:40],
                                   "provider": _provider_of(g.get("source") or g.get("url") or ""),
                                   "page": next((str(v) for v in (g.get("source"), g.get("url")) if str(v or "").startswith("http")), ""),
                                   "w": g.get("width"), "h": g.get("height")} for g in got]})


def _provider_of(url: str) -> str:
    """The photo service of a stock result, by its page's host (Pexels, Pixabay, Unsplash, Openverse, Wikimedia...)."""
    host = re.sub(r"^www\.", "", (re.match(r"https?://([^/]+)", url or "") or [None, ""])[1]).lower()
    for key, name in (("pexels", "Pexels"), ("pixabay", "Pixabay"), ("unsplash", "Unsplash"), ("wikimedia", "Wikimedia Commons"),
                      ("flickr", "Flickr (via Openverse)"), ("openverse", "Openverse"), ("rawpixel", "Rawpixel (via Openverse)")):
        if key in host:
            return name
    return f"{host} (via Openverse)" if host else "Openverse"


@tool("inspect_media", '<tool name="inspect_media" path="photo.jpg" transcript="true">what to look for</tool>',
      "See and hear any image, video, audio, PDF, Word or PowerPoint file (PDF, .docx, .pptx: the first pages as one picture, never write "
      "render scripts for that; what make_doc has made needs no look), even if you cannot see images yourself: returns its facts (size, "
      "duration, codecs, EXIF, dominant colours, brightness, sharpness, faces), the text in it (OCR, also on video "
      "frames), a description by a vision model (a video as numbered key frames at scene changes; the frame sheet "
      "is saved and shown to the user) and the speech as text (offline transcription). Use it before you describe, "
      "edit or judge a media file.",
      {"path": S("Image, video, audio, PDF, .docx or .pptx file in the working folder"),
       "question": S("Optional: what to look for"),
       "transcript": {"type": "boolean", "description": "Transcribe speech in video/audio (default true)"},
       "minutes": {"type": "integer", "description": "Transcribe at most this many minutes (default 10)"}},
      main="question", required=("path",))
async def inspect_media(ctx, args, body):
    from . import media_inspect
    target = _path(ctx, (args.get("path") or "").strip())
    if not target.is_file():
        return ToolResult(False, f"No such file in the working folder: {args['path']}" if args.get("path") else "Give path: the file to look at.")
    from .visual import look_once
    asked = (args.get("question") or body or "").strip()
    mine = not asked and target.suffix.lower() in media_inspect.IMAGE and target.stat().st_mtime >= ctx.started
    try:
        res = await media_inspect.inspect(
            target, ctx.root, ctx.model, (args.get("question") or body or ctx.goal or "")[:400], ctx.lang or "tr",
            transcript=str(args.get("transcript", True)).lower() not in ("false", "0", "no"),
            minutes=float(re.sub(r"[^\d.]", "", str(args.get("minutes") or "")) or 10), asked=asked,
            look=(lambda: look_once(ctx, target.resolve().as_uri(), target, ctx.goal, faults=True)) if mine else None)
    except ValueError as e:
        return ToolResult(False, str(e))
    except Exception as e:  # a broken file, ffmpeg missing...
        return ToolResult(False, f"inspection failed: {type(e).__name__}: {str(e)[:200]}")
    data: dict = {"path": _rel(ctx, target)}
    if res.get("sheet"):
        data["screenshot"] = keep_shot(ctx, Path(res["sheet"]))  # shown under the step like a screenshot (the chat's own copy)
    return ToolResult(True, clip(media_inspect.report(res), 16000), data)


DIAGRAM_PROMPT = re.compile(r"flow\s*-?\s*chart|flow\s*diagram|workflow\s+diagram|sequence\s+diagram|architecture\s+"
                            r"diagram|block\s+diagram|mind\s*map|org(anization(al)?)?\s*chart|akış\s*şema|diyagram|"
                            r"\bşema\b|uml\b|gantt", re.I)
PHOTO_WORDS = re.compile(r"photo|realistic|3d\s+render|illustration\s+of\s+a\s+person|whiteboard\s+photo", re.I)


@tool("generate_image",'<tool name="generate_image" path="images/hero.jpg" width="1280" height="768">detailed English prompt</tool>',
      # Sorun 18: short (the service order is the app's business, not the model's)
      "Only when the user asked for a generated picture or photo (it takes about a minute each): made from a detailed English prompt: subject, setting, "
      "lighting, style. The pictures of a page or app you build are not photos: draw them as SVG files (write_file). "
      "A picture 'like this one': describe the original with inspect_media first. Diagrams: a "
      "```mermaid block in the answer; exact or text-heavy graphics: draw with code.",
      {"prompt": S("Detailed English description of the picture"), "path": S("Output file (default images/generated.jpg)"),
       "width": {"type": "integer", "description": "Width in px (256-2048, default 1024)"},
       "height": {"type": "integer", "description": "Height in px (256-2048, default 1024)"},
       "seed": {"type": "integer", "description": "Optional seed: the same seed and prompt give the same picture"}},
      main="prompt", required=("prompt",))
async def generate_image(ctx, args, body):
    prompt = (args.get("prompt") or body or "").strip()
    if not prompt:
        return ToolResult(False, "Describe the picture to create.")
    if DIAGRAM_PROMPT.search(prompt) and not PHOTO_WORDS.search(prompt):
        # An image model draws boxes with unreadable fake text; a real flowchart is Mermaid code the chat draws.
        return ToolResult(False, "Not generated: an image model cannot draw a readable flowchart or diagram. Write it "
                                 "as a ```mermaid block in your answer instead (the chat draws it; use_skill flowchart "
                                 "for a polished one); for a picture file use render_diagram with that Mermaid code.")
    if msg := await registry._network_gate(ctx, {"tool": "generate_image", "url": "https://image.pollinations.ai"}):
        return ToolResult(False, msg)
    rel = (args.get("path") or "images/generated.jpg").strip()
    target = _path(ctx, rel if Path(rel).suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") else rel + ".jpg")
    if msg := await gate(ctx, {"tool": "generate_image", "path": str(target)}, policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    from . import imagegen
    num = lambda k, d: max(256, min(2048, int(re.sub(r"\D", "", str(args.get(k) or "")) or d)))  # noqa: E731
    seed = int(args["seed"]) if str(args.get("seed") or "").strip().isdigit() else None
    size = (num("width", 1024), num("height", 1024))
    try:
        data, service, clean = await imagegen.generate(prompt, *size, seed)
    except RuntimeError as e:
        # a drawn picture is a full answer (the user, 2026-12-25): no waiting for services that are at their limit
        return ToolResult(False, f"No picture came back ({e}). Do not wait for it or try again: "
                                 "draw the picture yourself as an SVG file.")
    w, h = await asyncio.to_thread(imagegen.save, data, target, size)
    out = _rel(ctx, target)
    ctx.files_changed.append(out)
    note = ("" if clean else " (the free service puts its small pollinations.ai logo in a corner; a free Pollinations "
            "token in Settings > Web and media > Image services removes it)")
    return ToolResult(True, f"created {out} ({w}x{h}px) with {service}{note}. It is shown to the user.",
                      {"path": out, "files": [out], "service": service})


def _output_of(ctx, base) -> str:
    """The video a project belongs to: a change of it without "output" went to videos/video.mp4, beside the user's video (2026-12-28)."""
    if not base:
        return ""
    p = _path(ctx, str(base))
    if not p.name.endswith(".timeline.json"):
        return str(base)
    try:
        out = str(json.loads(p.read_text(encoding="utf-8")).get("output") or "")
    except (OSError, ValueError, AttributeError):
        out = ""
    own = str(base).removesuffix(".timeline.json") + ".mp4"
    # The project file stands beside its video. One that names a bare "studio.mp4" stands in videos/ all the same: the change
    # went to a second project in the main folder and the studio showed the old one (2026-12-28).
    return out if out and _path(ctx, out).with_suffix("") == _path(ctx, own).with_suffix("") else own


def _said_output(ctx, spec: dict) -> str:
    """The "output" of the JSON. A bare file name that is the changed project's own video means that video, where it stands."""
    out, base = str(spec.get("output") or ""), str(spec.get("base") or spec.get("project") or "")
    if out and base.endswith(".timeline.json") and out == Path(base).name.removesuffix(".timeline.json") + ".mp4":
        return ""
    return out


@tool("edit_video", '<tool name="edit_video">{"photos": ["images/a.jpg", "images/b.jpg"], "title": "Kahve Dükkanı", "captions": ["", "Dostlarla bir fincan"], "duration": 10, "music": "ambient", "output": "videos/tanitim.mp4"}</tool>',
      # Sorun 18 (2026-12-09): short; the full options are in the video-studio skill (use_skill video-studio)
      "Make a video from photos/clips with motion, transitions, titles, music and voice-over. Body: ONE JSON object. "
      "Simple form: {\"photos\": [files], \"title\", \"captions\": [one per photo], \"narration\": [one line per "
      "photo], \"duration\": seconds, \"music\": \"ambient\"|\"upbeat\"|\"calm\"|\"cinematic\" or a file, \"look\", "
      "\"aspect\": \"16:9\"|\"9:16\"|\"1:1\", \"logo\": {\"src\"}, \"subtitles\": true, \"output\"}. Full control "
      "(scenes, layers, styled text, effects, animate): the video-studio skill. To change a made video send only the "
      "changes: {\"base\": \"videos/x.timeline.json\", \"scenes\": {\"2\": {\"caption\": \"...\"}}}. \"render\": \"no\" only saves "
      "the project: the open Video Studio shows it at once.",
      {"timeline": S("ONE JSON object as described (photos + title is enough for a slideshow)"),
       "output": S("Output file, default videos/video.mp4"),
       "render": S("no: only save the project, no video file (default yes)", enum=["yes", "no"])},
      main="timeline", required=("timeline",))
async def edit_video(ctx, args, body):
    from . import video_edit
    raw = (args.get("timeline") or body or "").strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
    try:
        spec = json.loads(raw) if raw else None
    except ValueError as e:
        return ToolResult(False, f"the timeline is not valid JSON ({str(e)[:120]}). Send ONE JSON object, e.g. "
                                 "{\"photos\": [\"images/a.jpg\", \"images/b.jpg\"], \"title\": \"...\", \"duration\": 10}")
    if isinstance(spec, list):  # a bare list of files or scenes
        spec = {"scenes": spec} if spec and isinstance(spec[0], dict) else {"photos": spec}
    if not isinstance(spec, dict):
        return ToolResult(False, "the timeline must be one JSON object (e.g. {\"photos\": [...], \"title\": \"...\"}).")
    only_save = str(spec.pop("render", None) if "render" in spec else args.get("render") or "").strip().lower() in ("no", "false", "0", "off")
    out_rel = str(args.get("output") or _said_output(ctx, spec) or _output_of(ctx, spec.get("base") or spec.get("project")) or "videos/video.mp4").strip()
    if Path(out_rel).suffix.lower() not in (".mp4", ".mov", ".mkv"):
        out_rel += ".mp4"
    target = _path(ctx, out_rel)
    if msg := await gate(ctx, {"tool": "edit_video", "path": str(target)}, policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    from .video_edit import TimelineError
    if only_save:
        try:
            saved = await asyncio.to_thread(video_edit.save_only, spec, ctx.root, target)
        except TimelineError as e:
            return ToolResult(False, f"timeline error: {e}. Nothing was saved. Fix it and call edit_video again.")
        pj = _rel(ctx, saved["project"])
        ctx.files_changed.append(pj)
        return ToolResult(True, f"saved {pj}: {saved['scenes']} scene(s), {saved['clips']} layer(s). The Video Studio shows it now; no video file was "
                                "rendered." + (f" NOT APPLIED - unknown fields: {', '.join(saved['ignored'][:12])}." if saved["ignored"] else ""),
                          {"path": pj, "files": [pj], "project": pj})
    try:
        res = await video_edit.render(spec, ctx.root, target, ctx.lang or "tr")
    except TimelineError as e:
        return ToolResult(False, f"timeline error: {e}. Fix it and call edit_video again (or use the simple form: "
                                 "{\"photos\": [...], \"title\": \"...\", \"duration\": 10}).")
    except RuntimeError as e:
        return ToolResult(False, f"ffmpeg failed: {str(e)[:500]}")
    rel = _rel(ctx, target)
    ctx.files_changed.append(rel)
    data: dict = {"path": rel, "files": [rel]}
    seen = ""
    if res.get("preview"):
        data["screenshot"] = _rel(ctx, res["preview"])  # the key-frame sheet appears under the step
        ctx.files_changed.append(data["screenshot"])

    warn = ""
    if res.get("gaps"):
        spans = ", ".join(f"{a:g}-{b:g} s" for a, b in res["gaps"])
        warn = (f" WARNING: the picture is black from {spans}: nothing covers that time. Fix the timing and render "
                "again, unless black is intended.")
    proj = ""
    if res.get("project"):
        pj = _rel(ctx, res["project"])
        proj = (f" Project file: {pj} - the user can open it in the Video Studio; to change this video later, read "
                "that file, edit its JSON and call edit_video with it (same output).")
    starts = res.get("scenes") or []
    scenes = (f" {len(starts)} scene(s) starting at " + ", ".join(f"{s:g}s" for s in starts) + ".") if starts else ""
    lay = res.get("layers") or {}
    layers = ", ".join(f"{v} {k} layer(s)" for k, v in lay.items() if v) or "no layers above the scenes"
    if res.get("ignored"):
        warn += (" NOT APPLIED - unknown fields were ignored: " + ", ".join(res["ignored"][:12]) + ". Use only the "
                 "documented fields (a logo is \"logo\": {\"src\", \"position\"}); do not say they are in the video.")
    if res.get("voice_swaps"):
        from .speech import swap_note
        warn += f" Voice-over: {swap_note(res['voice_swaps'])}"
    extras = ", ".join(x for x in (layers, f"{res.get('texts', 0)} scene text(s)",
                                   f"look {res['look']}" if res.get("look") not in (None, "none") else "",
                                   "music" if res.get("music") else "",
                                   f"{res['voice']} voice line(s)" if res.get("voice") else
                                   "NO voice-over (no narration / voiceover / say was given)",
                                   f"subtitles burned in ({res['subtitles']} lines)" if res.get("subtitles") else "") if x)
    if not res.get("voice"):
        warn += (" The video has NO spoken voice: the sound is music only. If a voice-over was wanted, call "
                 "edit_video again with \"narration\": [one line per photo] or \"voiceover\": {\"src\": "
                 "\"<your .mp3>\"} / {\"text\": \"...\"}; never say it has a voice-over.")
    return ToolResult(True, f"rendered {rel}: {res['duration']:.1f} s, {res['width']}x{res['height']}, "
                            f"{'with' if res['audio'] else 'without'} sound, {res['size'] // 1024} KB"
                            f"{'; ' + extras if extras else ''}.{scenes}{warn}{proj} A preview sheet of key frames "
                            f"({data.get('screenshot', 'none')}) is shown to the user; report only what this result says.{seen}",
                      data)


@tool("animate_image", '<tool name="animate_image" path="images/cafe.jpg" seconds="4" output="videos/cafe_moving.mp4">steam rising from the cup, people chatting, gentle camera push in</tool>',
      "Turn a photo into a short REAL video clip where things move (image-to-video AI: the paid services the user "
      "keyed in Settings first - Google Veo, fal.ai, Replicate, Runway - then free Wan 2.2 on Hugging Face GPUs, about "
      "40-60 s per photo with a daily free quota). The prompt says what "
      "should move, in English. In edit_video the same happens for photo scenes with \"animate\": true (or the whole "
      "video's \"animate\": true), so a photo video looks like footage instead of a slideshow; results are cached.",
      {"path": S("Photo in the working folder"), "prompt": S("What should move, in English"),
       "seconds": {"type": "number", "description": "Clip length 1.5-5 s (default 4)"},
       "output": S("Output .mp4 (default videos/<name>_moving.mp4)")},
      main="prompt", required=("path",))
async def animate_image(ctx, args, body):
    from . import animate
    src = _path(ctx, (args.get("path") or "").strip())
    if not src.is_file():
        return ToolResult(False, f"No such picture in the working folder: {args.get('path')}")
    out_rel = (args.get("output") or f"videos/{src.stem}_moving.mp4").strip()
    target = _path(ctx, out_rel if out_rel.lower().endswith(".mp4") else out_rel + ".mp4")
    if msg := await registry._network_gate(ctx, {"tool": "animate_image", "url": "https://huggingface.co"}):
        return ToolResult(False, msg)
    if msg := await gate(ctx, {"tool": "animate_image", "path": str(target)}, policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    try:
        secs = float(args.get("seconds") or 4)
    except ValueError:
        secs = 4.0
    try:
        clip, how = await animate.animate(src, ctx.root, (args.get("prompt") or body or "").strip(), secs)
    except animate.AnimateError as e:
        return ToolResult(False, f"animation failed: {e} The picture can still move with Ken Burns in edit_video.")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(clip, target)
    rel = _rel(ctx, target)
    ctx.files_changed.append(rel)
    return ToolResult(True, f"made {rel} from {_rel(ctx, src)} ({'cached' if how == 'cache' else how}). Use it as a "
                            "video scene in edit_video (or set \"animate\": true on the photo scene).",
                      {"path": rel, "files": [rel]})


@tool("generate_video", '<tool name="generate_video" output="videos/coffee.mp4" seconds="4" aspect="16:9">a barista pours '
      'latte art in a cozy cafe, steam rising, slow camera push in, cinematic</tool>',
      "Text-to-video and image-to-video with AI: makes a short REAL video clip (things move) from a description. "
      "Without image, the first frame is generated from the prompt (keyed image services first, else free FLUX), then "
      "it is animated by the AI video services of Settings in order (paid ones with a key: Google Veo, fal.ai, "
      "Replicate, Runway; then free Wan 2.2 on Hugging Face GPUs, 40-90 s per clip). With image=<photo path> that "
      "photo moves. "
      "Prompt in English: subject, action, camera move, mood. For a longer video make several clips and join them "
      "(with music, voice, titles) in edit_video.",
      {"prompt": S("What happens in the clip, in English"), "image": S("Optional: a photo in the working folder to animate"),
       "seconds": {"type": "number", "description": "Clip length 1.5-10 s (default 4; the free services make at most 5)"},
       "aspect": S("16:9 (default), 9:16 or 1:1", enum=["16:9", "9:16", "1:1"]),
       "output": S("Output .mp4 (default videos/<slug>.mp4)")},
      main="prompt", asks=("prompt",))
async def generate_video(ctx, args, body):
    from . import animate, imagegen
    prompt = (args.get("prompt") or body or "").strip()
    if not prompt and not args.get("image"):
        return ToolResult(False, "Describe the clip (prompt) or give image=<photo>.")
    from .stock import _slug
    slug = _slug(prompt)[:40] or "clip"
    out_rel = (args.get("output") or f"videos/{slug}.mp4").strip()
    target = _path(ctx, out_rel if out_rel.lower().endswith(".mp4") else out_rel + ".mp4")
    if msg := await registry._network_gate(ctx, {"tool": "generate_video", "url": "https://huggingface.co"}):
        return ToolResult(False, msg)
    if msg := await gate(ctx, {"tool": "generate_video", "path": str(target)}, policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    made = []
    if args.get("image"):
        frame = _path(ctx, str(args["image"]).strip())
        if not frame.is_file():
            return ToolResult(False, f"No such picture in the working folder: {args['image']}" + _did_you_mean(ctx, frame.name))
        service = "your photo"
    else:
        w, h = {"9:16": (768, 1344), "1:1": (1024, 1024)}.get(str(args.get("aspect") or ""), (1344, 768))
        try:
            data, service, _clean = await imagegen.generate(prompt + ", photorealistic, cinematic still, sharp focus", w, h)
        except Exception as e:  # noqa: BLE001 - every image service down
            return ToolResult(False, f"the first frame could not be generated: {str(e)[:200]}")
        frame = _path(ctx, f"images/{slug}-frame.jpg")
        frame.parent.mkdir(parents=True, exist_ok=True)
        frame.write_bytes(data)
        made.append(_rel(ctx, frame))
    try:
        secs = max(1.5, min(10.0, float(args.get("seconds") or 4)))
    except ValueError:
        secs = 4.0
    try:
        clip, how = await animate.animate(frame, ctx.root, prompt, secs, str(args.get("aspect") or "16:9"))
    except animate.AnimateError as e:
        return ToolResult(False, f"animation failed: {e} The frame {made[0] if made else _rel(ctx, frame)} can still be "
                                 "used as a photo scene (Ken Burns motion) in edit_video.", {"files": made})
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(clip, target)
    rel = _rel(ctx, target)
    made.append(rel)
    ctx.files_changed.extend(made)
    return ToolResult(True, f"made {rel} ({secs:.1f} s, first frame: {service}, motion: {how}). Join several clips with "
                            "music / voice / titles in edit_video (scenes: [{\"src\": \"" + rel + "\"}, ...]).",
                      {"path": rel, "files": made, "providers": [service, how]})


@tool("mobile_env", '<tool name="mobile_env" action="status"></tool>',
      # Sorun 18: short
      "Android emulator, iPhone simulator (platform=ios, only on a Mac with Xcode) and Maestro UI tests. Call status first: it returns every path "
      "(SDK, Java, gradle, adb), installed versions and the rules - no disk search needed. setup installs the SDK, "
      "emulator and Maestro once (no admin); java a portable JDK 17; start boots the emulator; install path=app.apk; "
      "launch package=; screenshot path=; flow path=flow.yaml (Maestro: 'appId: PACKAGE', a line '---', then one step per line: - launchApp, - tapOn: \"TEXT\" or {id: \"VIEW_ID\"}, - inputText: \"...\", - assertVisible: \".*PART.*\", - back, - takeScreenshot: shots/NAME); adb args=; gradle; sdk args=\"platforms;android-36\". "
      "preflight project=... checks version locks and migration. scaffold project=... ui=xml|compose configures API 36. "
      "Pin serial and avd for device actions. ready checks boot. timeout in seconds per stage. "
      "wrapper path=PROJECT gradle_version=8.13 creates and checks Gradle wrapper files. "
      "generate_icons source=icon.svg project=PROJECT adaptive=true round=true creates launcher resources. "
      "calculator_check package=... checks buttons (btn_* / display) and hardware keys on a foreground emulator app. "
      "open_studio project=... opens the project for the user in Android Studio (platform=ios: Xcode). "
      "platform=ios: status, start, build (scheme=), test, install path=X.app, launch package=<bundle id>, screenshot, flow. "
      "Web-based apps test faster in the browser tools.",
      {"action": S("Action", enum=["status", "setup", "java", "start", "install", "launch", "screenshot", "flow", "adb",
                                   "gradle", "sdk", "scaffold", "preflight", "ready", "wrapper", "generate_icons", "calculator_check", "open_studio", "build", "test"]),
       "platform": S("ios = the iPhone simulator on a Mac; default android", enum=["android", "ios"]), "scheme": S("ios build / test: the Xcode scheme"),
       "compact": {"type": "boolean", "description": "status only: JDK, Gradle and SDK build tools without device probes"},
       "project": S("Android project or application module folder"),
       "ui": S("Starter UI", enum=["xml", "compose"]), "api": S("Starter SDK level (36)"),
       "serial": S("adb serial, e.g. emulator-5554"), "avd": S("Exact virtual device name"),
       "timeout": {"type": "integer", "minimum": 1, "maximum": 900},
       "source": S("Standalone SVG path outside res/"),
       "adaptive": {"type": "boolean", "description": "Generate adaptive icon layers (default true)"},
       "round": {"type": "boolean", "description": "Generate round launcher resources (default true)"},
       "gradle_version": S("Gradle distribution version for wrapper, for example 8.13"),
       "path": S("APK, flow .yaml or screenshot path"), "package": S("Android package id for launch"),
       "args": S("adb arguments for action=adb")},
      main="action", required=("action",))
async def mobile_env(ctx, args, body):
    action = (args.get("action") or body or "status").strip().lower()
    budgets = {"start": 150, "ready": 120, "install": 120, "launch": 30, "flow": 300,
               "calculator_check": 240, "screenshot": 30, "adb": 60}
    if action == "open_studio" or str(args.get("platform") or "").strip().lower() == "ios":
        try:
            return await _open_studio(ctx, args) if action == "open_studio" else await _ios_action(ctx, args, action)
        except Exception as e:  # noqa: BLE001 - every failure is reported with its reason
            return ToolResult(False, f"{action} failed: {str(e)[:900]}")
    if action in ("build", "test"):
        return ToolResult(False, f"action={action} is for platform=ios; an Android project is built with the run tool: gradlew assembleDebug (flutter build apk --debug)")
    if action not in budgets:
        return await _mobile_action(ctx, args, action, body=body)
    try:
        limit = max(1, min(900, int(args.get("timeout") or budgets[action])))
        # the picture itself has its limit; the look of the vision model after it is not the device's time (2026-12-26: "timed out" with the picture saved)
        return await asyncio.wait_for(_mobile_action(ctx, args, action, limit), limit + 150 if action == "screenshot" else limit)
    except TimeoutError:
        return ToolResult(False, f"{action} timed out after {limit}s ({args.get('serial') or 'device'})")
    except ValueError as exc:
        return ToolResult(False, str(exc))


async def _open_studio(ctx, args) -> ToolResult:
    """The project in the program the user develops with: Android Studio, or Xcode for its iOS side."""
    import subprocess
    import sys

    from .. import find_tools
    project = _path(ctx, args.get("project") or args.get("path") or ".")
    if not project.is_dir():
        return ToolResult(False, f"no such folder: {args.get('project')}")
    if msg := await gate(ctx, {"tool": "mobile_env", "command": f"open {project}"}, policy.decide_file_write(project / "x", ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    if str(args.get("platform") or "").lower() == "ios":
        from . import ios
        if sys.platform != "darwin" or not find_tools.xcodes():
            return ToolResult(False, ios.NOT_HERE if sys.platform != "darwin" else ios.NO_XCODE)
        _, target = ios.project_of(project)
        subprocess.Popen(["open", "-a", str(find_tools.xcodes()[0]), str(target)])
        return ToolResult(True, f"Xcode opens {target.name}")
    studio = next((s for p in find_tools.studios() if (s := find_tools.studio_info(p))["exe"]), None)
    if not studio:
        return ToolResult(False, "Android Studio is not installed (developer.android.com/studio); the app builds and tests without it")
    if not any((project / f).is_file() for f in ("settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts", "pubspec.yaml")):
        project = next((d for d in (project / "android",) if (d / "settings.gradle").is_file() or (d / "settings.gradle.kts").is_file()), None) or project
    subprocess.Popen([studio["exe"], str(project)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     **({"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} if sys.platform == "win32" else {"start_new_session": True}))
    return ToolResult(True, f"Android Studio {studio['version']} opens {project}")


async def _ios_action(ctx, args, action: str) -> ToolResult:
    """The iPhone simulator with the same words as the Android device."""
    from . import ios
    st = await ios.status()
    if action == "status":
        return ToolResult(True, json.dumps(st, ensure_ascii=False))
    if not st["available"]:
        return ToolResult(False, st["why"])
    if action not in ("start", "ready", "build", "test", "install", "launch", "screenshot", "flow"):
        return ToolResult(False, f"platform=ios has no {action}: status, start, build, test, install, launch, screenshot, flow")
    serial, name = str(args.get("serial") or getattr(ctx, "ios_target", "") or ""), str(args.get("avd") or "")
    dev = await ios.start(serial, name)
    ctx.ios_target = dev["udid"]
    who = f"{dev['name']}, iOS {dev['ios']}, {dev['udid']}"
    if action in ("start", "ready"):
        return ToolResult(True, f"simulator running: {who}", {"serial": dev["udid"]})
    if action in ("build", "test"):
        project = _path(ctx, args.get("project") or ".")
        if msg := await gate(ctx, {"tool": "mobile_env", "path": str(project)}, policy.decide_file_write(project / "build" / "x", ctx.root, ctx.mode)):
            return ToolResult(False, msg)
        ok, said, app = await ios.build(project, dev, str(args.get("scheme") or ""), action == "test")
        return ToolResult(ok, (f"{action} passed on {who}" if ok else f"{action} FAILED:\n{said}") + (f"\napp: {_rel(ctx, app)} ({ios.bundle_id(app)})" if app and ok else ""))
    if action == "install":
        app = _path(ctx, args.get("path") or "")
        if not (app / "Info.plist").is_file():
            return ToolResult(False, f"{args.get('path')}: no .app folder for the simulator (an .ipa for a phone does not run in it)")
        ok, said = await ios.install(dev, app)
        return ToolResult(ok, f"installed {said} on {who}" if ok else said)
    if action == "launch":
        ok, said = await ios.launch(dev, str(args.get("package") or "").strip())
        return ToolResult(ok, said)
    if action == "flow":
        return await _run_flows(ctx, str(args.get("path") or ""), dev["udid"], 300)
    target = _path(ctx, args.get("path") or "shots/iphone.png")
    if msg := await gate(ctx, {"tool": "mobile_env", "path": str(target)}, policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    await ios.screenshot(dev, target)
    rel = _rel(ctx, target)
    ctx.files_changed.append(rel)
    from .visual import describe_for
    seen = await describe_for(ctx.model, target, ctx.goal)
    return ToolResult(True, f"saved {rel}" + (f"\n{seen[0]} looked at the screen:\n{seen[1]}" if seen else ""), {"path": rel, "files": [rel], "screenshot": rel})


def _flow_files(ctx, wish: str) -> list[Path]:
    """One flow, several with commas between, or a folder with all of its flows by name."""
    from . import maestro_flow
    out: list[Path] = []
    for one in [x.strip() for x in re.split(r"[,;\n]", wish) if x.strip()]:
        p = _path(ctx, one)
        if p.is_dir():
            out += [f for f in sorted(p.glob("*.y*ml")) if maestro_flow.is_flow(f.read_text("utf-8", "replace"))]
        elif p.is_file():
            out.append(p)
        else:
            return []
    return list(dict.fromkeys(out))


async def _run_flows(ctx, wish: str, serial: str, limit: float) -> ToolResult:
    """The flows on the device, several of them in one go: Maestro needs ten seconds to begin, and one call for each of six flows cost
    six beginnings and six turns of the model (the user, 2026-12-26: the tests take too long)."""
    from . import maestro_flow, mobile
    flows = _flow_files(ctx, wish)
    if not flows:
        there = sorted(_rel(ctx, p) for p in ctx.root.glob("**/*.y*ml") if "node_modules" not in p.parts and "build" not in p.parts
                       and maestro_flow.is_flow(p.read_text("utf-8", "replace")))[:8]
        return ToolResult(False, f"no such flow file: {wish}. " + (f"Flows here: {', '.join(there)}" if there else "None is written yet. " + maestro_flow.FORMAT))
    maestro = shutil.which("maestro", path=mobile.env()["PATH"])
    if not maestro:
        return ToolResult(False, "Maestro is not installed: call mobile_env action=setup")
    put_right, texts = "", []
    for flow in flows:
        text = flow.read_text(encoding="utf-8", errors="replace")
        whole = maestro_flow.whole(text, ctx.root)
        if (first := maestro_flow.opened(whole)) != whole:
            whole, put_right = first, put_right + f"[{_rel(ctx, flow)} did not open the app: '- launchApp' now stands first.]\n"
        if whole != text:
            flow.write_text(whole, encoding="utf-8")
            ctx.files_changed.append(_rel(ctx, flow))
        if whole.splitlines()[:1] != text.splitlines()[:1]:
            put_right += f"[{_rel(ctx, flow)} had no head: '{whole.splitlines()[0]}' and a line '---' now stand above its steps.]\n"
        if wrong := maestro_flow.errors(whole):  # said at once with every line, not one by one after ten seconds on the device each
            return ToolResult(False, put_right + f"{_rel(ctx, flow)} was not run, Maestro does not accept it:\n"
                              + "\n".join(f"  line {ln}: {why}" for ln, why in wrong) + f"\n{maestro_flow.FORMAT}")
        texts.append(whole)
    many = len(flows) > 1
    if many and not all(maestro_flow.steps(t) for t in texts):  # one that cannot be read as a list of steps: one after the other then
        said = []
        for flow in flows:
            res = await _run_flows(ctx, _rel(ctx, flow), serial, limit)
            said.append(res)
            if not res.ok:
                break
        return ToolResult(said[-1].ok, "\n".join(f"{_rel(ctx, f)}: {'passed' if r.ok else r.output}" for f, r in zip(flows, said)),
                          {"files": [x for r in said for x in (r.data or {}).get("files") or []]})
    limit = max(limit, 60.0 * len(flows))
    box = ctx.root / ".tmp"

    def made(text: str, name: str) -> Path:
        box.mkdir(parents=True, exist_ok=True)
        (box / name).write_text(text, encoding="utf-8")
        return box / name
    # run in the working folder: older Maestro versions put '- takeScreenshot: shots/x' there, newer ones under
    # ~/.maestro/tests; either way the pictures end up in the project (_flow_shots)
    t_flow = time.time()
    whole = maestro_flow.joined(texts) if many else texts[0]
    runs, at, went = made(whole, "flows.all.yaml") if many else flows[0], 0, ""
    used, typed, before, all_flows = [runs], "", 0, flows
    for _ in range(8):
        code, out = await mobile._run(maestro, "--device", serial, "test", str(runs), timeout=limit, cwd=str(ctx.root))
        if code and not maestro_flow.done(out) and "FAILED" not in out and time.time() - t_flow < 40:  # Maestro's helper on the device was gone before the first step
            code, out = await mobile._run(maestro, "--device", serial, "test", str(runs), timeout=limit, cwd=str(ctx.root))
        seen = await _screen_now(serial) if code else ""
        n = at + maestro_flow.done(out)
        k = maestro_flow.owner(texts, n) if many else 0
        fit, why = maestro_flow.fitted(texts[k], out, seen)
        if not typed and seen and (typed := maestro_flow.lost_letter(texts[k], seen)) and re.search(r"clearState\s*:\s*true", texts[k]):
            put_right += f"[{_rel(ctx, flows[k])}: Maestro lost a letter while typing \"{typed}\", no fault of the app: this flow was run again.]\n"
            whole, went = maestro_flow.joined(texts[k:]) if many else texts[k], ""
            at, runs = 0, made(whole, "flows.again.yaml")
            used.append(runs)
            before += k
            texts, flows = texts[k:], flows[k:]
            continue
        if not why or time.time() - t_flow > limit:
            break
        texts[k] = fit
        flows[k].write_text(fit, encoding="utf-8")
        ctx.files_changed.append(_rel(ctx, flows[k]))
        whole, put_right = maestro_flow.joined(texts) if many else fit, put_right + f"[{_rel(ctx, flows[k])}: {why}]\n"
        if more := maestro_flow.rest(whole, out, at):  # on from that step: what was typed into the app is not typed twice
            went += "".join(x + "\n" for x in re.sub(r"\x1b\[[0-9;]*m", "", out).splitlines() if x.rstrip().endswith("... COMPLETED"))
            at, runs = more[1], made(more[0], f"{flows[k].stem}.rest.yaml")
            used.append(runs)
        elif re.search(r"clearState\s*:\s*true", texts[0]):  # it begins with an empty app: from the start again is the same
            at, runs, went = 0, made(whole, "flows.all.yaml") if many else flows[0], ""
        else:
            put_right += "[Run it again yourself: what it has already done in the app stands there.]\n"
            break
    brought = await asyncio.to_thread(_flow_shots, ctx.root, used, t_flow)
    dirs = {ctx.root, ctx.root / "shots", ctx.root / "screenshots", flows[0].parent, flows[0].parent / "shots", *(p.parent for p in brought)}
    shots = sorted({p for d in {d.resolve() for d in dirs} if d.is_dir() for p in d.glob("*.png") if p.stat().st_mtime >= t_flow - 1})[:24]
    rels = [_rel(ctx, p) for p in shots]
    ctx.files_changed += rels
    out = (went + "[from the corrected step on]\n" if went else "") + re.sub(r"\x1b\[[0-9;]*m", "", out)
    out = re.sub(r"(?m)^[╭│╰].*\n?|^==== Debug output.*\n?", "", out)  # Maestro's advertisement for its cloud
    if many:
        texts, flows = [""] * before + texts, all_flows
        sums = [maestro_flow.steps(t) for t in texts]
        k = len(flows) if code == 0 else maestro_flow.owner(texts, n) if not before else before + maestro_flow.owner(texts[before:], n)
        put_right += f"{len(flows)} flows in {time.time() - t_flow:.0f} s: " + "; ".join(
            f"{_rel(ctx, f)} " + ("passed" if i < k else f"STOPPED at step {n - sum(sums[:i]) + 1} of {sums[i]}" if i == k else "not run yet") for i, f in enumerate(flows)) + "\n"
        if code:
            put_right += "Put it right, then run from that flow on (path with commas between, or the folder when the first one clears the app).\n"
        out = out[-1800:] if code else ""
    elif more_ := [f for f in _flow_files(ctx, _rel(ctx, flows[0].parent)) if f != flows[0]]:
        put_right += f"({len(more_)} more flows stand in {_rel(ctx, flows[0].parent)}: path={_rel(ctx, flows[0].parent)} runs all of them in one go.)\n"
    if seen:
        out = out[-2000:] + maestro_flow.covered(out, seen) + ("\nOn the screen now, where the flow stopped (texts and ids a step can name; a text is matched as a whole, "
                            f"for a part of it write \".*part.*\"):\n{seen}")
    return ToolResult(code == 0, put_right + out[-4500:] + (f"\nScreenshots: {', '.join(rels)}" if rels else ""), {"files": rels} if rels else {})


def _flow_shots(root: Path, flows: list[Path], since: float) -> list[Path]:
    """The pictures a flow just took, brought into the project under the names the flow gave them: Maestro keeps them in
    ~/.maestro/tests/<time>/<flow>/takeScreenshot, so a flow that says shots/01.png left no such file behind."""
    out: dict[Path, None] = {}
    base = Path.home() / ".maestro" / "tests"
    for run in sorted(base.iterdir()) if base.is_dir() else []:
        try:
            if run.stat().st_mtime < since - 1 or not any(str(f) in log_ for log_ in [(run / "maestro.log").read_text("utf-8", "replace")] for f in flows):
                continue  # an older run, or another project's
        except OSError:
            continue
        for shots in run.glob("*/takeScreenshot"):
            for pic in shots.rglob("*.png"):
                to = (root / pic.relative_to(shots)).resolve()
                if to.is_relative_to(root.resolve()):
                    to.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(pic, to)  # not copy2: the time of the copy is what tells it from an older one
                    out[to] = None
    return list(out)


async def _app_in_front(root: Path, serial: str) -> str:
    """The project's app is opened when the phone stands on its start page (after a flow's end it does): its id then, else "".
    A picture of the start page was judged as the app, and three steps went by (2026-12-26)."""
    from ..agents.factory import app_id
    from . import mobile
    try:
        if not (app := await asyncio.to_thread(app_id, root)):
            return ""
        _, out = await mobile.adb("-s", serial, "shell", "dumpsys activity activities | grep -m1 -E 'mResumedActivity|topResumedActivity'", timeout=15)
        if not re.search(r"launcher", out, re.I) or f"{app}/" in out:
            return ""
        _, out = await mobile.adb("-s", serial, "shell", "monkey", "-p", app, "-c", "android.intent.category.LAUNCHER", "1", timeout=20)
        if "Events injected: 1" not in out:
            return ""
        await asyncio.sleep(4)
        return app
    except Exception:  # noqa: BLE001 - an extra, never the reason a picture is not taken
        return ""


async def _screen_now(serial: str) -> str:
    """What stands on the device's screen, from its own UI dump ('' when it cannot be read)."""
    from . import maestro_flow, mobile
    try:
        code, _ = await mobile.adb("-s", serial, "shell", "uiautomator dump /sdcard/aiiq_ui.xml", timeout=20)
        code, xml = await mobile.adb("-s", serial, "shell", "cat /sdcard/aiiq_ui.xml", timeout=20)
        return maestro_flow.on_screen(xml) if "<hierarchy" in xml else ""
    except Exception:  # noqa: BLE001 - an extra, never the reason a result is lost
        return ""


async def _mobile_action(ctx, args, action, limit=0, body=""):
    from . import mobile
    try:
        serial, avd = args.get("serial", ""), args.get("avd", "")
        if not serial and not avd and action != "adb":
            serial, avd = getattr(ctx, "mobile_target", ("", ""))
        if action in ("scaffold", "preflight"):
            from .android_project import prepare
            return await prepare(ctx, args, action)
        if action == "ready":
            if not serial:
                serial = await mobile.select_device(avd=avd)
            st = await mobile.ready(serial, avd, max(0.1, limit - 0.5))
            ctx.mobile_target = (serial, avd)
            return ToolResult(True, str(st), st)
        if action in ("install", "launch", "flow", "screenshot", "calculator_check"):
            serial = await mobile.device(serial, avd)
            ctx.mobile_target = (serial, avd)
        if action in ("generate_icons", "wrapper"):
            from .android_assets import generate
            return await generate(ctx, action, args)
        if action == "calculator_check":
            from .calculator_checks import android
            cases = await android(ctx, args.get("package", ""), serial)
            return ToolResult(all(case["ok"] for case in cases), json.dumps(cases, ensure_ascii=False),
                              {"run_id": ctx.run_id, "checks": cases})
        if action == "status":
            if str(args.get("compact", "")).lower() == "true":
                from .info_fields import lines
                return ToolResult(True, "\n".join(lines(await mobile.build_status())))
            return ToolResult(True, json.dumps(await mobile.status(), ensure_ascii=False))
        if action == "setup":
            if msg := await gate(ctx, {"tool": "mobile_env", "path": str(mobile.ROOT)}, policy.decide_file_write(
                    mobile.ROOT / "x", ctx.root, ctx.mode)):
                return ToolResult(False, msg)
            st = await mobile.setup()
            return ToolResult(True, "Android test environment ready: " + json.dumps(st, ensure_ascii=False))
        if action == "java":
            if msg := await gate(ctx, {"tool": "mobile_env", "path": str(mobile.JDK_DIR)}, policy.decide_file_write(
                    mobile.JDK_DIR / "x", ctx.root, ctx.mode)):
                return ToolResult(False, msg)
            home = await mobile.install_java()
            return ToolResult(True, f"Java 17 ready (portable): JAVA_HOME={home}; mobile_env commands use it "
                                    "automatically. For a shell command set $env:JAVA_HOME and PATH to it.")
        if action == "start":
            # always with its window where there is a desktop: models asked for headless, and the user saw nothing of the test
            st = await mobile.start(avd, serial=serial, timeout=max(.1, limit - 10))
            ctx.mobile_target = (st["serial"], st["avd"])
            return ToolResult(True, f"emulator running: {st['devices']}", st)
        if action == "install":
            apk = _path(ctx, args.get("path") or "")
            if not apk.is_file():
                return ToolResult(False, f"no such APK: {args.get('path')}" + _did_you_mean(ctx, apk.name))
            code, out = await mobile.adb("-s", serial, "install", "-r", "-t", str(apk), timeout=limit)
            return ToolResult(code == 0 and "Success" in out, out[-1500:], {"serial": serial, "avd": avd})
        if action == "launch":
            pkg = (args.get("package") or "").strip()
            if not re.fullmatch(r"[\w.]+", pkg):
                raise ValueError("Invalid package id")
            code, out = await mobile.adb("-s", serial, "shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1")
            return ToolResult(code == 0 and "Events injected: 1" in out, out[-800:], {"serial": serial, "avd": avd})
        if action == "screenshot":
            target = _path(ctx, args.get("path") or "shots/device.png")
            if msg := await gate(ctx, {"tool": "mobile_env", "path": str(target)},
                                 policy.decide_file_write(target, ctx.root, ctx.mode)):
                return ToolResult(False, msg)
            opened = await _app_in_front(ctx.root, serial)
            await mobile.screenshot(target, serial, limit)
            rel = _rel(ctx, target)
            ctx.files_changed.append(rel)
            from .visual import describe_for
            # nobody looked at the phone's screen unless the model thought of it; the texts are what a flow's steps can name
            seen, texts = await asyncio.gather(describe_for(ctx.model, target, ctx.goal), _screen_now(serial))
            return ToolResult(True, f"saved {rel}" + (f" ({opened} was not on the screen, the phone's start page was: it was opened first)" if opened else "") + (f"\n{seen[0]} looked at the screen:\n{seen[1]}" if seen else " (no model that sees could look at it)")
                              + (f"\nTexts and ids on the screen (for a flow's steps):\n{texts}" if texts else ""),
                              {"path": rel, "files": [rel], "screenshot": rel})
        if action == "flow":
            return await _run_flows(ctx, str(args.get("path") or ""), serial, limit)
        if action == "gradle":
            if msg := await gate(ctx, {"tool": "mobile_env", "path": str(mobile.gradle_dir())}, policy.decide_file_write(
                    mobile.gradle_dir() / "x", ctx.root, ctx.mode)):
                return ToolResult(False, msg)
            ver = (args.get("args") or mobile.GRADLE_VERSION).strip()
            path = await mobile.install_gradle(ver)
            return ToolResult(True, f"Gradle {ver} ready: {path} (shared by all projects; use this path, or make a "
                                    f"wrapper in the project with: \"{path}\" wrapper --gradle-version {ver})")
        if action == "sdk":
            pkgs = shlex.split(args.get("args") or body or "--list")
            if pkgs != ["--list"]:
                if msg := await gate(ctx, {"tool": "mobile_env", "path": str(mobile.sdk_root())},
                                     policy.decide_file_write(mobile.sdk_root() / "x", ctx.root, ctx.mode)):
                    return ToolResult(False, msg)
            code, out = await mobile.sdk_install(pkgs)
            return ToolResult(code == 0, (clip(out, 9000) if pkgs == ["--list"] else out[-4000:]) + ("" if pkgs == ["--list"] else
                              "\nInstalled now: " + json.dumps(mobile.sdk_inventory(mobile.sdk_root()), ensure_ascii=False)))
        if action == "adb":
            argv = shlex.split(args.get("args") or "devices")
            if serial or avd:
                if any(v in argv for v in ("-s", "-t", "-d", "-e")):
                    raise ValueError("Use serial only once")
                argv = ["-s", await mobile.select_device(serial, avd), *argv]
            code, out = await mobile.adb(*argv, timeout=limit, cwd=str(ctx.root))  # "pull /sdcard/ui.xml ui.xml" lands in the project
            return ToolResult(code == 0, out[-3000:])
    except Exception as e:  # noqa: BLE001 - every failure is reported with its reason
        return ToolResult(False, f"{action} failed: {str(e)[:500]}")
    return ToolResult(False, f"unknown action {action}")


@tool("speech_to_text", '<tool name="speech_to_text" path="interview.mp4" language="tr" model="base"></tool>',
      "Turn the speech in an audio or video file into text, offline (faster-whisper on the CPU): returns the "
      "transcript with timestamps and writes <name>.srt (subtitles) and <name>.txt into the working folder. "
      "language: optional (auto-detected); model: tiny (fastest), base (default), small or medium (more accurate, "
      "slower); minutes: only the first N minutes.",
      {"path": S("Audio or video file in the working folder"), "language": S("Optional language code: tr, en..."),
       "model": S("tiny | base | small | medium"),
       "minutes": {"type": "integer", "description": "Only the first N minutes (default: all)"}},
      required=("path",))
async def speech_to_text(ctx, args, body):
    from . import speech
    target = _path(ctx, (args.get("path") or body or "").strip())
    if not target.is_file():
        return ToolResult(False, f"No such file in the working folder: {args.get('path') or body}")
    from .media_inspect import AUDIO, VIDEO
    if target.suffix.lower() not in AUDIO | VIDEO:
        return ToolResult(False, f"{target.name} is not an audio or video file. For a picture use inspect_media "
                                 "(it reads the text in it with OCR).")
    out_dir = target.parent
    if msg := await gate(ctx, {"tool": "speech_to_text", "path": str(out_dir / (target.stem + ".srt"))},
                         policy.decide_file_write(out_dir / (target.stem + ".srt"), ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    try:
        res = await speech.speech_to_text(target, out_dir, (args.get("language") or "").strip() or None,
                                          (args.get("model") or "base").strip(),
                                          float(re.sub(r"[^\d.]", "", str(args.get("minutes") or "")) or 0))
    except ImportError:
        return ToolResult(False, "faster-whisper is not installed (run install.bat / install.sh).")
    except Exception as e:
        return ToolResult(False, f"speech to text failed: {type(e).__name__}: {str(e)[:200]}")
    srt, txt = _rel(ctx, res["srt"]), _rel(ctx, res["txt"])
    ctx.files_changed += [srt, txt]
    if not res["segments"]:
        return ToolResult(True, f"No speech was found in {target.name} (silence or music only).", {"path": txt})
    return ToolResult(True, clip(
        f"Transcribed {res['segments']} segments, {int(res['duration'])} s of speech, language {res['language']}; "
        f"saved {srt} (subtitles) and {txt} (plain text).\nShow the transcript to the user as this table (translate "
        f"the header to the user's language, keep the times), then name the two files:\n\n{res['text']}", 16000),
        {"path": txt, "files": [srt, txt]})


@tool("text_to_speech", '<tool name="text_to_speech" path="audio/intro.mp3" language="tr" gender="female" srt="true">text to read</tool>',
      # Sorun 18: short; the options are in the parameters
      "Turn text into natural speech: writes an .mp3 (or .wav/.m4a), any length. Leave voice empty for the user's "
      "default voice of the language (gender picks female/male); voice= only an id the user has (Settings > Voices). "
      "Inline cues before a sentence ([laughs], [whispers], [sad]) set its mood and are not read aloud. Dialogs: lines "
      "'Name: text' with speakers {\"Ayşe\": \"female\", \"Can\": \"male\"}. srt=true also writes timed subtitles.",
      {"text": S("The text to read"), "path": S("Output path (default speech.mp3)"),
       "language": S("Language code: tr, en, de..."), "gender": S("female | male"),
       "voice": S("Optional exact voice id"),
       "rate": {"type": "number", "description": "Speed 0.5-2.0 (default from settings)"},
       "pitch": {"type": "number", "description": "Semitones -6..+6"},
       "emotion": {"type": "number", "description": "0 calm .. 1 expressive"},
       "mood": S("Mood of the whole reading", enum=["", "happy", "excited", "calm", "sad", "angry", "surprised",
                                                     "whisper", "curious", "mysterious", "sarcastic", "fearful",
                                                     "tender", "serious"]),
       "pause": {"type": "number", "description": "Seconds between sentences"},
       "studio": S("Finish", enum=["natural", "podcast", "broadcast", "video", "warm", "none"]),
       "effect": S("A character over the voice", enum=["", *voicefx.FX]),
       "effect_amount": {"type": "number", "description": "0..1, default 0.6"},
       "speakers": {"type": "object", "description": "Dialog: {speaker name: voice id | female | male}"},
       "srt": {"type": "boolean", "description": "Also write a .srt subtitle file with the real timings"}},
      main="text", required=("text",))
async def text_to_speech(ctx, args, body):
    from . import speech
    text = (args.get("text") or body or "").strip()
    if not text:
        return ToolResult(False, "Give the text to read.")
    rel = (args.get("path") or "speech.mp3").strip()
    target = _path(ctx, rel if rel.lower().endswith((".mp3", ".wav", ".m4a", ".ogg", ".flac")) else rel + ".mp3")
    if msg := await gate(ctx, {"tool": "text_to_speech", "path": str(target)},
                         policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)

    def num(k):
        try:
            return float(args[k]) if args.get(k) not in (None, "") else None
        except (TypeError, ValueError):
            return None
    speakers = args.get("speakers")
    if isinstance(speakers, str):
        try:
            speakers = json.loads(speakers)
        except ValueError:
            speakers = None
    speakers = {str(k): str(v or "") for k, v in speakers.items()} if isinstance(speakers, dict) else None
    voice = str(args.get("voice") or "").strip()
    try:
        res = await speech.text_to_speech(
            text, target, speech.reading_lang(args.get("language"), voice, ctx.lang or "tr"),
            voice, (args.get("gender") or "").strip(), num("rate"),
            pitch=num("pitch"), emotion=num("emotion"), pause=num("pause"),
            mood=(str(args.get("mood")).strip().lower() if args.get("mood") else None),
            preset=(args.get("studio") or None), speakers=speakers, effect=str(args.get("effect") or "").strip().lower(), effect_amount=num("effect_amount"),
            srt=str(args.get("srt", "")).lower() in ("true", "1", "yes"))
    except Exception as e:  # offline, unknown voice...
        return ToolResult(False, f"text to speech failed: {str(e)[:200]}")
    out = _rel(ctx, target)
    ctx.files_changed.append(out)
    extra = ""
    if res.get("srt"):
        ctx.files_changed.append(_rel(ctx, res["srt"]))
        extra += f", subtitles {_rel(ctx, res['srt'])}"
    from ..voice import emotion as acting
    how = f" {acting.note(res['voice'])}" if args.get("mood") or acting.has_cues(text) else ""
    if len(res.get("voices") or []) > 1:
        extra += f", voices {', '.join(res['voices'])}"
    return ToolResult(True, f"saved {out} ({res['bytes'] // 1024} KB, {res['duration']} s, voice {res['voice']}"
                            f"{extra}, {res['chars']} characters). The user plays it in the chat and can pick another "
                            "voice there (with previews)." + how
                            + (f" Note: {speech.swap_note(res['swaps'])}" if res["swaps"] else ""),
                      {"path": out, "tts": {"text": text[:20000], "voice": res["voice"], "lang": res["lang"],
                                            "voice_name": await speech.voice_name(res["voice"]),
                                            # what was asked for; the rest follows Settings > Voices
                                            **{k: v for k, v in (("rate", num("rate")), ("pitch", num("pitch")),
                                                                 ("emotion", num("emotion")), ("mood", args.get("mood")),
                                                                 ("studio", args.get("studio")), ("srt", bool(res.get("srt"))),
                                                                 ("speakers", (speakers or {}) if res["dialog"] and not voice
                                                                  else None)) if v not in (None, "", False)}}})


@tool("sound_effect", '<tool name="sound_effect" path="sounds/whoosh.wav">whoosh</tool>',
      "Get a sound effect as a file. sound: the name of a built-in one (made here in a moment, free, any length): whoosh, riser, impact, pop, ding, typing, boing, "
      "drum-roll, sad-trombone, applause, rain, night ...; call without sound to see all. Any other sound: describe it in English; ElevenLabs makes "
      "it when the user has it (credits), else a free recording is searched and credited. In a video: edit_video add_clips "
      "{\"type\": \"audio\", \"src\": path, \"start\": seconds, \"volume\": 0.6}.",
      {"sound": S("Built-in name, or what is heard, in English"), "path": S("Output file (default sounds/<name>.wav or .mp3)"),
       "seconds": {"type": "number", "description": "Length; default the sound's own"},
       "source": S("Where from; empty = built-in name, then ElevenLabs, then free recordings", enum=["", "built-in", "elevenlabs", "free"]),
       "loop": {"type": "boolean", "description": "ElevenLabs: ends as it begins, for a bed under a scene"},
       "seed": {"type": "integer", "description": "Built-in: another number gives a variation"}},
      main="sound")
async def sound_effect(ctx, args, body):
    from . import sfx, sound
    want = str(args.get("sound") or body or "").strip()
    if not want:
        return ToolResult(True, "Built-in sounds:\n" + sound.table())
    try:
        secs, seed = float(args.get("seconds") or 0), int(args.get("seed") or 0)
    except (TypeError, ValueError):
        return ToolResult(False, "seconds and seed are numbers")
    source, key = str(args.get("source") or "").strip().lower(), want.lower().replace(" ", "-").replace("_", "-")
    made = key in sfx.SOUNDS and source in ("", "built-in")
    if source == "built-in" and not made:
        return ToolResult(False, f"No built-in sound {want!r}.\n{sound.table()}")
    rel = str(args.get("path") or "").strip() or f"sounds/{key if made else sound._name(want)}.wav"
    target = _path(ctx, rel).with_suffix(".wav" if made else ".mp3")
    if msg := await gate(ctx, {"tool": "sound_effect", "path": str(target)}, policy.decide_file_write(target, ctx.root, ctx.mode)):
        return ToolResult(False, msg)
    try:
        if made:
            res = await sound.built_in(key, target, secs, seed)
        else:
            cloud = source == "elevenlabs" or (not source and sound.eleven_ready())
            if msg := await registry._network_gate(ctx, {"tool": "sound_effect", "url": "https://api.elevenlabs.io" if cloud else "https://api.openverse.org"}):
                return ToolResult(False, msg)
            if cloud:
                res = await sound.eleven(want, target, secs, str(args.get("loop", "")).lower() in ("true", "1", "yes"))
            else:
                rows = await sound.nearest(want)
                if not rows:
                    return ToolResult(False, f"No free recording of {want!r}: use fewer, plainer English words, or a built-in sound:\n{sound.table()}")
                fits = [r for r in rows if r["duration"] and r["duration"] <= (secs * 3 if secs else 20)] or rows
                res = await sound.recording(fits[0], target)
    except (sound.SoundError, OSError) as e:
        return ToolResult(False, f"no sound: {str(e)[:300]}\nThe built-in sounds need no network:\n{sound.table()}")
    except Exception as e:  # noqa: BLE001 - the network
        return ToolResult(False, f"no sound: {type(e).__name__}: {str(e)[:200]}")
    if "duration" not in res:
        from .video_edit import _probe_sync
        res["duration"] = round((await asyncio.to_thread(_probe_sync, target)).get("duration") or 0, 2)
    out = _rel(ctx, target)
    ctx.files_changed.append(out)
    return ToolResult(True, f"saved {out} ({res['duration']} s, {res['source']})", {"path": out})
