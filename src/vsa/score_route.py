"""De weg door een partituurversie (``.from-ir.musicxml``): welke geschreven
maten klinken na elkaar.

Zelfde regels als ``route`` in de oefenspeler (``static/oefenspeler/kern.js``
in de bibliotheek): herhalingstekens (met ``times``), 1e/2e slot (volta),
D.S./D.C., Fine, To Coda/Coda. Na een D.S. of D.C. wordt niet meer herhaald.
Pauzemarkering (``pauze`` / ``pauze-na-herhaling``): vier tellen stilte na de
maat, behalve na de allerlaatste stap.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

#: Hoeveel tellen stilte na een maat met pauzemarkering (gebed priester/diaken).
PAUZE_TELLEN = 4.0

_MAX_STAPPEN = 5000


@dataclass
class RouteMaat:
    """De sprongtekens van één geschreven maat (uit de bovenste partij)."""

    herhaal_begin: bool = False
    herhaal_eind: int = 0  # 0 = geen terugkeerteken; anders aantal doorgangen
    slot_start: str = ""  # "1,2" bij begin 1e/2e slot
    slot_eind: bool = False
    segno: bool = False
    coda: bool = False
    fine: bool = False
    naar_coda: bool = False
    ds: bool = False
    dc: bool = False
    pauze: str = ""  # "", "altijd" of "laatste"
    pauze_aantal: int = 0  # hoeveel keer PAUZE_TELLEN
    extra: dict = field(default_factory=dict)


@dataclass(frozen=True)
class RouteStap:
    maat: int
    reden: str
    wacht: bool  # na deze stap volgt een pauze


def loop_route(maten: list[RouteMaat]) -> list[RouteStap]:
    """Volgorde van maten (met reden en pauze) volgens de sprongtekens."""
    uit: list[tuple[int, str]] = []
    begin = 0
    ronde = 1
    gedaan: dict[int, int] = {}
    gesprongen = False
    reden = ""
    i = 0
    segno = 0
    coda = -1
    for k, m in enumerate(maten):
        if m.segno:
            segno = k
        if m.coda:
            coda = k
    while i < len(maten) and len(uit) < _MAX_STAPPEN:
        m = maten[i]
        if m.herhaal_begin and i != begin:
            begin = i
            ronde = 1
        if m.slot_start:
            j = i
            met_fine = False
            while True:
                met_fine = met_fine or maten[j].fine
                if maten[j].slot_eind or j == len(maten) - 1:
                    break
                j += 1
            nummers = [int(x or 0) for x in re.split(r"[^0-9]+", m.slot_start)]
            if gesprongen:
                speel = met_fine or not maten[j].herhaal_eind
            else:
                speel = ronde in nummers
            if not speel:
                i = j + 1
                continue
            if nummers[0] > 1:
                reden = f"{nummers[0]}e slot"
        uit.append((i, reden))
        reden = ""
        if gesprongen and m.fine:
            break
        if gesprongen and m.naar_coda and coda > i:
            i = coda
            reden = "coda"
            continue
        if m.herhaal_eind and not gesprongen:
            gedaan[i] = gedaan.get(i, 0) + 1
            if gedaan[i] < m.herhaal_eind:
                ronde = gedaan[i] + 1
                i = begin
                reden = "herhaling"
                continue
            gedaan[i] = 0
            if i + 1 >= len(maten) or not maten[i + 1].slot_start:
                begin = i + 1
                ronde = 1
        if not gesprongen and (m.ds or m.dc):
            gesprongen = True
            reden = "D.C." if m.dc else "D.S."
            i = 0 if m.dc else segno
            continue
        i += 1

    stappen: list[RouteStap] = []
    for k, (maat, rd) in enumerate(uit):
        terug = k + 1 < len(uit) and uit[k + 1][1] == "herhaling"
        stilte = maten[maat].pauze
        wacht = bool(stilte) and not (stilte == "laatste" and terug) and k + 1 < len(uit)
        stappen.append(RouteStap(maat, rd, wacht))
    return stappen
