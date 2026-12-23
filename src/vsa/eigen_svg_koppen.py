"""Plaatsing van noten bij een secunde of unisono in de eigen partituur-SVG.

Verplaatst uit ``eigen_svg.py`` (letterlijk, niet gewijzigd). Gebruikt alleen
vaste maten uit ``eigen_svg_basis``; niets hier hangt af van de instelbare
lettergrootte. ``eigen_svg`` importeert deze namen opnieuw."""

from __future__ import annotations

from .eigen_svg_basis import (
    _diatonic,
    _dots,
    Ev,
    _ev_by_key,
    _glyph_width,
    _half_width,
    _head_name,
    _STAFF_OF,
    UNISON_DOT_PAD,
)


def _unison_heads_compatible(a: Ev, b: Ev) -> bool:
    """M6: gedeelde kop alleen bij gelijke kopvorm en stippen."""
    if a.rest or b.rest or a.spacer or b.spacer:
        return False
    return _head_name(a) == _head_name(b) and _dots(a.elm) == _dots(b.elm)


def _unison_center_separation(left: Ev, right: Ev) -> float:
    """Afstand tussen kopcentra bij offset-unisono (O11).

    Koppen (vrijwel) volledig naast elkaar; als de linker stippen heeft,
    extra wit zodat die stippen vrij blijven naast de rechter kop.
    """
    width = max(_glyph_width(_head_name(left)), _glyph_width(_head_name(right)))
    sep = width
    if _dots(left.elm) > 0:
        sep += UNISON_DOT_PAD + _glyph_width("augmentationDot")
    return sep


def _is_second(a: Ev, b: Ev) -> bool:
    """Twee gepitchte noten op diatonische afstand 1 (seconde)."""
    if (
        a.rest
        or b.rest
        or a.spacer
        or b.spacer
        or a.step is None
        or b.step is None
        or a.octave is None
        or b.octave is None
    ):
        return False
    return abs(_diatonic(a.step, a.octave) - _diatonic(b.step, b.octave)) == 1


def _second_center_separation(upper: Ev, lower: Ev) -> float:
    """O11 seconde: verschuiving van de onderste kop t.o.v. de kolomas.

    Hangt alleen van de kopbreedtes af — nooit van punten. Punten staan in
    één kolom rechts van de meest rechtse kop (``_second_dot_column_x``).
    """
    return _half_width(_head_name(upper)) + _half_width(_head_name(lower)) + 1.0


def _second_pairs_at(voices: dict[str, list[Ev]], t: float) -> list[tuple[Ev, Ev]]:
    """Seconde-paren (boven, onder) op dit starttijdstip."""
    pairs: list[tuple[Ev, Ev]] = []
    # Met gesplitste stemmen (``B2``) doet elke stem van de letter mee.
    combos = [
        (up_v, down_v)
        for upper_letter, lower_letter in (("S", "A"), ("T", "B"))
        for up_v in voices
        if up_v[0] == upper_letter
        for down_v in voices
        if down_v[0] == lower_letter
    ]
    for up_v, down_v in combos:
        ups = [
            ev
            for ev in voices.get(up_v, [])
            if abs(ev.start - t) < 1e-9
            and not ev.rest
            and not ev.spacer
            and ev.step is not None
            and ev.octave is not None
        ]
        downs = [
            ev
            for ev in voices.get(down_v, [])
            if abs(ev.start - t) < 1e-9
            and not ev.rest
            and not ev.spacer
            and ev.step is not None
            and ev.octave is not None
        ]
        for upper in ups:
            for lower in downs:
                if _is_second(upper, lower):
                    pairs.append((upper, lower))
    return pairs


def _second_offset_at(voices: dict[str, list[Ev]], t: float) -> float:
    """Maximale rechtsverschuiving voor een seconde op dit starttijdstip."""
    best = 0.0
    for upper, lower in _second_pairs_at(voices, t):
        best = max(best, _second_center_separation(upper, lower))
    return best


def _second_dot_column_x(
    voices: dict[str, list[Ev]],
    note_centers: dict[tuple[str, int], tuple[float, float]],
) -> dict[tuple[str, int], float]:
    """O11: eerste-punt-x voor noten in een seconde (gedeelde kolom).

    Kolom = rechts van de meest rechtse kop + ``UNISON_DOT_PAD``. Elke stem
    houdt haar eigen punt-hoogte (lijn/tussenruimte).
    """
    out: dict[tuple[str, int], float] = {}
    seen_t: set[float] = set()
    for letter, evs in voices.items():
        for ev in evs:
            seen_t.add(ev.start)
    for t in sorted(seen_t):
        for upper, lower in _second_pairs_at(voices, t):
            uk = (upper.voice, upper.index)
            lk = (lower.voice, lower.index)
            if uk not in note_centers or lk not in note_centers:
                continue
            ux, _uy = note_centers[uk]
            lx, _ly = note_centers[lk]
            right = max(
                ux + _half_width(_head_name(upper)),
                lx + _half_width(_head_name(lower)),
            )
            col = right + UNISON_DOT_PAD
            if _dots(upper.elm) > 0:
                out[uk] = col
            if _dots(lower.elm) > 0:
                out[lk] = col
    return out


def _resolve_second_noteheads(
    voices: dict[str, list[Ev]],
    note_centers: dict[tuple[str, int], tuple[float, float]],
) -> None:
    """O11 seconde: S/T op de kolomas; A/B schuift naar rechts."""
    seen_t = {ev.start for evs in voices.values() for ev in evs}
    for t in sorted(seen_t):
        # Een onderstem met twee bovenburen (S en S2) schuift maar een keer.
        shifts: dict[tuple[str, int], float] = {}
        for upper, lower in _second_pairs_at(voices, t):
            key = (lower.voice, lower.index)
            sep = _second_center_separation(upper, lower)
            shifts[key] = max(shifts.get(key, 0.0), sep)
        for key, sep in shifts.items():
            if key not in note_centers:
                continue
            cx, cy = note_centers[key]
            note_centers[key] = (cx + sep, cy)


def _unison_spread_at(voices: dict[str, list[Ev]], t: float) -> float:
    """Maximale centrum-scheiding voor offset-unisono op dit starttijdstip."""
    order = {"S": 0, "A": 1, "T": 0, "B": 1}
    best = 0.0
    for staff in ("treble", "bass"):
        pitched = [
            ev
            for letter, evs in voices.items()
            for ev in evs
            if _STAFF_OF.get(letter[0]) == staff
            and abs(ev.start - t) < 1e-9
            and not ev.rest
            and not ev.spacer
            and ev.step is not None
            and ev.octave is not None
        ]
        by_pitch: dict[tuple[str, int, float], list[Ev]] = {}
        for ev in pitched:
            key = (ev.step, ev.octave, round(float(ev.alter or 0.0), 4))
            by_pitch.setdefault(key, []).append(ev)
        for group in by_pitch.values():
            if len(group) < 2:
                continue
            group.sort(key=lambda e: (order.get(e.voice[0], 9), e.voice, e.index))
            left, right = group[0], group[1]
            if _unison_heads_compatible(left, right):
                continue
            best = max(best, _unison_center_separation(left, right))
    return best


def _resolve_unison_noteheads(
    voices: dict[str, list[Ev]],
    note_centers: dict[tuple[str, int], tuple[float, float]],
) -> set[tuple[str, int]]:
    """Unisono: gedeelde kop (M6) of naast elkaar zonder overlap (O11).

    Geeft de sleutels terug waarvan de kop (en stippen) onderdrukt worden
    omdat de partner de gedeelde kop tekent.
    """
    suppress_head: set[tuple[str, int]] = set()
    buckets: dict[tuple[str, float, int], list[tuple[str, int]]] = {}
    for letter, evs in voices.items():
        staff = _STAFF_OF[letter[0]]
        for ev in evs:
            key = (letter, ev.index)
            if key not in note_centers or ev.rest or ev.step is None or ev.octave is None:
                continue
            _cx0, cy = note_centers[key]
            bucket = (staff, round(ev.start, 4), int(round(cy)))
            buckets.setdefault(bucket, []).append(key)
    order = {"S": 0, "A": 1, "T": 0, "B": 1}
    for keys in buckets.values():
        if len(keys) < 2:
            continue
        keys.sort(key=lambda k: (order.get(k[0][0], 9), k[0], k[1]))
        evs = [_ev_by_key(voices, k) for k in keys]
        if (
            len(keys) == 2
            and evs[0] is not None
            and evs[1] is not None
            and _unison_heads_compatible(evs[0], evs[1])
        ):
            # Zelfde centrum; tweede stem tekent geen kop (wel stok).
            suppress_head.add(keys[1])
            continue
        n = len(keys)
        if (
            n > 2
            and all(ev is not None for ev in evs)
            and all(_unison_heads_compatible(evs[0], ev) for ev in evs[1:])
        ):
            suppress_head.update(keys[1:])
            continue
        if (
            n == 2
            and evs[0] is not None
            and evs[1] is not None
        ):
            sep = _unison_center_separation(evs[0], evs[1])
        else:
            sep = _glyph_width("noteheadBlack")
        for i, key in enumerate(keys):
            dx = (i - (n - 1) / 2.0) * sep
            cx, cy = note_centers[key]
            note_centers[key] = (cx + dx, cy)
    return suppress_head
