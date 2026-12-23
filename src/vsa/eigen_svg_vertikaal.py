"""Verticale ruimte in de eigen partituur-SVG: stapels EHM/ELM-tekens, de
strook onder de balk en het verticaal indelen van staven en tekst.

Verplaatst uit ``eigen_svg.py`` (letterlijk, niet gewijzigd). ``eigen_svg``
importeert deze namen opnieuw."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from .eigen_svg_basis import (
    ALT_TENOR_STEM_MIN,
    _diatonic,
    ELM_DOT_SIZE,
    Ev,
    _half_width,
    _head_name,
    _layer_text,
    _ledger_positions,
    METRICS,
    NOTE_HALF,
    _pitch_y,
    SP,
    STACK_STROKE_FACTOR,
    STACK_WIT,
    _STAFF_OF,
    STAFF_STRIP_GAP,
    STRIP_TEXT_PAD,
    SYSTEM_BOTTOM_PAD,
    TREBLE_TOP_PAD,
    _VsaStripLayout,
)
from .eigen_svg_maten import _voice_map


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
            staff = _STAFF_OF.get(letter[0])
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
                    if letter[0] == "A" or ev.stem_up is False:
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
                    if letter[0] == "T":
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


def _eenstemmig(doc: dict[str, Any]) -> bool:
    """O35: geen noten of rusten in alt, tenor en bas → één notenbalk."""
    return not any(
        events and name != "S"
        for measure in doc.get("measures") or []
        for name, events in (measure.get("voices") or {}).items()
    )


def _cx(x_at: dict[float, float], ev: Ev) -> float:
    return x_at[ev.start]
