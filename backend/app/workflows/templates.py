"""Ready-made workflows. Texts follow the app's language (Turkish or English); each one runs as it is once the
services it uses are set up (a model, and for the video one ffmpeg and a voice)."""
from __future__ import annotations

import copy
import re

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
    """Turkish and English are written here; every other app language takes its text from languages/<code>.json
    (wf_tpl_<slug of the English text>), English when it has none - a model's prompt stays English and the AI step
    answers in the app's language anyway (engine._ai)."""
    if lang == "tr":
        return tr
    if lang == "en":
        return en
    from ..agents.checks import ui_text
    return ui_text(lang, tpl_key(en), en)


def tpl_key(en: str) -> str:
    return "wf_tpl_" + re.sub(r"[^a-z0-9]+", "_", en.lower()).strip("_")[:48]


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
         "params": {"kind": "daily", "time": "09:00", "days": [1]}},
        {"id": "research", "type": "tool", "label": _t(lang, "Araştır", "Research"),
         "params": {"tool": "research", "args": {"query": _t(
             lang, "yapay zekâ haberleri {{trigger.month}}\nyeni yapay zekâ modeli duyurusu {{trigger.month}}\n"
                   "yapay zekâ şirketleri yatırım ve düzenleme haberleri {{trigger.month}}",
             "artificial intelligence news {{trigger.month}}\nnew AI model release {{trigger.month}}\n"
             "AI companies funding and regulation news {{trigger.month}}")}}},
        {"id": "write", "type": "ai", "label": _t(lang, "Raporu yaz", "Write the report"),
         "params": {"need": "writing", "prompt": _t(
             lang, "Bugün {{trigger.date}}. Bu kaynaklardan son bir haftanın gelişmelerini anlatan başlıklı, maddeli, kaynak "
                   "bağlantılı bir Markdown raporu yaz. Konuyla ilgisi olmayan ya da eski kaynakları kullanma:\n\n{{research.output}}",
             "Today is {{trigger.date}}. Write a Markdown report with headings, bullet points and source links on the last week's "
             "developments from these sources. Leave out sources that are old or off the topic:\n\n{{research.output}}")}},
        {"id": "doc", "type": "tool", "label": "Word", "params": {"tool": "make_doc", "args": {
            "type": "docx", "path": "reports/report-{{trigger.date}}.docx", "content": "{{write.output}}",
            "theme": "corporate"}}},
        {"id": "drive", "type": "gdrive", "label": "Google Drive", "params": {"file": "{{doc.file}}"}},
        {"id": "done", "type": "notify", "label": _t(lang, "Bildir", "Notify"),
         "params": {"title": _t(lang, "Haftalık rapor Drive'da", "The weekly report is on Drive"),
                    "text": "{{drive.link}}"}},
    ])
    return {"name": _t(lang, "Drive'a haftalık rapor", "Weekly report to Drive"),
            "description": _t(lang, "Her pazartesi araştırır, raporu yazar, Word belgesi yapar ve Google Drive'a yükler "
                                    "(Bağlantılar'da Google hesabı gerekir).",
                              "Every Monday: researches, writes the report, makes a Word file and uploads it to Google "
                              "Drive (needs a Google account in Connections)."),
            "nodes": nodes, "edges": edges}


def customer_autoreply(lang: str) -> dict:
    """A message from a customer (Telegram by default; WhatsApp, SMS, Discord or a web hook in the trigger) gets an
    answer written from the business's own information; what needs a person is passed on to the owner."""
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "Müşteri mesajı", "Customer message"),
         "params": {"kind": "message", "channel": "telegram", "allow": "", "match": "",
                    "sample": _t(lang, "Merhaba, siparişim ne zaman gelir?", "Hi, when will my order arrive?")}},
        {"id": "answer", "type": "ai", "label": _t(lang, "Yanıtı yaz", "Write the answer"),
         "params": {"json": True, "need": "writing", "prompt": _t(
             lang,
             "Bir işletme adına müşteri mesajlarını yanıtlıyorsun. İşletme bilgileri (bunu kendi bilgilerinle "
             "değiştir):\n- Ad: Örnek Mağaza\n- Çalışma saatleri: Hafta içi 09:00-18:00\n- Kargo: siparişler 1-3 iş "
             "gününde kargoda, ücretsiz kargo 500 TL üzeri\n- İade: 14 gün içinde, faturayla\n- İletişim: "
             "destek@ornek.com\n\nKurallar: kibar ve kısa yaz (en çok 3 cümle); yalnızca bu bilgilerden yanıtla; "
             "şikâyet, iade talebi, sipariş numarası sorgusu ya da bilgilerde olmayan bir şeyse bir yetkilinin kısa "
             "sürede döneceğini söyle. Şu JSON biçiminde yanıt ver: {\"reply\": \"müşteriye gidecek yanıt\", "
             "\"needs_human\": true ya da false}\n\nMüşteri ({{trigger.name}}): {{trigger.text}}",
             "You answer customer messages for a business. Business information (replace it with your own):\n"
             "- Name: Example Store\n- Opening hours: weekdays 09:00-18:00\n- Shipping: orders ship in 1-3 working "
             "days, free shipping over 50 USD\n- Returns: within 14 days, with the receipt\n- Contact: "
             "support@example.com\n\nRules: be polite and short (at most 3 sentences); answer only from this "
             "information; for a complaint, a refund, an order number lookup or anything not in the information, say "
             "a colleague will get back soon. Answer as JSON: {\"reply\": \"the answer to the customer\", "
             "\"needs_human\": true or false}\n\nCustomer ({{trigger.name}}): {{trigger.text}}")}},
        {"id": "send", "type": "reply", "label": _t(lang, "Müşteriye yanıtla", "Reply to the customer"),
         "params": {"text": "{{answer.json.reply}}"}},
        {"id": "human", "type": "condition", "label": _t(lang, "Yetkili gerekli mi?", "Needs a person?"),
         "params": {"left": "{{answer.json.needs_human}}", "op": "equals", "right": "true"}},
        {"id": "alert", "type": "notify", "label": _t(lang, "Sahibine haber ver", "Tell the owner"),
         "after": ["human:true"],
         "params": {"title": _t(lang, "Bir müşteri yetkili bekliyor", "A customer is waiting for a person"),
                    "text": "{{trigger.name}} ({{trigger.channel}}): {{trigger.text}}"}},
    ])
    return {"name": _t(lang, "Müşteriye otomatik yanıt", "Customer auto-reply"),
            "description": _t(lang, "Telegram, WhatsApp, SMS ya da Discord'dan gelen müşteri mesajını işletme "
                                    "bilgilerinize göre yanıtlar; yetkili gerekenleri size bildirir. 'Yanıtı yaz' "
                                    "adımındaki bilgileri kendi işletmenizle değiştirin.",
                              "Answers customer messages from Telegram, WhatsApp, SMS or Discord from your business "
                              "information and tells you when a person is needed. Replace the information in the "
                              "'Write the answer' step with your own."),
            "nodes": nodes, "edges": edges}


def message_assistant(lang: str) -> dict:
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "Telegram mesajı", "Telegram message"),
         "params": {"kind": "message", "channel": "telegram", "allow": "", "match": "",
                    "sample": _t(lang, "Yarın İstanbul'da hava nasıl olacak?", "What will the weather be like tomorrow?")}},
        {"id": "search", "type": "tool", "label": _t(lang, "Web'de ara", "Search the web"),
         "params": {"tool": "web_search", "args": {"query": "{{trigger.text}}"}}},
        {"id": "answer", "type": "ai", "label": _t(lang, "Yanıtla", "Answer"),
         "params": {"need": "writing", "prompt": _t(
             lang, "Bu mesajı arama sonuçlarına dayanarak kısa ve yardımsever biçimde yanıtla (en çok 6 cümle, "
                   "gerekiyorsa bir kaynak bağlantısı ver).\n\nMesaj ({{trigger.name}}): {{trigger.text}}\n\n"
                   "Arama sonuçları:\n{{search.output}}",
             "Answer this message briefly and helpfully from the search results (at most 6 sentences, one source link "
             "when it helps).\n\nMessage ({{trigger.name}}): {{trigger.text}}\n\nSearch results:\n{{search.output}}")}},
        {"id": "send", "type": "reply", "label": _t(lang, "Gönder", "Send"), "params": {"text": "{{answer.output}}"}},
    ])
    return {"name": _t(lang, "Telegram asistanı", "Telegram assistant"),
            "description": _t(lang, "Telegram botunuza yazılan soruyu web'de araştırıp yanıtlar. Botu yalnızca siz "
                                    "kullanacaksanız tetikleyicideki 'İzin verilenler'e kendi sohbet kimliğinizi yazın.",
                              "Researches and answers questions sent to your Telegram bot. If only you will use the "
                              "bot, put your own chat id in the trigger's 'Allowed senders'."),
            "nodes": nodes, "edges": edges}


def pc_status_by_message(lang: str) -> dict:
    nodes, edges = _chain([
        {"id": "trigger", "type": "trigger", "label": _t(lang, "'durum' mesajı", "'status' message"),
         "params": {"kind": "message", "channel": "telegram", "allow": "", "match": _t(lang, "durum,status", "status"),
                    "sample": _t(lang, "durum", "status")}},
        {"id": "info", "type": "tool", "label": _t(lang, "Bilgisayarı oku", "Read the computer"),
         "params": {"tool": "system_info", "args": {}}},
        {"id": "summary", "type": "ai", "label": _t(lang, "Özetle", "Summarize"),
         "params": {"need": "writing", "prompt": _t(
             lang, "Bu sistem bilgisinden telefonda okunacak 5 satırlık bir durum özeti yaz: işlemci, bellek, disk "
                   "doluluğu, çalışma süresi ve dikkat edilmesi gereken bir şey varsa o.\n\n{{info.output}}",
             "Write a 5-line status summary to read on a phone from this system information: CPU, memory, disk use, "
             "uptime and anything that needs attention.\n\n{{info.output}}")}},
        {"id": "send", "type": "reply", "label": _t(lang, "Gönder", "Send"), "params": {"text": "{{summary.output}}"}},
    ])
    return {"name": _t(lang, "Mesajla bilgisayar durumu", "Computer status by message"),
            "description": _t(lang, "Telegram'dan 'durum' yazınca bilgisayarın işlemci, bellek ve disk durumunu "
                                    "yanıtlar. Tetikleyicideki 'İzin verilenler'e kendi sohbet kimliğinizi yazın ki "
                                    "başkası soramasın.",
                              "Answers 'status' on Telegram with the computer's CPU, memory and disk state. Put your "
                              "own chat id in the trigger's 'Allowed senders' so nobody else can ask."),
            "nodes": nodes, "edges": edges}


TEMPLATES = {"customer_autoreply": customer_autoreply, "message_assistant": message_assistant,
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
