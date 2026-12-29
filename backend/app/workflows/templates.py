"""Ready-made workflows. Texts follow the app's language (Turkish or English); each one runs as it is once the
services it uses are set up (a model, and for the video one ffmpeg and a voice)."""
from __future__ import annotations

import copy

X, DY = 120, 150  # vertical chain layout: one node under the other


def _chain(nodes: list[dict]) -> tuple[list[dict], list[dict]]:
    """Place nodes top to bottom and join each to the next (a node with "after" joins to that one instead)."""
    edges = []
    for i, n in enumerate(nodes):
        n.setdefault("pos", {"x": X + n.pop("dx", 0), "y": 40 + i * DY})
        if i:
            for src in n.pop("after", [nodes[i - 1]["id"]]):
                src, cond = (src.split(":") + [""])[:2]
                edges.append({"from": src, "to": n["id"], "cond": cond})
    return nodes, edges


def _t(lang: str, key: str) -> str:
    """A template's text in the app's language: languages/<code>.json (English when it has none)."""
    from ..i18n import text
    return text(lang, key)


def daily_news_video(lang: str) -> dict:
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "wf_tpl_every_day_09_00"),
         "params": {"kind": "daily", "time": "09:00", "days": [0, 1, 2, 3, 4, 5, 6]}},
        {"id": "news", "type": "tool", "label": _t(lang, "wf_tpl_today_s_news"),
         "params": {"tool": "web_search", "args": {"query": _t(lang, "wf_tpl_technology_news_today_trigger_date")}}},
        {"id": "script", "type": "ai", "label": _t(lang, "wf_tpl_news_script"),
         "params": {"json": True, "need": "writing", "prompt": _t(lang, "wf_tpl_pick_the_3_most_important_stories_from_these_sea")}},
        {"id": "img1", "type": "tool", "label": _t(lang, "wf_tpl_image_1"),
         "params": {"tool": "generate_image", "args": {"prompt": "{{script.json.items.0.image}}", "path": "images/1.png",
                                                       "width": 1280, "height": 720}}},
        {"id": "img2", "type": "tool", "label": _t(lang, "wf_tpl_image_2"),
         "params": {"tool": "generate_image", "args": {"prompt": "{{script.json.items.1.image}}", "path": "images/2.png",
                                                       "width": 1280, "height": 720}}},
        {"id": "img3", "type": "tool", "label": _t(lang, "wf_tpl_image_3"),
         "params": {"tool": "generate_image", "args": {"prompt": "{{script.json.items.2.image}}", "path": "images/3.png",
                                                       "width": 1280, "height": 720}}},
        {"id": "voice", "type": "tool", "label": _t(lang, "wf_tpl_voice_over"),
         "params": {"tool": "text_to_speech", "args": {"text": "{{script.json.narration}}", "path": "audio/voice.mp3",
                                                       "language": lang, "studio": "video"}}},
        {"id": "video", "type": "tool", "label": _t(lang, "wf_tpl_video"),
         "params": {"tool": "edit_video", "args": {"timeline": (
             '{"photos": ["images/1.png", "images/2.png", "images/3.png"], "title": "{{script.json.title}}", '
             '"captions": ["{{script.json.items.0.caption}}", "{{script.json.items.1.caption}}", '
             '"{{script.json.items.2.caption}}"], "narration": "audio/voice.mp3", "music": "corporate", '
             '"subtitles": true, "output": "videos/news-{{trigger.date}}.mp4"}')}},
         "timeout": 1800},
        {"id": "done", "type": "notify", "label": _t(lang, "wf_tpl_notify_the_phone"),
         "params": {"title": _t(lang, "wf_tpl_today_s_news_video_is_ready"),
                    "text": "{{script.json.title}} · {{video.file}}"}},
    ])
    return {"name": _t(lang, "wf_tpl_daily_news_video"),
            "description": _t(lang, "wf_tpl_every_morning_searches_the_news_writes_the_scrip"),
            "nodes": nodes, "edges": edges}


def uptime_check(lang: str) -> dict:
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "wf_tpl_every_30_minutes"),
         "params": {"kind": "interval", "minutes": 30}},
        {"id": "page", "type": "tool", "label": _t(lang, "wf_tpl_open_the_site"), "retry": 1,
         "params": {"tool": "fetch_url", "args": {"url": "https://example.com"}}},
        {"id": "check", "type": "condition", "label": _t(lang, "wf_tpl_any_error"),
         "params": {"left": "{{page.output}}", "op": "regex",
                    "right": r"(?i)\b(error|hata|50[0-4]|not found|unavailable|timed out|refused)\b"}},
        {"id": "alert", "type": "notify", "label": _t(lang, "wf_tpl_alert"), "after": ["check:true"],
         "params": {"title": _t(lang, "wf_tpl_the_site_has_a_problem"), "text": "{{page.output}}"}},
    ])
    return {"name": _t(lang, "wf_tpl_site_uptime_check"),
            "description": _t(lang, "wf_tpl_opens_the_site_every_half_hour_and_sends_a_notif"),
            "nodes": nodes, "edges": edges}


def weekly_report(lang: str) -> dict:
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "wf_tpl_monday_09_00"),
         "params": {"kind": "daily", "time": "09:00", "days": [1]}},
        {"id": "research", "type": "tool", "label": _t(lang, "wf_tpl_research"),
         "params": {"tool": "research", "args": {"query": _t(lang, "wf_tpl_artificial_intelligence_news_trigger_month_new_a")}}},
        {"id": "write", "type": "ai", "label": _t(lang, "wf_tpl_write_the_report"),
         "params": {"need": "writing", "prompt": _t(lang, "wf_tpl_today_is_trigger_date_write_a_markdown_report_wi")}},
        {"id": "doc", "type": "tool", "label": "Word", "params": {"tool": "make_doc", "args": {
            "type": "docx", "path": "reports/report-{{trigger.date}}.docx", "content": "{{write.output}}",
            "theme": "corporate"}}},
        {"id": "drive", "type": "gdrive", "label": "Google Drive", "params": {"file": "{{doc.file}}"}},
        {"id": "done", "type": "notify", "label": _t(lang, "wf_tpl_notify"),
         "params": {"title": _t(lang, "wf_tpl_the_weekly_report_is_on_drive"),
                    "text": "{{drive.link}}"}},
    ])
    return {"name": _t(lang, "wf_tpl_weekly_report_to_drive"),
            "description": _t(lang, "wf_tpl_every_monday_researches_writes_the_report_makes_"),
            "nodes": nodes, "edges": edges}


def customer_autoreply(lang: str) -> dict:
    """A message from a customer (Telegram by default; WhatsApp, SMS, Discord or a web hook in the trigger) gets an
    answer written from the business's own information; what needs a person is passed on to the owner."""
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "wf_tpl_customer_message"),
         "params": {"kind": "message", "channel": "telegram", "allow": "", "match": "",
                    "sample": _t(lang, "wf_tpl_hi_when_will_my_order_arrive")}},
        {"id": "answer", "type": "ai", "label": _t(lang, "wf_tpl_write_the_answer"),
         "params": {"json": True, "need": "writing", "prompt": _t(lang, "wf_tpl_you_answer_customer_messages_for_a_business_busi")}},
        {"id": "send", "type": "reply", "label": _t(lang, "wf_tpl_reply_to_the_customer"),
         "params": {"text": "{{answer.json.reply}}"}},
        {"id": "human", "type": "condition", "label": _t(lang, "wf_tpl_needs_a_person"),
         "params": {"left": "{{answer.json.needs_human}}", "op": "equals", "right": "true"}},
        {"id": "alert", "type": "notify", "label": _t(lang, "wf_tpl_tell_the_owner"),
         "after": ["human:true"],
         "params": {"title": _t(lang, "wf_tpl_a_customer_is_waiting_for_a_person"),
                    "text": "{{trigger.name}} ({{trigger.channel}}): {{trigger.text}}"}},
    ])
    return {"name": _t(lang, "wf_tpl_customer_auto_reply"),
            "description": _t(lang, "wf_tpl_answers_customer_messages_from_telegram_whatsapp"),
            "nodes": nodes, "edges": edges}


def message_assistant(lang: str) -> dict:
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "wf_tpl_telegram_message"),
         "params": {"kind": "message", "channel": "telegram", "allow": "", "match": "",
                    "sample": _t(lang, "wf_tpl_what_will_the_weather_be_like_tomorrow")}},
        {"id": "search", "type": "tool", "label": _t(lang, "wf_tpl_search_the_web"),
         "params": {"tool": "web_search", "args": {"query": "{{trigger.text}}"}}},
        {"id": "answer", "type": "ai", "label": _t(lang, "wf_tpl_answer"),
         "params": {"need": "writing", "prompt": _t(lang, "wf_tpl_answer_this_message_briefly_and_helpfully_from_t")}},
        {"id": "send", "type": "reply", "label": _t(lang, "wf_tpl_send"), "params": {"text": "{{answer.output}}"}},
    ])
    return {"name": _t(lang, "wf_tpl_telegram_assistant"),
            "description": _t(lang, "wf_tpl_researches_and_answers_questions_sent_to_your_te"),
            "nodes": nodes, "edges": edges}


def pc_status_by_message(lang: str) -> dict:
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "wf_tpl_status_message"),
         "params": {"kind": "message", "channel": "telegram", "allow": "", "match": _t(lang, "wf_tpl_status_match"),
                    "sample": _t(lang, "wf_tpl_status")}},
        {"id": "info", "type": "tool", "label": _t(lang, "wf_tpl_read_the_computer"),
         "params": {"tool": "system_info", "args": {}}},
        {"id": "summary", "type": "ai", "label": _t(lang, "wf_tpl_summarize"),
         "params": {"need": "writing", "prompt": _t(lang, "wf_tpl_write_a_5_line_status_summary_to_read_on_a_phone")}},
        {"id": "send", "type": "reply", "label": _t(lang, "wf_tpl_send"), "params": {"text": "{{summary.output}}"}},
    ])
    return {"name": _t(lang, "wf_tpl_computer_status_by_message"),
            "description": _t(lang, "wf_tpl_answers_status_on_telegram_with_the_computer_s_c"),
            "nodes": nodes, "edges": edges}


def competitor_watch(lang: str) -> dict:
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "wf_tpl_monday_09_00"), "params": {"kind": "daily", "time": "09:00", "days": [1]}},
        {"id": "read", "type": "tool", "label": _t(lang, "wf_tpl_soc_read"),
         "params": {"tool": "social", "args": {"action": "compare", "platform": "youtube", "accounts": "@YouTubeCreators, @Google", "limit": 12, "save": "social/{{trigger.date}}.csv"}}, "timeout": 900},
        {"id": "write", "type": "ai", "label": _t(lang, "wf_tpl_write_the_report"), "params": {"need": "analysis", "prompt": _t(lang, "wf_tpl_soc_watch_p")}},
        {"id": "doc", "type": "tool", "label": "PDF", "params": {"tool": "make_doc", "args": {
            "type": "pdf", "path": "reports/social-{{trigger.date}}.pdf", "content": "{{write.output}}", "theme": "corporate"}}},
        {"id": "done", "type": "notify", "label": _t(lang, "wf_tpl_notify"), "params": {"title": _t(lang, "wf_tpl_soc_watch_n"), "text": "{{doc.file}}"}},
    ])
    return {"name": _t(lang, "wf_tpl_soc_watch"), "description": _t(lang, "wf_tpl_soc_watch_d"), "nodes": nodes, "edges": edges}


def daily_post(lang: str) -> dict:
    """The post is written every day; before it goes out the approval card asks (unless the automation has full access)."""
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "wf_tpl_every_day_09_00"), "params": {"kind": "daily", "time": "09:00", "days": [0, 1, 2, 3, 4, 5, 6]}},
        {"id": "news", "type": "tool", "label": _t(lang, "wf_tpl_research"), "params": {"tool": "web_search", "args": {"query": _t(lang, "wf_tpl_technology_news_today_trigger_date")}}},
        {"id": "write", "type": "ai", "label": _t(lang, "wf_tpl_soc_post_w"), "params": {"json": True, "need": "writing", "prompt": _t(lang, "wf_tpl_soc_post_p")}},
        {"id": "publish", "type": "tool", "label": _t(lang, "wf_tpl_soc_post_pub"), "params": {"tool": "social", "args": {"action": "publish", "platform": "x", "text": "{{write.json.text}}"}}, "timeout": 3600},
        {"id": "done", "type": "notify", "label": _t(lang, "wf_tpl_notify"), "params": {"title": _t(lang, "wf_tpl_soc_post_n"), "text": "{{write.json.text}}"}},
    ])
    return {"name": _t(lang, "wf_tpl_soc_post"), "description": _t(lang, "wf_tpl_soc_post_d"), "nodes": nodes, "edges": edges}


TEMPLATES = {"competitor_watch": competitor_watch, "daily_post": daily_post, "customer_autoreply": customer_autoreply, "message_assistant": message_assistant,
             "pc_status_by_message": pc_status_by_message, "daily_news_video": daily_news_video,
             "uptime_check": uptime_check, "weekly_report": weekly_report}


def listing(lang: str) -> list[dict]:
    out = []
    for tid, fn in TEMPLATES.items():
        wf = fn(lang)
        out.append({"id": tid, "name": wf["name"], "description": wf["description"], "types": [n["type"] for n in wf["nodes"]],
                    "steps": [n.get("label") or n["type"] for n in wf["nodes"]]})
    return out


def build(tid: str, lang: str) -> dict | None:
    fn = TEMPLATES.get(tid)
    return copy.deepcopy(fn(lang)) if fn else None
