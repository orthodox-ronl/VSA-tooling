"""``:|<n>x``: een herhaling van n keer."""

from __future__ import annotations

import re
from pathlib import Path

from vsa.audio_synth import parse_playback
from vsa.mvsa_musicxml import export_mvsa_path
from vsa.mvsa_normalize import normalize_mvsa_path
from vsa.mvsa_transpose import transpose_mvsa_path
from vsa.mvsa_validate import validate_mvsa_text
from vsa.score_ir import export_mvsa_to_score_ir


def _bron(streep: str, l_streep: str | None = None) -> str:
    stemmen = "".join(f"{s}: |: do re mi {streep}\n" for s in "SATB")
    return f"@do F4\n@mode major\n\nL: |: a b c {l_streep or streep}\n{stemmen}"


def _codes(text: str) -> set[str]:
    return {d.code for d in validate_mvsa_text(text) if d.severity == "error"}


def test_aantal_komt_in_partituur_score_ir_en_audio(tmp_path: Path) -> None:
    bron = tmp_path / "drie.mvsa"
    bron.write_text(_bron(":|3x"), encoding="utf-8")
    assert not _codes(_bron(":|3x"))
    for layout in ("playback", "partituur"):
        uit = tmp_path / f"{layout}.musicxml"
        export_mvsa_path(bron, uit, layout=layout)
        assert re.search(r'times="3"', uit.read_text(encoding="utf-8")), layout
    doc = export_mvsa_to_score_ir(_bron(":|3x"), title="drie")
    assert doc["measures"][-1]["repeatTimes"] == 3
    noten, _tempos = parse_playback(tmp_path / "playback.musicxml")
    assert len(noten) == 4 * 3 * 3  # vier stemmen, drie noten, drie keer


def test_aantal_moet_overal_gelijk_en_minstens_twee_zijn() -> None:
    assert not _codes(_bron(":|2x"))
    assert "MVSA-HERHAAL" in _codes(_bron(":|1x"))
    assert _codes(_bron(":|3x", l_streep=":|4x"))


def test_herschrijven_houdt_herhaaltekens(tmp_path: Path) -> None:
    bron = tmp_path / "drie.mvsa"
    bron.write_text(_bron(":|3x"), encoding="utf-8")
    for maak in (normalize_mvsa_path, None):  # None = transponeren
        uit = tmp_path / "uit.mvsa"
        if maak:
            maak(bron, uit)
        else:
            transpose_mvsa_path(bron, uit, to="G4")
        tekst = uit.read_text(encoding="utf-8")
        assert len(re.findall(r"^[LSATB]: \|:", tekst, re.M)) == 5, tekst
        assert len(re.findall(r":\|3x", tekst)) == 5, tekst
        assert not _codes(tekst), tekst
