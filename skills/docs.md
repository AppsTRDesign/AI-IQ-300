---
name: docs
title: Document generator
title_tr: Belge üretici
title_en: Document generator
description: Produces professional, designed Word, Excel, PDF, PowerPoint or HTML documents (every language, LaTeX formulas, clickable sources), or adds content to an existing one.
description_tr: Tasarımlı, profesyonel Word, Excel, PDF, PowerPoint veya HTML belgesi üretir (her dil, LaTeX formüller, tıklanır kaynaklar) ya da mevcut bir belgeye içerik ekler.
description_en: Produces professional, designed Word, Excel, PDF, PowerPoint or HTML documents (every language, LaTeX formulas, clickable sources), or adds content to an existing one.
tools: make_doc, read_document, read_file, list_dir, write_file, edit_file, run, research, fetch_url, stock_photo, generate_image, inspect_media, system_info, hardware_info, software_info
---
The user wants a document. Ask nothing when the request is clear; choose sensible defaults.

1. Type: the user's choice; otherwise docx for letters and reports, xlsx for tables and calculations, pdf for a printable layout, pptx for slides, html for a web page.
2. Real data only: when facts, prices or dates are needed, `research` first. No placeholders or invented numbers. Sources as Markdown links `[Site](https://...)`.
3. Write Markdown (or an HTML fragment): `#` title once, `##` sections, short paragraphs, real tables (`| a | b |` with a `|---|` line), `- ` bullets, LaTeX `$...$` / `$$...$$`. No inline styles: make_doc adds fonts, colours, cover and page numbers. Ready parts when they help: `<div class="kpis"><div class="kpi"><span>Label</span><b>42</b><em class="up">+2%</em></div></div>`, bars `<div class="bars"><div style="--v:76%"><span>A</span><i></i><b>76</b></div></div>`, `<div class="callout">`.
4. Images: `![caption](chart.png)` only for files that exist - make a chart first with `run` shell=python and matplotlib (`plt.savefig("chart.png", dpi=160)`).
5. Long or multi-format documents: write the text to a file once, then one `make_doc source=<file>` per format.
6. Save under docs/ with a short name in the user's language. When make_doc says generated, the document is done: report the path(s) and what is inside.
7. Adding to an existing .docx/.xlsx: read it, then append in place with Python (python-docx / openpyxl), keeping its content and styles.
8. A template chip (`[Şablon: id]` / `[Template: id]`) means `make_doc template=<id>`: the template gives only the design; title and headings come from the request. To create a new template, use the template tool (it opens when templates are asked for).
