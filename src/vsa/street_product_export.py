"""Export universal street products from any notation source.

Contract: docs/formats/contract-index.md (universele productcatalogus).
CLI streets gate extensions; this module accepts `.vsa` / `.mvsa` / `.mscz`.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from .derived_path import derived_output_path


class StreetProductExportError(Exception):
    """Export van een universeel product mislukt."""


def lyrics_output_path(bron: Path) -> Path:
    return derived_output_path(bron, ".lyrics.txt")


def write_lyrics_product(
    bron: Path,
    out: Path | None = None,
    *,
    musescore: Path | None = None,
) -> Path:
    """Schrijf platte gezongen tekst (meta-key ``lyrics``)."""
    from .text_export import plain_text_from_path

    dest = Path(out) if out is not None else lyrics_output_path(bron)
    text = plain_text_from_path(bron, musescore=musescore)
    from .atomic_io import write_text

    dest.parent.mkdir(parents=True, exist_ok=True)
    payload = text if text.endswith("\n") or text == "" else text + "\n"
    write_text(dest, payload, encoding="utf-8", newline="\n")
    return dest


def export_bron_to_score_ir(
    bron: Path,
    out: Path,
    *,
    musescore: Path | None = None,
    section_id: str | None = None,
    bibliotheek_id: str | None = None,
    allow_noncanonical: bool = False,
) -> None:
    """Score-IR JSON uit ``.vsa`` / ``.mvsa`` / ``.mscz`` (C4 in write-pad)."""
    from .mvsa_import import MvsaImportError, import_score_path
    from .mvsa_musicxml import MvsaExportError
    from .score_ir import export_mvsa_path_to_score_ir
    from .vsa_musicxml_export import MusicXMLExportError

    bron = Path(bron)
    out = Path(out)
    suffix = bron.suffix.lower()
    if suffix == ".mvsa":
        export_mvsa_path_to_score_ir(
            bron,
            out,
            section_id=section_id,
            bibliotheek_id=bibliotheek_id,
            allow_noncanonical=allow_noncanonical,
            translit=True,
        )
        return

    if suffix == ".vsa":
        # Eenstemmige bron: eigen melodie-IR (tempo, pauzes), geen omweg
        # via MusicXML en MuseScore.
        import json

        from .atomic_io import write_text
        from .vsa_melodie_ir import export_vsa_to_score_ir

        try:
            doc = export_vsa_to_score_ir(bron, translit=True)
        except (OSError, ValueError) as exc:
            raise StreetProductExportError(f"{bron.name}: {exc}") from exc
        out.parent.mkdir(parents=True, exist_ok=True)
        write_text(
            out,
            json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        return

    fd, tmp_name = tempfile.mkstemp(suffix=".mvsa", prefix="score-ir-")
    os.close(fd)
    tmp_mvsa = Path(tmp_name)
    tmp_mxl: Path | None = None
    try:
        if suffix == ".mscz":
            import_score_path(bron, tmp_mvsa, musescore=musescore)
        else:
            raise StreetProductExportError(
                f"score-ir verwacht .vsa/.mvsa/.mscz, kreeg {bron.name}"
            )
        # Brug-MVSA is een import-schets: MVSA-SYNC mag score-ir niet blokkeren.
        export_mvsa_path_to_score_ir(
            tmp_mvsa,
            out,
            section_id=section_id,
            bibliotheek_id=bibliotheek_id,
            allow_import_sync_errors=True,
            allow_noncanonical=allow_noncanonical,
            translit=True,
        )
    except (MvsaImportError, MvsaExportError, MusicXMLExportError) as exc:
        raise StreetProductExportError(str(exc)) from exc
    finally:
        tmp_mvsa.unlink(missing_ok=True)
        if tmp_mxl is not None:
            tmp_mxl.unlink(missing_ok=True)


def export_bron_to_mscz_product(
    bron: Path,
    out: Path,
    *,
    musescore: Path | None = None,
) -> Path:
    """Partituur-``.mscz`` (S*) uit notatiebron; ``.mscz`` → normalize sibling."""
    from .mscz_layout import normalize_mscz_path
    from .musescore_cli import convert_with_musescore
    from .mvsa_mscz import export_mvsa_to_mscz
    from .vsa_musicxml_export import export_vsa_to_musicxml

    bron = Path(bron)
    out = Path(out)
    suffix = bron.suffix.lower()
    if suffix == ".mscz":
        written, _ = normalize_mscz_path(bron, out, layout="partituur")
        return written
    if suffix == ".mvsa":
        return export_mvsa_to_mscz(bron, out, musescore=musescore)
    if suffix == ".vsa":
        fd, name = tempfile.mkstemp(suffix=".mxl", prefix="vsa-mscz-")
        os.close(fd)
        tmp_mxl = Path(name)
        try:
            export_vsa_to_musicxml(bron, tmp_mxl, syllabify=False)
            convert_with_musescore(tmp_mxl, out, musescore=musescore)
            written, _ = normalize_mscz_path(out, out, layout="partituur")
            return written
        finally:
            tmp_mxl.unlink(missing_ok=True)
    raise StreetProductExportError(
        f"mscz-product verwacht .vsa/.mvsa/.mscz, kreeg {bron.name}"
    )


def export_bron_to_partituur_pdf(
    bron: Path,
    out: Path,
    *,
    musescore: Path | None = None,
    allow_noncanonical: bool = False,
) -> Path:
    """Print-PDF (P*) uit notatiebron (structurele C4 na schrijven).

    Niet aangeroepen door ``{straat} products``. Losse CLI: ``vsa pdf`` /
    ``mvsa pdf`` / ``mscz pdf``. Pagina-PDF: ``markdown pdf``.
    """
    from .mvsa_mscz import export_mscz_to_pdf, export_mvsa_to_pdf

    bron = Path(bron)
    out = Path(out)
    suffix = bron.suffix.lower()
    if suffix == ".mscz":
        export_mscz_to_pdf(
            bron,
            out,
            musescore=musescore,
            allow_noncanonical=allow_noncanonical,
        )
        return out
    if suffix == ".mvsa":
        export_mvsa_to_pdf(
            bron,
            out,
            musescore=musescore,
            allow_noncanonical=allow_noncanonical,
        )
        return out
    if suffix == ".vsa":
        fd, name = tempfile.mkstemp(suffix=".mscz", prefix="vsa-pdf-")
        os.close(fd)
        tmp_mscz = Path(name)
        try:
            export_bron_to_mscz_product(bron, tmp_mscz, musescore=musescore)
            export_mscz_to_pdf(
                tmp_mscz,
                out,
                musescore=musescore,
                allow_noncanonical=allow_noncanonical,
            )
            return out
        finally:
            tmp_mscz.unlink(missing_ok=True)
    raise StreetProductExportError(
        f"pdf-product verwacht .vsa/.mvsa/.mscz, kreeg {bron.name}"
    )


def export_bron_to_mxl(
    bron: Path,
    out: Path,
    *,
    musescore: Path | None = None,
    allow_noncanonical: bool = False,
) -> Path:
    """Coria/playback-``.mxl`` uit notatiebron (daarna C4-steekproef)."""
    from .canonicity_gate import require_canonical_mxl_target
    from .musicxml_playback_normalize import export_mscz_to_playback_mxl
    from .mvsa_musicxml import export_mvsa_path
    from .vsa_musicxml_export import export_vsa_to_musicxml

    bron = Path(bron)
    out = Path(out)
    suffix = bron.suffix.lower()
    if suffix == ".mvsa":
        export_mvsa_path(bron, out, layout="playback")
    elif suffix == ".mscz":
        export_mscz_to_playback_mxl(bron, out, musescore=musescore)
    elif suffix == ".vsa":
        # Zing-deling in de bron; zie docs/formats/syllabificatie.md.
        export_vsa_to_musicxml(bron, out, syllabify=False)
    else:
        raise StreetProductExportError(
            f"mxl-product verwacht .vsa/.mvsa/.mscz, kreeg {bron.name}"
        )
    require_canonical_mxl_target(
        out, bron=bron, allow_noncanonical=allow_noncanonical
    )
    return out


def export_bron_to_from_ir(
    bron: Path,
    out: Path,
    *,
    musescore: Path | None = None,
    allow_noncanonical: bool = False,
) -> None:
    """``from-ir`` MusicXML; de Score-IR is een tijdelijk tussenbestand.

    Score-IR is geen standaardproduct meer (niemand leest de inhoud na deze
    stap). Het expliciete commando ``score-ir`` blijft het bestand schrijven.
    """
    from .score_ir_musicxml import export_score_ir_path_to_musicxml

    with tempfile.TemporaryDirectory(prefix="score-ir-") as tmp:
        ir = Path(tmp) / "tussen.score-ir.json"
        export_bron_to_score_ir(
            bron, ir, musescore=musescore, allow_noncanonical=allow_noncanonical
        )
        export_score_ir_path_to_musicxml(ir, Path(out))
