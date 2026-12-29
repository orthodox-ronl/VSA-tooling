"""Bogen (slurs en ties) en tuplets van de eigen partituur-SVG.

Verplaatst uit ``eigen_svg.py`` (letterlijk, niet gewijzigd). Gebruikt alleen
vaste maten uit ``eigen_svg_basis``; niets hier hangt af van de instelbare
lettergrootte. ``eigen_svg`` importeert deze namen opnieuw."""

from __future__ import annotations

from .eigen_svg_basis import (
    BEAM_WIDTH,
    BOW_EDGE_SP,
    MEASURE_NUMBER_FONT,
    SP,
    _STEM_UP,
    Ev,
    _ev_by_key,
    _glyph_width,
    _head_name,
    _is_up,
    _Svg,
)


# Gevulde boog (S13/L4/S2), vorm en ankers als MuseScore (O18, O23, O25).
BOW_MID_THICK_SP = 0.24  # vulling; met de omtrek 0,29 SP zichtbaar

BOW_HEIGHT_CLEAR_MAX_SP = 4.0  # mag hoger om tussenstokken te ontwijken

# (spanwijdte in SP, waarde): lineair ertussen, daarbuiten de uiterste waarde.
SLUR_HEIGHT_SP = ((2.0, 0.55), (3.7, 0.72), (6.0, 0.92), (12.5, 1.35), (37.0, 2.30), (41.0, 2.40))

TIE_HEIGHT_SP = ((2.0, 0.45), (6.0, 0.70), (12.5, 0.95), (17.0, 1.10))

# Schouder: x-afstand van het stuurpunt tot het uiteinde, als deel van de spanwijdte.
SLUR_SHOULDER = ((6.0, 0.25), (12.0, 0.20), (14.0, 0.20), (37.0, 0.15))

TIE_SHOULDER = ((0.0, 0.20),)

# O18: slur aan stokzijde — net binnen het stokuiteinde, iets naast de stok.
SLUR_TIP_INSET_SP = 0.50

SLUR_STEM_SIDE_SP = 0.35

SLUR_HEAD_OFF_SP = 1.39  # zonder stok: vanaf nootcentrum, buiten de tie (O25)

SLUR_OBSTACLE_CLEAR_SP = 0.20

# O38: boog onder de koppen (eenstemmig, ``bogen="auto"``): afstand tot het kopcentrum.
SLUR_UNDER_HEAD_OFF_SP = 0.90

BOGEN_KEUZES: tuple[str, ...] = ("standaard", "onder", "auto", "boven")

BOGEN_DEFAULT = "standaard"

# O38: stokrichting bij eenstemmig. ``standaard`` = per noot (middelste
# lijn), ``omhoog`` = alle stokken omhoog (zoals de sopraan in SATB).
STOKKEN_KEUZES: tuple[str, ...] = ("standaard", "omhoog")

STOKKEN_DEFAULT = "standaard"

# O40: balken bij eenstemmig. ``lettergreep`` = alleen binnen een melisma
# (traditioneel vocaal), ``tel`` = per tel (modern, zoals SATB).
BALKEN_KEUZES: tuple[str, ...] = ("lettergreep", "tel")

BALKEN_DEFAULT = "lettergreep"

# Extra marge onder een boog die de tekst omlaag duwt (``bogen="onder"``).
SLUR_UNDER_LYRIC_PAD_SP = 0.30

# Aan een balk hangende noot: de boog eindigt buiten de balk, niet erdoorheen of erop.
SLUR_BEAM_CLEAR_SP = 0.30

# Ties: aan de kop; stok aan dezelfde kant → ernaast.
TIE_HEAD_OFF_SP = 0.74

TIE_HEAD_SIDE_SP = 0.10

TIE_STEM_SIDE_SP = 0.25


def _slur_anchor(
    letter: str,
    index: int,
    centers: dict[tuple[str, int], tuple[float, float]],
    tips: dict[tuple[str, int], tuple[float, float]],
    *,
    up: bool,
    start: bool,
    beamed: frozenset[tuple[str, int]] = frozenset(),
) -> tuple[float, float] | None:
    """O18: bij een stok net binnen het uiteinde en ernaast; anders boven/onder de kop.

    Hangt de noot aan een balk (``beamed``), dan eindigt de boog buiten de balk
    (aan de stokzijde): zo loopt hij nooit door de verbindingslijn tussen twee
    gebalkte noten en ligt hij er ook niet bovenop.
    """
    center = centers.get((letter, index))
    if center is None:
        return None
    cx, cy = center
    tip = tips.get((letter, index))
    if tip is not None and (tip[1] < cy) != up:
        # O38: stok aan de andere kant dan de boog; de boog hoort aan de kop.
        tip = None
    if tip is None:
        off = SLUR_HEAD_OFF_SP * SP
        return cx, cy - off if up else cy + off
    tip_x, tip_y = tip
    side = SLUR_STEM_SIDE_SP * SP
    if (letter, index) in beamed:
        beyond = BEAM_WIDTH / 2.0 + SLUR_BEAM_CLEAR_SP * SP
        return (tip_x + side if start else tip_x - side), tip_y - beyond if up else tip_y + beyond
    inset = SLUR_TIP_INSET_SP * SP
    return tip_x + side if start else tip_x - side, tip_y + inset if up else tip_y - inset


def _interp(table: tuple[tuple[float, float], ...], x: float) -> float:
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return table[-1][1]


def _bow_t_at(frac: float, shoulder: float) -> float:
    """Parameter ``t`` van de kubische boog waar x op ``frac`` van de spanwijdte ligt."""
    lo, hi = 0.0, 1.0
    for _ in range(40):
        t = (lo + hi) / 2.0
        u = 1.0 - t
        x = 3 * u * u * t * shoulder + 3 * u * t * t * (1.0 - shoulder) + t**3
        lo, hi = (t, hi) if x < frac else (lo, t)
    return (lo + hi) / 2.0


def _bow_height_clearing_obstacles(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    *,
    up: bool,
    obstacles: list[tuple[float, float]],
    thick: float,
    shoulder: float,
) -> float:
    """Minimale booghoogte zodat de binnenrand alle ``(x, tip_y)`` vrijlaat."""
    dx = x2 - x1
    if abs(dx) < 1.0 or not obstacles:
        return 0.0
    clear = SLUR_OBSTACLE_CLEAR_SP * SP
    need = 0.0
    for ox, tip_y in obstacles:
        frac = (ox - x1) / dx
        # Het eerste en laatste uiteinde zijn zelf geen obstakel.
        if frac <= 0.03 or frac >= 0.97:
            continue
        t = _bow_t_at(frac, shoulder)
        lift = 3.0 * t * (1.0 - t)  # y(t) = koorde(x) -/+ lift * C
        chord = y1 + (y2 - y1) * frac
        gap = chord - (tip_y - clear) if up else (tip_y + clear) - chord
        need = max(need, gap / lift)
    if need <= 0.0:
        return 0.0
    # Hoogte in het midden = 0,75 * C van de binnenrand, plus de dikte.
    return 0.75 * need + thick


BOW_PAINT = (
    f'fill="#000" stroke="#000" stroke-width="{BOW_EDGE_SP * SP:.2f}" '
    'stroke-linecap="round" stroke-linejoin="round"'
)


def _filled_bow(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    *,
    up: bool,
    obstacles: list[tuple[float, float]] | None = None,
    tie: bool = False,
) -> tuple[str, float, float]:
    """Gevulde kubische boog: spits aan beide einden. Geeft ``(pad, top, onder)``.

    Hoogte en schouder volgen uit de spanwijdte; ``obstacles`` (stokpunten onder
    de boog) tillen de boog tot de binnenrand vrij blijft (S13).
    """
    span = max(1.0, abs(x2 - x1))
    span_sp = span / SP
    thick = BOW_MID_THICK_SP * SP
    shoulder = _interp(TIE_SHOULDER if tie else SLUR_SHOULDER, span_sp)
    height = _interp(TIE_HEIGHT_SP if tie else SLUR_HEIGHT_SP, span_sp) * SP
    if obstacles:
        need = _bow_height_clearing_obstacles(
            x1, y1, x2, y2, up=up, obstacles=obstacles, thick=thick, shoulder=shoulder
        )
        height = max(height, min(need, BOW_HEIGHT_CLEAR_MAX_SP * SP))
    sign = -1.0 if up else 1.0
    cx1 = x1 + shoulder * (x2 - x1)
    cx2 = x2 - shoulder * (x2 - x1)
    chord1 = y1 + (y2 - y1) * shoulder
    chord2 = y2 - (y2 - y1) * shoulder
    outer = sign * height / 0.75
    inner = sign * max(height - thick, height * 0.15) / 0.75
    path = (
        f"M{x1:.2f},{y1:.2f} "
        f"C{cx1:.2f},{chord1 + outer:.2f} {cx2:.2f},{chord2 + outer:.2f} {x2:.2f},{y2:.2f} "
        f"C{cx2:.2f},{chord2 + inner:.2f} {cx1:.2f},{chord1 + inner:.2f} {x1:.2f},{y1:.2f} Z"
    )
    ys = [
        (1 - t) ** 3 * y1
        + 3 * (1 - t) ** 2 * t * (chord1 + outer)
        + 3 * (1 - t) * t**2 * (chord2 + outer)
        + t**3 * y2
        for t in (i / 40.0 for i in range(41))
    ]
    edge = BOW_EDGE_SP * SP / 2.0
    return path, min(ys) - edge, max(ys) + edge


def _slur_obstacles(
    letter: str,
    indices: list[int],
    centers: dict[tuple[str, int], tuple[float, float]],
    tips: dict[tuple[str, int], tuple[float, float]],
    *,
    up: bool = True,
    beamed: frozenset[tuple[str, int]] = frozenset(),
) -> list[tuple[float, float]]:
    """Stokuiteinden (of kopcentra zonder stok) onder de melismaboog.

    Bij een gebalkte noot telt de buitenrand van de balk, niet de balkmidden.
    """
    out: list[tuple[float, float]] = []
    for index in indices:
        center = centers.get((letter, index))
        if center is None:
            continue
        tip = tips.get((letter, index))
        if tip is not None and (tip[1] < center[1]) != up:
            # O38: stok aan de andere kant; alleen de kop is een obstakel.
            half = 0.5 * SP
            out.append((center[0], center[1] - half if up else center[1] + half))
        elif tip is None:
            out.append((center[0], center[1]))
        elif (letter, index) in beamed:
            half = BEAM_WIDTH / 2.0
            out.append((tip[0], tip[1] - half if up else tip[1] + half))
        else:
            out.append(tip)
    return out


def _slur_under(
    letter: str,
    present: list[int],
    centers: dict[tuple[str, int], tuple[float, float]],
    grens: float,
    *,
    altijd: bool = False,
    overloop: list[float] | None = None,
    tips: dict[tuple[str, int], tuple[float, float]] | None = None,
) -> tuple[str, float, float] | None:
    """O38: boog onder de koppen.

    ``None`` als hij onder ``grens`` zou komen, behalve bij ``altijd``: dan
    komt hij er toch en gaat het tekort naar ``overloop`` (de tekst schuift
    daarna omlaag).
    """
    first = centers.get((letter, present[0]))
    last = centers.get((letter, present[-1]))
    if first is None or last is None:
        return None
    off = SLUR_UNDER_HEAD_OFF_SP * SP
    heads = [
        (centers[(letter, i)][0], centers[(letter, i)][1] + 0.5 * SP)
        for i in present
        if (letter, i) in centers
    ]
    for i in present:
        # O38: een stok omlaag (of balk eronder) moet de boog ook ontwijken.
        tip = (tips or {}).get((letter, i))
        center = centers.get((letter, i))
        if tip is not None and center is not None and tip[1] > center[1]:
            heads.append((tip[0], tip[1] + BEAM_WIDTH / 2.0))
    path, top, bottom = _filled_bow(
        first[0], first[1] + off, last[0], last[1] + off, up=False, obstacles=heads
    )
    if bottom > grens:
        if not altijd:
            return None
        if overloop is not None:
            overloop.append(bottom - grens)
    return path, top, bottom


def _draw_slurs(
    svg: _Svg,
    voices: dict[str, list[Ev]],
    centers: dict[tuple[str, int], tuple[float, float]],
    tips: dict[tuple[str, int], tuple[float, float]],
    *,
    slur_voices: frozenset[str] | None = None,
    boxes: list[tuple[float, float, float]] | None = None,
    beamed: frozenset[tuple[str, int]] = frozenset(),
    onder_grens: float | None = None,
    onder_altijd: bool = False,
    overloop: list[float] | None = None,
    volg_stokken: bool = False,
) -> tuple[float, float]:
    """Melismaboog (S13/L4/S2 + O18): gevulde boog, ankers op stokzijde.

    ``onder_grens`` (O38, alleen eenstemmig): een boog van de sopraan mag onder
    de koppen, als hij dan boven deze y blijft (de tekst-/VSA-strook); anders
    blijft hij boven.

    ``volg_stokken`` (O38, ``bogen=standaard``): staan alle stokken onder de
    boog omhoog, dan komt hij onder de koppen (zo nodig schuift de tekst);
    anders boven.
    """
    ink_top = 10_000.0
    ink_bottom = -10_000.0
    allowed = slur_voices if slur_voices is not None else frozenset({"S", "A", "T", "B"})
    for letter, evs in voices.items():
        if letter not in allowed and letter[0] not in allowed:
            continue
        starts = [ev.index for ev in evs if ev.slur_start]
        stops = [ev.index for ev in evs if ev.slur_stop]
        up = letter[0] in _STEM_UP
        for start, stop in zip(starts, stops):
            if stop <= start:
                continue
            present = [
                i
                for i in range(start, stop + 1)
                if (letter, i) in centers
            ]
            if len(present) < 2:
                continue
            a = _slur_anchor(letter, present[0], centers, tips, up=up, start=True, beamed=beamed)
            b = _slur_anchor(letter, present[-1], centers, tips, up=up, start=False, beamed=beamed)
            if a is None or b is None:
                continue
            onder = None
            altijd = onder_altijd
            if volg_stokken:
                by_index = {ev.index: ev for ev in evs}
                altijd = all(_is_up(by_index[i]) for i in present if i in by_index)
            if onder_grens is not None and letter[0] == "S" and (altijd or not volg_stokken):
                onder = _slur_under(
                    letter,
                    present,
                    centers,
                    onder_grens,
                    altijd=altijd,
                    overloop=overloop,
                    tips=tips,
                )
            if onder is not None:
                path, top, bottom = onder
                svg.add(
                    f'<path class="melisma-slur" data-voice="{letter}" data-from="{start}" '
                    f'data-to="{stop}" data-kant="onder" d="{path}" {BOW_PAINT}/>'
                )
                ink_bottom = max(ink_bottom, bottom)
                continue
            obstacles = _slur_obstacles(letter, present, centers, tips, up=up, beamed=beamed)
            path, top, bottom = _filled_bow(
                a[0], a[1], b[0], b[1], up=up, obstacles=obstacles
            )
            svg.add(
                f'<path class="melisma-slur" data-voice="{letter}" data-from="{start}" '
                f'data-to="{stop}" d="{path}" {BOW_PAINT}/>'
            )
            ink_top = min(ink_top, top)
            if boxes is not None:
                boxes.append((a[0], b[0], top))
            ink_bottom = max(ink_bottom, bottom)
    return ink_top, ink_bottom


def _tie_anchor(
    letter: str,
    index: int,
    centers: dict[tuple[str, int], tuple[float, float]],
    tips: dict[tuple[str, int], tuple[float, float]],
    *,
    start: bool,
    up: bool,
) -> tuple[float, float] | None:
    """O25: tie aan de kop; kruist geen stok aan dezelfde kant."""
    center = centers.get((letter, index))
    if center is None:
        return None
    cx, cy = center
    x = cx + TIE_HEAD_SIDE_SP * SP if start else cx - TIE_HEAD_SIDE_SP * SP
    tip = tips.get((letter, index))
    if tip is not None and (tip[1] < cy) == up:
        if start and tip[0] > cx:
            x = tip[0] + TIE_STEM_SIDE_SP * SP
        elif not start and tip[0] < cx:
            x = tip[0] - TIE_STEM_SIDE_SP * SP
    off = TIE_HEAD_OFF_SP * SP
    return x, cy - off if up else cy + off


def _draw_ties(
    svg: _Svg,
    voices: dict[str, list[Ev]],
    centers: dict[tuple[str, int], tuple[float, float]],
    tips: dict[tuple[str, int], tuple[float, float]],
    boxes: list[tuple[float, float, float]] | None = None,
    onder_grens: float | None = None,
    overloop: list[float] | None = None,
) -> tuple[float, float]:
    """S13/M5a: same-pitch hold als tie (geen melisma-slur).

    O38: heeft de noot een eigen stokrichting, dan komt de tie aan de
    andere kant; komt hij onder ``onder_grens``, dan gaat het tekort naar
    ``overloop`` (de tekst schuift omlaag).
    """
    ink_top = 10_000.0
    ink_bottom = -10_000.0
    for letter, evs in voices.items():
        stem_side_up = letter[0] in {"S", "T"}
        pending: Ev | None = None
        for ev in evs:
            # Eerst stop (keten: middennoot heeft stop+start), dan pas nieuwe start.
            if ev.tie_stop and pending is not None:
                up = stem_side_up if pending.stem_up is None else not pending.stem_up
                a = _tie_anchor(letter, pending.index, centers, tips, start=True, up=up)
                b = _tie_anchor(letter, ev.index, centers, tips, start=False, up=up)
                if a is not None and b is not None and b[0] > a[0] + 4:
                    path, top, bottom = _filled_bow(
                        a[0], a[1], b[0], b[1], up=up, tie=True
                    )
                    svg.add(
                        f'<path class="tie" data-voice="{letter}" '
                        f'data-from="{pending.index}" data-to="{ev.index}" '
                        f'd="{path}" {BOW_PAINT}/>'
                    )
                    ink_top = min(ink_top, top)
                    if boxes is not None:
                        boxes.append((a[0], b[0], top))
                    ink_bottom = max(ink_bottom, bottom)
                    if (
                        not up
                        and pending.stem_up is not None
                        and onder_grens is not None
                        and overloop is not None
                        and bottom > onder_grens
                    ):
                        overloop.append(bottom - onder_grens)
                pending = None
            if ev.tie_start:
                pending = ev
    return ink_top, ink_bottom


# Triool-haak: afstand tot stokuiteinde/kop, haakje aan de uiteinden, cijfer.
TUPLET_GAP_SP = 0.9

TUPLET_HOOK_SP = 0.6

TUPLET_LINE_SP = 0.12

TUPLET_NUMBER_SP = 2.2


def _tuplet_bracket_voices(voices: dict[str, list[Ev]]) -> list[str]:
    """Haak alleen boven de sopraan en onder de bas (buitenkant van het
    systeem): een triool op de L-regel geldt voor alle stemmen tegelijk, en
    haken tussen de balken zouden de tekst raken. Eenstemmig: die ene stem.
    """
    with_tuplets = [
        letter for letter, evs in voices.items() if any(ev.tuplet for ev in evs)
    ]
    outer = [letter for letter in ("S", "B") if letter in with_tuplets]
    return outer or with_tuplets[:1]


def _draw_tuplets(
    svg: _Svg,
    voices: dict[str, list[Ev]],
    centers: dict[tuple[str, int], tuple[float, float]],
    tips: dict[tuple[str, int], tuple[float, float]],
    boxes: list[tuple[float, float, float]] | None = None,
) -> tuple[float, float]:
    """Triool ``3{…}``: haak met cijfer aan de stokkant van de groep."""
    ink_top = 10_000.0
    ink_bottom = -10_000.0
    for letter in _tuplet_bracket_voices(voices):
        up = letter in _STEM_UP
        group: list[Ev] = []
        for ev in voices.get(letter) or []:
            if ev.tuplet_start:
                group = []
            if ev.tuplet:
                group.append(ev)
            if not (ev.tuplet_stop and group):
                continue
            keys = [(letter, g.index) for g in group if (letter, g.index) in centers]
            group = []
            if not keys:
                continue
            xs: list[float] = []
            ys: list[float] = []
            for key in keys:
                cx, cy = centers[key]
                ev_g = _ev_by_key(voices, key)
                half = _glyph_width(_head_name(ev_g)) / 2 if ev_g else SP * 0.6
                xs.extend([cx - half, cx + half])
                tip = tips.get(key)
                ys.append(cy)
                if tip is not None:
                    ys.append(tip[1])
            left, right = min(xs), max(xs)
            gap = TUPLET_GAP_SP * SP
            hook = TUPLET_HOOK_SP * SP
            if up:
                y = min(ys) - gap
                y_hook = y + hook
            else:
                y = max(ys) + gap
                y_hook = y - hook
            size = TUPLET_NUMBER_SP * SP
            mid = (left + right) / 2
            half_gap = size * 0.45
            width = TUPLET_LINE_SP * SP
            paint = (
                f'fill="none" stroke="#000" stroke-width="{width:.2f}" '
                'stroke-linecap="butt"'
            )
            svg.add(
                f'<path class="tuplet-bracket" data-voice="{letter}" '
                f'd="M{left:.2f},{y_hook:.2f} L{left:.2f},{y:.2f} '
                f'L{mid - half_gap:.2f},{y:.2f} M{mid + half_gap:.2f},{y:.2f} '
                f'L{right:.2f},{y:.2f} L{right:.2f},{y_hook:.2f}" {paint}/>'
            )
            number = str(keys and _ev_by_key(voices, keys[0]).tuplet or 3)
            base = y + size * 0.35
            svg.add(
                f'<text class="tuplet-number" data-voice="{letter}" '
                f'x="{mid:.2f}" y="{base:.2f}" text-anchor="middle" '
                f"font-family=\"'{MEASURE_NUMBER_FONT}', 'Edwin', serif\" "
                f'font-style="italic" font-size="{size:.2f}" fill="#000">'
                f"{number}</text>"
            )
            top = min(y, y_hook, base - size * 0.75)
            bottom = max(y, y_hook, base)
            if up:
                ink_top = min(ink_top, top)
                if boxes is not None:
                    boxes.append((left, right, top))
            else:
                ink_bottom = max(ink_bottom, bottom)
    return ink_top, ink_bottom
