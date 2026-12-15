"""Tests for mvsa normalize (pitch-form rewrite)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from vsa.mvsa_musicxml import export_mvsa_to_musicxml
from vsa.mvsa_normalize import normalize_mvsa_text
from vsa.mvsa_validate import validate_mvsa_text
from vsa.pitch_resolver import ehm_to_motion

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "mvsa"
# Schets-secties (schets3-oct-doremi, schets4-ehm, …) staan in het test-fixture.
ALLELUIA = EXAMPLES / "test-alleluia-toon-8.mvsa"


def _vierstemmig(xml: str) -> str:
    """Blad-export (SA/TB) naar vier monofone parts P1..P4 voor stem-asserts."""
    from vsa.musicxml_satb_layout import ensure_playback_musicxml

    return ensure_playback_musicxml(xml)


def _part_pitches(xml: str, part_id: str) -> list[tuple[str, str, str]]:
    xml = _vierstemmig(xml)
    marker = f'<part id="{part_id}">'
    body = xml.split(marker)[1].split("</part>")[0]
    return re.findall(
        r"<step>(\w)</step>(?:<alter>(-?\d)</alter>)?<octave>(\d)</octave>",
        body,
    )


def _all_pitches(xml: str) -> dict[str, list[tuple[str, str, str]]]:
    return {pid: _part_pitches(xml, pid) for pid in ("P1", "P2", "P3", "P4")}


def test_ehm_digit_forms():
    assert ehm_to_motion("/3") == (3, 0.0)
    assert ehm_to_motion("\\2") == (-2, 0.0)
    assert ehm_to_motion("//") == (2, 0.0)


def test_normalize_pitch_alias_a_g_matches_abc():
    text = ALLELUIA.read_text(encoding="utf-8")
    via_alias = normalize_mvsa_text(text, pitch="a-g", octave_style="@oct")
    via_abc = normalize_mvsa_text(text, pitch="abc", octave_style="@oct")
    assert via_alias == via_abc
    from vsa.mvsa_normalize import canonicalize_pitch_form

    assert canonicalize_pitch_form("a-g") == "abc"
    assert canonicalize_pitch_form("doremi") == "doremi"


def test_normalize_preserve_keeps_source_spellings():
    text = """\
@do F4
@mode major

@sectie a
L: Komt_ ||
S: bb4 ||
A: g4 ||
T: d4 ||
B: g3 ||

@oct S=0 A=0 T=-1 B=-1
@sectie b
L: Komt_ ||
S: fa ||
A: re ||
T: la ||
B: re ||
"""
    out = normalize_mvsa_text(text)  # default preserve
    assert "bb4" in out
    assert "fa" in out
    assert "g3" in out
    # Must not rewrite a-g sketch to doremi-only
    assert re.search(r"^S:\s*bb4\b", out, re.M)
    assert re.search(r"^S:\s*fa\b", out, re.M)
    diags = validate_mvsa_text(out)
    assert not [d for d in diags if d.severity == "error"]


def test_normalize_abc_pitch_equivalent_schets2():
    text = ALLELUIA.read_text(encoding="utf-8")
    section = "schets3-oct-doremi"
    before = export_mvsa_to_musicxml(text, section_id=section)
    normalized = normalize_mvsa_text(text, pitch="abc", octave_style="@oct")
    diags = validate_mvsa_text(normalized)
    assert not [d for d in diags if d.severity == "error"]
    after = export_mvsa_to_musicxml(normalized, section_id=section)
    assert _all_pitches(before) == _all_pitches(after)


def test_normalize_doremi_abc_doremi_roundtrip():
    text = ALLELUIA.read_text(encoding="utf-8")
    section = "schets3-oct-doremi"
    before = export_mvsa_to_musicxml(text, section_id=section)
    mid = normalize_mvsa_text(text, pitch="abc", octave_style="@oct")
    back = normalize_mvsa_text(mid, pitch="doremi", octave_style="@oct")
    after = export_mvsa_to_musicxml(back, section_id=section)
    assert _all_pitches(before) == _all_pitches(after)


def test_normalize_vsa_pitch_equivalent_schets2():
    text = ALLELUIA.read_text(encoding="utf-8")
    section = "schets3-oct-doremi"
    before = export_mvsa_to_musicxml(text, section_id=section)
    normalized = normalize_mvsa_text(text, pitch="vsa", octave_style="@oct")
    diags = validate_mvsa_text(normalized)
    assert not [d for d in diags if d.severity == "error"]
    after = export_mvsa_to_musicxml(normalized, section_id=section)
    assert _all_pitches(before) == _all_pitches(after)


def test_export_alleluia_ehm_section():
    text = ALLELUIA.read_text(encoding="utf-8")
    xml = export_mvsa_to_musicxml(text, section_id="schets4-ehm")
    assert _part_pitches(xml, "P1")[0] == ("B", "-1", "4")


def test_normalize_vsa_writes_relative_identifiers():
    text = """\
@do F4
@mode major

@sectie demo
L: a_ b_ ||
S: do re ||
A: do re ||
T: do re ||
B: do re ||
"""
    out = normalize_mvsa_text(text, pitch="vsa", octave_style="@oct", align=False)
    assert "S-:" in out
    assert "A-:" in out
    assert re.search(r"^S:", out, re.M) is None


def test_normalize_doremi_strips_identifier_ehm():
    text = """\
@do F4
@mode major

@sectie demo
L: a_ ||
S-: / ||
A-: - ||
T-: - ||
B-: - ||
"""
    out = normalize_mvsa_text(text, pitch="doremi", octave_style="@oct", align=False)
    assert "S-:" not in out
    assert "S:" in out


def test_normalize_ag_vsa_relative_first_ehm_eindanker():
    text = """\
@do F4
@mode major

@sectie demo
L: a_ b_ c_ ||
S: bb4 c5 d5 ||
A: g4 a4 bb4 ||
T: d4 e4 f4 ||
B: g3 a3 bb3 ||
"""
    out = normalize_mvsa_text(text, pitch="ag-vsa", octave_style="@oct", align=False)
    diags = validate_mvsa_text(out)
    assert not [d for d in diags if d.severity == "error"], (diags, out)
    s = next(ln for ln in out.splitlines() if ln.startswith("S:"))
    # Relatieve a–g first; EHM after; relatief eindanker; no S-: identifier.
    assert "S-:" not in out
    assert re.search(r"^S:\s*[Bb]b\b", s), s
    assert not re.search(r"^S:\s*[Bb]b4\b", s), s
    assert re.search(r"[/\\]", s), s
    assert re.search(r"\|\|d\s*$", s), s
    before = export_mvsa_to_musicxml(text, section_id="demo")
    after = export_mvsa_to_musicxml(out, section_id="demo")
    assert _all_pitches(before) == _all_pitches(after)


def test_normalize_ag_vsa_none_keeps_scientific():
    text = """\
@do F4
@mode major

@sectie demo
L: a_ b_ c_ ||
S: bb4 c5 d5 ||
A: g4 a4 bb4 ||
T: d4 e4 f4 ||
B: g3 a3 bb3 ||
"""
    out = normalize_mvsa_text(text, pitch="ag-vsa", octave_style="none", align=False)
    s = next(ln for ln in out.splitlines() if ln.startswith("S:"))
    assert re.search(r"^S:\s*[Bb]b4\b", s), s
    assert re.search(r"\|\|d5\s*$", s), s


def test_normalize_octave_style_none_rejects_doremi():
    text = """\
@do F4
@mode major

@sectie demo
L: a_ ||
S: fa ||
A: re ||
T: la ||
B: re ||
"""
    from vsa.mvsa_normalize import MvsaNormalizeError

    with pytest.raises(MvsaNormalizeError, match="none.*doremi"):
        normalize_mvsa_text(text, pitch="doremi", octave_style="none")


def test_normalize_abc_relative_with_oct():
    text = """\
@do F4
@mode major
@oct S=0 A=0 T=-1 B=-1

@sectie demo
L: a_ ||
S: bb4 ||
A: g4 ||
T: d4 ||
B: g3 ||
"""
    out = normalize_mvsa_text(text, pitch="a-g", octave_style="@oct", align=False)
    s = next(ln for ln in out.splitlines() if ln.startswith("S:"))
    b = next(ln for ln in out.splitlines() if ln.startswith("B:"))
    assert re.search(r"^S:\s*[Bb]b\b", s), s
    assert not re.search(r"[Bb]b4", s), s
    # B met writing_oct=-1: g3 ligt in schrijf-do-octaaf → kale g
    assert re.search(r"^B:\s*g\b", b), b
    before = export_mvsa_to_musicxml(text, section_id="demo")
    after = export_mvsa_to_musicxml(out, section_id="demo")
    assert _all_pitches(before) == _all_pitches(after)


def test_normalize_ag_vsa_resets_absolute_per_system():
    text = """\
@do F4
@mode major

@sectie demo
L: a_ ||
S: bb4 ||
A: g4 ||
T: d4 ||
B: g3 ||

L: b_ ||
S: bb4 ||
A: g4 ||
T: d4 ||
B: g3 ||
"""
    out = normalize_mvsa_text(text, pitch="ag-vsa", octave_style="@oct", align=False)
    s_lines = [ln for ln in out.splitlines() if ln.startswith("S:")]
    assert len(s_lines) == 2
    for ln in s_lines:
        assert re.search(r"^S:\s*[Bb]b\b", ln), ln
        assert re.search(r"\|\|[Bb]b\s*$", ln), ln
