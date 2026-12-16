"""Resolve sibling source files to published asset URLs (build-time).

This module is the shared foundation for ``:::include svg|mxl``. Exporttype
``mxl`` accepts a native ``.mxl`` / ``.musicxml`` file (published under
``/mxl/``). Een afgeleid afspeelbestand uit een ``.vsa`` bestaat niet meer.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

DEFAULT_MXL_URL_PREFIX = "/vsa/mxl"  # niet meer gebruikt; blijft voor oude aanroepers
DEFAULT_NATIVE_MXL_URL_PREFIX = "/mxl"
NATIVE_MUSICXML_SUFFIXES = frozenset({".mxl", ".musicxml"})
MXL_SOURCE_SUFFIXES = NATIVE_MUSICXML_SUFFIXES


class ContentAssetError(Exception):
    pass


@dataclass(frozen=True)
class ResolvedAsset:
    channel: str
    source_path: Path
    public_url_path: str


def relative_to_content_root(source: Path, content_root: Path) -> Path:
    try:
        return source.resolve().relative_to(content_root.resolve())
    except ValueError as exc:
        raise ContentAssetError(
            f"Bestand ligt buiten content-root: {source} (root: {content_root})"
        ) from exc


def published_native_musicxml_url_path(
    source_path: Path,
    content_root: Path,
    *,
    prefix: str,
) -> str:
    relative = relative_to_content_root(source_path, content_root)
    return _join_url_prefix(prefix, relative)


def resolve_asset(
    source_path: Path,
    content_root: Path,
    channel: str,
    *,
    mxl_url_prefix: str = DEFAULT_MXL_URL_PREFIX,
    native_mxl_url_prefix: str = DEFAULT_NATIVE_MXL_URL_PREFIX,
) -> ResolvedAsset:
    """Map a ``.vsa`` or native MusicXML file to a published asset URL.

    Supported *channel* values: ``mxl``.
    """
    source_path = source_path.resolve()
    suffix = source_path.suffix.lower()

    if suffix in NATIVE_MUSICXML_SUFFIXES:
        playback_url = published_native_musicxml_url_path(
            source_path, content_root, prefix=native_mxl_url_prefix
        )
        missing = f"MusicXML-bestand niet gevonden: {source_path}"
    else:
        raise ContentAssetError(
            f"Verwacht een .mxl- of .musicxml-bestand, kreeg: {source_path.name}"
        )

    if not source_path.exists():
        raise ContentAssetError(missing)

    if channel == "mxl":
        return ResolvedAsset("mxl", source_path, playback_url)

    raise ContentAssetError(f"Onbekend asset-kanaal: {channel!r}")


def _join_url_prefix(prefix: str, relative: Path) -> str:
    cleaned = prefix.rstrip("/")
    parts = relative.as_posix().split("/")
    return f"{cleaned}/{'/'.join(parts)}"
