"""Maestro test flows written from one line per step, so that they run the first time; and a check of flows that are there.
Usage: write <out.yaml> <app id> "tap Sign in" "type a@b.co into E-mail" "see Welcome" "shot home" ...   |   check <flow.yaml | folder>

Steps: tap X, long X, type T into X, clear X, see X, gone X, wait X, scroll to X, swipe up|down|left|right, back, hide keyboard, shot NAME, open LINK, restart, fresh, sleep-free waiting.
X is the text on the screen or id:NAME (better: does not change with the language). Every tap waits for its thing by itself.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "_lib"))
import webkit as wk  # noqa: E402

KNOWN = set("launchApp tapOn longPressOn doubleTapOn inputText eraseText assertVisible assertNotVisible extendedWaitUntil scroll scrollUntilVisible swipe back hideKeyboard takeScreenshot openLink stopApp killApp clearState clearKeychain pressKey runFlow repeat retry copyTextFrom pasteText assertTrue evalScript runScript waitForAnimationToEnd setLocation travel setOrientation startRecording stopRecording inputRandomEmail inputRandomPersonName inputRandomNumber inputRandomText addMedia setAirplaneMode toggleAirplaneMode assertNoDefectsWithAI assertWithAI extractTextWithAI setPermissions setClipboard assertScreenshot".split())


def q(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def sel(x: str) -> str:
    x = x.strip().strip("\"'")
    return f"\n    id: {q(x[3:].strip())}" if x.startswith("id:") else f"\n    text: {q(re.escape(x).replace(chr(92) + ' ', ' ')) if re.search(r'[.*+?()|{}^$' + re.escape('[]' + chr(92)) + ']', x) else q(x)}"


def step(s: str) -> str:
    s = s.strip()
    for p, f in (
        (r"(?i)long(?: press)? (.+)", lambda m: f"- longPressOn:{sel(m[1])}"),
        (r"(?i)tap (?:on )?(.+)", lambda m: f"- tapOn:{sel(m[1])}"),
        (r"(?i)type (.+) into (.+)", lambda m: f"- tapOn:{sel(m[2])}\n- inputText: {q(m[1].strip(chr(34)))}"),
        (r"(?i)type (.+)", lambda m: f"- inputText: {q(m[1].strip(chr(34)))}"),
        (r"(?i)clear (.+)", lambda m: f"- tapOn:{sel(m[1])}\n- eraseText: 60"),
        (r"(?i)(?:see|wait(?: for)?) (.+)", lambda m: f"- extendedWaitUntil:\n    visible:{sel(m[1]).replace(chr(10) + '    ', chr(10) + '      ')}\n    timeout: {30000 if s.lower().startswith('wait') else 10000}"),
        (r"(?i)gone (.+)", lambda m: f"- extendedWaitUntil:\n    notVisible:{sel(m[1]).replace(chr(10) + '    ', chr(10) + '      ')}\n    timeout: 10000"),
        (r"(?i)scroll to (.+)", lambda m: f"- scrollUntilVisible:\n    element:{sel(m[1]).replace(chr(10) + '    ', chr(10) + '      ')}\n    direction: DOWN"),
        (r"(?i)swipe (up|down|left|right)", lambda m: f"- swipe:\n    direction: {m[1].upper()}"),
        (r"(?i)shot (.+)", lambda m: f"- takeScreenshot: {q(re.sub(r'[^\w-]+', '-', m[1]))}"),
        (r"(?i)open (.+)", lambda m: f"- openLink: {q(m[1])}"),
        (r"(?i)back", lambda m: "- back"), (r"(?i)hide keyboard", lambda m: "- hideKeyboard"),
        (r"(?i)restart", lambda m: "- launchApp:\n    stopApp: true"), (r"(?i)fresh", lambda m: "- launchApp:\n    clearState: true"),
    ):
        if m := re.fullmatch(p, s):
            return f(m)
    raise SystemExit(f'step not understood: "{s}"')


def main(argv: list[str]) -> None:
    if len(argv) >= 4 and argv[0] == "write":
        body = [step(s) for s in argv[3:]]
        first = [] if body[0].startswith("- launchApp") else ["- launchApp:\n    clearState: true"]
        out = Path(argv[1])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f"appId: {argv[2]}\n---\n" + "\n".join(first + body) + "\n", encoding="utf-8")
        print(f"written: {out}: {len(first + body)} steps" + ("" if "takeScreenshot" in "".join(body) else "\nno shot in it: a picture at the end is the proof") + ("" if re.search("visible:", "".join(body)) else "\nnothing is checked: add \"see ...\" after the last tap"))
    elif len(argv) >= 2 and argv[0] == "check":
        import yaml
        p, bad = Path(argv[1]), 0
        for f in sorted(p.rglob("*.y*ml")) if p.is_dir() else [p]:
            say = []
            try:
                docs = list(yaml.safe_load_all(f.read_text(encoding="utf-8")))
            except yaml.YAMLError as e:
                docs, say = [], [f"not readable: {str(e)[:200]}"]
            if docs:
                if len(docs) != 2 or not isinstance(docs[0], dict) or not (docs[0].get("appId") or docs[0].get("url")):
                    say.append("needs appId, a line ---, then the steps")
                steps = docs[-1] if isinstance(docs[-1], list) else []
                names = [s if isinstance(s, str) else next(iter(s)) for s in steps if s]
                say += [f"no such step: {n}" for n in dict.fromkeys(names) if n not in KNOWN]
                if not any("ssert" in n or n == "extendedWaitUntil" for n in names):
                    say.append("checks nothing (assertVisible)")
            print(f"{f}: " + ("; ".join(say) or "fine"))
            bad += bool(say)
        raise SystemExit(1 if bad else 0)
    else:
        print(__doc__)
        raise SystemExit(2)


if __name__ == "__main__":
    wk.utf8()
    main(sys.argv[1:])
