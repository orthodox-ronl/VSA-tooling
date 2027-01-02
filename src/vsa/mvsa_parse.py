"""Structured mvsa parse with sticky directives (draft-v0).

Used by validate (sync) and MusicXML export. No blokhergebruik.
"""

from __future__ import annotations

import re
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any

from .mvsa_marks import Mark, lookup_mark, mark_from_raw, read_bracket_token
from .mvsa_barlines import split_repeat_count
from .mvsa_validate import (
    ALLOWED_DIRECTIVES,
    ALLOWED_MODES,
    ALLOWED_TALEN,
    ALLOWED_TAAL_ARGS,
    is_lyrics_lang_code,
    BLOK_ID_RE,
    DIRECTIVE_NAME_RE,
    DO_RE,
    HTML_COMMENT_RE,
    OCT_ASSIGN_RE,
    SECTIE_ID_RE,
    STICKY_DIRECTIVES,
    STRING_META_DIRECTIVES,
    _OWN_ARGUMENT_DIRECTIVES,
    directive_argument,
    quoted_argument,
    SYSTEM_BREAK_DIRECTIVES,
    TAAL_ASSIGN_RE,
    MvsaDiagnostic,
    _BarSplit,
    _ELMS,
    _split_bars,
    _validate_directive_value,
    is_lyrics_stem,
    is_noop_separator_directive,
    looks_like_taal_assignments,
    normalize_directive_name,
    normalize_lyric_taal_key,
    parse_regelidentifier,
    parse_tekst_argument,
    parse_tempo_argument,
    resolve_stem_map_key,
    split_directive_assignments,
    stem_id_base,
)

DEGREE_NAMES = {
    "do": 0,
    "re": 1,
    "mi": 2,
    "fa": 3,
    "so": 4,
    "sol": 4,
    "la": 5,
    "si": 6,
    "ti": 6,
}

# Hoogte-tokens op stemregels (gedeeld door validate + MusicXML-export).
HEIGHT_DEGREE_RE = re.compile(
    r"^(#|b)?(do|re|mi|fa|sol|so|la|si|ti)"
    r"(?:([+-]\d*)(#|b)?|(#|b)([+-]\d*)?)?$",
    re.IGNORECASE,
)
HEIGHT_NOTE_RE = re.compile(
    r"^([a-gA-G])(bb|b|#)?(\d+)?([+-]\d*)?$",
)
HEIGHT_EHM_RE = re.compile(
    # Unidirectioneel: 1-5 gestapelde / of \, of één teken met een getal
    # (/7), of stay -/~. Geen mix zoals \/, /\ of //3 — dat is geen EHM.
    r"^[+#b♯♭]*(?:/{1,5}|\\{1,5}|[/\\][1-9]\d*|[-~])$"
)
# ELM-duur op L; op stem alleen '-' / '~' (aanhouden), nooit '_' / '.' / …
_STEM_DURATION_ELMS = frozenset(e for e in _ELMS if e not in ("-", "~"))


def _is_syllable_char(c: str) -> bool:
    return c.isalpha() or c in "ëïöüáéíóúýčšžňĚĎŤ#№"


def _attach_lyric_punct(s: str, i: int, syll: str) -> tuple[str, int]:
    """Hang leesteken aan de lettergreep; ``\\.`` = letterlijke punt (geen ELM).

    Een kale ``.`` is ELM (duur). Zinspunten schrijf je als ``woord_\\.`` of
    ``woord\\.`` zodat de noot niet gestippeld/verkort wordt.
    """
    n = len(s)
    while i < n:
        if s[i] in ",;:!?":
            syll += s[i]
            i += 1
            continue
        if s[i] == "\\" and i + 1 < n and s[i + 1] == ".":
            syll += "."
            i += 2
            continue
        break
    return syll, i


def escape_lyric_periods_for_mvsa(text: str) -> str:
    """Zinspunten in lettergreeptekst als ``\\.`` schrijven (na ELM of kaal)."""
    return text.replace(".", "\\.")


# ``@melodie``-waarde: één stem-id (zelfde tekens als op de stemregels).
MELODIE_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]*")


@dataclass
class StickyContext:
    do: str = "F4"
    mode: str = "major"
    oct: dict[str, int] = field(default_factory=dict)  # stem_id -> shift
    start: str | None = None  # raw @start rest
    # Passage-richting voor hulptekst: ``nl`` | ``ksl`` | None (auto).
    taal: str | None = None
    # Per lyrics-id → label (Coria) en/of richting ``nl``/``ksl``.
    taal_lyrics: dict[str, str] = field(default_factory=dict)

    def oct_for(self, marker: str) -> int:
        key = resolve_stem_map_key(self.oct, marker)
        return self.oct[key] if key is not None else 0

    def taal_for(self, marker: str) -> str | None:
        """Label/richting voor lyrics-marker; ``L``/``lyrics`` valt terug op sticky ``taal``."""
        key = normalize_lyric_taal_key(marker)
        found = resolve_stem_map_key(self.taal_lyrics, key)
        if found is not None:
            return self.taal_lyrics[found]
        if key.lower() in {"l", "lyrics"} or stem_id_base(key).lower() == "l":
            return self.taal
        return None


@dataclass
class LPosition:
    """One lengte-positie on a lyrics line."""

    recite: bool
    syllables: list[str]  # syllable texts (punct may be attached)
    elms: list[str]  # one ELM per slot; default "~" if implicit
    # For each syllable after the first: True = hyphen (same word), False = space (new word)
    links: list[bool] = field(default_factory=list)
    # Parallel to links: True = hard orthographic hyphen (bron ``=``), False = soft ``-``
    hard_links: list[bool] = field(default_factory=list)
    # True if this position continues a word started in the previous L-stuk (leading '-' / '=')
    continues_word: bool = False
    # True if that continuation was a hard ``=`` (not soft ``-``)
    continues_word_hard: bool = False
    # Uitvoeraanwijzingen (tellen niet mee voor sync); zie mvsa_marks / ontwerpdocs.
    marks_before: list[Mark] = field(default_factory=list)
    marks_after: list[Mark] = field(default_factory=list)
    # Triool ``3{…}``: aantal (3) op elke positie binnen de groep; begin/eind
    # markeren de eerste en laatste positie van de groep.
    tuplet: int | None = None
    tuplet_start: bool = False
    tuplet_end: bool = False
    # Interne bronpositie (index in de L-maat zonder ``N{``/``}``).
    src_start: int = field(default=-1, compare=False, repr=False)


# Triool-groep op de L-regel: ``3{hei~-li~-ge~}``.
TUPLET_OPEN_RE = re.compile(r"(\d+)\{")
SUPPORTED_TUPLETS = frozenset({3})
# Gewone nootwaarden (divisions @4/kwart) die als triool-eenheid mogen dienen.
_TUPLET_UNIT_DIVS = frozenset({1, 2, 4, 8, 16})


@dataclass
class TupletGroup:
    count: int  # 3 bij een triool
    start: int  # index in de L-maat zonder accolades
    end: int
    raw_start: int  # index van het getal in de ruwe L-maat


def tuplet_normal(count: int) -> int:
    """Aantal gewone noten waarin de groep past (3 → 2)."""
    normal = 1
    while normal * 2 < count:
        normal *= 2
    return normal


def split_tuplet_braces(
    measure: str,
) -> tuple[str, list[TupletGroup], list[tuple[int, str]]]:
    """Haal ``N{`` en ``}`` uit een L-maat.

    Geeft (tekst zonder accolades, groepen, fouten) terug. Fouten zijn
    ``(ruwe index, melding)``. Inhoud van ``[…]``-marks blijft ongemoeid.
    """
    out: list[str] = []
    groups: list[TupletGroup] = []
    errors: list[tuple[int, str]] = []
    open_group: tuple[int, int, int] | None = None  # (count, start, raw_start)
    i = 0
    n = len(measure)
    while i < n:
        c = measure[i]
        if c == "[":
            close = measure.find("]", i + 1)
            j = n if close < 0 else close + 1
            out.append(measure[i:j])
            i = j
            continue
        m = TUPLET_OPEN_RE.match(measure, i)
        if m is not None:
            if open_group is not None:
                errors.append((i, "triool binnen een triool kan niet"))
            else:
                open_group = (int(m.group(1)), len("".join(out)), i)
            i = m.end()
            continue
        if c == "{":
            errors.append((i, "'{' zonder getal ervoor; schrijf bijv. 3{…}"))
            i += 1
            continue
        if c == "}":
            if open_group is None:
                errors.append((i, "'}' zonder bijbehorende '3{'"))
            else:
                count, start, raw_start = open_group
                groups.append(
                    TupletGroup(
                        count=count,
                        start=start,
                        end=len("".join(out)),
                        raw_start=raw_start,
                    )
                )
                open_group = None
            i += 1
            continue
        out.append(c)
        i += 1
    if open_group is not None:
        errors.append(
            (
                open_group[2],
                "triool niet gesloten in deze maat; '}' ontbreekt "
                "(een triool blijft binnen één maat)",
            )
        )
    return "".join(out), groups, errors


def _apply_tuplet_groups(
    positions: list[LPosition], groups: list[TupletGroup]
) -> None:
    for g in groups:
        members = [p for p in positions if g.start <= p.src_start < g.end]
        for p in members:
            p.tuplet = g.count
        if members:
            members[0].tuplet_start = True
            members[-1].tuplet_end = True


def tuplet_problems(measure: str) -> list[tuple[int, str]]:
    """Fouten in de triolen van één L-maat (leeg = in orde)."""
    from .duration_model import elm_to_duration

    stripped, groups, errors = split_tuplet_braces(measure.strip())
    problems = list(errors)
    if not groups:
        return problems
    positions = parse_l_positions(measure)
    for g in groups:
        if g.count not in SUPPORTED_TUPLETS:
            problems.append(
                (
                    g.raw_start,
                    f"{g.count}{{…}} wordt (nog) niet ondersteund; alleen "
                    "3{…} (triool)",
                )
            )
            continue
        before = stripped[: g.start]
        if before.count("(") > before.count(")"):
            problems.append(
                (
                    g.raw_start,
                    "geen triool binnen een recite (…); haal de lettergrepen "
                    "uit de haakjes",
                )
            )
            continue
        members = [p for p in positions if g.start <= p.src_start < g.end]
        if not members:
            problems.append((g.raw_start, "lege triool"))
            continue
        if any(p.recite for p in members):
            problems.append(
                (g.raw_start, "geen recite (…) binnen een triool")
            )
            continue
        divs: list[int] = []
        for p in members:
            for elm in p.elms or ["~"]:
                try:
                    divs.append(elm_to_duration(elm).divisions_value)
                except ValueError:
                    divs.append(4)
        total = sum(divs)
        unit = total // g.count if total % g.count == 0 else 0
        if unit not in _TUPLET_UNIT_DIVS or any(d % unit for d in divs):
            problems.append(
                (
                    g.raw_start,
                    f"triool past niet: de duren moeten samen {g.count} "
                    "gelijke gewone delen zijn (bijv. 3{~ ~ ~} of 3{. . .})",
                )
            )
    return problems


def _is_woordstreepje(c: str) -> bool:
    """Zacht ``-`` of hard ``=`` vóór de volgende lettergreep."""
    return c in "-="


def _woordstreepje_is_hard(c: str) -> bool:
    return c == "="


@dataclass
class VoicePosition:
    """One lengte-positie on a stem line."""

    slots: list[str]  # pitch tokens per &-slot (may be "-" hold)


@dataclass
class MeasureBundle:
    """Aligned content for one measure across LSATB markers."""

    lyrics: dict[str, list[LPosition]]  # marker -> positions
    voices: dict[str, list[VoicePosition]]
    final_bar: str  # bare bar token
    # stem_id -> eindanker glued to this measure's bar (None = kale streep)
    bar_anchors: dict[str, str | None] = field(default_factory=dict)
    # Linker streep van deze maat (bv. leidende ``|:`` zonder lege voorafgaande maat)
    start_bar: str | None = None

    @property
    def repeat_times(self) -> int | None:
        """Aantal keren bij ``:|3x`` (alleen vanaf 3; 2x is de gewone herhaling)."""
        n = split_repeat_count(self.final_bar)[1]
        return n if n and n > 2 else None


@dataclass
class ParsedSystem:
    start_line: int
    markers: list[str]
    lines: dict[str, str]  # marker -> raw content
    line_nos: dict[str, int]
    # True als het systeem op ``||`` / ``:||`` eindigt (dubbele maatstreep).
    # Geen einde van adresseerbare ``@sectie``.
    ends_with_double_bar: bool
    context: StickyContext
    measures: list[MeasureBundle] = field(default_factory=list)
    line_ehms: dict[str, str | None] = field(default_factory=dict)
    identities: list[str] = field(default_factory=list)
    # Alle stemmen van het stuk (volgorde), hun sleutel, en per stem die hier
    # ontbreekt de leadregel waarmee zij meezingt (zie ``_fill_missing_voices``).
    all_voices: list[str] = field(default_factory=list)
    keys: dict[str, str] = field(default_factory=dict)
    fill: dict[str, str] = field(default_factory=dict)
    # ``@tekst``-waarden die direct vóór dit systeem stonden (volgorde behouden).
    staff_texts: list[str] = field(default_factory=list)
    # ``@nieuw-systeem`` / ``@systeembreuk`` / ``@mscz-newline`` vóór dit
    # systeem → MuseScore new-system bij MSCZ-export.
    mscz_newline: bool = False
    # ``@tempo`` direct vóór dit systeem (BPM); None = geen tempo-wissel hier.
    tempo: int | None = None
    # Optioneel tempo-woord bij ``@tempo 72 "Andante"``.
    tempo_label: str | None = None


@dataclass
class ParsedSection:
    id: str | None
    start_line: int
    systems: list[ParsedSystem] = field(default_factory=list)
    # ``blok`` | ``sectie`` | None (anonieme sectie)
    origin: str | None = None


@dataclass
class ParsedDocument:
    sections: list[ParsedSection]
    diagnostics: list[MvsaDiagnostic]
    title: str | None = None
    composer: str | None = None
    copyright: str | None = None
    bron: str | None = None
    ondertitel: str | None = None
    tekstdichter: str | None = None
    arrangeur: str | None = None
    vertaler: str | None = None
    tempo: int | None = None
    # ``@klank koor``: koorstemmen in de .mscz; None = piano.
    klank: str | None = None
    # Gereserveerd (nog niet in export).
    toon: str | None = None
    taal: str | None = None
    genre: str | None = None
    opmerkingen: str | None = None
    speelplan: list[str] | None = None
    speelplan_line: int | None = None
    # ``@melodie``: stem-id van de melodiestem; None = niet gezet (default S).
    melodie: str | None = None
    # Optionele YAML-kop (o.a. ``zoektekst``); leeg als geen geldige frontmatter.
    frontmatter: dict[str, Any] = field(default_factory=dict)


def parse_mvsa(text: str) -> ParsedDocument:
    """Parse structure + sticky context + per-measure L/voice tokens."""
    diagnostics: list[MvsaDiagnostic] = []
    if text.startswith("\ufeff"):
        text = text[1:]
    from .yaml_frontmatter import strip_yaml_frontmatter

    frontmatter, body, line_base = strip_yaml_frontmatter(text)
    cleaned = HTML_COMMENT_RE.sub(lambda m: "\n" * m.group(0).count("\n"), body)
    lines = cleaned.splitlines()

    sections: list[ParsedSection] = []
    current: ParsedSection | None = None
    # (id, line, origin) — origin is ``blok`` | ``sectie``
    pending_sectie: tuple[str, int, str] | None = None
    pending_staff_texts: list[tuple[str, int]] = []  # (text, line_no)
    pending_mscz_newline: list[tuple[int, str]] = []  # line, keyword
    pending_tempo: tuple[int, str | None, int] | None = None  # bpm, label, line
    doc_meta: dict[str, str] = {}
    speelplan: list[str] | None = None
    speelplan_line: int | None = None
    melodie: str | None = None
    melodie_line: int | None = None
    ctx = StickyContext()
    i = 0
    n = len(lines)

    while i < n:
        stripped = lines[i].strip()
        line_no = i + 1 + line_base

        if not stripped or stripped.startswith("#"):
            i += 1
            continue

        if stripped.startswith("@"):
            name, _, rest = stripped[1:].partition(" ")
            name = normalize_directive_name(name.strip())
            rest = rest.strip()
            if name not in _OWN_ARGUMENT_DIRECTIVES:
                rest = directive_argument(rest)
            if is_noop_separator_directive(name, rest):
                pass  # optionele no-op; lege regel scheidt systemen al
            elif not name or not DIRECTIVE_NAME_RE.fullmatch(name):
                diagnostics.append(
                    MvsaDiagnostic(
                        "MVSA-DIRECTIVE",
                        f"ongeldige @-keyword {name!r} "
                        f"(verwacht [A-Za-z][A-Za-z-_]* of @---)",
                        line_no,
                        severity="warning",
                    )
                )
            elif name == "sectie":
                if not rest or not SECTIE_ID_RE.match(rest):
                    diagnostics.append(
                        MvsaDiagnostic(
                            "MVSA-SECTIE-ID",
                            f"ongeldige @sectie-id {rest!r}",
                            line_no,
                        )
                    )
                else:
                    # Nieuwe @sectie: vorige adresseerbare sectie stopt hier.
                    pending_sectie = (rest, line_no, "sectie")
                    current = None
            elif name == "blok":
                if not rest or not BLOK_ID_RE.match(rest):
                    diagnostics.append(
                        MvsaDiagnostic(
                            "MVSA-BLOK-ID",
                            f"ongeldige @blok-id {rest!r} "
                            "(niet leeg; zonder , @ / \\ : * ? \" < > | #)",
                            line_no,
                        )
                    )
                else:
                    # Speelblok ≠ @sectie; || tussen blokken niet verplicht.
                    pending_sectie = (rest, line_no, "blok")
                    current = None
            elif name == "speelplan":
                from .mvsa_speelplan import parse_speelplan_argument

                ids, err = parse_speelplan_argument(rest)
                if err:
                    diagnostics.append(
                        MvsaDiagnostic(
                            "MVSA-SPEELPLAN-SYNTAX",
                            f"ongeldig @speelplan: {err}",
                            line_no,
                        )
                    )
                elif speelplan is not None:
                    diagnostics.append(
                        MvsaDiagnostic(
                            "MVSA-SPEELPLAN-MULTI",
                            "meer dan één @speelplan in dit bestand",
                            line_no,
                        )
                    )
                else:
                    speelplan = ids
                    speelplan_line = line_no
            elif name == "melodie":
                # Documentbreed: eenmaal, voor het eerste LSATB-systeem.
                fout = None
                if not MELODIE_RE.fullmatch(rest):
                    fout = f"ongeldige @melodie {rest!r} (een stem-id, bv. S of A)"
                elif melodie_line is not None:
                    fout = f"@melodie staat al op regel {melodie_line}"
                elif any(s.systems for s in sections):
                    fout = "@melodie moet vóór het eerste LSATB-systeem staan"
                if fout:
                    diagnostics.append(MvsaDiagnostic("MVSA-MELODIE", fout, line_no))
                else:
                    melodie, melodie_line = rest, line_no
            elif name in ALLOWED_DIRECTIVES:
                _validate_directive_value(name, rest, line_no, diagnostics)
                if name == "taal":
                    unquoted = directive_argument(rest)
                    if (
                        unquoted in ALLOWED_TAAL_ARGS
                        or is_lyrics_lang_code(unquoted)
                        or looks_like_taal_assignments(unquoted)
                    ):
                        rest = unquoted
                    unquoted = directive_argument(rest)
                    if (
                        unquoted in ALLOWED_TAAL_ARGS
                        or is_lyrics_lang_code(unquoted)
                        or looks_like_taal_assignments(unquoted)
                    ):
                        rest = unquoted
                    # Sticky: ``@taal nl|ksl|auto`` of ``@taal L=nl L1=ksl``.
                    # Quoted: document-meta (en sticky als de string ``nl``/``ksl`` is).
                    if (
                        rest in ALLOWED_TAAL_ARGS
                        or is_lyrics_lang_code(rest)
                        or looks_like_taal_assignments(rest)
                    ):
                        _apply_directive(ctx, name, rest)
                    else:
                        value = quoted_argument(rest)
                        if value is not None:
                            doc_meta["taal"] = value
                            if value in ALLOWED_TALEN:
                                ctx.taal = value
                                ctx.taal_lyrics["L"] = value
                elif name in STICKY_DIRECTIVES:
                    _apply_directive(ctx, name, rest)
                elif name == "tekst":
                    value = parse_tekst_argument(rest)
                    if value is not None:
                        pending_staff_texts.append((value, line_no))
                elif name in SYSTEM_BREAK_DIRECTIVES:
                    if not rest:
                        pending_mscz_newline.append((line_no, name))
                elif name == "klank":
                    doc_meta["klank"] = rest
                elif name == "tempo":
                    parsed_tempo = parse_tempo_argument(rest)
                    if parsed_tempo is not None:
                        bpm, tlabel = parsed_tempo
                        pending_tempo = (bpm, tlabel, line_no)
                        # Document-tempo = eerste @tempo (starttempo voor meta).
                        if "tempo" not in doc_meta:
                            doc_meta["tempo"] = str(bpm)
                elif name in STRING_META_DIRECTIVES:
                    value = parse_tekst_argument(rest)
                    if value is not None:
                        doc_meta[name] = value
            else:
                diagnostics.append(
                    MvsaDiagnostic(
                        "MVSA-DIRECTIVE",
                        f"onbekende @-keyword @{name} (experimenteel; "
                        f"nog niet in de specificatie)",
                        line_no,
                        severity="warning",
                    )
                )
            i += 1
            continue

        if not parse_regelidentifier(stripped):
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-LINE",
                    f"regel hoort commentaar, directive of regelidentifier te zijn: {stripped[:40]!r}",
                    line_no,
                )
            )
            i += 1
            continue

        system_lines: list[tuple[int, str, str, str | None, bool, str]] = []
        while i < n:
            s2 = lines[i].strip()
            # Lege regel = einde van dit LSATB-systeem (scheidt vscode-systemen).
            if not s2:
                break
            # #-commentaar mag tussen markers van hetzelfde systeem.
            if s2.startswith("#"):
                i += 1
                continue
            if s2.startswith("@"):
                break
            rid = parse_regelidentifier(s2)
            if not rid:
                break
            if rid.is_lyrics and rid.ehm is not None:
                diagnostics.append(
                    MvsaDiagnostic(
                        "MVSA-EHM-L",
                        f"lyrics-regelidentifier mag geen EHM bevatten: {rid.prefix!r}",
                        i + 1 + line_base,
                    )
                )
            content = s2[rid.match_end :].lstrip()
            system_lines.append(
                (
                    i + 1 + line_base,
                    rid.stem_id,
                    content,
                    rid.ehm,
                    rid.is_lyrics,
                    rid.identity,
                )
            )
            i += 1

        if not system_lines:
            i += 1
            continue

        markers = [m for _, m, _, _, _, _ in system_lines]
        identities = [ident for *_, ident in system_lines]
        if len(markers) != len(set(markers)):
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-MARKER-DUP",
                    f"dubbele stemidentifier in LSATB-systeem: {markers}",
                    system_lines[0][0],
                )
            )

        _check_stem_letters(system_lines, diagnostics)

        line_map = {m: c for _, m, c, _, _, _ in system_lines}
        line_nos = {m: ln for ln, m, _, _, _, _ in system_lines}
        line_ehms = {m: ehm for _, m, _, ehm, _, _ in system_lines}
        double_bar, _final_bars = _system_ends_with_double_bar(
            system_lines, diagnostics
        )

        system = ParsedSystem(
            start_line=system_lines[0][0],
            markers=markers,
            lines=line_map,
            line_nos=line_nos,
            ends_with_double_bar=double_bar,
            context=deepcopy(ctx),
            line_ehms=line_ehms,
            identities=identities,
            staff_texts=[t for t, _ in pending_staff_texts],
            mscz_newline=bool(pending_mscz_newline),
            tempo=pending_tempo[0] if pending_tempo is not None else None,
            tempo_label=pending_tempo[1] if pending_tempo is not None else None,
        )
        pending_staff_texts.clear()
        pending_mscz_newline.clear()
        pending_tempo = None
        system.measures = _build_measures(system, diagnostics)

        if current is None:
            if pending_sectie:
                sid, start, origin = pending_sectie
            else:
                sid, start, origin = None, system.start_line, None
            current = ParsedSection(id=sid, start_line=start, origin=origin)
            sections.append(current)
            pending_sectie = None
        elif pending_sectie is not None:
            sid, start, origin = pending_sectie
            current = ParsedSection(id=sid, start_line=start, origin=origin)
            sections.append(current)
            pending_sectie = None

        current.systems.append(system)
        # ``||`` / ``:||`` is dubbele maatstreep (Coria-pauze / blad), geen
        # einde van een adresseerbare sectie. Named ``@sectie`` / ``@blok``
        # en de impliciete sectie lopen tot de volgende ``@sectie``/``@blok``
        # of EOF.

    if pending_sectie is not None:
        sid, start, origin = pending_sectie
        label = "@blok" if origin == "blok" else "@sectie"
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-BLOK-EMPTY" if origin == "blok" else "MVSA-SECTIE-EMPTY",
                f"{label} {sid!r} zonder LSATB-systeem",
                start,
            )
        )
    for _, tekst_line in pending_staff_texts:
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-TEKST",
                "@tekst zonder volgend LSATB-systeem",
                tekst_line,
                severity="warning",
            )
        )
    for nl_line, nl_name in pending_mscz_newline:
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-MSCZ-NEWLINE",
                f"@{nl_name} zonder volgend LSATB-systeem",
                nl_line,
                severity="warning",
            )
        )
    if pending_tempo is not None:
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-TEMPO",
                "@tempo zonder volgend LSATB-systeem",
                pending_tempo[2],
                severity="warning",
            )
        )
    # EOF / fence-::: : open adresseerbare sectie stopt; geen IMPLICIT-warning.

    _fill_missing_voices(sections, diagnostics)
    _validate_sync(sections, diagnostics)
    doc = ParsedDocument(
        sections=sections,
        diagnostics=diagnostics,
        title=doc_meta.get("title"),
        composer=doc_meta.get("composer"),
        copyright=doc_meta.get("copyright"),
        bron=doc_meta.get("bron"),
        ondertitel=doc_meta.get("ondertitel"),
        tekstdichter=doc_meta.get("tekstdichter"),
        arrangeur=doc_meta.get("arrangeur"),
        vertaler=doc_meta.get("vertaler"),
        tempo=int(doc_meta["tempo"]) if "tempo" in doc_meta else None,
        toon=doc_meta.get("toon"),
        klank=doc_meta.get("klank"),
        taal=doc_meta.get("taal"),
        genre=doc_meta.get("genre"),
        opmerkingen=doc_meta.get("opmerkingen"),
        speelplan=speelplan,
        speelplan_line=speelplan_line,
        melodie=melodie,
        frontmatter=frontmatter,
    )
    from .mvsa_bar_anchors import collect_bar_anchor_diagnostics
    from .mvsa_speelplan import collect_speelplan_diagnostics

    diagnostics.extend(collect_bar_anchor_diagnostics(doc))
    diagnostics.extend(collect_speelplan_diagnostics(doc))
    if melodie is not None:
        stems = {
            m: m
            for section in sections
            for system in section.systems
            for m in system.markers
            if not is_lyrics_stem(m)
        }
        if stems and resolve_stem_map_key(stems, melodie) is None:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-MELODIE",
                    f"@melodie {melodie}: die stem komt niet voor "
                    f"(wel: {', '.join(stems)})",
                    melodie_line,
                )
            )
    return doc


def _apply_directive(ctx: StickyContext, name: str, rest: str) -> None:
    if name == "do" and rest and DO_RE.match(rest):
        ctx.do = rest[0].upper() + rest[1:]
    elif name == "mode" and rest in ALLOWED_MODES:
        ctx.mode = rest
    elif name == "oct" and rest:
        for part in split_directive_assignments(rest):
            m = OCT_ASSIGN_RE.match(part)
            if m:
                ctx.oct[m.group(1)] = int(m.group(2))
    elif name == "start":
        ctx.start = rest or None
    elif name == "taal":
        if rest == "auto":
            ctx.taal = None
            ctx.taal_lyrics.pop("L", None)
        elif rest in ALLOWED_TALEN or is_lyrics_lang_code(rest):
            # nl/ksl sturen ook de translit-richting; andere codes (ro, el, …)
            # zijn alleen label + 'geen woordenlijst' voor de controle.
            ctx.taal = rest
            ctx.taal_lyrics["L"] = rest
        elif looks_like_taal_assignments(rest):
            for part in split_directive_assignments(rest):
                m = TAAL_ASSIGN_RE.match(part)
                if not m:
                    continue
                key = normalize_lyric_taal_key(m.group(1))
                value = m.group(2)
                if not is_lyrics_stem(key):
                    continue
                ctx.taal_lyrics[key] = value
                # Eerste lyrics-laag / ``L``: ook sticky richting als nl|ksl.
                if key.lower() in {"l", "lyrics"} and value.lower() in ALLOWED_TALEN:
                    ctx.taal = value.lower()
                elif (
                    not any(k.lower() in {"l", "lyrics"} for k in ctx.taal_lyrics)
                    and value.lower() in ALLOWED_TALEN
                    and ctx.taal is None
                ):
                    # Alleen lyrics-ids zoals Lap: eerste nl|ksl-waarde → sticky.
                    ctx.taal = value.lower()



STEM_LETTERS = ("S", "A", "T", "B")

def stem_keys(voice_markers: list[str]) -> dict[str, str]:
    """Sleutel per stemregel van een systeem.

    De eerste regel van een letter krijgt de letter (``B``), zoals een stuk
    zonder gesplitste stemmen; elke volgende houdt zijn eigen naam (``B2``).
    """
    keys: dict[str, str] = {}
    for marker in voice_markers:
        letter = marker[:1]
        keys[marker] = marker if letter in keys.values() else letter
    return keys


def _check_stem_letters(
    system_lines: list[tuple[int, str, str, str | None, bool, str]],
    diagnostics: list[MvsaDiagnostic],
) -> None:
    """Stemregels beginnen met S, A, T of B.

    De eerste letter bepaalt de notenbalk; andere letters hebben (nog) geen balk.
    Meer regels met dezelfde letter (``B`` + ``B2``) zijn gesplitste stemmen
    (hoogstens vier per balk, zie ``_fill_missing_voices``).
    """
    for line_no, marker, _content, _ehm, is_lyrics, _identity in system_lines:
        if is_lyrics or marker[:1] in STEM_LETTERS:
            continue
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-STEM-LETTER",
                f"stemregel {marker!r}: de naam moet voorlopig met S, A, T of B "
                "beginnen, want voor andere letters is niet bekend op welke "
                "notenbalk ze horen. Hernoem de regel.",
                line_no,
            )
        )


def _system_ends_with_double_bar(
    system_lines: list[tuple], diagnostics: list[MvsaDiagnostic]
) -> tuple[bool, list[str | None]]:
    """True als alle LSATB-regels op ``||`` / ``:||`` eindigen (blad/Coria)."""
    endings: list[str | None] = []
    for item in system_lines:
        line_no, marker, content = item[0], item[1], item[2]
        bars = _split_bars(content)
        if not bars.bar_tokens:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-BAR",
                    f"{marker}: regel eindigt niet op een maatstreep",
                    line_no,
                )
            )
            endings.append(None)
            continue
        if bars.trailing_text:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-BAR",
                    f"{marker}: tekst na laatste maatstreep: {bars.trailing_text!r}",
                    line_no,
                )
            )
        endings.append(bars.final_bar)
    if not endings or any(e is None for e in endings):
        return False, endings
    if len(set(endings)) != 1:
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-BAR-SYNC",
                f"LSATB-regels eindigen niet met dezelfde streep: {endings}",
                system_lines[0][0],
            )
        )
    final = endings[0]
    return split_repeat_count(final)[0] in ("||", ":||"), endings


def _build_measures(
    system: ParsedSystem, diagnostics: list[MvsaDiagnostic]
) -> list[MeasureBundle]:
    splits: dict[str, _BarSplit] = {
        m: _split_bars(content) for m, content in system.lines.items()
    }
    counts = {m: len(sp.bar_tokens) for m, sp in splits.items()}
    if len(set(counts.values())) != 1:
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-MEASURE-COUNT",
                f"ongelijk aantal maatstrepen in systeem: {counts}",
                system.start_line,
            )
        )
        return []

    n = next(iter(counts.values()))
    leadings = {m: sp.leading_bar for m, sp in splits.items()}
    if len(set(leadings.values())) != 1:
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-MEASURE-COUNT",
                f"ongelijke leidende maatstreep in systeem: {leadings}",
                system.start_line,
            )
        )
        return []
    leading_bar = next(iter(leadings.values()))
    bundles: list[MeasureBundle] = []
    for mi in range(n):
        lyrics: dict[str, list[LPosition]] = {}
        voices: dict[str, list[VoicePosition]] = {}
        final_bar = next(iter(splits.values())).bar_tokens[mi]
        anchors: dict[str, str | None] = {}
        for marker, sp in splits.items():
            seg = sp.segments[mi]
            if is_lyrics_stem(marker):
                lyrics[marker] = parse_l_positions(seg)
                for _idx, msg in tuplet_problems(seg):
                    diagnostics.append(
                        MvsaDiagnostic(
                            "MVSA-TRIOOL",
                            f"maat {mi + 1} van dit systeem: {msg}",
                            system.line_nos.get(marker, system.start_line),
                        )
                    )
            else:
                voices[marker] = parse_voice_positions(seg)
            if mi < len(sp.bar_anchors):
                anchors[marker] = sp.bar_anchors[mi]
            else:
                anchors[marker] = None
        bundles.append(
            MeasureBundle(
                lyrics=lyrics,
                voices=voices,
                final_bar=final_bar,
                bar_anchors=anchors,
                start_bar=leading_bar if mi == 0 else None,
            )
        )
    return bundles


def _fill_missing_voices(
    sections: list[ParsedSection], diagnostics: list[MvsaDiagnostic]
) -> None:
    """Een stem die in een systeem ontbreekt, zingt daar mee met haar lead.

    De lead van een letter is de regel die alleen de letter heet (``B``), en
    anders de eerste stem met die letter in het stuk. Ontbreekt de lead zelf,
    dan is dat een fout.
    """
    systems = [s for section in sections for s in section.systems]
    seen = list(
        dict.fromkeys(
            m for s in systems for m in s.markers if not is_lyrics_stem(m)
        )
    )
    leads: dict[str, str] = {}
    for marker in seen:
        if marker[:1] not in leads or marker == marker[:1]:
            leads[marker[:1]] = marker
    # Vaste volgorde, los van hoe de regels in het bestand staan.
    order = sorted(
        seen, key=lambda m: ("SATB".find(m[:1]), m != leads[m[:1]], m)
    )
    keys = stem_keys(order)

    for balk in ("SA", "TB"):
        namen = [m for m in order if m[:1] in balk]
        if len(namen) > 4:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-STEM-SPLIT",
                    f"meer dan vier stemmen op een balk: {', '.join(namen)}. "
                    "Haal een van deze stemmen weg.",
                    next(s for s in systems if namen[4] in s.markers).start_line,
                )
            )

    for system in systems:
        voices = [m for m in system.markers if not is_lyrics_stem(m)]
        if not voices:
            continue
        system.all_voices = order
        system.keys = keys
        system.fill = {
            m: leads[m[:1]]
            for m in order
            if m not in voices and leads[m[:1]] in voices
        }
        for lead in leads.values():
            if lead not in voices:
                diagnostics.append(
                    MvsaDiagnostic(
                        "MVSA-STEM-LEAD",
                        f"de regel {lead!r} ontbreekt in dit systeem. Alleen een "
                        "extra stem (zoals B2) mag je weglaten; die zingt dan mee "
                        f"met {lead!r}. Voeg de regel toe.",
                        system.start_line,
                    )
                )


def _validate_sync(
    sections: list[ParsedSection], diagnostics: list[MvsaDiagnostic]
) -> None:
    for section in sections:
        if not section.systems:
            continue
        def lyric_ids(s: ParsedSystem) -> list[str]:
            return [i for i in (s.identities or s.markers) if is_lyrics_stem(i)]

        expected = lyric_ids(section.systems[0])
        for system in section.systems:
            got = lyric_ids(system)
            if got != expected:
                diagnostics.append(
                    MvsaDiagnostic(
                        "MVSA-MARKERS",
                        "lyrics-regels wijken af van het eerste systeem van de sectie: "
                        f"verwacht {expected}, kreeg {got}",
                        system.start_line,
                    )
                )
            if not system.measures:
                continue
            # Prefer primary L as reference
            ref = next(
                (m for m in system.markers if is_lyrics_stem(m)),
                system.markers[0],
            )
            for mi, bundle in enumerate(system.measures):
                ref_slots = _slot_seq(bundle, ref)
                for marker in system.markers:
                    if marker == ref:
                        continue
                    other = _slot_seq(bundle, marker)
                    if other != ref_slots:
                        diagnostics.append(
                            MvsaDiagnostic(
                                "MVSA-SYNC",
                                f"maat {mi + 1}: {marker} slots {other} ≠ {ref} slots {ref_slots}",
                                system.line_nos.get(marker, system.start_line),
                            )
                        )
                _validate_voice_height_tokens(system, mi, bundle, diagnostics)


def _validate_voice_height_tokens(
    system: ParsedSystem,
    measure_index: int,
    bundle: MeasureBundle,
    diagnostics: list[MvsaDiagnostic],
) -> None:
    for marker, positions in bundle.voices.items():
        line_no = system.line_nos.get(marker, system.start_line)
        for pi, vpos in enumerate(positions):
            for si, slot in enumerate(vpos.slots):
                if is_valid_height_slot(slot):
                    continue
                diagnostics.append(
                    MvsaDiagnostic(
                        "MVSA-HOOGTE",
                        f"{marker}: onbekende hoogte-token {slot!r} "
                        f"(maat {measure_index + 1}, positie {pi + 1}, slot {si + 1})",
                        line_no,
                    )
                )


# Stemslot ``=``: zelfde toon als de vorige, maar **opnieuw aanslaan** (geen
# boog, nooit samenvoegen). ``-``/``~`` binnen een melisma = aanhouden.
RESTRIKE_SLOT = "="


def is_restrike_slot(token: str) -> bool:
    """True if ``token`` is the re-strike slot ``=``."""
    return token.strip() == RESTRIKE_SLOT


def is_rest_slot(token: str) -> bool:
    """True if ``token`` is a stem rest (``r`` / ``R``)."""
    return token.strip().lower() == "r"


def is_valid_height_slot(token: str) -> bool:
    """True if ``token`` is a stem height slot (EHM, absolute, hold, rest)."""
    tok = token.strip()
    if not tok:
        return False
    if is_rest_slot(tok):
        return True
    if tok in ("-", "~", RESTRIKE_SLOT):
        return True
    if tok in _STEM_DURATION_ELMS:
        return False
    if HEIGHT_NOTE_RE.fullmatch(tok) and not HEIGHT_DEGREE_RE.fullmatch(tok):
        return True
    if HEIGHT_DEGREE_RE.fullmatch(tok):
        return True
    if HEIGHT_EHM_RE.fullmatch(tok):
        return True
    try:
        from .pitch_resolver import parse_pitch_string

        candidate = tok[0].upper() + tok[1:] if tok[0].islower() else tok
        parse_pitch_string(candidate)
        return True
    except ValueError:
        return False


def _slot_seq(bundle: MeasureBundle, marker: str) -> list[int]:
    if marker in bundle.lyrics:
        return [max(1, len(p.elms)) for p in bundle.lyrics[marker]]
    if marker in bundle.voices:
        return [max(1, len(p.slots)) for p in bundle.voices[marker]]
    return []


# ---------------------------------------------------------------------------
# L / voice tokenizers
# ---------------------------------------------------------------------------


def split_voice_measure_tokens(measure: str) -> list[str]:
    """Split a stem measure into position tokens.

    Whitespace separates positions, but spaces around ``&`` stay inside one
    melisma-token (``Bb4  &/`` = één positie, twee slots).
    """
    s = measure
    n = len(s)
    tokens: list[str] = []
    i = 0
    while i < n:
        while i < n and s[i].isspace():
            i += 1
        if i >= n:
            break
        start = i
        while i < n:
            if not s[i].isspace():
                i += 1
                continue
            j = i
            while j < n and s[j].isspace():
                j += 1
            if j < n and s[j] == "&":
                i = j
                continue
            k = i - 1
            while k >= start and s[k].isspace():
                k -= 1
            if k >= start and s[k] == "&":
                i = j
                continue
            break
        tokens.append(s[start:i])
    return tokens


def parse_voice_positions(measure: str) -> list[VoicePosition]:
    out: list[VoicePosition] = []
    for token in split_voice_measure_tokens(measure):
        if not token:
            continue
        # Compact alignment-padding around ``&`` before slot-split.
        compact = "&".join(p.strip() for p in re.split(r"\s*&\s*", token))
        # Strip trailing ELMs glued to pitch (intocht: a4_, g4__)
        core = _strip_trailing_elms(compact)
        parts = core.split("&") if core else compact.split("&")
        # If whole token was ELM-only after strip failure, keep raw split
        if not parts or parts == [""]:
            parts = compact.split("&")
        out.append(
            VoicePosition(slots=[p.strip() for p in parts if p.strip() != ""])
        )
    return out


def _strip_trailing_elms(token: str) -> str:
    """Remove trailing ELM suffixes from a pitch token (``a4_``, ``si-__``)."""
    # Melisma tokens: strip ELM only from the last slot piece after &
    if "&" in token:
        head, _, last = token.rpartition("&")
        return f"{head}&{_strip_trailing_elms(last)}" if head else _strip_one(token)
    return _strip_one(token)


def _strip_one(token: str) -> str:
    s = token
    while s:
        matched = False
        for e in _ELMS:
            if s.endswith(e) and len(s) > len(e):
                # EHM ``+-`` / ``#-`` / ``b-``: trailing ``-``/``~`` is stay, not
                # ELM-duur (anders blijft alleen ``+``/``#`` over → validate-fout).
                if e in ("-", "~") and HEIGHT_EHM_RE.fullmatch(s):
                    break
                # Don't strip octave suffix "-" from degrees/names: ``si-``, ``g-``
                # ELM "-" at end of ``si-`` is ambiguous; prefer pitch+oct over ELM
                # when remainder looks like a pitch. Strip ``_`` ``__`` ``_.`` etc.
                if e == "-" and _looks_like_pitch_prefix(s[: -len(e)]):
                    break
                if e == "~" and _looks_like_pitch_prefix(s[: -len(e)]):
                    break
                s = s[: -len(e)]
                matched = True
                break
        if not matched:
            break
    return s or token


def _looks_like_pitch_prefix(s: str) -> bool:
    if not s:
        return False
    low = s.lower()
    for name in DEGREE_NAMES:
        if low == name or low.startswith(name):
            return True
    if re.match(r"^[a-gA-G](#|b|bb)?\d*$", s):
        return True
    return False


def _consume_known_mark(
    s: str, i: int
) -> tuple[Mark | None, int, bool]:
    """Als ``s[i]`` een bekende ``[token]`` is: ``(mark, new_i, True)``.

    Onbekend/unclosed: ``(None, new_i, True)`` zodat de aanroeper kan skippen
    (validate meldt de fout). Geen ``[``: ``(None, i, False)``.
    """
    if i >= len(s) or s[i] != "[":
        return None, i, False
    raw, j, err = read_bracket_token(s, i)
    if err or raw is None:
        return None, j, True
    mark = mark_from_raw(raw)
    if mark is None:
        return None, j, True
    return mark, j, True


def _append_trailing_marks(
    s: str,
    i: int,
    positions: list[LPosition],
    pending_before: list[Mark],
) -> int:
    """Lees marks na een L-positie: after → vorige positie; before → volgende."""
    n = len(s)
    while i < n:
        while i < n and s[i].isspace():
            i += 1
        mark, j, consumed = _consume_known_mark(s, i)
        if not consumed:
            break
        if mark is not None:
            spec = lookup_mark(mark.raw)
            if spec is not None and spec.attach == "after" and positions:
                positions[-1].marks_after.append(mark)
            elif spec is not None and spec.attach == "before":
                pending_before.append(mark)
        i = j
    return i


def parse_l_positions(measure: str) -> list[LPosition]:
    """Parse L measure into positions with syllables + ELMs.

    Reciteertoon: ``( … )`` met optionele ELM direct na ``)``. Binnen de
    haakjes scheiden spaties woorden en ``-`` lettergrepen. Zonder ELM na
    ``)`` zonder ELM: recite-standaardduur (export: kwart per lettergreep;
    partituur-print mag S8-collapse). ``~`` op L is alleen ELM-duur, nooit
    recite-marker.

    Bekende uitvoeraanwijzingen ``[…]`` (zie ``mvsa_marks``) plakken aan een
    L-positie en tellen niet mee voor sync.
    """
    s, tuplet_groups, _tuplet_errors = split_tuplet_braces(measure.strip())
    if not s.strip():
        return []
    positions: list[LPosition] = []
    pending_before: list[Mark] = []
    # ``-(lijkt …)``: woordstreepje vóór het haakje = zelfde als ``(-lijkt …)``.
    pending_bridge: tuple[bool, bool] | None = None  # (aanwezig, hard)
    i = 0
    n = len(s)

    while i < n:
        if s[i].isspace():
            i += 1
            continue
        if _is_woordstreepje(s[i]) and i + 1 < n and s[i + 1] == "(":
            pending_bridge = (True, _woordstreepje_is_hard(s[i]))
            i += 1
            continue
        if s[i] in ",;:!?":
            i += 1
            continue
        if s[i] == ".":
            is_elm_dot = any(
                s.startswith(e, i) and e in (".", "..", "_.", "-.", "~.") for e in _ELMS
            )
            if not is_elm_dot:
                i += 1
                continue

        mark, j, consumed = _consume_known_mark(s, i)
        if consumed:
            if mark is not None:
                spec = lookup_mark(mark.raw)
                assert spec is not None
                if spec.attach == "before":
                    pending_before.append(mark)
                elif positions:
                    positions[-1].marks_after.append(mark)
                # else: orphan after-mark — validate meldt
            i = j
            continue

        if s[i] == "(":
            recite_start = i
            close = s.find(")", i + 1)
            if close < 0:
                close = n
            interior = s[i + 1 : close]
            i = close + 1 if close < n and s[close] == ")" else n
            (
                syllables,
                links,
                hard_links,
                cont_word,
                cont_hard,
            ) = _parse_recite_interior(interior)
            if pending_bridge is not None and not cont_word:
                cont_word = True
                cont_hard = pending_bridge[1]
            pending_bridge = None
            # After ')': duration ELMs only — bare '-' is woordstreepje, not ELM.
            elm_list, i = _read_elms(s, i, allow_bare_dash=False)
            before = pending_before
            pending_before = []
            positions.append(
                LPosition(
                    recite=True,
                    syllables=syllables,
                    elms=elm_list,
                    links=links,
                    hard_links=hard_links,
                    continues_word=cont_word,
                    continues_word_hard=cont_hard,
                    marks_before=before,
                    src_start=recite_start,
                )
            )
            i = _append_trailing_marks(s, i, positions, pending_before)
            continue

        # Stray woordstreepje (not before a letter): skip
        if _is_woordstreepje(s[i]) and not (
            i + 1 < n and _is_syllable_char(s[i + 1])
        ):
            i += 1
            continue

        continues_word = False
        continues_word_hard = False
        if _is_woordstreepje(s[i]) and i + 1 < n and _is_syllable_char(s[i + 1]):
            continues_word = True
            continues_word_hard = _woordstreepje_is_hard(s[i])
            i += 1

        # Leading ELM vóór de lettergreep (bijv. ``~Al``, ``_Geest``).
        progress_at = i
        leading_elms, i = _read_elms(s, i)

        syllables: list[str] = []
        links: list[bool] = []
        hard_links: list[bool] = []
        elms: list[str] = []
        pending_link: bool | None = None
        pending_hard: bool = False
        used_leading = False
        before = pending_before
        pending_before = []
        pos_start = progress_at

        while True:
            if i >= n:
                break

            start = i
            while i < n and (_is_syllable_char(s[i]) or s[i] in "'’ʹ"):
                i += 1
            syll = s[start:i]
            if not syll:
                break
            if not syllables:
                pos_start = start
            syll, i = _attach_lyric_punct(s, i, syll)

            piece_elms, i = _read_elms(s, i)

            if syllables:
                links.append(True if pending_link is None else pending_link)
                hard_links.append(
                    pending_hard if pending_link is not False else False
                )
            syllables.append(syll)
            pending_link = None
            pending_hard = False

            if piece_elms:
                elms.extend(piece_elms)
            elif not used_leading and leading_elms:
                elms.extend(leading_elms)
                used_leading = True
            else:
                elms.append("~")

            syll_tail, i = _attach_lyric_punct(s, i, "")
            if syll_tail:
                syllables[-1] += syll_tail

            if (
                i < n
                and _is_woordstreepje(s[i])
                and i + 1 < n
                and _is_syllable_char(s[i + 1])
            ):
                pending_hard = _woordstreepje_is_hard(s[i])
                i += 1
                pending_link = True
                positions.append(
                    LPosition(
                        recite=False,
                        syllables=syllables,
                        elms=elms if elms else ["~"],
                        links=links,
                        hard_links=hard_links,
                        continues_word=continues_word,
                        continues_word_hard=continues_word_hard,
                        marks_before=before,
                        src_start=pos_start,
                    )
                )
                before = []
                i = _append_trailing_marks(s, i, positions, pending_before)
                syllables = []
                links = []
                hard_links = []
                elms = []
                continues_word = True
                continues_word_hard = pending_hard
                continue

            break

        if elms or syllables:
            if not elms:
                elms = ["~"]
            positions.append(
                LPosition(
                    recite=False,
                    syllables=syllables,
                    elms=elms,
                    links=links,
                    hard_links=hard_links,
                    continues_word=continues_word,
                    continues_word_hard=continues_word_hard,
                    marks_before=before,
                    src_start=pos_start,
                )
            )
            i = _append_trailing_marks(s, i, positions, pending_before)
        elif i == progress_at:
            # Onverwacht teken (geen ELM, geen lettergreep): voorkom oneindige lus.
            i += 1

    if tuplet_groups:
        _apply_tuplet_groups(positions, tuplet_groups)
    return positions


def find_recite_interior_elms(interior: str) -> list[tuple[str, int]]:
    """Verboden duur-/melisma-ELM’s ín een recite-interieur (niet soft ``-``).

    Soft/hard woordstreepjes tussen lettergrepen blijven toegestaan. Kale
    eind-``-`` vóór ``)`` (dood streepje) telt hier niet mee. Melisma-``&``
    wél. Contract: ``MVSA-RECITE-INTERIOR-ELM``.

    Returns:
        Lijst ``(elm, start_index)`` — ``start_index`` is 0-based in
        ``interior`` (begin van die ELM).
    """
    s = interior
    if not s:
        return []
    hits: list[tuple[str, int]] = []
    i = 0
    n = len(s)
    if _is_woordstreepje(s[0]) and n > 1 and _is_syllable_char(s[1]):
        i = 1
    while i < n:
        if s[i].isspace():
            i += 1
            continue
        if _is_woordstreepje(s[i]) and i + 1 < n and _is_syllable_char(s[i + 1]):
            i += 1
            continue
        if s[i] in ",;:!?":
            i += 1
            continue
        if s[i] == "&":
            hits.append(("&", i))
            i += 1
            continue
        start = i
        while i < n and (_is_syllable_char(s[i]) or s[i] in "'’ʹ"):
            i += 1
        syll = s[start:i]
        if not syll:
            elm_at = i
            elms, j = _read_elms(s, i, allow_bare_dash=True)
            cursor = elm_at
            for e in elms:
                if e != "-":
                    hits.append((e, cursor))
                cursor += len(e)
                # Skip optional ``&`` separators already consumed in ``j``.
                if cursor < j and s[cursor:j].lstrip().startswith("&"):
                    amp = s.find("&", cursor, j)
                    if amp >= 0:
                        cursor = amp + 1
                        while cursor < j and s[cursor].isspace():
                            cursor += 1
            i = j if elms else i + 1
            continue
        _, i = _attach_lyric_punct(s, i, syll)
        elm_at = i
        elms, i = _read_elms(s, i, allow_bare_dash=True)
        cursor = elm_at
        for e in elms:
            if e != "-":
                hits.append((e, cursor))
            # Advance past this elm token in the source span we just read.
            if s.startswith(e, cursor):
                cursor += len(e)
            while cursor < i and s[cursor].isspace():
                cursor += 1
            if cursor < i and s[cursor] == "&":
                cursor += 1
                while cursor < i and s[cursor].isspace():
                    cursor += 1
        if i < n and s[i] == "&":
            hits.append(("&", i))
            i += 1
    return hits


def _parse_recite_interior(
    interior: str,
) -> tuple[list[str], list[bool], list[bool], bool, bool]:
    """Syllables + links inside ``( … )`` (space = word, ``-``/``=`` = hyphen).

    Leading ``-``/``=`` (``(-lijkt …)``) → ``continues_word`` op de recite-positie
    (T5 / R8 brug ná cadens); geen wees-token en geen interne link.
    """
    s = interior.strip()
    if not s:
        return [], [], [], False, False
    syllables: list[str] = []
    links: list[bool] = []
    hard_links: list[bool] = []
    i = 0
    n = len(s)
    continues_word = False
    continues_word_hard = False
    if _is_woordstreepje(s[0]) and n > 1 and _is_syllable_char(s[1]):
        continues_word = True
        continues_word_hard = _woordstreepje_is_hard(s[0])
        i = 1
    pending_link: bool | None = None
    pending_hard = False
    while i < n:
        if s[i].isspace():
            if syllables:
                pending_link = False
                pending_hard = False
            i += 1
            continue
        if _is_woordstreepje(s[i]) and i + 1 < n and _is_syllable_char(s[i + 1]):
            pending_link = True
            pending_hard = _woordstreepje_is_hard(s[i])
            i += 1
            continue
        if s[i] in ",;:!?" and not syllables:
            i += 1
            continue
        start = i
        while i < n and (_is_syllable_char(s[i]) or s[i] in "'’ʹ"):
            i += 1
        syll = s[start:i]
        if not syll:
            i += 1
            continue
        syll, i = _attach_lyric_punct(s, i, syll)
        if syllables:
            link = True if pending_link is None else pending_link
            links.append(link)
            hard_links.append(pending_hard if link else False)
        syllables.append(syll)
        pending_link = None
        pending_hard = False
        if (
            i < n
            and _is_woordstreepje(s[i])
            and i + 1 < n
            and _is_syllable_char(s[i + 1])
        ):
            pending_link = True
            pending_hard = _woordstreepje_is_hard(s[i])
            i += 1
    return syllables, links, hard_links, continues_word, continues_word_hard


def _read_elms(
    s: str, i: int, *, allow_bare_dash: bool = True
) -> tuple[list[str], int]:
    """Read one melisma-chain of ELMs at ``i``; return (elms, new_index).

    After a recite ``)``, pass ``allow_bare_dash=False`` so ``)-lu`` is a
    woordstreepje (not ELM ``-``). Meaningful durations use ``_``, ``~``,
    ``.``, ``-.``, …
    """
    n = len(s)
    piece_elms: list[str] = []
    while True:
        elm = None
        for e in _ELMS:
            if not s.startswith(e, i):
                continue
            if e == "-" and i + 1 < n and _is_syllable_char(s[i + 1]):
                continue
            if e == "-" and not allow_bare_dash:
                continue
            elm = e
            break
        if elm is None:
            break
        i += len(elm)
        piece_elms.append(elm)
        # Optionele spaties rond ``&`` (canonieke &-kolomalign), alleen als
        # daarna nog een ELM volgt — anders ``&`` laten liggen voor de caller.
        j = i
        while j < n and s[j].isspace():
            j += 1
        if j < n and s[j] == "&":
            k = j + 1
            while k < n and s[k].isspace():
                k += 1
            next_elm = None
            for e in _ELMS:
                if not s.startswith(e, k):
                    continue
                if e == "-" and k + 1 < n and _is_syllable_char(s[k + 1]):
                    continue
                if e == "-" and not allow_bare_dash:
                    continue
                next_elm = e
                break
            if next_elm is not None:
                i = k
                continue
        break
    return piece_elms, i
