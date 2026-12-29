"""Basis van de eigen partituur-SVG: gedeelde maten, notenwaarden en tekenhulp.

Verplaatst uit ``eigen_svg.py`` (letterlijk, niet gewijzigd) zodat andere
onderdelen (bogen, tuplets, tekst) hierop kunnen bouwen zonder kringverwijzing.
``eigen_svg`` importeert deze namen opnieuw, dus ``vsa.eigen_svg.Ev`` enzovoort
blijft werken. Het enige dat tijdens een render verandert, is de lettergrootte;
die staat in ``METRICS`` (onderaan het eerste deel van dit bestand)."""

from __future__ import annotations

from .music import Pitch
from dataclasses import dataclass, field
from typing import Any

from .bravura_glyphs import GLYPHS, STAFF_UNITS
from .source_sans3_advances import (
    SOURCE_SANS3_ADVANCES,
    SOURCE_SANS3_DEFAULT_ADVANCE,
    SOURCE_SANS3_UNITS_PER_EM,
)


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
    return ev.voice[0] in _STEM_UP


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


_PT = 96.0 / 72.0

# L2/S7 bij MuseScore: 13 pt zangtekst bij standaard spatium ≈ letterhoogte
# 2,6 × spatium. Eigen muziekrenderer (keuze B): die *verhouding* is leidend;
# absolute pt volgt SP zodat nootkop en letter dezelfde optiek houden.
LYRIC_TO_SPATIUM = 2.60


class _LetterMaten:
    """Lettergrootte en afgeleide maten van de zangtekst.

    Dit zijn de enige waarden die tijdens een render kunnen veranderen
    (``lyric_pt``/``cue_pt`` van de CLI). Daarom staan ze in één object:
    elk bestand dat ze leest, ziet zo steeds de actuele waarde.
    """

    def __init__(self) -> None:
        self.LYRIC_PT = LYRIC_TO_SPATIUM * SP / _PT
        self.CUE_PT = self.LYRIC_PT * (12.0 / 13.0)
        self.LYRIC_FONT = self.LYRIC_PT * _PT
        # O14: tekst-bbox t.o.v. baseline (Source Sans 3, bij benadering).
        self.LYRIC_ASCENT = 0.80 * self.LYRIC_FONT
        self.LYRIC_DESCENT = 0.28 * self.LYRIC_FONT
        # Gat tussen lettergrepen schaalt met de lettergrootte (voorkomt overlap).
        self.LYRIC_GAP = 10.0 * (self.LYRIC_PT / 13.0) * 1.25


METRICS = _LetterMaten()


FONT_FAMILY = "Source Sans 3"

LYRIC_WEIGHT = "400"

# O12: zichtbaar wit tussen naburige inkt (kop/punt/voorteken/lyric/EHM/ELM).
SIGN_GAP = 4.0


def _font_attrs(pt: float) -> str:
    """SVG font-attributen. Familie met spaties tussen enkele quotes (anders
    leest de browser ``Source Sans 3`` als drie losse namen → serif-fallback)."""
    return (
        f"font-family=\"'{FONT_FAMILY}', sans-serif\" "
        f'font-size="{pt:.0f}pt" font-weight="{LYRIC_WEIGHT}"'
    )


# EHM-breedte (x-projectie): 1,5× zwarte nootkop — niet een magisch getal (O15).
# O13: volle ELM (`_` / `__` / volle deel van `_.`) volgt lettergreep,
# geklemd 1,25×–2,4×; zonder greep 1,5×. Halve streep alleen uit `.`
# (`-.` / `~.` / tweede streep in `_.`) = helft van die volle breedte.
_NOTEHEAD_BLACK_W = _glyph_width("noteheadBlack")

DEFAULT_VSA_WIDTH = 1.5 * _NOTEHEAD_BLACK_W

ELM_LONG_MIN = 1.25 * _NOTEHEAD_BLACK_W

ELM_LONG_MAX = 2.4 * _NOTEHEAD_BLACK_W


def _elm_is_half_only(elm: str) -> bool:
    """Alleen een halve lengtestreep: ``-.`` / ``~.`` (rendering.md ELMs)."""
    return elm in {"-.", "~."}


def _elm_is_full(elm: str) -> bool:
    """Volle lengtestreep (één of gestapeld): ``_``, ``__``, ``_.``, …"""
    if _elm_is_half_only(elm):
        return False
    return bool(elm) and ("_" in elm or elm.startswith("_"))


def _elm_long_width(lyric: str | None, *, cramped: bool = False) -> float:
    """O13: x-breedte van een *volle* ELM-streep."""
    if not lyric:
        return ELM_LONG_MIN if cramped else DEFAULT_VSA_WIDTH
    return max(ELM_LONG_MIN, min(ELM_LONG_MAX, _text_width(lyric)))


def _elm_x_width(elm: str, lyric: str | None, *, cramped: bool = False) -> float:
    """O13: layout-breedte; `_`/`__`/`_.` vol, `-.`/`~.` half (zelfde situatie)."""
    full_w = _elm_long_width(lyric, cramped=cramped)
    if _elm_is_half_only(elm):
        return full_w / 2.0
    if _elm_is_full(elm) or _shows_length(elm):
        return full_w
    return DEFAULT_VSA_WIDTH


@dataclass(frozen=True)
class _VsaStripLayout:
    """O14: stuk-brede EHM/ELM-strook (gelijke hoogte in elk systeem)."""

    ehm_height: float
    elm_height: float
    pad: float
    upper_stack_gap: float
    half_height: float
    upper_stroke: float
    lower_stack_gap: float
    lower_stroke: float
    text_ascent: float = METRICS.LYRIC_ASCENT
    text_descent: float = METRICS.LYRIC_DESCENT

    @property
    def above_lyric_clear(self) -> float:
        """Lyric-baseline → onderkant EHM (stokclip); O20-balkwit zit daarbuiten."""
        return self.text_ascent + self.pad + self.ehm_height

    @property
    def below_lyric_clear(self) -> float:
        """Lyric-baseline → bovenkant ELM (stokclip); O20-balkwit zit daarbuiten."""
        return self.text_descent + self.pad + self.elm_height

    def ehm_anchor_y(self, lyric_y: float) -> float:
        """Y van de onderste EHM-streep (dichtst bij de tekst)."""
        # Onderkant stapel = lyric_y − ascent − pad; anker = centrum van die streep.
        return lyric_y - self.text_ascent - self.pad - self.half_height

    def elm_anchor_y(self, lyric_y: float) -> float:
        """Y van de bovenste ELM-streep (dichtst bij de tekst)."""
        return lyric_y + self.text_descent + self.pad + self.lower_stroke / 2.0


def _shows_length(elm: str) -> bool:
    """``~`` en ``-`` zijn een gewone tel. ``_``, ``__`` en ``.`` zijn een teken."""
    return elm not in {"", "~", "-"}


def _lyric_text(lyric: dict[str, Any]) -> str:
    return "".join(str(s.get("text", "")) for s in lyric.get("syllables") or [])


def _layer_text(lyric: dict[str, Any], number: str) -> str:
    layers = lyric.get("layers") or {}
    parts = layers.get(number) or layers.get(int(number) if number.isdigit() else number) or []
    return "".join(str(part) for part in parts)


def _text_width(text: str, pt: float | None = None) -> float:
    """Tekstbreedte uit Source Sans 3 advance-widths (weight 400)."""
    if not text:
        return 0.0
    use = METRICS.LYRIC_PT if pt is None else pt
    px = use * _PT
    units = sum(
        SOURCE_SANS3_ADVANCES.get(ord(ch), SOURCE_SANS3_DEFAULT_ADVANCE)
        for ch in text
    )
    return (units / SOURCE_SANS3_UNITS_PER_EM) * px


# O5: sleutel → voortekening → (fictieve) eerste maatstreep.
# Ruimte beginstreep → sleutel (screenshot MuseScore: zichtbare spleet).
CLEF_INSET = 10.0

# O23: lijndiktes en bogen als in het MuseScore-product (in spatium).
BARLINE_THIN_SP = 0.18

BARLINE_THICK_SP = 0.50

BARLINE_SPACE_SP = 0.37

# Systeemhaak (S18): Leland bracketTop/Bottom; maten in spatium (sp = SP).
# x=0 = linkerkant beginmaatstreep. Zie docs/plans/eigen-partituur-svg.md.
SYSTEM_BAR_WIDTH_SP = 0.18

BRACKET_X0_SP = -0.90

BRACKET_X1_SP = -0.45

BRACKET_Y_OVERSHOOT_SP = 0.50

BRACKET_GLYPH_SCALE_PER_SP = 0.004  # 1 font-unit = 0.004 sp

MEASURE_NUMBER_BASELINE_SP = 1.90  # baseline op yTop - dit * sp

# Leland U+E003 / U+E004 (font units, y omhoog).
LELAND_BRACKET_TOP = (
    "M484 277C482 278 479 279 477 279C473 279 468 278 466 274C464 271 364 117 "
    "173 117H14C6 117 0 112 0 104V0H122C430 0 489 257 490 260C490 261 491 263 "
    "491 265C491 270 488 274 484 277Z"
)

LELAND_BRACKET_BOTTOM = (
    "M484 -277C488 -274 491 -270 491 -265C491 -263 490 -261 490 -260C489 -257 "
    "430 0 122 0H0V-104C0 -112 6 -117 14 -117H173C364 -117 464 -271 466 -274"
    "C468 -278 473 -279 477 -279C479 -279 482 -278 484 -277Z"
)

SIG_INNER_GAP = 2.0


def _pitch_y(staff_bottom: float, bottom_diatonic: int, step: str, octave: int) -> tuple[float, int]:
    pos = _diatonic(step, octave) - bottom_diatonic
    return staff_bottom - pos * (SP / 2.0), pos


# Voortekening: (G-sleutel, F-sleutel) per kruis/mol, in schrijfvolgorde.
_SHARP_PLACES = (("F5", "F3"), ("C5", "C3"), ("G5", "G3"), ("D5", "D3"),
                 ("A4", "A2"), ("E5", "E3"), ("B4", "B2"))

_FLAT_PLACES = (("B4", "B2"), ("E5", "E3"), ("A4", "A2"), ("D5", "D3"),
                ("G4", "G2"), ("C5", "C3"), ("F4", "F2"))


# O3: minimale zichtbare witruimte maatstreep ↔ inkt (vloer).
# O6: bij genoeg breedte wordt het zijpad ≈ ½ nootafstand (dynamisch).
BAR_PAD = 14.0

NOTE_HALF = 6.0

ACCIDENTAL_PREV_GAP = 8.0

_ACCIDENTAL_BRAVURA = {
    "sharp": "accidentalSharp",
    "flat": "accidentalFlat",
    "natural": "accidentalNatural",
}

# O17: voortekening → linkerrand eerste nootkop (MuseScore-maat).
FIRST_NOTE_AFTER_SIG_SP = 2.5


def _parse_do(raw: str) -> Pitch:
    text = raw.strip()
    step = text[0].upper()
    rest = text[1:]
    alter = 0.0
    if rest.startswith("#"):
        alter = 1.0
        rest = rest[1:]
    elif rest.startswith("b"):
        alter = -1.0
        rest = rest[1:]
    octave = int(rest) if rest else 4
    return Pitch(step=step, octave=octave, alter=alter)


# O38: middelste lijn van de vioolsleutel (B4).
_TREBLE_MIDDLE_DIATONIC = 4 * 7 + 6


# Historisch; O6 deelt de maatstreep — geen extra spleet tussen maten.
MEASURE_GLUE = 0.0

MIN_BAR_CLEAR = SIGN_GAP

MIN_CLEF_SIG_GAP = 10.0

MIN_SIG_BAR_GAP = 10.0

# Voorkeur: ~16 px wit aan weerszijden van het setje (zichtbaar ook bij verkleining).
PREF_SIG_SIDE_GAP = 16.0


def _clef_right(left: float) -> float:
    """Rechterrand van de breedste sleutel (G/F) op dit systeem."""
    ox = left + CLEF_INSET
    rights: list[float] = []
    for name in ("gClef", "fClef"):
        _d, _x0, _y0, x1, _y1 = GLYPHS[name]
        rights.append(ox + x1 * GLYPH_SCALE)
    return max(rights)


def _key_sig_width(*, fifths: int = 0) -> float:
    """Breedte van het voortekening-setje (kruisen bij +, mollen bij -)."""
    count = abs(fifths)
    if count == 0:
        return 0.0
    unit = _glyph_width("accidentalSharp" if fifths > 0 else "accidentalFlat")
    return count * unit + (count - 1) * SIG_INNER_GAP


def _system_preamble(left: float, *, fifths: int = 0) -> tuple[float, float | None]:
    """O5: x van de (fictieve) eerste maatstreep, en linker x van de voortekening.

    De voortekening staat **gecentreerd** tussen sleutelrand en die maatstreep,
    met minstens ``MIN_CLEF_SIG_GAP`` / ``MIN_SIG_BAR_GAP`` witruimte.
    """
    clef_r = _clef_right(left)
    sig_w = _key_sig_width(fifths=fifths)
    if sig_w <= 0:
        return clef_r + MIN_CLEF_SIG_GAP + MIN_SIG_BAR_GAP, None
    span = max(
        sig_w + MIN_CLEF_SIG_GAP + MIN_SIG_BAR_GAP,
        sig_w + 2.0 * PREF_SIG_SIDE_GAP,
    )
    bar_x = clef_r + span
    sig_left = clef_r + (span - sig_w) / 2.0
    sig_left = max(sig_left, clef_r + MIN_CLEF_SIG_GAP)
    sig_left = min(sig_left, bar_x - MIN_SIG_BAR_GAP - sig_w)
    return bar_x, sig_left


def _system_key_ref(left: float, *, fifths: int = 0) -> tuple[float, float]:
    """O17: (rechterrand, linkerrand) van de voortekening; zonder: de sleutel."""
    _bar_x, sig_left = _system_preamble(left, fifths=fifths)
    if sig_left is None:
        clef_r = _clef_right(left)
        return clef_r, clef_r
    return sig_left + _key_sig_width(fifths=fifths), sig_left


TREBLE_TOP_PAD = 56.0

SYSTEM_BOTTOM_PAD = 12.0

# O20: verticale witruimte op werkelijke inkt (spatium).
# EHM- en ELM-strepen: even dik (factor × eenheid × vsa_stroke_mul); wit tussen
# gestapelde strepen = STACK_WIT × streepdikte (loodrecht), voor telbaarheid.
STACK_STROKE_FACTOR = 0.12

STACK_WIT = 1.5

# ELM-punt (halve lengte): doorsnede in streepdiktes (hoog en breed); een stapel
# punten houdt dezelfde witruimte als twee ELM-strepen.
ELM_DOT_SIZE = 3.0

STAFF_STRIP_GAP = 0.40 * SP

STRIP_TEXT_PAD = 2.0



# Balklijn (S7): 0,11 spatium, zwart.
STAFF_LINE_WIDTH_SP = 0.11

MEASURE_NUMBER_SIZE_SP = 1.64
