"""Eigen partituur-SVG uit Score-IR (``mvsa svg --engine eigen``).

Drie beelden van dezelfde Score-IR:

- ``notes`` — partituur zonder VSA-strepen
- ``vsa-notes`` — dezelfde partituur mét sopraan-VSA
- ``vsa`` — kale VSA: lettergrepen en strepen, geen notenbalk

MuseScore blijft de andere engine (afdruk en bewerken). Dit bestand
is geen standaardproduct (geen products-meta).
"""

from __future__ import annotations

import base64
import html
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .bravura_glyphs import GLYPHS, STAFF_UNITS
from .eigen_marks import MarkPainter, MeasureBox, Skyline, trailing_mark_width
from .music import Pitch
from .mvsa_normalize import format_ehm
from .pitch_resolver import _SCALE_INTERVALS, key_fifths, pitch_to_degree_and_chrom
from .source_sans3_advances import (
    SOURCE_SANS3_ADVANCES,
    SOURCE_SANS3_DEFAULT_ADVANCE,
    SOURCE_SANS3_UNITS_PER_EM,
)
from .svg_glyphs import SVGGlyphRenderer

EIGEN_VIEWS: tuple[str, ...] = ("notes", "vsa-notes", "vsa")
# Regelbreedte in tekening-eenheden (ongeveer CSS-pixels). Langere regels
# breken af tussen complete maten (O8). None: alleen @nieuw-systeem.
# Ruimer dan A4-kolom: getekende systemen mogen meer maten bevatten zolang
# lettergrepen leesbaar blijven (≠ MVSA soft-wrap in de bron).
# O24: balkhoogte (4 SP) / balklijnlengte als in het MuseScore-product (~0,0389).
DEFAULT_SYSTEM_WIDTH = 1270.0
FONT_FAMILY = "Source Sans 3"
LYRIC_WEIGHT = "400"
_PT = 96.0 / 72.0
SP = 12.0
# L2/S7 bij MuseScore: 13 pt zangtekst bij standaard spatium ≈ letterhoogte
# 2,6 × spatium. Eigen muziekrenderer (keuze B): die *verhouding* is leidend;
# absolute pt volgt SP zodat nootkop en letter dezelfde optiek houden.
LYRIC_TO_SPATIUM = 2.60
LYRIC_PT = LYRIC_TO_SPATIUM * SP / _PT
CUE_PT = LYRIC_PT * (12.0 / 13.0)
LYRIC_FONT = LYRIC_PT * _PT
# O14: tekst-bbox t.o.v. baseline (Source Sans 3, bij benadering).
LYRIC_ASCENT = 0.80 * LYRIC_FONT
LYRIC_DESCENT = 0.28 * LYRIC_FONT
# Gat tussen lettergrepen schaalt met de lettergrootte (voorkomt overlap).
LYRIC_GAP = 10.0 * (LYRIC_PT / 13.0) * 1.25
# Historisch; O6 deelt de maatstreep — geen extra spleet tussen maten.
MEASURE_GLUE = 0.0
# O3: minimale zichtbare witruimte maatstreep ↔ inkt (vloer).
# O6: bij genoeg breedte wordt het zijpad ≈ ½ nootafstand (dynamisch).
BAR_PAD = 14.0
# O12: zichtbaar wit tussen naburige inkt (kop/punt/voorteken/lyric/EHM/ELM).
SIGN_GAP = 4.0
MIN_BAR_CLEAR = SIGN_GAP
# Balklijn (S7): 0,11 spatium, zwart.
STAFF_LINE_WIDTH_SP = 0.11
# Verticale gaten (S7); ruimte boven/onder lyrics kan meegroeien (stap 4 VSA).
SYSTEM_GAP = 14.0  # legacy fallback; O20 gebruikt SYSTEM_INK_GAP_MIN
TREBLE_TOP_PAD = 56.0
LYRIC_BELOW_TREBLE = 52.0
BASS_BELOW_LYRIC = 44.0
SYSTEM_BOTTOM_PAD = 12.0
NOTE_HALF = 6.0
# O20: verticale witruimte op werkelijke inkt (spatium).
# EHM- en ELM-strepen: even dik (factor × eenheid × vsa_stroke_mul); wit tussen
# gestapelde strepen = STACK_WIT × streepdikte (loodrecht), voor telbaarheid.
STACK_STROKE_FACTOR = 0.12
STACK_WIT = 1.5
# ELM-punt (halve lengte): doorsnede in streepdiktes (hoog en breed); een stapel
# punten houdt dezelfde witruimte als twee ELM-strepen.
ELM_DOT_SIZE = 3.0
STAFF_STRIP_GAP = 0.40 * SP
SYSTEM_INK_GAP_MIN = 1.5 * SP
ALT_TENOR_STEM_MIN = 2.0 * SP
STRIP_TEXT_PAD = 2.0
# Unisono met verschillende kopvorm: centra ≈ één kopbreedte uit elkaar
# («vrijwel volledig naast elkaar»); extra ruimte als de linker stippen heeft.
UNISON_DOT_PAD = 7.0
# O9: mol/kruis dicht op eigen kop; wel wit tussen vorige noot en het teken.
ACCIDENTAL_HEAD_GAP = 3.0
ACCIDENTAL_PREV_GAP = 8.0
_ACCIDENTAL_BRAVURA = {
    "sharp": "accidentalSharp",
    "flat": "accidentalFlat",
    "natural": "accidentalNatural",
}
# O5: sleutel → voortekening → (fictieve) eerste maatstreep.
# Ruimte beginstreep → sleutel (screenshot MuseScore: zichtbare spleet).
CLEF_INSET = 10.0
MIN_CLEF_SIG_GAP = 10.0
MIN_SIG_BAR_GAP = 10.0
# O23: lijndiktes en bogen als in het MuseScore-product (in spatium).
BARLINE_THIN_SP = 0.18
BARLINE_THICK_SP = 0.50
BARLINE_SPACE_SP = 0.37
LEDGER_WIDTH_SP = 0.16
LEDGER_OVERHANG_SP = 0.33
BOW_EDGE_SP = 0.05  # omtrek van de gevulde boog: de spitsen blijven zichtbaar
# O17: voortekening → linkerrand eerste nootkop (MuseScore-maat).
FIRST_NOTE_AFTER_SIG_SP = 2.5
# Systeemhaak (S18): Leland bracketTop/Bottom; maten in spatium (sp = SP).
# x=0 = linkerkant beginmaatstreep. Zie docs/plans/eigen-partituur-svg.md.
SYSTEM_BAR_WIDTH_SP = 0.18
BRACKET_X0_SP = -0.90
BRACKET_X1_SP = -0.45
BRACKET_Y_OVERSHOOT_SP = 0.50
BRACKET_GLYPH_SCALE_PER_SP = 0.004  # 1 font-unit = 0.004 sp
MEASURE_NUMBER_SIZE_SP = 1.64
MEASURE_NUMBER_BASELINE_SP = 1.90  # baseline op yTop - dit * sp
MEASURE_NUMBER_FONT = "Edwin"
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
# Voorkeur: ~16 px wit aan weerszijden van het setje (zichtbaar ook bij verkleining).
PREF_SIG_SIDE_GAP = 16.0
SIG_INNER_GAP = 2.0
# MuseScore beamWidth is 0,5 spatium. De balk was 2,4 px; dit zit daar tegenaan.
BEAM_WIDTH = 6.0
BEAM_SHIFT = 9.0
# Leland/SMuFL: één staff space = 250 font-eenheden.
GLYPH_SCALE = SP / STAFF_UNITS


def _font_attrs(pt: float) -> str:
    """SVG font-attributen. Familie met spaties tussen enkele quotes (anders
    leest de browser ``Source Sans 3`` als drie losse namen → serif-fallback)."""
    return (
        f"font-family=\"'{FONT_FAMILY}', sans-serif\" "
        f'font-size="{pt:.0f}pt" font-weight="{LYRIC_WEIGHT}"'
    )


def _sync_lyric_metrics() -> None:
    """Houd LYRIC_FONT/GAP/ascent gelijk met LYRIC_PT (na CLI-override)."""
    global LYRIC_FONT, LYRIC_GAP, LYRIC_ASCENT, LYRIC_DESCENT
    LYRIC_FONT = LYRIC_PT * _PT
    LYRIC_GAP = 10.0 * (LYRIC_PT / 13.0) * 1.25
    LYRIC_ASCENT = 0.80 * LYRIC_FONT
    LYRIC_DESCENT = 0.28 * LYRIC_FONT

class EigenSvgError(Exception):
    """Eigen SVG-export mislukt."""


def normalize_eigen_view(name: str | None) -> str:
    if name is None or not str(name).strip():
        return "notes"
    key = str(name).strip().lower()
    if key not in EIGEN_VIEWS:
        known = ", ".join(EIGEN_VIEWS)
        raise EigenSvgError(f"onbekend beeld {name!r} (verwacht: {known})")
    return key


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


def _glyph_width(name: str) -> float:
    _d, x0, _y0, x1, _y1 = GLYPHS[name]
    return (x1 - x0) * GLYPH_SCALE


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


def _head_name(ev: Ev) -> str:
    if ev.breve:
        return "noteheadDoubleWhole"
    if _whole(ev.elm):
        return "noteheadWhole"
    if _note_open(ev.elm):
        return "noteheadHalf"
    return "noteheadBlack"


def _ehm_glyph(token: str) -> str:
    """``/2`` en ``\\\\2`` uit format_ehm → gestapelde strepen die de VSA-tekenaar kent."""
    prefix = ""
    body = token
    if body[:1] in {"#", "b"}:
        prefix = body[0]
        body = body[1:]
    if body in {"-", "~"}:
        base = "-" if body == "-" else "~"
    elif body.startswith("/"):
        if len(body) > 1 and body[1:].isdigit():
            n = int(body[1:])
            # O14: 1–5 als stapel; groter → één streep + cijfer (svg_glyphs).
            base = "/" * n if n <= 5 else body
        else:
            base = body
    elif body.startswith("\\"):
        if len(body) > 1 and body[1:].isdigit():
            n = int(body[1:])
            base = "\\" * n if n <= 5 else body
        else:
            base = body
    else:
        base = body
    return prefix + base


def _ehm_stack_count(glyph: str) -> int:
    """Aantal gestapelde hoogtestrepen (1…5) in een EHM-glyph."""
    body = glyph[1:] if glyph[:1] in {"#", "b"} else glyph
    if body and set(body) <= {"/"}:
        return len(body)
    if body and set(body) <= {"\\"}:
        return len(body)
    return 1


def _elm_stack_count(elm: str) -> int:
    """Aantal gestapelde lengtestrepen (``_`` / ``__``)."""
    if elm and set(elm) <= {"_"}:
        return len(elm)
    return 1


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
    text_ascent: float = LYRIC_ASCENT
    text_descent: float = LYRIC_DESCENT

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


def _vsa_strip_layout(
    marks: list[tuple[int, int, str, str]],
    underlines: list[tuple[int, int, str]],
    *,
    unit: float,
    vsa_width: float,
    vsa_stroke_mul: float,
) -> _VsaStripLayout:
    """O14: strookhoogten uit de hoogste stapel in het hele stuk."""
    half_h = (float(vsa_width) / 2.0) * 0.45
    upper_stroke = max(1.0, unit * STACK_STROKE_FACTOR * vsa_stroke_mul)
    # Gestapelde EHM-strepen lopen evenwijdig en schuin: de loodrechte afstand
    # tussen hun hartlijnen is (1 + STACK_WIT)× streepdikte (wit = 1,5× streepdikte,
    # zodat zangers het aantal streepjes kunnen tellen, ook in partituren met
    # stokken en bogen); verticaal is dat gedeeld door cos(hoek).
    slope = (2.0 * half_h) / max(1.0, float(vsa_width))
    upper_gap = max(
        3.0, (1.0 + STACK_WIT) * upper_stroke * math.sqrt(1.0 + slope * slope)
    )
    max_ehm = max((_ehm_stack_count(g) for *_rest, g in marks), default=1)
    max_ehm = max(1, min(5, max_ehm))
    ehm_h = (max_ehm - 1) * upper_gap + 2.0 * half_h + upper_stroke

    lower_stroke = max(1.0, unit * STACK_STROKE_FACTOR * vsa_stroke_mul)
    lower_gap = max(1.0, (1.0 + STACK_WIT) * lower_stroke)
    max_elm = max((_elm_stack_count(e) for *_rest, e in underlines), default=1)
    max_elm = max(1, max_elm)
    elm_h = (max_elm - 1) * lower_gap + lower_stroke
    dot_d = ELM_DOT_SIZE * lower_stroke
    max_dots = max(
        (len(e) for *_rest, e in underlines if e and set(e) == {"."}), default=0
    )
    if max_dots:
        elm_h = max(
            elm_h, (max_dots - 1) * (dot_d + lower_gap - lower_stroke) + dot_d
        )
    return _VsaStripLayout(
        ehm_height=ehm_h,
        elm_height=elm_h,
        pad=STRIP_TEXT_PAD,
        upper_stack_gap=upper_gap,
        half_height=half_h,
        upper_stroke=upper_stroke,
        lower_stack_gap=lower_gap,
        lower_stroke=lower_stroke,
    )


@dataclass(frozen=True)
class _VertPack:
    """O20: stuk-brede verticale pakking (gelijke balkafstand per systeem)."""

    treble_bottom: float
    lyric_y: float
    bass_bottom: float
    height: float
    above_clear: float
    below_clear: float
    # Baseline van de translit-regel (tweede tekstlaag); None = geen translit.
    translit_y: float | None = None


def _translit_ruimte() -> float:
    """Hoogte van één extra tekstregel (translit) inclusief witruimte erboven."""
    return LYRIC_ASCENT + LYRIC_DESCENT + 2.0 * STRIP_TEXT_PAD


def _heeft_translit(doc: dict[str, Any]) -> bool:
    """True als minstens één lyric een tweede tekstlaag (translit) heeft."""
    for measure in doc.get("measures") or []:
        for lyric in measure.get("lyrics") or []:
            if _layer_text(lyric, "2"):
                return True
    return False


def _piece_staff_protrusions(doc: dict[str, Any]) -> tuple[float, float]:
    """O20: max uitsteek onder de bovenbalk / boven de onderbalk (hele stuk).

    Maatgevend voor de 0,75 SP-spleet: kop, punt, hulplijn (+ boogmarge).
    """
    scale = SP / 12.0
    treble_bottom = TREBLE_TOP_PAD * scale
    bass_bottom = 400.0
    bass_top = bass_bottom - 4.0 * SP
    drop = NOTE_HALF
    rise = NOTE_HALF
    slur_pad = 0.0
    for measure in doc.get("measures") or []:
        voices = _voice_map(measure)
        for letter, evs in voices.items():
            staff = _STAFF_OF.get(letter)
            if staff is None:
                continue
            bottom = treble_bottom if staff == "treble" else bass_bottom
            bottom_dia = (
                _diatonic("E", 4) if staff == "treble" else _diatonic("G", 2)
            )
            for ev in evs:
                if ev.rest or ev.spacer or ev.step is None or ev.octave is None:
                    continue
                cy, pos = _pitch_y(bottom, bottom_dia, ev.step, ev.octave)
                head_half = _half_width(_head_name(ev))
                head_lo = cy + head_half
                head_hi = cy - head_half
                if "." in (ev.elm or ""):
                    head_lo += 2.5
                    head_hi -= 1.0
                if staff == "treble":
                    drop = max(drop, head_lo - treble_bottom)
                    if letter == "A" or ev.stem_up is False:
                        # O21: alt-stok omlaag minimaal 2,5 SP vanaf nootcentrum
                        # (O38: ook een eenstemmige stok omlaag).
                        drop = max(drop, (cy + ALT_TENOR_STEM_MIN) - treble_bottom)
                    for lp in _ledger_positions(pos):
                        ly = treble_bottom - lp * (SP / 2.0)
                        drop = max(drop, ly + 1.0 - treble_bottom)
                else:
                    rise = max(rise, bass_top - head_hi)
                    if ev.marks.get("caesura"):
                        rise = max(rise, 1.0 * SP)
                    if ev.marks.get("breath"):
                        rise = max(rise, 1.8 * SP)
                    if letter == "T":
                        # O21: tenor-stok omhoog minimaal 2,5 SP vanaf nootcentrum.
                        rise = max(rise, bass_top - (cy - ALT_TENOR_STEM_MIN))
                    for lp in _ledger_positions(pos):
                        ly = bass_bottom - lp * (SP / 2.0)
                        rise = max(rise, bass_top - (ly - 1.0))
    return drop + slur_pad, rise + slur_pad


def _vert_pack_o20(
    *,
    show_music: bool,
    show_vsa: bool,
    strip: _VsaStripLayout | None,
    drop: float,
    rise: float,
    translit: bool = False,
) -> _VertPack:
    """O20: lyric/balkposities uit stuk-brede protrusions + strook (of zonder).

    ``translit``: er komt een tweede tekstregel onder de brontekst (en onder
    de ELM-strook bij VSA-beelden); daar wordt ruimte voor gereserveerd.
    """
    extra = _translit_ruimte() if translit else 0.0
    scale = SP / 12.0
    treble_bottom = TREBLE_TOP_PAD * scale
    target = STAFF_STRIP_GAP + (1.0 if show_vsa else 0.0)
    if not show_music:
        lyric_y = 72.0 * scale
        if show_vsa and strip is not None:
            lyric_y = max(
                lyric_y,
                treble_bottom + strip.above_lyric_clear,
            )
            height = lyric_y + strip.below_lyric_clear + 24.0 + extra
            return _VertPack(
                treble_bottom=treble_bottom,
                lyric_y=lyric_y,
                bass_bottom=lyric_y,
                height=height,
                above_clear=strip.above_lyric_clear,
                below_clear=strip.below_lyric_clear,
                translit_y=(
                    lyric_y + strip.below_lyric_clear + STRIP_TEXT_PAD + LYRIC_ASCENT
                    if translit
                    else None
                ),
            )
        return _VertPack(
            treble_bottom=treble_bottom,
            lyric_y=lyric_y,
            bass_bottom=lyric_y,
            height=lyric_y + 40.0 * scale,
            above_clear=28.0,
            below_clear=12.0,
        )
    if show_vsa and strip is not None:
        # ehm_top = bovenrand strook; anker/lyric zo dat geschilderde EHM daar begint
        # (ehm_height bevat extra stroke — die niet nóg eens onder de top zetten).
        ehm_top = treble_bottom + drop + target
        lyric_y = (
            ehm_top
            + strip.ehm_height
            - strip.upper_stroke
            + strip.pad
            + strip.text_ascent
        )
        elm_top = lyric_y + strip.text_descent + strip.pad
        # Anker = lijncentrum; onderkant ≈ anker + stroke/2 → niet volle elm_height
        # onder de bovenrand stapelen.
        elm_bot = elm_top + strip.elm_height - 0.5 * strip.lower_stroke
        # De onderrand van de ELM-inkt ligt een halve lijndikte onder elm_bot; zo houdt
        # de spleet naar de bas gelijke tred met de dikte (voorheen vast 1,4 bij 3,4).
        lower_ink_pad = max(0.0, 0.5 * strip.lower_stroke - 0.29)
        translit_y = elm_bot + STRIP_TEXT_PAD * 2.0 + LYRIC_ASCENT if translit else None
        bass_top = elm_bot + target + rise + lower_ink_pad + extra
        bass_bottom = bass_top + 4.0 * SP
        # O20: meet op buitenranden van inkt incl. lijndikte en stokuiteinden.
        # _stem_end clipt op lyric_y ± *_clear; kies die grens zo dat
        # stem-inkt (stroke/2) nog ~0,75 SP buiten de strook blijft.
        stem_stroke = 1.0
        stem_margin_top = 2.5
        stem_margin_bottom = 1.9
        above_clear = (
            strip.above_lyric_clear
            + target
            + stem_margin_top
            + (stem_stroke / 2.0)
            - strip.upper_stroke
        )
        below_clear = (
            strip.below_lyric_clear
            + target
            + stem_margin_bottom
            + (stem_stroke / 2.0)
            - (strip.lower_stroke / 2.0)
        )
        height = bass_bottom + 2.0 * SP + SYSTEM_BOTTOM_PAD * scale
        return _VertPack(
            treble_bottom=treble_bottom,
            lyric_y=lyric_y,
            bass_bottom=bass_bottom,
            height=height,
            above_clear=above_clear,
            below_clear=below_clear + extra,
            translit_y=translit_y,
        )
    # notes: geen lege VSA-strook
    text_top = treble_bottom + drop + target
    lyric_y = text_top + LYRIC_ASCENT
    bass_top = lyric_y + LYRIC_DESCENT + target + rise + extra
    bass_bottom = bass_top + 4.0 * SP
    height = bass_bottom + 2.0 * SP + SYSTEM_BOTTOM_PAD * scale
    return _VertPack(
        treble_bottom=treble_bottom,
        lyric_y=lyric_y,
        bass_bottom=bass_bottom,
        height=height,
        above_clear=LYRIC_ASCENT + STRIP_TEXT_PAD,
        below_clear=LYRIC_DESCENT + STRIP_TEXT_PAD + extra,
        translit_y=(
            lyric_y + LYRIC_DESCENT + STRIP_TEXT_PAD * 2.0 + LYRIC_ASCENT
            if translit
            else None
        ),
    )


def _token_moves(token: str) -> bool:
    """Een kale ``-`` of ``~`` is geen zichtbare VSA-streep."""
    body = token[1:] if token[:1] in {"#", "b"} else token
    return body not in {"-", "~", ""}


def _shows_length(elm: str) -> bool:
    """``~`` en ``-`` zijn een gewone tel. ``_``, ``__`` en ``.`` zijn een teken."""
    return elm not in {"", "~", "-"}


def _eenstemmig(doc: dict[str, Any]) -> bool:
    """O35: geen noten of rusten in alt, tenor en bas → één notenbalk."""
    return not any(
        (measure.get("voices") or {}).get(letter)
        for measure in doc.get("measures") or []
        for letter in ("A", "T", "B")
    )


def _melodie_voice(doc: dict[str, Any]) -> str:
    """Melodiestem uit Score-IR ``meta.melodie`` (default ``S``; §4.2 / stap 4)."""
    raw = (doc.get("meta") or {}).get("melodie", "S")
    letter = str(raw or "S").strip()[:1].upper()
    return letter if letter in {"S", "A", "T", "B"} else "S"


def soprano_vsa_plan(
    doc: dict[str, Any],
) -> tuple[list[tuple[int, int, str, str]], list[tuple[int, int, str]]]:
    """Zichtbare VSA van de melodiestem en onderstrepingen.

    Stem: ``meta.melodie`` (default S). Een liggende ``-`` komt alleen in
    beeld binnen een melisma dat ook een stijgende of dalende streep heeft
    (``-&/`` of ``-&\\``). Een onderstreping staat op de nootpositie waar de
    bron een lengteteken heeft. Bij «lu_&~&~&_» zijn dat de eerste en de
    laatste noot.
    """
    voice = _melodie_voice(doc)
    ctx = doc.get("pitchContext") or {}
    do = _parse_do(str(ctx.get("do") or "F4"))
    mode = str(ctx.get("mode") or "major")
    intervals = _SCALE_INTERVALS.get(mode, _SCALE_INTERVALS["major"])
    prev: int | None = None
    marks: list[tuple[int, int, str, str]] = []
    underlines: list[tuple[int, int, str]] = []
    before_volta: int | None = None  # O34: toon vóór de eerste volta
    at_to_coda: int | None = None  # O34: toon bij To Coda
    for measure_i, measure in enumerate(doc.get("measures") or []):
        ending = str((measure.get("ending") or {}).get("start") or "")
        if ending:
            if ending.split(",")[0].strip() == "1":
                before_volta = prev
            elif before_volta is not None:
                prev = before_volta
        navigation = measure.get("navigation") or []
        if "coda" in navigation and at_to_coda is not None:
            prev = at_to_coda
        events = _events_for_voice(
            list((measure.get("voices") or {}).get(voice) or []), voice
        )
        pitched: list[tuple[Ev, str, str]] = []
        for ev in events:
            if ev.step is None or ev.octave is None:
                continue
            pitch = Pitch(step=ev.step, octave=ev.octave, alter=ev.alter)
            degree, _chrom = pitch_to_degree_and_chrom(do, pitch, intervals)
            token = "-" if prev is None else format_ehm(prev, pitch, do, intervals)
            prev = degree
            pitched.append((ev, token, _ehm_glyph(token)))
            if "to_coda" in navigation:
                at_to_coda = prev
            if not ev.spacer and not ev.rest and _shows_length(ev.elm):
                underlines.append((measure_i, ev.index, ev.elm))
        group: list[tuple[Ev, str, str]] = []
        groups: list[list[tuple[Ev, str, str]]] = []
        for item in pitched:
            if item[0].lyric_index is not None and group:
                groups.append(group)
                group = []
            group.append(item)
        if group:
            groups.append(group)
        for grouped in groups:
            if any(_token_moves(token) for _ev, token, _glyph in grouped):
                for ev, token, glyph in grouped:
                    marks.append((measure_i, ev.index, token, glyph))
    return marks, underlines


def soprano_vsa_tokens(doc: dict[str, Any]) -> list[tuple[int, str, str]]:
    """Zichtbare VSA-strepen van de melodiestem, in leesvolgorde."""
    marks, _underlines = soprano_vsa_plan(doc)
    return [(index, token, glyph) for _measure_i, index, token, glyph in marks]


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
_STEM_UP = frozenset({"S", "T"})
_STAFF_OF = {"S": "treble", "A": "treble", "T": "bass", "B": "bass"}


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


# O38: middelste lijn van de vioolsleutel (B4).
_TREBLE_MIDDLE_DIATONIC = 4 * 7 + 6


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


def _diatonic(step: str, octave: int) -> int:
    return octave * 7 + _STEPS.index(step)


def _elm_quarters(elm: str) -> float:
    try:
        return _ELM_QUARTERS[elm]
    except KeyError as exc:
        raise ValueError(f"Score-IR-SVG-spike: onbekende ELM {elm!r}") from exc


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
    use = LYRIC_PT if pt is None else pt
    px = use * _PT
    units = sum(
        SOURCE_SANS3_ADVANCES.get(ord(ch), SOURCE_SANS3_DEFAULT_ADVANCE)
        for ch in text
    )
    return (units / SOURCE_SANS3_UNITS_PER_EM) * px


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
            if _STAFF_OF.get(letter) == staff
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


def _pitch_y(staff_bottom: float, bottom_diatonic: int, step: str, octave: int) -> tuple[float, int]:
    pos = _diatonic(step, octave) - bottom_diatonic
    return staff_bottom - pos * (SP / 2.0), pos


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


def _note_open(elm: str) -> bool:
    return elm.startswith("_")


def _whole(elm: str) -> bool:
    return elm.startswith("__")


def _dots(elm: str) -> int:
    # ``.`` / ``..`` zijn achtste en zestiende, geen stip.
    if set(elm) <= {"."}:
        return 0
    return elm.count(".")


class _Svg:
    def __init__(self) -> None:
        self.parts: list[str] = []

    def add(self, fragment: str) -> None:
        self.parts.append(fragment)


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
        w_prev / 2.0 + LYRIC_GAP + w_curr / 2.0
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
        need = out[t_prev] + widths[t_prev] / 2.0 + LYRIC_GAP + widths[t] / 2.0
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


def _cx(x_at: dict[float, float], ev: Ev) -> float:
    return x_at[ev.start]


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _font_face_css(
    *,
    family: str,
    path: Path,
    style: str = "normal",
    weight: str = "400",
    fmt: str,
) -> str:
    if not path.is_file():
        return ""
    payload = base64.b64encode(path.read_bytes()).decode("ascii")
    mime = "font/woff2" if fmt == "woff2" else "font/otf"
    return (
        "@font-face{"
        f"font-family:'{family}';"
        f"font-style:{style};"
        f"font-weight:{weight};"
        f"src:url(data:{mime};base64,{payload}) format('{fmt}');"
        "}"
    )


def _font_css(
    *, italic: bool = False, semibold: bool = False, cyrillic: bool = False
) -> str:
    """Embed Source Sans 3 (lyrics) en Edwin Italic (maatnummers) in het SVG.

    ``italic`` / ``semibold``: alleen als het blad zulke tekst bevat (O31/O32).
    ``cyrillic``: alleen als er Cyrillische tekst op het blad staat.
    """
    root = _repo_root()
    faces: list[str] = []
    for candidate in (
        root / "assets" / "fonts" / "source-sans-3" / "source-sans-3-400.woff2",
        Path.cwd() / "assets" / "fonts" / "source-sans-3" / "source-sans-3-400.woff2",
    ):
        css = _font_face_css(
            family=FONT_FAMILY, path=candidate, style="normal", fmt="woff2"
        )
        if css:
            faces.append(css)
            break
    for wanted, name, style, weight in (
        (italic, "source-sans-3-400-italic.woff2", "italic", "400"),
        (semibold, "source-sans-3-600.woff2", "normal", "600"),
    ):
        if not wanted:
            continue
        css = _font_face_css(
            family=FONT_FAMILY,
            path=root / "assets" / "fonts" / "source-sans-3" / name,
            style=style,
            weight=weight,
            fmt="woff2",
        )
        if css:
            faces.append(css)
    if cyrillic:
        for wanted, name, style, weight in (
            (True, "source-sans-3-cyrillic-400.woff2", "normal", "400"),
            (italic, "source-sans-3-cyrillic-400-italic.woff2", "italic", "400"),
            (semibold, "source-sans-3-cyrillic-600.woff2", "normal", "600"),
        ):
            if not wanted:
                continue
            css = _font_face_css(
                family=FONT_FAMILY,
                path=root / "assets" / "fonts" / "source-sans-3" / name,
                style=style,
                weight=weight,
                fmt="woff2",
            )
            if css:
                # Na de latijnse letters, alleen voor het Cyrillische blok.
                faces.append(css[:-1] + "unicode-range:U+0400-052F;}")
    for candidate in (
        root / "assets" / "fonts" / "edwin" / "Edwin-Italic.otf",
        Path.cwd() / "assets" / "fonts" / "edwin" / "Edwin-Italic.otf",
    ):
        css = _font_face_css(
            family=MEASURE_NUMBER_FONT,
            path=candidate,
            style="italic",
            fmt="opentype",
        )
        if css:
            faces.append(css)
            break
    if not faces:
        return ""
    return "<defs><style><![CDATA[" + "".join(faces) + "]]></style></defs>"


def _voice_map(measure: dict[str, Any]) -> dict[str, list[Ev]]:
    voices = {
        letter: _events_for_voice(list((measure.get("voices") or {}).get(letter) or []), letter)
        for letter in ("S", "A", "T", "B")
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
        cue_w = max((_text_width(line, CUE_PT) for line in _cue_lines(measure)), default=0.0)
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
        spans = [
            _measure_end(m, 0.0, fifths=fifths, vsa_width=vsa_width)[3]
            + MEASURE_GLUE
            for _i, m in segment
        ]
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
        for local_group in _pack_segment_balanced(spans, capacity, first_extra):
            groups.append([segment[k] for k in local_group])
    return groups or [[]]


def render_score_ir_svg(
    doc: dict[str, Any],
    *,
    view: str = "notes",
    lyric_pt: float | None = None,
    cue_pt: float | None = None,
    system_width: float | None = DEFAULT_SYSTEM_WIDTH,
    slur_voices: frozenset[str] | None = None,
    vsa_width: float = DEFAULT_VSA_WIDTH,
    vsa_em_mul: float = 1.0,
    vsa_stroke_mul: float = 1.9,
    vsa_length_mul: float = 1.75,
    bogen: str = "boven",
    stokken: str = "omhoog",
    balken: str = "tel",
) -> str:
    """Teken Score-IR. ``view`` is ``notes``, ``vsa-notes`` of ``vsa``.

    ``bogen`` (O38, alleen eenstemmig): ``boven`` (default hier; meerstemmig
    altijd), ``auto`` (onder als daar ruimte is) of ``onder`` (altijd onder;
    de tekst schuift zo nodig omlaag) of ``standaard`` (O38: aan de kant
    van de koppen, dus tegenover de stokken).

    ``stokken`` (O38, alleen eenstemmig): ``omhoog`` (default hier) of
    ``standaard`` (per noot: onder de middelste lijn omhoog, anders omlaag).

    ``balken`` (O40, alleen eenstemmig): ``tel`` (default hier) of
    ``lettergreep`` (balk alleen binnen een melisma, anders vlag).

    ``system_width`` is de regelbreedte (afbreken tussen complete maten).
    ``None`` breekt alleen op ``@nieuw-systeem``.
    Bij VSA-beelden blijven A/T-melismabogen standaard weg (alleen S/B),
    tenzij ``slur_voices`` expliciet is gezet. ``vsa_*`` stuurt dikte/lengte.
    """
    global LYRIC_PT, CUE_PT, LYRIC_FONT, LYRIC_GAP
    if doc.get("format") != "score-ir":
        raise EigenSvgError("verwacht format score-ir")
    chosen = normalize_eigen_view(view)
    saved = (LYRIC_PT, CUE_PT, LYRIC_FONT, LYRIC_GAP)
    if lyric_pt is not None:
        LYRIC_PT = float(lyric_pt)
        _sync_lyric_metrics()
    if cue_pt is not None:
        CUE_PT = float(cue_pt)
    try:
        return _render_score_ir_svg(
            doc,
            chosen,
            system_width=system_width,
            slur_voices=slur_voices,
            vsa_width=vsa_width,
            vsa_em_mul=vsa_em_mul,
            vsa_stroke_mul=vsa_stroke_mul,
            vsa_length_mul=vsa_length_mul,
            bogen=bogen,
            stokken=stokken,
            balken=balken,
        )
    finally:
        LYRIC_PT, CUE_PT, LYRIC_FONT, LYRIC_GAP = saved


# O39: zoekbereik voor ``systemen`` (regelbreedte in tekening-eenheden).
SYSTEMEN_MIN_WIDTH = 400.0
SYSTEMEN_MAX_WIDTH = 6000.0


def _count_systems(svg: str) -> int:
    return svg.count('<g class="system"')


def render_score_ir_svg_systemen(doc: dict[str, Any], systemen: int, **kw: Any) -> str:
    """O39: teken met de kleinste regelbreedte die hoogstens ``systemen`` systemen geeft.

    Kleinste breedte = grootste weergave. Lukt precies dat aantal niet (een
    ``@nieuw-systeem`` dwingt meer af, of het stuk heeft minder maten), dan
    komt het dichtstbijzijnde haalbare aantal.
    """
    if systemen < 1:
        raise EigenSvgError("systemen moet minstens 1 zijn")
    def teken(width: float) -> tuple[str, int]:
        svg = render_score_ir_svg(doc, system_width=width, **kw)
        return svg, _count_systems(svg)

    lo, hi = SYSTEMEN_MIN_WIDTH, SYSTEMEN_MAX_WIDTH
    best_svg, best_n = teken(hi)
    if best_n > systemen:
        return best_svg
    low_svg, low_n = teken(lo)
    if low_n <= systemen:
        return low_svg
    for _ in range(14):
        mid = (lo + hi) / 2.0
        svg, n = teken(mid)
        if n <= systemen:
            hi, best_svg, best_n = mid, svg, n
        else:
            lo = mid
        if hi - lo < 4.0:
            break
    return best_svg


def _without_note_marks(doc: dict[str, Any]) -> dict[str, Any]:
    """Kopie zonder uitvoeringsaanwijzingen op de noten."""
    measures = [
        {
            **measure,
            "voices": {
                letter: [
                    {k: v for k, v in ev.items() if k != "marks"} for ev in evs or []
                ]
                for letter, evs in (measure.get("voices") or {}).items()
            },
        }
        for measure in doc.get("measures") or []
    ]
    return {**doc, "measures": measures}


def _render_score_ir_svg(
    doc: dict[str, Any],
    chosen: str,
    *,
    system_width: float | None,
    slur_voices: frozenset[str] | None = None,
    vsa_width: float = DEFAULT_VSA_WIDTH,
    vsa_em_mul: float = 1.0,
    vsa_stroke_mul: float = 1.9,
    vsa_length_mul: float = 1.75,
    bogen: str = "boven",
    stokken: str = "omhoog",
    balken: str = "tel",
) -> str:
    if bogen not in BOGEN_KEUZES:
        raise EigenSvgError(f"bogen {bogen!r} onbekend; kies uit {', '.join(BOGEN_KEUZES)}")
    if stokken not in STOKKEN_KEUZES:
        raise EigenSvgError(
            f"stokken {stokken!r} onbekend; kies uit {', '.join(STOKKEN_KEUZES)}"
        )
    eenstemmig = chosen != "vsa" and _eenstemmig(doc)
    modus = bogen if eenstemmig else "boven"
    if balken not in BALKEN_KEUZES:
        raise EigenSvgError(f"balken {balken!r} onbekend; kies uit {', '.join(BALKEN_KEUZES)}")
    extra: dict[str, str] = {}
    if eenstemmig and stokken == "standaard":
        extra["_stokken"] = "standaard"
    if eenstemmig and balken == "lettergreep":
        extra["_balken"] = "lettergreep"
    if extra:
        # O38/O40: _voice_map leest deze markeringen, zodat breedte,
        # O20-ruimte en tekenen dezelfde stokken en balken zien.
        doc = {
            **doc,
            "measures": [{**m, **extra} for m in doc.get("measures") or []],
        }
    kw = dict(
        system_width=system_width,
        slur_voices=slur_voices,
        vsa_width=vsa_width,
        vsa_em_mul=vsa_em_mul,
        vsa_stroke_mul=vsa_stroke_mul,
        vsa_length_mul=vsa_length_mul,
    )
    # O38: eerst tekenen en meten hoe ver een boog of tie onder de koppen
    # in de tekst-/VSA-strook steekt; dan die ruimte (stukbreed, O20) erbij.
    overloop: list[float] = []
    svg = _render_score_ir_pass(doc, chosen, bogen_modus=modus, overloop=overloop, **kw)
    if not overloop:
        return svg
    extra = max(overloop) + SLUR_UNDER_LYRIC_PAD_SP * SP
    return _render_score_ir_pass(doc, chosen, bogen_modus=modus, extra_drop=extra, **kw)


def _render_score_ir_pass(
    doc: dict[str, Any],
    chosen: str,
    *,
    system_width: float | None,
    slur_voices: frozenset[str] | None = None,
    vsa_width: float = DEFAULT_VSA_WIDTH,
    vsa_em_mul: float = 1.0,
    vsa_stroke_mul: float = 1.9,
    vsa_length_mul: float = 1.75,
    bogen_modus: str = "boven",
    overloop: list[float] | None = None,
    extra_drop: float = 0.0,
) -> str:
    if chosen == "vsa":
        doc = _without_note_marks(doc)  # O26: ook geen ruimte reserveren
    marks, underlines = soprano_vsa_plan(doc)
    melodie = _melodie_voice(doc)
    chunks: list[str] = []
    width = 240.0
    show_music = chosen != "vsa"
    show_vsa = chosen != "notes"
    pack_vsa = float(vsa_width) if show_vsa else 0.0
    unit = max(6.0, LYRIC_PT * 0.40)
    strip = (
        _vsa_strip_layout(
            marks,
            underlines,
            unit=unit,
            vsa_width=float(vsa_width),
            vsa_stroke_mul=vsa_stroke_mul,
        )
        if show_vsa
        else None
    )
    # O20: stuk-brede protrusions → vaste balkafstand in elk systeem.
    drop, rise = _piece_staff_protrusions(doc) if show_music else (0.0, 0.0)
    drop += extra_drop
    vert = _vert_pack_o20(
        show_music=show_music,
        show_vsa=show_vsa,
        strip=strip,
        drop=drop,
        rise=rise,
    )
    # Translit: alleen systemen die ook echt een translit-regel hebben krijgen
    # de extra regelruimte (bij gedeeltelijke translit, bv. alleen ksl→Latn,
    # blijven de andere systemen compact).
    vert_translit = (
        _vert_pack_o20(
            show_music=show_music,
            show_vsa=show_vsa,
            strip=strip,
            drop=drop,
            rise=rise,
            translit=True,
        )
        if _heeft_translit(doc)
        else vert
    )
    groups = _systems(
        list(doc.get("measures") or []),
        system_width=system_width,
        show_music=show_music,
        fifths=_fifths(doc),
        vsa_width=pack_vsa,
    )
    # O4/S7/L5: alle systemen (ook de laatste) rekken tot bladbreedte.
    margin = 24.0
    natural: list[tuple[list[tuple[int, dict[str, Any]]], float]] = []
    draw_kw = dict(
        slur_voices=slur_voices,
        melodie=melodie,
        vsa_width=vsa_width,
        vsa_em_mul=vsa_em_mul,
        vsa_stroke_mul=vsa_stroke_mul,
        vsa_length_mul=vsa_length_mul,
        vsa_strip=strip,
        bogen_modus=bogen_modus,
        overloop=overloop,
    )

    def _kw(group: list[tuple[int, dict[str, Any]]]) -> dict[str, Any]:
        heeft = _heeft_translit({"measures": [m for _i, m in group]})
        return {**draw_kw, "vert": vert_translit if heeft else vert}

    for group in groups:
        staff_end, _system_h, _body, _ink_top, _ink_bot = _render_system(
            doc,
            indexed=group,
            view=chosen,
            vsa_marks=marks,
            vsa_underlines=underlines,
            target_width=None,
            **_kw(group),
        )
        natural.append((group, staff_end))
    # O4: bladbreedte = ruimste natuurlijke systeem; met --system-width minstens die regel.
    page_end = max((w for _g, w in natural), default=width)
    if system_width is not None:
        page_end = max(page_end, float(system_width))

    def _stretch_target(natural_end: float, page: float) -> float | None:
        if abs(natural_end - page) < 0.5:
            return None
        return page

    rendered: list[tuple[float, float, str, float, float]] = []
    for group, natural_end in natural:
        staff_end, system_h, body, ink_top, ink_bot = _render_system(
            doc,
            indexed=group,
            view=chosen,
            vsa_marks=marks,
            vsa_underlines=underlines,
            target_width=_stretch_target(natural_end, page_end),
            **_kw(group),
        )
        rendered.append((staff_end, system_h, body, ink_top, ink_bot))
    grown = max((end for end, _h, _b, _it, _ib in rendered), default=page_end)
    if grown > page_end + 0.5:
        page_end = grown
        rendered = []
        for group, natural_end in natural:
            staff_end, system_h, body, ink_top, ink_bot = _render_system(
                doc,
                indexed=group,
                view=chosen,
                vsa_marks=marks,
                vsa_underlines=underlines,
                target_width=_stretch_target(natural_end, page_end),
                **_kw(group),
            )
            rendered.append((staff_end, system_h, body, ink_top, ink_bot))
    # O20: systeemspleet op werkelijke inkt (≥ 1,5 SP).
    y = 0.0
    prev_ink_bot: float | None = None
    for staff_end, _system_h, body, ink_top, ink_bot in rendered:
        if prev_ink_bot is None:
            place_y = max(0.0, -ink_top)
        else:
            place_y = prev_ink_bot + SYSTEM_INK_GAP_MIN - ink_top
        # data-top/data-bottom: inktgrenzen op het blad, zodat een PDF-bouwer
        # alleen tussen twee systemen snijdt (O37).
        chunks.append(
            f'<g class="system" transform="translate(0,{place_y:.1f})" '
            f'data-top="{place_y + ink_top:.1f}" '
            f'data-bottom="{place_y + ink_bot:.1f}">{body}</g>'
        )
        width = max(width, staff_end + margin, page_end + margin)
        prev_ink_bot = place_y + ink_bot
        y = prev_ink_bot
    height = max(y, 80.0)
    title = html.escape(str((doc.get("meta") or {}).get("title") or "partituur"))
    body_text = "".join(chunks)
    italic = 'class="direction-words"' in body_text
    semibold = 'font-weight="600"' in body_text
    cyrillic = any("\u0400" <= ch <= "\u052f" for ch in body_text)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:.1f} {height:.1f}" '
        f'width="{width:.0f}" height="{height:.0f}" '
        f'preserveAspectRatio="xMinYMin meet" role="img" data-view="{chosen}">\n'
        f"<title>{title}</title>\n"
        f"{_font_css(italic=italic, semibold=semibold, cyrillic=cyrillic)}\n"
        f'<rect class="page" x="0" y="0" width="{width:.1f}" height="{height:.1f}" fill="white"/>\n'
        + "\n".join(chunks)
        + "\n</svg>\n"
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
    unit = max(6.0, LYRIC_PT * 0.40)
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
                f"font-family=\"'{MEASURE_NUMBER_FONT}', serif\" font-style=\"italic\" "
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
                    cy, pos = _pitch_y(staff_bottom[_STAFF_OF[letter]], bottom_dia[_STAFF_OF[letter]], ev.step, ev.octave)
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
            text_pt=CUE_PT,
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
        ink_bottom = max(ink_bottom, lyric_y + LYRIC_DESCENT)
    if vert.translit_y is not None:
        ink_bottom = max(ink_bottom, vert.translit_y + LYRIC_DESCENT)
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
    painter.voltas(boxes, doc_measures, content_start)
    painter.jumps_and_tempo(boxes, content_end)


# Voortekening: (G-sleutel, F-sleutel) per kruis/mol, in schrijfvolgorde.
_SHARP_PLACES = (("F5", "F3"), ("C5", "C3"), ("G5", "G3"), ("D5", "D3"),
                 ("A4", "A2"), ("E5", "E3"), ("B4", "B2"))
_FLAT_PLACES = (("B4", "B2"), ("E5", "E3"), ("A4", "A2"), ("D5", "D3"),
                ("G4", "G2"), ("C5", "C3"), ("F4", "F2"))


def _draw_clefs_and_signature(
    svg: _Svg,
    left: float,
    treble_bottom: float,
    bass_bottom: float,
    fifths: int,
    *,
    sig_left: float | None,
    solo: bool = False,
) -> None:
    # G-sleutel: font-oorsprong op de g-lijn. F-sleutel: oorsprong op de f-lijn.
    g_y, _gpos = _pitch_y(treble_bottom, _diatonic("E", 4), "G", 4)
    f_y, _fpos = _pitch_y(bass_bottom, _diatonic("G", 2), "F", 3)
    svg.add(_paint_glyph("gClef", left + CLEF_INSET, g_y, "clef", center=False).replace(
        'class="clef"', 'class="clef" data-staff="treble"', 1
    ))
    if not solo:
        svg.add(_paint_glyph("fClef", left + CLEF_INSET, f_y, "clef", center=False).replace(
            'class="clef"', 'class="clef" data-staff="bass"', 1
        ))
    if not fifths or sig_left is None:
        return
    # Vaste volgorde en plaats per sleutel; een toon uit de voortekening krijgt
    # dan geen eigen voorteken meer. O5: setje tussen sleutel en eerste maatstreep.
    glyph = "accidentalSharp" if fifths > 0 else "accidentalFlat"
    places = _SHARP_PLACES if fifths > 0 else _FLAT_PLACES
    advance = _glyph_width(glyph) + SIG_INNER_GAP
    for staff, bottom, dia, row in (
        ("treble", treble_bottom, _diatonic("E", 4), 0),
        ("bass", bass_bottom, _diatonic("G", 2), 1),
    )[: 1 if solo else 2]:
        for i, tones in enumerate(places[: abs(fifths)]):
            step, octave = tones[row][0], int(tones[row][1])
            y, _pos = _pitch_y(bottom, dia, step, octave)
            svg.add(_paint_glyph(glyph, sig_left + i * advance, y, "key-signature").replace(
                'class="key-signature"', f'class="key-signature" data-staff="{staff}"', 1
            ))


def _stem_end(
    cy: float,
    voice: str,
    lyric_y: float,
    *,
    above_lyric_clear: float = 28.0,
    below_lyric_clear: float = 12.0,
    up: bool | None = None,
) -> float:
    """Stok stopt vóór de tekst/VSA-strook, zodat slur en lettergreep vrij blijven.

    ``up`` (O38) overschrijft de vaste richting van de stem.
    """
    reach = ALT_TENOR_STEM_MIN if voice in {"A", "T"} else 3.0 * SP
    short = 2.0 * SP
    if (voice in _STEM_UP) if up is None else up:
        y2 = cy - reach
        if _STAFF_OF[voice] == "bass":
            # Niet door de lettergreep/ELM-strook.
            y2 = max(y2, lyric_y + below_lyric_clear)
            return min(y2, cy - ALT_TENOR_STEM_MIN)
        return min(y2, cy - short)
    y2 = cy + reach
    if _STAFF_OF[voice] == "treble":
        y2 = min(y2, lyric_y - above_lyric_clear)
        return max(y2, cy + ALT_TENOR_STEM_MIN)
    return max(y2, cy + short)


def _draw_note(
    svg: _Svg,
    ev: Ev,
    cx: float,
    cy: float,
    pos: int,
    lyric_y: float,
    *,
    accidental: str | None = None,
    draw_stem: bool = True,
    draw_head: bool = True,
    measure_number: int | None = None,
    above_lyric_clear: float = 28.0,
    below_lyric_clear: float = 12.0,
    first_dot_x: float | None = None,
) -> None:
    kind = "spacer" if ev.spacer else "breve" if ev.breve else "whole" if _whole(ev.elm) else "note"
    stem_dir = "up" if _is_up(ev) else "down"
    svg.add(
        f'<g class="note voice-{ev.voice} {kind}" data-voice="{ev.voice}" '
        f'data-kind="{kind}" data-index="{ev.index}" '
        + (f'data-measure="{measure_number}" ' if measure_number is not None else "")
        + (
            f'data-step="{ev.step}" data-octave="{ev.octave}" '
            f'data-cx="{cx:.1f}" data-cy="{cy:.1f}" '
            if ev.step is not None and ev.octave is not None
            else ""
        )
        + (
            f'data-lyric-index="{ev.lyric_index}" '
            if ev.lyric_index is not None
            else ""
        )
        + ("data-shared-head=\"1\" " if not draw_head else "")
        + ">"
    )
    if ev.spacer or ev.rest:
        svg.add("</g>")
        return
    for line_pos in _ledger_positions(pos):
        y = cy + (pos - line_pos) * (SP / 2.0)
        half = _half_width(_head_name(ev)) + LEDGER_OVERHANG_SP * SP
        svg.add(
            f'<line class="ledger" x1="{cx - half:.1f}" y1="{y:.1f}" x2="{cx + half:.1f}" y2="{y:.1f}" '
            f'stroke="black" stroke-width="{LEDGER_WIDTH_SP * SP:.2f}"/>'
        )
    head = _head_name(ev)
    rx = _half_width(head)
    if draw_head:
        svg.add(
            _paint_glyph(
                head, cx, cy, "notehead breve-head" if ev.breve else "notehead", center=True
            )
        )
    if draw_stem and not ev.breve and not ev.stemless and not _whole(ev.elm):
        y2 = _stem_end(
            cy,
            ev.voice,
            lyric_y,
            above_lyric_clear=above_lyric_clear,
            below_lyric_clear=below_lyric_clear,
            up=_is_up(ev),
        )
        if stem_dir == "up":
            x = cx + rx - 0.8
            svg.add(
                f'<line class="stem stem-up voice-{ev.voice}" data-voice="{ev.voice}" '
                f'x1="{x:.1f}" y1="{cy:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="black" stroke-width="1.35"/>'
            )
        else:
            x = cx - rx + 0.8
            svg.add(
                f'<line class="stem stem-down voice-{ev.voice}" data-voice="{ev.voice}" '
                f'x1="{x:.1f}" y1="{cy:.1f}" x2="{x:.1f}" y2="{y2:.1f}" stroke="black" stroke-width="1.35"/>'
            )
    if draw_head:
        dot_y = cy - (SP / 4.0 if pos % 2 == 0 else 0.0)
        for dot in range(_dots(ev.elm)):
            base = (
                first_dot_x
                if first_dot_x is not None
                else cx + rx + UNISON_DOT_PAD
            )
            dx = base + dot * 8.0
            svg.add(_paint_glyph("augmentationDot", dx, dot_y, "dot", center=True))
        if accidental:
            _d, _x0, _y0, x1, _y1 = GLYPHS[accidental]
            right = cx - rx - ACCIDENTAL_HEAD_GAP
            svg.add(_paint_glyph(accidental, right - x1 * GLYPH_SCALE, cy, "accidental"))
    svg.add("</g>")


def _stem_x(ev: Ev, cx: float) -> float:
    rx = _half_width(_head_name(ev))
    if _is_up(ev):
        return cx + rx - 0.8
    return cx - rx + 0.8


def _short_level(ev: Ev) -> int:
    """1 = achtste, 2 = zestiende, 3 = korter. 0 = geen vlag of balk."""
    if ev.rest or ev.spacer or ev.stemless or ev.breve or _whole(ev.elm) or _note_open(ev.elm):
        return 0
    quarters = _elm_quarters(ev.elm)
    if quarters <= 0.125:
        return 3
    if quarters <= 0.25:
        return 2
    if quarters <= 0.5:
        return 1
    return 0


def _beam_groups(evs: list[Ev]) -> list[list[Ev]]:
    """Achtsten en korter, aaneengesloten, binnen dezelfde kwarttel.

    O40 (``beam_syllable``): een noot met een eigen lettergreep begint een
    nieuwe groep; een balk verbindt dan alleen noten van één lettergreep
    (melisma). Een losse noot krijgt een vlag.
    """
    groups: list[list[Ev]] = []
    current: list[Ev] = []
    beat: int | None = None
    for ev in evs:
        level = _short_level(ev)
        gap = current and abs(ev.start - current[-1].end) > 0.02
        if level == 0 or gap:
            if len(current) >= 2:
                groups.append(current)
            current = []
            beat = None
            if level == 0:
                continue
        ev_beat = math.floor(ev.start + 1e-4)
        if current and (
            ev_beat != beat or (ev.beam_syllable and ev.lyric_index is not None)
        ):
            if len(current) >= 2:
                groups.append(current)
            current = []
        if not current:
            beat = ev_beat
        current.append(ev)
    if len(current) >= 2:
        groups.append(current)
    return groups


def _draw_stem_line(svg: _Svg, ev: Ev, x: float, y1: float, y2: float) -> None:
    direction = "up" if _is_up(ev) else "down"
    svg.add(
        f'<line class="stem stem-{direction} voice-{ev.voice}" data-voice="{ev.voice}" '
        f'data-index="{ev.index}" x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2:.1f}" '
        f'stroke="black" stroke-width="1.35"/>'
    )


def _draw_flag(svg: _Svg, ev: Ev, x: float, y: float) -> None:
    level = _short_level(ev)
    if level <= 0:
        return
    up = _is_up(ev)
    if level >= 2:
        name = "flag16thUp" if up else "flag16thDown"
    else:
        name = "flag8thUp" if up else "flag8thDown"
    svg.add(_paint_glyph(name, x, y, "flag", center=False))


def _draw_stems_and_beams(
    svg: _Svg,
    voices: dict[str, list[Ev]],
    centers: dict[tuple[str, int], tuple[float, float]],
    lyric_y: float,
    *,
    above_lyric_clear: float = 28.0,
    below_lyric_clear: float = 12.0,
) -> tuple[dict[tuple[str, int], tuple[float, float]], float, frozenset[tuple[str, int]]]:
    """Stokken, balken en vlaggen.

    Geeft stokuiteinde ``(x, y)`` per noot, de ink-top en de noten die aan een
    balk hangen (``(stem, index)``; bij die noten is het uiteinde de balkmidden).
    """
    tips: dict[tuple[str, int], tuple[float, float]] = {}
    balk_noten: set[tuple[str, int]] = set()
    ink_top = 10_000.0
    for letter, evs in voices.items():
        drawable = [
            ev
            for ev in evs
            if (letter, ev.index) in centers
            and not ev.spacer
            and not ev.rest
            and not ev.breve
            and not ev.stemless
            and not _whole(ev.elm)
        ]
        groups = _beam_groups(drawable)
        beamed = {ev.index for group in groups for ev in group}
        balk_noten.update((letter, index) for index in beamed)
        for ev in drawable:
            if ev.index in beamed:
                continue
            cx, cy = centers[(letter, ev.index)]
            x = _stem_x(ev, cx)
            y2 = _stem_end(
                cy,
                letter,
                lyric_y,
                above_lyric_clear=above_lyric_clear,
                below_lyric_clear=below_lyric_clear,
                up=_is_up(ev),
            )
            _draw_stem_line(svg, ev, x, cy, y2)
            _draw_flag(svg, ev, x, y2)
            tips[(letter, ev.index)] = (x, y2)
            ink_top = min(ink_top, y2, cy)
        for group in groups:
            up = _is_up(group[0])
            xs: list[float] = []
            preferred: list[float] = []
            for ev in group:
                cx, cy = centers[(letter, ev.index)]
                xs.append(_stem_x(ev, cx))
                preferred.append(
                    _stem_end(
                        cy,
                        letter,
                        lyric_y,
                        above_lyric_clear=above_lyric_clear,
                        below_lyric_clear=below_lyric_clear,
                        up=up,
                    )
                )
            x0 = xs[0]
            span = xs[-1] - x0
            cys = [centers[(letter, ev.index)][1] for ev in group]
            slope = 0.0
            if abs(span) > 1:
                slope = max(-0.18, min(0.18, (cys[-1] - cys[0]) / span))
            if up:
                # O20/O21: bundel de balk zonder stokken langer te maken dan
                # de per-noot voorkeurslengte (_stem_end).
                y0 = max(tip - slope * (x - x0) for tip, x in zip(preferred, xs))
            else:
                y0 = min(tip - slope * (x - x0) for tip, x in zip(preferred, xs))

            def beam_y(x: float, shift: float = 0.0) -> float:
                return y0 + slope * (x - x0) + shift

            for ev, x, cy in zip(group, xs, cys):
                tip = beam_y(x)
                _draw_stem_line(svg, ev, x, cy, tip)
                tips[(letter, ev.index)] = (x, tip)
                ink_top = min(ink_top, tip)
            _beam_segments(svg, group, xs, beam_y, level=1, shift=0.0, voice=letter)
            if any(_short_level(ev) >= 2 for ev in group):
                shift = BEAM_SHIFT if up else -BEAM_SHIFT
                _beam_segments(svg, group, xs, beam_y, level=2, shift=shift, voice=letter)
                if shift < 0:
                    ink_top = min(ink_top, beam_y(xs[0], shift), beam_y(xs[-1], shift))
    return tips, ink_top, frozenset(balk_noten)


def _beam_segments(
    svg: _Svg,
    group: list[Ev],
    xs: list[float],
    beam_y,
    *,
    level: int,
    shift: float,
    voice: str,
) -> None:
    """Eén balklaag. Een losse korte noot krijgt een stompje naar de buur."""
    n = len(group)
    i = 0
    while i < n:
        if _short_level(group[i]) < level:
            i += 1
            continue
        j = i
        while j + 1 < n and _short_level(group[j + 1]) >= level:
            j += 1
        if j > i:
            x1, x2 = xs[i], xs[j]
            svg.add(
                f'<line class="beam" data-voice="{voice}" data-level="{level}" x1="{x1:.1f}" y1="{beam_y(x1, shift):.1f}" '
                f'x2="{x2:.1f}" y2="{beam_y(x2, shift):.1f}" stroke="black" stroke-width="{BEAM_WIDTH:.1f}" '
                f'stroke-linecap="butt"/>'
            )
        else:
            neighbor = xs[i + 1] if i + 1 < n else xs[i - 1]
            step = 12.0 if neighbor > xs[i] else -12.0
            x1 = xs[i]
            x2 = xs[i] + step
            svg.add(
                f'<line class="beam" data-voice="{voice}" data-level="{level}" x1="{x1:.1f}" y1="{beam_y(x1, shift):.1f}" '
                f'x2="{x2:.1f}" y2="{beam_y(x2, shift):.1f}" stroke="black" stroke-width="{BEAM_WIDTH:.1f}" '
                f'stroke-linecap="butt"/>'
            )
        i = j + 1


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
        if letter not in allowed:
            continue
        starts = [ev.index for ev in evs if ev.slur_start]
        stops = [ev.index for ev in evs if ev.slur_stop]
        up = letter in _STEM_UP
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
            if onder_grens is not None and letter == "S" and (altijd or not volg_stokken):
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
        stem_side_up = letter in {"S", "T"}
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
                f"font-family=\"'{MEASURE_NUMBER_FONT}', serif\" "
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


def _ev_by_key(voices: dict[str, list[Ev]], key: tuple[str, int]) -> Ev | None:
    letter, index = key
    for ev in voices.get(letter) or []:
        if ev.index == index:
            return ev
    return None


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
    for up_v, down_v in (("S", "A"), ("T", "B")):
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
        for upper, lower in _second_pairs_at(voices, t):
            key = (lower.voice, lower.index)
            if key not in note_centers:
                continue
            sep = _second_center_separation(upper, lower)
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
            if _STAFF_OF.get(letter) == staff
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
            group.sort(key=lambda e: (order.get(e.voice, 9), e.index))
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
        staff = _STAFF_OF[letter]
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
        keys.sort(key=lambda k: (order.get(k[0], 9), k[1]))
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


def _draw_system_start_barline(
    svg: _Svg, x_bar: float, y_top: float, y_bottom: float
) -> None:
    """Beginmaatstreep: gevulde rechthoek breedte 0.18sp van x=0 tot 0.18sp (S18)."""
    w = SYSTEM_BAR_WIDTH_SP * SP
    svg.add(
        f'<rect class="barline" data-style="system-start" x="{x_bar:.4f}" '
        f'y="{y_top:.4f}" width="{w:.4f}" height="{y_bottom - y_top:.4f}" fill="#000"/>'
    )


def _draw_bracket(
    svg: _Svg, x_bar: float, y_top: float, y_bottom: float
) -> tuple[float, float]:
    """Rechte systeemhaak (S18): Leland-krullen + verticale balk links van x=0.

    ``x_bar`` is de linkerkant van de beginmaatstreep (x=0 in de haak-spec).
    Geeft het anker ``(x, y)`` voor het maatnummer: links op x=0, baseline
    ``yTop - 1.90 sp``.
    """
    sp = SP
    x0 = x_bar + BRACKET_X0_SP * sp
    x1 = x_bar + BRACKET_X1_SP * sp
    y0 = y_top - BRACKET_Y_OVERSHOOT_SP * sp
    y1 = y_bottom + BRACKET_Y_OVERSHOOT_SP * sp
    # Lichte overlap met de krul (geen antialias-kier op de naad).
    seam = 0.06 * sp
    svg.add(
        f'<rect class="bracket" x="{x0:.4f}" y="{y0 - seam:.4f}" '
        f'width="{x1 - x0:.4f}" height="{(y1 - y0) + 2 * seam:.4f}" fill="#000"/>'
    )
    k = BRACKET_GLYPH_SCALE_PER_SP * sp
    ox = x_bar + BRACKET_X0_SP * sp
    svg.add(
        f'<path class="bracket-hook bracket-top" d="{LELAND_BRACKET_TOP}" fill="#000" '
        f'transform="translate({ox:.4f},{y0:.4f}) scale({k:.6f},{-k:.6f})"/>'
    )
    svg.add(
        f'<path class="bracket-hook bracket-bottom" d="{LELAND_BRACKET_BOTTOM}" fill="#000" '
        f'transform="translate({ox:.4f},{y1:.4f}) scale({k:.6f},{-k:.6f})"/>'
    )
    return (x_bar, y_top - MEASURE_NUMBER_BASELINE_SP * sp)


def _bar_gap() -> float:
    """Hart-op-hart van twee strepen in een dubbele maatstreep (O23)."""
    return (BARLINE_THIN_SP + BARLINE_THICK_SP) * SP / 2.0 + BARLINE_SPACE_SP * SP


def _bar_strokes(style: str) -> list[tuple[float, float]]:
    """Afstand vanaf het anker, en lijndikte. Enkele streep is één dunne lijn."""
    if style == "none":
        return []
    thin, thick = BARLINE_THIN_SP * SP, BARLINE_THICK_SP * SP
    gap = _bar_gap()
    if style in {"repeat-end", "repeat-end-section", "light-heavy"}:
        return [(0.0, thin), (gap, thick)]
    if style in {"repeat-start", "heavy-light"}:
        return [(0.0, thick), (gap, thin)]
    if style == "light-light":
        return [(0.0, thin), (thin + BARLINE_SPACE_SP * SP, thin)]
    if style == "heavy-heavy":
        return [(0.0, thick), (thick + BARLINE_SPACE_SP * SP, thick)]
    return [(0.0, thin)]


def _draw_barline(
    svg: _Svg,
    style: str,
    x: float,
    treble_bottom: float,
    bass_bottom: float,
    staff_bottom: dict[str, float],
) -> None:
    y1 = treble_bottom - 4 * SP
    y2 = bass_bottom
    for offset, stroke in _bar_strokes(style):
        bx = x + offset
        svg.add(
            f'<line class="barline" data-style="{html.escape(style)}" x1="{bx:.1f}" y1="{y1:.1f}" '
            f'x2="{bx:.1f}" y2="{y2:.1f}" stroke="black" stroke-width="{stroke:.2f}"/>'
        )
    if style in {"repeat-start", "heavy-light"}:
        dot_x = x + _bar_gap() + 12.0
    elif style in {"repeat-end", "repeat-end-section"}:
        dot_x = x - 12.0
    else:
        return
    # Leland: twee losse repeatDot in de middelste spaties (SMuFL heeft geen
    # gecombineerde repeatDots-glyph zoals Bravura).
    for bottom in staff_bottom.values():
        mid = bottom - 2 * SP
        for dy in (-0.5 * SP, 0.5 * SP):
            svg.add(
                _paint_glyph("repeatDot", dot_x, mid + dy, "repeat-dots", center=True)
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
            _text_width(str(cue.get("text") or "").strip(), CUE_PT)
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
    step = CUE_PT * _PT + 2.0
    y = _cue_bottom_baseline(treble_bottom) - step * (len(lines) - 1)
    face = _font_attrs(CUE_PT)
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
    face = _font_attrs(LYRIC_PT)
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
    face = _font_attrs(LYRIC_PT)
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
    em = LYRIC_PT * _PT * vsa_em_mul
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


def eigen_svg_suffix(
    view: str,
    *,
    translit: bool = False,
    translit_modus: str | None = None,
) -> str:
    """Bestandsstuk naast ``lied.mvsa``: ``.eigen-notes.svg`` enzovoort."""
    chosen = normalize_eigen_view(view)
    extra = ""
    if translit:
        from .derived_path import translit_svg_doel_suffix

        extra = translit_svg_doel_suffix(translit_modus).removesuffix(".svg")
    return f".eigen-{chosen}{extra}.svg"


def export_vsa_to_eigen_svg(
    path: Path,
    out: Path,
    *,
    view: str = "notes",
    translit: bool = False,
    translit_modus: str | None = None,
    system_width: float | None = DEFAULT_SYSTEM_WIDTH,
    bogen: str = BOGEN_DEFAULT,
    stokken: str = STOKKEN_DEFAULT,
    balken: str = BALKEN_DEFAULT,
    lyric_pt: float | None = None,
    systemen: int | None = None,
) -> Path:
    """``.vsa`` → eenstemmige Score-IR → eigen SVG (O35, zonder MuseScore).

    ``systemen`` (O39): zoek de regelbreedte waarbij het stuk zoveel
    systemen krijgt (gaat vóór ``system_width``).
    """
    from .atomic_io import write_text
    from .vsa_melodie_ir import export_vsa_to_score_ir

    doc = export_vsa_to_score_ir(path, translit=translit, translit_modus=translit_modus)
    kw: dict[str, Any] = dict(
        view=view, bogen=bogen, stokken=stokken, balken=balken, lyric_pt=lyric_pt
    )
    if systemen is not None:
        svg = render_score_ir_svg_systemen(doc, systemen, **kw)
    else:
        svg = render_score_ir_svg(doc, system_width=system_width, **kw)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_text(out, svg, encoding="utf-8", newline="\n")
    return out


def export_mvsa_to_eigen_svg(
    path: Path,
    out: Path,
    *,
    view: str = "notes",
    section_id: str | None = None,
    bibliotheek_id: str | None = None,
    translit: bool = False,
    translit_modus: str | None = None,
    lyric_pt: float | None = None,
    cue_pt: float | None = None,
    system_width: float | None = DEFAULT_SYSTEM_WIDTH,
    systemen: int | None = None,
) -> Path:
    """``.mvsa`` → Score-IR → eigen SVG. Schrijft ``out`` en geeft dat pad terug.

    ``systemen`` (O39): zoek de regelbreedte voor zoveel systemen.
    """
    from .atomic_io import write_text
    from .score_ir import export_mvsa_to_score_ir

    path = Path(path)
    text = path.read_text(encoding="utf-8")
    doc = export_mvsa_to_score_ir(
        text,
        title=path.stem,
        section_id=section_id,
        source_path=path,
        bibliotheek_id=bibliotheek_id,
        translit=translit,
        translit_modus=translit_modus,
    )
    kw: dict[str, Any] = dict(view=view, lyric_pt=lyric_pt, cue_pt=cue_pt)
    if systemen is not None:
        svg = render_score_ir_svg_systemen(doc, systemen, **kw)
    else:
        svg = render_score_ir_svg(doc, system_width=system_width, **kw)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_text(out, svg, encoding="utf-8", newline="\n")
    return out

