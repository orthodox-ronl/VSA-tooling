"""``@taal`` gaat mee bij ``.vsa`` → ``.mvsa`` en terug."""

from __future__ import annotations

import re
from pathlib import Path

from vsa.mvsa_parse import parse_mvsa
from vsa.mvsa_vsa import convert_mvsa_to_vsa_text
from vsa.parser import Parser
from vsa.vsa_comments import taal_directive_lines
from vsa.vsa_mvsa import convert_vsa_to_mvsa
from vsa.vsa_stanzas import ensure_stanza_stars
from vsa.yaml_frontmatter import strip_yaml_frontmatter

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "docs" / "specification-vsa-templates" / "library"
K5 = LIBRARY / "kondak-toon-5-groningen" / "examples" / "corpus" / "K5-groningen-zondag.vsa"

MVSA = """@do F4
@mode major

@taal ro
L: Doam-ne |
S: g -  |

@taal ro
L: Doam-ne |
S: g -  |

@taal auto
L: A-men |
S: g -  |
"""


def test_directive_lines_skip_html_comments() -> None:
    text = "een\n<!--\n@taal el\n-->\n@taal ro\ntwee\n@taal auto\n"
    assert taal_directive_lines(text) == [(5, "ro"), (7, None)]


def test_mvsa_to_vsa_writes_only_changes() -> None:
    out = convert_mvsa_to_vsa_text(MVSA, source_name="x.mvsa")
    body = strip_yaml_frontmatter(out)[1]
    assert [ln for ln in body.splitlines() if ln.startswith("@")] == [
        "@taal ro",
        "@taal auto",
    ]
    langs = [n.taal for n in Parser(body).parse().nodes if hasattr(n, "taal")]
    assert langs[0] == "ro" and langs[-1] is None


def test_vsa_to_mvsa_keeps_language_per_system(tmp_path: Path) -> None:
    original = K5.read_text(encoding="utf-8")
    body = original.replace("\nals Al{", "\n@taal ro\nals Al{", 1)
    body = body.replace("\n{//en} de", "\n@taal auto\n{//en} de", 1)
    assert body.count("@taal") == 2
    source = tmp_path / K5.name
    source.write_text(body, encoding="utf-8")

    text = convert_vsa_to_mvsa(source, library_root=LIBRARY).text
    marks = re.findall(r"^@taal (\w+)$", text, flags=re.MULTILINE)
    assert marks == ["ro", "auto"]
    systems = [s for sec in parse_mvsa(text).sections for s in sec.systems]
    langs = [s.context.taal for s in systems]
    assert langs[0] is None and "ro" in langs and langs[-1] is None


def test_stanza_stars_leave_directive_alone() -> None:
    body, _ = ensure_stanza_stars("een\n@taal ro\ntwee\n@taal auto\ndrie\n")
    assert body == "een *\n@taal ro\ntwee *\n@taal auto\ndrie\n"
