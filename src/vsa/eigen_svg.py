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
from pathlib import Path
from typing import Any

from .bravura_glyphs import GLYPHS  # noqa: F401
from .eigen_marks import (  # noqa: F401
    MarkPainter,
    MeasureBox,
    Skyline,
    trailing_mark_width,
)
from .music import Pitch
from .mvsa_normalize import format_ehm
from .pitch_resolver import (  # noqa: F401
    _SCALE_INTERVALS,
    key_fifths,
    pitch_to_degree_and_chrom,
)
from .eigen_svg_basis import (  # noqa: F401
    _ACCIDENTAL_BRAVURA,
    ACCIDENTAL_HEAD_GAP,
    ACCIDENTAL_PREV_GAP,
    ALT_TENOR_STEM_MIN,
    BAR_PAD,
    BARLINE_SPACE_SP,
    BARLINE_THICK_SP,
    BARLINE_THIN_SP,
    BEAM_SHIFT,
    BEAM_WIDTH,
    BOW_EDGE_SP,
    BRACKET_GLYPH_SCALE_PER_SP,
    BRACKET_X0_SP,
    BRACKET_X1_SP,
    BRACKET_Y_OVERSHOOT_SP,
    CLEF_INSET,
    _clef_right,
    DEFAULT_VSA_WIDTH,
    _diatonic,
    _dots,
    ELM_DOT_SIZE,
    _elm_is_full,
    _elm_is_half_only,
    ELM_LONG_MAX,
    ELM_LONG_MIN,
    _elm_long_width,
    _ELM_QUARTERS,
    _elm_quarters,
    _elm_x_width,
    Ev,
    _ev_by_key,
    FIRST_NOTE_AFTER_SIG_SP,
    _FLAT_PLACES,
    _font_attrs,
    FONT_FAMILY,
    GLYPH_SCALE,
    _glyph_width,
    _half_width,
    _head_name,
    _is_up,
    _key_sig_width,
    _layer_text,
    LEDGER_OVERHANG_SP,
    _ledger_positions,
    LEDGER_WIDTH_SP,
    LELAND_BRACKET_BOTTOM,
    LELAND_BRACKET_TOP,
    _lyric_text,
    LYRIC_WEIGHT,
    MEASURE_GLUE,
    MEASURE_NUMBER_BASELINE_SP,
    MEASURE_NUMBER_FONT,
    MEASURE_NUMBER_SIZE_SP,
    METRICS,
    MIN_BAR_CLEAR,
    MIN_CLEF_SIG_GAP,
    MIN_SIG_BAR_GAP,
    NOTE_HALF,
    _note_open,
    _NOTEHEAD_BLACK_W,
    _paint_glyph,
    _parse_do,
    _pitch_y,
    PREF_SIG_SIDE_GAP,
    _PT,
    _SHARP_PLACES,
    _shows_length,
    SIG_INNER_GAP,
    SIGN_GAP,
    SP,
    STACK_STROKE_FACTOR,
    STACK_WIT,
    STAFF_LINE_WIDTH_SP,
    _STAFF_OF,
    STAFF_STRIP_GAP,
    _STEM_UP,
    _STEPS,
    STRIP_TEXT_PAD,
    _Svg,
    SYSTEM_BAR_WIDTH_SP,
    SYSTEM_BOTTOM_PAD,
    _system_key_ref,
    _system_preamble,
    _text_width,
    _TREBLE_MIDDLE_DIATONIC,
    TREBLE_TOP_PAD,
    UNISON_DOT_PAD,
    _VsaStripLayout,
    _whole,
)
from .eigen_svg_bogen import (  # noqa: F401
    BALKEN_DEFAULT,
    BALKEN_KEUZES,
    BOGEN_DEFAULT,
    BOGEN_KEUZES,
    BOW_HEIGHT_CLEAR_MAX_SP,
    _bow_height_clearing_obstacles,
    BOW_MID_THICK_SP,
    BOW_PAINT,
    _bow_t_at,
    _draw_slurs,
    _draw_ties,
    _draw_tuplets,
    _filled_bow,
    _interp,
    _slur_anchor,
    SLUR_BEAM_CLEAR_SP,
    SLUR_HEAD_OFF_SP,
    SLUR_HEIGHT_SP,
    SLUR_OBSTACLE_CLEAR_SP,
    _slur_obstacles,
    SLUR_SHOULDER,
    SLUR_STEM_SIDE_SP,
    SLUR_TIP_INSET_SP,
    _slur_under,
    SLUR_UNDER_HEAD_OFF_SP,
    SLUR_UNDER_LYRIC_PAD_SP,
    STOKKEN_DEFAULT,
    STOKKEN_KEUZES,
    _tie_anchor,
    TIE_HEAD_OFF_SP,
    TIE_HEAD_SIDE_SP,
    TIE_HEIGHT_SP,
    TIE_SHOULDER,
    TIE_STEM_SIDE_SP,
    _tuplet_bracket_voices,
    TUPLET_GAP_SP,
    TUPLET_HOOK_SP,
    TUPLET_LINE_SP,
    TUPLET_NUMBER_SP,
)
from .eigen_svg_koppen import (  # noqa: F401
    _is_second,
    _resolve_second_noteheads,
    _resolve_unison_noteheads,
    _second_center_separation,
    _second_dot_column_x,
    _second_offset_at,
    _second_pairs_at,
    _unison_center_separation,
    _unison_heads_compatible,
    _unison_spread_at,
)
from .eigen_svg_stokken import (  # noqa: F401
    _beam_groups,
    _beam_segments,
    _draw_flag,
    _draw_note,
    _draw_stem_line,
    _draw_stems_and_beams,
    _short_level,
    _stem_end,
    _stem_x,
)
from .eigen_svg_tekst import (  # noqa: F401
    _add_hyphen,
    _carry_hyphen_over_bar,
    _cue_bottom_baseline,
    _cue_lines,
    _draw_cues,
    _draw_extenders,
    _draw_lyrics,
    _draw_melodie_vsa,
    _draw_soprano_vsa,
    _end_cue_width,
    _extend_end_x,
    HYPHEN_BAR_CLEAR,
    HYPHEN_LINE_END_GAP,
    _hyphen_x_beside_bar,
    _is_word_final_lyric,
    _lyric_syllabic,
    _melisma_groups,
    _melody_lyric_at,
)
from .eigen_svg_tekenen import (  # noqa: F401
    _bar_gap,
    _bar_strokes,
    _draw_barline,
    _draw_bracket,
    _draw_clefs_and_signature,
    _draw_system_start_barline,
)
from .eigen_svg_kolommen import (  # noqa: F401
    _apply_accidental_clearance,
    _assign_standard_stems,
    _column_accidental_inset,
    _column_gap,
    _column_left_hang,
    _column_right_hang,
    _column_vsa_half,
    _content_right,
    _duration_min_center_gap,
    _ensure_column_clearance,
    _ensure_lyric_clearance,
    _events_for_voice,
    _fifths,
    _first_column_x,
    _layout_times,
    _lyric_width,
    _measure_visible_accidentals,
    _min_center_gap,
    _q,
    _starters_at,
)
from .eigen_svg_maten import (  # noqa: F401
    _bar_extent,
    _bar_tail,
    _column_hang,
    _e6_side_clear,
    _effective_right_bar_style,
    _measure_end,
    _measure_left_clear,
    _natural_bar_side,
    _pack_segment_balanced,
    _repack_measure_columns,
    _space_note_columns_e6,
    _spread_columns_min_plus_equal,
    _systems,
    _voice_map,
)
from .eigen_svg_vertikaal import (  # noqa: F401
    _cx,
    _eenstemmig,
    _ehm_stack_count,
    _elm_stack_count,
    _heeft_translit,
    _piece_staff_protrusions,
    _translit_ruimte,
    _vert_pack_o20,
    _VertPack,
    _vsa_strip_layout,
)
from .eigen_svg_systeem import (  # noqa: F401
    _apply_shared_bar_sides,
    _ehm_indices_for_measure,
    _note_boxes,
    _paint_marks,
    _render_system,
    _stretch_system_to_width,
    _system_shared_bar_side,
)

# Beginwaarden van de lettergrootte, als vaste getallen (voor tests en andere
# lezers). De levende waarden, die de CLI kan overschrijven, staan in METRICS.
LYRIC_PT = METRICS.LYRIC_PT
CUE_PT = METRICS.CUE_PT
LYRIC_FONT = METRICS.LYRIC_FONT
LYRIC_ASCENT = METRICS.LYRIC_ASCENT
LYRIC_DESCENT = METRICS.LYRIC_DESCENT
LYRIC_GAP = METRICS.LYRIC_GAP

EIGEN_VIEWS: tuple[str, ...] = ("notes", "vsa-notes", "vsa")
# Regelbreedte in tekening-eenheden (ongeveer CSS-pixels). Langere regels
# breken af tussen complete maten (O8). None: alleen @nieuw-systeem.
# Ruimer dan A4-kolom: getekende systemen mogen meer maten bevatten zolang
# lettergrepen leesbaar blijven (≠ MVSA soft-wrap in de bron).
# O24: balkhoogte (4 SP) / balklijnlengte als in het MuseScore-product (~0,0389).
DEFAULT_SYSTEM_WIDTH = 1270.0
# Verticale gaten (S7); ruimte boven/onder lyrics kan meegroeien (stap 4 VSA).
SYSTEM_GAP = 14.0  # legacy fallback; O20 gebruikt SYSTEM_INK_GAP_MIN
LYRIC_BELOW_TREBLE = 52.0
BASS_BELOW_LYRIC = 44.0
SYSTEM_INK_GAP_MIN = 1.5 * SP




def _sync_lyric_metrics() -> None:
    """Houd LYRIC_FONT/GAP/ascent gelijk met LYRIC_PT (na CLI-override)."""
    METRICS.LYRIC_FONT = METRICS.LYRIC_PT * _PT
    METRICS.LYRIC_GAP = 10.0 * (METRICS.LYRIC_PT / 13.0) * 1.25
    METRICS.LYRIC_ASCENT = 0.80 * METRICS.LYRIC_FONT
    METRICS.LYRIC_DESCENT = 0.28 * METRICS.LYRIC_FONT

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




















def _token_moves(token: str) -> bool:
    """Een kale ``-`` of ``~`` is geen zichtbare VSA-streep."""
    body = token[1:] if token[:1] in {"#", "b"} else token
    return body not in {"-", "~", ""}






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
    """Embed Source Sans 3 (lyrics) en de maatcijfers (uit Edwin Italic) in het SVG.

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
        root / "assets" / "fonts" / "edwin" / "VsaMaatcijfers-Italic.woff2",
        Path.cwd() / "assets" / "fonts" / "edwin" / "VsaMaatcijfers-Italic.woff2",
    ):
        css = _font_face_css(
            family=MEASURE_NUMBER_FONT,
            path=candidate,
            style="italic",
            fmt="woff2",
        )
        if css:
            faces.append(css)
            break
    if not faces:
        return ""
    return "<defs><style><![CDATA[" + "".join(faces) + "]]></style></defs>"






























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
    if doc.get("format") != "score-ir":
        raise EigenSvgError("verwacht format score-ir")
    chosen = normalize_eigen_view(view)
    saved = dict(vars(METRICS))
    if lyric_pt is not None:
        METRICS.LYRIC_PT = float(lyric_pt)
        _sync_lyric_metrics()
    if cue_pt is not None:
        METRICS.CUE_PT = float(cue_pt)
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
        vars(METRICS).update(saved)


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
    unit = max(6.0, METRICS.LYRIC_PT * 0.40)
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
    recite_per_lettergreep: bool = False,
) -> Path:
    """``.mvsa`` → Score-IR → eigen SVG. Schrijft ``out`` en geeft dat pad terug.

    ``systemen`` (O39): zoek de regelbreedte voor zoveel systemen.
    ``recite_per_lettergreep`` (alleen oefenspeler): geen S8-samenvouwing, elke
    lettergreep van een recite krijgt een eigen noot.
    """
    from .atomic_io import write_text
    from .mvsa_recite import recite_per_lettergreep as _per_lettergreep
    from .score_ir import export_mvsa_to_score_ir

    path = Path(path)
    text = path.read_text(encoding="utf-8")
    with _per_lettergreep(recite_per_lettergreep):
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

