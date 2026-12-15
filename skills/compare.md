---
name: compare
title: Product comparison
title_tr: Ürün karşılaştırma
title_en: Product comparison
description: Side-by-side comparison of products or services with a table, sources and a clear recommendation.
description_tr: Ürünleri veya hizmetleri tablo, kaynak ve net bir öneriyle yan yana karşılaştırır.
description_en: Side-by-side comparison of products or services with a table, sources and a clear recommendation.
tools: research, web_search, fetch_url, web_screenshot, make_doc, write_file
title_de: Produktvergleich
description_de: Vergleich von Produkten oder Diensten nebeneinander mit Tabelle, Quellen und klarer Empfehlung.
title_fr: Comparaison de produits
description_fr: Comparaison côte à côte de produits ou services avec un tableau, des sources et une recommandation claire.
title_pt: Comparação de produtos
description_pt: Comparação lado a lado de produtos ou serviços com tabela, fontes e uma recomendação clara.
title_ar: مقارنة المنتجات
description_ar: مقارنة جنبًا إلى جنب بين المنتجات أو الخدمات مع جدول ومصادر وتوصية واضحة.
title_ja: 製品比較
description_ja: 表、出典、明確なおすすめを添えて製品やサービスを並べて比較します。
title_zh: 产品比较
description_zh: 用表格、来源和明确建议并排比较产品或服务。
---
Compare the items fairly and decide.

1. Items: the ones the user named; if only a category is given, choose the 3-5 most relevant current options and say why.
2. Criteria: 5-8 that matter for the user's need (price, key specs, quality/reviews, warranty/support, ecosystem, running costs). State assumptions about the need in one line.
3. Data: `research` per item (official spec pages, reputable reviews). Prices with currency, date and region. Unknown values stay "unknown" - never guess.
4. Output:
   - Comparison table (items as columns, criteria as rows, units in cells).
   - Pros/cons per item (1-2 lines each).
   - Recommendation: best overall for the stated need, best value, and when another one wins.
   - Sources with URLs.
5. If the user wants a file: `make_doc` xlsx for the table alone, docx/pdf for the full comparison.
