"""Eigen partituur-SVG: drie beelden uit Score-IR, naast OSMD en MuseScore."""

from __future__ import annotations

import math
import re
from pathlib import Path

import pytest

from vsa.cli_mvsa import main as mvsa_main
from vsa.eigen_svg import (
    CLEF_INSET,
    CUE_PT,
    DEFAULT_VSA_WIDTH,
    ELM_LONG_MAX,
    ELM_LONG_MIN,
    EigenSvgError,
    LYRIC_ASCENT,
    LYRIC_DESCENT,
    LYRIC_GAP,
    LYRIC_PT,
    MIN_BAR_CLEAR,
    MIN_CLEF_SIG_GAP,
    MIN_SIG_BAR_GAP,
    SIGN_GAP,
    SP,
    _clef_right,
    _cue_bottom_baseline,
    _elm_x_width,
    _glyph_width,
    _lyric_text,
    _system_preamble,
    _text_width,
    _vsa_strip_layout,
    normalize_eigen_view,
    render_score_ir_svg,
)
from vsa.score_ir import export_mvsa_to_score_ir

ROOT = Path(__file__).resolve().parents[1]
ALLELUIA = ROOT / "examples" / "bug-cases" / "corib" / "alleluia-toon-8.mvsa"
TOON2 = ROOT / "examples" / "bug-cases" / "corib" / "alleluia-toon-2.mvsa"
LITANIE = ROOT / "examples" / "mvsa" / "1a-vredeslitanie.mvsa"
COMMUNIEVERS = (
    ROOT
    / "examples"
    / "bug-cases"
    / "communievers-looft-de-heer-in-de-hemelen-groningen.mvsa"
)
HEMELUM = (
    ROOT
    / "examples"
    / "bug-cases"
    / "communievers-looft-de-heer-in-de-hemelen-hemelum.mvsa"
)
TRISAGION = ROOT / "examples" / "bug-cases" / "trisagion-8a-hemelum.mvsa"
SLAV = ROOT / "examples" / "bug-cases" / "trisagion-8a-slav-hemelum.mvsa"


def _doc(path: Path, **kwargs) -> dict:
    return export_mvsa_to_score_ir(
        path.read_text(encoding="utf-8"),
        title=path.stem,
        source_path=path,
        **kwargs,
    )


def _cy(svg: str, voice: str, index: int) -> float:
    match = re.search(
        rf'data-voice="{voice}"[^>]*data-index="{index}"[^>]*data-cy="([0-9.]+)"',
        svg,
    )
    assert match, f"geen noot {voice} index {index}"
    return float(match.group(1))


def test_normalize_eigen_view() -> None:
    assert normalize_eigen_view(None) == "notes"
    assert normalize_eigen_view("VSA-NOTES") == "vsa-notes"
    with pytest.raises(EigenSvgError):
        normalize_eigen_view("osmd")


def test_alleluia_three_views() -> None:
    doc = _doc(ALLELUIA)
    notes = render_score_ir_svg(doc, view="notes", system_width=None)
    both = render_score_ir_svg(doc, view="vsa-notes", system_width=None)
    bare = render_score_ir_svg(doc, view="vsa", system_width=None)

    # S4 stok, S8 spacer/breve, L2 Source Sans 3
    # (optische verhouding ~2,6× spatium; default ≈ 23/22 pt bij SP=12).
    # O19: Allelúia-melisma mid-woord → hyphen, geen verlengstreep.
    assert 'data-view="notes"' in notes
    assert "vsa-mark" not in notes
    assert "vsa-underline" not in notes
    assert 'class="hyphen"' in notes
    assert 'class="melisma-extend"' not in notes
    assert 'class="staff"' in notes
    assert "Source Sans 3" in notes
    assert "font-family=\"'Source Sans 3', sans-serif\"" in notes
    assert 'width="100%"' not in notes
    assert 'viewBox="0 0' in notes
    assert f'font-size="{LYRIC_PT:.0f}pt"' in notes
    assert 'font-weight="400"' in notes
    assert 'font-weight="700"' not in notes
    assert "woff2" in notes
    assert "DejaVu" not in notes
    # Laatste 'le' (C5) zit boven de alt-G.
    assert _cy(notes, "S", 9) < _cy(notes, "A", 0)
    assert 'data-step="C" data-octave="5"' in notes
    assert "stem-up" in notes and "stem-down" in notes
    assert 'data-kind="spacer"' in notes
    assert 'data-kind="breve"' in notes
    assert 'class="bracket"' in notes
    assert 'class="brace"' not in notes

    assert re.findall(r'data-ehm="([^"]+)"', both) == [
        "/",
        r"\2",
        r"\2",
        "/",
        "/",
        "/",
        "\\",
    ]
    assert re.findall(r'data-elm="([^"]+)"', both) == ["_", "_", "_", "__"]
    assert 'class="hyphen"' in both
    assert 'class="melisma-extend"' not in both

    assert 'class="staff"' not in bare
    assert 'class="clef"' not in bare
    assert "notehead" not in bare
    assert "vsa-mark" in bare
    assert "melisma-extend" not in bare


def test_toon2_keeps_the_stay_inside_the_melisma() -> None:
    both = render_score_ir_svg(_doc(TOON2), view="vsa-notes", system_width=None)
    tokens = re.findall(r'data-ehm="([^"]+)"', both)
    assert tokens[0] == "-"
    assert tokens.count("-") == 1


def test_alleluia_melisma_slur_and_extender() -> None:
    """Proefset: lange melisma’s — slur (S13); hyphen binnen woord (O19/L3)."""
    t8 = render_score_ir_svg(_doc(ALLELUIA), view="notes", system_width=None)
    t2 = render_score_ir_svg(_doc(TOON2), view="notes", system_width=None)
    assert t8.count('class="melisma-slur"') >= 1
    assert t2.count('class="melisma-slur"') >= 1
    # Soft hyphen blijft zichtbaar naast melisma (L3/O1/O19).
    assert t8.count('class="hyphen"') >= 1
    assert t2.count('class="hyphen"') >= 1
    # Toon 8/2: melisma op begin/middle → geen verlengstreep (O19).
    assert t8.count('class="melisma-extend"') == 0
    assert t2.count('class="melisma-extend"') == 0


def test_litanie_systems_repeats_and_cues() -> None:
    doc = _doc(LITANIE)
    assert [m.get("newSystem") for m in doc["measures"]] == [
        None,
        None,
        True,
        None,
        True,
        None,
    ]
    svg = render_score_ir_svg(doc, view="notes", system_width=None)
    assert svg.count('class="system"') == 3
    assert 'data-style="repeat-start"' in svg
    assert 'data-style="repeat-end"' in svg
    assert 'data-style="light-light"' in svg
    assert re.findall(r'class="measure-number"[^>]*>(\d+)', svg) == ["1", "3", "5"]
    cues = re.findall(r'class="cue" x="([0-9.]+)"[^>]*>([^<]+)', svg)
    laat = next(x for x, text in cues if text.startswith("P: Laat ons"))
    gezegend = next(x for x, text in cues if text.startswith("P: Gezegend"))
    assert float(laat) > float(gezegend) + 120
    # Soft hyphen (L3/K4): ont-ferm → syllabic begin/end → zichtbaar streepje.
    assert svg.count('class="hyphen"') >= 4


def test_o1_hyphen_centered_between_glyph_edges() -> None:
    """O1: streepje midden tussen glyph-randen (niet tussen ankerpunten)."""
    svg = render_score_ir_svg(_doc(LITANIE), view="notes", system_width=None)
    # Eerste systeem: A-men
    m = re.search(
        r'<g class="system"[^>]*>(.*?)</g>\s*<g class="system"',
        svg,
        re.S,
    )
    assert m
    body = m.group(1)
    a = re.search(
        r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>A</text>',
        body,
    )
    men = re.search(
        r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>men</text>',
        body,
    )
    hy = re.search(
        r'class="hyphen" x="([0-9.]+)"',
        body,
    )
    assert a and men and hy
    ax, menx, hx = float(a.group(1)), float(men.group(1)), float(hy.group(1))
    left_right = ax + _text_width("A") / 2.0
    right_left = menx - _text_width("men") / 2.0
    expected = (left_right + right_left) / 2.0
    assert abs(hx - expected) <= 0.6
    # Bij ongelijke letterbreedte niet het midden van de ankers.
    assert abs(hx - (ax + menx) / 2.0) > 0.5


def test_trisagion_splits_on_nieuw_systeem() -> None:
    svg = render_score_ir_svg(_doc(TRISAGION), view="vsa", system_width=None)
    assert svg.count('class="system"') == 4
    assert 'class="staff"' not in svg
    assert "vsa-mark" in svg


def test_translit_is_a_second_lyric_line() -> None:
    plain = render_score_ir_svg(_doc(SLAV), view="notes", system_width=None)
    translit = render_score_ir_svg(
        _doc(SLAV, translit=True, translit_modus="latn"),
        view="notes",
        system_width=None,
    )
    assert "lyric-translit" not in plain
    assert "Svja" in translit
    assert "lyric-translit" in translit


def test_navigation_words() -> None:
    text = """\
@do F4
@mode major
@sectie x
L: [segno]a_ | b_[fine] | c_[dsalfine] ||
S: do | re | mi ||
A: do | re | mi ||
T: do | re | mi ||
B: do | re | mi ||
"""
    doc = export_mvsa_to_score_ir(text, title="segno")
    svg = render_score_ir_svg(doc, view="notes", system_width=None)
    assert 'class="nav-sign segno"' in svg
    assert ">Fine<" in svg
    assert ">D.S. al Fine<" in svg


def test_cli_eigen_writes_sibling_and_skips_product_meta(tmp_path: Path) -> None:
    src = tmp_path / "alleluia.mvsa"
    src.write_text(ALLELUIA.read_text(encoding="utf-8"), encoding="utf-8")
    code = mvsa_main(["svg", str(src), "--engine", "eigen", "--view", "vsa-notes"])
    assert code == 0
    out = tmp_path / "alleluia.mvsa.eigen-vsa-notes.svg"
    assert out.is_file()
    assert 'data-view="vsa-notes"' in out.read_text(encoding="utf-8")
    assert not (tmp_path / "alleluia.mvsa.products-meta.json").exists()
    assert not (tmp_path / "alleluia.mvsa.svg").exists()


def test_cli_rejects_view_on_other_engines(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src = tmp_path / "lied.mvsa"
    src.write_text(ALLELUIA.read_text(encoding="utf-8"), encoding="utf-8")
    code = mvsa_main(["svg", str(src), "--engine", "musescore", "--view", "vsa"])
    assert code == 1
    assert "--view" in capsys.readouterr().err


def test_cli_rejects_musescore_style(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src = tmp_path / "lied.mvsa"
    src.write_text(ALLELUIA.read_text(encoding="utf-8"), encoding="utf-8")
    code = mvsa_main(
        ["svg", str(src), "--engine", "eigen", "--min-system-distance", "9"]
    )
    assert code == 1
    assert "MuseScore-Style" in capsys.readouterr().err


def test_volta_bracket_spans_the_ending() -> None:
    text = """\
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
    svg = render_score_ir_svg(
        export_mvsa_to_score_ir(text, title="volta"),
        view="notes",
        system_width=None,
    )
    spans = re.findall(
        r'class="volta"[^>]*d="M ([0-9.]+) [^"]* H ([0-9.]+)',
        svg,
    )
    bars = [float(x) for x in re.findall(r'class="barline"[^>]*x1="([0-9.]+)"', svg)]
    assert spans
    for left, right in spans:
        width = float(right) - float(left)
        assert width > 24
        assert any(abs(float(right) - bar) < 1.0 for bar in bars)
    assert ">1,2.<" in svg
    assert ">3.<" in svg


def test_eighths_are_beamed() -> None:
    text = """\
@do F4
@mode major
@sectie x
L: a.&. b.&. ||
S: do&re mi&fa ||
A: do&re mi&fa ||
T: do&re mi&fa ||
B: do&re mi&fa ||
"""
    svg = render_score_ir_svg(
        export_mvsa_to_score_ir(text, title="achtsten"),
        view="notes",
        system_width=None,
    )
    assert svg.count('class="beam"') >= 4
    assert 'class="flag"' not in svg


def test_long_line_breaks_between_whole_measures() -> None:
    """O8: smalle breedte breekt tussen maten; één te brede maat blijft heel."""
    litanie = _doc(LITANIE)
    wide = render_score_ir_svg(litanie, view="notes", system_width=None)
    narrow = render_score_ir_svg(litanie, view="notes", system_width=420)
    assert narrow.count('class="system"') > wide.count('class="system"')
    wide_box = re.search(r'viewBox="0 0 ([0-9.]+)', wide)
    narrow_box = re.search(r'viewBox="0 0 ([0-9.]+)', narrow)
    assert wide_box and narrow_box
    assert float(narrow_box.group(1)) < float(wide_box.group(1))

    # Alleluia is één maat breder dan 420: blijft één systeem (geen middenknip).
    alleluia = render_score_ir_svg(_doc(ALLELUIA), view="notes", system_width=420)
    assert alleluia.count('class="system"') == 1
    assert alleluia.count('class="measure-number"') == 1


def test_slur_is_one_arc_from_stem_to_stem() -> None:
    """S13/L4/S2: gevulde melismaboog, spits, een boog van eerste naar laatste noot."""
    text = """\
@do F4
@mode major
@sectie x
L: c..&..&..&.. ||
S: sol&la&si&do ||
A: sol&la&si&do ||
T: sol&la&si&do ||
B: sol&la&si&do ||
"""
    svg = render_score_ir_svg(
        export_mvsa_to_score_ir(text, title="zestienden"),
        view="notes",
        system_width=None,
    )
    slur = re.search(
        r'class="melisma-slur" data-voice="S"[^>]*d="([^"]+)"[^>]*(fill|stroke)',
        svg,
    )
    assert slur
    path = slur.group(1)
    assert path.count("C") == 2
    assert path.rstrip().endswith("Z")
    assert 'fill="#000"' in svg or "fill='#000'" in svg
    beam = re.search(
        r'class="beam" data-voice="S" data-level="1"[^>]*stroke-width="([0-9.]+)"',
        svg,
    )
    assert beam
    assert float(beam.group(1)) >= 5.0


def test_vsa_marks_sit_near_the_lyric() -> None:
    """O14: EHM-anker boven tekst-bbox (ascent + pad), niet door de letters."""
    doc = _doc(ALLELUIA)
    svg = render_score_ir_svg(doc, view="vsa-notes", system_width=None)
    lyric = re.search(r'class="lyric"[^>]*y="([0-9.]+)"', svg)
    mark = re.search(
        r'class="vsa-glyph vsa-upper-glyph[^"]*" x1="[0-9.]+" y1="([0-9.]+)"', svg
    )
    assert lyric and mark
    from vsa.eigen_svg import soprano_vsa_plan

    marks, underlines = soprano_vsa_plan(doc)
    unit = max(6.0, LYRIC_PT * 0.40)
    strip = _vsa_strip_layout(
        marks,
        underlines,
        unit=unit,
        vsa_width=DEFAULT_VSA_WIDTH,
        vsa_stroke_mul=1.9,
    )
    lyric_y = float(lyric.group(1))
    expected = strip.ehm_anchor_y(lyric_y)
    # y1 van een diagonale streep ≈ anker ± half_height.
    assert abs(float(mark.group(1)) - expected) <= strip.half_height + 2.0
    assert float(mark.group(1)) <= lyric_y - LYRIC_ASCENT - 0.5


def test_o5_key_signature_centered_between_clef_and_bar() -> None:
    """O5: mol gecentreerd tussen sleutelrand en (fictieve) eerste maatstreep."""
    left = 36.0
    bar_x, sig_left = _system_preamble(left, fifths=-1)
    assert sig_left is not None
    clef_r = _clef_right(left)
    flat_w = _glyph_width("accidentalFlat")
    assert sig_left >= clef_r + MIN_CLEF_SIG_GAP - 0.1
    assert sig_left + flat_w <= bar_x - MIN_SIG_BAR_GAP + 0.1
    mid = (clef_r + bar_x) / 2.0
    assert abs((sig_left + flat_w / 2.0) - mid) <= 1.0
    # Geen oude vaste «tegen de sleutel»-plaatsing.
    assert sig_left > left + CLEF_INSET + 20.0


def test_o17_key_sig_to_first_note_gap_does_not_stretch() -> None:
    """O17: spleet voortekening→eerste noot blijft vast bij O4-uitrekken."""
    from vsa.eigen_svg import (
        _column_left_hang,
        _measure_end,
        _measure_left_clear,
        _measure_visible_accidentals,
        _repack_measure_columns,
        _render_system,
        _systems,
        DEFAULT_SYSTEM_WIDTH,
        DEFAULT_VSA_WIDTH,
        soprano_vsa_plan,
    )

    assert HEMELUM.is_file()
    doc = _doc(HEMELUM)
    measure = doc["measures"][0]
    voices, x_at, origin, end_x = _measure_end(
        measure, 120.0, fifths=-1, pin_system_left=True
    )
    lyrics = list(measure.get("lyrics") or [])
    visible = _measure_visible_accidentals(voices, fifths=-1)
    pin = _measure_left_clear(voices, lyrics, x_at, origin, visible=visible)
    # Kunstmatig brede maat (alsof O4/cue surplus): linker zijpad mag niet groeien.
    wide_bar = end_x + 280.0
    stretched, _w = _repack_measure_columns(
        x_at,
        origin=origin,
        right_bar=wide_bar,
        voices=voices,
        lyrics=lyrics,
        visible=visible,
        allow_widen=False,
        fixed_left_clear=pin,
    )
    left_after = _measure_left_clear(voices, lyrics, stretched, origin, visible=visible)
    assert abs(left_after - pin) <= 0.75, (pin, left_after)
    # Eerste noot-inkt schuift niet mee naar rechts met de surplusbreedte.
    starts = sorted(x_at.keys())
    L0 = _column_left_hang(voices, lyrics, starts[0], visible=visible)
    assert abs((stretched[starts[0]] - L0) - (x_at[starts[0]] - L0)) <= 0.75

    def _sig_to_first_cx(body: str) -> float:
        ks = re.search(
            r'class="key-signature"[^>]*transform="translate\(([0-9.]+)',
            body,
        )
        note = re.search(
            r'<g class="note[^"]*"[^>]*data-voice="S"[^>]*data-cx="([0-9.]+)"',
            body,
        )
        assert ks and note
        return float(note.group(1)) - (
            float(ks.group(1)) + _glyph_width("accidentalFlat")
        )

    groups = _systems(
        list(doc["measures"]),
        system_width=DEFAULT_SYSTEM_WIDTH,
        show_music=True,
        fifths=-1,
    )
    marks, underlines = soprano_vsa_plan(doc)
    nat_end, _h, body_nat, _it, _ib = _render_system(
        doc,
        indexed=groups[0],
        view="notes",
        vsa_marks=marks,
        vsa_underlines=underlines,
        target_width=None,
        vsa_width=DEFAULT_VSA_WIDTH,
    )
    _e2, _h2, body_wide, _it2, _ib2 = _render_system(
        doc,
        indexed=groups[0],
        view="notes",
        vsa_marks=marks,
        vsa_underlines=underlines,
        target_width=nat_end + 220.0,
        vsa_width=DEFAULT_VSA_WIDTH,
    )
    gap_nat = _sig_to_first_cx(body_nat)
    gap_wide = _sig_to_first_cx(body_wide)
    assert abs(gap_wide - gap_nat) <= 1.0, (gap_nat, gap_wide)


def test_o4_systems_share_page_width() -> None:
    """O4/S7/L5: alle systemen dezelfde regelbreedte, ook de laatste."""
    svg = render_score_ir_svg(_doc(LITANIE), view="notes", system_width=None)
    parts = re.split(r'<g class="system"', svg)[1:]
    assert len(parts) == 3
    widths = []
    for part in parts:
        xs = [float(x) for x in re.findall(r'class="staff"[^>]*x2="([0-9.]+)"', part)]
        assert xs
        widths.append(max(xs))
    assert abs(widths[0] - widths[1]) <= 1.0
    assert abs(widths[2] - widths[0]) <= 1.0


def test_s7_staff_line_width_and_last_system_fill() -> None:
    """S7: balklijn 0,11 sp; laatste systeem even breed als de rest."""
    from vsa.eigen_svg import STAFF_LINE_WIDTH_SP

    svg = render_score_ir_svg(_doc(COMMUNIEVERS), view="notes")
    strokes = {
        float(w) for w in re.findall(r'class="staff"[^>]*stroke-width="([0-9.]+)"', svg)
    }
    assert strokes == {round(STAFF_LINE_WIDTH_SP * SP, 2)}
    parts = re.split(r'<g class="system"', svg)[1:]
    assert len(parts) >= 2
    widths = [
        max(float(x) for x in re.findall(r'class="staff"[^>]*x2="([0-9.]+)"', part))
        for part in parts
    ]
    assert abs(widths[-1] - widths[0]) <= 1.0


def test_packing_avoids_lonely_inflated_measure() -> None:
    """Indeling: natuurlijke packing; geen O6/O10-feedback die één maat opblaast."""
    from vsa.eigen_svg import DEFAULT_SYSTEM_WIDTH, _measure_end, _systems

    doc = _doc(COMMUNIEVERS)
    m0 = doc["measures"][0]
    _v, _x, _o, end = _measure_end(m0, 0.0, fifths=-1)
    # Communievers maat 1 past onder system_width (geen O6-feedback-explosie).
    assert end < 700.0
    groups = _systems(
        list(doc["measures"]),
        system_width=DEFAULT_SYSTEM_WIDTH,
        show_music=True,
        fifths=-1,
    )
    # Meer maten per regel: eerste systeem heeft minstens twee maten.
    assert len(groups[0]) >= 2


def test_o16_pack_avoids_lonely_when_pairing_possible() -> None:
    """O16: liever 6+7 samen dan maat 7 alleen (greedy zou die alleen laten)."""
    from vsa.eigen_svg import _pack_segment_balanced

    # Hemelum-segment vóór @nieuw-systeem: natuurlijke breedtes + glue.
    # Capaciteit ≈ DEFAULT_SYSTEM_WIDTH − preamble; greedy: [1,2][3,4][5,6][7].
    spans = [651.0, 355.0, 679.0, 355.0, 510.0, 544.0, 510.0]
    capacity = 1080.0
    groups = _pack_segment_balanced(spans, capacity)
    sizes = [len(g) for g in groups]
    assert 1 in sizes  # maat 3 (679) past niet naast een buur zonder lonely
    assert sizes.count(1) == 1
    # Laatste twee maten samen (geen uitgerekte eenzame maat 7).
    assert groups[-1] == [5, 6]


def test_o7_cue_baseline_on_sixth_staff_line() -> None:
    """O7: onderste @tekst-regel op denkbeeldige 6e balklijn."""
    svg = render_score_ir_svg(_doc(LITANIE), view="notes", system_width=None)
    # Eerste systeem: treble_bottom uit staff y2 van bovenste lijn + 4*SP.
    m = re.search(
        r'<g class="system"[^>]*>(.*?)</g>\s*<g class="system"',
        svg,
        re.S,
    )
    assert m
    body = m.group(1)
    staff_ys = [
        float(y)
        for y in re.findall(
            r'class="staff" data-staff="treble"[^>]*y1="([0-9.]+)"',
            body,
        )
    ]
    assert len(staff_ys) >= 5
    # SVG: kleinere y = hoger; bovenste balklijn = min, treble_bottom = max.
    treble_bottom = max(staff_ys)
    expected = _cue_bottom_baseline(treble_bottom)
    # Onderste cue-regel van een meerregelige cue, of enige regel.
    cues = re.findall(r'class="cue"[^>]*y="([-0-9.]+)"[^>]*>([^<]+)', body)
    assert cues
    # Gezegend-cue heeft twee regels; laatste y is de onderste baseline.
    gez = [float(y) for y, t in cues if "Gezegend" in t or "eeuwen" in t]
    assert gez
    assert abs(max(gez) - expected) <= 0.6


def test_o6_notes_evenly_spaced_with_o3_bar_pad() -> None:
    """O6: gelijke nootafstand; zijpad links/rechts gelijk ≈ ½ gap (tot lyric-inkt)."""
    svg = render_score_ir_svg(_doc(LITANIE), view="notes", system_width=None)
    m = re.search(
        r'<g class="system"[^>]*>(.*?)</g>\s*<g class="system"',
        svg,
        re.S,
    )
    assert m
    body = m.group(1)
    bars = [float(x) for x in re.findall(r'class="barline"[^>]*x1="([0-9.]+)"', body)]
    assert len(bars) >= 2
    # Maat 2: Heer ont ferm U — lyric-x ≈ nootcentrum.
    xs = [
        float(x)
        for x, t in re.findall(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>([^<]+)', body)
        if t in {"Heer", "ont", "ferm", "U"}
    ]
    assert len(xs) >= 4
    heer, ont, ferm, u = xs[0], xs[1], xs[2], xs[3]
    gaps = [ont - heer, ferm - ont, u - ferm]
    assert max(gaps) - min(gaps) <= 12.0
    mean_g = sum(gaps) / len(gaps)
    left_bar = max(b for b in bars if b < heer)
    right_bar = min(b for b in bars if b > u)
    left_clear = (heer - _text_width("Heer") / 2.0) - left_bar
    right_clear = right_bar - (u + _text_width("U") / 2.0)
    assert left_clear >= MIN_BAR_CLEAR - 0.5
    assert right_clear >= MIN_BAR_CLEAR - 0.5
    assert abs(left_clear - right_clear) <= 4.0
    assert left_clear == pytest.approx(mean_g / 2.0, rel=0.35, abs=6.0)


def test_o3_barline_padding() -> None:
    """O3: lettergreep blijft uit de maatstreep; symmetrie van noten is O6."""
    svg = render_score_ir_svg(_doc(LITANIE), view="notes", system_width=None)
    m = re.search(
        r'<g class="system"[^>]*>(.*?)</g>\s*<g class="system"',
        svg,
        re.S,
    )
    assert m
    body = m.group(1)
    bars = [float(x) for x in re.findall(r'class="barline"[^>]*x1="([0-9.]+)"', body)]
    assert len(bars) >= 2
    heer = re.search(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>Heer</text>', body)
    u = re.search(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>U</text>', body)
    assert heer and u
    hx, ux = float(heer.group(1)), float(u.group(1))
    left_bar = max(b for b in bars if b < hx)
    right_bar = min(b for b in bars if b > ux)
    left_gap = (hx - _text_width("Heer") / 2.0) - left_bar
    right_gap = right_bar - (ux + _text_width("U") / 2.0)
    assert left_gap >= 2.0
    assert right_gap >= 2.0


def test_o6_hemelum_bar_side_half_note_gap_from_ink() -> None:
    """O6: Hemelum — wit maatstreep↔inkt links ≈ rechts ≈ ½ gemiddelde nootafstand."""
    from vsa.eigen_svg import (
        _bar_tail,
        _column_left_hang,
        _column_right_hang,
        _measure_end,
        _measure_visible_accidentals,
    )

    assert HEMELUM.is_file()
    doc = _doc(HEMELUM)
    checked = 0
    for mi in (0, 2, 8, 9, 11, 14):  # maten 1, 3, 9, 10, 12, 15
        measure = doc["measures"][mi]
        lyrics = list(measure.get("lyrics") or [])
        voices, x_at, origin, end_x = _measure_end(measure, 0.0, fifths=-1)
        starts = sorted(x_at.keys())
        if len(starts) < 2:
            continue
        visible = _measure_visible_accidentals(voices, fifths=-1)
        right_style = str((measure.get("bar") or {}).get("right") or "")
        right_bar = end_x - _bar_tail(right_style)
        L0 = _column_left_hang(voices, lyrics, starts[0], visible=visible)
        Rn = _column_right_hang(voices, lyrics, starts[-1])
        left_clear = (x_at[starts[0]] - L0) - origin
        right_clear = right_bar - (x_at[starts[-1]] + Rn)
        gaps = [x_at[starts[i + 1]] - x_at[starts[i]] for i in range(len(starts) - 1)]
        mean_g = sum(gaps) / len(gaps)
        assert left_clear >= MIN_BAR_CLEAR - 0.5, (mi + 1, left_clear)
        assert right_clear >= MIN_BAR_CLEAR - 0.5, (mi + 1, right_clear)
        assert abs(left_clear - right_clear) <= 5.0, (mi + 1, left_clear, right_clear)
        assert left_clear == pytest.approx(mean_g / 2.0, rel=0.30, abs=5.0), (
            mi + 1,
            left_clear,
            mean_g / 2.0,
        )
        checked += 1
    assert checked >= 4


def test_o2_notes_fill_cue_width() -> None:
    """O2: korte inhoud onder lange @tekst vult de maatbreedte, blijft niet links."""
    svg = render_score_ir_svg(_doc(LITANIE), view="notes", system_width=None)
    m = re.search(
        r'<g class="system"[^>]*>(.*?)</g>\s*<g class="system"',
        svg,
        re.S,
    )
    assert m
    body = m.group(1)
    a = re.search(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>A</text>', body)
    men = re.search(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>men</text>', body)
    cue = re.search(
        r'class="cue" x="([0-9.]+)"[^>]*>P: Gezegend',
        body,
    )
    assert a and men and cue
    ax, menx, cue_x = float(a.group(1)), float(men.group(1)), float(cue.group(1))
    cue_w = _text_width(
        "P: Gezegend", CUE_PT
    )  # eerste regel; maat is breder door langere regel
    # A–men-span vult een groot deel van de cue-breedte (niet links opeengepakt).
    span = menx - ax
    assert span > 80.0
    assert menx - cue_x > cue_w * 0.35


def test_syllables_keep_a_small_gap() -> None:
    # Tweede «Heer ont ferm» (maat zonder lange cue) behoudt natuurlijke gaten.
    svg = render_score_ir_svg(_doc(LITANIE), view="notes", system_width=None)
    centers = [
        (float(x), text)
        for x, text in re.findall(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>([^<]+)', svg)
    ]
    heers = [x for x, text in centers if text == "Heer"]
    onts = [x for x, text in centers if text == "ont"]
    ferms = [x for x, text in centers if text == "ferm"]
    assert len(heers) >= 2 and len(onts) >= 2 and len(ferms) >= 2
    gap_ont = onts[1] - heers[1]
    gap_ferm = ferms[1] - onts[1]
    assert 40.0 <= gap_ont <= 130.0
    assert 40.0 <= gap_ferm <= 130.0


def test_system_starts_with_bracket_barline_and_measure_number() -> None:
    """S18/S10: Leland-haak, beginmaatstreep 0.18sp, maatnummer (Edwin-cijfers) op x=0."""
    from vsa import eigen_svg as es

    svg = render_score_ir_svg(_doc(COMMUNIEVERS), view="notes")
    sp = es.SP
    left = 36.0
    y_top = es.TREBLE_TOP_PAD * (sp / 12.0) - 4 * sp

    # Verticale balk: x in [-0.90sp, -0.45sp] t.o.v. beginmaatstreep.
    br = re.search(
        r'class="bracket" x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)"',
        svg,
    )
    assert br
    assert abs(float(br.group(1)) - (left + es.BRACKET_X0_SP * sp)) < 0.05
    assert abs(float(br.group(3)) - (es.BRACKET_X1_SP - es.BRACKET_X0_SP) * sp) < 0.05

    # Leland-glyphs (niet zelf getekend boogje).
    top = re.search(
        r'class="bracket-hook bracket-top"[^>]*d="([^"]+)"[^>]*transform="translate\(([-\d.]+),([-\d.]+)\) scale\(([-\d.]+),([-\d.]+)\)"',
        svg,
    )
    assert top and top.group(1) == es.LELAND_BRACKET_TOP
    k = es.BRACKET_GLYPH_SCALE_PER_SP * sp
    assert abs(float(top.group(2)) - (left + es.BRACKET_X0_SP * sp)) < 0.05
    assert abs(float(top.group(4)) - k) < 1e-5
    assert abs(float(top.group(5)) + k) < 1e-5  # scale(k, -k)

    # Krulbreedte/hoogte in sp (font bbox).
    assert abs(491 * es.BRACKET_GLYPH_SCALE_PER_SP - 1.964) < 0.01
    assert abs(279 * es.BRACKET_GLYPH_SCALE_PER_SP - 1.116) < 0.01

    # Beginmaatstreep: rect 0.18sp vanaf x=left.
    bar = re.search(
        r'class="barline" data-style="system-start" x="([-\d.]+)" y="([-\d.]+)" '
        r'width="([-\d.]+)" height="([-\d.]+)"',
        svg,
    )
    assert bar
    assert abs(float(bar.group(1)) - left) < 0.05
    assert abs(float(bar.group(3)) - es.SYSTEM_BAR_WIDTH_SP * sp) < 0.05

    m = re.search(
        r'class="measure-number"[^>]*\bx="([-\d.]+)"[^>]*\by="([-\d.]+)"',
        svg,
    )
    assert m and 'data-number="1"' in svg
    nx, ny = float(m.group(1)), float(m.group(2))
    assert abs(nx - left) < 0.05
    assert abs(ny - (y_top - es.MEASURE_NUMBER_BASELINE_SP * sp)) < 0.15
    assert "font-family=\"'VSA Maatcijfers', 'Edwin', serif\"" in svg
    assert 'font-style="italic"' in svg
    assert es.CLEF_INSET >= 8.0
    # Cijfers embedded (geen stille fallback), niet het hele lettertype Edwin.
    face = re.search(
        r"font-family:'VSA Maatcijfers';[^}]*base64,([A-Za-z0-9+/=]+)\)", svg
    )
    assert face
    assert len(face.group(1)) < 10_000


def test_communievers_notes_stay_inside_barlines() -> None:
    """O3 na O4/O10: laatste noot vóór een maatstreep steekt niet door die streep."""
    from vsa.eigen_svg import NOTE_HALF

    svg = render_score_ir_svg(_doc(COMMUNIEVERS), view="notes")
    parts = re.split(r'<g class="system"', svg)[1:]
    assert len(parts) >= 2
    for part in parts[:3]:
        bars = [
            float(x) for x in re.findall(r'class="barline"[^>]*x1="([0-9.]+)"', part)
        ]
        heads = sorted(
            float(x)
            for x in re.findall(
                r'class="notehead"[^>]*transform="translate\(([-\d.]+)',
                part,
            )
        )
        assert bars and heads
        for bar_x in bars[1:]:
            before = [h for h in heads if h < bar_x]
            assert before
            assert max(before) + NOTE_HALF <= bar_x + 0.75


def test_o3_o12_every_note_inside_own_measure_with_o6_pad() -> None:
    """O3/O12: elke noot (ook zonder lyric) blijft in haar maat met O6-wit.

    Hemelum maat 1 tenor data-index 7 (overgebonden kwart) mag niet op/na de
    maatstreep staan — geldt voor alle stemmen en alle maten.
    """
    from vsa.eigen_svg import DEFAULT_SYSTEM_WIDTH, NOTE_HALF

    assert HEMELUM.is_file()
    svg = render_score_ir_svg(
        _doc(HEMELUM),
        view="vsa-notes",
        system_width=DEFAULT_SYSTEM_WIDTH,
    )
    checked = 0
    for part in re.split(r'<g class="system"', svg)[1:]:
        bars = sorted(
            {
                float(x)
                for x in re.findall(r'class="barline[^"]*"[^>]*\bx1="([0-9.]+)"', part)
            }
            | {
                float(x)
                for x in re.findall(r'class="barline[^"]*"[^>]*\bx="([0-9.]+)"', part)
            }
        )
        assert len(bars) >= 2
        # Maatnummers in dit systeem → opeenvolgende streep-intervallen.
        measure_nos = sorted(
            {
                int(n)
                for n in re.findall(r'class="note[^"]*"[^>]*data-measure="(\d+)"', part)
            }
        )
        assert measure_nos
        assert len(bars) >= len(measure_nos) + 1
        bounds = {mi: (bars[i], bars[i + 1]) for i, mi in enumerate(measure_nos)}
        for m in re.finditer(
            r'class="note voice-([SATB])[^"]*"[^>]*data-index="(\d+)"'
            r'[^>]*data-measure="(\d+)"[^>]*data-cx="([0-9.]+)"',
            part,
        ):
            voice, idx, mi, cx = (
                m.group(1),
                int(m.group(2)),
                int(m.group(3)),
                float(m.group(4)),
            )
            left, right = bounds[mi]
            left_clear = (cx - NOTE_HALF) - left
            right_clear = right - (cx + NOTE_HALF)
            assert left_clear >= MIN_BAR_CLEAR - 0.5, (
                f"systeem maat {mi} {voice}#{idx}: links {left_clear:.1f} "
                f"(cx={cx}, streep={left})"
            )
            assert right_clear >= MIN_BAR_CLEAR - 0.5, (
                f"systeem maat {mi} {voice}#{idx}: rechts {right_clear:.1f} "
                f"(cx={cx}, streep={right})"
            )
            checked += 1
    assert checked >= 40
    # Specifieke regressie: overgebonden tenor-kwart in maat 1.
    t7 = re.search(
        r'class="note voice-T[^"]*"[^>]*data-index="7"'
        r'[^>]*data-measure="1"[^>]*data-cx="([0-9.]+)"',
        svg,
    )
    assert t7
    body = re.split(r'<g class="system"', svg)[1]
    bar1 = min(
        float(x) for x in re.findall(r'class="barline[^"]*"[^>]*x1="([0-9.]+)"', body)
    )
    assert float(t7.group(1)) + NOTE_HALF <= bar1 - MIN_BAR_CLEAR + 0.5


def test_communievers_has_barline_after_looft_de_heer() -> None:
    """Bron: `|` tussen «Looft de Heer…» en «in de Hemelen» → aparte maten + streep."""
    doc = _doc(COMMUNIEVERS)
    first = " ".join(
        (s.get("text") or "")
        for lyr in (doc["measures"][0].get("lyrics") or [])
        for s in (lyr.get("syllables") or [])
    )
    second = " ".join(
        (s.get("text") or "")
        for lyr in (doc["measures"][1].get("lyrics") or [])
        for s in (lyr.get("syllables") or [])
    )
    assert first.strip() == "Looft de Heer"
    assert "in" in second and "me" in second
    svg = render_score_ir_svg(doc, view="notes", system_width=None)
    # Twee maten op eerste MVSA-regel → maatstrepen tussen frasen.
    assert svg.count('class="barline"') >= 4


def test_communievers_breaks_into_readable_systems() -> None:
    """O8: default regelbreedte breekt het communievers in meerdere systemen (leesbaar)."""
    from vsa.eigen_svg import DEFAULT_SYSTEM_WIDTH, _fifths, _systems

    doc = _doc(COMMUNIEVERS)
    svg_default = render_score_ir_svg(doc, view="notes")
    svg_wide = render_score_ir_svg(doc, view="notes", system_width=None)
    assert svg_default.count('class="system"') >= 4
    assert svg_default.count('class="system"') > svg_wide.count('class="system"')
    box = re.search(r'viewBox="0 0 ([0-9.]+)', svg_default)
    wide_box = re.search(r'viewBox="0 0 ([0-9.]+)', svg_wide)
    assert box and wide_box
    # Geen ellenlange enkelvoudige regel: breedte blijft ver onder system_width=None.
    assert float(box.group(1)) < float(wide_box.group(1)) * 0.5
    # Meerdere korte alleluja-maten mogen samen op één getekend systeem.
    groups = _systems(
        doc["measures"],
        system_width=DEFAULT_SYSTEM_WIDTH,
        show_music=True,
        fifths=_fifths(doc),
    )
    assert any(len(g) >= 2 for g in groups)


def test_accidental_inheritance_suppresses_repeat_and_adds_natural() -> None:
    """Maat-lokaal: tweede kruis weg; terug naar toonsoort → herstelteken."""
    from vsa.eigen_svg import _measure_visible_accidentals, _voice_map

    doc = _doc(COMMUNIEVERS)
    # Tweede «looft Hem…» met F#: A[0] sharp, A[1] herhaald → weg, later F → natural.
    vis = _measure_visible_accidentals(_voice_map(doc["measures"][5]), fifths=-1)
    assert vis.get(("A", 0)) == "accidentalSharp"
    assert vis.get(("A", 1)) is None
    assert vis.get(("A", 3)) == "accidentalNatural"
    # «Looft de Heer» (#maat 3): T B-natuurlijk t.o.v. Bb in de voortekening.
    vis2 = _measure_visible_accidentals(_voice_map(doc["measures"][2]), fifths=-1)
    assert vis2.get(("T", 4)) == "accidentalNatural"


def test_o10_lyric_glyphs_do_not_overlap_after_o6() -> None:
    """O10: na O6 blijven glyph-randen van opeenvolgende lettergrepen vrij (LYRIC_GAP)."""
    svg = render_score_ir_svg(_doc(COMMUNIEVERS), view="notes")
    centers = [
        (float(x), text)
        for x, text in re.findall(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>([^<]+)', svg)
    ]
    # Eerste maat: Looft de Heer — eerder aan elkaar geplakt door O6.
    words = ["Looft", "de", "Heer"]
    xs = []
    for want in words:
        hit = next((x for x, t in centers if t == want), None)
        assert hit is not None, want
        xs.append(hit)
    for left_x, left_t, right_x, right_t in zip(xs, words, xs[1:], words[1:]):
        gap = (right_x - _text_width(right_t) / 2.0) - (
            left_x + _text_width(left_t) / 2.0
        )
        assert gap + 1e-6 >= LYRIC_GAP * 0.85, (left_t, right_t, gap)


def test_o15_default_vsa_width_is_one_and_half_noteheads() -> None:
    """O15: default EHM/ELM-breedte = 1,5× zwarte nootkop (geen magisch getal)."""
    assert DEFAULT_VSA_WIDTH == pytest.approx(1.5 * _glyph_width("noteheadBlack"))


def test_o15_default_vsa_width_measured_on_ehm_and_elm() -> None:
    """O15: gemeten EHM-x-span ≈ 1,5× kop; gestapelde `__` houdt stack-gap."""
    from vsa.svg_glyphs import SVGGlyphRenderer

    head = _glyph_width("noteheadBlack")
    expect = 1.5 * head
    assert DEFAULT_VSA_WIDTH == pytest.approx(expect)

    doc = _doc(TOON2)
    svg = render_score_ir_svg(doc, view="vsa-notes", system_width=None)

    def _spans(block_class: str) -> list[float]:
        spans: list[float] = []
        for block in re.findall(rf'class="{block_class}"[^>]*>(.*?)</g>', svg, re.S):
            for x1, x2 in re.findall(r'x1="([0-9.]+)"[^>]*x2="([0-9.]+)"', block):
                spans.append(abs(float(x2) - float(x1)))
        return spans

    ehm = _spans("vsa-mark")
    assert ehm, "verwacht minstens één EHM"
    assert max(ehm) == pytest.approx(expect, abs=0.6)
    # ELM-breedte: O13 (variabel); kale glyph-pad blijft vaste breedte + stack-gap.
    unit = max(6.0, LYRIC_PT * 0.40)
    g = SVGGlyphRenderer(
        unit=unit,
        upper_width_factor=1.0,
        lower_width_factor=1.0,
        glyph_width_cap=DEFAULT_VSA_WIDTH,
        lower_stack_gap_factor=0.62,
    )
    short = g.render_length_modifier(["_"], 0.0, 100.0, DEFAULT_VSA_WIDTH)
    long = g.render_length_modifier(["__"], 0.0, 100.0, DEFAULT_VSA_WIDTH)

    def _line_span(parts: list[str]) -> list[tuple[float, float]]:
        out: list[tuple[float, float]] = []
        for p in parts:
            m = re.search(r'x1="([0-9.]+)"[^>]*y1="([0-9.]+)"[^>]*x2="([0-9.]+)"', p)
            if m:
                out.append(
                    (abs(float(m.group(3)) - float(m.group(1))), float(m.group(2)))
                )
        return out

    short_rows, long_rows = _line_span(short), _line_span(long)
    assert len(short_rows) == 1 and len(long_rows) == 2
    assert short_rows[0][0] == pytest.approx(long_rows[0][0])
    assert short_rows[0][0] == pytest.approx(expect, abs=0.05)
    assert long_rows[1][1] - long_rows[0][1] == pytest.approx(
        g.lower_stack_gap, abs=0.05
    )


def test_k2_music_glyphs_are_leland() -> None:
    """K2: alle muziekglyphs in GLYPHS komen uit Leland (geen Bravura-rest)."""
    from vsa.bravura_glyphs import GLYPHS

    required = {
        "noteheadBlack",
        "noteheadHalf",
        "noteheadWhole",
        "noteheadDoubleWhole",
        "gClef",
        "fClef",
        "accidentalFlat",
        "accidentalNatural",
        "accidentalSharp",
        "augmentationDot",
        "repeatDot",
        "flag8thUp",
        "flag8thDown",
        "flag16thUp",
        "flag16thDown",
    }
    assert required <= set(GLYPHS)
    assert "brace" not in GLYPHS
    assert "repeatDots" not in GLYPHS  # twee losse Leland-dots
    # Leland zwarte kop is breder dan de oude Bravura-kop (295).
    _d, x0, _y0, x1, _y1 = GLYPHS["noteheadBlack"]
    assert x0 == 0.0 and x1 >= 320.0
    svg = render_score_ir_svg(_doc(LITANIE), view="notes", system_width=None)
    assert 'class="repeat-dots"' in svg
    assert svg.count('class="repeat-dots"') >= 4  # minstens twee staven × twee dots


def test_vsa_marks_default_to_soprano_without_meta_melodie() -> None:
    """§4.2: zonder meta.melodie blijven EHM/ELM op S."""
    svg = render_score_ir_svg(_doc(ALLELUIA), view="vsa-notes", system_width=None)
    assert re.search(r'class="vsa-mark" data-voice="S"', svg)
    assert not re.search(r'class="vsa-mark" data-voice="A"', svg)


def test_vsa_marks_follow_meta_melodie_alt() -> None:
    """§4.2 / stap 4: meta.melodie=A → EHM/ELM op de alt, niet op S."""
    text = """\
@do F4
@mode major
@melodie A
@sectie x
L: Heer_&_ ||
S: do&re ||
A: mi&sol ||
T: do&re ||
B: do&re ||
"""
    doc = export_mvsa_to_score_ir(text, title="melodie-a")
    assert doc["meta"].get("melodie") == "A"
    svg = render_score_ir_svg(doc, view="vsa-notes", system_width=None)
    assert re.search(r'class="vsa-mark" data-voice="A"', svg)
    assert re.search(r'class="vsa-underline" data-voice="A"', svg)
    assert not re.search(r'class="vsa-mark" data-voice="S"', svg)
    # Ruimte tussen balken groeit mee (lyric dichter bij midden dan bij notes-only).
    notes = render_score_ir_svg(doc, view="notes", system_width=None)

    def _lyric_y(s: str) -> float:
        m = re.search(r'class="lyric"[^>]*y="([-0-9.]+)"', s)
        assert m
        return float(m.group(1))

    assert _lyric_y(svg) >= _lyric_y(notes) - 0.1


def test_toon2_bass_same_pitch_uses_tie_not_slur() -> None:
    """S13: B «lu» is same-pitch hold → tie tussen de twee helen; geen slur daar."""
    from vsa.eigen_svg import TIE_HEAD_OFF_SP

    svg = render_score_ir_svg(_doc(TOON2), view="notes", system_width=None)
    m = re.search(
        r'class="tie" data-voice="B" data-from="14" data-to="15"[^>]*d="([^"]+)"',
        svg,
    )
    assert m
    # Gevulde kom: buitenste stuurpunt lager dan begin/eind.
    nums = [float(x) for x in re.findall(r"[-0-9.]+", m.group(1))]
    # M x1 y1 C c1x c1y c2x c2y x2 y2 C ...
    assert len(nums) >= 8
    y1, outer_cy, y2 = nums[1], nums[3], nums[7]
    assert outer_cy > y1 and outer_cy > y2
    assert m.group(1).rstrip().endswith("Z")
    # Tie dicht bij de kop (niet op stokpunt).
    note_cy = re.search(
        r'data-voice="B"[^>]*data-index="14"[^>]*data-cy="([0-9.]+)"',
        svg,
    )
    assert note_cy
    assert abs(y1 - float(note_cy.group(1))) <= TIE_HEAD_OFF_SP * SP + 0.05
    assert not re.search(
        r'class="melisma-slur" data-voice="B"[^>]*data-from="14"',
        svg,
    )
    assert 'class="melisma-slur" data-voice="S"' in svg


def test_s13_filled_bow_thickness_and_tie_slur_separation() -> None:
    """S13/O23/O25: middendikte; tie dichter bij de kop dan de melismaboog."""
    from vsa.eigen_svg import (
        BOW_MID_THICK_SP,
        SLUR_HEAD_OFF_SP,
        TIE_HEAD_OFF_SP,
        _filled_bow,
    )

    path, _top, _bottom = _filled_bow(0.0, 100.0, 100.0, 100.0, up=True)
    nums = [float(x) for x in re.findall(r"[-0-9.]+", path)]
    outer_cy, inner_cy = nums[3], nums[11]
    # Kubisch, vlakke koorde: op t=0.5 is de dikte 0,75 * verschil van de stuurpunten.
    assert 0.75 * abs(outer_cy - inner_cy) == pytest.approx(
        BOW_MID_THICK_SP * SP, abs=0.05
    )
    assert path.rstrip().endswith("Z")
    assert TIE_HEAD_OFF_SP < SLUR_HEAD_OFF_SP
    svg = render_score_ir_svg(_doc(COMMUNIEVERS), view="notes")
    assert re.search(r'class="melisma-slur"[^>]*fill="#000"', svg)
    assert re.search(r'class="tie"[^>]*fill="#000"', svg)


def test_s13_slur_clears_intermediate_stem_tips() -> None:
    """S13: melismaboog tilt tot de binnenrand tussenstokken vrijlaat."""
    from vsa.eigen_svg import SLUR_OBSTACLE_CLEAR_SP, _filled_bow

    tip_y = 70.0
    path, _top, _bottom = _filled_bow(
        0.0,
        100.0,
        200.0,
        100.0,
        up=True,
        obstacles=[(100.0, tip_y)],
    )
    nums = [float(x) for x in re.findall(r"[-0-9.]+", path)]
    y_inner = 100.0 + 0.75 * (nums[11] - 100.0)
    assert y_inner <= tip_y - SLUR_OBSTACLE_CLEAR_SP * SP + 0.05
    path0, _, _ = _filled_bow(0.0, 100.0, 200.0, 100.0, up=True)
    nums0 = [float(x) for x in re.findall(r"[-0-9.]+", path0)]
    assert nums[3] <= nums0[3]  # up: kleiner y = hoger


def test_slur_bij_gebalkte_noot_eindigt_buiten_de_balk() -> None:
    """Een boog door/op de balk tussen twee achtsten is onleesbaar: buiten de balk eindigen."""
    from vsa.eigen_svg import (
        BEAM_WIDTH,
        SLUR_BEAM_CLEAR_SP,
        SLUR_STEM_SIDE_SP,
        _slur_anchor,
        _slur_obstacles,
    )

    centers = {("S", 0): (100.0, 200.0), ("S", 1): (180.0, 188.0)}
    tips = {("S", 0): (108.0, 164.0), ("S", 1): (188.0, 152.0)}
    balk = frozenset({("S", 0), ("S", 1)})
    beyond = BEAM_WIDTH / 2 + SLUR_BEAM_CLEAR_SP * SP
    a = _slur_anchor("S", 0, centers, tips, up=True, start=True, beamed=balk)
    b = _slur_anchor("S", 1, centers, tips, up=True, start=False, beamed=balk)
    assert a == pytest.approx((108.0 + SLUR_STEM_SIDE_SP * SP, 164.0 - beyond))
    assert b == pytest.approx((188.0 - SLUR_STEM_SIDE_SP * SP, 152.0 - beyond))
    # Stokken naar beneden: onder de balk.
    omlaag = _slur_anchor("A", 0, {("A", 0): (100.0, 200.0)}, {("A", 0): (92.0, 236.0)},
                          up=False, start=True, beamed=frozenset({("A", 0)}))
    assert omlaag is not None and omlaag[1] == pytest.approx(236.0 + beyond)
    # Obstakel = buitenrand van de balk.
    obst = _slur_obstacles("S", [0, 1], centers, tips, up=True, beamed=balk)
    assert obst[0][1] == pytest.approx(164.0 - BEAM_WIDTH / 2)


def test_o18_slur_just_inside_stem_end_or_beyond_head() -> None:
    """O18: slur net binnen het stokuiteinde en ernaast; zonder stok buiten de kop."""
    from vsa.eigen_svg import (
        BEAM_WIDTH,
        SLUR_BEAM_CLEAR_SP,
        SLUR_HEAD_OFF_SP,
        SLUR_STEM_SIDE_SP,
        SLUR_TIP_INSET_SP,
        _slur_anchor,
    )

    centers = {("S", 0): (100.0, 200.0), ("S", 1): (180.0, 188.0)}
    tips = {("S", 0): (108.0, 164.0), ("S", 1): (188.0, 152.0)}
    a = _slur_anchor("S", 0, centers, tips, up=True, start=True)
    b = _slur_anchor("S", 1, centers, tips, up=True, start=False)
    assert a is not None and b is not None
    assert a == pytest.approx(
        (108.0 + SLUR_STEM_SIDE_SP * SP, 164.0 + SLUR_TIP_INSET_SP * SP)
    )
    assert b == pytest.approx(
        (188.0 - SLUR_STEM_SIDE_SP * SP, 152.0 + SLUR_TIP_INSET_SP * SP)
    )

    head = _slur_anchor("S", 0, centers, {}, up=True, start=True)
    assert head == pytest.approx((100.0, 200.0 - SLUR_HEAD_OFF_SP * SP))

    # SVG: slur-einden liggen bij S-stokuiteinden (zestienden-melisma).
    text = """\
@do F4
@mode major
@sectie x
L: c..&..&..&.. ||
S: sol&la&si&do ||
A: sol&la&si&do ||
T: sol&la&si&do ||
B: sol&la&si&do ||
"""
    svg = render_score_ir_svg(
        export_mvsa_to_score_ir(text, title="o18-slur"),
        view="notes",
        system_width=None,
    )
    slur = re.search(
        r'class="melisma-slur" data-voice="S"[^>]*'
        r'd="M(-?[0-9.]+),(-?[0-9.]+) C[^ ]+ [^ ]+ (-?[0-9.]+),(-?[0-9.]+) C',
        svg,
    )
    assert slur
    x1, y1, x2, y2 = (float(slur.group(i)) for i in range(1, 5))
    by_idx = {
        int(i): (float(x), float(y1_), float(y2_))
        for i, x, y1_, y2_ in re.findall(
            r'class="stem stem-up voice-S"[^>]*data-index="(\d+)"[^>]*'
            r'x1="(-?[0-9.]+)"[^>]*y1="(-?[0-9.]+)"[^>]*y2="(-?[0-9.]+)"',
            svg,
        )
    }
    assert 0 in by_idx and 3 in by_idx
    first, last = by_idx[0], by_idx[3]
    assert x1 == pytest.approx(first[0] + SLUR_STEM_SIDE_SP * SP, abs=1.0)
    assert x2 == pytest.approx(last[0] - SLUR_STEM_SIDE_SP * SP, abs=1.0)
    # Gebalkte noten (zestienden): de boog eindigt buiten de balk.
    buiten = BEAM_WIDTH / 2 + SLUR_BEAM_CLEAR_SP * SP
    assert y1 == pytest.approx(min(first[1:]) - buiten, abs=1.5)
    assert y2 == pytest.approx(min(last[1:]) - buiten, abs=1.5)


def test_alleluia_toon8_has_hyphens_lu_i_a() -> None:
    """L-regel: soft hyphens tussen lu–i–a (L3); muziekrenderer toont streepjes."""
    svg = render_score_ir_svg(_doc(ALLELUIA), view="notes", system_width=None)
    lyrics = {
        text: float(x)
        for x, text in re.findall(
            r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>([^<]+)',
            svg,
        )
    }
    assert {"lu", "i", "a"} <= set(lyrics)
    hyphens = [float(x) for x in re.findall(r'class="hyphen" x="([0-9.]+)"', svg)]
    between_lu_i = [h for h in hyphens if lyrics["lu"] < h < lyrics["i"]]
    between_i_a = [h for h in hyphens if lyrics["i"] < h < lyrics["a"]]
    assert between_lu_i
    assert between_i_a


def test_vsa_notes_omits_alt_and_tenor_slurs() -> None:
    """Bij VSA-met-noten: geen A/T-melismabogen; S mag wel."""
    notes = render_score_ir_svg(_doc(ALLELUIA), view="notes", system_width=None)
    both = render_score_ir_svg(_doc(ALLELUIA), view="vsa-notes", system_width=None)
    assert 'data-voice="A"' in notes and 'class="melisma-slur" data-voice="A"' in notes
    assert 'class="melisma-slur" data-voice="T"' in notes
    assert 'class="melisma-slur" data-voice="A"' not in both
    assert 'class="melisma-slur" data-voice="T"' not in both
    assert 'class="melisma-slur" data-voice="S"' in both
    assert "vsa-mark" in both


def test_stacked_elm_gap_is_wider_than_legacy() -> None:
    """Gestapelde lengtestrepen: meer ruimte dan de oude 0,40×unit."""
    from vsa.svg_glyphs import SVGGlyphRenderer

    g = SVGGlyphRenderer(unit=10.0)
    assert g.lower_stack_gap == pytest.approx(6.2)
    parts = g.render_length_modifier(["__"], 0.0, 100.0, 20.0)
    ys = sorted(
        float(re.search(r'y1="([0-9.]+)"', p).group(1)) for p in parts if "y1=" in p
    )
    assert len(ys) == 2
    assert ys[1] - ys[0] == pytest.approx(6.2)


def test_eigen_vsa_width_actually_changes_x_span() -> None:
    """Eigen muziekrenderer: grotere vsa_width → langere EHM op de x-as (geen unit-cap)."""
    from vsa.svg_glyphs import SVGGlyphRenderer

    narrow = SVGGlyphRenderer(unit=9.0, upper_width_factor=1.0, glyph_width_cap=20.0)
    wide = SVGGlyphRenderer(unit=9.0, upper_width_factor=1.0, glyph_width_cap=40.0)
    assert narrow._glyph_width(20.0, 1.0, 1.35) == pytest.approx(20.0)
    assert wide._glyph_width(40.0, 1.0, 1.35) == pytest.approx(40.0)
    # Zonder cap blijft de oude letterbreedte (~unit×1.35) — A≈D-bug.
    legacy = SVGGlyphRenderer(unit=9.0, upper_width_factor=1.0)
    assert legacy._glyph_width(40.0, 1.0, 1.35) == pytest.approx(9.0 * 1.35)

    doc = _doc(TOON2)
    a = render_score_ir_svg(doc, view="vsa-notes", system_width=None, vsa_width=20.0)
    d = render_score_ir_svg(doc, view="vsa-notes", system_width=None, vsa_width=40.0)

    def _mark_spans(svg: str) -> list[float]:
        spans: list[float] = []
        for block in re.findall(r'class="vsa-mark"[^>]*>(.*?)</g>', svg, re.S):
            for x1, x2 in re.findall(r'x1="([0-9.]+)"[^>]*x2="([0-9.]+)"', block):
                spans.append(abs(float(x2) - float(x1)))
        return spans

    sa, sd = _mark_spans(a), _mark_spans(d)
    assert sa and sd
    assert max(sd) > max(sa) * 1.5


def test_o9_accidental_keeps_gap_from_previous_note() -> None:
    """O9: kruis dicht op eigen kop, niet tegen de vorige noot."""
    text = """\
@do F4
@mode major
L: a b ||
S: fa so ||
A: fa so ||
T: fa so# ||
B: fa so ||
"""
    svg = render_score_ir_svg(
        export_mvsa_to_score_ir(text, title="acc"),
        view="notes",
        system_width=None,
    )
    notes = list(
        re.finditer(
            r'data-voice="T"[^>]*data-index="(\d+)"[^>]*data-cy="([0-9.]+)"[^>]*>'
            r"(.*?)"
            r"</g>",
            svg,
            re.S,
        )
    )
    assert len(notes) >= 2
    # Laatste T-noot heeft accidental; x van die nootgroep via notehead transform.
    last = notes[-1].group(0)
    assert "accidental" in last
    prev = notes[-2].group(0)
    prev_x = float(re.search(r"translate\(([0-9.]+)", prev).group(1))
    acc_x = float(
        re.search(r'class="accidental"[^>]*translate\(([0-9.\-]+)', last).group(1)
    )
    assert acc_x > prev_x + 10.0


def test_o1_hyphen_uses_glyph_edges_when_no_extender_mid_word() -> None:
    """O1+O19: mid-woord melisma → geen extender; hyphen midden tussen glyph-randen."""
    text = """\
@do F4
@mode major
@sectie x
L: He_&~&~&-lijk ||
S: do&re&mi     fa ||
A: do&re&mi     fa ||
T: do&re&mi     fa ||
B: do&re&mi     fa ||
"""
    svg = render_score_ir_svg(
        export_mvsa_to_score_ir(text, title="o1-mid-no-ext"),
        view="notes",
        system_width=None,
    )
    assert 'class="melisma-extend"' not in svg
    he = re.search(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>He</text>', svg)
    lijk = re.search(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>lijk</text>', svg)
    hx = re.search(r'class="hyphen" x="([0-9.]+)"', svg)
    assert he and lijk and hx
    left_right = float(he.group(1)) + _text_width("He") / 2.0
    right_left = float(lijk.group(1)) - _text_width("lijk") / 2.0
    expected = (left_right + right_left) / 2.0
    assert abs(float(hx.group(1)) - expected) <= 1.0


def test_o19_extender_only_after_word_final_syllable() -> None:
    """O19: binnen woord alleen koppelteken; verlengstreep alleen ná laatste greep."""
    mid = """\
@do F4
@mode major
@sectie x
L: He_&~&~&-lijk ||
S: do&re&mi     fa ||
A: do&re&mi     fa ||
T: do&re&mi     fa ||
B: do&re&mi     fa ||
"""
    end = """\
@do F4
@mode major
@sectie x
L: Al-le_&~&~& ||
S: do   re&mi&fa ||
A: do   re&mi&fa ||
T: do   re&mi&fa ||
B: do   re&mi&fa ||
"""
    svg_mid = render_score_ir_svg(
        export_mvsa_to_score_ir(mid, title="o19-mid"),
        view="notes",
        system_width=None,
    )
    svg_end = render_score_ir_svg(
        export_mvsa_to_score_ir(end, title="o19-end"),
        view="notes",
        system_width=None,
    )
    # Mid-woord melisma op «He»: hyphen naar «lijk», geen verlengstreep.
    assert svg_mid.count('class="hyphen"') >= 1
    assert svg_mid.count('class="melisma-extend"') == 0
    he = re.search(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>He</text>', svg_mid)
    lijk = re.search(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>lijk</text>', svg_mid)
    assert he and lijk
    hx = float(
        re.search(
            r'class="hyphen" x="([0-9.]+)"',
            svg_mid,
        ).group(1)
    )
    assert float(he.group(1)) < hx < float(lijk.group(1))

    # Woord-eind melisma op «le»: verlengstreep aanwezig.
    assert svg_end.count('class="melisma-extend"') >= 1
    le = re.search(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>le</text>', svg_end)
    assert le
    lex = float(le.group(1))
    ext = [
        (float(x1), float(x2))
        for x1, x2 in re.findall(
            r'class="melisma-extend"[^>]*x1="([0-9.]+)"[^>]*x2="([0-9.]+)"',
            svg_end,
        )
    ]
    assert any(x1 > lex for x1, _x2 in ext)


def test_o13_full_underscore_same_width_half_only_from_dot() -> None:
    """O13: `_` en `__` volle streep (zelfde breedte); half alleen uit `.`.

    Zie rendering.md §Rendering van ELMs: volle streep 1,25×–2,4× kop
    (zonder greep 1,5×); geen halve streep ≥ kortste volle.
    """
    full_a = _elm_x_width("_", "a")
    full_aa = _elm_x_width("__", "a")
    assert full_a == pytest.approx(ELM_LONG_MIN)
    assert full_aa == pytest.approx(full_a)
    wide = "Heiligheilig"
    full_wide = _elm_x_width("_", wide)
    assert full_wide == pytest.approx(min(ELM_LONG_MAX, _text_width(wide)))
    assert _elm_x_width("__", wide) == pytest.approx(full_wide)
    assert _elm_x_width("_", None) == pytest.approx(DEFAULT_VSA_WIDTH)
    assert _elm_x_width("__", None) == pytest.approx(DEFAULT_VSA_WIDTH)
    assert _elm_x_width("_", None, cramped=True) == pytest.approx(ELM_LONG_MIN)
    # `_.` heeft een volle streep → volle breedte; `-.` / `~.` alleen half.
    assert _elm_x_width("_.", "Heer") == pytest.approx(_elm_x_width("_", "Heer"))
    half_w = _elm_x_width("-.", "Heer")
    assert half_w == pytest.approx(_elm_x_width("_", "Heer") / 2.0)
    assert _elm_x_width("~.", "Heer") == pytest.approx(half_w)
    # Geen halve ≥ kortste volle (max half = 1,2× < 1,25× min vol).
    assert ELM_LONG_MAX / 2.0 < ELM_LONG_MIN
    assert half_w < ELM_LONG_MIN

    # Zelfde greepbreedte «Heer» → `_` en `__` moeten even breed schilderen.
    text = """\
@do F4
@mode major
@sectie x
L: Heer_ Heer__ Heer_. Heer-. ||
S: do    so     mi     fa ||
A: do    so     mi     fa ||
T: do    so     mi     fa ||
B: do    so     mi     fa ||
"""
    svg = render_score_ir_svg(
        export_mvsa_to_score_ir(text, title="o13-elm"),
        view="vsa-notes",
        system_width=None,
    )
    ehm_spans = [
        abs(float(x2) - float(x1))
        for block in re.findall(r'class="vsa-mark"[^>]*>(.*?)</g>', svg, re.S)
        for x1, x2 in re.findall(r'x1="([0-9.]+)"[^>]*x2="([0-9.]+)"', block)
    ]
    assert ehm_spans
    assert max(ehm_spans) == pytest.approx(DEFAULT_VSA_WIDTH, abs=0.6)

    by_elm: dict[str, list[float]] = {}
    for m in re.finditer(
        r'class="vsa-underline"[^>]*data-elm="([^"]+)"[^>]*>(.*?)</g>',
        svg,
        re.S,
    ):
        elm, body = m.group(1), m.group(2)
        spans = sorted(
            abs(float(x2) - float(x1))
            for x1, x2 in re.findall(r'x1="([0-9.]+)"[^>]*x2="([0-9.]+)"', body)
        )
        if spans:
            by_elm.setdefault(elm, []).extend(spans)
    assert "_" in by_elm and "__" in by_elm
    w_single = max(by_elm["_"])
    w_double = max(by_elm["__"])
    assert w_single == pytest.approx(w_double, abs=0.8)
    assert ELM_LONG_MIN - 0.6 <= w_single <= ELM_LONG_MAX + 0.6
    if "_." in by_elm:
        dotted = sorted(by_elm["_."])
        # Volle bovenstreep ≈ `_`; halve onderstreep ≈ helft.
        assert dotted[-1] == pytest.approx(w_single, abs=0.8)
        assert dotted[0] == pytest.approx(w_single / 2.0, abs=0.8)
        assert dotted[0] < ELM_LONG_MIN
    if "-." in by_elm:
        assert max(by_elm["-."]) == pytest.approx(w_single / 2.0, abs=0.8)
        assert max(by_elm["-."]) < ELM_LONG_MIN
    # Naburige strepen: zichtbaar wit (SIGN_GAP) tussen randen.
    boxes: list[tuple[float, float]] = []
    for m in re.finditer(
        r'class="vsa-underline"[^>]*data-elm="([^"]+)"[^>]*>(.*?)</g>',
        svg,
        re.S,
    ):
        xs = [
            (float(x1), float(x2))
            for x1, x2 in re.findall(r'x1="([0-9.]+)"[^>]*x2="([0-9.]+)"', m.group(2))
        ]
        if xs:
            boxes.append((min(a for a, _b in xs), max(b for _a, b in xs)))
    boxes.sort()
    for (_l0, r0), (l1, _r1) in zip(boxes, boxes[1:]):
        assert l1 - r0 + 1e-6 >= SIGN_GAP * 0.5


def test_o14_ehm_stack_gap_at_least_one_stroke_width() -> None:
    """O14: wit tussen gestapelde EHM (loodrecht) ≈ 1,5× streepdikte (telbaar)."""
    from vsa.svg_glyphs import SVGGlyphRenderer

    unit = max(6.0, LYRIC_PT * 0.40)
    marks = [(0, 0, "/5", "/////"), (0, 1, "\\5", "\\\\\\\\\\")]
    strip = _vsa_strip_layout(
        marks,
        [],
        unit=unit,
        vsa_width=DEFAULT_VSA_WIDTH,
        vsa_stroke_mul=1.9,
    )
    glyphs = SVGGlyphRenderer(
        unit=unit,
        upper_width_factor=1.0,
        lower_width_factor=1.0,
        upper_stroke_width_factor=0.14 * 1.9,
        lower_stroke_width_factor=0.19 * 1.9,
        upper_stack_gap_factor=strip.upper_stack_gap / unit,
        glyph_width_cap=DEFAULT_VSA_WIDTH,
    )
    slope = 2.0 * strip.half_height / DEFAULT_VSA_WIDTH
    clear = strip.upper_stack_gap / math.sqrt(1.0 + slope * slope) - strip.upper_stroke
    assert clear + 1e-6 >= 1.45 * strip.upper_stroke  # loodrecht wit, telbaar
    for glyph in ("/////", "\\\\\\\\\\"):
        parts = glyphs.render_height_modifier([glyph], 0.0, 200.0, DEFAULT_VSA_WIDTH)
        centers = sorted(
            {
                (float(m.group(1)) + float(m.group(2))) / 2.0
                for p in parts
                for m in [re.search(r'y1="([0-9.]+)"[^>]*y2="([0-9.]+)"', p)]
                if m
            },
            reverse=True,
        )
        assert len(centers) == 5
        for a, b in zip(centers, centers[1:]):
            assert (a - b) == pytest.approx(strip.upper_stack_gap, abs=0.05)


def test_o14_strip_height_equal_across_systems() -> None:
    """O14: EHM-strookhoogte stuk-breed — zelfde lyric-y in elk systeem."""
    big = """\
@do F4
@mode major
@oct S=0 A=-1 T=-1 B=-1
@sectie x
L: a b ||
S: do la ||
A: do do ||
T: do la ||
B: do la ||
@nieuw-systeem
L: c d ||
S: la ti ||
A: la ti ||
T: la ti ||
B: la ti ||
"""
    doc = export_mvsa_to_score_ir(big, title="o14-systems")
    svg = render_score_ir_svg(doc, view="vsa-notes", system_width=None)
    chunks = re.split(r'<g class="system" transform="translate\(0,[0-9.]+\)"[^>]*>', svg)[1:]
    assert len(chunks) >= 2
    lyric_ys = []
    for body in chunks:
        m = re.search(r'class="lyric"[^>]*y="([0-9.]+)"', body)
        assert m
        lyric_ys.append(float(m.group(1)))
    assert max(lyric_ys) - min(lyric_ys) <= 0.05


def test_o14_low_alto_stem_clears_max_ehm_stack() -> None:
    """O14: lage altstok raakt /5 niet; EHM blijft in vrije strook."""
    text = """\
@do F4
@mode major
@oct S=0 A=-1 T=-1 B=-1
@sectie x
L: a b ||
S: do la ||
A: do do ||
T: do la ||
B: do la ||
"""
    doc = export_mvsa_to_score_ir(text, title="o14-alto")
    from vsa.eigen_svg import soprano_vsa_plan

    marks, _u = soprano_vsa_plan(doc)
    glyphs = [g for *_r, g in marks]
    assert any(g == "/////" for g in glyphs)
    svg = render_score_ir_svg(doc, view="vsa-notes", system_width=None)
    alto_tips = [
        float(y2)
        for y2 in re.findall(
            r'class="stem stem-down voice-A"[^>]*y2="([0-9.]+)"',
            svg,
        )
    ]
    ehm_ys: list[float] = []
    for block in re.findall(r'class="vsa-mark"[^>]*>(.*?)</g>', svg, re.S):
        for y1, y2 in re.findall(r'y1="([0-9.]+)"[^>]*y2="([0-9.]+)"', block):
            ehm_ys.extend([float(y1), float(y2)])
    assert alto_tips and ehm_ys
    # Stok komt van boven (kleinere y) en moet vóór de EHM-strook stoppen.
    assert max(alto_tips) <= min(ehm_ys) - 1.0


def test_o14_ehm_elm_clear_of_lyric_bbox_including_stack5() -> None:
    """O14: hele EHM-stapel boven tekst-bbox; ELM eronder — ook bij /5 en \\5."""
    assert HEMELUM.is_file()
    docs = [
        _doc(HEMELUM),
        export_mvsa_to_score_ir(
            """\
@do F4
@mode major
@sectie x
L: Heilig_ Heilig__ ||
S: do       la ||
A: do       la ||
T: do       la ||
B: do       la ||
""",
            title="o14-bbox-stack",
        ),
    ]
    for doc in docs:
        svg = render_score_ir_svg(doc, view="vsa-notes", system_width=None)
        for body in re.split(
            r'<g class="system" transform="translate\(0,[0-9.]+\)"[^>]*>', svg
        )[1:]:
            lyric_ys = [
                float(y) for y in re.findall(r'class="lyric"[^>]*y="([0-9.]+)"', body)
            ]
            if not lyric_ys:
                continue
            lyric_y = lyric_ys[0]
            text_top = lyric_y - LYRIC_ASCENT
            text_bot = lyric_y + LYRIC_DESCENT
            ehm_ys: list[float] = []
            for block in re.findall(r'class="vsa-mark"[^>]*>(.*?)</g>', body, re.S):
                for y1, y2 in re.findall(r'y1="([0-9.]+)"[^>]*y2="([0-9.]+)"', block):
                    ehm_ys.extend([float(y1), float(y2)])
            elm_ys: list[float] = []
            for block in re.findall(
                r'class="vsa-underline"[^>]*>(.*?)</g>', body, re.S
            ):
                for y1, y2 in re.findall(r'y1="([0-9.]+)"[^>]*y2="([0-9.]+)"', block):
                    elm_ys.extend([float(y1), float(y2)])
            if ehm_ys:
                # Grotere y = lager op de pagina; EHM-onderkant < tekst-bovenkant.
                assert max(ehm_ys) <= text_top - 0.5, (
                    max(ehm_ys),
                    text_top,
                    lyric_y,
                )
            if elm_ys:
                assert min(elm_ys) >= text_bot + 0.5, (
                    min(elm_ys),
                    text_bot,
                    lyric_y,
                )


def test_o21_alt_tenor_stems_are_at_least_2_5sp() -> None:
    """O21: alt/tenor-stokken minimaal 2,5 SP; S/B behouden hun 2 SP-vloer."""
    from vsa.eigen_svg import ALT_TENOR_STEM_MIN

    assert HEMELUM.is_file()
    svg = render_score_ir_svg(_doc(HEMELUM), view="vsa-notes", system_width=None)
    # A (down): lengte = y2 - y1
    a_lengths = [
        float(y2) - float(y1)
        for y1, y2 in re.findall(
            r'class="stem stem-down voice-A"[^>]*y1="([-\d.]+)"[^>]*y2="([-\d.]+)"',
            svg,
        )
    ]
    # T (up): lengte = y1 - y2
    t_lengths = [
        float(y1) - float(y2)
        for y1, y2 in re.findall(
            r'class="stem stem-up voice-T"[^>]*y1="([-\d.]+)"[^>]*y2="([-\d.]+)"',
            svg,
        )
    ]
    assert a_lengths and t_lengths
    assert min(a_lengths) >= ALT_TENOR_STEM_MIN - 0.2, min(a_lengths)
    assert min(t_lengths) >= ALT_TENOR_STEM_MIN - 0.2, min(t_lengths)

    # S/B ongewijzigd: basisvloer 2 SP (8 px) blijft geldig.
    s_lengths = [
        float(y1) - float(y2)
        for y1, y2 in re.findall(
            r'class="stem stem-up voice-S"[^>]*y1="([-\d.]+)"[^>]*y2="([-\d.]+)"',
            svg,
        )
    ]
    b_lengths = [
        float(y2) - float(y1)
        for y1, y2 in re.findall(
            r'class="stem stem-down voice-B"[^>]*y1="([-\d.]+)"[^>]*y2="([-\d.]+)"',
            svg,
        )
    ]
    assert s_lengths and b_lengths
    assert min(s_lengths) >= 7.8, min(s_lengths)
    assert min(b_lengths) >= 7.8, min(b_lengths)


def test_cli_rejects_a_different_lyric_font(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    src = tmp_path / "lied.mvsa"
    src.write_text(ALLELUIA.read_text(encoding="utf-8"), encoding="utf-8")
    code = mvsa_main(
        ["svg", str(src), "--engine", "eigen", "--lyrics-font", "DejaVu Sans"]
    )
    assert code == 1
    assert "Source Sans 3" in capsys.readouterr().err


def test_s1_tie_chain_draws_each_segment() -> None:
    """S1: tieStart/tieStop-keten (o.a. sopraan maat 3) → elk segment een boog."""
    from vsa.bravura_glyphs import GLYPHS

    doc = _doc(COMMUNIEVERS)
    # Score-IR: maat-index 2, S-noten 3→4 en 4→5.
    mel = [
        (doc["measures"][2]["voices"]["S"][i].get("melisma") or {}) for i in (3, 4, 5)
    ]
    assert mel[0].get("tieStart") and not mel[0].get("tieStop")
    assert mel[1].get("tieStart") and mel[1].get("tieStop")
    assert mel[2].get("tieStop")
    svg = render_score_ir_svg(doc, view="notes")
    ties = re.findall(
        r'class="tie"[^>]*data-voice="S"[^>]*data-from="(\d+)"[^>]*data-to="(\d+)"',
        svg,
    )
    pairs = {(int(a), int(b)) for a, b in ties}
    assert (3, 4) in pairs
    assert (4, 5) in pairs
    # S9: herstelteken is een gesloten Leland-pad (niet losse streepjes).
    d, x0, y0, x1, y1 = GLYPHS["accidentalNatural"]
    assert d.rstrip().endswith("Z")
    assert x0 == 0 and y0 < -300 and x1 > 150


def test_s9_final_barline_is_light_heavy() -> None:
    """S9: slotstreep dun+dik aan het eind van het stuk."""
    svg = render_score_ir_svg(_doc(COMMUNIEVERS), view="notes")
    assert 'data-style="light-heavy"' in svg
    # Laatste systeem bevat de slotstreep.
    parts = re.split(r'<g class="system"', svg)
    assert 'data-style="light-heavy"' in parts[-1]


def test_m6_unison_shares_head_when_compatible() -> None:
    """M6: gelijke kopvorm+stippen → een kop, twee stokken; anders naast elkaar."""
    from vsa.eigen_svg import (
        Ev,
        _glyph_width,
        _resolve_unison_noteheads,
        _unison_center_separation,
        _unison_heads_compatible,
    )

    a = Ev(
        voice="S",
        index=0,
        start=0.0,
        end=1.0,
        step="A",
        octave=4,
        alter=0.0,
        elm="_",
        lyric_index=None,
        spacer=False,
        breve=False,
        stemless=False,
        slur_start=False,
        slur_stop=False,
        tie_start=False,
        tie_stop=False,
        extend=False,
        rest=False,
    )
    b = Ev(
        voice="A",
        index=0,
        start=0.0,
        end=1.0,
        step="A",
        octave=4,
        alter=0.0,
        elm="_",
        lyric_index=None,
        spacer=False,
        breve=False,
        stemless=False,
        slur_start=False,
        slur_stop=False,
        tie_start=False,
        tie_stop=False,
        extend=False,
        rest=False,
    )
    assert _unison_heads_compatible(a, b)
    centers = {("S", 0): (100.0, 50.0), ("A", 0): (100.0, 50.0)}
    voices = {"S": [a], "A": [b], "T": [], "B": []}
    suppress = _resolve_unison_noteheads(voices, centers)
    assert suppress == {("A", 0)}
    assert centers[("S", 0)] == centers[("A", 0)]
    # Ongelijke kopvorm → naast elkaar.
    b2 = Ev(**{**b.__dict__, "elm": "__"})
    assert not _unison_heads_compatible(a, b2)
    centers2 = {("S", 0): (100.0, 50.0), ("A", 0): (100.0, 50.0)}
    suppress2 = _resolve_unison_noteheads(
        {"S": [a], "A": [b2], "T": [], "B": []}, centers2
    )
    assert not suppress2
    sep = abs(centers2[("S", 0)][0] - centers2[("A", 0)][0])
    assert sep == pytest.approx(_unison_center_separation(a, b2))
    assert sep >= _glyph_width("noteheadBlack") - 0.05
    # T/B dezelfde regel (andere balk).
    t = Ev(**{**a.__dict__, "voice": "T", "step": "C", "octave": 3})
    b_voice = Ev(**{**b2.__dict__, "voice": "B", "step": "C", "octave": 3})
    centers_tb = {("T", 0): (100.0, 200.0), ("B", 0): (100.0, 200.0)}
    assert not _resolve_unison_noteheads(
        {"S": [], "A": [], "T": [t], "B": [b_voice]}, centers_tb
    )
    assert abs(centers_tb[("T", 0)][0] - centers_tb[("B", 0)][0]) >= (
        _glyph_width("noteheadBlack") - 0.05
    )


def test_o11_hemelum_m3_m12_unison_offset_measured() -> None:
    """O11: Hemelum maat 3 en 12 — S/A G4 verschillende waarde: koppen naast elkaar.

    Meet ``data-cx``/``data-cy`` in de SVG (niet alleen de resolver). Gedeelde
    kop blijft bij gelijke waarde (maat 12, latere G4-unisono).
    """
    from vsa.eigen_svg import UNISON_DOT_PAD, _glyph_width, _half_width

    assert HEMELUM.is_file()
    doc = _doc(HEMELUM)
    # Maat 3 t=6 en maat 12 t=0: S __ / A _. op G4.
    for mi in (2, 11):
        events = doc["measures"][mi]["voices"]
        pairs = [
            (s, a)
            for s in events["S"]
            for a in events["A"]
            if (s.get("pitch") or {}).get("step") == "G"
            and (a.get("pitch") or {}).get("step") == "G"
            and (s.get("pitch") or {}).get("octave") == 4
            and (a.get("pitch") or {}).get("octave") == 4
            and abs(float(s.get("start") or 0) - float(a.get("start") or 0)) < 1e-9
            and (s.get("duration") or {}).get("elm")
            != (a.get("duration") or {}).get("elm")
        ]
        assert pairs, f"verwacht OFFSET-unisono in maat {mi + 1}"

    svg = render_score_ir_svg(doc, view="notes")
    head_w = _glyph_width("noteheadWhole")
    head_rx = _half_width("noteheadWhole")

    def _g4(
        voice: str, measure: int, *, shared: bool | None = None
    ) -> list[tuple[float, float]]:
        out: list[tuple[float, float]] = []
        for m in re.finditer(rf'<g class="note[^"]*" data-voice="{voice}"[^>]*>', svg):
            tag = m.group(0)
            if f'data-measure="{measure}"' not in tag:
                continue
            if 'data-step="G"' not in tag or 'data-octave="4"' not in tag:
                continue
            has_shared = "data-shared-head" in tag
            if shared is True and not has_shared:
                continue
            if shared is False and has_shared:
                continue
            cx = re.search(r'data-cx="([0-9.]+)"', tag)
            cy = re.search(r'data-cy="([0-9.]+)"', tag)
            assert cx and cy
            out.append((float(cx.group(1)), float(cy.group(1))))
        return out

    for measure in (3, 12):
        s_notes = _g4("S", measure, shared=False)
        a_notes = _g4("A", measure, shared=False)
        assert s_notes and a_notes, f"maat {measure}: tekenende G4-koppen"
        pairs = [
            (sx, ax, sy)
            for sx, sy in s_notes
            for ax, ay in a_notes
            if abs(sy - ay) <= 0.6
        ]
        assert pairs, f"maat {measure}: geen S/A-paar op dezelfde lijn"
        sx, ax, _cy = min(pairs, key=lambda p: abs(p[0] - p[1]))
        sep = abs(sx - ax)
        assert sep >= head_w - 0.5, (
            f"maat {measure}: sep={sep:.2f} < kopbreedte {head_w:.2f}"
        )
        # Stip van de rechter (gestippelde) kop blijft rechts van de linker kop.
        left_cx, right_cx = (sx, ax) if sx <= ax else (ax, sx)
        left_right_edge = left_cx + head_rx
        first_dot_cx = right_cx + _half_width("noteheadHalf") + UNISON_DOT_PAD
        assert first_dot_cx - 2.0 >= left_right_edge, (
            f"maat {measure}: stip overlapt linker kop "
            f"(dot={first_dot_cx:.1f}, left_edge={left_right_edge:.1f})"
        )

    # Gelijke waarde → gedeelde kop (A onderdrukt), zelfde centrum.
    shared_a = _g4("A", 12, shared=True)
    assert shared_a, "maat 12: verwacht minstens één gedeelde A-kop"
    s_all = _g4("S", 12, shared=False)
    matched = False
    for ax, ay in shared_a:
        for sx, sy in s_all:
            if abs(sy - ay) <= 0.6 and abs(sx - ax) <= 0.6:
                matched = True
                break
    assert matched, "gedeelde A-kop deelt centrum met S"


def test_o11_hemelum_seconds_heads_do_not_overlap() -> None:
    """O11 seconde: alle S/A- en T/B-seconden in Hemelum — kopcontouren vrij.

    Bovenste stem blijft op de kolomas; onderste schuift naar rechts.
    """
    from vsa.eigen_svg import (
        GLYPH_SCALE,
        GLYPHS,
        SP,
        _dots,
        _events_for_voice,
        _half_width,
        _head_name,
        _is_second,
    )

    assert HEMELUM.is_file()
    doc = _doc(HEMELUM)
    svg = render_score_ir_svg(doc, view="notes")

    def _painted(voice: str, measure: int, index: int) -> tuple[float, float, str]:
        for m in re.finditer(rf'<g class="note[^"]*" data-voice="{voice}"[^>]*>', svg):
            tag = m.group(0)
            if f'data-measure="{measure}"' not in tag:
                continue
            if f'data-index="{index}"' not in tag:
                continue
            if "data-shared-head" in tag:
                continue
            cx = re.search(r'data-cx="([0-9.]+)"', tag)
            cy = re.search(r'data-cy="([0-9.]+)"', tag)
            assert cx and cy, (voice, measure, index, tag)
            kind = "noteheadBlack"
            if " whole" in tag or 'data-kind="whole"' in tag:
                kind = "noteheadWhole"
            elif " breve" in tag:
                kind = "noteheadDoubleWhole"
            elif re.search(r'class="note[^"]*\bhalf\b', tag):
                kind = "noteheadHalf"
            # Open half from class kind=note + open head is still black/half via elm;
            # gebruik glyph-naam via bron-event hieronder.
            return float(cx.group(1)), float(cy.group(1)), kind
        raise AssertionError(f"geen getekende kop {voice} m{measure} i{index}")

    def _box(cx: float, cy: float, head: str) -> tuple[float, float, float, float]:
        _d, x0, y0, x1, y1 = GLYPHS[head]
        rx = (x1 - x0) * GLYPH_SCALE / 2.0
        ry = (y1 - y0) * GLYPH_SCALE / 2.0
        return (cx - rx, cy - ry, cx + rx, cy + ry)

    def _overlap(
        a: tuple[float, float, float, float], b: tuple[float, float, float, float]
    ) -> bool:
        return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

    pairs_checked = 0
    for mi, measure in enumerate(doc["measures"]):
        raw_voices = measure.get("voices") or {}
        voices = {
            letter: _events_for_voice(list(raw_voices.get(letter) or []), letter)
            for letter in ("S", "A", "T", "B")
        }
        for up_v, down_v in (("S", "A"), ("T", "B")):
            for upper in voices[up_v]:
                for lower in voices[down_v]:
                    if abs(upper.start - lower.start) >= 1e-9:
                        continue
                    if not _is_second(upper, lower):
                        continue
                    ux, uy, _uk = _painted(up_v, mi + 1, upper.index)
                    lx, ly, _lk = _painted(down_v, mi + 1, lower.index)
                    # Kolomas: bovenste blijft; onderste rechts.
                    assert lx > ux + 1.0, (
                        f"m{mi + 1} {up_v}/{down_v}: onderste niet rechts "
                        f"(up={ux:.1f}, down={lx:.1f})"
                    )
                    u_head = _head_name(upper)
                    l_head = _head_name(lower)
                    assert not _overlap(_box(ux, uy, u_head), _box(lx, ly, l_head)), (
                        f"m{mi + 1} {up_v}/{down_v} i{upper.index}/{lower.index}: "
                        f"kopcontouren overlappen (Δx={lx - ux:.2f}, Δy={abs(uy - ly):.2f})"
                    )
                    # Punten (indien aanwezig) rechts van beide koppen, gedeelde kolom.
                    if _dots(upper.elm) > 0 or _dots(lower.elm) > 0:
                        right_head = max(
                            ux + _half_width(u_head), lx + _half_width(l_head)
                        )
                        for m in re.finditer(
                            rf'<g class="note[^"]*" data-voice="(?:{up_v}|{down_v})"[^>]*>'
                            rf"(.*?)</g>",
                            svg,
                            re.S,
                        ):
                            tag, inner = m.group(0), m.group(1)
                            if f'data-measure="{mi + 1}"' not in tag:
                                continue
                            idx = re.search(r'data-index="(\d+)"', tag)
                            if not idx:
                                continue
                            if int(idx.group(1)) not in {upper.index, lower.index}:
                                continue
                            for dx in re.findall(
                                r'class="dot"[^>]*transform="translate\(([-\d.]+)',
                                inner,
                            ):
                                assert float(dx) + 0.5 >= right_head, (
                                    f"m{mi + 1}: punt niet rechts van koppen "
                                    f"(dot={float(dx):.1f}, right={right_head:.1f})"
                                )
                    pairs_checked += 1
    assert pairs_checked >= 4, pairs_checked
    # Hemelum noemt o.a. maat 3/4/12/13; verticale seconde ≈ ½ SP.
    assert abs(SP / 2.0 - 6.0) < 1e-9


def test_o11_second_dot_column_matrix() -> None:
    """O11 seconde: S/A×T/B × punt boven/onder/beide/geen × zwart/half/heel.

    Kopverschuiving gelijk aan het geval zonder punten; alle punten rechts
    van beide koppen, in één kolom (eigen hoogte). Score-IR rechtstreeks
    (``.`` na ``__`` in MVSA-lyrics is lastig), zodat ``__.`` meekan.
    """
    from vsa.eigen_svg import (
        UNISON_DOT_PAD,
        Ev,
        _events_for_voice,
        _half_width,
        _head_name,
        _is_second,
        _second_center_separation,
    )

    heads = {
        "black": ("~", "~."),
        "half": ("_", "_."),
        "whole": ("__", "__."),
    }

    def _ir_note(step: str, octave: int, elm: str) -> dict:
        return {
            "pitch": {"step": step, "octave": octave},
            "duration": {"elm": elm},
            "lyricIndex": 0,
        }

    def _case_doc(pair_name: str, plain: str, up_elm: str, down_elm: str) -> dict:
        if pair_name == "SA":
            voices = {
                "S": [_ir_note("G", 4, up_elm)],
                "A": [_ir_note("F", 4, down_elm)],
                "T": [_ir_note("C", 3, plain)],
                "B": [_ir_note("C", 3, plain)],
            }
        else:
            voices = {
                "S": [_ir_note("G", 4, plain)],
                "A": [_ir_note("G", 4, plain)],
                "T": [_ir_note("G", 3, up_elm)],
                "B": [_ir_note("F", 3, down_elm)],
            }
        return {
            "format": "score-ir",
            "version": "0.1",
            "profile": "partituur",
            "meta": {"title": f"o11-{pair_name}"},
            "pitchContext": {
                "do": "F4",
                "mode": "major",
                "octaves": {"S": 0, "A": 0, "T": -1, "B": -1},
            },
            "measures": [
                {
                    "id": "m1",
                    "bar": {"right": "light-light"},
                    "cues": [],
                    "lyrics": [
                        {
                            "syllables": [{"text": "x", "syllabic": "single"}],
                            "layers": {"1": ["x"]},
                        }
                    ],
                    "voices": voices,
                }
            ],
        }

    def _dot_xy(inner: str) -> list[tuple[float, float]]:
        out: list[tuple[float, float]] = []
        for m in re.finditer(
            r'class="dot"[^>]*transform="translate\(([-\d.]+),([-\d.]+)\)',
            inner,
        ):
            out.append((float(m.group(1)), float(m.group(2))))
        return out

    def _note_group(svg: str, voice: str, index: int) -> tuple[str, str]:
        for m in re.finditer(
            rf'<g class="note[^"]*" data-voice="{voice}"[^>]*>(.*?)</g>', svg, re.S
        ):
            tag, inner = m.group(0), m.group(1)
            if f'data-index="{index}"' not in tag:
                continue
            if "data-shared-head" in tag:
                continue
            return tag, inner
        raise AssertionError(f"geen noot {voice} i{index}")

    n = 0
    for pair_name in ("SA", "TB"):
        up_v, down_v = ("S", "A") if pair_name == "SA" else ("T", "B")
        for head_name, (plain, dotted) in heads.items():
            for dots_mode in ("none", "up", "down", "both"):
                up_elm = dotted if dots_mode in {"up", "both"} else plain
                down_elm = dotted if dots_mode in {"down", "both"} else plain
                doc = _case_doc(pair_name, plain, up_elm, down_elm)
                svg = render_score_ir_svg(doc, view="notes", system_width=None)
                voices = {
                    letter: _events_for_voice(
                        list(
                            (doc["measures"][0].get("voices") or {}).get(letter) or []
                        ),
                        letter,
                    )
                    for letter in ("S", "A", "T", "B")
                }
                upper = voices[up_v][0]
                lower = voices[down_v][0]
                assert _is_second(upper, lower), (pair_name, head_name, dots_mode)
                plain_sep = _second_center_separation(
                    Ev(**{**upper.__dict__, "elm": plain}),
                    Ev(**{**lower.__dict__, "elm": plain}),
                )
                assert _second_center_separation(upper, lower) == pytest.approx(
                    plain_sep
                )

                utag, uinner = _note_group(svg, up_v, upper.index)
                ltag, linner = _note_group(svg, down_v, lower.index)
                ux = float(re.search(r'data-cx="([0-9.]+)"', utag).group(1))
                lx = float(re.search(r'data-cx="([0-9.]+)"', ltag).group(1))
                assert lx - ux == pytest.approx(plain_sep, abs=0.6), (
                    pair_name,
                    head_name,
                    dots_mode,
                    lx - ux,
                    plain_sep,
                )

                u_head = _head_name(upper)
                l_head = _head_name(lower)
                right_head = max(ux + _half_width(u_head), lx + _half_width(l_head))
                u_dots = _dot_xy(uinner)
                l_dots = _dot_xy(linner)
                if dots_mode == "none":
                    assert not u_dots and not l_dots
                else:
                    if dots_mode in {"up", "both"}:
                        assert u_dots, (pair_name, head_name, dots_mode)
                    if dots_mode in {"down", "both"}:
                        assert l_dots, (pair_name, head_name, dots_mode)
                    all_dots = u_dots + l_dots
                    for dx, _dy in all_dots:
                        # translate-x is glyph-oorsprong; centrum ≈ dx + half glyph.
                        center_x = dx + _half_width("augmentationDot")
                        assert center_x + 0.5 >= right_head + UNISON_DOT_PAD - 1.5, (
                            f"{pair_name}/{head_name}/{dots_mode}: "
                            f"punt niet rechts van koppen "
                            f"(center={center_x:.1f}, right={right_head:.1f})"
                        )
                    first_xs = sorted({round(d[0], 1) for d in all_dots})
                    assert len(first_xs) == 1, (
                        pair_name,
                        head_name,
                        dots_mode,
                        first_xs,
                    )
                    if dots_mode == "both":
                        assert abs(u_dots[0][1] - l_dots[0][1]) >= 1.0, (
                            pair_name,
                            head_name,
                            u_dots[0][1],
                            l_dots[0][1],
                        )
                n += 1
    assert n == 24


def test_o12_hemelum_column_gaps_notes_and_vsa_notes() -> None:
    """O12: Hemelum maten 1/3/9/10/12/15 — kolomcentra houden inkt+wit; VSA breder."""
    from vsa.source_sans3_advances import (
        SOURCE_SANS3_ADVANCES,
        SOURCE_SANS3_DEFAULT_ADVANCE,
        SOURCE_SANS3_UNITS_PER_EM,
    )

    assert HEMELUM.is_file()
    doc = _doc(HEMELUM)
    head = _glyph_width("noteheadBlack")
    # Zwarte koppen: randen + SIGN_GAP; VSA: volle streepbreedte + SIGN_GAP.
    min_notes = head + SIGN_GAP - 0.5
    min_vsa = DEFAULT_VSA_WIDTH + SIGN_GAP - 0.5
    measures = (1, 3, 9, 10, 12, 15)

    def _text_width_real(text: str, pt: float = LYRIC_PT) -> float:
        units = sum(
            SOURCE_SANS3_ADVANCES.get(ord(ch), SOURCE_SANS3_DEFAULT_ADVANCE)
            for ch in text
        )
        return (units / SOURCE_SANS3_UNITS_PER_EM) * (pt * (96.0 / 72.0))

    def _s_centers(svg: str, measure: int) -> list[float]:
        xs: list[float] = []
        for m in re.finditer(r'<g class="note[^"]*" data-voice="S"[^>]*>', svg):
            tag = m.group(0)
            if f'data-measure="{measure}"' not in tag:
                continue
            if "data-cx=" not in tag:
                continue
            xs.append(float(re.search(r'data-cx="([0-9.]+)"', tag).group(1)))
        return sorted(set(xs))

    notes_svg = render_score_ir_svg(doc, view="notes")
    vsa_svg = render_score_ir_svg(doc, view="vsa-notes")
    for measure in measures:
        xs_n = _s_centers(notes_svg, measure)
        xs_v = _s_centers(vsa_svg, measure)
        assert len(xs_n) >= 2, f"maat {measure}: te weinig S-noten"
        gaps_n = [xs_n[i + 1] - xs_n[i] for i in range(len(xs_n) - 1)]
        gaps_v = [xs_v[i + 1] - xs_v[i] for i in range(len(xs_v) - 1)]
        assert min(gaps_n) >= min_notes, (
            f"notes maat {measure}: min-gap {min(gaps_n):.1f} < {min_notes:.1f}"
        )
        assert min(gaps_v) >= min_vsa, (
            f"vsa-notes maat {measure}: min-gap {min(gaps_v):.1f} < {min_vsa:.1f}"
        )
        # VSA-beeld mag niet krapper zijn dan noten-beeld op dezelfde maten.
        assert min(gaps_v) + 0.5 >= min(gaps_n) or min(gaps_v) >= min_vsa

    # Onafhankelijke lyric-minima met echte advance-widths (niet via _text_width).
    # Parse: S-noten met lyric-index geven de ankercentra per maat.
    anchors: dict[int, dict[int, float]] = {}
    for m in re.finditer(
        r'<g class="note[^"]*" data-voice="S"[^>]*data-measure="(\d+)"[^>]*'
        r'data-cx="([0-9.]+)"[^>]*data-lyric-index="(\d+)"',
        vsa_svg,
    ):
        measure = int(m.group(1))
        cx = float(m.group(2))
        li = int(m.group(3))
        anchors.setdefault(measure, {}).setdefault(li, cx)
    for measure in measures:
        row = anchors.get(measure, {})
        if len(row) < 2:
            continue
        lyrics = list((doc["measures"][measure - 1].get("lyrics") or []))
        idxs = sorted(i for i in row if i < len(lyrics))
        for i0, i1 in zip(idxs, idxs[1:]):
            t0 = _lyric_text(lyrics[i0])
            t1 = _lyric_text(lyrics[i1])
            need = (
                _text_width_real(t0) / 2.0
                + LYRIC_GAP * 0.85
                + _text_width_real(t1) / 2.0
            )
            gap = row[i1] - row[i0]
            assert gap + 1e-6 >= need, (measure, i0, i1, t0, t1, gap, need)


def test_o20_vertical_gaps_balanced_on_ink() -> None:
    """O20: 0,75 SP op buitenranden van inkt (incl. lijndikte/stokuiteinden)."""
    assert HEMELUM.is_file()
    doc = _doc(HEMELUM)
    target = 0.40 * SP
    sys_min = 1.5 * SP

    def _metrics(svg: str) -> tuple[list[dict[str, float]], float]:
        vb = re.search(r'viewBox="[-\d.]+\s+[-\d.]+\s+[-\d.]+\s+([-\d.]+)"', svg)
        assert vb
        total_h = float(vb.group(1))
        rows: list[dict[str, float]] = []
        for body in re.split(r'<g class="system"', svg)[1:]:
            ly_m = re.search(r'class="lyric"[^>]*y="([0-9.]+)"', body)
            if not ly_m:
                continue
            ly = float(ly_m.group(1))
            text_top = ly - LYRIC_ASCENT
            text_bot = ly + LYRIC_DESCENT
            treble_low_edges: list[float] = []
            for m in re.finditer(
                r'class="note voice-[SA][^"]*"[^>]*data-cy="([0-9.]+)"', body
            ):
                treble_low_edges.append(float(m.group(1)) + 6.0)
            bass_high_edges: list[float] = []
            for m in re.finditer(
                r'class="note voice-[TB][^"]*"[^>]*data-cy="([0-9.]+)"', body
            ):
                bass_high_edges.append(float(m.group(1)) - 6.0)
            for y1, y2, sw in re.findall(
                r'class="stem[^"]*voice-[SA][^"]*"[^>]*y1="([0-9.]+)"[^>]*y2="([0-9.]+)"[^>]*stroke-width="([0-9.]+)"',
                body,
            ):
                treble_low_edges.append(max(float(y1), float(y2)) + float(sw) / 2.0)
            for y1, y2, sw in re.findall(
                r'class="stem[^"]*voice-[TB][^"]*"[^>]*y1="([0-9.]+)"[^>]*y2="([0-9.]+)"[^>]*stroke-width="([0-9.]+)"',
                body,
            ):
                bass_high_edges.append(min(float(y1), float(y2)) - float(sw) / 2.0)

            ehm_top_edges: list[float] = []
            ehm_bottom_edges: list[float] = []
            elm_top_edges: list[float] = []
            elm_bottom_edges: list[float] = []
            for block in re.findall(r'class="vsa-mark"[^>]*>(.*?)</g>', body, re.S):
                for y1, y2, sw in re.findall(
                    r'y1="([0-9.]+)"[^>]*y2="([0-9.]+)"[^>]*stroke-width="([0-9.]+)"',
                    block,
                ):
                    y_top = min(float(y1), float(y2)) - float(sw) / 2.0
                    y_bot = max(float(y1), float(y2)) + float(sw) / 2.0
                    ehm_top_edges.append(y_top)
                    ehm_bottom_edges.append(y_bot)
            for block in re.findall(
                r'class="vsa-underline"[^>]*>(.*?)</g>', body, re.S
            ):
                for y1, y2, sw in re.findall(
                    r'y1="([0-9.]+)"[^>]*y2="([0-9.]+)"[^>]*stroke-width="([0-9.]+)"',
                    block,
                ):
                    y_top = min(float(y1), float(y2)) - float(sw) / 2.0
                    y_bot = max(float(y1), float(y2)) + float(sw) / 2.0
                    elm_top_edges.append(y_top)
                    elm_bottom_edges.append(y_bot)

            if not treble_low_edges or not bass_high_edges:
                continue
            treble_low = max(treble_low_edges)
            bass_high = min(bass_high_edges)
            row: dict[str, float] = {
                "treble_low": treble_low,
                "bass_high": bass_high,
                "text_top": text_top,
                "text_bot": text_bot,
                "ink_top": min(treble_low_edges),
                "ink_bot": max(bass_high_edges),
            }
            if ehm_top_edges and ehm_bottom_edges:
                row["ehm_top"] = min(ehm_top_edges)
                row["ehm_bot"] = max(ehm_bottom_edges)
                row["gap_treble_ehm"] = min(ehm_top_edges) - treble_low
                row["gap_ehm_text"] = text_top - max(ehm_bottom_edges)
            if elm_bottom_edges and elm_top_edges:
                row["elm_top"] = min(elm_top_edges)
                row["elm_bot"] = max(elm_bottom_edges)
                row["gap_text_elm"] = min(elm_top_edges) - text_bot
                row["gap_elm_bass"] = bass_high - max(elm_bottom_edges)
            rows.append(row)
        return rows, total_h

    vsa_svg = render_score_ir_svg(doc, view="vsa-notes")
    notes_svg = render_score_ir_svg(doc, view="notes")
    vsa_rows, vsa_h = _metrics(vsa_svg)
    notes_rows, notes_h = _metrics(notes_svg)
    assert len(vsa_rows) >= 4
    assert "vsa-mark" not in notes_svg
    assert "vsa-underline" not in notes_svg

    treble_gaps = []
    bass_gaps = []
    for i, row in enumerate(vsa_rows):
        assert "gap_treble_ehm" in row and "gap_elm_bass" in row, i
        # Per systeem: minstens ≈ doel (krapste plek in het stuk ≈ doel).
        assert row["gap_treble_ehm"] + 1e-6 >= target - 1.0, (i, row["gap_treble_ehm"])
        assert row["gap_elm_bass"] + 1e-6 >= target - 1.0, (i, row["gap_elm_bass"])
        treble_gaps.append(row["gap_treble_ehm"])
        bass_gaps.append(row["gap_elm_bass"])
        # Even krap (centrum-meting: EHM-diagonaal vs ELM-streek → tol. ~half_h).
        assert row["gap_ehm_text"] >= 0.5
        assert row["gap_text_elm"] >= 0.5
        assert abs(row["gap_ehm_text"] - row["gap_text_elm"]) <= 2.5 + 1e-6
    # Maatgevende (krapste) spleet ≈ 0,40 SP; boven- en onderzijde in evenwicht.
    assert abs(min(treble_gaps) - target) <= 1.0 + 1e-6, (min(treble_gaps), target)
    assert abs(min(bass_gaps) - target) <= 1.0 + 1e-6, (min(bass_gaps), target)
    assert abs(min(treble_gaps) - min(bass_gaps)) <= 1.0 + 1e-6

    notes_top = []
    notes_bot = []
    for i, row in enumerate(notes_rows):
        gap_top = row["text_top"] - row["treble_low"]
        gap_bot = row["bass_high"] - row["text_bot"]
        assert gap_top + 1e-6 >= target - 1.0, (i, gap_top)
        assert gap_bot + 1e-6 >= target - 1.0, (i, gap_bot)
        notes_top.append(gap_top)
        notes_bot.append(gap_bot)
    assert abs(min(notes_top) - target) <= 1.0 + 1e-6, min(notes_top)
    assert abs(min(notes_bot) - target) <= 1.0 + 1e-6, min(notes_bot)

    # Systeemspleet op werkelijke inkt (getransformeerde systemen).
    def _system_ink_bottoms(svg: str) -> list[tuple[float, float]]:
        out: list[tuple[float, float]] = []
        for m in re.finditer(
            r'<g class="system" transform="translate\(0,([-\d.]+)\)"[^>]*>(.*?)</g>\s*(?=<g class="system"|</svg>)',
            svg,
            re.S,
        ):
            dy = float(m.group(1))
            body = m.group(2)
            ys = [float(y) for y in re.findall(r'data-cy="([0-9.]+)"', body)]
            ys += [float(y) for y in re.findall(r'y[12]="([0-9.]+)"', body)]
            if not ys:
                continue
            out.append((dy + min(ys), dy + max(ys)))
        return out

    for svg in (vsa_svg, notes_svg):
        bands = _system_ink_bottoms(svg)
        assert len(bands) >= 2
        for (_t0, b0), (t1, _b1) in zip(bands, bands[1:]):
            assert t1 - b0 + 1e-6 >= sys_min, (t1 - b0, sys_min)

    # Totale hoogte: na O20 lager dan de oude vaste marges (vóór: ~2812 / ~2268).
    assert vsa_h < 2400.0, vsa_h
    assert notes_h < 2225.0, notes_h


def test_o6_barline_L_equals_R_on_painted_svg() -> None:
    """O6: per maatstreep L=R (tol. 1) op getekende SVG; meld L/R.

    Inkt: noten/lyrics/EHM/ELM/punten/voortekens — geen bogen/ties/extenders.
    """
    from vsa.eigen_svg import DEFAULT_SYSTEM_WIDTH, _half_width
    from vsa.source_sans3_advances import (
        SOURCE_SANS3_ADVANCES,
        SOURCE_SANS3_DEFAULT_ADVANCE,
        SOURCE_SANS3_UNITS_PER_EM,
    )

    assert HEMELUM.is_file()
    doc = _doc(HEMELUM)
    report: list[tuple[str, int, float, float | None, float | None]] = []
    head_black = _half_width("noteheadBlack")
    head_whole = _half_width("noteheadWhole")

    def _text_width_real(text: str, pt: float = LYRIC_PT) -> float:
        units = sum(
            SOURCE_SANS3_ADVANCES.get(ord(ch), SOURCE_SANS3_DEFAULT_ADVANCE)
            for ch in text
        )
        return (units / SOURCE_SANS3_UNITS_PER_EM) * (pt * (96.0 / 72.0))

    def _boxes(body: str) -> list[tuple[float, float]]:
        boxes: list[tuple[float, float]] = []
        for m in re.finditer(
            r'<g class="note([^"]*)"[^>]*data-cx="([0-9.]+)"[^>]*>(.*?)</g>',
            body,
            re.S,
        ):
            kind, cx_s, inner = m.group(1), m.group(2), m.group(3)
            cx = float(cx_s)
            half = head_whole if "whole" in kind or "breve" in kind else head_black
            boxes.append((cx - half, cx + half))
            # Stip rechts van de kop (telt mee voor O6).
            if 'class="dot"' in inner or "augmentationDot" in inner:
                boxes.append((cx + half, cx + half + 6.0))
        for m in re.finditer(r'class="lyric"[^>]*x="([0-9.]+)"[^>]*>([^<]*)', body):
            x = float(m.group(1))
            w = _text_width_real(m.group(2))
            boxes.append((x - w / 2.0, x + w / 2.0))
        for block in re.findall(r'class="vsa-mark"[^>]*>(.*?)</g>', body, re.S):
            xs = [float(v) for v in re.findall(r'x[12]="([0-9.]+)"', block)]
            if xs:
                boxes.append((min(xs), max(xs)))
        for block in re.findall(r'class="vsa-underline"[^>]*>(.*?)</g>', body, re.S):
            xs = [float(v) for v in re.findall(r'x[12]="([0-9.]+)"', block)]
            if xs:
                boxes.append((min(xs), max(xs)))
        # Voorteken: translate = linkerrand van de glyph (zie _paint_glyph).
        from vsa.eigen_svg import _glyph_width

        acc_w = max(
            _glyph_width("accidentalSharp"),
            _glyph_width("accidentalFlat"),
            _glyph_width("accidentalNatural"),
        )
        for m in re.finditer(
            r'class="accidental"[^>]*transform="translate\(([-\d.]+)', body
        ):
            x = float(m.group(1))
            boxes.append((x, x + acc_w))
        # Ook path-eerst-dan-class (Leland-volgorde).
        for m in re.finditer(
            r'transform="translate\(([-\d.]+)[^"]*"[^>]*class="accidental"',
            body,
        ):
            x = float(m.group(1))
            boxes.append((x, x + acc_w))
        return boxes

    for view in ("vsa-notes", "notes"):
        svg = render_score_ir_svg(doc, view=view, system_width=DEFAULT_SYSTEM_WIDTH)
        checked = 0
        for si, body in enumerate(re.split(r'<g class="system"', svg)[1:], 1):
            bars = sorted(
                {
                    float(x)
                    for x in re.findall(
                        r'class="barline[^"]*"[^>]*\bx1="([0-9.]+)"', body
                    )
                }
                | {
                    float(x)
                    for x in re.findall(
                        r'class="barline[^"]*"[^>]*\bx="([0-9.]+)"', body
                    )
                }
            )
            if len(bars) < 2:
                continue
            boxes = _boxes(body)
            # Interieur + eindstreep: sla systeembegin (bars[0]) over.
            for bx in bars[1:]:
                left_ink = [r for _l, r in boxes if r < bx - 0.5]
                right_ink = [lk for lk, _r in boxes if lk > bx + 0.5]
                L = (bx - max(left_ink)) if left_ink else None
                R = (min(right_ink) - bx) if right_ink else None
                report.append((view, si, bx, L, R))
                assert L is not None and L + 1e-6 >= MIN_BAR_CLEAR - 0.5, (
                    view,
                    si,
                    bx,
                    L,
                )
                if R is not None:
                    assert abs(L - R) <= 1.0 + 1e-6, (view, si, bx, L, R)
                    checked += 1
                else:
                    # Laatste streep: alleen L (zelfde orde als overige L's).
                    checked += 1
        assert checked >= 8, (view, checked)
    # Meld L/R per streep (zichtbaar bij falen / pytest -s).
    assert report
    for view, si, bx, L, R in report:
        assert L is not None
        print(
            f"O6 {view} sys{si} bar={bx:.1f} L={L:.2f} "
            f"R={('n/a' if R is None else f'{R:.2f}')}"
        )


@pytest.mark.parametrize("view", ["notes", "vsa-notes"])
def test_o17_first_notehead_close_after_key_signature(view: str) -> None:
    """O17: eerste kop 2,5 SP na de voortekening, in elk systeem."""
    from vsa.eigen_svg import FIRST_NOTE_AFTER_SIG_SP

    svg = render_score_ir_svg(_doc(HEMELUM), view=view)
    systems = svg.split('<g class="system"')[1:]
    assert len(systems) > 1
    for system in systems:
        sig_x = float(
            re.search(r'class="key-signature"[^>]*translate\(([-0-9.]+)', system)[1]
        )
        sig_right = sig_x + _glyph_width("accidentalFlat")
        # Linkerkant van de linkse kop (translate = oorsprong van de Leland-kop).
        left = min(
            float(x)
            for x in re.findall(r'class="notehead"[^>]*translate\(([-0-9.]+)', system)
        )
        assert (left - sig_right) / SP == pytest.approx(
            FIRST_NOTE_AFTER_SIG_SP, abs=0.2
        )


def test_o17_lyric_never_left_of_key_signature() -> None:
    """O17: een lange eerste greep duwt de noot naar rechts i.p.v. onder de sleutel."""
    from vsa.eigen_svg import _first_column_x, _voice_map

    measure = _doc(HEMELUM)["measures"][0]
    voices = _voice_map(measure)
    visible: dict = {}
    kw = dict(
        key_ref=(105.0, 94.0),
        visible=visible,
        vsa_width=0.0,
        ehm_indices=None,
        melodie="S",
    )
    t0 = min(ev.start for ev in voices["S"])
    short = _first_column_x(voices, [], t0, **kw)
    long_lyrics = [
        {
            "syllables": [{"text": "Allerheiligste", "syllabic": "single"}],
            "layers": {"1": ["Allerheiligste"]},
        }
    ]
    long = _first_column_x(voices, long_lyrics, t0, **kw)
    assert long > short


def test_o23_line_weights_and_bows() -> None:
    """O23: maatstreep, hulplijn en boog op de maat van het MuseScore-product."""
    from vsa.eigen_svg import (
        BARLINE_THIN_SP,
        BOW_MID_THICK_SP,
        LEDGER_OVERHANG_SP,
        LEDGER_WIDTH_SP,
    )

    from vsa.eigen_svg import BOW_EDGE_SP

    assert BARLINE_THIN_SP == 0.18
    assert BOW_MID_THICK_SP + BOW_EDGE_SP == pytest.approx(0.29)
    assert (LEDGER_WIDTH_SP, LEDGER_OVERHANG_SP) == (0.16, 0.33)
    svg = render_score_ir_svg(_doc(HEMELUM), view="notes")
    thin = f'stroke-width="{BARLINE_THIN_SP * SP:.2f}"'
    singles = re.findall(r'<line class="barline" data-style="single"[^>]*>', svg)
    assert singles and all(thin in line for line in singles)
    ledgers = re.findall(
        r'<line class="ledger" x1="([0-9.]+)"[^>]*x2="([0-9.]+)"[^>]*'
        r'stroke-width="([0-9.]+)"',
        svg,
    )
    assert ledgers
    for x1, x2, width in ledgers:
        assert float(width) == pytest.approx(LEDGER_WIDTH_SP * SP, abs=0.01)
        assert float(x2) - float(x1) >= _glyph_width("noteheadBlack") + 7.5
    for kind in ("melisma-slur", "tie"):
        bows = re.findall(rf'<path class="{kind}"[^>]*>', svg)
        assert bows and all('stroke="#000"' in bow for bow in bows)
    # De slotstreep sluit gelijk met de balklijnen (steekt niet uit).
    last = svg.split('<g class="system"')[-1]
    staff_right = max(
        float(x) for x in re.findall(r'class="staff"[^>]*x2="([0-9.]+)"', last)
    )
    edge = max(
        float(x) + float(w) / 2.0
        for x, w in re.findall(
            r'class="barline"[^>]*x2="([0-9.]+)"[^>]*stroke-width="([0-9.]+)"', last
        )
    )
    assert edge == pytest.approx(staff_right, abs=0.2)


def test_o24_staff_height_relative_to_staff_length() -> None:
    """O24: 4 SP / balklijnlengte als in het MuseScore-product (330,7 / 8504)."""
    svg = render_score_ir_svg(_doc(HEMELUM), view="notes")
    x1, x2 = re.search(
        r'<line class="staff"[^>]*x1="([0-9.]+)"[^>]*x2="([0-9.]+)"', svg
    ).groups()
    assert 4 * SP / (float(x2) - float(x1)) == pytest.approx(330.7 / 8503.95, rel=0.002)


def test_o25_slur_lies_outside_tie_on_shared_note() -> None:
    """O25: delen boog en tie een noot, dan ligt de (langste) boog verder naar buiten."""
    from vsa.eigen_svg import _slur_anchor, _tie_anchor

    centers = {("A", 0): (100.0, 200.0)}
    for up in (True, False):
        slur = _slur_anchor("A", 0, centers, {}, up=up, start=True)
        tie = _tie_anchor("A", 0, centers, {}, start=True, up=up)
        assert abs(slur[1] - 200.0) - abs(tie[1] - 200.0) >= 0.5 * SP
    # Een tie kruist een stok aan dezelfde kant niet: hij begint ernaast.
    tips = {("S", 0): (107.0, 164.0)}
    tie = _tie_anchor("S", 0, {("S", 0): (100.0, 200.0)}, tips, start=True, up=True)
    assert tie[0] > 107.0


_CORPUS_S8 = (
    ALLELUIA,
    TOON2,
    ROOT / "examples" / "bug-cases" / "corib" / "alleluia-toon-3.mvsa",
    ROOT / "examples" / "bug-cases" / "corib" / "derde-antifoon-zondag-hemelum.mvsa",
)


def _note_groups(svg: str, kind: str) -> list[str]:
    """Binnenwerk van elke ``<g class="note ..." data-kind="kind">`` in de SVG."""
    return [
        m.group(2)
        for m in re.finditer(
            rf'<g class="note [^"]*" ([^>]*data-kind="{kind}"[^>]*)>(.*?)</g>',
            svg,
            flags=re.S,
        )
    ]


def test_s8_recite_spacers_are_text_only_and_breve_is_stemless() -> None:
    """S8 (was osmd-s8-recite): middenlettergrepen alleen tekst, breve stokloos."""
    for path in _CORPUS_S8:
        svg = render_score_ir_svg(_doc(path), view="notes", system_width=None)
        spacers = _note_groups(svg, "spacer")
        assert spacers, path.name
        for inner in spacers:
            # Geen kop, stok, hulplijn of balk op een spacer-positie.
            assert inner.strip() == "", path.name
        assert len(re.findall(r'data-kind="spacer"[^>]*data-lyric-index=', svg)) == len(
            spacers
        ), path.name
        breves = _note_groups(svg, "breve")
        assert breves, path.name
        for inner in breves:
            assert "breve-head" in inner, path.name
            assert 'class="stem' not in inner, path.name


@pytest.mark.parametrize("view", ["notes", "vsa-notes", "vsa"])
def test_translit_regel_staat_los_onder_de_brontekst(tmp_path: Path, view: str) -> None:
    """De translit-regel raakt de brontekst (en de ELM-streep) niet."""
    from vsa.eigen_svg import LYRIC_ASCENT, LYRIC_DESCENT, export_mvsa_to_eigen_svg

    kaal = tmp_path / "kaal.svg"
    translit = tmp_path / "translit.svg"
    export_mvsa_to_eigen_svg(HEMELUM, kaal, view=view)
    export_mvsa_to_eigen_svg(
        HEMELUM, translit, view=view, translit=True, translit_modus="cyrl"
    )
    svg = translit.read_text(encoding="utf-8")
    bron = [float(y) for y in re.findall(r'<text class="lyric"[^>]* y="([\d.]+)"', svg)]
    tweede = [
        float(y)
        for y in re.findall(r'<text class="lyric-translit"[^>]* y="([\d.]+)"', svg)
    ]
    assert bron and tweede
    # Genoeg ruimte voor een volle tekstregel tussen de twee regels.
    assert min(tweede) - min(bron) >= LYRIC_ASCENT + LYRIC_DESCENT

    # Het blad wordt hoger om die regel te dragen.
    def hoogte(tekst: str) -> float:
        return float(re.search(r'viewBox="0 0 [\d.]+ ([\d.]+)"', tekst).group(1))

    assert hoogte(svg) > hoogte(kaal.read_text(encoding="utf-8"))


def test_elm_punt_als_duidelijk_punt_met_dot_size_factor() -> None:
    """ELM-punten: standaard kleine cirkel; met dot_size_factor een punt van n× streepdikte."""
    from vsa.svg_glyphs import SVGGlyphRenderer

    kw = dict(unit=12.0, glyph_width_cap=DEFAULT_VSA_WIDTH)
    legacy = "".join(SVGGlyphRenderer(**kw).render_length_modifier(["."], 0.0, 50.0, 40.0))
    assert "vsa-glyph-dot" in legacy
    r = SVGGlyphRenderer(dot_size_factor=2.5, **kw)
    punt = "".join(r.render_length_modifier(["."], 0.0, 50.0, 40.0))
    assert "vsa-glyph-dot" in punt and "vsa-glyph-dash" not in punt
    straal = float(re.search(r' r="([0-9.]+)"', punt).group(1))
    assert straal * 2 == pytest.approx(2.5 * r.lower_stroke_width, abs=0.02)
    twee = "".join(r.render_length_modifier([".."], 0.0, 50.0, 40.0))
    cys = [float(c) for c in re.findall(r' cy="([0-9.]+)"', twee)]
    assert len(cys) == 2
    wit = cys[1] - cys[0] - 2 * straal
    assert wit == pytest.approx(r.lower_stack_gap - r.lower_stroke_width, abs=0.05)


def test_translit_ruimte_alleen_in_systemen_met_translit() -> None:
    """Bij gedeeltelijke translit krijgen systemen zonder translit-regel geen extra ruimte."""
    assert HEMELUM.is_file()
    doc = _doc(HEMELUM)
    zonder = render_score_ir_svg(doc, view="notes")
    # translit-laag op alleen de eerste maat met tekst
    import copy

    gedeeltelijk = copy.deepcopy(doc)
    gezet = False
    for m in gedeeltelijk.get("measures") or []:
        for lyr in m.get("lyrics") or []:
            if not gezet and isinstance(lyr, dict):
                lyr["layer"] = "2"
                gezet = True
    if not gezet:
        pytest.skip("fixture heeft geen lyrics-lijst per maat")
    met = render_score_ir_svg(gedeeltelijk, view="notes")

    def _hoogte(svg: str) -> float:
        return float(re.search(r'viewBox="0 0 [0-9.]+ ([0-9.]+)"', svg).group(1))

    n_systemen = zonder.count('class="system"')
    extra = _hoogte(met) - _hoogte(zonder)
    assert extra < 0.6 * n_systemen * 18.0, (extra, n_systemen)


def test_ehm_en_elm_even_dik_met_telbaar_wit() -> None:
    """EHM- en ELM-strepen zijn even dik; ELM-stapel heeft ook 1,5× streepdikte wit."""
    unit = max(6.0, LYRIC_PT * 0.40)
    strip = _vsa_strip_layout(
        [(0, 0, "/2", "//")],
        [(0, 0, 1, "..")],
        unit=unit,
        vsa_width=DEFAULT_VSA_WIDTH,
        vsa_stroke_mul=1.9,
    )
    assert strip.upper_stroke == pytest.approx(strip.lower_stroke)
    assert strip.lower_stack_gap - strip.lower_stroke == pytest.approx(1.5 * strip.lower_stroke)


def test_lyric_pt_lekt_niet_naar_volgende_render() -> None:
    """Een render met lyric_pt/cue_pt laat geen lettermaten achter."""
    doc = _doc(HEMELUM)
    before = render_score_ir_svg(doc, view="notes", system_width=None)
    render_score_ir_svg(
        doc, view="notes", system_width=None, lyric_pt=20.0, cue_pt=18.0
    )
    after = render_score_ir_svg(doc, view="notes", system_width=None)
    assert after == before
