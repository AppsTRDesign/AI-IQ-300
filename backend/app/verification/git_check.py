"""git commands run through run: the repository afterwards shows what the command claims.

  git commit            a new commit exists (HEAD moved)                       GIT_NO_NEW_COMMIT
  git checkout -b X /   the current branch is X                               GIT_WRONG_BRANCH
  git switch [-c] X
  git add / commit      no secret file (.env, private keys, credentials) newly tracked   GIT_SECRET_TRACKED

prepare() takes the "before" picture (None when the command has no git part or the folder is not a repository)."""
from __future__ import annotations

import re
import shlex
import subprocess
from pathlib import Path

from .core import Finding, Result

SECRET = re.compile(r"(?:^|/)(?:\.env(?:\.(?!example$|sample$|template$|dist$)[\w.-]+)?|id_(?:rsa|dsa|ecdsa|ed25519)"
                    r"|[^/]+\.(?:pem|key|p12|pfx)|credentials\.json|secrets\.json|\.npmrc|\.pypirc)$", re.I)
SPLIT = re.compile(r"&&|\|\||;|\|")


def _git(root: Path, *args: str) -> str | None:
    try:
        p = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=20,
                           encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout.strip() if p.returncode == 0 else None


def parts(command: str) -> list[list[str]]:
    """The git invocations of a command line, as argument lists after 'git' (options before the subcommand dropped)."""
    out = []
    for seg in SPLIT.split(command or ""):
        try:
            words = shlex.split(seg.strip(), posix=True)
        except ValueError:
            words = seg.split()
        if not words or Path(words[0]).name.lower() not in ("git", "git.exe"):
            continue
        rest, i = words[1:], 0
        while i < len(rest) and rest[i].startswith("-"):  # git -C dir / -c k=v
            i += 2 if rest[i] in ("-C", "-c") else 1
        if i < len(rest):
            out.append(rest[i:])
    return out


def _tracked(root: Path) -> set:
    return set((_git(root, "ls-files") or "").splitlines())


def prepare(root: Path, command: str) -> dict | None:
    calls = parts(command)
    if re.search(r"\bgit(?:\.exe)?\s+(?:-c\s+\S+\s+)*(?:-C\s|--git-dir|--work-tree)|(?:^|[;&|(\n])\s*(?:cd|chdir|pushd|set-location|sl)\s", command or "", re.M) and "cd ." != (command or "").strip():
        return None  # it works in another folder than the one looked at here: "no new commit" was said of a commit that stood (2026-12-26)
    if not calls or _git(root, "rev-parse", "--is-inside-work-tree") != "true":
        return None
    return {"head": _git(root, "rev-parse", "HEAD"), "branch": _git(root, "branch", "--show-current"),
            "branches": set((_git(root, "branch", "--format=%(refname:short)") or "").splitlines()),
            "tracked": _tracked(root), "calls": calls}


def _wanted_branch(call: list[str], branches: set) -> str | None:
    sub, args = call[0], call[1:]
    for flag in ("-b", "-B", "-c", "-C", "--create", "--force-create"):
        if flag in args and args.index(flag) + 1 < len(args):
            return args[args.index(flag) + 1]
    plain = [a for a in args if not a.startswith("-")]
    if "--" in args or not plain:
        return None
    if sub == "switch" or (sub == "checkout" and plain[0] in branches):
        return plain[0]
    return None


def verify(root: Path, command: str, ok: bool, before: dict | None) -> Result:
    target = (command or "").strip()[:120]
    if not before:
        return Result.of("git", [], not_checked=["git state (no repository or no git part)"], target=target)
    findings, checked = [], []
    head, branch = _git(root, "rev-parse", "HEAD"), _git(root, "branch", "--show-current")
    last = next((c for c in reversed(before["calls"]) if c[0] in ("checkout", "switch") and _wanted_branch(c, before["branches"])), None)  # where it ends counts
    for call in before["calls"]:
        sub = call[0]
        if sub == "commit" and not {"--dry-run", "-h", "--help"} & set(call):
            if head == before["head"]:
                findings.append(Finding("GIT_NO_NEW_COMMIT", "error", "a new commit", f"HEAD still {str(head)[:10]}",
                                        "the commit made no new commit (nothing staged, a hook refused it, or it "
                                        "failed) - HEAD did not move"))
            else:
                checked.append("new commit")
        elif call is last and (want := _wanted_branch(call, before["branches"])):
            if branch != want:
                findings.append(Finding("GIT_WRONG_BRANCH", "error", want, str(branch or "detached HEAD"),
                                        f"the current branch is '{branch or 'detached HEAD'}', not '{want}'"))
            else:
                checked.append(f"on branch {want}")
    if any(c[0] in ("add", "commit", "stage") for c in before["calls"]):
        new = sorted(p for p in _tracked(root) - before["tracked"] if SECRET.search(p))
        if new:
            findings.append(Finding("GIT_SECRET_TRACKED", "warning", "no secret files tracked", ", ".join(new[:5]),
                                    f"secret file(s) now tracked by git: {', '.join(new[:5])} - remove them with "
                                    "`git rm --cached` and add them to .gitignore"))
        else:
            checked.append("no secret file tracked")
    return Result.of("git", findings, facts={"head": head, "branch": branch}, checked=checked, target=target)
