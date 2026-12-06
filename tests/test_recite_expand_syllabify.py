"""``_syllables_from_lyric_text`` steunt op syllabify en is deterministisch (geen Pyphen-gokwerk)."""

from __future__ import annotations

import io
import sys

import pytest

from vsa.musicxml_recite_expand import _syllables_from_lyric_text


def _tokens(raw: str) -> list[str]:
    return [t for t, _ in _syllables_from_lyric_text(raw)]


def test_handmatige_streepjes_blijven_leidend() -> None:
    assert _syllables_from_lyric_text("Al-le-lu-ja") == [
        ("Al", "begin"),
        ("le", "middle"),
        ("lu", "middle"),
        ("ja", "end"),
    ]


@pytest.mark.parametrize(
    ("raw", "verwacht"),
    [("ge-", ["ge"]), ("-ken", ["ken"]), ("- lig,", ["lig,"]), ("-ren.", ["ren."])],
)
def test_voortzettingsstreepjes_aan_de_rand_tellen_niet_mee(
    raw: str, verwacht: list[str]
) -> None:
    assert _tokens(raw) == verwacht


def test_leeg_en_alleen_streepjes() -> None:
    assert _tokens("") == []
    assert _tokens("- -") == []


def test_onbekend_woord_blijft_heel_ook_in_interactieve_terminal(monkeypatch) -> None:
    class _Tty(io.StringIO):
        def isatty(self) -> bool:
            return True

    monkeypatch.setattr(sys, "stdin", _Tty(""))
    assert _tokens("zzqxjv") == ["zzqxjv"]
