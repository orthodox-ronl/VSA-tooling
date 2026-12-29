"""Kolomindeling van de eigen partituur-SVG: noten per tijdstip, de afstand
daartussen, voortekens en overhang naar links en rechts.

Verplaatst uit ``eigen_svg.py`` (letterlijk, niet gewijzigd). ``eigen_svg``
importeert deze namen opnieuw."""

from __future__ import annotations

from typing import Any

from .eigen_marks import trailing_mark_width
from .pitch_resolver import key_fifths
from .eigen_svg_basis import (
    _ACCIDENTAL_BRAVURA,
    ACCIDENTAL_HEAD_GAP,
    ACCIDENTAL_PREV_GAP,
    BAR_PAD,
    _diatonic,
    _dots,
    _elm_quarters,
    _elm_x_width,
    Ev,
    FIRST_NOTE_AFTER_SIG_SP,
    _glyph_width,
    _half_width,
    _head_name,
    _lyric_text,
    METRICS,
    NOTE_HALF,
    _note_open,
    _parse_do,
    _shows_length,
    SIGN_GAP,
    SP,
    _STAFF_OF,
    _text_width,
    _TREBLE_MIDDLE_DIATONIC,
    UNISON_DOT_PAD,
    _whole,
)
from .eigen_svg_splitsing import uitsteek
from .eigen_svg_koppen import (
    _second_center_separation,
    _second_pairs_at,
    _unison_spread_at,
)
from .eigen_svg_stokken import _beam_groups


def _first_column_x(
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    t: float,
    *,
    key_ref: tuple[float, float],
    visible: dict[tuple[str, int], str | None],
    vsa_width: float,
    ehm_indices: frozenset[int] | None,
    melodie: str,
) -> float:
    """O17: x van de eerste kolom van een systeem.

    De eerste kop begint ``FIRST_NOTE_AFTER_SIG_SP`` na de voortekening. Tekst en
    EHM/ELM mogen daarvóór uitsteken (andere hoogte), maar niet voorbij de
    linkerrand van de voortekening. Een eigen voorteken houdt O9-wit.
    """
    sig_right, sig_left = key_ref
    kw = dict(visible=visible, ehm_indices=ehm_indices, melodie=melodie)
    # Linkerinkt van de koppen zelf (incl. O11-spreiding), zonder en met voorteken.
    head = _column_left_hang(
        voices, [], t, vsa_width=0.0, **{**kw, "visible": {}}
    )
    music = _column_left_hang(voices, [], t, vsa_width=0.0, **kw)
    full = _column_left_hang(voices, lyrics, t, vsa_width=vsa_width, **kw)
    x = sig_right + FIRST_NOTE_AFTER_SIG_SP * SP + head
    if music > head + 0.01:
        x = max(x, sig_right + SP + music)
    return max(x, sig_left + full)


def _assign_standard_stems(evs: list[Ev]) -> None:
    """O38: stokrichting zoals gebruikelijk bij eenstemmige muziek.

    Eén noot: onder de middelste lijn omhoog, op of boven die lijn omlaag.
    Een balkgroep krijgt één richting: de noot die het verst van de middelste
    lijn ligt beslist; bij gelijke afstand omlaag.
    """
    notes = [ev for ev in evs if not ev.rest and ev.step is not None and ev.octave is not None]

    def afstand(ev: Ev) -> int:
        return _diatonic(ev.step or "B", ev.octave or 4) - _TREBLE_MIDDLE_DIATONIC

    for ev in notes:
        ev.stem_up = afstand(ev) < 0
    drawable = [
        ev
        for ev in notes
        if not ev.spacer and not ev.breve and not ev.stemless and not _whole(ev.elm)
    ]
    for group in _beam_groups(drawable):
        hoog = max(afstand(ev) for ev in group)
        laag = min(afstand(ev) for ev in group)
        up = -laag > hoog
        for ev in group:
            ev.stem_up = up


def _q(value: float) -> float:
    return round(value, 4)


def _fifths(doc: dict[str, Any]) -> int:
    """Circle-of-fifths voor de voortekening (G-majeur = +1, F-majeur = -1)."""
    ctx = doc.get("pitchContext") or {}
    do = str(ctx.get("do") or "")
    if not do.strip():
        return 0
    return key_fifths(_parse_do(do), str(ctx.get("mode") or "major"))


def _measure_visible_accidentals(
    voices: dict[str, list[Ev]],
    *,
    fifths: int,
) -> dict[tuple[str, int], str | None]:
    """Leland-voortekens per (stem, index); maat-lokale overerving per balk."""
    from .musicxml_renderer import _visible_accidental

    alters_by_staff: dict[str, dict[str, int]] = {"treble": {}, "bass": {}}
    out: dict[tuple[str, int], str | None] = {}
    for staff in ("treble", "bass"):
        events = [
            ev
            for letter, evs in voices.items()
            for ev in evs
            if _STAFF_OF.get(letter[0]) == staff
            and not ev.rest
            and ev.step is not None
        ]
        events.sort(key=lambda e: (e.start, e.voice, e.index))
        for ev in events:
            mx = _visible_accidental(ev.step, ev.alter, fifths, alters_by_staff[staff])
            out[(ev.voice, ev.index)] = _ACCIDENTAL_BRAVURA.get(mx) if mx else None
    return out


def _events_for_voice(raw: list[dict[str, Any]], voice: str) -> list[Ev]:
    out: list[Ev] = []
    cursor = 0.0
    for index, ev in enumerate(raw):
        if isinstance(ev.get("sourceIndex"), int):
            index = ev["sourceIndex"]
        elm = str((ev.get("duration") or {}).get("elm") or "~")
        dur = _elm_quarters(elm)
        tup = (ev.get("duration") or {}).get("tuplet") or {}
        if not isinstance(tup, dict):
            tup = {}
        tuplet = int(tup["actual"]) if tup.get("actual") else None
        if tuplet:
            dur = dur * int(tup.get("normal") or 2) / tuplet
        pitch = ev.get("pitch")
        step: str | None = None
        octave: int | None = None
        alter = 0.0
        rest = bool(ev.get("rest")) or pitch is None or pitch == "hold"
        if isinstance(pitch, dict):
            rest = False
            step = str(pitch.get("step") or "C")
            octave = int(pitch.get("octave") or 4)
            alter = float(pitch.get("alter") or 0)
        printed = ev.get("print") or {}
        melisma = ev.get("melisma") or {}
        out.append(
            Ev(
                voice=voice,
                index=index,
                start=_q(cursor),
                end=_q(cursor + dur),
                step=step,
                octave=octave,
                alter=alter,
                elm=elm,
                lyric_index=ev.get("lyricIndex") if isinstance(ev.get("lyricIndex"), int) else None,
                spacer=bool(printed.get("spacer")),
                breve=bool(printed.get("breveHead")),
                stemless=bool(printed.get("stemless")),
                slur_start=bool(melisma.get("slurStart")),
                slur_stop=bool(melisma.get("slurStop")),
                tie_start=bool(melisma.get("tieStart")),
                tie_stop=bool(melisma.get("tieStop")),
                extend=bool(melisma.get("extend")),
                rest=rest,
                marks=dict(ev.get("marks") or {}),
                tuplet=tuplet,
                tuplet_start=bool(tup.get("start")),
                tuplet_stop=bool(tup.get("stop")),
            )
        )
        cursor += dur
    return out


def _lyric_width(ev: Ev, lyrics: list[dict[str, Any]]) -> float:
    if ev.lyric_index is None or not 0 <= ev.lyric_index < len(lyrics):
        return 0.0
    return _text_width(_lyric_text(lyrics[ev.lyric_index]))


def _column_gap(starters: list[Ev]) -> float:
    """Duur-vloer voor hartafstand (O12); stippen krijgen iets extra."""
    return _duration_min_center_gap(starters)


def _duration_min_center_gap(prev_starters: list[Ev]) -> float:
    """Minimum centrum↔centrum op basis van notenwaarde (+ stip) van de vorige kolom."""
    sounding = [ev for ev in prev_starters if not ev.rest and not ev.spacer]
    if not sounding:
        return 18.0
    q = max(_elm_quarters(ev.elm) for ev in sounding)
    dotted = 4.0 if any(_dots(ev.elm) > 0 for ev in sounding) else 0.0
    if any(ev.breve for ev in sounding) or q >= 4.0:
        base = 30.0
    elif q >= 2.0 or any(_whole(ev.elm) for ev in sounding):
        base = 28.0
    elif q >= 1.0 or any(_note_open(ev.elm) for ev in sounding):
        base = 26.0
    elif q >= 0.5:
        base = 22.0
    else:
        base = 18.0
    return base + dotted


def _column_accidental_inset(
    starters: list[Ev],
    *,
    visible: dict[tuple[str, int], str | None],
) -> float:
    """Ruimte links van de nootkop voor mol/kruis/herstel (glyph + spleet)."""
    best = 0.0
    for ev in starters:
        name = visible.get((ev.voice, ev.index))
        if name:
            best = max(best, _glyph_width(name) + ACCIDENTAL_HEAD_GAP)
    return best


def _starters_at(voices: dict[str, list[Ev]], t: float) -> list[Ev]:
    return [ev for evs in voices.values() for ev in evs if abs(ev.start - t) < 1e-9]


def _column_vsa_half(
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    t: float,
    *,
    vsa_width: float,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> float:
    """O6/O12/O13: halve EHM/ELM-breedte van de melodiestem op deze kolom.

    Geen streep reserveren waar ``soprano_vsa_plan`` niets schildert.
    ``ehm_indices`` = indices met zichtbare EHM in *deze* maat; ``None`` =
    nog geen plan (schatting): EHM op elke gepitchte melodie-noot.
    ELM volgt ``_elm_x_width`` (O13), niet de vaste EHM-breedte.
    """
    if vsa_width <= 0.0:
        return 0.0
    half = 0.0
    for ev in _starters_at(voices, t):
        if ev.voice != melodie or ev.rest or ev.spacer or ev.step is None:
            continue
        if _shows_length(ev.elm):
            lyric = None
            if ev.lyric_index is not None and 0 <= ev.lyric_index < len(lyrics):
                lyric = _lyric_text(lyrics[ev.lyric_index])
            half = max(half, _elm_x_width(ev.elm, lyric) / 2.0)
        if ehm_indices is None or ev.index in ehm_indices:
            half = max(half, vsa_width / 2.0)
    return half


def _column_left_hang(
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    t: float,
    *,
    visible: dict[tuple[str, int], str | None] | None = None,
    vsa_width: float = 0.0,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> float:
    """Inkt links van het kolomcentrum (voorteken, kop, lyric, EHM/ELM, O11)."""
    visible = visible or {}
    starters = _starters_at(voices, t)
    hangs = [NOTE_HALF]
    head_rx = NOTE_HALF
    for ev in starters:
        if ev.rest or ev.spacer:
            continue
        rx = _half_width(_head_name(ev))
        head_rx = max(head_rx, rx)
        hangs.append(rx)
        lyric_w = _lyric_width(ev, lyrics)
        if lyric_w > 0.0:
            hangs.append(lyric_w / 2.0)
    acc = _column_accidental_inset(starters, visible=visible)
    if acc > 0.0:
        hangs.append(acc + head_rx)
    spread = _unison_spread_at(voices, t)
    if spread > 0.0:
        hangs.append(spread / 2.0 + head_rx)
    hangs.append(uitsteek(voices, t)[0])
    vsa_half = _column_vsa_half(
        voices,
        lyrics,
        t,
        vsa_width=vsa_width,
        ehm_indices=ehm_indices,
        melodie=melodie,
    )
    if vsa_half > 0.0:
        hangs.append(vsa_half)
    return max(hangs)


def _column_right_hang(
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    t: float,
    *,
    vsa_width: float = 0.0,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> float:
    """Inkt rechts van het kolomcentrum (kop, stip, lyric, EHM/ELM, O11)."""
    starters = _starters_at(voices, t)
    second_pairs = _second_pairs_at(voices, t)
    second_keys = {(ev.voice, ev.index) for pair in second_pairs for ev in pair}
    hangs = [NOTE_HALF]
    for ev in starters:
        if ev.rest or ev.spacer:
            continue
        rx = _half_width(_head_name(ev))
        hangs.append(rx)
        after = trailing_mark_width(ev.marks, SP)
        if after:
            dots = _dots(ev.elm)
            hangs.append(rx + after + (UNISON_DOT_PAD + dots * 8.0 if dots else 0.0))
        # Seconde-punten: gedeelde kolom rechts van de meest rechtse kop (hieronder).
        if _dots(ev.elm) > 0 and (ev.voice, ev.index) not in second_keys:
            hangs.append(rx + UNISON_DOT_PAD + _glyph_width("augmentationDot") / 2.0)
        lyric_w = _lyric_width(ev, lyrics)
        if lyric_w > 0.0:
            hangs.append(lyric_w / 2.0)
    spread = _unison_spread_at(voices, t)
    if spread > 0.0:
        head_rx = max(
            _half_width("noteheadWhole"),
            _half_width("noteheadHalf"),
            _half_width("noteheadBlack"),
        )
        hangs.append(
            spread / 2.0
            + head_rx
            + UNISON_DOT_PAD
            + _glyph_width("augmentationDot") / 2.0
        )
    opzij = uitsteek(voices, t)[1]
    if opzij > 0.0:
        dots = max((_dots(ev.elm) for ev in starters), default=0)
        hangs.append(opzij + (UNISON_DOT_PAD + dots * 8.0 if dots else 0.0))
    for upper, lower in second_pairs:
        sep = _second_center_separation(upper, lower)
        right_head = max(
            _half_width(_head_name(upper)),
            sep + _half_width(_head_name(lower)),
        )
        hangs.append(right_head)
        max_dots = max(_dots(upper.elm), _dots(lower.elm))
        if max_dots > 0:
            hangs.append(
                right_head
                + UNISON_DOT_PAD
                + (max_dots - 1) * 8.0
                + _glyph_width("augmentationDot") / 2.0
            )
    vsa_half = _column_vsa_half(
        voices,
        lyrics,
        t,
        vsa_width=vsa_width,
        ehm_indices=ehm_indices,
        melodie=melodie,
    )
    if vsa_half > 0.0:
        hangs.append(vsa_half)
    return max(hangs)


def _apply_accidental_clearance(
    x_at: dict[float, float],
    voices: dict[str, list[Ev]],
    *,
    visible: dict[tuple[str, int], str | None],
) -> dict[float, float]:
    """O9: schuif kolommen zodat vorige noot ↔ voorteken witruimte houdt."""
    if not x_at:
        return x_at
    starts = sorted(x_at.keys())
    out = dict(x_at)
    for i in range(1, len(starts)):
        t = starts[i]
        starters = [ev for evs in voices.values() for ev in evs if ev.start == t]
        inset = _column_accidental_inset(starters, visible=visible)
        if inset <= 0:
            continue
        prev_right = out[starts[i - 1]] + NOTE_HALF
        need_cx = prev_right + ACCIDENTAL_PREV_GAP + inset + NOTE_HALF
        if out[t] + 1e-6 >= need_cx:
            continue
        shift = need_cx - out[t]
        for t2 in starts[i:]:
            out[t2] += shift
    return out


def _min_center_gap(
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    t_prev: float,
    t: float,
    *,
    visible: dict[tuple[str, int], str | None],
    vsa_width: float,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> float:
    """O12: minimum centrum↔centrum (duur, inkt+wit, lyrics)."""
    prev_s = _starters_at(voices, t_prev)
    curr_s = _starters_at(voices, t)
    music = (
        _column_right_hang(
            voices,
            lyrics,
            t_prev,
            vsa_width=vsa_width,
            ehm_indices=ehm_indices,
            melodie=melodie,
        )
        + SIGN_GAP
        + _column_left_hang(
            voices,
            lyrics,
            t,
            visible=visible,
            vsa_width=vsa_width,
            ehm_indices=ehm_indices,
            melodie=melodie,
        )
    )
    dur = _duration_min_center_gap(prev_s)
    w_prev = max((_lyric_width(ev, lyrics) for ev in prev_s), default=0.0)
    w_curr = max((_lyric_width(ev, lyrics) for ev in curr_s), default=0.0)
    lyric = (
        w_prev / 2.0 + METRICS.LYRIC_GAP + w_curr / 2.0
        if w_prev > 0.0 and w_curr > 0.0
        else 0.0
    )
    return max(music, dur, lyric)


def _layout_times(
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    x0: float,
    *,
    visible: dict[tuple[str, int], str | None] | None = None,
    vsa_width: float = 0.0,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> dict[float, float]:
    """Hart van de noot per starttijd (O12-minima; nog geen surplus-verdeling).

    O3: eerste kolom begint ná ``BAR_PAD`` vanaf de linker maatstreep (``x0``).
    O9: voorteken zit in de linker hang van de kolom.
    """
    visible = visible or {}
    starts = sorted({ev.start for evs in voices.values() for ev in evs})
    x_at: dict[float, float] = {}
    prev_t: float | None = None
    for t0 in starts:
        left_hang = _column_left_hang(
            voices,
            lyrics,
            t0,
            visible=visible,
            vsa_width=vsa_width,
            ehm_indices=ehm_indices,
            melodie=melodie,
        )
        if prev_t is None:
            x = x0 + BAR_PAD + left_hang
        else:
            x = x_at[prev_t] + _min_center_gap(
                voices,
                lyrics,
                prev_t,
                t0,
                visible=visible,
                vsa_width=vsa_width,
                ehm_indices=ehm_indices,
                melodie=melodie,
            )
        x_at[t0] = x
        prev_t = t0
    return x_at


def _ensure_lyric_clearance(
    x_at: dict[float, float],
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
) -> dict[float, float]:
    """O10: glyph-randen van opeenvolgende lettergrepen houden ``LYRIC_GAP``.

    Nodig na O6: gelijke nootverdeling mag lettergrepen niet aan elkaar plakken
    (mscz-leesbaarheid reviewpunt 2; mvsa-svg §Leesbaarheid).
    """
    if not x_at:
        return x_at
    starts = sorted(x_at.keys())
    widths: dict[float, float] = {}
    for t in starts:
        starters = _starters_at(voices, t)
        w = max((_lyric_width(ev, lyrics) for ev in starters), default=0.0)
        if w > 0.0:
            widths[t] = w
    lyric_times = [t for t in starts if t in widths]
    out = dict(x_at)
    for i in range(1, len(lyric_times)):
        t_prev, t = lyric_times[i - 1], lyric_times[i]
        need = out[t_prev] + widths[t_prev] / 2.0 + METRICS.LYRIC_GAP + widths[t] / 2.0
        if out[t] + 1e-6 >= need:
            continue
        shift = need - out[t]
        for t2 in starts:
            if t2 >= t - 1e-9:
                out[t2] += shift
    return out


def _ensure_column_clearance(
    x_at: dict[float, float],
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    *,
    visible: dict[tuple[str, int], str | None],
    vsa_width: float = 0.0,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> dict[float, float]:
    """O12: opeenvolgende kolommen houden duur-/inkt-/lyric-minima."""
    if not x_at:
        return x_at
    starts = sorted(x_at.keys())
    out = dict(x_at)
    for i in range(1, len(starts)):
        t_prev, t = starts[i - 1], starts[i]
        need = out[t_prev] + _min_center_gap(
            voices,
            lyrics,
            t_prev,
            t,
            visible=visible,
            vsa_width=vsa_width,
            ehm_indices=ehm_indices,
            melodie=melodie,
        )
        if out[t] + 1e-6 >= need:
            continue
        shift = need - out[t]
        for t2 in starts[i:]:
            out[t2] += shift
    return out


def _content_right(
    voices: dict[str, list[Ev]],
    lyrics: list[dict[str, Any]],
    x_at: dict[float, float],
    *,
    visible: dict[tuple[str, int], str | None] | None = None,
    vsa_width: float = 0.0,
    ehm_indices: frozenset[int] | None = None,
    melodie: str = "S",
) -> float:
    """Rechter inkt-rand van noten/lyrics/VSA (alleen rechter hang, O6)."""
    del visible  # voortekens zitten links; tellen niet mee aan de rechterrand
    right = max(x_at.values(), default=0.0) + NOTE_HALF
    for t, cx in x_at.items():
        right = max(
            right,
            cx
            + _column_right_hang(
                voices,
                lyrics,
                t,
                vsa_width=vsa_width,
                ehm_indices=ehm_indices,
                melodie=melodie,
            ),
        )
    return right
