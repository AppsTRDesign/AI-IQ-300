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


def _t(lang: str, tr: str, en: str) -> str:
    return tr if lang == "tr" else en


def daily_news_video(lang: str) -> dict:
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "Her gün 09:00", "Every day 09:00"),
         "params": {"kind": "daily", "time": "09:00", "days": [0, 1, 2, 3, 4, 5, 6]}},
        {"id": "news", "type": "tool", "label": _t(lang, "Günün haberleri", "Today's news"),
         "params": {"tool": "web_search", "args": {"query": _t(lang, "bugünün teknoloji haberleri {{trigger.date}}",
                                                                 "technology news today {{trigger.date}}")}}},
        {"id": "script", "type": "ai", "label": _t(lang, "Haber metni", "News script"),
         "params": {"json": True, "need": "writing", "prompt": _t(
             lang,
             "Aşağıdaki arama sonuçlarından 3 önemli haberi seç. Her biri için kısa bir başlık, bir cümlelik ekran "
             "yazısı ve 2 cümlelik seslendirme metni yaz; bir de resim üretimi için İngilizce bir görsel tarifi ver. "
             "Şu JSON biçiminde cevap ver: {\"title\": \"...\", \"items\": [{\"caption\": \"...\", \"say\": \"...\", "
             "\"image\": \"...\"}], \"narration\": \"tüm seslendirme tek metin\"}\n\n{{news.output}}",
             "Pick the 3 most important stories from these search results. For each write a short headline, a one-"
             "sentence on-screen caption and a 2-sentence voice-over, plus an English picture description for image "
             "generation. Answer as JSON: {\"title\": \"...\", \"items\": [{\"caption\": \"...\", \"say\": \"...\", "
             "\"image\": \"...\"}], \"narration\": \"the whole voice-over as one text\"}\n\n{{news.output}}")}},
        {"id": "img1", "type": "tool", "label": _t(lang, "Resim 1", "Image 1"),
         "params": {"tool": "generate_image", "args": {"prompt": "{{script.json.items.0.image}}", "path": "images/1.png",
                                                       "width": 1280, "height": 720}}},
        {"id": "img2", "type": "tool", "label": _t(lang, "Resim 2", "Image 2"),
         "params": {"tool": "generate_image", "args": {"prompt": "{{script.json.items.1.image}}", "path": "images/2.png",
                                                       "width": 1280, "height": 720}}},
        {"id": "img3", "type": "tool", "label": _t(lang, "Resim 3", "Image 3"),
         "params": {"tool": "generate_image", "args": {"prompt": "{{script.json.items.2.image}}", "path": "images/3.png",
                                                       "width": 1280, "height": 720}}},
        {"id": "voice", "type": "tool", "label": _t(lang, "Seslendirme", "Voice-over"),
         "params": {"tool": "text_to_speech", "args": {"text": "{{script.json.narration}}", "path": "audio/voice.mp3",
                                                       "language": lang, "studio": "video"}}},
        {"id": "video", "type": "tool", "label": _t(lang, "Video", "Video"),
         "params": {"tool": "edit_video", "args": {"timeline": (
             '{"photos": ["images/1.png", "images/2.png", "images/3.png"], "title": "{{script.json.title}}", '
             '"captions": ["{{script.json.items.0.caption}}", "{{script.json.items.1.caption}}", '
             '"{{script.json.items.2.caption}}"], "narration": "audio/voice.mp3", "music": "corporate", '
             '"subtitles": true, "output": "videos/news-{{trigger.date}}.mp4"}')}},
         "timeout": 1800},
        {"id": "done", "type": "notify", "label": _t(lang, "Telefona bildir", "Notify the phone"),
         "params": {"title": _t(lang, "Günün haber videosu hazır", "Today's news video is ready"),
                    "text": "{{script.json.title}} · {{video.file}}"}},
    ])
    return {"name": _t(lang, "Günlük haber videosu", "Daily news video"),
            "description": _t(lang, "Her sabah haberleri arar, metni yazar, resimleri ve sesi üretir, videoyu kurgular "
                                    "ve bildirim gönderir.",
                              "Every morning: searches the news, writes the script, makes the images and the voice-over, "
                              "edits the video and sends a notification."),
            "nodes": nodes, "edges": edges}


def uptime_check(lang: str) -> dict:
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "30 dakikada bir", "Every 30 minutes"),
         "params": {"kind": "interval", "minutes": 30}},
        {"id": "page", "type": "tool", "label": _t(lang, "Siteyi aç", "Open the site"), "retry": 1,
         "params": {"tool": "fetch_url", "args": {"url": "https://example.com"}}},
        {"id": "check", "type": "condition", "label": _t(lang, "Hata var mı?", "Any error?"),
         "params": {"left": "{{page.output}}", "op": "regex",
                    "right": r"(?i)\b(error|hata|50[0-4]|not found|unavailable|timed out|refused)\b"}},
        {"id": "alert", "type": "notify", "label": _t(lang, "Uyar", "Alert"), "after": ["check:true"],
         "params": {"title": _t(lang, "Site sorunlu", "The site has a problem"), "text": "{{page.output}}"}},
    ])
    return {"name": _t(lang, "Site erişim kontrolü", "Site uptime check"),
            "description": _t(lang, "Siteyi yarım saatte bir açar; hata görürse bildirim gönderir. Adresi 'Siteyi aç' "
                                    "adımında değiştirin.",
                              "Opens the site every half hour and sends a notification on an error. Change the address in "
                              "the 'Open the site' step."),
            "nodes": nodes, "edges": edges}


def weekly_report(lang: str) -> dict:
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "Pazartesi 09:00", "Monday 09:00"),
         "params": {"kind": "cron", "cron": "0 9 * * 1"}},
        {"id": "research", "type": "tool", "label": _t(lang, "Araştır", "Research"),
         "params": {"tool": "research", "args": {"query": _t(lang, "bu haftanın yapay zekâ gelişmeleri",
                                                               "this week's AI developments")}}},
        {"id": "write", "type": "ai", "label": _t(lang, "Raporu yaz", "Write the report"),
         "params": {"need": "writing", "prompt": _t(
             lang, "Bu kaynaklardan başlıklı, maddeli, kaynak bağlantılı haftalık bir Markdown raporu yaz:\n\n"
                   "{{research.output}}",
             "Write a weekly Markdown report with headings, bullet points and source links from these sources:\n\n"
             "{{research.output}}")}},
        {"id": "doc", "type": "tool", "label": "Word", "params": {"tool": "make_doc", "args": {
            "type": "docx", "path": "reports/report-{{trigger.date}}.docx", "content": "{{write.output}}",
            "theme": "corporate"}}},
        {"id": "drive", "type": "tool", "label": "Google Drive", "params": {"tool": "google", "args": {
            "method": "POST", "url": "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart",
            "file": "reports/report-{{trigger.date}}.docx"}}},
        {"id": "done", "type": "notify", "label": _t(lang, "Bildir", "Notify"),
         "params": {"title": _t(lang, "Haftalık rapor Drive'da", "The weekly report is on Drive"),
                    "text": "{{doc.file}}"}},
    ])
    return {"name": _t(lang, "Drive'a haftalık rapor", "Weekly report to Drive"),
            "description": _t(lang, "Her pazartesi araştırır, raporu yazar, Word belgesi yapar ve Google Drive'a yükler "
                                    "(Bağlantılar'da Google hesabı gerekir).",
                              "Every Monday: researches, writes the report, makes a Word file and uploads it to Google "
                              "Drive (needs a Google account in Connections)."),
            "nodes": nodes, "edges": edges}


TEMPLATES = {"daily_news_video": daily_news_video, "uptime_check": uptime_check, "weekly_report": weekly_report}


def listing(lang: str) -> list[dict]:
    out = []
    for tid, fn in TEMPLATES.items():
        wf = fn(lang)
        out.append({"id": tid, "name": wf["name"], "description": wf["description"],
                    "steps": [n.get("label") or n["type"] for n in wf["nodes"]]})
    return out


def build(tid: str, lang: str) -> dict | None:
    fn = TEMPLATES.get(tid)
    return copy.deepcopy(fn(lang)) if fn else None
