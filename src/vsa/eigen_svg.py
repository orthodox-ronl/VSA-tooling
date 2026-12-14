"""Eigen partituur-SVG uit Score-IR (``mvsa svg --engine eigen``).

Drie beelden van dezelfde Score-IR:

- ``notes`` — partituur zonder VSA-strepen
- ``vsa-notes`` — dezelfde partituur mét sopraan-VSA
- ``vsa`` — kale VSA: lettergrepen en strepen, geen notenbalk

MuseScore blijft de andere engine (afdruk en bewerken). Dit bestand
is geen standaardproduct (geen products-meta).
"""

from __future__ import annotations

import base64
import html
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .bravura_glyphs import GLYPHS  # noqa: F401
from .eigen_marks import MarkPainter, MeasureBox, Skyline, trailing_mark_width  # noqa: F401
from .music import Pitch
from .mvsa_normalize import format_ehm
from .pitch_resolver import (  # noqa: F401
    _SCALE_INTERVALS,
    key_fifths,
    pitch_to_degree_and_chrom,
)
from .svg_glyphs import SVGGlyphRenderer
from .eigen_svg_basis import (  # noqa: F401
    _ACCIDENTAL_BRAVURA,
    ACCIDENTAL_HEAD_GAP,
    ACCIDENTAL_PREV_GAP,
    ALT_TENOR_STEM_MIN,
    BAR_PAD,
    BARLINE_SPACE_SP,
    BARLINE_THICK_SP,
    BARLINE_THIN_SP,
    BEAM_SHIFT,
    BEAM_WIDTH,
    BOW_EDGE_SP,
    BRACKET_GLYPH_SCALE_PER_SP,
    BRACKET_X0_SP,
    BRACKET_X1_SP,
    BRACKET_Y_OVERSHOOT_SP,
    CLEF_INSET,
    _clef_right,
    DEFAULT_VSA_WIDTH,
    _diatonic,
    _dots,
    _elm_is_full,
    _elm_is_half_only,
    ELM_LONG_MAX,
    ELM_LONG_MIN,
    _elm_long_width,
    _ELM_QUARTERS,
    _elm_quarters,
    _elm_x_width,
    Ev,
    _ev_by_key,
    FIRST_NOTE_AFTER_SIG_SP,
    _FLAT_PLACES,
    _font_attrs,
    FONT_FAMILY,
    GLYPH_SCALE,
    _glyph_width,
    _half_width,
    _head_name,
    _is_up,
    _key_sig_width,
    _layer_text,
    LEDGER_OVERHANG_SP,
    _ledger_positions,
    LEDGER_WIDTH_SP,
    LELAND_BRACKET_BOTTOM,
    LELAND_BRACKET_TOP,
    _lyric_text,
    LYRIC_WEIGHT,
    MEASURE_GLUE,
    MEASURE_NUMBER_BASELINE_SP,
    MEASURE_NUMBER_FONT,
    METRICS,
    MIN_BAR_CLEAR,
    MIN_CLEF_SIG_GAP,
    MIN_SIG_BAR_GAP,
    NOTE_HALF,
    _note_open,
    _NOTEHEAD_BLACK_W,
    _paint_glyph,
    _parse_do,
    _pitch_y,
    PREF_SIG_SIDE_GAP,
    _PT,
    _SHARP_PLACES,
    _shows_length,
    SIG_INNER_GAP,
    SIGN_GAP,
    SP,
    _STAFF_OF,
    _STEM_UP,
    _STEPS,
    _Svg,
    SYSTEM_BAR_WIDTH_SP,
    _system_key_ref,
    _system_preamble,
    _text_width,
    _TREBLE_MIDDLE_DIATONIC,
    UNISON_DOT_PAD,
    _VsaStripLayout,
    _whole,
)
from .eigen_svg_bogen import (  # noqa: F401
    BALKEN_DEFAULT,
    BALKEN_KEUZES,
    BOGEN_DEFAULT,
    BOGEN_KEUZES,
    BOW_HEIGHT_CLEAR_MAX_SP,
    _bow_height_clearing_obstacles,
    BOW_MID_THICK_SP,
    BOW_PAINT,
    _bow_t_at,
    _draw_slurs,
    _draw_ties,
    _draw_tuplets,
    _filled_bow,
    _interp,
    _slur_anchor,
    SLUR_BEAM_CLEAR_SP,
    SLUR_HEAD_OFF_SP,
    SLUR_HEIGHT_SP,
    SLUR_OBSTACLE_CLEAR_SP,
    _slur_obstacles,
    SLUR_SHOULDER,
    SLUR_STEM_SIDE_SP,
    SLUR_TIP_INSET_SP,
    _slur_under,
    SLUR_UNDER_HEAD_OFF_SP,
    SLUR_UNDER_LYRIC_PAD_SP,
    STOKKEN_DEFAULT,
    STOKKEN_KEUZES,
    _tie_anchor,
    TIE_HEAD_OFF_SP,
    TIE_HEAD_SIDE_SP,
    TIE_HEIGHT_SP,
    TIE_SHOULDER,
    TIE_STEM_SIDE_SP,
    _tuplet_bracket_voices,
    TUPLET_GAP_SP,
    TUPLET_HOOK_SP,
    TUPLET_LINE_SP,
    TUPLET_NUMBER_SP,
)
from .eigen_svg_koppen import (  # noqa: F401
    _is_second,
    _resolve_second_noteheads,
    _resolve_unison_noteheads,
    _second_center_separation,
    _second_dot_column_x,
    _second_offset_at,
    _second_pairs_at,
    _unison_center_separation,
    _unison_heads_compatible,
    _unison_spread_at,
)
from .eigen_svg_stokken import (  # noqa: F401
    _beam_groups,
    _beam_segments,
    _draw_flag,
    _draw_note,
    _draw_stem_line,
    _draw_stems_and_beams,
    _short_level,
    _stem_end,
    _stem_x,
)
from .eigen_svg_tekst import (  # noqa: F401
    _add_hyphen,
    _carry_hyphen_over_bar,
    _cue_bottom_baseline,
    _cue_lines,
    _draw_cues,
    _draw_extenders,
    _draw_lyrics,
    _draw_melodie_vsa,
    _draw_soprano_vsa,
    _end_cue_width,
    _extend_end_x,
    HYPHEN_BAR_CLEAR,
    HYPHEN_LINE_END_GAP,
    _hyphen_x_beside_bar,
    _is_word_final_lyric,
    _lyric_syllabic,
    _melisma_groups,
    _melody_lyric_at,
)
from .eigen_svg_tekenen import (  # noqa: F401
    _bar_gap,
    _bar_strokes,
    _draw_barline,
    _draw_bracket,
    _draw_clefs_and_signature,
    _draw_system_start_barline,
)
from .eigen_svg_kolommen import (  # noqa: F401
    _apply_accidental_clearance,
    _assign_standard_stems,
    _column_accidental_inset,
    _column_gap,
    _column_left_hang,
    _column_right_hang,
    _column_vsa_half,
    _content_right,
    _duration_min_center_gap,
    _ensure_column_clearance,
    _ensure_lyric_clearance,
    _events_for_voice,
    _fifths,
    _first_column_x,
    _layout_times,
    _lyric_width,
    _measure_visible_accidentals,
    _min_center_gap,
    _q,
    _starters_at,
)
from .eigen_svg_maten import (  # noqa: F401
    _bar_extent,
    _bar_tail,
    _column_hang,
    _e6_side_clear,
    _effective_right_bar_style,
    _measure_end,
    _measure_left_clear,
    _natural_bar_side,
    _pack_segment_balanced,
    _repack_measure_columns,
    _space_note_columns_e6,
    _spread_columns_min_plus_equal,
    _systems,
    _voice_map,
)

# Beginwaarden van de lettergrootte, als vaste getallen (voor tests en andere
# lezers). De levende waarden, die de CLI kan overschrijven, staan in METRICS.
LYRIC_PT = METRICS.LYRIC_PT
CUE_PT = METRICS.CUE_PT
LYRIC_FONT = METRICS.LYRIC_FONT
LYRIC_ASCENT = METRICS.LYRIC_ASCENT
LYRIC_DESCENT = METRICS.LYRIC_DESCENT
LYRIC_GAP = METRICS.LYRIC_GAP

EIGEN_VIEWS: tuple[str, ...] = ("notes", "vsa-notes", "vsa")
# Regelbreedte in tekening-eenheden (ongeveer CSS-pixels). Langere regels
# breken af tussen complete maten (O8). None: alleen @nieuw-systeem.
# Ruimer dan A4-kolom: getekende systemen mogen meer maten bevatten zolang
# lettergrepen leesbaar blijven (≠ MVSA soft-wrap in de bron).
# O24: balkhoogte (4 SP) / balklijnlengte als in het MuseScore-product (~0,0389).
DEFAULT_SYSTEM_WIDTH = 1270.0
# Balklijn (S7): 0,11 spatium, zwart.
STAFF_LINE_WIDTH_SP = 0.11
# Verticale gaten (S7); ruimte boven/onder lyrics kan meegroeien (stap 4 VSA).
SYSTEM_GAP = 14.0  # legacy fallback; O20 gebruikt SYSTEM_INK_GAP_MIN
TREBLE_TOP_PAD = 56.0
LYRIC_BELOW_TREBLE = 52.0
BASS_BELOW_LYRIC = 44.0
SYSTEM_BOTTOM_PAD = 12.0
# O20: verticale witruimte op werkelijke inkt (spatium).
# EHM- en ELM-strepen: even dik (factor × eenheid × vsa_stroke_mul); wit tussen
# gestapelde strepen = STACK_WIT × streepdikte (loodrecht), voor telbaarheid.
STACK_STROKE_FACTOR = 0.12
STACK_WIT = 1.5
# ELM-punt (halve lengte): doorsnede in streepdiktes (hoog en breed); een stapel
# punten houdt dezelfde witruimte als twee ELM-strepen.
ELM_DOT_SIZE = 3.0
STAFF_STRIP_GAP = 0.40 * SP
SYSTEM_INK_GAP_MIN = 1.5 * SP
STRIP_TEXT_PAD = 2.0
MEASURE_NUMBER_SIZE_SP = 1.64




def _sync_lyric_metrics() -> None:
    """Houd LYRIC_FONT/GAP/ascent gelijk met LYRIC_PT (na CLI-override)."""
    METRICS.LYRIC_FONT = METRICS.LYRIC_PT * _PT
    METRICS.LYRIC_GAP = 10.0 * (METRICS.LYRIC_PT / 13.0) * 1.25
    METRICS.LYRIC_ASCENT = 0.80 * METRICS.LYRIC_FONT
    METRICS.LYRIC_DESCENT = 0.28 * METRICS.LYRIC_FONT

class EigenSvgError(Exception):
    """Eigen SVG-export mislukt."""


def normalize_eigen_view(name: str | None) -> str:
    if name is None or not str(name).strip():
        return "notes"
    key = str(name).strip().lower()
    if key not in EIGEN_VIEWS:
        known = ", ".join(EIGEN_VIEWS)
        raise EigenSvgError(f"onbekend beeld {name!r} (verwacht: {known})")
    return key






























def _ehm_glyph(token: str) -> str:
    """``/2`` en ``\\\\2`` uit format_ehm → gestapelde strepen die de VSA-tekenaar kent."""
    prefix = ""
    body = token
    if body[:1] in {"#", "b"}:
        prefix = body[0]
        body = body[1:]
    if body in {"-", "~"}:
        base = "-" if body == "-" else "~"
    elif body.startswith("/"):
        if len(body) > 1 and body[1:].isdigit():
            n = int(body[1:])
            # O14: 1–5 als stapel; groter → één streep + cijfer (svg_glyphs).
            base = "/" * n if n <= 5 else body
        else:
            base = body
    elif body.startswith("\\"):
        if len(body) > 1 and body[1:].isdigit():
            n = int(body[1:])
            base = "\\" * n if n <= 5 else body
        else:
            base = body
    else:
        base = body
    return prefix + base


def _ehm_stack_count(glyph: str) -> int:
    """Aantal gestapelde hoogtestrepen (1…5) in een EHM-glyph."""
    body = glyph[1:] if glyph[:1] in {"#", "b"} else glyph
    if body and set(body) <= {"/"}:
        return len(body)
    if body and set(body) <= {"\\"}:
        return len(body)
    return 1


def _elm_stack_count(elm: str) -> int:
    """Aantal gestapelde lengtestrepen (``_`` / ``__``)."""
    if elm and set(elm) <= {"_"}:
        return len(elm)
    return 1




def _vsa_strip_layout(
    marks: list[tuple[int, int, str, str]],
    underlines: list[tuple[int, int, str]],
    *,
    unit: float,
    vsa_width: float,
    vsa_stroke_mul: float,
) -> _VsaStripLayout:
    """O14: strookhoogten uit de hoogste stapel in het hele stuk."""
    half_h = (float(vsa_width) / 2.0) * 0.45
    upper_stroke = max(1.0, unit * STACK_STROKE_FACTOR * vsa_stroke_mul)
    # Gestapelde EHM-strepen lopen evenwijdig en schuin: de loodrechte afstand
    # tussen hun hartlijnen is (1 + STACK_WIT)× streepdikte (wit = 1,5× streepdikte,
    # zodat zangers het aantal streepjes kunnen tellen, ook in partituren met
    # stokken en bogen); verticaal is dat gedeeld door cos(hoek).
    slope = (2.0 * half_h) / max(1.0, float(vsa_width))
    upper_gap = max(
        3.0, (1.0 + STACK_WIT) * upper_stroke * math.sqrt(1.0 + slope * slope)
    )
    max_ehm = max((_ehm_stack_count(g) for *_rest, g in marks), default=1)
    max_ehm = max(1, min(5, max_ehm))
    ehm_h = (max_ehm - 1) * upper_gap + 2.0 * half_h + upper_stroke

    lower_stroke = max(1.0, unit * STACK_STROKE_FACTOR * vsa_stroke_mul)
    lower_gap = max(1.0, (1.0 + STACK_WIT) * lower_stroke)
    max_elm = max((_elm_stack_count(e) for *_rest, e in underlines), default=1)
    max_elm = max(1, max_elm)
    elm_h = (max_elm - 1) * lower_gap + lower_stroke
    dot_d = ELM_DOT_SIZE * lower_stroke
    max_dots = max(
        (len(e) for *_rest, e in underlines if e and set(e) == {"."}), default=0
    )
    if max_dots:
        elm_h = max(
            elm_h, (max_dots - 1) * (dot_d + lower_gap - lower_stroke) + dot_d
        )
    return _VsaStripLayout(
        ehm_height=ehm_h,
        elm_height=elm_h,
        pad=STRIP_TEXT_PAD,
        upper_stack_gap=upper_gap,
        half_height=half_h,
        upper_stroke=upper_stroke,
        lower_stack_gap=lower_gap,
        lower_stroke=lower_stroke,
    )


@dataclass(frozen=True)
class _VertPack:
    """O20: stuk-brede verticale pakking (gelijke balkafstand per systeem)."""

    treble_bottom: float
    lyric_y: float
    bass_bottom: float
    height: float
    above_clear: float
    below_clear: float
    # Baseline van de translit-regel (tweede tekstlaag); None = geen translit.
    translit_y: float | None = None


def _translit_ruimte() -> float:
    """Hoogte van één extra tekstregel (translit) inclusief witruimte erboven."""
    return METRICS.LYRIC_ASCENT + METRICS.LYRIC_DESCENT + 2.0 * STRIP_TEXT_PAD


def _heeft_translit(doc: dict[str, Any]) -> bool:
    """True als minstens één lyric een tweede tekstlaag (translit) heeft."""
    for measure in doc.get("measures") or []:
        for lyric in measure.get("lyrics") or []:
            if _layer_text(lyric, "2"):
                return True
    return False


def _piece_staff_protrusions(doc: dict[str, Any]) -> tuple[float, float]:
    """O20: max uitsteek onder de bovenbalk / boven de onderbalk (hele stuk).

    Maatgevend voor de 0,75 SP-spleet: kop, punt, hulplijn (+ boogmarge).
    """
    scale = SP / 12.0
    treble_bottom = TREBLE_TOP_PAD * scale
    bass_bottom = 400.0
    bass_top = bass_bottom - 4.0 * SP
    drop = NOTE_HALF
    rise = NOTE_HALF
    slur_pad = 0.0
    for measure in doc.get("measures") or []:
        voices = _voice_map(measure)
        for letter, evs in voices.items():
            staff = _STAFF_OF.get(letter)
            if staff is None:
                continue
            bottom = treble_bottom if staff == "treble" else bass_bottom
            bottom_dia = (
                _diatonic("E", 4) if staff == "treble" else _diatonic("G", 2)
            )
            for ev in evs:
                if ev.rest or ev.spacer or ev.step is None or ev.octave is None:
                    continue
                cy, pos = _pitch_y(bottom, bottom_dia, ev.step, ev.octave)
                head_half = _half_width(_head_name(ev))
                head_lo = cy + head_half
                head_hi = cy - head_half
                if "." in (ev.elm or ""):
                    head_lo += 2.5
                    head_hi -= 1.0
                if staff == "treble":
                    drop = max(drop, head_lo - treble_bottom)
                    if letter == "A" or ev.stem_up is False:
                        # O21: alt-stok omlaag minimaal 2,5 SP vanaf nootcentrum
                        # (O38: ook een eenstemmige stok omlaag).
                        drop = max(drop, (cy + ALT_TENOR_STEM_MIN) - treble_bottom)
                    for lp in _ledger_positions(pos):
                        ly = treble_bottom - lp * (SP / 2.0)
                        drop = max(drop, ly + 1.0 - treble_bottom)
                else:
                    rise = max(rise, bass_top - head_hi)
                    if ev.marks.get("caesura"):
                        rise = max(rise, 1.0 * SP)
                    if ev.marks.get("breath"):
                        rise = max(rise, 1.8 * SP)
                    if letter == "T":
                        # O21: tenor-stok omhoog minimaal 2,5 SP vanaf nootcentrum.
                        rise = max(rise, bass_top - (cy - ALT_TENOR_STEM_MIN))
                    for lp in _ledger_positions(pos):
                        ly = bass_bottom - lp * (SP / 2.0)
                        rise = max(rise, bass_top - (ly - 1.0))
    return drop + slur_pad, rise + slur_pad


def _vert_pack_o20(
    *,
    show_music: bool,
    show_vsa: bool,
    strip: _VsaStripLayout | None,
    drop: float,
    rise: float,
    translit: bool = False,
) -> _VertPack:
    """O20: lyric/balkposities uit stuk-brede protrusions + strook (of zonder).

    ``translit``: er komt een tweede tekstregel onder de brontekst (en onder
    de ELM-strook bij VSA-beelden); daar wordt ruimte voor gereserveerd.
    """
    extra = _translit_ruimte() if translit else 0.0
    scale = SP / 12.0
    treble_bottom = TREBLE_TOP_PAD * scale
    target = STAFF_STRIP_GAP + (1.0 if show_vsa else 0.0)
    if not show_music:
        lyric_y = 72.0 * scale
        if show_vsa and strip is not None:
            lyric_y = max(
                lyric_y,
                treble_bottom + strip.above_lyric_clear,
            )
            height = lyric_y + strip.below_lyric_clear + 24.0 + extra
            return _VertPack(
                treble_bottom=treble_bottom,
                lyric_y=lyric_y,
                bass_bottom=lyric_y,
                height=height,
                above_clear=strip.above_lyric_clear,
                below_clear=strip.below_lyric_clear,
                translit_y=(
                    lyric_y + strip.below_lyric_clear + STRIP_TEXT_PAD + METRICS.LYRIC_ASCENT
                    if translit
                    else None
                ),
            )
        return _VertPack(
            treble_bottom=treble_bottom,
            lyric_y=lyric_y,
            bass_bottom=lyric_y,
            height=lyric_y + 40.0 * scale,
            above_clear=28.0,
            below_clear=12.0,
        )
    if show_vsa and strip is not None:
        # ehm_top = bovenrand strook; anker/lyric zo dat geschilderde EHM daar begint
        # (ehm_height bevat extra stroke — die niet nóg eens onder de top zetten).
        ehm_top = treble_bottom + drop + target
        lyric_y = (
            ehm_top
            + strip.ehm_height
            - strip.upper_stroke
            + strip.pad
            + strip.text_ascent
        )
        elm_top = lyric_y + strip.text_descent + strip.pad
        # Anker = lijncentrum; onderkant ≈ anker + stroke/2 → niet volle elm_height
        # onder de bovenrand stapelen.
        elm_bot = elm_top + strip.elm_height - 0.5 * strip.lower_stroke
        # De onderrand van de ELM-inkt ligt een halve lijndikte onder elm_bot; zo houdt
        # de spleet naar de bas gelijke tred met de dikte (voorheen vast 1,4 bij 3,4).
        lower_ink_pad = max(0.0, 0.5 * strip.lower_stroke - 0.29)
        translit_y = elm_bot + STRIP_TEXT_PAD * 2.0 + METRICS.LYRIC_ASCENT if translit else None
        bass_top = elm_bot + target + rise + lower_ink_pad + extra
        bass_bottom = bass_top + 4.0 * SP
        # O20: meet op buitenranden van inkt incl. lijndikte en stokuiteinden.
        # _stem_end clipt op lyric_y ± *_clear; kies die grens zo dat
        # stem-inkt (stroke/2) nog ~0,75 SP buiten de strook blijft.
        stem_stroke = 1.0
        stem_margin_top = 2.5
        stem_margin_bottom = 1.9
        above_clear = (
            strip.above_lyric_clear
            + target
            + stem_margin_top
            + (stem_stroke / 2.0)
            - strip.upper_stroke
        )
        below_clear = (
            strip.below_lyric_clear
            + target
            + stem_margin_bottom
            + (stem_stroke / 2.0)
            - (strip.lower_stroke / 2.0)
        )
        height = bass_bottom + 2.0 * SP + SYSTEM_BOTTOM_PAD * scale
        return _VertPack(
            treble_bottom=treble_bottom,
            lyric_y=lyric_y,
            bass_bottom=bass_bottom,
            height=height,
            above_clear=above_clear,
            below_clear=below_clear + extra,
            translit_y=translit_y,
        )
    # notes: geen lege VSA-strook
    text_top = treble_bottom + drop + target
    lyric_y = text_top + METRICS.LYRIC_ASCENT
    bass_top = lyric_y + METRICS.LYRIC_DESCENT + target + rise + extra
    bass_bottom = bass_top + 4.0 * SP
    height = bass_bottom + 2.0 * SP + SYSTEM_BOTTOM_PAD * scale
    return _VertPack(
        treble_bottom=treble_bottom,
        lyric_y=lyric_y,
        bass_bottom=bass_bottom,
        height=height,
        above_clear=METRICS.LYRIC_ASCENT + STRIP_TEXT_PAD,
        below_clear=METRICS.LYRIC_DESCENT + STRIP_TEXT_PAD + extra,
        translit_y=(
            lyric_y + METRICS.LYRIC_DESCENT + STRIP_TEXT_PAD * 2.0 + METRICS.LYRIC_ASCENT
            if translit
            else None
        ),
    )


def _token_moves(token: str) -> bool:
    """Een kale ``-`` of ``~`` is geen zichtbare VSA-streep."""
    body = token[1:] if token[:1] in {"#", "b"} else token
    return body not in {"-", "~", ""}




def _eenstemmig(doc: dict[str, Any]) -> bool:
    """O35: geen noten of rusten in alt, tenor en bas → één notenbalk."""
    return not any(
        (measure.get("voices") or {}).get(letter)
        for measure in doc.get("measures") or []
        for letter in ("A", "T", "B")
    )


def _melodie_voice(doc: dict[str, Any]) -> str:
    """Melodiestem uit Score-IR ``meta.melodie`` (default ``S``; §4.2 / stap 4)."""
    raw = (doc.get("meta") or {}).get("melodie", "S")
    letter = str(raw or "S").strip()[:1].upper()
    return letter if letter in {"S", "A", "T", "B"} else "S"


def soprano_vsa_plan(
    doc: dict[str, Any],
) -> tuple[list[tuple[int, int, str, str]], list[tuple[int, int, str]]]:
    """Zichtbare VSA van de melodiestem en onderstrepingen.

    Stem: ``meta.melodie`` (default S). Een liggende ``-`` komt alleen in
    beeld binnen een melisma dat ook een stijgende of dalende streep heeft
    (``-&/`` of ``-&\\``). Een onderstreping staat op de nootpositie waar de
    bron een lengteteken heeft. Bij «lu_&~&~&_» zijn dat de eerste en de
    laatste noot.
    """
    voice = _melodie_voice(doc)
    ctx = doc.get("pitchContext") or {}
    do = _parse_do(str(ctx.get("do") or "F4"))
    mode = str(ctx.get("mode") or "major")
    intervals = _SCALE_INTERVALS.get(mode, _SCALE_INTERVALS["major"])
    prev: int | None = None
    marks: list[tuple[int, int, str, str]] = []
    underlines: list[tuple[int, int, str]] = []
    before_volta: int | None = None  # O34: toon vóór de eerste volta
    at_to_coda: int | None = None  # O34: toon bij To Coda
    for measure_i, measure in enumerate(doc.get("measures") or []):
        ending = str((measure.get("ending") or {}).get("start") or "")
        if ending:
            if ending.split(",")[0].strip() == "1":
                before_volta = prev
            elif before_volta is not None:
                prev = before_volta
        navigation = measure.get("navigation") or []
        if "coda" in navigation and at_to_coda is not None:
            prev = at_to_coda
        events = _events_for_voice(
            list((measure.get("voices") or {}).get(voice) or []), voice
        )
        pitched: list[tuple[Ev, str, str]] = []
        for ev in events:
            if ev.step is None or ev.octave is None:
                continue
            pitch = Pitch(step=ev.step, octave=ev.octave, alter=ev.alter)
            degree, _chrom = pitch_to_degree_and_chrom(do, pitch, intervals)
            token = "-" if prev is None else format_ehm(prev, pitch, do, intervals)
            prev = degree
            pitched.append((ev, token, _ehm_glyph(token)))
            if "to_coda" in navigation:
                at_to_coda = prev
            if not ev.spacer and not ev.rest and _shows_length(ev.elm):
                underlines.append((measure_i, ev.index, ev.elm))
        group: list[tuple[Ev, str, str]] = []
        groups: list[list[tuple[Ev, str, str]]] = []
        for item in pitched:
            if item[0].lyric_index is not None and group:
                groups.append(group)
                group = []
            group.append(item)
        if group:
            groups.append(group)
        for grouped in groups:
            if any(_token_moves(token) for _ev, token, _glyph in grouped):
                for ev, token, glyph in grouped:
                    marks.append((measure_i, ev.index, token, glyph))
    return marks, underlines


def soprano_vsa_tokens(doc: dict[str, Any]) -> list[tuple[int, str, str]]:
    """Zichtbare VSA-strepen van de melodiestem, in leesvolgorde."""
    marks, _underlines = soprano_vsa_plan(doc)
    return [(index, token, glyph) for _measure_i, index, token, glyph in marks]








































































def _cx(x_at: dict[float, float], ev: Ev) -> float:
    return x_at[ev.start]


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _font_face_css(
    *,
    family: str,
    path: Path,
    style: str = "normal",
    weight: str = "400",
    fmt: str,
) -> str:
    if not path.is_file():
        return ""
    payload = base64.b64encode(path.read_bytes()).decode("ascii")
    mime = "font/woff2" if fmt == "woff2" else "font/otf"
    return (
        "@font-face{"
        f"font-family:'{family}';"
        f"font-style:{style};"
        f"font-weight:{weight};"
        f"src:url(data:{mime};base64,{payload}) format('{fmt}');"
        "}"
    )


def _font_css(
    *, italic: bool = False, semibold: bool = False, cyrillic: bool = False
) -> str:
    """Embed Source Sans 3 (lyrics) en de maatcijfers (uit Edwin Italic) in het SVG.

    ``italic`` / ``semibold``: alleen als het blad zulke tekst bevat (O31/O32).
    ``cyrillic``: alleen als er Cyrillische tekst op het blad staat.
    """
    root = _repo_root()
    faces: list[str] = []
    for candidate in (
        root / "assets" / "fonts" / "source-sans-3" / "source-sans-3-400.woff2",
        Path.cwd() / "assets" / "fonts" / "source-sans-3" / "source-sans-3-400.woff2",
    ):
        css = _font_face_css(
            family=FONT_FAMILY, path=candidate, style="normal", fmt="woff2"
        )
        if css:
            faces.append(css)
            break
    for wanted, name, style, weight in (
        (italic, "source-sans-3-400-italic.woff2", "italic", "400"),
        (semibold, "source-sans-3-600.woff2", "normal", "600"),
    ):
        if not wanted:
            continue
        css = _font_face_css(
            family=FONT_FAMILY,
            path=root / "assets" / "fonts" / "source-sans-3" / name,
            style=style,
            weight=weight,
            fmt="woff2",
        )
        if css:
            faces.append(css)
    if cyrillic:
        for wanted, name, style, weight in (
            (True, "source-sans-3-cyrillic-400.woff2", "normal", "400"),
            (italic, "source-sans-3-cyrillic-400-italic.woff2", "italic", "400"),
            (semibold, "source-sans-3-cyrillic-600.woff2", "normal", "600"),
        ):
            if not wanted:
                continue
            css = _font_face_css(
                family=FONT_FAMILY,
                path=root / "assets" / "fonts" / "source-sans-3" / name,
                style=style,
                weight=weight,
                fmt="woff2",
            )
            if css:
                # Na de latijnse letters, alleen voor het Cyrillische blok.
                faces.append(css[:-1] + "unicode-range:U+0400-052F;}")
    for candidate in (
        root / "assets" / "fonts" / "edwin" / "VsaMaatcijfers-Italic.woff2",
        Path.cwd() / "assets" / "fonts" / "edwin" / "VsaMaatcijfers-Italic.woff2",
    ):
        css = _font_face_css(
            family=MEASURE_NUMBER_FONT,
            path=candidate,
            style="italic",
            fmt="woff2",
        )
        if css:
            faces.append(css)
            break
    if not faces:
        return ""
    return "<defs><style><![CDATA[" + "".join(faces) + "]]></style></defs>"






























def render_score_ir_svg(
    doc: dict[str, Any],
    *,
    view: str = "notes",
    lyric_pt: float | None = None,
    cue_pt: float | None = None,
    system_width: float | None = DEFAULT_SYSTEM_WIDTH,
    slur_voices: frozenset[str] | None = None,
    vsa_width: float = DEFAULT_VSA_WIDTH,
    vsa_em_mul: float = 1.0,
    vsa_stroke_mul: float = 1.9,
    vsa_length_mul: float = 1.75,
    bogen: str = "boven",
    stokken: str = "omhoog",
    balken: str = "tel",
) -> str:
    """Teken Score-IR. ``view`` is ``notes``, ``vsa-notes`` of ``vsa``.

    ``bogen`` (O38, alleen eenstemmig): ``boven`` (default hier; meerstemmig
    altijd), ``auto`` (onder als daar ruimte is) of ``onder`` (altijd onder;
    de tekst schuift zo nodig omlaag) of ``standaard`` (O38: aan de kant
    van de koppen, dus tegenover de stokken).

    ``stokken`` (O38, alleen eenstemmig): ``omhoog`` (default hier) of
    ``standaard`` (per noot: onder de middelste lijn omhoog, anders omlaag).

    ``balken`` (O40, alleen eenstemmig): ``tel`` (default hier) of
    ``lettergreep`` (balk alleen binnen een melisma, anders vlag).

    ``system_width`` is de regelbreedte (afbreken tussen complete maten).
    ``None`` breekt alleen op ``@nieuw-systeem``.
    Bij VSA-beelden blijven A/T-melismabogen standaard weg (alleen S/B),
    tenzij ``slur_voices`` expliciet is gezet. ``vsa_*`` stuurt dikte/lengte.
    """
    if doc.get("format") != "score-ir":
        raise EigenSvgError("verwacht format score-ir")
    chosen = normalize_eigen_view(view)
    saved = (METRICS.LYRIC_PT, METRICS.CUE_PT, METRICS.LYRIC_FONT, METRICS.LYRIC_GAP)
    if lyric_pt is not None:
        METRICS.LYRIC_PT = float(lyric_pt)
        _sync_lyric_metrics()
    if cue_pt is not None:
        METRICS.CUE_PT = float(cue_pt)
    try:
        return _render_score_ir_svg(
            doc,
            chosen,
            system_width=system_width,
            slur_voices=slur_voices,
            vsa_width=vsa_width,
            vsa_em_mul=vsa_em_mul,
            vsa_stroke_mul=vsa_stroke_mul,
            vsa_length_mul=vsa_length_mul,
            bogen=bogen,
            stokken=stokken,
            balken=balken,
        )
    finally:
        METRICS.LYRIC_PT, METRICS.CUE_PT, METRICS.LYRIC_FONT, METRICS.LYRIC_GAP = saved


# O39: zoekbereik voor ``systemen`` (regelbreedte in tekening-eenheden).
SYSTEMEN_MIN_WIDTH = 400.0
SYSTEMEN_MAX_WIDTH = 6000.0


def _count_systems(svg: str) -> int:
    return svg.count('<g class="system"')


def render_score_ir_svg_systemen(doc: dict[str, Any], systemen: int, **kw: Any) -> str:
    """O39: teken met de kleinste regelbreedte die hoogstens ``systemen`` systemen geeft.

    Kleinste breedte = grootste weergave. Lukt precies dat aantal niet (een
    ``@nieuw-systeem`` dwingt meer af, of het stuk heeft minder maten), dan
    komt het dichtstbijzijnde haalbare aantal.
    """
    if systemen < 1:
        raise EigenSvgError("systemen moet minstens 1 zijn")
    def teken(width: float) -> tuple[str, int]:
        svg = render_score_ir_svg(doc, system_width=width, **kw)
        return svg, _count_systems(svg)

    lo, hi = SYSTEMEN_MIN_WIDTH, SYSTEMEN_MAX_WIDTH
    best_svg, best_n = teken(hi)
    if best_n > systemen:
        return best_svg
    low_svg, low_n = teken(lo)
    if low_n <= systemen:
        return low_svg
    for _ in range(14):
        mid = (lo + hi) / 2.0
        svg, n = teken(mid)
        if n <= systemen:
            hi, best_svg, best_n = mid, svg, n
        else:
            lo = mid
        if hi - lo < 4.0:
            break
    return best_svg


def _without_note_marks(doc: dict[str, Any]) -> dict[str, Any]:
    """Kopie zonder uitvoeringsaanwijzingen op de noten."""
    measures = [
        {
            **measure,
            "voices": {
                letter: [
                    {k: v for k, v in ev.items() if k != "marks"} for ev in evs or []
                ]
                for letter, evs in (measure.get("voices") or {}).items()
            },
        }
        for measure in doc.get("measures") or []
    ]
    return {**doc, "measures": measures}


def _render_score_ir_svg(
    doc: dict[str, Any],
    chosen: str,
    *,
    system_width: float | None,
    slur_voices: frozenset[str] | None = None,
    vsa_width: float = DEFAULT_VSA_WIDTH,
    vsa_em_mul: float = 1.0,
    vsa_stroke_mul: float = 1.9,
    vsa_length_mul: float = 1.75,
    bogen: str = "boven",
    stokken: str = "omhoog",
    balken: str = "tel",
) -> str:
    if bogen not in BOGEN_KEUZES:
        raise EigenSvgError(f"bogen {bogen!r} onbekend; kies uit {', '.join(BOGEN_KEUZES)}")
    if stokken not in STOKKEN_KEUZES:
        raise EigenSvgError(
            f"stokken {stokken!r} onbekend; kies uit {', '.join(STOKKEN_KEUZES)}"
        )
    eenstemmig = chosen != "vsa" and _eenstemmig(doc)
    modus = bogen if eenstemmig else "boven"
    if balken not in BALKEN_KEUZES:
        raise EigenSvgError(f"balken {balken!r} onbekend; kies uit {', '.join(BALKEN_KEUZES)}")
    extra: dict[str, str] = {}
    if eenstemmig and stokken == "standaard":
        extra["_stokken"] = "standaard"
    if eenstemmig and balken == "lettergreep":
        extra["_balken"] = "lettergreep"
    if extra:
        # O38/O40: _voice_map leest deze markeringen, zodat breedte,
        # O20-ruimte en tekenen dezelfde stokken en balken zien.
        doc = {
            **doc,
            "measures": [{**m, **extra} for m in doc.get("measures") or []],
        }
    kw = dict(
        system_width=system_width,
        slur_voices=slur_voices,
        vsa_width=vsa_width,
        vsa_em_mul=vsa_em_mul,
        vsa_stroke_mul=vsa_stroke_mul,
        vsa_length_mul=vsa_length_mul,
    )
    # O38: eerst tekenen en meten hoe ver een boog of tie onder de koppen
    # in de tekst-/VSA-strook steekt; dan die ruimte (stukbreed, O20) erbij.
    overloop: list[float] = []
    svg = _render_score_ir_pass(doc, chosen, bogen_modus=modus, overloop=overloop, **kw)
    if not overloop:
        return svg
    extra = max(overloop) + SLUR_UNDER_LYRIC_PAD_SP * SP
    return _render_score_ir_pass(doc, chosen, bogen_modus=modus, extra_drop=extra, **kw)


def _render_score_ir_pass(
    doc: dict[str, Any],
    chosen: str,
    *,
    system_width: float | None,
    slur_voices: frozenset[str] | None = None,
    vsa_width: float = DEFAULT_VSA_WIDTH,
    vsa_em_mul: float = 1.0,
    vsa_stroke_mul: float = 1.9,
    vsa_length_mul: float = 1.75,
    bogen_modus: str = "boven",
    overloop: list[float] | None = None,
    extra_drop: float = 0.0,
) -> str:
    if chosen == "vsa":
        doc = _without_note_marks(doc)  # O26: ook geen ruimte reserveren
    marks, underlines = soprano_vsa_plan(doc)
    melodie = _melodie_voice(doc)
    chunks: list[str] = []
    width = 240.0
    show_music = chosen != "vsa"
    show_vsa = chosen != "notes"
    pack_vsa = float(vsa_width) if show_vsa else 0.0
    unit = max(6.0, METRICS.LYRIC_PT * 0.40)
    strip = (
        _vsa_strip_layout(
            marks,
            underlines,
            unit=unit,
            vsa_width=float(vsa_width),
            vsa_stroke_mul=vsa_stroke_mul,
        )
        if show_vsa
        else None
    )
    # O20: stuk-brede protrusions → vaste balkafstand in elk systeem.
    drop, rise = _piece_staff_protrusions(doc) if show_music else (0.0, 0.0)
    drop += extra_drop
    vert = _vert_pack_o20(
        show_music=show_music,
        show_vsa=show_vsa,
        strip=strip,
        drop=drop,
        rise=rise,
    )
    # Translit: alleen systemen die ook echt een translit-regel hebben krijgen
    # de extra regelruimte (bij gedeeltelijke translit, bv. alleen ksl→Latn,
    # blijven de andere systemen compact).
    vert_translit = (
        _vert_pack_o20(
            show_music=show_music,
            show_vsa=show_vsa,
            strip=strip,
            drop=drop,
            rise=rise,
            translit=True,
        )
        if _heeft_translit(doc)
        else vert
    )
    groups = _systems(
        list(doc.get("measures") or []),
        system_width=system_width,
        show_music=show_music,
        fifths=_fifths(doc),
        vsa_width=pack_vsa,
    )
    # O4/S7/L5: alle systemen (ook de laatste) rekken tot bladbreedte.
    margin = 24.0
    natural: list[tuple[list[tuple[int, dict[str, Any]]], float]] = []
    draw_kw = dict(
        slur_voices=slur_voices,
        melodie=melodie,
        vsa_width=vsa_width,
        vsa_em_mul=vsa_em_mul,
        vsa_stroke_mul=vsa_stroke_mul,
        vsa_length_mul=vsa_length_mul,
        vsa_strip=strip,
        bogen_modus=bogen_modus,
        overloop=overloop,
    )

    def _kw(group: list[tuple[int, dict[str, Any]]]) -> dict[str, Any]:
        heeft = _heeft_translit({"measures": [m for _i, m in group]})
        return {**draw_kw, "vert": vert_translit if heeft else vert}

    for group in groups:
        staff_end, _system_h, _body, _ink_top, _ink_bot = _render_system(
            doc,
            indexed=group,
            view=chosen,
            vsa_marks=marks,
            vsa_underlines=underlines,
            target_width=None,
            **_kw(group),
        )
        natural.append((group, staff_end))
    # O4: bladbreedte = ruimste natuurlijke systeem; met --system-width minstens die regel.
    page_end = max((w for _g, w in natural), default=width)
    if system_width is not None:
        page_end = max(page_end, float(system_width))

    def _stretch_target(natural_end: float, page: float) -> float | None:
        if abs(natural_end - page) < 0.5:
            return None
        return page

    rendered: list[tuple[float, float, str, float, float]] = []
    for group, natural_end in natural:
        staff_end, system_h, body, ink_top, ink_bot = _render_system(
            doc,
            indexed=group,
            view=chosen,
            vsa_marks=marks,
            vsa_underlines=underlines,
            target_width=_stretch_target(natural_end, page_end),
            **_kw(group),
        )
        rendered.append((staff_end, system_h, body, ink_top, ink_bot))
    grown = max((end for end, _h, _b, _it, _ib in rendered), default=page_end)
    if grown > page_end + 0.5:
        page_end = grown
        rendered = []
        for group, natural_end in natural:
            staff_end, system_h, body, ink_top, ink_bot = _render_system(
                doc,
                indexed=group,
                view=chosen,
                vsa_marks=marks,
                vsa_underlines=underlines,
                target_width=_stretch_target(natural_end, page_end),
                **_kw(group),
            )
            rendered.append((staff_end, system_h, body, ink_top, ink_bot))
    # O20: systeemspleet op werkelijke inkt (≥ 1,5 SP).
    y = 0.0
    prev_ink_bot: float | None = None
    for staff_end, _system_h, body, ink_top, ink_bot in rendered:
        if prev_ink_bot is None:
            place_y = max(0.0, -ink_top)
        else:
            place_y = prev_ink_bot + SYSTEM_INK_GAP_MIN - ink_top
        # data-top/data-bottom: inktgrenzen op het blad, zodat een PDF-bouwer
        # alleen tussen twee systemen snijdt (O37).
        chunks.append(
            f'<g class="system" transform="translate(0,{place_y:.1f})" '
            f'data-top="{place_y + ink_top:.1f}" '
            f'data-bottom="{place_y + ink_bot:.1f}">{body}</g>'
        )
        width = max(width, staff_end + margin, page_end + margin)
        prev_ink_bot = place_y + ink_bot
        y = prev_ink_bot
    height = max(y, 80.0)
    title = html.escape(str((doc.get("meta") or {}).get("title") or "partituur"))
    body_text = "".join(chunks)
    italic = 'class="direction-words"' in body_text
    semibold = 'font-weight="600"' in body_text
    cyrillic = any("\u0400" <= ch <= "\u052f" for ch in body_text)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.1f} {height:.1f}" '
        f'width="{width:.0f}" height="{height:.0f}" '
        f'preserveAspectRatio="xMinYMin meet" role="img" data-view="{chosen}">\n'
        f"<title>{title}</title>\n"
        f"{_font_css(italic=italic, semibold=semibold, cyrillic=cyrillic)}\n"
        f'<rect class="page" x="0" y="0" width="{width:.1f}" height="{height:.1f}" fill="white"/>\n'
        + "\n".join(chunks)
        + "\n</svg>\n"
    )


def _system_shared_bar_side(
    prepared: list[tuple[dict[str, Any], dict[str, list[Ev]], dict[float, float], float, float]],
) -> float:
    """O6: ≈½ gemiddelde nootafstand over alle maten van dit systeem."""
    gaps: list[float] = []
    for _m, _v, x_at, _o, _e in prepared:
        starts = sorted(x_at.keys())
        for i in range(len(starts) - 1):
            gaps.append(x_at[starts[i + 1]] - x_at[starts[i]])
    if not gaps:
        return max(MIN_BAR_CLEAR, BAR_PAD)
    return max(MIN_BAR_CLEAR, 0.5 * (sum(gaps) / len(gaps)))


def _ehm_indices_for_measure(
    measure_id: int,
    vsa_marks: list[tuple[int, int, str, str]] | None,
) -> frozenset[int] | None:
    """Zichtbare EHM-indices in één maat; ``None`` als er geen plan is."""
    if vsa_marks is None:
        return None
    return frozenset(
        index for mi, index, _token, _glyph in vsa_marks if mi == measure_id
    )


def _apply_shared_bar_sides(
    prepared: list[tuple[dict[str, Any], dict[str, list[Ev]], dict[float, float], float, float]],
    *,
    fifths: int,
    vsa_width: float,
    measure_ids: list[int],
    last_measure_index: int,
    vsa_marks: list[tuple[int, int, str, str]] | None = None,
    melodie: str = "S",
) -> list[tuple[dict[str, Any], dict[str, list[Ev]], dict[float, float], float, float]]:
    """O6: zet L=R=shared per maatstreep; O17 pin op eerste maat links."""
    if not prepared:
        return prepared
    shared = _system_shared_bar_side(prepared)
    out: list[
        tuple[dict[str, Any], dict[str, list[Ev]], dict[float, float], float, float]
    ] = []
    for index, (measure, voices, x_at, origin, m_end) in enumerate(prepared):
        lyrics = list(measure.get("lyrics") or [])
        visible = _measure_visible_accidentals(
            voices, fifths=fifths
        )
        ehm = _ehm_indices_for_measure(measure_ids[index], vsa_marks)
        right_style = _effective_right_bar_style(
            measure,
            measure_index=measure_ids[index],
            last_index=last_measure_index,
        )
        tail = _bar_tail(right_style)
        right_bar = m_end - tail
        pin_left = (
            _measure_left_clear(
                voices,
                lyrics,
                x_at,
                origin,
                visible=visible,
                vsa_width=vsa_width,
                ehm_indices=ehm,
                melodie=melodie,
            )
            if index == 0
            else shared
        )
        new_x, _fitted = _repack_measure_columns(
            x_at,
            origin=origin,
            right_bar=right_bar,
            voices=voices,
            lyrics=lyrics,
            visible=visible,
            vsa_width=vsa_width,
            allow_widen=False,
            fixed_left_clear=pin_left,
            fixed_right_clear=shared,
            ehm_indices=ehm,
            melodie=melodie,
        )
        out.append((measure, voices, new_x, origin, m_end))
    return out


def _stretch_system_to_width(
    prepared: list[tuple[dict[str, Any], dict[str, list[Ev]], dict[float, float], float, float]],
    *,
    content_start: float,
    natural_end: float,
    target_end: float,
    fifths: int = 0,
    measure_ids: list[int] | None = None,
    last_measure_index: int = -1,
    vsa_width: float = 0.0,
    vsa_marks: list[tuple[int, int, str, str]] | None = None,
    melodie: str = "S",
) -> tuple[
    list[tuple[dict[str, Any], dict[str, list[Ev]], dict[float, float], float, float]],
    float,
]:
    """O4: rek maten uit tot bladbreedte; O6 L=R eerst vast (gedeelde S), dan noten."""
    del content_start
    if target_end <= natural_end + 0.5 or not prepared:
        return prepared, natural_end
    ids = list(measure_ids or range(len(prepared)))
    shared = _system_shared_bar_side(prepared)
    extra = target_end - natural_end
    widths = [max(1.0, m_end - origin) for _m, _v, _x, origin, m_end in prepared]
    total_w = sum(widths) or 1.0
    out: list[tuple[dict[str, Any], dict[str, list[Ev]], dict[float, float], float, float]] = []
    acc = 0.0
    for index, (measure, voices, x_at, origin, m_end) in enumerate(prepared):
        share = extra * (widths[index] / total_w)
        new_origin = origin + acc
        new_end = m_end + acc + share
        right_style = _effective_right_bar_style(
            measure, measure_index=ids[index], last_index=last_measure_index
        )
        tail = _bar_tail(right_style)
        right_bar = new_end - tail
        lyrics = list(measure.get("lyrics") or [])
        visible = _measure_visible_accidentals(voices, fifths=fifths)
        ehm = _ehm_indices_for_measure(ids[index], vsa_marks)
        # O17: eerste maat houdt natuurlijke linker spleet; overige L=R=shared.
        pin = (
            _measure_left_clear(
                voices,
                lyrics,
                x_at,
                origin,
                visible=visible,
                vsa_width=vsa_width,
                ehm_indices=ehm,
                melodie=melodie,
            )
            if index == 0
            else shared
        )
        shifted = {t: cx + acc for t, cx in x_at.items()}
        new_x_at, _fitted = _repack_measure_columns(
            shifted,
            origin=new_origin,
            right_bar=right_bar,
            voices=voices,
            lyrics=lyrics,
            visible=visible,
            vsa_width=vsa_width,
            allow_widen=False,
            fixed_left_clear=pin,
            fixed_right_clear=shared,
            ehm_indices=ehm,
            melodie=melodie,
        )
        new_end = right_bar + tail
        out.append((measure, voices, new_x_at, new_origin, new_end))
        acc += share
    if out:
        measure, voices, x_at, origin, old_end = out[-1]
        right_style = _effective_right_bar_style(
            measure, measure_index=ids[-1], last_index=last_measure_index
        )
        tail = _bar_tail(right_style)
        lyrics = list(measure.get("lyrics") or [])
        visible = _measure_visible_accidentals(voices, fifths=fifths)
        ehm = _ehm_indices_for_measure(ids[-1], vsa_marks)
        end = max(old_end, target_end)
        right_bar = end - tail
        pin_last = (
            _measure_left_clear(
                voices,
                lyrics,
                x_at,
                origin,
                visible=visible,
                vsa_width=vsa_width,
                ehm_indices=ehm,
                melodie=melodie,
            )
            if len(out) == 1
            else shared
        )
        x_at, _fitted = _repack_measure_columns(
            x_at,
            origin=origin,
            right_bar=right_bar,
            voices=voices,
            lyrics=lyrics,
            visible=visible,
            vsa_width=vsa_width,
            allow_widen=False,
            fixed_left_clear=pin_last,
            fixed_right_clear=shared,
            ehm_indices=ehm,
            melodie=melodie,
        )
        out[-1] = (measure, voices, x_at, origin, end)
        return out, end
    return out, target_end


def _render_system(
    doc: dict[str, Any],
    *,
    indexed: list[tuple[int, dict[str, Any]]],
    view: str,
    vsa_marks: list[tuple[int, int, str, str]],
    vsa_underlines: list[tuple[int, int, str]],
    target_width: float | None = None,
    slur_voices: frozenset[str] | None = None,
    melodie: str = "S",
    vsa_width: float = DEFAULT_VSA_WIDTH,
    vsa_em_mul: float = 1.0,
    vsa_stroke_mul: float = 1.9,
    vsa_length_mul: float = 1.75,
    vsa_strip: _VsaStripLayout | None = None,
    vert: _VertPack | None = None,
    bogen_modus: str = "boven",
    overloop: list[float] | None = None,
) -> tuple[float, float, str, float, float]:
    """Eén systeem. Kale VSA slaat de notenbalk over.

    ``target_width`` (O4): rek dit systeem uit tot die eind-x (staffrechts).
    ``vsa_strip`` (O14): stuk-brede strookhoogte, gelijk in elk systeem.
    ``vert`` (O20): stuk-brede verticale pakking.
    Geeft ``(width, height, body, ink_top, ink_bottom)``.
    """
    show_music = view != "vsa"
    show_vsa = view != "notes"
    pack_vsa = float(vsa_width) if show_vsa else 0.0
    voice = melodie if melodie in {"S", "A", "T", "B"} else "S"
    # VSA-beeld: bogen van niet-melodie middenstemmen kruisen de strepen;
    # standaard melodiestem + bas.
    if show_vsa and slur_voices is None:
        slur_voices = frozenset({voice, "B"})
    fifths = _fifths(doc)
    svg = _Svg()
    unit = max(6.0, METRICS.LYRIC_PT * 0.40)
    strip = vsa_strip
    if show_vsa and strip is None:
        strip = _vsa_strip_layout(
            vsa_marks,
            vsa_underlines,
            unit=unit,
            vsa_width=float(vsa_width),
            vsa_stroke_mul=vsa_stroke_mul,
        )
    upper_gap_factor = (
        strip.upper_stack_gap / unit if strip is not None else 0.46
    )
    glyphs = SVGGlyphRenderer(
        unit=unit,
        upper_width_factor=1.0,
        lower_width_factor=1.0,
        upper_stroke_width_factor=STACK_STROKE_FACTOR * vsa_stroke_mul,
        lower_stroke_width_factor=STACK_STROKE_FACTOR * vsa_stroke_mul,
        lower_stack_gap_factor=(1.0 + STACK_WIT) * STACK_STROKE_FACTOR * vsa_stroke_mul,
        upper_stack_gap_factor=upper_gap_factor,
        upper_color="#b86e00",
        # O13: ELM mag tot ELM_LONG_MAX; EHM blijft vsa_width (O15) per aanroep.
        glyph_width_cap=float(max(vsa_width, ELM_LONG_MAX)),
        dot_size_factor=ELM_DOT_SIZE,
    )

    if vert is None:
        drop, rise = (0.0, 0.0)
        if show_music:
            drop, rise = _piece_staff_protrusions(doc)
        vert = _vert_pack_o20(
            show_music=show_music,
            show_vsa=show_vsa,
            strip=strip,
            drop=drop,
            rise=rise,
            translit=_heeft_translit(doc),
        )
    treble_bottom = vert.treble_bottom
    lyric_y = vert.lyric_y
    bass_bottom = vert.bass_bottom
    height = vert.height
    above_clear = vert.above_clear
    below_clear = vert.below_clear
    solo = show_music and _eenstemmig(doc)
    if solo:
        # O35: maatstrepen en inktgrens eindigen bij de enige balk.
        bass_bottom = treble_bottom
    staff_bottom = {"treble": treble_bottom, "bass": bass_bottom}
    if solo:
        del staff_bottom["bass"]
    bottom_dia = {"treble": _diatonic("E", 4), "bass": _diatonic("G", 2)}

    measures = [measure for _index, measure in indexed]
    measure_ids = [index for index, _measure in indexed]
    left = 36.0 if show_music else 16.0
    if show_music:
        content_start, sig_left = _system_preamble(left, fifths=fifths)
    else:
        content_start, sig_left = left + 8.0, None
    x = content_start
    end_x = x

    prepared: list[tuple[dict[str, Any], dict[str, list[Ev]], dict[float, float], float, float]] = []
    last_doc_i = len(doc.get("measures") or []) - 1
    marks_for_pack = vsa_marks if show_vsa else None
    for local_i, measure in enumerate(measures):
        ehm = _ehm_indices_for_measure(measure_ids[local_i], marks_for_pack)
        voices, x_at, origin, end_x = _measure_end(
            measure,
            x,
            fifths=fifths,
            vsa_width=pack_vsa,
            pin_system_left=(local_i == 0 and show_music),
            ehm_indices=ehm,
            melodie=voice,
            key_ref=(
                _system_key_ref(left, fifths=fifths)
                if local_i == 0 and show_music
                else None
            ),
        )
        # S9: laatste maat van het stuk → ruimte voor slotstreep (dun+dik).
        eff = _effective_right_bar_style(
            measure, measure_index=measure_ids[local_i], last_index=last_doc_i
        )
        raw = str((measure.get("bar") or {}).get("right") or "")
        end_x += _bar_tail(eff) - _bar_tail(raw)
        prepared.append((measure, voices, x_at, origin, end_x))
        x = end_x + MEASURE_GLUE

    if target_width is not None:
        prepared, end_x = _stretch_system_to_width(
            prepared,
            content_start=content_start,
            natural_end=end_x,
            target_end=target_width,
            fifths=fifths,
            measure_ids=measure_ids,
            last_measure_index=last_doc_i,
            vsa_width=pack_vsa,
            vsa_marks=marks_for_pack,
            melodie=voice,
        )
    elif show_music and len(prepared) >= 1:
        # O6 zonder O4-rek: toch gedeelde L=R per streep in dit systeem.
        prepared = _apply_shared_bar_sides(
            prepared,
            fifths=fifths,
            vsa_width=pack_vsa,
            measure_ids=measure_ids,
            last_measure_index=last_doc_i,
            vsa_marks=marks_for_pack,
            melodie=voice,
        )

    # Breedte voor O4 / viewBox-marge: staff-einde (end_x), caller telt marge.
    width = max(end_x, 216.0)
    if show_music:
        y_top = treble_bottom - 4 * SP
        # S18/S10: Leland-systeemhaak + beginmaatstreep 0.18sp; maatnummer Edwin Italic.
        if solo:
            num_anchor = (left, y_top - MEASURE_NUMBER_BASELINE_SP * SP)
        else:
            num_anchor = _draw_bracket(svg, left, y_top, bass_bottom)
            _draw_system_start_barline(svg, left, y_top, bass_bottom)
        staff_sw = STAFF_LINE_WIDTH_SP * SP
        for staff, bottom in staff_bottom.items():
            for line in range(5):
                y = bottom - line * SP
                svg.add(
                    f'<line class="staff" data-staff="{staff}" x1="{left:.1f}" y1="{y:.1f}" '
                    f'x2="{end_x:.1f}" y2="{y:.1f}" stroke="black" '
                    f'stroke-width="{staff_sw:.2f}"/>'
                )
        _draw_clefs_and_signature(
            svg, left, treble_bottom, bass_bottom, fifths, sig_left=sig_left, solo=solo
        )
        if measures and not measures[0].get("_continuation"):
            number = measure_ids[0] + 1
            num_x, num_y = num_anchor
            size = MEASURE_NUMBER_SIZE_SP * SP
            svg.add(
                f'<text class="measure-number" data-number="{number}" '
                f'x="{num_x:.4f}" y="{num_y:.4f}" text-anchor="start" '
                f"font-family=\"'{MEASURE_NUMBER_FONT}', 'Edwin', serif\" font-style=\"italic\" "
                f'font-size="{size:.4f}" fill="#000">{number}</text>'
            )

    mark_boxes: list[MeasureBox] = []
    sky = Skyline(floor=treble_bottom - 4 * SP)
    bow_bottom = 0.0  # O20: een boog onder de basbalk telt mee in de systeemspleet
    # Ruimte voor maatnummer (baseline yTop-1.90sp, cijferhoogte ~1.18sp).
    ink_top = (
        (treble_bottom - 4 * SP) - MEASURE_NUMBER_BASELINE_SP * SP - 1.25 * SP
        if show_music
        else 12.0
    )
    # Woord loopt door over een maatstreep (``Al | -hei``): streepje
    # tussen de twee lettergrepen, ook als de maatstreep ertussen staat.
    hyphen_carry: dict[str, float] = {}
    for local_i, (measure, voices, x_at, measure_x, bar_x) in enumerate(prepared):
        measure_i = measure_ids[local_i]
        lyrics = list(measure.get("lyrics") or [])
        visible = _measure_visible_accidentals(
            voices, fifths=fifths
        )
        note_centers: dict[tuple[str, int], tuple[float, float]] = {}
        note_pos: dict[tuple[str, int], int] = {}
        lyric_centers: dict[int, float] = {}
        left_style = str((measure.get("bar") or {}).get("left") or "")
        if show_music and left_style:
            # measure_x = origin (ná ruimte voor herhaalstreep); streep iets links daarvan.
            _draw_barline(svg, left_style, measure_x - 18.0, treble_bottom, bass_bottom, staff_bottom)
        for letter, evs in voices.items():
            for ev in evs:
                cx = _cx(x_at, ev)
                if show_music and not ev.rest and ev.step is not None and ev.octave is not None:
                    cy, pos = _pitch_y(staff_bottom[_STAFF_OF[letter]], bottom_dia[_STAFF_OF[letter]], ev.step, ev.octave)
                    note_centers[(letter, ev.index)] = (cx, cy)
                    note_pos[(letter, ev.index)] = pos
                elif not show_music and letter == voice:
                    note_centers[(letter, ev.index)] = (cx, lyric_y)
                if letter == voice and ev.lyric_index is not None:
                    lyric_centers[ev.lyric_index] = cx
        if show_music:
            # O6: EHM/ELM blijven op de kolomas (x_at); O11 (unisono/seconde)
            # mag alleen de koppen verschuiven, niet de VSA-strepen.
            vsa_centers = {
                key: (cx, cy) for key, (cx, cy) in note_centers.items()
            }
            suppress_head = _resolve_unison_noteheads(voices, note_centers)
            _resolve_second_noteheads(voices, note_centers)
            second_dot_x = _second_dot_column_x(voices, note_centers)
            for letter, evs in voices.items():
                for ev in evs:
                    key = (letter, ev.index)
                    if key not in note_centers or key not in note_pos:
                        continue
                    cx, cy = note_centers[key]
                    _draw_note(
                        svg,
                        ev,
                        cx,
                        cy,
                        note_pos[key],
                        lyric_y,
                        accidental=visible.get(key),
                        draw_stem=False,
                        draw_head=key not in suppress_head,
                        measure_number=measure_i + 1,
                        above_lyric_clear=above_clear,
                        below_lyric_clear=below_clear,
                        first_dot_x=second_dot_x.get(key),
                    )
            tips, stem_top, balk_noten = _draw_stems_and_beams(
                svg,
                voices,
                note_centers,
                lyric_y,
                above_lyric_clear=above_clear,
                below_lyric_clear=below_clear,
            )
            slur_top, slur_low = _draw_slurs(
                svg, voices, note_centers, tips, slur_voices=slur_voices,
                boxes=sky.boxes, beamed=balk_noten,
                onder_grens=(lyric_y - above_clear) if bogen_modus != "boven" else None,
                onder_altijd=bogen_modus == "onder",
                overloop=overloop,
                volg_stokken=bogen_modus == "standaard",
            )
            tie_top, tie_low = _draw_ties(
                svg, voices, note_centers, tips, boxes=sky.boxes,
                onder_grens=lyric_y - above_clear, overloop=overloop,
            )
            tup_top, tup_low = _draw_tuplets(
                svg, voices, note_centers, tips, boxes=sky.boxes
            )
            bow_bottom = max(bow_bottom, slur_low, tie_low, tup_low)
            ink_top = min(ink_top, stem_top, slur_top, tie_top, tup_top)
            _note_boxes(sky, voices, note_centers, tips, visible)
            right_style = _effective_right_bar_style(
                measure,
                measure_index=measure_i,
                last_index=len(doc.get("measures") or []) - 1,
            )
            if right_style:
                _draw_barline(
                    svg,
                    right_style,
                    bar_x - _bar_extent(right_style),
                    treble_bottom,
                    bass_bottom,
                    staff_bottom,
                )
            mark_boxes.append(
                MeasureBox(
                    index=measure_i,
                    measure=measure,
                    voices=voices,
                    centers=dict(note_centers),
                    left=measure_x,
                    right=bar_x - _bar_extent(right_style),
                )
            )
        else:
            _draw_cues(svg, measure, measure_x, lyric_y + 4 * SP, bar_x - 8.0)
        _draw_lyrics(
            svg,
            lyrics,
            lyric_centers,
            voices,
            note_centers,
            lyric_y,
            glyphs,
            vsa_marks,
            vsa_underlines,
            measure_i,
            melodie=voice,
            show_vsa=show_vsa,
            show_extend=show_music,
            vsa_width=vsa_width,
            vsa_em_mul=vsa_em_mul,
            vsa_strip=strip,
            vsa_centers=vsa_centers if show_music else note_centers,
            translit_y=vert.translit_y,
            hyphen_carry=hyphen_carry,
            bar_x=bar_x,
        )
    if "left" in hyphen_carry:
        # Woord loopt door naar het volgende systeem: streepje na de greep,
        # niet op of voorbij de eindstreep.
        hx = hyphen_carry["left"] + HYPHEN_LINE_END_GAP
        bar = hyphen_carry.get("bar")
        if bar is not None:
            hx = min(hx, bar - HYPHEN_BAR_CLEAR)
        _add_hyphen(svg, hx, lyric_y)

    marks_bottom = 0.0
    if show_music:
        painter = MarkPainter(
            parts=svg.parts,
            sky=sky,
            sp=SP,
            head_half=lambda ev: _half_width(_head_name(ev)),
            text_width=_text_width,
            text_face=_font_attrs,
            text_pt=METRICS.CUE_PT,
            pt_to_px=_PT,
        )
        if measures and not measures[0].get("_continuation"):
            # Maatnummer links boven de balk.
            sky.add(left - 4.0, left + 2.5 * SP, ink_top + 4.0)
        _paint_marks(
            painter,
            mark_boxes,
            list(doc.get("measures") or []),
            content_start=content_start,
            content_end=end_x,
            bass_bottom=bass_bottom,
        )
        marks_bottom = painter.ink_bottom
        ink_top = min(ink_top, sky.highest())
    # O20: inktgrenzen voor systeemspleet (vóór headroom-shift).
    staff_ink = treble_bottom if solo else bass_bottom + 2.0 * SP
    ink_bottom = max(staff_ink, bow_bottom, marks_bottom)
    if show_vsa and strip is not None:
        ink_bottom = max(ink_bottom, lyric_y + strip.below_lyric_clear)
    else:
        ink_bottom = max(ink_bottom, lyric_y + METRICS.LYRIC_DESCENT)
    if vert.translit_y is not None:
        ink_bottom = max(ink_bottom, vert.translit_y + METRICS.LYRIC_DESCENT)
    if solo:
        ink_bottom += 0.6 * SP  # lijndikte van de onderste ELM onder de tekst
        height = ink_bottom + SYSTEM_BOTTOM_PAD
    body = "\n".join(svg.parts)
    pad = max(0.0, 4.0 - ink_top)
    if pad > 0.4:
        body = f'<g class="headroom" transform="translate(0,{pad:.1f})">{body}</g>'
        height += pad
        ink_top += pad
        ink_bottom += pad
    return width, height, body, ink_top, ink_bottom


def _note_boxes(
    sky: Skyline,
    voices: dict[str, list[Ev]],
    centers: dict[tuple[str, int], tuple[float, float]],
    tips: dict[tuple[str, int], tuple[float, float]],
    visible: dict[tuple[str, int], str | None],
) -> None:
    """O26: koppen, voortekens en stokken waar tekens boven moeten blijven."""
    for letter, evs in voices.items():
        for ev in evs:
            key = (letter, ev.index)
            if key not in centers or ev.rest or ev.spacer:
                continue
            cx, cy = centers[key]
            rx = _half_width(_head_name(ev))
            sky.add(cx - rx, cx + rx, cy - SP / 2.0)
            if visible.get(key):
                width = _glyph_width(visible[key]) + ACCIDENTAL_HEAD_GAP
                sky.add(cx - rx - width, cx - rx, cy - 2.0 * SP)
            if key in tips:
                x, y = tips[key]
                sky.add(x - 1.0, x + (SP if _short_level(ev) else 1.0), y)


def _paint_marks(
    painter: MarkPainter,
    boxes: list[MeasureBox],
    doc_measures: list[dict[str, Any]],
    *,
    content_start: float,
    content_end: float,
    bass_bottom: float,
) -> None:
    """O26: van binnen naar buiten."""
    painter.fermatas(boxes, bass_bottom)
    painter.breaks(boxes, bass_bottom - 4.0 * SP)
    painter.dynamics_and_hairpins(boxes, doc_measures, content_start, content_end)
    painter.words(boxes, content_end)
    painter.cues(boxes, _cue_lines, _cue_bottom_baseline(painter.sky.floor + 4.0 * SP))
    painter.voltas(boxes, doc_measures, content_start)
    painter.jumps_and_tempo(boxes, content_end)
























































































































def eigen_svg_suffix(
    view: str,
    *,
    translit: bool = False,
    translit_modus: str | None = None,
) -> str:
    """Bestandsstuk naast ``lied.mvsa``: ``.eigen-notes.svg`` enzovoort."""
    chosen = normalize_eigen_view(view)
    extra = ""
    if translit:
        from .derived_path import translit_svg_doel_suffix

        extra = translit_svg_doel_suffix(translit_modus).removesuffix(".svg")
    return f".eigen-{chosen}{extra}.svg"


def export_vsa_to_eigen_svg(
    path: Path,
    out: Path,
    *,
    view: str = "notes",
    translit: bool = False,
    translit_modus: str | None = None,
    system_width: float | None = DEFAULT_SYSTEM_WIDTH,
    bogen: str = BOGEN_DEFAULT,
    stokken: str = STOKKEN_DEFAULT,
    balken: str = BALKEN_DEFAULT,
    lyric_pt: float | None = None,
    systemen: int | None = None,
) -> Path:
    """``.vsa`` → eenstemmige Score-IR → eigen SVG (O35, zonder MuseScore).

    ``systemen`` (O39): zoek de regelbreedte waarbij het stuk zoveel
    systemen krijgt (gaat vóór ``system_width``).
    """
    from .atomic_io import write_text
    from .vsa_melodie_ir import export_vsa_to_score_ir

    doc = export_vsa_to_score_ir(path, translit=translit, translit_modus=translit_modus)
    kw: dict[str, Any] = dict(
        view=view, bogen=bogen, stokken=stokken, balken=balken, lyric_pt=lyric_pt
    )
    if systemen is not None:
        svg = render_score_ir_svg_systemen(doc, systemen, **kw)
    else:
        svg = render_score_ir_svg(doc, system_width=system_width, **kw)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_text(out, svg, encoding="utf-8", newline="\n")
    return out


def export_mvsa_to_eigen_svg(
    path: Path,
    out: Path,
    *,
    view: str = "notes",
    section_id: str | None = None,
    bibliotheek_id: str | None = None,
    translit: bool = False,
    translit_modus: str | None = None,
    lyric_pt: float | None = None,
    cue_pt: float | None = None,
    system_width: float | None = DEFAULT_SYSTEM_WIDTH,
    systemen: int | None = None,
) -> Path:
    """``.mvsa`` → Score-IR → eigen SVG. Schrijft ``out`` en geeft dat pad terug.

    ``systemen`` (O39): zoek de regelbreedte voor zoveel systemen.
    """
    from .atomic_io import write_text
    from .score_ir import export_mvsa_to_score_ir

    path = Path(path)
    text = path.read_text(encoding="utf-8")
    doc = export_mvsa_to_score_ir(
        text,
        title=path.stem,
        section_id=section_id,
        source_path=path,
        bibliotheek_id=bibliotheek_id,
        translit=translit,
        translit_modus=translit_modus,
    )
    kw: dict[str, Any] = dict(view=view, lyric_pt=lyric_pt, cue_pt=cue_pt)
    if systemen is not None:
        svg = render_score_ir_svg_systemen(doc, systemen, **kw)
    else:
        svg = render_score_ir_svg(doc, system_width=system_width, **kw)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_text(out, svg, encoding="utf-8", newline="\n")
    return out

