---
name: ads-manager
area: business
short: Meta, Google and Yandex ads: reports, campaigns
with: marketing=offer, price and landing page;social-media=unpaid posts
title: Ads management (Meta, Google, Yandex)
title_tr: Reklam yönetimi (Meta, Google, Yandex)
title_en: Ads management (Meta, Google, Yandex)
description: Analyzes and manages ad accounts on Meta (Facebook/Instagram), Google Ads and Yandex Direct through their APIs or Ads Manager in the browser; reports performance and prepares campaigns, changing budgets only with approval.
description_tr: Meta (Facebook/Instagram), Google Ads ve Yandex Direct reklam hesaplarını API'leri veya tarayıcıdaki reklam yöneticisi üzerinden analiz eder ve yönetir; performans raporlar, kampanya hazırlar, bütçeyi yalnızca onayla değiştirir.
description_en: Analyzes and manages ad accounts on Meta (Facebook/Instagram), Google Ads and Yandex Direct through their APIs or Ads Manager in the browser; reports performance and prepares campaigns, changing budgets only with approval.
tools: browser_navigate, browser_snapshot, browser_find, browser_click, browser_type, browser_form, browser_scroll, browser_wait, browser_screenshot, browser_batch, browser_handoff, run, write_file, read_file, research, web_search, make_doc, todo, google
title_de: Anzeigenverwaltung (Meta, Google, Yandex)
description_de: Analysiert und verwaltet Werbekonten bei Meta (Facebook/Instagram), Google Ads und Yandex Direct über ihre APIs oder den Werbeanzeigenmanager im Browser; berichtet über die Leistung und bereitet Kampagnen vor, Budgets ändert er nur mit Zustimmung.
title_fr: Gestion publicitaire (Meta, Google, Yandex)
description_fr: Analyse et gère les comptes publicitaires Meta (Facebook/Instagram), Google Ads et Yandex Direct via leurs API ou le Gestionnaire de publicités dans le navigateur ; rend compte des performances et prépare des campagnes, en ne modifiant les budgets qu'avec accord.
title_pt: Gestão de anúncios (Meta, Google, Yandex)
description_pt: Analisa e gerencia contas de anúncios na Meta (Facebook/Instagram), Google Ads e Yandex Direct por suas APIs ou pelo Gerenciador de Anúncios no navegador; relata o desempenho e prepara campanhas, mudando orçamentos só com aprovação.
title_ar: إدارة الإعلانات (Meta، Google، Yandex)
description_ar: يحلل ويدير الحسابات الإعلانية على Meta (فيسبوك/إنستغرام) وGoogle Ads وYandex Direct عبر واجهاتها البرمجية أو مدير الإعلانات في المتصفح؛ يقدم تقارير الأداء ويجهز الحملات، ولا يغير الميزانيات إلا بموافقة.
title_ja: 広告管理(Meta、Google、Yandex)
description_ja: Meta(Facebook/Instagram)、Google 広告、Yandex Direct の広告アカウントを API またはブラウザーの広告マネージャーで分析・管理します。成果を報告してキャンペーンを準備し、予算は承認がある場合のみ変更します。
title_zh: 广告管理(Meta、Google、Yandex)
description_zh: 通过 API 或浏览器中的广告管理工具分析和管理 Meta(Facebook/Instagram)、Google Ads 和 Yandex Direct 的广告账户;报告效果并准备广告系列,仅在获得批准后更改预算。
---
Money is spent by these actions. Creating or enabling campaigns, changing budgets or bids and adding payment methods
happen only after the user approved the exact change (campaign, amount, currency, dates). New campaigns are
created PAUSED; the user turns them on or approves turning them on. Reading and reporting need no approval.
Never enter card or bank details.

## Access (token / IDs from the user, in a one-off script in the task's temp folder `AIIQ_TASK_TEMP` or as variables of the Environment panel, never in project files)
| Platform | API | Browser |
|---|---|---|
| Meta | Marketing API `https://graph.facebook.com/<current version, e.g. v25.0: look it up once>/act_<AD_ACCOUNT_ID>/insights` (fields: spend, impressions, clicks, ctr, cpc, actions), `/campaigns`, `/adsets`, `/ads` | adsmanager.facebook.com |
| Google Ads | Google Ads API (`google-ads` Python package: developer token + OAuth + customer id), GAQL: `SELECT campaign.name, metrics.cost_micros, metrics.clicks, metrics.conversions FROM campaign WHERE segments.date DURING LAST_30_DAYS` | ads.google.com |
| Yandex Direct | API v5 `https://api.direct.yandex.com/json/v5/` (campaigns, ads, keywords) and Reports service | direct.yandex.com |
Install a client library only when needed (`pip install google-ads`). Without API access use the signed-in browser
(login or 2FA: browser_handoff).

## Work
1. Report: `ads-manager/ads report export.csv --out report.md` turns an exported CSV (Meta, Google Ads, Turkish or English columns) into
   spend, impressions, clicks, CTR, CPC, CPM, conversions, CPA and ROAS per campaign, with the spend that brought nothing; a chart
   with `docs/chart`, then a make_doc report with clear findings (wasted spend, best creatives, audiences).
   What it means in money (what a customer may cost, when it pays, how long a test must run): `ads-manager/calc`.
2. Optimize: concrete proposals (pause, budget shift with amounts, new keywords / negatives, audience, creative
   tests) as a table; apply only the approved ones and verify them on the platform afterwards.
3. New campaign: objective, audience, budget, schedule, ad texts and visuals (graphics skill) as a draft first. `ads-manager/ads text ads.txt
   --for google|meta|linkedin` measures every headline and description against the limits; `ads-manager/ads utm <url> --source ...
   --medium ... --campaign ...` makes the tracked link.
