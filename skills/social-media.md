---
name: social-media
area: business
short: posts for X, Instagram, LinkedIn, TikTok: plan, write, publish
with: graphics=the picture;video-studio=reel or short;sound=voice and effects;marketing=what the campaign is for;ads-manager=paid reach
title: Social media management
title_tr: Sosyal medya yönetimi
title_en: Social media management
description: Plans, writes, designs and publishes posts on X, Instagram, LinkedIn and TikTok through their official APIs or the user's signed-in browser; reads comments, messages and statistics.
description_tr: X, Instagram, LinkedIn ve TikTok için gönderi planlar, yazar, görselini hazırlar ve resmi API'ler ya da kullanıcının oturum açmış tarayıcısı üzerinden yayınlar; yorumları, mesajları ve istatistikleri okur.
description_en: Plans, writes, designs and publishes posts on X, Instagram, LinkedIn and TikTok through their official APIs or the user's signed-in browser; reads comments, messages and statistics.
tools: browser_navigate, browser_snapshot, browser_find, browser_click, browser_type, browser_form, browser_key, browser_scroll, browser_wait, browser_screenshot, browser_batch, browser_handoff, run, write_file, read_file, web_search, research, make_doc, todo
title_de: Social-Media-Verwaltung
description_de: Plant, schreibt, gestaltet und veröffentlicht Beiträge auf X, Instagram, LinkedIn und TikTok über ihre offiziellen APIs oder den angemeldeten Browser des Nutzers; liest Kommentare, Nachrichten und Statistiken.
title_fr: Gestion des réseaux sociaux
description_fr: Planifie, rédige, conçoit et publie des posts sur X, Instagram, LinkedIn et TikTok via leurs API officielles ou le navigateur connecté de l'utilisateur ; lit les commentaires, messages et statistiques.
title_pt: Gestão de redes sociais
description_pt: Planeja, escreve, cria e publica posts no X, Instagram, LinkedIn e TikTok pelas APIs oficiais ou pelo navegador conectado do usuário; lê comentários, mensagens e estatísticas.
title_ar: إدارة وسائل التواصل الاجتماعي
description_ar: يخطط المنشورات ويكتبها ويصممها وينشرها على X وإنستغرام ولينكدإن وتيك توك عبر واجهاتها البرمجية الرسمية أو متصفح المستخدم المسجل الدخول؛ ويقرأ التعليقات والرسائل والإحصاءات.
title_ja: SNS 管理
description_ja: X、Instagram、LinkedIn、TikTok の投稿を、公式 API またはユーザーのサインイン済みブラウザーで計画、執筆、デザイン、公開し、コメント、メッセージ、統計を読みます。
title_zh: 社交媒体管理
description_zh: 通过官方 API 或用户已登录的浏览器,在 X、Instagram、LinkedIn 和 TikTok 上策划、撰写、设计并发布帖子;读取评论、消息和统计数据。
---
Manage the user's own accounts only. Publishing, replying, following, deleting and messaging are visible to other
people: do them only when the user asked for that action with that content, or approved the exact text and media
you showed. Reading (feed, comments, statistics) needs no approval.

## 1. Content
- Research the topic and the account's audience (research, web_search); write per platform:
  X 280 characters (thread when longer), Instagram caption + up to 30 hashtags, LinkedIn professional 1300
  characters, TikTok short hook + caption.
- X and Threads: `social-media/thread text.txt --for x` cuts at sentence ends and counts as the platform does.
- Visuals: one picture (made with the graphics skill or given) to every platform's size in one step: `social-media/post_kit sizes <picture> <folder>
  --for ig,ig45,story,x,li --focus auto`. The text: `social-media/post_kit text post.txt` counts it as each platform does (limit, the part
  hidden behind "more", hashtags). Video: `use_skill video-studio`.
- A plan for weeks: `social-media/schedule make plan.csv --from <date> --weeks 4 --on "ig:mon,wed,fri 19:00|li:tue 08:30" --themes "..."`, write its texts, then
  `schedule page plan.csv calendar.html --ics plan.ics`: a calendar page, checked for gaps, clashes, too much selling, over-long texts.
- Show the drafts (text + image paths) and the plan before publishing.

## 2. Publish: official API when the user gave a token, otherwise the browser
| Platform | API (token from the user: Environment panel or a one-off script in `AIIQ_TASK_TEMP`) | Browser |
|---|---|---|
| X | API v2 `POST https://api.x.com/2/tweets` (OAuth 2.0 user token), media upload v2 | x.com/compose/post |
| Instagram | Graph API: `/{ig-user-id}/media` then `/media_publish` (business/creator account + Facebook page) | instagram.com, "Create" |
| LinkedIn | `POST https://api.linkedin.com/rest/posts` (w_member_social), images via `/rest/images` | linkedin.com/feed, "Start a post" |
| TikTok | Content Posting API `/v2/post/publish/video/init/` (approved app) | tiktok.com/upload |
The browser uses the user's own signed-in session. Your instructions name the social accounts that are signed in (app_settings
lists them too); the user connects and disconnects them in Settings > Connections, on the site's own page. A login page all the
same: say which account to connect there, or let the user sign in with browser_handoff; a CAPTCHA or 2FA code: browser_handoff,
then continue. YouTube (upload: studio.youtube.com, "Create") works the same way. Upload files with
browser_form/browser_click on the file input (paths inside the chat folder).

## 3. Monitor
Read new comments, mentions and statistics (API insights endpoints or the analytics pages), summarize them in a
table, draft replies and publish them only with approval. Respect the platforms' rate limits; never automate likes,
follows or mass messages.
