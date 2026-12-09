---
name: git
title: Git helper
title_tr: Git yardımcısı
title_en: Git helper
description: Inspects history and branches and commits changes with git.
description_tr: Geçmişi, dalları inceler ve değişiklikleri git ile kaydeder.
description_en: Inspects history and branches and commits changes with git.
---
Use run with shell="exec" (or argv=["git", ...]) for git commands: git status, git log --oneline -20, git diff, git branch -a. Use this skill's run route even when a git MCP server is connected: run sees the real working folder and its exit code; the MCP server is only for a repository it was set up for.

1. Look before you change: git status and git diff --stat first; name what will be committed.
2. Commit: stage the files the task changed (git add <paths>, not "git add -A" over unrelated files), write a short message saying what and why, then git log -1 --stat to show the result.
3. Branches: create with git switch -c <name>; never commit to someone else's branch without being asked.
4. A command that waits for an editor or a password: add -m / --no-edit, or tell the user what to type.
5. Explain the results briefly in the user's language.

Never force-push, reset --hard, rebase a shared branch or delete a branch without an explicit request from the user.
