"""Een systeem (regel) van de eigen partituur-SVG tekenen: gedeelde maatstreep-
kanten, uitrekken tot de paginabreedte, het systeem zelf en de markeringen.

Verplaatst uit ``eigen_svg.py`` (letterlijk, niet gewijzigd). ``eigen_svg``
importeert deze namen opnieuw."""

from __future__ import annotations

from typing import Any

from .eigen_marks import MarkPainter, MeasureBox, Skyline
from .svg_glyphs import SVGGlyphRenderer
from .eigen_svg_basis import (
    ACCIDENTAL_HEAD_GAP,
    BAR_PAD,
    DEFAULT_VSA_WIDTH,
    _diatonic,
    ELM_DOT_SIZE,
    ELM_LONG_MAX,
    Ev,
    _font_attrs,
    _glyph_width,
    _half_width,
    _head_name,
    MEASURE_GLUE,
    MEASURE_NUMBER_BASELINE_SP,
    MEASURE_NUMBER_FONT,
    MEASURE_NUMBER_SIZE_SP,
    METRICS,
    MIN_BAR_CLEAR,
    _pitch_y,
    _PT,
    SP,
    STACK_STROKE_FACTOR,
    STACK_WIT,
    STAFF_LINE_WIDTH_SP,
    _STAFF_OF,
    _Svg,
    SYSTEM_BOTTOM_PAD,
    _system_key_ref,
    _system_preamble,
    _text_width,
    _VsaStripLayout,
)
from .eigen_svg_bogen import _draw_slurs, _draw_ties, _draw_tuplets
from .eigen_svg_koppen import (
    _resolve_second_noteheads,
    _resolve_unison_noteheads,
    _second_dot_column_x,
)
from .eigen_svg_splitsing import plaats, stokgroepen
from .eigen_svg_stokken import _draw_note, _draw_stems_and_beams, _short_level
from .eigen_svg_tekst import (
    _add_hyphen,
    _cue_bottom_baseline,
    _cue_lines,
    _draw_cues,
    _draw_lyrics,
    HYPHEN_BAR_CLEAR,
    HYPHEN_LINE_END_GAP,
)
from .eigen_svg_tekenen import (
    _draw_barline,
    _draw_bracket,
    _draw_clefs_and_signature,
    _draw_system_start_barline,
)
from .eigen_svg_kolommen import _fifths, _measure_visible_accidentals
from .eigen_svg_maten import (
    _bar_extent,
    _bar_tail,
    _effective_right_bar_style,
    _measure_end,
    _measure_left_clear,
    _met_cue_ruimte,
    _repack_measure_columns,
)
from .eigen_svg_vertikaal import (
    _cx,
    _eenstemmig,
    _heeft_translit,
    _piece_staff_protrusions,
    _vert_pack_o20,
    _VertPack,
    _vsa_strip_layout,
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

    indexed = _met_cue_ruimte(indexed, fifths=fifths, vsa_width=pack_vsa)  # O7b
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
                    cy, pos = _pitch_y(staff_bottom[_STAFF_OF[letter[0]]], bottom_dia[_STAFF_OF[letter[0]]], ev.step, ev.octave)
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
            splitsing = stokgroepen(voices)
            plaats(splitsing, note_centers)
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
                splitsing=splitsing,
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
    painter.repeat_counts(boxes)
    painter.voltas(boxes, doc_measures, content_start)
    painter.jumps_and_tempo(boxes, content_end)
