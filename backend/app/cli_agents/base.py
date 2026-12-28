"""The contract one subscription CLI agent fulfils (2026-12-15).

Each program the app can run as a chat's main model or as a sub-agent (Codex CLI, Claude Code, Antigravity CLI ...) is
ONE subclass of CliAgent in its own module of this package. Everything that differs between the programs lives there:
where it is installed, how its sign-in / models / version are read, the command lines of a main-model turn and of a
sub-agent run, how its event stream becomes the chat's text and steps, how it reports tokens, how its session is
compressed, how it signs in and out, and its plan quota. The shared code (external_agents.py, agents/external_main.py,
agent_bridge.py) only calls these methods.

Adding a program: write a module with a CliAgent subclass and list it in cli_agents/__init__.py. Nothing else in the
app names a program (the settings screen, the model picker, the quota screen and the bridge follow the registry).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

EFFORT_LEVELS = ("minimal", "low", "medium", "high", "xhigh", "max", "ultra")  # the ones the effort menu names
NO_WINDOW = 0x08000000 if os.name == "nt" else 0  # child processes without a console window on Windows
# A PowerShell error record in a command's output: the command really failed (e.g. "'rg' is not recognized").
PS_ERROR = ("error", "exception", "fail", "traceback", "not recognized", "cannot", "not found", "denied", "invalid",
            "hata", "başarısız", "assert")  # any of these keeps the step an error: a real failure is never hidden


def quiet_exit(code, output: str) -> bool:
    """Exit 1 with output and no error record: PowerShell sets $? false when a command silenced with
    -ErrorAction SilentlyContinue found nothing (2026-12-16: `Get-Content AIIQ.md; Get-Command node,python
    -ErrorAction SilentlyContinue` printed everything and was shown as "Command failed"). Such a step is done."""
    out = (output or "").strip()
    return os.name == "nt" and code == 1 and bool(out) and not any(e.lower() in out.lower() for e in PS_ERROR)


def _remove(paths) -> int:
    """Files and folders of one session, named by its exact id; what is held open stays for the program itself."""
    import shutil
    n = 0
    for p in paths:
        try:
            shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
            n += 1
        except OSError:
            continue
    return n


class CliAgent:
    id = ""  # short id used everywhere ("codex")
    name = ""  # shown name ("Codex CLI")
    pid = ""  # the model picker's provider id ("codex-cli"): main-model ids are "<pid>:<model>"
    aliases: tuple[str, ...] = ()  # other names the external_agent tool accepts ("claude-code", "antigravity")
    named = ""  # regex part matching the program's name in a user's message (orchestrator opens the tool)
    efforts: list[str] = []  # effort levels the program takes
    # how a main-model turn gets its prompt: "stdin" (no command-line limit) or "arg" (the argument after -p)
    prompt_via = "stdin"
    # True when the app's system text goes at the head of the first prompt (no system-prompt flag of its own)
    system_in_prompt = False
    # True when the program streams from the first token (Claude Code): each request's reading and writing time is
    # measured apart; otherwise the whole request is model time and Turn.fit splits it over the turn
    streams_tokens = False
    # True when what the user writes meanwhile reaches it at its own next step (Claude Code: hooks, Codex: turn/steer);
    # otherwise only with the result of one of the app's tools
    hears_steps = False
    default_window = 200_000  # context window shown before the program reported one
    # True when its own command tool is refused outside Full access (print mode cannot ask): told to use the app's run
    needs_run_tool = False

    # ---- installation, version, sign-in, models
    def candidates(self, home: Path, local: str, roaming: str) -> list[str]:
        """Usual install places, best first (the path set in Settings is tried before these)."""
        return []

    async def probe(self, path: str, row: dict, run_short) -> None:
        """Fill row with signed_in, login (text), models, default_model, efforts (version is read before)."""

    def models_known_window(self, model_id: str) -> int | None:
        """A model's window when the program reports none before a run (picker badge)."""
        return None

    # ---- command lines
    def sub_argv(self, path: str, prompt: str, cwd: str, write: bool, model: str, effort: str,
                 out_file: str, structured: bool = False, bridge=None) -> list[str]:
        """One non-interactive sub-agent run (external_agent tool): read-only unless write. structured: the program
        writes JSON (its answer and its token usage), read by sub_line; otherwise plain text."""
        raise NotImplementedError

    def sub_line(self, line: str, acc: dict) -> str:
        """One stdout line of a structured sub-agent run: keeps the answer / usage / session / error in acc and
        returns the readable part shown in the Processes panel ("" hides the line). Not JSON: shown as it is."""
        return line

    def main_argv(self, path: str, model: str, effort: str, mode: str, cwd: str, bridge, resume: str,
                  system: str) -> list[str]:
        """One main-model turn with the app's MCP bridge; resume = the program's session id (or "")."""
        raise NotImplementedError

    # A write run has a command tool of its own. False: the app lends its run tools instead (each command passes the app's
    # own rules and approvals); without them a team member wrote 22 tests and could not run one (finding 359).
    sub_shell = True

    def no_shell(self, argv: list[str]) -> list[str]:
        """The same command line without the program's own command tool: the chat's commands run at another place, through
        the app's run tool (places.py). Programs without such a switch are told so in their prompt."""
        return argv

    def child_env(self, env: dict, cfg: dict) -> None:
        """Program-specific variables of every run (cfg: its Settings > Subscription agents entry)."""

    def attach_images(self, argv: list[str], pics: list[str]) -> bool:
        """Pass attached pictures on the command line; False: the prompt names them for the file tool instead."""
        return False

    async def prepare(self, path: str, bridge, env: dict) -> None:
        """Before a main-model turn starts (register the bridge where the program reads MCP servers, env)."""

    def sub_result(self, info, out_file: str, acc: dict | None = None) -> str:
        """A sub-agent's final answer: what sub_line kept, else its output tail."""
        if acc and acc.get("text"):
            return acc["text"].strip()
        return "\n".join(ln for ln in info.tail if not ln.startswith("[stderr]")).strip()

    @staticmethod
    def muse(acc: dict, text, gap: str = "\n") -> None:
        """More of what the program thinks or says between its steps, for the live card; the reader takes it out again."""
        if isinstance(text, str) and text:
            acc["mind"] = (acc.get("mind", "") + text + gap)[-4000:]

    @staticmethod
    def _json(line: str) -> dict | None:
        if not line.startswith("{"):
            return None
        try:
            ev = json.loads(line)
        except ValueError:
            return None
        return ev if isinstance(ev, dict) else None

    # ---- the event stream of a main-model turn (one JSON object per line)
    def parse(self, turn, ev: dict) -> None:
        """Turn one event into the chat's live text / steps / usage (turn: external_main._Turn)."""
        raise NotImplementedError

    def turn_usage(self, raw: dict, prev: dict | None) -> tuple[dict, dict | None]:
        """This turn's tokens {input, fresh, cached, cache_write, output, reasoning} and the running totals to keep
        (None when the program reports each run's own usage)."""
        return {}, None

    def request_meter(self, session_id: str) -> dict:
        """Extra facts about the last request read from the program's own files (Codex rollout): used, window,
        first (the session's first request), quota_5h / quota_week and their resets."""
        return {}

    # ---- compression of the program's own session
    def compress_argv(self, path: str, session_id: str, model: str, ask: str) -> tuple[list[str], bytes]:
        """The run that compacts (Claude Code /compact) or summarizes the session: (argv, stdin)."""
        raise NotImplementedError

    compacts_itself = False  # True: the session is compacted in place; False: the summary starts a new session

    def compress_event(self, ev: dict, acc: dict) -> None:
        """Collect the compression run's answer: acc["text"], acc["error"]."""

    # ---- sign in / out
    def login_argv(self, path: str, remote: bool) -> list[str]:
        raise NotImplementedError

    def login_paste(self, remote: bool) -> bool:
        """The user pastes a code back into the waiting program."""
        return False

    login_code = None  # compiled regex of a one-time code the program prints (device sign-in), or None

    def logout_argv(self, path: str) -> list[str]:
        raise NotImplementedError

    def login_fallback(self, path: str, env: dict) -> bool:
        """A sign-in that failed without a link: open the program's own screen instead. True when it did."""
        return False

    # ---- plan quota (5-hour / weekly windows), as the program reports it
    async def quota(self, run_short, find) -> dict:
        return {}

    async def account(self, path: str, run_short) -> dict:
        """Who is signed in, as the program itself says: {"account": e-mail or name, "tier": the plan's name}; {} when unknown.
        Shown on this computer only."""
        return {}

    quota_costs_request = False  # True: reading the quota costs a tiny request (only on the user's Sync)

    # ---- helpers
    @staticmethod
    def rel(root: Path, path: str) -> str:
        """A path of the program's tool relative to the chat folder when it is inside it."""
        try:
            return str(Path(path).relative_to(root)) if path and Path(path).is_absolute() else path
        except ValueError:
            return path


def _brief(name, args) -> str:
    """'Read src/app.py', 'Bash npm test': a sub-agent's tool call as one short line (team cards, the process tail)."""
    args = args if isinstance(args, dict) else {}
    if (srv := args.get("server") or args.get("ServerName")) and (one := args.get("tool") or args.get("ToolName")):  # which server's which tool
        return f"{name or 'tool'} {srv} · {one}"[:200]
    if str(name or "").endswith("team_message") and args.get("text"):  # to whom, a tab, and what: the card showed only "Can" (finding 1425)
        return f"{name} {' '.join(str(args.get('to') or '').split())[:60]}\t{' '.join(str(args['text']).split())[:1500]}"
    what = next((str(args[k]) for k in ("file_path", "path", "Path", "AbsolutePath", "TargetFile", "command", "CommandLine", "pattern",
                                         "url", "Url", "query", "Query", "description", "name", "to", "code", "text", "content") if args.get(k)), "")
    return f"{name or 'tool'} {' '.join(what.split())[:140]}".strip()
