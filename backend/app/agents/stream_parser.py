"""Splits a model's streamed text into visible text, hidden thinking and tool calls, so tool payloads never leak
into the chat. Besides our own tag protocol it recognizes the textual tool-call formats local models emit when the
server does not convert them into native tool calls:

  <tool name="write_file" path="a.py">...</tool>                                   (AI IQ 300 tag protocol)
  <function=write_file><parameter=path>a.py</parameter>...</function>             (Qwen3-Coder XML)
  <tool_call>{"name": "write_file", "arguments": {...}}</tool_call>               (Hermes / Qwen JSON)
"""
from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass

# opener -> closer; longer/more specific openers first
DSML = "｜DSML｜"  # DeepSeek's markup: <｜DSML｜invoke name="x"><｜DSML｜parameter name="k" string="true">v</｜DSML｜parameter>
TAGS = [(f"<{DSML}invoke ", f"</{DSML}invoke>"),
        ("<tool_call>", "</tool_call>"), ("<function=", "</function>"), ("<tools ", "</tools>"), ("<tools=", "</tools>"),
        ("<tool=", "</tool>"), ("<tool ", "</tool>"), ("<tool>", "</tool>"),
        ("<think>", "</think>"), ("<thinking>", "</thinking>"), ("<reasoning>", "</reasoning>"),
        ("<|channel|>analysis<|message|>", "<|end|>"),  # gpt-oss (harmony) reasoning channel
        ("<|channel|>commentary to=", "<|call|>"),  # gpt-oss (harmony) tool call written as text
        ("<|tool_call_begin|>", "<|tool_call_end|>"),  # Kimi K2: functions.NAME:0<|tool_call_argument_begin|>{json}
        ("<|content_invoke_tool_json|>", "<|end_message|>"),  # Inkling: {"name": "x", "args": {json}}
        ("<|tool_call>", "<|tool_call|>"),  # Gemma-style: <|tool_call>call:NAME{args}<tool_call|> (closer variants: GEMMA_END)
        ('<invoke name="', "</invoke>")]  # MiniMax M2: <invoke name="x"><parameter name="k">v</parameter></invoke>
GEMMA_OPEN = "<|tool_call>"
GEMMA_END = re.compile(r"<\|?/?tool_call\|>")
HARMONY_RUN = re.compile(r"(?:<\|\w+\|>[\w .=]*)*(?:<\|?\w*\|?)?")  # complete or partial control-token run
THINK_OPENERS = {"<think>", "<thinking>", "<reasoning>", "<|channel|>analysis<|message|>"}
# Closing tags without an opener, and harmony control tokens around the final answer: never shown.
# Also the pieces of other call formats that a model leaves around its text (seen in notes: "...doğruluyorum.
# </parameter>", a note that was only "</tool>", DeepSeek's <｜DSML｜function_calls> wrapper).
STRAY = re.compile(r"<system>[^<\n]{0,60}</system>|</?system>|</?tool_call>|</function>|<\|start\|>assistant|<\|channel\|>\w+(?: to=[\w.]+)?"
                   r"(?:\s*<\|constrain\|>\w+)?<\|message\|>|<\|(?:end|return|start|call)\|>"
                   r"|</parameter>|<parameter=[\w.-]+>|</tools?>|</?tool_batch>|</?arg_(?:key|value)>|</?invoke\b[^>\n]{0,80}>"
                   r"|</?｜DSML｜[\w]*[^>\n]{0,80}>|<｜[\w▁ ]{1,40}｜>"
                   # Kimi K2 section markers, MiniMax's wrapper, Llama 3's python tag / end-of-message tokens
                   r"|<\|tool_calls_section_(?:begin|end)\|>|</?[\w-]+:tool_calls?>|<\|python_tag\|>|<\|e[om]t?_id\|>"
                   # Chat-template tokens of other families left in the text (Nemotron: "<|close|>think<|sep|>
                   # <|close|>message<|sep|>" at the end of a note), with the role word the token names
                   r"|<\|(?:message_(?:model|user|system|tool)|content_[a-z_]{2,30}|end_message)\|>"
                   r"|<\|(?:close|sep|open|im_start|im_end|im_sep|eot|eos|bos|endoftext|end_of_turn|start_of_turn)\|>"
                   r"(?:think|message|assistant|user|system|model)?")
# A reasoning closer with no opener: the template opened the block in the prompt (DeepSeek-R1 / QwQ style), so
# everything shown before it was reasoning.
LONE_CLOSE = re.compile(r"</(?:think|thinking|reasoning)>")
# key="value" or key='value' (models copy the args='[...]' style of the examples; single-quoted values were
# dropped, so a call like mcp arguments='{...}' reached the tool with no arguments at all)
# A JSON list written without quotes (argv=["git","log","-3"], seen live) is taken as well: dropped, run got no
# command at all.
# A JSON object the same way (arguments={"owner": "x"}): runs to the last brace on the line.
# A value with no quotes at all (<tool name=todo>, <tool name=run shell=python>, benchmark 2026-12-10: "Malformed tool
# call" twice and a lost turn) runs to the next space or the tag's end; a trailing "/" of "/>" is not part of it.
ATTR = re.compile(r'(?<!\w)(\w+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|(\[[^\]\n<>]*\])|(\{[^\n<>]*\})'
                  r'|([^\s"\'<>=\[{][^\s"\'<>]*?)(?=\s|/?>|/?$))')


def attrs(text: str) -> dict:
    return {k: html.unescape(a or b or c or d or e) for k, a, b, c, d, e in ATTR.findall(text or "")}


def tool_attrs(text: str) -> tuple[str, dict]:
    """(tool name, arguments) of a <tool name="x" ...> head. The first name= is the tool; a second name= is the tool's
    own argument: <tool name="wsl_env" action="db" name="task_tracker"> was read as a call of an unknown tool
    "task_tracker", eight times in a row, until the model gave up (Nemotron 3 Ultra 550B, live 2026-12-04)."""
    name, args = "", {}
    for k, a, b, c, d, e in ATTR.findall(text or ""):
        v = html.unescape(a or b or c or d or e)
        if k == "name" and not name:
            name = v
        else:
            args[k] = v
    return name, args


# Arguments that hold a whole file, an edit or a command. Weak models put them into the opening tag as an attribute
# (<tool name="write_file" path="a.js" content="...">) instead of between the tags. Such a value holds quotes and
# '>' of its own (SVG, HTML, arrow functions): read like a short attribute it ended at the first quote, the rest
# became the body, and every write of app.js stopped at  cart: '<svg viewBox=  (seen live, a dozen times in a row).
BIG_ATTRS = ("content", "edits", "command", "code", "old", "new", "items", "text", "body", "patch", "diff",
             "old_string", "new_string", "search", "replace", "script", "html", "markdown", "query")
_BIG_OPEN = re.compile(r'^<([\w.-]+)((?:\s+[\w.-]+\s*=\s*(?:"[^"\n]*"|\'[^\'\n]*\'))*)\s+(' + "|".join(BIG_ATTRS)
                       + r')\s*=\s*(["\'])', re.S)
_TAIL_ATTR = re.compile(r'\s+([\w.-]+)\s*=\s*(?:"([^"\n]{0,300})"|\'([^\'\n]{0,300})\')\s*$')
_PAIR_SPLIT = re.compile(r'(["\'])\s+(new|new_string|replace|replacement|updated|after)\s*=\s*(["\'])', re.S)


def _unescape_big(value: str, quote: str) -> str:
    """A value written with JSON-style escapes (one long line with \\n in it) becomes real text again."""
    if "\n" not in value and ("\\n" in value or "\\t" in value):
        value = (value.replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\t", "\t")
                 .replace("\\" + quote, quote).replace("\\\\", "\\"))
    elif quote == '"' and '"' not in value and "&quot;" in value:
        value = value.replace("&quot;", '"')
    return value


# An opening tag whose short attributes all closed on one line, followed (only whitespace between) by the next call:
# the model never wrote </tool> for the first one. Read as one block, the first call's last attribute ran to the end of
# the second (research query="Kozan hava durumu\">\n<tool name=\"todo" was searched on the web, seen live).
# A value may also be a bare JSON list or object on the same line: <tool name="run" argv=["git", "init"]> followed by
# the next call swallowed every later call of the reply into the first one's body, unrun (nemotron-3-ultra on NVIDIA:
# no .gitignore, no commit, 20 turns spent finding out why).
_OPEN_LINE = re.compile(r'<tools?\s+name\s*=\s*"[\w.-]+"'
                        r'(?:\s+[\w.-]+\s*=\s*(?:"[^"\n]*"|\'[^\'\n]*\'|\[[^\]\n]*\]|\{[^\n]*?\}(?=[\s/>])))*\s*/?>')
_NEXT_CALL = re.compile(r'\s*<tools?\s+name\s*=\s*"[\w.-]+"')
_SHORT_BIG = ("query", "code", "command", "script", "search", "items")


def split_unclosed(block: str) -> tuple[str, str] | None:
    """(first call closed, the rest) when `block` is two calls, the first one left without its closing tag."""
    m = _OPEN_LINE.match(block)
    if not m or not _NEXT_CALL.match(block, m.end()):
        return None
    opening = block[:m.end()]
    return (opening if opening.endswith("/>") else opening + "</tool>"), block[m.end():].lstrip()


def _own_settings(tool: str) -> set[str] | None:
    """The settings this tool really has; None for a tool that is not known."""
    from ..tools.registry import TOOLS
    t = TOOLS.get(tool)
    return {*t.params, "append", "path", "all", "replace_all", "shell", "cwd", "timeout"} if t else None


def big_attr_call(raw: str) -> tuple[str, dict, str] | None:
    """(tag, args, body) of a tag whose big argument (content=, command=, old=/new= ...) was written as an attribute.
    The value runs to the last quote before the tag's end; short attributes after it (append="true") are kept."""
    m = _BIG_OPEN.match(raw.strip())
    if not m:
        return None
    tag, before, key, quote = m.group(1), m.group(2), m.group(3), m.group(4)
    rest = raw.strip()[m.end():]
    if rest.startswith(quote):
        return None  # content="" and the text between the tags: the ordinary parse is right
    body = ""
    rest = re.sub(r"\s*</(?:%s|tool|tools)>\s*$" % re.escape(tag), "", rest)
    # A real body after the opening tag (content="..." and then the file between the tags as well): the body wins
    # unless it is empty; the attribute value ends at the quote right before that '>'.
    tail: dict = {}
    if rest.rstrip().endswith("/>"):
        rest = rest.rstrip()[:-2]
    elif rest.rstrip().endswith(">"):
        rest = rest.rstrip()[:-1]
    else:
        close = rest.rfind(quote + ">")
        if close < 0:
            return None
        rest, body = rest[:close + 1], rest[close + 2:]
    # Only a setting of the tool is one: new="<link rel="stylesheet" href="<?= $base ?>style.css"> lost its href to the
    # call and the page was written with half a tag (2026-12-26)
    known = _own_settings(tool_attrs(before)[0] if tag in ("tool", "tools") else tag)
    while (t := _TAIL_ATTR.search(rest)) and t.start() > 0 and (known is None or t.group(1) in known):
        # peel short attributes written after the big one (append="true"); a value of the big one itself that looks
        # like one (fill="none" at the very end of an SVG) cannot be told apart and stays only if nothing else fits
        if not rest[:t.start()].rstrip().endswith(quote):
            break
        tail[t.group(1)] = t.group(2) if t.group(2) is not None else t.group(3)
        rest = rest[:t.start()]
    rest = rest.rstrip()
    if not rest.endswith(quote):
        return None
    value = rest[:-1]
    if tag in ("tool", "tools"):  # the first name= is the tool, a second one its own argument
        tname, args = tool_attrs(before)
        args = {"\0tool": tname, **args}
    else:
        args = attrs(before)
    args.update({k: html.unescape(v) for k, v in tail.items()})
    if key in ("old", "old_string", "search") and (p := list(_PAIR_SPLIT.finditer(value))):
        # old="..." new="...": both are big; the last  " new="  splits them
        cut = p[-1]
        args[key] = _unescape_big(value[:cut.start()], quote)
        old, new = args[key], _unescape_big(value[cut.end():], cut.group(3))
        end = quote + ">"  # the text's own last two marks and the call's are the same ones: written once, they belong to both
        if old.rstrip().endswith(end) and not new.rstrip().endswith(end) and new.count(quote) % 2 and not old.count(quote) % 2 and new.rfind("<") > new.rfind(">"):  # it stops inside a tag
            new += end
        args[cut.group(2)] = new
    else:
        if key in _SHORT_BIG and (nxt := re.search(r'["\']?\s*/?>?\s*<tools?\s+name\s*=\s*"', value)):
            # a search / script value that ran into the next call's tag: only what came before it is the value
            value = value[:nxt.start()].rstrip()
        args[key] = _unescape_big(value, quote)
    return tag, args, body
MAX_OPEN = max(len(o) for o, _ in TAGS)
# Families whose call form is a known one behind their own marks (their official templates, 2026-12-22): MiniMax M3
# writes "]<]minimax[>[" before every tag, Meta Muse "<atem:invoke", Tencent Hy4 "<tool_call:opensource>". The marks
# are single tokens no text contains; they are taken off as the reply streams and the form below them is read.
_MARKS = (("]<]minimax[>[<tool_call>", ""), ("]<]minimax[>[</tool_call>", ""), ("]<]minimax[>[", ""),
          ("<mm:think>", "<think>"), ("</mm:think>", "</think>"),
          # DeepSeek V4.1 puts a space after its mark; Gemma 4 and Mistral name their reasoning block differently
          (f"<{DSML} ", f"<{DSML}"), (f"</{DSML} ", f"</{DSML}"),
          ("<|channel>thought\n", "<think>"), ("<channel|>", "</think>"), ("[THINK]", "<think>"), ("[/THINK]", "</think>"),
          ("<atem:function_calls>", ""), ("</atem:function_calls>", ""), ("<atem:", "<"), ("</atem:", "</"),
          ("<tool_calls:opensource>", ""), ("</tool_calls:opensource>", ""),
          *((f"<{c}{t}:opensource>", f"<{c}{t}>") for t in ("tool_call", "arg_key", "arg_value", "think") for c in ("", "/")))
_MARK_MAX = max(len(m) for m, _ in _MARKS)
_MARK_HEADS = ("]<", "<mm", "</mm", "<at", "</at", "opensource>", f"{DSML} ", "channel", "THINK]")


def _child_tags(body: str) -> dict:
    """MiniMax M3 arguments: <path>a.py</path><edits><item><old>x</old></item></edits> -> {"path": .., "edits": [..]}"""
    out = {}
    for k, v in re.findall(r"<([\w.-]+)>(.*?)</\1>", body, re.S):
        inner = v.strip()
        if inner.startswith("<item>") and inner.endswith("</item>"):
            items = re.findall(r"<item>(.*?)</item>", inner, re.S)
            out[k] = [_child_tags(i) if re.match(r"\s*<([\w.-]+)>.*</\1>\s*$", i, re.S) else i for i in items]
        else:
            out[k] = v
    return out
CLOSERS = ("</tool_call>", "</function>", "</think>", "</thinking>", "</reasoning>")
STRAY_HEADS = ("</parameter>", "<parameter=", "</tool>", "</tools>", "<tool_batch>", "</tool_batch>", f"<{DSML}", f"</{DSML}", "</arg_", "<arg_",
               "</invoke", "<invoke", "<｜", "</minimax", "<minimax")
# Any short tag-shaped tail ("</minimax:", "<|tool_ca"): a vendor's call wrapper split between two chunks went to
# the chat in halves, STRAY never saw it whole (a note that was only "</minimax:tool_call>", nemotron on NVIDIA).
TAG_TAIL = re.compile(r"</?[A-Za-z_][\w:.|-]{0,40}$|<\|[\w|]{0,24}$|<\|\w{1,24}\|>\w{0,10}$")


@dataclass
class ToolCall:
    name: str
    args: dict
    body: str
    arguments: dict | None = None  # set for JSON/XML formats: full argument dict (split by the registry)


def _xml_function(raw: str) -> ToolCall | None:
    m = re.search(r"<function=([\w.-]+)>(.*?)(?:</function>|$)", raw, re.S)
    if not m:
        return None
    # Two spellings mixed: <parameter=edits> <parameter name="old">..</parameter> <parameter name="new">..</parameter>.
    # Read up to the first closer, "edits" was the old text alone and the new one was lost ("No edit found", cyber-coder
    # 2026-12-22). A block that opens with another block is only a wrapper.
    inner, wrapped = re.subn(r"<parameter=[\w.-]+>\s*(?=<parameter\s+name\s*=)", "", m.group(2))
    pat = r'<parameter(?:=|\s+name\s*=\s*")([\w.-]+)"?\s*>(.*?)</parameter>' if wrapped else (
        r"<parameter=([\w.-]+)>(.*?)</parameter>")
    params = {k: v[1:] if v.startswith("\n") else v for k, v in re.findall(pat, inner, re.S)}
    params = {k: v[:-1] if v.endswith("\n") else v for k, v in params.items()}
    return ToolCall(m.group(1), {}, "", params)


# P1 (FINDINGS2 §A, 2026-12-11): the Qwen3-Coder opener written in our tag style - the name quoted and/or attributes
# in the tag: <function="write_file" path="library/storage.py">...  <function=run shell=python>migrate.py, alone or
# inside <tool> / <tool_call>, closed by any of </function>, </tool>, </tool_call> in any order. The real XML dialect
# (<function=NAME> with <parameter=...> children) has neither and stays with _xml_function.
_FN_HEAD = re.compile(r'^(?:<tool(?:_call)?>\s*)?<function\s*=\s*(?:"([\w.-]+)"|\'([\w.-]+)\'|([\w.-]+))([^>]*)>', re.S)
_FN_TAIL = re.compile(r'(?:\s*</(?:function|tools?|tool_call)>)+\s*$')


def _normalize(raw: str) -> str:
    """Variants weak models write for our tag: <tools ="x">, <tool="x">, <tools name="x">...</tools>, and the mixed
    <function="x" key="v">body form (P1)."""
    if (m := _FN_HEAD.match(raw)) and (m.group(1) or m.group(2) or m.group(4).strip().rstrip("/")):
        # A local model (Cyber Coder, step 9) wrote its storage.py this way and the parser dropped it without a word:
        # read exactly like <tool name="x" key="v">body</tool>, so attributes, big attributes and parameter blocks in
        # the body go the usual way.
        name = m.group(1) or m.group(2) or m.group(3)
        head = m.group(4).rstrip()
        selfclose = head.endswith("/")
        head = head[:-1].rstrip() if selfclose else head
        body = _FN_TAIL.sub("", raw[m.end():])
        return f'<tool name="{name}"{head}>{body}</tool>' if body.strip() or not selfclose else f'<tool name="{name}"{head}/>'
    if re.match(r"<tool>\s*<function=", raw):
        # <tool> around the real XML dialect: the inner call is the call
        raw = re.sub(r"\s*</tool>\s*$", "", raw[len("<tool>"):].lstrip())
    if re.match(r"<tool>\s*<tools?\s", raw):
        # A bare <tool> wrapper around our own call (Cyber Coder, p1r2 2026-12-11): <tool>\n<tool name="edit_file" ...>
        # body</tool>. The wrapper is noise; the call inside is the call.
        raw = raw[len("<tool>"):].lstrip()
    raw = re.sub(r'^<tools?\s*=\s*["\']?([\w.-]+)["\']?(?=[\s>/])', r'<tool name="\1"', raw)
    raw = re.sub(r"^<tools\b", "<tool", raw)
    return re.sub(r"</tools>\s*$", "</tool>", raw)


def _dsml(raw: str) -> ToolCall | None:
    m = re.match(r'<｜DSML｜invoke\s+name\s*=\s*"([\w.-]+)"\s*>(.*?)(?:</｜DSML｜invoke>)?\s*$', raw, re.S)
    if not m:
        return None
    params = {}
    for k, s, v in re.findall(r'<｜DSML｜parameter\s+name\s*=\s*"([\w.-]+)"([^>]*)>(.*?)</｜DSML｜parameter>',
                              m.group(2), re.S):
        if 'string="false"' in s:
            try:
                params[k] = json.loads(v)
                continue
            except json.JSONDecodeError:
                pass
        params[k] = v
    return ToolCall(m.group(1), {}, "", params or _child_tags(m.group(2)))


def loose_args(text: str) -> dict | None:
    """Arguments as weak models write them outside a real function call: JSON, JSON in a list ([{...}]), with
    unquoted keys or ranges ("lines": 1030-1070), single quotes, Gemma's <escape> quotes, or nothing at all."""
    text = (text or "").strip()
    if not text or text in ("()", "{}", "[]"):
        return {}
    if text.startswith("(") and text.endswith(")"):
        text = text[1:-1].strip()
    if text.startswith("[") and text.endswith("]"):
        text = text[1:-1].strip()
    if not text.startswith("{"):
        text = "{" + text + "}"
    tries = [text]
    # Gemma 4 quotes its strings with a token of their own; what stands between two of them is plain text
    fixed = re.sub(r'<\|"\|>(.*?)<\|"\|>', lambda m: json.dumps(m.group(1), ensure_ascii=False), text, flags=re.S)
    if fixed != text:
        try:
            return json.loads(re.sub(r'(?<=[{,])\s*([A-Za-z_][\w-]*)\s*:(?=\s*["\d\[{tfn-])', r'"\1":', fixed))
        except json.JSONDecodeError:
            pass
    fixed = fixed.replace("<escape>", '"')
    fixed = re.sub(r"(?<=[{,])\s*([A-Za-z_][\w-]*)\s*:", r'"\1":', fixed)  # bare keys
    fixed = re.sub(r':\s*(\d+\s*-\s*\d+)\s*(?=[,}])', r': "\1"', fixed)  # 1030-1070
    tries.append(fixed)
    tries.append(re.sub(r"'([^'\n]*)'", r'"\1"', fixed))
    for t in tries:
        try:
            d = json.loads(t)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict):
            if isinstance(d.get("arguments"), dict) and len(d) <= 2:
                return d["arguments"]
            return d
    return None


def parse_tool(raw: str, names: set[str] | frozenset[str] = frozenset()) -> ToolCall | None:
    raw = _normalize(raw.strip())
    if raw.startswith(f"<{DSML}invoke"):
        return _dsml(raw)
    if raw.startswith("<|tool_call_begin|>"):  # Kimi K2
        m = re.match(r"<\|tool_call_begin\|>\s*(?:functions\.)?([\w.-]+?)(?::\d+)?\s*<\|tool_call_argument_begin\|>"
                     r"(.*?)(?:<\|tool_call_end\|>)?\s*$", raw, re.S)
        try:
            args = json.loads(m.group(2)) if m else None
        except json.JSONDecodeError:
            args = None
        return ToolCall(m.group(1), {}, "", args) if m and isinstance(args, dict) else None
    if raw.startswith("<|content_invoke_tool_json|>"):  # Inkling
        try:
            d = json.loads(raw[len("<|content_invoke_tool_json|>"):].removesuffix("<|end_message|>"))
        except json.JSONDecodeError:
            return None
        args = next((d[k] for k in ("args", "arguments", "parameters") if isinstance(d.get(k), dict)), {}) if isinstance(d, dict) else {}
        return ToolCall(str(d["name"]).removeprefix("functions."), {}, "", args) if isinstance(d, dict) and d.get("name") else None
    if raw.startswith(GEMMA_OPEN):  # <|tool_call>call:NAME[{"path": "a", "lines": 1030-1070}]<|tool_call|>
        m = re.match(r"<\|tool_call>\s*(?:call\s*:\s*)?(?:functions\.)?([\w.-]+)\s*(.*?)\s*(?:<\|?/?tool_call\|>)?\s*$",
                     raw, re.S)
        args = loose_args(m.group(2)) if m else None
        return ToolCall(m.group(1), {}, "", args) if m and args is not None else None
    if raw.startswith('<invoke name="'):  # MiniMax M2: the DSML shape without its prefix
        return _dsml(raw.replace("<invoke", f"<{DSML}invoke").replace("</invoke>", f"</{DSML}invoke>")
                     .replace("<parameter", f"<{DSML}parameter").replace("</parameter>", f"</{DSML}parameter>"))
    if names and (call := parse_named(raw, names)):
        return call
    if raw.startswith("<|channel|>commentary to="):  # harmony: to=functions.NAME ... <|message|>{json}<|call|>
        m = re.match(r"<\|channel\|>commentary to=(?:functions\.)?([\w.-]+).*?<\|message\|>(.*?)(?:<\|call\|>)?$", raw, re.S)
        try:
            args = json.loads(m.group(2)) if m else None
        except json.JSONDecodeError:
            args = None
        return ToolCall(m.group(1), {}, "", args) if m and isinstance(args, dict) else None
    if "<function=" in raw and not raw.startswith("<tool "):  # not text inside our own tag's body (a written file)
        return _xml_function(raw)
    if raw.startswith("<tool_call>") and "<arg_key>" in raw or re.fullmatch(r"<tool_call>\s*[\w.-]+\s*</tool_call>", raw):
        # GLM: <tool_call>NAME<arg_key>k</arg_key><arg_value>v</arg_value>...</tool_call>
        inner = raw[len("<tool_call>"):].removesuffix("</tool_call>")
        name = re.match(r"\s*([\w.-]+)", inner)
        args, key = {}, None
        # A value without its key is the main argument: glm4.7-flash (local, 2026-12-22) sent write_file as
        # <arg_key>path</arg_key><arg_value>kdv.py</arg_value><arg_value>FILE TEXT</arg_value> - the file was lost.
        for k, v in re.findall(r"<arg_key>\s*(.*?)\s*</arg_key>|<arg_value>(.*?)</arg_value>", inner, re.S):
            if k:
                key = k
                continue
            name_ = key if key is not None else "_value"
            key = None
            try:
                args[name_] = json.loads(v) if v.strip()[:1] in "[{" else v
            except json.JSONDecodeError:
                args[name_] = v
        return ToolCall(name.group(1), {}, "", args) if name else None
    if raw.startswith("<tool_call>"):
        inner = raw[len("<tool_call>"):].removesuffix("</tool_call>").strip()
        # <tool_call>run shell="python" timeout="30">kdv.py</run>: its own opener with our tag's attributes and body
        # (glm4.7-flash, live run 2026-12-22: the call was lost and one more step of 52 s made it again)
        own = re.match(r"([\w.-]+)((?:\s+[\w-]+\s*=\s*(?:\"[^\"]*\"|'[^']*'))*)\s*(/?)>(.*)$", inner, re.S)
        if own and (own[1] in names or (not names and own[2])):
            text = "" if own[3] else re.sub(rf"\s*</(?:{re.escape(own[1])}|tool|tool_call)>\s*$", "", own[4])
            return parse_tool(f'<tool name="{own[1]}"{own[2]}>{text}</tool>', names)
        try:
            d = json.loads(inner)
        except json.JSONDecodeError:
            return None
        args = d.get("arguments") or d.get("parameters") or {}
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                args = {"_raw": args}
        return ToolCall(d.get("name", ""), {}, "", args) if d.get("name") else None
    # Some providers serialize a native argument object inside a tag attribute.
    # Decode the balanced JSON before interpreting its inner quotes as XML.
    wrapped = re.match(r"""^<tool\s+name=["']([\w.-]+)["']\s+arguments\s*=\s*["']?(?=\{)""", raw)
    if wrapped and (wrapped[1] == "todo" or wrapped[1].startswith("browser_")):
        try:
            obj, end = json.JSONDecoder().raw_decode(raw[wrapped.end():])
            rest = raw[wrapped.end() + end:].lstrip("\"' ")
            if isinstance(obj, dict) and rest.startswith((">", "/>")):
                return ToolCall(wrapped[1], {}, "", obj)
        except ValueError:
            pass
    if raw.startswith("<tool") and (big := big_attr_call(raw)):
        args = big[1]
        name = args.pop("\0tool", "") or args.pop("name", "")
        return ToolCall(name, args, big[2]) if name else None
    m = re.match(r"<tool\b([^>]*)>(.*?)(?:</tool>)?\s*$", raw, re.S)
    if not m:
        return None
    head, body = _split_open(m.group(1), m.group(2))
    name, args = tool_attrs(head)
    if not name and body.strip().startswith("{"):  # <tool>{"name": ..., "arguments": {...}}</tool>
        return parse_tool(f"<tool_call>{body.strip()}</tool_call>")
    # Y9 (2026-12-09): the batch's own tags are never content - a trailing </tool_batch> (also right after code on the
    # same line, or with </tool> after it) went into a run body and the script stopped with a SyntaxError.
    body = re.sub(r"(?:\s*</?(?:tool_batch|tools?)>)+\s*$", "", body)
    if name in ("run", "start"):
        body = re.sub(r"^\s*<tool_batch>[ \t]*\r?\n?", "", body)
    return ToolCall(name, *_lift_args(args, body, name)) if name else None


def _split_open(head: str, body: str) -> tuple[str, str]:
    """An opening tag never closed with '>' before the content (<tool name="make_doc" path="r.pdf"\\n<h1>Title</h1>):
    the content's own '>' ended the tag, the <h1> was lost and "Title</h1>" became the step's label. The tag ends at
    the first '<' inside it."""
    cut = re.search(r"<(?=[a-zA-Z!/])", head)
    if not cut:
        return head, body
    return head[:cut.start()], head[cut.start():] + ">" + body


# Argument blocks written inside the body instead of as attributes: <parameter name="path">x</parameter>,
# <parameter=path>x</parameter>, <arguments>{"path": "x"}</arguments>, <path>x</path>. make_doc got no path ("Missing
# required argument 'path'") and the parameter tags were written into the document.
_ARG_NAMES = ("path", "format", "title", "url", "query", "command", "source", "template", "method", "server", "tool",
              "file", "save", "name", "lang", "language", "mode", "id", "shell", "cwd", "append", "theme", "style")
_LEAD_ARG = re.compile(
    r'\s*(?:<parameter\s+name\s*=\s*"([\w.-]+)"\s*>(.*?)</parameter>|<parameter=([\w.-]+)>(.*?)</parameter>'
    r'|<(arguments|args|parameters)>\s*(\{.*?\})\s*</\5>|<(' + "|".join(_ARG_NAMES) + r')>([^<]{0,400})</\7>'
    # GLM pairs inside a <tool> body (<arg_key>db</arg_key><arg_value>shop</arg_value>; a value closed with
    # </arg_key> by mistake too): they went to MariaDB as the SQL and to bash as the command (30B on NVIDIA, live).
    r'|<arg_key>\s*([\w.-]+)\s*</arg_key>\s*<arg_value>(.*?)</arg_(?:value|key)>)',
    re.S)
_CONTENT_KEYS = ("content", "body", "html", "markdown", "text", "code", "command", "query")


# Attributes written into the body: <tool name="web_search">query="konu" limit="5"</tool>. The whole body became the
# search words, so 'query="konu"' was searched for and shown as the step's title (user report, 2026-12-08).
_PAIR_KEYS = set(_ARG_NAMES) | {"q", "limit", "sources", "max_results", "start_index", "count", "region", "site",
                                "selector", "ref", "label", "text", "engine", "kind", "provider", "size", "voice"}
_BODY_PAIRS = re.compile(r'\s*(?:([a-zA-Z_][\w.-]{0,24})\s*=\s*("[^"\n]*"|\'[^\'\n]*\'))\s*,?')
_BODY_ONE = re.compile(r'\s*(query|q|url)\s*[=:]\s*([^\n"\'<>]{1,400}?)\s*$')
# Only tools whose body is a short value (words, a URL, a selector), never file content: an .env file written as
# url="..." must stay the file's text.
_PAIR_TOOLS = re.compile(r"search|research|fetch|browser|image|photo|places|news|weather|map|location|youtube|video_info|"
                         r"read_file|list_dir|open_url|navigate|translate|stock|wiki|lookup|find", re.I)


def _body_pairs(body: str, name: str = "") -> dict:
    """The body is only key="value" pairs of known argument names (or one bare query=words): those pairs."""
    s = body.strip()
    if not s or len(s) > 2000 or not _PAIR_TOOLS.search(name or ""):
        return {}
    out, pos = {}, 0
    while pos < len(s) and (m := _BODY_PAIRS.match(s, pos)) and m.end() > pos:
        out[m.group(1)] = m.group(2)[1:-1]
        pos = m.end()
    if out and pos >= len(s) and set(out) <= _PAIR_KEYS:
        return out
    if (m := _BODY_ONE.fullmatch(s)):
        return {m.group(1): m.group(2).strip()}
    return {}


# One argument block of the Qwen3-Coder / Nemotron / Qwen4 XML dialect at the END of a body: <parameter=NAME>v</parameter>,
# <parameter name="NAME">v</parameter> or the bare form with the name on its own first line:
# <parameter>\nNAME\nvalue\n</parameter>.
_ONE_PARAM = re.compile(r'<parameter(?:=([\w.-]+)>|\s+name\s*=\s*"([\w.-]+)"\s*>|>[ \t]*\r?\n?[ \t]*([\w.-]+)[ \t]*\r?\n)'
                        r'(.*?)</parameter>\s*', re.S)
_TAIL_JUNK = re.compile(r'(?:\s*</(?:parameter|function|tool_call)>)+\s*$')


def strip_param_tail(body: str) -> tuple[str, dict]:
    """(body, arguments) with the XML-dialect argument blocks a model wrote after its content taken off. Nemotron 3.5
    Super (native dialect: Qwen3-Coder XML) ended a write_file body with
    '</parameter>\\n<parameter>\\ncwd\\nC:\\...\\appdata\\chat\\...\\n</parameter>': the tags and the app's folder went
    into tests/test_server.py and the task spent 99 steps and 5M tokens fixing that file (benchmark 2026-12-10, F1).
    Only a tail that cannot be the file's own XML is taken: the <parameter=NAME> and bare-name forms always, the
    name="..." form only when an unopened </parameter> sits before it; a lone closer only when it has no opener."""
    extra: dict = {}
    text = body or ""
    found_bare = False
    while True:
        s = text.rstrip()
        if not s.endswith("</parameter>"):
            break
        i = s.rfind("<parameter")
        m = _ONE_PARAM.fullmatch(s[i:]) if i >= 0 else None
        if not m:
            break
        key = m.group(1) or m.group(2) or m.group(3)
        if m.group(2) and not found_bare:
            before = s[:i]
            if before.count("</parameter>") <= before.count("<parameter"):
                break  # <parameter name="x">..</parameter> that the file's own XML may hold
        found_bare = True
        val = m.group(4)
        extra.setdefault(key, val[1:] if val.startswith("\n") else val)
        extra[key] = extra[key][:-1] if extra[key].endswith("\n") else extra[key]
        text = s[:i]
    s = text.rstrip()
    if (j := _TAIL_JUNK.search(s)) and (found_bare or s.count("</parameter>") > s.count("<parameter")
                                         or s.count("</function>") > s.count("<function")
                                         or s.count("</tool_call>") > s.count("<tool_call")):
        s = s[:j.start()] + re.match(r"\s*", s[j.start():]).group(0)  # its leading line end is the content's
    elif not extra:
        return body, {}  # nothing of the dialect at the end: the body exactly as written
    core = s.rstrip(" \t\r\n")
    return core + ("\n" if "\n" in s[len(core):] else ""), extra  # the line end before the tags stays


def _lift_args(args: dict, body: str, name: str = "") -> tuple[dict, str]:
    body, tail = strip_param_tail(body)
    if tail:  # the attributes of the head win over a repeated value in the tail
        args = {**tail, **args}
    if (pairs := _body_pairs(body, name)):
        return {**pairs, **{k: v for k, v in args.items() if v not in ("", None)}}, ""
    pos, lifted = 0, {}
    while (m := _LEAD_ARG.match(body, pos)) and m.end() > pos:
        if m.group(1) or m.group(3):
            key, val = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
            lifted[key] = val.strip("\n")
        elif m.group(6):
            try:
                obj = json.loads(m.group(6))
            except json.JSONDecodeError:
                break
            if not isinstance(obj, dict):
                break
            lifted.update({k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for k, v in obj.items()})
        elif m.group(9):
            lifted[m.group(9)] = m.group(10).strip("\n")
        else:
            lifted[m.group(7)] = m.group(8).strip()
        pos = m.end()
    if not lifted:
        return args, body
    rest = body[pos:]
    for k in _CONTENT_KEYS:  # the content written as a parameter block is the body
        if k in lifted and not rest.strip():
            rest = lifted.pop(k)
            break
    return {**lifted, **args}, rest


_SEARCH_LINE = re.compile(r"(?m)^[ \t]*<{3,9} ?(?:SEARCH|ORIGINAL|OLD|FIND|BEFORE)\b")
_DIV_LINE = re.compile(r"(?m)^[ \t]*={3,9}[ \t]*$")


def join_split_edits(calls: list) -> list:
    """F4 (benchmark 2026-12-10): one SEARCH/REPLACE block written as TWO edit_file calls on the same path - the first
    with '<<<<<<< SEARCH' and the old lines but no '=======', the next starting at '=======' with the new lines
    (Nemotron 3.5 Super did it in every edit of a run: the first half corrupted the file, the second failed). Such a
    pair is one edit: the second call's body is joined to the first and the second call is dropped."""
    out: list = []
    for c in calls:
        prev = out[-1] if out else None
        if (c is not None and prev is not None and c.name == prev.name == "edit_file"
                and (c.args.get("path") or "") == (prev.args.get("path") or "") and prev.args.get("path")
                and _SEARCH_LINE.search(prev.body or "") and not _DIV_LINE.search(prev.body or "")
                and _DIV_LINE.match((c.body or "").lstrip("\r\n")) and not _SEARCH_LINE.search(c.body or "")):
            prev.body = prev.body.rstrip("\r\n") + "\n" + c.body.lstrip("\r\n")
            continue
        out.append(c)
    return out


def _is_call(block: str) -> bool:
    """A closed <tool>...</tool> block that is really a call (a name or a JSON body), not the word in prose."""
    return block.startswith("<tool ") and 'name="' in block[:200] or parse_tool(block) is not None


# Raw tool syntax that must never reach the user (any model, any provider).
LEAK = re.compile(r"<parameter=|<function=|</?tool_call>|\[TOOL_CALLS\]|<\|tool_call|<tool\s+name=|\"arguments\"\s*:\s*\{|"
                  r"<tools?\s*=|</?tools\b|\[/?tools?(\s*name)?\s*=|\[/tools?\]|"
                  r"<\|channel\|>|<\|message\|>|<｜DSML｜|<invoke name=|minimax:tool_call|<\|python_tag\|>|"
                  r"\bargument\s+key\s*=\s*\"[\w.-]+\"\s+type\s*=|<\|call>\||"
                  # what is left of a call written with special tokens once they are stripped: `call tool="read_file"
                  # path="calc.py"argument...` (nemotron-3.5-super, benchmark 2026-12-09: it ended the task as its answer)
                  r"\bcall\s+tool\s*=\s*\"[\w.-]+\"",
                  re.I)
_LEAK_NAME = re.compile(r'<function\s*=\s*["\']?([\w.-]+)|<tools?\s*(?:name\s*)?=\s*["\']?([\w.-]+)|"name"\s*:\s*"([\w.-]+)"'
                        r'|<invoke name="([\w.-]+)"|<tool_call>\s*([\w.-]+)\s*<arg_key>|\bcall\s+tool\s*=\s*"([\w.-]+)"|to=(?:functions\.)?([\w.-]+)')
_LEAK_ATTRS = re.compile(r'<function\s*=\s*["\']?[\w.-]+["\']?([^>\n]*)>|<tools?\s+name\s*=\s*"[\w.-]+"([^>\n]*)>')


def leak_hint(text: str, native: bool = False) -> str:
    """P2 (FINDINGS2 §A): the note for a reply whose tool call could not be read names the tool and shows the same
    call in the form that works, so the model can send it again at once. A general "call the tool correctly" was
    answered three times with the same broken call (local Cyber Coder, step 9) until the tools were closed."""
    m = _LEAK_NAME.search(text or "")
    name = next((g for g in (m.groups() if m else ()) if g), "")
    if native:
        how = (f"Call `{name}` through function calling (the tools field), not as text." if name
               else "Call the tool through function calling (the tools field), not as text.")
    elif name and "<arg_key>" in (text or ""):  # the model's own form is fine, only this call was cut or mixed up
        how = f"Write it exactly like this: <tool_call>{name}<arg_key>KEY</arg_key><arg_value>VALUE</arg_value></tool_call>"
    elif name:
        a = _LEAK_ATTRS.search(text or "")
        extra = re.sub(r"\s*/\s*$", "", (a.group(1) or a.group(2) or "") if a else "").rstrip()
        how = f'Write it exactly like this: <tool name="{name}"{extra}>...</tool>'
    else:
        how = 'Write a call exactly like this: <tool name="TOOL" key="value">...</tool>'
    return ("[App note] Your last reply contained a tool call the app could not read, so it was NOT executed"
            + (f" (tool: {name})" if name else "") + f". {how} Nothing from that call happened: do not assume its result.")


def scrub_calls(text: str, names: set[str] | frozenset[str] = frozenset()) -> str:
    """P2: the reply with every piece of call syntax taken out - what a user may read. Empty when nothing else is left."""
    sp = StreamSplitter(names)
    parts = sp.feed(text or "") + sp.flush()
    vis = "".join(v for k, v in parts if k == "visible")
    if m := LEAK.search(vis):
        vis = vis[:m.start()]
    return vis.strip()


def extract_inline_calls(text: str, tool_names: set[str]) -> tuple[list[ToolCall], str]:
    """Final pass over a turn's visible text for formats that can't be detected while streaming:
    Mistral '[TOOL_CALLS][...]' and fenced/bare JSON objects naming a known tool. Returns (calls, cleaned text)."""
    calls: list[ToolCall] = []

    def take(obj) -> bool:
        items = obj if isinstance(obj, list) else [obj]
        found = []
        for it in items:
            if not isinstance(it, dict):
                return False
            name = it.get("name") or (it.get("function") or {}).get("name")
            args = it.get("arguments", it.get("parameters", (it.get("function") or {}).get("arguments", {})))
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    return False
            if name not in tool_names or not isinstance(args, dict):
                return False
            found.append(ToolCall(name, {}, "", args))
        calls.extend(found)
        return bool(found)

    def repl(m: re.Match) -> str:
        try:
            return "" if take(json.loads(m.group(1))) else m.group(0)
        except json.JSONDecodeError:
            return m.group(0)

    text = re.sub(r"\[TOOL_CALLS\]\s*(\[.*\])", repl, text, flags=re.S)
    # The name before a marker, then one JSON object: Mistral Large 4 "[TOOL_CALLS]name[ARGS]{..}", gpt-oss
    # "to=functions.name<|channel|>commentary json<|message|>{..}<|call|>"
    pos, kept = 0, []
    for m in re.finditer(r"(?:\[TOOL_CALLS\]\s*([\w.-]+)\s*\[ARGS\]|to=functions\.([\w.-]+)[^{\n]{0,80}?)\s*(?=\{)", text):
        if m.start() < pos:
            continue
        try:
            args, end = json.JSONDecoder().raw_decode(text, m.end())
        except json.JSONDecodeError:
            continue
        if take({"name": m.group(1) or m.group(2), "arguments": args}):
            kept.append(text[pos:m.start()])
            pos = end
    text = "".join(kept) + text[pos:]

    def bracket(m: re.Match) -> str:  # [tool="write_file" path="a.md"]...[/tool] (also [tools=...], <tools="...">)
        if m.group(1) not in tool_names:
            return m.group(0)
        args = attrs(m.group(2))
        calls.append(ToolCall(m.group(1), args, (m.group(3) or "").strip("\n")))
        return ""
    text = re.sub(r'\[tools?\s*(?:name\s*)?=\s*"([\w.-]+)"([^\]]*)\](.*?)(?:\[/tools?\]|$)', bracket, text, flags=re.S | re.I)
    text = re.sub(r'<tools?\s*(?:name\s*)?=\s*"([\w.-]+)"([^>]*)>(.*?)(?:</tools?>|$)', bracket, text, flags=re.S | re.I)
    # The tag with its "<" lost, often inside a fence: ```tool name="stock_photo" folder="images">coffee</tool>```
    # (evren:auto wrote exactly this; nothing ran and the chat showed an empty "tool" code block).
    text = re.sub(r'(?:```[ \t]*)?(?<![\w<])tools?\s+name\s*=\s*"([\w.-]+)"([^>\n]*)>(.*?)(?:</tools?>[ \t]*(?:\n```)?|\n```|$)',
                  bracket, text, flags=re.S | re.I)
    # The same with no tag end at all, the whole call inside one fence line (evren:auto, retest 2026-12-08:
    # ```tool name="read_file" path="calc.py"``` ended the turn as its answer and nothing was read).
    text = re.sub(r'```[ \t]*tools?\s+name\s*=\s*"([\w.-]+)"([^`\n>]*?)()[ \t]*/?[ \t]*```', bracket, text, flags=re.I)
    text = re.sub(r"```(?:json)?\s*(\{[^`]*?\"name\"[^`]*\})\s*```", repl, text, flags=re.S)
    if not calls and text.strip().startswith("{") and text.strip().endswith("}"):
        text = re.sub(r"^\s*(\{.*\})\s*$", repl, text, flags=re.S)
    if not calls and _NEMO_ARG.search(text):
        found, text = nemotron_args(text, tool_names)
        calls.extend(found)
    if not calls:
        found, text = cli_calls(text, tool_names)
        calls.extend(found)
    if not calls and "todo" in tool_names:
        # A plan written as a ```todo fence holding the list (evren:auto, big test 2026-12-08): it is the todo call the
        # model meant; as text it ended the turn and the list was never kept.
        def plan(m: re.Match) -> str:
            try:
                items = json.loads(m.group(1))
            except json.JSONDecodeError:
                return m.group(0)
            if not (isinstance(items, list) and items and all(isinstance(x, dict) and x.get("content") for x in items)):
                return m.group(0)
            calls.append(ToolCall("todo", {}, json.dumps(items, ensure_ascii=False)))
            return ""
        text = re.sub(r"```[ \t]*(?:todos?|plan)[ \t]*\n\s*(\[.*?\])\s*```", plan, text, flags=re.S | re.I)
    if not calls and "edit_video" in tool_names:
        # A video timeline written as a bare JSON fence ({"clips": [...]}) instead of a tool call: it is the edit_video
        # call the model meant (the same way a printed shell command is run), so the render really happens.
        named = re.search(r"[\w./\\-]+\.(?:mp4|mov|mkv)\b", text, re.I)  # the file the reply names is the output

        def timeline(m: re.Match) -> str:
            args = {"output": named.group(0).replace("\\", "/")} if named else {}
            calls.append(ToolCall("edit_video", args, m.group(1).strip()))
            return ""
        text = re.sub(r"```(?:json)?\s*(\{(?:(?!```).)*?\"(?:clips|scenes|photos)\"\s*:(?:(?!```).)*\})\s*```",
                      timeline, text, flags=re.S)
    if not calls:
        found, text = unnamed_calls(text, tool_names)
        calls.extend(found)
    return calls, text.strip()


def unnamed_calls(text: str, tool_names: set[str]) -> tuple[list[ToolCall], str]:
    """The arguments of a call without the tool's name: the whole reply is {"path": "db.php", "content": "...", "append": false}
    (gpt-oss 20B, 2026-12-24: shown as the answer, and the task ended "ok" without a file). Only when the reply is nothing
    but such objects, each with two keys or more that are all arguments of one tool and hold everything it needs; of
    several such tools the one with the fewest arguments is meant."""
    from ..tools.registry import TOOLS
    body = text.strip()
    if m := re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", body, re.S):
        body = m.group(1)
    calls, at = [], 0
    while at < len(body):
        try:
            obj, at = json.JSONDecoder().raw_decode(body, at)
        except json.JSONDecodeError:
            return [], text
        if not isinstance(obj, dict) or len(obj) < 2:
            return [], text
        fits = [s for n in tool_names if (s := TOOLS.get(n)) and set(obj) <= set(s.params) and (set(s.required) or {s.main} - {None}) <= set(obj)]
        if not fits:
            return [], text
        usual = ("write_file", "edit_file", "run", "read_file", "search_code")  # what such a pair of arguments nearly always means
        calls.append(ToolCall(min(fits, key=lambda s: (usual.index(s.name) if s.name in usual else 9, len(s.params), s.name)).name, {}, "", obj))
        at += len(body[at:]) - len(body[at:].lstrip(" \t\r\n,;"))
    return calls, "" if calls else text


# Nemotron 3.5 Super (NVIDIA) wrote its calls as typed argument blocks, often with the brackets lost on the way:
#   argument key="name" type="string"runargumentargument key="arguments" type="array"[{"key":"command",...}]argument
#   <|call>|  ...  calltools
# Nothing ran and the task ended "ok" with that text as its answer (skill_git, 0/2). A call starts at its "name" key;
# its "arguments" key holds a list of {key, type, value} or an object; other keys in the same call are flat arguments.
_NEMO_ARG = re.compile(r'<?\s*argument\s+key\s*=\s*"([\w.-]+)"(?:\s+type\s*=\s*"(\w+)")?\s*>?(.*?)'
                       r'(?:<\s*/\s*argument\s*>|/?argument>?(?=\s*(?:<?\s*argument\s+key|<\|call|</?call|call\s*(?:tools)?\s*$|$))'
                       r'|(?=<?\s*argument\s+key\s*=)|$)', re.S)
_NEMO_END = re.compile(r'\s*(?:<\|call\|?>\|?|</?call>|</?tools?>|\bcall\s*tools\b|\bcalltools\b|\s)*$')


def _typed(value: str, kind: str | None):
    value = value.strip()
    if kind in ("array", "object", "number", "integer", "boolean") or value[:1] in "[{":
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    return value


def nemotron_args(text: str, tool_names: set[str]) -> tuple[list[ToolCall], str]:
    calls: list[ToolCall] = []
    cur: dict | None = None
    first = last = None
    for m in _NEMO_ARG.finditer(text):
        key, val = m.group(1), _typed(m.group(3), m.group(2))
        first = m.start() if first is None else first
        last = m.end()
        if key == "name" and isinstance(val, str):
            cur = {"name": val.strip(), "args": {}}
            calls.append(cur)  # type: ignore[arg-type]
        elif cur is not None and key in ("arguments", "parameters", "args"):
            if isinstance(val, list):
                for it in val:
                    if isinstance(it, dict) and "key" in it:
                        cur["args"][str(it["key"])] = it.get("value", "")
            elif isinstance(val, dict):
                cur["args"].update(val)
        elif cur is not None:
            cur["args"][key] = val
    found = [ToolCall(c["name"], {}, "", {k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
                                         if not isinstance(v, (int, float, bool)) else v for k, v in c["args"].items()})
             for c in calls if c["name"] in tool_names]
    if not found or first is None:
        return [], text
    return found, (text[:first] + _NEMO_END.sub("", text[last:])).strip()


# A tool "called" as a command line or function call in the text, as weak models do when they do not use the
# protocol: write_file path="a.py" content="..."  /  run(shell="python", command="a.py")  (in or out of a fence).
_QVAL = r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\''
_KV = re.compile(r'(\w+)\s*[=:]\s*(' + _QVAL + r')', re.S)
_CLI = re.compile(r'(?m)^[ \t]*(?:[$>][ \t]*)?([a-z_][\w]*)[ \t]*\(?[ \t]*((?:\w+\s*[=:]\s*(?:' + _QVAL
                  + r')[ \t,]*)+)\)?[ \t]*;?[ \t]*$', re.S)


def _unquote(v: str) -> str:
    q, inner = v[0], v[1:-1]
    try:
        return json.loads('"' + (inner.replace('\\"', '"').replace('"', '\\"') if q == "'" else inner) + '"')
    except json.JSONDecodeError:
        return inner.replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"').replace("\\'", "'")


def cli_calls(text: str, tool_names: set[str]) -> tuple[list[ToolCall], str]:
    """Tool calls written as plain lines (see _CLI). Only known tool names with key="value" arguments count; a fence
    left with nothing but such calls is removed from the visible text."""
    calls: list[ToolCall] = []

    def take(m: re.Match) -> str:
        if m.group(1) not in tool_names:
            return m.group(0)
        args = {k: _unquote(v) for k, v in _KV.findall(m.group(2))}
        if not args:
            return m.group(0)
        calls.append(ToolCall(m.group(1), {}, "", args))
        return ""

    text = _CLI.sub(take, text)
    if calls:
        text = re.sub(r"```[\w+-]*[ \t]*\n\s*```", "", text)  # fences emptied by the calls taken out
    return calls, text


def _markup(name: str, head: str) -> bool:
    """A tag named like a tool whose attributes are none of that tool's arguments is markup, not a call: an SVG's
    <stop offset="0%" stop-color="#a67c52"/> ran the stop tool twice, "no process ''" (Nemotron 3.5 Super, finding 1419)."""
    raw = re.findall(r'(?<![\w-])([\w-]+)\s*=', head or "")
    if not raw:
        return False
    from ..tools.registry import MAIN_ALIASES, TOOLS
    spec = TOOLS.get(name)
    if spec is None or not spec.params:
        return False
    known = {*spec.params, *MAIN_ALIASES, "name"}
    return not any(k in known for k in raw)


def parse_named(raw: str, names: set[str] | frozenset[str]) -> ToolCall | None:
    """A tool written as its own tag, as weak models do: <research query="..."></research>, <run>dir</run>,
    <web_search query="x"/>. Attributes are the arguments, the inner text is the main argument."""
    if (big := big_attr_call(raw)) and big[0] in names:
        return ToolCall(big[0], big[1], big[2])
    m = re.match(r"<([\w-]+)\b([^>]*?)(/?)>(.*?)(?:</\1>)?\s*$", raw.strip(), re.S)
    if not m or m.group(1) not in names or _markup(m.group(1), m.group(2)):
        return None
    if m.group(3):
        return ToolCall(m.group(1), attrs(m.group(2)), "")
    head, body = _split_open(m.group(2), m.group(4))
    return ToolCall(m.group(1), *_lift_args(attrs(head), body, m.group(1)))


class StreamSplitter:
    """feed() returns a list of (kind, text) with kind in visible | thinking | tool | retract. 'retract' means the
    visible text sent so far was reasoning (a lone closing tag arrived): the caller takes it back; the same text
    follows as 'thinking'. tool_names: the app's tools, also recognized when a model writes one as its own tag."""

    def __init__(self, tool_names: set[str] | frozenset[str] = frozenset()) -> None:
        self.buf = ""
        self.open: tuple[str, str] | None = None
        self.shown: list[str] = []  # visible text so far (for 'retract')
        self.thought = False  # a reasoning block was seen: a later lone closer is not a retraction
        self._mark_tail = ""
        self.names = frozenset(tool_names)
        self.tags = TAGS + [t for n in sorted(self.names, key=len, reverse=True)
                            for t in ((f"<{n} ", f"</{n}>"), (f"<{n}>", f"</{n}>"))]

    def _visible(self, out: list, text: str) -> None:
        if (m := LONE_CLOSE.search(text)) and not self.thought:
            before = "".join(self.shown) + STRAY.sub("", text[:m.start()])
            self.thought, self.shown = True, []
            out.append(("retract", ""))
            if before.strip():
                out.append(("thinking", before))
            text = text[m.end():]
        text = LONE_CLOSE.sub("", STRAY.sub("", text))
        if text:
            self.shown.append(text)
            out.append(("visible", text))

    def _held(self) -> int:
        """Index of a tail that may be the start of a tag or control token (kept until the next chunk), or -1."""
        cut = self.buf.rfind("<")
        if cut < 0:
            return -1
        tail = self.buf[cut:]
        # harmony tokens span several '<|...|>' pieces: keep the whole run from its first '<|'
        start = self.buf.find("<|", max(0, len(self.buf) - 120))
        while start >= 0:
            if HARMONY_RUN.fullmatch(self.buf[start:]):
                return start
            start = self.buf.find("<|", start + 2)
        if any(o.startswith(tail) for o, _ in self.tags) or any(c.startswith(tail) for c in CLOSERS):
            return cut
        # A stray piece of call syntax split between two chunks ("</pa" + "rameter>") is held until it is whole, so
        # STRAY can take it out; otherwise each half went to the chat as text.
        if any(h.startswith(tail) for h in STRAY_HEADS) or (
                len(tail) < 100 and ">" not in tail and any(tail.startswith(h) for h in STRAY_HEADS)) or TAG_TAIL.fullmatch(tail):
            return cut
        return -1

    def _unmark(self, chunk: str) -> str:
        """The chunk without a family's own marks; a mark split between two chunks waits for its other half."""
        text, held = self._mark_tail + chunk, 0
        end = text[-_MARK_MAX:]
        if "<" in end or "]" in end:
            held = max((n for mark, _ in _MARKS for n in range(1, len(mark)) if end.endswith(mark[:n])), default=0)
        head, self._mark_tail = (text[:-held], text[-held:]) if held else (text, "")
        if any(h in head for h in _MARK_HEADS):
            for mark, plain in _MARKS:
                head = head.replace(mark, plain)
        return head

    def feed(self, chunk: str) -> list[tuple[str, str]]:
        self.buf += self._unmark(chunk)
        out: list[tuple[str, str]] = []
        while True:
            if self.open is None:
                hits = [(self.buf.find(o), i) for i, (o, _) in enumerate(self.tags) if self.buf.find(o) >= 0]
                if not hits:
                    cut = self._held()
                    emit, self.buf = (self.buf[:cut], self.buf[cut:]) if cut >= 0 else (self.buf, "")
                    self._visible(out, emit)
                    return out
                idx, i = min(hits)
                self._visible(out, self.buf[:idx])
                self.buf, self.open = self.buf[idx:], self.tags[i]
                self._scan = 0
            opener, close = self.open
            if opener == "<tool>" and re.match(r"\s*<tools?\s", self.buf[len(opener):]):
                # FINDINGS2 P1b (p1r2 local, 2026-12-11): <tool>\n<tool name="edit_file" path="library/storage.py">...
                # </tool>. The bare wrapper was read as the opener: its first </tool> closed it, the block was no
                # call and went to the chat as text - the storage.py rewrite never ran and the model went on as if
                # it had. While the wrapper is the open block, no call inside it counts as complete, so the
                # after-call cut cannot act either. The wrapper is dropped; each call inside is read on its own as it
                # arrives (a stray </tool> at its end is taken out by STRAY).
                self.buf = self.buf[len(opener):].lstrip()
                self.open, self._scan = None, 0
                continue
            if opener == GEMMA_OPEN:
                # <|tool_call>call:NAME[...]<|tool_call|> / <tool_call|> / <|/tool_call|>, or the next call's opener
                # with no closer at all (nemotron on NVIDIA wrote three in a row; they reached the chat as text).
                m = GEMMA_END.search(self.buf, len(opener))
                nxt = self.buf.find(opener, len(opener))
                if m and (nxt < 0 or m.start() < nxt):
                    block, self.buf = self.buf[:m.start()] + close, self.buf[m.end():]
                elif nxt >= 0:
                    block, self.buf = self.buf[:nxt].rstrip() + close, self.buf[nxt:]
                else:
                    return out
                out.append(("tool", block)) if parse_tool(block, self.names) else self._visible(out, block)
                self.open = None
                continue
            # Searched from where the last chunk's search stopped (minus a split closing tag): a whole file streamed
            # as one tool call was scanned from its start on every chunk, slower and slower as it grew.
            start = getattr(self, "_scan", 0)
            end = self.buf.find(close, max(0, start - len(close)) if start <= len(self.buf) else 0)
            self._scan = len(self.buf) if end < 0 else 0
            named = opener[1:].strip(" >") in self.names
            if named and (gt := self.buf.find(">")) > 0 and self.buf[gt - 1] == "/" and (end < 0 or gt < end):
                # self-closing <web_search query="x"/>
                block, self.buf = self.buf[:gt + 1], self.buf[gt + 1:]
                out.append(("tool", block)) if parse_named(block, self.names) else self._visible(out, block)
                self.open = None
                continue
            if opener in ("<tool ", "<tools ") and (two := split_unclosed(self.buf)) and two[0].endswith("/>"):
                # <tool name="wsl_env" action="sql" path="a.sql" /> and the next call right after it: complete on its
                # own. Waiting for a </tool> that never came read every later call of the reply into the first one
                # (a body="..." value ran into '" />\n<tool name="wsl_env', the second import never ran; 550B live).
                block, self.buf = two[0], two[1]
                out.append(("tool", block)) if parse_tool(block, self.names) else self._visible(out, block)
                self.open, self._scan = None, 0
                continue
            if end < 0:
                if opener in THINK_OPENERS:
                    safe = len(self.buf) - len(close)  # keep a possibly split closing tag
                    if safe > len(opener):
                        out.append(("thinking", self.buf[len(opener):safe]))
                        self.buf = opener + self.buf[safe:]
                        self._scan = 0
                return out
            block, self.buf = self.buf[: end + len(close)], self.buf[end + len(close):]
            if opener in ("<tool ", "<tools ") and (two := split_unclosed(block)):
                block, self.buf = two[0], two[1] + self.buf  # the second call is read on the next pass
            if opener in THINK_OPENERS:
                self.thought = True
                out.append(("thinking", block[len(opener):-len(close)]))
            elif opener == "<tool>" and not _is_call(block):
                self._visible(out, block)  # the word <tool> in prose (HTML, docs), not a call
            elif named and not parse_named(block, self.names):
                self._visible(out, block)
            else:
                out.append(("tool", block))
            self.open = None

    def flush(self) -> list[tuple[str, str]]:
        tail, self._mark_tail = self._mark_tail, ""
        rest, self.buf = self.buf + tail, ""
        if not rest:
            return []
        if self.open and self.open[0] in THINK_OPENERS:
            return [("thinking", rest[len(self.open[0]):])]
        if self.open and self.open[0] == "<tool>" and rest[len("<tool>"):].lstrip().startswith("<function") \
                and parse_tool(rest.rstrip() + "</tool>", self.names):
            return [("tool", rest.rstrip() + "</tool>")]  # P1: <tool><function="run" ...>x - the reply's last call, unclosed
        if self.open and self.open[0] == "<tool>" and not rest[len("<tool>"):].lstrip().startswith("{"):
            out: list[tuple[str, str]] = []
            self._visible(out, rest)  # never closed and no JSON body: plain text
            return out
        if self.open and self.open[0][1:].strip(" >") in self.names:
            block = rest + self.open[1]  # a named tool tag the model never closed: <research query="x">
            if parse_named(block, self.names) and ">" in rest and ATTR.search(rest.split(">", 1)[0]):
                return [("tool", block)]
            if ">" in rest and not rest.split(">", 1)[1].strip() and parse_named(block, self.names):
                # A bare tag that ends the reply: <hardware_info> (Nemotron 3.5 Super, a tool with no arguments). It
                # was left in the chat as the whole answer, and the task ended with "<hardware_info>".
                return [("tool", block)]
            out = []
            self._visible(out, rest)
            return out
        if self.open and self.open[0] == GEMMA_OPEN and parse_tool(rest.rstrip() + self.open[1], self.names):
            return [("tool", rest.rstrip() + self.open[1])]  # the last call of the reply, never closed
        if self.open and self.open[0] in ("<tool ", "<tools ") and rest.rstrip().endswith("/>") \
                and parse_tool(rest.rstrip(), self.names):
            return [("tool", rest.rstrip())]  # <tool name="write_file" path="a" content="..."/>: complete, self-closed
        if self.open:
            return [("tool_incomplete", rest + self.open[1])]
        out = []
        self._visible(out, rest)
        return out
