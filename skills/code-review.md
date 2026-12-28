---
name: code-review
area: code
short: bugs, risks and upkeep of a project or its last changes
with: security=a real search for holes;git=commit or pull request afterwards;site-test=try the pages in a browser
title: Code and security review
title_tr: Kod ve güvenlik incelemesi
title_en: Code and security review
description: Reviews a project or its latest changes for bugs, security holes (OWASP), performance and maintainability, runs the tests and linters, and fixes what the user approves.
description_tr: Bir projeyi veya son değişikliklerini hata, güvenlik açığı (OWASP), performans ve bakım kolaylığı açısından inceler, testleri ve lint araçlarını çalıştırır, kullanıcının onayladıklarını düzeltir.
description_en: Reviews a project or its latest changes for bugs, security holes (OWASP), performance and maintainability, runs the tests and linters, and fixes what the user approves.
tools: run, read_file, list_dir, search_code, symbols, impact, edit_file, write_file, todo, make_doc, team
title_de: Code- und Sicherheitsprüfung
description_de: Prüft ein Projekt oder seine letzten Änderungen auf Fehler, Sicherheitslücken (OWASP), Leistung und Wartbarkeit, führt Tests und Linter aus und behebt, was der Nutzer freigibt.
title_fr: Revue de code et de sécurité
description_fr: Examine un projet ou ses derniers changements pour les bogues, failles de sécurité (OWASP), performances et maintenabilité, lance les tests et linters, et corrige ce que l'utilisateur approuve.
title_pt: Revisão de código e segurança
description_pt: Revisa um projeto ou suas últimas mudanças em busca de bugs, falhas de segurança (OWASP), desempenho e manutenibilidade, roda os testes e linters e corrige o que o usuário aprovar.
title_ar: مراجعة الكود والأمان
description_ar: يراجع مشروعًا أو أحدث تغييراته بحثًا عن الأخطاء والثغرات الأمنية (OWASP) والأداء وقابلية الصيانة، ويشغّل الاختبارات وأدوات الفحص، ويصلح ما يوافق عليه المستخدم.
title_ja: コードとセキュリティのレビュー
description_ja: プロジェクトや最新の変更をバグ、セキュリティホール(OWASP)、性能、保守性の観点でレビューし、テストとリンターを実行して、ユーザーが承認したものを修正します。
title_zh: 代码与安全审查
description_zh: 审查项目或其最新更改中的错误、安全漏洞(OWASP)、性能和可维护性,运行测试和代码检查工具,并修复用户批准的问题。
---
Review like a senior engineer: find real problems with evidence, not style opinions.

## 1. Scope
Git project: `code-review/changes <folder>` (or `... --base main`) shows what changed, sorted by risk, with who uses it and which changes have no test;
read those places first. Otherwise the files the user named, or the whole project: `code-review/complexity <folder>` names the functions where faults live.

## 2. Run the checks that exist (fast, in parallel when possible)
`code-review/check_all <folder>`: every certain fault at once (syntax, undefined names, tsc, php -l, go vet, broken JSON / YAML,
missing local files, secrets). Weak places by data flow: `code-review/scan <folder>`. The tests of every runner: `code-review/run_tests <folder>` (pytest, npm, go, cargo, phpunit,
dotnet, gradle; each failing test with its place). Other linters the project set up (`npx eslint .`, `phpstan`), dependency audits (`npm audit --omit=dev`, `pip-audit` if
installed, `composer audit`). Report their real output.

## 3. Read the code for
- Correctness: wrong conditions, off-by-one, unhandled None/null, race conditions, error paths that swallow errors,
  resources not closed.
- Security: SQL/command/template injection, XSS, path traversal, SSRF, missing auth checks, secrets in code or
  logs, weak crypto, unsafe deserialization, CORS and cookie settings, file upload validation.
- Performance: N+1 queries, work in loops, missing indexes, blocking calls in async code, large payloads.
- Maintainability only when it causes bugs (duplicated logic that diverged, dead code paths).
Security as the main question: `use_skill security`. Only for the user's own code and servers.
Before you call a changed function wrong or right, look at who uses it (`impact`) and what it really is (`symbols`).
A large change with parts that have nothing to do with each other: when other models are set up, hand each part to a
`team` member with role=reviewer and check every finding yourself before it goes into the report.

## 4. Report
A table sorted by severity (critical, high, medium, low): file:line, problem, concrete failure scenario, fix.
Then fix the approved ones (or all in full access when the user asked to fix), rerun the checks and show the result.
