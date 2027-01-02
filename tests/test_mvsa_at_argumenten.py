"""``@``-argumenten: met of zonder quootjes; na de sluitquote is commentaar."""

from __future__ import annotations

import pytest

from vsa.mvsa_parse import parse_mvsa
from vsa.mvsa_transpose import transpose_mvsa_text
from vsa.mvsa_validate import parse_tempo_argument, validate_mvsa_text

BODY = "L: a_ ||\nS: do ||\n"


@pytest.mark.parametrize(
    "line",
    [
        '@sectie "1e Megalinarion"',
        "@sectie '1e Megalinarion' wat hierna staat is commentaar",
        "@sectie 1e Megalinarion",
    ],
)
def test_section_id_with_spaces(line: str) -> None:
    text = f"{line}\n{BODY}"
    assert validate_mvsa_text(text) == []
    assert parse_mvsa(text).sections[0].id == "1e Megalinarion"


def test_all_directives_accept_quotes_and_comment() -> None:
    text = (
        "@do 'F4' grondtoon\n@mode \"major\" x\n@oct \"S=0\" x\n@klank 'koor' x\n"
        "@tempo \"72\" x\n@taal \"nl\" x\n@title Mijn lied\n@composer 's Morgens\n"
        f"@tekst \"P: zo\" x\n{BODY}"
    )
    assert validate_mvsa_text(text) == []
    doc = parse_mvsa(text)
    assert (doc.title, doc.composer, doc.klank, doc.tempo) == (
        "Mijn lied",
        "'s Morgens",
        "koor",
        72,
    )
    assert doc.sections[0].systems[0].context.do == "F4"


def test_blok_and_speelplan_with_quoted_ids() -> None:
    text = (
        '@speelplan "vers 1", 2, "vers 1" twee keer vers 1\n'
        f'@blok "vers 1"\n{BODY}\n@blok 2\n{BODY}'
    )
    assert validate_mvsa_text(text) == []
    assert parse_mvsa(text).speelplan == ["vers 1", "2", "vers 1"]
    assert parse_mvsa(f'@speelplan "1, 2"\n@blok 1\n{BODY}\n@blok 2\n{BODY}').speelplan == [
        "1",
        "2",
    ]


def test_tempo_label_forms() -> None:
    assert parse_tempo_argument("72 'Andante' zacht") == (72, "Andante")
    assert parse_tempo_argument("72 Andante") == (72, "Andante")


def test_transpose_keeps_quoted_do() -> None:
    out = transpose_mvsa_text('@do "F4" zo\n@mode major\nL: a_ ||\nS: do ||\n', to="G4")
    text = out if isinstance(out, str) else out.text
    assert '@do "G4" zo' in text
