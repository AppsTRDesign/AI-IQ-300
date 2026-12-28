---
name: seo
area: web
short: found in Google and AI answers: audit, keywords, schema, sitemap, local
with: web-design=the page itself has to change;marketing=the words that sell;site-test=broken functions
title: Search and AI visibility
title_tr: Arama motoru ve yapay zekâ görünürlüğü
title_en: Search and AI visibility
description: Measures and mends a site for search and AI answers: full audit, the words people really type, titles and descriptions, structured data, sitemap, language tags, local business, speed.
description_tr: Bir siteyi arama ve yapay zekâ yanıtları için ölçer ve düzeltir: tam denetim, gerçek arama kelimeleri, başlık ve açıklama, yapısal veri, site haritası, çok dilli etiketler, yerel işletme, hız.
description_en: Measures and mends a site for search and AI answers: full audit, the words people really type, titles and descriptions, structured data, sitemap, language tags, local business, speed.
title_de: Sichtbarkeit in Suche und KI
description_de: Misst und verbessert eine Website für Suche und KI-Antworten: vollständige Prüfung, echte Suchwörter, Titel und Beschreibungen, strukturierte Daten, Sitemap, Sprach-Tags, lokale Betriebe, Tempo.
title_fr: Visibilité dans la recherche et l'IA
description_fr: Mesure et corrige un site pour la recherche et les réponses d'IA : audit complet, mots réellement tapés, titres et descriptions, données structurées, plan de site, balises de langue, commerce local, vitesse.
title_pt: Visibilidade na pesquisa e na IA
description_pt: Mede e corrige um site para a pesquisa e as respostas de IA: auditoria completa, palavras realmente escritas, títulos e descrições, dados estruturados, mapa do site, etiquetas de idioma, negócio local, velocidade.
title_ar: الظهور في البحث والذكاء الاصطناعي
description_ar: يقيس الموقع ويصلحه لمحركات البحث وإجابات الذكاء الاصطناعي: فحص كامل، كلمات البحث الحقيقية، العناوين والأوصاف، البيانات المنظمة، خريطة الموقع، وسوم اللغات، النشاط المحلي، والسرعة.
title_ja: 検索と AI での見つけやすさ
description_ja: 検索と AI の回答向けにサイトを測定して直します：全体監査、実際に入力される検索語、タイトルと説明文、構造化データ、サイトマップ、言語タグ、地域の店舗、速度。
title_zh: 搜索与 AI 可见度
description_zh: 为搜索和 AI 回答测量并改进网站：全面审查、真实搜索词、标题与描述、结构化数据、网站地图、多语言标签、本地商家、速度。
---
Goal: the right people find the page, in search and in AI answers. Every finding comes from a tool's output or the page itself; a figure nobody measured is not written down.

## 0. Order of work
1. A site that exists: `seo/audit <address or folder>` first. It lists what is wrong by weight with the page and the fix. A new site: `seo/keywords` first, then one page per group of searches.
2. Put right what blocks being found (noindex, robots.txt, wrong canonical, 404, redirect chains) before any wording.
3. Then titles and descriptions, headings, inner links, structured data, speed. In the project's files, not as a list for the user, when the files are here.
4. Run the audit again and say what changed: before and after, in figures.
Never promise a place in the results or a date. Changes show after days to weeks; say how to see it (Search Console: Pages, Performance).

## Technical
- One address per page: https, one host, lower case, canonical to itself; the other forms answer 301 in one step.
- `seo/sitemap <folder> --base https://domain` writes sitemap.xml and robots.txt from the pages that are there. Only pages that answer 200 and may be indexed.
- robots.txt stops reading, not showing: a page that must stay out gets `noindex` and stays readable. Private pages need a sign-in, not robots.txt.
- What a page says must be in the HTML the server sends. Text that only a script brings is late or missing for most AI readers: `seo/ai_ready` shows it.
- `seo/speed <url> --phone`: LCP under 2.5 s, INP under 200 ms, CLS under 0.1. First picture with width, height, `fetchpriority="high"`, never lazy; the rest lazy.
- Moving a site: a table old address -> new address for every page with visits or links, 301 each, old sitemap left up for some weeks, `seo/crawl` before and after.

## Words and pages
- `seo/keywords "subject" --lang tr --deep` gives what people type, grouped. One group = one page; two pages for the same group fight each other: join them.
- Look at what stands on the first page for the search (`web_search`): a list, a shop, a guide, a map. The page has to be that kind.
- Title: the search word near the front, what is special, the name; measured with `seo/meta check`. Description: a reason to click, true to the page. Each page its own.
- One h1. The answer stands in the first two sentences under a heading, the detail after it. Facts only this business has: prices, times, measures, own pictures, names of who wrote it.
- Text for its own sake, swapped city names, hidden words, bought links: not done, and said why when asked.
- Inner links with words that say where they lead; every important page at most three clicks from the start.

## Structured data
`seo/schema kinds`, `seo/schema make <kind> ... --into page.html`, `seo/schema check`. Only what is visible on the page: no invented stars, no reviews the business wrote about itself. Shop: Product with price and stock. Place: the exact kind (Restaurant, Dentist), address, hours, `geo`. Article: author and dates.

## A business with a place
- Name, address and phone written exactly the same on the site, the map entry and directories. Hours true, holidays too.
- Google Business Profile is the user's own account: write the category, description, services and answers for them; they put them in, or you do it in their signed-in browser when they ask.
- A page per place or service only when it has something of its own to say. Reviews: ask every customer the same way, answer all, never buy or filter.

## AI answers
`seo/ai_ready <address>`: whether their readers may come, whether the text is there without scripts, whether passages can be quoted alone. Then: a clear sentence "X is ..." near the top, figures with source and date, tables for comparisons, who is behind the site. Whether an assistant names the brand is only known by asking it: say so instead of a score.

## Several languages
Each language its own address and a full translation (titles too). `seo/hreflang tags tr=... en=...` writes the tags, `seo/hreflang check` proves they answer each other. No sending away by IP address.

## Report
What was measured (address, date, pages), the three things that matter most, what was put right, what the user must do (accounts, texts, photos), what to look at in four weeks. Short; the full list as a file.
