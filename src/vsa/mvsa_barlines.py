"""Maatstreep-codes en ``<barline>``-uitvoer voor de MusicXML-export.

Verplaatst uit ``mvsa_musicxml.py`` (migratieplan stap 9, slice 2); gedrag
ongewijzigd. ``mvsa_musicxml`` importeert deze namen opnieuw, zodat bestaande
imports blijven werken.
"""

from __future__ import annotations

import re

# ``:|3x`` / ``:||4x``: aantal keren dat het herhaalde stuk klinkt.
_AANTAL_RE = re.compile(r"^(:\|\|?)([0-9]+)x$")


def split_repeat_count(token: str | None) -> tuple[str | None, int | None]:
    """``":|3x"`` → ``(":|", 3)``; een streep zonder aantal → ``(streep, None)``."""
    match = _AANTAL_RE.match(token or "")
    if not match:
        return token, None
    return match.group(1), int(match.group(2))


def _mvsa_bar_to_style(token: str) -> str:
    """MVSA-maatstreep → interne bar-code voor MusicXML-export.

    Codes:
    - ``regular`` / ``light-light`` / ``none`` — alleen streepstijl
    - ``repeat-start`` — ``|:`` (forward-repeat als *linker* streep van de volgende maat)
    - ``repeat-end`` — ``:|`` (backward-repeat rechts)
    - ``repeat-end-section`` — ``:||`` (dubbele streep + backward-repeat)
    """
    t = split_repeat_count((token or "|").strip())[0]
    if t == "|:":
        return "repeat-start"
    if t == ":|":
        return "repeat-end"
    if t == ":||":
        return "repeat-end-section"
    if t == "||":
        return "light-light"
    return "regular"


def _is_section_end_bar(style: str) -> bool:
    """``||`` / ``:||`` (en afgeleide pauzestrepen) — dubbele streep / Coria-pauze."""
    return style in ("light-light", "repeat-end-section")


def _right_bar_style(mi: int, n_measures: int, bar_styles: list[str]) -> str:
    """``||`` → ``light-light``; cue-spacer → ``none``; slot = ``light-heavy``."""
    raw = bar_styles[mi] if 0 <= mi < len(bar_styles) else "regular"
    if raw == "repeat-start":
        # Start-herhaling hoort links op de *volgende* maat; rechts hier gewoon.
        raw = "regular"
    elif raw == "repeat-end":
        return "light-heavy"
    elif raw == "repeat-end-section":
        return "light-light"
    if raw in ("light-light", "none"):
        return raw
    if mi == n_measures - 1:
        return "light-heavy"
    return raw


def _emit_measure_barlines(
    out: list[str],
    mi: int,
    n_measures: int,
    bar_styles: list[str],
    *,
    left_style: str | None = None,
    pauzes: list[bool] | None = None,
    ending_start: str | None = None,
    ending_stop: str | None = None,
    repeat_times: int | None = None,
) -> None:
    """Linker forward-repeat (na ``|:``) + rechter streep (eventueel backward).

    Linker streep komt van ``start_bar`` (leidende ``|:`` zonder lege maat) of
    van de vorige maat die op ``|:`` eindigde. Pauzematen tussen ``|:`` en de
    koormaat worden overgeslagen. Optioneel MusicXML-``<ending>`` (volta).
    """
    need_forward = left_style == "repeat-start"
    if not need_forward:
        j = mi - 1
        while j >= 0 and pauzes and j < len(pauzes) and pauzes[j]:
            j -= 1
        prev = bar_styles[j] if j >= 0 and j < len(bar_styles) else None
        need_forward = prev == "repeat-start"
    left_bits: list[str] = []
    if need_forward:
        left_bits.append("<bar-style>heavy-light</bar-style>")
        left_bits.append('<repeat direction="forward"/>')
    if ending_start:
        left_bits.append(f'<ending number="{ending_start}" type="start"/>')
    if left_bits:
        out.append(f'<barline location="left">{"".join(left_bits)}</barline>')
    raw = bar_styles[mi] if 0 <= mi < len(bar_styles) else "regular"
    style = _right_bar_style(mi, n_measures, bar_styles)
    right_bits: list[str] = [f"<bar-style>{style}</bar-style>"]
    if raw in ("repeat-end", "repeat-end-section"):
        if repeat_times and repeat_times > 2:
            right_bits.append(
                f'<repeat direction="backward" times="{repeat_times}"/>'
            )
        else:
            right_bits.append('<repeat direction="backward"/>')
    if ending_stop:
        right_bits.append(f'<ending number="{ending_stop}" type="stop"/>')
    out.append(f'<barline location="right">{"".join(right_bits)}</barline>')
