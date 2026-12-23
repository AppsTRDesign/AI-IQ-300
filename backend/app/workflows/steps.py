"""The workflow steps that are more than one tool call: Google Drive / Gmail / Sheets as plain fields, several research
questions in one step, a condition of several rules (one of them may be a question to a model)."""
from __future__ import annotations

import asyncio
import json
import re

from . import nodes as N

GOOGLE = ("gdrive", "gmail", "gsheet")


def _lines(v) -> list[str]:
    return [x.strip() for x in str(v or "").replace("\r", "").split("\n") if x.strip()]


def google_id(v) -> str:
    """The id of a Drive folder or a sheet, from its address or as it is."""
    s = str(v or "").strip()
    m = re.search(r"/(?:folders|d)/([\w-]{10,})", s) or re.search(r"[?&]id=([\w-]{10,})", s)
    return m.group(1) if m else s


def table(text: str) -> list[list[str]]:
    """Rows for a sheet: a JSON list, Markdown table rows, or one row per line with | or a tab between the cells."""
    s = re.sub(r"^```\w*\s*|\s*```$", "", str(text or "").strip())
    if s[:1] == "[":
        try:
            data = json.loads(s)
        except ValueError:
            data = None
        if isinstance(data, list) and data:
            if all(isinstance(r, dict) for r in data):
                return [[_cell(v) for v in r.values()] for r in data]
            return [[_cell(v) for v in r] for r in data] if all(isinstance(r, list) for r in data) else [[_cell(v) for v in data]]
    rows = []
    for ln in _lines(s):
        if re.fullmatch(r"\|?[\s:|-]+\|?", ln) and "-" in ln:
            continue  # the line under a Markdown table's head
        ln = ln.strip("|") if ln.startswith("|") else ln
        rows.append([c.strip() for c in (ln.split("\t") if "\t" in ln else ln.split("|"))])
    return rows


def _cell(v) -> str:
    return v if isinstance(v, str) else "" if v is None else json.dumps(v, ensure_ascii=False)


async def google(kind: str, p: dict, call) -> dict:
    """call(tool, args) runs a tool like any tool step does (same permission checks) and returns its node result."""
    from .. import connections as conn
    say = N.Say(N.ui_lang())
    if not conn.google_connected():
        raise ValueError(say("google_off", "Google is not connected (Settings > Connections)."))
    if kind == "gdrive":
        files = _lines(p.get("file"))
        if not files:
            raise ValueError(say("no_file", "There is no file to send: choose the file of an earlier step."))
        folder, name, done = google_id(p.get("folder")), str(p.get("name") or "").strip(), []
        for f in files[:20]:
            meta = {"name": name} if name and len(files) == 1 else {}
            if folder:
                meta["parents"] = [folder]
            r = await call("google", {"method": "POST", "url": "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart"
                                      + ("&supportsAllDrives=true" if folder else ""), "file": f, "body": json.dumps(meta) if meta else ""})
            done.append({"title": name or f.replace("\\", "/").split("/")[-1], "url": r.get("link") or ""})
        return {"output": "\n".join(f"{d['title']}: {d['url']}" for d in done), "link": done[0]["url"], "links": done}
    if kind == "gmail":
        files = _lines(p.get("files"))
        msg = {"to": str(p.get("to") or "").strip() or "me", "subject": str(p.get("subject") or ""), "text": str(p.get("text") or "")}
        if files:
            msg["attachments"] = files
        draft = p.get("draft") in (True, "true")
        await call("google", {"method": "POST", "url": "https://gmail.googleapis.com/gmail/v1/users/me/" + ("drafts" if draft else "messages/send"),
                              "body": json.dumps(msg, ensure_ascii=False)})
        return {"output": msg["subject"], "sent_to": msg["to"], "draft": draft, "link": "https://mail.google.com/mail/u/0/#" + ("drafts" if draft else "sent")}
    sheet, rows = google_id(p.get("sheet")), table(p.get("rows"))
    if not rows:
        raise ValueError(say("no_rows", "There is no row to add: the text came out empty."))
    tab = str(p.get("tab") or "").strip().replace("'", "''")
    from urllib.parse import quote
    rng = quote(f"'{tab}'!A1" if tab else "A1", safe="")
    await call("google", {"method": "POST", "url": f"https://sheets.googleapis.com/v4/spreadsheets/{sheet}/values/{rng}:append"
                          "?valueInputOption=USER_ENTERED&insertDataOption=INSERT_ROWS", "body": json.dumps({"values": rows}, ensure_ascii=False)})
    return {"output": "\n".join(" | ".join(r) for r in rows), "rows": len(rows), "link": f"https://docs.google.com/spreadsheets/d/{sheet}"}


async def research(args: dict, call) -> dict:
    """One question per line, researched together: the pages one question read are not read again for the next."""
    qs = list(dict.fromkeys(_lines(args.get("query"))))[:8]
    if len(qs) < 2:
        return await call("research", args)
    got = await asyncio.gather(*(call("research", {**args, "query": q}) for q in qs), return_exceptions=True)
    if stop := next((g for g in got if isinstance(g, BaseException) and not isinstance(g, ValueError)), None):
        raise stop
    good = [(q, g) for q, g in zip(qs, got) if isinstance(g, dict)]
    if not good:
        raise got[0]
    seen, results = set(), []
    for _, g in good:
        for r in g.get("results") or []:
            if r.get("url") not in seen:
                seen.add(r.get("url"))
                results.append(r)
    results.sort(key=lambda r: not r.get("read"))
    return {"output": "\n\n".join(f"# {q}\n\n{g['output']}" for q, g in good), "results": results[:24], "files": []}


# ---------- conditions ----------
def rules_of(p: dict) -> list[dict]:
    """The rules of a condition step; one made before there were several has its only rule in the step itself."""
    rules = [r for r in p.get("rules") or [] if isinstance(r, dict)]
    return rules or [{k: p.get(k, "") for k in ("left", "op", "right")}]


async def condition(p: dict, ask) -> dict:
    """ask(question, text) -> bool is a model's yes or no."""
    say = N.Say(N.ui_lang())
    want_all = p.get("match") != "any"
    seen = []
    for r in rules_of(p):
        left, op, right = str(r.get("left") or ""), r.get("op") or "not_empty", str(r.get("right") or "")
        if op == "ai":
            ok = await ask(right, left)
        else:
            if op in ("gt", "lt"):
                for side in (left, right):
                    if N.number(side, N.ui_lang()) is None:
                        raise ValueError(say("no_number", "There is no number to compare in '{text}'.", text=side.strip()[:80]))
            ok = N.compare(left, op, right, N.ui_lang())
        seen.append({"left": left[:200], "op": op, "right": right[:200], "ok": ok})
        if ok != want_all:
            break  # decided: a question to a model that no longer matters is not asked
    ok = seen[-1]["ok"]
    return {"output": "true" if ok else "false", "branch": "true" if ok else "false", "rules": seen}
