"""Tekenen van sleutels, voortekening, accolade en maatstrepen in de eigen
partituur-SVG.

Verplaatst uit ``eigen_svg.py`` (letterlijk, niet gewijzigd). ``eigen_svg``
importeert deze namen opnieuw."""

from __future__ import annotations

import html

from .eigen_svg_basis import (
    BARLINE_SPACE_SP,
    BARLINE_THICK_SP,
    BARLINE_THIN_SP,
    BRACKET_GLYPH_SCALE_PER_SP,
    BRACKET_X0_SP,
    BRACKET_X1_SP,
    BRACKET_Y_OVERSHOOT_SP,
    CLEF_INSET,
    _diatonic,
    _FLAT_PLACES,
    _glyph_width,
    LELAND_BRACKET_BOTTOM,
    LELAND_BRACKET_TOP,
    MEASURE_NUMBER_BASELINE_SP,
    _paint_glyph,
    _pitch_y,
    _SHARP_PLACES,
    SIG_INNER_GAP,
    SP,
    _Svg,
    SYSTEM_BAR_WIDTH_SP,
)


def _draw_clefs_and_signature(
    svg: _Svg,
    left: float,
    treble_bottom: float,
    bass_bottom: float,
    fifths: int,
    *,
    sig_left: float | None,
    solo: bool = False,
) -> None:
    # G-sleutel: font-oorsprong op de g-lijn. F-sleutel: oorsprong op de f-lijn.
    g_y, _gpos = _pitch_y(treble_bottom, _diatonic("E", 4), "G", 4)
    f_y, _fpos = _pitch_y(bass_bottom, _diatonic("G", 2), "F", 3)
    svg.add(_paint_glyph("gClef", left + CLEF_INSET, g_y, "clef", center=False).replace(
        'class="clef"', 'class="clef" data-staff="treble"', 1
    ))
    if not solo:
        svg.add(_paint_glyph("fClef", left + CLEF_INSET, f_y, "clef", center=False).replace(
            'class="clef"', 'class="clef" data-staff="bass"', 1
        ))
    if not fifths or sig_left is None:
        return
    # Vaste volgorde en plaats per sleutel; een toon uit de voortekening krijgt
    # dan geen eigen voorteken meer. O5: setje tussen sleutel en eerste maatstreep.
    glyph = "accidentalSharp" if fifths > 0 else "accidentalFlat"
    places = _SHARP_PLACES if fifths > 0 else _FLAT_PLACES
    advance = _glyph_width(glyph) + SIG_INNER_GAP
    for staff, bottom, dia, row in (
        ("treble", treble_bottom, _diatonic("E", 4), 0),
        ("bass", bass_bottom, _diatonic("G", 2), 1),
    )[: 1 if solo else 2]:
        for i, tones in enumerate(places[: abs(fifths)]):
            step, octave = tones[row][0], int(tones[row][1])
            y, _pos = _pitch_y(bottom, dia, step, octave)
            svg.add(_paint_glyph(glyph, sig_left + i * advance, y, "key-signature").replace(
                'class="key-signature"', f'class="key-signature" data-staff="{staff}"', 1
            ))


def _draw_system_start_barline(
    svg: _Svg, x_bar: float, y_top: float, y_bottom: float
) -> None:
    """Beginmaatstreep: gevulde rechthoek breedte 0.18sp van x=0 tot 0.18sp (S18)."""
    w = SYSTEM_BAR_WIDTH_SP * SP
    svg.add(
        f'<rect class="barline" data-style="system-start" x="{x_bar:.4f}" '
        f'y="{y_top:.4f}" width="{w:.4f}" height="{y_bottom - y_top:.4f}" fill="#000"/>'
    )


def _draw_bracket(
    svg: _Svg, x_bar: float, y_top: float, y_bottom: float
) -> tuple[float, float]:
    """Rechte systeemhaak (S18): Leland-krullen + verticale balk links van x=0.

    ``x_bar`` is de linkerkant van de beginmaatstreep (x=0 in de haak-spec).
    Geeft het anker ``(x, y)`` voor het maatnummer: links op x=0, baseline
    ``yTop - 1.90 sp``.
    """
    sp = SP
    x0 = x_bar + BRACKET_X0_SP * sp
    x1 = x_bar + BRACKET_X1_SP * sp
    y0 = y_top - BRACKET_Y_OVERSHOOT_SP * sp
    y1 = y_bottom + BRACKET_Y_OVERSHOOT_SP * sp
    # Lichte overlap met de krul (geen antialias-kier op de naad).
    seam = 0.06 * sp
    svg.add(
        f'<rect class="bracket" x="{x0:.4f}" y="{y0 - seam:.4f}" '
        f'width="{x1 - x0:.4f}" height="{(y1 - y0) + 2 * seam:.4f}" fill="#000"/>'
    )
    k = BRACKET_GLYPH_SCALE_PER_SP * sp
    ox = x_bar + BRACKET_X0_SP * sp
    svg.add(
        f'<path class="bracket-hook bracket-top" d="{LELAND_BRACKET_TOP}" fill="#000" '
        f'transform="translate({ox:.4f},{y0:.4f}) scale({k:.6f},{-k:.6f})"/>'
    )
    svg.add(
        f'<path class="bracket-hook bracket-bottom" d="{LELAND_BRACKET_BOTTOM}" fill="#000" '
        f'transform="translate({ox:.4f},{y1:.4f}) scale({k:.6f},{-k:.6f})"/>'
    )
    return (x_bar, y_top - MEASURE_NUMBER_BASELINE_SP * sp)


def _bar_gap() -> float:
    """Hart-op-hart van twee strepen in een dubbele maatstreep (O23)."""
    return (BARLINE_THIN_SP + BARLINE_THICK_SP) * SP / 2.0 + BARLINE_SPACE_SP * SP


def _bar_strokes(style: str) -> list[tuple[float, float]]:
    """Afstand vanaf het anker, en lijndikte. Enkele streep is één dunne lijn."""
    if style == "none":
        return []
    thin, thick = BARLINE_THIN_SP * SP, BARLINE_THICK_SP * SP
    gap = _bar_gap()
    if style in {"repeat-end", "repeat-end-section", "light-heavy"}:
        return [(0.0, thin), (gap, thick)]
    if style in {"repeat-start", "heavy-light"}:
        return [(0.0, thick), (gap, thin)]
    if style == "light-light":
        return [(0.0, thin), (thin + BARLINE_SPACE_SP * SP, thin)]
    if style == "heavy-heavy":
        return [(0.0, thick), (thick + BARLINE_SPACE_SP * SP, thick)]
    return [(0.0, thin)]


def _draw_barline(
    svg: _Svg,
    style: str,
    x: float,
    treble_bottom: float,
    bass_bottom: float,
    staff_bottom: dict[str, float],
) -> None:
    y1 = treble_bottom - 4 * SP
    y2 = bass_bottom
    for offset, stroke in _bar_strokes(style):
        bx = x + offset
        svg.add(
            f'<line class="barline" data-style="{html.escape(style)}" x1="{bx:.1f}" y1="{y1:.1f}" '
            f'x2="{bx:.1f}" y2="{y2:.1f}" stroke="black" stroke-width="{stroke:.2f}"/>'
        )
    if style in {"repeat-start", "heavy-light"}:
        dot_x = x + _bar_gap() + 12.0
    elif style in {"repeat-end", "repeat-end-section"}:
        dot_x = x - 12.0
    else:
        return
    # Leland: twee losse repeatDot in de middelste spaties (SMuFL heeft geen
    # gecombineerde repeatDots-glyph zoals Bravura).
    for bottom in staff_bottom.values():
        mid = bottom - 2 * SP
        for dy in (-0.5 * SP, 0.5 * SP):
            svg.add(
                _paint_glyph("repeatDot", dot_x, mid + dy, "repeat-dots", center=True)
            )
