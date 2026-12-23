"""Gesplitste stemmen in de eigen muziekrenderer (O41)."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

import pytest

from vsa.eigen_svg import render_score_ir_svg
from vsa.mvsa_parse import split_stems_allowed
from vsa.score_ir import export_mvsa_to_score_ir

HEAD = "@do F4\n@mode major\n@oct S=0 A=0 T=-1 B=-1 B2=-1\n\n"


def _piece(lyric: str, b: str, b2: str) -> str:
    voice = lambda name, tokens: f"{name}: {tokens} ||\n"  # noqa: E731
    # S, A en T volgen de melisma-slots van B.
    high = " ".join("&".join("a" * (t.count("&") + 1)) for t in b.split())
    return (
        f"{HEAD}L: {lyric} ||\n"
        + voice("S", high)
        + voice("A", high.replace("a", "f"))
        + voice("T", high.replace("a", "c"))
        + voice("B", b)
        + voice("B2", b2)
    )


def _render(source: str, view: str = "notes") -> ET.Element:
    with split_stems_allowed():
        doc = export_mvsa_to_score_ir(source)
    return ET.fromstring(render_score_ir_svg(doc, view=view))


def _notes(root: ET.Element, voice: str) -> list[ET.Element]:
    return [g for g in root.iter() if g.get("data-voice") == voice and g.get("data-cx")]


def _stems(root: ET.Element, voice: str) -> list[ET.Element]:
    return [
        line
        for line in root.iter()
        if line.get("data-voice") == voice and "stem " in (line.get("class") or "")
    ]


def test_same_pitch_is_one_head():
    root = _render(_piece("Heer", "f", "f"))
    (b,), (b2,) = _notes(root, "B"), _notes(root, "B2")
    assert (b.get("data-cx"), b.get("data-cy")) == (b2.get("data-cx"), b2.get("data-cy"))
    assert b.get("data-shared-head") is None
    assert b2.get("data-shared-head") == "1"


def test_same_rhythm_shares_the_stem():
    root = _render(_piece("Heer", "f", "f-"))
    (stem,), (stem2,) = _stems(root, "B"), _stems(root, "B2")
    assert stem.get("x1") == stem2.get("x1")
    assert stem.get("y2") == stem2.get("y2")


def test_same_rhythm_shares_the_beam():
    root = _render(_piece("Heer.&.", "f&g", "d&e"))
    beams = [
        (line.get("x1"), line.get("y1"), line.get("x2"), line.get("y2"))
        for line in root.iter()
        if line.get("class") == "beam" and line.get("data-voice") in {"B", "B2"}
    ]
    assert len(beams) == 2 and beams[0] == beams[1]


def test_second_within_a_chord_keeps_one_stem():
    root = _render(_piece("Heer", "g", "f"))
    (b,), (b2,) = _notes(root, "B"), _notes(root, "B2")
    assert float(b2.get("data-cx")) < float(b.get("data-cx"))
    assert _stems(root, "B")[0].get("x1") == _stems(root, "B2")[0].get("x1")


def test_different_rhythm_gets_its_own_stem_beside():
    # B houdt aan (halve), B2 beweegt (twee kwarten).
    root = _render(_piece("Heer~&~", "f&f", "d&e"))
    (b,) = _notes(root, "B")
    first, _second = _notes(root, "B2")
    assert float(first.get("data-cx")) > float(b.get("data-cx")) + 8
    assert _stems(root, "B2")[0].get("x1") != _stems(root, "B")[0].get("x1")


@pytest.mark.parametrize("view", ["notes", "vsa-notes", "vsa"])
def test_all_views_render_split_stems(view):
    _render(_piece("Heer~&~ lof", "f&g f", "d&d f-"), view)


def test_voice_names_for_the_player():
    root = _render(_piece("Heer", "f", "f-"))
    names = {g.get("data-voice") for g in root.iter() if g.get("class", "").startswith("note ")}
    assert names == {"S", "A", "T", "B", "B2"}
    assert re.search(r"voice-B2", ET.tostring(root, encoding="unicode"))
