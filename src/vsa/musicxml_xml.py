"""Kleine gedeelde hulpjes voor MusicXML-bomen (ElementTree), namespace-onafhankelijk.

Eerder in ``musicxml_coria_timing``, ``musicxml_satb_layout``,
``musicxml_playback_checklist`` en ``musicxml_recite_expand`` afzonderlijk
gedefinieerd (migratieplan, recite-onderzoek).
"""

from __future__ import annotations

import re
from xml.etree import ElementTree as ET

_NS_STRIP = re.compile(r"^\{[^}]+\}")


def local(tag: str) -> str:
    return _NS_STRIP.sub("", tag)


def child(el: ET.Element, name: str) -> ET.Element | None:
    for c in el:
        if local(c.tag) == name:
            return c
    return None


def children(el: ET.Element, name: str) -> list[ET.Element]:
    return [c for c in el if local(c.tag) == name]


def text(el: ET.Element | None) -> str:
    return (el.text or "").strip() if el is not None else ""
