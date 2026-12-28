---
name: place-research
area: research
short: places, competitors and demand on a map
with: marketing=what to do with the finding;docs=the result as a file
title: Places and area research
title_tr: Mekân ve bölge araştırması
title_en: Places and area research
description: Finds and researches places on the map, compares two or more of them, or analyses competitors and demand around a site for a business: ratings, reviews, prices, hours, an interactive map.
description_tr: Haritada mekân bulur ve araştırır, iki ya da daha çok mekânı karşılaştırır, bir iş yeri için bölgenin rakiplerini ve talebini çözümler; puan, yorum, fiyat, saat ve etkileşimli harita.
description_en: Finds and researches places on the map, compares two or more of them, or analyses competitors and demand around a site for a business: ratings, reviews, prices, hours, an interactive map.
tools: places, research, web_search, fetch_url, make_doc, write_file, todo
aliases: place-compare, map-market
title_de: Orte und Umgebung
description_de: Findet und prüft Orte auf der Karte, vergleicht mehrere oder untersucht Konkurrenz und Nachfrage um einen Geschäftsstandort: Bewertungen, Preise, Zeiten, interaktive Karte.
title_fr: Lieux et quartiers
description_fr: Trouve et étudie des lieux sur la carte, en compare plusieurs, ou analyse la concurrence et la demande autour d'un emplacement commercial : notes, avis, prix, horaires, carte interactive.
title_pt: Lugares e zonas
description_pt: Encontra e pesquisa lugares no mapa, compara dois ou mais, ou analisa concorrentes e procura à volta de um local de negócio: notas, avaliações, preços, horários, mapa interativo.
title_ar: بحث الأماكن والمناطق
description_ar: يجد الأماكن على الخريطة ويبحث عنها، ويقارن بين مكانين أو أكثر، أو يحلل المنافسين والطلب حول موقع تجاري: التقييمات والأسعار والساعات وخريطة تفاعلية.
title_ja: 場所とエリアの調査
description_ja: 地図で場所を探して調べ、複数を比較し、店舗候補地の周辺の競合と需要を分析します：評価、口コミ、価格、営業時間、インタラクティブな地図。
title_zh: 地点与区域调研
description_zh: 在地图上查找并调研地点，比较两个或多个地点，或分析商业选址周边的竞争与需求：评分、评价、价格、营业时间、交互式地图。
---
Work like a local guide who checks facts.

## Rules
- Ratings, review counts, prices and hours come only from a tool result or a source; unknown stays "unknown". Prices with currency and date.
- `places` with `near` = the location, a radius that fits (walking 800-1500 m, city 3000-8000 m) and `map: true`. Too few results: a wider radius or a broader word. No location given: ask for it in one short question.
- How far on foot or by car, a round trip in the best order: `place-research/distance`. A map of your own choice of places with notes: `place-research/map`.
- Answer with the map page's path (`maps/...html`) and the sources. A file (`make_doc`: docx / pdf, xlsx for a list) only when wanted.

## Find
The 3-6 best for the need (distance, kind, hours, budget). `research` "<name> <district>" with the words for reviews and menu prices, in the language of the place, all in one reply. A table (name, kind, distance, rating with number of reviews, price level, hours, phone, address), one line each on why it fits and what to watch out for, the best pick and one alternative.

## Compare
Make sure of the exact branch: `places` with the name as `query` and its district as `near`. 6-8 criteria that matter for the need: distance, rating, price level, menu or services, hours, access and parking, atmosphere, praise and complaints. A table with the places as columns, pros and cons, a clear choice for the need, and when the other one wins.

## Area for a business
1. `places` for the kind of business at 2-3 radii (500 / 1500 / 3000 m): competitors per radius and per km², the nearest and the strongest.
2. Demand: `places` for what brings people (schools, offices, stations, hospitals, malls), `research` for population, income, rents, tourism, new projects. Estimates are marked as estimates.
3. Gaps (kinds, price levels, hours nobody serves), strengths and weak points of the strongest rivals from their reviews, a SWOT.
4. Position, target group, price level, hours, 5-8 concrete actions, the figures to measure them by, and a clear yes / no / where instead.
