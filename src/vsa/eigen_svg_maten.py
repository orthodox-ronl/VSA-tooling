"""Maten en systemen van de eigen partituur-SVG: stemmen per maat, plaatsing van
de kolommen in een maat, maatlengte en afbreken in systemen.

Verplaatst uit ``eigen_svg.py`` (letterlijk, niet gewijzigd). ``eigen_svg``
importeert deze namen opnieuw."""

from __future__ import annotations

from typing import Any

from .eigen_svg_basis import (
    BAR_PAD,
    Ev,
    MEASURE_GLUE,
    METRICS,
    MIN_BAR_CLEAR,
    SP,
    _system_key_ref,
    _system_preamble,
    _text_width,
)
from .eigen_svg_tekst import _cue_lines, _end_cue_width
from .eigen_svg_tekenen import _bar_strokes
from .eigen_svg_kolommen import (
    _assign_standard_stems,
    _column_left_hang,
    _column_right_hang,
    _content_right,
    _ensure_column_clearance,
    _ensure_lyric_clearance,
    _events_for_voice,
    _first_column_x,
    _layout_times,
    _measure_visible_accidentals,
    _min_center_gap,
)


def _voice_map(measure: dict[str, Any]) -> dict[str, list[Ev]]:
    voices = {
        letter: _events_for_voice(list((measure.get("voices") or {}).get(letter) or []), letter)
        for letter in (
            "S",
            "A",
            "T",
            "B",
            *(v for v in (measure.get("voices") or {}) if len(v) > 1),
        )
    }
    if measure.get("_balken") == "lettergreep":
        for ev in voices["S"]:
            ev.beam_syllable = True
    if measure.get("_stokken") == "standaard":
        _assign_standard_stems(voices["S"])
    return voices


def _bar_extent(style: str) -> float:
    """O23: eerste streep → buitenrand van de laatste (0 bij een enkele streep).

    Een dubbele maatstreep aan het maateinde eindigt op die buitenrand, zodat
    de slotstreep gelijk met de balklijnen sluit.
    """
    strokes = _bar_strokes(style)
    if len(strokes) < 2:
        return 0.0
    return max(offset + width / 2.0 for offset, width in strokes)


def _bar_tail(style: str) -> float:
    """Ruimte die de maatstreep na de eerste streep inneemt (O6 meet tot daar)."""
    if style in {"repeat-end", "repeat-end-section"}:
        return _bar_extent(style) + 18.0  # puntjes links van de streep
    return _bar_extent(style)


def _effective_right_bar_style(
    measure: dict[str, Any],
    *,
    measure_index: int,
    last_index: int,
) -> str:
    """S9: aan het eind van het stuk een slotstreep (dun+dik) i.p.v. enkele streep."""
    style = str((measure.get("bar") or {}).get("right") or "")
    if measure_index == last_index and style in {"", "single"}:
        return "light-heavy"
    return style


def _column_hang(
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    t: float,
    *,
    visible: dict[tuple[str, int], str | None] | None = None,
    vsa_width: float = 0.0,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> float:
    """Uiterste inkt-halvebreedte van de kolom — voor O3-rand en O12."""
    return max(
        _column_left_hang(
            voices,
            lyrics,
            t,
            visible=visible,
            vsa_width=vsa_width,
            ehm_indices=ehm_indices,
            melodie=melodie,
        ),
        _column_right_hang(
            voices,
            lyrics,
            t,
            vsa_width=vsa_width,
            ehm_indices=ehm_indices,
            melodie=melodie,
        ),
    )


def _e6_side_clear(
    left: float,
    right: float,
    left_hang: float,
    right_hang: float,
    n: int,
    *,
    fixed_left_clear: float | None = None,
    fixed_right_clear: float | None = None,
) -> tuple[float, float, float]:
    """O6: zijpad tot de inkt, links = rechts ≈ ½ centrumafstand.

    Meet vanaf de inkt-rand (hang = kop/stok/punt/voorteken/lyric/EHM/ELM).
    Geeft ``(side_clear, c_lo, c_hi)``. Bij *n* gelijke centrumstappen is
    ``side_clear = G/2`` met ``G`` de centrumafstand.

    ``fixed_left_clear`` (O17): pin het linker zijpad; surplus gaat naar rechts
    en tussen de noten, niet naar de spleet voortekening→eerste noot.
    ``fixed_right_clear`` (O6 gedeelde L=R): pin het rechter zijpad evenzo.
    """
    if n < 1:
        mid = (left + right) / 2.0
        return MIN_BAR_CLEAR, mid, mid
    if fixed_left_clear is not None or fixed_right_clear is not None:
        s_left = (
            max(MIN_BAR_CLEAR, float(fixed_left_clear))
            if fixed_left_clear is not None
            else None
        )
        s_right = (
            max(MIN_BAR_CLEAR, float(fixed_right_clear))
            if fixed_right_clear is not None
            else None
        )
        if s_left is None and s_right is not None:
            s_left = s_right
        if s_right is None and s_left is not None:
            s_right = s_left
        assert s_left is not None and s_right is not None
        c_lo = left + s_left + left_hang
        c_hi = right - s_right - right_hang
        if c_hi < c_lo:
            mid = (left + right) / 2.0
            return s_left, mid, mid
        return s_left, c_lo, c_hi
    inner = right - left - left_hang - right_hang
    if inner <= 0.0:
        s = MIN_BAR_CLEAR
        c_lo = left + s + left_hang
        c_hi = right - s - right_hang
        return s, c_lo, c_hi
    # n kolommen → n «vakken» van breedte G; zijpad aan weerszijden = G/2
    # t.o.v. de inkt ⇒ inner = n * G ⇒ G = inner/n ⇒ side = G/2 = inner/(2n).
    s = inner / (2.0 * n)
    s = max(s, MIN_BAR_CLEAR)
    c_lo = left + s + left_hang
    c_hi = right - s - right_hang
    if c_hi < c_lo:
        mid = (left + right) / 2.0
        return s, mid, mid
    return s, c_lo, c_hi


def _measure_left_clear(
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    x_at: dict[float, float],
    origin: float,
    *,
    visible: dict[tuple[str, int], str | None],
    vsa_width: float = 0.0,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> float:
    """O17: witruimte maatbegin (origin) → linker inkt van de eerste kolom."""
    starts = sorted(x_at.keys())
    if not starts:
        return MIN_BAR_CLEAR
    L0 = _column_left_hang(
        voices,
        lyrics,
        starts[0],
        visible=visible,
        vsa_width=vsa_width,
        ehm_indices=ehm_indices,
        melodie=melodie,
    )
    return max(MIN_BAR_CLEAR, (x_at[starts[0]] - L0) - origin)


def _natural_bar_side(
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    x_at: dict[float, float],
    *,
    visible: dict[tuple[str, int], str | None],
    vsa_width: float = 0.0,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> float:
    """O6-schatting voor maatbreedte: ≈ ½ gemiddelde centrumafstand (≥ O3-vloer)."""
    starts = sorted(x_at.keys())
    if len(starts) < 2:
        return max(MIN_BAR_CLEAR, BAR_PAD)
    gaps = [
        x_at[starts[i + 1]] - x_at[starts[i]] for i in range(len(starts) - 1)
    ]
    mean_g = sum(gaps) / len(gaps)
    # Ook rekening met O12-minima (duur/lyric/VSA), niet alleen de huidige x.
    min_gaps = [
        _min_center_gap(
            voices,
            lyrics,
            starts[i],
            starts[i + 1],
            visible=visible,
            vsa_width=vsa_width,
            ehm_indices=ehm_indices,
            melodie=melodie,
        )
        for i in range(len(starts) - 1)
    ]
    mean_min = sum(min_gaps) / len(min_gaps)
    return max(MIN_BAR_CLEAR, 0.5 * mean_g, 0.5 * mean_min)


def _space_note_columns_e6(
    x_at: dict[float, float],
    *,
    left: float,
    right: float,
    voices: dict[str, list[Ev]] | None = None,
    lyrics: list[dict[str, Any]] | None = None,
    visible: dict[tuple[str, int], str | None] | None = None,
    vsa_width: float = 0.0,
    fixed_left_clear: float | None = None,
    fixed_right_clear: float | None = None,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> dict[float, float]:
    """O6: gelijke nootafstand; zijpad links/rechts gelijk ≈ ½ die afstand (tot inkt)."""
    if not x_at or right <= left + 0.5:
        return x_at
    starts = sorted(x_at.keys())
    n = len(starts)
    if voices is None:
        span = right - left
        if n == 1:
            if fixed_left_clear is not None:
                return {starts[0]: left + max(MIN_BAR_CLEAR, fixed_left_clear)}
            return {starts[0]: left + span / 2.0}
        g = span / n
        side = (
            max(MIN_BAR_CLEAR, fixed_left_clear)
            if fixed_left_clear is not None
            else g / 2.0
        )
        return {t: left + side + i * g for i, t in enumerate(starts)}

    lyrics = list(lyrics or [])
    L0 = _column_left_hang(
        voices,
        lyrics,
        starts[0],
        visible=visible,
        vsa_width=vsa_width,
        ehm_indices=ehm_indices,
        melodie=melodie,
    )
    Rn = _column_right_hang(
        voices,
        lyrics,
        starts[-1],
        vsa_width=vsa_width,
        ehm_indices=ehm_indices,
        melodie=melodie,
    )
    _s, c_lo, c_hi = _e6_side_clear(
        left,
        right,
        L0,
        Rn,
        n,
        fixed_left_clear=fixed_left_clear,
        fixed_right_clear=fixed_right_clear,
    )
    if c_hi < c_lo + 0.5:
        if fixed_left_clear is not None:
            return {starts[0]: c_lo} if n == 1 else {
                t: c_lo + i * max(0.0, (c_hi - c_lo) / max(1, n - 1))
                for i, t in enumerate(starts)
            }
        span = right - left
        if n == 1:
            return {starts[0]: left + span / 2.0}
        g = span / n
        return {t: left + g / 2.0 + i * g for i, t in enumerate(starts)}
    if n == 1:
        return {starts[0]: c_lo if fixed_left_clear is not None else (c_lo + c_hi) / 2.0}
    step = (c_hi - c_lo) / (n - 1)
    return {t: c_lo + i * step for i, t in enumerate(starts)}


def _spread_columns_min_plus_equal(
    x_at: dict[float, float],
    *,
    origin: float,
    right_bar: float,
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    visible: dict[tuple[str, int], str | None],
    vsa_width: float = 0.0,
    fixed_left_clear: float | None = None,
    fixed_right_clear: float | None = None,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> dict[float, float]:
    """O12/O2/O6: minima behouden; surplus gelijk; zijpad ≈ ½ nootafstand.

    Ook melismanoten zonder eigen lettergreep krijgen een deel van de extra
    breedte (geen evenredige schaal die hun krappe natuurlijke gaten houdt).
    """
    if not x_at or right_bar <= origin + 0.5:
        return x_at
    starts = sorted(x_at.keys())
    n = len(starts)
    L0 = _column_left_hang(
        voices,
        lyrics,
        starts[0],
        visible=visible,
        vsa_width=vsa_width,
        ehm_indices=ehm_indices,
        melodie=melodie,
    )
    Rn = _column_right_hang(
        voices,
        lyrics,
        starts[-1],
        vsa_width=vsa_width,
        ehm_indices=ehm_indices,
        melodie=melodie,
    )
    _s, c_lo, c_hi = _e6_side_clear(
        origin,
        right_bar,
        L0,
        Rn,
        n,
        fixed_left_clear=fixed_left_clear,
        fixed_right_clear=fixed_right_clear,
    )
    if n == 1:
        if fixed_left_clear is not None:
            return {starts[0]: c_lo}
        if c_hi < c_lo + 0.5:
            return {starts[0]: (origin + right_bar) / 2.0}
        return {starts[0]: (c_lo + c_hi) / 2.0}
    min_gaps = [
        _min_center_gap(
            voices,
            lyrics,
            starts[i],
            starts[i + 1],
            visible=visible,
            vsa_width=vsa_width,
            ehm_indices=ehm_indices,
            melodie=melodie,
        )
        for i in range(n - 1)
    ]
    need = sum(min_gaps)
    if c_hi < c_lo + 0.5 or (c_hi - c_lo) + 1e-6 < need:
        # Te krap voor O6-zijpad + minima: pack vanaf O3-vloer; caller verbreedt.
        x = origin + (
            max(MIN_BAR_CLEAR, fixed_left_clear)
            if fixed_left_clear is not None
            else MIN_BAR_CLEAR
        ) + L0
        out = {starts[0]: x}
        for i, gap in enumerate(min_gaps):
            x += gap
            out[starts[i + 1]] = x
        return out
    extra = (c_hi - c_lo) - need
    add = extra / (n - 1)
    x = c_lo
    out = {starts[0]: x}
    for i, gap in enumerate(min_gaps):
        x += gap + add
        out[starts[i + 1]] = x
    return out


def _repack_measure_columns(
    x_at: dict[float, float],
    *,
    origin: float,
    right_bar: float,
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    visible: dict[tuple[str, int], str | None],
    vsa_width: float = 0.0,
    allow_widen: bool = True,
    fixed_left_clear: float | None = None,
    fixed_right_clear: float | None = None,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> tuple[dict[float, float], float]:
    """O9/O10/O12-minima; O2/O6 vult surplus (gelijk over alle noten).

    ``allow_widen=False`` (O4-stretch): blijft binnen de gegeven ``right_bar``.
    ``fixed_left_clear`` (O17): linker zijpad vast (systeembegin na voortekening).
    ``fixed_right_clear`` (O6): rechter zijpad vast (gedeelde L=R per streep).
    """
    if not x_at:
        return x_at, right_bar
    pack_kw = dict(
        visible=visible,
        vsa_width=vsa_width,
        ehm_indices=ehm_indices,
        melodie=melodie,
    )
    packed = _ensure_column_clearance(dict(x_at), voices, lyrics, **pack_kw)
    packed = _ensure_lyric_clearance(packed, voices, lyrics)
    side = _natural_bar_side(voices, lyrics, packed, **pack_kw)
    pin = (
        max(MIN_BAR_CLEAR, float(fixed_left_clear))
        if fixed_left_clear is not None
        else None
    )
    pin_r = (
        max(MIN_BAR_CLEAR, float(fixed_right_clear))
        if fixed_right_clear is not None
        else None
    )
    side_right = pin_r if pin_r is not None else side
    need = _content_right(voices, lyrics, packed, **pack_kw) + side_right
    if allow_widen:
        right_bar = max(right_bar, need)
    # O6-zijpad: vaste L/R of uit natuurlijke gaten; surplus alleen tussen noten.
    side_fixed = side_right

    def _finalize(placed: dict[float, float]) -> dict[float, float]:
        placed = _ensure_column_clearance(placed, voices, lyrics, **pack_kw)
        return _ensure_lyric_clearance(placed, voices, lyrics)

    def _width_for(placed: dict[float, float]) -> float:
        return _content_right(voices, lyrics, placed, **pack_kw) + side_fixed

    def _fits_bar(placed: dict[float, float], width: float) -> bool:
        """O3: rechter inkt + O6-vloer blijft links van de maatstreep."""
        return (
            _content_right(voices, lyrics, placed, **pack_kw) + MIN_BAR_CLEAR
            <= width + 0.5
        )

    def _equal_raw(width: float) -> dict[float, float]:
        return _space_note_columns_e6(
            packed,
            left=origin,
            right=width,
            voices=voices,
            lyrics=lyrics,
            visible=visible,
            vsa_width=vsa_width,
            fixed_left_clear=pin,
            fixed_right_clear=pin_r,
            ehm_indices=ehm_indices,
            melodie=melodie,
        )

    def _spread_raw(width: float) -> dict[float, float]:
        return _spread_columns_min_plus_equal(
            packed,
            origin=origin,
            right_bar=width,
            voices=voices,
            lyrics=lyrics,
            visible=visible,
            vsa_width=vsa_width,
            fixed_left_clear=pin,
            fixed_right_clear=pin_r,
            ehm_indices=ehm_indices,
            melodie=melodie,
        )

    def _snap_fixed_sides(placed: dict[float, float], width: float) -> dict[float, float]:
        """O6: L én R tegelijk vast t.o.v. hang; surplus blijft tussen de noten."""
        if not placed or (pin is None and pin_r is None):
            return placed
        starts = sorted(placed.keys())
        out = dict(placed)
        L0 = _column_left_hang(
            voices,
            lyrics,
            starts[0],
            visible=visible,
            vsa_width=vsa_width,
            ehm_indices=ehm_indices,
            melodie=melodie,
        )
        Rn = _column_right_hang(
            voices,
            lyrics,
            starts[-1],
            vsa_width=vsa_width,
            ehm_indices=ehm_indices,
            melodie=melodie,
        )
        target_first = (
            origin + pin + L0 if pin is not None else out[starts[0]]
        )
        target_last = (
            width - pin_r - Rn if pin_r is not None else out[starts[-1]]
        )
        if len(starts) == 1:
            if pin is not None and pin_r is not None:
                # Beide pinnen: midden van het toegestane vak.
                lo = origin + pin + L0
                hi = width - pin_r - Rn
                out[starts[0]] = 0.5 * (lo + hi) if hi >= lo else lo
            elif pin is not None:
                out[starts[0]] = target_first
            else:
                out[starts[0]] = target_last
            return out
        old_first = out[starts[0]]
        old_last = out[starts[-1]]
        span_old = old_last - old_first
        span_new = target_last - target_first
        if span_old <= 1e-6:
            return {t: target_first for t in starts}
        if span_new < 0.0:
            mid = 0.5 * (target_first + target_last)
            return {t: mid for t in starts}
        return {
            t: target_first + (out[t] - old_first) / span_old * span_new
            for t in starts
        }

    width = right_bar if not allow_widen else max(right_bar, _width_for(packed))
    # Ruwe gelijke plaatsing vs. finalize: als O12/O10 de kolommen verschuift,
    # of (bij O4 zonder verbreden) de inkt over de streep gaat → spread (O12).
    equal_raw = _equal_raw(width)
    equal = _snap_fixed_sides(_finalize(equal_raw), width)
    need_w = _width_for(equal)
    if allow_widen and need_w > width + 0.5:
        width = need_w
        equal_raw = _equal_raw(width)
        equal = _snap_fixed_sides(_finalize(equal_raw), width)
    equal_stable = all(
        abs(equal[t] - equal_raw[t]) <= 0.75 for t in equal_raw
    )
    if equal_stable and (allow_widen or _fits_bar(equal, width)):
        if allow_widen:
            left_clear = (
                pin
                if pin is not None
                else _measure_left_clear(
                    voices,
                    lyrics,
                    equal,
                    origin,
                    **pack_kw,
                )
            )
            width = max(
                width,
                _content_right(voices, lyrics, equal, **pack_kw) + left_clear,
            )
        return equal, width

    spread_raw = _spread_raw(width)
    spread = _snap_fixed_sides(_finalize(spread_raw), width)
    need_w = _width_for(spread)
    if allow_widen and need_w > width + 0.5:
        width = need_w
        spread_raw = _spread_raw(width)
        spread = _snap_fixed_sides(_finalize(spread_raw), width)
    if allow_widen:
        left_clear = (
            pin
            if pin is not None
            else _measure_left_clear(
                voices,
                lyrics,
                spread,
                origin,
                **pack_kw,
            )
        )
        width = max(
            width,
            _content_right(voices, lyrics, spread, **pack_kw) + left_clear,
        )
    elif not _fits_bar(spread, width):
        # Laatste redmiddel O3: pack vanaf linkervloer; rechterkolom klem binnen
        # de streep (O4 mag de maat niet verbreden).
        starts = sorted(spread.keys())
        if starts:
            Rn = _column_right_hang(
                voices,
                lyrics,
                starts[-1],
                vsa_width=vsa_width,
                ehm_indices=ehm_indices,
                melodie=melodie,
            )
            max_cx = width - MIN_BAR_CLEAR - Rn
            if spread[starts[-1]] > max_cx + 0.5:
                overflow = spread[starts[-1]] - max_cx
                first_cx = spread[starts[0]]
                span = spread[starts[-1]] - first_cx
                if span > 1.0 and len(starts) > 1:
                    scale = max(0.0, (span - overflow) / span)
                    spread = {
                        t: first_cx + (spread[t] - first_cx) * scale
                        for t in starts
                    }
                else:
                    spread = {t: min(spread[t], max_cx) for t in starts}
        spread = _snap_fixed_sides(spread, width)
    return spread, width


def _measure_end(
    measure: dict[str, Any],
    x: float,
    *,
    fifths: int = 0,
    vsa_width: float = 0.0,
    pin_system_left: bool = False,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
    key_ref: tuple[float, float] | None = None,
) -> tuple[dict[str, list[Ev]], dict[float, float], float, float]:
    """Stemmen, x per tijd, x van de eerste noot, x van de rechterstreep.

    ``pin_system_left`` (O17): eerste maat na voortekening — linker zijpad
    vast; cue/surplus rekt die spleet niet mee. Met ``key_ref`` bepaalt de
    voortekening de plaats van de eerste kolom.
    """
    lyrics = list(measure.get("lyrics") or [])
    voices = _voice_map(measure)
    visible = _measure_visible_accidentals(voices, fifths=fifths)
    left_style = str((measure.get("bar") or {}).get("left") or "")
    # Herhaal-/zware beginstreep: ruimte voor streep+puntjes, in balans met _bar_tail rechts.
    origin = x + (18.0 if left_style in {"repeat-start", "heavy-light", "heavy-heavy"} else 0.0)
    pack_kw = dict(
        visible=visible,
        vsa_width=vsa_width,
        ehm_indices=ehm_indices,
        melodie=melodie,
    )
    x_at = _layout_times(voices, lyrics, origin, **pack_kw)
    right_style = str((measure.get("bar") or {}).get("right") or "")
    tail = _bar_tail(right_style)
    natural_right = _content_right(voices, lyrics, x_at, **pack_kw)
    # O3/O6: zijpad tot inkt; bij ≥2 kolommen ≈ ½ gemiddelde centrumafstand.
    side = _natural_bar_side(voices, lyrics, x_at, **pack_kw)
    pin = side if pin_system_left else None
    right_bar = natural_right + side
    if not measure.get("_continuation"):
        cue_w = max((_text_width(line, METRICS.CUE_PT) for line in _cue_lines(measure)), default=0.0)
        if "_cue_min" in measure:
            # O7b: wat deze maat zelf aan breedte moet leveren; de rest mag in de
            # volgende maten zonder eigen @tekst (zie ``_met_cue_ruimte``).
            cue_w = float(measure["_cue_min"])
        end_w = _end_cue_width(measure)
        if end_w:
            cue_w += end_w + (2.0 * SP if cue_w else 0.0)
        if cue_w:
            right_bar = max(right_bar, origin + cue_w + 14.0)
    # O2+O6: bij ruimte (cue of bredere maat) noten herverdelen; O3 houdt grepen uit de streep.
    if x_at and right_bar > origin + 1.0:
        x_at, right_bar = _repack_measure_columns(
            x_at,
            origin=origin,
            right_bar=right_bar,
            voices=voices,
            lyrics=lyrics,
            visible=visible,
            vsa_width=vsa_width,
            fixed_left_clear=pin,
            ehm_indices=ehm_indices,
            melodie=melodie,
        )
    else:
        x_at = _ensure_column_clearance(x_at, voices, lyrics, **pack_kw)
        x_at = _ensure_lyric_clearance(x_at, voices, lyrics)
        side = _natural_bar_side(voices, lyrics, x_at, **pack_kw)
        right_bar = max(
            right_bar,
            _content_right(voices, lyrics, x_at, **pack_kw) + side,
        )
    if (
        pin_system_left
        and key_ref is not None
        and x_at
        and origin == x  # niet bij een herhaal-/zware beginstreep
    ):
        # O17: de maat in zijn geheel naar links; onderlinge nootafstand blijft.
        t0 = min(x_at)
        first = _first_column_x(voices, lyrics, t0, key_ref=key_ref, **pack_kw)
        shift = first - x_at[t0]
        x_at = {t: cx + shift for t, cx in x_at.items()}
        right_bar += shift
        origin = first - _column_left_hang(voices, lyrics, t0, **pack_kw) - MIN_BAR_CLEAR
    end_x = right_bar + tail
    return voices, x_at, origin, end_x


def _pack_segment_balanced(
    spans: list[float],
    capacity: float,
    first_extra: list[float] | None = None,
) -> list[list[int]]:
    """O16: partitie van één segment (tot ``@nieuw-systeem``) in systemen.

    Minimaliseert eerst het aantal één-maat-systemen, daarna de variantie van
    de vulgraad (natuurlijke breedte / capacity), daarna het aantal systemen.
    O8: alleen knippen tussen complete maten; één te brede maat blijft alleen.
    """
    n = len(spans)
    if n == 0:
        return []
    # dp[i] = (lonely, var, nsys, sum_f, sum_f2, prev_j) voor maten [0, i).
    inf = (10**9, 1e18, 10**9, 0.0, 0.0, -1)
    dp: list[tuple[int, float, int, float, float, int]] = [inf] * (n + 1)
    dp[0] = (0, 0.0, 0, 0.0, 0.0, -1)
    for i in range(1, n + 1):
        width = 0.0
        for j in range(i - 1, -1, -1):
            width += spans[j]
            used = width + (first_extra[j] if first_extra else 0.0)
            too_wide = used > capacity + 1e-6
            if too_wide and j < i - 1:
                break
            prev = dp[j]
            if prev[0] >= 10**9:
                if too_wide:
                    break
                continue
            # Enige maat breder dan de regel: toch toestaan (O8).
            fill = min(1.0, used / capacity) if capacity > 1e-9 else 1.0
            lonely = prev[0] + (1 if (i - j) == 1 else 0)
            nsys = prev[2] + 1
            sum_f = prev[3] + fill
            sum_f2 = prev[4] + fill * fill
            mean = sum_f / nsys
            var = max(0.0, sum_f2 / nsys - mean * mean)
            cand = (lonely, var, nsys, sum_f, sum_f2, j)
            cur = dp[i]
            if (cand[0], cand[1], cand[2]) < (cur[0], cur[1], cur[2]):
                dp[i] = cand
            if too_wide:
                break
    groups: list[list[int]] = []
    i = n
    while i > 0:
        j = dp[i][5]
        if j < 0:
            groups.append(list(range(i)))
            break
        groups.append(list(range(j, i)))
        i = j
    groups.reverse()
    return groups


def _zonder_cue_ruimte(measure: dict[str, Any]) -> dict[str, Any]:
    """Dezelfde maat zonder breedte voor de @tekst (O7b: dat volgt na de verdeling)."""
    return {**measure, "_cue_min": 0.0}


def _met_cue_ruimte(
    indexed: list[tuple[int, dict[str, Any]]],
    *,
    fifths: int,
    vsa_width: float,
) -> list[tuple[int, dict[str, Any]]]:
    """O7b: de breedte voor een @tekst bepalen als de maten over de systemen verdeeld zijn.

    De tekst begint bij zijn maat en mag doorlopen in de volgende maten van het
    systeem zonder eigen @tekst (O7a). Een maat hoeft dus alleen zo breed te zijn
    dat de langste regel past tot aan het einde van die maten; wat die maten al
    aan ruimte hebben, hoeft niet nog eens in de eigen maat gereserveerd.
    """
    if not any(_cue_lines(m) and not m.get("_continuation") for _i, m in indexed):
        return indexed
    natuurlijk = [
        _measure_end(_zonder_cue_ruimte(m), 0.0, fifths=fifths, vsa_width=vsa_width)[3] + MEASURE_GLUE
        for _i, m in indexed
    ]
    uit: list[tuple[int, dict[str, Any]]] = []
    for n, (i, m) in enumerate(indexed):
        regels = _cue_lines(m)
        if not regels or m.get("_continuation"):
            uit.append((i, _zonder_cue_ruimte(m)))
            continue
        nodig = max(_text_width(regel, METRICS.CUE_PT) for regel in regels)
        vervolg = 0.0
        for k in range(n + 1, len(indexed)):
            if _cue_lines(indexed[k][1]) and not indexed[k][1].get("_continuation"):
                break
            vervolg += natuurlijk[k]
        uit.append((i, {**m, "_cue_min": max(0.0, nodig - vervolg)}))
    return uit


def _systems(
    measures: list[dict[str, Any]],
    *,
    system_width: float | None,
    show_music: bool,
    fifths: int,
    vsa_width: float = 0.0,
) -> list[list[tuple[int, dict[str, Any]]]]:
    """Groepeer complete maten per systeem (O8 + O16 dichtheidsbalans)."""
    left = 36.0 if show_music else 16.0
    key_ref: tuple[float, float] | None = None
    if show_music:
        content_start, _sig = _system_preamble(left, fifths=fifths)
        prefix = content_start
        key_ref = _system_key_ref(left, fifths=fifths)
    else:
        prefix = left + 8.0

    # Segmenten op harde ``@nieuw-systeem``-grenzen.
    segments: list[list[tuple[int, dict[str, Any]]]] = []
    current: list[tuple[int, dict[str, Any]]] = []
    for index, measure in enumerate(measures):
        if measure.get("newSystem") and current:
            segments.append(current)
            current = []
        current.append((index, measure))
    if current:
        segments.append(current)

    if system_width is None:
        return segments or [[]]

    capacity = float(system_width) - prefix
    if capacity < 1.0:
        capacity = float(system_width)

    groups: list[list[tuple[int, dict[str, Any]]]] = []
    for segment in segments:
        groups.extend(_verdeel_met_cue_ruimte(segment, capacity, prefix, key_ref, fifths, vsa_width))
    return groups or [[]]


def _verdeel_met_cue_ruimte(
    segment: list[tuple[int, dict[str, Any]]],
    capacity: float,
    prefix: float,
    key_ref: tuple[float, float] | None,
    fifths: int,
    vsa_width: float,
) -> list[list[tuple[int, dict[str, Any]]]]:
    """O8 + O16 voor één segment, met O7b: vrijgekomen @tekst-ruimte wordt gebruikt.

    Eerst de gewone verdeling (de @tekst volledig in de eigen maat gerekend). Een
    systeem waarvan een maat met @tekst na O7b smaller wordt, krijgt er maten
    van het volgende systeem bij zolang die passen. Zo wordt het nooit slechter
    dan voorheen: er komen geen systemen bij en andere systemen blijven zoals ze zijn.
    """
    groepen = [list(g) for g in _verdeel_segment(segment, capacity, prefix, key_ref, fifths, vsa_width)]
    k = 0
    while k < len(groepen) - 1:
        groep = groepen[k]
        if _cue_ruimte_vrij(groep, fifths, vsa_width):
            while groepen[k + 1]:
                kandidaat = [*groep, groepen[k + 1][0]]
                if not _cue_ruimte_past([kandidaat], capacity, prefix, key_ref, fifths, vsa_width):
                    break
                groep.append(groepen[k + 1].pop(0))
        if not groepen[k + 1]:
            del groepen[k + 1]
            continue
        k += 1
    return groepen


def _cue_ruimte_vrij(groep: list[tuple[int, dict[str, Any]]], fifths: int, vsa_width: float) -> bool:
    """Wordt een maat met @tekst in dit systeem smaller dan de oude regel gaf (O7b)?"""
    if not any(_cue_lines(m) and not m.get("_continuation") for _i, m in groep):
        return False
    nieuw = _met_cue_ruimte(groep, fifths=fifths, vsa_width=vsa_width)
    for (_i, oud), (_j, nw) in zip(groep, nieuw):
        if _measure_end(oud, 0.0, fifths=fifths, vsa_width=vsa_width)[3] > (
            _measure_end(nw, 0.0, fifths=fifths, vsa_width=vsa_width)[3] + 1.0
        ):
            return True
    return False


def _verdeel_segment(
    segment: list[tuple[int, dict[str, Any]]],
    capacity: float,
    prefix: float,
    key_ref: tuple[float, float] | None,
    fifths: int,
    vsa_width: float,
) -> list[list[tuple[int, dict[str, Any]]]]:
    """O8 + O16 voor één segment: de @tekst volledig in de eigen maat gerekend."""
    spans = [_measure_end(m, 0.0, fifths=fifths, vsa_width=vsa_width)[3] + MEASURE_GLUE for _i, m in segment]
    first_extra = None
    if key_ref is not None:
        # O17: als eerste maat van een systeem is een maat smaller.
        first_extra = [
            _measure_end(
                m,
                prefix,
                fifths=fifths,
                vsa_width=vsa_width,
                pin_system_left=True,
                key_ref=key_ref,
            )[3]
            - prefix
            + MEASURE_GLUE
            - span
            for (_i, m), span in zip(segment, spans)
        ]
    return [[segment[k] for k in lokaal] for lokaal in _pack_segment_balanced(spans, capacity, first_extra)]


def _cue_ruimte_past(
    verdeling: list[list[tuple[int, dict[str, Any]]]],
    capacity: float,
    prefix: float,
    key_ref: tuple[float, float] | None,
    fifths: int,
    vsa_width: float,
) -> bool:
    """Passen de systemen nog als de @tekst-ruimte (O7b) erbij komt? Eén maat alleen mag te breed zijn (O8)."""
    for groep in verdeling:
        if len(groep) < 2:
            continue
        maten = _met_cue_ruimte(groep, fifths=fifths, vsa_width=vsa_width)
        totaal = sum(
            _measure_end(m, 0.0, fifths=fifths, vsa_width=vsa_width)[3] + MEASURE_GLUE for _i, m in maten
        )
        if key_ref is not None:
            eerste = maten[0][1]
            totaal += (
                _measure_end(
                    eerste, prefix, fifths=fifths, vsa_width=vsa_width, pin_system_left=True, key_ref=key_ref
                )[3]
                - prefix
                + MEASURE_GLUE
                - (_measure_end(eerste, 0.0, fifths=fifths, vsa_width=vsa_width)[3] + MEASURE_GLUE)
            )
        if totaal > capacity + 1e-6:
            return False
    return True
