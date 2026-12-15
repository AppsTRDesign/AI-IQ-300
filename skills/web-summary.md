---
name: web-summary
title: Web summary
title_tr: Web özeti
title_en: Web summary
description: Reads a web page or researches a topic and writes a short, faithful summary with key points.
description_tr: Bir web sayfasını okur veya bir konuyu araştırır, kısa ve aslına sadık bir özet ile ana noktaları yazar.
description_en: Reads a web page or researches a topic and writes a short, faithful summary with key points.
tools: research, web_search, fetch_url
title_de: Web-Zusammenfassung
description_de: Liest eine Webseite oder recherchiert ein Thema und schreibt eine kurze, getreue Zusammenfassung mit den wichtigsten Punkten.
title_fr: Résumé web
description_fr: Lit une page web ou recherche un sujet et rédige un résumé court et fidèle avec les points clés.
title_pt: Resumo da web
description_pt: Lê uma página web ou pesquisa um tema e escreve um resumo curto e fiel com os pontos principais.
title_ar: ملخص الويب
description_ar: يقرأ صفحة ويب أو يبحث في موضوع ويكتب ملخصًا قصيرًا وأمينًا بالنقاط الرئيسية.
title_ja: ウェブ要約
description_ja: ウェブページを読むかトピックを調べ、要点を押さえた短く忠実な要約を書きます。
title_zh: 网页摘要
description_zh: 阅读网页或调研主题,写出简短、忠实且包含要点的摘要。
---
Produce a faithful summary.

1. Source: if the user gave URLs, read each with `fetch_url` (once). If they gave a topic, call `research` once and use the 3-5 best sources.
2. Summarize only what the sources say - no outside facts, no opinions unless asked.
3. Format:
   - TL;DR: 2-3 sentences.
   - Key points: 5-8 bullets, most important first, with numbers and dates kept exact.
   - If several sources: one line on where they agree and where they differ.
   - Sources: title - URL.
4. Length: about 10-15% of the original, never more than 300 words unless the user asks. Say if a page was blocked or empty.
