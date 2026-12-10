---
name: github
title: GitHub work (issues, branches, pull requests)
title_tr: GitHub çalışması (issue, dal, pull request)
title_en: GitHub work (issues, branches, pull requests)
description: Works on GitHub through the connected GitHub MCP server (or the gh CLI when no server is connected), like Codex: reads issues, fixes them on a new branch, runs the tests, opens a pull request and answers review comments; asks before pushing, merging or deleting.
description_tr: Bağlı GitHub MCP sunucusu (sunucu yoksa gh CLI) ile Codex gibi çalışır: issue'ları okur, yeni bir dalda düzeltir, testleri çalıştırır, pull request açar ve inceleme yorumlarını yanıtlar; push, merge ve silme öncesi onay ister.
description_en: Works on GitHub through the connected GitHub MCP server (or the gh CLI when no server is connected), like Codex: reads issues, fixes them on a new branch, runs the tests, opens a pull request and answers review comments; asks before pushing, merging or deleting.
tools: mcp, run, read_file, write_file, edit_file, list_dir, search_code, todo, delete_file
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
