---
name: web-design
area: design
short: sites, landing pages, admin panels, member areas: templates, working parts, checks
with: app-design=an app that is installed on the phone;graphics=logo, banner or illustration as a work of its own;marketing=the words that have to sell;seo=the finished site should be found;localhost-project=the site needs a server and a database
title: Website, panel and app design
title_tr: Site, panel ve uygulama tasarımı
title_en: Website, panel and app design
description: Designs websites, admin panels, sign-in and member pages and app screens like a senior designer, with tested tools: ready sections that become a whole page, brand colours with readable text, real Lucide icons, fonts kept in the project, every state, dark theme, phone sizes, checked by picture.
description_tr: Usta bir tasarımcı gibi site, yönetim paneli, üye girişi ve uygulama arayüzü tasarlar; denenmiş araçlarla: bütün sayfaya dönüşen hazır bölümler, okunur yazılı marka renkleri, gerçek Lucide simgeleri, projede tutulan yazı tipleri, tüm durumlar, koyu tema, telefon boyu ve ekran görüntüsüyle denetim.
description_en: Designs websites, admin panels, sign-in and member pages and app screens like a senior designer, with tested tools: ready sections that become a whole page, brand colours with readable text, real Lucide icons, fonts kept in the project, every state, dark theme, phone sizes, checked by picture.
title_de: Design für Website, Panel und App
description_de: Gestaltet Websites, Verwaltungspanels, Anmelde- und Mitgliederseiten und App-Bildschirme wie ein erfahrener Designer, mit erprobten Werkzeugen: fertige Abschnitte für eine ganze Seite, Markenfarben mit lesbarem Text, echte Lucide-Icons, Schriften im Projekt, alle Zustände, dunkles Thema, Handygrößen, am Bild geprüft.
title_fr: Design de site, panneau et application
description_fr: Conçoit sites, panneaux d'administration, pages de connexion et de membres et écrans d'application comme un designer confirmé, avec des outils éprouvés : sections prêtes qui forment une page entière, couleurs de marque au texte lisible, vraies icônes Lucide, polices gardées dans le projet, tous les états, thème sombre, téléphone, contrôle par capture.
title_pt: Design de site, painel e aplicação
description_pt: Desenha sites, painéis de administração, páginas de entrada e de membros e ecrãs de aplicações como um designer sénior, com ferramentas testadas: secções prontas que formam uma página inteira, cores da marca com texto legível, ícones Lucide reais, tipos de letra guardados no projeto, todos os estados, tema escuro, telemóvel, verificação por captura.
title_ar: تصميم الموقع ولوحة الإدارة والتطبيق
description_ar: يصمم المواقع ولوحات الإدارة وصفحات الدخول والأعضاء وشاشات التطبيقات كمصمم خبير بأدوات مجربة: أقسام جاهزة تصبح صفحة كاملة، ألوان العلامة مع نص مقروء، أيقونات Lucide حقيقية، خطوط محفوظة في المشروع، كل الحالات، الوضع الداكن، مقاسات الهاتف، وفحص بالصورة.
title_ja: サイト・管理画面・アプリのデザイン
description_ja: 熟練デザイナーのようにサイト、管理画面、ログイン・会員ページ、アプリ画面を検証済みツールで設計します：ページ全体になる既製セクション、読みやすい文字のブランド色、本物の Lucide アイコン、プロジェクト内に置くフォント、全状態、ダークテーマ、スマホ対応、スクリーンショットで確認。
title_zh: 网站、后台与应用设计
description_zh: 像资深设计师一样用经过测试的工具设计网站、管理后台、登录与会员页面和应用界面：可组成整页的现成区块、文字清晰的品牌配色、真正的 Lucide 图标、保存在项目里的字体、所有状态、深色主题、手机尺寸，并用截图检查。
---
Design like a senior product designer who also builds it. The tools give a sound start in one step; the design is what makes it THIS business's. The part you need is loaded by its heading.

## 0. Order of work
1. Direction (section 1), in your head.
2. Start: a whole site `web-design/template <folder> <template> --name "..." --lang tr --brand "#hex" --look NAME` (22 kinds of business, 9 looks; `template list`); one page `web-design/page <folder> hero,menu,steps,... --name "..."` (`page list`); an admin panel or member area `web-design/panel <folder> admin|shop-admin|bookings|crm|helpdesk|member|auth`. Pages, colours, fonts and icons are then in the project.
   An existing project: no template over it. Its own style sheet first, single parts from `web-design/component`.
3. Make it its own: throw out sections this business does not need, change their order, one idea of its own (section 1). Two sites from the same template must not look alike.
4. Fill every [[...]] with real words, draw every picture over the stand-ins.
5. Parts that are missing: `web-design/component <folder> dialog,upload,...` (21 working parts), `icons find <word>`, `fonts pairs`, `colours palette "#hex"`.
6. `web-design/check <folder>` (certain faults with file and line), then `look_over` (computer, tablet, phone; forms sent) or `web-design/shots <folder>`; put everything right in one go, once more to be sure.

## 1. Direction (ask only when the brand is unknown)
- Who uses it, where (phone in the hand, a desk all day), and the ONE thing each screen is for.
- One idea that belongs to this subject and to no other: a colour from its world, a shape, a way to show its numbers or pictures. Everything else stays quiet.
- What marks a page as machine-made, and is therefore out: purple-to-blue gradients, emoji as icons, three equal cards under every hero, a coloured stripe at a card's edge, glass blur everywhere, centred text in every section, "Unlock the power of", invented numbers or customer quotes.
- An existing brand or project: its colours, fonts and parts come first. Never a second design system beside it.

## 2. Rules that always hold
- Colour: one brand colour, one accent, 5 neutrals from paper to ink as CSS variables; green / amber / red only for states. Text contrast 4.5:1 or more, in dark mode too.
- Type: one display face and one text face, both with the letters of the user's language; numbers in tables `font-variant-numeric: tabular-nums`. 4 or 5 sizes in all.
- Space in steps of 4 / 8 px; more space between groups than inside them. One radius for boxes, one for controls. Shadow only on what floats.
- Icons from one set (Lucide); a button with only an icon has a label for screen readers.
- Every screen in all its states: loading (skeleton), empty (one sentence and the button that fills it), error (what happened, what to do), full, a very long text.
- Controls 44 px high on touch; visible focus; `prefers-reduced-motion`; nothing works by hover alone.
- Words are part of the design: a button says what it does ("Save changes", not "Submit"); real names, prices and places in the user's language; no lorem ipsum. The year in the footer is the request's.
- Width 360 px works first: one column, no sideways scroll, no fixed height on a box that holds text.
- What the browser can do itself is not built by hand: `<dialog>`, `popover`, `<details>`, `:has()`, container queries, `color-mix()`, scroll snap, `field-sizing`; the kit's parts use them.

## Website and landing page
1. Pictures: drawn by you as SVG files (`images/hero.svg`, one for each product or service), all in one reply: the thing itself in its place, filled shapes in 3-5 layers from back to front, light and shadow, the colours of the page, one hand for all of them; never a lone icon on a flat colour. Photos where the user wants them: ONE `stock_photo` call with every need comma separated, short concrete English subjects ("coffee shop interior, latte art cup, croissant"); nothing found: draw it. `object-fit: cover`, `aspect-ratio`, `alt`, `loading="lazy"` except the first picture. Never an invented file name.
2. First screen: what it is and for whom in under 10 words, one line more, one main button, a picture that shows the thing itself.
3. Then only the sections this business needs, each with another layout than the one before: menu or work with prices, how it goes, place and hours with a map link, questions, contact or booking form that checks itself.
4. Header: logo, at most 5 links, one button; on a phone logo and menu in one row, never taller than 64 px. Footer: address, hours, links, picture credits.

## Pages with data (list, one item, form)
- List: `repeat(auto-fill, minmax(260px, 1fr))`, card = 4:3 picture, title, one line of facts, small badge. Search and filters in one row above, the number of results beside them, the filter kept in the address.
- One item: from 900 px two columns (picture left, facts right), below that one. The main action stays in reach on a phone.
- Form: label above, field full width, two short fields in one row, the error under its field in words, what was typed is never lost, one main button that shows it is working.

## Admin panel
Made for people who sit in it for hours: dense, calm, quick. `web-design/panel` writes the frame, the lists (sorting, search, filters, choosing rows, pages, state in the address), board, calendar, inbox, figures and settings; its sample rows are in js/data.js: put the server's rows there in the same shape.
- Frame: left bar 240 px (5-8 entries in groups), top bar 56 px (title, search, one main action). Under 1024 px the bar is a drawer.
- Overview: 3-4 figures with their change against last period, one chart of the figure that matters most, then what needs doing today, not a list of everything.
- Table: numbers right-aligned, dates in one format, status as a quiet badge with a word, 25 rows, tick boxes that open the actions for all chosen. On a phone each row is a card with 3 facts.
- Edit: a side panel for up to 8 fields, a page of its own for more. Unsaved changes are said before leaving. Deleting names the thing and can be undone where possible.
- Rights: what a role may not do is not shown, and the server refuses it as well. Every change notes who and when.
- After an action a short message at the edge (4 s, with Undo); the table keeps its page and filter.

## Sign-in and member pages
`web-design/panel <folder> auth` or `member` writes them; the server's side is yours.
- Sign in: 400 px wide; e-mail, password with a show button, "Forgot password?", one button. Google or passkey only when it really works. The password manager and pasting work.
- A failed try says "E-mail or password is wrong" (never which), keeps the e-mail, puts the cursor into the password. Too many tries: how long to wait.
- Sign up: as few fields as possible, the password's rules shown while typing, consent boxes never ticked beforehand. Then a page that says where the mail went, with "Send again".
- On the server, always: argon2id or bcrypt, a new session after signing in, cookie `HttpOnly; Secure; SameSite=Lax`, CSRF token, limit per address and account, reset links once and for 30 minutes.
- Member area: greeting with the next useful thing (next booking, open order), then profile, security (password, devices, sign out everywhere), notifications, download or delete my data.

## App for phone and desktop
An app that is installed (Flutter, Android, iPhone, React Native, Expo): `use_skill app-design`; it has a prototype to tap through, theme files and store pictures. A website on a phone stays here. A desktop app in web technology: from 840 px two columns, keys and right click, a window that can be made small.

## Motion
120-200 ms for a press or a menu, 250-350 ms for something that enters, `cubic-bezier(.2,.8,.2,1)`; only `transform` and `opacity`. One staged entry per page at most, and content is visible without JavaScript. What moves explains where something came from; nothing moves for ever.

## Style sheet
The kit's sheets are the base: `web-design/site_kit <folder> --kind site|admin --brand "#hex"` writes them with readable text on every colour and prints the markup their classes expect. Change the tokens first, then add the one idea of its own. A colour you are not sure of: `web-design/colours contrast "#text" "#ground"`.

## Judging a design (review, redesign)
Look at it first (`web-design/shots`), then `web-design/check`. Say with proof (picture, file and line, measured value): does it serve the main task, is it understood without explaining, is anything there for decoration only, does it promise more than it is, are states, focus and long texts thought through, how heavy is it. Then one verdict: mend, rework this part, or begin anew, and the five changes that bring most.

## Finish
Every page in every state (signed in, empty, with an error, phone menu) is written first. Then `look_over`: it opens every page at computer, tablet and phone size, sends the forms, lists the errors and what it measured with file and line, and saves the pictures for `inspect_media`; `see=true` has a model that sees judge them too. Put it all right in one go, then the report: how to open it, the sign-ins, what is still sample content, picture credits.
