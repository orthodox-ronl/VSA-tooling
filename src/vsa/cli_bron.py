"""CLI-handlers voor bewerken en controleren van bronnen (format, kuiser, template, taal, zoektekst).

Verplaatst uit ``vsa.cli`` (migratieplan stap 10); ``cli`` importeert de namen opnieuw.
"""

from __future__ import annotations

import sys
from pathlib import Path

from .cli_gedeeld import _cli_resolve_existing, _collect_paths_unique
from .cli_messages import (
    emit_cli_error,
    emit_cli_exception,
    path_label,
)


def _cmd_vsa_format(args) -> int:
    from .vsa_format import VsaFormatError, format_vsa_path

    dry_run = bool(args.dry_run)
    check = bool(args.check)
    if dry_run and check:
        emit_cli_error(
            "Gebruik --dry-run of --check, niet beide.",
            hint=(
                "--dry-run toont het resultaat; --check controleert alleen "
                "of er iets zou wijzigen."
            ),
        )
        return 1
    if dry_run and args.output is not None:
        emit_cli_error(
            "--dry-run schrijft niets; combineer niet met -o.",
            hint="Laat -o weg, of laat --dry-run weg om naar -o te schrijven.",
        )
        return 1

    files = _collect_paths_unique(
        [str(p) for p in args.paths], suffixes=(".vsa",)
    )
    if files is None:
        return 1
    if not files:
        emit_cli_error(
            "Geen .vsa gevonden.",
            hint=(
                "Geef een .vsa-bestand, map, of catalogus-id "
                "(docs/reference/cli/input-pad.md)."
            ),
        )
        return 1
    if args.output is not None and len(files) != 1:
        emit_cli_error(
            "-o is alleen toegestaan bij precies één bronbestand.",
            hint="Laat -o weg bij een map of catalogus-id met meerdere hits.",
        )
        return 1

    would_change = 0
    errors = 0
    multi = len(files) > 1
    # --check en --dry-run schrijven nooit.
    no_write = check or dry_run
    for path in files:
        out = Path(args.output) if args.output is not None else None
        try:
            changed, result = format_vsa_path(
                path,
                out,
                boundary=args.boundary,
                layout=args.layout,
                wrap=args.wrap,
                check=no_write,
            )
        except VsaFormatError as exc:
            emit_cli_exception(exc, path=path)
            errors += 1
            continue
        if dry_run:
            if multi:
                print(f"=== {path_label(path)} ===")
            sys.stdout.write(result.text)
            if not result.text.endswith("\n"):
                sys.stdout.write("\n")
            status = "gewijzigd" if changed else "ongewijzigd"
            if multi:
                print(f"(dry-run — {status}; bestand niet geschreven)")
            else:
                print(
                    f"(dry-run — {status}; bestand niet geschreven)",
                    file=sys.stderr,
                )
            continue
        if changed:
            would_change += 1
            if check:
                print(f"would change: {path_label(path)}")
            else:
                target = out if out is not None else path
                print(f"format: {path_label(target)}")
        else:
            print(f"ok: {path_label(path)}")

    if errors:
        return 1
    if check and would_change:
        return 1
    return 0


def _cmd_vsa_kuiser(args) -> int:
    from .cli_dry_run import (
        DryRunCounters,
        print_dry_run_summary,
        read_text_if_exists,
        report_would_write,
    )
    from .vsa_kuiser import VsaKuiserError, kuiser_vsa_path, kuiser_vsa_text

    files = _collect_paths_unique(
        [str(p) for p in args.path], suffixes=(".vsa",)
    )
    if files is None:
        return 1
    if not files:
        emit_cli_error(
            "Geen .vsa gevonden.",
            hint=(
                "Geef een .vsa-bestand, map, of catalogus-id "
                "(docs/reference/cli/input-pad.md)."
            ),
        )
        return 1
    if args.output is not None and len(files) != 1:
        emit_cli_error(
            "-o is alleen toegestaan bij precies één bronbestand.",
            hint="Laat -o weg bij een map of catalogus-id met meerdere hits.",
        )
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
                result = kuiser_vsa_text(
                    text,
                    source_path=path,
                    werkbank=bool(getattr(args, "werkbank", False)),
                    dict_interactive=None,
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
                changed, warnings = kuiser_vsa_path(
                    path,
                    out,
                    check=check,
                    werkbank=bool(getattr(args, "werkbank", False)),
                    dict_interactive=None,
                )
                if changed:
                    if check:
                        print(f"would change: {path_label(path)}")
                    else:
                        print(f"kuiser: {path_label(target)}")
                else:
                    print(f"ok: {path_label(path)}")
        except VsaKuiserError as exc:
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


def _cmd_template(args) -> int:
    if getattr(args, "template_command", None) == "validate":
        return _cmd_template_validate(args)
    emit_cli_error(
        "Ontbrekend of onbekend template-subcommando.",
        hint="Gebruik: vsa template validate <pad>",
    )
    return 1


def _cmd_template_validate(args) -> int:
    from .template_validate import (
        TemplateValidationError,
        collect_template_ids,
        load_template,
        validate_template,
    )

    path = _cli_resolve_existing(
        args.path,
        hint="Geef template.yaml of een map met template.yaml-bestanden.",
    )
    if path is None:
        return 1
    files: list[Path]
    if path.is_dir():
        # Alleen bestanden genaamd template.yaml (niet elke .yaml).
        files = sorted(
            p
            for p in path.rglob("template.yaml")  # G2-allow: basename filter na resolve
            if p.is_file()
        )
        known_ids = collect_template_ids(path)
    else:
        files = [path]
        known_ids = collect_template_ids(path.parent)
        parent2 = path.parent.parent
        if parent2.is_dir():
            known_ids |= collect_template_ids(parent2)
    if not files:
        emit_cli_error(
            "Geen template.yaml gevonden.",
            path=path,
            hint="Zet template.yaml in deze map of geef het bestand expliciet.",
        )
        return 1
    errors = 0
    for yaml_path in files:
        try:
            validate_template(load_template(yaml_path), known_ids=known_ids)
        except TemplateValidationError as exc:
            emit_cli_exception(
                exc,
                path=yaml_path,
                hint="Corrigeer template.yaml; zie vsa template validate -h.",
            )
            errors += 1
            continue
        print(f"{path_label(yaml_path)}: OK")
    if errors:
        emit_cli_error(
            f"{errors} template(s) ongeldig.",
            hint="Los de gemelde regels hierboven op en draai opnieuw.",
        )
        return 1
    return 0


def _cmd_taal(args) -> int:
    from .taal import verwerk_taal

    files = _collect_paths_unique(
        [str(p) for p in args.paths], suffixes=(".vsa", ".mvsa")
    )
    if files is None:
        return 1
    # content-source/input is invoer van anderen: niet vanzelf aanpassen.
    roots = [Path(p).resolve() for p in args.paths if Path(p).is_dir()]
    files = [
        f
        for f in files
        if not any(
            root in f.resolve().parents
            and "input" in f.resolve().relative_to(root).parts[:-1]
            for root in roots
        )
    ]
    if not files:
        emit_cli_error(
            "Geen .vsa / .mvsa gevonden.",
            hint="Geef een .vsa/.mvsa-bestand, map, of catalogus-id.",
        )
        return 1

    errors = 0
    filled = 0
    for file_path in files:
        result = verwerk_taal(file_path, check=args.check, dry_run=args.dry_run)
        if result.status in ("fout", "ontbreekt"):
            errors += 1
            emit_cli_error(
                result.melding,
                path=file_path,
                hint="Zie docs/formats/taal-en-schrift.md; invullen: vsa taal <pad>",
            )
        elif result.status == "ingevuld":
            filled += 1
            would = "zou invullen" if args.dry_run else "ingevuld"
            print(f"{path_label(file_path)}: {would} `{result.melding}`")
    kop = "zou ingevuld worden" if args.dry_run else "ingevuld"
    print(f"taal: {len(files)} bestand(en), {filled} {kop}, {errors} probleem(en)")
    return 1 if errors else 0


def _cmd_zoektekst(args) -> int:
    from .zoektekst import (
        apply_zoektekst,
        check_zoektekst,
        kind_from_path,
    )

    files = _collect_paths_unique(
        [str(p) for p in args.paths], suffixes=(".vsa", ".mvsa")
    )
    if files is None:
        return 1

    if not files:
        emit_cli_error(
            "Geen .vsa / .mvsa gevonden.",
            hint=(
                "Geef een .vsa/.mvsa-bestand, map, of catalogus-id "
                "(docs/reference/cli/input-pad.md)."
            ),
        )
        return 1

    if args.output is not None:
        if len(files) != 1:
            emit_cli_error(
                "-o is alleen toegestaan bij precies één bronbestand.",
                hint="Laat -o weg bij een map of catalogus-id met meerdere hits.",
            )
            return 1

    errors = 0
    changed_n = 0
    for file_path in files:
        try:
            kind = kind_from_path(file_path)
        except ValueError as exc:
            emit_cli_exception(exc, path=file_path)
            errors += 1
            continue
        text = file_path.read_text(encoding="utf-8-sig")
        if args.check:
            issues = check_zoektekst(text, kind=kind, require=True)
            if issues:
                errors += 1
                for issue in issues:
                    emit_cli_error(
                        f"{issue.code}: {issue.message}",
                        path=file_path,
                        hint="Werk zoektekst bij met: vsa zoektekst <pad>",
                    )
            else:
                print(f"{path_label(file_path)}: OK")
            continue

        result = apply_zoektekst(text, kind=kind)
        target = Path(args.output) if args.output else file_path
        if result.changed:
            changed_n += 1
            target.write_text(result.text, encoding="utf-8", newline="\n")
            print(f"{path_label(file_path)} -> {path_label(target)}: zoektekst bijgewerkt")
        else:
            print(f"{path_label(file_path)}: geen wijzigingen")

    if args.check:
        return 1 if errors else 0
    if errors:
        return 1
    if changed_n == 0 and len(files) > 1:
        print("OK")
    return 0
