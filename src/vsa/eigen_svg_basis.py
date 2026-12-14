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

MEASURE_NUMBER_FONT = "Edwin"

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


ALT_TENOR_STEM_MIN = 2.0 * SP

# Unisono met verschillende kopvorm: centra ≈ één kopbreedte uit elkaar
# («vrijwel volledig naast elkaar»); extra ruimte als de linker stippen heeft.
UNISON_DOT_PAD = 7.0

# O9: mol/kruis dicht op eigen kop; wel wit tussen vorige noot en het teken.
ACCIDENTAL_HEAD_GAP = 3.0

LEDGER_WIDTH_SP = 0.16

LEDGER_OVERHANG_SP = 0.33

BEAM_SHIFT = 9.0


def _half_width(name: str) -> float:
    _d, x0, _y0, x1, _y1 = GLYPHS[name]
    return (x1 - x0) * GLYPH_SCALE / 2.0


def _paint_glyph(
    name: str,
    x: float,
    y: float,
    css: str,
    *,
    center: bool = False,
) -> str:
    """Zet een Leland-contour op (x, y). Zonder center ligt font-oorsprong (0, 0) daar."""
    d, x0, y0, x1, y1 = GLYPHS[name]
    if center:
        ox = x - (x0 + x1) / 2.0 * GLYPH_SCALE
        oy = y + (y0 + y1) / 2.0 * GLYPH_SCALE
    else:
        ox = x
        oy = y
    return (
        f'<path class="{css}" d="{d}" fill="black" fill-rule="nonzero" '
        f'transform="translate({ox:.2f},{oy:.2f}) scale({GLYPH_SCALE:.5f},{-GLYPH_SCALE:.5f})"/>'
    )


_ELM_QUARTERS: dict[str, float] = {
    "~": 1.0,
    "-": 1.0,
    "-.": 1.5,
    "~.": 1.5,
    "~..": 1.75,
    "_": 2.0,
    "_.": 3.0,
    "_..": 3.5,
    "__": 4.0,
    "__.": 6.0,
    "__..": 7.0,
    ".": 0.5,
    "..": 0.25,
}

_STEPS = "CDEFGAB"

_STAFF_OF = {"S": "treble", "A": "treble", "T": "bass", "B": "bass"}


def _diatonic(step: str, octave: int) -> int:
    return octave * 7 + _STEPS.index(step)


def _elm_quarters(elm: str) -> float:
    try:
        return _ELM_QUARTERS[elm]
    except KeyError as exc:
        raise ValueError(f"Score-IR-SVG-spike: onbekende ELM {elm!r}") from exc


def _ledger_positions(pos: int) -> list[int]:
    lines: list[int] = []
    if pos <= -2:
        k = -2
        while k >= pos:
            lines.append(k)
            k -= 2
    if pos >= 10:
        k = 10
        while k <= pos:
            lines.append(k)
            k += 2
    return lines


def _dots(elm: str) -> int:
    # ``.`` / ``..`` zijn achtste en zestiende, geen stip.
    if set(elm) <= {"."}:
        return 0
    return elm.count(".")
