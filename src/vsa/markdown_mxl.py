"""Download-shortcode voor MusicXML en afwijzing van verwijderde directives."""

from __future__ import annotations

import re
from pathlib import Path

DEFAULT_MXL_DOWNLOAD_LABEL = "Download MusicXML"

_LABEL_ATTR = re.compile(r'label="([^"]*)"')
_REMOVED_CORIA = re.compile(r"^:::coria\b")

CORIA_VERWIJDERD = (
    "`:::coria` en `:::include coria` bestaan niet meer: Coria is uitgefaseerd "
    "(de bibliotheek heeft een eigen oefenspeler). Gebruik "
    '`:::include mxl "pad.vsa":::` voor een downloadlink naar het MusicXML-bestand.'
)


class RemovedDirectiveError(Exception):
    pass


def emit_mxl_download_shortcode(public_path: str, label: str) -> str:
    return f'{{{{< mxl-download src="{public_path}" label="{label}" >}}}}'


def parse_label(params: str | None) -> str | None:
    if not params:
        return None
    match = _LABEL_ATTR.search(params)
    return match.group(1) if match else None


def reject_removed_directives(text: str, source_path: Path) -> None:
    """Geef een duidelijke fout bij ``:::coria`` (buiten codeblokken)."""
    fence_marker = ""
    for line in text.splitlines():
        stripped = line.strip()
        marker = "```" if stripped.startswith("```") else (
            "~~~" if stripped.startswith("~~~") else ""
        )
        if marker:
            if not fence_marker:
                fence_marker = marker
            elif stripped.startswith(fence_marker):
                fence_marker = ""
            continue
        if fence_marker:
            continue
        if _REMOVED_CORIA.match(stripped):
            raise RemovedDirectiveError(
                f"{source_path}: {CORIA_VERWIJDERD} (directive: {stripped})"
            )
