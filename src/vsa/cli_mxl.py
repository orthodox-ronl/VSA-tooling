"""Top-level ``mxl`` CLI (bron: ``.mxl`` / ``.musicxml``).

Acties: mvsa (score → werkbank); mscz (via MuseScore).
Conventie: ``mxl {doeltype}`` — zie docs/plans/mvsa-conversions.md.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .cli_score_to_mvsa import add_score_to_mvsa_arguments, run_score_to_mvsa
from .derived_path import derived_output_path
from .cli_messages import emit_cli_error, emit_cli_exception, path_label
from .input_paths import InputPathError, collect_cli_sources

_MXL_SUFFIXES = (".mxl", ".musicxml", ".xml")


def main(argv=None):
    """Startpunt met vangnet (docs/specification/error-handling.md, F6-F9)."""
    from . import vangnet

    return vangnet.run(lambda: _main_binnen(argv), command="mxl", argv=argv)


def _main_binnen(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    parser = _build_parser()
    ns = parser.parse_args(args)
    if ns.mxl_command == "mvsa":
        return run_score_to_mvsa(ns, suffixes=_MXL_SUFFIXES)
    if ns.mxl_command == "mscz":
        return _cmd_mxl_to_mscz(ns)
    if ns.mxl_command == "kuiser":
        from .kuiser_cli import dispatch_kuiser

        return dispatch_kuiser(ns)
    parser.print_help()
    return 1


def _collect(path: str | Path) -> list[Path] | None:
    try:
        return collect_cli_sources(path, suffixes=_MXL_SUFFIXES)
    except InputPathError as exc:
        emit_cli_exception(
            exc,
            path=path,
            hint="Geef één .mxl/.musicxml-bestand of een map met zulke bestanden.",
        )
        return None


def _reject_multi_output(files: list[Path], output: str | None) -> bool:
    if len(files) > 1 and output:
        emit_cli_error(
            "-o/--output is alleen toegestaan bij precies één bronbestand.",
            hint="Laat -o weg bij een map; dan komt sibling- of in-place-output per bron.",
        )
        return True
    return False


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="mxl",
        description=(
            "Conversies met .mxl / .musicxml als bron. "
            "Zie docs/plans/mvsa-conversions.md."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "subcommando's:\n"
            "  mvsa PATH [--pitch {doremi,a-g,vsa,ag-vsa}] [-o OUT]\n"
            "      Naar .mvsa (werkbank-schets; default --pitch: ag-vsa).\n"
            "  mscz PATH [-o OUT] [--musescore PATH]\n"
            "      Converteer naar .mscz via MuseScore.\n"
            "  kuiser PATH …\n"
            "      Authoring-kuiser (nog geen spec → fout; zie docs/formats/kuiser.md).\n"
            "\n"
            "PATH = één bronbestand of map (recursief). "
            "-o alleen bij precies één bron.\n"
            "\n"
            "voorbeelden:\n"
            "  mxl mvsa lied.mxl\n"
            "  mxl mvsa lied.mxl -o lied.mvsa --pitch doremi\n"
            "  mxl mscz lied.mxl -o lied.mscz\n"
        ),
    )
    sub = parser.add_subparsers(
        dest="mxl_command",
        required=True,
        metavar="{mvsa,mscz,kuiser}",
    )
    to_mvsa = sub.add_parser(
        "mvsa",
        help="Converteer .mxl/.musicxml naar .mvsa (werkbank).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    to_mvsa.add_argument(
        "path",
        help=(
            ".mxl/.musicxml/.xml-bestand, of map met zulke bestanden "
            "(recursief)."
        ),
    )
    add_score_to_mvsa_arguments(to_mvsa)

    mscz = sub.add_parser(
        "mscz",
        help="Converteer .mxl naar .mscz via MuseScore.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    mscz.add_argument(
        "path",
        help=".mxl/.musicxml/.xml-bestand, of map met zulke bestanden (recursief).",
    )
    mscz.add_argument(
        "-o",
        "--output",
        default=None,
        help=(
            "Uitvoer-.mscz (default: sibling <bronnaam>.mscz). "
            "Alleen bij precies één bronbestand."
        ),
    )
    mscz.add_argument(
        "--musescore",
        default=None,
        help="Pad naar MuseScore-executable (default: auto).",
    )

    from .kuiser_cli import add_kuiser_parser

    add_kuiser_parser(sub, street="mxl", implemented=False)
    return parser






def _cmd_mxl_to_mscz(ns: argparse.Namespace) -> int:
    import os
    import tempfile

    from .mscz_partituur import MsczPartituurError, apply_partituur_mscz_conventions
    from .musicxml_package import write_musicxml_output
    from .musicxml_satb_layout import ensure_partituur_musicxml
    from .musescore_cli import MuseScoreConvertError, MuseScoreNotFoundError, convert_with_musescore
    from .mvsa_import import read_musicxml_file

    files = _collect(ns.path)
    if files is None:
        return 1
    if _reject_multi_output(files, ns.output):
        return 1
    musescore = Path(ns.musescore) if ns.musescore else None
    exit_code = 0
    for path in files:
        out = Path(ns.output) if ns.output else derived_output_path(path, ".mscz")
        if out.suffix.lower() != ".mscz":
            out = out.with_suffix(".mscz")

        fd, tmp_name = tempfile.mkstemp(suffix=".mxl", prefix="mxl-partituur-")
        os.close(fd)
        tmp_mxl = Path(tmp_name)
        try:
            try:
                xml = read_musicxml_file(path)
                partituur = ensure_partituur_musicxml(xml)
                write_musicxml_output(tmp_mxl, partituur)
                convert_with_musescore(
                    tmp_mxl,
                    out,
                    musescore=musescore,
                    musicxml_infer_text_type=True,
                )
                apply_partituur_mscz_conventions(out)
            except (MuseScoreNotFoundError, MuseScoreConvertError, MsczPartituurError) as exc:
                emit_cli_exception(exc, path=path)
                exit_code = 1
                continue
            except Exception as exc:
                emit_cli_exception(exc, path=path)
                exit_code = 1
                continue
        finally:
            tmp_mxl.unlink(missing_ok=True)
        print(f"Geschreven: {path_label(out)}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
