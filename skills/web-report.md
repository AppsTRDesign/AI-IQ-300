---
name: web-report
title: Web report
title_tr: Web raporu
title_en: Web report
description: Researches a topic on the web and writes a structured report as a document (Word, PDF or Markdown).
description_tr: Bir konuyu web'de araştırır ve yapılandırılmış bir rapor belgesi (Word, PDF veya Markdown) yazar.
description_en: Researches a topic on the web and writes a structured report as a document (Word, PDF or Markdown).
tools: research, web_search, fetch_url, web_screenshot, make_doc, write_file
title_de: Webbericht
description_de: Recherchiert ein Thema im Web und schreibt einen strukturierten Bericht als Dokument (Word, PDF oder Markdown).
title_fr: Rapport web
description_fr: Recherche un sujet sur le web et rédige un rapport structuré sous forme de document (Word, PDF ou Markdown).
title_pt: Relatório web
description_pt: Pesquisa um tema na web e escreve um relatório estruturado como documento (Word, PDF ou Markdown).
title_ar: تقرير ويب
description_ar: يبحث في موضوع على الويب ويكتب تقريرًا منظمًا كمستند (Word أو PDF أو Markdown).
title_ja: ウェブレポート
description_ja: トピックをウェブで調べ、構造化されたレポートを文書(Word、PDF、Markdown)として書きます。
title_zh: 网络报告
description_zh: 在网上调研某个主题,并以文档(Word、PDF 或 Markdown)形式撰写结构化报告。
---
Write a professional research report.

1. Scope: topic, audience and depth from the request; default to a 2-4 page business report.
2. Plan 3-6 sections, then `research` each section's question (one call per section; no repeats). Keep every source URL.
3. Structure:
   - Title and date
   - Executive summary (5-7 lines with the main findings)
   - Sections with headings; facts with exact numbers and their source in brackets
   - Comparison table when the topic has options or figures
   - Risks / open questions
   - Conclusion and recommendations
   - Sources (numbered, title - URL)
4. Output file: `make_doc` type docx by default (pdf if asked, Markdown via `write_file` if asked) under reports/ with a short descriptive file name.
5. Never invent data; mark single-source or unverified points. Reply with the file path and a 3-line summary.
