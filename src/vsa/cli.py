from __future__ import annotations

from .markdown_newline_policy import preserve_vsa_source_newlines
from .include_vsa import IncludeVsaError, prepare_markdown_block_body, prepare_vsa_body
import json
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from .block_parser import parse_markdown_blocks
from .config import load_config
from .markdown_builder import build_markdown_site
from .markdown_pdf import PdfError
from .markdown_processor import ProcessValidationError, process_path
from .musicxml_package import (
    _MUSICXML_SUFFIX,
    _MXL_SUFFIX,
    _KNOWN_SUFFIXES,
    musicxml_output_suffix,
    write_musicxml_output,
)
from .musicxml_renderer import MusicXMLExportError, MusicXMLRenderer
from .parser import Parser
from .svg_renderer import SVGRenderer
from .validation_display import format_validation_message
from .validation_runner import validate_path
from .cli_messages import emit_cli_error, emit_cli_exception, path_label
from .derived_path import derived_output_path, derived_svg_output_path
from .cli_parser_vsa import (  # noqa: F401  (stap 10: namen blijven hier importeerbaar)
    _build_parser,
)
from .cli_parser_mvsa import (  # noqa: F401  (stap 10: namen blijven hier importeerbaar)
    _build_mvsa_parser,
)
from .cli_mvsa_druk import (  # noqa: F401  (stap 10: namen blijven hier importeerbaar)
    _cmd_mvsa_pdf,
    _cmd_mvsa_svg,
    _cmd_mvsa_svg_eigen,
)
from .cli_mvsa_omzet import (  # noqa: F401  (stap 10: namen blijven hier importeerbaar)
    _cmd_mvsa_kuiser,
    _cmd_mvsa_mscz,
    _cmd_mvsa_musicxml,
    _cmd_mvsa_normalize,
    _cmd_mvsa_score_ir,
    _cmd_mvsa_text,
    _cmd_mvsa_transpose,
    _cmd_mvsa_vsa,
)
from .cli_opties import (  # noqa: F401  (stap 10: namen blijven hier importeerbaar)
    _add_lyrics_lang_arg,
    _add_partituur_style_args,
    _add_translit_args,
    _cli_translit_kwargs,
    _has_partituur_style_cli,
    _partituur_style_kwargs,
)
from .cli_bron import (  # noqa: F401  (stap 10: namen blijven hier importeerbaar)
    _cmd_taal,
    _cmd_template,
    _cmd_template_validate,
    _cmd_vsa_format,
    _cmd_vsa_kuiser,
    _cmd_zoektekst,
)
from .cli_audio import (  # noqa: F401  (stap 10: namen blijven hier importeerbaar)
    _add_mvsa_audio_format_parsers,
    _add_vsa_audio_format_parsers,
    _cmd_audio,
    _cmd_mvsa_audio,
)
from .cli_syllabify import (  # noqa: F401  (stap 10: namen blijven hier importeerbaar)
    _apply_syllable_dictionary_setting,
    _cmd_mvsa_syllabify,
    _cmd_syllabify,
    _mvsa_syllabify_dictionary_gate,
    _resolve_config_arg,
    _syllabify_dictionary_gate,
    _syllabify_file_status,
    _syllabify_run_summary,
)
from .cli_gedeeld import (  # noqa: F401  (stap 10: namen blijven hier importeerbaar)
    _cli_collect_sources,
    _cli_reject_multi_single_opts,
    _cli_resolve_existing,
    _collect_paths_unique,
    _reject_mscz_use_mscz_street,
    _reject_non_street_file,
    _reject_wrong_street_source,
)


def main(argv=None):
    """Startpunt met vangnet (docs/specification/error-handling.md, F6-F9)."""
    from . import vangnet

    return vangnet.run(lambda: _main_binnen(argv), command="vsa", argv=argv)


def _main_binnen(argv=None):
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        return _run(args)
    except ProcessValidationError as exc:
        _print_validation_messages(exc.messages)
        return 1
    except PdfError as exc:
        emit_cli_exception(exc, hint=getattr(exc, "hint_nl", None) or None)
        return 1
    except Exception as exc:
        emit_cli_exception(
            exc,
            hint="Controleer het commando en de bestandsnamen; zie vsa -h.",
        )
        return 1


def _run(args):
    if args.version:
        print(f"vsa {_version()}")
        return 0

    if args.command is None:
        emit_cli_error(
            "Geen subcommando opgegeven.",
            hint="Gebruik bijvoorbeeld: vsa validate <pad>  of  vsa -h",
        )
        return 1

    config = load_config(_resolve_config_arg(getattr(args, "config", None)))
    _apply_syllable_dictionary_setting(args, config)

    if args.command == "validate":
        return _cmd_validate(args, config)

    if args.command == "parse":
        return _cmd_parse(args)

    if args.command == "blocks":
        return _cmd_blocks(args)

    if args.command == "svg":
        return _cmd_svg(args, config)

    if args.command == "products":
        from .street_products import run_street_products

        musescore = Path(args.musescore) if getattr(args, "musescore", None) else None
        return run_street_products(
            "vsa",
            args.path,
            force=bool(args.force),
            dry_run=bool(args.dry_run),
            skip_svg=bool(getattr(args, "skip_svg", False)),
            quiet=bool(getattr(args, "quiet", False)),
            musescore=musescore,
            allow_noncanonical=bool(
                getattr(args, "allow_noncanonical", False)
            ),
        )

    if args.command == "process":
        return _cmd_process(args, config)

    if args.command == "build-markdown":
        return _cmd_build_markdown(args, config)

    if args.command == "kuiser":
        from .kuiser_cli import dispatch_kuiser

        return dispatch_kuiser(args, implemented_handler=_cmd_vsa_kuiser)

    if args.command == "format":
        return _cmd_vsa_format(args)

    if args.command == "syllabify":
        return _cmd_syllabify(args)

    if args.command == "text":
        return _cmd_text(args)

    if args.command == "score-ir":
        return _cmd_vsa_score_ir(args)

    if args.command == "mscz":
        return _cmd_vsa_mscz_product(args)

    if args.command == "taal":
        return _cmd_taal(args)

    if args.command == "zoektekst":
        return _cmd_zoektekst(args)

    if args.command in ("mxl", "musicxml"):
        return _cmd_musicxml(args, config)

    if args.command in ("mp3", "ogg", "wav", "audio"):
        return _cmd_audio(args, config)

    if args.command == "template":
        return _cmd_template(args)
    if args.command == "mvsa":
        from .cli_vsa_mvsa import run_vsa_mvsa

        return run_vsa_mvsa(args)


    if args.command == "pdf":
        return _cmd_pdf(args, config)

    emit_cli_error(
        f"Onbekend subcommando: {args.command}",
        hint="Bekijk de lijst met: vsa -h",
    )
    return 1


def _version():
    for package_name in ["vsa-tool", "vsa"]:
        try:
            return version(package_name)
        except PackageNotFoundError:
            continue

    return "0.3.0"


def _cmd_validate(args, config):
    path = Path(args.path)
    if path.is_file() and _reject_wrong_street_source(
        "vsa", "validate", path, wrong_suffix=".mvsa"
    ):
        return 1
    if path.is_file() and _reject_non_street_file(
        "vsa",
        "validate",
        path,
        allowed=(".vsa", ".md", ".markdown"),
    ):
        return 1
    try:
        result = validate_path(args.path, config=config, template_check=True)
    except KeyboardInterrupt:
        print(
            "Afgebroken (Ctrl+C).",
            file=sys.stderr,
        )
        return 2

    if result.interactive_aborted:
        # Geen bak overige findings: gebruiker stopte bewust.
        print(
            "Interactieve syllable-dictionary-check afgebroken (Esc/Ctrl+C).",
            file=sys.stderr,
        )
        return 2

    if result.messages:
        _print_validation_messages(result.messages, summary=args.summary)

    if result.ok:
        if not result.messages:
            print("OK")
        return 0

    return 1


def _cmd_parse(args):
    path = _cli_resolve_existing(
        args.path,
        hint="Geef één bestaand .vsa-bestand (of korte lookup / catalogus-pad).",
    )
    if path is None:
        return 1
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".vsa":
        try:
            text, _ = prepare_vsa_body(text, path)
        except IncludeVsaError as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint="Controleer @include-vsa in dit .vsa-bestand.",
            )
            return 1
    document = Parser(preserve_vsa_source_newlines(text)).parse()

    if args.ast:
        print(json.dumps(document.to_dict(), ensure_ascii=False, indent=2))
    else:
        print("OK")

    return 0


def _cmd_blocks(args):
    path = _cli_resolve_existing(
        args.path,
        hint="Geef één bestaand Markdown-bestand (.md).",
    )
    if path is None:
        return 1
    text = path.read_text(encoding="utf-8")
    blocks = parse_markdown_blocks(text)

    if args.json:
        data = []

        for block in blocks:
            item = {
                "start_line": block.start_line,
                "end_line": block.end_line,
                "kind": block.kind,
                "info_string": block.info_string,
                "metadata": (
                    block.effective_metadata()
                    if block.kind == "vsa"
                    else dict(block.metadata)
                ),
                "body": block.body,
            }
            if block.kind == "vsa":
                item["ast"] = block.parse_body().to_dict()
            data.append(item)

        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        vsa_n = sum(1 for b in blocks if b.kind == "vsa")
        mvsa_n = sum(1 for b in blocks if b.kind == "mvsa")
        parts = []
        if vsa_n:
            parts.append(f"{vsa_n} VSA-blok(ken)")
        if mvsa_n:
            parts.append(f"{mvsa_n} mvsa-blok(ken)")
        print(
            (", ".join(parts) + " gevonden")
            if parts
            else "0 notatieblok(ken) gevonden"
        )

    return 0


def _cmd_svg(args, config):
    from .canonicity_gate import cli_gate_source

    files = _cli_collect_sources(args.input, (".vsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args):
        return 1

    tkw = _cli_translit_kwargs(args)
    if getattr(args, "engine", "vsa") == "eigen":
        return _cmd_svg_eigen(args, files, tkw, config)
    if (
        getattr(args, "view", None)
        or getattr(args, "system_width", None)
        or getattr(args, "bogen", None)
        or getattr(args, "stokken", None)
        or getattr(args, "balken", None)
        or getattr(args, "systemen", None) is not None
    ):
        print(
            "FOUT: --view, --system-width, --systemen, --bogen, --stokken en "
            "--balken horen bij --engine eigen.",
            file=sys.stderr,
        )
        return 1
    alleen = bool(getattr(args, "translit_alleen", False))
    if alleen and args.translit_modus is None:
        print(
            "FOUT: --translit-alleen vereist --translit-modus latn of cyrl.",
            file=sys.stderr,
        )
        return 1
    renderer = SVGRenderer(
        svg_config=config.rendering.svg,
        translit=bool(tkw.get("translit")) and not alleen,
        translit_modus=str(tkw.get("translit_modus") or "both"),
    )
    renderer.max_line_width = (
        args.max_line_width
        if args.max_line_width is not None
        else config.rendering.max_line_width
    )

    exit_code = 0
    for input_path in files:
        if cli_gate_source(input_path, args, config=config):
            exit_code = 1
            continue
        out = (
            Path(args.output)
            if args.output
            else derived_svg_output_path(
                input_path,
                translit=bool(tkw.get("translit")),
                translit_modus=str(tkw.get("translit_modus") or "both"),
            )
        )
        try:
            text = input_path.read_text(encoding="utf-8")
            body, _ = prepare_vsa_body(text, input_path)
            document = Parser(preserve_vsa_source_newlines(body)).parse()
            if alleen:
                from .transliterate import transliterate_document

                document = transliterate_document(document, args.translit_modus)
            from .atomic_io import write_text

            svg = renderer.render_document(document)
            out.parent.mkdir(parents=True, exist_ok=True)
            write_text(out, svg, encoding="utf-8")
        except IncludeVsaError as exc:
            emit_cli_exception(
                exc,
                path=input_path,
                hint="Controleer @include-vsa in dit .vsa-bestand.",
            )
            exit_code = 1
            continue
        except Exception as exc:
            emit_cli_exception(
                exc,
                path=input_path,
                hint="Controleer de VSA-notatie met: vsa validate <pad>",
            )
            exit_code = 1
            continue
        print(f"SVG geschreven naar: {path_label(out)}")
        from .street_products import merge_street_product_meta

        meta = merge_street_product_meta(input_path, {"svg": out})
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    return exit_code


def _cmd_svg_eigen(args, files, tkw, config):
    """``.vsa`` → eenstemmige partituur met de eigen muziekrenderer (O35)."""
    from .canonicity_gate import cli_gate_source
    from .eigen_svg import (
        BALKEN_DEFAULT,
        BOGEN_DEFAULT,
        STOKKEN_DEFAULT,
        eigen_svg_suffix,
        export_vsa_to_eigen_svg,
    )

    if getattr(args, "translit_alleen", False) or args.max_line_width is not None:
        print(
            "FOUT: --translit-alleen en --max-line-width gelden niet bij "
            "--engine eigen.",
            file=sys.stderr,
        )
        return 1
    view = getattr(args, "view", None) or "notes"
    width: dict = {}
    raw = getattr(args, "system_width", None)
    if raw is not None and str(raw).strip() != "":
        try:
            width = {"system_width": float(raw)}
        except ValueError:
            print(
                f"FOUT: --system-width {raw!r} is geen getal.",
                file=sys.stderr,
            )
            return 1
    systemen = getattr(args, "systemen", None)
    if systemen is not None and systemen < 1:
        print("FOUT: --systemen moet minstens 1 zijn.", file=sys.stderr)
        return 1
    translit = bool(tkw.get("translit"))
    modus = tkw.get("translit_modus")
    exit_code = 0
    for input_path in files:
        if cli_gate_source(input_path, args, config=config):
            exit_code = 1
            continue
        suffix = eigen_svg_suffix(
            view, translit=translit, translit_modus=str(modus or "both")
        )
        out = (
            Path(args.output)
            if args.output
            else input_path.with_name(f"{input_path.name}{suffix}")
        )
        try:
            export_vsa_to_eigen_svg(
                input_path,
                out,
                view=view,
                translit=translit,
                translit_modus=modus,
                bogen=getattr(args, "bogen", None) or BOGEN_DEFAULT,
                stokken=getattr(args, "stokken", None) or STOKKEN_DEFAULT,
                balken=getattr(args, "balken", None) or BALKEN_DEFAULT,
                systemen=systemen,
                **width,
            )
        except IncludeVsaError as exc:
            emit_cli_exception(
                exc,
                path=input_path,
                hint="Controleer @include-vsa in dit .vsa-bestand.",
            )
            exit_code = 1
            continue
        except Exception as exc:
            emit_cli_exception(
                exc,
                path=input_path,
                hint="Controleer de VSA-notatie met: vsa validate <pad>",
            )
            exit_code = 1
            continue
        print(f"SVG geschreven naar: {path_label(out)}")
    return exit_code


def _cmd_process(args, config):
    max_line_width = (
        args.max_line_width
        if args.max_line_width is not None
        else config.rendering.max_line_width
    )

    result = process_path(
        args.input,
        args.output_dir,
        validate=not args.no_validate,
        max_line_width=max_line_width,
        config=config,
    )

    print(f"{len(result.blocks)} assetbestand(en) gegenereerd")

    for block in result.blocks:
        print(f"- {path_label(block.output_file)}")

    return 0


def _cmd_build_markdown(args, config):
    assets_url_prefix = (
        args.assets_url_prefix
        if args.assets_url_prefix is not None
        else config.hugo.assets_url_prefix
    )
    max_line_width = (
        args.max_line_width
        if args.max_line_width is not None
        else config.rendering.max_line_width
    )
    output_mode = (
        args.output_mode
        if args.output_mode is not None
        else config.hugo.output_mode
    )

    result = build_markdown_site(
        args.input_dir,
        args.output_dir,
        args.assets_dir,
        assets_url_prefix=assets_url_prefix,
        max_line_width=max_line_width,
        output_mode=output_mode,
        config=config,
    )

    print(f"{len(result.markdown_files)} Markdownbestand(en) geschreven")
    print(f"{len(result.svg_files)} assetbestand(en) geschreven")
    return 0


def _cmd_pdf(args, config):
    """``vsa pdf``: alleen ``.vsa`` → partituur-PDF (los gereedschap, niet products)."""
    from .canonicity_gate import (
        NonCanonicalTargetError,
        emit_noncanonical_error,
    )
    from .musescore_cli import MuseScoreConvertError, MuseScoreNotFoundError
    from .street_product_export import (
        StreetProductExportError,
        export_bron_to_partituur_pdf,
    )
    from .street_products import MSCZ_PDF_KEY, merge_street_product_meta

    del config  # partituur-PDF gebruikt geen vsa.toml-renderconfig
    if _reject_wrong_street_source(
        "vsa", "pdf", args.path, wrong_suffix=".md", hint_street="markdown"
    ):
        return 1
    if _reject_wrong_street_source(
        "vsa", "pdf", args.path, wrong_suffix=".markdown", hint_street="markdown"
    ):
        return 1
    if _reject_wrong_street_source("vsa", "pdf", args.path, wrong_suffix=".mvsa"):
        return 1
    if _reject_wrong_street_source("vsa", "pdf", args.path, wrong_suffix=".mscz"):
        return 1
    if _reject_non_street_file("vsa", "pdf", args.path, allowed=(".vsa",)):
        return 1
    files = _cli_collect_sources(args.path, (".vsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args):
        return 1
    musescore = Path(args.musescore) if getattr(args, "musescore", None) else None
    allow = bool(getattr(args, "allow_noncanonical", False))
    exit_code = 0
    for path in files:
        out = (
            Path(args.output)
            if getattr(args, "output", None)
            else derived_output_path(path, ".pdf")
        )
        try:
            written = export_bron_to_partituur_pdf(
                path,
                out,
                musescore=musescore,
                allow_noncanonical=allow,
            )
        except NonCanonicalTargetError as exc:
            emit_noncanonical_error(exc)
            exit_code = 1
            continue
        except (
            StreetProductExportError,
            MuseScoreNotFoundError,
            MuseScoreConvertError,
        ) as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint=(
                    "Installeer MuseScore 4 of geef --musescore PATH; "
                    "controleer daarna of de bron met vsa validate klopt."
                ),
            )
            exit_code = 1
            continue
        except Exception as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint="Controleer de bron met vsa validate en of MuseScore werkt.",
            )
            exit_code = 1
            continue
        print(f"Geschreven: {path_label(written)}")
        meta = merge_street_product_meta(path, {MSCZ_PDF_KEY: written})
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    return exit_code


def _cmd_text(args) -> int:
    """``vsa text``: alleen ``.vsa`` → sibling ``*.lyrics.txt`` (+ meta)."""
    from .musescore_cli import MuseScoreConvertError, MuseScoreNotFoundError
    from .street_product_export import write_lyrics_product
    from .street_products import LYRICS_KEY, merge_street_product_meta

    if _reject_wrong_street_source(
        "vsa", "text", args.path, wrong_suffix=".mscz"
    ):
        return 1
    if _reject_wrong_street_source(
        "vsa", "text", args.path, wrong_suffix=".mvsa"
    ):
        return 1
    if _reject_non_street_file("vsa", "text", args.path, allowed=(".vsa",)):
        return 1

    files = _cli_collect_sources(args.path, (".vsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args):
        return 1
    from .canonicity_gate import cli_gate_source

    musescore = Path(args.musescore) if getattr(args, "musescore", None) else None
    exit_code = 0
    for path in files:
        if cli_gate_source(path, args):
            exit_code = 1
            continue
        out = (
            Path(args.output)
            if getattr(args, "output", None)
            else derived_output_path(path, ".lyrics.txt")
        )
        try:
            written = write_lyrics_product(path, out, musescore=musescore)
        except ValueError as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint="Controleer of dit een geldig .vsa-bestand is.",
            )
            exit_code = 1
            continue
        except (MuseScoreNotFoundError, MuseScoreConvertError) as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint="Installeer MuseScore 4 of geef --musescore PATH.",
            )
            exit_code = 1
            continue
        except Exception as exc:  # noqa: BLE001
            emit_cli_exception(
                exc,
                path=path,
                hint="Controleer of het bestand leesbaar is (UTF-8-tekst).",
            )
            exit_code = 1
            continue
        print(f"Geschreven: {path_label(written)}")
        meta = merge_street_product_meta(path, {LYRICS_KEY: written})
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    return exit_code


def _cmd_musicxml(args, config):
    """``vsa mxl`` / alias ``musicxml``: straat-puur ``path [-o]`` → playback-MXL."""
    from .street_products import merge_street_product_meta

    cmd = "mxl"
    if _reject_wrong_street_source("vsa", cmd, args.path, wrong_suffix=".mscz"):
        return 1
    if _reject_wrong_street_source("vsa", cmd, args.path, wrong_suffix=".mvsa"):
        return 1
    if _reject_non_street_file("vsa", cmd, args.path, allowed=(".vsa",)):
        return 1
    files = _cli_collect_sources(args.path, (".vsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args):
        return 1

    cli_overrides: dict[str, str] = {}
    if args.do:
        cli_overrides["do"] = args.do
    if args.mode:
        cli_overrides["mode"] = args.mode
    if args.tempo:
        cli_overrides["tempo"] = args.tempo
    if args.musicxml_profile:
        cli_overrides["musicxml-profile"] = args.musicxml_profile

    from .canonicity_gate import cli_gate_source

    default_suffix = _musicxml_batch_suffix(args)
    syllabify = bool(getattr(args, "syllabify", False))
    exit_code = 0
    written = 0
    for path in files:
        if cli_gate_source(path, args, config=config):
            exit_code = 1
            continue
        if args.output:
            out = Path(args.output)
            if out.suffix.lower() not in _KNOWN_SUFFIXES:
                out = out.with_suffix(default_suffix)
        else:
            out = derived_output_path(path, default_suffix)
        rc = _export_vsa_to_musicxml(
            path, out, cli_overrides, syllabify=syllabify
        )
        if rc != 0:
            exit_code = 1
            continue
        # C4: Coria/playback-checklist (niet bij engraving-profiel).
        profile = (args.musicxml_profile or "playback").lower()
        if profile != "engraving":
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
        written += 1
        print(f"Geschreven: {path_label(out)}")
        meta = merge_street_product_meta(path, {"mxl": out})
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    if len(files) > 1 and written:
        label = "MXL" if default_suffix == _MXL_SUFFIX else "MusicXML"
        print(f"{written} {label}-bestand(en) geschreven")
    return exit_code


def _musicxml_batch_suffix(args) -> str:
    return musicxml_output_suffix(format_name=args.format)


def _resolve_musicxml_output_path(output_path: Path, args) -> Path:
    if output_path.suffix.lower() in _KNOWN_SUFFIXES:
        return output_path
    return output_path.with_suffix(_musicxml_batch_suffix(args))


def _export_vsa_to_musicxml(
    input_path: Path,
    output_path: Path,
    cli_overrides: dict[str, str],
    *,
    syllabify: bool = False,
) -> int:
    from .vsa_musicxml_export import (
        IncludeVsaError as ExportIncludeError,
        MusicXMLExportError as ExportMusicXMLError,
        export_vsa_to_musicxml,
    )

    try:
        export_vsa_to_musicxml(
            input_path,
            output_path,
            cli_overrides=cli_overrides,
            syllabify=syllabify,
        )
    except ExportIncludeError as exc:
        emit_cli_exception(
            exc,
            path=input_path,
            hint="Controleer @include-vsa in dit .vsa-bestand.",
        )
        return 1
    except ExportMusicXMLError as exc:
        emit_cli_exception(
            exc,
            path=input_path,
            prefix="MusicXML-export mislukt: ",
            hint="Controleer de notatie met: vsa validate <pad>",
        )
        return 1
    return 0


def _export_md_to_musicxml(
    input_path: Path,
    output_dir: Path,
    cli_overrides: dict[str, str],
    *,
    output_suffix: str = _MUSICXML_SUFFIX,
) -> tuple[int, int]:
    text = input_path.read_text(encoding="utf-8")
    blocks = parse_markdown_blocks(text)

    if not blocks:
        return 0, 0

    output_dir.mkdir(parents=True, exist_ok=True)
    stem = input_path.stem
    written = 0

    for i, block in enumerate(blocks):
        suffix = f"-{i + 1}" if len(blocks) > 1 else ""
        out_file = output_dir / f"{stem}{suffix}{output_suffix}"

        if block.kind == "mvsa":
            from .mvsa_musicxml import MvsaExportError, export_mvsa_to_musicxml
            from .mvsa_validate import MvsaValidationError

            try:
                xml_str = export_mvsa_to_musicxml(
                    block.body,
                    title=out_file.stem,
                    layout="playback",
                )
            except (MvsaValidationError, MvsaExportError) as exc:
                emit_cli_exception(
                    exc,
                    path=input_path,
                    prefix=f"(blok {i + 1}) ",
                    hint="Controleer het mvsa-blok in dit Markdown-bestand.",
                )
                return 1, written
            write_musicxml_output(out_file, xml_str)
            written += 1
            continue

        metadata = block.effective_metadata()
        metadata.update(cli_overrides)
        try:
            expanded_body, _ = prepare_markdown_block_body(
                block.body,
                markdown_path=input_path,
                markdown_text=text,
            )
        except IncludeVsaError as exc:
            emit_cli_exception(
                exc,
                path=input_path,
                prefix=f"(blok {i + 1}) ",
                hint="Controleer @include-vsa in dit blok.",
            )
            return 1, written
        document = block.parse_body(expanded_body)

        explicit_keys = set(block.metadata.keys()) | set(cli_overrides.keys())

        try:
            renderer = MusicXMLRenderer(metadata=metadata, explicit_keys=explicit_keys)
            xml_str = renderer.render(document)
        except MusicXMLExportError as exc:
            emit_cli_exception(
                exc,
                path=input_path,
                prefix=f"(blok {i + 1}) MusicXML-export mislukt: ",
                hint="Controleer de VSA in dit blok met vsa validate.",
            )
            return 1, written

        write_musicxml_output(out_file, xml_str)
        written += 1

    return 0, written


def run_standalone_mvsa(argv: list[str] | None = None) -> int:
    """Entry for top-level ``mvsa`` console-script / ``cli_mvsa``."""
    parser = _build_mvsa_parser()
    args = parser.parse_args(argv)
    return _cmd_mvsa(args)


def _cmd_mvsa(args) -> int:
    from .audio_export import AUDIO_FORMATS

    if getattr(args, "mvsa_command", None) == "validate":
        return _cmd_mvsa_validate(args)
    if getattr(args, "mvsa_command", None) in ("mxl", "musicxml"):
        return _cmd_mvsa_musicxml(args)
    if getattr(args, "mvsa_command", None) == "mscz":
        return _cmd_mvsa_mscz(args)
    if getattr(args, "mvsa_command", None) == "pdf":
        return _cmd_mvsa_pdf(args)
    if getattr(args, "mvsa_command", None) == "svg":
        return _cmd_mvsa_svg(args)
    if getattr(args, "mvsa_command", None) in (*AUDIO_FORMATS, "audio"):
        return _cmd_mvsa_audio(args)
    if getattr(args, "mvsa_command", None) == "normalize":
        return _cmd_mvsa_normalize(args)
    if getattr(args, "mvsa_command", None) == "transpose":
        return _cmd_mvsa_transpose(args)
    if getattr(args, "mvsa_command", None) in ("score-ir", "ir"):
        return _cmd_mvsa_score_ir(args)
    if getattr(args, "mvsa_command", None) == "kuiser":
        return _cmd_mvsa_kuiser(args)
    if getattr(args, "mvsa_command", None) == "syllabify":
        return _cmd_mvsa_syllabify(args)
    if getattr(args, "mvsa_command", None) == "text":
        return _cmd_mvsa_text(args)
    if getattr(args, "mvsa_command", None) == "vsa":
        return _cmd_mvsa_vsa(args)
    if getattr(args, "mvsa_command", None) == "import":
        from .cli_import import run_mvsa_import

        return run_mvsa_import(args)
    if getattr(args, "mvsa_command", None) == "products":
        from .street_products import run_street_products

        musescore = Path(args.musescore) if getattr(args, "musescore", None) else None
        return run_street_products(
            "mvsa",
            args.path,
            force=bool(args.force),
            dry_run=bool(args.dry_run),
            skip_svg=bool(getattr(args, "skip_svg", False)),
            quiet=bool(getattr(args, "quiet", False)),
            musescore=musescore,
            allow_noncanonical=bool(
                getattr(args, "allow_noncanonical", False)
            ),
        )
    # required=True op subparsers voorkomt dit normaal; fallback voor duidelijkheid.
    print(
        "Gebruik: mvsa "
        "{validate,mxl,mscz,pdf,svg,mp3,ogg,wav,score-ir,normalize,transpose,kuiser,import,products} …\n"
        "  mvsa validate PATH\n"
        "  mvsa mxl PATH [-o OUTPUT] [--section SECTION]\n"
        "  mvsa score-ir PATH [-o OUTPUT] [--section SECTION]\n"
        "  mvsa mscz PATH [-o OUTPUT] [--section SECTION]\n"
        "  mvsa pdf PATH [-o OUTPUT] [--section SECTION] [--keep-mscz PATH]\n"
        "  mvsa svg PATH [-o OUTPUT] [--section SECTION] [--keep-mscz PATH]\n"
        "  mvsa mp3|ogg|wav PATH [-o OUTPUT]\n"
            "  mvsa normalize PATH [--pitch {preserve,doremi,a-g,vsa,ag-vsa}] [-o OUTPUT]\n"
            "  mvsa transpose PATH --to TONIC [-o OUTPUT]\n"
            "  mvsa kuiser PATH [PATH…] [--check] [-o OUTPUT]\n"
            "  mvsa syllabify PATH [--dry-run] [--extension EXT]\n"
            "Score → .mvsa: mxl mvsa … / mscz mvsa …\n"
            "Hulp: mvsa -h | mvsa kuiser -h | mvsa syllabify -h",
        file=sys.stderr,
    )
    return 1


def _cmd_mvsa_validate(args) -> int:
    from .config import load_config
    from .mvsa_validate import (
        MvsaDiagnostic,
        format_diagnostic,
        validate_mvsa_path,
    )
    from .zoektekst import check_zoektekst

    config = load_config(_resolve_config_arg(getattr(args, "config", None)))
    _apply_syllable_dictionary_setting(args, config)

    path = Path(args.path)
    if path.is_file() and _reject_wrong_street_source(
        "mvsa", "validate", path, wrong_suffix=".vsa", hint_street="vsa"
    ):
        return 1
    if path.is_file() and _reject_non_street_file(
        "mvsa", "validate", path, allowed=(".mvsa",)
    ):
        return 1

    files = _cli_collect_sources(args.path, (".mvsa",))
    if files is None:
        return 1
    errors = 0
    had_messages = False
    require_zt = bool(getattr(args, "require_zoektekst", False))
    for mvsa_path in files:
        diags = list(validate_mvsa_path(mvsa_path))
        if require_zt:
            text = mvsa_path.read_text(encoding="utf-8-sig")
            for issue in check_zoektekst(text, kind="mvsa", require=True):
                diags.append(
                    MvsaDiagnostic(
                        issue.code,
                        issue.message,
                        1,
                        severity=issue.severity,
                    )
                )
        if any(d.code == "VSA-SYLLABLE-DICT-ABORTED" for d in diags):
            print(
                "Interactieve syllable-dictionary-check afgebroken "
                "(Esc/Ctrl+C).",
                file=sys.stderr,
            )
            return 2
        fatal = [d for d in diags if d.severity == "error"]
        for d in diags:
            had_messages = True
            print(
                format_diagnostic(d, mvsa_path),
                file=sys.stderr if d.severity == "error" else sys.stdout,
            )
        if fatal:
            errors += 1
    if errors:
        print(f"{errors} mvsa-bestand(en) ongeldig", file=sys.stderr)
        return 1
    if not had_messages:
        print("OK")
    return 0


def _cmd_vsa_score_ir(args) -> int:
    from .canonicity_gate import (
        NonCanonicalTargetError,
        emit_noncanonical_error,
    )
    from .score_ir_musicxml import (
        ScoreIrMusicxmlError,
        export_score_ir_path_to_musicxml,
    )
    from .street_product_export import (
        StreetProductExportError,
        export_bron_to_score_ir,
    )
    from .street_products import merge_street_product_meta

    if _reject_non_street_file("vsa", "score-ir", args.path, allowed=(".vsa",)):
        return 1
    files = _cli_collect_sources(args.path, (".vsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args):
        return 1
    musescore = Path(args.musescore) if args.musescore else None
    mxl_opt = getattr(args, "musicxml", None)
    allow = bool(getattr(args, "allow_noncanonical", False))
    exit_code = 0
    for path in files:
        out = (
            Path(args.output)
            if args.output
            else derived_output_path(path, ".score-ir.json")
        )
        mxl_path = None
        if mxl_opt is not None:
            mxl_path = (
                derived_output_path(path, ".from-ir.musicxml")
                if mxl_opt == ""
                else Path(mxl_opt)
            )
        try:
            export_bron_to_score_ir(
                path,
                out,
                musescore=musescore,
                allow_noncanonical=allow,
            )
            if mxl_path is not None:
                export_score_ir_path_to_musicxml(out, mxl_path)
        except NonCanonicalTargetError as exc:
            emit_noncanonical_error(exc)
            exit_code = 1
            continue
        except (StreetProductExportError, ScoreIrMusicxmlError) as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint="Controleer de bron met vsa validate; bij MuseScore: --musescore PATH.",
            )
            exit_code = 1
            continue
        except Exception as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint="Controleer de bron met vsa validate.",
            )
            exit_code = 1
            continue
        print(f"Geschreven: {path_label(out)}")
        # Score-IR is geen standaardproduct (tussenbestand): niet in de meta.
        meta_products: dict[str, Path] = {}
        if mxl_path is not None:
            print(f"MusicXML: {path_label(mxl_path)}")
            meta_products["from-ir"] = mxl_path
        meta = (
            merge_street_product_meta(path, meta_products)
            if meta_products
            else None
        )
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    return exit_code


def _cmd_vsa_mscz_product(args) -> int:
    from .street_product_export import (
        StreetProductExportError,
        export_bron_to_mscz_product,
    )
    from .street_products import MSCZ_PRODUCT_KEY, merge_street_product_meta

    from .canonicity_gate import cli_gate_source

    if _reject_non_street_file("vsa", "mscz", args.path, allowed=(".vsa",)):
        return 1
    files = _cli_collect_sources(args.path, (".vsa",))
    if files is None:
        return 1
    if _cli_reject_multi_single_opts(files, args):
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
        try:
            written = export_bron_to_mscz_product(
                path, out, musescore=musescore
            )
        except StreetProductExportError as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint=(
                    "Installeer MuseScore 4 of geef --musescore PATH; "
                    "controleer de bron met vsa validate."
                ),
            )
            exit_code = 1
            continue
        except Exception as exc:
            emit_cli_exception(
                exc,
                path=path,
                hint="Controleer de bron met vsa validate.",
            )
            exit_code = 1
            continue
        print(f"Geschreven: {path_label(written)}")
        meta = merge_street_product_meta(path, {MSCZ_PRODUCT_KEY: written})
        if meta is not None:
            print(f"Meta: {meta.name}", flush=True)
    return exit_code


def _print_validation_messages(messages, *, summary=False):
    source_lines: dict[str, list[str]] = {}

    for message in messages:
        source_line = None
        if not summary:
            source_line = _validation_context_line(message.source, message.line, source_lines)

        for line in format_validation_message(
            message,
            summary=summary,
            source_line=source_line,
        ):
            print(line)


def _validation_context_line(source: str, line_number: int, cache: dict[str, list[str]]) -> str | None:
    if source not in cache:
        path = Path(source)
        if not path.is_file():
            return None
        cache[source] = path.read_text(encoding="utf-8").splitlines()

    lines = cache[source]
    if line_number < 1 or line_number > len(lines):
        return None

    return lines[line_number - 1]


if __name__ == "__main__":
    raise SystemExit(main())
