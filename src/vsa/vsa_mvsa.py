"""VSA + template → schets-MVSA (T1–T7): mapper + emit + CLI-kern.

Canonieke implementatie van ``vsa mvsa``. Experimenteel onderzoekscript:
``examples/formule-tekst/scripts/fase_a_vsa_template.py`` (re-exports hieruit).

S in de afgeleide MVSA komt uit de VSA-noten (na geslaagde slot-match).
Overige stemmen uit de template (T2/T3). Schrijfoctaven: zie
``template_library.DEFAULT_VOICE_OCT`` (A=0 → F4, niet F5).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from .music import Pitch
from .mvsa_align import align_mvsa_text
from .mvsa_normalize import (
    format_abc_writing_oct,
    format_ehm,
    pitch_to_degree_and_chrom,
)
from .pitch_resolver import (
    PitchResolver,
    degree_to_pitch,
)
from .template_instance import (
    MappedNote,
    TemplateInstanceError,
    degree_pitch,
    map_vsa_to_template,
    midi_of,
)
from .template_library import (
    DEFAULT_OCT_LINE,
    DEFAULT_TEMPO_TROPAAR_KONDAK,
    DEFAULT_VOICE_OCT,
    ResolvedTemplate,
    TemplateLibraryError,
    list_templates_for_soort_toon,
    load_resolved_template,
    select_template_id,
)
from .vsa_comments import taal_directive_lines
from .vsa_stanzas import (
    SoftPhraseJoint,
    apply_phrase_separators,
    ensure_stanza_stars,
    extract_stanza_notes,
    soft_phrase_joints,
)
from .yaml_frontmatter import parse_vsa_frontmatter

# Schrijfoctaven synchroon met @oct-regel (T5 emit / Coria-MXL).
_VOICE_OCT = dict(DEFAULT_VOICE_OCT)

# Zichtbare banner bovenaan afgeleide MVSA (zelfde idee als MSCZ/MXL-import).
TEMPLATE_DERIVED_WARNING_BANNER = """\
#  ##########################################################################  #
#  #                                                                        #  #
#  #   WAARSCHUWING:                                                        #  #
#  #                                                                        #  #
#  #   DIT BESTAND IS AFGELEID UIT VSA + TEMPLATE EN IS EEN SCHETS.         #  #
#  #   CONTROLEER VÓÓR OPNAME IN DE CATALOGUS TEN MINSTE:                   #  #
#  #   - duren (halve noten ``_`` blijven eigen L-posities; recite = kwart) #  #
#  #   - melisma-slots (``_&_`` / ``~&~`` voor stem-sync; later samentrekken)#  #
#  #   - recite-haakjes, woordstreepjes, A/T/B t.o.v. S                     #  #
#  #   - eventuele regels hieronder met ``# WAARSCHUWING:``                 #  #
#  #                                                                        #  #
#  ##########################################################################  #\
"""


def format_emit_warnings(warnings: list[str]) -> list[str]:
    """Specifieke emit-waarschuwingen als commentaarregels."""
    if not warnings:
        return []
    lines = ["# --- specifieke waarschuwingen (emit) ---"]
    for w in warnings:
        lines.append(f"# WAARSCHUWING: {w}")
    lines.append("#")
    return lines


# Catalogusvelden uit de VSA → MVSA-frontmatter (T6). Playback (do/mode/tempo)
# hoort in ``@``-regels, niet hier. Volgorde: bij elkaar horende sleutels
# bij elkaar (``soort`` direct boven ``toon``; template-ids bij elkaar).
_EMIT_FRONTMATTER_KEYS = (
    "titel",
    "taal",
    "soort",
    "toon",
    "formule",
    "template",
    "template_opgegeven",
    "partituur",
    "bron",
    "gelegenheid",
    "gelegenheden",
    "zoektekst",
    "gebruikt-in",
    "corpus_id",
)

class _LiteralZoektekst(str):
    """Zoektekst als YAML literal block (``|``), frase per regel."""


def clean_emit_frontmatter(
    meta: dict[str, Any],
    *,
    template_id: str | None = None,
    template_opgegeven: str | None = None,
) -> str:
    """YAML-frontmatter voor schets-MVSA: catalogusvelden + formule-id (T6).

    Neemt nuttige VSA-frontmatter over (titel, soort, toon, taal, bron,
    gelegenheid, zoektekst, …). Geen ``do`` / ``mode`` / ``tempo`` (die
    staan in ``@``-regels vlak boven ``@oct``). ``template`` = feitelijk
    gebruikte formule-id (na alias/``same_as``); ``template_opgegeven``
    alleen als die afwijkt van ``template``.
    """
    if not meta and not template_id:
        return ""
    src = dict(meta or {})
    # Legacy aliassen → canonieke sleutels.
    if src.get("titel") in (None, "") and src.get("title") not in (None, ""):
        src["titel"] = src["title"]
    if src.get("soort") in (None, "") and src.get("genre") not in (None, ""):
        src["soort"] = src["genre"]
    if src.get("toon") in (None, "") and src.get("tone") not in (None, ""):
        src["toon"] = src["tone"]

    tid = str(template_id or src.get("template") or "").strip()
    asked = str(
        template_opgegeven
        if template_opgegeven is not None
        else (src.get("template_opgegeven") or "")
    ).strip()

    out: dict[str, Any] = {}
    for key in _EMIT_FRONTMATTER_KEYS:
        if key == "template":
            if tid:
                out["template"] = tid
            continue
        if key == "template_opgegeven":
            if asked and tid and asked != tid:
                out["template_opgegeven"] = asked
            continue
        val = src.get(key)
        if val is None or val == "":
            continue
        if isinstance(val, (list, dict)) and len(val) == 0:
            continue
        out[key] = val

    if not out:
        return ""

    zt = out.get("zoektekst")
    if isinstance(zt, str) and "\n" in zt:
        out["zoektekst"] = _LiteralZoektekst(zt.replace("\r\n", "\n").strip("\n"))

    try:
        import yaml
    except ImportError:
        lines = ["---"]
        for k, v in out.items():
            lines.append(f"{k}: {v}")
        lines.append("---")
        return "\n".join(lines)

    class _Dumper(yaml.SafeDumper):
        pass

    def _rep_lit(dumper: yaml.SafeDumper, data: _LiteralZoektekst) -> yaml.Node:
        return dumper.represent_scalar(
            "tag:yaml.org,2002:str", str(data), style="|"
        )

    _Dumper.add_representer(_LiteralZoektekst, _rep_lit)
    dumped = yaml.dump(
        out,
        Dumper=_Dumper,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
        width=1000,
    ).rstrip()
    return f"---\n{dumped}\n---"


def _frontmatter_template(meta: dict[str, Any]) -> str | None:
    """``template:`` uit de .vsa-frontmatter (leeg/afwezig → ``None``)."""
    tpl = meta.get("template")
    if tpl in (None, ""):
        return None
    return str(tpl).strip() or None


def cycle_length_for_emit(template: dict[str, Any]) -> int:
    """Aantal frasen in één template-cyclus (voor ``@sectie cyclus-1``)."""
    cycle = template.get("cycle")
    if isinstance(cycle, list) and cycle:
        return len(cycle)
    return 1


def emit_sections_enabled(template: dict[str, Any]) -> bool:
    """Drie ``@sectie``'s (cyclus-1 / herhaling / laatste); niet bij toon 3."""
    tone = template.get("tone")
    try:
        return int(tone) != 3
    except (TypeError, ValueError):
        return True


def section_id_for_phrase_index(
    index: int,
    phrase_ids: list[str],
    *,
    cycle_len: int,
    final_id: str = "laatste",
) -> str | None:
    """Sectie-id voor frase-index, of ``None`` als secties uit staan bij aanroep.

    - ``cyclus-1``: eerste cycle-lengte
    - ``herhaling``: daarna tot vóór ``final_id``
    - ``laatste``: frasen met id ``final_id`` (anders laatste frase)
    """
    n = len(phrase_ids)
    if n == 0 or index < 0 or index >= n:
        return None
    final_start = next(
        (i for i, pid in enumerate(phrase_ids) if pid == final_id),
        n - 1,
    )
    cl = max(1, int(cycle_len))
    if index < min(cl, final_start):
        return "cyclus-1"
    if index < final_start:
        return "herhaling"
    return "laatste"

@dataclass
class FileResult:
    file: str
    ok: bool
    phrases: int = 0
    phrase_ids: list[str] = field(default_factory=list)
    notes: int = 0
    s_identical: bool = False
    s_mismatch: int = 0
    optional_used: int = 0
    optional_skipped_phrases: int = 0
    anchors_shown: int = 0
    error: str = ""
    error_code: str = ""
    hint: str = ""
    issues: list[str] = field(default_factory=list)


def restore_vsa(raw: str) -> tuple[str, str]:
    fm_m = re.match(r"^(---\n.*?\n---\n)", raw, flags=re.S)
    fm = fm_m.group(1) if fm_m else ""
    rest = raw[len(fm) :]
    if "# === oorspronkelijke VSA" in rest:
        m = re.search(r"# === oorspronkelijke VSA[^\n]*\n(.*)\Z", rest, flags=re.S)
        if not m:
            raise ValueError("oorspronkelijke VSA-commentaar ontbreekt")
        lines = []
        for ln in m.group(1).splitlines():
            if ln.startswith("# "):
                lines.append(ln[2:])
            elif ln == "#":
                lines.append("")
            else:
                lines.append(ln)
        return fm, "\n".join(lines).strip() + "\n"
    if "# === nieuwe notatie" in rest or "# === afgeleide mvsa" in rest:
        body = re.split(r"\n# === ", rest, maxsplit=1)[0].strip() + "\n"
        return fm, body
    return fm, rest if rest.endswith("\n") else rest + "\n"


def pitch_token(p: Pitch) -> str:
    """Fallback wetenschappelijk a–g (tests/oude callers)."""
    alter = {0: "", 1: "#", -1: "b", 2: "##", -2: "bb"}.get(int(p.alter), "")
    if int(p.alter) == -1 and p.step == "B":
        return f"Bb{int(p.octave)}"
    return f"{p.step.lower()}{alter}{int(p.octave)}"


def elm_token(note: MappedNote) -> str:
    d = note.duration
    nt = getattr(d, "note_type", None) or getattr(d, "type", "quarter")
    dots = int(getattr(d, "dots", 0) or 0)
    if nt == "whole":
        base = "__"
    elif nt == "half":
        base = "_"
    elif nt == "eighth":
        # .mvsa: ``.`` = achtste, ``~`` = kwart (duration_model).
        base = "."
    elif nt == "16th":
        base = ".."
    else:
        base = ""  # quarter = default
    if dots == 1:
        base = (base or "~") + "."
    elif dots >= 2:
        base = (base or "_") + ".."
    return base


def _voice_pitch_obj(note: MappedNote, voice: str, *, do: str, mode: str) -> Pitch:
    # T2: VSA-melodiepitch op melody_voice (default S); overige uit template.
    mv = getattr(note, "melody_voice", None) or "S"
    if voice == mv:
        return note.s_pitch
    pitches = note.template_event.get("pitches") or {}
    if voice not in pitches:
        # Ontbrekende stem: herhaal melodiepitch (beter dan crashen in schets).
        return note.s_pitch
    return degree_pitch(str(pitches[voice]), do, mode)


def _continues_word(prev_syl: str, cur_syl: str) -> bool:
    return prev_syl in ("begin", "middle") and cur_syl in ("middle", "end")


def _escape_lyric_punct(core_with_elm: str, punct: str) -> str:
    """Zinspunt ``.`` escapen (`\\.`) zodat het geen ELM-duur wordt."""
    if not punct:
        return core_with_elm
    out = []
    for ch in punct:
        if ch == ".":
            out.append("\\.")
        else:
            out.append(ch)
    return core_with_elm + "".join(out)


def _lyric_core_and_punct(lyric: str) -> tuple[str, str]:
    m = re.match(r"^(.*?)([.,;:!?…]+)?$", lyric, flags=re.UNICODE)
    if not m:
        return lyric, ""
    return m.group(1) or "", m.group(2) or ""


@dataclass
class _LAtom:
    text: str
    syllabic: str  # laatste lettergreep (woorddoorloop ná dit atom)
    role: str
    first_syllabic: str = ""  # eerste lettergreep (woorddoorloop in dit atom)

    def __post_init__(self) -> None:
        if not self.first_syllabic:
            self.first_syllabic = self.syllabic


def _prefix_recite_word_continuation(recite_txt: str) -> str:
    """``(lijkt …)`` → ``(-lijkt …)``: soft ``-`` hoort ín de haakjes (T5).

    Geen wees-``-`` vóór ``(`` (dat breekt MVSA-SYNC na align). Hard ``=``
    idem: ``(=…)``.
    """
    if not recite_txt.startswith("(") or len(recite_txt) < 2:
        return recite_txt
    if recite_txt[1] in "-=":
        return recite_txt
    return f"(-{recite_txt[1:]}"


def _melisma_pitch_slot(
    pitches: list[Pitch],
    *,
    do_pitch: Pitch,
    intervals: list[int],
    schrijf_do: Pitch,
    prev_degree: int | None,
) -> tuple[str, int]:
    """Eén MVSA-hoogteslot; melisma → ``f&/&/`` (ag-vsa binnen ``&``)."""
    parts: list[str] = []
    deg = prev_degree
    for i, p in enumerate(pitches):
        if deg is None:
            parts.append(format_abc_writing_oct(p, schrijf_do))
        elif i > 0 and p == pitches[i - 1]:
            parts.append("-")
        else:
            parts.append(format_ehm(deg, p, do_pitch, intervals))
        deg, _ = pitch_to_degree_and_chrom(do_pitch, p, intervals)
    return "&".join(parts), deg  # type: ignore[return-value]


def _emit_voice_ag_vsa(
    note_groups: list[list[MappedNote]],
    voice: str,
    *,
    do: str,
    mode: str,
) -> str:
    """ag-vsa: eerste a–g t.o.v. @oct, daarna EHM, eindanker na ``|``."""
    resolver = PitchResolver.from_metadata({"do": do, "mode": mode})
    do_pitch = resolver._do
    intervals = resolver._intervals
    writing_oct = _VOICE_OCT.get(voice, 0)
    schrijf_do = degree_to_pitch(do_pitch, 7 * writing_oct, intervals)
    slots: list[str] = []
    prev_degree: int | None = None
    last_pitch: Pitch | None = None
    for group in note_groups:
        pitches = [_voice_pitch_obj(n, voice, do=do, mode=mode) for n in group]
        if (
            len(pitches) == 1
            and last_pitch is not None
            and pitches[0] == last_pitch
            and prev_degree is not None
        ):
            slots.append("-")
            last_pitch = pitches[0]
            continue
        slot, prev_degree = _melisma_pitch_slot(
            pitches,
            do_pitch=do_pitch,
            intervals=intervals,
            schrijf_do=schrijf_do,
            prev_degree=prev_degree,
        )
        slots.append(slot)
        last_pitch = pitches[-1]
    body = " ".join(slots)
    if last_pitch is None:
        return f"{body} |" if body else "|"
    return f"{body} |{format_abc_writing_oct(last_pitch, schrijf_do)}"


def _join_l_atoms(atoms: list[_LAtom]) -> str:
    """Lettergreepstreepjes; recite-atom heeft al ``(…)``.

    Woord over grens recite→cadens: ``)-heer``. Woord cadens→recite (of
    recite→recite): soft ``-`` **in** de volgende haakjes ``(-lijkt …)`` —
    geen wees-``-`` vóór ``(`` (T5 / MVSA-SYNC).
    """
    if not atoms:
        return ""
    parts: list[str] = []
    i = 0
    prev_end_syl: str | None = None
    while i < len(atoms):
        if atoms[i].role == "recite":
            recite_txt = atoms[i].text
            if prev_end_syl is not None and _continues_word(
                prev_end_syl, atoms[i].first_syllabic
            ):
                recite_txt = _prefix_recite_word_continuation(recite_txt)
            # Alleen non-recite-vervolg (``)-mach_``). Volgend recite krijgt
            # desnoods ``(-…`` via prev_end_syl hierboven — niet ``)-(``.
            j = i + 1
            if (
                j < len(atoms)
                and atoms[j].role != "recite"
                and _continues_word(atoms[i].syllabic, atoms[j].syllabic)
            ):
                cont = [atoms[j]]
                k = j + 1
                while (
                    k < len(atoms)
                    and atoms[k].role != "recite"
                    and _continues_word(
                        atoms[k - 1].syllabic, atoms[k].syllabic
                    )
                ):
                    cont.append(atoms[k])
                    k += 1
                if recite_txt.endswith(")"):
                    parts.append(
                        f"{recite_txt[:-1]})-{_hyphen_join_texts(cont)}"
                    )
                else:
                    parts.append(f"{recite_txt}-{_hyphen_join_texts(cont)}")
                prev_end_syl = cont[-1].syllabic
                i = k
            else:
                parts.append(recite_txt)
                prev_end_syl = atoms[i].syllabic
                i = j
            continue
        j = i + 1
        while j < len(atoms) and atoms[j].role != "recite":
            j += 1
        chunk = atoms[i:j]
        text = _hyphen_join_texts(chunk)
        if prev_end_syl is not None and _continues_word(
            prev_end_syl, chunk[0].first_syllabic
        ):
            # Cadens-vervolg ná eerdere cadens/recite zonder )-join-pad.
            if not text.startswith(("-", "=")):
                text = f"-{text}"
        parts.append(text)
        prev_end_syl = chunk[-1].syllabic
        i = j
    return " ".join(parts)


def _hyphen_join_texts(atoms: list[_LAtom]) -> str:
    if not atoms:
        return ""
    out = atoms[0].text
    for prev, cur in zip(atoms, atoms[1:]):
        if _continues_word(prev.syllabic, cur.syllabic):
            out += f"-{cur.text}"
        else:
            out += f" {cur.text}"
    return out


def _note_groups(notes: list[MappedNote]) -> list[list[MappedNote]]:
    """Melisma: lege lyrics plakken aan vorige lettergreep (zelfde template-role).

    Lege noten met een *andere* role horen niet stil bij de vorige lettergreep
    (die bleven anders aan recite kleven en verdwenen bij recite-collapse →
    f-bb-bb i.p.v. f + g&a op fi). Ze starten een eigen groep en worden in
    ``_attach_leading_empties`` aan de volgende tekstlettergreep gehangen.
    """
    raw: list[list[MappedNote]] = []
    i = 0
    while i < len(notes):
        head = notes[i]
        head_role = head.template_event.get("role")
        group = [head]
        j = i + 1
        while j < len(notes) and not (notes[j].lyric or "").strip():
            if notes[j].template_event.get("role") != head_role:
                break
            group.append(notes[j])
            j += 1
        raw.append(group)
        i = j
    return _attach_leading_empties(raw)


def _attach_leading_empties(
    groups: list[list[MappedNote]],
) -> list[list[MappedNote]]:
    """Lege kop-groepen → melisma op de volgende tekstlettergreep (na de tekst)."""
    out: list[list[MappedNote]] = []
    i = 0
    while i < len(groups):
        g = groups[i]
        if any((n.lyric or "").strip() for n in g):
            out.append(g)
            i += 1
            continue
        # Lege groep: zoek volgende tekstgroep
        if i + 1 < len(groups) and any(
            (n.lyric or "").strip() for n in groups[i + 1]
        ):
            nxt = groups[i + 1]
            text_i = next(
                k for k, n in enumerate(nxt) if (n.lyric or "").strip()
            )
            head = nxt[text_i]
            trailing = nxt[text_i + 1 :]
            out.append([head] + g + trailing)
            i += 2
            continue
        i += 1
    return out

def _collapse_recite_groups(
    groups: list[list[MappedNote]],
) -> list[list[MappedNote]]:
    """Template-recite → één groep; daarna same-pitch/duur-runs → recite."""
    out: list[list[MappedNote]] = []
    i = 0
    while i < len(groups):
        role = str(groups[i][0].template_event.get("role") or "")
        if role != "recite":
            out.append(groups[i])
            i += 1
            continue
        merged: list[MappedNote] = []
        while i < len(groups) and str(
            groups[i][0].template_event.get("role") or ""
        ) == "recite":
            merged.extend(groups[i])
            i += 1
        out.append(merged)
    return _merge_same_pitch_duration_as_recite(out)


def _note_pitch_dur_key(note: MappedNote) -> tuple:
    d = note.duration
    nt = getattr(d, "note_type", None) or getattr(d, "type", "quarter")
    dots = int(getattr(d, "dots", 0) or 0)
    return (midi_of(note.s_pitch), nt, dots)


def _group_pitch_dur_key(group: list[MappedNote]) -> tuple | None:
    """Sleutel voor same-pitch-recite; None = niet samenvoegen (melisma/wissel)."""
    text = [n for n in group if (n.lyric or "").strip()]
    if not text:
        return None
    # Melisma (lege noten met andere toon) → geen same-pitch-run.
    pitches = [n.s_pitch for n in group]
    if any(p != pitches[0] for p in pitches[1:]):
        return None
    keys = {_note_pitch_dur_key(n) for n in text}
    if len(keys) != 1:
        return None
    return next(iter(keys))


def _as_recite_notes(notes: list[MappedNote]) -> list[MappedNote]:
    """Zet role op recite zodat L-haakjes + één stemsloot volgen."""
    out: list[MappedNote] = []
    for n in notes:
        ev = dict(n.template_event)
        ev["role"] = "recite"
        out.append(replace(n, template_event=ev))
    return out


def _is_default_quarter_key(key: tuple) -> bool:
    """MVSA-recite = standaardduur per lettergreep; ELM in ``(…)`` bestaat niet."""
    _midi, nt, dots = key
    return nt == "quarter" and dots == 0


def _merge_same_pitch_duration_as_recite(
    groups: list[list[MappedNote]],
) -> list[list[MappedNote]]:
    """Opeenvolgende **kwart**lettergrepen opzelfde S-toon → één recite.

    Alleen default-kwart (geen ``_``/``_.``/…): in MVSA tellen ELMs binnen
    ``(…)`` niet — ``(Ljoe_-bov_)`` zou twee halve noten kwijtraken. Halve
    noten blijven dus eigen L-posities (``Ljoe_-bov_``).

    Dekt template-recite én open/cadens-runs (``van hun eer-…-ge``), en trekt
    een cadenslettergreep vóór recite mee (``heb``+``ben…`` → ``(heb-ben …)``).
    """
    out: list[list[MappedNote]] = []
    i = 0
    while i < len(groups):
        key = _group_pitch_dur_key(groups[i])
        if key is None or not _is_default_quarter_key(key):
            out.append(groups[i])
            i += 1
            continue
        run = [groups[i]]
        j = i + 1
        while j < len(groups) and _group_pitch_dur_key(groups[j]) == key:
            # Cadens + cadens op dezelfde kwart → géén recite-run.
            # Anders verdwijnt de inzet-hold (``e- -`` / ``ken-de`` / ``de wach``)
            # in ``(…)`` of raakt align een lettergreep kwijt.
            prev_role = str(run[-1][0].template_event.get("role") or "")
            next_role = str(groups[j][0].template_event.get("role") or "")
            if prev_role == "cadence" and next_role == "cadence":
                break
            run.append(groups[j])
            j += 1
        flat = [n for g in run for n in g]
        text_n = sum(1 for n in flat if (n.lyric or "").strip())
        had_recite = any(
            str(n.template_event.get("role") or "") == "recite" for n in flat
        )
        if text_n >= 2 or had_recite:
            out.append(_as_recite_notes(flat))
        else:
            out.append(groups[i])
            j = i + 1
        i = j
    return out


def collect_emit_warnings(
    phrase_id: str,
    notes: list[MappedNote],
    *,
    index: int,
) -> list[str]:
    """Hook voor specifieke emit-``# WAARSCHUWING:``-regels (T6).

    Geen actieve detecties meer: herhaalde melisma-ELM (``_&_`` / ``~&~``) is
    normaal bij stem-sync en hoort geen hint. Parameters blijven voor API-
    stabiliteit / toekomstige checks.
    """
    del phrase_id, notes, index
    return []


def _format_syllable_l(
    note: MappedNote,
    *,
    melisma_elms: list[str] | None = None,
    include_elm: bool = True,
) -> str:
    lyric = (note.lyric or "").strip() or "-"
    core, punct = _lyric_core_and_punct(lyric)
    elm = elm_token(note) if include_elm else ""
    if melisma_elms:
        body = core + (elm or "~") + "".join(f"&{e}" for e in melisma_elms)
    elif elm:
        body = f"{core}{elm}"
    else:
        body = core
    return _escape_lyric_punct(body, punct)


def _split_trailing_lyric_elm(lyric: str) -> tuple[str, str]:
    """``hoor_`` → (``hoor``, ``_``); leestekens blijven achter de lettergreep."""
    core, punct = _lyric_core_and_punct((lyric or "").strip())
    m = re.search(r"_+$", core)
    if not m:
        return (lyric or "").strip(), ""
    return core[: m.start()] + punct, m.group(0)


def _recite_l_text(notes: list[MappedNote]) -> str:
    """``(Al-le-lu-ia)`` — geen ELM in de haakjes (MVSA-eis); alleen tekst.

    Staat er in de VSA-tekst een ``_`` achter een recite-lettergreep
    (``…ver-hoor_``), dan hoort die ELM ná ``)``: ``(ver-hoor)_``. Alle
    lettergrepen in ``( )`` delen immers één duur.
    """
    bits: list[_LAtom] = []
    tail_elm = ""
    for n in notes:
        if not (n.lyric or "").strip():
            continue
        lyric, elm = _split_trailing_lyric_elm(n.lyric)
        tail_elm = elm  # alleen die van de laatste lettergreep telt
        if elm:
            n = replace(n, lyric=lyric)
        text = _format_syllable_l(n, include_elm=False)
        bits.append(_LAtom(text=text, syllabic=n.syllabic or "single", role="recite"))
    inner = _hyphen_join_texts(bits) if bits else "-"
    return f"({inner}){tail_elm}"


def _group_l_atom(group: list[MappedNote]) -> _LAtom:
    text_notes = [n for n in group if (n.lyric or "").strip()]
    head = text_notes[0] if text_notes else group[0]
    role = str(head.template_event.get("role") or "")
    first_syl = (text_notes[0].syllabic if text_notes else head.syllabic) or "single"
    if role == "recite":
        last_syl = "single"
        for n in reversed(group):
            if (n.lyric or "").strip():
                last_syl = n.syllabic or "single"
                break
        return _LAtom(
            text=_recite_l_text(group),
            syllabic=last_syl,
            role="recite",
            first_syllabic=first_syl,
        )
    melisma_elms: list[str] = []
    if text_notes:
        idx = group.index(text_notes[0])
        for n in group[idx + 1 :]:
            if (n.lyric or "").strip():
                break
            melisma_elms.append(elm_token(n) or "~")
        text = _format_syllable_l(
            text_notes[0], melisma_elms=melisma_elms or None
        )
        extra = text_notes[1:]
        if extra:
            bits = [
                _LAtom(
                    text=text,
                    syllabic=text_notes[0].syllabic or "single",
                    role=role,
                )
            ]
            for n in extra:
                bits.append(
                    _LAtom(
                        text=_format_syllable_l(n),
                        syllabic=n.syllabic or "single",
                        role=role,
                    )
                )
            text = _hyphen_join_texts(bits)
            last_syl = (extra[-1].syllabic or "single")
        else:
            last_syl = text_notes[0].syllabic or "single"
    else:
        text = "-"
        last_syl = head.syllabic or "single"
    return _LAtom(
        text=text,
        syllabic=last_syl,
        role=role,
        first_syllabic=first_syl,
    )


def _stem_groups_from_l_groups(
    groups: list[list[MappedNote]],
) -> list[list[MappedNote]]:
    """Recite → één toon (+ eventuele same-role melisma); anders hele groep."""
    stem_groups: list[list[MappedNote]] = []
    for g in groups:
        text_notes = [n for n in g if (n.lyric or "").strip()]
        head = text_notes[0] if text_notes else g[0]
        role = str(head.template_event.get("role") or "")
        if role == "recite":
            # Eerste tekstnoot + same-role lege melisma direct erna
            chunk = [head]
            idx = g.index(head)
            for n in g[idx + 1 :]:
                if (n.lyric or "").strip():
                    break
                if n.template_event.get("role") == "recite":
                    chunk.append(n)
                else:
                    break
            stem_groups.append(chunk)
        else:
            # Tekstkop + volgende lege melisma-noten (ook andere role = herplaatst)
            if not text_notes:
                stem_groups.append(g)
                continue
            idx = g.index(text_notes[0])
            chunk = [text_notes[0]]
            for n in g[idx + 1 :]:
                if (n.lyric or "").strip():
                    break
                chunk.append(n)
            # Overige tekstnoten in groep: aparte slots
            stem_groups.append(chunk)
            for n in text_notes[1:]:
                stem_groups.append([n])
    return stem_groups


def split_notes_by_source_line(
    notes: list[MappedNote],
) -> list[list[MappedNote]]:
    """Splits één frase in maat-chunks op VSA-print-wraps (T6).

    Ingesprongen vervolgregels horen bij **dezelfde** template-frase, maar
    krijgen elk een eigen MVSA-maat — analoog aan hoe ``vsa svg`` fysieke
    bronregels als aparte regels tekent. ``source_line == 0`` (synthetische
    of handmatige noten) blijft bij de lopende chunk.
    """
    if not notes:
        return []
    known = [n.source_line for n in notes if n.source_line > 0]
    if len(set(known)) <= 1:
        return [notes]
    chunks: list[list[MappedNote]] = []
    current: list[MappedNote] = []
    current_line: int | None = None
    for n in notes:
        line = n.source_line
        if not current:
            current = [n]
            current_line = line if line > 0 else None
            continue
        if line <= 0 or (current_line is not None and line == current_line):
            current.append(n)
            continue
        if current_line is None:
            current.append(n)
            current_line = line
            continue
        chunks.append(current)
        current = [n]
        current_line = line
    if current:
        chunks.append(current)
    return chunks


def emit_mvsa_block(
    phrase_id: str,
    notes: list[MappedNote],
    *,
    do: str,
    mode: str,
    index: int,
    total: int,
    warnings: list[str] | None = None,
) -> str:
    """Schrijf één systeem (L + SATB), zonder ``@blok`` / speelplan.

    Optioneel: append detectie-waarschuwingen aan ``warnings``.
    ``phrase_id`` / ``total`` blijven voor waarschuwingsteksten (T6).
    """
    _ = total
    if warnings is not None:
        warnings.extend(
            collect_emit_warnings(phrase_id, notes, index=index)
        )
    groups = _collapse_recite_groups(_note_groups(notes))
    atoms = [_group_l_atom(g) for g in groups]
    l_line = _join_l_atoms(atoms)
    stem_groups = _stem_groups_from_l_groups(groups)
    block = "\n".join(
        [
            f"L: {l_line} |",
            f"S: {_emit_voice_ag_vsa(stem_groups, 'S', do=do, mode=mode)}",
            f"A: {_emit_voice_ag_vsa(stem_groups, 'A', do=do, mode=mode)}",
            f"T: {_emit_voice_ag_vsa(stem_groups, 'T', do=do, mode=mode)}",
            f"B: {_emit_voice_ag_vsa(stem_groups, 'B', do=do, mode=mode)}",
        ]
    )
    # Kolom-align binnen dit systeem (L/S/A/T/B).
    aligned = align_mvsa_text(
        "\n".join(
            [
                "@do F4",
                "@mode major",
                DEFAULT_OCT_LINE,
                "",
                block,
            ]
        )
    )
    # Strip de tijdelijke header terug naar alleen L/S/A/T/B.
    lines = aligned.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("L:"))
    return "\n".join(lines[start:])


def emit_mapped_document(
    mapped: list[tuple[str, list[MappedNote]]],
    *,
    do: str,
    mode: str,
    title: str,
    source_path: str,
    template_path: str,
    frontmatter: str = "",
    vsa_body_comment: str = "",
    tempo: int | None = DEFAULT_TEMPO_TROPAAR_KONDAK,
    oct_line: str = DEFAULT_OCT_LINE,
    cycle_len: int = 1,
    with_sections: bool = True,
    final_id: str = "laatste",
    taal_lines: list[tuple[int, str | None]] | None = None,
) -> tuple[str, list[str]]:
    """Volledige MVSA-tekst (T6): commentaar + @-kop + systemen, geen speelplan.

    Secties ``cyclus-1`` / ``herhaling`` / ``laatste`` wanneer
    ``with_sections`` (standaard; uit voor toon 3). Print-wraps binnen
    één frase → meerdere maten (systemen) onder dezelfde sectie.
    ``taal_lines`` (regelnummer, code van ``@taal`` in de VSA): een
    taalwissel komt als ``@taal``-regel vóór het systeem waar die begint.
    """
    warnings: list[str] = []
    n = len(mapped)
    phrase_ids = [pid for pid, _ in mapped]
    # (phrase_index_0based, system_text, taal) — wrap-chunks delen de frase-index.
    systems: list[tuple[int, str, str | None]] = []
    taal: str | None = None
    for i, (pid, notes) in enumerate(mapped, start=1):
        chunks = split_notes_by_source_line(notes)
        for ci, chunk in enumerate(chunks):
            # Waarschuwingen één keer per frase (niet per wrap-maat).
            warn_sink = warnings if ci == 0 else None
            # Een ``@taal``-regel staat altijd tussen twee bronregels, dus een
            # maat (één bronregel) heeft één taal.
            line = next((m.source_line for m in chunk if m.source_line > 0), 0)
            if line:
                taal = None
                for mark_line, code in taal_lines or []:
                    if mark_line < line:
                        taal = code
            systems.append(
                (
                    i - 1,
                    emit_mvsa_block(
                        pid,
                        chunk,
                        do=do,
                        mode=mode,
                        index=i,
                        total=n,
                        warnings=warn_sink,
                    ),
                    taal,
                )
            )
    parts: list[str] = []
    if frontmatter.strip():
        parts.append(frontmatter.rstrip())
        parts.append("")
    if vsa_body_comment.strip():
        parts.append("# === oorspronkelijke VSA (commentaar) ===")
        parts.append(vsa_body_comment.rstrip())
        parts.append("")
    parts.append("# === afgeleide mvsa (VSA + template) ===")
    parts.append(f"# bron: {source_path}")
    parts.append(f"# template: {template_path}")
    parts.append("# Notatie: ag-vsa; recite = template-kwart óf same-pitch-kwart-run.")
    parts.extend(TEMPLATE_DERIVED_WARNING_BANNER.splitlines())
    parts.extend(format_emit_warnings(warnings))
    if title:
        parts.append(f'@title "{title}"')
    parts.append(f"@do {do}")
    parts.append(f"@mode {mode}")
    # T2: een andere melodiestem dan S hoort in de bron te staan.
    melody = next((n.melody_voice for _, notes in mapped for n in notes), "S")
    if melody != "S":
        parts.append(f"@melodie {melody}")
    if tempo is not None:
        parts.append(f"@tempo {tempo}")
    parts.append(oct_line)
    parts.append("")

    prev_section: str | None = None
    prev_taal: str | None = None
    for phrase_i, system, system_taal in systems:
        if with_sections:
            sec = section_id_for_phrase_index(
                phrase_i,
                phrase_ids,
                cycle_len=cycle_len,
                final_id=final_id,
            )
            if sec and sec != prev_section:
                parts.append(f"@sectie {sec}")
                prev_section = sec
        if system_taal != prev_taal:
            parts.append(f"@taal {system_taal or 'auto'}")
            prev_taal = system_taal
        parts.append(system)
        parts.append("")
    return "\n".join(parts).rstrip() + "\n", warnings


def analyze_mapped(
    mapped: list[tuple[str, list[MappedNote]]],
    vsa_text: str,
    *,
    do: str,
    mode: str,
) -> tuple[list[str], FileResult]:
    stanzas = extract_stanza_notes(vsa_text, metadata={"do": do, "mode": mode})
    lines: list[str] = []
    s_mis = 0
    total_notes = 0
    opt_used = 0
    opt_skip_ph = 0
    anchors = 0
    for (pid, notes), stanza in zip(mapped, stanzas, strict=True):
        lines.append(f"### Frase → template `{pid}` ({len(notes)} noten)")
        vsa_pitches = [str(n.pitch) for n in stanza]
        der_pitches = [str(n.s_pitch) for n in notes]
        lines.append(f"- VSA S ({len(vsa_pitches)}): {' '.join(vsa_pitches)}")
        lines.append(f"- MVSA S ({len(der_pitches)}): {' '.join(der_pitches)}")
        if vsa_pitches == der_pitches:
            lines.append("- S-hoogtes: IDENTIEK (verwacht: S komt uit VSA na slot-match)")
        else:
            # kan gebeuren bij melisma-split vs lyric merge
            lines.append("- S-hoogtes: VERSCHIL in lengte/volgorde t.o.v. extract_stanza_notes")
            for i, (a, b) in enumerate(zip(vsa_pitches, der_pitches)):
                if a != b:
                    s_mis += 1
                    if s_mis <= 8:
                        lines.append(f"  [{i}] VSA={a} MVSA={b}")
            s_mis += abs(len(vsa_pitches) - len(der_pitches))
        roles = [n.template_event.get("role") for n in notes]
        lines.append(f"- roles: {roles}")
        used_opt = [n for n in notes if n.template_event.get("optional")]
        if used_opt:
            opt_used += len(used_opt)
            lines.append(f"- optional slots GEBRUIKT: {len(used_opt)}")
        else:
            # phrase 2 often skips — detect if phrase has optional in template
            if pid == "2":
                opt_skip_ph += 1
                lines.append("- optional link: overgeslagen (geen optional in instance)")
        for n in notes:
            if n.show_anchor and n.template_event.get("anchor"):
                anchors += 1
                lines.append(
                    f"- anker {n.template_event.get('anchor')} op {n.lyric!r} "
                    f"(S={n.s_pitch})"
                )
        total_notes += len(notes)
        lines.append("")

    identical = s_mis == 0 and total_notes > 0
    # also require equal counts
    if sum(len(s) for s in stanzas) != total_notes:
        identical = False
    fr = FileResult(
        file="",
        ok=True,
        phrases=len(mapped),
        phrase_ids=[p for p, _ in mapped],
        notes=total_notes,
        s_identical=identical,
        s_mismatch=s_mis,
        optional_used=opt_used,
        optional_skipped_phrases=opt_skip_ph,
        anchors_shown=anchors,
    )
    return lines, fr


@dataclass
class VsaMvsaResult:
    """Resultaat van ``convert_vsa_to_mvsa`` (T1–T7)."""

    text: str
    warnings: list[str]
    resolved: ResolvedTemplate
    phrase_ids: list[str]
    source_path: Path
    output_path: Path | None = None


def _tempo_from_meta(meta: dict[str, Any]) -> int:
    """VSA-frontmatter-tempo wordt genegeerd voor tropaar/kondak-schetsen.

    Canonieke default: ``DEFAULT_TEMPO_TROPAAR_KONDAK`` (180). Alleen
    expliciet ``convert_vsa_to_mvsa(..., tempo=…)`` / ``--tempo`` wijkt af.
    ``meta`` blijft in de signatuur voor call-site-compatibiliteit.
    """
    del meta
    return DEFAULT_TEMPO_TROPAAR_KONDAK


def _vsa_body_as_comment(body: str) -> str:
    lines: list[str] = []
    for ln in body.strip().splitlines():
        if not ln.strip():
            lines.append("#")
        elif ln.startswith("#"):
            lines.append(f"# {ln}")
        else:
            lines.append(f"# {ln}")
    return "\n".join(lines)


def find_fitting_alternate_templates(
    vsa_text: str,
    *,
    failed: ResolvedTemplate,
    soort: str | None,
    toon: int | str | None,
    library_root: Path | None = None,
    melody_voice: str = "S",
    source_name: str = "",
) -> list[str]:
    """Andere formules voor dezelfde soort+toon die wél mappen (T4-suggestie).

    Schrijft niets. Slaat kandidaten over met dezelfde formule-id als
    ``failed`` (bijv. tropaar↔kondak via ``same_as``).
    """
    soort_s = (soort or "").strip().lower() or None
    if not soort_s or toon in (None, ""):
        return []
    candidates = list_templates_for_soort_toon(
        soort_s, toon, library_root=library_root
    )
    failed_ids = {
        failed.canonical_id,
        failed.formula_id,
        failed.requested_id,
    }
    if failed.requested_raw:
        failed_ids.add(failed.requested_raw)
    fitting: list[str] = []
    for cand in candidates:
        if cand in failed_ids:
            continue
        try:
            alt = load_resolved_template(cand, library_root=library_root)
        except TemplateLibraryError:
            continue
        if alt.formula_id in failed_ids or alt.canonical_id in failed_ids:
            continue
        try:
            map_vsa_to_template(
                alt.doc,
                vsa_text,
                source=source_name or "vsa",
                melody_voice=melody_voice,
            )
        except TemplateInstanceError:
            continue
        fitting.append(alt.canonical_id)
    return fitting


def format_alternate_template_hint(
    *,
    failed_id: str,
    fitting: list[str],
    source: Path | str,
) -> str:
    """Beheerderstekst: welke formule wél past + kopieerbaar ``vsa mvsa``-commando."""
    if not fitting:
        return ""
    src = Path(source)
    # Leesbaar pad; quotes als er spaties inzitten.
    src_s = str(src)
    if " " in src_s:
        src_s = f'"{src_s}"'
    lines = [
        f"De gekozen formule {failed_id} past niet op deze VSA.",
        f"Deze VSA past wél op: {', '.join(fitting)}.",
        "Opnieuw proberen:",
    ]
    for tid in fitting:
        lines.append(f"  vsa mvsa {src_s} --template {tid}")
    return "\n".join(lines)


@dataclass(frozen=True)
class PhraseSeparatorFix:
    """Werkende gok: ontbrekende `*`/`**` op één of meer soft joints."""

    edits: dict[int, str]
    joints: tuple[SoftPhraseJoint, ...]
    phrase_ids: tuple[str, ...]


def _phrase_separator_candidates(
    joints: list[SoftPhraseJoint],
) -> list[dict[int, str]]:
    """Kleine zoekruimte: eerst één joint, daarna paren (max 3 joints)."""
    if not joints:
        return []
    limited = joints[:3]
    out: list[dict[int, str]] = []
    # Laatste soft joint: ** eerst (vaak vóór slotfrase); elders * eerst.
    last_i = limited[-1].line_index
    for j in reversed(limited):
        markers = ("**", "*") if j.line_index == last_i else ("*", "**")
        for mark in markers:
            out.append({j.line_index: mark})
    if len(limited) >= 2:
        a, b = limited[-2], limited[-1]
        out.append({a.line_index: "*", b.line_index: "**"})
        out.append({a.line_index: "*", b.line_index: "*"})
    # Uniek houden, volgorde bewaren.
    seen: set[tuple[tuple[int, str], ...]] = set()
    unique: list[dict[int, str]] = []
    for edits in out:
        key = tuple(sorted(edits.items()))
        if key in seen:
            continue
        seen.add(key)
        unique.append(edits)
    return unique


def find_fitting_phrase_separator_fix(
    *,
    frontmatter: str,
    body: str,
    template: dict[str, Any],
    melody_voice: str = "S",
    source_name: str = "vsa",
) -> PhraseSeparatorFix | None:
    """T4: gok ontbrekende frasescheiders; return eerste edit die wél mappt.

    Geen stille auto-fix van het bronbestand — alleen diagnose voor de Hint.
    """
    joints = soft_phrase_joints(body)
    if not joints:
        return None
    joint_by_idx = {j.line_index: j for j in joints}
    for edits in _phrase_separator_candidates(joints):
        trial_body = apply_phrase_separators(body, edits)
        norm_body, _ = ensure_stanza_stars(trial_body)
        trial_text = frontmatter + norm_body
        try:
            mapped = map_vsa_to_template(
                template,
                trial_text,
                source=source_name,
                melody_voice=melody_voice,
            )
        except TemplateInstanceError:
            continue
        used: list[SoftPhraseJoint] = []
        for idx, mark in sorted(edits.items()):
            base = joint_by_idx.get(idx)
            if base is None:
                continue
            used.append(
                SoftPhraseJoint(
                    line_index=idx,
                    line_text=f"{base.line_text.rstrip()} {mark}",
                )
            )
        return PhraseSeparatorFix(
            edits=dict(edits),
            joints=tuple(used),
            phrase_ids=tuple(pid for pid, _ in mapped),
        )
    return None


def format_phrase_separator_hint(fix: PhraseSeparatorFix) -> str:
    """Beheerderstekst: ontbrekende `*`/`**` + werkende regel(s)."""
    if not fix.joints:
        return ""
    n = len(fix.phrase_ids)
    ids = ", ".join(fix.phrase_ids) if fix.phrase_ids else "—"
    lines = [
        "Waarschijnlijk ontbreekt een frasescheiding (`*` of `**`) tussen "
        "twee regels die nu als één frase worden gelezen.",
        f"Met deze wijziging paste de mapping wél ({n} frasen: {ids}):",
    ]
    for joint in fix.joints:
        lines.append(f"  {joint.line_text}")
    marks = sorted({m for m in fix.edits.values()})
    if marks == ["**"]:
        lines.append(
            "Zet `**` (sterke scheiding, vaak vóór de slotfrase) aan het "
            "eind van die regel in het .vsa-bestand."
        )
    elif marks == ["*"]:
        lines.append(
            "Zet `*` (frasescheiding) aan het eind van die regel in het "
            ".vsa-bestand."
        )
    else:
        lines.append(
            "Zet de getoonde `*` / `**` aan het eind van die regel(s) in "
            "het .vsa-bestand."
        )
    return "\n".join(lines)


def find_fitting_dedent_fix(
    *,
    frontmatter: str,
    body: str,
    template: dict[str, Any],
    melody_voice: str = "S",
    source_name: str = "vsa",
) -> list[int] | None:
    """T4: past de formule wél als geen enkele regel inspringt?

    Retour: bestandsregelnummers van de ingesprongen muziekregels, anders
    ``None``. Alleen diagnose; het bronbestand blijft ongemoeid.
    """
    zonder_commentaar = re.sub(
        r"<!--.*?-->", lambda m: "\n" * m.group().count("\n"), body, flags=re.S
    )
    offset = frontmatter.count("\n")
    regels = [
        offset + nr
        for nr, regel in enumerate(zonder_commentaar.split("\n"), 1)
        if regel[:1] in (" ", "\t") and regel.strip()
    ]
    if not regels:
        return None
    norm_body, _ = ensure_stanza_stars(re.sub(r"(?m)^[ \t]+", "", body))
    try:
        map_vsa_to_template(
            template,
            frontmatter + norm_body,
            source=source_name,
            melody_voice=melody_voice,
        )
    except TemplateInstanceError:
        return None
    return regels


def format_dedent_hint(regels: list[int]) -> str:
    """Beheerderstekst: welke regels inspringen en wat dat betekent."""
    if len(regels) > 2 and regels[-1] - regels[0] == len(regels) - 1:
        welke = f"Regel {regels[0]} t/m {regels[-1]} beginnen"
    elif len(regels) > 1:
        eerder = ", ".join(str(r) for r in regels[:-1])
        welke = f"Regel {eerder} en {regels[-1]} beginnen"
    else:
        welke = f"Regel {regels[0]} begint"
    return (
        f"{welke} met spaties. Een regel die inspringt hoort bij dezelfde "
        "frase als de regel erboven.\n"
        "Zonder die spaties past de formule wel: haal ze aan het begin van "
        "de regel weg."
    )


def default_vsa_mvsa_output(source: Path | str) -> Path:
    """Default-uitvoerpad: ``lied.vsa`` → ``lied.vsa.mvsa`` (stem.brontype.doeltype)."""
    src = Path(source)
    return src.with_name(f"{src.name}.mvsa")


def convert_vsa_to_mvsa(
    source: Path | str,
    *,
    template: str | None = None,
    library_root: Path | None = None,
    melody_voice: str = "S",
    output: Path | str | None = None,
    write: bool = False,
    include_frontmatter: bool = True,
    include_vsa_comment: bool = True,
    tempo: int | None = None,
) -> VsaMvsaResult:
    """VSA + library-template → schets-MVSA-tekst (T1–T7).

    ``template``: canonieke id of alias (CLI ``--template``). Zonder
    expliciete keuze: templates zoeken op ``formule``+``toon`` als
    ``formule`` in de VSA staat, anders ``soort``+``toon`` (T1);
    ontbrekend → harde fout; één → gebruiken; meerdere → bestaande
    uitvoer-``.mvsa`` of bron/leaf. Geen stille Hemelum-default.
    """
    src = Path(source)
    if not src.is_file():
        raise FileNotFoundError(f"VSA-bron niet gevonden: {src}")
    if src.suffix.lower() != ".vsa":
        raise TemplateLibraryError(
            f"verwacht .vsa, kreeg {src.suffix!r}",
            code="VSA-MVSA-EXT",
        )

    raw = src.read_text(encoding="utf-8")
    fm, body = restore_vsa(raw)
    meta, _ = parse_vsa_frontmatter(fm + body)
    norm_body, _ = ensure_stanza_stars(body)
    vsa_text = fm + norm_body

    out_path: Path | None = None
    if output is not None:
        out_path = Path(output)
    elif write:
        out_path = default_vsa_mvsa_output(src)

    bron_u = None
    bron = meta.get("bron")
    if isinstance(bron, dict):
        bron_u = bron.get("uitgangspunt")
    elif isinstance(bron, str):
        bron_u = bron

    liturgische_soort = meta.get("soort") or meta.get("genre")
    formule_meta = meta.get("formule")
    tpl_name = select_template_id(
        soort=liturgische_soort,
        toon=meta.get("toon") or meta.get("tone"),
        formule=str(formule_meta) if formule_meta not in (None, "") else None,
        bron=str(bron_u) if bron_u else None,
        path=src,
        output=out_path,
        library_root=library_root,
        # CLI ``--template`` wint; anders geldt ``template:`` uit de .vsa-frontmatter
        # (de auteur heeft de formule dan zelf gekozen), vóór automatische selectie.
        explicit=template or _frontmatter_template(meta),
    )

    resolved = load_resolved_template(tpl_name, library_root=library_root)

    try:
        mapped = map_vsa_to_template(
            resolved.doc,
            vsa_text,
            source=src.name,
            melody_voice=melody_voice,
        )
    except TemplateInstanceError as exc:
        # T4: harde fout blijft; eerst frasescheiding gokken, dan andere formules.
        hint_parts: list[str] = []
        base_hint = (exc.hint_nl or "").rstrip()
        if base_hint:
            hint_parts.append(base_hint)

        dedent = find_fitting_dedent_fix(
            frontmatter=fm,
            body=body,
            template=resolved.doc,
            melody_voice=melody_voice,
            source_name=src.name,
        )
        if dedent is not None:
            # Dit is de oorzaak; andere adviezen leiden dan alleen maar af.
            raise TemplateInstanceError(
                exc.message_nl,
                code=exc.code,
                hint_nl=format_dedent_hint(dedent),
                source=exc.source or str(src),
                line=exc.line,
                column=exc.column,
                phrase_id=exc.phrase_id,
                lyric=exc.lyric,
                note_index=exc.note_index,
            ) from exc

        sep_fix = find_fitting_phrase_separator_fix(
            frontmatter=fm,
            body=norm_body,
            template=resolved.doc,
            melody_voice=melody_voice,
            source_name=src.name,
        )
        if sep_fix is not None:
            sep_hint = format_phrase_separator_hint(sep_fix)
            if sep_hint:
                hint_parts.append(sep_hint)

        alt_soort = (
            str(formule_meta).strip().lower()
            if formule_meta not in (None, "")
            else liturgische_soort
        )
        # Volledige formule-id: geen zinvolle «andere soort»-suggestie.
        if alt_soort and "-toon-" in str(alt_soort):
            alt_soort = liturgische_soort
        fitting = find_fitting_alternate_templates(
            vsa_text,
            failed=resolved,
            soort=alt_soort,
            toon=meta.get("toon") or meta.get("tone"),
            library_root=library_root,
            melody_voice=melody_voice,
            source_name=src.name,
        )
        alt_hint = format_alternate_template_hint(
            failed_id=resolved.canonical_id,
            fitting=fitting,
            source=src,
        )
        if alt_hint:
            hint_parts.append(alt_hint)

        if len(hint_parts) > (1 if base_hint else 0):
            raise TemplateInstanceError(
                exc.message_nl,
                code=exc.code,
                hint_nl="\n".join(hint_parts).strip(),
                source=exc.source or str(src),
                line=exc.line,
                column=exc.column,
                phrase_id=exc.phrase_id,
                lyric=exc.lyric,
                note_index=exc.note_index,
            ) from exc
        raise

    title = meta.get("title") or meta.get("titel") or src.stem
    if tempo is None:
        tempo_i = _tempo_from_meta(meta)
    else:
        tempo_i = int(tempo)

    if resolved.formula_id != resolved.canonical_id:
        tpl_label = (
            f"{resolved.path.parent.name}/template.yaml "
            f"({resolved.canonical_id} -> formule {resolved.formula_id})"
        )
    else:
        tpl_label = (
            f"{resolved.path.parent.name}/template.yaml "
            f"({resolved.canonical_id})"
        )

    vo = resolved.doc.get("voice_oct") or DEFAULT_VOICE_OCT
    oct_vals = {
        "S": int(vo.get("S", 0)),
        "A": int(vo.get("A", 0)),
        "T": int(vo.get("T", -1)),
        "B": int(vo.get("B", -1)),
    }
    oct_line = (
        f"@oct S={oct_vals['S']} A={oct_vals['A']} "
        f"T={oct_vals['T']} B={oct_vals['B']}"
    )
    # Schrijfoctaven voor ag-vsa-tokens (T5) volgen template voice_oct.
    _VOICE_OCT.clear()
    _VOICE_OCT.update(oct_vals)

    # resolved.doc is al de formule (same_as samengevoegd) — cycle/tone/final.
    formula = resolved.doc
    fm_out = ""
    if include_frontmatter:
        # Feitelijk = formule met frasen; opgegeven = ruwe CLI/FM/infer-string.
        asked = resolved.requested_raw or tpl_name
        fm_out = clean_emit_frontmatter(
            meta,
            template_id=resolved.formula_id,
            template_opgegeven=str(asked) if asked else None,
        )
    text, warnings = emit_mapped_document(
        mapped,
        do=str(formula["do"]),
        mode=str(formula.get("mode", "major")),
        title=str(title),
        source_path=str(src).replace("\\", "/"),
        template_path=tpl_label,
        frontmatter=fm_out,
        vsa_body_comment=(
            _vsa_body_as_comment(body) if include_vsa_comment else ""
        ),
        tempo=tempo_i,
        oct_line=oct_line,
        cycle_len=cycle_length_for_emit(formula),
        with_sections=emit_sections_enabled(formula),
        final_id=str(formula.get("final") or "laatste"),
        taal_lines=taal_directive_lines(vsa_text),
    )
    if include_frontmatter:
        from .taal import voeg_taal_toe

        text = voeg_taal_toe(text, ".mvsa")

    if write and out_path is not None:
        # Atomisch schrijven: bestaande ``.vsa.mvsa`` (met template:) blijft
        # staan tot de nieuwe inhoud klaar is — nodig voor T1-disambiguatie
        # bij een volgende products-run.
        out_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = out_path.with_name(out_path.name + ".tmp")
        try:
            tmp.write_text(text, encoding="utf-8", newline="\n")
            tmp.replace(out_path)
        finally:
            if tmp.is_file():
                tmp.unlink(missing_ok=True)

    return VsaMvsaResult(
        text=text,
        warnings=warnings,
        resolved=resolved,
        phrase_ids=[pid for pid, _ in mapped],
        source_path=src,
        output_path=out_path,
    )
