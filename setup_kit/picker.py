"""Checkbox tree for the installer (standard library only: it runs before the virtual environment exists).

Groups hold items; an item may need another (the emulator needs the Android SDK): turning it on turns that on,
turning that off turns its dependants off. Locked items are shown but cannot change (the core).

Keys: Up/Down move, Space toggles, Right/Left open/close a group, A toggles a whole group, 1-4 load a preset,
Enter confirms, Esc/Q keeps the preset unchanged. Without a key-by-key terminal (pipes, some IDE consoles) a
numbered list is shown instead: type the numbers to toggle, Enter to accept."""
from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass, field


@dataclass
class Item:
    id: str
    title: str
    desc: str = ""
    mb: int = 0  # download size
    minutes: float = 0
    needs: tuple[str, ...] = ()
    locked: bool = False
    note: str = ""  # e.g. "found on this computer"


@dataclass
class Group:
    id: str
    title: str
    items: list[Item] = field(default_factory=list)
    open: bool = True


def _size(mb: float) -> str:
    return f"{mb / 1000:.1f} GB" if mb >= 1000 else f"{int(mb)} MB"


def _minutes(m: float, lang: str = "tr") -> str:
    h, mi = ("sa", "dk") if lang == "tr" else ("h", "min")
    return f"~{int(m // 60)} {h} {int(m % 60)} {mi}" if m >= 60 else f"~{max(1, round(m))} {mi}"


class Picker:
    def __init__(self, groups: list[Group], chosen: set[str], presets: dict[str, set[str]], text: dict, colors: dict,
                 lang: str = "tr"):
        self.groups, self.chosen, self.presets, self.t, self.c, self.lang = groups, set(chosen), presets, text, colors, lang
        self.items = {i.id: i for g in groups for i in g.items}
        self.row = 0
        self.drawn = 0

    # --- selection rules ----------------------------------------------------------------------------------------
    def set(self, iid: str, on: bool) -> None:
        item = self.items[iid]
        if item.locked:
            return
        if on:
            self.chosen.add(iid)
            for need in item.needs:
                if need not in self.chosen:  # parts that need each other (the Android SDK, JDK, Gradle)
                    self.set(need, True)
        else:
            self.chosen.discard(iid)
            for other in self.items.values():
                if iid in other.needs and other.id in self.chosen:
                    self.set(other.id, False)

    def group_state(self, g: Group) -> str:
        n = sum(i.id in self.chosen for i in g.items)
        return "all" if n == len(g.items) else "none" if n == 0 else "some"

    def toggle_group(self, g: Group) -> None:
        on = self.group_state(g) != "all"
        for i in g.items:
            self.set(i.id, on)

    def preset(self, name: str) -> None:
        keep = {i.id for i in self.items.values() if i.locked}
        self.chosen = set(self.presets[name]) | keep

    def totals(self) -> tuple[float, float]:
        sel = [self.items[i] for i in self.chosen if i in self.items]
        return sum(i.mb for i in sel), sum(i.minutes for i in sel)

    # --- rows: ("g", group) / ("i", group, item) ----------------------------------------------------------------
    def rows(self) -> list[tuple]:
        out = []
        for g in self.groups:
            out.append(("g", g))
            if g.open:
                out += [("i", g, i) for i in g.items]
        return out

    # --- drawing ------------------------------------------------------------------------------------------------
    def render(self) -> list[str]:
        c, t = self.c, self.t
        width = max(60, min(110, shutil.get_terminal_size((100, 30)).columns - 2))
        lines = [f" {c['b']}{t['title']}{c['r']}", f" {c['d']}{t['keys']}{c['r']}", ""]
        rows = self.rows()
        self.row = min(self.row, len(rows) - 1)
        for n, r in enumerate(rows):
            cur = n == self.row
            pre = f"{c['cy']}›{c['r']}" if cur else " "
            if r[0] == "g":
                g = r[1]
                box = {"all": "[x]", "none": "[ ]", "some": "[-]"}[self.group_state(g)]
                arrow = "▾" if g.open else "▸"
                mb = sum(i.mb for i in g.items if i.id in self.chosen)
                size = f"  {c['d']}{_size(mb)}{c['r']}" if mb else ""
                lines.append(f" {pre} {c['b']}{arrow} {box} {g.title}{c['r']}{size}")
            else:
                i = r[2]
                on = i.id in self.chosen
                box = f"{c['gr']}[x]{c['r']}" if on else "[ ]"
                if i.locked:
                    box = f"{c['d']}[•]{c['r']}"
                meta = " · ".join(x for x in (_size(i.mb) if i.mb else "", i.note) if x)
                text = f"{i.title}" + (f"  {c['d']}{meta}{c['r']}" if meta else "")
                lines.append(f" {pre}     {box} {text}")
                if cur and i.desc:
                    lines.append(f"           {c['d']}{i.desc[:width - 12]}{c['r']}")
        mb, mins = self.totals()
        lines += ["", f" {c['b']}{t['total']}{c['r']} {_size(mb)} · {_minutes(mins, self.lang)}   "
                      f"{c['d']}{t['presets']}{c['r']}"]
        return lines

    def draw(self) -> None:
        out = sys.stdout
        if self.drawn:
            out.write(f"\x1b[{self.drawn}F")  # back to the first line of the last drawing
        lines = self.render()
        for line in lines:
            out.write("\x1b[2K" + line + "\n")
        for _ in range(max(0, self.drawn - len(lines))):  # the list got shorter (a group closed)
            out.write("\x1b[2K\n")
        extra = max(0, self.drawn - len(lines))
        if extra:
            out.write(f"\x1b[{extra}F")
        out.flush()
        self.drawn = len(lines)

    # --- keys ---------------------------------------------------------------------------------------------------
    def key(self) -> str:
        if os.name == "nt":
            import msvcrt
            ch = msvcrt.getwch()
            if ch in ("\x00", "\xe0"):
                return {"H": "up", "P": "down", "K": "left", "M": "right"}.get(msvcrt.getwch(), "")
            return {"\r": "enter", " ": "space", "\x1b": "esc", "\x03": "ctrlc"}.get(ch, ch.lower())
        import termios
        import tty
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == "\x1b":
                nxt = sys.stdin.read(2)
                return {"[A": "up", "[B": "down", "[D": "left", "[C": "right"}.get(nxt, "esc")
            return {"\r": "enter", "\n": "enter", " ": "space", "\x03": "ctrlc"}.get(ch, ch.lower())
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

    def run(self) -> set[str] | None:
        start = set(self.chosen)
        names = list(self.presets)
        sys.stdout.write("\x1b[?25l")  # hide the cursor while drawing
        try:
            while True:
                self.draw()
                k = self.key()
                rows = self.rows()
                r = rows[self.row]
                if k == "up":
                    self.row = (self.row - 1) % len(rows)
                elif k == "down":
                    self.row = (self.row + 1) % len(rows)
                elif k == "right" and r[0] == "g":
                    r[1].open = True
                elif k == "left":
                    g = r[1]
                    g.open = False
                    self.row = next(n for n, x in enumerate(self.rows()) if x[0] == "g" and x[1] is g)
                elif k == "space":
                    if r[0] == "g":
                        self.toggle_group(r[1])
                    else:
                        self.set(r[2].id, r[2].id not in self.chosen)
                elif k == "a":
                    self.toggle_group(r[1])
                elif k.isdigit() and 1 <= int(k) <= len(names):
                    self.preset(names[int(k) - 1])
                elif k == "enter":
                    return self.chosen
                elif k in ("esc", "q"):
                    return start
                elif k == "ctrlc":
                    raise KeyboardInterrupt
        finally:
            sys.stdout.write("\x1b[?25h")
            sys.stdout.flush()

    # --- plain fallback (no key-by-key input) -------------------------------------------------------------------
    def run_plain(self, ask=input) -> set[str]:
        c, t = self.c, self.t
        flat = [i for g in self.groups for i in g.items]
        while True:
            print(f"\n {c['b']}{t['title']}{c['r']}")
            n = 0
            for g in self.groups:
                print(f"  {c['b']}{g.title}{c['r']}")
                for i in g.items:
                    n += 1
                    mark = "[•]" if i.locked else "[x]" if i.id in self.chosen else "[ ]"
                    meta = " · ".join(x for x in (_size(i.mb) if i.mb else "", i.note) if x)
                    print(f"   {c['cy']}{n:>2}{c['r']}) {mark} {i.title}" + (f"  {c['d']}{meta}{c['r']}" if meta else ""))
            mb, mins = self.totals()
            print(f"  {c['b']}{t['total']}{c['r']} {_size(mb)} · {_minutes(mins, self.lang)}")
            try:
                raw = ask(" " + t["plain_ask"]).strip().lower().replace(",", " ").split()
            except EOFError:
                return self.chosen
            if not raw:
                return self.chosen
            names = list(self.presets)
            for x in raw:
                if x.startswith("p") and x[1:].isdigit() and 1 <= int(x[1:]) <= len(names):
                    self.preset(names[int(x[1:]) - 1])
                elif x.isdigit() and 1 <= int(x) <= len(flat):
                    it = flat[int(x) - 1]
                    self.set(it.id, it.id not in self.chosen)


def interactive() -> bool:
    """Key-by-key input works: a real console on both ends (not a pipe, not an IDE's output pane)."""
    if not (sys.stdin and sys.stdin.isatty() and sys.stdout.isatty()):
        return False
    if os.name == "nt":
        try:
            import msvcrt  # noqa: F401
            return True
        except ImportError:
            return False
    return True
