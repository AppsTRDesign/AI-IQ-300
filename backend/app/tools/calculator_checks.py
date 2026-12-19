"""A black-box Android calculator check for the mobile_env tool.

Only the requested, already foreground app on a local emulator is driven.
The resource ids, visible labels and hardware keys map to the same operations.
"""
import re
from xml.etree import ElementTree

from . import mobile

KEYS = {
    "add": ("+", "NUMPAD_ADD"), "subtract": ("-", "NUMPAD_SUBTRACT"),
    "multiply": ("×", "NUMPAD_MULTIPLY"), "divide": ("÷", "NUMPAD_DIVIDE"),
    "decimal": (",", "NUMPAD_DOT"),
    "clear": ("C", "CLEAR"), "equals": ("=", "ENTER"),
    **{str(n): (str(n), str(n)) for n in range(10)},
}
LABELS = {alias: op for op, pair in KEYS.items() for alias in (*pair, op)}
LABELS.update({".": "decimal", "*": "multiply", "/": "divide", "−": "subtract", "minus": "subtract",
               "plus": "add", "AC": "clear"})
CASES = [
    ("C2+3=", "5"), ("C9-4=", "5"), ("C4*5=", "20"), ("C8/2=", "4"),
    ("C1,5+2=", "3,5"), ("C7C", "0"), ("C1/0=", "error"), ("2+3=", "5"),
]


async def exercise(send, display, error_pattern=r"(?i)error|hata|sıfır|zero|tanımsız|undefined"):
    results = []
    for method in ("buttons", "keyboard"):
        for keys, want in CASES:
            for key in keys:
                await send(method, LABELS[key])
            actual = (await display()).strip()
            valid = bool(re.search(error_pattern, actual)) if want == "error" else actual.replace(".", ",") == want
            results.append({"input": method, "keys": keys, "expected": want, "actual": actual[:120], "ok": valid})
    return results


async def android(ctx, package, serial=""):
    if not re.fullmatch(r"[\w.]+", package or ""):
        raise ValueError("Specify the foreground emulator app's package")

    async def adb(*args):
        if ctx.cancel.is_set():
            raise InterruptedError("Test stopped")
        code, out = await mobile.adb(*args, timeout=20)
        if code:
            raise ValueError(out[-250:])
        return out

    serial = serial or await mobile.select_device()
    if not re.fullmatch(r"emulator-\d+", serial):
        raise ValueError("Select a local Android emulator only")

    async def shell(*args):
        return await adb("-s", serial, "shell", *args)

    async def screen():
        import uuid
        path = "/data/local/tmp/aiiq-ui-" + uuid.uuid4().hex + ".xml"
        try:
            await shell("uiautomator", "dump", path)
            text = await shell("cat", path)
        finally:
            await mobile.adb("-s", serial, "shell", "rm", "-f", path, timeout=3)
        start, end = text.find("<hierarchy"), text.rfind("</hierarchy>")
        if start < 0 or end < start:
            raise ValueError("No UI hierarchy")
        tree = ElementTree.fromstring(text[start:end + len("</hierarchy>")])
        controls = {}
        for node in tree.iter("node"):
            if node.get("package") == package:
                controls[node.get("resource-id", "").split("/")[-1]] = node
        if "display" not in controls:
            raise ValueError("Expected the foreground app with display and btn_* resource ids")
        return controls

    controls = await screen()

    async def send(method, op):
        if package + "/" not in "\n".join(s for s in (await shell("dumpsys", "window")).splitlines()
                                         if "mCurrentFocus" in s):
            raise ValueError("Requested app lost focus")
        if method == "keyboard":
            await shell("input", "keyevent", "KEYCODE_" + KEYS[op][1])
        else:
            button = controls.get("btn_" + op)
            if button is None or LABELS.get(button.get("text")) != op:
                raise ValueError("Missing or mislabeled button: " + op)
            x, y, right, bottom = map(int, re.findall(r"\d+", button.get("bounds", "")))
            await shell("input", "tap", str((x + right) // 2), str((y + bottom) // 2))

    async def display():
        return (await screen())["display"].get("text", "")

    return await exercise(send, display)
