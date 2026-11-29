"""Street ``products``: bare exports + ``*.products-meta.json``.

Contract: docs/formats/contract-index.md (universele productcatalogus).
Does **not** write bibliotheek stamps (consumer responsibility).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .cli_messages import path_label
from .derived_path import derived_output_path
from .input_paths import InputPathError, collect_cli_sources
from .products_meta import freshness, load_meta, strip_retired_product_keys, write_meta
from .syllable_dict_check import DICT_PROMPT_ABORT_RC

# Universele standaardkeys (zelfde set voor vsa / mvsa / mscz products).
# ``svg`` = één tall compacte sibling; ``--skip-svg`` laat svg weg.
# Oude meta met ``svg-N`` (bladreeks) wordt bij schrijven gedropt.
# ``pdf`` hoort hier niet: los gereedschap (``mvsa pdf`` / ``mscz pdf`` /
# ``markdown pdf``). Contract: docs/formats/contract-index.md.
UNIVERSAL_PRODUCT_KEYS = (
    "mxl",
    "score-ir",
    "from-ir",
    "mscz",
    "mp3",
    "lyrics",
)
SVG_KEY = "svg"

# Aliassen (bestaande imports in CLI/tests).
MVSA_CORE_KEYS = UNIVERSAL_PRODUCT_KEYS
MVSA_SVG_KEY = SVG_KEY
# MVSA-straat-extra: eenstemmige extractie (E1–E6), niet universeel.
MVSA_VSA_KEY = "vsa"
MSCZ_CORE_KEYS = UNIVERSAL_PRODUCT_KEYS
MSCZ_SVG_KEY = SVG_KEY
MSCZ_PDF_KEY = "pdf"
VSA_CORE_KEYS = UNIVERSAL_PRODUCT_KEYS
LYRICS_KEY = "lyrics"
MP3_KEY = "mp3"
MSCZ_PRODUCT_KEY = "mscz"


def _log(msg: str, *, dry_run: bool, quiet: bool = False) -> None:
    if quiet:
        return
    prefix = "dry-run: " if dry_run else ""
    print(f"{prefix}{msg}", flush=True)


def _source_gate_rc(exc: object) -> int:
    """C3-fout → 1; Esc/abort op dictionary-prompt → ``DICT_PROMPT_ABORT_RC``."""
    issues = getattr(exc, "issues", None) or []
    if any(getattr(i, "code", "") == "VSA-SYLLABLE-DICT-ABORTED" for i in issues):
        return DICT_PROMPT_ABORT_RC
    return 1


def _log_meta(meta_name: str, *, quiet: bool = False) -> None:
    if quiet:
        return
    print(f"Meta: {meta_name}", flush=True)


def _assign_svg_products(products: dict[str, Path], written: list[Path]) -> None:
    """Tall product-SVG: key ``svg``, of translit-siblings ``svg-translit-*``.

    Geen bladreeks ``svg-N`` hier — dat is print-SVG. Translit-bestanden
    (``*.translit-ksl.svg`` / ``*.translit-nls.svg`` / ``*.translit.svg``)
    krijgen eigen keys zodat ze de canonieke scherm-``svg`` niet overschrijven.
    """
    if not written:
        products.pop("svg", None)
        return
    path = written[0]
    name = path.name.lower()
    if name.endswith(".translit-ksl.svg") or ".translit-ksl.svg" in name:
        products["svg-translit-ksl"] = path
        return
    if name.endswith(".translit-nls.svg") or ".translit-nls.svg" in name:
        products["svg-translit-nls"] = path
        return
    for schrift in ("latn", "cyrl"):
        if f".translit-{schrift}.svg" in name:
            products[f"svg-translit-{schrift}"] = path
            return
    # Hybride both: ``lied.mvsa.translit.svg`` (niet ``.translit-nls.svg``).
    if name.endswith(".translit.svg") or ".translit.svg" in name:
        products["svg-translit-beide"] = path
        return
    products["svg"] = path


def _paths_are_siblings(bron: Path, paths: list[Path]) -> bool:
    parent = bron.resolve().parent
    return all(Path(p).resolve().parent == parent for p in paths)


def merge_street_product_meta(
    bron: Path,
    products: dict[str, Path],
    *,
    drop_keys: set[str] | None = None,
) -> Path | None:
    """Merge product keys into ``*.products-meta.json`` next to *bron*."""
    if not products:
        return None
    sibling: dict[str, Path] = {}
    for key, path in products.items():
        if _paths_are_siblings(bron, [path]):
            sibling[key] = path
        else:
            print(
                f"{bron.name}: products-meta key '{key}' overgeslagen "
                "(bestand niet naast de bron; gebruik sibling-output).",
                file=sys.stderr,
            )
    if not sibling:
        return None
    return write_meta(bron, sibling, merge=True, drop_keys=drop_keys)


def svg_meta_products(
    bron: Path,
    written: list[Path],
) -> tuple[dict[str, Path], set[str]]:
    """Map SVG-export → key ``svg``; drop legacy bladreeks-keys ``svg-N``."""
    products: dict[str, Path] = {}
    _assign_svg_products(products, written)
    drop: set[str] = set()
    existing = load_meta(bron)
    prev = existing.get("products") if existing else None
    if isinstance(prev, dict):
        for key in prev:
            # Alleen bladreeks svg-1…svg-N; behoud svg-translit-*.
            if isinstance(key, str) and key.startswith("svg-"):
                rest = key[4:]
                if rest.isdigit():
                    drop.add(key)
    return products, drop


def _need_regen(bron: Path, *, force: bool, required_keys: set[str]) -> bool:
    if force:
        return True
    status, _ = freshness(bron, required_keys=required_keys)
    return status != "ok"


def _retire_standard_meta(
    bron: Path, *, dry_run: bool, quiet: bool
) -> None:
    """Haal keys die geen standaardproduct meer zijn uit de sidecar."""
    dropped = strip_retired_product_keys(bron, dry_run=dry_run)
    if not dropped:
        return
    _log(
        f"meta: geen standaardproduct meer: {', '.join(dropped)} ({bron.name})",
        dry_run=dry_run,
        quiet=quiet,
    )


def _required_keys(*, skip_svg: bool, street: str | None = None) -> set[str]:
    keys = set(UNIVERSAL_PRODUCT_KEYS)
    if not skip_svg:
        keys.add(SVG_KEY)
    if street == "mvsa":
        keys.add(MVSA_VSA_KEY)
    return keys


def _plan_universal_paths(
    bron: Path, *, skip_svg: bool, street: str | None = None
) -> dict[str, Path]:
    products: dict[str, Path] = {
        "mxl": derived_output_path(bron, ".mxl"),
        "score-ir": derived_output_path(bron, ".score-ir.json"),
        "from-ir": derived_output_path(bron, ".from-ir.musicxml"),
        "mscz": derived_output_path(bron, ".mscz"),
        "mp3": derived_output_path(bron, ".mp3"),
        "lyrics": derived_output_path(bron, ".lyrics.txt"),
    }
    if not skip_svg:
        products["svg"] = derived_output_path(bron, ".svg")
    if street == "mvsa":
        products[MVSA_VSA_KEY] = derived_output_path(bron, ".vsa")
    return products


def _log_universal_plan(
    bron: Path,
    products: dict[str, Path],
    *,
    dry_run: bool,
    quiet: bool = False,
) -> None:
    order = (
        "mxl",
        "score-ir",
        "from-ir",
        "mscz",
        "mp3",
        "lyrics",
        "svg",
        MVSA_VSA_KEY,
    )
    for key in order:
        path = products.get(key)
        if path is not None:
            _log(
                f"{key:9} {bron.name} -> {path.name}",
                dry_run=dry_run,
                quiet=quiet,
            )


def products_mvsa_one(
    bron: Path,
    *,
    force: bool = False,
    dry_run: bool = False,
    skip_svg: bool = False,
    quiet: bool = False,
    musescore: Path | None = None,
    allow_noncanonical: bool = False,
) -> int:
    """Universele producten voor één ``.mvsa``."""
    from .audio_export import AudioExportError, export_to_audio
    from .canonicity_gate import (
        NonCanonicalSourceError,
        NonCanonicalTargetError,
        emit_noncanonical_error,
        require_canonical_source,
    )
    from .mvsa_mscz import MvsaMsczError, export_mvsa_to_svg
    from .mvsa_musicxml import MvsaExportError
    from .mvsa_validate import MvsaValidationError, format_diagnostic
    from .musescore_cli import MuseScoreConvertError, MuseScoreNotFoundError
    from .score_ir_musicxml import ScoreIrMusicxmlError, export_score_ir_path_to_musicxml
    from .street_product_export import (
        StreetProductExportError,
        export_bron_to_mxl,
        export_bron_to_mscz_product,
        export_bron_to_score_ir,
        write_lyrics_product,
    )

    from .mvsa_vsa import MvsaVsaError, convert_mvsa_to_vsa

    _retire_standard_meta(bron, dry_run=dry_run, quiet=quiet)
    required = _required_keys(skip_svg=skip_svg, street="mvsa")
    if not _need_regen(bron, force=force, required_keys=required):
        _log(f"ok (meta): {path_label(bron)}", dry_run=dry_run, quiet=quiet)
        return 0

    try:
        require_canonical_source(
            bron, allow_noncanonical=allow_noncanonical
        )
    except NonCanonicalSourceError as exc:
        emit_noncanonical_error(exc)
        return _source_gate_rc(exc)

    products = _plan_universal_paths(bron, skip_svg=skip_svg, street="mvsa")
    _log_universal_plan(bron, products, dry_run=dry_run, quiet=quiet)
    if dry_run:
        return 0

    try:
        convert_mvsa_to_vsa(bron, products[MVSA_VSA_KEY], voice="S")
        export_bron_to_mxl(
            bron,
            products["mxl"],
            musescore=musescore,
            allow_noncanonical=allow_noncanonical,
        )
        export_bron_to_score_ir(
            bron,
            products["score-ir"],
            musescore=musescore,
            allow_noncanonical=allow_noncanonical,
        )
        export_score_ir_path_to_musicxml(
            products["score-ir"], products["from-ir"]
        )
        export_bron_to_mscz_product(
            bron, products["mscz"], musescore=musescore
        )
        export_to_audio(
            bron,
            products["mp3"],
            format_name="mp3",
            musescore=musescore,
            allow_noncanonical=allow_noncanonical,
        )
        write_lyrics_product(bron, products["lyrics"], musescore=musescore)
        if not skip_svg:
            written = export_mvsa_to_svg(
                bron, products["svg"], musescore=musescore
            )
            _assign_svg_products(products, written)
    except NonCanonicalTargetError as exc:
        emit_noncanonical_error(exc)
        return 1
    except MvsaVsaError as exc:
        print(f"{path_label(bron)}: ERROR: {exc}", file=sys.stderr)
        return 1
    except MvsaValidationError as exc:
        for d in exc.diagnostics:
            print(format_diagnostic(d, bron), file=sys.stderr)
        return 1
    except (
        MvsaExportError,
        ScoreIrMusicxmlError,
        MvsaMsczError,
        StreetProductExportError,
        AudioExportError,
        MuseScoreNotFoundError,
        MuseScoreConvertError,
    ) as exc:
        print(f"{path_label(bron)}: ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"{path_label(bron)}: ERROR: {exc}", file=sys.stderr)
        return 1

    meta = write_meta(bron, products)
    _log_meta(meta.name, quiet=quiet)
    return 0


def products_mscz_one(
    bron: Path,
    *,
    force: bool = False,
    dry_run: bool = False,
    skip_svg: bool = False,
    quiet: bool = False,
    musescore: Path | None = None,
    allow_noncanonical: bool = False,
) -> int:
    """Universele producten voor één ``.mscz``."""
    from .audio_export import AudioExportError, export_to_audio
    from .canonicity_gate import (
        NonCanonicalSourceError,
        NonCanonicalTargetError,
        emit_noncanonical_error,
        require_canonical_source,
    )
    from .mvsa_mscz import MvsaMsczError, export_mscz_to_svg
    from .musescore_cli import MuseScoreConvertError, MuseScoreNotFoundError
    from .score_ir_musicxml import ScoreIrMusicxmlError, export_score_ir_path_to_musicxml
    from .street_product_export import (
        StreetProductExportError,
        export_bron_to_mxl,
        export_bron_to_mscz_product,
        export_bron_to_score_ir,
        write_lyrics_product,
    )

    _retire_standard_meta(bron, dry_run=dry_run, quiet=quiet)
    required = _required_keys(skip_svg=skip_svg)
    if not _need_regen(bron, force=force, required_keys=required):
        _log(f"ok (meta): {path_label(bron)}", dry_run=dry_run, quiet=quiet)
        return 0

    try:
        require_canonical_source(
            bron, allow_noncanonical=allow_noncanonical
        )
    except NonCanonicalSourceError as exc:
        emit_noncanonical_error(exc)
        return _source_gate_rc(exc)

    products = _plan_universal_paths(bron, skip_svg=skip_svg)
    _log_universal_plan(bron, products, dry_run=dry_run, quiet=quiet)
    if dry_run:
        return 0

    try:
        export_bron_to_mxl(
            bron,
            products["mxl"],
            musescore=musescore,
            allow_noncanonical=allow_noncanonical,
        )
        export_bron_to_score_ir(
            bron,
            products["score-ir"],
            musescore=musescore,
            allow_noncanonical=allow_noncanonical,
        )
        export_score_ir_path_to_musicxml(
            products["score-ir"], products["from-ir"]
        )
        export_bron_to_mscz_product(
            bron, products["mscz"], musescore=musescore
        )
        export_to_audio(
            bron,
            products["mp3"],
            format_name="mp3",
            musescore=musescore,
            allow_noncanonical=allow_noncanonical,
        )
        write_lyrics_product(bron, products["lyrics"], musescore=musescore)
        if not skip_svg:
            written = export_mscz_to_svg(
                bron, products["svg"], musescore=musescore
            )
            _assign_svg_products(products, written)
    except NonCanonicalTargetError as exc:
        emit_noncanonical_error(exc)
        return 1
    except (
        StreetProductExportError,
        ScoreIrMusicxmlError,
        MvsaMsczError,
        AudioExportError,
        MuseScoreNotFoundError,
        MuseScoreConvertError,
    ) as exc:
        print(f"{path_label(bron)}: ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"{path_label(bron)}: ERROR: {exc}", file=sys.stderr)
        return 1

    meta = write_meta(bron, products)
    _log_meta(meta.name, quiet=quiet)
    return 0


def products_vsa_one(
    bron: Path,
    *,
    force: bool = False,
    dry_run: bool = False,
    skip_svg: bool = False,
    quiet: bool = False,
    musescore: Path | None = None,
    allow_noncanonical: bool = False,
) -> int:
    """Universele producten voor één ``.vsa``."""
    from .audio_export import AudioExportError, export_to_audio
    from .canonicity_gate import (
        NonCanonicalSourceError,
        NonCanonicalTargetError,
        emit_noncanonical_error,
        require_canonical_source,
    )
    from .config import load_config
    from .include_vsa import IncludeVsaError, prepare_vsa_body
    from .markdown_newline_policy import preserve_vsa_source_newlines
    from .parser import Parser
    from .score_ir_musicxml import ScoreIrMusicxmlError, export_score_ir_path_to_musicxml
    from .street_product_export import (
        StreetProductExportError,
        export_bron_to_mxl,
        export_bron_to_mscz_product,
        export_bron_to_score_ir,
        write_lyrics_product,
    )
    from .svg_renderer import SVGRenderer
    from .vsa_musicxml_export import MusicXMLExportError
    from .yaml_frontmatter import parse_vsa_frontmatter
    from .musescore_cli import MuseScoreConvertError, MuseScoreNotFoundError

    _retire_standard_meta(bron, dry_run=dry_run, quiet=quiet)
    required = _required_keys(skip_svg=skip_svg)
    if not _need_regen(bron, force=force, required_keys=required):
        _log(f"ok (meta): {path_label(bron)}", dry_run=dry_run, quiet=quiet)
        return 0

    try:
        require_canonical_source(
            bron, allow_noncanonical=allow_noncanonical
        )
    except NonCanonicalSourceError as exc:
        emit_noncanonical_error(exc)
        return _source_gate_rc(exc)

    products = _plan_universal_paths(bron, skip_svg=skip_svg)
    _log_universal_plan(bron, products, dry_run=dry_run, quiet=quiet)
    if dry_run:
        return 0

    try:
        export_bron_to_mxl(
            bron,
            products["mxl"],
            musescore=musescore,
            allow_noncanonical=allow_noncanonical,
        )
        export_bron_to_score_ir(
            bron,
            products["score-ir"],
            musescore=musescore,
            allow_noncanonical=allow_noncanonical,
        )
        export_score_ir_path_to_musicxml(
            products["score-ir"], products["from-ir"]
        )
        export_bron_to_mscz_product(
            bron, products["mscz"], musescore=musescore
        )
        export_to_audio(
            bron,
            products["mp3"],
            format_name="mp3",
            musescore=musescore,
            allow_noncanonical=allow_noncanonical,
        )
        write_lyrics_product(bron, products["lyrics"], musescore=musescore)
        if not skip_svg:
            text = bron.read_text(encoding="utf-8")
            _frontmatter, _ = parse_vsa_frontmatter(text)
            body, _ = prepare_vsa_body(text, bron)
            document = Parser(preserve_vsa_source_newlines(body)).parse()
            config = load_config(None)
            svg_renderer = SVGRenderer(svg_config=config.rendering.svg)
            svg_renderer.max_line_width = config.rendering.max_line_width
            svg_text = svg_renderer.render_document(document)
            from .atomic_io import write_text

            svg_path = products["svg"]
            svg_path.parent.mkdir(parents=True, exist_ok=True)
            write_text(svg_path, svg_text, encoding="utf-8", newline="\n")
    except NonCanonicalTargetError as exc:
        emit_noncanonical_error(exc)
        return 1
    except IncludeVsaError as exc:
        print(f"{path_label(bron)}: {exc.message_nl}", file=sys.stderr)
        return 1
    except (
        MusicXMLExportError,
        StreetProductExportError,
        ScoreIrMusicxmlError,
        AudioExportError,
        MuseScoreNotFoundError,
        MuseScoreConvertError,
    ) as exc:
        print(f"{path_label(bron)}: ERROR: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"{path_label(bron)}: ERROR: {exc}", file=sys.stderr)
        return 1

    meta = write_meta(bron, products)
    _log_meta(meta.name, quiet=quiet)
    return 0


def run_street_products(
    street: str,
    path: str | Path,
    *,
    force: bool = False,
    dry_run: bool = False,
    skip_svg: bool = False,
    quiet: bool = False,
    musescore: Path | None = None,
    allow_noncanonical: bool = False,
) -> int:
    """Run ``products`` for all sources under *path* for *street*."""
    suffixes = {
        "mvsa": (".mvsa",),
        "mscz": (".mscz",),
        "vsa": (".vsa",),
    }[street]
    try:
        files = collect_cli_sources(path, suffixes=suffixes)
    except InputPathError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if not files:
        print(f"{street} products: geen bronnen ({', '.join(suffixes)}) onder {path_label(path)}.")
        return 1
    # Hele batch non-interactief: ook score-ir-brug (import→kuiser) mag
    # geen dictionary-TTY openen (syllabificatie.md · products/C3).
    from .canonicity_gate import _noninteractive_validate

    exit_code = 0
    with _noninteractive_validate():
        for bron in files:
            if street == "mvsa":
                code = products_mvsa_one(
                    bron,
                    force=force,
                    dry_run=dry_run,
                    skip_svg=skip_svg,
                    quiet=quiet,
                    musescore=musescore,
                    allow_noncanonical=allow_noncanonical,
                )
            elif street == "mscz":
                code = products_mscz_one(
                    bron,
                    force=force,
                    dry_run=dry_run,
                    skip_svg=skip_svg,
                    quiet=quiet,
                    musescore=musescore,
                    allow_noncanonical=allow_noncanonical,
                )
            else:
                code = products_vsa_one(
                    bron,
                    force=force,
                    dry_run=dry_run,
                    skip_svg=skip_svg,
                    quiet=quiet,
                    musescore=musescore,
                    allow_noncanonical=allow_noncanonical,
                )
            if code == DICT_PROMPT_ABORT_RC:
                # Esc/Ctrl+C: hele batch stoppen (syllabificatie-contract).
                return code
            if code:
                exit_code = code
    return exit_code


def add_products_parser(
    sub: argparse._SubParsersAction,
    *,
    street: str,
    with_skip_svg: bool,
) -> None:
    help_txt = (
        "Universele standaardproducten (mxl, score-ir, from-ir, mscz, "
        "mp3, lyrics, svg) + products-meta. Geen pdf "
        "(los: vsa/mvsa/mscz pdf; pagina: markdown pdf)."
    )
    p = sub.add_parser(
        "products",
        help=help_txt,
        description=(
            f"Genereer de universele standaardproducten voor {street}-bronnen "
            f"en schrijf {{stam}}.{street}.products-meta.json (versheid). "
            "Kaal (geen bibliotheek-stamps). "
            "Contract: docs/formats/contract-index.md."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument(
        "path",
        help=f".{street}-bestand of map (recursief).",
    )
    p.add_argument(
        "--force",
        action="store_true",
        help="Regenereer ook als meta zegt dat alles vers is.",
    )
    p.add_argument(
        "--dry-run",
        action="store_true",
        help="Alleen tonen wat er zou gebeuren.",
    )
    p.add_argument(
        "--quiet",
        action="store_true",
        help=(
            "Geen voortgangsregels op stdout. "
            "Fouten blijven op stderr."
        ),
    )
    from .canonicity_gate import add_allow_noncanonical_arg

    add_allow_noncanonical_arg(p)
    if with_skip_svg:
        p.add_argument(
            "--skip-svg",
            action="store_true",
            help="Sla SVG over (sneller / geen MuseScore voor svg).",
        )
        p.add_argument(
            "--musescore",
            default=None,
            help="Pad naar MuseScore-executable (default: auto).",
        )
    else:
        # vsa: native svg; mp3/mscz/score-ir kunnen MuseScore nodig hebben
        p.add_argument(
            "--skip-svg",
            action="store_true",
            help="Sla native SVG over.",
        )
        p.add_argument(
            "--musescore",
            default=None,
            help="Pad naar MuseScore (voor mscz/pdf/mp3/score-ir-keten).",
        )
