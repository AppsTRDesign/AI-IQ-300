"""One tool for the user's social media (2026-12-29): the accounts and their sign-in, figures of any public account, competitors
side by side, searches, the user's own statistics, and publishing with the user's approval. It works in the app's own browser, where
the user signed in; no password, cookie or token passes through it. What a site shows or sends to its own page is read from there,
so a changed page costs a figure, never the call: the page's text always comes along."""
from __future__ import annotations

import asyncio
import csv
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from .. import policy, social as _social
from . import browser_tools as bt
from .browser import AGENT, BrowserError
from .registry import S, ToolResult, _path, _rel, clip, gate, tool

NAMES = {"twitter": "x", "ig": "instagram", "insta": "instagram", "yt": "youtube", "tik tok": "tiktok", "li": "linkedin"}
VIDEO = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}
IMAGE = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
LOGIN = re.compile(r"/(?:accounts/login|login|i/flow/login|uas/login|checkpoint|authwall|signup)\b|accounts\.google\.com")

# the pages of the user's own account
OWN = {
    "youtube": {"analytics": ["https://studio.youtube.com/channel/{id}/analytics/tab-overview/period-default", "https://studio.youtube.com/channel/{id}/analytics/tab-content/period-default"],
                "comments": ["https://studio.youtube.com/channel/{id}/comments/inbox"], "notifications": ["https://studio.youtube.com/channel/{id}"]},
    "tiktok": {"analytics": ["https://www.tiktok.com/tiktokstudio/analytics/overview", "https://www.tiktok.com/tiktokstudio/analytics/content"],
               "comments": ["https://www.tiktok.com/tiktokstudio/comment"], "messages": ["https://www.tiktok.com/messages"], "notifications": ["https://www.tiktok.com/tiktokstudio"]},
    "instagram": {"analytics": ["https://www.instagram.com/accounts/insights/?timeframe=30", "https://www.instagram.com/{me}/"],
                  "comments": ["https://www.instagram.com/{me}/"], "messages": ["https://www.instagram.com/direct/inbox/"], "notifications": ["https://www.instagram.com/notifications/"]},
    "x": {"analytics": ["https://x.com/i/account_analytics", "https://x.com/{me}"], "comments": ["https://x.com/notifications/mentions"],
          "messages": ["https://x.com/messages"], "notifications": ["https://x.com/notifications"]},
    "linkedin": {"analytics": ["https://www.linkedin.com/dashboard/", "https://www.linkedin.com/analytics/creator/content/", "https://www.linkedin.com/analytics/profile-views/"],
                 "comments": ["https://www.linkedin.com/notifications/?filter=my_posts_all"], "messages": ["https://www.linkedin.com/messaging/"],
                 "notifications": ["https://www.linkedin.com/notifications/"]}}
SEARCH = {
    "youtube": {"": "https://www.youtube.com/results?search_query={q}", "people": "https://www.youtube.com/results?search_query={q}&sp=EgIQAg%253D%253D"},
    "tiktok": {"": "https://www.tiktok.com/search/video?q={q}", "people": "https://www.tiktok.com/search/user?q={q}"},
    "instagram": {"": "https://www.instagram.com/explore/search/keyword/?q={q}", "people": "https://www.instagram.com/explore/search/keyword/?q={q}"},
    "x": {"": "https://x.com/search?q={q}&f=top", "people": "https://x.com/search?q={q}&f=user"},
    "linkedin": {"": "https://www.linkedin.com/search/results/content/?keywords={q}", "people": "https://www.linkedin.com/search/results/people/?keywords={q}",
                 "companies": "https://www.linkedin.com/search/results/companies/?keywords={q}", "jobs": "https://www.linkedin.com/jobs/search/?keywords={q}"}}


# ---------- reading ----------
UNIT = {"k": 1e3, "m": 1e6, "b": 1e9, "tr": {"b": 1e3, "bin": 1e3, "mn": 1e6, "m": 1e6, "mr": 1e9}, "de": {"tsd": 1e3, "mio": 1e6, "mrd": 1e9},
        "fr": {"k": 1e3, "m": 1e6, "md": 1e9}, "pt": {"mil": 1e3, "mi": 1e6, "bi": 1e9}, "ja": {"万": 1e4, "億": 1e8}, "zh": {"万": 1e4, "亿": 1e8}, "ar": {"ألف": 1e3, "مليون": 1e6}}


def number(text, lang: str = "en") -> int | None:
    """1.2M, 1,234, 12 B (Turkish: thousand), 3,4 Mio. as a number."""
    if isinstance(text, (int, float)):
        return int(text)
    m = re.search(r"(\d[\d.,\u00a0\u202f']*)\s*([^\W\d_]{1,6})?", str(text or ""))
    if not m:
        return None
    raw, unit = m.group(1).strip(".,'\u00a0\u202f"), (m.group(2) or "").lower()
    table = UNIT.get(lang[:2]) if isinstance(UNIT.get(lang[:2]), dict) else {}
    by = table.get(unit) or next((v for k, v in table.items() if not k.isascii() and unit.startswith(k)), None) or (UNIT.get(unit) if unit in "kmb" and len(unit) == 1 else None)
    if by:
        raw = raw.replace(",", ".")
        try:
            return int(round(float(re.sub(r"[^\d.]", "", raw)) * by))
        except ValueError:
            return None
    return int(re.sub(r"\D", "", raw) or 0)


def _text(v) -> str:
    """YouTube writes a text as {simpleText}, {runs: [...]} or {content}."""
    if isinstance(v, dict):
        return str(v.get("simpleText") or v.get("content") or "".join(str(r.get("text") or "") for r in v.get("runs") or [] if isinstance(r, dict)))
    return str(v or "")


def _walk(o):
    stack = [o]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            yield x
            stack.extend(reversed(list(x.values())))
        elif isinstance(x, list):
            stack.extend(reversed(x))


def _post(pid, url, text, when=None, views=None, likes=None, comments=None, shares=None, by="") -> dict:
    return {"id": str(pid), "url": url, "text": re.sub(r"\s+", " ", str(text or "")).strip(), "when": when, "views": views, "likes": likes, "comments": comments, "shares": shares, "by": by}


def _yt(d: dict, lang: str):
    if isinstance(v := d.get("lockupViewModel"), dict) and "VIDEO" in str(v.get("contentType")):
        meta = (v.get("metadata") or {}).get("lockupMetadataViewModel") or {}
        cells = [(_text(p.get("text")), f"{p.get('accessibilityLabel') or ''} {_text(p.get('text'))}") for row in (((meta.get("metadata") or {}).get("contentMetadataViewModel") or {}).get("metadataRows") or [])
                 for p in row.get("metadataParts") or []]
        views = next((c for c, said in cells if re.search(r"view|görüntü|Aufruf|vue|visualiza|مشاهد|視聴|观看", said, re.I)), "")
        rest = [c for c, _ in cells if c and c != views]
        return _post(v.get("contentId"), f"https://www.youtube.com/watch?v={v.get('contentId')}", _text(meta.get("title")), next((c for c in reversed(rest) if re.search(r"\d", c)), None),
                     number(views, lang) if views else None, by=rest[0] if len(rest) > 1 else "")
    for key in ("videoRenderer", "gridVideoRenderer", "reelItemRenderer"):
        if isinstance(v := d.get(key), dict) and v.get("videoId"):
            return _post(v["videoId"], f"https://www.youtube.com/watch?v={v['videoId']}", _text(v.get("title") or v.get("headline")), _text(v.get("publishedTimeText")) or None,
                         number(_text(v.get("viewCountText")), lang) if v.get("viewCountText") else None, by=_text(v.get("ownerText")))
    if isinstance(v := d.get("shortsLockupViewModel"), dict):
        vid = next((x["videoId"] for x in _walk(v) if isinstance(x.get("videoId"), str)), "")
        o = v.get("overlayMetadata") or {}
        return vid and _post(vid, f"https://www.youtube.com/shorts/{vid}", _text(o.get("primaryText")), None, number(_text(o.get("secondaryText")), lang))


def _tt(d: dict, lang: str):
    st = d.get("stats") or d.get("statsV2")
    if isinstance(st, dict) and "playCount" in st and d.get("id") and "createTime" in d:
        who = (d.get("author") or {}).get("uniqueId") if isinstance(d.get("author"), dict) else ""
        return _post(d["id"], f"https://www.tiktok.com/@{who}/video/{d['id']}", d.get("desc"), int(d["createTime"]), number(st.get("playCount")), number(st.get("diggCount")),
                     number(st.get("commentCount")), number(st.get("shareCount")), who)


def _ig(d: dict, lang: str):
    code = d.get("code") or d.get("shortcode")
    if isinstance(code, str) and ("taken_at" in d or "taken_at_timestamp" in d) and ("like_count" in d or "edge_media_preview_like" in d or "comment_count" in d):
        cap = d.get("caption")
        text = cap.get("text") if isinstance(cap, dict) else next((e["node"].get("text") for e in ((d.get("edge_media_to_caption") or {}).get("edges") or []) if isinstance(e.get("node"), dict)), "")
        def n(*keys):
            for k in keys:
                v = d.get(k)
                v = v.get("count") if isinstance(v, dict) else v
                if isinstance(v, (int, float)) and v >= 0:
                    return int(v)
        return _post(code, f"https://www.instagram.com/p/{code}/", text, d.get("taken_at") or d.get("taken_at_timestamp"), n("play_count", "ig_play_count", "view_count", "video_view_count"),
                     n("like_count", "edge_media_preview_like"), n("comment_count", "edge_media_to_comment"), None, (d.get("user") or d.get("owner") or {}).get("username") or "")


def _x(d: dict, lang: str):
    if isinstance(c := d.get("counts"), dict) and "favorite_count" in c and isinstance(t := d.get("details"), dict) and d.get("rest_id"):  # X's newer answer
        who = ((((d.get("core") or {}).get("user_results") or {}).get("result") or {}).get("core") or {}).get("screen_name") or ""
        return _post(d["rest_id"], f"https://x.com/{who or 'i'}/status/{d['rest_id']}", t.get("full_text"), int(t["created_at_ms"]) // 1000 if t.get("created_at_ms") else None,
                     number((d.get("views") or {}).get("count")) if (d.get("views") or {}).get("count") else None, c.get("favorite_count"), c.get("reply_count"),
                     (c.get("retweet_count") or 0) + (c.get("quote_count") or 0), who)
    leg = d.get("legacy")
    if isinstance(leg, dict) and "favorite_count" in leg and "full_text" in leg and not leg.get("retweeted_status_result"):
        user = (((d.get("core") or {}).get("user_results") or {}).get("result")) or {}
        who = (user.get("core") or {}).get("screen_name") or (user.get("legacy") or {}).get("screen_name") or ""
        pid = leg.get("id_str") or d.get("rest_id")
        try:
            when = int(datetime.strptime(str(leg.get("created_at")), "%a %b %d %H:%M:%S %z %Y").timestamp())
        except ValueError:
            when = None
        text = (((d.get("note_tweet") or {}).get("note_tweet_results") or {}).get("result") or {}).get("text") or leg["full_text"]
        return _post(pid, f"https://x.com/{who or 'i'}/status/{pid}", text, when, number((d.get("views") or {}).get("count")) if (d.get("views") or {}).get("count") else None,
                     leg.get("favorite_count"), leg.get("reply_count"), (leg.get("retweet_count") or 0) + (leg.get("quote_count") or 0), who)


READ = {"youtube": _yt, "tiktok": _tt, "instagram": _ig, "x": _x}
LI_POSTS = r"""() => [...document.querySelectorAll('[data-urn*="activity:"], [data-id*="activity:"], [data-activity-urn]')].filter((e, i, a) => !a.some((o) => o !== e && o.contains(e))).slice(0, 40).map((e) => {
  const urn = (e.outerHTML.match(/urn:li:(?:activity|share|ugcPost):\d+/) || [])[0] || '', t = (s) => (e.querySelector(s)?.innerText || '').trim();
  return { urn, by: t('.update-components-actor__title span[aria-hidden="true"], [data-tracking-control-name*="actor-name"]'), text: t('.update-components-text, .feed-shared-update-v2__description, [data-test-id="main-feed-activity-card__commentary"]'),
    when: t('.update-components-actor__sub-description span[aria-hidden="true"], time'), likes: t('.social-details-social-counts__reactions-count, [data-test-id="social-actions__reaction-count"]'),
    comments: t('.social-details-social-counts__comments, [data-test-id="social-actions__comments"]'), shares: t('.social-details-social-counts__item--right-aligned:last-child') };
})"""
PAGE = """() => { const m = (n) => document.querySelector(`meta[property="${n}"], meta[name="${n}"]`)?.content || '';
  const main = document.querySelector('main, [role=main], #content, ytd-app') || document.body;
  return { title: document.title, lang: document.documentElement.lang || 'en', about: m('og:description') || m('description'), text: (main.innerText || '').replace(/\\n{2,}/g, '\\n') || document.body.innerText,
    yt: window.ytInitialData ? JSON.stringify(window.ytInitialData) : '', watch: window.ytInitialPlayerResponse?.microformat ? JSON.stringify(window.ytInitialPlayerResponse.microformat) : '',
    json: [...document.querySelectorAll('script[type="application/json"]')].map((s) => s.textContent).filter((t) => t.length > 200 && t.length < 4e6).slice(0, 60) }; }"""


# YouTube's lists have rounded views and "3 weeks ago": each video's own page has the exact figures, its likes and its day
YT_EXACT = r"""(ids) => Promise.all(ids.map(async (id) => { try { const t = await (await fetch('/watch?v=' + id, { signal: AbortSignal.timeout(12000) })).text(), m = (r) => (t.match(r) || [])[1] || '';
  return { id, views: m(/"viewCount":"(\d+)"/), likes: m(/"likeCount":"(\d+)"/), day: m(/"publishDate":"([^"]+)"/) }; } catch { return { id }; } }))"""


async def _yt_exact(page, posts: list) -> None:
    try:
        rows = {r["id"]: r for r in await page.evaluate(YT_EXACT, [p["id"] for p in posts])}
    except Exception:  # noqa: BLE001 - the rounded figures of the list stay
        return
    for p in posts:
        r = rows.get(p["id"]) or {}
        p["views"], p["likes"] = int(r["views"]) if r.get("views") else p["views"], int(r["likes"]) if r.get("likes") else p["likes"]
        try:
            p["when"] = int(datetime.fromisoformat(r["day"]).timestamp()) if r.get("day") else p["when"]
        except ValueError:
            pass


def _account(sid: str, bags: list, page: dict) -> dict:
    """followers, posts, name, about - as far as the page has them."""
    out: dict = {"name": "", "followers": None, "following": None, "posts": None, "likes": None, "about": page["about"][:400]}
    lang, text = page["lang"], page["text"]
    if sid == "tiktok":
        for d in (x for b in bags for x in _walk(b)):
            if isinstance(u := d.get("userInfo"), dict) and u.get("stats"):
                st, us = u["stats"], u.get("user") or {}
                return {**out, "name": us.get("nickname") or "", "followers": st.get("followerCount"), "following": st.get("followingCount"), "posts": st.get("videoCount"),
                        "likes": st.get("heartCount"), "about": us.get("signature") or ""}
    if sid == "x":
        for d in (x for b in bags for x in _walk(b)):
            leg = d.get("legacy") if isinstance(d.get("legacy"), dict) else {}
            rel, cnt = d.get("relationship_counts") or {}, d.get("tweet_counts") or {}
            if d.get("__typename") == "User" and ("followers_count" in leg or "followers" in rel):
                return {**out, "name": (d.get("core") or {}).get("name") or leg.get("name") or "", "followers": leg.get("followers_count", rel.get("followers")),
                        "following": leg.get("friends_count", rel.get("following")), "posts": leg.get("statuses_count", cnt.get("tweets")), "about": leg.get("description") or (d.get("profile_bio") or {}).get("description") or ""}
    if sid == "instagram":
        for d in (x for b in bags for x in _walk(b)):
            if isinstance(d.get("follower_count"), int) and d.get("username"):
                return {**out, "name": d.get("full_name") or "", "followers": d["follower_count"], "following": d.get("following_count"), "posts": d.get("media_count"), "about": d.get("biography") or ""}
        if len(n := re.findall(r"\d[\d.,]*\s*(?:[KMB]|Mn|Mr|B|Tsd|Mio|mil|mi|万|億)?", page["about"].split(" - ")[0])) >= 3:
            out.update(followers=number(n[0], lang), following=number(n[1], lang), posts=number(n[2], lang), name=page["title"].split("(")[0].strip())
    if sid == "youtube":
        for d in (x for b in bags for x in _walk(b)):
            if isinstance(h := d.get("pageHeaderViewModel"), dict):
                cells = []
                for p in (p for x in _walk(h) if isinstance(x.get("metadataParts"), list) for p in x["metadataParts"]):
                    t, cuts = _text(p.get("text")), [a.get("startIndex") or 0 for a in (p.get("text") or {}).get("attachmentRuns") or []]
                    cells += [t[a:b] for a, b in zip([0, *cuts], [*cuts, len(t)]) if t[a:b].strip()]  # "14.9M" and "2.8K" stand in one text, an icon between them
                nums = [c for c in cells if re.search(r"\d", c) and not c.startswith("@")]
                title = next((_text(x["text"]) for x in _walk(h.get("title") or {}) if isinstance(x.get("text"), dict)), "")
                out.update(name=title or page["title"].replace(" - YouTube", ""), followers=number(nums[0], lang) if nums else None, posts=number(nums[1], lang) if len(nums) > 1 else None)
                break
    if sid == "linkedin":
        out["name"] = page["title"].split("|")[0].strip()
        if m := re.search(r"([\d.,\u00a0]+\s?[KMB]?)\s*(?:followers|takipçi|Follower|abonnés|seguidores|متابع|フォロワー|位关注者)", text, re.I):
            out["followers"] = number(m.group(1), lang)
    return out


async def _look(ctx, sid: str, url: str, scrolls: int = 2, want: int = 12) -> dict:
    """Open a page in the chat's browser tab and read it: what it shows, and what the site sent it."""
    bags, waiting = [], set()
    domain = _social.SITES[sid]["domain"]

    async def take(r):
        try:
            if len(bags) < 60 and "json" in (r.headers.get("content-type") or "") and _social.on(urlsplit(r.url).hostname or "", domain):
                body = await r.body()
                if len(body) < 8_000_000:
                    bags.append(json.loads(body))
        except Exception:  # noqa: BLE001 - an answer that is gone or not JSON
            pass

    def on(r):
        job = asyncio.ensure_future(take(r))
        waiting.add(job)
        job.add_done_callback(waiting.discard)
    async with AGENT.lock:
        await bt._window(ctx, [("navigate", {"url": url})])
        await bt._my_tab(ctx, [("navigate", {"url": url})])
        page = AGENT.page
        page.on("response", on)
        try:
            await AGENT.goto(page, url)
            posts: list = []
            for i in range(scrolls + 1):
                await asyncio.sleep(1.5)
                if waiting:
                    await asyncio.wait(set(waiting), timeout=5)
                got = await page.evaluate(PAGE)
                here = [*bags, *(b for t in (got["yt"], *got["json"]) if t for b in [_json(t)] if b is not None)]
                posts = await _posts(page, sid, here, got["lang"])
                if len(posts) >= want or i == scrolls:
                    break
                await page.evaluate("() => scrollBy({ top: innerHeight * 3 })")
            if sid == "youtube" and want:
                await _yt_exact(page, posts[:min(want, 24)])
            await AGENT.dismiss_popups(page)
            wall = bool(LOGIN.search(page.url)) or (await bt._captcha_state()).get("present") and not posts
            res = {"url": page.url, "posts": posts, "account": _account(sid, here, got), "text": _lines(got["text"]), "title": got["title"], "wall": wall, "watch": _json(got["watch"]) if got["watch"] else None}
        finally:
            page.remove_listener("response", on)
            bt._keep_tab(ctx)
            AGENT.last = time.monotonic()
    return res


def _lines(t: str) -> str:
    """The page's words without the leftovers of moving counters (one figure a line) and empty lines."""
    return "\n".join(x for x in (re.sub(r"\s+", " ", x).strip() for x in t.split("\n")) if len(x) > 1 or x and not x.isdigit() and x.isalnum())


def _json(t: str):
    try:
        return json.loads(t)
    except ValueError:
        return None


async def _posts(page, sid: str, bags: list, lang: str) -> list[dict]:
    if sid == "linkedin":
        return [_post(x["urn"], f"https://www.linkedin.com/feed/update/{x['urn']}/", x["text"], x["when"].split("•")[0].strip() or None, None, number(x["likes"], lang) if x["likes"] else None,
                      number(x["comments"], lang) if x["comments"] else None, number(x["shares"], lang) if re.search(r"\d", x["shares"]) else None, x["by"].split("\n")[0]) for x in await page.evaluate(LI_POSTS) if x["urn"] or x["text"]]
    out: dict = {}
    for bag in bags:
        for d in _walk(bag):
            try:
                if (p := READ[sid](d, lang)) and p["id"] not in out:
                    out[p["id"]] = p
            except (TypeError, AttributeError, KeyError, ValueError):
                continue
    return list(out.values())


# ---------- figures ----------
def _avg(posts: list, key: str) -> float | None:
    v = [p[key] for p in posts if isinstance(p.get(key), (int, float))]
    return sum(v) / len(v) if v else None


def figures(acc: dict, posts: list) -> dict:
    """What tells one account from another: its reach per post, how many react, how often it posts."""
    out = {"followers": acc.get("followers"), "posts": acc.get("posts"), "read": len(posts), **{f"avg_{k}": _avg(posts, k) for k in ("views", "likes", "comments", "shares")}}
    react = sum(out[f"avg_{k}"] or 0 for k in ("likes", "comments", "shares"))
    base = out["avg_views"] or acc.get("followers")
    out["engagement"] = round(100 * react / base, 2) if react and base else None
    out["engagement_of"] = "views" if out["avg_views"] else "followers"
    days = sorted(p["when"] for p in posts if isinstance(p.get("when"), int))
    if len(days) > 2 and (span := (days[-1] - days[0]) / 86400) > 0.5:
        out["per_week"] = round((len(days) - 1) / span * 7, 1)
    return out


def _n(v) -> str:
    return "-" if v is None else f"{v:,.0f}" if isinstance(v, (int, float)) else str(v)


def _when(v) -> str:
    return datetime.fromtimestamp(v, timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if isinstance(v, int) else str(v or "-")


def _rows(posts: list, n: int) -> str:
    out = ["| date | views | likes | comments | shares | text | link |", "|---|---|---|---|---|---|---|"]
    return "\n".join(out + [f"| {_when(p['when'])} | {_n(p['views'])} | {_n(p['likes'])} | {_n(p['comments'])} | {_n(p['shares'])} | "
                            f"{(p['by'] + ': ' if p['by'] else '') + p['text'][:160].replace('|', '/')} | {p['url']} |" for p in posts[:n]])


def _head(who: str, acc: dict, f: dict) -> str:
    return (f"{who}" + (f" ({acc['name']})" if acc.get("name") else "") + f": followers {_n(f['followers'])}, posts {_n(f['posts'])}"
            + (f", likes in all {_n(acc['likes'])}" if acc.get("likes") else "")
            + (f"\nOver the {f['read']} posts read: average views {_n(f['avg_views'])}, likes {_n(f['avg_likes'])}, comments {_n(f['avg_comments'])}, shares {_n(f['avg_shares'])}"
               + (f"; engagement {f['engagement']}% of {f['engagement_of']}" if f["engagement"] is not None else "") + (f"; {f['per_week']} posts a week" if f.get("per_week") else "") if f["read"] else ""))


def _save(ctx, name: str, rows: list[dict]) -> str:
    """The figures as a table file, for a report or a chart."""
    f = _path(ctx, name if name.lower().endswith((".csv", ".json")) else name + ".csv")
    f.parent.mkdir(parents=True, exist_ok=True)
    if f.suffix.lower() == ".json":
        f.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    else:
        with f.open("w", newline="", encoding="utf-8-sig") as h:
            w = csv.DictWriter(h, list(dict.fromkeys(k for r in rows for k in r)))
            w.writeheader()
            w.writerows({k: _when(v) if k == "when" else v for k, v in r.items()} for r in rows)
    ctx.files_changed.append(_rel(ctx, f))
    return _rel(ctx, f)


def _where(sid: str, who: str) -> tuple[str, str]:
    """(name, page) of an account given as @name, name or address."""
    who = who.strip()
    if "://" in who or "/" in who and "." in who.split("/")[0]:
        u = urlsplit(who if "://" in who else "https://" + who)
        path = u.path.strip("/")
        if sid == "youtube" and path and not path.startswith(("watch", "shorts/")) and "/" not in path.removeprefix("channel/").removeprefix("c/"):
            path += "/videos"
        return unquote(path.split("/")[1 if path.startswith(("in/", "company/", "channel/", "c/")) else 0].lstrip("@")), f"https://{u.netloc}/{path}" + (f"?{u.query}" if u.query else "")
    name = quote(who.lstrip("@").replace(" ", "") if sid != "linkedin" else who.lstrip("@"), safe="/._-")
    return who.lstrip("@"), {"youtube": f"https://www.youtube.com/@{name}/videos", "tiktok": f"https://www.tiktok.com/@{name}", "instagram": f"https://www.instagram.com/{name}/", "x": f"https://x.com/{name}",
                             "linkedin": f"https://www.linkedin.com/{name}/" if name.startswith(("in/", "company/", "school/")) else f"https://www.linkedin.com/company/{name}/"}[sid]


def _site_of(url: str) -> str:
    host = urlsplit(url if "://" in url else "https://" + url).hostname or ""
    return next((k for k, s in _social.SITES.items() if _social.on(host, s["domain"])), "x" if _social.on(host, "twitter.com") else "youtube" if host == "youtu.be" else "")


def _wall(sid: str, st: dict) -> str:
    name = _social.SITES[sid]["name"]
    return (f"{name} shows a sign-in or a robot check instead of the page. " + (
        "The user's sign-in there has ended or the site wants a check: action=connect platform=" + sid + " opens its window for the user." if st[sid]["connected"] else
        f"It is not signed in: action=connect platform={sid} opens the sign-in window, then call this again."))


# ---------- signing in ----------
async def _connect(ctx, sid: str, switch: bool) -> ToolResult:
    """The model starts the sign-in, the user signs in in the site's own window, the work goes on."""
    st, name = (await _social.refresh())[sid], _social.SITES[sid]["name"]
    if st["connected"] and not switch:
        return ToolResult(True, f"{name} is already signed in" + (f" as {st['account']}" if st["account"] else "") + ". Go on with the work. (Another account: switch=true.)", {"account": st["account"]})
    if st["connected"]:
        if msg := await gate(ctx, {"tool": "social", "action": "sign out", "url": _social.SITES[sid]["home"]}, policy.Decision("ask", "social_out", [f"sign out of {name}"])):
            return ToolResult(False, msg)
        await _social.disconnect(sid)
    if _social.signing():
        return ToolResult(False, f"The sign-in window of {_social.SITES[_social.signing()]['name']} is open just now. Wait until the user has closed it, then call this again.")
    if not await _social.signin(sid):
        return ToolResult(False, f"No window can be shown on this computer. The user signs in to {name} in Settings > Connections > Social accounts, inside the app; say so and go on with what does not need it.")
    card = None
    if not str(ctx.run_id).startswith("mcp:"):  # a card beside it: the user can also say here that it is done, or that they do not want to
        card = asyncio.ensure_future(gate(ctx, {"tool": "social", "command": f"{name}: sign in in the window that has just opened. The work goes on by itself."}, policy.Decision("ask", "social_signin", [f"sign in to {name}"])))
    began = time.monotonic()
    try:
        while _social.signing() and time.monotonic() - began < 900 and not ctx.cancel.is_set():
            if card and card.done():
                break
            await asyncio.sleep(0.5)
        if _social.signing():
            await _social.finish()
    finally:
        if card and not card.done():
            card.cancel()
            await asyncio.gather(card, return_exceptions=True)
    st = _social.status()[sid]
    if st["connected"]:
        return ToolResult(True, f"The user signed in to {name}" + (f" as {st['account']}" if st["account"] else "") + ". It is ready: go on with the work now.", {"account": st["account"]})
    return ToolResult(False, f"The window was closed without a sign-in to {name}. Do not open it again by yourself: say that it is not signed in, and do what is possible without it.")


# ---------- publishing ----------
def _files(ctx, raw) -> list[Path]:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw) if raw.strip().startswith("[") else [x for x in re.split(r"[\n;]|,(?=\s*\S+\.\w{2,4}(?:\s*(?:,|$)))", raw) if x.strip()]
        except ValueError:
            raw = [raw]
    return [_path(ctx, str(x).strip().strip('"')) for x in raw or []]


async def _fill(page, selector: str, text: str) -> None:
    """Text into an editor that keeps its own state: as a person does it - click, select all, type."""
    box = page.locator(selector).first
    await box.wait_for(state="visible", timeout=60000)
    await box.click()
    await page.keyboard.press("ControlOrMeta+A")
    await page.keyboard.press("Delete")
    await page.keyboard.insert_text(text)
    if re.search(r"[#@]\w+$", text):  # a list of suggestions would swallow the next click
        await page.keyboard.insert_text(" ")


async def _attach(page, selector: str, files: list[Path]) -> None:
    box = page.locator(selector).first
    await box.wait_for(state="attached", timeout=30000)
    await box.set_input_files([str(f) for f in files], timeout=120000)


async def _ready(page, selector: str, seconds: int = 900) -> None:
    """The button can be pressed: the upload behind it is through."""
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        b = page.locator(selector).first
        if await b.count() and await b.is_visible() and await b.is_enabled() and str(await b.get_attribute("aria-disabled")).lower() != "true":
            return
        await asyncio.sleep(1)
    raise BrowserError("the site's button did not become active (the upload is not through, or something on the page is still missing)")


async def _yt_post(page, p: dict, say) -> str:
    await AGENT.goto(page, "https://www.youtube.com/upload")
    await _attach(page, 'ytcp-uploads-file-picker input[type="file"], input[type="file"][name="Filedata"]', p["files"][:1])
    say("the video is uploading")
    await _fill(page, '#title-textarea #textbox, ytcp-video-title #textbox', p["title"][:100])
    if p["text"]:
        await _fill(page, '#description-textarea #textbox, ytcp-video-description #textbox', p["text"])
    await page.locator('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_' + ("MFK" if p["kids"] else "NOT_MFK") + '"]').first.click()
    for _ in range(4):
        if await page.locator('tp-yt-paper-radio-button[name="PRIVATE"]').first.is_visible():
            break
        await _ready(page, "#next-button", 60)
        await page.locator("#next-button").first.click()
        await asyncio.sleep(1.2)
    await page.locator(f'tp-yt-paper-radio-button[name="{p["visibility"].upper()}"]').first.click()
    say("title, text and visibility are set")
    return "#done-button"


async def _tt_post(page, p: dict, say) -> str:
    await AGENT.goto(page, "https://www.tiktok.com/tiktokstudio/upload?from=webapp")
    await _attach(page, 'input[type="file"]', p["files"][:1])
    say("the video is uploading")
    await _fill(page, '.public-DraftEditor-content, .caption-editor [contenteditable="true"], [contenteditable="true"]', p["text"])
    return '[data-e2e="post_video_button"], button[data-e2e*="post"]'


# Instagram's "Next" and "Share" have no name of their own: the button at the right end of the dialog's title line. It gets a mark
IG_GO = """() => { const d = [...document.querySelectorAll('[role=dialog]')].filter((x) => x.offsetWidth).pop(); if (!d) return false;
  const h = d.querySelector('[role=heading], h1'), t = (h || d).getBoundingClientRect(), mid = h ? t.top + t.height / 2 : t.top + 22;
  const b = [...d.querySelectorAll('[role=button], button')].filter((x) => { const r = x.getBoundingClientRect(); return r.width && x.innerText.trim() && r.top <= mid && r.bottom >= mid && r.left >= t.left + t.width / 2; })
    .sort((x, y) => y.getBoundingClientRect().right - x.getBoundingClientRect().right)[0];
  document.querySelectorAll('[data-aiiq-go]').forEach((x) => x.removeAttribute('data-aiiq-go')); if (b) b.setAttribute('data-aiiq-go', ''); return !!b; }"""


async def _ig_go(page) -> None:
    for _ in range(20):
        if await page.evaluate(IG_GO):
            return
        await asyncio.sleep(1)
    raise BrowserError("the dialog has no button to go on")


async def _ig_post(page, p: dict, say) -> str:
    await AGENT.goto(page, "https://www.instagram.com/")
    await AGENT.dismiss_popups(page)
    box = page.locator('[role="dialog"]:visible input[type="file"]')
    for sel in ('svg[aria-label="New post"], svg[aria-label="Yeni gönderi"], svg[aria-label="Neuer Beitrag"], svg[aria-label="Nouvelle publication"], svg[aria-label="Nova publicação"], svg[aria-label="新規投稿"], svg[aria-label="新帖子"], svg[aria-label="منشور جديد"]',
                'svg[aria-label="Post"], svg[aria-label="Gönderi"], svg[aria-label="Beitrag"], svg[aria-label="Publication"], svg[aria-label="Publicação"], svg[aria-label="投稿"], svg[aria-label="帖子"], svg[aria-label="منشور"]'):
        if not await box.count():
            await page.locator(sel).first.click(timeout=15000)
            await asyncio.sleep(1.5)
    await _attach(page, '[role="dialog"]:visible input[type="file"]', p["files"][:10])
    say("the files are in the post")
    text = '[role="dialog"] [contenteditable="true"]'
    for _ in range(4):  # crop, edit, then the page with the text: the button on the right of the dialog's title goes on
        await asyncio.sleep(2)
        if await page.locator(text).count():
            break
        await _ig_go(page)
        await page.locator("[data-aiiq-go]").first.click(timeout=20000)
    if p["text"]:
        await _fill(page, text, p["text"])
    await _ig_go(page)
    return "[data-aiiq-go]"


async def _x_post(page, p: dict, say) -> str:
    await AGENT.goto(page, "https://x.com/compose/post")
    if p["text"]:
        await _fill(page, '[data-testid="tweetTextarea_0"]', p["text"])
    if p["files"]:
        await _attach(page, 'input[data-testid="fileInput"]', p["files"][:4])
        await page.locator('[data-testid="attachments"]').first.wait_for(state="visible", timeout=60000)
        say("the files are in the post")
    return '[data-testid="tweetButton"]'


async def _li_post(page, p: dict, say) -> str:
    await AGENT.goto(page, "https://www.linkedin.com/feed/?shareActive=true")
    editor = '[role="dialog"] .ql-editor, .share-box .ql-editor, [role="dialog"] [contenteditable="true"]'
    if p["files"]:
        async with page.expect_file_chooser(timeout=20000) as asked:
            await page.locator('[role="dialog"] button:has(svg[data-test-icon*="image"]), [role="dialog"] button[aria-label*="media" i], [role="dialog"] button[aria-label*="medya" i]').first.click(timeout=15000)
        await (await asked.value).set_files([str(f) for f in p["files"][:20]])
        next_ = page.locator('.share-box-footer__primary-btn, [role="dialog"] footer button.artdeco-button--primary').first
        await next_.click(timeout=60000)
        say("the files are in the post")
    if p["text"]:
        await _fill(page, editor, p["text"])
    return '.share-actions__primary-action, [role="dialog"] button.share-actions__primary-action'


POST = {"youtube": _yt_post, "tiktok": _tt_post, "instagram": _ig_post, "x": _x_post, "linkedin": _li_post}
# what the site shows when it took the post
DONE = {"youtube": 'ytcp-video-share-dialog, ytcp-uploads-still-processing-dialog, ytcp-prechecks-warning-dialog', "tiktok": "", "instagram": 'svg[aria-label*="checkmark" i], img[alt*="checkmark" i]',
        "x": '[data-testid="toast"]', "linkedin": '.artdeco-toast-item--visible, .artdeco-toast-item a'}
LINK = {"youtube": 'a[href*="youtu.be/"], a[href*="youtube.com/shorts/"], a[href*="youtube.com/watch"]', "x": '[data-testid="toast"] a[href*="/status/"]', "linkedin": '.artdeco-toast-item a[href*="activity"]'}


def _refused(sid: str, p: dict) -> str:
    """What this site would not take, said before anything is opened."""
    kinds = {f.suffix.lower() for f in p["files"]}
    if missing := [f.name for f in p["files"] if not f.is_file()]:
        return f"Not in the working folder: {', '.join(missing)}."
    if sid in ("youtube", "tiktok") and not kinds & VIDEO:
        return f"{_social.SITES[sid]['name']} needs a video file (files=)."
    if sid == "youtube" and not p["title"]:
        return "YouTube needs title=."
    if sid == "instagram" and not kinds & (VIDEO | IMAGE):
        return "Instagram needs a picture or a video (files=)."
    if sid in ("x", "linkedin") and not p["text"] and not p["files"]:
        return "There is nothing to publish: give text= or files=."
    if p["visibility"] not in ("public", "unlisted", "private"):
        return "visibility is public, unlisted or private."
    return ""


async def _publish(ctx, sid: str, args: dict, body: str) -> ToolResult:
    st, name = (await _social.refresh())[sid], _social.SITES[sid]["name"]
    p = {"title": str(args.get("title") or "").strip(), "text": str(args.get("text") or body or "").strip(), "files": _files(ctx, args.get("files")),
         "visibility": str(args.get("visibility") or "public").strip().lower(), "kids": bt._flag(args.get("for_kids"))}
    if why := _refused(sid, p):
        return ToolResult(False, why)
    if not st["connected"]:
        return ToolResult(False, _wall(sid, _social.status()))
    submit = bt._flag(args.get("submit"), True)
    shown = "\n".join(x for x in (f"{name}" + (f" · {st['account']}" if st["account"] else "") + (f" · {p['visibility']}" if sid == "youtube" else ""), p["title"], p["text"], *(f"+ {_rel(ctx, f)}" for f in p["files"])) if x)
    if submit and (msg := await gate(ctx, {"tool": "social", "action": "publish", "command": shown}, policy.Decision("allow" if ctx.mode == "full" else "ask", "social_publish", [f"publish on {name}"]))):
        return ToolResult(False, msg)
    done: list[str] = []
    async with AGENT.lock:
        AGENT.download_dir = ctx.root / "downloads"
        if AGENT.context is not None and (AGENT.headless or AGENT.fast):  # an upload needs the whole page, and the user may watch it
            await AGENT.close()
        AGENT.force_visible = True
        await bt._window(ctx, [("type", {})])
        await bt._my_tab(ctx, [("navigate", {"url": "https://" + _social.SITES[sid]["domain"]})])
        page = AGENT.page
        try:
            button = await POST[sid](page, p, done.append)
            if not submit:
                return ToolResult(True, f"The post is filled in on {name} and NOT published: the window is open for the user, who looks at it and presses the button. Do not press it.", {"url": page.url})
            await _ready(page, button)
            was = page.url
            await page.locator(button).first.click()
            sign, link = False, ""
            for _ in range(90 if sid == "youtube" else 45):
                await asyncio.sleep(1)
                if LINK.get(sid) and not link and await page.locator(LINK[sid]).count():
                    link = await page.locator(LINK[sid]).first.get_attribute("href") or ""
                sign = bool(DONE[sid] and await page.locator(DONE[sid]).count()) or sid == "tiktok" and page.url != was and "upload" not in page.url
                if sign:
                    break
            link = f"https://{_social.SITES[sid]['domain']}{link}" if link.startswith("/") else link
            if sign:
                return ToolResult(True, f"Published on {name}" + (f": {link}" if link else ". The site confirmed it; its address was not shown.") + (f" ({p['visibility']})" if sid == "youtube" else ""), {"url": link or page.url, "published": True})
            return ToolResult(False, f"The publish button of {name} was pressed, but the site showed no confirmation. Look at the account (action=posts) before you say anything about it, and never publish it a second time unseen.\n\n"
                              + await AGENT.snapshot(max_chars=5000), {"url": page.url})
        except Exception as e:  # noqa: BLE001 - the page is not as expected: the model finishes by hand from where it stands
            why = str(e).splitlines()[0][:300] if str(e) else type(e).__name__
            wall = LOGIN.search(page.url)
            return ToolResult(False, (_wall(sid, _social.status()) if wall else f"The page of {name} did not go as expected after: {', '.join(done) or 'opening it'} ({why}). Nothing was published. The page is open as it stands: finish it with the browser_* tools"
                              + (", with exactly the content of this call." if submit else ", without publishing.")) + "\n\n" + await AGENT.snapshot(max_chars=6000), {"url": page.url})
        finally:
            AGENT.force_visible = False
            bt._keep_tab(ctx)
            AGENT.last = time.monotonic()


# ---------- the tool ----------
@tool("social", '<tool name="social" action="compare" platform="youtube" accounts="@one, @two"></tool>',
      "The user's social media: YouTube, TikTok, Instagram, X, LinkedIn. accounts: who is signed in now. connect: opens the sign-in window of a platform; the user signs in, you go on. "
      "profile / posts: followers, views, likes of any account (account=name or address; empty = the user's own). compare: several accounts side by side (competitors). search: posts, people, "
      "companies or jobs by words. read: one address, or the user's own page=analytics, comments, messages, notifications. analytics: the user's own statistics. publish: a post or video; "
      "the user approves it first.",
      {"action": S("What to do", enum=["accounts", "connect", "profile", "posts", "compare", "search", "read", "analytics", "publish"]),
       "platform": S("youtube, tiktok, instagram, x or linkedin", enum=list(_social.SITES)),
       "account": S("profile / posts: @name or address; LinkedIn: in/name or company/name"), "accounts": S("compare: names or addresses, comma separated (2-8)"),
       "query": S("search: the words"), "kind": S("search: posts (default), people, companies, jobs", enum=["posts", "people", "companies", "jobs"]),
       "url": S("read: the address of a post, video or page"), "page": S("read: the user's own page", enum=["analytics", "comments", "messages", "notifications"]),
       "limit": {"type": "integer", "description": "How many posts (default 12, max 60)"}, "save": S("Also write the figures to this .csv or .json file"),
       "title": S("publish: title (YouTube)"), "text": S("publish: the text, caption or description"), "files": S("publish: video or pictures in the working folder, comma separated"),
       "visibility": S("publish on YouTube", enum=["public", "unlisted", "private"]), "for_kids": S("publish on YouTube: made for kids", enum=["true", "false"]),
       "submit": S("publish: false = fill it in and leave the button to the user", enum=["true", "false"]), "switch": S("connect: true = sign in with another account", enum=["true", "false"])},
      main="text", required=("action",))
async def social(ctx, args, body):
    action = str(args.get("action") or "accounts").strip().lower()
    given = str(args.get("platform") or "").strip().lower()
    sid = NAMES.get(given, given.split(" ")[0]) or _site_of(str(args.get("url") or args.get("account") or ""))
    try:
        if action == "accounts":
            st = await _social.refresh()
            return ToolResult(True, "\n".join(f"- {x['name']}: " + ("signed in" + (f" as {x['account']}" if x["account"] else "") if x["connected"] else "the sign-in has ended" if x["ended"] else "not signed in") for x in st.values())
                              + "\n" + _social.note(), {"accounts": {k: {"connected": x["connected"], "account": x["account"]} for k, x in st.items()}})
        if sid not in _social.SITES:
            return ToolResult(False, "Give platform=youtube, tiktok, instagram, x or linkedin.")
        if action in ("connect", "signin", "login"):
            return await _connect(ctx, sid, bt._flag(args.get("switch")))
        if action in ("publish", "upload", "post"):
            return await _publish(ctx, sid, args, body)
        return await _read(ctx, action, sid, args)
    except BrowserError as e:
        return ToolResult(False, str(e))
    except Exception as e:  # noqa: BLE001 - a closed window, a page that went away
        why = str(e).splitlines()[0][:300] if str(e) else ""
        return ToolResult(False, f"{type(e).__name__}: {why}", {"infra": why[:120]} if bt.INFRA.search(why) else None)


async def _read(ctx, action: str, sid: str, args: dict) -> ToolResult:
    site, st = _social.SITES[sid], await _social.refresh()
    n = max(1, min(60, int(bt._num(args.get("limit"), 12))))
    save, me = str(args.get("save") or "").strip(), st[sid]["account"]
    if action == "compare":
        raw = args.get("accounts") or args.get("account") or ""  # a list, or a list written as text (Claude Code sent ["@one", "@two"], 2026-12-29)
        names = [y for x in (raw if isinstance(raw, list) else re.split(r"[,\n;]+", str(raw))) if (y := str(x).strip(" \t[]\"'"))][:8]
        if not names:
            return ToolResult(False, "Give accounts=, comma separated.")
        rows, parts, failed = [], [], []
        for who in names:
            if ctx.cancel.is_set():
                break
            name, url = _where(sid, who)
            r = await _look(ctx, sid, url, 2, n)
            if r["wall"] or r["account"]["followers"] is None and not r["posts"]:
                failed.append(f"{name}: " + (_wall(sid, st) if r["wall"] else f"nothing could be read at {r['url']} (is the name right?)"))
                continue
            posts = r["posts"][:n]
            f = figures(r["account"], posts)
            rows.append({"account": name, "name": r["account"]["name"], **f, "url": r["url"]})
            best = sorted(posts, key=lambda p: (p["views"] or 0, p["likes"] or 0), reverse=True)[:3]
            parts.append(f"\n## {name}: its strongest of the {len(posts)} posts read\n" + _rows(best, 3) if best else "")
        table = ["| account | followers | posts | avg views | avg likes | avg comments | engagement | posts a week |", "|---|---|---|---|---|---|---|---|"]
        table += [f"| {r['account']} | {_n(r['followers'])} | {_n(r['posts'])} | {_n(r['avg_views'])} | {_n(r['avg_likes'])} | {_n(r['avg_comments'])} | {str(r['engagement']) + '% of ' + r['engagement_of'] if r['engagement'] is not None else '-'} | {r.get('per_week') or '-'} |" for r in rows]
        out = (f"{site['name']}, read just now ('-' = the page does not show it):\n" + "\n".join(table) + "".join(parts) if rows else "") + ("\n\nNot read:\n" + "\n".join(failed) if failed else "")
        return ToolResult(bool(rows), out + (f"\n\nFigures saved: {_save(ctx, save, rows)}" if save and rows else ""), {"rows": rows})
    if action == "search":
        q = str(args.get("query") or "").strip()
        if not q:
            return ToolResult(False, "Give query=.")
        kind = {"posts": ""}.get(k := str(args.get("kind") or "posts").strip().lower(), k)
        r = await _look(ctx, sid, (SEARCH[sid].get(kind) or SEARCH[sid][""]).format(q=quote(q)), 2, n)
        head = f"{site['name']} search '{q}'"
    elif action in ("analytics", "read") and not args.get("url"):
        page = "analytics" if action == "analytics" else str(args.get("page") or "").strip().lower()
        if page not in OWN[sid]:
            return ToolResult(False, f"Give url=, or page={', '.join(OWN[sid])}.")
        if not st[sid]["connected"]:
            return ToolResult(False, f"The user's own {page} need the sign-in. " + _wall(sid, st))
        cid, texts, shot = "", [], []
        if sid == "youtube":
            cid = (re.search(r"/channel/([\w-]+)", (await _look(ctx, sid, "https://studio.youtube.com/", 0, 0))["url"]) or ["", ""])[1]
        for url in OWN[sid][page]:
            if "{me}" in url and not me or "{id}" in url and not cid:
                continue
            r = await _look(ctx, sid, url.format(me=me, id=cid), 1, 60)
            if r["wall"]:
                texts.append(_wall(sid, st))
                break
            texts.append(f"## {r['url']}\n" + (_rows(r["posts"], n) + "\n" if r["posts"] else "") + clip(r["text"], 7000))
            shot += r["posts"]
        return ToolResult(bool(texts), f"{site['name']}, the user's own {page}" + (f" ({me})" if me else "") + ", read just now. Give only figures that stand here:\n\n" + "\n\n".join(texts)
                          + (f"\n\nFigures saved: {_save(ctx, save, shot)}" if save and shot else ""), {"posts": shot[:n]})
    elif action == "read":
        r = await _look(ctx, sid, str(args["url"]), 3, 60)
        if r["wall"]:
            return ToolResult(False, _wall(sid, st))
        w = ((r["watch"] or {}).get("playerMicroformatRenderer") or {})
        facts = "; ".join(f"{k}: {v}" for k, v in (("views", w.get("viewCount")), ("likes", w.get("likeCount")), ("published", w.get("publishDate")), ("category", w.get("category")), ("by", w.get("ownerChannelName"))) if v)
        return ToolResult(True, f"{r['title']}\n{r['url']}\n" + (facts + "\n" if facts else "") + (_rows(r["posts"], n) + "\n" if r["posts"] and not w else "") + "\n" + clip(r["text"], 12000), {"url": r["url"], "posts": r["posts"][:n]})
    elif action in ("profile", "posts"):
        who = str(args.get("account") or args.get("url") or "").strip() or me or ("in/me" if sid == "linkedin" and st[sid]["connected"] else "")
        if not who:
            return ToolResult(False, "Give account=" + ("." if st[sid]["connected"] else f", or sign the user in first: action=connect platform={sid}."))
        name, url = _where(sid, f"in/{who}" if sid == "linkedin" and who == me and "/" not in who else who)
        r = await _look(ctx, sid, url, 1 + n // 12, n)
        head = ""
    else:
        return ToolResult(False, "action is accounts, connect, profile, posts, compare, search, read, analytics or publish.")
    posts = r["posts"][:n]
    if (r["wall"] or action == "search" and not st[sid]["connected"]) and not posts and r["account"]["followers"] is None:
        return ToolResult(False, _wall(sid, st))
    if not head:
        f = figures(r["account"], posts)
        head = _head(name, r["account"], f) + (f"\nAbout: {r['account']['about'][:400]}" if r["account"]["about"] else "")
        if not posts:
            head += "\nIts posts were not readable" + ("" if st[sid]["connected"] else f" without a sign-in (action=connect platform={sid})") + "; this is the page's text:"
    out = f"{head}\n{r['url']} - read just now ('-' = not shown there)\n\n" + (_rows(posts, n) if posts else clip(r["text"], 6000))
    if sid == "linkedin" and posts or action == "search" and posts and sid == "linkedin":
        out += "\n\n" + clip(r["text"], 3000)
    return ToolResult(True, out + (f"\n\nFigures saved: {_save(ctx, save, posts)}" if save and posts else ""), {"url": r["url"], "account": r["account"], "posts": posts})
