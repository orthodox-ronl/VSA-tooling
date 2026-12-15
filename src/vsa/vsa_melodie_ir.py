"""``.vsa`` → eenstemmige Score-IR voor de eigen muziekrenderer.

Rechtstreeks, zonder MusicXML, MuseScore of formule-template:

- alleen de melodie (stem ``S``); er worden geen stemmen bij verzonnen;
- elke bronregel wordt een eigen maat; korte maten komen samen op één
  regel (systeem) als ze passen;
- tekst die niet gezongen wordt (strofenummer, ``refrein``) staat als
  aanwijzing boven de balk. Zelfde regel als bij de playback-MusicXML:
  een stuk tussen twee hoogte-markeringen zonder noten in accolades;
- een te lange bronregel wordt op een woordgrens afgebroken, zonder maatstreep.

Toonhoogte en duur komen uit :func:`vsa.vsa_stanzas.extract_stanza_notes`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .ast import ControlTokenNode, ScopeNode, TextNode
from .include_vsa import prepare_vsa_body
from .musicxml_renderer import _sung_segment_node_indices
from .parser import Parser
from .score_ir import export_mvsa_to_score_ir
from .template_instance import MappedNote
from .vsa_mvsa import (
    _collapse_recite_groups,
    _emit_voice_ag_vsa,
    _group_l_atom,
    _join_l_atoms,
    _note_groups,
    _stem_groups_from_l_groups,
)
from .vsa_stanzas import VsaNote, extract_stanza_notes
from .yaml_frontmatter import parse_vsa_frontmatter

# Boven dit aantal tekens (lettergrepen + wit) breekt een bronregel af.
MAX_TEKENS_PER_REGEL = 62


@dataclass
class _Regel:
    noten: list[VsaNote]
    maatstreep: bool = True
    ervoor: list[str] = field(default_factory=list)
    erna: list[str] = field(default_factory=list)
    pauzes: int = 0  # aantal stukken aanwijzingstekst dat hier een pauze geeft


def _offsets(body: str) -> list[int]:
    starts = [0]
    for i, ch in enumerate(body):
        if ch == "\n":
            starts.append(i + 1)
    return starts


def _line_of(starts: list[int], offset: int) -> int:
    lo = 0
    for i, start in enumerate(starts):
        if start > offset:
            break
        lo = i
    return lo + 1


def _cues_en_streepjes(
    body: str,
) -> tuple[list[tuple[int, int, str, int]], list[tuple[int, int]]]:
    """Niet-gezongen woorden ``(regel, kolom, woord, tekstblok)`` en ``[*]``-posities.

    ``tekstblok`` is het nummer van het stuk niet-gezongen tekst (strofenummer,
    ``refrein``) waar het woord bij hoort: elk blok geeft een pauze.
    """
    nodes = Parser(body).parse().nodes
    starts = _offsets(body)
    heeft_noten = any(isinstance(n, ScopeNode) for n in nodes)
    gezongen = _sung_segment_node_indices(nodes)
    cues: list[tuple[int, int, str, int]] = []
    strepen: list[tuple[int, int]] = []
    for index, node in enumerate(nodes):
        if node.start is None:
            continue
        if isinstance(node, ControlTokenNode):
            line = _line_of(starts, node.start)
            strepen.append((line, node.start - starts[line - 1] + 1))
        if not isinstance(node, TextNode) or index in gezongen or not heeft_noten:
            continue
        # Zelfde positieberekening als in ``extract_stanza_notes``.
        for match in re.finditer(r"\S+", node.text):
            word = match.group().strip("*/")
            if word:
                pos = node.start + match.start()
                line = _line_of(starts, pos)
                cues.append((line, pos - starts[line - 1] + 1, word, index))
    return cues, strepen


def _breek_af(noten: list[VsaNote]) -> list[list[VsaNote]]:
    """Te lange regel → stukken, liefst na een leesteken, nooit midden in een woord."""
    def breedte(deel: list[VsaNote]) -> int:
        return sum(len(n.lyric) + 1 for n in deel if n.lyric)

    if breedte(noten) <= MAX_TEKENS_PER_REGEL:
        return [noten]
    grenzen = [
        i
        for i in range(1, len(noten))
        if noten[i].lyric and noten[i].syllabic in ("single", "begin")
    ]
    if not grenzen:
        return [noten]
    doel = breedte(noten) / 2

    def score(i: int) -> float:
        vorige = next((n.lyric for n in reversed(noten[:i]) if n.lyric), "")
        bonus = 12 if vorige[-1:] in ",.;:!?" else 0
        return abs(breedte(noten[:i]) - doel) - bonus

    i = min(grenzen, key=score)
    return [*_breek_af(noten[:i]), *_breek_af(noten[i:])]


def _regels(stanzas: list[list[VsaNote]], body: str) -> list[_Regel]:
    cues, strepen = _cues_en_streepjes(body)
    niet_gezongen = {(line, column) for line, column, _w, _b in cues}
    # Maatgrens: nieuwe bronregel, frasescheiding (``*``) of ``[*]``.
    blokken: list[list[VsaNote]] = []
    for stanza in stanzas:
        blok: list[VsaNote] = []
        for noot in stanza:
            if not noot.scoped and (noot.line, noot.column) in niet_gezongen:
                continue
            if blok and (
                noot.line != blok[-1].line
                or any(
                    (blok[-1].line, blok[-1].column) < s < (noot.line, noot.column)
                    for s in strepen
                )
            ):
                blokken.append(blok)
                blok = []
            blok.append(noot)
        if blok:
            blokken.append(blok)

    regels: list[_Regel] = []
    for blok in blokken:
        delen = _breek_af(blok)
        for i, deel in enumerate(delen):
            regels.append(_Regel(deel, maatstreep=i == len(delen) - 1))

    # Aanwijzingen: achter de laatste noot van hun bronregel, of vóór de
    # eerstvolgende regel.
    gezien: set[int] = set()
    for line, column, word, blok in cues:
        erna = [
            r
            for r in regels
            if r.noten[-1].line == line and r.noten[-1].column < column
        ]
        # Elk stuk niet-gezongen tekst geeft een pauze (zoals de rust van een
        # hele noot in het afspeelbestand): na deze regel, of na de regel
        # ervoor. Vóór de allereerste regel is geen pauze nodig.
        pauze_na: _Regel | None = None
        if erna:
            erna[-1].erna.append(word)
            pauze_na = erna[-1]
        else:
            volgende = next(
                (
                    r
                    for r in regels
                    if (r.noten[-1].line, r.noten[-1].column) > (line, column)
                ),
                None,
            )
            if volgende is not None:
                volgende.ervoor.append(word)
                k = regels.index(volgende)
                pauze_na = regels[k - 1] if k > 0 else None
            elif regels:
                regels[-1].erna.append(word)
                pauze_na = regels[-1]
        if pauze_na is not None and blok not in gezien:
            pauze_na.pauzes += 1
        gezien.add(blok)
    return regels


def _mvsa_systeem(regel: _Regel, *, do: str, mode: str) -> str:
    mapped = [
        MappedNote(
            lyric=n.lyric,
            duration=n.duration,
            s_pitch=n.pitch,
            template_event={},
            syllabic=n.syllabic,
            source_line=n.line,
        )
        for n in regel.noten
    ]
    groups = _collapse_recite_groups(_note_groups(mapped))
    tekst = _join_l_atoms([_group_l_atom(g) for g in groups])
    stem = _emit_voice_ag_vsa(_stem_groups_from_l_groups(groups), "S", do=do, mode=mode)
    return f"L: {tekst} |\nS: {stem}"


def export_vsa_to_score_ir(
    path: Path,
    *,
    translit: bool = False,
    translit_modus: str | None = None,
) -> dict[str, Any]:
    """Eenstemmige Score-IR uit een ``.vsa``."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    meta, _ = parse_vsa_frontmatter(text)
    body, _warnings = prepare_vsa_body(text, path)
    # Commentaar weg met behoud van regels: anders verschuiven de posities.
    body = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group().count("\n"), body, flags=re.S)
    kop = text[: len(text) - len(parse_vsa_frontmatter(text)[1])]
    do = str(meta.get("do") or "F4")
    mode = str(meta.get("mode") or "major")
    stanzas = extract_stanza_notes(kop + body, metadata={"do": do, "mode": mode})
    # Regelnummers van de noten tellen vanaf het begin van het bestand.
    voorloop = "\n" * kop.count("\n")
    regels = _regels(stanzas, voorloop + body)

    delen = [f"@do {do}", f"@mode {mode}", "@oct S=0 A=0 T=-1 B=-1"]
    # Afspeeltempo: ``tempo`` uit de frontmatter, anders de standaard van het
    # afspeelbestand (130). Het blad toont het niet; speler en mp3 gebruiken het.
    tempo = meta.get("tempo")
    try:
        bpm = int(float(str(tempo))) if tempo is not None else 130
    except ValueError:
        bpm = 130
    delen.append(f"@tempo {bpm}")
    if meta.get("taal"):
        delen.append(f"@taal {meta['taal']}")
    delen.append("")
    for regel in regels:
        delen += [_mvsa_systeem(regel, do=do, mode=mode), ""]
    doc = export_mvsa_to_score_ir(
        "\n".join(delen),
        title=str(meta.get("titel") or meta.get("title") or path.stem),
        source_path=path,
        translit=translit,
        translit_modus=translit_modus,
    )
    measures = doc["measures"]
    if len(measures) != len(regels):
        raise ValueError(f"{path.name}: {len(regels)} regels, {len(measures)} maten")
    for measure, regel in zip(measures, regels):
        if not regel.maatstreep:
            measure["bar"]["right"] = "none"
        cues = []
        if regel.ervoor:
            cues.append(
                {"kind": "tekst", "text": " ".join(regel.ervoor), "anchor": "measure-start"}
            )
        if regel.erna:
            cues.append(
                {"kind": "tekst", "text": " ".join(regel.erna), "anchor": "measure-end"}
            )
        measure["cues"] = cues
        if regel.pauzes:
            measure.setdefault("navigation", []).extend(["pauze"] * regel.pauzes)
    return doc


__all__ = ["export_vsa_to_score_ir", "MAX_TEKENS_PER_REGEL"]
