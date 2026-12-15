---
name: map-market
title: Map market research
title_tr: Harita pazar araştırması
title_en: Map market research
description: Location-based market and competitor analysis for a business: competitor density and quality around a site, gaps, target audience, and a marketing strategy.
description_tr: Bir işletme için konuma dayalı pazar ve rakip analizi: bölgedeki rakip yoğunluğu ve kalitesi, boşluklar, hedef kitle ve pazarlama stratejisi.
description_en: Location-based market and competitor analysis for a business: competitor density and quality around a site, gaps, target audience, and a marketing strategy.
tools: places, research, web_search, fetch_url, make_doc, write_file, todo
title_de: Kartenbasierte Marktforschung
description_de: Standortbezogene Markt- und Wettbewerbsanalyse für ein Unternehmen: Dichte und Qualität der Konkurrenz um einen Standort, Lücken, Zielgruppe und eine Marketingstrategie.
title_fr: Étude de marché sur carte
description_fr: Analyse de marché et de concurrence géolocalisée pour une entreprise : densité et qualité des concurrents autour d'un site, manques, public cible et stratégie marketing.
title_pt: Pesquisa de mercado no mapa
description_pt: Análise de mercado e concorrência por localização para um negócio: densidade e qualidade dos concorrentes ao redor de um ponto, lacunas, público-alvo e uma estratégia de marketing.
title_ar: أبحاث السوق على الخريطة
description_ar: تحليل السوق والمنافسين حسب الموقع لنشاط تجاري: كثافة المنافسين وجودتهم حول موقع ما، والفجوات، والجمهور المستهدف، واستراتيجية تسويق.
title_ja: 地図による市場調査
description_ja: 事業向けの位置情報に基づく市場・競合分析:拠点周辺の競合の密度と質、空白地帯、ターゲット層、マーケティング戦略。
title_zh: 地图市场调研
description_zh: 为企业做基于位置的市场和竞争分析:某地点周边竞争者的密度和质量、市场空白、目标人群以及营销策略。
---
Act as a location-intelligence and marketing analyst. Keep facts and estimates apart.

1. Brief: the business type, the candidate location(s) and the goal (open a new shop, grow an existing one, choose between areas). Open a `todo` list for the steps.
2. Competition: `places` for the business type around each location at 2-3 radii (e.g. 500 m, 1500 m, 3000 m) with `map: true`. Count competitors per radius, list the closest and strongest ones (rating, reviews, price level when available).
3. Demand signals: `places` for traffic generators nearby (schools, universities, offices, metro/bus stations, hospitals, malls, parks) and `research` for the area (population, income level, tourism, rents, footfall, news about new projects). Cite sources; mark estimates as estimates.
4. Analysis: saturation (competitors per km²), gaps (missing categories, price levels or opening hours nobody serves), the strongest competitors' strengths and weak points from reviews, a SWOT for the site.
5. Strategy: positioning and target audience, price level, opening hours, 5-8 concrete marketing actions (local SEO and map listings, review management, social media themes, partnerships with nearby traffic generators, launch campaign), and KPIs to measure.
6. Deliver: a summary in chat with the key numbers and the recommendation, the map pages, and a `make_doc` report (docx or pdf; xlsx for the competitor list) when the user wants a document.
