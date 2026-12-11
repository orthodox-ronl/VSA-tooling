"""``@melodie``: melodiestem in .mvsa (keywords.md; contract E3, T2)."""

from __future__ import annotations

import pytest

from vsa.mvsa_kuiser import kuiser_mvsa_text
from vsa.mvsa_normalize import normalize_mvsa_text
from vsa.mvsa_parse import parse_mvsa
from vsa.mvsa_transpose import transpose_mvsa_text
from vsa.mvsa_validate import validate_mvsa_text
from vsa.mvsa_vsa import MvsaVsaError, convert_mvsa_to_vsa_text
from vsa.score_ir import export_mvsa_to_score_ir

SYSTEEM = """\
L: Heer, |
S: a     |
A: f     |
T: c     |
B: f     |
"""


def _bron(kop: str = "") -> str:
    return f"@do F4\n@mode major\n{kop}@oct T=-1 B=-1\n\n{SYSTEEM}"


def _melodie_errors(text: str) -> list[str]:
    return [d.message for d in validate_mvsa_text(text) if d.code == "MVSA-MELODIE"]


def test_zonder_keyword_geen_melodie_en_geen_ir_sleutel() -> None:
    assert parse_mvsa(_bron()).melodie is None
    assert "melodie" not in export_mvsa_to_score_ir(_bron())["meta"]


def test_keyword_komt_in_parse_en_score_ir() -> None:
    text = _bron("@melodie a\n")
    assert _melodie_errors(text) == []
    assert not [d for d in validate_mvsa_text(text) if d.code == "MVSA-DIRECTIVE"]
    assert parse_mvsa(text).melodie == "a"
    assert export_mvsa_to_score_ir(text)["meta"]["melodie"] == "A"


@pytest.mark.parametrize(
    "text",
    [
        _bron("@melodie\n"),
        _bron("@melodie S A\n"),
        _bron("@melodie L\n"),
        _bron("@melodie X\n"),
        _bron("@melodie A\n@melodie T\n"),
        _bron() + "\n@melodie A\n" + SYSTEEM,
    ],
    ids=["leeg", "twee", "lyrics", "onbekend", "dubbel", "te-laat"],
)
def test_foute_melodie_is_een_error(text: str) -> None:
    assert len(_melodie_errors(text)) == 1


def test_e3_mvsa_vsa_volgt_melodie() -> None:
    uit = convert_mvsa_to_vsa_text(_bron("@melodie A\n"), source_name="x.mvsa")
    assert "stem: A" in uit
    expliciet = convert_mvsa_to_vsa_text(
        _bron("@melodie A\n"), source_name="x.mvsa", voice="S"
    )
    assert "stem: S" in expliciet
    assert "stem: S" in convert_mvsa_to_vsa_text(_bron(), source_name="x.mvsa")


def test_e3_melodie_maakt_s_overbodig() -> None:
    text = "@melodie A\n\nL: Heer, |\nA: f     |\n"
    assert "stem: A" in convert_mvsa_to_vsa_text(text, source_name="x.mvsa")
    with pytest.raises(MvsaVsaError):
        convert_mvsa_to_vsa_text(
            text.replace("@melodie A\n", ""), source_name="x.mvsa"
        )


def test_herschrijvers_bewaren_melodie() -> None:
    text = _bron("@melodie A\n")
    for uit in (
        normalize_mvsa_text(text),
        transpose_mvsa_text(text, to="G4"),
        normalize_mvsa_text(text, pitch="doremi"),
        kuiser_mvsa_text(text).text,
    ):
        assert parse_mvsa(uit).melodie == "A", uit
