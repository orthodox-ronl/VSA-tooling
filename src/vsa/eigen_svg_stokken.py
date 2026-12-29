"""Noten tekenen met stokken, vlaggen en balken in de eigen partituur-SVG.

Verplaatst uit ``eigen_svg.py`` (letterlijk, niet gewijzigd). Gebruikt alleen
vaste maten uit ``eigen_svg_basis``; niets hier hangt af van de instelbare
lettergrootte. ``eigen_svg`` importeert deze namen opnieuw."""

from __future__ import annotations

import math

from .bravura_glyphs import GLYPHS
from .eigen_svg_basis import (
    ACCIDENTAL_HEAD_GAP,
    ALT_TENOR_STEM_MIN,
    BEAM_SHIFT,
    BEAM_WIDTH,
    _dots,
    _elm_quarters,
    Ev,
    GLYPH_SCALE,
    _half_width,
    _head_name,
    _is_up,
    LEDGER_OVERHANG_SP,
    _ledger_positions,
    LEDGER_WIDTH_SP,
    _note_open,
    _paint_glyph,
    SP,
    _STAFF_OF,
    _STEM_UP,
    _Svg,
    UNISON_DOT_PAD,
    _whole,
)

from .eigen_svg_splitsing import Stokgroep


def _stem_end(
    cy: float,
    voice: str,
    lyric_y: float,
    *,
    above_lyric_clear: float = 28.0,
    below_lyric_clear: float = 12.0,
    up: bool | None = None,
) -> float:
    """Stok stopt vóór de tekst/VSA-strook, zodat slur en lettergreep vrij blijven.

    ``up`` (O38) overschrijft de vaste richting van de stem.
    """
    reach = ALT_TENOR_STEM_MIN if voice[0] in {"A", "T"} else 3.0 * SP
    short = 2.0 * SP
    if (voice[0] in _STEM_UP) if up is None else up:
        y2 = cy - reach
        if _STAFF_OF[voice[0]] == "bass":
            # Niet door de lettergreep/ELM-strook.
            y2 = max(y2, lyric_y + below_lyric_clear)
            return min(y2, cy - ALT_TENOR_STEM_MIN)
        return min(y2, cy - short)
    y2 = cy + reach
    if _STAFF_OF[voice[0]] == "treble":
        y2 = min(y2, lyric_y - above_lyric_clear)
        return max(y2, cy + ALT_TENOR_STEM_MIN)
    return max(y2, cy + short)


def _draw_note(
    svg: _Svg,
    ev: Ev,
    cx: float,
    cy: float,
    pos: int,
    lyric_y: float,
    *,
    accidental: str | None = None,
    draw_stem: bool = True,
    draw_head: bool = True,
    measure_number: int | None = None,
    above_lyric_clear: float = 28.0,
    below_lyric_clear: float = 12.0,
    first_dot_x: float | None = None,
) -> None:
    kind = "spacer" if ev.spacer else "breve" if ev.breve else "whole" if _whole(ev.elm) else "note"
    stem_dir = "up" if _is_up(ev) else "down"
    svg.add(
        f'<g class="note voice-{ev.voice} {kind}" data-voice="{ev.voice}" '
        f'data-kind="{kind}" data-index="{ev.index}" '
        + (f'data-measure="{measure_number}" ' if measure_number is not None else "")
        # Begin en duur in kwarten binnen de maat: de oefenspeler legt hier zijn tijd op.
        + f'data-q="{ev.start:g}" data-dq="{ev.end - ev.start:g}" '
        + (
            f'data-step="{ev.step}" data-octave="{ev.octave}" '
            f'data-cx="{cx:.1f}" data-cy="{cy:.1f}" '
            if ev.step is not None and ev.octave is not None
            else ""
        )
        + (
            f'data-lyric-index="{ev.lyric_index}" '
            if ev.lyric_index is not None
            else ""
        )
        + ("data-shared-head=\"1\" " if not draw_head else "")
        + ">"
    )
    if ev.spacer or ev.rest:
        svg.add("</g>")
        return
    for line_pos in _ledger_positions(pos):
        y = cy + (pos - line_pos) * (SP / 2.0)
        half = _half_width(_head_name(ev)) + LEDGER_OVERHANG_SP * SP
        svg.add(
            f'<line class="ledger" x1="{cx - half:.1f}" y1="{y:.1f}" x2="{cx + half:.1f}" y2="{y:.1f}" '
            f'stroke="black" stroke-width="{LEDGER_WIDTH_SP * SP:.2f}"/>'
        )
    head = _head_name(ev)
    rx = _half_width(head)
    if draw_head:
        svg.add(
            _paint_glyph(
                head, cx, cy, "notehead breve-head" if ev.breve else "notehead", center=True
            )
        )
    if draw_stem and not ev.breve and not ev.stemless and not _whole(ev.elm):
        y2 = _stem_end(
            cy,
            ev.voice,
            lyric_y,
            above_lyric_clear=above_lyric_clear,
            below_lyric_clear=below_lyric_clear,
            up=_is_up(ev),
        )
        if stem_dir == "up":
            x = cx + rx - 0.8
            svg.add(
                f'<line class="stem stem-up voice-{ev.voice}" data-voice="{ev.voice}" '
                f'x1="{x:.1f}" y1="{cy:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="black" stroke-width="1.35"/>'
            )
        else:
            x = cx - rx + 0.8
            svg.add(
                f'<line class="stem stem-down voice-{ev.voice}" data-voice="{ev.voice}" '
                f'x1="{x:.1f}" y1="{cy:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="black" stroke-width="1.35"/>'
            )
    if draw_head:
        dot_y = cy - (SP / 4.0 if pos % 2 == 0 else 0.0)
        for dot in range(_dots(ev.elm)):
            base = (
                first_dot_x
                if first_dot_x is not None
                else cx + rx + UNISON_DOT_PAD
            )
            dx = base + dot * 8.0
            svg.add(_paint_glyph("augmentationDot", dx, dot_y, "dot", center=True))
        if accidental:
            _d, _x0, _y0, x1, _y1 = GLYPHS[accidental]
            right = cx - rx - ACCIDENTAL_HEAD_GAP
            svg.add(_paint_glyph(accidental, right - x1 * GLYPH_SCALE, cy, "accidental"))
    svg.add("</g>")


def _stem_x(ev: Ev, cx: float) -> float:
    rx = _half_width(_head_name(ev))
    if _is_up(ev):
        return cx + rx - 0.8
    return cx - rx + 0.8


def _short_level(ev: Ev) -> int:
    """1 = achtste, 2 = zestiende, 3 = korter. 0 = geen vlag of balk."""
    if ev.rest or ev.spacer or ev.stemless or ev.breve or _whole(ev.elm) or _note_open(ev.elm):
        return 0
    quarters = _elm_quarters(ev.elm)
    if quarters <= 0.125:
        return 3
    if quarters <= 0.25:
        return 2
    if quarters <= 0.5:
        return 1
    return 0


def _beam_groups(evs: list[Ev]) -> list[list[Ev]]:
    """Achtsten en korter, aaneengesloten, binnen dezelfde kwarttel.

    O40 (``beam_syllable``): een noot met een eigen lettergreep begint een
    nieuwe groep; een balk verbindt dan alleen noten van één lettergreep
    (melisma). Een losse noot krijgt een vlag.
    """
    groups: list[list[Ev]] = []
    current: list[Ev] = []
    beat: int | None = None
    for ev in evs:
        level = _short_level(ev)
        gap = current and abs(ev.start - current[-1].end) > 0.02
        if level == 0 or gap:
            if len(current) >= 2:
                groups.append(current)
            current = []
            beat = None
            if level == 0:
                continue
        ev_beat = math.floor(ev.start + 1e-4)
        if current and (
            ev_beat != beat or (ev.beam_syllable and ev.lyric_index is not None)
        ):
            if len(current) >= 2:
                groups.append(current)
            current = []
        if not current:
            beat = ev_beat
        current.append(ev)
    if len(current) >= 2:
        groups.append(current)
    return groups


def _draw_stem_line(svg: _Svg, ev: Ev, x: float, y1: float, y2: float) -> None:
    direction = "up" if _is_up(ev) else "down"
    svg.add(
        f'<line class="stem stem-{direction} voice-{ev.voice}" data-voice="{ev.voice}" '
        f'data-index="{ev.index}" x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" '
        f'stroke="black" stroke-width="1.35"/>'
    )


def _draw_flag(svg: _Svg, ev: Ev, x: float, y: float) -> None:
    level = _short_level(ev)
    if level <= 0:
        return
    up = _is_up(ev)
    if level >= 2:
        name = "flag16thUp" if up else "flag16thDown"
    else:
        name = "flag8thUp" if up else "flag8thDown"
    svg.add(_paint_glyph(name, x, y, "flag", center=False))


def _draw_stems_and_beams(
    svg: _Svg,
    voices: dict[str, list[Ev]],
    centers: dict[tuple[str, int], tuple[float, float]],
    lyric_y: float,
    *,
    above_lyric_clear: float = 28.0,
    below_lyric_clear: float = 12.0,
    splitsing: Stokgroep | None = None,
) -> tuple[dict[tuple[str, int], tuple[float, float]], float, frozenset[tuple[str, int]]]:
    """Stokken, balken en vlaggen.

    Geeft stokuiteinde ``(x, y)`` per noot, de ink-top en de noten die aan een
    balk hangen (``(stem, index)``; bij die noten is het uiteinde de balkmidden).
    """
    splitsing = splitsing or Stokgroep()

    def samen(ev: Ev) -> list[tuple[str, int]]:
        """Noten die met deze noot een stok delen (gesplitste stemmen)."""
        key = (ev.voice, ev.index)
        return [k for k in splitsing.samen.get(key, ()) if k in centers] or [key]

    def stok_x(ev: Ev) -> float:
        # Een kop aan de andere kant van de stok verplaatst de stok niet.
        return _stem_x(ev, centers[(ev.voice, ev.index)][0] - splitsing.kop.get((ev.voice, ev.index), 0.0))

    def voorkeur(ev: Ev, up: bool) -> float:
        ends = [
            _stem_end(
                centers[key][1],
                key[0],
                lyric_y,
                above_lyric_clear=above_lyric_clear,
                below_lyric_clear=below_lyric_clear,
                up=up,
            )
            for key in samen(ev)
        ]
        return min(ends) if up else max(ends)

    tips: dict[tuple[str, int], tuple[float, float]] = {}
    balk_noten: set[tuple[str, int]] = set()
    ink_top = 10_000.0
    for letter, evs in voices.items():
        drawable = [
            ev
            for ev in evs
            if (letter, ev.index) in centers
            and not ev.spacer
            and not ev.rest
            and not ev.breve
            and not ev.stemless
            and not _whole(ev.elm)
        ]
        groups = _beam_groups(drawable)
        beamed = {ev.index for group in groups for ev in group}
        balk_noten.update((letter, index) for index in beamed)
        for ev in drawable:
            if ev.index in beamed:
                continue
            _cx0, cy = centers[(letter, ev.index)]
            x = stok_x(ev)
            y2 = voorkeur(ev, _is_up(ev))
            _draw_stem_line(svg, ev, x, cy, y2)
            _draw_flag(svg, ev, x, y2)
            tips[(letter, ev.index)] = (x, y2)
            ink_top = min(ink_top, y2, cy)
        for group in groups:
            up = _is_up(group[0])
            xs: list[float] = []
            preferred: list[float] = []
            for ev in group:
                xs.append(stok_x(ev))
                preferred.append(voorkeur(ev, up))
            x0 = xs[0]
            span = xs[-1] - x0
            # Helling naar de buitenste kop, zodat gedeelde balken samenvallen.
            buitenste = min if up else max
            cys = [buitenste(centers[key][1] for key in samen(ev)) for ev in group]
            slope = 0.0
            if abs(span) > 1:
                slope = max(-0.18, min(0.18, (cys[-1] - cys[0]) / span))
            if up:
                # O20/O21: bundel de balk zonder stokken langer te maken dan
                # de per-noot voorkeurslengte (_stem_end).
                y0 = max(tip - slope * (x - x0) for tip, x in zip(preferred, xs))
            else:
                y0 = min(tip - slope * (x - x0) for tip, x in zip(preferred, xs))

            def beam_y(x: float, shift: float = 0.0) -> float:
                return y0 + slope * (x - x0) + shift

            for ev, x, cy in zip(group, xs, cys):
                tip = beam_y(x)
                _draw_stem_line(svg, ev, x, cy, tip)
                tips[(letter, ev.index)] = (x, tip)
                ink_top = min(ink_top, tip)
            _beam_segments(svg, group, xs, beam_y, level=1, shift=0.0, voice=letter)
            if any(_short_level(ev) >= 2 for ev in group):
                shift = BEAM_SHIFT if up else -BEAM_SHIFT
                _beam_segments(svg, group, xs, beam_y, level=2, shift=shift, voice=letter)
                if shift < 0:
                    ink_top = min(ink_top, beam_y(xs[0], shift), beam_y(xs[-1], shift))
    return tips, ink_top, frozenset(balk_noten)


def _beam_segments(
    svg: _Svg,
    group: list[Ev],
    xs: list[float],
    beam_y,
    *,
    level: int,
    shift: float,
    voice: str,
) -> None:
    """Eén balklaag. Een losse korte noot krijgt een stompje naar de buur."""
    n = len(group)
    i = 0
    while i < n:
        if _short_level(group[i]) < level:
            i += 1
            continue
        j = i
        while j + 1 < n and _short_level(group[j + 1]) >= level:
            j += 1
        if j > i:
            x1, x2 = xs[i], xs[j]
            svg.add(
                f'<line class="beam" data-voice="{voice}" data-level="{level}" x1="{x1:.1f}" y1="{beam_y(x1, shift):.1f}" '
                f'x2="{x2:.1f}" y2="{beam_y(x2, shift):.1f}" stroke="black" stroke-width="{BEAM_WIDTH:.1f}" '
                f'stroke-linecap="butt"/>'
            )
        else:
            neighbor = xs[i + 1] if i + 1 < n else xs[i - 1]
            step = 12.0 if neighbor > xs[i] else -12.0
            x1 = xs[i]
            x2 = xs[i] + step
            svg.add(
                f'<line class="beam" data-voice="{voice}" data-level="{level}" x1="{x1:.1f}" y1="{beam_y(x1, shift):.1f}" '
                f'x2="{x2:.1f}" y2="{beam_y(x2, shift):.1f}" stroke="black" stroke-width="{BEAM_WIDTH:.1f}" '
                f'stroke-linecap="butt"/>'
            )
        i = j + 1
