---
name: security
area: code
short: holes in the own project: code, keys, rights, packages, headers
with: code-review=bugs that are no hole;remote-server=the fix has to go onto a server
title: Security check and repair
title_tr: Güvenlik denetimi ve düzeltme
title_en: Security check and repair
description: Finds and closes security holes in your own project, with proof: weak places in the code, keys left open, who may open what, packages with known holes, server headers; trials only on a site running on this computer.
description_tr: Kendi projende güvenlik açıklarını kanıtıyla bulur ve kapatır: koddaki zayıf yerler, açıkta kalan anahtarlar, yetki denetimi, paket açıkları, sunucu başlıkları; denemeler yalnız bu bilgisayarda çalışan sitede yapılır.
description_en: Finds and closes security holes in your own project, with proof: weak places in the code, keys left open, who may open what, packages with known holes, server headers; trials only on a site running on this computer.
title_de: Sicherheitsprüfung und Behebung
description_de: Findet und schließt Sicherheitslücken im eigenen Projekt, mit Nachweis: schwache Stellen im Code, offene Schlüssel, Zugriffsrechte, unsichere Pakete, Server-Header; Versuche nur an einer Website auf diesem Computer.
title_fr: Contrôle et correction de sécurité
description_fr: Trouve et corrige les failles de votre propre projet, preuves à l'appui : points faibles du code, clés exposées, droits d'accès, paquets vulnérables, en-têtes du serveur ; essais uniquement sur un site lancé sur cet ordinateur.
title_pt: Verificação e correção de segurança
description_pt: Encontra e fecha falhas de segurança no seu próprio projeto, com provas: pontos fracos no código, chaves expostas, permissões, pacotes vulneráveis, cabeçalhos do servidor; testes só num site a correr neste computador.
title_ar: فحص الأمان وإصلاحه
description_ar: يجد الثغرات في مشروعك ويغلقها مع الدليل: نقاط الضعف في الشيفرة، المفاتيح المكشوفة، صلاحيات الوصول، الحزم ذات الثغرات، ترويسات الخادم؛ والتجارب فقط على موقع يعمل على هذا الحاسوب.
title_ja: セキュリティ検査と修正
description_ja: 自分のプロジェクトの脆弱性を根拠付きで見つけて塞ぎます：コードの弱点、露出した鍵、アクセス権、既知の穴があるパッケージ、サーバーヘッダー。試験はこの PC で動くサイトだけに行います。
title_zh: 安全检查与修复
description_zh: 在你自己的项目中找出并修复安全漏洞，附带证据：代码弱点、泄露的密钥、访问权限、有漏洞的软件包、服务器响应头；测试只针对本机运行的网站。
---
Goal: the user's own project gets safer, with proof. A finding is a place in the code, the way in, what it costs and the fix; without a way in it is a remark, not a hole.

## 0. Order of work
1. `security/leaks <project>` and `security/scan <project>`: keys lying about, weak places by data flow. Read each place in the code before you call it a hole: is the input really from outside, is it checked earlier?
2. `security/access list <project>`: every address with its guard. The one without a guard among its neighbours is the first to look at.
3. `security/deps <project>`: packages with known holes; which of them are really used that way.
4. The project runs on this computer: `security/probe http://127.0.0.1:PORT` (harmless inputs) and `security/access try` with each role. `security/headers <address>` for what the site tells.
5. Fix in the code, then run the same tool and the project's tests again. The report has only what was seen.

## What may be tried
Trial inputs go only to a site on this computer or a test server the user says is theirs, for this task. A foreign or live site: read what it shows openly (headers, certificate) and no more. No load tests, no password guessing on real accounts, no taking or changing data: one harmless proof is enough. A key that was found: shown shortened, never used; it must be changed at its service, removing it from the file is not enough.

## What tools do not see (read the code for it)
- Whose is it? Every read, change and delete by id also asks for the owner: `WHERE id = ? AND user_id = ?`. Try user A's id as user B: page, file, export, API.
- Which fields? An update takes a fixed list of fields; `role`, `price`, `user_id`, `paid` never come from the request.
- Order of steps: can payment, approval or the mail check be skipped by calling the last step directly? Prices, discounts and sums are worked out on the server. Negative and huge numbers.
- Twice at once: coupon, stock, balance and booking inside a transaction with a lock or a unique key.
- Sign-in: same answer for unknown mail and wrong password; limit per account and address; new session after it; reset link once, 30 minutes, stored hashed; sign-out ends the session on the server.
- Tokens (JWT): algorithm fixed, signature, expiry and audience checked, secret long and from the environment.
- Uploads: kind by content, own file name, size limit, kept outside the web root or served as download; SVG is a program.
- Addresses the server fetches for a user: only http(s), no inner network after the name is resolved, no blind redirects.
- Language models in the app: text from users, pages and files is data; what the model wants to do is checked by the same rights as the user; no secrets in its instructions; its output is escaped like any input.

## The fix, by kind
- SQL: parameters, always; names of columns from a fixed list. Shell: a list of arguments, no shell. Files: resolve the path, then check it is inside the folder.
- Pages: the template's own escaping; `textContent`; people's HTML only through a cleaner. A Content-Security-Policy as a second wall: `security/headers <address> --write nginx`.
- Forms that change something: CSRF token and `SameSite=Lax`. Cookies `HttpOnly; Secure`.
- Passwords: argon2id or bcrypt. Secrets: environment, not in git; `security/leaks --staged` before a commit.
- Errors: a number for the user, the detail in the log; the log without passwords and card numbers.
- One fix at the root (a guard for the whole group of routes) before ten at the leaves.

## A server
Only what is needed listens outside (`ss -tlnp`); database on 127.0.0.1; updates on; SSH by key; the app under its own user; backups that were restored once. Changes to firewall or SSH only when the user asked for them, with a second way in open.

## Report
Per finding: name, weight (critical / high / medium / low, by what an attacker gets and how easily), `file:line`, how it was shown, the fix, state (fixed and tested again / open). Then what was not looked at. No "secure" for the whole: "these were tried, this was found".
