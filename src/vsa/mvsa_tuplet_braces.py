"""Triool-accolades ``3{…}`` tijdelijk van een L-regel halen en terugzetten.

Een paar bewerkingen (kuiser-reparaties) lezen de L-regel met een eigen
teller die geen accolades kent. In plaats van al die tellers aan te passen
halen we de accolades er eerst uit, laten de bewerking zijn werk doen en
zetten ze daarna terug op dezelfde posities (per maat, per positie-nummer).
De bewerking mag het aantal posities in een maat dus niet veranderen.
"""

from __future__ import annotations

from dataclasses import dataclass

from .mvsa_parse import parse_l_positions, split_tuplet_braces
from .mvsa_validate import _bar_starts_at, _read_bar_anchor


@dataclass(frozen=True)
class LineTuplet:
    measure: int  # maat-nummer binnen de regel (0 = eerste inhoudsmaat)
    first: int  # eerste positie in die maat
    last: int  # laatste positie in die maat
    count: int  # 3 bij een triool


def has_tuplet_braces(content: str) -> bool:
    return "{" in content or "}" in content


def _measure_spans(content: str) -> list[tuple[int, int]]:
    """(begin, eind) van elke maat; lege maten vóór de eerste streep tellen niet."""
    spans: list[tuple[int, int]] = []
    start = 0
    i = 0
    n = len(content)
    while i < n:
        bar = _bar_starts_at(content, i)
        if bar:
            spans.append((start, i))
            i += len(bar)
            _anchor, i = _read_bar_anchor(content, i)
            start = i
            continue
        i += 1
    if content[start:].strip():
        spans.append((start, n))
    while spans and not content[spans[0][0] : spans[0][1]].strip():
        spans.pop(0)
    return spans


def strip_line_tuplets(content: str) -> tuple[str, list[LineTuplet]] | None:
    """Accolades uit een L-regel halen. ``None`` bij geen of foute accolades."""
    if not has_tuplet_braces(content):
        return None
    groups: list[LineTuplet] = []
    pieces: list[str] = []
    prev = 0
    for mi, (a, b) in enumerate(_measure_spans(content)):
        seg = content[a:b]
        stripped, found, errors = split_tuplet_braces(seg)
        if errors:
            return None
        if not found:
            continue
        positions = parse_l_positions(seg)
        first = None
        for k, p in enumerate(positions):
            if p.tuplet_start:
                first = k
            if p.tuplet_end and first is not None:
                groups.append(LineTuplet(mi, first, k, int(p.tuplet or 3)))
                first = None
        pieces.append(content[prev:a])
        pieces.append(stripped)
        prev = b
    pieces.append(content[prev:])
    return "".join(pieces), groups


def restore_line_tuplets(content: str, groups: list[LineTuplet]) -> str:
    """Zet de accolades van :func:`strip_line_tuplets` terug.

    ``3{`` komt vóór het eerste token (ná een woordstreepje: ``Al-3{hei``),
    ``}`` direct achter het laatste token. Klopt een positie niet meer, dan
    blijft de regel zonder die groep (de controle meldt dat later niet; de
    bewerkingen die dit gebruiken laten het aantal posities gelijk).
    """
    if not groups:
        return content
    from .mvsa_align import _l_position_spans

    spans = _measure_spans(content)
    inserts: list[tuple[int, str]] = []
    for g in groups:
        if g.measure >= len(spans):
            continue
        a, b = spans[g.measure]
        seg = content[a:b]
        token_spans = _l_position_spans(seg)
        if g.last >= len(token_spans):
            continue
        open_at = token_spans[g.first][0]
        if seg[open_at : open_at + 1] in ("-", "="):
            open_at += 1
        close_at = token_spans[g.last][1]
        inserts.append((a + open_at, f"{g.count}{{"))
        inserts.append((a + close_at, "}"))
    out = content
    for at, text in sorted(inserts, key=lambda x: x[0], reverse=True):
        out = out[:at] + text + out[at:]
    return out
