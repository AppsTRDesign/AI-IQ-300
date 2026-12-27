"""Maestro flow files (.yaml UI tests): put right, checked before they run, and what the screen shows when a step fails.

Models know other test tools better than this one: they left the head out, wrote "- config:" as a step, invented steps
("- wait: 2000", "- click: Save"), and Maestro answers with one bare line ("Config Section Required", "Invalid Command")
after ten seconds on the device. The commands and their options below are Maestro's own (read from 2.14.0's classes)."""
from __future__ import annotations

import difflib
import json
import re
from pathlib import Path

_BASE = {"label", "optional"}
_SEL = _BASE | {"text", "id", "width", "height", "tolerance", "retryTapIfNoChange", "waitUntilVisible", "point", "below",
                "above", "leftOf", "rightOf", "containsChild", "containsDescendants", "traits", "index", "enabled",
                "selected", "checked", "focused", "repeat", "delay", "waitToSettleTimeoutMs", "childOf", "css"}
COMMANDS: dict[str, set[str]] = {
    **{k: _SEL for k in ("tapOn", "doubleTapOn", "longPressOn", "assertVisible", "assertNotVisible", "copyTextFrom")},
    **{k: _BASE for k in ("back", "hideKeyboard", "pasteText", "scroll", "clearKeychain", "stopRecording",
                          "toggleAirplaneMode", "toggleDarkMode", "assertDarkMode", "assertLightMode", "assertNoDefectsWithAI",
                          "inputRandomEmail", "inputRandomPersonName", "inputRandomCityName", "inputRandomCountryName",
                          "inputRandomColorName")},
    **{k: _BASE | {"length"} for k in ("inputRandomText", "inputRandomNumber")},
    **{k: _BASE | {"appId"} for k in ("stopApp", "killApp", "clearState")},
    **{k: _BASE | {"value"} for k in ("setAirplaneMode", "setDarkMode")},
    **{k: _BASE | {"text"} for k in ("inputText", "setClipboard")},
    "launchApp": _BASE | {"appId", "clearState", "clearKeychain", "stopApp", "permissions", "arguments"},
    "setPermissions": _BASE | {"appId", "permissions"},
    "assertTrue": _BASE | {"condition"}, "assertWithAI": _BASE | {"assertion"},
    "extractTextWithAI": _BASE | {"query", "outputVariable"},
    "assertScreenshot": _BASE | {"path", "thresholdPercentage", "cropOn"},
    "swipe": _BASE | {"direction", "from", "start", "end", "duration", "waitToSettleTimeoutMs"},
    "scrollUntilVisible": _BASE | {"direction", "element", "timeout", "speed", "visibilityPercentage", "centerElement",
                                   "waitToSettleTimeoutMs"},
    "openLink": _BASE | {"link", "browser", "autoVerify"}, "pressKey": _BASE | {"key"},
    "eraseText": _BASE | {"charactersToErase"}, "takeScreenshot": _BASE | {"path", "cropOn"},
    "startRecording": _BASE | {"path"}, "addMedia": _BASE | {"files"},
    "extendedWaitUntil": _BASE | {"visible", "notVisible", "timeout"}, "waitForAnimationToEnd": _BASE | {"timeout"},
    "runFlow": _BASE | {"file", "when", "env", "commands"}, "runScript": _BASE | {"file", "env", "when"},
    "evalScript": _BASE | {"script"}, "repeat": _BASE | {"times", "while", "commands"},
    "retry": _BASE | {"maxRetries", "file", "commands", "env"}, "setLocation": _BASE | {"latitude", "longitude"},
    "setOrientation": _BASE | {"orientation"}, "travel": _BASE | {"points", "speed"}, "action": set(),
}
ALONE = {"launchApp", "back", "hideKeyboard", "pasteText", "scroll", "clearKeychain", "clearState", "stopApp", "killApp",
         "eraseText", "waitForAnimationToEnd", "stopRecording", "toggleAirplaneMode", "toggleDarkMode", "assertDarkMode",
         "assertLightMode", "assertNoDefectsWithAI", "inputRandomEmail", "inputRandomPersonName", "inputRandomNumber",
         "inputRandomText", "inputRandomCityName", "inputRandomCountryName", "inputRandomColorName"}
HEAD = {"appId", "url", "name", "tags", "env", "onFlowStart", "onFlowComplete", "properties", "jsEngine", "androidWebViewHierarchy"}
# names other test tools use for the same step
MEANT = {"wait": "waitForAnimationToEnd: {timeout: 3000}", "sleep": "waitForAnimationToEnd: {timeout: 3000}",
         "delay": "waitForAnimationToEnd: {timeout: 3000}", "waitfor": 'extendedWaitUntil: {visible: "TEXT", timeout: 5000}',
         "waituntil": 'extendedWaitUntil: {visible: "TEXT", timeout: 5000}',
         "waitforvisible": 'extendedWaitUntil: {visible: "TEXT", timeout: 5000}', "click": 'tapOn: "TEXT"', "tap": 'tapOn: "TEXT"',
         "press": "pressKey: Enter", "type": 'inputText: "..."', "typetext": 'inputText: "..."', "entertext": 'inputText: "..."',
         "input": 'inputText: "..."', "cleartext": "eraseText: 20", "clear": "eraseText: 20", "screenshot": "takeScreenshot: shots/NAME",
         "asserttext": 'assertVisible: ".*TEXT.*"', "assertexists": 'assertVisible: "TEXT"', "assertequals": 'assertVisible: "TEXT"',
         "assertcontains": 'assertVisible: ".*TEXT.*"', "expect": 'assertVisible: "TEXT"', "see": 'assertVisible: "TEXT"',
         "goback": "back", "pressback": "back", "longpress": 'longPressOn: "TEXT"', "doubletap": 'doubleTapOn: "TEXT"',
         "rotate": "setOrientation: LANDSCAPE_LEFT", "restartapp": "launchApp", "openapp": "launchApp", "startapp": "launchApp",
         "scrollto": 'scrollUntilVisible: {element: "TEXT", direction: DOWN}'}
FORMAT = """A Maestro flow looks like this (one step per line; the head and the line --- are required):
appId: com.example.app
---
- launchApp: {clearState: true}
- tapOn: "Add"
- tapOn: {id: "edit_name"}
- eraseText: 20
- inputText: "Milk"
- tapOn: "Save"
- assertVisible: ".*Milk.*"
- extendedWaitUntil: {visible: "Saved", timeout: 5000}
- scrollUntilVisible: {element: "Settings", direction: DOWN}
- swipe: {direction: LEFT}
- setOrientation: LANDSCAPE_LEFT
- back
- takeScreenshot: shots/after_add
A text is a pattern for the WHOLE text of the element: for a part of it write ".*part.*". id is the view's id without the package."""


def is_flow(text: str) -> bool:
    """A Maestro flow, not some other YAML (docker-compose, GitHub Actions, pubspec): its head names an app and steps
    follow, or its first steps are Maestro's own commands."""
    if re.search(r"(?m)^appId\s*:", text) and re.search(r"(?m)^\s*-\s*\w", text):
        return True
    first = re.findall(r"(?m)^-\s*([A-Za-z]+)\s*:?", text)[:6]
    return sum(f in COMMANDS and f not in ("action", "repeat", "retry", "back") for f in first) >= 2


def app_id(text: str, root: Path) -> str:
    """The app's id: the flow's own, else the one the project declares."""
    if m := re.search(r"(?m)^[ \t-]*appId\s*:\s*[\"']?([\w.]+)", text):
        return m.group(1)
    from ..agents.factory import app_id as declared
    return declared(root)


def whole(text: str, root: Path) -> str:
    """The flow with its head (appId, a line ---, the steps), whatever shape the head was written in."""
    text = re.sub(r"(?m)^(\s*-\s*takeScreenshot:\s*[\"']?[^\"'\n]+?)\.png(?=[\"']?\s*$)", r"\1", text)  # Maestro adds .png itself: a.png.png
    if re.search(r"(?m)^---\s*$", text) and re.search(r"(?m)^(?:appId|url)\s*:", text.split("\n---", 1)[0]):
        return text
    if not (app := app_id(text, root)):
        return text
    kept = [m.group(0) for m in re.finditer(r"(?m)^(?:name|tags|env)\s*:.*\n(?:[ \t]+.*\n)*", text)]
    steps = re.sub(r"(?m)^---\s*\n", "", text)
    steps = re.sub(r"(?m)^(?:name|tags|env)\s*:.*\n(?:[ \t]+.*\n)*", "", steps)
    steps = re.sub(r"(?m)^(?:-\s*)?config\s*:\s*\n(?:[ \t]+.*\n?)+", "", steps, count=1)
    steps = re.sub(r"(?m)^[ \t]*(?:-\s*)?appId\s*:.*\n?", "", steps, count=1)
    # "steps:" / "commands:" with the list below it, as in other tools
    if m := re.match(r"\s*(?:steps|commands|flow)\s*:\s*\n", steps):
        import textwrap
        steps = textwrap.dedent(steps[m.end():])
    return f"appId: {app}\n{''.join(kept)}---\n" + steps.strip("\n") + "\n"


def opened(text: str) -> str:
    """A flow that taps before it opens the app ran on the phone's home screen: the app is opened first."""
    if re.search(r"(?m)^\s*-\s*(?:launchApp|openLink|runFlow|startApp)\b", text) or not re.search(r"(?m)^appId\s*:", text):
        return text
    return re.sub(r"(?m)^---[ \t]*\n", "---\n- launchApp: {stopApp: false}\n", text, count=1)


def fitted(text: str, out: str, seen: str) -> tuple[str, str]:
    """(flow, what was changed): the step that found no "Settings" although the screen has it as one line of a longer text
    ("Settings\\nTab 2 of 2", as Flutter names a tab). A tap needs a whole line; what is only looked for is there as whole words too ("Left to
    drink" in "Left to drink: 1,800 ml", where Flutter reads a card as one text). Anything else is for the model to judge."""
    m = re.search(r"Element not found: Text matching regex: (.+)", out) or re.search(r'Assertion is false: "(.+)" is visible', out)
    want = m.group(1).strip() if m else ""
    if not want or re.search(r"[.*+?\\\[\](){}|^$]", want):
        return text, ""
    texts = [t for t in re.findall(r'(?s)"(.+?)"(?=\s|$)', seen) if t != want]
    full = next((t for t in texts if want in [x.strip() for x in t.split("\n")]), "")
    if not full and re.search(r"Assertion is false", out):
        full = next((t for t in texts if re.search(rf"(?<!\w){re.escape(want)}(?!\w)", t)), "")
        new = re.sub(rf'(?m)^(\s*-\s*assertVisible:\s*)(["\']?){re.escape(want)}\2[ \t]*$', lambda k: f'{k[1]}".*{want}.*"', text) if full else text
    else:
        new = re.sub(rf'(?m)(["\']?){re.escape(want)}\1(?=\s*(?:[,}}]|$))', f'".*{want}.*"', text) if full else text
    return (new, f'"{want}" is there as a part of "{" / ".join(full.split(chr(10)))}": the flow now says ".*{want}.*"') if new != text else (text, "")


def _list(text: str):
    """The steps of a flow as YAML nodes; a flow or a loop inside it is one step (Maestro writes what happens in it further in)."""
    import yaml
    try:
        return [d for d in yaml.compose_all(text, Loader=yaml.SafeLoader) if d is not None][1].value
    except (yaml.YAMLError, IndexError, AttributeError):
        return None


def steps(text: str) -> int:
    return len(_list(text) or [])


def done(out: str) -> int:
    return len(re.findall(r"(?m)^\S.*\.\.\. (?:COMPLETED|WARNED|SKIPPED)", re.sub(r"\x1b\[[0-9;]*m", "", out)))


def owner(texts: list[str], n: int) -> int:
    """Which of the joined flows step n (from 0) belongs to."""
    for i, t in enumerate(texts):
        n -= steps(t)
        if n < 0:
            return i
    return len(texts) - 1


def lost_letter(text: str, seen: str) -> str:
    """What was typed and stands on the screen with a letter missing: Maestro types key by key, and the first keys into an app that has
    just opened can get lost ("Kcuk Prens", 2026-12-26)."""
    for typed in re.findall(r"(?m)^\s*-?\s*inputText:\s*[\"']?(.+?)[\"']?\s*$", text):
        if len(typed) < 4 or typed in seen:
            continue
        if any(typed[:i] + typed[i + 1:] in seen for i in range(len(typed))):
            return typed
    return ""


def joined(texts: list[str]) -> str:
    """Several flows as one: Maestro starts once for all of them, and the app stays open where the next one can go on."""
    import textwrap
    head = texts[0][:re.search(r"(?m)^---[ \t]*\n", texts[0]).end()]
    return head + "".join(textwrap.dedent(re.split(r"(?m)^---[ \t]*\n", _stay(t) if i else t, maxsplit=1)[1]).strip("\n") + "\n" for i, t in enumerate(texts))


def _stay(text: str) -> str:
    """The flow's first launchApp only when what it looks for first is not on the screen: the app was closed and opened again before
    each of six flows (the user saw it, 2026-12-26)."""
    all_ = _list(text) or []
    if len(all_) < 2 or getattr(all_[0], "value", None) != "launchApp" or not isinstance(all_[1].value, list) or not all_[1].value:
        return text
    (what, wanted), lines = all_[1].value[0], text.splitlines(keepends=True)
    if what.value not in ("assertVisible", "tapOn"):
        return text
    if isinstance(wanted.value, list):
        wanted = next((v for k, v in wanted.value if k.value in ("text", "id") and len(wanted.value) == 1), None)
        key = "id" if wanted is not None and "id" in lines[all_[1].start_mark.line] + "".join(lines[all_[1].start_mark.line + 1:wanted.start_mark.line + 1]) else "text"
    else:
        key = "text"
    if wanted is None or not isinstance(wanted.value, str):
        return text
    at = all_[0].start_mark
    pad = " " * (len(lines[at.line]) - len(lines[at.line].lstrip()))
    lines[at.line] = (f'{pad}- runFlow:\n{pad}    label: "Go on in the open app"\n{pad}    when:\n{pad}      notVisible: {{{key}: {json.dumps(wanted.value, ensure_ascii=False)}}}\n'
                      f"{pad}    commands:\n{pad}      - launchApp\n")
    return "".join(lines)


def rest(text: str, out: str, at: int = 0) -> tuple[str, int] | None:
    """(the flow from the step that failed on, that step's number). A corrected flow was run from its beginning again: the record it
    had just typed into the app was typed a second time, and the test failed on what the app itself had done (2026-12-26). at: the
    step the last run began with. None: the steps cannot be counted (a flow inside the flow, a loop)."""
    all_, n = _list(text), at + done(out)
    if not all_ or not 0 < n < len(all_):
        return None
    lines = text.splitlines(True)
    cut = next(i for i, ln in enumerate(lines) if ln.startswith("---"))
    return "".join(lines[:cut + 1]) + "".join(lines[all_[n].start_mark.line:]), n


def _meant(name: str) -> str:
    if hit := MEANT.get(re.sub(r"[^a-z]", "", name.lower())):
        return f"write '- {hit}'"
    near = difflib.get_close_matches(name, COMMANDS, 1, 0.6) or [c for c in COMMANDS if c.lower() == name.lower()]
    return f"did you mean '{near[0]}'?" if near else "Maestro has no such step"


def errors(text: str) -> list[tuple[int, str]]:
    """What Maestro would refuse, each with its line."""
    import yaml
    try:
        docs = list(yaml.compose_all(text, Loader=yaml.SafeLoader))
    except yaml.YAMLError as e:
        mark = getattr(e, "problem_mark", None)
        return [((mark.line + 1) if mark else 1, f"not valid YAML: {getattr(e, 'problem', None) or str(e).splitlines()[0]}"
                 " (a text with : # { [ or quotes goes inside \"...\")")]
    docs = [d for d in docs if d is not None]
    out: list[tuple[int, str]] = []
    if len(docs) < 2:
        out.append((1, "the head is missing: the first line is 'appId: PACKAGE', then a line '---', then the steps"))
    elif isinstance(docs[0], yaml.MappingNode):
        keys = {k.value: k.start_mark.line + 1 for k, _ in docs[0].value}
        if not {"appId", "url"} & keys.keys():
            out.append((1, "the head has no 'appId: PACKAGE'"))
        out += [(ln, f"'{k}' is no head field (use: appId, name, tags, env, onFlowStart, onFlowComplete)")
                for k, ln in keys.items() if k not in HEAD]
    steps = docs[-1] if docs else None
    if not isinstance(steps, yaml.SequenceNode):
        if len(docs) > 1:
            out.append((steps.start_mark.line + 1, "the steps are a list: each line begins with '- '"))
        return out[:8]
    _steps(steps, out)
    return sorted(set(out))[:8]


def _steps(seq, out: list[tuple[int, str]]) -> None:
    import yaml
    for step in seq.value:
        line = step.start_mark.line + 1
        if isinstance(step, yaml.ScalarNode):
            if step.value not in COMMANDS:
                out.append((line, f"unknown step '{step.value[:40]}': {_meant(step.value)}"))
            elif step.value not in ALONE:
                out.append((line, f"'{step.value}' needs a value: '- {step.value}: ...'"))
            continue
        if not isinstance(step, yaml.MappingNode) or not step.value:
            out.append((line, "a step is '- command' or '- command: value'"))
            continue
        name, value = step.value[0][0].value, step.value[0][1]
        if name not in COMMANDS:
            out.append((line, f"unknown step '{name}': {_meant(name)}"))
            continue
        for k, _ in step.value[1:]:
            if k.value not in COMMANDS[name]:
                why = f"'{k.value}' does not belong to the step '{name}': each step gets its own '- '"
            elif isinstance(value, yaml.ScalarNode) and value.value and "text" in COMMANDS[name]:
                why = f"write '- {name}: {{text: \"{value.value}\", {k.value}: ...}}': the options of a step stand inside it"
            else:
                why = f"'{k.value}' stands at the level of '{name}': indent it two more spaces to belong to it"
            out.append((k.start_mark.line + 1, why))
        if isinstance(value, yaml.MappingNode):
            for k, v in value.value:
                if k.value not in COMMANDS[name] and name != "action":
                    near = difflib.get_close_matches(k.value, COMMANDS[name], 1, 0.6)
                    out.append((k.start_mark.line + 1, f"'{name}' has no option '{k.value}'"
                                + (f": did you mean '{near[0]}'?" if near else f" (it has: {', '.join(sorted(COMMANDS[name] - _BASE)) or 'none'})")))
                elif k.value == "commands" and isinstance(v, yaml.SequenceNode):
                    _steps(v, out)


def on_screen(xml: str) -> str:
    """The texts and ids of a uiautomator dump, one element per line: what a flow can really name."""
    import html
    rows = []
    for node in re.findall(r"<node\b[^>]*>", xml):
        a = {k: html.unescape(v) for k, v in re.findall(r'([\w-]+)="([^"]*)"', node)}
        text, desc, rid = a.get("text", ""), a.get("content-desc", ""), a.get("resource-id", "").rpartition("/")[2]
        hint = a.get("hint", "")  # an entry field's name: Flutter and Compose put the label there, and a field without it was "not on the screen" (2026-12-26)
        if a.get("package") == "com.android.systemui" or not (text or desc or rid or hint):
            continue
        rows.append("  ".join(x for x in (f'"{text or desc}"' if text or desc else "", f'entry field "{hint}"' if hint else "", f"id={rid}" if rid else "",
                                          "(can be tapped)" if a.get("clickable") == "true" else "") if x))
    return "\n".join(list(dict.fromkeys(rows))[:40])


def covered(out: str, seen: str) -> str:
    """The step found nothing, yet what it names is on the screen list: it was behind the keyboard. A model took it for capital letters and ran
    three flows into the same wall (2026-12-26)."""
    m = re.search(r"Element with (Text|Id) matching regex: (.+?) not found", out)
    if not m or "Input text" not in out:
        return ""
    have = re.findall(r'^"(.*?)"' if m[1] == "Text" else r"\bid=(\S+)", seen, re.M)
    try:
        there = any(re.fullmatch(m[2], x, re.I | re.S) for x in have)
    except re.error:
        there = m[2] in have
    return (f"\n{m[2]!r} is on this screen (list below), but the flow could not reach it after typing: the keyboard covers it. For a user it is covered too: let the screen "
            "shrink or scroll above the keyboard (adjustResize and the IME insets), or end the typing with `- pressKey: Enter` (`hideKeyboard` presses Back on Android: a form that asks before leaving then shows its question).\n") if there else ""
