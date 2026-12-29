"""Gesplitste stemmen (``B`` + ``B2``) op een balk in de eigen partituur-SVG.

Een extra stem heeft een naam van meer dan een teken (``B2``). Zonder extra
stem doet niets in deze module iets.

Regels: gelijke toon is een kop (M6, ``_resolve_unison_noteheads``); gelijk
ritme is een gezamenlijke stok of balk; verschillend ritme geeft de extra
stem een eigen stok, naast de andere.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .eigen_svg_basis import _diatonic, _dots, _half_width, _head_name, _is_up, _STAFF_OF, Ev

Key = tuple[str, int]

# Kop aan de andere kant van de stok (secunde binnen een stok).
_OVER_STOK = 0.8
# Wit tussen twee koppen met een eigen stok in dezelfde richting.
_NAAST_GAT = 4.0


def heeft_splitsing(voices: dict[str, list[Ev]]) -> bool:
    return any(len(name) > 1 and evs for name, evs in voices.items())


@dataclass
class Stokgroep:
    """Plaatsing van noten met dezelfde stokrichting op een balk en tijdstip."""

    # Verschuiving van een eigen stok (verschillend ritme), per noot.
    opzij: dict[Key, float] = field(default_factory=dict)
    # Verschuiving van alleen de kop (secunde); de stok blijft staan.
    kop: dict[Key, float] = field(default_factory=dict)
    # Noten die een stok of balk delen (inclusief zichzelf).
    samen: dict[Key, tuple[Key, ...]] = field(default_factory=dict)


def _hoogte(ev: Ev) -> int:
    return _diatonic(ev.step or "C", ev.octave or 4)


def _toon(ev: Ev) -> tuple[str | None, int | None, float]:
    return ev.step, ev.octave, round(float(ev.alter or 0.0), 4)


def stokgroepen(voices: dict[str, list[Ev]]) -> Stokgroep:
    uit = Stokgroep()
    if not heeft_splitsing(voices):
        return uit
    per_plek: dict[tuple[str, bool, float], list[Ev]] = {}
    for name, evs in voices.items():
        for ev in evs:
            if ev.rest or ev.spacer or ev.step is None or ev.octave is None:
                continue
            plek = (_STAFF_OF[name[0]], _is_up(ev), round(ev.start, 4))
            per_plek.setdefault(plek, []).append(ev)
    for (_staff, up, _t), noten in per_plek.items():
        if len(noten) < 2 or all(len(ev.voice) == 1 for ev in noten):
            continue
        # Hoofdstem (B) eerst, dan B2, B3.
        noten.sort(key=lambda ev: (len(ev.voice) > 1, ev.voice, ev.index))
        ritmes: dict[tuple[float, str, int], list[Ev]] = {}
        for ev in noten:
            ritmes.setdefault((ev.end, _head_name(ev), _dots(ev.elm)), []).append(ev)
        al_geplaatst: list[Ev] = []
        rang = 0
        for samen in ritmes.values():
            keys = tuple((ev.voice, ev.index) for ev in samen)
            for key in keys:
                uit.samen[key] = keys
            # Een ander ritme met eigen tonen: naast de vorige zetten. Gelijke
            # toon regelt de unisono-plaatsing al.
            tonen = {_toon(ev) for ev in al_geplaatst}
            if al_geplaatst and not any(_toon(ev) in tonen for ev in samen):
                rang += 1
                dx = rang * (2.0 * _half_width(_head_name(samen[0])) + _NAAST_GAT)
                for key in keys:
                    uit.opzij[key] = dx
            al_geplaatst.extend(samen)
            _secundes(uit, samen, up)
    return uit


def _secundes(uit: Stokgroep, samen: list[Ev], up: bool) -> None:
    """Secunde binnen een stok: een van de koppen aan de andere kant."""
    # Stok omhoog: van onder naar boven, de bovenste naar rechts. Stok omlaag:
    # van boven naar onder, de onderste naar links.
    vast: int | None = None
    verschoven: set[int] = set()
    for ev in sorted(samen, key=_hoogte, reverse=not up):
        hoogte = _hoogte(ev)
        if hoogte in verschoven:
            pass
        elif vast is not None and abs(hoogte - vast) == 1:
            verschoven.add(hoogte)
        else:
            vast = hoogte
    for ev in samen:
        if _hoogte(ev) in verschoven:
            dx = 2.0 * _half_width(_head_name(ev)) - _OVER_STOK
            uit.kop[(ev.voice, ev.index)] = dx if up else -dx


def plaats(groep: Stokgroep, note_centers: dict[Key, tuple[float, float]]) -> None:
    """Pas de kopplaatsen aan; na unisono en secunde tussen de stemmen."""
    # Wat samen een stok deelt, schuift samen mee (bijv. secunde met de tenor).
    for keys in set(groep.samen.values()):
        aanwezig = [k for k in keys if k in note_centers]
        if len(aanwezig) < 2:
            continue
        x = max(note_centers[k][0] for k in aanwezig)
        for k in aanwezig:
            note_centers[k] = (x, note_centers[k][1])
    for dxs in (groep.opzij, groep.kop):
        for key, dx in dxs.items():
            if key in note_centers:
                cx, cy = note_centers[key]
                note_centers[key] = (cx + dx, cy)


def uitsteek(voices: dict[str, list[Ev]], t: float) -> tuple[float, float]:
    """Extra breedte (links, rechts van de kolomas) door verschoven koppen."""
    links = rechts = 0.0
    if not heeft_splitsing(voices):
        return links, rechts
    groep = stokgroepen(voices)
    for name, evs in voices.items():
        for ev in evs:
            key = (name, ev.index)
            if abs(ev.start - t) >= 1e-9 or ev.rest or ev.spacer:
                continue
            dx = groep.opzij.get(key, 0.0) + groep.kop.get(key, 0.0)
            if not dx:
                continue
            reikt = abs(dx) + _half_width(_head_name(ev))
            if dx > 0:
                rechts = max(rechts, reikt)
            else:
                links = max(links, reikt)
    return links, rechts
