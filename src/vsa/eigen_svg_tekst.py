"""Tekst in de eigen partituur-SVG: cues, lettergrepen, verbindingsstreepjes en
melisma-lijnen, plus het tekenen van de VSA-melodie onder de noten.

Verplaatst uit ``eigen_svg.py`` (letterlijk, niet gewijzigd). De lettergrootte
wordt gelezen uit ``METRICS`` (``eigen_svg_basis``), dus een overschreven
``lyric_pt``/``cue_pt`` werkt hier gewoon door. ``eigen_svg`` importeert deze
namen opnieuw."""

from __future__ import annotations

import html
from typing import Any

from .svg_glyphs import SVGGlyphRenderer
from .eigen_svg_basis import (
    DEFAULT_VSA_WIDTH,
    _elm_is_half_only,
    ELM_LONG_MIN,
    _elm_x_width,
    Ev,
    _font_attrs,
    _layer_text,
    _lyric_text,
    METRICS,
    _PT,
    SIGN_GAP,
    SP,
    _Svg,
    _text_width,
    _VsaStripLayout,
)


def _cue_lines(measure: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    for cue in measure.get("cues") or []:
        if cue.get("anchor") == "measure-end":
            continue
        for line in str(cue.get("text") or "").splitlines():
            text = line.strip()
            if text:
                lines.append(text)
    return lines


def _end_cue_width(measure: dict[str, Any]) -> float:
    """O36: breedte van de aanwijzing aan het eind van de maat."""
    return max(
        (
            _text_width(str(cue.get("text") or "").strip(), METRICS.CUE_PT)
            for cue in measure.get("cues") or []
            if cue.get("anchor") == "measure-end"
        ),
        default=0.0,
    )


def _cue_bottom_baseline(treble_bottom: float) -> float:
    """O7: baseline van de onderste @tekst-regel = denkbeeldige 6e balklijn."""
    return treble_bottom - 5 * SP


def _draw_cues(
    svg: _Svg, measure: dict[str, Any], x: float, treble_bottom: float, right: float
) -> None:
    """O7: onderste regel op de denkbeeldige lijn één spatium boven de balk."""
    lines = _cue_lines(measure)
    step = METRICS.CUE_PT * _PT + 2.0
    y = _cue_bottom_baseline(treble_bottom) - step * (len(lines) - 1)
    face = _font_attrs(METRICS.CUE_PT)
    for text in lines:
        svg.add(
            f'<text class="cue" x="{x:.1f}" y="{y:.1f}" {face}>{html.escape(text)}</text>'
        )
        y += step
    for cue in measure.get("cues") or []:
        if cue.get("anchor") == "measure-end" and str(cue.get("text") or "").strip():
            svg.add(
                f'<text class="cue" x="{right:.1f}" y="{_cue_bottom_baseline(treble_bottom):.1f}" '
                f'text-anchor="end" {face}>{html.escape(str(cue["text"]).strip())}</text>'
            )


def _draw_lyrics(
    svg: _Svg,
    lyrics: list[dict[str, Any]],
    centers: dict[int, float],
    voices: dict[str, list[Ev]],
    note_centers: dict[tuple[str, int], tuple[float, float]],
    lyric_y: float,
    glyphs: SVGGlyphRenderer,
    vsa_marks: list[tuple[int, int, str, str]],
    vsa_underlines: list[tuple[int, int, str]],
    measure_i: int,
    *,
    melodie: str = "S",
    show_vsa: bool,
    show_extend: bool,
    vsa_width: float = DEFAULT_VSA_WIDTH,
    vsa_em_mul: float = 1.0,
    vsa_strip: _VsaStripLayout | None = None,
    vsa_centers: dict[tuple[str, int], tuple[float, float]] | None = None,
    translit_y: float | None = None,
    hyphen_carry: dict[str, float] | None = None,
    bar_x: float | None = None,
) -> None:
    face = _font_attrs(METRICS.LYRIC_PT)
    melody = voices.get(melodie) or []
    mark_centers = vsa_centers if vsa_centers is not None else note_centers
    for index, lyric in enumerate(lyrics):
        if index not in centers:
            continue
        text = _lyric_text(lyric)
        cx = centers[index]
        ev = next((e for e in melody if e.lyric_index == index), None)
        kind = "lyric spacer-lyric" if ev is not None and ev.spacer else "lyric"
        svg.add(
            f'<text class="{kind}" data-lyric-index="{index}" x="{cx:.1f}" y="{lyric_y:.1f}" '
            f'text-anchor="middle" {face}>{html.escape(text)}</text>'
        )
        second = _layer_text(lyric, "2")
        if second:
            svg.add(
                f'<text class="lyric-translit" data-lyric-index="{index}" x="{cx:.1f}" '
                f'y="{(translit_y if translit_y is not None else lyric_y + 18):.1f}" '
                f'text-anchor="middle" {face}>{html.escape(second)}</text>'
            )
    for index, lyric in enumerate(lyrics[:-1]):
        syll = str((lyric.get("syllables") or [{}])[0].get("syllabic") or "")
        nxt = str((lyrics[index + 1].get("syllables") or [{}])[0].get("syllabic") or "")
        if syll not in {"begin", "middle"} or nxt not in {"middle", "end"}:
            continue
        if index not in centers:
            continue
        # O1: midden tussen glyph-randen, niet tussen ankerpunten.
        # Met S13-extender: midden tussen einde van de streep en de volgende greep.
        left_text = _lyric_text(lyric)
        left_right = centers[index] + _text_width(left_text) / 2.0
        if index + 1 in centers:
            right_text = _lyric_text(lyrics[index + 1])
            right_left = centers[index + 1] - _text_width(right_text) / 2.0
            ext_end = _extend_end_x(melody, lyrics, note_centers, index, melodie=melodie)
            left_edge = ext_end if ext_end is not None else left_right
            hx = (left_edge + right_left) / 2.0
        else:
            hx = left_right + 8.0
        _add_hyphen(svg, hx, lyric_y)
    if hyphen_carry is not None:
        _carry_hyphen_over_bar(
            svg,
            lyrics,
            centers,
            melody,
            note_centers,
            lyric_y,
            melodie,
            hyphen_carry,
            bar_x=bar_x,
        )
    if show_extend:
        _draw_extenders(svg, melody, lyrics, note_centers, lyric_y, melodie=melodie)
    if show_vsa:
        _draw_melodie_vsa(
            svg,
            glyphs,
            mark_centers,
            lyric_y,
            vsa_marks,
            vsa_underlines,
            measure_i,
            melodie=melodie,
            voices=voices,
            lyrics=lyrics,
            vsa_width=vsa_width,
            vsa_em_mul=vsa_em_mul,
            vsa_strip=vsa_strip,
        )


HYPHEN_LINE_END_GAP = 8.0

# Halve breedte van een streepje plus wat lucht tot de maatstreep.
HYPHEN_BAR_CLEAR = 7.0


def _add_hyphen(svg: _Svg, x: float, lyric_y: float) -> None:
    face = _font_attrs(METRICS.LYRIC_PT)
    svg.add(
        f'<text class="hyphen" x="{x:.1f}" y="{lyric_y:.1f}" text-anchor="middle" {face}>-</text>'
    )


def _carry_hyphen_over_bar(
    svg: _Svg,
    lyrics: list[dict[str, Any]],
    centers: dict[int, float],
    melody: list[Ev],
    note_centers: dict[tuple[str, int], tuple[float, float]],
    lyric_y: float,
    melodie: str,
    carry: dict[str, float],
    *,
    bar_x: float | None = None,
) -> None:
    """Streepje tussen de laatste greep van de vorige maat en de eerste van deze.

    ``carry["left"]`` = rechterrand (of einde verlengstreep) van een greep die
    aan het eind van een maat midden in een woord staat. Een maat zonder
    tekst (melisma loopt door) laat het streepje doorschuiven.
    """
    if not lyrics:
        return
    if "left" in carry and 0 in centers:
        if _lyric_syllabic(lyrics[0]) in {"middle", "end"}:
            right_left = centers[0] - _text_width(_lyric_text(lyrics[0])) / 2.0
            _add_hyphen(
                svg,
                _hyphen_x_beside_bar(carry["left"], right_left, carry.get("bar")),
                lyric_y,
            )
        carry.pop("left")
        carry.pop("bar", None)
    last = len(lyrics) - 1
    if last in centers and _lyric_syllabic(lyrics[last]) in {"begin", "middle"}:
        ext_end = _extend_end_x(melody, lyrics, note_centers, last, melodie=melodie)
        text_right = centers[last] + _text_width(_lyric_text(lyrics[last])) / 2.0
        carry["left"] = ext_end if ext_end is not None else text_right
        if bar_x is not None:
            carry["bar"] = bar_x


def _hyphen_x_beside_bar(left: float, right: float, bar: float | None) -> float:
    """Midden tussen de grepen; valt dat op de maatstreep, dan midden in de
    ruimste kant ervan (als het streepje daar past)."""
    mid = (left + right) / 2.0
    if bar is None or abs(mid - bar) >= HYPHEN_BAR_CLEAR:
        return mid
    gap_left = bar - left
    gap_right = right - bar
    if max(gap_left, gap_right) < 2 * HYPHEN_BAR_CLEAR:
        return mid
    if gap_left >= gap_right:
        return (left + bar) / 2.0
    return (bar + right) / 2.0


def _melisma_groups(sop: list[Ev]) -> list[list[Ev]]:
    """Groepen: lettergreep-noot plus volgende noten zonder eigen lettergreep."""
    groups: list[list[Ev]] = []
    index = 0
    while index < len(sop):
        start = sop[index]
        if start.lyric_index is None:
            index += 1
            continue
        group = [start]
        nxt = index + 1
        while nxt < len(sop) and sop[nxt].lyric_index is None:
            group.append(sop[nxt])
            nxt += 1
        groups.append(group)
        index = nxt
    return groups


def _lyric_syllabic(lyric: dict[str, Any]) -> str:
    return str((lyric.get("syllables") or [{}])[0].get("syllabic") or "")


def _is_word_final_lyric(lyrics: list[dict[str, Any]], index: int) -> bool:
    """O19: verlengstreep alleen ná de laatste lettergreep van het woord."""
    if index < 0 or index >= len(lyrics):
        return False
    syll = _lyric_syllabic(lyrics[index])
    if syll in {"end", "single"}:
        return True
    if syll in {"begin", "middle"}:
        if index + 1 >= len(lyrics):
            return True
        nxt = _lyric_syllabic(lyrics[index + 1])
        return nxt not in {"middle", "end"}
    # Onbekend/leeg: wel extender toestaan (S13).
    return True


def _extend_end_x(
    melody: list[Ev],
    lyrics: list[dict[str, Any]],
    note_centers: dict[tuple[str, int], tuple[float, float]],
    lyric_index: int,
    *,
    melodie: str = "S",
) -> float | None:
    """Rechteruiteinde van de S13-extender bij deze lettergreep, of ``None``."""
    if not _is_word_final_lyric(lyrics, lyric_index):
        return None
    for group in _melisma_groups(melody):
        start = group[0]
        if start.lyric_index != lyric_index:
            continue
        if not any(event.extend for event in group) or len(group) < 2:
            return None
        first = note_centers.get((melodie, group[0].index))
        last = note_centers.get((melodie, group[-1].index))
        if first is None or last is None or last[0] <= first[0] + 8:
            return None
        lyric = lyrics[lyric_index] if lyric_index < len(lyrics) else {}
        x1 = first[0] + _text_width(_lyric_text(lyric)) / 2.0 + 4.0
        x2 = last[0] + 6.0
        if x2 <= x1:
            return None
        return x2
    return None


def _draw_extenders(
    svg: _Svg,
    melody: list[Ev],
    lyrics: list[dict[str, Any]],
    note_centers: dict[tuple[str, int], tuple[float, float]],
    lyric_y: float,
    *,
    melodie: str = "S",
) -> None:
    """S13 + O19: verlengstreep alleen op de laatste lettergreep van het woord."""
    y = lyric_y - 5.0
    for group in _melisma_groups(melody):
        start = group[0]
        if start.lyric_index is None:
            continue
        if not _is_word_final_lyric(lyrics, start.lyric_index):
            continue
        if not any(event.extend for event in group) or len(group) < 2:
            continue
        first = note_centers.get((melodie, group[0].index))
        last = note_centers.get((melodie, group[-1].index))
        if first is None or last is None or last[0] <= first[0] + 8:
            continue
        lyric = lyrics[start.lyric_index] if start.lyric_index < len(lyrics) else {}
        x1 = first[0] + _text_width(_lyric_text(lyric)) / 2.0 + 4.0
        x2 = last[0] + 6.0
        if x2 <= x1:
            continue
        svg.add(
            f'<line class="melisma-extend" data-index="{group[0].index}" '
            f'x1="{x1:.1f}" y1="{y:.1f}" x2="{x2:.1f}" y2="{y:.1f}" '
            f'stroke="black" stroke-width="1"/>'
        )


def _melody_lyric_at(
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    melodie: str,
    note_index: int,
) -> str | None:
    """Lettergreeptekst bij een melodiestem-noot, of ``None`` (melisma/geen greep)."""
    for ev in voices.get(melodie) or []:
        if ev.index != note_index:
            continue
        if ev.lyric_index is None or ev.lyric_index >= len(lyrics):
            return None
        text = _lyric_text(lyrics[ev.lyric_index]).strip()
        return text or None
    return None


def _draw_melodie_vsa(
    svg: _Svg,
    glyphs: SVGGlyphRenderer,
    note_centers: dict[tuple[str, int], tuple[float, float]],
    lyric_y: float,
    vsa_marks: list[tuple[int, int, str, str]],
    vsa_underlines: list[tuple[int, int, str]],
    measure_i: int,
    *,
    melodie: str = "S",
    voices: dict[str, list[Ev]] | None = None,
    lyrics: list[dict[str, Any]] | None = None,
    vsa_width: float = DEFAULT_VSA_WIDTH,
    vsa_em_mul: float = 1.0,
    vsa_strip: _VsaStripLayout | None = None,
) -> None:
    """EHM boven de lettergreep, ELM eronder — via ``svg_glyphs`` (kale VSA).

    O14: EHM/ELM in vaste stroken (pad vanaf lyric); stacks groeien van de
    lyric af binnen de stuk-brede strookhoogte.
    O13: ELM-x-breedte variabel (lettergreep); EHM blijft ``vsa_width`` (O15).
    """
    ehm_width = vsa_width
    em = METRICS.LYRIC_PT * _PT * vsa_em_mul
    if vsa_strip is not None:
        # O14: hele EHM-stapel boven de tekst-bbox; ELM eronder.
        ehm_y = vsa_strip.ehm_anchor_y(lyric_y)
        elm_y = vsa_strip.elm_anchor_y(lyric_y)
    else:
        ehm_y = lyric_y - em
        elm_y = lyric_y + em * 0.25
    for mark_measure, index, token, glyph in vsa_marks:
        if mark_measure != measure_i:
            continue
        center = note_centers.get((melodie, index))
        if center is None:
            continue
        x = center[0] - ehm_width / 2.0
        svg.add(
            f'<g class="vsa-mark" data-voice="{melodie}" data-index="{index}" '
            f'data-ehm="{html.escape(token, quote=True)}">'
        )
        for fragment in glyphs.render_height_modifier([glyph], x, ehm_y, ehm_width):
            svg.add(fragment)
        svg.add("</g>")

    voice_map = voices or {}
    lyric_rows = lyrics or []
    elm_jobs: list[tuple[int, str, float, str | None]] = []
    for mark_measure, index, elm in vsa_underlines:
        if mark_measure != measure_i:
            continue
        center = note_centers.get((melodie, index))
        if center is None:
            continue
        lyric = _melody_lyric_at(voice_map, lyric_rows, melodie, index)
        elm_jobs.append((index, elm, center[0], lyric))
    elm_jobs.sort(key=lambda row: row[2])
    widths = [_elm_x_width(elm, lyric) for _i, elm, _x, lyric in elm_jobs]

    # O13: naburige ELM houden SIGN_GAP; melisma zonder greep mag krimpen tot min.
    for _pass in range(8):
        changed = False
        for i in range(len(elm_jobs) - 1):
            _i0, elm0, x0, lyric0 = elm_jobs[i]
            _i1, elm1, x1, lyric1 = elm_jobs[i + 1]
            w0, w1 = widths[i], widths[i + 1]
            gap = (x1 - w1 / 2.0) - (x0 + w0 / 2.0)
            if gap + 1e-6 >= SIGN_GAP:
                continue
            need = SIGN_GAP - gap
            for idx, elm, lyric in ((i, elm0, lyric0), (i + 1, elm1, lyric1)):
                if lyric is not None or need <= 1e-6:
                    continue
                floor = (
                    ELM_LONG_MIN / 2.0
                    if _elm_is_half_only(elm)
                    else ELM_LONG_MIN
                )
                shrink = min(need, widths[idx] - floor)
                if shrink > 1e-6:
                    widths[idx] -= shrink
                    need -= shrink
                    changed = True
        if not changed:
            break

    for (index, elm, cx, _lyric), width in zip(elm_jobs, widths):
        x = cx - width / 2.0
        svg.add(
            f'<g class="vsa-underline" data-voice="{melodie}" data-index="{index}" '
            f'data-elm="{html.escape(elm, quote=True)}">'
        )
        for fragment in glyphs.render_length_modifier([elm], x, elm_y, width):
            svg.add(fragment)
        svg.add("</g>")


def _draw_soprano_vsa(
    svg: _Svg,
    glyphs: SVGGlyphRenderer,
    note_centers: dict[tuple[str, int], tuple[float, float]],
    lyric_y: float,
    vsa_marks: list[tuple[int, int, str, str]],
    vsa_underlines: list[tuple[int, int, str]],
    measure_i: int,
    *,
    voices: dict[str, list[Ev]] | None = None,
    lyrics: list[dict[str, Any]] | None = None,
    vsa_width: float = DEFAULT_VSA_WIDTH,
    vsa_em_mul: float = 1.0,
    vsa_strip: _VsaStripLayout | None = None,
) -> None:
    """Alias: VSA van de melodiestem (historische naam)."""
    _draw_melodie_vsa(
        svg,
        glyphs,
        note_centers,
        lyric_y,
        vsa_marks,
        vsa_underlines,
        measure_i,
        melodie="S",
        voices=voices,
        lyrics=lyrics,
        vsa_width=vsa_width,
        vsa_em_mul=vsa_em_mul,
        vsa_strip=vsa_strip,
    )
