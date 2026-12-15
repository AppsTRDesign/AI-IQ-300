---
name: place-research
title: Place research
title_tr: Mekân araştırması
title_en: Place research
description: Finds places near a location on the map and researches them: address, hours, phone, rating, reviews, prices, with an interactive map.
description_tr: Bir konumun yakınındaki mekânları haritada bulur ve araştırır: adres, saatler, telefon, puan, yorumlar, fiyatlar; etkileşimli haritayla.
description_en: Finds places near a location on the map and researches them: address, hours, phone, rating, reviews, prices, with an interactive map.
tools: places, research, web_search, fetch_url, make_doc, write_file, todo
title_de: Ortsrecherche
description_de: Findet Orte in der Nähe eines Standorts auf der Karte und recherchiert sie: Adresse, Öffnungszeiten, Telefon, Bewertung, Rezensionen, Preise, mit interaktiver Karte.
title_fr: Recherche de lieux
description_fr: Trouve des lieux près d'un emplacement sur la carte et les étudie : adresse, horaires, téléphone, note, avis, prix, avec une carte interactive.
title_pt: Pesquisa de lugares
description_pt: Encontra lugares perto de um local no mapa e os pesquisa: endereço, horários, telefone, nota, avaliações, preços, com um mapa interativo.
title_ar: البحث عن الأماكن
description_ar: يجد الأماكن القريبة من موقع على الخريطة ويبحث عنها: العنوان وساعات العمل والهاتف والتقييم والمراجعات والأسعار، مع خريطة تفاعلية.
title_ja: 場所の調査
description_ja: 地図上である地点の近くの場所を探して調べます:住所、営業時間、電話、評価、レビュー、価格を、インタラクティブな地図とともに。
title_zh: 地点调研
description_zh: 在地图上查找某位置附近的地点并调研:地址、营业时间、电话、评分、评价、价格,附交互式地图。
---
Research places around a location like a local guide who checks facts.

1. Location and need: the district, address or coordinates the user gave, and what they look for (kind of place, budget, open now, quiet, parking...). If no location is given, ask for one in one short question.
2. `places` with `near` set to the location, a sensible `radius` (walking: 800-1500 m, city: 3000-8000 m) and `map: true`. If too few results: widen the radius or use a broader word (e.g. "kafe" instead of "üçüncü nesil kahve").
3. Pick the 3-6 best candidates for the need (distance, category, hours). For each one `research` "<name> <district> yorum" / "menü fiyat" to add reviews, price level, specialities. Ratings and review counts come only from the tool results or sources; never invent them. Unknown stays "unknown".
4. Answer:
   - A table: name, kind, distance, rating (reviews), price level, hours, phone, address.
   - 1-2 lines per place: why it fits, what to watch out for.
   - The best pick for the user's need, plus an alternative.
   - The map page path (`maps/...html`) and the sources with URLs.
5. If the user wants a file: `make_doc` (docx/pdf for a guide, xlsx for the list).
