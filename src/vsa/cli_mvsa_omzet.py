"""CLI-handlers voor mvsa-omzettingen (normalize, transpose, kuiser, score-ir, mxl, mscz, vsa, text).

Verplaatst uit ``vsa.cli`` (migratieplan stap 10); ``cli`` importeert de namen opnieuw.
"""

from __future__ import annotations

import sys
from pathlib import Path

from .cli_gedeeld import (
    _cli_collect_sources,
    _cli_reject_multi_single_opts,
    _reject_non_street_file,
    _reject_wrong_street_source,
)
from .cli_messages import emit_cli_error, emit_cli_exception, path_label
from .cli_opties import _cli_translit_kwargs, _partituur_style_kwargs
from .derived_path import derived_output_path
from .musicxml_package import musicxml_output_suffix


def _cmd_mvsa_normalize(args) -> int:
    from .cli_dry_run import (
        DryRunCounters,
        print_dry_run_summary,
        read_text_if_exists,
        report_would_write,
        write_text_utf8,
    )
    from .mvsa_normalize import (
        DEFAULT_IMPORT_PITCH,
        DEFAULT_MVSA_PITCH,
        MvsaNormalizeError,
        normalize_mvsa_text,
    )
    from .mvsa_validate import MvsaValidationError, format_diagnostic

    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args):
        return 1
    dry_run = bool(getattr(args, "dry_run", False))
    verbose = bool(getattr(args, "verbose", False))
    counters = DryRunCounters()
    for path in files:
        out = (
            Path(args.output)
            if args.output
            else path.with_name(f"{path.stem}.normalized.mvsa")
        )
        pitch = args.pitch
        if pitch is None:
            pitch = (
                DEFAULT_MVSA_PITCH
                if path.suffix.lower() == ".mvsa"
                else DEFAULT_IMPORT_PITCH
            )
        try:
            original = path.read_text(encoding="utf-8-sig")
            new_text = normalize_mvsa_text(
                original,
                pitch=pitch,
                octave_style=args.octave_style,
                align=not args.no_align,
            )
        except MvsaValidationError as exc:
            for d in exc.diagnostics:
                print(format_diagnostic(d, path), file=sys.stderr)
            counters = counters.plus(errors=1)
            continue
        except MvsaNormalizeError as exc:
            emit_cli_exception(exc, path=path)
            counters = counters.plus(errors=1)
            continue
        old = read_text_if_exists(out)
        changed = report_would_write(
            out, old, new_text, dry_run=dry_run, verbose=verbose
        )
        if dry_run:
            counters = counters.plus(
                would_change=1 if changed else 0,
                unchanged=0 if changed else 1,
            )
            continue
        write_text_utf8(out, new_text)
        print(f"Geschreven: {path_label(out)}")
    print_dry_run_summary(counters, dry_run=dry_run)
    return 1 if counters.errors else 0


def _cmd_mvsa_transpose(args) -> int:
    from .cli_dry_run import (
        DryRunCounters,
        print_dry_run_summary,
        read_text_if_exists,
        report_would_write,
        write_text_utf8,
    )
    from .mvsa_transpose import MvsaTransposeError, transpose_mvsa_text
    from .mvsa_validate import MvsaValidationError, format_diagnostic

    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args):
        return 1
    dry_run = bool(getattr(args, "dry_run", False))
    verbose = bool(getattr(args, "verbose", False))
    counters = DryRunCounters()
    for path in files:
        out = (
            Path(args.output)
            if args.output
            else path.with_name(f"{path.stem}.transposed.mvsa")
        )
        try:
            original = path.read_text(encoding="utf-8-sig")
            new_text = transpose_mvsa_text(
                original,
                to=args.to,
                pitch=args.pitch,
                octave_style=args.octave_style,
                align=not args.no_align,
            )
        except MvsaValidationError as exc:
            for d in exc.diagnostics:
                print(format_diagnostic(d, path), file=sys.stderr)
            counters = counters.plus(errors=1)
            continue
        except MvsaTransposeError as exc:
            emit_cli_exception(exc, path=path)
            counters = counters.plus(errors=1)
            continue
        old = read_text_if_exists(out)
        changed = report_would_write(
            out, old, new_text, dry_run=dry_run, verbose=verbose
        )
        if dry_run:
            counters = counters.plus(
                would_change=1 if changed else 0,
                unchanged=0 if changed else 1,
            )
            continue
        write_text_utf8(out, new_text)
        print(f"Geschreven: {path_label(out)}")
    print_dry_run_summary(counters, dry_run=dry_run)
    return 1 if counters.errors else 0


def _cmd_mvsa_kuiser(args) -> int:
    from .cli_dry_run import (
        DryRunCounters,
        print_dry_run_summary,
        read_text_if_exists,
        report_would_write,
    )
    from .mvsa_kuiser import MvsaKuiserError, kuiser_mvsa_path, kuiser_mvsa_text
    from .mvsa_normalize import MvsaNormalizeError
    from .mvsa_validate import MvsaValidationError, format_diagnostic

    files: list[Path] = []
    for raw in args.paths:
        batch = _cli_collect_sources(raw, (".mvsa",))
        if batch is None:
            return 1
        files.extend(batch)
    # Deduplicate while preserving order
    seen: set[Path] = set()
    uniq: list[Path] = []
    for f in files:
        key = f.resolve()
        if key in seen:
            continue
        seen.add(key)
        uniq.append(f)
    files = uniq
    if _cli_reject_multi_single_opts(files, args):
        return 1

    dry_run = bool(getattr(args, "dry_run", False))
    verbose = bool(getattr(args, "verbose", False))
    check = bool(args.check)
    counters = DryRunCounters()
    would_change = 0
    for path in files:
        out = Path(args.output) if args.output is not None else None
        target = out if out is not None else path
        try:
            if dry_run:
                text = path.read_text(encoding="utf-8-sig")
                result = kuiser_mvsa_text(
                    text,
                    pitch=args.pitch,
                    octave_style=args.octave_style,
                    align=not args.no_align,
                    dict_interactive=None,
                    source_path=path,
                    werkbank=bool(getattr(args, "werkbank", False)),
                )
                warnings = result.warnings
                old = text if out is None else read_text_if_exists(target)
                changed = report_would_write(
                    target,
                    old,
                    result.text,
                    dry_run=True,
                    verbose=verbose,
                )
            else:
                changed, warnings = kuiser_mvsa_path(
                    path,
                    out,
                    pitch=args.pitch,
                    octave_style=args.octave_style,
                    align=not args.no_align,
                    check=check,
                    dict_interactive=None,
                    werkbank=bool(getattr(args, "werkbank", False)),
                )
                if changed:
                    if check:
                        print(f"would change: {path_label(path)}")
                    else:
                        print(f"kuiser: {path_label(target)}")
                else:
                    print(f"ok: {path_label(path)}")
        except MvsaValidationError as exc:
            for d in exc.diagnostics:
                print(format_diagnostic(d, path), file=sys.stderr)
            counters = counters.plus(errors=1)
            continue
        except (MvsaKuiserError, MvsaNormalizeError) as exc:
            emit_cli_exception(exc, path=path)
            counters = counters.plus(errors=1)
            continue
        for w in warnings:
            print(w.format(path), file=sys.stderr)
        if any("VSA-SYLLABLE-DICT-ABORTED" in w.message for w in warnings):
            return 2
        if changed:
            would_change += 1
            counters = counters.plus(would_change=1)
        else:
            counters = counters.plus(unchanged=1)

    print_dry_run_summary(counters, dry_run=dry_run)
    if counters.errors:
        return 1
    if check and would_change:
        return 1
    return 0


def _cmd_mvsa_score_ir(args) -> int:
    from .canonicity_gate import (
        NonCanonicalTargetError,
        emit_noncanonical_error,
    )
    from .mvsa_musicxml import MvsaExportError
    from .mvsa_validate import MvsaValidationError, format_diagnostic
    from .score_ir import export_mvsa_path_to_score_ir
    from .score_ir_musicxml import (
        ScoreIrMusicxmlError,
        export_score_ir_path_to_musicxml,
    )

    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1
    # Explicit --musicxml PATH only for one source; bare --musicxml = siblings.
    mxl_opt = getattr(args, "musicxml", None)
    if mxl_opt not in (None, "") and _cli_reject_multi_single_opts(
        files, args, "musicxml"
    ):
        return 1
    if _cli_reject_multi_single_opts(files, args):
        return 1
    exit_code = 0
    for path in files:
        out = (
            Path(args.output)
            if args.output
            else derived_output_path(path, ".score-ir.json")
        )
        mxl_path = None
        if mxl_opt is not None:
            if mxl_opt == "":
                mxl_path = derived_output_path(path, ".from-ir.musicxml")
            else:
                mxl_path = Path(mxl_opt)
                if mxl_path.suffix.lower() not in {".musicxml", ".xml", ".mxl"}:
                    mxl_path = mxl_path.with_suffix(".musicxml")
        allow = bool(getattr(args, "allow_noncanonical", False))
        try:
            export_mvsa_path_to_score_ir(
                path,
                out,
                section_id=args.section,
                bibliotheek_id=getattr(args, "bibliotheek_id", None),
                allow_noncanonical=allow,
                translit=bool(getattr(args, "translit", False)),
            )
            if mxl_path is not None:
                export_score_ir_path_to_musicxml(out, mxl_path)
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
        except ScoreIrMusicxmlError as exc:
            emit_cli_exception(exc, path=path)
            exit_code = 1
            continue
        print(f"Geschreven: {path_label(out)}")
        if mxl_path is not None:
            print(f"MusicXML: {path_label(mxl_path)}")
        from .street_products import merge_street_product_meta

        # Score-IR is geen standaardproduct (tussenbestand): niet in de meta.
        meta_products: dict[str, Path] = {}
        if mxl_path is not None:
            meta_products["from-ir"] = mxl_path
        meta = (
            merge_street_product_meta(path, meta_products)
            if meta_products
            else None
        )
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    return exit_code


def _cmd_mvsa_musicxml(args) -> int:
    from .canonicity_gate import cli_gate_source
    from .mvsa_musicxml import MvsaExportError, export_mvsa_path
    from .mvsa_validate import MvsaValidationError, format_diagnostic
    from .street_products import merge_street_product_meta

    if _reject_wrong_street_source("mvsa", "mxl", args.path, wrong_suffix=".mscz"):
        return 1
    if _reject_non_street_file("mvsa", "mxl", args.path, allowed=(".mvsa",)):
        return 1
    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args):
        return 1
    exit_code = 0
    for path in files:
        if cli_gate_source(path, args):
            exit_code = 1
            continue
        out = (
            Path(args.output)
            if args.output
            else derived_output_path(path, ".mxl")
        )
        if out.suffix.lower() not in {".mxl", ".musicxml", ".xml"}:
            out = out.with_suffix(musicxml_output_suffix(path=out))
        tkw = _cli_translit_kwargs(args)
        try:
            export_mvsa_path(
                path,
                out,
                section_id=args.section,
                bibliotheek_id=getattr(args, "bibliotheek_id", None),
                **tkw,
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
        # Translit-Coria (``--translit-as-parts`` / ``*.translit.mxl``) is een
        # apart product; niet de canonieke key ``mxl`` overschrijven.
        # C4 geldt alleen voor de standaard playback-key ``mxl``.
        out_name = out.name.lower()
        if tkw.get("translit_as_parts") or out_name.endswith(".translit.mxl"):
            meta_key = "mxl-translit"
        else:
            meta_key = "mxl"
            from .canonicity_gate import (
                NonCanonicalTargetError,
                emit_noncanonical_error,
                require_canonical_mxl_target,
            )

            try:
                require_canonical_mxl_target(
                    out,
                    bron=path,
                    allow_noncanonical=bool(
                        getattr(args, "allow_noncanonical", False)
                    ),
                )
            except NonCanonicalTargetError as exc:
                emit_noncanonical_error(exc)
                exit_code = 1
                continue
        print(f"Geschreven: {path_label(out)}")
        meta = merge_street_product_meta(path, {meta_key: out})
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    return exit_code


def _cmd_mvsa_mscz(args) -> int:
    from .canonicity_gate import cli_gate_source
    from .mvsa_mscz import MvsaMsczError, export_mvsa_to_mscz
    from .mvsa_musicxml import MvsaExportError
    from .mvsa_validate import MvsaValidationError, format_diagnostic

    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args, "keep_mxl"):
        return 1
    musescore = Path(args.musescore) if args.musescore else None
    exit_code = 0
    for path in files:
        if cli_gate_source(path, args):
            exit_code = 1
            continue
        out = (
            Path(args.output)
            if args.output
            else derived_output_path(path, ".mscz")
        )
        keep_mxl = Path(args.keep_mxl) if args.keep_mxl else None
        try:
            export_mvsa_to_mscz(
                path,
                out,
                section_id=args.section,
                musescore=musescore,
                keep_mxl=keep_mxl,
                layout=getattr(args, "layout", None),
                bibliotheek_id=getattr(args, "bibliotheek_id", None),
                **{
                    k: v
                    for k, v in _cli_translit_kwargs(args).items()
                    if k != "translit_as_parts"
                },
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
        print(f"Geschreven: {path_label(out)}")
        if keep_mxl is not None:
            print(f"MXL: {keep_mxl}")
        from .street_products import MSCZ_PRODUCT_KEY, merge_street_product_meta

        meta = merge_street_product_meta(path, {MSCZ_PRODUCT_KEY: out})
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    return exit_code


def _cmd_mvsa_vsa(args) -> int:
    """``mvsa vsa`` — E1–E6 extractie naar sibling ``.mvsa.vsa``."""
    from .cli_messages import emit_cli_exception
    from .mvsa_vsa import (
        MvsaVsaError,
        convert_mvsa_path_all_voices,
        convert_mvsa_to_vsa,
        default_mvsa_vsa_output,
    )

    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1
    voice = str(getattr(args, "voice", None) or "").strip()
    all_voices = voice.lower() == "all"
    if all_voices and getattr(args, "output", None):
        emit_cli_error(
            "-o is niet toegestaan bij --voice all (meerdere uitvoerbestanden).",
            hint="Laat -o weg: de uitvoer komt dan naast elke bron.",
        )
        return 2
    if _cli_reject_multi_single_opts(files, args):
        return 1
    from .canonicity_gate import cli_gate_source

    exit_code = 0
    for path in files:
        if cli_gate_source(path, args):
            exit_code = 1
            continue
        try:
            if all_voices:
                written = convert_mvsa_path_all_voices(path)
                for out in written:
                    print(f"Geschreven: {path_label(out)}")
                    # Uitvoer moet ook geldig zijn; bestand blijft staan.
                    if cli_gate_source(out, args):
                        exit_code = 1
            else:
                out = (
                    Path(args.output)
                    if args.output
                    else default_mvsa_vsa_output(path)
                )
                convert_mvsa_to_vsa(path, out, voice=voice)
                print(f"Geschreven: {path_label(out)}")
                if cli_gate_source(out, args):
                    exit_code = 1
        except MvsaVsaError as exc:
            emit_cli_exception(exc, path=path)
            exit_code = 1
            continue
        except Exception as exc:
            emit_cli_exception(exc, path=path)
            exit_code = 1
            continue
    return exit_code


def _cmd_mvsa_text(args) -> int:
    """``mvsa text``: alleen ``.mvsa`` → sibling lyrics + meta."""
    from .canonicity_gate import cli_gate_source
    from .street_product_export import write_lyrics_product
    from .street_products import LYRICS_KEY, merge_street_product_meta

    if _reject_wrong_street_source("mvsa", "text", args.path, wrong_suffix=".mscz"):
        return 1
    if _reject_wrong_street_source(
        "mvsa", "text", args.path, wrong_suffix=".vsa", hint_street="vsa"
    ):
        return 1
    if _reject_non_street_file("mvsa", "text", args.path, allowed=(".mvsa",)):
        return 1
    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args):
        return 1
    exit_code = 0
    for path in files:
        if cli_gate_source(path, args):
            exit_code = 1
            continue
        out = (
            Path(args.output)
            if args.output
            else derived_output_path(path, ".lyrics.txt")
        )
        try:
            written = write_lyrics_product(path, out)
        except Exception as exc:
            emit_cli_exception(exc, path=path)
            exit_code = 1
            continue
        print(f"Geschreven: {path_label(written)}")
        meta = merge_street_product_meta(path, {LYRICS_KEY: written})
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    return exit_code
