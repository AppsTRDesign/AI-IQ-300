---
name: compare
area: research
short: products or services side by side, or a catalog
with: docs=the result as a file;place-research=it is about places
title: Product comparison and catalog
title_tr: Ürün karşılaştırma ve katalog
title_en: Product comparison and catalog
description: Compares products or services with a table, sources and a clear recommendation, or builds a catalog of them as a document, spreadsheet or web page.
description_tr: Ürünleri ya da hizmetleri tablo, kaynak ve net bir öneriyle karşılaştırır veya onlardan belge, tablo ya da web sayfası olarak katalog hazırlar.
description_en: Compares products or services with a table, sources and a clear recommendation, or builds a catalog of them as a document, spreadsheet or web page.
tools: research, web_search, fetch_url, web_screenshot, read_file, list_dir, make_doc, write_file, browser_navigate, todo
aliases: catalog
title_de: Produktvergleich und Katalog
description_de: Vergleicht Produkte oder Dienste mit Tabelle, Quellen und klarer Empfehlung oder erstellt daraus einen Katalog als Dokument, Tabelle oder Webseite.
title_fr: Comparaison et catalogue de produits
description_fr: Compare des produits ou services avec un tableau, des sources et une recommandation claire, ou en fait un catalogue : document, tableur ou page web.
title_pt: Comparação e catálogo de produtos
description_pt: Compara produtos ou serviços com tabela, fontes e uma recomendação clara, ou cria um catálogo em documento, folha de cálculo ou página web.
title_ar: مقارنة المنتجات والكتالوج
description_ar: يقارن المنتجات أو الخدمات بجدول ومصادر وتوصية واضحة، أو يبني كتالوجًا كمستند أو جدول أو صفحة ويب.
title_ja: 製品比較とカタログ
description_ja: 製品やサービスを表・出典・明確なおすすめで比較、または文書・表計算・ウェブページのカタログにまとめます。
title_zh: 产品比较与目录
description_zh: 用表格、来源和明确建议比较产品或服务，或制作成文档、表格或网页目录。
---
Facts first, then a clear verdict.

## Rules
- Prices with currency, date and region. What is not found stays "unknown": never a guessed price, spec or rating. The "[Structured data]" block of `fetch_url` on a product page has exact names, prices and ratings: prefer it. Maker's pages and serious tests before shops, shops before blogs.
- The user's own list or file comes first (`read_file`). What the user did not say (need, budget, fields) you assume and say in one line.

## Comparison
1. The items named; for a kind of product the 3-5 most relevant current ones, with the reason.
2. 5-8 criteria that matter for this need (price, key specs, tests, warranty and support, what it works with, running costs). `research` per item, all in one reply.
3. Many criteria or a close race: `compare/table score items.csv --weights "price=3-,battery=2"` (3-: less is better) gives points, the winner and what would change it.
   A table (items as columns, criteria as rows, units in the cells), strengths and weaknesses in a line or two each, the verdict: best for the stated need, best value, and when another one wins. Sources. A file only when wanted: xlsx for the table alone, docx / pdf for the whole.

## Catalog
1. Which products, which fields (name, model, specs, price, stock, picture, link) and the form: xlsx (one row each), docx / pdf (cover, contents by group, a block per product) or a page.
2. Group by kind or series, the same units everywhere, sorted the way the user needs.
3. A web catalog: `compare/table catalog products.csv catalog/index.html`: cards, search, filters by group and price, sorting.
4. End with the sources and the day the data was collected.
