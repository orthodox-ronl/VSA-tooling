"""Triool ``3{…}`` op de L-regel: parse, validate, export, kuiser, renderer."""

from __future__ import annotations

import re
from fractions import Fraction

from vsa.eigen_svg import render_score_ir_svg
from vsa.mscz_partituur import _collapse_tie_runs_in_voice, _voice_real_duration
from vsa.mvsa_align import align_mvsa_text
from vsa.mvsa_kuiser import kuiser_mvsa_text
from vsa.mvsa_musicxml import export_mvsa_to_musicxml
from vsa.mvsa_parse import parse_l_positions, split_tuplet_braces, tuplet_problems
from vsa.mvsa_tuplet_braces import restore_line_tuplets, strip_line_tuplets
from vsa.mvsa_validate import validate_mvsa_text
from vsa.score_ir import export_mvsa_to_score_ir

HEAD = "@do G4\n@mode minor\n@title \"Triool\"\n@meter 4/4\n\n"

TRIOOL = HEAD + (
    "L: Al-3{hei~-li~-ge~} Moe-der ||\n"
    "S: g  -    -   -      -   /   ||\n"
    "B: e  -    -   -      -   \\   ||\n"
)

ZONDER = HEAD + (
    "L: Al-hei~-li~-ge~ Moe ||\n"
    "S: g  -    -   -   -   ||\n"
    "B: e  -    -   -   -   ||\n"
)


def _durations(xml: str, part: str) -> list[int]:
    body = xml.split(f'<part id="{part}">')[1].split("</part>")[0]
    return [int(d) for d in re.findall(r"<note>.*?<duration>(\d+)</duration>", body, re.S)]


def test_parse_groups_positions_both_spellings() -> None:
    for line in ("Al-3{hei~-li~-ge~} Moe", "Al 3{-hei~ -li~ -ge~} Moe"):
        pos = parse_l_positions(line)
        assert [p.tuplet for p in pos] == [None, 3, 3, 3, None]
        assert [p.tuplet_start for p in pos][1] and pos[3].tuplet_end
        assert pos[1].continues_word


def test_split_tuplet_braces_errors() -> None:
    assert split_tuplet_braces("a 3{b c")[2]
    assert split_tuplet_braces("a b} c")[2]
    assert split_tuplet_braces("a {b} c")[2]
    assert split_tuplet_braces("3{a 3{b} c}")[2]
    assert split_tuplet_braces("[x{y}] a")[2] == []


def test_tuplet_problems() -> None:
    assert tuplet_problems("3{a~ b~ c~}") == []
    assert tuplet_problems("3{a_ b~}") == []
    assert tuplet_problems("3{a. b. c.}") == []
    assert tuplet_problems("3{a~ b~}")
    assert tuplet_problems("5{a~ b~ c~ d~ e~}")
    assert tuplet_problems("(a 3{b c})")


def test_validate_reports_bad_tuplet() -> None:
    bad = TRIOOL.replace("3{hei~-li~-ge~}", "3{hei~-li~}-ge~")
    codes = [d.code for d in validate_mvsa_text(bad)]
    assert "MVSA-TRIOOL" in codes
    assert "MVSA-TRIOOL" not in [d.code for d in validate_mvsa_text(TRIOOL)]


def test_musicxml_durations_and_brackets() -> None:
    xml = export_mvsa_to_musicxml(TRIOOL, layout="partituur")
    assert "<divisions>12</divisions>" in xml
    assert _durations(xml, "P1")[:5] == [12, 8, 8, 8, 12]
    assert xml.count("<actual-notes>3</actual-notes>") == 6
    assert xml.count('<tuplet type="start"') == 2


def test_musicxml_without_tuplet_keeps_divisions_4() -> None:
    xml = export_mvsa_to_musicxml(ZONDER, layout="partituur")
    assert "<divisions>4</divisions>" in xml
    assert "time-modification" not in xml


def test_score_ir_tuplet_field() -> None:
    doc = export_mvsa_to_score_ir(TRIOOL, title="t")
    voices = doc["measures"][0]["voices"]
    evs = voices["S"] if isinstance(voices, dict) else voices[0]["events"]
    tuplets = [(ev.get("duration") or {}).get("tuplet") for ev in evs]
    assert [bool(t) for t in tuplets] == [False, True, True, True, False, False]
    assert tuplets[1] == {"actual": 3, "normal": 2, "start": True}
    assert tuplets[3] == {"actual": 3, "normal": 2, "stop": True}


def test_align_and_kuiser_keep_braces_idempotent() -> None:
    spread = TRIOOL.replace("Al-3{hei~-li~-ge~}", "Al 3{-hei~ -li~ -ge~}")
    assert align_mvsa_text(spread) == align_mvsa_text(TRIOOL)
    out = kuiser_mvsa_text(TRIOOL, pitch="preserve", dict_interactive=False).text
    assert "Al-3{hei-li-ge}" in out
    again = kuiser_mvsa_text(out, pitch="preserve", dict_interactive=False).text
    assert again == out


def test_strip_restore_line_roundtrip() -> None:
    line = "Al-3{hei-li-ge} Moe-der | 3{a b c} d ||"
    stripped, groups = strip_line_tuplets(line)
    assert "{" not in stripped and len(groups) == 2
    assert restore_line_tuplets(stripped, groups) == line


def test_eigen_svg_bracket_and_timing() -> None:
    doc = export_mvsa_to_score_ir(TRIOOL, title="t")
    svg = render_score_ir_svg(doc, view="notes")
    assert svg.count('class="tuplet-bracket"') == 2
    assert svg.count('class="tuplet-number"') == 2
    plain = render_score_ir_svg(export_mvsa_to_score_ir(ZONDER, title="t"))
    assert "tuplet" not in plain


_MSCX_VOICE = (
    "<Tuplet><normalNotes>2</normalNotes><actualNotes>3</actualNotes>"
    "<baseNote>quarter</baseNote></Tuplet>"
    "<Chord><durationType>quarter</durationType>"
    "<Note><pitch>67</pitch><Spanner type=\"Tie\"><Tie/><next><location>"
    "<fractions>1/4</fractions></location></next></Spanner></Note></Chord>"
    "<Chord><durationType>quarter</durationType><Note><pitch>67</pitch></Note></Chord>"
    "<Chord><durationType>quarter</durationType><Note><pitch>69</pitch></Note></Chord>"
    "<endTuplet/>"
    "<Chord><durationType>half</durationType><Note><pitch>71</pitch></Note></Chord>"
)


def test_mscz_tuplet_duration_and_no_collapse() -> None:
    assert _voice_real_duration(_MSCX_VOICE) == Fraction(1)
    assert _collapse_tie_runs_in_voice(_MSCX_VOICE).count("<Chord") == 4


OVER_MAATSTREEP = HEAD + (
    "L: de Al | -hei-li-ge ||\n"
    "S: g  -  | -    -  -  ||\n"
    "B: e  -  | -    -  -  ||\n"
)


def test_word_over_barline_gets_begin_and_hyphen() -> None:
    doc = export_mvsa_to_score_ir(OVER_MAATSTREEP, title="t")
    first = [ly["syllables"][0]["syllabic"] for ly in doc["measures"][0]["lyrics"]]
    second = [ly["syllables"][0]["syllabic"] for ly in doc["measures"][1]["lyrics"]]
    assert first == ["single", "begin"]
    assert second == ["middle", "middle", "end"]
    xml = export_mvsa_to_musicxml(OVER_MAATSTREEP, layout="partituur")
    assert "<syllabic>begin</syllabic><text>Al</text>" in xml
    svg = render_score_ir_svg(doc, view="notes")
    assert svg.count('class="hyphen"') == 3


def test_triplet_at_start_of_later_bar_is_accepted() -> None:
    """Spatie na een maatstreep verschoof de posities (onterechte MVSA-TRIOOL)."""
    from vsa.mvsa_parse import tuplet_problems

    assert tuplet_problems(" 3{a~ a~ a~} a_ ") == []
