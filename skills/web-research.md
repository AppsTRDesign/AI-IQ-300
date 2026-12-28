---
name: web-research
area: research
short: a question answered from sources, short or as a report
with: docs=the report as Word or PDF;compare=choosing between products;place-research=places on a map
title: Web research and reports
title_tr: Web araştırması ve rapor
title_en: Web research and reports
description: Researches a question, a topic or given pages on the web: a short sourced answer, a summary, a report (Word, PDF, Markdown) or a section in an existing document.
description_tr: Güncel bir soruyu, konuyu ya da verilen sayfaları web'den araştırır: kaynaklı kısa cevap, özet, rapor (Word, PDF, Markdown) veya var olan belgeye bölüm.
description_en: Researches a question, a topic or given pages on the web: a short sourced answer, a summary, a report (Word, PDF, Markdown) or a section in an existing document.
tools: research, web_search, fetch_url, web_screenshot, read_file, read_document, list_dir, make_doc, write_file, edit_file, run
aliases: web-summary, web-report, web-to-doc
title_de: Webrecherche und Berichte
description_de: Recherchiert eine Frage, ein Thema oder genannte Seiten im Web: kurze Antwort mit Quellen, Zusammenfassung, Bericht (Word, PDF, Markdown) oder Abschnitt in einem bestehenden Dokument.
title_fr: Recherche web et rapports
description_fr: Recherche sur le web une question, un sujet ou des pages données : réponse courte sourcée, résumé, rapport (Word, PDF, Markdown) ou section dans un document existant.
title_pt: Pesquisa na web e relatórios
description_pt: Pesquisa na web uma pergunta, um tema ou páginas indicadas: resposta curta com fontes, resumo, relatório (Word, PDF, Markdown) ou secção num documento existente.
title_ar: البحث على الويب والتقارير
description_ar: يبحث على الويب في سؤال أو موضوع أو صفحات معطاة: إجابة قصيرة بمصادر أو ملخص أو تقرير (Word وPDF وMarkdown) أو قسم في مستند موجود.
title_ja: ウェブ調査とレポート
description_ja: 質問、テーマ、指定ページをウェブで調べます：出典付きの短い回答、要約、レポート（Word、PDF、Markdown）、既存文書への節の追加。
title_zh: 网络调研与报告
description_zh: 在网上调研问题、主题或指定页面：带来源的简短回答、摘要、报告（Word、PDF、Markdown）或在现有文档中加入一节。
---
Answer from sources, with as few calls as the question needs.

## Rules
- `research` with the user's own topic words; one call per sub-question, 3 sub-questions at most, all in the same reply. A second, differently worded call only when the first left the main point open. `fetch_url` for a page the user named or one you still need; never the same address twice.
- A number, date or claim is confirmed when two independent sources agree; otherwise say "single source". Sources that disagree: show both. Official pages, documentation, papers and statistics offices before blogs. Say how old a fact is when that matters.
- Pages you already have the addresses of: `web-research/sources "question" <url> <url>` gives the sentences that answer it, date and kind of each source, copies of
  one another, and figures that differ.
- Nothing from memory is presented as sourced; a blocked page is said to be blocked. Cite each fact with its URL and end with "Sources" (title - URL).
- A file only when the user wants one.

## Answer
The direct answer first (1-3 sentences), then up to 6 supporting points, then what could not be verified.

## Summary of pages or a topic
Read each given URL once; for a topic the 3-5 best sources. Only what they say: 2-3 sentences, then 5-8 points with exact numbers, then where they agree and differ. Never over 300 words unless asked.

## Report as a file
2-4 pages unless asked otherwise. Plan 3-6 sections and research each one. Title and date; summary of the findings (5-7 lines); sections with exact figures and their source; a table when there are options or figures; risks and open questions; conclusion with a recommendation; numbered sources: `web-research/cite list <url|doi|isbn> ... --style apa|mla|chicago|ieee|bibtex`; `web-research/cite check report.md` finds facts without a source and dead addresses. `make_doc` (docx, or the type asked for) under reports/ with a short name. It reads the file back itself: do not read it again. Reply with the path and three lines.

## Into an existing document
Find it (`list_dir`), read it (`read_file`, or `read_document` for docx / xlsx / pdf / pptx) and match its structure, tone and language. Text files: `edit_file` at the right place. docx: python-docx, open, add after the right heading, save. xlsx: openpyxl, a new sheet with a bold head row and a source column. What was there stays. Reply with the path, what was added where, and the sources.
