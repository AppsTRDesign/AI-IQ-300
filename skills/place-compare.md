---
name: place-compare
title: Place comparison
title_tr: Mekân karşılaştırma
title_en: Place comparison
description: Compares two or more places (restaurants, hotels, shops, gyms...) side by side: location, rating, reviews, prices, hours, access, with a recommendation.
description_tr: İki veya daha fazla mekânı (restoran, otel, mağaza, spor salonu...) yan yana karşılaştırır: konum, puan, yorumlar, fiyat, saatler, ulaşım ve öneri.
description_en: Compares two or more places (restaurants, hotels, shops, gyms...) side by side: location, rating, reviews, prices, hours, access, with a recommendation.
tools: places, research, web_search, fetch_url, make_doc, write_file, todo
title_de: Ortsvergleich
description_de: Vergleicht zwei oder mehr Orte (Restaurants, Hotels, Geschäfte, Fitnessstudios...) nebeneinander: Lage, Bewertung, Rezensionen, Preise, Öffnungszeiten, Erreichbarkeit, mit Empfehlung.
title_fr: Comparaison de lieux
description_fr: Compare deux lieux ou plus (restaurants, hôtels, boutiques, salles de sport...) côte à côte : emplacement, note, avis, prix, horaires, accès, avec une recommandation.
title_pt: Comparação de lugares
description_pt: Compara dois ou mais lugares (restaurantes, hotéis, lojas, academias...) lado a lado: localização, nota, avaliações, preços, horários, acesso, com uma recomendação.
title_ar: مقارنة الأماكن
description_ar: يقارن مكانين أو أكثر (مطاعم، فنادق، متاجر، صالات رياضية...) جنبًا إلى جنب: الموقع والتقييم والمراجعات والأسعار وساعات العمل وسهولة الوصول، مع توصية.
title_ja: 場所の比較
description_ja: 2 つ以上の場所(レストラン、ホテル、店舗、ジム...)を並べて比較します:立地、評価、レビュー、価格、営業時間、アクセス、おすすめ付き。
title_zh: 地点比较
description_zh: 并排比较两个或多个地点(餐厅、酒店、商店、健身房...):位置、评分、评价、价格、营业时间、交通,并给出建议。
---
Compare the places fairly and decide.

1. Identify each place exactly: `places` with its name as `query` and its district/city as `near` (small radius). If a name matches several branches, ask which one or compare the closest branches and say so.
2. Criteria (6-8): location and distance to the user's point if given, rating and review count, price level, menu/services, opening hours, accessibility/parking/transport, atmosphere, strengths and complaints from reviews.
3. Data: `research` per place (official site, menu, review sites, recent news). Prices with currency and date. Never invent a rating or a price; unknown stays "unknown".
4. Answer: a comparison table (places as columns), pros/cons per place, a clear recommendation for the user's need ("for a business lunch", "for families"...) and when the other one wins, sources with URLs.
5. `places` with `map: true` for both locations when the distance between them matters. `make_doc` when a file is wanted.
