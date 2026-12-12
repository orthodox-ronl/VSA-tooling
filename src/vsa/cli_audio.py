"""CLI-handlers en parseropties voor audio (vsa en mvsa).

Verplaatst uit ``vsa.cli`` (migratieplan stap 10); ``cli`` importeert de namen opnieuw.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .cli_gedeeld import (
    _cli_collect_sources,
    _cli_reject_multi_single_opts,
    _reject_non_street_file,
    _reject_wrong_street_source,
)
from .cli_messages import emit_cli_exception, path_label
from .derived_path import derived_output_path
from .audio_export import DEFAULT_AUDIO_ENGINE


def _cmd_audio(args, config) -> int:
    """``vsa mp3|ogg|wav`` / alias ``audio`` (= mp3): ``path [-o]``."""
    from .audio_export import AUDIO_FORMATS, AudioExportError, export_to_audio
    from .mvsa_musicxml import MvsaExportError
    from .mvsa_validate import MvsaValidationError, format_diagnostic
    from .street_products import MP3_KEY, merge_street_product_meta

    cmd = getattr(args, "command", None)
    format_name = cmd if cmd in AUDIO_FORMATS else "mp3"
    if _reject_wrong_street_source(
        "vsa", format_name, args.path, wrong_suffix=".mscz"
    ):
        return 1
    if _reject_wrong_street_source(
        "vsa", format_name, args.path, wrong_suffix=".mvsa"
    ):
        return 1
    if _reject_non_street_file("vsa", format_name, args.path, allowed=(".vsa",)):
        return 1
    files = _cli_collect_sources(args.path, (".vsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args, "keep_mxl"):
        return 1
    from .canonicity_gate import (
        NonCanonicalTargetError,
        cli_gate_source,
        emit_noncanonical_error,
    )

    musescore = Path(args.musescore) if args.musescore else None
    allow = bool(getattr(args, "allow_noncanonical", False))
    exit_code = 0
    for path in files:
        if cli_gate_source(path, args, config=config):
            exit_code = 1
            continue
        out = (
            Path(args.output)
            if args.output
            else derived_output_path(path, f".{format_name}")
        )
        keep_mxl = Path(args.keep_mxl) if args.keep_mxl else None
        try:
            written = export_to_audio(
                path,
                out,
                format_name=format_name,
                musescore=musescore,
                keep_mxl=keep_mxl,
                allow_noncanonical=allow,
                engine=getattr(args, "engine", None) or DEFAULT_AUDIO_ENGINE,
                klanken=(
                    Path(args.klanken) if getattr(args, "klanken", None) else None
                ),
            )
        except NonCanonicalTargetError as exc:
            emit_noncanonical_error(exc)
            exit_code = 1
            continue
        except MvsaValidationError as exc:
            for d in exc.diagnostics:
                print(format_diagnostic(d, path), file=sys.stderr)
            exit_code = 1
            continue
        except MvsaExportError as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint="Controleer de bron; bij .vsa: vsa validate <pad>.",
            )
            exit_code = 1
            continue
        except AudioExportError as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint=(
                    "Installeer MuseScore 4 of geef --musescore PATH; "
                    "controleer daarna of de bron valide is."
                ),
            )
            exit_code = 1
            continue
        print(f"Geschreven: {path_label(written)}")
        if keep_mxl is not None:
            print(f"MXL: {keep_mxl}")
        if format_name == "mp3":
            meta = merge_street_product_meta(path, {MP3_KEY: written})
            if meta is not None:
                print(f"Meta: {meta.name}", flush=True)
    return exit_code


def _cmd_mvsa_audio(args) -> int:
    from .audio_export import AUDIO_FORMATS, AudioExportError, export_to_audio
    from .mvsa_musicxml import MvsaExportError
    from .mvsa_validate import MvsaValidationError, format_diagnostic
    from .street_products import MP3_KEY, merge_street_product_meta

    cmd = getattr(args, "mvsa_command", None)
    format_name = cmd if cmd in AUDIO_FORMATS else "mp3"
    if _reject_wrong_street_source(
        "mvsa", format_name, args.path, wrong_suffix=".mscz"
    ):
        return 1
    if _reject_wrong_street_source(
        "mvsa", format_name, args.path, wrong_suffix=".vsa", hint_street="vsa"
    ):
        return 1
    if _reject_non_street_file(
        "mvsa", format_name, args.path, allowed=(".mvsa",)
    ):
        return 1
    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args, "keep_mxl"):
        return 1
    from .canonicity_gate import (
        NonCanonicalTargetError,
        cli_gate_source,
        emit_noncanonical_error,
    )

    musescore = Path(args.musescore) if args.musescore else None
    allow = bool(getattr(args, "allow_noncanonical", False))
    exit_code = 0
    for path in files:
        if cli_gate_source(path, args):
            exit_code = 1
            continue
        out = (
            Path(args.output)
            if args.output
            else derived_output_path(path, f".{format_name}")
        )
        keep_mxl = Path(args.keep_mxl) if args.keep_mxl else None
        try:
            written = export_to_audio(
                path,
                out,
                format_name=format_name,
                musescore=musescore,
                section_id=args.section,
                keep_mxl=keep_mxl,
                allow_noncanonical=allow,
                engine=getattr(args, "engine", None) or DEFAULT_AUDIO_ENGINE,
                klanken=(
                    Path(args.klanken) if getattr(args, "klanken", None) else None
                ),
            )
        except NonCanonicalTargetError as exc:
            emit_noncanonical_error(exc)
            exit_code = 1
            continue
        except MvsaValidationError as exc:
            for d in exc.diagnostics:
                print(format_diagnostic(d, path), file=sys.stderr)
            exit_code = 1
            continue
        except MvsaExportError as exc:
            emit_cli_exception(exc, path=path)
            exit_code = 1
            continue
        except AudioExportError as exc:
            emit_cli_exception(exc, path=path)
            exit_code = 1
            continue
        print(f"Geschreven: {path_label(written)}")
        if keep_mxl is not None:
            print(f"MXL: {keep_mxl}")
        if format_name == "mp3":
            meta = merge_street_product_meta(path, {MP3_KEY: written})
            if meta is not None:
                print(f"Meta: {meta.name}", flush=True)
    return exit_code


def _add_vsa_audio_format_parsers(subparsers) -> None:
    """Register ``vsa mp3`` / ``ogg`` / ``wav`` (+ ``audio`` alias for mp3)."""
    from .audio_export import AUDIO_ENGINES, AUDIO_FORMATS, DEFAULT_AUDIO_ENGINE

    for format_name in AUDIO_FORMATS:
        extra: dict = {}
        if format_name == "mp3":
            extra["aliases"] = ["audio"]
        parser = subparsers.add_parser(
            format_name,
            help=(
                f"Exporteer .vsa naar audio (.{format_name}) via MuseScore."
            ),
            description=(
                f"Preview-luisteren: .vsa → playback-.mxl → MuseScore → "
                f".{format_name}. Alleen .vsa (straat-puur); voor .mvsa: "
                f"mvsa {format_name}; voor .mscz: mscz {format_name}. "
                "Zelfde vorm als mvsa/mscz: PATH [-o OUTPUT]."
                + (
                    " Alias: audio (verouderd; zelfde als mp3)."
                    if format_name == "mp3"
                    else ""
                )
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog=(
                "voorbeelden:\n"
                f"  vsa {format_name} examples\\minimal\\valid-demo.vsa\n"
                f"  vsa {format_name} lied.vsa "
                f"-o generated\\lied.{format_name}"
            ),
            **extra,
        )
        parser.add_argument(
            "path",
            help=".vsa-bestand of map met .vsa-bestanden (recursief).",
        )
        parser.add_argument(
            "-o",
            "--output",
            metavar="OUTPUT",
            default=None,
            help=(
                f"Uitvoer-audio (default: sibling .{format_name} per bron). "
                "Alleen bij precies één bronbestand."
            ),
        )
        parser.add_argument(
            "--musescore",
            metavar="PATH",
            default=None,
            help="Pad naar MuseScore-executable (default: auto-detectie).",
        )
        parser.add_argument(
            "--keep-mxl",
            metavar="PATH",
            default=None,
            help="Bewaar ook het tussenliggende playback-.mxl op dit pad.",
        )
        parser.add_argument(
            "--engine",
            choices=AUDIO_ENGINES,
            default=DEFAULT_AUDIO_ENGINE,
            help=(
                "Waarmee de noten klinken: musescore (MuseScore op de pc) of "
                "eigen (eigen generator, geen MuseScore). "
                "Default: %(default)s."
            ),
        )
        parser.add_argument(
            "--klanken",
            metavar="MAP",
            default=None,
            help=(
                "Map met instrument-samples (bij --engine eigen; daarin "
                "salamander-grand-piano/<nootnummer>.mp3). Default: omgevings"
                "variabele VSA_KLANKEN_DIR; anders ingebouwde reserve-klank."
            ),
        )
        from .canonicity_gate import add_allow_noncanonical_arg

        add_allow_noncanonical_arg(parser)


def _add_mvsa_audio_format_parsers(mvsa_sub) -> None:
    """Register ``mp3`` / ``ogg`` / ``wav`` (uitvoer = subcommando-naam)."""
    from .audio_export import AUDIO_ENGINES, AUDIO_FORMATS, DEFAULT_AUDIO_ENGINE

    for format_name in AUDIO_FORMATS:
        extra: dict = {}
        if format_name == "mp3":
            extra["aliases"] = ["audio"]
        parser = mvsa_sub.add_parser(
            format_name,
            help=(
                f"Exporteer .mvsa naar audio (.{format_name}) via MuseScore."
            ),
            description=(
                f"Preview-luisteren: .mvsa → playback-.mxl → MuseScore → "
                f".{format_name}. Alleen .mvsa (straat-puur); voor .mscz: "
                f"mscz {format_name}; voor .vsa: vsa {format_name}."
                + (
                    " Alias: audio (verouderd; zelfde als mp3)."
                    if format_name == "mp3"
                    else ""
                )
            ),
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog=(
                "voorbeelden:\n"
                f"  mvsa {format_name} examples\\mvsa\\alleluia-toon-1.mvsa\n"
                f"  mvsa {format_name} lied.mvsa "
                f"-o generated\\lied.{format_name}"
            ),
            **extra,
        )
        parser.add_argument(
            "path",
            help=".mvsa-bestand of map met .mvsa-bestanden (recursief).",
        )
        parser.add_argument(
            "-o",
            "--output",
            metavar="OUTPUT",
            default=None,
            help=(
                f"Uitvoer-audio (default: sibling .{format_name} per bron). "
                "Alleen bij precies één bronbestand."
            ),
        )
        parser.add_argument(
            "--section",
            metavar="SECTION",
            default=None,
            help=(
            "Alleen bij .mvsa: deze @sectie-id (niet @blok; "
            "default: hele bestand)."
        ),
        )
        parser.add_argument(
            "--musescore",
            metavar="PATH",
            default=None,
            help="Pad naar MuseScore-executable (default: auto-detectie).",
        )
        parser.add_argument(
            "--keep-mxl",
            metavar="PATH",
            default=None,
            help="Bewaar ook het tussenliggende playback-.mxl op dit pad.",
        )
        parser.add_argument(
            "--engine",
            choices=AUDIO_ENGINES,
            default=DEFAULT_AUDIO_ENGINE,
            help=(
                "Waarmee de noten klinken: musescore (MuseScore op de pc) of "
                "eigen (eigen generator, geen MuseScore). "
                "Default: %(default)s."
            ),
        )
        parser.add_argument(
            "--klanken",
            metavar="MAP",
            default=None,
            help=(
                "Map met instrument-samples (bij --engine eigen; daarin "
                "salamander-grand-piano/<nootnummer>.mp3). Default: omgevings"
                "variabele VSA_KLANKEN_DIR; anders ingebouwde reserve-klank."
            ),
        )
        from .canonicity_gate import add_allow_noncanonical_arg

        add_allow_noncanonical_arg(parser)
