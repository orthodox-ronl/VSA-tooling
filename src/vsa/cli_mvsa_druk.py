"""CLI-handlers voor mvsa pdf en svg (ook --engine eigen).

Verplaatst uit ``vsa.cli`` (migratieplan stap 10); ``cli`` importeert de namen opnieuw.
"""

from __future__ import annotations

import sys
from pathlib import Path

from .cli_gedeeld import (
    _cli_collect_sources,
    _cli_reject_multi_single_opts,
    _reject_mscz_use_mscz_street,
)
from .cli_messages import emit_cli_exception, path_label
from .cli_opties import (
    _cli_translit_kwargs,
    _has_partituur_style_cli,
    _partituur_style_kwargs,
)
from .derived_path import derived_output_path, derived_svg_output_path


def _cmd_mvsa_pdf(args) -> int:
    from .canonicity_gate import (
        NonCanonicalTargetError,
        emit_noncanonical_error,
    )
    from .mvsa_mscz import MvsaMsczError, export_mvsa_to_pdf
    from .mvsa_musicxml import MvsaExportError
    from .mvsa_validate import MvsaValidationError, format_diagnostic

    if _reject_mscz_use_mscz_street("pdf", args.path):
        return 1
    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args, "keep_mscz", "keep_mxl"):
        return 1
    musescore = Path(args.musescore) if args.musescore else None
    allow = bool(getattr(args, "allow_noncanonical", False))
    exit_code = 0
    for path in files:
        out = (
            Path(args.output)
            if args.output
            else derived_output_path(path, ".pdf")
        )
        try:
            keep_mscz = Path(args.keep_mscz) if args.keep_mscz else None
            keep_mxl = Path(args.keep_mxl) if args.keep_mxl else None
            export_mvsa_to_pdf(
                path,
                out,
                section_id=args.section,
                musescore=musescore,
                keep_mscz=keep_mscz,
                keep_mxl=keep_mxl,
                layout=args.layout,
                bibliotheek_id=args.bibliotheek_id,
                allow_noncanonical=allow,
                **{
                    k: v
                    for k, v in _cli_translit_kwargs(args).items()
                    if k != "translit_as_parts"
                },
                **_partituur_style_kwargs(args),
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
        except MvsaMsczError as exc:
            emit_cli_exception(exc, path=path)
            exit_code = 1
            continue
        print(f"Geschreven: {path_label(out)}")
        if args.keep_mscz:
            print(f"MSCZ: {args.keep_mscz}")
        if args.keep_mxl:
            print(f"MXL: {args.keep_mxl}")
        from .street_products import MSCZ_PDF_KEY, merge_street_product_meta

        meta = merge_street_product_meta(path, {MSCZ_PDF_KEY: out})
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    return exit_code


def _cmd_mvsa_svg_eigen(args, files: list[Path], tkw: dict) -> int:
    """Score-IR → eigen schilder. Geen products-meta, geen MuseScore-Style."""
    from .eigen_svg import EigenSvgError, eigen_svg_suffix, export_mvsa_to_eigen_svg
    from .mvsa_musicxml import MvsaExportError
    from .mvsa_validate import MvsaValidationError, format_diagnostic

    if args.keep_mscz or args.musescore or args.no_trim or args.transparent:
        print(
            "mvsa svg --engine eigen: --keep-mscz/--musescore/--no-trim/"
            "--transparent gelden niet (alleen MuseScore-keten)",
            file=sys.stderr,
        )
        return 1
    style_blocked = (
        getattr(args, "compact", False)
        or getattr(args, "min_system_distance", None) is not None
        or getattr(args, "max_system_distance", None) is not None
        or getattr(args, "staff_distance", None) is not None
        or getattr(args, "page_margin_top", None) is not None
        or getattr(args, "page_margin_bottom", None) is not None
        or getattr(args, "measure_spacing", None) is not None
    )
    if style_blocked:
        print(
            "mvsa svg --engine eigen: systeemafstand, marges en maat-spreiding "
            "zijn MuseScore-Style en gelden hier niet. "
            "Lettergrootte wel: --lyrics-font-size en --cue-font-size.",
            file=sys.stderr,
        )
        return 1
    for label, face in (
        ("--lyrics-font", getattr(args, "lyrics_font", None)),
        ("--cue-font", getattr(args, "cue_font", None)),
    ):
        if face and str(face).strip().casefold() != "source sans 3":
            print(
                f"mvsa svg --engine eigen: {label} is {face!r}; "
                "de eigen schilder zet alleen Source Sans 3 in.",
                file=sys.stderr,
            )
            return 1
    view = getattr(args, "view", None) or "notes"
    raw_width = getattr(args, "system_width", None)
    system_width_arg: dict = {}
    if raw_width is not None and str(raw_width).strip() != "":
        if str(raw_width).strip().lower() == "none":
            system_width_arg = {"system_width": None}
        else:
            try:
                system_width_arg = {"system_width": float(raw_width)}
            except ValueError:
                print(
                    f"mvsa svg --engine eigen: --system-width {raw_width!r} "
                    "is geen getal en niet 'none'.",
                    file=sys.stderr,
                )
                return 1
    from .canonicity_gate import cli_gate_source

    exit_code = 0
    for path in files:
        if cli_gate_source(path, args):
            exit_code = 1
            continue
        suffix = eigen_svg_suffix(
            view,
            translit=bool(tkw.get("translit")),
            translit_modus=str(tkw.get("translit_modus") or "both"),
        )
        out = (
            Path(args.output)
            if args.output
            else path.with_name(f"{path.name}{suffix}")
        )
        try:
            written = export_mvsa_to_eigen_svg(
                path,
                out,
                view=view,
                section_id=args.section,
                bibliotheek_id=getattr(args, "bibliotheek_id", None),
                translit=bool(tkw.get("translit")),
                translit_modus=tkw.get("translit_modus"),
                lyric_pt=getattr(args, "lyrics_font_size", None),
                cue_pt=getattr(args, "cue_font_size", None),
                **system_width_arg,
            )
        except MvsaValidationError as exc:
            for d in exc.diagnostics:
                print(format_diagnostic(d, path), file=sys.stderr)
            exit_code = 1
            continue
        except (MvsaExportError, EigenSvgError) as exc:
            loc = (
                f"{path}:{exc.line}: "
                if getattr(exc, "line", None)
                else f"{path}: "
            )
            print(f"{loc}ERROR: {exc}", file=sys.stderr)
            exit_code = 1
            continue
        print(f"Geschreven: {written}")
    return exit_code


def _cmd_mvsa_svg(args) -> int:
    from .mvsa_mscz import MvsaMsczError, export_mvsa_to_svg
    from .mvsa_musicxml import MvsaExportError
    from .mvsa_validate import MvsaValidationError, format_diagnostic

    if _reject_mscz_use_mscz_street("svg", args.path):
        return 1
    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args, "keep_mscz", "keep_mxl"):
        return 1
    engine = getattr(args, "engine", "musescore") or "musescore"
    tkw = {
        k: v
        for k, v in _cli_translit_kwargs(args).items()
        if k != "translit_as_parts"
    }
    if engine == "eigen":
        return _cmd_mvsa_svg_eigen(args, files, tkw)
    if getattr(args, "view", None) or getattr(args, "system_width", None):
        print(
            "mvsa svg: --view en --system-width horen bij --engine eigen.",
            file=sys.stderr,
        )
        return 1
    if engine == "osmd":
        if tkw.get("translit"):
            print(
                "mvsa svg: --translit werkt niet met --engine osmd "
                "(translit-SVG alleen via MuseScore-keten; zie §5a).",
                file=sys.stderr,
            )
            return 1
        if args.keep_mscz or args.musescore or args.no_trim or args.transparent:
            print(
                "mvsa svg --engine osmd: --keep-mscz/--musescore/--no-trim/"
                "--transparent gelden niet (alleen MuseScore-keten)",
                file=sys.stderr,
            )
            return 1
        if _has_partituur_style_cli(args):
            print(
                "mvsa svg --engine osmd: Style-opties (afstand/fonts/spacing) "
                "gelden niet; die zijn MuseScore-Style. "
                "OSMD gebruikt Score-IR/from-ir MusicXML.",
                file=sys.stderr,
            )
            return 1
    from .canonicity_gate import cli_gate_source

    musescore = Path(args.musescore) if args.musescore else None
    trim = not bool(getattr(args, "no_trim", False))
    white_background = not bool(getattr(args, "transparent", False))
    exit_code = 0
    for path in files:
        if cli_gate_source(path, args):
            exit_code = 1
            continue
        out = (
            Path(args.output)
            if args.output
            else derived_svg_output_path(
                path,
                translit=bool(tkw.get("translit")),
                translit_modus=str(tkw.get("translit_modus") or "both"),
            )
        )
        keep_mscz = Path(args.keep_mscz) if args.keep_mscz else None
        keep_mxl = Path(args.keep_mxl) if args.keep_mxl else None
        try:
            written = export_mvsa_to_svg(
                path,
                out,
                section_id=args.section,
                musescore=musescore,
                keep_mscz=keep_mscz,
                keep_mxl=keep_mxl,
                bibliotheek_id=getattr(args, "bibliotheek_id", None),
                **tkw,
                trim=trim,
                white_background=white_background,
                engine=engine,
                **_partituur_style_kwargs(args),
            )
        except MvsaValidationError as exc:
            for d in exc.diagnostics:
                print(format_diagnostic(d, path), file=sys.stderr)
            exit_code = 1
            continue
        except MvsaExportError as exc:
            emit_cli_exception(exc, path=path)
            exit_code = 1
            continue
        except MvsaMsczError as exc:
            emit_cli_exception(exc, path=path)
            exit_code = 1
            continue
        for written_path in written:
            print(f"Geschreven: {path_label(written_path)}")
        if keep_mscz is not None:
            print(f"MSCZ: {keep_mscz}")
        if keep_mxl is not None:
            print(f"MXL: {keep_mxl}")
        from .street_products import merge_street_product_meta, svg_meta_products

        products, drop = svg_meta_products(path, written)
        meta = merge_street_product_meta(path, products, drop_keys=drop or None)
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    return exit_code
