"""Basis van de eigen partituur-SVG: gedeelde maten, notenwaarden en tekenhulp.

Verplaatst uit ``eigen_svg.py`` (letterlijk, niet gewijzigd) zodat andere
onderdelen (bogen, tuplets) hierop kunnen bouwen zonder kringverwijzing.
``eigen_svg`` importeert deze namen opnieuw, dus ``vsa.eigen_svg.Ev`` enzovoort
blijft werken. Hier staat niets dat tijdens een render verandert (geen
``LYRIC_PT`` en dergelijke)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .bravura_glyphs import GLYPHS, STAFF_UNITS


SP = 12.0

BOW_EDGE_SP = 0.05  # omtrek van de gevulde boog: de spitsen blijven zichtbaar

MEASURE_NUMBER_FONT = "VSA Maatcijfers"  # cijfers uit Edwin, zie assets/fonts

# MuseScore beamWidth is 0,5 spatium. De balk was 2,4 px; dit zit daar tegenaan.
BEAM_WIDTH = 6.0

# Leland/SMuFL: één staff space = 250 font-eenheden.
GLYPH_SCALE = SP / STAFF_UNITS


def _glyph_width(name: str) -> float:
    _d, x0, _y0, x1, _y1 = GLYPHS[name]
    return (x1 - x0) * GLYPH_SCALE


def _head_name(ev: Ev) -> str:
    if ev.breve:
        return "noteheadDoubleWhole"
    if _whole(ev.elm):
        return "noteheadWhole"
    if _note_open(ev.elm):
        return "noteheadHalf"
    return "noteheadBlack"


_STEM_UP = frozenset({"S", "T"})


@dataclass
class Ev:
    voice: str
    index: int
    start: float
    end: float
    step: str | None
    octave: int | None
    alter: float
    elm: str
    lyric_index: int | None
    spacer: bool
    breve: bool
    stemless: bool
    slur_start: bool
    slur_stop: bool
    tie_start: bool
    tie_stop: bool
    extend: bool
    rest: bool
    marks: dict[str, Any] = field(default_factory=dict)
    # Triool ``3{…}``: aantal (3) en begin/eind van de groep.
    tuplet: int | None = None
    tuplet_start: bool = False
    tuplet_stop: bool = False
    # O38: stokrichting per noot (eenstemmig, standaardnotatie); ``None`` =
    # per stem (S/T omhoog, A/B omlaag).
    stem_up: bool | None = None
    # O40: balk alleen binnen een lettergreep (traditioneel vocaal).
    beam_syllable: bool = False


def _is_up(ev: Ev) -> bool:
    """Stok omhoog? O38-keuze per noot, anders de vaste richting van de stem."""
    if ev.stem_up is not None:
        return ev.stem_up
    return ev.voice in _STEM_UP


def _note_open(elm: str) -> bool:
    return elm.startswith("_")


def _whole(elm: str) -> bool:
    return elm.startswith("__")


class _Svg:
    def __init__(self) -> None:
        self.parts: list[str] = []

    def add(self, fragment: str) -> None:
        self.parts.append(fragment)


def _ev_by_key(voices: dict[str, list[Ev]], key: tuple[str, int]) -> Ev | None:
    letter, index = key
    for ev in voices.get(letter) or []:
        if ev.index == index:
            return ev
    return None
