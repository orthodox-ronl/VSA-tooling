"""Gedeelde Coria/playback-normalisatie voor MXL.

Keten: SATB-explode (M2) + piano (M8) → optioneel recite-explosie (M10) →
``finalize_coria_musicxml`` (timing/sanitize/accidentals).
"""

from __future__ import annotations


from .musicxml_coria_timing import finalize_coria_musicxml
from .musicxml_recite_expand import expand_recite_notes
from .musicxml_satb_layout import ensure_playback_musicxml


def normalize_playback_musicxml(
    xml: str,
    *,
    apply_timing: bool = False,
    expand_recite: bool | None = None,
) -> str:
    """Normalize MusicXML to Coria playback profile.

    *apply_timing*: ``True`` for MuseScore/MSCZ-derived XML (pause/caesura
    inserts). MVSA playback export already emits pauses → ``False``.

    *expand_recite*: defaults to *apply_timing* (feathered ``||O||`` from
    partituur MSCZ). Set explicitly when needed.
    """
    if expand_recite is None:
        expand_recite = apply_timing
    playback = ensure_playback_musicxml(xml)
    if expand_recite:
        from xml.etree import ElementTree as ET

        from .musicxml_coria_timing import strip_doctype

        root = ET.fromstring(strip_doctype(playback))
        expand_recite_notes(root)
        body = ET.tostring(root, encoding="unicode")
        if not body.startswith("<?xml"):
            body = '<?xml version="1.0" encoding="UTF-8"?>\n' + body
        playback = body
    return finalize_coria_musicxml(playback, apply_timing=apply_timing)




