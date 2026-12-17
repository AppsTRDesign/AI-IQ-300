"""Connectors (Settings > MCP > Connectors): ready services the user connects with one click.

Every remote entry was checked live (2026-12-17) by answering its MCP `initialize`:
  auth ""         the server answers without an account (public),
  auth "oauth"    it answers 401 and its authorization server lets apps register themselves (dynamic client
                  registration): the Sign in button opens the service's own page, nothing else to fill in,
  auth "header"   an API key / token as an HTTP header (the form opens with `hint` filled in),
  auth "env"      a local server that needs a key in its environment (`env` names it).
kind "google" / "microsoft" / "github" are the app's own Connections (Settings > Connections): one sign-in, then
each service is one click. Services that only accept apps registered by hand (Slack, Asana, Box, HubSpot) are
not listed: their sign-in cannot work from an app on the user's computer.

`domain` (or `icon`) gives the logo (fetched once and cached by /api/mcp-icon). `desc` is shown in the user's
language (English when there is no text for it).
"""

G = "https://www.gstatic.com/images/branding/product/2x/{}_2020q4_48dp.png"


def _d(en: str, tr: str) -> dict:
    return {"en": en, "tr": tr}


CATALOG: list[dict] = [
    # ------------------------------------------------------------------ Google (one Google sign-in)
    {"id": "gmail", "label": "Gmail", "vendor": "Google", "category": "google", "kind": "google", "icon": G.format("gmail"),
     "featured": True, "desc": _d("Read, search and draft emails in your Gmail.", "Gmail'de e-posta okuyun, arayın ve taslak yazın.")},
    {"id": "calendar", "label": "Google Calendar", "vendor": "Google", "category": "google", "kind": "google",
     "icon": G.format("calendar"), "featured": True,
     "desc": _d("Manage your schedule and coordinate meetings.", "Takviminizi yönetin, toplantıları planlayın.")},
    {"id": "drive", "label": "Google Drive", "vendor": "Google", "category": "google", "kind": "google", "icon": G.format("drive"),
     "featured": True, "desc": _d("Find, read and organise your Drive files.", "Drive dosyalarınızı bulun, okuyun ve düzenleyin.")},
    {"id": "docs", "label": "Google Docs", "vendor": "Google", "category": "google", "kind": "google", "icon": G.format("docs"),
     "desc": _d("Edit, comment on and summarise your documents.", "Belgelerinizi düzenleyin, yorumlayın ve özetleyin.")},
    {"id": "sheets", "label": "Google Sheets", "vendor": "Google", "category": "google", "kind": "google",
     "icon": G.format("sheets"), "desc": _d("Read, analyse and update your spreadsheets.", "Tablolarınızı okuyun, analiz edin ve güncelleyin.")},
    {"id": "slides", "label": "Google Slides", "vendor": "Google", "category": "google", "kind": "google",
     "icon": G.format("slides"), "desc": _d("Read, edit and add slides to your presentations.", "Sunularınızı okuyun, düzenleyin, slayt ekleyin.")},
    {"id": "chat", "label": "Google Chat", "vendor": "Google", "category": "google", "kind": "google", "icon": G.format("chat"),
     "desc": _d("Read spaces and send messages in Google Chat.", "Google Chat alanlarını okuyun, mesaj gönderin.")},
    {"id": "people", "label": "Google Contacts", "vendor": "Google", "category": "google", "kind": "google",
     "domain": "contacts.google.com", "desc": _d("Look up your contacts and directory.", "Kişilerinizde ve dizinde arama yapın.")},
    # ------------------------------------------------------------------ Microsoft / GitHub (Connections)
    {"id": "microsoft-365", "label": "Microsoft 365", "vendor": "Microsoft", "category": "work", "kind": "microsoft",
     "domain": "microsoft.com", "featured": True,
     "desc": _d("Outlook mail and calendar, OneDrive, Excel, OneNote, To Do.", "Outlook e-posta ve takvim, OneDrive, Excel, OneNote, To Do.")},
    {"id": "github", "label": "GitHub", "vendor": "GitHub", "category": "dev", "kind": "github", "icon": "https://github.githubassets.com/favicons/favicon.png",
     "featured": True, "desc": _d("Repositories, issues, pull requests and code.", "Depolar, issue'lar, pull request'ler ve kod.")},
    # ------------------------------------------------------------------ productivity (OAuth, one click)
    {"id": "notion", "label": "Notion", "vendor": "Notion", "category": "work", "auth": "oauth", "url": "https://mcp.notion.com/mcp",
     "domain": "notion.so", "featured": True,
     "desc": _d("Search, read and write your Notion pages and databases.", "Notion sayfa ve veritabanlarınızda arayın, okuyun, yazın.")},
    {"id": "atlassian", "label": "Atlassian", "vendor": "Atlassian", "category": "work", "auth": "oauth",
     "url": "https://mcp.atlassian.com/v1/mcp", "domain": "atlassian.com", "featured": True,
     "desc": _d("Search, read and update Jira and Confluence.", "Jira ve Confluence'ta arayın, okuyun, güncelleyin.")},
    {"id": "linear", "label": "Linear", "vendor": "Linear", "category": "work", "auth": "oauth", "url": "https://mcp.linear.app/mcp",
     "domain": "linear.app", "desc": _d("Issues, projects and cycles in Linear.", "Linear'da görevler, projeler ve döngüler.")},
    {"id": "monday", "label": "monday.com", "vendor": "monday.com", "category": "work", "auth": "oauth",
     "url": "https://mcp.monday.com/mcp", "domain": "monday.com",
     "desc": _d("Boards, items and updates in monday.com.", "monday.com panoları, öğeleri ve güncellemeleri.")},
    {"id": "clickup", "label": "ClickUp", "vendor": "ClickUp", "category": "work", "auth": "oauth", "url": "https://mcp.clickup.com/mcp",
     "domain": "clickup.com", "desc": _d("Tasks, docs and projects in ClickUp.", "ClickUp görevleri, belgeleri ve projeleri.")},
    {"id": "todoist", "label": "Todoist", "vendor": "Doist", "category": "work", "auth": "oauth", "url": "https://ai.todoist.net/mcp",
     "domain": "todoist.com", "desc": _d("Search, complete and manage your tasks.", "Görevlerinizi arayın, tamamlayın ve yönetin.")},
    {"id": "airtable", "label": "Airtable", "vendor": "Airtable", "category": "work", "auth": "oauth", "url": "https://mcp.airtable.com/mcp",
     "domain": "airtable.com", "desc": _d("Read and update your Airtable bases.", "Airtable tabanlarınızı okuyun ve güncelleyin.")},
    {"id": "dropbox", "label": "Dropbox", "vendor": "Dropbox", "category": "work", "auth": "oauth", "url": "https://mcp.dropbox.com/mcp",
     "domain": "dropbox.com", "desc": _d("Search, organise and act on your Dropbox files.", "Dropbox dosyalarınızda arayın ve düzenleyin.")},
    {"id": "miro", "label": "Miro", "vendor": "Miro", "category": "work", "auth": "oauth", "url": "https://mcp.miro.com/",
     "domain": "miro.com", "desc": _d("Read and create content on your Miro boards.", "Miro panolarınızı okuyun, içerik ekleyin.")},
    {"id": "granola", "label": "Granola", "vendor": "Granola", "category": "work", "auth": "oauth", "url": "https://mcp.granola.ai/mcp",
     "domain": "granola.ai", "desc": _d("Your meeting notes and transcripts.", "Toplantı notlarınız ve dökümleri.")},
    {"id": "zapier", "label": "Zapier", "vendor": "Zapier", "category": "work", "auth": "oauth", "url": "https://mcp.zapier.com/api/mcp/mcp",
     "domain": "zapier.com", "featured": True,
     "desc": _d("Run actions in 8,000+ apps through your Zapier account.", "Zapier hesabınızla 8.000+ uygulamada işlem yapın.")},
    {"id": "intercom", "label": "Intercom", "vendor": "Intercom", "category": "work", "auth": "oauth", "url": "https://mcp.intercom.com/mcp",
     "domain": "intercom.com", "desc": _d("Customer conversations and contacts.", "Müşteri konuşmaları ve kişiler.")},
    # ------------------------------------------------------------------ design & media
    {"id": "canva", "label": "Canva", "vendor": "Canva", "category": "design", "auth": "oauth", "url": "https://mcp.canva.com/mcp",
     "domain": "canva.com", "featured": True,
     "desc": _d("Search, create, autofill and export Canva designs.", "Canva tasarımlarını arayın, oluşturun ve dışa aktarın.")},
    {"id": "figma", "label": "Figma", "vendor": "Figma", "category": "design", "auth": "oauth", "url": "https://mcp.figma.com/mcp",
     "domain": "figma.com", "featured": True,
     "desc": _d("Design context, diagrams and better code from Figma.", "Figma'dan tasarım bağlamı, diyagram ve kod.")},
    {"id": "higgsfield", "label": "Higgsfield AI", "vendor": "Higgsfield", "category": "design", "auth": "oauth",
     "url": "https://mcp.higgsfield.ai/mcp", "domain": "higgsfield.ai",
     "desc": _d("Generate images and videos with Higgsfield.", "Higgsfield ile görsel ve video üretin.")},
    {"id": "cloudinary", "label": "Cloudinary", "vendor": "Cloudinary", "category": "design", "auth": "oauth",
     "url": "https://asset-management.mcp.cloudinary.com/sse", "domain": "cloudinary.com",
     "desc": _d("Upload, search and transform your media assets.", "Medya varlıklarınızı yükleyin, arayın, dönüştürün.")},
    {"id": "webflow", "label": "Webflow", "vendor": "Webflow", "category": "design", "auth": "oauth", "url": "https://mcp.webflow.com/mcp",
     "domain": "webflow.com", "desc": _d("Sites, pages and CMS collections in Webflow.", "Webflow siteleri, sayfaları ve CMS koleksiyonları.")},
    {"id": "wix", "label": "Wix", "vendor": "Wix", "category": "design", "auth": "oauth", "url": "https://mcp.wix.com/mcp",
     "domain": "wix.com", "desc": _d("Build and manage your Wix sites.", "Wix sitelerinizi kurun ve yönetin.")},
    {"id": "lovable", "label": "Lovable", "vendor": "Lovable", "category": "design", "auth": "oauth", "url": "https://mcp.lovable.dev/mcp",
     "domain": "lovable.dev", "desc": _d("Build, iterate and deploy Lovable apps.", "Lovable uygulamalarını oluşturun ve yayınlayın.")},
    {"id": "replicate", "label": "Replicate", "vendor": "Replicate", "category": "design", "auth": "oauth",
     "url": "https://mcp.replicate.com/mcp", "domain": "replicate.com",
     "desc": _d("Run open-source AI models on Replicate.", "Replicate'te açık kaynak yapay zekâ modelleri çalıştırın.")},
    {"id": "vidiq", "label": "vidIQ", "vendor": "vidIQ", "category": "design", "auth": "oauth", "url": "https://mcp.vidiq.com/mcp",
     "domain": "vidiq.com", "desc": _d("Research for YouTube, Instagram and TikTok.", "YouTube, Instagram ve TikTok için araştırma.")},
    {"id": "huggingface", "label": "Hugging Face", "vendor": "Hugging Face", "category": "design", "url": "https://huggingface.co/mcp",
     "domain": "huggingface.co",
     "desc": _d("Search models, datasets, Spaces and papers.", "Model, veri seti, Space ve makalelerde arama.")},
    # ------------------------------------------------------------------ development
    {"id": "supabase", "label": "Supabase", "vendor": "Supabase", "category": "dev", "auth": "oauth", "url": "https://mcp.supabase.com/mcp",
     "domain": "supabase.com", "featured": True,
     "desc": _d("Manage databases, authentication and storage.", "Veritabanı, kimlik doğrulama ve depolamayı yönetin.")},
    {"id": "vercel", "label": "Vercel", "vendor": "Vercel", "category": "dev", "auth": "oauth", "url": "https://mcp.vercel.com",
     "domain": "vercel.com", "desc": _d("Projects, deployments and logs on Vercel.", "Vercel projeleri, dağıtımları ve günlükleri.")},
    {"id": "netlify", "label": "Netlify", "vendor": "Netlify", "category": "dev", "auth": "oauth",
     "url": "https://netlify-mcp.netlify.app/mcp", "domain": "netlify.com",
     "desc": _d("Create, deploy and manage sites on Netlify.", "Netlify'da site oluşturun, yayınlayın, yönetin.")},
    {"id": "cloudflare", "label": "Cloudflare", "vendor": "Cloudflare", "category": "dev", "auth": "oauth",
     "url": "https://bindings.mcp.cloudflare.com/mcp", "domain": "cloudflare.com",
     "desc": _d("Workers, KV, R2 and D1 in your Cloudflare account.", "Cloudflare hesabınızda Workers, KV, R2 ve D1.")},
    {"id": "sentry", "label": "Sentry", "vendor": "Sentry", "category": "dev", "auth": "oauth", "url": "https://mcp.sentry.dev/mcp",
     "domain": "sentry.io", "desc": _d("Search, query and debug errors.", "Hataları arayın, sorgulayın ve ayıklayın.")},
    {"id": "gitlab", "label": "GitLab", "vendor": "GitLab", "category": "dev", "auth": "oauth", "url": "https://gitlab.com/api/v4/mcp",
     "domain": "gitlab.com", "desc": _d("Projects, issues and merge requests on GitLab.", "GitLab projeleri, issue'ları ve merge request'leri.")},
    {"id": "neon", "label": "Neon", "vendor": "Neon", "category": "dev", "auth": "oauth", "url": "https://mcp.neon.tech/mcp",
     "domain": "neon.tech", "desc": _d("Serverless Postgres projects and queries.", "Sunucusuz Postgres projeleri ve sorguları.")},
    {"id": "prisma", "label": "Prisma Postgres", "vendor": "Prisma", "category": "dev", "auth": "oauth", "url": "https://mcp.prisma.io/mcp",
     "domain": "prisma.io", "desc": _d("Create and manage Prisma Postgres databases.", "Prisma Postgres veritabanları oluşturun ve yönetin.")},
    {"id": "posthog", "label": "PostHog", "vendor": "PostHog", "category": "dev", "auth": "oauth", "url": "https://mcp.posthog.com/mcp",
     "domain": "posthog.com", "desc": _d("Product analytics, feature flags and errors.", "Ürün analitiği, özellik bayrakları ve hatalar.")},
    {"id": "datadog", "label": "Datadog", "vendor": "Datadog", "category": "dev", "auth": "oauth",
     "url": "https://mcp.datadoghq.com/api/unstable/mcp-server/mcp", "domain": "datadoghq.com",
     "desc": _d("Debug and resolve issues with Datadog telemetry.", "Datadog telemetrisiyle sorunları ayıklayın.")},
    {"id": "semgrep", "label": "Semgrep", "vendor": "Semgrep", "category": "dev", "auth": "oauth", "url": "https://mcp.semgrep.ai/mcp",
     "domain": "semgrep.dev", "desc": _d("Scan code for security issues.", "Kodu güvenlik sorunlarına karşı tarayın.")},
    {"id": "jam", "label": "Jam", "vendor": "Jam", "category": "dev", "auth": "oauth", "url": "https://mcp.jam.dev/mcp",
     "domain": "jam.dev", "desc": _d("Bug reports with console and network logs.", "Konsol ve ağ kayıtlı hata raporları.")},
    {"id": "render", "label": "Render", "vendor": "Render", "category": "dev", "auth": "header", "url": "https://mcp.render.com/mcp",
     "hint": "Authorization=Bearer <Render API key>", "domain": "render.com",
     "desc": _d("Services, deploys and logs on Render (API key).", "Render servisleri, dağıtımları ve günlükleri (API anahtarı).")},
    # ------------------------------------------------------------------ business, sales & finance
    {"id": "stripe", "label": "Stripe", "vendor": "Stripe", "category": "business", "auth": "oauth", "url": "https://mcp.stripe.com",
     "domain": "stripe.com", "featured": True,
     "desc": _d("Payments, customers and billing in Stripe.", "Stripe'ta ödemeler, müşteriler ve faturalama.")},
    {"id": "paypal", "label": "PayPal", "vendor": "PayPal", "category": "business", "auth": "oauth", "url": "https://mcp.paypal.com/mcp",
     "domain": "paypal.com", "desc": _d("Invoices, orders and transactions in PayPal.", "PayPal faturaları, siparişleri ve işlemleri.")},
    {"id": "square", "label": "Square", "vendor": "Square", "category": "business", "auth": "oauth", "url": "https://mcp.squareup.com/mcp",
     "domain": "squareup.com", "desc": _d("Payments, catalog and orders in Square.", "Square ödemeleri, kataloğu ve siparişleri.")},
    {"id": "apollo", "label": "Apollo.io", "vendor": "Apollo", "category": "business", "auth": "oauth", "url": "https://mcp.apollo.io/mcp",
     "domain": "apollo.io", "desc": _d("Find leads and enrich contacts.", "Potansiyel müşteri bulun, kişileri zenginleştirin.")},
    {"id": "attio", "label": "Attio", "vendor": "Attio", "category": "business", "auth": "oauth", "url": "https://mcp.attio.com/mcp",
     "domain": "attio.com", "desc": _d("Records, lists and notes in your Attio CRM.", "Attio CRM kayıtları, listeleri ve notları.")},
    {"id": "close", "label": "Close", "vendor": "Close", "category": "business", "auth": "oauth", "url": "https://mcp.close.com/mcp",
     "domain": "close.com", "desc": _d("Leads, calls and pipeline in Close CRM.", "Close CRM'de müşteri adayları ve satış hattı.")},
    {"id": "metricool", "label": "Metricool", "vendor": "Metricool", "category": "business", "auth": "oauth",
     "url": "https://ai.metricool.com/mcp", "domain": "metricool.com",
     "desc": _d("Schedule posts and analyse social media.", "Gönderi planlayın, sosyal medyayı analiz edin.")},
    {"id": "windsor", "label": "Windsor.ai", "vendor": "Windsor.ai", "category": "business", "auth": "oauth",
     "url": "https://mcp.windsor.ai", "domain": "windsor.ai",
     "desc": _d("Marketing data: Meta Ads, Google Ads, Analytics and more.", "Pazarlama verisi: Meta Ads, Google Ads, Analytics ve fazlası.")},
    {"id": "indeed", "label": "Indeed", "vendor": "Indeed", "category": "business", "auth": "oauth",
     "url": "https://mcp.indeed.com/claude/mcp", "domain": "indeed.com", "desc": _d("Search for jobs on Indeed.", "Indeed'de iş ilanı arayın.")},
    {"id": "strava", "label": "Strava", "vendor": "Strava", "category": "business", "auth": "oauth", "url": "https://mcp.strava.com/mcp",
     "domain": "strava.com", "desc": _d("Analyse and summarise your Strava activities.", "Strava etkinliklerinizi analiz edin ve özetleyin.")},
    # ------------------------------------------------------------------ docs, research & search (no account)
    {"id": "context7", "label": "Context7", "vendor": "Upstash", "category": "docs", "url": "https://mcp.context7.com/mcp",
     "domain": "context7.com", "featured": True,
     "desc": _d("Up-to-date library docs and code examples.", "Kütüphanelerin güncel belgeleri ve kod örnekleri.")},
    {"id": "deepwiki", "label": "DeepWiki", "vendor": "Cognition", "category": "docs", "url": "https://mcp.deepwiki.com/mcp",
     "domain": "deepwiki.com", "desc": _d("Ask questions about any GitHub repository.", "Herhangi bir GitHub deposu hakkında soru sorun.")},
    {"id": "microsoft-learn", "label": "Microsoft Learn", "vendor": "Microsoft", "category": "docs", "url": "https://learn.microsoft.com/api/mcp",
     "domain": "learn.microsoft.com", "desc": _d("Search trusted Microsoft, Azure and .NET docs.", "Microsoft, Azure ve .NET belgelerinde arama.")},
    {"id": "aws-knowledge", "label": "AWS Knowledge", "vendor": "Amazon Web Services", "category": "docs",
     "url": "https://knowledge-mcp.global.api.aws", "domain": "aws.amazon.com",
     "desc": _d("AWS documentation, guides and regional availability.", "AWS belgeleri, rehberleri ve bölge bilgisi.")},
    {"id": "cloudflare-docs", "label": "Cloudflare Docs", "vendor": "Cloudflare", "category": "docs",
     "url": "https://docs.mcp.cloudflare.com/mcp", "domain": "developers.cloudflare.com",
     "desc": _d("Search the Cloudflare documentation.", "Cloudflare belgelerinde arama.")},
    {"id": "gitmcp", "label": "GitMCP", "vendor": "GitMCP", "category": "docs", "url": "https://gitmcp.io/docs", "domain": "gitmcp.io",
     "desc": _d("Docs and code of any GitHub project.", "Herhangi bir GitHub projesinin belgeleri ve kodu.")},
    {"id": "exa", "label": "Exa", "vendor": "Exa", "category": "docs", "url": "https://mcp.exa.ai/mcp", "domain": "exa.ai",
     "desc": _d("Web search, code search and page reading.", "Web araması, kod araması ve sayfa okuma.")},
    {"id": "pubmed", "label": "PubMed", "vendor": "NCBI", "category": "docs", "url": "https://pubmed.mcp.claude.com/mcp",
     "domain": "pubmed.ncbi.nlm.nih.gov", "desc": _d("Search biomedical literature.", "Biyomedikal literatürde arama.")},
    {"id": "consensus", "label": "Consensus", "vendor": "Consensus", "category": "docs", "auth": "oauth",
     "url": "https://mcp.consensus.app/mcp", "domain": "consensus.app",
     "desc": _d("Explore scientific research and findings.", "Bilimsel araştırmaları ve bulguları keşfedin.")},
    {"id": "tavily", "label": "Tavily", "vendor": "Tavily", "category": "docs", "auth": "oauth", "url": "https://mcp.tavily.com/mcp",
     "domain": "tavily.com", "desc": _d("Real-time web search and extraction.", "Gerçek zamanlı web araması ve içerik çıkarma.")},
    # ------------------------------------------------------------------ on this computer (stdio)
    {"id": "playwright", "label": "Playwright", "vendor": "Microsoft", "category": "local", "transport": "stdio", "command": "npx",
     "args": "-y @playwright/mcp@latest", "domain": "playwright.dev",
     "desc": _d("Drive a browser: click, fill forms, take screenshots.", "Tarayıcıyı kullanır: tıklama, form, ekran görüntüsü.")},
    {"id": "chrome-devtools", "label": "Chrome DevTools", "vendor": "Google", "category": "local", "transport": "stdio",
     "command": "npx", "args": "-y chrome-devtools-mcp@latest", "domain": "developer.chrome.com",
     "desc": _d("Debug pages: console, network, performance.", "Sayfa hata ayıklama: konsol, ağ, performans.")},
    {"id": "git", "label": "Git", "vendor": "MCP", "category": "local", "transport": "stdio", "command": "uvx", "args": "mcp-server-git",
     "domain": "git-scm.com", "desc": _d("Log, diff and commit in local git repositories.", "Yerel git depolarında log, diff, commit.")},
    {"id": "fetch", "label": "Fetch", "vendor": "MCP", "category": "local", "transport": "stdio", "command": "uvx",
     "args": "mcp-server-fetch", "domain": "modelcontextprotocol.io",
     "desc": _d("Read web pages as Markdown.", "Web sayfalarını Markdown olarak okur.")},
    {"id": "time", "label": "Time", "vendor": "MCP", "category": "local", "transport": "stdio", "command": "uvx", "args": "mcp-server-time",
     "domain": "modelcontextprotocol.io", "desc": _d("Time and time-zone conversions.", "Saat ve saat dilimi dönüşümleri.")},
    {"id": "memory", "label": "Memory", "vendor": "MCP", "category": "local", "transport": "stdio", "command": "npx",
     "args": "-y @modelcontextprotocol/server-memory", "domain": "modelcontextprotocol.io",
     "desc": _d("A lasting knowledge-graph memory.", "Kalıcı bilgi grafiği hafızası.")},
    {"id": "sequential-thinking", "label": "Sequential Thinking", "vendor": "MCP", "category": "local", "transport": "stdio",
     "command": "npx", "args": "-y @modelcontextprotocol/server-sequential-thinking", "domain": "modelcontextprotocol.io",
     "desc": _d("Think hard problems through step by step.", "Zor sorunları adım adım düşünme aracı.")},
    {"id": "elevenlabs", "label": "ElevenLabs", "vendor": "ElevenLabs", "category": "local", "transport": "stdio", "command": "uvx",
     "args": "elevenlabs-mcp", "auth": "env", "env": ["ELEVENLABS_API_KEY"], "domain": "elevenlabs.io",
     "desc": _d("Text to speech, voices and sound effects (API key).", "Metinden sese, sesler ve ses efektleri (API anahtarı).")},
    # "test": a protocol demo server (echo, add, sample data)
    {"id": "everything", "label": "Everything (test)", "vendor": "MCP", "category": "local", "transport": "stdio", "command": "npx",
     "args": "-y @modelcontextprotocol/server-everything", "domain": "modelcontextprotocol.io", "test": True,
     "desc": _d("MCP test server: checks that npx and Node.js work.", "MCP test sunucusu: npx ve Node.js'in çalıştığını doğrular.")},
]

CATEGORIES = ["google", "work", "design", "dev", "business", "docs", "local"]


def entry(cid: str) -> dict | None:
    return next((x for x in CATALOG if x["id"] == cid), None)


def catalog() -> dict:
    out = []
    for x in CATALOG:
        kind = x.get("kind") or "mcp"
        out.append({"auth": "", "url": "", "command": "", "args": "", "hint": "", "env": [], "domain": "", "icon": "",
                    "transport": "stdio" if x.get("command") else "http", **x, "kind": kind,
                    "icon_url": f"/api/mcp-icon?key={x['id']}"})
    return {"categories": CATEGORIES, "servers": out}
