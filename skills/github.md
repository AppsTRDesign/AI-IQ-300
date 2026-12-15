---
name: github
title: GitHub work (issues, branches, pull requests)
title_tr: GitHub çalışması (issue, dal, pull request)
title_en: GitHub work (issues, branches, pull requests)
description: Works on GitHub through the connected GitHub MCP server (or the gh CLI when no server is connected), like Codex: reads issues, fixes them on a new branch, runs the tests, opens a pull request and answers review comments; asks before pushing, merging or deleting.
description_tr: Bağlı GitHub MCP sunucusu (sunucu yoksa gh CLI) ile Codex gibi çalışır: issue'ları okur, yeni bir dalda düzeltir, testleri çalıştırır, pull request açar ve inceleme yorumlarını yanıtlar; push, merge ve silme öncesi onay ister.
description_en: Works on GitHub through the connected GitHub MCP server (or the gh CLI when no server is connected), like Codex: reads issues, fixes them on a new branch, runs the tests, opens a pull request and answers review comments; asks before pushing, merging or deleting.
tools: mcp, run, read_file, write_file, edit_file, list_dir, search_code, todo, delete_file
title_de: GitHub-Arbeit (Issues, Branches, Pull Requests)
description_de: Arbeitet auf GitHub über den verbundenen GitHub-MCP-Server (oder die gh-CLI, wenn kein Server verbunden ist), wie Codex: liest Issues, behebt sie in einem neuen Branch, führt die Tests aus, öffnet einen Pull Request und beantwortet Review-Kommentare; fragt vor Push, Merge oder Löschen.
title_fr: Travail sur GitHub (issues, branches, pull requests)
description_fr: Travaille sur GitHub via le serveur MCP GitHub connecté (ou la CLI gh si aucun serveur n'est connecté), comme Codex : lit les issues, les corrige sur une nouvelle branche, lance les tests, ouvre une pull request et répond aux commentaires de revue ; demande avant de pousser, fusionner ou supprimer.
title_pt: Trabalho no GitHub (issues, branches, pull requests)
description_pt: Trabalha no GitHub pelo servidor MCP do GitHub conectado (ou pela CLI gh quando não há servidor), como o Codex: lê issues, corrige-as em um novo branch, roda os testes, abre um pull request e responde aos comentários de revisão; pergunta antes de enviar, mesclar ou excluir.
title_ar: العمل على GitHub (المشكلات، الفروع، طلبات الدمج)
description_ar: يعمل على GitHub عبر خادم GitHub MCP المتصل (أو أداة gh عند عدم اتصال خادم)، مثل Codex: يقرأ المشكلات ويصلحها في فرع جديد ويشغّل الاختبارات ويفتح طلب دمج ويرد على تعليقات المراجعة؛ ويسأل قبل الدفع أو الدمج أو الحذف.
title_ja: GitHub 作業(Issue、ブランチ、プルリクエスト)
description_ja: 接続された GitHub MCP サーバー(サーバーがない場合は gh CLI)を通じて Codex のように GitHub で作業します。Issue を読み、新しいブランチで修正し、テストを実行し、プルリクエストを開いてレビューコメントに返信します。プッシュ、マージ、削除の前には確認します。
title_zh: GitHub 工作(Issue、分支、拉取请求)
description_zh: 像 Codex 一样通过已连接的 GitHub MCP 服务器(未连接服务器时使用 gh CLI)在 GitHub 上工作:阅读 issue,在新分支上修复,运行测试,创建拉取请求并回复审查评论;推送、合并或删除前会先询问。
---
GitHub is reached through the `mcp` tool, server `github` (set up in Settings > Connections). When that server is
not connected, use the GitHub CLI with `run` instead when `gh auth status` succeeds: `gh issue list`, `gh issue view
<n>`, `gh pr list`, `gh pr view <n> --comments`, `gh pr create --title .. --body ..`, `gh api ...`. Only when neither
works, tell the user to connect GitHub in Settings > Connections or sign in with `gh auth login` in their own
terminal - never ask for a token in the chat. Local work happens in the project folder with git (`run`,
shell="exec").

## Find out where you are
- `git remote get-url origin` gives owner/repo; `git status`, `git branch --show-current`.
- mcp github `get_me` (who is signed in), `list_issues` / `issue_read`, `list_pull_requests` / `pull_request_read`;
  code on GitHub: the `mcp` tool with server github and its own `search_code` (the built-in search_code tool searches
  only the local folder - never the remote repository).

## Work on an issue or a change (the Codex flow)
1. Read the issue (issue_read) and the code it touches; write the plan with todo.
2. Start from an up-to-date default branch: `git fetch origin`, `git switch -c aiiq/<short-topic> origin/<default>`.
   Never work directly on main/master.
3. Make the change, run the project's tests / build and fix until they pass.
4. `git add -A`, `git commit -m "<what and why>"` (mention `Fixes #<n>` for an issue).
5. Ask the user before `git push -u origin <branch>`; after the yes push it and open the PR with mcp github
   `create_pull_request` (title, body: what changed, how it was tested, `Fixes #<n>`; draft when unsure).
6. Review comments: `pull_request_read` (comments / reviews), fix, commit, push to the same branch, answer with
   `add_reply_to_pull_request_comment`.

## Always ask first (exact action in the question)
push, create/merge/close a pull request, create/delete a branch or repository, delete_file, push_files,
update_pull_request_branch, write comments or issues in the user's name. Reading, searching and local commits need
no approval. Never force-push, never rewrite published history, never merge your own PR without an explicit yes.
