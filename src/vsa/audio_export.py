"""Export playback MusicXML (or .vsa / .mvsa / .mscz) to audio via MuseScore.

Preview-luisteren: één afspeelbaar artefact (default ``.mp3``). Geen speler,
geen stemkeuze — de consumer-site maakt de knop.

Na MuseScore wordt sleepstilte aan het eind weggeknipt (contract A5): kort pad
(~10 ms) na de laatste hoorbare sample, via ffmpeg.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from .audio_trim import (
    DEFAULT_TRAILING_PAD_MS,
    AudioTrimError,
    encode_trimmed_audio,
)
from .musescore_cli import (
    MuseScoreConvertError,
    MuseScoreNotFoundError,
    convert_with_musescore,
)

AUDIO_FORMATS = ("mp3", "ogg", "wav")
#: ``eigen`` = eigen generator (audio_synth, default); ``musescore`` = oud
#: (MuseScore op de pc).
AUDIO_ENGINES = ("musescore", "eigen")
DEFAULT_AUDIO_ENGINE = "eigen"
DEFAULT_AUDIO_FORMAT = "mp3"

_MUSICXML_SUFFIXES = {".mxl", ".musicxml", ".xml"}
_SOURCE_SUFFIXES = _MUSICXML_SUFFIXES | {".vsa", ".mvsa", ".mscz"}


class AudioExportError(RuntimeError):
    """Raised when audio export fails (missing MuseScore, bad input, …)."""


def normalize_audio_format(format_name: str | None) -> str:
    """Return a canonical audio format name (``mp3`` / ``ogg`` / ``wav``)."""
    if format_name is None or str(format_name).strip() == "":
        return DEFAULT_AUDIO_FORMAT
    value = str(format_name).strip().lower().lstrip(".")
    if value not in AUDIO_FORMATS:
        raise AudioExportError(
            f"Onbekend audioformaat: {format_name!r}. "
            f"Gebruik: {', '.join(AUDIO_FORMATS)}."
        )
    return value


def resolve_audio_output_path(
    out: Path,
    *,
    format_name: str | None = None,
) -> Path:
    """Ensure ``out`` has a recognized audio suffix (default ``.mp3``)."""
    out = Path(out)
    fmt = normalize_audio_format(format_name)
    suffix = out.suffix.lower().lstrip(".")
    if suffix in AUDIO_FORMATS:
        return out
    return out.with_suffix(f".{fmt}")


def export_musicxml_to_audio(
    source: Path,
    out: Path,
    *,
    musescore: Path | None = None,
    format_name: str | None = None,
    trailing_pad_ms: int = DEFAULT_TRAILING_PAD_MS,
    allow_noncanonical: bool = False,
    engine: str = DEFAULT_AUDIO_ENGINE,
    klanken: Path | None = None,
) -> Path:
    """Convert an existing ``.mxl`` / ``.musicxml`` to audio.

    ``engine="musescore"`` rendert via MuseScore; ``engine="eigen"`` via de
    eigen generator (:mod:`vsa.audio_synth`, geen MuseScore nodig).

    MuseScore renders to a temporary ``.wav``; trailing silence is trimmed
    (checklist A5) before encoding to the requested format with ffmpeg.
    Daarna structurele C4 (container-header).
    """
    from .canonicity_gate import require_canonical_audio_target

    source = Path(source)
    out = resolve_audio_output_path(out, format_name=format_name)
    if not source.is_file():
        raise AudioExportError(f"Bestand niet gevonden: {source}")
    if source.suffix.lower() not in _MUSICXML_SUFFIXES:
        raise AudioExportError(
            f"Audio-export verwacht .mxl/.musicxml, kreeg: {source.name}"
        )
    fd, name = tempfile.mkstemp(suffix=".wav", prefix="vsa-audio-render-")
    os.close(fd)
    render_wav = Path(name)
    try:
        if engine not in AUDIO_ENGINES:
            raise AudioExportError(
                f"Onbekende audio-engine: {engine!r}. "
                f"Gebruik: {', '.join(AUDIO_ENGINES)}."
            )
        if engine == "eigen":
            from .audio_synth import SynthError, render_musicxml_to_wav

            try:
                render_musicxml_to_wav(source, render_wav, klanken=klanken)
            except SynthError as exc:
                raise AudioExportError(str(exc)) from exc
        else:
            try:
                convert_with_musescore(source, render_wav, musescore=musescore)
            except (MuseScoreNotFoundError, MuseScoreConvertError) as exc:
                raise AudioExportError(str(exc)) from exc
        try:
            encode_trimmed_audio(
                render_wav,
                out,
                pad_ms=trailing_pad_ms,
            )
        except AudioTrimError as exc:
            raise AudioExportError(str(exc)) from exc
    finally:
        render_wav.unlink(missing_ok=True)
    require_canonical_audio_target(
        out, allow_noncanonical=allow_noncanonical
    )
    return out


def export_to_audio(
    path: Path,
    out: Path,
    *,
    format_name: str | None = None,
    musescore: Path | None = None,
    section_id: str | None = None,
    keep_mxl: Path | None = None,
    trailing_pad_ms: int = DEFAULT_TRAILING_PAD_MS,
    allow_noncanonical: bool = False,
    engine: str = DEFAULT_AUDIO_ENGINE,
    klanken: Path | None = None,
) -> Path:
    """Export ``.mxl`` / ``.vsa`` / ``.mvsa`` / ``.mscz`` to audio.

    Non-MusicXML sources are converted to playback ``.mxl`` first (temp, or
    ``keep_mxl`` when set). ``.mscz`` is a fallback via MuseScore → ``.mxl``.
    """
    path = Path(path)
    out = resolve_audio_output_path(out, format_name=format_name)
    if not path.is_file():
        raise AudioExportError(f"Bestand niet gevonden: {path}")

    suffix = path.suffix.lower()
    if suffix not in _SOURCE_SUFFIXES:
        raise AudioExportError(
            f"Audio-export verwacht .mxl/.musicxml/.vsa/.mvsa/.mscz, "
            f"kreeg: {path.name}"
        )

    if suffix in _MUSICXML_SUFFIXES:
        if section_id is not None or keep_mxl is not None:
            raise AudioExportError(
                "Audio-export: --section/--keep-mxl gelden niet bij .mxl/.musicxml"
            )
        return export_musicxml_to_audio(
            path,
            out,
            musescore=musescore,
            format_name=format_name,
            trailing_pad_ms=trailing_pad_ms,
            allow_noncanonical=allow_noncanonical,
            engine=engine,
            klanken=klanken,
        )

    tmp_mxl: Path | None = None
    if keep_mxl is not None:
        mxl_path = Path(keep_mxl)
        if mxl_path.suffix.lower() not in _MUSICXML_SUFFIXES:
            mxl_path = mxl_path.with_suffix(".musicxml")
        mxl_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        fd, name = tempfile.mkstemp(suffix=".musicxml", prefix="vsa-audio-")
        os.close(fd)
        tmp_mxl = Path(name)
        mxl_path = tmp_mxl

    try:
        _write_playback_mxl(
            path,
            mxl_path,
            musescore=musescore,
            section_id=section_id,
        )
        return export_musicxml_to_audio(
            mxl_path,
            out,
            musescore=musescore,
            format_name=format_name,
            trailing_pad_ms=trailing_pad_ms,
            allow_noncanonical=allow_noncanonical,
            engine=engine,
            klanken=klanken,
        )
    finally:
        if tmp_mxl is not None:
            tmp_mxl.unlink(missing_ok=True)


def _write_playback_mxl(
    path: Path,
    mxl_path: Path,
    *,
    musescore: Path | None = None,
    section_id: str | None = None,
) -> None:
    """Schrijf de partituurversie (from-ir MusicXML) als geluidsbron.

    Er is geen apart afspeelbestand meer: mp3, speler en blad gebruiken
    dezelfde partituurversie (herhaling, volta, D.S./D.C. en pauzes staan
    daar in; ``audio_synth`` loopt het stuk af).
    """
    from .score_ir_musicxml import score_ir_to_musicxml
    from .street_product_export import (
        StreetProductExportError,
        export_bron_to_score_ir,
    )

    suffix = path.suffix.lower()
    if suffix != ".mvsa" and section_id is not None:
        raise AudioExportError("Audio-export: --section geldt alleen bij .mvsa")
    if suffix not in (".vsa", ".mvsa", ".mscz"):
        raise AudioExportError(f"Onverwacht bronformaat: {path.name}")
    import json

    fd, name = tempfile.mkstemp(suffix=".json", prefix="vsa-audio-ir-")
    os.close(fd)
    tmp_ir = Path(name)
    try:
        try:
            export_bron_to_score_ir(
                path, tmp_ir, musescore=musescore, section_id=section_id
            )
        except StreetProductExportError as exc:
            raise AudioExportError(str(exc)) from exc
        except (MuseScoreNotFoundError, MuseScoreConvertError) as exc:
            raise AudioExportError(str(exc)) from exc
        doc = json.loads(tmp_ir.read_text(encoding="utf-8"))
        xml = score_ir_to_musicxml(doc)
    finally:
        tmp_ir.unlink(missing_ok=True)
    mxl_path.write_text(xml, encoding="utf-8")
