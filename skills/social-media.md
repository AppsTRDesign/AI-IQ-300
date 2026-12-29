---
name: social-media
area: business
short: YouTube, TikTok, Instagram, X, LinkedIn: plan, write, publish, statistics, competitors
with: graphics=the picture;video-studio=reel or short;sound=voice and effects;marketing=what the campaign is for;ads-manager=paid reach
title: Social media management
title_tr: Sosyal medya yönetimi
title_en: Social media management
description: Plans, writes, designs and publishes posts and videos on YouTube, TikTok, Instagram, X and LinkedIn from the user's signed-in accounts; reads statistics, comments and messages and compares competitors.
description_tr: YouTube, TikTok, Instagram, X ve LinkedIn için gönderi ve video planlar, yazar, görselini hazırlar, kullanıcının giriş yapılmış hesaplarından yayınlar; istatistikleri, yorumları ve mesajları okur, rakipleri karşılaştırır.
description_en: Plans, writes, designs and publishes posts and videos on YouTube, TikTok, Instagram, X and LinkedIn from the user's signed-in accounts; reads statistics, comments and messages and compares competitors.
tools: social, browser_navigate, browser_snapshot, browser_find, browser_click, browser_type, browser_form, browser_key, browser_scroll, browser_wait, browser_screenshot, browser_batch, browser_handoff, run, write_file, read_file, web_search, research, make_doc, todo
title_de: Social-Media-Verwaltung
description_de: Plant, schreibt, gestaltet und veröffentlicht Beiträge und Videos auf YouTube, TikTok, Instagram, X und LinkedIn über die angemeldeten Konten des Nutzers; liest Statistiken, Kommentare und Nachrichten und vergleicht Mitbewerber.
title_fr: Gestion des réseaux sociaux
description_fr: Planifie, rédige, conçoit et publie des posts et des vidéos sur YouTube, TikTok, Instagram, X et LinkedIn depuis les comptes connectés de l'utilisateur ; lit statistiques, commentaires et messages et compare les concurrents.
title_pt: Gestão de redes sociais
description_pt: Planeja, escreve, cria e publica posts e vídeos no YouTube, TikTok, Instagram, X e LinkedIn pelas contas conectadas do usuário; lê estatísticas, comentários e mensagens e compara concorrentes.
title_ar: إدارة وسائل التواصل الاجتماعي
description_ar: يخطط المنشورات ومقاطع الفيديو ويكتبها ويصممها وينشرها على يوتيوب وتيك توك وإنستغرام وX ولينكدإن من حسابات المستخدم المسجل دخولها؛ ويقرأ الإحصاءات والتعليقات والرسائل ويقارن المنافسين.
title_ja: SNS 管理
description_ja: YouTube、TikTok、Instagram、X、LinkedIn の投稿と動画を計画、執筆、デザインし、ユーザーのサインイン済みアカウントから公開します。統計、コメント、メッセージを読み、競合を比較します。
title_zh: 社交媒体管理
description_zh: 在 YouTube、TikTok、Instagram、X 和 LinkedIn 上策划、撰写、设计帖子和视频，并通过用户已登录的账号发布;读取统计数据、评论和消息，并比较竞争对手。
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

## 2. The `social` tool: the signed-in accounts
Your instructions list which accounts are signed in, live. Start with this tool; it is faster and more exact than clicking through pages.
| You want | Call |
|---|---|
| An account that is not signed in | `social action=connect platform=<site>`: opens the site's own sign-in window, the user signs in, you go on. switch=true changes the account. Never ask for a password |
| Figures of any public account | `action=profile` / `action=posts` with account=@name |
| Competitors side by side | `action=compare accounts="@one, @two, @three" save=rivals.csv` |
| What people post about a topic | `action=search query=... kind=posts` (LinkedIn also people, companies, jobs) |
| The user's own reach, comments, messages | `action=analytics`, `action=read url=` or page=comments / messages / notifications |
| Post or upload | `action=publish platform=... title= text= files= visibility=`; it asks the user first and answers with the link |

- YouTube: title up to 100 characters, a description whose first two lines say what it is, visibility private / unlisted / public, for_kids. Instagram and TikTok
  need a picture or video. LinkedIn: text, pictures or one video.
- submit=false fills in the page and stops before the last button, for the user to look at.
- When it says the page differs, finish the same page with browser_snapshot, browser_click and browser_form. A robot check or code: browser_handoff, then continue.
- With an official API token from the user (Environment panel) the API is the other way: X `POST https://api.x.com/2/tweets`, Instagram Graph
  `/{ig-user-id}/media` then `/media_publish`, LinkedIn `POST https://api.linkedin.com/rest/posts`, TikTok `/v2/post/publish/video/init/`.

## 3. Competitors and own accounts
- Compare the same number of posts of each account. Say what the tool read and when; a '-' is "not shown there", never a zero.
- Look for what works: topic, first sentence, format, length, day and hour. Give ideas the user can make this week, each with the post it comes from.
- One huge post lifts an average: name it, and give the middle value beside it.

## 4. Monitor
Read new comments, mentions and statistics (`social`), summarize them in a
table, draft replies and publish them only with approval. Respect the platforms' rate limits; never automate likes,
follows or mass messages.
