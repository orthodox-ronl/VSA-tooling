"""Tests for mvsa → MusicXML export."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from vsa.mvsa_musicxml import (
    MvsaExportError,
    _resolve_slot,
    _voice_resolver,
    export_mvsa_to_musicxml,
)
from vsa.mvsa_parse import StickyContext, parse_l_positions, parse_mvsa
from vsa.mvsa_validate import MvsaValidationError
from vsa.pitch_resolver import PitchResolver

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "mvsa"
INTOCHT = EXAMPLES / "kleine-intocht-zondag-hemelum.mvsa"
INTOCHT_SCHETS = EXAMPLES / "test-kleine-intocht-zondag-hemelum.mvsa"
ALLELUIA = EXAMPLES / "alleluia-toon-8.mvsa"
ALLELUIA_TOON_1 = EXAMPLES / "alleluia-toon-1.mvsa"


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


def _part_measure_pitches(
    xml: str, part_id: str
) -> list[list[tuple[str, str, str]]]:
    xml = _vierstemmig(xml)
    marker = f'<part id="{part_id}">'
    body = xml.split(marker)[1].split("</part>")[0]
    measures = re.findall(r"<measure[^>]*>(.*?)</measure>", body, re.S)
    return [
        re.findall(
            r"<step>(\w)</step>(?:<alter>(-?\d)</alter>)?<octave>(\d)</octave>",
            m,
        )
        for m in measures
    ]


def _part_lyrics(xml: str, part_id: str) -> list[tuple[str, str]]:
    marker = f'<part id="{part_id}">'
    body = xml.split(marker)[1].split("</part>")[0]
    return re.findall(r"<syllabic>(\w+)</syllabic><text>([^<]*)</text>", body)


def _all_pitches(xml: str) -> dict[str, list[tuple[str, str, str]]]:
    return {pid: _part_pitches(xml, pid) for pid in ("P1", "P2", "P3", "P4")}


def test_parse_l_recite_parens_and_melisma():
    pos = parse_l_positions("(Al-le-lu-ia,) al-le lu_&-&-&_ i_")
    assert pos[0].recite is True
    assert pos[0].syllables == ["Al", "le", "lu", "ia,"]
    assert pos[0].elms == []
    assert any(len(p.elms) == 4 for p in pos)


def test_parse_l_hyphen_after_recite_is_word_link():
    alone = parse_l_positions("(Al-le-lu-ia, Al-le-lu-ia, Al)-")
    assert len(alone) == 1
    assert alone[0].recite is True
    assert alone[0].elms == []  # bare '-' after ) is not ELM

    dangling_in = parse_l_positions("(Al-le-lu-ia, Al-le-lu-ia, Al-)")
    assert dangling_in[0].elms == []
    assert dangling_in[0].syllables[-1] == "Al"

    cont = parse_l_positions("(Al-le-lu-ia, Al-le-lu-ia, Al)-le-lu_&-&-&_ i_ a__")
    assert cont[0].recite is True
    assert cont[0].syllables[-1] == "Al"
    assert cont[1].syllables == ["le"]
    assert cont[1].continues_word is True
    assert cont[2].syllables == ["lu"]
    assert cont[2].continues_word is True
    assert cont[2].elms == ["_", "-", "-", "_"]


def test_parse_l_leading_hyphen_inside_recite_continues_word():
    """``(-lijkt …)`` na cadens: continues_word op de recite (T5/R8 brug)."""
    pos = parse_l_positions(
        "(Gij werd ver)-heer~&~ (-lijkt op de berg, o Chris)-tus God_,"
    )
    assert pos[0].syllables == ["Gij", "werd", "ver"]
    assert pos[0].continues_word is False
    assert pos[1].syllables == ["heer"]
    assert pos[1].continues_word is True
    assert pos[2].syllables[0] == "lijkt"
    assert pos[2].continues_word is True
    assert pos[2].continues_word_hard is False
    assert pos[3].syllables == ["tus"]
    assert pos[3].continues_word is True








def test_parse_l_recite_optional_elm():
    pos = parse_l_positions("(Zoon van God)_")
    assert pos[0].recite is True
    assert pos[0].syllables == ["Zoon", "van", "God"]
    assert pos[0].elms == ["_"]
    assert pos[0].links == [False, False]


def test_parse_l_punct_after_elm_and_hyphen_continue():
    pos = parse_l_positions("Komt_, Chris_-tus_,")
    assert pos[0].syllables == ["Komt,"]
    assert pos[1].syllables == ["Chris"]
    assert pos[2].syllables == ["tus,"]
    assert pos[2].continues_word is True


def test_parse_l_escaped_period_is_punct_not_dotted_elm():
    """Zinspunt ``\\.`` ≠ ELM ``.`` — voorkomt gestipte/te korte noot."""
    dotted = parse_l_positions("schaamd_.")
    assert dotted[0].syllables == ["schaamd"]
    assert dotted[0].elms == ["_."]

    escaped = parse_l_positions("schaamd_\\.")
    assert escaped[0].syllables == ["schaamd."]
    assert escaped[0].elms == ["_"]

    bare = parse_l_positions("eind\\.")
    assert bare[0].syllables == ["eind."]
    assert bare[0].elms == ["~"]


def test_parse_l_recite_spaces_between_words():
    pos = parse_l_positions("(laat ons aan-bid-den voor)")
    assert len(pos) == 1
    assert pos[0].recite is True
    assert pos[0].syllables == ["laat", "ons", "aan", "bid", "den", "voor"]
    assert pos[0].links == [False, False, True, True, False]


def test_resolve_scientific_ignores_oct():
    ctx = StickyContext(do="F4", mode="major", oct={"B": -1})
    resolver = _voice_resolver(ctx, "B")
    p = _resolve_slot("g3", resolver, ctx, "B")
    assert (p.step, p.octave, p.alter) == ("G", 3, 0.0)


def test_resolve_degree_octave_then_sharp():
    ctx = StickyContext(do="F4", mode="major")
    resolver = _voice_resolver(ctx, "T")
    p = _resolve_slot("so-#", resolver, ctx, "T")
    assert (p.step, p.octave, p.alter) == ("C", 4, 1.0)


def test_resolve_degree_sharp_then_octave():
    ctx = StickyContext(do="F4", mode="major")
    resolver = _voice_resolver(ctx, "T")
    p = _resolve_slot("so#-", resolver, ctx, "T")
    assert (p.step, p.octave, p.alter) == ("C", 4, 1.0)


def test_resolve_letter_do_octave():
    ctx = StickyContext(do="F4", mode="major", oct={"B": -1})
    resolver = _voice_resolver(ctx, "B")
    p = _resolve_slot("g", resolver, ctx, "B")
    assert (p.step, p.octave, p.alter) == ("G", 3, 0.0)


def test_resolve_hold_dash():
    ctx = StickyContext(do="G4", mode="major")
    resolver = PitchResolver.from_metadata({"do": "G4", "mode": "major"})
    first = _resolve_slot("d4", resolver, ctx, "T")
    held = _resolve_slot("-", resolver, ctx, "T", last_pitch=first)
    assert held == first


def test_resolve_rest_r_returns_none():
    ctx = StickyContext(do="G4", mode="major")
    resolver = PitchResolver.from_metadata({"do": "G4", "mode": "major"})
    first = _resolve_slot("f#4", resolver, ctx, "S")
    assert first is not None
    assert _resolve_slot("r", resolver, ctx, "S", last_pitch=first) is None
    assert _resolve_slot("R", resolver, ctx, "S", last_pitch=first) is None
    # Lopende toon blijft staan voor volgende hold.
    held = _resolve_slot("-", resolver, ctx, "S", last_pitch=first)
    assert held == first




def test_absolute_note_syncs_ehm_cursor():
    """After ``a``, EHM ``/`` ``\\`` steps from la (A), not from stale do (F)."""
    ctx = StickyContext(do="F4", mode="major")
    resolver = _voice_resolver(ctx, "S")
    assert str(_resolve_slot("a", resolver, ctx, "S")) == "A4"
    assert (
        str(_resolve_slot("-", resolver, ctx, "S", last_pitch=resolver.current_pitch))
        == "A4"
    )
    assert str(_resolve_slot("/", resolver, ctx, "S")) == "Bb4"
    assert str(_resolve_slot("\\", resolver, ctx, "S")) == "A4"


def test_vredeslitanie_bar_anchor_ok():
    text = (EXAMPLES / "1a-vredeslitanie.mvsa").read_text(encoding="utf-8")
    from vsa.mvsa_validate import validate_mvsa_text

    assert validate_mvsa_text(text) == []




def test_leading_repeat_start_bar_on_first_content_measure():
    """``|: Heer … :|`` → start_bar, geen lege maat vóór de inhoud."""
    text = """\
@do F4
@mode major
L: |: a_ b_ :|
S: |: do re :|
A: |: do re :|
T: |: do re :|
B: |: do re :|
"""
    doc = parse_mvsa(text)
    assert [d.severity for d in doc.diagnostics if d.severity == "error"] == []
    sys0 = doc.sections[0].systems[0]
    assert len(sys0.measures) == 1
    assert sys0.measures[0].start_bar == "|:"
    assert sys0.measures[0].final_bar == ":|"
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    p1 = xml.split('<part id="P1">')[1].split("</part>")[0]
    measures = re.findall(r"<measure\b[^>]*>.*?</measure>", p1, flags=re.S)
    assert len(measures) == 1
    assert 'direction="forward"' in measures[0]
    assert 'direction="backward"' in measures[0]






def test_export_allows_eof_without_double_bar():
    """EOF sluit de sectie; export faalt niet alleen door ontbrekende ||."""
    xml = export_mvsa_to_musicxml(
        "@do F4\n@mode major\n@sectie x\nL: a_ |\nS: do |\nA: do |\nT: do |\nB: do |\n"
    )
    assert '<part id="P1">' in xml


def test_export_rejects_invalid():
    with pytest.raises(MvsaValidationError):
        export_mvsa_to_musicxml("@sectie x\nL: a_ b_ |\nS: do |\n")


def test_export_intocht_schets_a():
    text = INTOCHT_SCHETS.read_text(encoding="utf-8")
    xml = _vierstemmig(
        export_mvsa_to_musicxml(text, section_id="schets-a-bladcijfer")
    )
    assert xml.count("<part id=") == 4
    assert '<part id="P1">' in xml
    s = _part_pitches(xml, "P1")
    b = _part_pitches(xml, "P4")
    assert s[0] == ("B", "-1", "4")  # bb4
    assert b[0] == ("G", "", "3")  # g3
    assert xml.split('<part id="P1">')[1].split("</part>")[0].count("<measure") == 4
    lyrics = _part_lyrics(xml, "P1")
    assert ("single", "Komt,") in lyrics
    assert ("begin", "Chris") in lyrics
    assert ("end", "tus,") in lyrics
    # Recite (Zoon van God)_ → één noot per lettergreep (leesbaarheid R1–R2)
    assert ("single", "Zoon") in lyrics
    assert ("single", "van") in lyrics
    assert ("single", "God") in lyrics
    assert ("single", "Zoon van God") not in lyrics
    assert ("begin", "aan") in lyrics
    assert ("middle", "bid") in lyrics
    assert ("end", "den") in lyrics
    # Coria: lyrics op elke part
    for pid in ("P1", "P2", "P3", "P4"):
        assert ("single", "Komt,") in _part_lyrics(xml, pid)
    body = xml.split('<part id="P1">')[1].split("</part>")[0]
    assert 'lyric number="2"' not in body
    # Recite zonder ELM → kwart; (Zoon van God)_ → half
    assert body.count("<type>half</type>") >= 1
    assert "<part-name>Soprano</part-name>" in xml
    assert "<type>breve</type>" not in body




def test_export_partituur_layout_two_staves():
    text = INTOCHT_SCHETS.read_text(encoding="utf-8")
    xml = export_mvsa_to_musicxml(
        text, section_id="schets-a-bladcijfer", layout="partituur"
    )
    assert xml.count('<part id="') == 2
    assert "<part-name></part-name>" in xml
    assert "Soprano" not in xml
    # Lyrics alleen op SA (P1), niet op TB (P2)
    assert ("single", "Komt,") in _part_lyrics(xml, "P1")
    assert _part_lyrics(xml, "P2") == []
    p1 = xml.split('<part id="P1">')[1].split("</part>")[0]
    # Twee voices + stokrichting (geen akkoordstem)
    assert "<chord/>" not in p1
    assert "<voice>1</voice>" in p1
    assert "<voice>2</voice>" in p1
    assert "<stem>up</stem>" in p1
    assert "<stem>down</stem>" in p1
    assert "<backup>" in p1
    # Lange recite (≥6): 1-(n-2)-1 — stokloos midden + spacers (notehead none).
    # MusicXML: midden = metrische randduur (geen type=breve — MuseScore-breedte).
    # ||O||-kop + play=0 op spacers volgt in MSCZ-postprocess (S8/R3).
    assert "<stem>none</stem>" in p1
    assert "<notehead>none</notehead>" in p1
    assert '<note print-object="no"' not in p1
    assert "<type>breve</type>" not in p1
    # Eerste lettergreep van lange recite blijft zichtbare randnoot
    assert ("begin", "laat") in _part_lyrics(xml, "P1") or (
        "single",
        "laat",
    ) in _part_lyrics(xml, "P1")
    # Melisma lu: extender + slur-boog op eerste→laatste noot
    assert "<extend/>" in p1
    assert '<slur type="start"' in p1
    assert '<slur type="stop"' in p1
    # Sectie-einde || → dubbele maatstreep (ook als dit de laatste maat is)
    assert "light-light" in xml
    assert "light-heavy" not in xml


def test_export_playback_no_recite_collapse():
    """Coria/playback: elke recite-lettergreep een noot; geen breve-collapse."""
    text = INTOCHT_SCHETS.read_text(encoding="utf-8")
    xml = export_mvsa_to_musicxml(text, section_id="schets-a-bladcijfer")
    body = xml.split('<part id="P1">')[1].split("</part>")[0]
    assert "<type>breve</type>" not in body
    assert '<note print-object="no"' not in body
    assert ("single", "Zoon") in _part_lyrics(xml, "P1")
    # Melisma-extend blijft; slurs/notations gaan eraf in Coria-sanitize.
    assert "<extend" in body


def test_export_partituur_s8_stemmen_sync_no_solo_breve():
    """S8 stemmen-sync: gemengde recite (S/T wisselen, A/B houden) → geen breve."""
    text = """\
@do F4
@mode major
@oct S=0 A=0 T=-1 B=-1

L: Die he_-mel,_ (aar-de en zee) heeft ge-maakt,_ ||
S: -   g4  a4     f4             g4    a4 Bb4     ||
A: -   e4  f4     -              -     -  -       ||
T: -   c4  -      a3             Bb3   c4 d4      ||
B: -   c3  f3     -              -     -  Bb2     ||
"""
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    # ||O|| in partituur-MusicXML = notehead breve; spacers = notehead none.
    assert "<notehead>breve</notehead>" not in xml
    assert "<notehead>none</notehead>" not in xml




def test_export_alleluia_toon1_melisma_slur_and_collapse():
    """le.&.: S verschillend → slur; A zelfde hoogte → samentrekken tot kwart."""
    text = (EXAMPLES / "alleluia-toon-1.mvsa").read_text(encoding="utf-8")
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    p1 = xml.split('<part id="P1">')[1].split("</part>")[0]
    assert "<stem>up</stem>" in p1
    assert "<stem>down</stem>" in p1
    assert "<backup>" in p1
    # S melisma f&g (of -&/): slur + extend
    assert "<text>le</text><extend/>" in p1
    assert '<slur type="start"' in p1
    assert '<slur type="stop"' in p1
    assert p1.count('<slur type="start"') == p1.count('<slur type="stop"')


def test_partituur_collapses_same_pitch_melisma():
    text = """\
@do F4
@mode major

@sectie demo
L: le.&. ||
S: -&/ ||
A: -&- ||
T: -&/ ||
B: -&- ||
"""
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    p1 = xml.split('<part id="P1">')[1].split("</part>")[0]
    # Voice 2 (A): twee achtsten op dezelfde toon → één kwart
    # Zoek na backup de voice-2 noten
    after = p1.split("<backup>")[1]
    assert after.count("<voice>2</voice>") == 1
    assert "<type>quarter</type>" in after
    assert after.count("<type>eighth</type>") == 0
    # Voice 1 (S): twee verschillende hoogten → twee achtsten + slur
    before = p1.split("<backup>")[0]
    assert before.count("<voice>1</voice>") == 2
    assert before.count("<type>eighth</type>") == 2










def test_partituur_long_same_pitch_melisma_never_emits_breve():
    """I1: geen breve. I2: acht kwarten → whole+whole met ties."""
    text = """\
@do F4
@mode major
@sectie x
L: a_&_&_&_&_&_&_&_ ||
S: g&g&g&g&g&g&g&g ||
A: d&d&d&d&d&d&d&d ||
T: bb&bb&bb&bb&bb&bb&bb&bb ||
B: g&g&g&g&g&g&g&g ||
"""
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    assert "<type>breve</type>" not in xml
    assert "<duration>32</duration>" not in xml
    assert "<duration>12</duration>" not in xml
    # I2: tie-keten, geen slur (pure same-pitch)
    assert '<tie type="start"/>' in xml
    assert '<tied type="start"/>' in xml
    assert xml.count("<type>whole</type>") >= 2
    p1 = xml.split('<part id="P1">')[1].split("</part>")[0]
    before = p1.split("<backup>")[0]
    assert '<slur type="start"' not in before




def _voice_note_types(xml: str, part_id: str, voice: str) -> list[tuple[str, str]]:
    root = ET.fromstring(xml)
    part = next(p for p in root.iter("part") if p.get("id") == part_id)
    return [
        (n.findtext("pitch/step") or "r", n.findtext("type") or "")
        for n in part.iter("note")
        if n.findtext("voice") == voice
    ]




def test_same_pitch_split_uses_fewest_pieces_on_slot_bounds():
    """Lange hold: niet op elke kwart hakken, wel alleen op slotgrenzen."""
    from vsa.mvsa_melisma import _pack_along_slots

    assert _pack_along_slots([2, 8]) == [2, 8]
    assert _pack_along_slots([12, 4, 4, 4, 4, 4, 8]) == [16, 16, 8]
    # Gestipte slots (partituur ongestipt): alleen binnen het slot splitsen.
    assert _pack_along_slots([12, 12]) == [8, 4, 8, 4]






def test_alleluia_toon_2_partituur_no_breve_type():
    text = (EXAMPLES / "alleluia-toon-2.mvsa").read_text(encoding="utf-8")
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    assert "<type>breve</type>" not in xml


def test_alleluia_toon_2_tb_same_pitch_uses_ties_not_choppy_untied():
    """I2: T/B long same-pitch holds → ties; stem duration sums stay equal."""
    text = (EXAMPLES / "alleluia-toon-2.mvsa").read_text(encoding="utf-8")
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    assert '<tie type="start"/>' in xml
    assert '<tied type="start"/>' in xml
    p2 = xml.split('<part id="P2">')[1].split("</part>")[0]
    # Bass staff: both voices same total duration
    for v in (1, 2):
        notes = [
            n
            for n in re.findall(r"<note>(.*?)</note>", p2, re.S)
            if f"<voice>{v}</voice>" in n
        ]
        assert sum(int(re.search(r"<duration>(\d+)</duration>", n).group(1)) for n in notes) == sum(
            int(re.search(r"<duration>(\d+)</duration>", n).group(1))
            for n in re.findall(r"<note>(.*?)</note>", p2, re.S)
            if "<voice>1</voice>" in n
        )


def test_playback_partituur_layout_roundtrip_transform():
    from vsa.musicxml_satb_layout import (
        ensure_partituur_musicxml,
        ensure_playback_musicxml,
    )

    text = INTOCHT_SCHETS.read_text(encoding="utf-8")
    playback = export_mvsa_to_musicxml(text, section_id="schets-a-bladcijfer")
    partituur = ensure_partituur_musicxml(playback)
    assert partituur.count('<part id="') == 2
    assert "Soprano" not in partituur
    back = ensure_playback_musicxml(partituur)
    assert back.count('<part id="') == 4
    assert "<part-name>Soprano</part-name>" in back
    assert ("single", "Komt,") in _part_lyrics(back, "P1")
    assert ("single", "Komt,") in _part_lyrics(back, "P4")
    root = ET.fromstring(back.split('dtd">', 1)[-1])
    sounds = [
        el.text
        for el in root.findall(".//score-instrument/instrument-sound")
    ]
    assert sounds == ["keyboard.piano.grand"] * 4
    channels = [
        el.text for el in root.findall(".//midi-instrument/midi-channel")
    ]
    assert channels == ["1", "2", "3", "4"]


def test_export_alleluia_so_sharp():
    text = (EXAMPLES / "test-alleluia-toon-8.mvsa").read_text(encoding="utf-8")
    xml = export_mvsa_to_musicxml(text, section_id="schets1-doremi")
    tenor = _part_pitches(xml, "P3")
    assert tenor[-1] == ("C", "1", "4")  # so-#


def test_export_unknown_section():
    text = INTOCHT_SCHETS.read_text(encoding="utf-8")
    with pytest.raises(MvsaExportError, match="sectie"):
        export_mvsa_to_musicxml(text, section_id="bestaat-niet")


def test_export_unknown_height_token_has_line():
    """Export-fout noemt regelnummer (niet alleen bestandsnaam via CLI)."""
    text = """\
@do F4
@mode major

@sectie demo
L: a_ b_ ||
S: do x ||
A: do - ||
T: do - ||
B: do - ||
"""
    # Bypass validate: force resolve path by using a token validate also rejects.
    # Export raises MvsaValidationError first when parse diagnostics have errors.
    with pytest.raises(MvsaValidationError) as caught:
        export_mvsa_to_musicxml(text)
    hoogte = [d for d in caught.value.diagnostics if d.code == "MVSA-HOOGTE"]
    assert hoogte
    assert hoogte[0].line == 6
    assert "x" in hoogte[0].message


def test_resolve_slot_unknown_includes_line():
    resolver = PitchResolver.from_metadata({"do": "F4", "mode": "major"})
    ctx = StickyContext(do="F4", mode="major")
    with pytest.raises(MvsaExportError) as caught:
        _resolve_slot("_", resolver, ctx, "S", line=13, marker="S")
    assert caught.value.line == 13
    assert "'_'" in str(caught.value)
    assert str(caught.value).startswith("S:")


def test_parse_sticky_oct():
    doc = parse_mvsa(
        "@do G4\n@mode major\n@oct T=-1 B=-1\n"
        "@sectie x\nL: a_ ||\nS: g4 ||\nA: e4 ||\nT: d ||\nB: g ||\n"
    )
    assert doc.sections[0].systems[0].context.oct == {"T": -1, "B": -1}


def test_line_ehm_is_beginanker():
    """``S-:`` applies the same start as ``@start S=-``."""
    with_label = export_mvsa_to_musicxml(
        "@do F4\n@mode major\n"
        "@sectie x\nL: a_ ||\nS-: / ||\nA-: - ||\nT-: - ||\nB-: - ||\n"
    )
    with_start = export_mvsa_to_musicxml(
        "@do F4\n@mode major\n@start S=- A=- T=- B=-\n"
        "@sectie x\nL: a_ ||\nS: / ||\nA: - ||\nT: - ||\nB: - ||\n"
    )
    assert _all_pitches(with_label) == _all_pitches(with_start)


def test_intocht_hold_dash_carries_across_systems():
    """``kleine-intocht-zondag-hemelum``: soft-wrap ``-`` = vorige systeemeinde."""
    xml = export_mvsa_to_musicxml(INTOCHT.read_text(encoding="utf-8"))
    # Systeem1 = maten 0–1; systeem2 = maat 2 (begint met ``-``); systeem3 = maat 3.
    for pid in ("P1", "P2", "P3", "P4"):
        measures = _part_measure_pitches(xml, pid)
        assert len(measures) == 4
        assert measures[2][0] == measures[1][-1]
        assert measures[3][0] == measures[2][-1]
    # Concrete tonen (S/A/T/B) op de soft-wrap-maten.
    assert _part_measure_pitches(xml, "P1")[2][0] == ("B", "-1", "4")
    assert _part_measure_pitches(xml, "P2")[2][0] == ("G", "", "4")
    assert _part_measure_pitches(xml, "P3")[2][0] == ("D", "", "4")
    assert _part_measure_pitches(xml, "P4")[2][0] == ("G", "", "3")
    assert _part_measure_pitches(xml, "P1")[3][0] == ("A", "", "4")
    assert _part_measure_pitches(xml, "P2")[3][0] == ("F", "", "4")
    assert _part_measure_pitches(xml, "P3")[3][0] == ("C", "", "4")
    assert _part_measure_pitches(xml, "P4")[3][0] == ("F", "", "3")




def test_vsa_mode_beginanker_uses_schrijf_do():
    """``@oct`` shifts writing do; begin-EHM and EHM tokens count from there."""
    xml = export_mvsa_to_musicxml(
        "@do F4\n@mode major\n@oct T=-1 B=-1\n"
        "@sectie x\nL: a_ b_ ||\n"
        "S-: - / ||/\n"
        "A-: - - ||-\n"
        "T-: - / ||/\n"
        "B-: - - ||-\n"
    )
    pitches = _all_pitches(xml)
    # S writing do F4; T/B writing do F3
    assert pitches["P1"][0] == ("F", "", "4")  # S start
    assert pitches["P3"][0] == ("F", "", "3")  # T start on schrijf-do
    assert pitches["P4"][0] == ("F", "", "3")  # B start on schrijf-do
    assert pitches["P3"][1] == ("G", "", "3")  # T /




def test_export_section_rejects_blok_id():
    """``--section`` is alleen ``@sectie``, niet ``@blok``."""
    text = (EXAMPLES / "alleluia-toon-1.mvsa").read_text(encoding="utf-8")
    with pytest.raises(MvsaExportError, match="@blok-id"):
        export_mvsa_to_musicxml(text, section_id="1")


def test_ag_without_digit_uses_do_octave():
    """a–g zonder cijfer deelt het do-octaaf: bij F4 is ``c`` = C5 (= so)."""
    xml = export_mvsa_to_musicxml(
        "@do F4\n@mode major\n"
        "@sectie x\nL: a_ b_ c_ ||\n"
        "S: Bb c a ||\n"
        "A: g g e ||\n"
        "T: d c a- ||\n"
        "B: g- e- f- ||\n"
    )
    assert _part_pitches(xml, "P1") == [
        ("B", "-1", "4"),
        ("C", "", "5"),
        ("A", "", "4"),
    ]
    # Met wetenschappelijk cijfer blijft c4 = C4.
    xml4 = export_mvsa_to_musicxml(
        "@do F4\n@mode major\n"
        "@sectie x\nL: a_ ||\nS: c4 ||\nA: g4 ||\nT: d4 ||\nB: g3 ||\n"
    )
    assert _part_pitches(xml4, "P1") == [("C", "", "4")]






def test_export_rejects_non_satb_stem_id_partituur():
    with pytest.raises(MvsaValidationError, match="1 mvsa error"):
        export_mvsa_to_musicxml(
            "@do F4\n@mode major\n@sectie x\nL: a_ ||\ncantus: c4 ||\n",
            layout="partituur",
        )


def test_tekst_attaches_to_next_system_in_musicxml():
    text = """\
@do F4
@mode major
@sectie demo
@tekst "P: eerste cue"
L: a_ |
S: do |
A: do |
T: do |
B: do |
@tekst "P: tweede cue"
L: b_ ||
S: re ||
A: re ||
T: re ||
B: re ||
"""
    doc = parse_mvsa(text)
    assert [d.severity for d in doc.diagnostics if d.severity == "error"] == []
    assert doc.sections[0].systems[0].staff_texts == ["P: eerste cue"]
    assert doc.sections[0].systems[1].staff_texts == ["P: tweede cue"]

    xml = export_mvsa_to_musicxml(text, layout="partituur")
    assert 'words justify="left" default-x="0">P: eerste cue</words>' in xml
    assert 'words justify="left" default-x="0">P: tweede cue</words>' in xml
    # Geen verplichte MuseScore-systeembreuk vanuit @tekst.
    assert '<print new-system="yes"/>' not in xml
    # Mid-flow cue: dubbele streep + width; geen spacermaat / geen HBox.
    assert '<note print-object="no"' not in xml
    assert xml.count("<bar-style>light-light</bar-style>") >= 1
    # Alleen op de bovenste balk (P1), niet op TB (P2).
    p1 = xml.split('<part id="P1">')[1].split("</part>")[0]
    p2 = xml.split('<part id="P2">')[1].split("</part>")[0]
    assert "eerste cue" in p1 and "tweede cue" in p1
    assert "cue" not in p2
    assert "width=" in p1


def test_tekst_first_measure_has_no_cue_spacer():
    """Eerste maat begint een MuseScore-systeem → geen spacer vóór @tekst."""
    text = """\
@do F4
@mode major
@sectie demo
@tekst "P: alleen start"
L: a_ ||
S: do ||
A: do ||
T: do ||
B: do ||
"""
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    assert "alleen start" in xml
    assert '<note print-object="no"' not in xml
    assert '<print new-system="yes"/>' not in xml








def test_parse_tekst_escapes():
    from vsa.mvsa_validate import parse_tekst_argument

    assert parse_tekst_argument(r'"zeg \"hallo\""') == 'zeg "hallo"'
    assert parse_tekst_argument(r'"a\\b"') == "a\\b"
    assert parse_tekst_argument("niet-quoted") is None
    assert parse_tekst_argument('"open') is None




def test_tempo_with_optional_label_words():
    text = """\
@tempo 72 "Andante"
@do F4
@mode major
@sectie demo
L: a_ ||
S: do ||
A: do ||
T: do ||
B: do ||
"""
    doc = parse_mvsa(text)
    assert doc.tempo == 72
    assert doc.sections[0].systems[0].tempo == 72
    assert doc.sections[0].systems[0].tempo_label == "Andante"
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    assert 'sound tempo="72"' in xml
    assert "<words>Andante</words>" in xml






def test_orphan_tempo_warns():
    text = """\
@do F4
@mode major
@sectie demo
L: a_ ||
S: do ||
A: do ||
T: do ||
B: do ||
@tempo 72
"""
    doc = parse_mvsa(text)
    assert any(
        d.code == "MVSA-TEMPO" and "zonder volgend" in d.message
        for d in doc.diagnostics
    )


def test_toon_alone_emits_identification_misc():
    text = """\
@toon "8"
@do F4
@mode major
@sectie demo
L: a_ ||
S: do ||
A: do ||
T: do ||
B: do ||
"""
    doc = parse_mvsa(text)
    assert doc.toon == "8"
    xml = export_mvsa_to_musicxml(text, title="x", layout="partituur")
    assert 'miscellaneous-field name="tone">8</miscellaneous-field>' in xml




def test_nieuw_systeem_emits_new_system():
    template = """\
@do F4
@mode major
@sectie demo
L: a_ |
S: do |
A: do |
T: do |
B: do |
@{keyword}
@tekst "P: cue op nieuw systeem"
L: b_ ||
S: re ||
A: re ||
T: re ||
B: re ||
"""
    for keyword in ("nieuw-systeem", "systeembreuk", "mscz-newline"):
        text = template.format(keyword=keyword)
        doc = parse_mvsa(text)
        assert doc.sections[0].systems[0].mscz_newline is False, keyword
        assert doc.sections[0].systems[1].mscz_newline is True, keyword
        assert doc.sections[0].systems[1].staff_texts == [
            "P: cue op nieuw systeem"
        ], keyword

        xml = export_mvsa_to_musicxml(text, layout="partituur")
        assert xml.count('<print new-system="yes"/>') == 1, keyword
        # Met new-system geen cue-spacer nodig vóór de tweede maat.
        assert '<note print-object="no"' not in xml, keyword
        p1 = xml.split('<part id="P1">')[1].split("</part>")[0]
        measures = p1.split("<measure ")
        # [1]=eerste maat, [2]=tweede maat met new-system + cue
        assert "new-system" in measures[2], keyword
        assert "P: cue op nieuw systeem" in measures[2], keyword



def test_tekst_spaces_emitted_as_nbsp():
    """S19: leidende/meervoudige spaties in ``@tekst`` → NBSP in ``<words>``."""
    from vsa.mvsa_musicxml import (
        _CUE_SPACE,
        _emit_staff_text_directions,
        cue_text_for_score,
    )

    assert cue_text_for_score("P: cue") == "P: cue"
    assert cue_text_for_score("  a  b") == f"{_CUE_SPACE * 2}a{_CUE_SPACE * 2}b"
    out: list[str] = []
    _emit_staff_text_directions(out, ["  hello"])
    blob = "".join(out)
    assert f">{_CUE_SPACE * 2}hello</words>" in blob
    assert ">  hello<" not in blob


def test_estimate_cue_width_milder_cap():
    """C6: lange cues → capped width (niet max_len×14 zonder plafond)."""
    from vsa.mvsa_musicxml import estimate_cue_width_tenths

    assert estimate_cue_width_tenths(["x"]) == 80
    short = estimate_cue_width_tenths(["P: kort"])
    assert 80 <= short <= 240
    long = "P: " + ("woord " * 20)
    wide = estimate_cue_width_tenths([long])
    assert wide == 240
    # Oude formule (len×14) zou ver boven de cap liggen.
    assert len(long) * 14 > 240


def test_tekst_wraps_at_ellipsis_and_sets_width():
    from vsa.mvsa_musicxml import wrap_tekst_at_ellipsis, estimate_cue_width_tenths

    wrapped = wrap_tekst_at_ellipsis(
        "P: Onze Alheilige ... ons leven aan"
    )
    assert wrapped == "P: Onze Alheilige\n... ons leven aan"
    text = """\
@do F4
@mode major
@sectie demo
@tekst "P: Onze Alheilige ... ons leven aan"
L: a_ |
S: do |
A: do |
T: do |
B: do |
@tekst "P: kort"
L: b_ ||
S: re ||
A: re ||
T: re ||
B: re ||
"""
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    assert "P: Onze Alheilige" in xml
    assert "... ons leven aan" in xml
    assert "width=" in xml
    w = estimate_cue_width_tenths([wrapped])
    assert 80 <= w <= 240
    # Geëxporteerde width volgt de milde schatting (langste regel).
    import re

    widths = [int(x) for x in re.findall(r'width="(\d+)"', xml)]
    assert widths
    assert max(widths) <= 240


_SPEELPLAN_DEMO = """\
@do F4
@mode major
@speelplan 1, 2, 1, 2, 1, 3

@blok 1
L: a_ |
S: do |
A: do |
T: do |
B: do |

@blok 2
L: b_ |
S: re |
A: re |
T: re |
B: re |

@blok 3
L: c_ ||
S: mi ||
A: mi ||
T: mi ||
B: mi ||
"""






def test_speelplan_partituur_volta_ab_ac():
    """``1,2,1,2,1,3`` → |: 1 |1,2. 2 :| 3. 3 (geen blok-ids, geen Speel:)."""
    xml = export_mvsa_to_musicxml(_SPEELPLAN_DEMO, layout="partituur")
    assert "Speel: 1-2-1-2-1-3" not in xml
    # Geen losse blok-id staff text (alleen lyrics a/b/c).
    assert ">1</text>" not in xml
    assert ">2</text>" not in xml
    assert ">3</text>" not in xml
    # Bladvorm: drie maten × 2 parts (geen expansie).
    assert xml.count("<measure ") == 6
    assert 'direction="forward"' in xml
    assert 'direction="backward"' in xml
    assert 'number="1,2"' in xml
    assert 'number="3"' in xml
    assert 'type="start"' in xml
    assert 'type="stop"' in xml
    assert ">a</text>" in xml
    assert ">b</text>" in xml
    assert ">c</text>" in xml
    # Volta alleen op SA (P1); anders dubbele haken onder de lyrics (TB).
    p1 = xml.split('<part id="P1">', 1)[1].split("</part>", 1)[0]
    p2 = xml.split('<part id="P2">', 1)[1].split("</part>", 1)[0]
    assert "<ending " in p1
    assert "<ending " not in p2


def _measure_bodies(xml: str, part_id: str = "P1") -> list[str]:
    """Maatlichamen (binnenste XML) van één part, in documentvolgorde."""
    marker = f'<part id="{part_id}">'
    body = xml.split(marker, 1)[1].split("</part>", 1)[0]
    return re.findall(r"<measure\b[^>]*>([\s\S]*?)</measure>", body)


def _assert_nav_anchor(measure_xml: str, token: str, *, after_notes: bool) -> None:
    """``token`` staat vóór of ná de eerste ``<note`` in deze maat."""
    note_pos = measure_xml.find("<note")
    token_pos = measure_xml.find(token)
    assert token_pos >= 0, f"{token!r} ontbreekt in maat"
    assert note_pos >= 0, "maat zonder <note>"
    if after_notes:
        assert token_pos > note_pos, f"{token!r} hoort ná noten (eind maat)"
    else:
        assert token_pos < note_pos, f"{token!r} hoort vóór noten (begin maat)"


def test_speelplan_partituur_ds_al_fine_trisagion_shape():
    """``A B C D B C`` → segno op B, Fine op C, D.S. al Fine na D."""
    text = """\
@do F4
@mode major
@speelplan nls-1, nls-2, ksl, doxologie, nls-2, ksl

@blok nls-1
L: a_ |
S: do |
A: do |
T: do |
B: do |

@blok nls-2
L: b_ |
S: re |
A: re |
T: re |
B: re |

@blok ksl
L: c_ |
S: mi |
A: mi |
T: mi |
B: mi |

@blok doxologie
L: d_ ||
S: fa ||
A: fa ||
T: fa ||
B: fa ||
"""
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    assert "Speel:" not in xml
    assert "<segno/>" in xml
    assert ">Fine</words>" in xml
    assert ">D.S. al Fine</words>" in xml
    assert 'dalsegno="segno"' in xml
    # Compact: 4 blokken × 1 maat × 2 parts, geen expansie.
    assert xml.count("<measure ") == 8
    # Blokvolgorde: nls-1, nls-2, ksl, doxologie → maten 1..4 op P1.
    measures = _measure_bodies(xml)
    assert len(measures) == 4
    _assert_nav_anchor(measures[1], "<segno/>", after_notes=False)
    _assert_nav_anchor(measures[2], ">Fine</words>", after_notes=True)
    _assert_nav_anchor(measures[3], ">D.S. al Fine</words>", after_notes=True)
    assert 'justify="right"' in measures[2]
    assert 'justify="right"' in measures[3]


def test_speelplan_partituur_ds_al_coda():
    """``1,2,3,2,4`` → Segno@2, To Coda@2, D.S. al Coda@3, Coda@4."""
    text = """\
@do F4
@mode major
@speelplan 1, 2, 3, 2, 4

@blok 1
L: a_ |
S: do |
A: do |
T: do |
B: do |

@blok 2
L: b_ |
S: re |
A: re |
T: re |
B: re |

@blok 3
L: c_ |
S: mi |
A: mi |
T: mi |
B: mi |

@blok 4
L: d_ ||
S: fa ||
A: fa ||
T: fa ||
B: fa ||
"""
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    assert "Speel:" not in xml
    assert "<segno/>" in xml
    assert ">To Coda</words>" in xml
    assert 'tocoda="coda"' in xml
    assert "<coda/>" in xml
    assert 'coda="coda"' in xml
    assert ">D.S. al Coda</words>" in xml
    assert 'dalsegno="segno"' in xml
    assert ">Fine</words>" not in xml
    # Compact: 4 blokken × 1 maat × 2 parts, geen expansie.
    assert xml.count("<measure ") == 8
    # Blokken 1..4: Segno+To Coda@2, D.S.@3, Coda@4.
    measures = _measure_bodies(xml)
    assert len(measures) == 4
    _assert_nav_anchor(measures[1], "<segno/>", after_notes=False)
    _assert_nav_anchor(measures[1], ">To Coda</words>", after_notes=True)
    _assert_nav_anchor(measures[2], ">D.S. al Coda</words>", after_notes=True)
    _assert_nav_anchor(measures[3], "<coda/>", after_notes=False)


def test_speelplan_partituur_dc_al_coda():
    """Vier bladblokken: D.C. al Coda (niet volta ``(a,b)×1+(a,c)``)."""
    text = """\
@do F4
@mode major
@speelplan intro, mid, bridge, intro, mid, coda

@blok intro
L: a_ |
S: do |
A: do |
T: do |
B: do |

@blok mid
L: b_ |
S: re |
A: re |
T: re |
B: re |

@blok bridge
L: c_ |
S: mi |
A: mi |
T: mi |
B: mi |

@blok coda
L: d_ ||
S: fa ||
A: fa ||
T: fa ||
B: fa ||
"""
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    assert "<segno/>" not in xml
    assert ">To Coda</words>" in xml
    assert ">D.C. al Coda</words>" in xml
    assert 'dacapo="yes"' in xml
    assert "<coda/>" in xml
    assert "<ending " not in xml
    # Compact: 4 blokken × 1 maat × 2 parts.
    assert xml.count("<measure ") == 8


def test_speelplan_partituur_expand_fallback():
    """Onherleidbaar plan → uitgeschreven bladvorm (klinkende volgorde)."""
    text = """\
@do F4
@mode major
@speelplan 1, 3, 2, 1

@blok 1
L: a_ |
S: do |
A: do |
T: do |
B: do |

@blok 2
L: b_ |
S: re |
A: re |
T: re |
B: re |

@blok 3
L: c_ ||
S: mi ||
A: mi ||
T: mi ||
B: mi ||
"""
    xml = export_mvsa_to_musicxml(text, layout="partituur")
    assert "<ending " not in xml
    assert "<segno/>" not in xml
    assert "<coda/>" not in xml
    # 1,3,2,1 → vier maten × 2 parts
    assert xml.count("<measure ") == 8
    # Lyrics alleen op SA (P1): a,c,b,a
    assert xml.count(">a</text>") == 2
    assert xml.count(">b</text>") == 1
    assert xml.count(">c</text>") == 1
