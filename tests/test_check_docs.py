"""check_docs.py: English / Turkish documentation parity."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import check_docs  # noqa: E402

EN = """# Title

[Türkçe](DOC.tr.md) · **English**

<img src="shots/banner_en_2.png">

## v1.2.0 (2026-12-05)
- item, see [guide](GUIDE.md)

| a | b |
|---|---|
| 1 | 2 |

```bash
run
```
"""

TR = """# Başlık

**Türkçe** · [English](DOC.md)

<img src="shots/banner_tr_2.png">

## v1.2.0 (2026-12-05)
- madde, bkz. [rehber](GUIDE.tr.md)

| a | b |
|---|---|
| 1 | 2 |

```bash
run
```
"""


def _pair(tmp_path, en, tr):
    e, t = tmp_path / "DOC.md", tmp_path / "DOC.tr.md"
    e.write_text(en, encoding="utf-8")
    t.write_text(tr, encoding="utf-8")
    return check_docs.compare(e, t)


def test_matching_pair_passes(tmp_path):
    assert _pair(tmp_path, EN, TR) == []


def test_missing_section_table_row_and_link_fail(tmp_path):
    tr = TR.replace("## v1.2.0 (2026-12-05)", "## Sürüm").replace("| 1 | 2 |\n", "").replace("[English](DOC.md)", "English")
    problems = " | ".join(_pair(tmp_path, EN, tr))
    assert "version headings differ" in problems
    assert "table rows" in problems
    assert "does not link to DOC.md" in problems


def test_extra_heading_code_block_and_image_fail(tmp_path):
    tr = TR + "\n## Ek\n\n```\nx\n```\n\n![x](shots/other.png)\n"
    problems = " | ".join(_pair(tmp_path, EN, tr))
    assert "## headings 1 vs 2" in problems
    assert "code blocks 1 vs 2" in problems
    assert "images differ" in problems


def test_missing_twin_reported(tmp_path):
    (tmp_path / "ONLY.tr.md").write_text("# x\n", encoding="utf-8")
    _, problems = check_docs.pairs([tmp_path / "ONLY.tr.md"])
    assert problems and "English twin" in problems[0]


def test_repository_docs_match():
    found, problems = check_docs.pairs(check_docs.doc_files())
    for e, t in found:
        problems += check_docs.compare(e, t)
    assert problems == []
