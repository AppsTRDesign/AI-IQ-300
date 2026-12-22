"""Round 2026-11-22e: real-model GitHub/Google findings."""
from app.tools.agent_tools import mcp_repair


def test_enum_value_moved_to_its_key():
    schema = {"properties": {"query": {"type": "string"}, "sort": {"enum": ["stars", "updated"]},
                             "order": {"enum": ["asc", "desc"]}}, "required": ["query"]}
    out, fixed = mcp_repair(schema, {"query": "user:x", "order": "updated"})
    assert out == {"query": "user:x", "sort": "updated"}
    assert fixed


def test_enum_left_alone_when_valid_or_ambiguous():
    schema = {"properties": {"a": {"enum": ["x"]}, "b": {"enum": ["y"]}, "c": {"enum": ["y"]}}}
    assert mcp_repair(schema, {"a": "x"})[0] == {"a": "x"}
    assert mcp_repair(schema, {"a": "y"})[0] == {"a": "y"}  # two homes: not guessed


