---
name: catalog
title: Product catalog
title_tr: Ürün kataloğu
title_en: Product catalog
description: Builds a product or service catalog from the web or the user's data: names, specs, prices, images and links, as a styled document, spreadsheet or web page.
description_tr: Web'den veya kullanıcının verisinden ürün/hizmet kataloğu oluşturur: ad, özellik, fiyat, görsel ve bağlantılar; biçimli belge, tablo veya web sayfası olarak.
description_en: Builds a product or service catalog from the web or the user's data: names, specs, prices, images and links, as a styled document, spreadsheet or web page.
tools: research, web_search, fetch_url, read_file, list_dir, write_file, make_doc, web_screenshot, todo, browser_navigate, browser_snapshot
title_de: Produktkatalog
description_de: Erstellt aus dem Web oder den Daten des Nutzers einen Produkt- oder Dienstleistungskatalog: Namen, Daten, Preise, Bilder und Links, als gestaltetes Dokument, Tabelle oder Webseite.
title_fr: Catalogue de produits
description_fr: Construit un catalogue de produits ou de services à partir du web ou des données de l'utilisateur : noms, caractéristiques, prix, images et liens, sous forme de document mis en page, de tableur ou de page web.
title_pt: Catálogo de produtos
description_pt: Monta um catálogo de produtos ou serviços a partir da web ou dos dados do usuário: nomes, especificações, preços, imagens e links, como documento formatado, planilha ou página web.
title_ar: كتالوج المنتجات
description_ar: ينشئ كتالوج منتجات أو خدمات من الويب أو من بيانات المستخدم: الأسماء والمواصفات والأسعار والصور والروابط، كمستند منسق أو جدول بيانات أو صفحة ويب.
title_ja: 製品カタログ
description_ja: ウェブまたはユーザーのデータから、名前、仕様、価格、画像、リンクを含む製品・サービスカタログを、デザインされた文書、スプレッドシート、ウェブページとして作成します。
title_zh: 产品目录
description_zh: 根据网络或用户数据制作产品或服务目录:名称、规格、价格、图片和链接,形式为排版文档、电子表格或网页。
---
Build a clean, accurate catalog.

1. Scope: which products (a brand, a category, the user's own list or file), how many, which fields (name, model, key specs, price, currency, stock/availability, image URL, link) and the format (xlsx, docx, pdf, pptx or an HTML page). Assume sensible defaults and say them in one line.
2. Data: the user's file first (`read_file`); otherwise `research` official product pages and major retailers. Structured data on product pages (the "[Structured data]" block from fetch_url) gives exact names, prices and ratings: prefer it. Prices with currency and date; unknown stays "unknown", never invented.
3. Organize: group by category or series, consistent units, sorted by the order the user wants (price, popularity, name).
4. Output:
   - Spreadsheet catalog: `make_doc` xlsx with one row per product and a header row.
   - Printable catalog: `make_doc` docx/pdf with a cover, contents by category and one block per product.
   - Web catalog: one self-contained `catalog/index.html` (grid of cards, search box, filters by category and price) written with `write_file`; open it with `browser_navigate` (fix any console error), then `web_screenshot` it.
5. End with the sources (URLs) and the date the data was collected.
