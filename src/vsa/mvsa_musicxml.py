"""Export .mvsa to multi-part SATB MusicXML (draft-v0).

Layouts (canonieke checklists):

- ``playback`` — vier parts Soprano/Alto/Tenor/Bass (Coria / ``.mxl``);
  elke part met canonieke piano-MIDI (checklist M8).
- ``partituur`` — twee parts SA + TB, **twee voices** per balk (S/T stok
  omhoog, A/B stok omlaag), **lege** part-namen (tussenbestand / bron voor
  MuseScore-``.mscz``).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Literal
from xml.sax.saxutils import escape

from .duration_model import elm_to_duration
# Cue-tekst-helpers: eigen module (migratieplan stap 9); namen blijven hier importeerbaar.
from .mvsa_cue_tekst import (  # noqa: F401
    _CUE_SPACE,
    _CUE_WIDTH_BASE,
    _CUE_WIDTH_CAP,
    _CUE_WIDTH_FLOOR,
    _CUE_WIDTH_PER_CHAR,
    _prepare_partituur_tekst_frames,
    cue_text_for_score,
    estimate_cue_width_tenths,
    wrap_tekst_at_ellipsis,
)
from .mvsa_barlines import (  # noqa: F401  (stap 9: eigen module; namen blijven hier importeerbaar)
    _emit_measure_barlines,
    _is_section_end_bar,
    _mvsa_bar_to_style,
    _right_bar_style,
)
from .mvsa_nav_marks import (  # noqa: F401
    _NAV_END_MARKS,
    _NAV_START_MARKS,
    _emit_nav_marks,
    _split_nav_marks,
)
from .music import Pitch
from .mvsa_melisma import (  # noqa: F401  (stap 9: namen blijven hier importeerbaar)
    _COLLAPSE_SAFE_DIVS,
    _DIVS_TO_DURATION,
    _PACK_ORDER,
    _PACK_ORDER_DOTTED,
    _apply_melisma_slurs_by_syllable,
    _collapse_same_pitch_melisma,
    _duration_from_divs,
    _finalize_same_pitch_run,
    _note_divs,
    _note_has_lyric_text,
    _pack_safe_divs,
    _pack_same_pitch_run,
)
from .mvsa_note_events import (  # noqa: F401  (stap 9: namen blijven hier importeerbaar)
    LyricSyllable,
    NoteEvent,
    _MARKS_AFTER,
    _MARKS_BEFORE,
    _carry_marks,
    _pitch_equal,
)
from .mvsa_recite import (  # noqa: F401  (stap 9: namen blijven hier importeerbaar)
    RECITE_PRINT_COLLAPSE_MIN,
    _apply_recite_print_collapse_gated,
    _apply_recite_print_collapse_to_measure,
    _collapse_recite_for_partituur,
    _duration_key,
    _extend_recite_run_for_print,
    _measure_has_s8_eligible_run,
)
from .musicxml_package import write_musicxml_output
from .mvsa_parse import (
    HEIGHT_DEGREE_RE,
    HEIGHT_EHM_RE,
    HEIGHT_NOTE_RE,
    LPosition,
    StickyContext,
    VoicePosition,
    parse_mvsa,
    tuplet_normal,
)
from .mvsa_validate import is_lyrics_stem
from .mvsa_validate import MvsaValidationError
from .mvsa_validate import resolve_stem_map_key
from .mvsa_validate import split_directive_assignments
from .syllabify import display_lyric_text, strip_soft_hyphens
from .musicxml_renderer import _visible_accidental
from .pitch_resolver import (
    PitchResolver,
    degree_to_pitch,
    key_fifths,
    parse_pitch_string,
    pitch_in_do_octave,
)

MvsaLayout = Literal["playback", "partituur"]

PARTS = (
    {"id": "P1", "name": "Soprano", "abbr": "S", "clef": ("G", "2"), "voice": "S"},
    {"id": "P2", "name": "Alto", "abbr": "A", "clef": ("G", "2"), "voice": "A"},
    {"id": "P3", "name": "Tenor", "abbr": "T", "clef": ("F", "4"), "voice": "T"},
    {"id": "P4", "name": "Bass", "abbr": "B", "clef": ("F", "4"), "voice": "B"},
)

# Canonieke playback-MIDI (checklist M8): piano op elke stempartij.
_PLAYBACK_MIDI_SOUND = "keyboard.piano.grand"
_PLAYBACK_MIDI_PROGRAM = "1"
_PLAYBACK_MIDI_VOLUME = "78.7402"
_PLAYBACK_MIDI_PAN = "0"

# Partituur: twee balken; part-name leeg (geen stem-indicaties op het blad).
PARTITUUR_PARTS = (
    {"id": "P1", "clef": ("G", "2"), "upper": "S", "lower": "A"},
    {"id": "P2", "clef": ("F", "4"), "upper": "T", "lower": "B"},
)

# Prefix accidental, name, then either oct[+acc] or acc[+oct]
_DEGREE_RE = HEIGHT_DEGREE_RE
_NOTE_RE = HEIGHT_NOTE_RE
_EHM_RE = HEIGHT_EHM_RE

_DEGREE_INDEX = {"do": 0, "re": 1, "mi": 2, "fa": 3, "sol": 4, "la": 5, "ti": 6}


# Cue-spacer (legacy / peiling): minimale onzichtbare maat. Partituur/MSCZ
# gebruikt voor mid-flow ``@tekst`` géén spacermaat en géén mid-systeem-HBox.
CUE_GAP_DURATION_DIVS = 1
CUE_GAP_NOTE_TYPE = "16th"
PAUSE_LYRIC = "[PAUZE]"
PAUSE_DURATION_DIVS = 16  # whole @ divisions=4
# Intern schrijft de export 12 divisions per kwart, zodat triolen (2/3 van een
# kwart, achtste, ...) een heel getal zijn. Zonder triool gaat het document aan
# het eind terug naar 4 per kwart (``_finish_divisions``): dezelfde uitvoer als
# voorheen.
_DIV_SCALE = 3


def _divs_scaled(ev: NoteEvent) -> int:
    """MusicXML ``<duration>`` van *ev* bij 12 divisions per kwart."""
    base = (
        ev.duration_divisions
        if ev.duration_divisions is not None
        else ev.duration.divisions_value
    ) * _DIV_SCALE
    if ev.tuplet:
        base = base * tuplet_normal(ev.tuplet) // ev.tuplet
    return base


_DURATION_TAG_RE = re.compile(r"<duration>(\d+)</duration>")


def _finish_divisions(xml: str) -> str:
    """Terug naar 4 divisions per kwart als er geen triool in staat."""
    if "<time-modification>" in xml:
        return xml
    values = [int(v) for v in _DURATION_TAG_RE.findall(xml)]
    if any(v % _DIV_SCALE for v in values):
        return xml
    xml = xml.replace(
        f"<divisions>{4 * _DIV_SCALE}</divisions>", "<divisions>4</divisions>"
    )
    return _DURATION_TAG_RE.sub(
        lambda m: f"<duration>{int(m.group(1)) // _DIV_SCALE}</duration>", xml
    )

# Extra Coria-parts voor translit (volume 0; geen dubbel geluid by default).
_TRANSLIT_VOLUME = "0"

_CLEF_BY_SATB = {
    "S": ("G", "2"),
    "A": ("G", "2"),
    "T": ("F", "4"),
    "B": ("F", "4"),
}


def _pairing_taal(taal: str | None) -> str | None:
    """Complementaire laag-label: ksl↔nl (Coria-partnamen)."""
    if taal is None:
        return None
    low = taal.lower()
    if low == "ksl":
        return "nl"
    if low == "nl":
        return "ksl"
    return None


def _translit_label(taal: str | None) -> str | None:
    """Label van een transliteratie-laag: taal blijft, schrift wisselt."""
    schrift = {"nl": "cyrl", "ksl": "latn"}.get((taal or "").lower())
    return f"{taal.lower()}, {schrift}" if schrift else None


def _part_display_name(base: str, label: str | None) -> str:
    if label:
        return f"{base} ({label})"
    return base


def _part_display_abbr(base: str, label: str | None, *, hulp: bool = False) -> str:
    if label:
        return f"{base}-{label}"
    return f"{base}h" if hulp else base


def _clef_for_voice(voice_id: str) -> tuple[str, str]:
    if re.fullmatch(r"[SATB]\d*", voice_id):
        return _CLEF_BY_SATB[voice_id[0].upper()]
    return ("G", "2")


def _satb_display_name(voice_id: str) -> str:
    """Vriendelijke SATB-naam; anders de stemidentifier zelf."""
    if re.fullmatch(r"[SATB]\d*", voice_id):
        return next(p["name"] for p in PARTS if p["voice"] == voice_id[0])
    return voice_id


def _satb_abbr(voice_id: str) -> str:
    if re.fullmatch(r"[SATB]\d*", voice_id):
        return voice_id[0]
    return voice_id[:4]


def _infer_label_from_lyric_text(text: str) -> str | None:
    from .transliterate import detect_direction

    direction = detect_direction(text)
    if direction == "ksl_to_latin":
        return "ksl"
    if direction == "nl_to_cyrillic":
        return "nl"
    return None


def _infer_bron_taal_from_events(
    voice_measures: dict[str, list[list[NoteEvent]]],
) -> str | None:
    """Eerste lyric number=1 met herkenbaar schrift → ``ksl`` of ``nl``."""
    for measures in voice_measures.values():
        for measure in measures:
            for ev in measure:
                for ly in ev.lyrics:
                    if ly.number != 1 or not ly.text or ly.text == PAUSE_LYRIC:
                        continue
                    found = _infer_label_from_lyric_text(ly.text)
                    if found:
                        return found
    return None


def _lyric_numbers_present(
    voice_measures: dict[str, list[list[NoteEvent]]],
) -> list[int]:
    nums: set[int] = set()
    for measures in voice_measures.values():
        for measure in measures:
            for ev in measure:
                for ly in ev.lyrics:
                    nums.add(ly.number)
    return sorted(nums) if nums else [1]


def _resolve_layer_labels(
    systems: list,
    voice_measures: dict[str, list[list[NoteEvent]]],
    lyric_numbers: list[int],
) -> list[str | None]:
    """Eén Coria-label per lyric-number, uit ``@taal`` of schrift-gok."""
    markers: list[str] = []
    ctx = None
    for system in systems:
        markers = [m for m in system.markers if is_lyrics_stem(m)]
        ctx = getattr(system, "context", None)
        if markers:
            break
    labels: list[str | None] = []
    for i, num in enumerate(lyric_numbers):
        label: str | None = None
        if ctx is not None and i < len(markers):
            label = ctx.taal_for(markers[i])
        if label is None and i == 0:
            label = (ctx.taal_for("L") if ctx is not None else None) or (
                _infer_bron_taal_from_events(voice_measures)
            )
        if label is None and i == 1:
            base = labels[0] if labels else None
            lagen = ctx.taal_lyrics if ctx is not None else {}
            if len(markers) > 1 or "L1" in lagen:
                label = ctx.taal_for("L1") if ctx is not None else None
            if label is None:
                # Geen eigen tekstregel: laag 2 is een gemaakte transliteratie
                # (zelfde taal, ander schrift) — of een tweede taal zonder @taal.
                label = (
                    _pairing_taal(base)
                    if len(markers) > 1
                    else _translit_label(base)
                )
        labels.append(label)
    return labels


def _ordered_voice_ids(
    voice_measures: dict[str, list[list[NoteEvent]]],
    systems: list,
) -> list[str]:
    """Stemvolgorde uit het eerste systeem; val terug op keys zonder ``h``-suffix."""
    for system in systems:
        voices = [m for m in system.markers if not is_lyrics_stem(m)]
        if voices:
            # Playback gebruikt volle ids; partituur-legacy kan letters zijn.
            if any(v in voice_measures for v in voices):
                return list(voices)
            letters = []
            for v in voices:
                letter = v[0]
                if letter not in letters and letter in voice_measures:
                    letters.append(letter)
            if letters:
                return letters
    return [v for v in voice_measures if not re.search(r"h\d*$", v) and "h" not in v[1:]]


def _build_playback_part_list(
    voice_ids: list[str],
    layer_labels: list[str | None],
    *,
    with_extra_layers: bool,
) -> tuple[list[dict], list[dict] | None]:
    """Coria part-list: ``Sop (aap)``, ``Zeep (noot)``, …"""
    primary_label = layer_labels[0] if layer_labels else None
    primary = [
        {
            "id": f"P{i + 1}",
            "name": _part_display_name(_satb_display_name(v), primary_label),
            "abbr": _part_display_abbr(_satb_abbr(v), primary_label),
            "clef": _clef_for_voice(v),
            "voice": v,
        }
        for i, v in enumerate(voice_ids)
    ]
    if not with_extra_layers or len(layer_labels) < 2:
        return primary, None
    extra: list[dict] = []
    pid = len(primary) + 1
    for li, label in enumerate(layer_labels[1:], start=2):
        for v in voice_ids:
            extra.append(
                {
                    "id": f"P{pid}",
                    "name": _part_display_name(
                        _satb_display_name(v), label
                    )
                    if label
                    else f"{_satb_display_name(v)} (translit)",
                    "abbr": _part_display_abbr(
                        _satb_abbr(v), label, hulp=True
                    ),
                    "clef": _clef_for_voice(v),
                    "voice": f"{v}h{li}",
                }
            )
            pid += 1
    return primary, extra


def _clone_notes_for_lyric_number(
    measures: list[list[NoteEvent]], number: int
) -> list[list[NoteEvent]]:
    cloned: list[list[NoteEvent]] = []
    for measure in measures:
        cm: list[NoteEvent] = []
        for ev in measure:
            layer = [ly for ly in ev.lyrics if ly.number == number]
            cm.append(
                NoteEvent(
                    pitch=ev.pitch,
                    duration=ev.duration,
                    lyrics=[
                        LyricSyllable(
                            text=ly.text,
                            syllabic=ly.syllabic,
                            number=1,
                            extend=ly.extend,
                        )
                        for ly in layer
                    ],
                    recite=ev.recite,
                    spacer=ev.spacer,
                    duration_divisions=ev.duration_divisions,
                    stemless=ev.stemless,
                    breve_head=ev.breve_head,
                    slur_start=ev.slur_start,
                    slur_stop=ev.slur_stop,
                    tie_start=ev.tie_start,
                    tie_stop=ev.tie_stop,
                    restrike=ev.restrike,
                )
            )
        cloned.append(cm)
    return cloned


def _attach_translit_parts(
    voice_measures: dict[str, list[list[NoteEvent]]],
    voice_ids: list[str],
    lyric_numbers: list[int],
) -> dict[str, list[list[NoteEvent]]]:
    """Kloon stemmen per lyric-number > 1 naar ``{voice}h{n}``."""
    out = {k: v for k, v in voice_measures.items()}
    # Primaire laag: strip andere lyric-numbers op de bronstemmen (Coria toont één tekst).
    primary_num = lyric_numbers[0] if lyric_numbers else 1
    for voice in voice_ids:
        if voice in out:
            out[voice] = _clone_notes_for_lyric_number(out[voice], primary_num)
    for num in lyric_numbers[1:]:
        for voice in voice_ids:
            src = voice_measures.get(voice, [])
            out[f"{voice}h{num}"] = _clone_notes_for_lyric_number(src, num)
    return out


class MvsaExportError(Exception):
    def __init__(self, message: str, *, line: int = 0) -> None:
        self.line = line
        super().__init__(message)


def _direction_from_sticky_taal(taal: str | None):
    """Sticky ``@taal`` → transliterator-richting; ``None`` = auto per lettergreep."""
    if taal is None:
        return None
    low = taal.lower()
    if low == "ksl":
        return "ksl_to_latin"
    if low == "nl":
        return "nl_to_cyrillic"
    return None


def _apply_translit_to_notes(
    notes: list[NoteEvent],
    *,
    direction: str | None,
    translit_modus: str | None = None,
) -> None:
    """Voeg lyric number 2 toe; skip als number 2 al bestaat (handmatige L1).

    *direction*: sticky ``@taal``-richting, of ``None`` = auto per lettergreep.
    *translit_modus*: ``latn`` / ``cyrl`` / ``both`` (default) — filtert welke
    omzettingsrichting lyric 2 mag worden (vorm A / ``--translit-modus``).
    """
    from .transliterate import (
        detect_direction,
        modus_allows_direction,
        render_syllable,
    )

    for ev in notes:
        if any(ly.number == 2 for ly in ev.lyrics):
            continue
        extras: list[LyricSyllable] = []
        for ly in list(ev.lyrics):
            if ly.number != 1:
                continue
            if not ly.text or ly.text == PAUSE_LYRIC:
                continue
            dir_ = direction if direction is not None else detect_direction(ly.text)
            if not modus_allows_direction(translit_modus, dir_):
                continue
            rendered = render_syllable(
                ly.text, direction=dir_, heel_woord=ly.syllabic == "single"
            )
            if rendered == ly.text:
                continue
            extras.append(
                LyricSyllable(
                    text=rendered,
                    syllabic=ly.syllabic,
                    number=2,
                    extend=ly.extend,
                )
            )
        ev.lyrics.extend(extras)


def _apply_translit_lyric_layer(
    voice_measures: dict[str, list[list[NoteEvent]]],
    *,
    translit_modus: str | None = None,
) -> None:
    """Fallback zonder sticky ``@taal`` (auto per lettergreep)."""
    for measures in voice_measures.values():
        for measure in measures:
            _apply_translit_to_notes(
                measure, direction=None, translit_modus=translit_modus
            )


def export_mvsa_to_musicxml(
    text: str,
    *,
    title: str = "mvsa",
    section_id: str | None = None,
    layout: MvsaLayout = "playback",
    source_path: Path | None = None,
    bibliotheek_id: str | None = None,
    translit: bool = False,
    translit_as_parts: bool = False,
    translit_modus: str | None = None,
) -> str:
    """Validate + export. Raises MvsaValidationError or MvsaExportError.

    *translit*: tweede lyric-laag (``number=\"2\"``) via
    :mod:`vsa.transliterate` (ksl→Latijn / nl→Cyrillisch per lettergreep).
    *translit_modus*: ``latn`` = alleen transliteratie in Latijns schrift;
    ``cyrl`` = alleen in Cyrillisch schrift; ``None``/``both`` = beide richtingen (sticky ``@taal``
    of auto per lettergreep).
    *translit_as_parts*: alleen zinvol bij ``layout=\"playback\"`` — extra
    SATB-parts met alleen translit (volume 0; speler kan solo zetten).
    """
    if layout not in ("playback", "partituur"):
        raise MvsaExportError(f"onbekende layout {layout!r}")
    if translit_as_parts and not translit:
        translit = True
    if translit_as_parts and layout != "playback":
        raise MvsaExportError(
            "translit_as_parts is alleen voor layout=playback (Coria)"
        )
    doc = parse_mvsa(text)
    errors = [d for d in doc.diagnostics if d.severity == "error"]
    if errors:
        raise MvsaValidationError(errors)

    if section_id is not None:
        from .mvsa_speelplan import select_named_sectie

        sections, err = select_named_sectie(doc, section_id)
        if err is not None:
            raise MvsaExportError(err)
        assert sections is not None
    else:
        from .mvsa_speelplan import sections_for_layout

        sections = sections_for_layout(doc, layout=layout)

    voice_measures: dict[str, list[list[NoteEvent]]] = {
        p["voice"]: [] for p in PARTS
    }
    bar_styles: list[str] = []
    bar_times: list[int | None] = []
    measure_left_styles: list[str | None] = []
    measure_staff_texts: list[list[str]] = []
    measure_new_system: list[bool] = []
    # BPM per maatindex; None = geen tempo-wissel (vorige blijft).
    measure_tempos: list[int | None] = []
    # Tempo-woord bij @tempo … "…" (zelfde indices als measure_tempos).
    measure_tempo_labels: list[str | None] = []
    # Speelblok-id → (eerste_maatindex, laatste_maatindex) in bladvorm.
    blok_measure_range: dict[str, tuple[int, int]] = {}
    score_started = False
    systems_flat: list = []
    # Lopende toon per stem over mvsa-systeemovergangen (exportvolgorde =
    # sections_for_layout: playback = speelplan-expansie, partituur = blad).
    pitch_carry: dict[str, Pitch] = {}
    all_systems = [s for sec in sections for s in sec.systems]
    for section in sections:
        section_start = len(bar_styles)
        for system in section.systems:
            systems_flat.append(system)
            nxt_i = len(systems_flat)
            events_by_voice, pitch_carry = _system_to_events(
                system,
                layout=layout,
                translit=translit,
                translit_modus=translit_modus,
                pitch_carry=pitch_carry,
                next_system_continues=nxt_i < len(all_systems)
                and system_starts_mid_word(all_systems[nxt_i]),
            )
            for voice, measures in events_by_voice.items():
                voice_measures.setdefault(voice, [])
                voice_measures[voice].extend(measures)
            for mi, bundle in enumerate(system.measures):
                bar_styles.append(_mvsa_bar_to_style(bundle.final_bar))
                bar_times.append(bundle.repeat_times)
                left = None
                if mi == 0 and bundle.start_bar:
                    left = _mvsa_bar_to_style(bundle.start_bar)
                measure_left_styles.append(left)
                if mi == 0:
                    texts = list(getattr(system, "staff_texts", None) or [])
                    measure_staff_texts.append(texts)
                    # Alleen ``@nieuw-systeem``/``@systeembreuk``/``@mscz-newline``
                    # forceert een MuseScore-systeembreuk.
                    wants_break = bool(getattr(system, "mscz_newline", False))
                    measure_new_system.append(wants_break and score_started)
                    sys_tempo = getattr(system, "tempo", None)
                    measure_tempos.append(
                        int(sys_tempo) if sys_tempo is not None else None
                    )
                    measure_tempo_labels.append(
                        getattr(system, "tempo_label", None)
                        if sys_tempo is not None
                        else None
                    )
                else:
                    measure_staff_texts.append([])
                    measure_new_system.append(False)
                    measure_tempos.append(None)
                    measure_tempo_labels.append(None)
            if system.measures:
                score_started = True
        if (
            layout == "partituur"
            and section.origin == "blok"
            and section.id
            and len(bar_styles) > section_start
        ):
            blok_measure_range[section.id] = (section_start, len(bar_styles) - 1)

    from .mvsa_speelplan import plan_partituur_navigation

    nav = plan_partituur_navigation(doc) if layout == "partituur" else None
    ending_start: list[str | None] = [None] * len(bar_styles)
    ending_stop: list[str | None] = [None] * len(bar_styles)
    repeat_times: list[int | None] = list(bar_times)
    nav_marks: list[list[str]] = [[] for _ in bar_styles]
    if nav is not None and nav.kind == "volta_ab_ac" and nav.volta is not None:
        _apply_volta_ab_ac(
            nav.volta,
            blok_measure_range,
            measure_left_styles,
            bar_styles,
            ending_start,
            ending_stop,
        )
    elif nav is not None and nav.kind == "repeat" and nav.repeat is not None:
        _apply_repeat_nav(
            nav.repeat,
            blok_measure_range,
            measure_left_styles,
            bar_styles,
            repeat_times,
        )
    elif nav is not None and nav.kind == "ds_al_fine" and nav.ds is not None:
        _apply_ds_al_fine(nav.ds, blok_measure_range, nav_marks)
    elif (
        nav is not None
        and nav.kind == "volta_ds_al_fine"
        and nav.volta is not None
        and nav.ds is not None
    ):
        _apply_volta_ab_ac(
            nav.volta,
            blok_measure_range,
            measure_left_styles,
            bar_styles,
            ending_start,
            ending_stop,
        )
        _apply_ds_al_fine(nav.ds, blok_measure_range, nav_marks)
    elif nav is not None and nav.kind == "ds_al_coda" and nav.coda is not None:
        _apply_ds_al_coda(nav.coda, blok_measure_range, nav_marks)
    if layout == "partituur":
        _collect_l_jump_nav_marks(voice_measures.get("S", []), nav_marks)
    # expand / identity: geen extra tekens; expand schrijft het plan uit via
    # sections_for_layout.
    # Wrap lange ``@tekst`` (``...`` → nieuwe regel) vóór breedte-schatting.
    for i, texts in enumerate(measure_staff_texts):
        if texts:
            measure_staff_texts[i] = [wrap_tekst_at_ellipsis(t) for t in texts]

    measure_widths: list[int | None] = [None] * len(measure_staff_texts)
    if layout == "partituur":
        _prepare_partituur_tekst_frames(
            bar_styles,
            measure_staff_texts,
            measure_new_system,
            measure_widths,
        )
        # Witruimte vóór mid-flow @tekst: dubbele maatstreep + SystemText.
        # Geen MusicXML-spacermaat (lege balklijnen) en geen mid-systeem-HBox
        # (MuseScore tekent dan een accolade middenin het systeem).
        measure_cue_gap = [False] * len(measure_staff_texts)
        measure_pauze = [False] * len(measure_staff_texts)
    else:
        measure_cue_gap = [False] * max(
            len(measure_staff_texts),
            max((len(ms) for ms in voice_measures.values()), default=0),
        )
        measure_pauze = _insert_playback_pauze_measures(
            voice_measures,
            bar_styles,
            measure_staff_texts,
            measure_left_styles,
            measure_tempos,
            measure_tempo_labels,
        )

    from .bibliotheek_id import resolve_bibliotheek_id

    ctx = sections[0].systems[0].context if sections and sections[0].systems else StickyContext()
    effective_title = doc.title if doc.title else title
    tempo = getattr(doc, "tempo", None)
    meta = {
        "composer": getattr(doc, "composer", None),
        "copyright": getattr(doc, "copyright", None),
        "bron": getattr(doc, "bron", None),
        "ondertitel": getattr(doc, "ondertitel", None),
        "tekstdichter": getattr(doc, "tekstdichter", None),
        "arrangeur": getattr(doc, "arrangeur", None),
        "vertaler": getattr(doc, "vertaler", None),
        "toon": getattr(doc, "toon", None),
        "tempo": str(tempo) if tempo is not None else None,
        "bibliotheek_id": resolve_bibliotheek_id(bibliotheek_id, source_path),
    }
    # Starttempo op maat 1 als geen @tempo vóór het eerste systeem.
    if measure_tempos and measure_tempos[0] is None:
        measure_tempos[0] = _parse_tempo_bpm(meta)
    if layout == "partituur":
        return _emit_score_partituur(
            voice_measures,
            title=effective_title,
            context=ctx,
            bar_styles=bar_styles,
            measure_left_styles=measure_left_styles,
            measure_staff_texts=measure_staff_texts,
            measure_new_system=measure_new_system,
            measure_cue_gap=measure_cue_gap,
            measure_widths=measure_widths,
            measure_ending_start=ending_start,
            measure_ending_stop=ending_stop,
            measure_repeat_times=repeat_times,
            measure_nav_marks=nav_marks,
            measure_tempos=measure_tempos,
            measure_tempo_labels=measure_tempo_labels,
            meta=meta,
        )

    extra_parts: list[dict[str, str]] | None = None
    playback_parts: list[dict] | None = None
    if layout == "playback":
        voice_ids = _ordered_voice_ids(voice_measures, systems_flat)
        # Geen lege SATB-placeholders meenemen als het stuk andere ids heeft.
        if voice_ids and not all(
            re.fullmatch(r"[SATB]\d*", v) for v in voice_ids
        ):
            voice_measures = {
                k: v for k, v in voice_measures.items() if k in voice_ids
            }
        lyric_nums = _lyric_numbers_present(voice_measures)
        layer_labels = _resolve_layer_labels(
            systems_flat, voice_measures, lyric_nums
        )
        if translit_as_parts:
            if len(lyric_nums) < 2:
                # Genereer-laag ontbreekt → toch labels voor bron only.
                pass
            playback_parts, extra_parts = _build_playback_part_list(
                voice_ids,
                layer_labels,
                with_extra_layers=len(lyric_nums) > 1,
            )
            if len(lyric_nums) > 1:
                voice_measures = _attach_translit_parts(
                    voice_measures, voice_ids, lyric_nums
                )
        else:
            # Gewone Coria: stemnamen = identifiers (SATB → Soprano…).
            playback_parts, _ = _build_playback_part_list(
                voice_ids, [None], with_extra_layers=False
            )

    xml = _emit_score_playback(
        voice_measures,
        title=effective_title,
        context=ctx,
        bar_styles=bar_styles,
        measure_left_styles=measure_left_styles,
        measure_staff_texts=measure_staff_texts,
        measure_new_system=measure_new_system,
        measure_cue_gap=measure_cue_gap,
        measure_pauze=measure_pauze,
        measure_repeat_times=repeat_times,
        measure_tempos=measure_tempos,
        measure_tempo_labels=measure_tempo_labels,
        meta=meta,
        parts=playback_parts,
        extra_parts=extra_parts,
    )
    from .musicxml_coria_timing import finalize_coria_musicxml

    # Timing al in emit ([PAUZE]); hier alleen sanitize + accidentals + geen DOCTYPE.
    return _finish_divisions(finalize_coria_musicxml(xml, apply_timing=False))


def export_mvsa_path(
    path: Path,
    out: Path,
    *,
    section_id: str | None = None,
    layout: MvsaLayout = "playback",
    bibliotheek_id: str | None = None,
    translit: bool = False,
    translit_as_parts: bool = False,
    translit_modus: str | None = None,
) -> None:
    path = Path(path)
    if path.suffix.lower() != ".mvsa":
        raise MvsaExportError(
            f"verwacht .mvsa als bron, kreeg {path.suffix or '(geen extensie)'} "
            f"({path.name}). Voor .mscz/.mxl: gebruik mvsa mxl / mscz mxl."
        )
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise MvsaExportError(
            f"kan {path.name} niet als tekst lezen ({exc}). "
            "Controleer of dit een .mvsa-bestand is."
        ) from exc
    xml = export_mvsa_to_musicxml(
        text,
        title=path.stem,
        section_id=section_id,
        layout=layout,
        source_path=path,
        bibliotheek_id=bibliotheek_id,
        translit=translit,
        translit_as_parts=translit_as_parts,
        translit_modus=translit_modus,
    )
    write_musicxml_output(out, xml)


def _lyric_number_for_marker(marker: str, *, index: int = 0) -> int:
    """Map lyrics-stem naar MusicXML ``lyric number``.

    ``L`` / ``lyrics`` → 1; ``L1`` → 2; ``L2`` → 3; enz.
    Andere lyrics-ids (``Lap``, ``Lus``, …): volgorde in het systeem (1-based).
    """
    low = marker.lower()
    if low in {"l", "lyrics"}:
        return 1
    m = re.fullmatch(r"l(\d+)", low)
    if m:
        return int(m.group(1)) + 1
    return index + 1


def _add_lyric_layer_to_notes(
    notes: list[NoteEvent],
    lpos: LPosition,
    *,
    opens_hyphen: bool,
    number: int,
    layout: MvsaLayout = "playback",
) -> None:
    """Voeg één parallelle lyrics-laag toe aan bestaande noten (zelfde positie)."""
    if not notes:
        return
    if lpos.recite:
        syllables = list(lpos.syllables) if lpos.syllables else []
        n = len(syllables)
        for i, note in enumerate(notes):
            if i >= n:
                break
            syl_text = syllables[i]
            if not syl_text:
                continue
            text = (
                strip_soft_hyphens(syl_text) if layout == "partituur" else syl_text
            )
            note.lyrics.append(
                LyricSyllable(
                    text=text,
                    syllabic=_syllabic_for_recite_index(
                        lpos,
                        i,
                        opens_hyphen=opens_hyphen,
                        layout=layout,
                    ),
                    number=number,
                )
            )
        return

    if not lpos.syllables:
        return
    n = len(notes)
    primary_syl = _syllabic_for_position(lpos, opens_hyphen=opens_hyphen)
    if len(lpos.syllables) == 1:
        syl = primary_syl
        if n > 1 and syl == "single":
            syl = "begin"
        text = lpos.syllables[0]
        extend = n > 1
    else:
        text = _join_lyric_text(lpos.syllables, lpos.links)
        syl = primary_syl if primary_syl != "single" else "begin"
        extend = n > 1
    notes[0].lyrics.append(
        LyricSyllable(text=text, syllabic=syl, number=number, extend=extend)
    )


def _start_maps_voice(start_rest: str | None, marker: str) -> bool:
    """True when sticky ``@start`` names this stem (explicit beginanker)."""
    if not start_rest:
        return False
    mapping: dict[str, str] = {}
    for part in split_directive_assignments(start_rest):
        if "=" not in part:
            continue
        key, _, _val = part.partition("=")
        mapping[key.strip()] = _val.strip()
    return resolve_stem_map_key(mapping, marker) is not None


def seed_voice_resolver(
    ctx: StickyContext,
    marker: str,
    *,
    line_ehm: str | None = None,
    carried: Pitch | None = None,
) -> PitchResolver:
    """Resolver for one stem at the start of an LSATB-systeem.

    Beginanker on the regelidentifier (``S-:``) or an explicit ``@start``
    entry for this stem resets the lopende toon. Otherwise a pitch carried
    from the previous systeem in export/document order seeds ``-`` / ``~``
    and relative EHM (soft-wrap holds).
    """
    resolver = _voice_resolver(ctx, marker)
    if ctx.start:
        _apply_start(resolver, ctx.start, marker)
    if line_ehm is not None:
        _apply_line_ehm(resolver, line_ehm)
        return resolver
    if _start_maps_voice(ctx.start, marker):
        return resolver
    if carried is not None:
        resolver.set_absolute_pitch(carried)
    return resolver


def first_l_continues_word(positions: list[LPosition]) -> bool:
    """Begint deze rij L-posities midden in een woord (``-hei``)?"""
    return bool(positions) and positions[0].continues_word


def system_starts_mid_word(system) -> bool:
    """Begint het systeem met een lettergreep die een woord voortzet?"""
    lyric_markers = [m for m in system.markers if is_lyrics_stem(m)]
    if not lyric_markers or not system.measures:
        return False
    return first_l_continues_word(system.measures[0].lyrics.get(lyric_markers[0], []))


def _system_to_events(
    system,
    *,
    layout: MvsaLayout = "playback",
    translit: bool = False,
    translit_modus: str | None = None,
    pitch_carry: dict[str, Pitch] | None = None,
    next_system_continues: bool = False,
) -> tuple[dict[str, list[list[NoteEvent]]], dict[str, Pitch]]:
    """``next_system_continues``: het volgende systeem begint midden in een
    woord (``-hei``), dus de laatste lettergreep hier krijgt een streepje."""
    ctx: StickyContext = system.context
    lyric_markers = [m for m in system.markers if is_lyrics_stem(m)]
    if not lyric_markers:
        raise MvsaExportError("geen lyrics-regel in systeem", line=system.start_line)
    primary_lyric = lyric_markers[0]
    parallel_lyrics = lyric_markers[1:]
    from .transliterate import taal_allows_translit

    primary_taal = ctx.taal_for(primary_lyric)
    # Een passage in een andere taal dan nl/ksl (``@taal ro``) krijgt geen
    # transliteratie. Vrije labels op eigen lyrics-ids (``Lap=aap``) tellen niet.
    translit_here = translit and taal_allows_translit(ctx.taal_for("L"))
    hulp_direction = (
        _direction_from_sticky_taal(primary_taal) if translit_here else None
    )

    voice_markers = [m for m in system.markers if not is_lyrics_stem(m)]
    if layout == "partituur":
        non_satb = [m for m in voice_markers if not re.fullmatch(r"[SATB]\d*", m)]
        if non_satb:
            raise MvsaExportError(
                "partituur-export ondersteunt alleen stem-ids S/A/T/B "
                f"(eventueel met cijfer), niet {non_satb}",
                line=system.start_line,
            )

    # Playback: volle stemidentifier als key. Partituur: SATB-letter (SA/TB-balken).
    def _vkey(vm: str) -> str:
        return vm if layout == "playback" else vm[0]

    prev_carry = pitch_carry or {}
    resolvers: dict[str, PitchResolver] = {}
    line_ehms = getattr(system, "line_ehms", {}) or {}
    for m in voice_markers:
        key = _vkey(m)
        resolvers[key] = seed_voice_resolver(
            ctx,
            m,
            line_ehm=line_ehms.get(m),
            carried=prev_carry.get(key),
        )

    result: dict[str, list[list[NoteEvent]]] = {_vkey(m): [] for m in voice_markers}
    if layout == "partituur":
        for p in PARTS:
            result.setdefault(p["voice"], [])

    primary_number = _lyric_number_for_marker(primary_lyric, index=0)

    for bundle_i, bundle in enumerate(system.measures):
        l_positions = bundle.lyrics.get(primary_lyric, [])
        # Loopt het woord door over de maatstreep? Kijk naar de eerste
        # lettergreep van de volgende maat (of het volgende systeem).
        if bundle_i + 1 < len(system.measures):
            after_bar = first_l_continues_word(
                system.measures[bundle_i + 1].lyrics.get(primary_lyric, [])
            )
        else:
            after_bar = next_system_continues
        measure_events: dict[str, list[NoteEvent]] = {
            _vkey(m): [] for m in voice_markers
        }

        for vi, lpos in enumerate(l_positions):
            if vi + 1 < len(l_positions):
                next_continues = l_positions[vi + 1].continues_word
            else:
                next_continues = after_bar
            extra_layers: list[tuple[int, LPosition]] = []
            for pi, pm in enumerate(parallel_lyrics, start=1):
                pl_list = bundle.lyrics.get(pm, [])
                if vi >= len(pl_list):
                    raise MvsaExportError(
                        f"{pm}: minder L-posities dan {primary_lyric}",
                        line=system.line_nos.get(pm, system.start_line),
                    )
                extra_layers.append(
                    (_lyric_number_for_marker(pm, index=pi), pl_list[vi])
                )
            for vm in voice_markers:
                key = _vkey(vm)
                vpositions = bundle.voices.get(vm, [])
                if vi >= len(vpositions):
                    raise MvsaExportError(
                        f"{vm}: minder hoogte-stukken dan L-posities",
                        line=system.line_nos.get(vm, system.start_line),
                    )
                vpos = vpositions[vi]
                notes = _position_to_notes(
                    lpos,
                    vpos,
                    resolvers[key],
                    ctx,
                    vm,
                    opens_hyphen=next_continues,
                    layout=layout,
                    line=system.line_nos.get(vm, system.start_line),
                    marker=vm,
                    lyric_number=primary_number,
                    extra_lyric_layers=extra_layers,
                )
                _apply_l_marks_to_notes(
                    notes,
                    lpos,
                    include_directions=(layout == "playback" or key == "S"),
                    include_jump_nav=(layout == "partituur" and key == "S"),
                )
                if translit_here:
                    _apply_translit_to_notes(
                        notes,
                        direction=hulp_direction,
                        translit_modus=translit_modus,
                    )
                measure_events[key].extend(notes)

        if layout == "partituur":
            measure_events = _apply_recite_print_collapse_gated(measure_events)
        for key, evs in measure_events.items():
            result[key].append(evs)

    if layout == "partituur":
        for p in PARTS:
            if p["voice"] not in result:
                result[p["voice"]] = [[] for _ in system.measures]

    new_carry = dict(prev_carry)
    for key, resolver in resolvers.items():
        new_carry[key] = resolver.current_pitch
    return result, new_carry


def writing_do_pitch(ctx: StickyContext, marker: str) -> Pitch:
    """``@do`` shifted by ``@oct`` for this voice (schrijf-do)."""
    do_p = parse_pitch_string(ctx.do)
    shift = ctx.oct_for(marker)
    if shift == 0:
        return do_p
    return Pitch(step=do_p.step, octave=do_p.octave + shift, alter=do_p.alter)


def _voice_resolver(ctx: StickyContext, marker: str) -> PitchResolver:
    """PitchResolver whose do is the stem's schrijf-do (``@do`` + ``@oct``)."""
    do_p = writing_do_pitch(ctx, marker)
    return PitchResolver.from_metadata({"do": str(do_p), "mode": ctx.mode})


def _expand_start_ehm(ehm: str) -> list[str]:
    """Normalize identifier/@start EHM to PitchResolver.apply_start_marker args."""
    raw = ehm.strip()
    if re.fullmatch(r"\\+\d+", raw) or re.fullmatch(r"/+\d+", raw):
        ch = raw[0]
        n = int(raw.lstrip("\\/"))
        raw = ch * n
    if raw in ("", "-"):
        return []
    return [raw]


def _apply_line_ehm(resolver: PitchResolver, ehm: str) -> None:
    """Apply beginanker from a stemregelidentifier (overrides prior @start)."""
    resolver.apply_start_marker(_expand_start_ehm(ehm))


def _apply_start(resolver: PitchResolver, start_rest: str, marker: str) -> None:
    """Parse ``@start S=- A=\\3`` / ``@start Sop=-`` for this voice."""
    mapping: dict[str, str] = {}
    for part in split_directive_assignments(start_rest):
        if "=" not in part:
            continue
        key, _, val = part.partition("=")
        mapping[key.strip()] = val.strip()
    found = resolve_stem_map_key(mapping, marker)
    if found is not None:
        resolver.apply_start_marker(_expand_start_ehm(mapping[found]))
    else:
        resolver.apply_start_marker([])


def _join_lyric_text(syllables: list[str], links: list[bool]) -> str:
    if not syllables:
        return ""
    out = syllables[0]
    for i, syl in enumerate(syllables[1:]):
        sep = "-" if (i < len(links) and links[i]) else " "
        out += sep + syl
    return out


def _syllabic_for_position(
    lpos: LPosition,
    *,
    opens_hyphen: bool,
) -> str:
    """Single MusicXML syllabic for the primary lyric of a non-recite position."""
    if lpos.continues_word and opens_hyphen:
        return "middle"
    if lpos.continues_word:
        return "end"
    if opens_hyphen:
        return "begin"
    return "single"


def _syllabic_for_recite_index(
    lpos: LPosition,
    index: int,
    *,
    opens_hyphen: bool,
    layout: MvsaLayout = "playback",
) -> str:
    """MusicXML syllabic for one lettergreep inside a recite position.

    ``opens_hyphen`` is True when the *next L-positie* continues the word
    (woordstreepje na ``)``, bv. ``(… ge)-ko``).

    Partituur-SVG (R8, herzien): een partituur toont **alle** streepjes,
    ook binnen de recite (``wor-de ge-hei-ligd``); alleen de ``.vsa``-SVG
    laat ze weg. ``layout`` blijft in de signatuur voor aanroepers.
    """
    n = len(lpos.syllables) if lpos.syllables else 0
    opens_within = index + 1 < n and index < len(lpos.links) and lpos.links[index]
    opens_to_next_pos = index == n - 1 and opens_hyphen
    continues_within = (
        index > 0 and index - 1 < len(lpos.links) and lpos.links[index - 1]
    )
    continues_from_prev_pos = index == 0 and lpos.continues_word

    opens = opens_within or opens_to_next_pos
    continues = continues_within or continues_from_prev_pos

    if continues and opens:
        return "middle"
    if continues:
        return "end"
    if opens:
        return "begin"
    return "single"


def _apply_l_marks_to_notes(
    notes: list[NoteEvent],
    lpos: LPosition,
    *,
    include_directions: bool = True,
    include_jump_nav: bool = False,
) -> None:
    """Hang L-uitvoeraanwijzingen aan de juiste noot (na collapse)."""
    from .mvsa_marks import (
        JUMP_KINDS,
        nav_mark_for_jump_kind,
        tempo_words_display,
        wedge_musicxml_type,
    )

    if not notes:
        return
    for mark in lpos.marks_before:
        if include_jump_nav and mark.kind in JUMP_KINDS:
            nav = nav_mark_for_jump_kind(mark.kind)
            if nav:
                notes[0].nav_marks.append(nav)
            continue
        if mark.kind.startswith("dyn_") and include_directions:
            notes[0].dynamics = mark.raw
        elif mark.span_role == "start" and include_directions:
            wtype = wedge_musicxml_type(mark.kind)
            if wtype:
                notes[0].wedge_start = wtype
        elif include_directions:
            words = tempo_words_display(mark.kind)
            if words:
                notes[0].direction_words = words
    for mark in lpos.marks_after:
        if include_jump_nav and mark.kind in JUMP_KINDS:
            nav = nav_mark_for_jump_kind(mark.kind)
            if nav:
                notes[-1].nav_marks.append(nav)
            continue
        if mark.kind == "caesura":
            notes[-1].caesura = True
            notes[-1].caesura_elm = mark.duration_elm
        elif mark.kind == "breath":
            notes[-1].breath = True
        elif mark.kind == "fermata":
            notes[-1].fermata = True
        elif mark.span_role == "stop" and include_directions:
            notes[-1].wedge_stop = True


def _collect_l_jump_nav_marks(
    soprano_measures: list[list[NoteEvent]],
    nav_marks: list[list[str]],
) -> None:
    """Voeg L-sprongtekens van de sopraan toe aan maat-nav (partituur)."""
    for mi, notes in enumerate(soprano_measures):
        if mi >= len(nav_marks):
            break
        for note in notes:
            for mark in note.nav_marks:
                if mark not in nav_marks[mi]:
                    nav_marks[mi].append(mark)


def _position_to_notes(
    lpos: LPosition,
    vpos: VoicePosition,
    resolver: PitchResolver,
    ctx: StickyContext,
    letter: str,
    *,
    opens_hyphen: bool = False,
    layout: MvsaLayout = "playback",
    line: int = 0,
    marker: str = "",
    lyric_number: int = 1,
    extra_lyric_layers: list[tuple[int, LPosition]] | None = None,
) -> list[NoteEvent]:
    elms = list(lpos.elms) if lpos.elms else ["~"]
    slots = list(vpos.slots) if vpos.slots else ["-"]
    extra_lyric_layers = list(extra_lyric_layers or [])

    syllables = list(lpos.syllables) if lpos.syllables else []
    has_recite_lyric = any((s or "").strip() for s in syllables)
    # Import writes lyric-less melisma as empty recite ``()~&~&.…``; that must
    # export as ordinary melisma (all ELM/slots), not one note per empty syl.
    empty_recite_melisma = (
        lpos.recite
        and not has_recite_lyric
        and max(len(elms), len(slots)) > 1
    )

    if lpos.recite and not empty_recite_melisma:
        pitch = _resolve_slot(
            slots[0] if slots else "-",
            resolver,
            ctx,
            letter,
            line=line,
            marker=marker,
        )
        # Playback/Coria (M10): één noot per lettergreep.
        # Partituur (R2): bij ≥6 lettergrepen 1-(n-2)-1 met ||O||-midden.
        if lpos.elms:
            base_dur = elm_to_duration(lpos.elms[0])
        else:
            base_dur = elm_to_duration("~")  # kwart per lettergreep / rantrand
        if not syllables:
            syllables = [""]
        n = len(syllables)
        out_notes: list[NoteEvent] = []
        for i, syl_text in enumerate(syllables):
            lyrics: list[LyricSyllable] = []
            if syl_text:
                text = (
                    strip_soft_hyphens(syl_text)
                    if layout == "partituur"
                    else syl_text
                )
                lyrics.append(
                    LyricSyllable(
                        text=text,
                        syllabic=_syllabic_for_recite_index(
                            lpos,
                            i,
                            opens_hyphen=opens_hyphen,
                            layout=layout,
                        ),
                        number=lyric_number,
                    )
                )
            out_notes.append(
                NoteEvent(
                    pitch=pitch,
                    duration=base_dur,
                    lyrics=lyrics,
                    recite=True,
                )
            )
        for num, plpos in extra_lyric_layers:
            _add_lyric_layer_to_notes(
                out_notes,
                plpos,
                opens_hyphen=opens_hyphen,
                number=num,
                layout=layout,
            )
        if layout == "partituur" and n >= RECITE_PRINT_COLLAPSE_MIN:
            return _collapse_recite_for_partituur(out_notes, edge_dur=base_dur)
        return out_notes

    n = max(len(elms), len(slots))
    while len(elms) < n:
        elms.append("~")
    while len(slots) < n:
        slots.append("-")

    notes: list[NoteEvent] = []
    last_pitch: Pitch | None = None
    primary_syl = _syllabic_for_position(lpos, opens_hyphen=opens_hyphen)
    has_rest = any(s.strip().lower() == "r" for s in slots)

    for si, (elm, slot) in enumerate(zip(elms, slots)):
        pitch = _resolve_slot(
            slot,
            resolver,
            ctx,
            letter,
            last_pitch=last_pitch,
            line=line,
            marker=marker,
        )
        if pitch is not None:
            last_pitch = pitch
        dur = elm_to_duration(elm)
        lyrics: list[LyricSyllable] = []
        if si == 0 and lpos.syllables:
            if len(lpos.syllables) == 1:
                # Eenlettergrepig woord met melisma blijft ``single`` + extend
                # (K3/K4): ``begin`` zou een los streepje tonen («uw - ge»).
                syl = primary_syl
                lyrics.append(
                    LyricSyllable(
                        text=lpos.syllables[0],
                        syllabic=syl,
                        number=lyric_number,
                        extend=n > 1 and not has_rest,
                    )
                )
            else:
                text = _join_lyric_text(lpos.syllables, lpos.links)
                syl = primary_syl
                lyrics.append(
                    LyricSyllable(
                        text=text,
                        syllabic=syl,
                        number=lyric_number,
                        extend=n > 1 and not has_rest,
                    )
                )
        notes.append(
            NoteEvent(
                pitch=pitch,
                duration=dur,
                lyrics=lyrics,
                # Geen slur over rusten (melisma met ``r``).
                slur_start=(n > 1 and si == 0 and not has_rest),
                slur_stop=(n > 1 and si == n - 1 and not has_rest),
                restrike=slot.strip() == "=",
            )
        )
    for num, plpos in extra_lyric_layers:
        _add_lyric_layer_to_notes(
            notes,
            plpos,
            opens_hyphen=opens_hyphen,
            number=num,
            layout=layout,
        )
    if lpos.tuplet:
        _mark_tuplet_notes(notes, lpos)
    # Same-pitch melisma (S13/R7 / M5a). Partituur: I1 ongestipte pack + ties.
    # Playback/Coria: gestipte ELM's behouden; same-pitch → één noot zolang
    # representeerbaar (≤ 28). Langer → I2-tie-keten (MuseScore speelt
    # type/duration-mismatch als heraangeslagen kwarten).
    return _collapse_same_pitch_melisma(
        notes, allow_dotted=(layout == "playback")
    )


def _mark_tuplet_notes(notes: list[NoteEvent], lpos: LPosition) -> None:
    """Triool ``3{…}``: elke noot krijgt het aantal; groepsbegin/-eind.

    Aanhouden binnen een triool-lettergreep (``-``) wordt een boog: de noten
    worden niet samengevoegd.
    """
    if not notes:
        return
    for i, note in enumerate(notes):
        note.tuplet = lpos.tuplet
        if i and not note.restrike and note.pitch is not None and (
            _pitch_equal(notes[i - 1].pitch, note.pitch)
        ):
            notes[i - 1].tie_start = True
            note.tie_stop = True
    if lpos.tuplet_start:
        notes[0].tuplet_start = True
    if lpos.tuplet_end:
        notes[-1].tuplet_stop = True


def _apply_volta_ab_ac(
    volta,
    blok_measure_range: dict[str, tuple[int, int]],
    measure_left_styles: list[str | None],
    bar_styles: list[str],
    ending_start: list[str | None],
    ending_stop: list[str | None],
    repeat_times: list[int | None] | None = None,
) -> None:
    """Zet forward/backward-repeat + endings voor ``VoltaAbAc`` op maat-arrays.

    Met ``repeat_times`` krijgt de terugkeer-maat ``n + 1`` (aantal doorgangen,
    zoals ``times`` in MusicXML) zodra er meer dan twee doorgangen zijn.
    """
    ra = blok_measure_range.get(volta.a)
    rb = blok_measure_range.get(volta.b)
    rc = blok_measure_range.get(volta.c)
    if ra is None or rb is None or rc is None:
        return
    a0, _a1 = ra
    b0, b1 = rb
    c0, c1 = rc
    measure_left_styles[a0] = "repeat-start"
    ending_start[b0] = volta.first_ending_numbers
    ending_stop[b1] = volta.first_ending_numbers
    bar_styles[b1] = "repeat-end"
    if repeat_times is not None and volta.n + 1 > 2:
        repeat_times[b1] = volta.n + 1
    ending_start[c0] = volta.second_ending_number
    ending_stop[c1] = volta.second_ending_number


def _apply_repeat_nav(
    repeat,
    blok_measure_range: dict[str, tuple[int, int]],
    measure_left_styles: list[str | None],
    bar_styles: list[str],
    repeat_times: list[int | None],
) -> None:
    """``|: start … end :|`` met optioneel ``times`` > 2."""
    rs = blok_measure_range.get(repeat.start_id)
    re_ = blok_measure_range.get(repeat.end_id)
    if rs is None or re_ is None:
        return
    measure_left_styles[rs[0]] = "repeat-start"
    bar_styles[re_[1]] = "repeat-end"
    if repeat.times > 2:
        repeat_times[re_[1]] = repeat.times


def _apply_ds_al_fine(
    ds,
    blok_measure_range: dict[str, tuple[int, int]],
    nav_marks: list[list[str]],
) -> None:
    """Segno/Fine + D.S. of D.C. al Fine op maat-nav-marks."""
    rs = blok_measure_range.get(ds.segno_id)
    rf = blok_measure_range.get(ds.fine_id)
    rd = blok_measure_range.get(ds.ds_after_id)
    if rs is None or rf is None or rd is None:
        return
    if not ds.use_da_capo:
        nav_marks[rs[0]].append("segno")
    nav_marks[rf[1]].append("fine")
    jump = "dc_al_fine" if ds.use_da_capo else "ds_al_fine"
    nav_marks[rd[1]].append(jump)


def _apply_ds_al_coda(
    coda,
    blok_measure_range: dict[str, tuple[int, int]],
    nav_marks: list[list[str]],
) -> None:
    """Segno / To Coda / Coda + D.S. of D.C. al Coda op maat-nav-marks."""
    rs = blok_measure_range.get(coda.segno_id)
    rt = blok_measure_range.get(coda.to_coda_id)
    rd = blok_measure_range.get(coda.ds_after_id)
    rc = blok_measure_range.get(coda.coda_id)
    if rs is None or rt is None or rd is None or rc is None:
        return
    if not coda.use_da_capo:
        nav_marks[rs[0]].append("segno")
    nav_marks[rt[1]].append("to_coda")
    jump = "dc_al_coda" if coda.use_da_capo else "ds_al_coda"
    nav_marks[rd[1]].append(jump)
    nav_marks[rc[0]].append("coda")


def _resolve_slot(
    token: str,
    resolver: PitchResolver,
    ctx: StickyContext,
    letter: str,
    *,
    last_pitch: Pitch | None = None,
    line: int = 0,
    marker: str = "",
) -> Pitch | None:
    """Resolve a stem slot to a pitch, or ``None`` for rest (``r`` / ``R``)."""
    tok = token.strip()
    if tok.lower() == "r":
        return None
    if tok in ("-", "~", "="):
        if last_pitch is not None:
            return last_pitch
        return resolver.current_pitch

    note_m = _NOTE_RE.fullmatch(tok)
    deg_m = _DEGREE_RE.fullmatch(tok)
    if note_m and not deg_m:
        step = note_m.group(1).upper()
        alter_s = note_m.group(2) or ""
        oct_s = note_m.group(3)
        suffix = note_m.group(4) or ""
        alter = 0.0
        if alter_s == "bb":
            alter = -2.0
        elif alter_s == "b":
            alter = -1.0
        elif alter_s == "#":
            alter = 1.0
        oct_delta = 0
        if suffix in ("-", "+"):
            oct_delta = -1 if suffix == "-" else 1
        elif suffix:
            oct_delta = int(suffix)
        if oct_s is not None:
            pitch = Pitch(step=step, octave=int(oct_s) + oct_delta, alter=alter)
        else:
            # a–g zonder cijfer: do-octaaf [schrijf-do, +12) — ``c`` bij F4 = C5.
            pitch = pitch_in_do_octave(
                resolver._do, step, alter, oct_delta=oct_delta
            )
        resolver.set_absolute_pitch(pitch)
        return pitch

    if deg_m:
        prefix_acc = deg_m.group(1) or ""
        name = deg_m.group(2).lower()
        # Branch A: oct then optional acc  |  Branch B: acc then optional oct
        oct_a, acc_a = deg_m.group(3), deg_m.group(4)
        acc_b, oct_b = deg_m.group(5), deg_m.group(6)
        if acc_b is not None or (oct_b is not None and oct_a is None and acc_a is None):
            oct_off = oct_b or ""
            trail_acc = acc_b or ""
        else:
            oct_off = oct_a or ""
            trail_acc = acc_a or ""
        chrom = prefix_acc or trail_acc
        if name == "so":
            name = "sol"
        if name == "si":
            name = "ti"
        idx = _DEGREE_INDEX[name]
        # resolver._do is already schrijf-do (@do + @oct); suffix is extra only
        shift = 0
        if oct_off in ("-", "+"):
            shift = -1 if oct_off == "-" else 1
        elif oct_off:
            shift = int(oct_off)
        if chrom == "#":
            chrom_alter = 1.0
        elif chrom == "b":
            chrom_alter = -1.0
        else:
            chrom_alter = 0.0
        base = degree_to_pitch(resolver._do, idx + 7 * shift, resolver._intervals)
        pitch = (
            Pitch(step=base.step, octave=base.octave, alter=base.alter + chrom_alter)
            if chrom_alter
            else base
        )
        resolver._degree = idx + 7 * shift
        resolver._last_sounding = pitch
        return pitch

    if _EHM_RE.fullmatch(tok):
        return resolver.resolve_ehm(tok)

    try:
        pitch = parse_pitch_string(tok[0].upper() + tok[1:] if tok[0].islower() else tok)
        resolver.set_absolute_pitch(pitch)
        return pitch
    except ValueError as exc:
        where = f"{marker}: " if marker else ""
        raise MvsaExportError(
            f"{where}onbekende hoogte-token {tok!r}",
            line=line,
        ) from exc


def _emit_staff_text_directions(
    out: list[str],
    texts: list[str],
    *,
    default_x: bool = False,
    system_start: bool = False,
    cue_font: str | None = None,
    cue_font_size: str | None = None,
) -> None:
    """Staff-tekst boven de balk; newlines in ``words`` voor wrap bij ``...``.

    ``default_x=True``: ``default-x`` vanaf maatbegin (tenths) richting eerste noot —
    geen ``relative-x`` (die hing cues links naast de sleutel); font zoals
    MuseScore-partituur (Source Sans 3 / 12).
    """
    for text in texts:
        out.append('<direction placement="above">')
        out.append("<direction-type>")
        # Escape per regel; behoud echte newlines. Spaties → NBSP (S19):
        # MuseScore trimt of comprimeert anders gewone spaties.
        escaped = escape(cue_text_for_score(text))
        if default_x:
            # Tenths vanaf maatbegin / systeembegin: voorbij sleutel of maatstreep.
            dx = "110" if system_start else "28"
            face = cue_font or "Source Sans 3"
            size = cue_font_size or "12"
            out.append(
                f'<words font-family="{escape(face)}" font-size="{escape(size)}" '
                f'justify="left" default-x="{dx}" default-y="50">{escaped}</words>'
            )
        else:
            out.append(
                f'<words justify="left" default-x="0">{escaped}</words>'
            )
        out.append("</direction-type>")
        out.append("</direction>")


# Zelfde default als eenstemmige VSA (``tempo="130"`` / ``muziek.tempo``).
DEFAULT_TEMPO_BPM = 130


def _parse_tempo_bpm(meta: dict[str, str | None] | None) -> int:
    """BPM uit document-meta ``tempo`` (``@tempo``); default ``DEFAULT_TEMPO_BPM``."""
    raw = ((meta or {}).get("tempo") or "").strip()
    if not raw:
        return DEFAULT_TEMPO_BPM
    try:
        bpm = int(raw)
    except ValueError:
        return DEFAULT_TEMPO_BPM
    if bpm < 1 or bpm > 999:
        return DEFAULT_TEMPO_BPM
    return bpm


def _emit_tempo_direction(
    out: list[str],
    bpm: int,
    label: str | None = None,
    *,
    sound_only: bool = False,
) -> None:
    """Playback-``sound tempo`` (kwart = BPM); metronoom onzichtbaar op blad/PDF.

    ``print-object="no"`` houdt de metronoom weg uit MuseScore-partituur en
    PDF; afspelen (audio/Coria) gebruikt nog steeds ``sound tempo``.
    Optioneel tempo-woord (``@tempo 72 "Andante"``) is wél zichtbaar.

    ``sound_only=True`` (from-ir): geen metronoom-element, alleen
    ``<sound tempo>``.
    """
    if label:
        out.append('<direction placement="above">')
        out.append("<direction-type>")
        out.append(f"<words>{escape(label)}</words>")
        out.append("</direction-type>")
        out.append("</direction>")
    if sound_only:
        out.append(f'<sound tempo="{bpm}"/>')
        return
    out.append('<direction placement="above" print-object="no">')
    out.append("<direction-type>")
    out.append('<metronome parentheses="no">')
    out.append("<beat-unit>quarter</beat-unit>")
    out.append(f"<per-minute>{bpm}</per-minute>")
    out.append("</metronome>")
    out.append("</direction-type>")
    out.append(f'<sound tempo="{bpm}"/>')
    out.append("</direction>")


def _pauze_na_maten(
    bar_styles: list[str],
    measure_staff_texts: list[list[str]],
    n: int,
) -> set[int]:
    """Maten waarna een pauze hoort: na ``||`` / ``:||`` en vóór mid-flow ``@tekst``.

    Eén regel voor het afspeelbestand (``[PAUZE]``-maat) én de partituurversie
    (maatmarkering ``pauze``): de speler en de mp3 bouwen de wachttijd zelf in.
    """
    insert_after: set[int] = {
        i for i in range(n - 1) if _is_section_end_bar(bar_styles[i])
    }
    # Mid-flow @tekst: pauze vóór die koormaat (= na i-1), tenzij een dubbele
    # maatstreep die pauze al triggert.
    for i in range(1, n):
        if not measure_staff_texts[i]:
            continue
        if _is_section_end_bar(bar_styles[i - 1]):
            continue
        insert_after.add(i - 1)
    return insert_after


def _insert_playback_pauze_measures(
    voice_measures: dict[str, list[list[NoteEvent]]],
    bar_styles: list[str],
    measure_staff_texts: list[list[str]],
    measure_left_styles: list[str | None] | None = None,
    measure_tempos: list[int | None] | None = None,
    measure_tempo_labels: list[str | None] | None = None,
) -> list[bool]:
    """``[PAUZE]``-maten voor Coria: na dubbele maatstreep én vóór mid-flow ``@tekst``.

    - Na ``||`` / ``:||`` (``light-light`` / ``repeat-end-section``).
    - Vóór een koormaat met ``@tekst`` als die niet de eerste maat is en de
      vorige maat nog geen ``||`` had (geen dubbele pauze).
    Cue-teksten van de volgende koormaat verhuizen naar de pauzemaat.
    Tempo-wissels blijven op de koormaat (pauzemaat krijgt ``None``).
    """
    n = max(
        len(bar_styles),
        len(measure_staff_texts),
        max((len(ms) for ms in voice_measures.values()), default=0),
    )
    while len(bar_styles) < n:
        bar_styles.append("regular")
    while len(measure_staff_texts) < n:
        measure_staff_texts.append([])
    if measure_left_styles is not None:
        while len(measure_left_styles) < n:
            measure_left_styles.append(None)
    if measure_tempos is not None:
        while len(measure_tempos) < n:
            measure_tempos.append(None)
    if measure_tempo_labels is not None:
        while len(measure_tempo_labels) < n:
            measure_tempo_labels.append(None)
    for measures in voice_measures.values():
        while len(measures) < n:
            measures.append([])

    insert_after = _pauze_na_maten(bar_styles, measure_staff_texts, n)
    pauze = [False] * n
    for i in sorted(insert_after, reverse=True):
        # Cue van de volgende koormaat → op de pauzemaat.
        cues = list(measure_staff_texts[i + 1])
        measure_staff_texts[i + 1] = []
        for measures in voice_measures.values():
            measures.insert(i + 1, [])
        bar_styles.insert(i + 1, "light-light")
        measure_staff_texts.insert(i + 1, cues)
        if measure_left_styles is not None:
            measure_left_styles.insert(i + 1, None)
        if measure_tempos is not None:
            measure_tempos.insert(i + 1, None)
        if measure_tempo_labels is not None:
            measure_tempo_labels.insert(i + 1, None)
        pauze.insert(i + 1, True)
    return pauze


def _emit_cue_gap_rest(out: list[str], *, voice: int | None = None) -> None:
    """Onzichtbare minimale rust voor een cue-spacermaat."""
    voice_xml = f"<voice>{voice}</voice>" if voice is not None else ""
    out.append(
        f'<note print-object="no"><rest/>'
        f"<duration>{CUE_GAP_DURATION_DIVS * _DIV_SCALE}</duration>"
        f"{voice_xml}<type>{CUE_GAP_NOTE_TYPE}</type></note>"
    )


def _emit_pauze_rest(out: list[str], *, with_lyric: bool) -> None:
    """Whole-rest + optioneel ``[PAUZE]``-lyric (Coria-playback)."""
    lyric_xml = ""
    if with_lyric:
        lyric_xml = (
            f'<lyric number="1"><syllabic>single</syllabic>'
            f"<text>{PAUSE_LYRIC}</text></lyric>"
        )
    out.append(
        f"<note><rest/><duration>{PAUSE_DURATION_DIVS * _DIV_SCALE}</duration>"
        f"<type>whole</type>{lyric_xml}</note>"
    )


def _emit_identification(out: list[str], meta: dict[str, str | None] | None) -> None:
    """MusicXML ``<identification>``: creators, rights, source, toon."""
    if not meta:
        return
    creators: list[tuple[str, str]] = []
    for key, mxml_type in (
        ("composer", "composer"),
        ("tekstdichter", "lyricist"),
        ("arrangeur", "arranger"),
        ("vertaler", "translator"),
    ):
        value = (meta.get(key) or "").strip()
        if value:
            creators.append((mxml_type, value))
    rights = (meta.get("copyright") or "").strip()
    bib = (meta.get("bibliotheek_id") or "").strip()
    if bib:
        rights = (
            f"{rights}\nBibliotheek-id: {bib}".strip()
            if rights
            else f"Bibliotheek-id: {bib}"
        )
    source = (meta.get("bron") or "").strip()
    toon = (meta.get("toon") or "").strip()
    if not creators and not rights and not source and not toon:
        return
    out.append("<identification>")
    for mxml_type, value in creators:
        out.append(f'<creator type="{mxml_type}">{escape(value)}</creator>')
    if rights:
        out.append(f"<rights>{escape(rights)}</rights>")
    if source:
        out.append(f"<source>{escape(source)}</source>")
    if toon:
        out.append("<miscellaneous>")
        out.append(
            f'<miscellaneous-field name="tone">{escape(toon)}</miscellaneous-field>'
        )
        out.append("</miscellaneous>")
    out.append("</identification>")


def _emit_work_and_movement(
    out: list[str], title: str, meta: dict[str, str | None] | None
) -> None:
    out.append(f"<work><work-title>{escape(title)}</work-title></work>")
    ondertitel = ((meta or {}).get("ondertitel") or "").strip()
    if ondertitel:
        out.append(f"<movement-title>{escape(ondertitel)}</movement-title>")


def _emit_playback_piano_midi(
    out: list[str],
    part_id: str,
    channel: int,
    *,
    volume: str = _PLAYBACK_MIDI_VOLUME,
) -> None:
    """Canonieke piano-MIDI voor één Coria/playback-part (checklist M8)."""
    instrument_id = f"{part_id}-I1"
    out.append(f'<score-instrument id="{instrument_id}">')
    out.append("<instrument-name></instrument-name>")
    out.append(f"<instrument-sound>{_PLAYBACK_MIDI_SOUND}</instrument-sound>")
    out.append("</score-instrument>")
    out.append(f'<midi-device id="{instrument_id}" port="1"/>')
    out.append(f'<midi-instrument id="{instrument_id}">')
    out.append(f"<midi-channel>{channel}</midi-channel>")
    out.append(f"<midi-program>{_PLAYBACK_MIDI_PROGRAM}</midi-program>")
    out.append(f"<volume>{volume}</volume>")
    out.append(f"<pan>{_PLAYBACK_MIDI_PAN}</pan>")
    out.append("</midi-instrument>")


def _emit_score_playback(
    voice_measures: dict[str, list[list[NoteEvent]]],
    *,
    title: str,
    context: StickyContext,
    bar_styles: list[str] | None = None,
    measure_left_styles: list[str | None] | None = None,
    measure_staff_texts: list[list[str]] | None = None,
    measure_new_system: list[bool] | None = None,
    measure_cue_gap: list[bool] | None = None,
    measure_pauze: list[bool] | None = None,
    measure_repeat_times: list[int | None] | None = None,
    measure_tempos: list[int | None] | None = None,
    measure_tempo_labels: list[str | None] | None = None,
    meta: dict[str, str | None] | None = None,
    parts: list[dict] | None = None,
    extra_parts: list[dict] | None = None,
) -> str:
    do_p = parse_pitch_string(context.do)
    fifths = key_fifths(do_p, context.mode)
    n_measures = max((len(ms) for ms in voice_measures.values()), default=0)
    styles = list(bar_styles or [])
    left_styles = list(measure_left_styles or [])
    staff_texts = list(measure_staff_texts or [])
    new_systems = list(measure_new_system or [])
    cue_gaps = list(measure_cue_gap or [])
    pauzes = list(measure_pauze or [])
    tempos = list(measure_tempos or [])
    tempo_labels = list(measure_tempo_labels or [])
    rep_times = list(measure_repeat_times or [])
    while len(left_styles) < n_measures:
        left_styles.append(None)
    while len(staff_texts) < n_measures:
        staff_texts.append([])
    while len(new_systems) < n_measures:
        new_systems.append(False)
    while len(cue_gaps) < n_measures:
        cue_gaps.append(False)
    while len(pauzes) < n_measures:
        pauzes.append(False)
    while len(tempos) < n_measures:
        tempos.append(None)
    while len(tempo_labels) < n_measures:
        tempo_labels.append(None)

    emit_parts: list[dict] = list(parts) if parts is not None else list(PARTS)
    if extra_parts:
        emit_parts = emit_parts + list(extra_parts)
    if tempos and tempos[0] is None:
        tempos[0] = _parse_tempo_bpm(meta)

    out: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 3.1 Partwise//EN"',
        '  "http://www.musicxml.org/dtds/partwise.dtd">',
        '<score-partwise version="3.1">',
    ]
    _emit_work_and_movement(out, title, meta)
    _emit_identification(out, meta)
    out.append("<part-list>")
    for channel, part in enumerate(emit_parts, start=1):
        out.append(f'<score-part id="{part["id"]}">')
        out.append(f"<part-name>{part['name']}</part-name>")
        out.append(f"<part-abbreviation>{part['abbr']}</part-abbreviation>")
        vol = (
            _TRANSLIT_VOLUME
            if re.search(r"h\d+$", str(part.get("voice", "")))
            else _PLAYBACK_MIDI_VOLUME
        )
        _emit_playback_piano_midi(out, part["id"], channel, volume=vol)
        out.append("</score-part>")
    out.append("</part-list>")

    for part_idx, part in enumerate(emit_parts):
        voice = part["voice"]
        measures = list(voice_measures.get(voice, []))
        while len(measures) < n_measures:
            measures.append([])
        out.append(f'<part id="{part["id"]}">')
        for mi in range(n_measures):
            events = measures[mi]
            out.append(f'<measure number="{mi + 1}">')
            if mi == 0:
                clef_sign, clef_line = part["clef"]
                out.append("<attributes>")
                out.append(f"<divisions>{4 * _DIV_SCALE}</divisions>")
                out.append(f"<key><fifths>{fifths}</fifths></key>")
                out.append("<time><senza-misura/></time>")
                out.append(
                    f"<clef><sign>{clef_sign}</sign><line>{clef_line}</line></clef>"
                )
                out.append("</attributes>")
            # Tempo alleen op de bovenste part (wijzigt afspeelsnelheid).
            if part_idx == 0 and tempos[mi] is not None:
                _emit_tempo_direction(out, tempos[mi], tempo_labels[mi])
            # Staff-tekst alleen op de bovenste balk (Soprano).
            if part["voice"] == "S":
                if new_systems[mi]:
                    out.append('<print new-system="yes"/>')
                if staff_texts[mi]:
                    _emit_staff_text_directions(out, staff_texts[mi])
            if pauzes[mi]:
                # Lyric op alle parts (Coria toont het niet onder rust; wel voor
                # toekomstige eigen player / inspectie).
                _emit_pauze_rest(out, with_lyric=True)
            elif cue_gaps[mi]:
                _emit_cue_gap_rest(out)
            elif not events:
                out.append(
                    f"<note><rest/><duration>{16 * _DIV_SCALE}</duration>"
                    "<type>whole</type></note>"
                )
            else:
                measure_alters: dict[str, int] = {}
                for ev in events:
                    _emit_note(out, ev, fifths=fifths, measure_alters=measure_alters)
            _emit_measure_barlines(
                out,
                mi,
                n_measures,
                styles,
                left_style=left_styles[mi],
                pauzes=pauzes,
                repeat_times=rep_times[mi] if mi < len(rep_times) else None,
            )
            out.append("</measure>")
        out.append("</part>")
    out.append("</score-partwise>")
    return "\n".join(out)


def _emit_score_partituur(
    voice_measures: dict[str, list[list[NoteEvent]]],
    *,
    title: str,
    context: StickyContext,
    bar_styles: list[str] | None = None,
    measure_left_styles: list[str | None] | None = None,
    measure_staff_texts: list[list[str]] | None = None,
    measure_new_system: list[bool] | None = None,
    measure_cue_gap: list[bool] | None = None,
    measure_widths: list[int | None] | None = None,
    measure_ending_start: list[str | None] | None = None,
    measure_ending_stop: list[str | None] | None = None,
    measure_repeat_times: list[int | None] | None = None,
    measure_nav_marks: list[list[str]] | None = None,
    measure_tempos: list[int | None] | None = None,
    measure_tempo_labels: list[str | None] | None = None,
    meta: dict[str, str | None] | None = None,
    staff_text_default_x: bool = False,
    tempo_sound_only: bool = False,
    cue_font: str | None = None,
    cue_font_size: str | None = None,
) -> str:
    """Twee balken SA/TB: voice 1 (S/T) stok omhoog, voice 2 (A/B) stok omlaag.

    ``staff_text_default_x`` / ``tempo_sound_only``: Score-IR → from-ir (geen
    metronoom-glyph; cues met ``default-x`` richting eerste noot).
    """
    do_p = parse_pitch_string(context.do)
    fifths = key_fifths(do_p, context.mode)
    n_measures = max((len(ms) for ms in voice_measures.values()), default=0)
    styles = list(bar_styles or [])
    left_styles = list(measure_left_styles or [])
    staff_texts = list(measure_staff_texts or [])
    new_systems = list(measure_new_system or [])
    cue_gaps = list(measure_cue_gap or [])
    widths = list(measure_widths or [])
    end_starts = list(measure_ending_start or [])
    end_stops = list(measure_ending_stop or [])
    rep_times = list(measure_repeat_times or [])
    navs = list(measure_nav_marks or [])
    tempos = list(measure_tempos or [])
    tempo_labels = list(measure_tempo_labels or [])
    while len(left_styles) < n_measures:
        left_styles.append(None)
    while len(staff_texts) < n_measures:
        staff_texts.append([])
    while len(new_systems) < n_measures:
        new_systems.append(False)
    while len(cue_gaps) < n_measures:
        cue_gaps.append(False)
    while len(widths) < n_measures:
        widths.append(None)
    while len(end_starts) < n_measures:
        end_starts.append(None)
    while len(end_stops) < n_measures:
        end_stops.append(None)
    while len(rep_times) < n_measures:
        rep_times.append(None)
    while len(navs) < n_measures:
        navs.append([])
    while len(tempos) < n_measures:
        tempos.append(None)
    while len(tempo_labels) < n_measures:
        tempo_labels.append(None)
    if tempos and tempos[0] is None:
        tempos[0] = _parse_tempo_bpm(meta)

    out: list[str] = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 3.1 Partwise//EN"',
        '  "http://www.musicxml.org/dtds/partwise.dtd">',
        '<score-partwise version="3.1">',
    ]
    _emit_work_and_movement(out, title, meta)
    _emit_identification(out, meta)
    out.append("<part-list>")
    out.append(
        '<part-group type="start" number="1">'
        "<group-symbol>bracket</group-symbol></part-group>"
    )
    for part in PARTITUUR_PARTS:
        out.append(f'<score-part id="{part["id"]}">')
        out.append("<part-name></part-name>")
        out.append("<part-abbreviation></part-abbreviation>")
        out.append("</score-part>")
    out.append('<part-group type="stop" number="1"/>')
    out.append("</part-list>")

    for part in PARTITUUR_PARTS:
        upper_ms = list(voice_measures.get(part["upper"], []))
        lower_ms = list(voice_measures.get(part["lower"], []))
        while len(upper_ms) < n_measures:
            upper_ms.append([])
        while len(lower_ms) < n_measures:
            lower_ms.append([])
        with_lyrics = part["upper"] == "S"
        top_staff = part["upper"] == "S"
        out.append(f'<part id="{part["id"]}">')
        for mi in range(n_measures):
            upper = upper_ms[mi]
            lower = lower_ms[mi]
            wattr = f' width="{widths[mi]}"' if widths[mi] else ""
            out.append(f'<measure number="{mi + 1}"{wattr}>')
            if mi == 0:
                clef_sign, clef_line = part["clef"]
                out.append("<attributes>")
                out.append(f"<divisions>{4 * _DIV_SCALE}</divisions>")
                out.append(f"<key><fifths>{fifths}</fifths></key>")
                out.append("<time><senza-misura/></time>")
                out.append(
                    f"<clef><sign>{clef_sign}</sign><line>{clef_line}</line></clef>"
                )
                out.append("</attributes>")
            if top_staff and tempos[mi] is not None:
                _emit_tempo_direction(
                    out,
                    tempos[mi],
                    tempo_labels[mi],
                    sound_only=tempo_sound_only,
                )
            nav_start: list[str] = []
            nav_end: list[str] = []
            if top_staff and navs[mi]:
                nav_start, nav_end = _split_nav_marks(navs[mi])
            if top_staff:
                if new_systems[mi]:
                    out.append('<print new-system="yes"/>')
                if nav_start:
                    _emit_nav_marks(out, nav_start)
                if staff_texts[mi]:
                    system_start = mi == 0 or bool(new_systems[mi])
                    _emit_staff_text_directions(
                        out,
                        staff_texts[mi],
                        default_x=staff_text_default_x,
                        system_start=system_start,
                        cue_font=cue_font,
                        cue_font_size=cue_font_size,
                    )
            if cue_gaps[mi]:
                _emit_cue_gap_rest(out, voice=1)
            elif not upper and not lower:
                out.append(
                    f"<note><rest/><duration>{16 * _DIV_SCALE}</duration>"
                    "<type>whole</type><voice>1</voice></note>"
                )
            else:
                _emit_staff_voices(
                    out,
                    upper,
                    lower,
                    fifths=fifths,
                    with_lyrics=with_lyrics,
                    measure_alters={},
                )
            if top_staff and nav_end:
                _emit_nav_marks(out, nav_end)
            # Volta-<ending> alleen op SA (bovenste balk); anders tekent MuseScore
            # een tweede set haken boven TB, onder de lyrics tussen de balken.
            _emit_measure_barlines(
                out,
                mi,
                n_measures,
                styles,
                left_style=left_styles[mi],
                ending_start=end_starts[mi] if top_staff else None,
                ending_stop=end_stops[mi] if top_staff else None,
                repeat_times=rep_times[mi],
            )
            out.append("</measure>")
        out.append("</part>")
    out.append("</score-partwise>")
    return _finish_divisions("\n".join(out))


def _emit_staff_voices(
    out: list[str],
    upper: list[NoteEvent],
    lower: list[NoteEvent],
    *,
    fifths: int,
    with_lyrics: bool,
    measure_alters: dict[str, int] | None = None,
) -> None:
    """Voice 1 (stok omhoog) → backup → voice 2 (stok omlaag)."""
    alters = measure_alters if measure_alters is not None else {}
    for ev in upper:
        _emit_single_note(
            out,
            ev,
            fifths=fifths,
            chord=False,
            with_lyrics=with_lyrics,
            voice=1,
            stem="up",
            measure_alters=alters,
        )
    total_u = sum(_divs_scaled(ev) for ev in upper)
    if upper and lower:
        out.append(f"<backup><duration>{total_u}</duration></backup>")
    elif not upper and lower:
        # Alleen lower: write as voice 2 without backup.
        pass
    for ev in lower:
        _emit_single_note(
            out,
            ev,
            fifths=fifths,
            chord=False,
            with_lyrics=False,
            voice=2,
            stem="down",
            measure_alters=alters,
        )


def _emit_note(
    out: list[str],
    ev: NoteEvent,
    *,
    fifths: int,
    measure_alters: dict[str, int] | None = None,
) -> None:
    _emit_single_note(
        out,
        ev,
        fifths=fifths,
        chord=False,
        with_lyrics=True,
        voice=1,
        stem="up",
        measure_alters=measure_alters if measure_alters is not None else {},
    )


def _emit_chord(
    out: list[str],
    primary: NoteEvent,
    secondary: NoteEvent | None,
    *,
    fifths: int,
    with_lyrics: bool,
) -> None:
    """Legacy chord emit — prefer ``_emit_staff_voices`` for partituur."""
    _emit_staff_voices(
        out,
        [primary],
        [secondary] if secondary is not None else [],
        fifths=fifths,
        with_lyrics=with_lyrics,
        measure_alters={},
    )


def _emit_single_note(
    out: list[str],
    ev: NoteEvent,
    *,
    fifths: int,
    chord: bool,
    with_lyrics: bool,
    voice: int = 1,
    stem: str = "up",
    measure_alters: dict[str, int] | None = None,
) -> None:
    p = ev.pitch
    d = ev.duration
    is_rest = p is None
    alt = ""
    accidental = ""
    if not is_rest:
        assert p is not None
        alt = f"<alter>{int(p.alter)}</alter>" if p.alter else ""
        # Maat-lokaal: alleen zichtbaar voorteken bij wissel t.o.v. key/eerdere
        # alter (zelfde regels als musicxml_renderer._visible_accidental).
        alters = measure_alters if measure_alters is not None else {}
        name = _visible_accidental(p.step, p.alter, fifths, alters)
        if name is not None:
            accidental = f"<accidental>{name}</accidental>"
    dots = "".join("<dot/>" for _ in range(d.dots))
    lyric_xml = ""
    if with_lyrics:
        for ly in ev.lyrics:
            extend_xml = "<extend/>" if ly.extend else ""
            lyric_xml += (
                f'<lyric number="{ly.number}">'
                f"<syllabic>{escape(ly.syllabic)}</syllabic>"
                f"<text>{escape(display_lyric_text(ly.text))}</text>{extend_xml}</lyric>"
            )
    if not chord and ev.direction_words:
        out.append('<direction placement="above">')
        out.append("<direction-type>")
        out.append(f"<words>{escape(ev.direction_words)}</words>")
        out.append("</direction-type>")
        out.append("</direction>")
    if not chord and ev.dynamics:
        from .mvsa_marks import DYNAMICS_RAWS

        dyn = ev.dynamics if ev.dynamics in DYNAMICS_RAWS else None
        if dyn:
            # MusicXML: direction vóór de noot; elementnaam = p/pp/mf/…
            out.append('<direction placement="below">')
            out.append("<direction-type>")
            out.append(f"<dynamics><{dyn}/></dynamics>")
            out.append("</direction-type>")
            out.append("</direction>")
    if not chord and ev.wedge_start:
        out.append('<direction placement="below">')
        out.append("<direction-type>")
        out.append(f'<wedge type="{escape(ev.wedge_start)}" number="1"/>')
        out.append("</direction-type>")
        out.append("</direction>")
    out.append("<note>")
    if chord:
        out.append("<chord/>")
    if is_rest:
        out.append("<rest/>")
    else:
        assert p is not None
        out.append(
            f"<pitch><step>{p.step}</step>{alt}<octave>{p.octave}</octave></pitch>"
        )
    out.append(f"<duration>{_divs_scaled(ev)}</duration>")
    if ev.tie_start:
        out.append('<tie type="start"/>')
    if ev.tie_stop:
        out.append('<tie type="stop"/>')
    out.append(f"<voice>{voice}</voice>")
    out.append(f"<type>{d.note_type}</type>{dots}{accidental}")
    if ev.tuplet:
        out.append(
            f"<time-modification><actual-notes>{ev.tuplet}</actual-notes>"
            f"<normal-notes>{tuplet_normal(ev.tuplet)}</normal-notes>"
            "</time-modification>"
        )
    if is_rest:
        pass  # rust: geen stem/notehead
    elif ev.spacer:
        # S8 spacer: lyrics zichtbaar. MuseScore-PDF: geen print-object=no op
        # hele <note> (verbergt lyrics); MSCZ zet visible=0+play=0.
        # from-ir: ``notehead none`` is de spacer-marker (de eigen muziekrenderer
        # tekent daar alleen tekst).
        out.append("<stem>none</stem>")
        out.append("<notehead>none</notehead>")
    elif ev.breve_head:
        # S8 ||O||: stokloos + breve-kop; metrisch = ``type`` van rand (geen
        # ``type=breve`` — MuseScore rekt maat).
        out.append("<stem>none</stem>")
        out.append("<notehead>breve</notehead>")
    elif ev.stemless:
        out.append("<stem>none</stem>")
    else:
        out.append(f"<stem>{stem}</stem>")
    if lyric_xml:
        out.append(lyric_xml)
    needs_notations = not chord and (
        ev.slur_start
        or ev.slur_stop
        or ev.tie_start
        or ev.tie_stop
        or ev.caesura
        or ev.breath
        or ev.fermata
        or ev.tuplet_start
        or ev.tuplet_stop
    )
    if needs_notations:
        out.append("<notations>")
        if ev.tuplet_start:
            out.append('<tuplet type="start" bracket="yes" show-number="actual"/>')
        if ev.tuplet_stop:
            out.append('<tuplet type="stop"/>')
        if ev.slur_start:
            placement = "above" if stem == "up" else "below"
            out.append(
                f'<slur type="start" number="{voice}" placement="{placement}"/>'
            )
        if ev.slur_stop:
            out.append(f'<slur type="stop" number="{voice}"/>')
        if ev.tie_start:
            out.append('<tied type="start"/>')
        if ev.tie_stop:
            out.append('<tied type="stop"/>')
        arts: list[str] = []
        if ev.caesura:
            # Optionele ELM-duur als attribuut voor Coria-rust-transform
            # (MuseScore negeert onbekende attrs op <caesura/>).
            if ev.caesura_elm:
                arts.append(f'<caesura elm="{escape(ev.caesura_elm)}"/>')
            else:
                arts.append("<caesura/>")
        if ev.breath:
            arts.append("<breath-mark/>")
        if arts:
            out.append("<articulations>" + "".join(arts) + "</articulations>")
        if ev.fermata:
            out.append('<fermata type="upright"/>')
        out.append("</notations>")
    out.append("</note>")
    if not chord and ev.wedge_stop:
        out.append('<direction placement="below">')
        out.append("<direction-type>")
        out.append('<wedge type="stop" number="1"/>')
        out.append("</direction-type>")
        out.append("</direction>")
