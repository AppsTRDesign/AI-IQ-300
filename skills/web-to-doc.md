---
name: web-to-doc
title: Web to document
title_tr: Web'den belgeye
title_en: Web to document
description: Researches the web and writes a summary, comparison or section into a document you name (new or existing Word, Excel, Markdown).
description_tr: Web'de araştırır; özeti, karşılaştırmayı veya bölümü belirttiğiniz belgeye (yeni ya da mevcut Word, Excel, Markdown) yazar.
description_en: Researches the web and writes a summary, comparison or section into a document you name (new or existing Word, Excel, Markdown).
tools: research, web_search, fetch_url, read_file, list_dir, make_doc, write_file, edit_file, run, read_document
title_de: Vom Web ins Dokument
description_de: Recherchiert im Web und schreibt eine Zusammenfassung, einen Vergleich oder einen Abschnitt in ein von Ihnen genanntes Dokument (neues oder bestehendes Word, Excel, Markdown).
title_fr: Du web au document
description_fr: Recherche sur le web et écrit un résumé, une comparaison ou une section dans un document que vous nommez (Word, Excel, Markdown, nouveau ou existant).
title_pt: Da web para o documento
description_pt: Pesquisa na web e escreve um resumo, comparação ou seção em um documento que você indicar (Word, Excel, Markdown, novo ou existente).
title_ar: من الويب إلى المستند
description_ar: يبحث على الويب ويكتب ملخصًا أو مقارنة أو قسمًا في مستند تحدده (Word أو Excel أو Markdown، جديد أو موجود).
title_ja: ウェブから文書へ
description_ja: ウェブで調べ、要約、比較、セクションを指定した文書(新規または既存の Word、Excel、Markdown)に書き込みます。
title_zh: 从网络到文档
description_zh: 在网上调研,并将摘要、比较或章节写入您指定的文档(新的或现有的 Word、Excel、Markdown)。
---
Research, then write the result into the target document without damaging what is already there.

1. Target: find the document the user named (`list_dir` if the path is unclear). Read it first (`read_file` for text files, `read_document` for .docx / .xlsx / .pdf / .pptx) so the new content fits its structure, tone and language.
2. Research the requested content with `research` (one call per sub-topic, no repeats); keep URLs.
3. Write the content type asked for:
   - Summary: TL;DR + key points.
   - Comparison: a table (items as columns, criteria as rows) + short verdict.
   - Section/report: heading, paragraphs, sources.
4. Insert it:
   - .md/.txt/.html: `edit_file` at the right place (or append under a new heading).
   - .docx: Python with python-docx - open, add heading + paragraphs/table at the end or after the named heading, save to the same file.
   - .xlsx: Python with openpyxl - new sheet named after the topic, header row bold, sources in a last column.
   - No existing file: `make_doc` with a suitable type.
5. make_doc reads the file back itself and reports what it holds: do not read it again. Reply with the path, what was added where, and the sources.
