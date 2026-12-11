"""Tests for score → mvsa import (roundtrip via MusicXML)."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from vsa.musicxml_package import write_musicxml_output
from vsa.musicxml_playback_normalize import normalize_playback_musicxml
from vsa.mvsa_import import (
    DEFAULT_SYSTEM_SOFT_WIDTH,
    IMPORT_SKETCH_WARNING_BANNER,
    do_from_fifths,
    import_score_to_mvsa,
    join_import_syllables,
    parse_musicxml_satb,
    read_mscz_key_fifths,
    score_to_mvsa,
)
from vsa.mvsa_musicxml import export_mvsa_to_musicxml
from vsa.mvsa_validate import validate_mvsa_text

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "mvsa"
# Schets-secties (schets3-oct-doremi, …) staan in het test-fixture.
ALLELUIA = EXAMPLES / "test-alleluia-toon-8.mvsa"


def _part_pitches(xml: str, part_id: str) -> list[tuple[str, str, str]]:
    marker = f'<part id="{part_id}">'
    body = xml.split(marker)[1].split("</part>")[0]
    return re.findall(
        r"<step>(\w)</step>(?:<alter>(-?\d)</alter>)?<octave>(\d)</octave>",
        body,
    )


def _all_pitches(xml: str) -> dict[str, list[tuple[str, str, str]]]:
    return {pid: _part_pitches(xml, pid) for pid in ("P1", "P2", "P3", "P4")}


def test_roundtrip_mvsa_mxl_mvsa_pitch_doremi(tmp_path: Path):
    text = ALLELUIA.read_text(encoding="utf-8")
    section = "schets3-oct-doremi"
    before = export_mvsa_to_musicxml(text, section_id=section)
    mxl = tmp_path / "schets2.mxl"
    write_musicxml_output(mxl, before)

    imported = import_score_to_mvsa(mxl, pitch="doremi", octave_style="@oct")
    diags = validate_mvsa_text(imported)
    assert not [d for d in diags if d.severity == "error"], diags

    after = export_mvsa_to_musicxml(imported)
    assert _all_pitches(before) == _all_pitches(after)


def test_roundtrip_mvsa_mxl_mvsa_pitch_abc(tmp_path: Path):
    text = ALLELUIA.read_text(encoding="utf-8")
    section = "schets3-oct-doremi"
    before = export_mvsa_to_musicxml(text, section_id=section)
    mxl = tmp_path / "schets2.mxl"
    write_musicxml_output(mxl, before)

    imported = import_score_to_mvsa(mxl, pitch="abc", octave_style="@oct")
    diags = validate_mvsa_text(imported)
    assert not [d for d in diags if d.severity == "error"], diags
    after = export_mvsa_to_musicxml(imported)
    assert _all_pitches(before) == _all_pitches(after)


def test_sa_tb_normalize_then_import_keeps_lyric_slots():
    """MuseScore-achtige SA/TB: na explode geen melisma-explosie op laatste lettergreep."""
    xml = """\
<?xml version="1.0" encoding="UTF-8"?>
<score-partwise version="4.0">
  <work><work-title>Proef</work-title></work>
  <part-list>
    <score-part id="P1"><part-name></part-name></score-part>
  </part-list>
  <part id="P1">
    <measure number="1">
      <attributes>
        <divisions>2</divisions>
        <key><fifths>-1</fifths></key>
        <staves>2</staves>
        <clef number="1"><sign>G</sign><line>2</line></clef>
        <clef number="2"><sign>F</sign><line>4</line></clef>
      </attributes>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>2</duration><voice>1</voice><type>quarter</type>
        <staff>1</staff>
        <lyric number="1"><syllabic>single</syllabic><text>Wij</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>1</duration><voice>1</voice><type>eighth</type>
        <staff>1</staff>
        <lyric number="1"><syllabic>single</syllabic><text>die</text></lyric>
      </note>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>1</duration><voice>1</voice><type>eighth</type>
        <staff>1</staff>
        <lyric number="1"><syllabic>single</syllabic><text>de</text></lyric>
      </note>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>1</duration><voice>1</voice><type>eighth</type>
        <staff>1</staff>
        <lyric number="1"><syllabic>begin</syllabic><text>Che</text></lyric>
      </note>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>1</duration><voice>1</voice><type>eighth</type>
        <staff>1</staff>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>2</duration><voice>1</voice><type>quarter</type>
        <staff>1</staff>
        <lyric number="1"><syllabic>end</syllabic><text>ru</text></lyric>
      </note>
      <backup><duration>8</duration></backup>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>2</duration><voice>2</voice><type>quarter</type>
        <staff>1</staff>
      </note>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>1</duration><voice>2</voice><type>eighth</type>
        <staff>1</staff>
      </note>
      <note>
        <pitch><step>E</step><octave>4</octave></pitch>
        <duration>1</duration><voice>2</voice><type>eighth</type>
        <staff>1</staff>
      </note>
      <note>
        <pitch><step>D</step><octave>4</octave></pitch>
        <duration>1</duration><voice>2</voice><type>eighth</type>
        <staff>1</staff>
      </note>
      <note>
        <pitch><step>E</step><octave>4</octave></pitch>
        <duration>1</duration><voice>2</voice><type>eighth</type>
        <staff>1</staff>
      </note>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>2</duration><voice>2</voice><type>quarter</type>
        <staff>1</staff>
      </note>
      <backup><duration>8</duration></backup>
      <note>
        <pitch><step>C</step><octave>4</octave></pitch>
        <duration>8</duration><voice>5</voice><type>whole</type>
        <staff>2</staff>
      </note>
      <backup><duration>8</duration></backup>
      <note>
        <pitch><step>F</step><octave>3</octave></pitch>
        <duration>8</duration><voice>6</voice><type>whole</type>
        <staff>2</staff>
      </note>
    </measure>
  </part>
</score-partwise>
"""
    cleaned = normalize_playback_musicxml(xml, apply_timing=False)
    score = parse_musicxml_satb(cleaned)
    text = score_to_mvsa(score, pitch_form="abc", system_soft_width=80)
    l_line = next(line for line in text.splitlines() if line.startswith("L:"))
    s_line = next(line for line in text.splitlines() if line.startswith("S:"))
    a_line = next(line for line in text.splitlines() if line.startswith("A:"))
    first_l = l_line.split("|", 1)[0]
    first_s = s_line.split("|", 1)[0]
    first_a = a_line.split("|", 1)[0]
    assert re.search(r"\bWij\b", first_l)  # lone standaard-``~`` weggelaten
    assert "Wij~" not in first_l
    assert "Che.&." in first_l
    assert "-ru" in first_l
    # "ru" is one quarter — not a long melisma tail of filler notes.
    after_ru = first_l.split("-ru", 1)[1]
    assert not after_ru.startswith("~")
    token = after_ru.split()[0] if after_ru.split() else ""
    assert "&" not in token
    # Same height as previous position → ``-`` (niet opnieuw ``a``).
    assert re.search(r"a\s+-\s+g\s+f&g\s+a\b", first_s)
    assert re.search(r"\bf\b", first_a)
    assert "c&c&c&c" not in first_a.replace(" ", "")
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], diags


def test_repeated_pitch_with_lyrics_collapses_to_recite():
    """Same-pitch notes each with a lyric → one recite; holds only for melisma."""
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>0</fifths></key></attributes>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>a</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>b</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>c</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>d</text></lyric>
      </note>
    </measure>
    <measure number="2">
      <note>
        <pitch><step>B</step><octave>4</octave></pitch>
        <duration>2</duration><type>half</type>
        <lyric number="1"><syllabic>single</syllabic><text>e</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>f</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>begin</syllabic><text>g</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
    </measure>
    <measure number="2">
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>2</duration><type>half</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
    </measure>
    <measure number="2">
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration><type>half</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
    </measure>
    <measure number="2">
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>2</duration><type>half</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc", system_soft_width=200)
    l_line = next(ln for ln in text.splitlines() if ln.startswith("L:"))
    s_line = next(ln for ln in text.splitlines() if ln.startswith("S:"))
    # maat1: three same-pitch lyrics → one recite; then d on b
    assert "(a b c)" in l_line
    assert re.search(r"a\s+b\b", s_line)
    assert not re.search(r"a\s+-\s+-", s_line)
    # maat2: pair f + g stays separate (drempel ≥3); g + lyric-less → melisma
    # (``f`` single + ``g`` begin are two words; untied repeat → ``=``).
    assert "(f g)" not in l_line
    assert re.search(r"\bf\s+g~&~", l_line), l_line
    assert re.search(r"-\s*&\s*=", s_line), s_line
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_join_import_syllables_repairs_musescore_word_boundaries():
    """Syllabic-aware join + targeted MuseScore hacks."""
    assert join_import_syllables(
        ["Wij", "heb", "ben", "het", "wa", "re"],
        ["single", "begin", "middle", "middle", "end", "single"],
    ) == "Wij heb-ben het wa-re"
    assert join_import_syllables(
        ["Ver", "vuld zij on-ze mond", "met"]
    ) == "Ver-vuld zij on-ze mond met"
    assert join_import_syllables(
        ["he", "mel", "se", "Geest"],
        ["begin", "middle", "end", "single"],
    ) == "he-mel-se-Geest"
    # MuseScore often puts ``Geest`` as chain ``end`` (N≥4 bigrams + merge).
    assert join_import_syllables(
        ["he", "mel", "se", "Geest"],
        ["begin", "middle", "middle", "end"],
    ) == "he-mel-se-Geest"
    # Same result when MuseScore marks all as single.
    assert join_import_syllables(
        ["he", "mel", "se", "Geest"],
        ["single", "single", "single", "single"],
    ) == "he-mel-se-Geest"
    # Underlay string with spaces: glue ``aan``+``bid-den``.
    assert join_import_syllables(
        ["aan bid-den de on-deel-ba-re"], ["single"]
    ) == "aan-bid-den de on-deel-ba-re"
    # Closed-class: ``ons``+``heeft`` / ``Gij``+``hebt`` must not glue.
    assert join_import_syllables(
        ["ons", "heeft"], ["single", "single"]
    ) == "ons heeft"
    assert join_import_syllables(
        ["Gij", "hebt"], ["single", "single"]
    ) == "Gij hebt"
    # Pending single prepends into begin…end (``aan-bid-den``).
    assert join_import_syllables(
        ["aan", "bid", "den"],
        ["single", "begin", "end"],
    ) == "aan-bid-den"
    # Or extends into an already-hyphenated MuseScore token.
    assert join_import_syllables(
        ["aan", "bid-den"], ["single", "single"]
    ) == "aan-bid-den"
    # Trailing attach yields to a better next word (``ge-loof``).
    assert join_import_syllables(
        ["wa", "re", "ge", "loof"],
        ["begin", "end", "single", "single"],
    ) == "wa-re ge-loof"
    # Short capital compounds (allowlist); not ``Licht-aan``.
    assert join_import_syllables(
        ["Be", "waar", "ons", "in"],
        ["single", "single", "single", "single"],
    ) == "Be-waar ons in"
    assert join_import_syllables(
        ["Ont", "ferm"], ["single", "single"]
    ) == "Ont-ferm"
    assert join_import_syllables(
        ["Licht", "aan"], ["single", "single"]
    ) == "Licht aan"
    # Embedded spaces in end lyric (psalm-zin-gen voor …).
    assert join_import_syllables(
        ["psalm", "zin-gen voor mijn God,"],
        ["begin", "end"],
    ) == "psalm-zin-gen voor mijn God,"
    # Premature MuseScore end leaves ``we der ke`` spaced; recite-repair joins them.
    assert join_import_syllables(
        ["hij", "zal", "we", "der", "ke", "ren"],
        ["begin", "middle", "middle", "end", "middle", "end"],
    ) == "hij zal we der ke ren"
    # Double begin (Jacob / zondaars).
    assert join_import_syllables(
        ["Ja", "co", "b,"], ["begin", "begin", "end"]
    ) == "Ja-cob,"
    assert join_import_syllables(
        ["zon", "daar", "s."], ["begin", "begin", "end"]
    ) == "zon-daars"
    # False compounds stay spaced.
    assert join_import_syllables(
        ["dag", "gaan"], ["single", "single"]
    ) == "dag gaan"
    assert join_import_syllables(
        ["Heer", "richt"], ["begin", "middle"]
    ) == "Heer richt"
    assert join_import_syllables(
        ["Heer", "richt", "de"], ["begin", "middle", "end"]
    ) == "Heer richt de"
    assert join_import_syllables(
        ["steun", "van"], ["single", "single"]
    ) == "steun van"
    assert join_import_syllables(
        ["van", "ge"], ["single", "single"]
    ) == "van ge"


def test_repair_recite_underlay_splits_false_compounds_and_fills_gaps():
    from vsa.mvsa_import import _repair_recite_underlay

    assert _repair_recite_underlay("en hij zal we der ke") == "en hij zal we-der-ke"
    assert _repair_recite_underlay("op die dag gaan al") == "op die dag gaan al"
    assert _repair_recite_underlay("Hij is de steun-van") == "Hij is de steun van"
    assert (
        _repair_recite_underlay("de Heer-richt de ge bro")
        == "de Heer richt de ge-bro"
    )
    assert (
        _repair_recite_underlay("psalm-zin gen voor mijn God, zo")
        == "psalm-zin-gen voor mijn God, zo"
    )


def test_pair_of_same_pitch_lyrics_does_not_collapse_to_recite():
    """Exactly two same-pitch syllables (e.g. we/gen) stay separate positions."""
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>-1</fifths></key></attributes>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>2</duration><type>half</type>
        <lyric number="1"><syllabic>middle</syllabic><text>we</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>2</duration><type>half</type>
        <lyric number="1"><syllabic>end</syllabic><text>gen</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>2</duration><type>half</type></note>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>2</duration><type>half</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>2</duration><type>half</type></note>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>2</duration><type>half</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>G</step><octave>3</octave></pitch><duration>2</duration><type>half</type></note>
      <note><pitch><step>G</step><octave>3</octave></pitch><duration>2</duration><type>half</type></note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    l_line = next(ln for ln in text.splitlines() if ln.startswith("L:"))
    assert "(we" not in l_line
    assert "(we-gen)" not in l_line
    assert "we" in l_line and "gen" in l_line
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_simple_flanks_absorb_into_multi_syllable_underlay_recite():
    """Ver + underlay + met on one pitch → one recite (MuseScore underlay)."""
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>-1</fifths></key></attributes>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>Ver</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic>
          <text>vuld zij on-ze mond</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>met</text></lyric>
      </note>
      <note>
        <pitch><step>C</step><octave>5</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>Uw</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>G</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>G</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>G</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>G</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    l_line = next(ln for ln in text.splitlines() if ln.startswith("L:"))
    first = l_line.split("|", 1)[0]
    assert "Ver~" not in first
    assert "met~" not in first
    assert "(Ver-vuld zij on-ze mond met)" in first
    assert "Uw~" in first or "Uw" in first
    s_line = next(ln for ln in text.splitlines() if ln.startswith("S:"))
    # Default octave-style=@oct → relatieve a–g (geen wetenschappelijk cijfer).
    assert re.search(r"[Bb]b\s+c\b", s_line)
    assert not re.search(r"[Bb]b4", s_line)
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_same_pitch_syllabic_run_collapses_like_musescore_recite():
    """MuseScore-style expanded recite (same pitch + syllabic) → one ``( … )``."""
    # Mimics wij-hebben opening: six Bb quarters then half Licht / aan / schouwd.
    s_notes = """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>-1</fifths></key></attributes>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>Wij</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>begin</syllabic><text>heb</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>middle</syllabic><text>ben</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>middle</syllabic><text>het</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>end</syllabic><text>wa</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>re</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>2</duration><type>half</type>
        <lyric number="1"><syllabic>single</syllabic><text>Licht</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>2</duration><type>half</type>
        <lyric number="1"><syllabic>begin</syllabic><text>aan</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>2</duration><type>half</type>
        <lyric number="1"><syllabic>end</syllabic><text>schouwd</text></lyric>
      </note>
    </measure>"""

    def held(step: str, oct_: str, alter: str | None = None) -> str:
        alt = f"<alter>{alter}</alter>" if alter else ""
        notes = []
        for _ in range(6):
            notes.append(
                f"<note><pitch><step>{step}</step>{alt}"
                f"<octave>{oct_}</octave></pitch>"
                f"<duration>1</duration><type>quarter</type></note>"
            )
        notes.append(
            f"<note><pitch><step>{step}</step>{alt}"
            f"<octave>{oct_}</octave></pitch>"
            f"<duration>2</duration><type>half</type></note>"
        )
        # aan / schouwd counterparts (pitch steps for A/T/B ignored for sync)
        notes.append(
            f"<note><pitch><step>{step}</step>{alt}"
            f"<octave>{oct_}</octave></pitch>"
            f"<duration>2</duration><type>half</type></note>"
        )
        notes.append(
            f"<note><pitch><step>{step}</step>{alt}"
            f"<octave>{oct_}</octave></pitch>"
            f"<duration>2</duration><type>half</type></note>"
        )
        return (
            '<measure number="1">'
            "<attributes><divisions>1</divisions></attributes>"
            + "".join(notes)
            + "</measure>"
        )

    xml = _satb_score_xml(
        {
            "P1": s_notes,
            "P2": held("G", "4"),
            "P3": held("D", "4"),
            "P4": held("G", "3"),
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc", system_soft_width=200)
    l_line = next(ln for ln in text.splitlines() if ln.startswith("L:"))
    s_line = next(ln for ln in text.splitlines() if ln.startswith("S:"))
    first_l = l_line.split("|", 1)[0]
    first_s = s_line.split("|", 1)[0]
    # Six Bb lyric notes → one recite with repaired word boundaries.
    assert "(Wij heb-ben het wa-re)" in first_l
    assert "heb-ben-het-wa" not in first_l
    assert "Licht_" in first_l
    assert "aan_" in first_l
    assert "-schouwd_" in first_l or "schouwd_" in first_l
    assert "Wij~" not in first_l
    assert "heb~" not in first_l
    assert re.search(r"[Bb]b\s+-\s+a\s+[Bb]b\b", first_s) or re.search(
        r"[Bb]b\s+a\s+[Bb]b\b", first_s
    )
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_word_split_across_barline_between_two_recites():
    """One word (wa-re) in two recites separated by a barline → ``)-`` link."""

    def voice_meas(
        number: int,
        step: str,
        oct_: str,
        *,
        lyric: str = "",
        alter: str | None = None,
        attrs: bool = False,
    ) -> str:
        alt = f"<alter>{alter}</alter>" if alter else ""
        key = (
            "<attributes><divisions>1</divisions>"
            "<key><fifths>-1</fifths></key></attributes>\n      "
            if attrs
            else ""
        )
        ly = (
            f'<lyric number="1"><syllabic>single</syllabic>'
            f"<text>{lyric}</text></lyric>"
            if lyric
            else ""
        )
        return f"""\
    <measure number="{number}">
      {key}<note>
        <pitch><step>{step}</step>{alt}<octave>{oct_}</octave></pitch>
        <duration>4</duration><type>whole</type>
        {ly}
      </note>
    </measure>"""

    # Measure 1: multi-syllable underlay ending mid-word ``wa``;
    # measure 2: ``re`` as its own underlay/recite on same pitch.
    xml = _satb_score_xml(
        {
            "P1": voice_meas(
                1, "B", "4", lyric="foo wa", alter="-1", attrs=True
            )
            + "\n"
            # Space → multi-syllable underlay → second recite (not a bare syllable).
            + voice_meas(2, "B", "4", lyric="re meer", alter="-1"),
            "P2": voice_meas(1, "G", "4", lyric="", attrs=True)
            + "\n"
            + voice_meas(2, "G", "4", lyric=""),
            "P3": voice_meas(1, "D", "4", lyric="", attrs=True)
            + "\n"
            + voice_meas(2, "D", "4", lyric=""),
            "P4": voice_meas(1, "G", "3", lyric="", attrs=True)
            + "\n"
            + voice_meas(2, "G", "3", lyric=""),
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc", system_soft_width=200)
    l_line = next(ln for ln in text.splitlines() if ln.startswith("L:"))
    # Canonical: woordstreepje after first recite (ELM allowed before ``-``),
    # then second recite starting with the continuation syllable.
    compact = l_line.replace(" ", "")
    assert re.search(r"\(foowa\)[_.]*-\|\(re", compact)
    assert "(foo wa)" in l_line
    assert "(re" in l_line
    assert "wa-re" not in l_line  # not one recite across the bar
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_import_soft_wraps_systems():
    """Korte maten worden over meerdere LSATB-systemen verdeeld (~80 tekens)."""
    # Four identical short SATB measures → one system would exceed soft_width=35.
    parts = []
    for pid, step, oct_ in (
        ("P1", "G", "4"),
        ("P2", "E", "4"),
        ("P3", "C", "4"),
        ("P4", "C", "3"),
    ):
        body = []
        for n in range(1, 5):
            lyric = (
                '<lyric number="1"><syllabic>single</syllabic><text>Heer</text></lyric>'
                if pid == "P1"
                else ""
            )
            body.append(
                f"""\
    <measure number="{n}">
      <attributes><divisions>1</divisions><key><fifths>0</fifths></key></attributes>
      <note>
        <pitch><step>{step}</step><octave>{oct_}</octave></pitch>
        <duration>4</duration><type>whole</type>
        {lyric}
      </note>
    </measure>"""
            )
        parts.append(
            f'<part id="{pid}">\n' + "\n".join(body) + "\n  </part>"
        )
    xml = f"""\
<?xml version="1.0" encoding="UTF-8"?>
<score-partwise version="3.1">
  <work><work-title>Wrap</work-title></work>
  <part-list>
    <score-part id="P1"><part-name>S</part-name></score-part>
    <score-part id="P2"><part-name>A</part-name></score-part>
    <score-part id="P3"><part-name>T</part-name></score-part>
    <score-part id="P4"><part-name>B</part-name></score-part>
  </part-list>
  {"".join(parts)}
</score-partwise>
"""
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc", system_soft_width=35)
    lines = text.splitlines()
    l_lines = [ln for ln in lines if ln.startswith("L:")]
    assert len(l_lines) >= 2, (
        f"verwacht meerdere LSATB-systemen bij soft_width=35; kreeg {l_lines!r}"
    )
    assert l_lines[-1].rstrip().endswith("||")
    for ln in l_lines[:-1]:
        assert ln.rstrip().endswith("|")
        assert not ln.rstrip().endswith("||")
    maat_markers = [ln for ln in lines if ln.startswith("#maat ")]
    assert len(maat_markers) == len(l_lines), (maat_markers, l_lines)
    assert maat_markers[0] == "#maat 1"
    # Each #maat sits directly above its L: line.
    for i, ln in enumerate(lines):
        if ln.startswith("L:"):
            assert i > 0 and lines[i - 1].startswith("#maat "), lines[max(0, i - 2) : i + 1]
    # Later systems start at a higher 1-based measure number.
    nums = [int(m.split()[1]) for m in maat_markers]
    assert nums == sorted(nums) and nums[0] == 1 and nums[-1] > 1
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], diags


def test_import_maat_marker_survives_kuiser(tmp_path: Path):
    """#maat N blijft boven elk systeem na import-normaalvorm (kuiser)."""
    xml = _satb_score_xml(
        {
            "P1": (
                '<measure number="1">'
                "<attributes><divisions>1</divisions>"
                "<key><fifths>-1</fifths></key></attributes>"
                "<note><pitch><step>B</step><alter>-1</alter>"
                "<octave>4</octave></pitch>"
                "<duration>4</duration><type>whole</type>"
                '<lyric number="1"><syllabic>single</syllabic>'
                "<text>Heer</text></lyric></note></measure>"
            ),
            "P2": (
                '<measure number="1">'
                "<attributes><divisions>1</divisions>"
                "<key><fifths>-1</fifths></key></attributes>"
                "<note><pitch><step>G</step><octave>4</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>"
            ),
            "P3": (
                '<measure number="1">'
                "<attributes><divisions>1</divisions>"
                "<key><fifths>-1</fifths></key></attributes>"
                "<note><pitch><step>D</step><octave>4</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>"
            ),
            "P4": (
                '<measure number="1">'
                "<attributes><divisions>1</divisions>"
                "<key><fifths>-1</fifths></key></attributes>"
                "<note><pitch><step>G</step><octave>3</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>"
            ),
        }
    )
    path = tmp_path / "one.musicxml"
    path.write_text(xml, encoding="utf-8")
    text = import_score_to_mvsa(path, pitch="abc", align=True)
    lines = text.splitlines()
    assert "#maat 1" in lines
    idx = lines.index("#maat 1")
    assert lines[idx + 1].startswith("L:")


def test_maat_comment_uses_musicxml_number_not_list_index():
    """#maat volgt MusicXML @number (canonieke maatnummers), niet 0-based index+1."""

    def _meas(number: str, lyric: str) -> str:
        return (
            f'<measure number="{number}">'
            "<attributes><divisions>1</divisions>"
            "<key><fifths>0</fifths></key></attributes>"
            "<note><pitch><step>C</step><octave>4</octave></pitch>"
            "<duration>4</duration><type>whole</type>"
            '<lyric number="1"><syllabic>single</syllabic>'
            f"<text>{lyric}</text></lyric></note></measure>"
        )

    def _rest_voice(number: str, step: str, oct_: str) -> str:
        return (
            f'<measure number="{number}">'
            "<attributes><divisions>1</divisions>"
            "<key><fifths>0</fifths></key></attributes>"
            f"<note><pitch><step>{step}</step><octave>{oct_}</octave></pitch>"
            "<duration>4</duration><type>whole</type></note></measure>"
        )

    # Twee maten genummerd 10 en 11 (niet 1 en 2).
    xml = _satb_score_xml(
        {
            "P1": _meas("10", "Een") + _meas("11", "Twee"),
            "P2": _rest_voice("10", "A", "3") + _rest_voice("11", "A", "3"),
            "P3": _rest_voice("10", "E", "3") + _rest_voice("11", "E", "3"),
            "P4": _rest_voice("10", "A", "2") + _rest_voice("11", "A", "2"),
        }
    )
    score = parse_musicxml_satb(xml)
    assert score.measure_numbers == ["10", "11"]
    # Één maat per systeem → tweede systeem moet #maat 11 zijn, niet 2.
    text = score_to_mvsa(score, pitch_form="abc", system_soft_width=1)
    markers = [ln for ln in text.splitlines() if ln.startswith("#maat ")]
    assert markers == ["#maat 10", "#maat 11"], markers


def test_clean_lyric_hyphen_and_trailing_period():
    from vsa.mvsa_import import (
        _clean_import_lyric_text,
        _clean_recite_lyric_text,
        _lyric_looks_multi_syllable,
    )

    assert _clean_import_lyric_text("-") == ""
    assert _clean_import_lyric_text("  -  ") == ""
    assert _clean_import_lyric_text("ren.") == "ren"
    assert _clean_import_lyric_text("nen,") == "nen,"
    assert _clean_import_lyric_text("Wij") == "Wij"
    # Single-syllable cleaner still collapses hyphens if called directly.
    assert _clean_import_lyric_text("ko-nink-rijk") == "koninkrijk"

    assert _lyric_looks_multi_syllable("-") is False
    assert _lyric_looks_multi_syllable("Wij") is False
    assert _lyric_looks_multi_syllable("gen,") is False
    assert _lyric_looks_multi_syllable("ko-nink-rijk") is True
    assert _lyric_looks_multi_syllable("ons, die-tot U zin-gen: al") is True
    assert (
        _clean_recite_lyric_text("ons,  die-tot   U zin-gen: al")
        == "ons, die-tot U zin-gen: al"
    )


def test_multi_syllable_lyric_on_one_note_becomes_recite():
    """Multi-lettergreep underlay on one note → mvsa recite ``( … )``."""
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>0</fifths></key></attributes>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic>
          <text>ons, die-tot U zin-gen: al</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>le</text></lyric>
      </note>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>2</duration><type>half</type>
        <lyric number="1"><syllabic>single</syllabic><text>ja</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>E</step><octave>4</octave></pitch><duration>2</duration><type>half</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration><type>half</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>2</duration><type>half</type></note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    l_line = next(ln for ln in text.splitlines() if ln.startswith("L:"))
    first = l_line.split("|", 1)[0]
    # Underlay repaired; same-pitch flank ``le`` absorbed; ``ja`` may link.
    assert "ons," in first
    assert "die-tot" in first or "die tot" in first
    assert "al" in first
    assert "onsdietotUzingenal" not in first
    assert "ja_" in first
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_default_soft_width_constant():
    assert DEFAULT_SYSTEM_SOFT_WIDTH == 80


def test_ag_vsa_import_absolute_first_ehm_and_eindanker_per_system():
    """``--pitch ag-vsa``: a–g eerste noot + EHM + a–g eindanker per systeem."""

    def meas(step: str, oct_: str, *, lyric: str, number: int) -> str:
        attrs = (
            "<attributes><divisions>1</divisions>"
            "<key><fifths>0</fifths></key></attributes>\n      "
            if number == 1
            else ""
        )
        return f"""\
    <measure number="{number}">
      {attrs}<note>
        <pitch><step>{step}</step><octave>{oct_}</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>{lyric}</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>x</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><octave>4</octave></pitch>
        <duration>2</duration><type>half</type>
        <lyric number="1"><syllabic>single</syllabic><text>y</text></lyric>
      </note>
    </measure>"""

    # Twee maten → soft-width dwingt twee systemen; elk begint met a–g.
    xml = _satb_score_xml(
        {
            "P1": meas("G", "4", lyric="een", number=1)
            + "\n"
            + meas("G", "4", lyric="twee", number=2),
            "P2": (
                '<measure number="1">'
                "<attributes><divisions>1</divisions>"
                "<key><fifths>0</fifths></key></attributes>"
                "<note><pitch><step>E</step><octave>4</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>\n"
                '<measure number="2">'
                "<note><pitch><step>E</step><octave>4</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>"
            ),
            "P3": (
                '<measure number="1">'
                "<attributes><divisions>1</divisions>"
                "<key><fifths>0</fifths></key></attributes>"
                "<note><pitch><step>C</step><octave>4</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>\n"
                '<measure number="2">'
                "<note><pitch><step>C</step><octave>4</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>"
            ),
            "P4": (
                '<measure number="1">'
                "<attributes><divisions>1</divisions>"
                "<key><fifths>0</fifths></key></attributes>"
                "<note><pitch><step>C</step><octave>3</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>\n"
                '<measure number="2">'
                "<note><pitch><step>C</step><octave>3</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>"
            ),
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="ag-vsa", system_soft_width=12)
    s_lines = [ln for ln in text.splitlines() if ln.startswith("S:")]
    assert len(s_lines) == 2, text
    # Eerste noot per systeem a–g (relatief @oct); daarna EHM; eindanker a–g.
    for ln in s_lines:
        body = ln[2:].lstrip()
        first = body.split()[0].split("&")[0]
        assert re.fullmatch(r"[a-gA-G][#b]*[+-]?\d*", first), (first, ln)
        assert not re.fullmatch(r"[a-gA-G][#b]*\d+", first), (first, ln)
        assert re.search(r"[/\\]", body), ln  # EHM ergens in het systeem
        assert re.search(r"\|+[a-gA-G#b]+[+-]?\d*\s*$", ln), ln
        assert not re.search(r"\|+[a-gA-G#b]+\d\s*$", ln), ln
    # Tweede systeem begint opnieuw met a–g (niet kale hold).
    assert s_lines[1].lstrip().startswith("S:")
    second_body = s_lines[1][2:].lstrip()
    assert second_body.split()[0].startswith("g"), second_body
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_import_default_pitch_is_ag_vsa(tmp_path: Path):
    xml = _satb_score_xml(
        {
            "P1": (
                '<measure number="1">'
                "<attributes><divisions>1</divisions>"
                "<key><fifths>0</fifths></key></attributes>"
                "<note><pitch><step>G</step><octave>4</octave></pitch>"
                "<duration>4</duration><type>whole</type>"
                '<lyric number="1"><syllabic>single</syllabic>'
                "<text>Heer</text></lyric></note></measure>"
            ),
            "P2": (
                '<measure number="1">'
                "<attributes><divisions>1</divisions>"
                "<key><fifths>0</fifths></key></attributes>"
                "<note><pitch><step>E</step><octave>4</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>"
            ),
            "P3": (
                '<measure number="1">'
                "<attributes><divisions>1</divisions>"
                "<key><fifths>0</fifths></key></attributes>"
                "<note><pitch><step>C</step><octave>4</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>"
            ),
            "P4": (
                '<measure number="1">'
                "<attributes><divisions>1</divisions>"
                "<key><fifths>0</fifths></key></attributes>"
                "<note><pitch><step>C</step><octave>3</octave></pitch>"
                "<duration>4</duration><type>whole</type></note></measure>"
            ),
        }
    )
    path = tmp_path / "one.musicxml"
    path.write_text(xml, encoding="utf-8")
    text = import_score_to_mvsa(path)  # default pitch ag-vsa + @oct
    s = next(ln for ln in text.splitlines() if ln.startswith("S:"))
    assert re.search(r"^S:\s*g\b", s), s
    assert not re.search(r"^S:\s*g4\b", s), s
    assert re.search(r"\|\|g\s*$", s), s


def test_vsa_import_glues_absolute_eindanker_on_last_system_bar():
    """``--pitch vsa``: absolute toonhoogte als eindanker op laatste maatstreep."""

    def meas(step: str, oct_: str, *, lyric: str, number: int) -> str:
        attrs = (
            "<attributes><divisions>1</divisions>"
            "<key><fifths>0</fifths></key></attributes>\n      "
            if number == 1
            else ""
        )
        return f"""\
    <measure number="{number}">
      {attrs}<note>
        <pitch><step>{step}</step><octave>{oct_}</octave></pitch>
        <duration>4</duration><type>whole</type>
        <lyric number="1"><syllabic>single</syllabic><text>{lyric}</text></lyric>
      </note>
    </measure>"""

    # Two short measures → soft-width forces two systems; each stem ends with anker.
    xml = _satb_score_xml(
        {
            "P1": meas("G", "4", lyric="een", number=1)
            + "\n"
            + meas("A", "4", lyric="twee", number=2),
            "P2": meas("E", "4", lyric="", number=1)
            + "\n"
            + meas("F", "4", lyric="", number=2),
            "P3": meas("C", "4", lyric="", number=1)
            + "\n"
            + meas("D", "4", lyric="", number=2),
            "P4": meas("C", "3", lyric="", number=1)
            + "\n"
            + meas("D", "3", lyric="", number=2),
        }
    )
    score = parse_musicxml_satb(xml)
    # Soft width klein genoeg → één maat per systeem; elk systeem krijgt eindanker.
    text = score_to_mvsa(score, pitch_form="vsa", system_soft_width=12)
    s_lines = [ln for ln in text.splitlines() if ln.startswith("S:")]
    assert len(s_lines) == 2, text
    # a–g-eindanker relatief t.o.v. schrijf-do (default @oct).
    assert s_lines[0].rstrip().endswith("|g"), s_lines[0]
    assert s_lines[1].rstrip().endswith("||a"), s_lines[1]
    a_lines = [ln for ln in text.splitlines() if ln.startswith("A:")]
    assert a_lines[0].rstrip().endswith("|e"), a_lines[0]
    assert a_lines[1].rstrip().endswith("||f"), a_lines[1]
    l_lines = [ln for ln in text.splitlines() if ln.startswith("L:")]
    assert len(l_lines) == 2
    for ln in l_lines:
        assert not re.search(r"\|[a-gA-G#b]+", ln), ln

    # doremi / abc: geen eindankers
    for form in ("doremi", "abc"):
        other = score_to_mvsa(score, pitch_form=form, system_soft_width=12)
        for ln in other.splitlines():
            if ln.startswith(("S:", "A:", "T:", "B:")):
                assert not re.search(r"\|[a-gA-G#b]+", ln), (form, ln)

    # octave-style=none → wetenschappelijk eindanker
    none_txt = score_to_mvsa(
        score, pitch_form="vsa", octave_style="none", system_soft_width=12
    )
    none_s = [ln for ln in none_txt.splitlines() if ln.startswith("S:")]
    assert none_s[0].rstrip().endswith("|g4"), none_s[0]
    assert none_s[1].rstrip().endswith("||a4"), none_s[1]

    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_roundtrip_mvsa_mxl_mvsa_pitch_vsa(tmp_path: Path):
    text = ALLELUIA.read_text(encoding="utf-8")
    section = "schets3-oct-doremi"
    before = export_mvsa_to_musicxml(text, section_id=section)
    mxl = tmp_path / "schets2.mxl"
    write_musicxml_output(mxl, before)

    imported = import_score_to_mvsa(mxl, pitch="vsa", octave_style="@oct")
    diags = validate_mvsa_text(imported)
    assert not [d for d in diags if d.severity == "error"], diags
    # Elke stemregel eindigt met a–g-eindanker (relatief @oct).
    for letter in "SATB":
        last = [ln for ln in imported.splitlines() if ln.startswith(f"{letter}:")][-1]
        assert re.search(r"\|\|[a-gA-G#b]+[+-]?\d*\s*$", last), last
        assert not re.search(r"\|\|[a-gA-G#b]+\d\s*$", last), last

    after = export_mvsa_to_musicxml(imported)
    assert _all_pitches(before) == _all_pitches(after)


def _satb_score_xml(measure_body_by_part: dict[str, str], *, title: str = "Proef") -> str:
    """Build minimal SATB MusicXML from per-part measure inner XML."""
    part_list = "\n".join(
        f'    <score-part id="{pid}"><part-name>{name}</part-name></score-part>'
        for pid, name in (("P1", "S"), ("P2", "A"), ("P3", "T"), ("P4", "B"))
    )
    parts = []
    for pid in ("P1", "P2", "P3", "P4"):
        parts.append(
            f'  <part id="{pid}">\n{measure_body_by_part[pid]}\n  </part>'
        )
    return f"""\
<?xml version="1.0" encoding="UTF-8"?>
<score-partwise version="3.1">
  <work><work-title>{title}</work-title></work>
  <part-list>
{part_list}
  </part-list>
{chr(10).join(parts)}
</score-partwise>
"""


def test_soft_hyphen_lyric_becomes_recite_one_l_position():
    """Soft-hyphen multi-lettergreep on one note → recite, still one L-positie."""
    def meas(step: str, oct_: str, *, lyric: str = "") -> str:
        ly = (
            f'<lyric number="1"><syllabic>single</syllabic>'
            f"<text>{lyric}</text></lyric>"
            if lyric
            else ""
        )
        return f"""\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>0</fifths></key></attributes>
      <note>
        <pitch><step>{step}</step><octave>{oct_}</octave></pitch>
        <duration>4</duration><type>whole</type>
        {ly}
      </note>
    </measure>"""

    xml = _satb_score_xml(
        {
            "P1": meas("G", "4", lyric="ko-nink-rijk"),
            "P2": meas("E", "4"),
            "P3": meas("C", "4"),
            "P4": meas("C", "3"),
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    l_line = next(ln for ln in text.splitlines() if ln.startswith("L:"))
    assert "(ko-nink-rijk)__" in l_line.replace(" ", "") or "(ko-nink-rijk)__" in l_line
    assert "koninkrijk__" not in l_line.replace(" ", "")
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], diags


def test_hyphen_extender_and_trailing_period_lyrics_validate():
    """Extender ``-`` → ``()…``; trailing ``.`` stripped so ELM blijft syncen."""
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>2</divisions><key><fifths>0</fifths></key></attributes>
      <note>
        <pitch><step>E</step><octave>4</octave></pitch>
        <duration>4</duration><type>half</type>
        <lyric number="1"><syllabic>end</syllabic><text>ren.</text></lyric>
      </note>
      <note>
        <pitch><step>E</step><octave>4</octave></pitch>
        <duration>2</duration><type>quarter</type>
        <lyric number="1"><syllabic>begin</syllabic><text>Al</text></lyric>
      </note>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>1</duration><type>eighth</type>
        <lyric number="1"><syllabic>end</syllabic><text>le</text></lyric>
      </note>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>1</duration><type>eighth</type>
        <lyric number="1"><syllabic>single</syllabic><text>-</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>half</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>E</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>half</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>4</duration><type>half</type></note>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>1</duration><type>eighth</type></note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    l_line = next(ln for ln in text.splitlines() if ln.startswith("L:"))
    first = l_line.split("|", 1)[0]
    assert "-ren_" in first or "ren_" in first.replace(" ", "")
    assert "()." in first.replace(" ", "") or "()." in first
    # No bare extender hyphen left as syllable text.
    assert " -." not in first and not first.rstrip().endswith(" -.")
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_lyricless_leading_notes_emit_empty_recite():
    """Notes without lyrics → empty recite ``()``, not bare ``~``."""
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>0</fifths></key></attributes>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
      </note>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>ons</text></lyric>
      </note>
      <note>
        <pitch><step>E</step><octave>4</octave></pitch>
        <duration>2</duration><type>half</type>
        <lyric number="1"><syllabic>single</syllabic><text>nu</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>E</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration><type>half</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>B</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration><type>half</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>G</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>G</step><octave>3</octave></pitch><duration>1</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>2</duration><type>half</type></note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    l_line = next(ln for ln in text.splitlines() if ln.startswith("L:"))
    first = l_line.split("|", 1)[0]
    assert re.search(r"\(\)", first)  # lege recite; lone ``)~`` is impliciet
    assert "()~" not in first
    assert re.search(r"\bons\b", first) and "nu_" in first
    assert "ons~" not in first
    assert re.search(r"(^| )~ ons", first) is None
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_import_omits_lone_tilde_keeps_melisma():
    """Canonieke L: lone ``~`` weg (ook na ``)``); ``~&~`` blijft."""
    from vsa.mvsa_import import _l_duration_suffix

    assert _l_duration_suffix(["~"]) == ""
    assert _l_duration_suffix(["_"]) == "_"
    assert _l_duration_suffix(["~", "~"]) == "~&~"
    assert _l_duration_suffix([".", "."]) == ".&."
    assert _l_duration_suffix(["~"], after_recite=True) == ""


def test_import_output_contains_sketch_warning_banner():
    """Every import path embeds the catalogus-schets waarschuwingsbanner."""
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>0</fifths></key></attributes>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>4</duration><type>whole</type>
        <lyric number="1"><syllabic>single</syllabic><text>Heer</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
        },
        title="Bannerproef",
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    assert text.startswith("# Imported: Bannerproef\n")
    assert IMPORT_SKETCH_WARNING_BANNER in text
    imported_at = text.index("# Imported:")
    banner_at = text.index("WAARSCHUWING:")
    do_at = text.index("@do ")
    assert imported_at < banner_at < do_at
    assert "DIT BESTAND IS GEÏMPORTEERD" in text
    assert "woordstreepjes" in text


def test_mirror_aligns_long_tenor_by_duration_not_lyric_spacer():
    """T whole + lyric-less quarter must not steal the next S slot (Bb3).

    MSCZ→MXL often leaves a spacer after a long underlay note. Index/lyric
    mirroring pulled that spacer into ``c4&-`` and shifted Bb3 one position
    early. Duration-align against S keeps ``c4&- - Bb3 …``.
    """
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>4</divisions><key><fifths>-1</fifths></key></attributes>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>Zijn</text></lyric>
      </note>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>8</duration><type>half</type>
        <lyric number="1"><syllabic>single</syllabic><text>geest</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>8</duration><type>half</type>
      </note>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>zal</text></lyric>
      </note>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>van</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>hem</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>8</duration><type>half</type>
        <lyric number="1"><syllabic>begin</syllabic><text>uit</text></lyric>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>4</octave></pitch>
        <duration>8</duration><type>half</type>
        <lyric number="1"><syllabic>end</syllabic><text>gaan,</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>4</divisions></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>E</step><octave>4</octave></pitch><duration>8</duration><type>half</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>8</duration><type>half</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>8</duration><type>half</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>8</duration><type>half</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>4</divisions></attributes>
      <note>
        <pitch><step>A</step><octave>3</octave></pitch>
        <duration>4</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>Zijn</text></lyric>
      </note>
      <note>
        <pitch><step>C</step><octave>4</octave></pitch>
        <duration>16</duration><type>whole</type>
        <lyric number="1"><syllabic>single</syllabic><text>geest</text></lyric>
      </note>
      <note>
        <pitch><step>C</step><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type>
      </note>
      <note>
        <pitch><step>B</step><alter>-1</alter><octave>3</octave></pitch>
        <duration>4</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>zal</text></lyric>
      </note>
      <note>
        <pitch><step>C</step><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>van</text></lyric>
      </note>
      <note>
        <pitch><step>D</step><octave>4</octave></pitch>
        <duration>8</duration><type>half</type>
        <lyric number="1"><syllabic>single</syllabic><text>hem</text></lyric>
      </note>
      <note>
        <pitch><step>D</step><octave>4</octave></pitch>
        <duration>8</duration><type>half</type>
        <lyric number="1"><syllabic>single</syllabic><text>uit</text></lyric>
      </note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>4</divisions></attributes>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>8</duration><type>half</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>8</duration><type>half</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>B</step><alter>-1</alter><octave>2</octave></pitch><duration>8</duration><type>half</type></note>
      <note><pitch><step>B</step><alter>-1</alter><octave>2</octave></pitch><duration>8</duration><type>half</type></note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    t_line = next(ln for ln in text.splitlines() if ln.startswith("T:"))
    body = t_line.split("|", 1)[0].removeprefix("T:").strip()
    # Hold after c&- for S's f; Bb only then (not inside the melisma).
    assert re.search(r"c-?\s*&\s*-\s+-\s+[Bb]b-?\s+c-?\s+d-?", body), body
    assert "c&-Bb" not in body.replace(" ", "").replace("-", "")
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_leading_hyphen_lyric_keeps_melisma_followers():
    """``- le`` / ``'- le`` is one syllable — do not drop the next lyric-less note.

    MuseScore often puts the continuation hyphen in the lyric text. Treating
    that as multi-syllable underlay used to strip melisma followers and emit
    an incomplete measure (e.g. F eighth without following G).
    """
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>2</divisions><key><fifths>-1</fifths></key></attributes>
      <note>
        <pitch><step>E</step><octave>4</octave></pitch>
        <duration>4</duration><type>half</type>
        <lyric number="1"><syllabic>end</syllabic><text>len,</text></lyric>
      </note>
      <note>
        <pitch><step>E</step><octave>4</octave></pitch>
        <duration>2</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>al</text></lyric>
      </note>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>1</duration><type>eighth</type>
        <lyric number="1"><syllabic>single</syllabic><text>- le</text></lyric>
      </note>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>1</duration><type>eighth</type>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>half</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>E</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>half</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>4</duration><type>half</type></note>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>2</duration><type>quarter</type></note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    l_line = next(ln for ln in text.splitlines() if ln.startswith("L:"))
    s_line = next(ln for ln in text.splitlines() if ln.startswith("S:"))
    assert "(- le)" not in l_line
    assert re.search(r"al-?le", l_line, re.I), l_line
    assert re.search(r"f\+?\s*&\s*g\+?", s_line, re.I), s_line
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)
    # Roundtrip durations: full 4/4 on S.
    exported = export_mvsa_to_musicxml(text, layout="playback")
    root = ET.fromstring(exported)
    for el in root.iter():
        if "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    meas = root.find("part").find("measure")
    div = int(meas.findtext("attributes/divisions") or "4")
    total = sum(
        int(n.findtext("duration") or 0)
        for n in meas.findall("note")
        if n.find("chord") is None
    )
    assert abs(total / div - 4.0) < 1e-6, (total, div, text)


def test_mirror_pads_understem_slots_by_duration_not_tail_holds():
    """Dotted + eighth under four S-eighths → D D D E (not D E E E)."""
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>2</divisions><key><fifths>-1</fifths></key></attributes>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>1</duration><type>eighth</type>
        <lyric number="1"><syllabic>single</syllabic><text>uit</text></lyric>
      </note>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>A</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>4</duration><type>half</type>
        <lyric number="1"><syllabic>begin</syllabic><text>beel</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>E</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>E</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>4</duration><type>half</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>A</step><octave>3</octave></pitch><duration>4</duration><type>half</type></note>
      <note><pitch><step>A</step><octave>3</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>B</step><octave>3</octave></pitch><duration>2</duration><type>quarter</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note>
        <pitch><step>D</step><octave>3</octave></pitch>
        <duration>3</duration><type>quarter</type><dot/>
      </note>
      <note>
        <pitch><step>E</step><octave>3</octave></pitch>
        <duration>1</duration><type>eighth</type>
      </note>
      <note>
        <pitch><step>F</step><octave>3</octave></pitch>
        <duration>2</duration><type>quarter</type>
      </note>
      <note>
        <pitch><step>G</step><octave>3</octave></pitch>
        <duration>2</duration><type>quarter</type>
      </note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    b_line = next(ln for ln in text.splitlines() if ln.startswith("B:"))
    # First position under uit.&.&.&. : three D holds then E (duration-weighted).
    first = b_line.split("|", 1)[0]
    assert re.search(r"d\+?\s*&\s*-\s*&\s*-\s*&\s*e\+?", first, re.I), first
    exported = export_mvsa_to_musicxml(text, layout="playback")
    root = ET.fromstring(exported)
    for el in root.iter():
        if "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    bass = root.findall("part")[3]
    meas = bass.find("measure")
    div = int(meas.findtext("attributes/divisions") or "4")
    pitches = []
    for n in meas.findall("note"):
        if n.find("chord") is not None:
            continue
        pitch = n.find("pitch")
        if pitch is None:
            continue
        dur = int(n.findtext("duration") or 0)
        alter = pitch.findtext("alter") or ""
        pitches.append(
            (f"{pitch.findtext('step')}{alter}{pitch.findtext('octave')}", round(dur / div, 4))
        )
    # After same-pitch collapse: D dotted + E eighth + F + G.
    assert pitches[0] == ("D3", 1.5), pitches
    assert pitches[1] == ("E3", 0.5), pitches
    assert ("F3", 1.0) in pitches and ("G3", 1.0) in pitches


def test_mirror_keeps_understem_pitch_changes_beyond_s_slots():
    """T/B with more pitch changes than S slots must not lose tones (no truncate).

    Classic MSCZ case: S holds one half on ``beel`` while T moves A3→B3 in two
    quarters. Old import truncated to one slot and dropped B3; reconcile expands
    L/S with holds so sync stays valid.
    """
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>2</divisions><key><fifths>-1</fifths></key></attributes>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>1</duration><type>eighth</type>
        <lyric number="1"><syllabic>single</syllabic><text>uit</text></lyric>
      </note>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>1</duration><type>eighth</type>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>1</duration><type>eighth</type>
      </note>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>1</duration><type>eighth</type>
      </note>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>4</duration><type>half</type>
        <lyric number="1"><syllabic>begin</syllabic><text>beel</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>E</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>E</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>4</duration><type>half</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>A</step><octave>3</octave></pitch><duration>4</duration><type>half</type></note>
      <note><pitch><step>A</step><octave>3</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>B</step><octave>3</octave></pitch><duration>2</duration><type>quarter</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note>
        <pitch><step>D</step><octave>3</octave></pitch>
        <duration>3</duration><type>quarter</type><dot/>
      </note>
      <note>
        <pitch><step>E</step><octave>3</octave></pitch>
        <duration>1</duration><type>eighth</type>
      </note>
      <note>
        <pitch><step>F</step><octave>3</octave></pitch>
        <duration>2</duration><type>quarter</type>
      </note>
      <note>
        <pitch><step>G</step><octave>3</octave></pitch>
        <duration>2</duration><type>quarter</type>
      </note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    t_line = next(ln for ln in text.splitlines() if ln.startswith("T:"))
    b_line = next(ln for ln in text.splitlines() if ln.startswith("B:"))
    s_line = next(ln for ln in text.splitlines() if ln.startswith("S:"))
    l_line = next(ln for ln in text.splitlines() if ln.startswith("L:"))
    # Second L-position (beel): T must keep A→B; B must keep F→G (relatief).
    assert re.search(r"a[+-]?\s*&\s*b|-\s*&\s*b\b", t_line, re.I), t_line
    assert re.search(r"f[+-]?\s*&\s*g|-\s*&\s*g\b", b_line, re.I), b_line
    # S expanded with hold so slot counts match (f&-).
    assert re.search(r"f[+-]?\s*&\s*-", s_line, re.I), s_line
    assert re.search(r"beel[_~.]?\s*&", l_line, re.I), l_line
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_mirror_aligns_bass_without_lyrics_by_duration():
    """Lyric-less B with a long note covering S melisma pads, does not index-steal."""
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>4</divisions><key><fifths>-1</fifths></key></attributes>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>Loof</text></lyric>
      </note>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type>
      </note>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>mijn</text></lyric>
      </note>
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>ziel</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>4</divisions></attributes>
      <note><pitch><step>E</step><octave>4</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>4</duration><type>quarter</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>4</divisions></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>A</step><octave>3</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>B</step><alter>-1</alter><octave>3</octave></pitch><duration>4</duration><type>quarter</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>4</divisions></attributes>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>8</duration><type>half</type></note>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>4</duration><type>quarter</type></note>
      <note><pitch><step>B</step><alter>-1</alter><octave>2</octave></pitch><duration>4</duration><type>quarter</type></note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc")
    b_line = next(ln for ln in text.splitlines() if ln.startswith("B:"))
    body = b_line.split("|", 1)[0].removeprefix("B:").strip()
    # half C covers g&a → c&-; then f for "mijn", Bb for "ziel" (relatief).
    assert re.search(r"c[+-]?\s*&\s*-\s+f[+-]?\s+[Bb]b[+-]?", body), body
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], (diags, text)


def test_chord_tones_do_not_create_extra_slots():
    """``<chord/>`` notes share onset — not a new melisma slot."""
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>0</fifths></key></attributes>
      <note>
        <pitch><step>A</step><octave>4</octave></pitch>
        <duration>4</duration><type>whole</type>
        <lyric number="1"><syllabic>single</syllabic><text>Heer</text></lyric>
      </note>
      <note>
        <chord/>
        <pitch><step>C</step><octave>5</octave></pitch>
        <duration>4</duration><type>whole</type>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    assert len(score.parts["S"][0]) == 1
    text = score_to_mvsa(score, pitch_form="abc")
    s_line = next(ln for ln in text.splitlines() if ln.startswith("S:"))
    assert "&" not in s_line.split("|", 1)[0]
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], diags


def test_single_long_measure_stays_one_system():
    """Eén maat langer dan soft_width blijft één LSATB-systeem."""
    # Lange lettergrepen in één maat → L-regel > soft_width; toch één systeem.
    lyrics = [
        "Alleluia",
        "cherubijnen",
        "geheimnisvol",
        "uitbeelden",
        "levenschenkende",
        "Drieeenheid",
    ]
    notes_s = []
    notes_other = []
    for syl in lyrics:
        notes_s.append(
            f"""\
      <note>
        <pitch><step>G</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>{syl}</text></lyric>
      </note>"""
        )
        notes_other.append(
            """\
      <note>
        <pitch><step>C</step><octave>4</octave></pitch>
        <duration>1</duration><type>quarter</type>
      </note>"""
        )
    meas = (
        '    <measure number="1">\n'
        "      <attributes><divisions>1</divisions>"
        "<key><fifths>0</fifths></key></attributes>\n"
        "{body}\n"
        "    </measure>"
    )
    xml = _satb_score_xml(
        {
            "P1": meas.format(body="\n".join(notes_s)),
            "P2": meas.format(body="\n".join(notes_other)),
            "P3": meas.format(body="\n".join(notes_other)),
            "P4": meas.format(
                body="\n".join(
                    n.replace("<octave>4</octave>", "<octave>3</octave>")
                    for n in notes_other
                )
            ),
        }
    )
    score = parse_musicxml_satb(xml)
    text = score_to_mvsa(score, pitch_form="abc", system_soft_width=40)
    l_lines = [ln for ln in text.splitlines() if ln.startswith("L:")]
    assert len(l_lines) == 1
    assert len(l_lines[0]) > 40
    assert l_lines[0].rstrip().endswith("||")
    diags = validate_mvsa_text(text)
    assert not [d for d in diags if d.severity == "error"], diags


def test_import_without_align_stays_valid(tmp_path: Path):
    """Default align mag; zonder align moet sync-telling sowieso kloppen."""
    text = ALLELUIA.read_text(encoding="utf-8")
    mxl_xml = export_mvsa_to_musicxml(text, section_id="schets3-oct-doremi")
    mxl = tmp_path / "alleluia.mxl"
    write_musicxml_output(mxl, mxl_xml)
    imported = import_score_to_mvsa(mxl, pitch="abc", align=False)
    diags = validate_mvsa_text(imported)
    assert not [d for d in diags if d.severity == "error"], diags
    assert sum(1 for ln in imported.splitlines() if ln.startswith("L:")) >= 1


def test_import_default_runs_kuiser_normaalvorm(tmp_path: Path):
    """Default import: kuiser-normaalvorm (canonieke ``~`` + kolomalign)."""
    from vsa.mvsa_kuiser import kuiser_mvsa_text

    text = ALLELUIA.read_text(encoding="utf-8")
    mxl_xml = export_mvsa_to_musicxml(text, section_id="schets3-oct-doremi")
    mxl = tmp_path / "alleluia.mxl"
    write_musicxml_output(mxl, mxl_xml)
    imported = import_score_to_mvsa(mxl, pitch="abc", align=True)
    again = kuiser_mvsa_text(imported, pitch="preserve", align=True).text
    assert imported == again  # idempotent normaalvorm
    l_line = next(ln for ln in imported.splitlines() if ln.startswith("L:"))
    assert "~" in l_line
    diags = validate_mvsa_text(imported)
    assert not [d for d in diags if d.severity == "error"], diags


def test_do_from_fifths_circle():
    assert do_from_fifths(0) == "C4"
    assert do_from_fifths(-1) == "F4"
    assert do_from_fifths(1) == "G4"
    assert do_from_fifths(-2) == "Bb4"


def test_musicxml_fifths_sets_at_do():
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>-1</fifths></key></attributes>
      <note>
        <pitch><step>F</step><octave>4</octave></pitch>
        <duration>4</duration><type>whole</type>
        <lyric number="1"><syllabic>single</syllabic><text>Heer</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>-1</fifths></key></attributes>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>-1</fifths></key></attributes>
      <note><pitch><step>A</step><octave>3</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>-1</fifths></key></attributes>
      <note><pitch><step>F</step><octave>3</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
        }
    )
    score = parse_musicxml_satb(xml)
    assert score.do == "F4"
    text = score_to_mvsa(score, pitch_form="abc")
    assert "@do F4" in text


def test_import_do_cli_overrides_fifths(tmp_path: Path):
    xml = _satb_score_xml(
        {
            "P1": """\
    <measure number="1">
      <attributes><divisions>1</divisions><key><fifths>0</fifths></key></attributes>
      <note>
        <pitch><step>C</step><octave>4</octave></pitch>
        <duration>4</duration><type>whole</type>
        <lyric number="1"><syllabic>single</syllabic><text>Heer</text></lyric>
      </note>
    </measure>""",
            "P2": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>G</step><octave>3</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
            "P3": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>E</step><octave>3</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>1</divisions></attributes>
      <note><pitch><step>C</step><octave>3</octave></pitch><duration>4</duration><type>whole</type></note>
    </measure>""",
        }
    )
    mxl = tmp_path / "c-major.mxl"
    write_musicxml_output(mxl, xml)
    imported = import_score_to_mvsa(mxl, pitch="abc", do="F4")
    assert "@do F4" in imported
    assert "@do C4" not in imported


def test_read_mscz_key_fifths_from_template_and_wij_hebben():
    template = (
        Path(__file__).resolve().parents[1]
        / "docs"
        / "specification-vsa-templates"
        / "library"
        / "tropaar-toon-4-hemelum"
        / "examples"
        / "corpus"
        / "T4-01-johannes-voorloper.mscz"
    )
    wij = EXAMPLES / "wij-hebben" / "wij-hebben-het-ware-licht-default-hemelum.mscz"
    assert template.is_file()
    assert wij.is_file()
    assert read_mscz_key_fifths(template) == -1
    assert do_from_fifths(read_mscz_key_fifths(template)) == "F4"
    # Hemelum-bron heeft geen KeySig in de .mscx → None (geen gok).
    assert read_mscz_key_fifths(wij) is None


def test_import_musicxml_rest_becomes_r(tmp_path: Path):
    """MusicXML ``<rest/>`` → stemtoken ``r`` (niet hold ``-``)."""
    xml = """\
<?xml version="1.0" encoding="UTF-8"?>
<score-partwise version="4.0">
  <part-list>
    <score-part id="P1"><part-name>S</part-name></score-part>
    <score-part id="P2"><part-name>A</part-name></score-part>
    <score-part id="P3"><part-name>T</part-name></score-part>
    <score-part id="P4"><part-name>B</part-name></score-part>
  </part-list>
  <part id="P1">
    <measure number="1">
      <note><pitch><step>F</step><alter>1</alter><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type>
        <lyric><syllabic>single</syllabic><text>U,</text></lyric></note>
      <note><rest/><duration>2</duration><type>eighth</type></note>
      <note><rest/><duration>4</duration><type>quarter</type></note>
      <note><rest/><duration>4</duration><type>quarter</type></note>
    </measure>
  </part>
  <part id="P2">
    <measure number="1">
      <note><pitch><step>D</step><alter>1</alter><octave>4</octave></pitch>
        <duration>4</duration><type>quarter</type></note>
      <note><rest/><duration>2</duration><type>eighth</type></note>
      <note><rest/><duration>4</duration><type>quarter</type></note>
      <note><rest/><duration>4</duration><type>quarter</type></note>
    </measure>
  </part>
  <part id="P3">
    <measure number="1">
      <note><pitch><step>B</step><octave>3</octave></pitch>
        <duration>6</duration><type>quarter</type><dot/></note>
      <note><pitch><step>C</step><octave>4</octave></pitch>
        <duration>2</duration><type>eighth</type></note>
      <note><pitch><step>B</step><octave>3</octave></pitch>
        <duration>4</duration><type>quarter</type></note>
      <note><pitch><step>A</step><octave>3</octave></pitch>
        <duration>4</duration><type>quarter</type></note>
    </measure>
  </part>
  <part id="P4">
    <measure number="1">
      <note><pitch><step>B</step><octave>2</octave></pitch>
        <duration>6</duration><type>quarter</type><dot/></note>
      <note><pitch><step>C</step><octave>3</octave></pitch>
        <duration>2</duration><type>eighth</type></note>
      <note><pitch><step>B</step><octave>2</octave></pitch>
        <duration>4</duration><type>quarter</type></note>
      <note><pitch><step>A</step><octave>2</octave></pitch>
        <duration>4</duration><type>quarter</type></note>
    </measure>
  </part>
</score-partwise>
"""
    mxl = tmp_path / "rest-r.mxl"
    write_musicxml_output(mxl, xml)
    imported = import_score_to_mvsa(mxl, pitch="abc", align=False)
    # Zoek S-regel met f#/F# en r-slots.
    s_lines = [ln for ln in imported.splitlines() if ln.startswith("S:")]
    assert s_lines, imported
    assert any("r" in ln for ln in s_lines), imported
    # Geen foutieve hold i.p.v. rust op de S-melisma na de eerste toon.
    joined = " ".join(s_lines)
    assert re.search(r"f#4\s*&?\s*r|F#4\s*&?\s*r", joined, re.I) or "&r" in joined.replace(
        " ", ""
    ), joined


def _voice_pitch_durations(exported: str, part_index: int) -> list[tuple[str, float]]:
    root = ET.fromstring(exported)
    for el in root.iter():
        if "}" in el.tag:
            el.tag = el.tag.split("}", 1)[1]
    part = root.findall("part")[part_index]
    out: list[tuple[str, float]] = []
    div = 4
    for meas in part.findall("measure"):
        div = int(meas.findtext("attributes/divisions") or div)
        for n in meas.findall("note"):
            if n.find("chord") is not None:
                continue
            pitch = n.find("pitch")
            dur = round(int(n.findtext("duration") or 0) / div, 4)
            name = (
                "r"
                if pitch is None
                else f"{pitch.findtext('step')}{pitch.findtext('alter') or ''}"
                f"{pitch.findtext('octave')}"
            )
            if out and out[-1][0] == name:
                out[-1] = (name, out[-1][1] + dur)
            else:
                out.append((name, dur))
    return out


def test_mirror_long_first_note_keeps_its_time_not_a_weighted_share():
    """Feofan 19a m.5: T kwart + gepunteerde halve onder S 4 achtsten + 2 kwarten.

    Vroeger kreeg de tenor-kwart 1 slot (gewogen verdeling) en klonk dus
    maar een achtste; ook de bas schoof (extra achtste aan het eind).
    """
    s_body = """\
    <measure number="1">
      <attributes><divisions>2</divisions><key><fifths>1</fifths></key></attributes>
      <note><pitch><step>B</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type>
        <lyric number="1"><syllabic>begin</syllabic><text>of</text></lyric></note>
      <note><pitch><step>A</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>F</step><alter>1</alter><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>B</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type></note>
    </measure>"""
    xml = _satb_score_xml(
        {
            "P1": s_body,
            "P2": s_body.replace("<octave>4</octave>", "<octave>3</octave>")
            .replace(' number="1"><syllabic>begin</syllabic><text>of</text></lyric>', ">x</lyric>")
            .replace("<lyric>x</lyric>", ""),
            "P3": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>D</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>B</step><octave>3</octave></pitch><duration>6</duration><type>half</type><dot/></note>
    </measure>""",
            "P4": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>D</step><octave>3</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>E</step><octave>3</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>B</step><octave>2</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>E</step><octave>3</octave></pitch><duration>4</duration><type>half</type></note>
    </measure>""",
        }
    )
    text = score_to_mvsa(parse_musicxml_satb(xml), pitch_form="abc")
    exported = export_mvsa_to_musicxml(text, layout="playback")
    assert _voice_pitch_durations(exported, 2) == [("D4", 1.0), ("B3", 3.0)], text
    assert _voice_pitch_durations(exported, 3) == [
        ("D3", 1.0),
        ("E3", 0.5),
        ("B2", 0.5),
        ("E3", 2.0),
    ], text


def test_mirror_off_grid_change_splits_all_voices_on_shared_time_grid():
    """Bas wisselt midden in een S-kwart: alle stemmen splitsen op dezelfde tijden."""
    s_body = """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>C</step><octave>5</octave></pitch><duration>2</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>uw</text></lyric></note>
      <note><pitch><step>B</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type></note>
    </measure>"""
    a_body = s_body.replace(
        '<lyric number="1"><syllabic>single</syllabic><text>uw</text></lyric>', ""
    ).replace("<octave>5</octave>", "<octave>4</octave>")
    xml = _satb_score_xml(
        {
            "P1": s_body,
            "P2": a_body,
            "P3": a_body.replace("<octave>4</octave>", "<octave>3</octave>"),
            "P4": """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>E</step><octave>3</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>D</step><octave>3</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>E</step><octave>3</octave></pitch><duration>1</duration><type>eighth</type></note>
    </measure>""",
        }
    )
    text = score_to_mvsa(parse_musicxml_satb(xml), pitch_form="abc")
    exported = export_mvsa_to_musicxml(text, layout="playback")
    assert _voice_pitch_durations(exported, 0) == [("C5", 1.0), ("B4", 1.0)], text
    assert _voice_pitch_durations(exported, 3) == [
        ("E3", 0.5),
        ("D3", 1.0),
        ("E3", 0.5),
    ], text


def _restrike_score_xml(*, tied: bool) -> str:
    """Feofan 19a m. 32: S 4 achtsten + kwart (melisma) + kwart; T zingt
    B achtste + B kwart, met of zonder boog."""
    tie_start = '<tie type="start"/>' if tied else ""
    tie_stop = '<tie type="stop"/>' if tied else ""
    s_body = """\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>C</step><octave>5</octave></pitch><duration>1</duration><type>eighth</type>
        <lyric number="1"><syllabic>single</syllabic><text>uw</text></lyric></note>
      <note><pitch><step>B</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>A</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>G</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type></note>
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>dig</text></lyric></note>
    </measure>"""
    t_body = f"""\
    <measure number="1">
      <attributes><divisions>2</divisions></attributes>
      <note><pitch><step>A</step><octave>3</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>B</step><octave>3</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>C</step><octave>4</octave></pitch><duration>1</duration><type>eighth</type></note>
      <note><pitch><step>B</step><octave>3</octave></pitch><duration>1</duration>{tie_start}<type>eighth</type></note>
      <note><pitch><step>B</step><octave>3</octave></pitch><duration>2</duration>{tie_stop}<type>quarter</type></note>
      <note><pitch><step>B</step><octave>3</octave></pitch><duration>2</duration><type>quarter</type></note>
    </measure>"""
    a_body = s_body.replace(
        '<lyric number="1"><syllabic>single</syllabic><text>uw</text></lyric>', ""
    ).replace('<lyric number="1"><syllabic>single</syllabic><text>dig</text></lyric>', "")
    return _satb_score_xml(
        {
            "P1": s_body,
            "P2": a_body.replace("<octave>5</octave>", "<octave>4</octave>"),
            "P3": t_body,
            "P4": t_body.replace("<octave>3</octave>", "<octave>2</octave>").replace(
                "<octave>4</octave>", "<octave>3</octave>"
            ),
        }
    )


def _attacks(exported: str, part_index: int) -> list[tuple[str, float]]:
    """Aanslagen per stem (geen samenvoeging van gelijke tonen)."""
    root = ET.fromstring(exported)
    part = root.findall("part")[part_index]
    div = int(root.findtext(".//divisions") or 1)
    return [
        (
            f"{n.findtext('pitch/step')}{n.findtext('pitch/octave')}",
            round(int(n.findtext("duration") or 0) / div, 4),
        )
        for n in part.iter("note")
        if n.find("pitch") is not None and n.find("chord") is None
    ]


def test_untied_same_pitch_in_melisma_becomes_restrike_slot():
    """Geen boog in de bron: de tenor zingt de B opnieuw → ``=``, en de
    export voegt niet samen (achtste + kwart, geen gepunteerde kwart)."""
    text = score_to_mvsa(
        parse_musicxml_satb(_restrike_score_xml(tied=False)), pitch_form="abc"
    )
    t_line = next(line for line in text.splitlines() if line.startswith("T:"))
    assert "&=" in t_line, text
    exported = export_mvsa_to_musicxml(text, layout="playback")
    assert _attacks(exported, 2) == [
        ("A3", 0.5),
        ("B3", 0.5),
        ("C4", 0.5),
        ("B3", 0.5),
        ("B3", 1.0),
        ("B3", 1.0),
    ], text


def test_tied_same_pitch_in_melisma_stays_hold():
    """Met boog in de bron: aanhouden ``-`` en één gepunteerde kwart."""
    text = score_to_mvsa(
        parse_musicxml_satb(_restrike_score_xml(tied=True)), pitch_form="abc"
    )
    t_line = next(line for line in text.splitlines() if line.startswith("T:"))
    assert "=" not in t_line, text
    exported = export_mvsa_to_musicxml(text, layout="playback")
    assert _attacks(exported, 2) == [
        ("A3", 0.5),
        ("B3", 0.5),
        ("C4", 0.5),
        ("B3", 1.5),
        ("B3", 1.0),
    ], text


def _one_note_measure(number: int, *, lyric: str, extra: str = "", bar: str = "regular") -> str:
    return f"""\
    <measure number="{number}">
      {'<attributes><divisions>2</divisions></attributes>' if number == 1 else ''}
      {extra}
      <note><pitch><step>F</step><octave>4</octave></pitch><duration>2</duration><type>quarter</type>
        <lyric number="1"><syllabic>single</syllabic><text>{lyric}</text></lyric></note>
      <barline location="right"><bar-style>{bar}</bar-style></barline>
    </measure>"""


def test_cue_words_become_tekst_and_double_bars_make_sections():
    """StaffText → ``@tekst``; dubbele maatstreep → ``@sectie sN``."""
    cue1 = (
        "<direction><direction-type><words>P: Laat ons eerbiedig staan\n"
        "    ... om het heilig Offer</words></direction-type></direction>"
    )
    cue2 = (
        '<direction><direction-type><words>P: Zeg "amen"</words>'
        "</direction-type></direction>"
    )
    body = "\n".join(
        [
            _one_note_measure(1, lyric="een", extra=cue1),
            _one_note_measure(2, lyric="twee", bar="light-light"),
            _one_note_measure(3, lyric="drie", extra=cue2),
            _one_note_measure(4, lyric="vier", bar="light-heavy"),
        ]
    )
    xml = _satb_score_xml({pid: body for pid in ("P1", "P2", "P3", "P4")})
    text = score_to_mvsa(parse_musicxml_satb(xml), pitch_form="abc")
    lines = text.splitlines()
    i1 = lines.index("@sectie s1")
    i2 = lines.index("@sectie s2")
    # Regel met ``...`` hoort bij de vorige: een @tekst (tooling splitst op ...).
    assert lines[i1 + 1] == '@tekst "P: Laat ons eerbiedig staan ... om het heilig Offer"'
    assert lines[i1 + 2].startswith("#maat")
    assert lines[i2 + 1] == '@tekst "P: Zeg \\"amen\\""'
    first_l = next(ln for ln in lines[i1:i2] if ln.startswith("L:"))
    assert first_l.rstrip().endswith("||"), first_l
    assert "drie" not in "\n".join(lines[i1:i2])
    errors = [d for d in validate_mvsa_text(text) if d.severity == "error"]
    assert not errors, errors


def test_import_without_double_bars_keeps_single_named_section():
    body = "\n".join(
        [
            _one_note_measure(1, lyric="een"),
            _one_note_measure(2, lyric="twee", bar="light-heavy"),
        ]
    )
    xml = _satb_score_xml({pid: body for pid in ("P1", "P2", "P3", "P4")})
    text = score_to_mvsa(parse_musicxml_satb(xml), pitch_form="abc")
    assert text.count("@sectie ") == 1
    assert "@sectie schets" in text


def test_kuiser_is_idempotent_with_sectie_between_systems():
    """Kuiser voegde vóór elke ``@sectie`` tussen systemen per run een lege regel toe."""
    from vsa.mvsa_kuiser import kuiser_mvsa_text

    body = "\n".join(
        [
            _one_note_measure(1, lyric="een", bar="light-light"),
            _one_note_measure(2, lyric="twee", bar="light-light"),
            _one_note_measure(3, lyric="drie", bar="light-heavy"),
        ]
    )
    xml = _satb_score_xml({pid: body for pid in ("P1", "P2", "P3", "P4")})
    text = score_to_mvsa(parse_musicxml_satb(xml), pitch_form="abc")
    once = kuiser_mvsa_text(text, pitch="preserve", align=True, dict_interactive=False).text
    twice = kuiser_mvsa_text(once, pitch="preserve", align=True, dict_interactive=False).text
    assert once == twice
    assert "\n\n\n" not in once


def test_cue_lines_without_ellipsis_stay_separate_tekst():
    cue = (
        "<direction><direction-type><words>P: Eerste regel\n"
        "D: Tweede regel</words></direction-type></direction>"
    )
    body = _one_note_measure(1, lyric="een", extra=cue, bar="light-heavy")
    xml = _satb_score_xml({pid: body for pid in ("P1", "P2", "P3", "P4")})
    text = score_to_mvsa(parse_musicxml_satb(xml), pitch_form="abc")
    assert '@tekst "P: Eerste regel"\n@tekst "D: Tweede regel"' in text


def _lyric_pos(text: str, syllabic: str):
    from vsa.mvsa_import import _Lyric, _Note, _Position

    note = _Note(
        pitch=None,
        duration=None,
        lyrics=[_Lyric(text=text, syllabic=syllabic)],
    )
    return _Position(notes=[note], source_count=1, syllabic=syllabic)


@pytest.mark.parametrize(
    ("left", "right"),
    [(("der", "end"), ("U", "begin")), (("Gij", "single"), ("e", "begin"))],
)
def test_one_letter_word_start_is_not_glued_to_closed_word(left, right):
    """``On-der U-we`` / ``Gij e-nig``: MusicXML closes the word before."""
    from vsa.mvsa_import import _merge_fragment_lyric_positions

    out = _merge_fragment_lyric_positions([_lyric_pos(*left), _lyric_pos(*right)])
    assert [p.notes[0].lyrics[0].text for p in out] == [left[0], right[0]]


def test_recite_capital_word_is_not_glued_to_previous_word():
    """``(Al-hei-li-ge Moe)-der``: a capital starts a new word."""
    from vsa.mvsa_import import _repair_recite_underlay

    assert _repair_recite_underlay("Al-hei-li-ge Moe") == "Al-hei-li-ge Moe"
    assert _repair_recite_underlay("hei-li-ge On") == "hei-li-ge On"
