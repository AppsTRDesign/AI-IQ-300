---
name: git
area: code
short: history, commits, issues, pull requests, release notes
with: code-review=look the changes over first
title: Git and GitHub
title_tr: Git ve GitHub
title_en: Git and GitHub
description: Inspects history and branches and commits; on GitHub reads issues, fixes them on a branch, runs the tests, opens a pull request and answers reviews. Asks before pushing, merging or deleting.
description_tr: Geçmişi ve dalları inceler, değişiklikleri kaydeder; GitHub'da sorunları okur, ayrı dalda çözer, testleri çalıştırır, çekme isteği açar ve yorumları yanıtlar. Göndermeden, birleştirmeden ve silmeden önce sorar.
description_en: Inspects history and branches and commits; on GitHub reads issues, fixes them on a branch, runs the tests, opens a pull request and answers reviews. Asks before pushing, merging or deleting.
tools: run, mcp, read_file, write_file, edit_file, list_dir, search_code, delete_file, todo
aliases: github
title_de: Git und GitHub
description_de: Untersucht Verlauf und Branches und committet; liest auf GitHub Issues, behebt sie auf einem Branch, testet, öffnet Pull Requests und beantwortet Reviews. Fragt vor Push, Merge und Löschen.
title_fr: Git et GitHub
description_fr: Examine l'historique et les branches et valide ; sur GitHub lit les tickets, les corrige sur une branche, lance les tests, ouvre une pull request et répond aux revues. Demande avant de pousser, fusionner ou supprimer.
title_pt: Git e GitHub
description_pt: Examina o histórico e os branches e faz commit; no GitHub lê issues, corrige-as num branch, corre os testes, abre um pull request e responde às revisões. Pergunta antes de enviar, fundir ou apagar.
title_ar: Git وGitHub
description_ar: يفحص السجل والفروع ويحفظ التغييرات؛ وعلى GitHub يقرأ المشكلات ويصلحها في فرع ويشغّل الاختبارات ويفتح طلب سحب ويرد على المراجعات. يسأل قبل الدفع أو الدمج أو الحذف.
title_ja: Git と GitHub
description_ja: 履歴とブランチを調べてコミットし、GitHub では Issue を読み、ブランチで直し、テストし、プルリクエストを開き、レビューに答えます。プッシュ、マージ、削除の前に確認します。
title_zh: Git 与 GitHub
description_zh: 查看历史和分支并提交；在 GitHub 上阅读 issue，在分支上修复，运行测试，打开拉取请求并回复评审。推送、合并或删除前先询问。
---
Local work goes through `run` with shell="exec" (or argv=["git", ...]): it sees the real folder and the exit code. A git MCP server is only for the repository it was set up for.

## Always ask first (the exact action in the question)
push; create, merge or close a pull request; create or delete a branch on GitHub or a repository; comments or issues in the user's name. Never without a clear request: force-push, `reset --hard`, rebase of a shared branch, deleting a branch. Reading, searching and local commits need no question.

## Commit
1. `git/state <folder>` first (branch, ahead / behind, what is staged, changed, new, large files, conflicts, what is under way); name what will be committed.
   `git/leaks <folder> --staged` before a commit, `git/check_all <folder>` when code changed.
2. Stage the files this task changed (`git add <paths>`, not `-A` over other people's work), a short message that says what and why, then `git log -1 --stat`.
3. New branch: `git switch -c <name>`. Never commit to someone else's branch unasked.
4. A command that waits for an editor or a password: `-m` / `--no-edit`, or tell the user what to type.

## Release notes
`git/changelog <folder> [--from v1.2.0]` groups the commits since the last tag and proposes the next version; rewrite its lines for the people who use the program.

## GitHub: the way in
GitHub is reached through the `mcp` tool, server `github` (set up in Settings > Connections). When that server is
not connected, use the GitHub CLI with `run` instead when `gh auth status` succeeds: `gh issue list`, `gh issue view
<n>`, `gh pr list`, `gh pr view <n> --comments`, `gh pr create --title .. --body ..`, `gh api ...`. Only when neither
works, tell the user to connect GitHub in Settings > Connections or sign in with `gh auth login` in their own
terminal - never ask for a token in the chat.

## GitHub: where you are
- `git/state` gives owner/repo and the branch.
- mcp github `get_me` (who is signed in), `list_issues` / `issue_read`, `list_pull_requests` / `pull_request_read`;
  code on GitHub: the `mcp` tool with server github and its own `search_code` (the built-in search_code tool searches
  only the local folder - never the remote repository).

## GitHub: an issue or a change up to the pull request
1. Read the issue (issue_read) and the code it touches; write the plan with todo.
2. Start from an up-to-date default branch: `git fetch origin`, `git switch -c aiiq/<short-topic> origin/<default>`.
   Never work directly on main/master.
3. Make the change, run the project's tests / build and fix until they pass.
4. `git add <the changed files>`, `git commit -m "<what and why>"` (mention `Fixes #<n>` for an issue).
5. Ask the user before `git push -u origin <branch>`; after the yes push it and open the PR with mcp github
   `create_pull_request` (title, body: what changed, how it was tested, `Fixes #<n>`; draft when unsure).
6. Review comments: `pull_request_read` (comments / reviews), fix, commit, push to the same branch, answer with
   `add_reply_to_pull_request_comment`.
