"""Normalisatie van MusicXML bij import (mscz/MusicXML naar mvsa en vergelijken).

Keten: SATB-explode (M2) + piano (M8) → optioneel recite-uitvouwen →
opschonen (``finalize_coria_musicxml``).
"""

from __future__ import annotations


from .musicxml_coria_timing import finalize_coria_musicxml
from .musicxml_recite_expand import expand_recite_notes
from .musicxml_satb_layout import ensure_playback_musicxml


def normalize_playback_musicxml(xml: str, *, expand_recite: bool = False) -> str:
    """Normaliseer MusicXML voor import: vier stemmen, opgeschoond, canoniek.

    *expand_recite*: veervormige ``||O||`` uit een partituur uitvouwen.
    """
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
    return finalize_coria_musicxml(playback)
