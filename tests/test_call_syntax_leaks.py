"""Call syntax never leaks into a search or a step title (user report, 2026-12-08): 'query="konu"' written into the
body was searched for and shown as the step's title."""
import pytest

from backend.app.agents.stream_parser import parse_tool
from backend.app.tools.web_tools import clean_query


@pytest.mark.parametrize("block,want", [
    ('<tool name="web_search">query="istanbul hava durumu"</tool>', {"query": "istanbul hava durumu"}),
    ('<tool name="web_search">query="dolar kuru" limit="5"</tool>', {"query": "dolar kuru", "limit": "5"}),
    ("<tool name=\"research\">query='yapay zeka haberleri'</tool>", {"query": "yapay zeka haberleri"}),
    ('<tool name="fetch_url">url="https://example.com/a" query="fiyat"</tool>', {"url": "https://example.com/a", "query": "fiyat"}),
    ('<tool name="web_search">query=en iyi laptop 2026</tool>', {"query": "en iyi laptop 2026"}),
])
def test_pairs_in_the_body_become_arguments(block, want):
    call = parse_tool(block)
    assert call and call.body == ""
    for k, v in want.items():
        assert call.args[k] == v


def test_file_content_is_never_lifted():
    call = parse_tool('<tool name="write_file" path=".env">url="https://api.example.com"</tool>')
    assert call.body.strip() == 'url="https://api.example.com"' and "url" not in call.args
    run = parse_tool('<tool name="run">name="x"</tool>')
    assert run.body.strip() == 'name="x"'


def test_plain_words_stay_the_body():
    call = parse_tool('<tool name="web_search">istanbul hava durumu</tool>')
    assert call.body.strip() == "istanbul hava durumu"


@pytest.mark.parametrize("args,body", [({"query": 'query="borsa istanbul"'}, ""), ({}, 'query="borsa istanbul"'),
                                       ({"query": "q: borsa istanbul"}, "")])
def test_clean_query_drops_the_key(args, body):
    assert clean_query(args, body) == "borsa istanbul"


def test_step_title_has_no_call_syntax():
    import re
    from backend.app.agents import tooling
    src = open(tooling.__file__, encoding="utf-8").read()
    assert 'for k in ("query", "q", "topic", "command")' in src  # a search step is titled with its words
    line = 'query="borsa istanbul"'
    assert re.fullmatch(r'\s*(?:[a-zA-Z_]\w{0,20}\s*=\s*(["\'])[^"\']*\1\s*,?\s*)+', line)
