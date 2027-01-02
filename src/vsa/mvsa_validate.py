"""mvsa draft-v0: parse + structure/sync-validatie.

Zie ``docs/specification-mvsa/``. Blokhergebruik buiten scope.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .mvsa_barlines import split_repeat_count

# Legacy: single-letter SATB+digits only. Prefer :func:`parse_regelidentifier`.
MARKER_RE = re.compile(r"^([LSATB])(\d*):")
# Sectie-id: vrije tekst (ook met spaties). Niet toegestaan zijn tekens die in
# een bestandsnaam of verwijzing niet kunnen, en ``#``; niet beginnen of
# eindigen met een punt of spatie.
SECTIE_ID_RE = re.compile(
    r"""^(?![.\s])[^@/\\:*?"<>|#]*[^@/\\:*?"<>|#\s.]$"""
)
# Speelblok-id: als sectie-id, maar zonder komma (die scheidt ids in @speelplan).
BLOK_ID_RE = re.compile(
    r"""^(?![.\s])[^@/\\:*?"<>|#,]*[^@/\\:*?"<>|#,\s.]$"""
)
# Argument tussen ``"`` of ``'``; wat na de sluitquote staat is commentaar.
QUOTED_ARG_RE = re.compile(
    r"""(?:"((?:\\.|[^"\\])*)"|'((?:\\.|[^'\\])*)')(?=[\s,]|$)"""
)
DO_RE = re.compile(r"^[A-Ga-g](#|b)?[0-9]$")
# Document-tempo: BPM 1–999, optioneel woord: ``@tempo 72`` of ``@tempo 72 "Andante"``.
TEMPO_RE = re.compile(
    r"""^([1-9]\d{0,2})(?:\s+(?:"([^"]*)"(?:\s.*)?|'([^']*)'(?:\s.*)?|([^"'].*)))?$"""
)
OCT_ASSIGN_RE = re.compile(r"^([A-Za-z0-9_-]+)=(-?\d+)$")
# Per lyrics-laag: ``Lap=nl``, ``Lus=noot``, ``L'=ksl`` (``L'`` ≡ ``L1``).
TAAL_ASSIGN_RE = re.compile(
    r"^([A-Za-z][A-Za-z0-9_']*)=([A-Za-z][A-Za-z0-9_-]*)$"
)
# Vrije Coria-labels én richting-tokens ``nl``/``ksl``.
TAAL_LABEL_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
STEM_ID_BODY_RE = re.compile(r"^[A-Za-z0-9_-]+$")
# Same shape as stem height EHMs (``/``, ``\6``, ``-``, ``#\``, …).
IDENTIFIER_EHM_RE = re.compile(
    # Zelfde vorm als HEIGHT_EHM_RE: unidirectioneel, geen \/, /\ of //3.
    r"^[+#b♯♭]*(?:/{1,5}|\\{1,5}|[/\\][1-9]\d*|[-~])$"
)

# Keyword after ``@``: [A-Za-z][A-Za-z-_]*
DIRECTIVE_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z-_]*$")


def normalize_directive_name(name: str) -> str:
    """Strip optional trailing ``:`` (``@bron: "…"`` ≡ ``@bron "…"``)."""
    if name.endswith(":") and DIRECTIVE_NAME_RE.fullmatch(name[:-1]):
        return name[:-1]
    return name


# Gedefinieerde keywords (zie docs/specification-mvsa/keywords.md).
ALLOWED_DIRECTIVES = frozenset(
    {
        "do",
        "mode",
        "oct",
        "melodie",
        "sectie",
        "blok",
        "speelplan",
        "start",
        "tekst",
        "title",
        "composer",
        "copyright",
        "bron",
        "ondertitel",
        "tekstdichter",
        "arrangeur",
        "vertaler",
        "tempo",
        "klank",
        # Gereserveerd: geaccepteerd, nog niet in export/praktijk.
        "toon",
        "genre",
        "opmerkingen",
        # Systeembreuk op het blad (MSCZ new-system); zie SYSTEM_BREAK_DIRECTIVES.
        "nieuw-systeem",
        "systeembreuk",
        "mscz-newline",  # verouderd synoniem; blijft tot bronnen om zijn
        "taal",  # sticky: nl|ksl|auto óf L=/L1=-toekenningen
    }
)
# Forceert MuseScore-systeembreuk vóór het volgende LSATB-systeem.
# Canonieke namen: ``nieuw-systeem`` / ``systeembreuk``.
# ``mscz-newline`` blijft als verouderd synoniem tot er geen bronnen meer zijn.
SYSTEM_BREAK_DIRECTIVES = frozenset(
    {
        "nieuw-systeem",
        "systeembreuk",
        "mscz-newline",
    }
)
# Document-metadata met quoted string (laatste waarde wint).
STRING_META_DIRECTIVES = frozenset(
    {
        "title",
        "composer",
        "copyright",
        "bron",
        "ondertitel",
        "tekstdichter",
        "arrangeur",
        "vertaler",
        "toon",
        "genre",
        "opmerkingen",
    }
)
# Lezen hun argument zelf (tekst, lijst of label); de rest gaat door
# ``directive_argument``.
_OWN_ARGUMENT_DIRECTIVES = STRING_META_DIRECTIVES | {
    "tekst",
    "tempo",
    "speelplan",
    "taal",
}
# Nog geen MuseScore/MusicXML-invulling; wel parse + validate.
RESERVED_META_DIRECTIVES = frozenset({"genre", "opmerkingen"})
# Sticky context (geldig vanaf eerstvolgend LSATB-systeem tot herzetting).
STICKY_DIRECTIVES = frozenset({"do", "mode", "oct", "start", "taal"})
ALLOWED_MODES = frozenset({"major", "minor"})
ALLOWED_KLANKEN = frozenset({"piano", "koor"})
ALLOWED_TALEN = frozenset({"nl", "ksl"})
ALLOWED_TAAL_ARGS = frozenset({"nl", "ksl", "auto"})
# Overige taalcodes (``@taal ro``, ``@taal el``): geen woordenlijst, dus geen controle.
LANG_CODE_RE = re.compile(r"^[a-z]{2,3}$")


def is_lyrics_lang_code(value: str | None) -> bool:
    """ISO-achtige taalcode (2-3 kleine letters), bijv. ``ro``, ``el``, ``ka``."""
    return bool(value) and LANG_CODE_RE.match(value) is not None


def normalize_lyric_taal_key(marker: str) -> str:
    """Normaliseer lyrics-marker voor ``@taal``-toekenningen (``L'`` → ``L1``)."""
    raw = (marker or "").strip()
    if raw == "L'":
        return "L1"
    if raw.lower() == "lyrics":
        return "L"
    return raw


def stem_id_base(marker: str) -> str:
    """Strip trailing digits: ``Lus2``→``Lus``, ``S1``→``S``, ``Zeep``→``Zeep``."""
    return re.sub(r"\d+$", "", marker or "")


def resolve_stem_map_key(mapping: dict, marker: str) -> str | None:
    """Zoek *marker* in *mapping*: exact, case-insensitive, dan digitsuffix-basis.

    Stemnamen die met S, A, T of B beginnen (``B2``, ``Bas``) vallen terug op
    die letter. Andere namen (``Lus2``) niet.
    """
    if not marker:
        return None
    if marker in mapping:
        return marker
    lower = marker.lower()
    for key in mapping:
        if key.lower() == lower:
            return key
    base = stem_id_base(marker)
    if base and base != marker:
        found = resolve_stem_map_key(mapping, base)
        if found is not None:
            return found
    if re.fullmatch(r"[SATB].*", marker, flags=re.IGNORECASE):
        letter = marker[0].upper()
        if letter in mapping:
            return letter
        for key in mapping:
            if key.lower() == letter.lower():
                return key
    return None


def looks_like_taal_assignments(rest: str) -> bool:
    """True als *rest* spaties/komma's en ``=`` bevat (vorm ``Lap=aap Lus=noot``)."""
    return "=" in (rest or "")


def split_directive_assignments(rest: str) -> list[str]:
    """Splits ``S=0 A=0`` of ``sop=0, zeep=1`` in toekenningsdelen."""
    return [p for p in re.split(r"[\s,]+", (rest or "").strip()) if p]


def is_noop_separator_directive(name: str, rest: str) -> bool:
    """True for ``@---`` / ``@ ---`` (optionele no-op LSATB-systemscheider).

    Een lege regel scheidt systemen al; ``@---`` is vooral nuttig met
    trailing commentaar na de streepjes (genegeerd), bv.
    ``@--- volgende frase`` of ``@ --- zie blad 2``.
    """
    if name == "---":
        return True
    if not name:
        # ``@ ---`` → rest ``---``; ``@ --- comment`` → rest ``--- comment``.
        return rest == "---" or rest.startswith("--- ")
    return False

# Longest-first ELM match (VSA 1.0 set used on L).
_ELMS = ("__", "_.", "-.", "~.", "..", "_", ".", "-", "~")

_BAR_TOKENS = (":||", "||", "|:", ":|", "|")
# Aantal direct achter een herhaalstreep (``:|3x``); hoort bij de streep zelf.
_HERHAAL_AANTAL_RE = re.compile(r"[0-9]+x")


@dataclass
class MvsaDiagnostic:
    code: str
    message: str
    line: int
    severity: str = "error"
    column: int | None = None  # 1-based in de bronregel; None = onbekend
    source_line: str | None = None  # voor caret onder de ELM


@dataclass(frozen=True)
class RegelIdentifier:
    """Parsed ``stemidentifier`` + optional EHM + ``:`` at the start of a line."""

    stem_id: str
    ehm: str | None
    is_lyrics: bool
    prefix: str  # stem_id + ehm (ehm may be empty)
    match_end: int  # index after ``:`` in the matched string

    @property
    def identity(self) -> str:
        """Stable id for sectie-volgorde (includes EHM when present)."""
        return self.prefix


def is_lyrics_stem(stem_id: str) -> bool:
    return bool(stem_id) and stem_id[0] in "Ll"


def stem_id_ok(stem_id: str) -> bool:
    """True if *stem_id* matches the stemidentifier production."""
    if not stem_id or not STEM_ID_BODY_RE.fullmatch(stem_id):
        return False
    return stem_id[-1] not in "_-"


def parse_regelidentifier(line: str) -> RegelIdentifier | None:
    """Parse a leading regelidentifier from a (typically stripped) line.

    Returns ``None`` if the line does not start with a valid identifier.
    Lyrics-lines with an EHM still parse; callers must reject that as an error.
    """
    if not line:
        return None
    colon = line.find(":")
    if colon <= 0:
        return None
    prefix = line[:colon]
    stem_id: str | None = None
    ehm: str | None = None
    for i in range(len(prefix)):
        suffix = prefix[i:]
        if not IDENTIFIER_EHM_RE.fullmatch(suffix):
            continue
        cand = prefix[:i]
        if stem_id_ok(cand):
            stem_id = cand
            ehm = suffix
            break
    if stem_id is None:
        if not stem_id_ok(prefix):
            return None
        stem_id = prefix
        ehm = None
    return RegelIdentifier(
        stem_id=stem_id,
        ehm=ehm,
        is_lyrics=is_lyrics_stem(stem_id),
        prefix=prefix,
        match_end=colon + 1,
    )


@dataclass
class _RawLine:
    line_no: int
    marker: str  # stem_id (dict key), e.g. L, L1, S, cantus
    content: str
    ehm: str | None = None
    is_lyrics: bool = False
    # 0-based index van ``content[0]`` in de ongestrippte bronregel.
    content_col0: int = 0
    source_line: str = ""

    @property
    def identity(self) -> str:
        return self.marker if not self.ehm else f"{self.marker}{self.ehm}"


@dataclass
class _System:
    start_line: int
    markers: list[str]  # stem_ids in order
    lines: dict[str, _RawLine]  # stem_id -> line
    # True als het systeem op ``||`` / ``:||`` eindigt (geen @sectie-grens).
    ends_with_double_bar: bool
    identities: list[str] = field(default_factory=list)  # stem+ehm order keys


@dataclass
class _Section:
    id: str | None
    start_line: int
    systems: list[_System] = field(default_factory=list)
    # ``blok`` | ``sectie`` | None (anonieme sectie)
    origin: str | None = None


class MvsaValidationError(Exception):
    """Aggregated validation failure (CLI prints diagnostics separately)."""

    def __init__(self, diagnostics: list[MvsaDiagnostic]) -> None:
        self.diagnostics = diagnostics
        errors = [d for d in diagnostics if d.severity == "error"]
        super().__init__(f"{len(errors)} mvsa error(s)")


def validate_mvsa_text(
    text: str,
    *,
    source: str = "<mvsa>",
    path: Path | None = None,
) -> list[MvsaDiagnostic]:
    """Return diagnostics (errors and warnings). Empty list = OK."""
    if text.startswith("\ufeff"):
        text = text[1:]
    diagnostics: list[MvsaDiagnostic] = []
    sections = _parse_document(text, diagnostics)
    if any(d.severity == "error" for d in diagnostics):
        return diagnostics
    for section in sections:
        _validate_section(section, diagnostics)
    # Pitch-level eindanker + speelplan (shared with parse_mvsa).
    from .mvsa_parse import parse_mvsa

    doc = parse_mvsa(text)
    _MERGE_FROM_PARSE = (
        "MVSA-BAR-ANKER",
        "MVSA-TRIOOL",
        "MVSA-BLOK-ID",
        "MVSA-BLOK-DUP",
        "MVSA-SPEELPLAN-SYNTAX",
        "MVSA-SPEELPLAN-MULTI",
        "MVSA-SPEELPLAN-UNKNOWN-ID",
        "MVSA-SPEELPLAN-ANON",
        "MVSA-SPEELPLAN-REPEAT-BAR",
        "MVSA-SPEELPLAN-JUMP-MARK",
        "MVSA-SPEELPLAN-UNUSED",
        "MVSA-BLOK-EMPTY",
        "MVSA-MELODIE",
        "MVSA-STEM-LETTER",
        "MVSA-STEM-SPLIT",
        "MVSA-STEM-LEAD",
        "MVSA-MARKERS",
    )
    for d in doc.diagnostics:
        if d.code in _MERGE_FROM_PARSE:
            diagnostics.append(d)
    write_path = path
    if write_path is None and source not in {"<mvsa>", ""}:
        candidate = Path(source)
        if candidate.is_file():
            write_path = candidate
    _add_syllable_dictionary_diagnostics(
        text, diagnostics, path=write_path
    )
    return diagnostics


def _auto_repair_mvsa_soft_hyphens(
    path: Path, text: str
) -> tuple[str, MvsaDiagnostic | None]:
    """Stille reparatie; nooit met Pyphen-gokken op onbekende woorden (zie impl)."""
    from .syllable_dict_check import force_noninteractive, validate_rewrite_disabled

    if validate_rewrite_disabled():
        return text, None
    with force_noninteractive():
        return _auto_repair_mvsa_soft_hyphens_impl(path, text)


def _auto_repair_mvsa_soft_hyphens_impl(
    path: Path, text: str
) -> tuple[str, MvsaDiagnostic | None]:
    """Vul ontbrekende soft ``-`` op L (zoals ``mvsa syllabify``).

    Alleen wanneer dictionary-MISMATCH/UNKNOWN afneemt. YAML-``zoektekst``
    en niet-L-regels blijven onaangeroerd. Schrijft het bestand terug bij
    verbetering.
    """
    from .mvsa_syllabify import MvsaSyllabifyError, syllabify_mvsa_text
    from .syllable_dict_check import (
        CODE_MISMATCH,
        CODE_UNKNOWN,
        find_mvsa_dictionary_syllable_issues,
    )

    def _dict_issues(source: str) -> int:
        return sum(
            1
            for f in find_mvsa_dictionary_syllable_issues(source)
            if f.code in {CODE_MISMATCH, CODE_UNKNOWN}
        )

    before = _dict_issues(text)
    if before == 0:
        return text, None

    try:
        repaired = syllabify_mvsa_text(text, unsyllabify=False, align=True)
    except MvsaSyllabifyError:
        return text, None
    if not repaired.changed:
        return text, None

    after = _dict_issues(repaired.text)
    if after >= before:
        return text, None

    path.write_text(repaired.text, encoding="utf-8", newline="\n")
    note = MvsaDiagnostic(
        "MVSA-SYLLABIFY-APPLIED",
        (
            f"Ontbrekende lettergreepstreepjes op L aangevuld "
            f"({repaired.replacements} wijziging(en); zelfde als "
            f"`mvsa syllabify`). Bestand bijgewerkt."
        ),
        1,
        severity="warning",
    )
    return repaired.text, note


def _add_syllable_dictionary_diagnostics(
    text: str,
    diagnostics: list[MvsaDiagnostic],
    *,
    path: Path | None = None,
) -> None:
    """Alleen L-lyrics tegen de canonieke syllable-dictionary (geen @-meta)."""
    from .mvsa_syllabify import MvsaSyllabifyError, syllabify_mvsa_text
    from .syllable_dict_check import (
        CODE_MISMATCH,
        CODE_UNKNOWN,
        apply_replacements_to_source,
        find_mvsa_dictionary_syllable_issues,
        is_interactive_stdin,
        prompt_dictionary_fixes,
    )

    findings = find_mvsa_dictionary_syllable_issues(text)
    # Alleen TTY-prompten met bekend bestandspad. Zonder pad (o.a. interne
    # ``validate_mvsa_text`` vanuit ``syllabify_mvsa_text``) geen tweede
    # interactieve ronde zonder ``pad:regel:kolom:``.
    if is_interactive_stdin() and path is not None and path.is_file():
        actionable = [
            f for f in findings if f.code in {CODE_MISMATCH, CODE_UNKNOWN}
        ]
        if actionable:
            from .input_paths import source_id_for_prompt

            session = prompt_dictionary_fixes(
                actionable,
                source_id=source_id_for_prompt(path),
                source_path=path,
            )
            if session.aborted:
                diagnostics.append(
                    MvsaDiagnostic(
                        "VSA-SYLLABLE-DICT-ABORTED",
                        "Interactieve syllable-dictionary-check afgebroken "
                        "(Esc/Ctrl+C).",
                        1,
                        severity="error",
                    )
                )
                # Geen path.write_text: Esc/Ctrl+C laat het .mvsa onaangeroerd.
                return
            if session.replacements:
                working = text
                try:
                    working = syllabify_mvsa_text(
                        working, unsyllabify=False, align=True
                    ).text
                except MvsaSyllabifyError:
                    pass
                working = apply_replacements_to_source(
                    working, session.replacements
                )
                if working != text:
                    path.write_text(working, encoding="utf-8", newline="\n")
                findings = find_mvsa_dictionary_syllable_issues(working)
            else:
                # ``=``/``+`` kan de lijst wijzigen zonder bronreplace.
                findings = find_mvsa_dictionary_syllable_issues(text)
    for finding in findings:
        # Voorlopig warning: catalogus/examples zijn nog niet overal
        # dictionary-gesynchroniseerd. Lyrics-only blijft wél hard.
        diagnostics.append(
            MvsaDiagnostic(
                finding.code,
                finding.message_nl,
                finding.line,
                severity="warning",
            )
        )


def validate_mvsa_path(path: Path) -> list[MvsaDiagnostic]:
    text = path.read_text(encoding="utf-8-sig")
    text, applied = _auto_repair_mvsa_soft_hyphens(path, text)
    diagnostics = validate_mvsa_text(text, source=str(path), path=path)
    if applied is not None:
        diagnostics.insert(0, applied)
    return diagnostics


def collect_mvsa_files(path: Path | str) -> list[Path]:
    """Verzamel ``.mvsa``-paden. Geen binaire bestanden (``.mscz`` e.d.).

    Verkeerde bestands-extensie → lege lijst. Ontbrekend pad of onbekende
    catalogus-id → :exc:`~vsa.input_paths.InputPathError` (callers tonen
    de melding). Map-/id-scan via ``collect_input_files``.
    """
    from .input_paths import InputPathError, collect_input_files

    path = Path(path)
    if path.is_file() and path.suffix.lower() != ".mvsa":
        return []
    try:
        return collect_input_files(path, suffixes=(".mvsa",))
    except InputPathError:
        # Bestaand pad zonder matches: lege lijst. Ontbrekend/id-fout: opnieuw.
        if path.exists():
            return []
        raise


# ---------------------------------------------------------------------------
# Document parse (structure)
# ---------------------------------------------------------------------------


def _parse_document(text: str, diagnostics: list[MvsaDiagnostic]) -> list[_Section]:
    from .yaml_frontmatter import strip_yaml_frontmatter

    _frontmatter, body, line_base = strip_yaml_frontmatter(text)
    # Strip HTML comments (may span lines) so nested content is ignored.
    cleaned = HTML_COMMENT_RE.sub(lambda m: "\n" * m.group(0).count("\n"), body)
    lines = cleaned.splitlines()

    sections: list[_Section] = []
    current: _Section | None = None
    pending_sectie: tuple[str, int, str] | None = None  # id, line, origin
    pending_tekst_lines: list[int] = []
    pending_mscz_newline_lines: list[tuple[int, str]] = []  # line, keyword
    i = 0
    n = len(lines)

    while i < n:
        raw = lines[i]
        line_no = i + 1 + line_base
        stripped = raw.strip()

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
                            f"ongeldige @sectie-id {rest!r} "
                            "(niet leeg; zonder @ / \\ : * ? \" < > | #)",
                            line_no,
                        )
                    )
                else:
                    # Nieuwe @sectie: laatste maatstreep van vorige sectie
                    # Vorige sectie sluit bij nieuwe @sectie; geen IMPLICIT.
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
                    # Speelblok ≠ sectie: geen ||-eis tussen @blok's.
                    pending_sectie = (rest, line_no, "blok")
                    current = None
            elif name in ALLOWED_DIRECTIVES:
                _validate_directive_value(name, rest, line_no, diagnostics)
                if name == "tekst" and parse_tekst_argument(rest) is not None:
                    pending_tekst_lines.append(line_no)
                elif name in SYSTEM_BREAK_DIRECTIVES and not rest:
                    pending_mscz_newline_lines.append((line_no, name))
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

        m = parse_regelidentifier(stripped)
        if not m:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-LINE",
                    f"regel hoort commentaar, directive of regelidentifier te zijn: {stripped[:40]!r}",
                    line_no,
                )
            )
            i += 1
            continue

        # Consume LSATB lines: #-commentaar mag ertussen; lege regel eindigt het systeem.
        system_lines: list[_RawLine] = []
        while i < n:
            s2 = lines[i].strip()
            if not s2:
                break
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
            raw_line = lines[i]
            lead = len(raw_line) - len(raw_line.lstrip())
            after = s2[rid.match_end :]
            content = after.lstrip()
            content_col0 = lead + rid.match_end + (len(after) - len(content))
            system_lines.append(
                _RawLine(
                    i + 1 + line_base,
                    rid.stem_id,
                    content,
                    ehm=rid.ehm,
                    is_lyrics=rid.is_lyrics,
                    content_col0=content_col0,
                    source_line=raw_line.rstrip("\r\n"),
                )
            )
            i += 1

        if not system_lines:
            i += 1
            continue

        markers = [rl.marker for rl in system_lines]
        identities = [rl.identity for rl in system_lines]
        if len(markers) != len(set(markers)):
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-MARKER-DUP",
                    f"dubbele stemidentifier in LSATB-systeem: {markers}",
                    system_lines[0].line_no,
                )
            )

        double_bar = _system_ends_with_double_bar(system_lines, diagnostics)
        system = _System(
            start_line=system_lines[0].line_no,
            markers=markers,
            lines={rl.marker: rl for rl in system_lines},
            ends_with_double_bar=double_bar,
            identities=identities,
        )
        pending_tekst_lines.clear()
        pending_mscz_newline_lines.clear()

        if current is None:
            if pending_sectie:
                sid, start, origin = pending_sectie
            else:
                sid, start, origin = None, system.start_line, None
            current = _Section(id=sid, start_line=start, origin=origin)
            sections.append(current)
            pending_sectie = None
        elif pending_sectie is not None:
            sid, start, origin = pending_sectie
            current = _Section(id=sid, start_line=start, origin=origin)
            sections.append(current)
            pending_sectie = None

        current.systems.append(system)
        # ``||`` sluit geen adresseerbare sectie; zie mvsa_parse.py.

    for tekst_line in pending_tekst_lines:
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-TEKST",
                "@tekst zonder volgend LSATB-systeem",
                tekst_line,
                severity="warning",
            )
        )
    for nl_line, nl_name in pending_mscz_newline_lines:
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-MSCZ-NEWLINE",
                f"@{nl_name} zonder volgend LSATB-systeem",
                nl_line,
                severity="warning",
            )
        )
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
    # EOF / fence-::: : open adresseerbare sectie stopt; geen IMPLICIT.
    return sections


# ---------------------------------------------------------------------------
# Directive values
# ---------------------------------------------------------------------------


def quoted_argument(rest: str) -> str | None:
    """De inhoud van een argument tussen quootjes, anders None."""
    m = QUOTED_ARG_RE.match(rest.strip())
    if not m:
        return None
    body = m.group(1) if m.group(1) is not None else m.group(2)
    return re.sub(r"\\(.)", r"\1", body)


def directive_argument(rest: str) -> str:
    """Argument van een ``@``-regel, met of zonder quootjes."""
    value = quoted_argument(rest)
    return rest.strip() if value is None else value.strip()


def parse_tempo_argument(rest: str) -> tuple[int, str | None] | None:
    """Parse ``@tempo``: BPM (1–999), optioneel een tempo-woord.

    Returns ``(bpm, label_or_none)`` or ``None`` if *rest* is ongeldig.
    Lege ``""`` telt als geen label.
    """
    value = quoted_argument(rest)
    m = TEMPO_RE.fullmatch((rest if value is None else value).strip())
    if not m:
        return None
    label = next((g for g in m.groups()[1:] if g is not None), None)
    if label is not None and not label.strip():
        label = None
    return int(m.group(1)), label


def parse_tekst_argument(rest: str) -> str | None:
    """Tekstargument (``@tekst``, ``@title``, …), met of zonder quootjes.

    Returns ``None`` bij een leeg argument of een ``"`` die niet gesloten is.
    """
    value = quoted_argument(rest)
    if value is not None:
        return value
    raw = rest.strip()
    if not raw or raw.startswith('"'):
        return None
    return raw


def _validate_directive_value(
    name: str, rest: str, line_no: int, diagnostics: list[MvsaDiagnostic]
) -> None:
    if name == "do":
        if not rest or not DO_RE.match(rest):
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-DO",
                    f"ongeldige @do-waarde {rest!r} (bv. F4, G4)",
                    line_no,
                )
            )
    elif name == "mode":
        if rest not in ALLOWED_MODES:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-MODE",
                    f"ongeldige @mode {rest!r} (major|minor)",
                    line_no,
                )
            )
    elif name == "oct":
        if not rest:
            diagnostics.append(
                MvsaDiagnostic("MVSA-OCT", "leeg @oct", line_no)
            )
            return
        for part in split_directive_assignments(rest):
            if not OCT_ASSIGN_RE.match(part):
                diagnostics.append(
                    MvsaDiagnostic(
                        "MVSA-OCT",
                        f"ongeldige @oct-toekenning {part!r} (bv. S=0 B=-1)",
                        line_no,
                    )
                )
            else:
                stem = part.split("=", 1)[0]
                if is_lyrics_stem(stem):
                    diagnostics.append(
                        MvsaDiagnostic(
                            "MVSA-OCT",
                            f"@oct verwacht een stem-id, niet lyrics-id {stem!r}",
                            line_no,
                        )
                    )
    elif name == "start":
        if not rest:
            diagnostics.append(
                MvsaDiagnostic("MVSA-START", "leeg @start", line_no)
            )
    elif name == "taal":
        unquoted = directive_argument(rest)
        if (
            unquoted in ALLOWED_TAAL_ARGS
            or is_lyrics_lang_code(unquoted)
            or looks_like_taal_assignments(unquoted)
        ):
            rest = unquoted
        if rest in ALLOWED_TAAL_ARGS or is_lyrics_lang_code(rest):
            return
        if looks_like_taal_assignments(rest):
            parts = split_directive_assignments(rest)
            if not parts:
                diagnostics.append(
                    MvsaDiagnostic("MVSA-TAAL", "leeg @taal", line_no)
                )
                return
            for part in parts:
                m = TAAL_ASSIGN_RE.match(part)
                if not m:
                    diagnostics.append(
                        MvsaDiagnostic(
                            "MVSA-TAAL",
                            f"ongeldige @taal-toekenning {part!r} "
                            f"(bv. Lap=aap Lus=noot of L=ksl L1=nl)",
                            line_no,
                        )
                    )
                    continue
                key = normalize_lyric_taal_key(m.group(1))
                if not is_lyrics_stem(key):
                    diagnostics.append(
                        MvsaDiagnostic(
                            "MVSA-TAAL",
                            f"@taal-toekenning verwacht lyrics-id "
                            f"(begint met L/l), niet {key!r}",
                            line_no,
                        )
                    )
            return
        if quoted_argument(rest) is None:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-TAAL",
                    f"ongeldige @taal {rest!r} "
                    f'(nl|ksl|auto, Lap=aap Lus=noot, of quoted string bv. @taal "nl")',
                    line_no,
                )
            )
    elif name == "tekst":
        if parse_tekst_argument(rest) is None:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-TEKST",
                    f"ongeldige @tekst-waarde {rest!r} "
                    f'(verwacht tekst, liefst tussen aanhalingstekens, '
                    f'bv. @tekst "P: …")',
                    line_no,
                )
            )
    elif name == "klank":
        if rest not in ALLOWED_KLANKEN:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-KLANK",
                    f"onbekende @klank {rest!r}; kies @klank koor of @klank piano",
                    line_no,
                )
            )
    elif name == "tempo":
        if parse_tempo_argument(rest) is None:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-TEMPO",
                    f"ongeldige @tempo-waarde {rest!r} "
                    f'(verwacht BPM 1–999, optioneel woord, bv. @tempo 72 '
                    f'of @tempo 72 "Andante")',
                    line_no,
                )
            )
    elif name in STRING_META_DIRECTIVES:
        if parse_tekst_argument(rest) is None:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-META",
                    f"ongeldige @{name}-waarde {rest!r} "
                    f'(verwacht tekst, liefst tussen aanhalingstekens, '
                    f'bv. @{name} "…")',
                    line_no,
                )
            )
    elif name in SYSTEM_BREAK_DIRECTIVES:
        if rest:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-MSCZ-NEWLINE",
                    f"@{name} neemt geen argumenten (kreeg {rest!r})",
                    line_no,
                )
            )
    # sectie / blok / speelplan: structuur + semantiek in parse_mvsa
    # (via merge in validate_mvsa_text).
    # sectie handled elsewhere

def _system_ends_with_double_bar(
    system_lines: list[_RawLine], diagnostics: list[MvsaDiagnostic]
) -> bool:
    """True als alle LSATB-regels op ``||`` / ``:||`` eindigen (blad/Coria)."""
    endings: list[str | None] = []
    for rl in system_lines:
        bars = _split_bars(rl.content)
        if not bars.segments and not bars.final_bar:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-BAR",
                    f"{rl.marker}: regel eindigt niet op een maatstreep",
                    rl.line_no,
                )
            )
            endings.append(None)
            continue
        if bars.trailing_text:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-BAR",
                    f"{rl.marker}: tekst na laatste maatstreep: {bars.trailing_text!r}",
                    rl.line_no,
                )
            )
        endings.append(bars.final_bar)

    if not endings or any(e is None for e in endings):
        return False
    if len(set(endings)) != 1:
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-BAR-SYNC",
                f"LSATB-regels eindigen niet met dezelfde streep: {endings}",
                system_lines[0].line_no,
            )
        )
    final = split_repeat_count(endings[0])[0]
    return final in ("||", ":||")


@dataclass
class _BarSplit:
    segments: list[str]  # measure contents (between bars)
    final_bar: str | None
    trailing_text: str
    bar_tokens: list[str]  # bare bar after each segment
    bar_anchors: list[str | None] = field(default_factory=list)
    # Streep vóór de eerste inhoudsmaat (``|: …`` zonder lege maat ervoor)
    leading_bar: str | None = None


def _bar_starts_at(content: str, index: int) -> str | None:
    for tok in _BAR_TOKENS:
        if content.startswith(tok, index):
            if tok in (":|", ":||"):
                aantal = _HERHAAL_AANTAL_RE.match(content, index + len(tok))
                if aantal:
                    return tok + aantal.group()
            return tok
    return None


def _read_bar_anchor(content: str, start: int) -> tuple[str | None, int]:
    """Read optional eindanker glued to a bar (no leading space).

    Returns ``(anchor, index_after)``. A bare bar (space or end) yields
    ``(None, start)``. Non-empty glued text is returned as-is; callers validate.
    """
    n = len(content)
    if start >= n or content[start].isspace():
        return None, start
    j = start
    while j < n and not content[j].isspace():
        if _bar_starts_at(content, j):
            break
        j += 1
    candidate = content[start:j]
    if not candidate:
        return None, start
    return candidate, j


def _split_bars(content: str) -> _BarSplit:
    segments: list[str] = []
    bar_tokens: list[str] = []
    bar_anchors: list[str | None] = []
    buf: list[str] = []
    i = 0
    n = len(content)
    while i < n:
        matched = _bar_starts_at(content, i)
        if matched:
            segments.append("".join(buf))
            buf = []
            bar_tokens.append(matched)
            i += len(matched)
            anchor, i = _read_bar_anchor(content, i)
            bar_anchors.append(anchor)
        else:
            buf.append(content[i])
            i += 1
    trailing = "".join(buf)
    # Leidende streep(en) zonder inhoud → geen lege maat; bewaar als leading_bar.
    leading_bar: str | None = None
    while segments and not segments[0].strip() and bar_tokens:
        leading_bar = bar_tokens[0]
        segments.pop(0)
        bar_tokens.pop(0)
        if bar_anchors:
            bar_anchors.pop(0)
    final_bar = bar_tokens[-1] if bar_tokens else None
    return _BarSplit(
        segments=segments,
        final_bar=final_bar,
        trailing_text=trailing.strip(),
        bar_tokens=bar_tokens,
        bar_anchors=bar_anchors,
        leading_bar=leading_bar,
    )


# ---------------------------------------------------------------------------
# Section / sync validation
# ---------------------------------------------------------------------------


def _validate_section(section: _Section, diagnostics: list[MvsaDiagnostic]) -> None:
    if not section.systems:
        return
    for system in section.systems:
        _validate_system_sync(system, diagnostics)
        _validate_system_height_tokens(system, diagnostics)
        _validate_system_l_marks(system, diagnostics)
        _validate_system_recite_interior_elms(system, diagnostics)
        # ``||`` midden in een sectie is normaal (dubbele maatstreep / Coria);
        # geen MVSA-SECTIE-EARLY meer — sectie eindigt alleen bij @sectie/EOF.


def _validate_system_sync(system: _System, diagnostics: list[MvsaDiagnostic]) -> None:
    # Split each line into measures; compare position slot-count sequences.
    per_marker: dict[str, list[list[int]]] = {}
    bar_counts: dict[str, int] = {}
    strepen: dict[str, list[str]] = {}

    for marker, rl in system.lines.items():
        split = _split_bars(rl.content)
        bar_counts[marker] = len(split.bar_tokens)
        strepen[marker] = split.bar_tokens
        measures: list[list[int]] = []
        is_lyrics = rl.is_lyrics or is_lyrics_stem(marker)
        for seg in split.segments:
            if is_lyrics:
                measures.append(_l_position_slots(seg))
            else:
                measures.append(_voice_position_slots(seg))
        per_marker[marker] = measures

    # Same number of barlines / measures
    if len(set(bar_counts.values())) != 1:
        diagnostics.append(
            MvsaDiagnostic(
                "MVSA-MEASURE-COUNT",
                f"ongelijk aantal maatstrepen in systeem: {bar_counts}",
                system.start_line,
            )
        )
        return

    for mi in range(next(iter(bar_counts.values()))):
        hier = {m: tokens[mi] for m, tokens in strepen.items()}
        aantallen = {split_repeat_count(t)[1] for t in hier.values()}
        if len(aantallen) > 1:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-HERHAAL",
                    f"maat {mi + 1} van dit systeem: niet op alle regels hetzelfde "
                    f"aantal herhalingen: {hier}",
                    system.start_line,
                )
            )
        elif any(n is not None and n < 2 for n in aantallen):
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-HERHAAL",
                    f"maat {mi + 1} van dit systeem: een herhaling is minstens 2x",
                    system.start_line,
                )
            )

    n_measures = next(iter(per_marker.values()))
    n = len(n_measures)
    markers = system.markers
    ref = markers[0]
    for mi in range(n):
        ref_slots = per_marker[ref][mi]
        for marker in markers[1:]:
            other = per_marker[marker][mi]
            if other != ref_slots:
                diagnostics.append(
                    MvsaDiagnostic(
                        "MVSA-SYNC",
                        f"maat {mi + 1}: {marker} slots {other} ≠ {ref} slots {ref_slots}",
                        system.lines[marker].line_no,
                    )
                )


# ---------------------------------------------------------------------------
# Position counting
# ---------------------------------------------------------------------------


def _voice_position_slots(measure: str) -> list[int]:
    from .mvsa_parse import split_voice_measure_tokens

    tokens = split_voice_measure_tokens(measure)
    return [
        max(1, token.count("&") + 1) if token else 0 for token in tokens if token
    ]


def _l_position_slots(measure: str) -> list[int]:
    """Return slot-count per lengte-positie in one L measure."""
    from .mvsa_parse import parse_l_positions

    return [max(1, len(p.elms)) if p.elms else 1 for p in parse_l_positions(measure)]


def _validate_system_height_tokens(
    system: _System, diagnostics: list[MvsaDiagnostic]
) -> None:
    """Reject L-ELMs and other non-pitch tokens on stem lines (MVSA-HOOGTE)."""
    from .mvsa_parse import is_valid_height_slot, parse_voice_positions

    for marker, rl in system.lines.items():
        if rl.is_lyrics or is_lyrics_stem(marker):
            continue
        split = _split_bars(rl.content)
        for mi, seg in enumerate(split.segments):
            for pi, vpos in enumerate(parse_voice_positions(seg)):
                for si, slot in enumerate(vpos.slots):
                    if is_valid_height_slot(slot):
                        continue
                    diagnostics.append(
                        MvsaDiagnostic(
                            "MVSA-HOOGTE",
                            f"{marker}: onbekende hoogte-token {slot!r} "
                            f"(maat {mi + 1}, positie {pi + 1}, slot {si + 1})",
                            rl.line_no,
                        )
                    )


def _validate_system_recite_interior_elms(
    system: _System, diagnostics: list[MvsaDiagnostic]
) -> None:
    """Geen duur-/melisma-ELM binnen ``(…)`` (``MVSA-RECITE-INTERIOR-ELM``)."""
    from .mvsa_parse import find_recite_interior_elms

    for marker, rl in system.lines.items():
        if not (rl.is_lyrics or is_lyrics_stem(marker)):
            continue
        # Offsets in ``rl.content``: segment start within the full L-content.
        content = rl.content
        split = _split_bars(content)
        seg_base = 0
        for mi, seg in enumerate(split.segments):
            # Locate this segment in ``content`` (bar-split drops bar tokens).
            found_at = content.find(seg, seg_base)
            if found_at < 0:
                found_at = seg_base
            seg_base = found_at + len(seg)
            i = 0
            n = len(seg)
            while i < n:
                if seg[i] != "(":
                    i += 1
                    continue
                open_at = i
                close = seg.find(")", i + 1)
                if close < 0:
                    interior = seg[i + 1 :]
                    i = n
                else:
                    interior = seg[i + 1 : close]
                    i = close + 1
                hits = find_recite_interior_elms(interior)
                if not hits:
                    continue
                for elm, interior_off in hits:
                    # 1-based kolom in de bronregel.
                    col0 = (
                        rl.content_col0
                        + found_at
                        + open_at
                        + 1
                        + interior_off
                    )
                    diagnostics.append(
                        MvsaDiagnostic(
                            "MVSA-RECITE-INTERIOR-ELM",
                            f"{marker}: maat {mi + 1}: duur-/melisma-ELM "
                            f"{elm!r} binnen recite-haakjes. "
                            f"Alle lettergrepen in `(…)` delen één duur; "
                            f"zet ELM ná `)` of haal de lettergreep uit de "
                            f"haakjes.",
                            rl.line_no,
                            column=col0 + 1,
                            source_line=rl.source_line or None,
                        )
                    )


def _validate_system_l_marks(
    system: _System, diagnostics: list[MvsaDiagnostic]
) -> None:
    """Controleer ``[…]``-uitvoeraanwijzingen op lyrics-regels (incl. wedges)."""
    from .mvsa_marks import lookup_mark, read_bracket_token

    for marker, rl in system.lines.items():
        if not (rl.is_lyrics or is_lyrics_stem(marker)):
            continue
        split = _split_bars(rl.content)
        wedge_stack: list[str] = []
        for mi, seg in enumerate(split.segments):
            seen_position = False
            pending_before: str | None = None
            i = 0
            n = len(seg)
            while i < n:
                if seg[i].isspace() or seg[i] in ",;:!?":
                    i += 1
                    continue
                if seg[i] == "[":
                    raw, j, err = read_bracket_token(seg, i)
                    if err == "unclosed":
                        diagnostics.append(
                            MvsaDiagnostic(
                                "MVSA-MARK",
                                f"{marker}: maat {mi + 1}: `[` zonder sluitende `]`",
                                rl.line_no,
                            )
                        )
                        return
                    assert raw is not None
                    spec = lookup_mark(raw)
                    if spec is None:
                        diagnostics.append(
                            MvsaDiagnostic(
                                "MVSA-MARK",
                                f"{marker}: maat {mi + 1}: onbekende "
                                f"uitvoeraanwijzing [{raw}]",
                                rl.line_no,
                            )
                        )
                    elif spec.attach == "after" and not seen_position:
                        diagnostics.append(
                            MvsaDiagnostic(
                                "MVSA-MARK",
                                f"{marker}: maat {mi + 1}: [{raw}] zonder "
                                f"voorafgaande lettergreep",
                                rl.line_no,
                            )
                        )
                    elif spec.attach == "before":
                        pending_before = raw
                    if spec is not None and spec.span_role == "start":
                        if wedge_stack:
                            diagnostics.append(
                                MvsaDiagnostic(
                                    "MVSA-MARK",
                                    f"{marker}: maat {mi + 1}: geneste "
                                    f"[{raw}] niet toegestaan",
                                    rl.line_no,
                                )
                            )
                        else:
                            wedge_stack.append(spec.kind)
                    elif spec is not None and spec.span_role == "stop":
                        if not wedge_stack or wedge_stack[-1] != spec.kind:
                            diagnostics.append(
                                MvsaDiagnostic(
                                    "MVSA-MARK",
                                    f"{marker}: maat {mi + 1}: [{raw}] zonder "
                                    f"passende start",
                                    rl.line_no,
                                )
                            )
                        else:
                            wedge_stack.pop()
                    i = j
                    continue
                if seg[i] == "(" or seg[i].isalpha() or seg[i] in "_~.-=":
                    seen_position = True
                    pending_before = None
                i += 1
            if pending_before is not None:
                diagnostics.append(
                    MvsaDiagnostic(
                        "MVSA-MARK",
                        f"{marker}: maat {mi + 1}: [{pending_before}] zonder "
                        f"volgende lettergreep",
                        rl.line_no,
                    )
                )
        if wedge_stack:
            diagnostics.append(
                MvsaDiagnostic(
                    "MVSA-MARK",
                    f"{marker}: open [{wedge_stack[-1]}] zonder stop",
                    rl.line_no,
                )
            )


# ---------------------------------------------------------------------------
# CLI helper
# ---------------------------------------------------------------------------


def format_diagnostic(d: MvsaDiagnostic, path: Path | None = None) -> str:
    """F1-F4: ``pad:regel:kolom: CODE``, uitleg ingesprongen, bronregel met ^."""
    from .cli_messages import path_label

    loc = f"{path_label(path)}:" if path else ""
    col = f"{d.column}:" if d.column is not None else ""
    severity = str(d.severity or "error").lower()
    soort = {"warning": " (waarschuwing)", "info": " (info)"}.get(severity, "")
    lines = [f"{loc}{d.line}:{col} {d.code}{soort}"]
    for regel in str(d.message).splitlines() or [""]:
        lines.append(f"  {regel}")
    if d.column is not None and d.source_line:
        lines.append(d.source_line)
        lines.append(" " * max(0, d.column - 1) + "^")
    return "\n".join(lines)
