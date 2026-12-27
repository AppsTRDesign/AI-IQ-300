"""look_over: the pages of a site, or the screens of an Android app, opened, measured and photographed when the model asks.
The same look for the app's own models, team members and MCP programs; nothing of it runs by itself."""
from __future__ import annotations

import asyncio
import shutil
from pathlib import Path

from .registry import S, ToolResult, tool


async def over(ctx, goal: str, see: bool, home: Path) -> tuple[bool, str, list[Path]]:
    """(no errors, the report, the pictures). Errors and measures are certain; what a model that sees says comes only with see."""
    from . import appwalk, code_place, pagewalk
    look: dict = {"shots": [], "style": {}}
    wrong = await pagewalk.walk(ctx.root, ctx.owner, ["index.html"], look)
    if not look["shots"]:
        kept = ctx.files_changed, getattr(ctx, "started", 0.0)
        ctx.files_changed, ctx.started = ["app.kt"], 0.0  # every screen of the built app, not only this task's
        try:
            wrong += await appwalk.for_ctx(ctx, look)
        finally:
            ctx.files_changed, ctx.started = kept
    if not look["shots"] and not wrong:
        return False, ("Nothing to open here: no page the app can serve (index.html, index.php, a running server of this project), and no built APK with a "
                       "running emulator (mobile_env action=start)."), []
    who, seen = "", []
    if see and look["shots"]:
        maps = await asyncio.to_thread(pagewalk.map_lines, ctx.root, look.get("map") or {})
        who, seen = await pagewalk.design(getattr(ctx, "model", "") or "mcp", goal, look["shots"], look.get("kind", "web"), look.get("names") or (), getattr(ctx, "lang", "") or "",
                                          look.get("pictures"), look.get("kit", ""), look.get("sizes"), look.get("slides"), maps, pagewalk.style_rows(look))
    measured = await asyncio.to_thread(code_place.tie, ctx.root, pagewalk.style_rows(look))
    seen = await asyncio.to_thread(code_place.tie, ctx.root, seen) if seen else []
    wrong = await asyncio.to_thread(code_place.tie, ctx.root, wrong)
    app = look.get("kind") == "app"
    pages = len({pagewalk._page_of(n) for n, _ in look["shots"]})
    said = [f"Opened {pages} {'screens' if app else 'pages'}" + ("" if app else " at computer, tablet and phone size, forms sent once") + f", {len(look['shots'])} pictures."]
    said.append("Errors:\n" + "\n".join(f"- {x}" for x in wrong) if wrong else "No errors.")
    if measured:
        said.append("Measured on the pages (file and line where the app could tie it):\n" + "\n".join(f"- {x}" for x in measured))
    if see:
        said.append(("Seen by " + (who or "a model") + ":\n" + "\n".join(f"- {x}" for x in seen)) if seen else
                    f"{who} looked at every picture and found nothing to change." if who else "No model that sees can look now: look at the pictures with inspect_media.")
    if sizes := look.get("sizes"):
        said.append("Smallest text: " + ", ".join(f"{p} {s} px" for p, s in list(sizes.items())[:12]))
    if doors := look.get("doors"):
        said.append("Sign-in pages: " + ", ".join(doors) + ". Name each of them to the user, with the accounts that are there.")
    await asyncio.to_thread(shutil.rmtree, home, True)
    home.mkdir(parents=True, exist_ok=True)
    out = []
    for n, data in enumerate(await asyncio.to_thread(pagewalk._sheets, look["shots"]) if look["shots"] else [], 1):
        (f := home / f"pages-{n}.jpg").write_bytes(data)
        out.append(f)
    return not wrong, "\n\n".join(said), out


@tool("look_over", '<tool name="look_over" goal="what the site or app is for" see="false"></tool>',
      "See the site of the working folder as its visitors do, or the built Android app on the running emulator: every page the site links to "
      "opened in a real browser at computer, tablet and phone size and its forms sent once (every screen of the app tapped through). You get the "
      "errors (JavaScript, missing files, broken pictures, forms that fail), what is measured on the pages (text cut off or wider than the "
      "screen, too small, too little contrast, controls too small to tap), each tied to its file and line where possible, and the pictures "
      "of all pages to look at with inspect_media. see=true also has a model that sees judge the pictures (slower).",
      {"goal": S("What the site or app is for and what the user asked for, in a sentence or two"),
       "see": S("true: a model that sees also looks at the pictures", enum=["true", "false"])}, main="goal")
async def look_over(ctx, args, body):
    goal = str(body or args.get("goal") or getattr(ctx, "goal", "") or "").strip()
    see = str(args.get("see") or "").lower() in ("true", "1", "yes")
    home = Path(ctx.root) / ".aiiq" / "look"
    ok, text, files = await over(ctx, goal, see, home)
    rel = [f.relative_to(Path(ctx.root)).as_posix() for f in files]
    if rel:
        text += "\n\nPictures: " + ", ".join(rel)
    return ToolResult(True, text, {"images": rel, "clean": ok})
