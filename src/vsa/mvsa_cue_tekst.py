"""Cue-tekst (``@tekst``) helpers voor de MusicXML-export.

Verplaatst uit ``mvsa_musicxml.py`` (migratieplan stap 9, slice 1); gedrag
ongewijzigd. ``mvsa_musicxml`` importeert deze namen opnieuw, zodat bestaande
imports blijven werken.
"""

from __future__ import annotations

import re


# NBSP: MuseScore/OSMD trimmen leidende/eindspaties en comprimeren runs;
# single spaties tussen woorden blijven ASCII (S19).
_CUE_SPACE = "\u00a0"


def cue_text_for_score(text: str) -> str:
    """Bewaar leidende/eind-/meervoudige spaties als NBSP; single spaties intact."""
    if not text or " " not in text:
        return text
    i = 0
    while i < len(text) and text[i] == " ":
        i += 1
    j = len(text)
    while j > i and text[j - 1] == " ":
        j -= 1
    mid = text[i:j]
    # Runs van 2+ spaties middenin → NBSP (zelfde breedte, niet gecomprimeerd).
    mid = re.sub(r" {2,}", lambda m: _CUE_SPACE * len(m.group(0)), mid)
    return (_CUE_SPACE * i) + mid + (_CUE_SPACE * (len(text) - j))


def wrap_tekst_at_ellipsis(text: str) -> str:
    """Lange cue: vanaf eerste ``...`` een nieuwe regel (``...`` op regel 2)."""
    idx = text.find("...")
    if idx <= 0:
        return text
    before = text[:idx].rstrip()
    after = text[idx:].lstrip()
    if not before:
        return text
    return f"{before}\n{after}"


# Cue-maatbreedte (MusicXML ``width``, tenths). Milder dan *14/char zonder
# plafond: lange ``@tekst`` blies maten op → noten links geclusterd (C3b).
_CUE_WIDTH_FLOOR = 80
_CUE_WIDTH_CAP = 240
_CUE_WIDTH_BASE = 40
_CUE_WIDTH_PER_CHAR = 9


def estimate_cue_width_tenths(texts: list[str]) -> int:
    """MusicXML measure ``width`` in tenths for ``@tekst`` cues.

    Floor/cap so the measure is wide enough for short cues but long cues do
    not force a cavernous bar (notes stuck left). Multi-line: longest line.
    """
    lines: list[str] = []
    for t in texts:
        lines.extend(t.splitlines() or [t])
    max_len = max((len(line) for line in lines), default=0)
    raw = _CUE_WIDTH_BASE + max_len * _CUE_WIDTH_PER_CHAR
    return max(_CUE_WIDTH_FLOOR, min(_CUE_WIDTH_CAP, raw))


def _prepare_partituur_tekst_frames(
    bar_styles: list[str],
    measure_staff_texts: list[list[str]],
    measure_new_system: list[bool],
    measure_widths: list[int | None],
) -> None:
    """Mid-flow ``@tekst``: vorige maat dubbele streep; maatbreedte voor de cue.

    Herhalingen (``:|``) blijven ``repeat-end`` (light-heavy + backward).
    Geen HBox/spacermaat: MuseScore tekent daar mid-systeem-accolades of
    lege balklijnen. Scheiding = ``‖`` + SystemText (+ optioneel ``@nieuw-systeem``).
    """
    n = len(measure_staff_texts)
    while len(bar_styles) < n:
        bar_styles.append("regular")
    while len(measure_new_system) < n:
        measure_new_system.append(False)
    while len(measure_widths) < n:
        measure_widths.append(None)

    for i in range(n):
        texts = measure_staff_texts[i]
        if not texts:
            continue
        measure_widths[i] = estimate_cue_width_tenths(texts)
        starts_system = i == 0 or measure_new_system[i]
        if starts_system:
            continue
        if i > 0:
            prev = bar_styles[i - 1]
            if prev not in (
                "repeat-start",
                "repeat-end",
                "repeat-end-section",
                "light-light",
                "none",
            ):
                bar_styles[i - 1] = "light-light"


def osmd_width_factor_for_cues(texts: list[str]) -> float | None:
    """OSMD ``osmdWidthFactor`` zodat lange ``@tekst``-cues in de maat passen.

    OSMD negeert MusicXML ``width``; wel ``osmdWidthFactor`` op ``<measure>``.
    """
    if not texts:
        return None
    lines: list[str] = []
    for t in texts:
        lines.extend(str(t).splitlines() or [str(t)])
    max_len = max((len(line) for line in lines), default=0)
    if max_len < 8:
        return None
    # Lichte verbreding: OSMD past de factor echt toe (1.8.9+). Te hoog
    # (bijv. 2.5) → één maat per regel en cues die links van de sleutel
    # buiten het SVG vallen. Doel: iets ruimer, niet een hele regel.
    factor = max(1.05, min(1.28, 1.0 + (max_len - 8) / 80.0))
    if len(lines) >= 2:
        factor = max(factor, 1.1)
    return round(factor, 2)
