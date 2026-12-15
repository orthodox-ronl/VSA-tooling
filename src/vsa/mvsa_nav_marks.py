"""Navigatiemarkeringen (segno, coda, Fine, D.S./D.C.) voor de MusicXML-export.

Verplaatst uit ``mvsa_musicxml.py`` (migratieplan stap 9, slice 2); gedrag
ongewijzigd. ``mvsa_musicxml`` importeert deze namen opnieuw, zodat bestaande
imports blijven werken.
"""

from __future__ import annotations


# MuseScore-conventie: Segno/Coda begin maat; Fine/To Coda/D.S.|D.C. eind maat.
_NAV_START_MARKS = frozenset({"segno", "coda"})
_NAV_END_MARKS = frozenset(
    {
        "fine",
        "to_coda",
        "ds_al_fine",
        "dc_al_fine",
        "ds_al_coda",
        "dc_al_coda",
        "pauze",
        "pauze-na-herhaling",
    }
)


def _split_nav_marks(marks: list[str]) -> tuple[list[str], list[str]]:
    """Splits navigatiemarkeringen in begin- vs eind-van-maat."""
    start = [m for m in marks if m in _NAV_START_MARKS]
    end = [m for m in marks if m in _NAV_END_MARKS]
    return start, end


def _emit_nav_marks(out: list[str], marks: list[str]) -> None:
    """MusicXML-directions voor segno / Fine / Coda / D.S.|D.C. jumps."""
    for mark in marks:
        if mark in ("pauze", "pauze-na-herhaling"):
            # Geen blad-element: alleen een marker voor speler en audio
            # (wachttijd voor gebed van priester/diaken).
            out.append(
                "<direction><direction-type>"
                f"<other-direction>{mark}</other-direction>"
                "</direction-type></direction>"
            )
        elif mark == "segno":
            out.append(
                '<direction placement="above">'
                "<direction-type><segno/></direction-type>"
                '<sound segno="segno"/>'
                "</direction>"
            )
        elif mark == "fine":
            out.append(
                '<direction placement="above">'
                '<direction-type>'
                '<words font-weight="bold" justify="right" halign="right">'
                "Fine</words>"
                "</direction-type>"
                '<sound fine="yes"/>'
                "</direction>"
            )
        elif mark == "ds_al_fine":
            out.append(
                '<direction placement="above">'
                '<direction-type>'
                '<words font-weight="bold" justify="right" halign="right">'
                "D.S. al Fine</words>"
                "</direction-type>"
                '<sound dalsegno="segno"/>'
                "</direction>"
            )
        elif mark == "dc_al_fine":
            out.append(
                '<direction placement="above">'
                '<direction-type>'
                '<words font-weight="bold" justify="right" halign="right">'
                "D.C. al Fine</words>"
                "</direction-type>"
                '<sound dacapo="yes"/>'
                "</direction>"
            )
        elif mark == "to_coda":
            out.append(
                '<direction placement="above">'
                '<direction-type>'
                '<words font-weight="bold" justify="right" halign="right">'
                "To Coda</words>"
                "</direction-type>"
                '<sound tocoda="coda"/>'
                "</direction>"
            )
        elif mark == "coda":
            out.append(
                '<direction placement="above">'
                "<direction-type><coda/></direction-type>"
                '<sound coda="coda"/>'
                "</direction>"
            )
        elif mark == "ds_al_coda":
            out.append(
                '<direction placement="above">'
                '<direction-type>'
                '<words font-weight="bold" justify="right" halign="right">'
                "D.S. al Coda</words>"
                "</direction-type>"
                '<sound dalsegno="segno"/>'
                "</direction>"
            )
        elif mark == "dc_al_coda":
            out.append(
                '<direction placement="above">'
                '<direction-type>'
                '<words font-weight="bold" justify="right" halign="right">'
                "D.C. al Coda</words>"
                "</direction-type>"
                '<sound dacapo="yes"/>'
                "</direction>"
            )
